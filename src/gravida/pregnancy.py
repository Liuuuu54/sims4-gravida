"""Connect the fetus ledger to the game's pregnancies and births.

The game keeps one father and one seed per pregnancy. Its own babies stay as
they are. For each extra fetus we briefly show the game that fetus's father and
seed, so genetics, traits, family tree and relationships all come from the
game's own code.
"""
import random
from contextlib import contextmanager

import services
import sims4.log
from interactions.base.super_interaction import SuperInteraction
from interactions.utils.pregnancy_interactions import DeliverBabySuperInteraction
from lunar_cycle.lunar_cycle_enums import LunarPhaseType
from objects.components.types import CONSUMABLE_COMPONENT
from sims.occult.occult_enums import OccultType
from sims.occult.occult_tracker import OccultTracker
from sims.pregnancy import pregnancy_client_mixin
from sims.pregnancy.pregnancy_enums import PregnancyOrigin
from sims.pregnancy.pregnancy_tracker import PregnancyTracker
from sims.sim_info_types import Age, Gender
from sims.sim_spawner import SimSpawner
from sims4.math import MAX_UINT32
from sims4.resources import Types
from terrain import get_water_depth

from gravida.care import change, conditions, kinds_of_food
from gravida.care_data import MEAL_HOURS
from gravida.hooks import replace, run_after
from gravida.ledger import MAX_BELLY, Ledger

logger = sims4.log.Logger('Gravida')
TERM_HOURS = 72  # only used to date pregnancies that began without the mod


def _is_covered(sim_info):
    return sim_info.is_human and sim_info.age >= Age.YOUNGADULT


def now():
    return services.time_service().sim_now.absolute_hours()


def gestational_age(sim_info):
    """0 to 1, or None when the Sim is not pregnant."""
    if not sim_info.is_pregnant:
        return None
    commodity = sim_info.pregnancy_tracker.PREGNANCY_COMMODITY_MAP.get(sim_info.species)
    tracker = sim_info.get_tracker(commodity) if commodity is not None else None
    stat = tracker.get_statistic(commodity) if tracker is not None else None
    return stat.get_value() / stat.max_value if stat is not None else 0.0


def _sync(tracker):
    """Update the ledger from what the game would deliver now."""
    try:
        tracker.create_offspring_data()
    finally:
        # The game only fills this in at birth; it also reserves room.
        tracker._offspring_data = []


def get_ledger(sim_info):
    """The Sim's ledger brought up to date, or None when we leave her alone."""
    tracker = sim_info.pregnancy_tracker
    if tracker is None or not tracker.is_pregnant or not _is_covered(sim_info):
        return None
    if getattr(tracker, 'gravida_ledger', None) is None:
        tracker.gravida_ledger = Ledger()
        _sync(tracker)
    ledger = tracker.gravida_ledger
    ledger.grow_to(gestational_age(sim_info) or 0.0)
    settling = ledger.unsettled()
    # MC Command Center picks a new seed after every conception.
    if settling or ledger.is_outdated(tracker._seed):
        _sync(tracker)
        for fetus in settling:
            fetus.sex_settled = True
    return ledger


def conceive(mother, father, origin=PregnancyOrigin.DEFAULT, identical=1):
    """Add a conception to an existing pregnancy. Returns the new fetuses."""
    if not _is_covered(father) or not father.incest_prevention_test(mother):
        return []
    ledger = get_ledger(mother)
    if ledger is None:
        return []
    reserved = mother.pregnancy_tracker.offspring_count
    room = mother.household.free_slot_count + reserved - len(ledger.fetuses)
    if room < identical:
        return []
    seed = random.randint(1, MAX_UINT32)
    added = ledger.add(now(), father.sim_id, seed, False, identical=identical,
                       origin=int(origin))
    _sync(mother.pregnancy_tracker)
    return added


@contextmanager
def _fathered_by(tracker, fetus):
    """Show the game this fetus's father instead of the first one."""
    names = ('_parent_ids', '_origin', '_chosen_partner_parent_id')
    before = {name: getattr(tracker, name) for name in names}
    first_father, claimed = tracker.get_partner_id(), tracker._chosen_partner_parent_id
    tracker._parent_ids = (tracker._sim_info.sim_id, fetus.father_id)
    tracker._origin = PregnancyOrigin(fetus.origin or PregnancyOrigin.DEFAULT)
    # When the player names someone else as the father, that covers every baby.
    if claimed is None or claimed == first_father:
        tracker._chosen_partner_parent_id = fetus.father_id
    try:
        yield
    finally:
        for name, value in before.items():
            setattr(tracker, name, value)


