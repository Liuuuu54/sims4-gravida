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
from objects.components.types import CONSUMABLE_COMPONENT
from sims.occult.occult_enums import OccultType
from sims.occult.occult_tracker import OccultTracker
from sims.pregnancy import pregnancy_client_mixin
from sims.pregnancy.pregnancy_enums import PregnancyOrigin
from sims.pregnancy.pregnancy_tracker import PregnancyTracker
from sims.sim_info_mixin import HasSimInfoBasicMixin
from sims.sim_info_types import Age, Gender
from sims.sim_spawner import SimSpawner
from sims4.math import MAX_UINT32
from sims4.resources import Types
from terrain import get_water_depth

from gravida import (drains, gestures, moods, needs, overlays, position, settings, surroundings,
                     womb)
from gravida.birth import (early_labor_chance, holds_labor, is_stillborn, loss_chance,
                           nears_early_labor, nears_loss, outcome)
from gravida.bloodlines import GREATER_WOLF
from gravida.care import change, conditions, felt, kinds_of_food
from gravida.care_data import DAIRY_HOURS, MEAL_HOURS
from gravida.gesture_data import reaction
from gravida.hooks import replace, run_after
from gravida.ledger import MAX_BELLY, Ledger
from gravida.marks import birth_trait, dormant_type
from gravida.milk import is_nursing
from gravida.natures import CRAVING_HOURS, DORMANT_MOTHER, HELP_COST, live_hour
from gravida.sensations import (contraction, contraction_harm, contraction_mood, haunts,
                                moon_stirs, movement, movement_chance, ran_too_far, still_felt,
                                strain)

logger = sims4.log.Logger('Gravida')
LABOR_BEGINS, LABOR = 0.97, 0.975  # of the game's pregnancy
TERM_HOURS = 72  # only used to date pregnancies that began without the mod


def _is_covered(sim_info):
    return sim_info.is_human and sim_info.age >= Age.YOUNGADULT


def now():
    return services.time_service().sim_now.absolute_hours()


def _game_pregnancy(sim_info):
    """The game's own measure of the pregnancy, or None."""
    commodity = sim_info.pregnancy_tracker.PREGNANCY_COMMODITY_MAP.get(sim_info.species)
    tracker = sim_info.get_tracker(commodity) if commodity is not None else None
    return tracker.get_statistic(commodity) if tracker is not None else None


def gestational_age(sim_info):
    """0 to 1, or None when the Sim is not pregnant."""
    if not sim_info.is_pregnant:
        return None
    stat = _game_pregnancy(sim_info)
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
    age = gestational_age(sim_info) or 0.0
    if ledger.overdue is None:
        ledger.overdue = 0.0 if ledger.in_labor else max(ledger.oldest_age - age, 0.0)
    ledger.grow_to(age + ledger.overdue)
    settling = ledger.unsettled()
    # MC Command Center picks a new seed after every conception.
    if settling or ledger.is_outdated(tracker._seed):
        _sync(tracker)
        for fetus in settling:
            fetus.sex_settled = True
    return ledger


def _is_haunted(*parents):
    return any(parent is not None and surroundings.is_ghost(parent) for parent in parents)


def conceive(mother, father, origin=PregnancyOrigin.DEFAULT, identical=1):
    """Add a conception to an existing pregnancy. Returns the new fetuses."""
    if not _is_covered(father) or not father.incest_prevention_test(mother):
        return []
    ledger = get_ledger(mother)
    if ledger is None:
        return []
    reserved = mother.pregnancy_tracker.offspring_count
    room = mother.household.free_slot_count + reserved - len(ledger.living)
    if room < identical:
        return []
    seed = random.randint(1, MAX_UINT32)
    added = ledger.add(now(), father.sim_id, seed, False, identical=identical,
                       origin=int(origin), haunted=_is_haunted(mother, father))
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
    if any(trait.guid64 == GREATER_WOLF for trait in data.traits):
        fetus.occult |= int(OccultType.WEREWOLF)  # it makes the baby one at birth
    fetus.set_sex(data.gender == Gender.MALE)
    gender = Gender.MALE if fetus.is_male else Gender.FEMALE
    if data.gender != gender:
        data.gender = gender
        data.last_name = SimSpawner.get_last_name(data.last_name, gender, data.species)