def _roll(tracker, fetus):
    """Let the game work out one extra baby's gender, genetics and traits."""
    names = ('_seed', '_offspring_count_override', '_offspring_data')
    before = {name: getattr(tracker, name) for name in names}
    try:
        with _fathered_by(tracker, fetus):
            tracker._seed = fetus.seed
            tracker._offspring_count_override = 1
            tracker._offspring_data = []
            _create_offspring_data(tracker)
            return tracker._offspring_data
    finally:
        for name, value in before.items():
            setattr(tracker, name, value)


def _attach(ledger, data, fetus):
    data.gravida_fetus = fetus
    manager = services.get_instance_manager(Types.TRAIT)
    # The game rolls these again on every call, without using the seed.
    traits = [manager.get(i) for i in ledger.inherit(fetus, [t.guid64 for t in data.traits])]
    data.traits = [trait for trait in traits if trait is not None]
    fetus.occult = sum(int(kind) for kind, tuning in OccultTracker.OCCULT_DATA.items()
                       if tuning.occult_trait in data.traits)
    fetus.set_sex(data.gender == Gender.MALE)
    gender = Gender.MALE if fetus.is_male else Gender.FEMALE
    if data.gender != gender:
        data.gender = gender
        data.last_name = SimSpawner.get_last_name(data.last_name, gender, data.species)


def _create_with_extras(original, tracker):
    # The game counts its own earlier answer as used room; start clean instead.
    tracker._offspring_data = []
    ledger = getattr(tracker, 'gravida_ledger', None)
    seed = ledger.seed_to_restore(tracker._seed) if ledger is not None else None
    if seed is not None:
        tracker._seed = seed
    original(tracker)
    if ledger is None:
        return
    first = tracker._offspring_data
    try:
        room = tracker._sim_info.household.free_slot_count + len(first)
        babies = list(first)
        fetuses = ledger.sync_first(
            [(data.genetics, data.gender == Gender.MALE) for data in first],
            tracker.get_partner_id(),
            now() - (gestational_age(tracker._sim_info) or 0.0) * TERM_HOURS,
            tracker._seed)
        for data, fetus in zip(first, fetuses):
            _attach(ledger, data, fetus)
        for fetus in [f for f in ledger.fetuses if f.extra][:max(room - len(first), 0)]:
            for data in _roll(tracker, fetus):
                _attach(ledger, data, fetus)
                babies.append(data)
        tracker._offspring_data = babies
    except Exception:
        tracker._offspring_data = first
        logger.exception('Could not add the extra babies')


def _create_sim_info(original, tracker, offspring_data):
    fetus = getattr(offspring_data, 'gravida_fetus', None)
    if fetus is None:
        return original(tracker, offspring_data)
    if fetus.extra:
        with _fathered_by(tracker, fetus):
            baby = original(tracker, offspring_data)
    else:
        baby = original(tracker, offspring_data)
    tracker.gravida_born[baby.sim_id] = fetus
    return baby


def _apply_inherited_loots(original, interaction, sim_infos, tracker):
    """What a baby inherits, such as being an occult, depends on its own father."""
    born = getattr(tracker, 'gravida_born', {})
    extras = [s for s in sim_infos if s.sim_id in born and born[s.sim_id].extra]
    original(interaction, [s for s in sim_infos if s not in extras], tracker)
    for sim_info in extras:
        with _fathered_by(tracker, born[sim_info.sim_id]):
            original(interaction, [sim_info], tracker)


def _forget(tracker):
    tracker.gravida_ledger = None
    tracker.gravida_born = {}


def _save(original, tracker):
    data = original(tracker)
    try:
        ledger = getattr(tracker, 'gravida_ledger', None)
        if ledger is not None and tracker.is_pregnant and len(data.parent_ids) == 2:
            # The game only ever reads the first two, with or without the mod.
            data.parent_ids.extend(ledger.to_numbers())
    except Exception:
        logger.exception('Could not save the ledger')
    return data