def _is_born(fetus):
    """Lost and stillborn babies stay in the ledger but never become Sims."""
    return not fetus.lost and not (settings.get('pregnancy_loss') and is_stillborn(fetus))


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
        free = tracker._sim_info.household.free_slot_count
        room = free + len(first)
        babies = []
        fetuses = ledger.sync_first(
            [(data.genetics, data.gender == Gender.MALE) for data in first],
            tracker.get_partner_id(),
            now() - (gestational_age(tracker._sim_info) or 0.0) * TERM_HOURS,
            tracker._seed, is_full=free <= 0, haunted=_is_haunted(
                tracker._sim_info, services.sim_info_manager().get(tracker.get_partner_id())))
        for data, fetus in zip(first, fetuses):
            _attach(ledger, data, fetus)
            if _is_born(fetus):
                babies.append(data)
        extras = [f for f in ledger.fetuses if f.extra and _is_born(f)]
        for fetus in extras[:max(room - len(babies), 0)]:
            for data in _roll(tracker, fetus):
                _attach(ledger, data, fetus)
                babies.append(data)
        tracker._offspring_data = babies or first  # the game needs at least one
    except Exception:
        tracker._offspring_data = first
        logger.exception('Could not add the extra babies')


def _mark(baby, fetus):
    mark = outcome(fetus, settings.get('premature_births'))
    trait = birth_trait(mark) if mark else None
    if trait is not None:
        baby.add_trait(trait)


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
    try:
        _mark(baby, fetus)
        if len(tracker.gravida_born) == 1 and any(
                not f.lost and not _is_born(f) for f in tracker.gravida_ledger.fetuses):
            moods.feel(tracker._sim_info, 'grief')
    except Exception:
        logger.exception('Could not finish the birth')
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
    drains.clear(tracker._sim_info)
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


_meals = {}  # Sim id: [(hour, kinds, food id)]. Not saved: a meal only counts for hours.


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
    if sim_info is None or not _is_covered(sim_info):
        return
    if (not sim_info.is_pregnant and not is_nursing(sim_info)
            and dormant_type(sim_info) != 'VAMPIRE'):
        return
    if food is None or not hasattr(food, 'has_component'):
        return
    if food.has_component(CONSUMABLE_COMPONENT):
        ate(sim_info, _food_names(food), food.id)


def ate(sim_info, names, food_id=None):
    _remember(sim_info, kinds_of_food(names), food_id)


def _remember(sim_info, kinds, food_id=None):
    if kinds:
        # Every bite or sip gets here, so the same food replaces itself.
        recent = [meal for meal in _meals.get(sim_info.sim_id, ())
                  if 0 <= now() - meal[0] < DAIRY_HOURS
                  and (food_id is None or meal[2] != food_id)]
        _meals[sim_info.sim_id] = recent + [(now(), kinds, food_id)]


def _meals_since(sim_info, hours):
    # Another save can be earlier than the meal, so compare both ways.
    return [kinds for hour, kinds, _ in _meals.get(sim_info.sim_id, ())
            if 0 <= now() - hour < hours]


def _recent_foods(sim_info, hours=MEAL_HOURS):
    return {kind for kinds in _meals_since(sim_info, hours) for kind in kinds}


def dairy_meals(sim_info):
    """How many dairy meals she had in the last day."""
    return sum('dairy' in kinds for kinds in _meals_since(sim_info, DAIRY_HOURS))


def _moon():
    """Tonight's phase, such as 'new moon'."""
    phase = services.lunar_cycle_service().current_phase
    return getattr(phase, 'name', '').lower().replace('_', ' ')


def _places(sim_info):
    """What the world around her offers."""
    sim, clock = sim_info.get_sim_instance(), services.time_service()
    if sim is None:
        return
    if clock.is_in_sunlight(sim):
        yield 'sunlight'
    if sim.is_outside and not clock.is_day_time():
        yield 'night sky'
        yield _moon()
    # Wading is enough, and pools do not count as depth.
    position, level = sim.position, sim.location.level
    if (get_water_depth(position.x, position.z, level) > 0
            or sim.should_be_swimming_at_position(position, level)):
        yield 'water'


def care_conditions(sim_info):
    """The set of kinds the mother is going through now."""
    buffs = [buff.__name__ for buff in sim_info.Buffs.get_active_buff_types()]
    found = conditions(buffs, _recent_foods(sim_info), _places(sim_info))
    if surroundings.crystals(sim_info):
        found.add('crystals')
    ledger = getattr(sim_info.pregnancy_tracker, 'gravida_ledger', None)
    if ledger is not None and ran_too_far(ledger.ran, ledger.oldest_age):
        found.add('running')
    return found | surroundings.feelings(sim_info)