def _load(original, tracker, data):
    original(tracker, data)
    tracker.gravida_ledger = Ledger.from_numbers(tracker._parent_ids[2:])
    del tracker._parent_ids[2:]


def _start_ledger(tracker):
    get_ledger(tracker._sim_info)


_meals = {}  # Sim id: [(hour, kinds)]. Not saved: a meal only counts for hours.


def _food_names(food):
    names = [type(food).__name__]
    process = food.get_crafting_process() if hasattr(food, 'get_crafting_process') else None
    recipe = process.get_order_or_recipe() if process is not None else None
    if recipe is not None:
        names.append(recipe.__name__)
    return names


def _after_eating(interaction):
    sim, food = interaction.sim, interaction.target
    sim_info = getattr(sim, 'sim_info', None)
    if sim_info is None or not sim_info.is_pregnant or not _is_covered(sim_info):
        return
    if food is None or not hasattr(food, 'has_component'):
        return
    if food.has_component(CONSUMABLE_COMPONENT):
        ate(sim_info, _food_names(food))


def ate(sim_info, names):
    kinds = kinds_of_food(names)
    if kinds:
        _meals.setdefault(sim_info.sim_id, []).append((now(), kinds))


def _recent_foods(sim_info):
    # Another save can be earlier than the meal, so compare both ways.
    recent = [meal for meal in _meals.get(sim_info.sim_id, ())
              if 0 <= now() - meal[0] < MEAL_HOURS]
    _meals[sim_info.sim_id] = recent
    return {kind for _, kinds in recent for kind in kinds}


def _places(sim_info):
    """What the world around her offers."""
    sim, clock = sim_info.get_sim_instance(), services.time_service()
    if sim is None:
        return
    if clock.is_in_sunlight(sim):
        yield 'sunlight'
    if sim.is_outside and not clock.is_day_time():
        yield 'night sky'
        if services.lunar_cycle_service().current_phase == LunarPhaseType.FULL_MOON:
            yield 'full moon'
    # Wading is enough, and pools do not count as depth.
    position, level = sim.position, sim.location.level
    if (get_water_depth(position.x, position.z, level) > 0
            or sim.should_be_swimming_at_position(position, level)):
        yield 'water'


def care_conditions(sim_info):
    """The set of kinds the mother is going through now."""
    buffs = [buff.__name__ for buff in sim_info.Buffs.get_active_buff_types()]
    return conditions(buffs, _recent_foods(sim_info), _places(sim_info))


def _occult_names(fetus):
    return [kind.name for kind in OccultType if (fetus.occult or 0) & kind]


def update_care(sim_info):
    """Let the time since the last call change the babies. Call it hourly."""
    ledger = get_ledger(sim_info)
    if ledger is None:
        return
    age = gestational_age(sim_info)
    # Not saved: after loading, counting starts again from the current age.
    before, ledger.cared_until = getattr(ledger, 'cared_until', age), age
    if age > before:
        found = care_conditions(sim_info)
        for fetus in ledger.fetuses:
            fetus.care(change(found, age - before, _occult_names(fetus)))


def update_belly(sim_info):
    """Returns True when the belly changed."""
    ledger = get_ledger(sim_info)
    # Once the first baby is out, the birth animation hides the belly.
    if ledger is None or sim_info.pregnancy_tracker.gravida_born:
        return False
    belly = ledger.belly()
    if abs((sim_info.pregnancy_progress or 0.0) - belly) < 0.005:
        return False
    sim_info.pregnancy_progress = belly
    return True


# The game stops bellies at 1.0, but draws larger ones correctly.
pregnancy_client_mixin.clamp = lambda low, value, high: min(max(value, low), MAX_BELLY)

# Used by _roll, which must not add extras to its own single baby.
_create_offspring_data = PregnancyTracker.create_offspring_data
replace(PregnancyTracker, 'create_offspring_data', _create_with_extras)
replace(PregnancyTracker, 'create_sim_info', _create_sim_info)
run_after(PregnancyTracker, 'start_pregnancy', _start_ledger)
replace(PregnancyTracker, 'save', _save)
replace(PregnancyTracker, 'load', _load)
run_after(PregnancyTracker, '_clear_pregnancy_data', _forget)
replace(DeliverBabySuperInteraction, '_apply_inherited_loots', _apply_inherited_loots)
run_after(SuperInteraction, '_post_perform', _after_eating)