def occult_names(fetus):
    return [kind.name for kind in OccultType if (fetus.occult or 0) & kind]


def in_labor(sim_info, ledger):
    """Labor that came early, or in its time."""
    return ledger.in_labor or gestational_age(sim_info) >= LABOR_BEGINS


def update_care(sim_info):
    """Let the time since the last call change the babies. Call it hourly."""
    ledger = get_ledger(sim_info)
    if ledger is None:
        drains.clear(sim_info)
        moods.show(sim_info)
        return
    age = gestational_age(sim_info)
    # Not saved: after loading, counting starts again from the current age.
    before, ledger.cared_until = getattr(ledger, 'cared_until', age), age
    found = care_conditions(sim_info)
    time_passed = age > before and not ledger.in_labor
    if time_passed:
        _care_and_loss(sim_info, ledger, found, age - before)
        if not sim_info.is_pregnant:
            drains.clear(sim_info)
            moods.show(sim_info)
            return
        if not risk_early_labor(sim_info, early_labor_chance(ledger, age - before)):
            _hold_labor(sim_info, ledger, age, age - before)
            _sensations(sim_info, ledger, found, age, age - before)
        ledger.ran = still_felt(ledger.ran, found)
    laboring = in_labor(sim_info, ledger)
    for fetus in ledger.living:
        womb.place(fetus)
    if time_passed:
        position.an_hour_later(ledger.living)
    drains.update(sim_info, ledger, laboring)
    if laboring:
        moods.show(sim_info)
        return
    names = _moods(ledger, found)
    names.update(_natures(sim_info, ledger, found, time_passed))
    moods.show(sim_info, names)


def _natures(sim_info, ledger, found, time_passed):
    """What the types of her babies do to her. Returns the moods that tell her."""
    if 'joy' in found or 'gloom' in found:
        _remember(sim_info, {'emotions'}, 'emotions')
    if 'water' in found:
        _remember(sim_info, {'splash'}, 'splash')
    mother = [kind.name for kind in OccultType if sim_info.occult_types & kind]
    sleeping = dormant_type(sim_info) if mother in ([], ['HUMAN']) else None
    if sleeping is not None:
        mother.append(DORMANT_MOTHER + sleeping)
    effects = live_hour([(f, occult_names(f)) for f in ledger.living], found,
                        _recent_foods(sim_info, CRAVING_HOURS) | found, mother,
                        not services.time_service().is_day_time(), _moon(), ledger.temper,
                        ledger.gloom, ledger.magic)
    if time_passed:
        ledger.temper, ledger.gloom, ledger.magic = effects.temper, effects.gloom, effects.magic
        surroundings.drain(sim_info, effects.drain)
        _use_magic(sim_info, ledger, effects)
        _be_heard(sim_info, effects.voice)
        if effects.calms:
            surroundings.calm(sim_info)
        if effects.flickers:
            surroundings.flicker(sim_info)
        drains.an_hour(sim_info, ledger)
        for need, amount in drains.settle(sim_info, effects.needs).items():
            needs.change(sim_info, need, amount)
        if effects.rages:
            moods.feel(sim_info, 'werewolf_rage', 'temper')
        if effects.overflows:
            moods.feel(sim_info, 'fairy_overflow', 'gloom')
    return effects.moods


def _use_magic(sim_info, ledger, effects):
    if effects.bursts:
        surroundings.break_something(sim_info)
        moods.feel(sim_info, 'witch_burst', 'full of magic')
    elif random.random() < effects.help_chance and surroundings.mend(sim_info):
        ledger.magic = max(ledger.magic - HELP_COST, 0.0)
        moods.feel(sim_info, 'witch_help')


def _be_heard(sim_info, voice):
    """The song of a mermaid baby, or its shriek, reaches everyone near."""
    if voice:
        for other in surroundings.listeners(sim_info):
            needs.change(other, 'fun', voice)
            moods.feel(other, 'mermaid_song' if voice > 0 else 'mermaid_shriek')


def _care_and_loss(sim_info, ledger, found, step):
    lost = False
    for fetus in ledger.living:
        amount = change(found, step, occult_names(fetus))
        fetus.care(amount)
        if (amount < 0 and settings.get('pregnancy_loss')
                and random.random() < loss_chance(ledger, fetus, step)):
            fetus.lost = lost = True
        fetus.warned = nears_loss(fetus)
    if lost:
        if not ledger.living:
            sim_info.pregnancy_tracker.clear_pregnancy()
        moods.feel(sim_info, 'grief')


def _sensations(sim_info, ledger, found, age, step):
    """Practice contractions, or the babies moving."""
    # Signs of early labor do not stop with rest, so the two never mix.
    if age >= LABOR_BEGINS or _shows_early_labor(ledger):
        ledger.tight = 0
        return
    before = ledger.tight
    ledger.tight = contraction(before, age, found, step, random.random())
    for fetus in ledger.living:
        fetus.care(contraction_harm(ledger.tight, age, step))
    if 'sleep' in found:
        return
    if ledger.tight:
        gestures.play(sim_info, ledger.tight)
    elif before:
        gestures.play(sim_info, 'relief')
    else:
        _feel_movement(sim_info, ledger, step)


def _feel_movement(sim_info, ledger, step):
    phase = _moon()
    is_night = not services.time_service().is_day_time()
    hour = services.time_service().sim_now.hour()
    moving = [f for f in ledger.living if random.random() < movement_chance(
        f, step, occult_names(f), is_night, phase, hour)]
    name = movement(moving)
    if name is not None:
        moon = is_night and any(moon_stirs(occult_names(f), phase) for f in moving)
        moods.feel(sim_info, name, 'chill' if any(haunts(f, hour) for f in moving) else
                   'moon' if moon else 'quiet night' if is_night else 'movement')
        stir = womb.stir(moving, occult=occult_names(moving[0]))
        overlays.play(sim_info, stir, moving)
        drains.kicked(sim_info, moving)
        drains.update(sim_info, ledger)
        # A baby that barely moves worries her: she tries to coax it.
        gestures.play(sim_info, 'soothe' if name == 'kicks_weak' else reaction(stir))


def _shows_early_labor(ledger):
    return settings.get('premature_births') and nears_early_labor(ledger)


def _moods(ledger, found):
    """Her feelings about what she does now, and at most one warning, with their reasons."""
    names = {'{}_{}'.format(*pair): kind for pair, kind in
             felt(found, [occult_names(f) for f in ledger.living]).items()}
    if settings.get('pregnancy_loss') and any(map(nears_loss, ledger.living)):
        names['near_loss'] = 'near_loss'
    elif _shows_early_labor(ledger):
        names['near_labor'] = 'near_labor'
    elif ledger.overdue:
        names['overdue'] = 'overdue'
    pressing = position.mood(ledger.living)
    if pressing is not None:
        names[pressing] = pressing
    tight = contraction_mood(ledger.tight)
    if tight is not None:
        names[tight] = strain(found) or 'tight'
    return names


def _hold_labor(sim_info, ledger, age, step):
    """Keep the game just short of labor while well kept babies grow on."""
    # Act early: she must not reach labor before the next hourly call.
    if not LABOR_BEGINS - 2.5 * step <= age < LABOR_BEGINS or step > 0.1:
        return
    if settings.get('overdue_births') and holds_labor(ledger):
        stat = _game_pregnancy(sim_info)
        stat.set_value(stat.max_value * (age - step))
        ledger.cared_until = age - step
        ledger.overdue += step


def risk_early_labor(sim_info, chance):
    """Returns True when labor starts now."""
    if not settings.get('premature_births') or random.random() >= chance:
        return False
    get_ledger(sim_info).start_early_labor()
    stat = _game_pregnancy(sim_info)
    stat.set_value(stat.max_value * LABOR)
    update_belly(sim_info)  # the game shows a full term belly in labor
    return True


def update_belly(sim_info):
    """Returns True when the belly changed."""
    ledger = get_ledger(sim_info)
    # Once the first baby is out, the birth animation hides the belly.
    if ledger is None or sim_info.pregnancy_tracker.gravida_born:
        return False
    belly = womb.shown(ledger.belly(), len(ledger.living))
    if abs((sim_info.pregnancy_progress or 0.0) - belly) < 0.005:
        return False
    sim_info.pregnancy_progress = belly
    return True


def _game_sets_belly(sim, value):
    """The game sets a new belly whenever a stage begins, which made it jump. Ours stays."""
    try:
        ledger = get_ledger(sim.sim_info)
        if ledger is not None and not sim.sim_info.pregnancy_tracker.gravida_born:
            value = womb.shown(ledger.belly(), len(ledger.living))
    except Exception:
        logger.exception('Could not keep the belly')
    sim.sim_info.pregnancy_progress = value


HasSimInfoBasicMixin.pregnancy_progress = HasSimInfoBasicMixin.pregnancy_progress.setter(_game_sets_belly)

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
