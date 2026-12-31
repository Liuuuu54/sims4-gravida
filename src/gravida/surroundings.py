"""What the mother carries and who is around her, for babies who care."""
import random

import services
from sims.sim_info_types import Age
from sims4.resources import Types

# From Crystal Creations, where only cut gemstones and jewelry hold a charge.
CHARGE = 351241  # commodity_Object_CrystalCharge
NITELITE = 352858  # crystalType_Nitelite: alien energy, it lasts twice as long
STONES = ('collectible_crystal', 'collectible_metal')  # good enough without that pack
NEAR = 8  # meters
BROKENNESS, DIRTINESS = 16633, 16575  # both are at their highest when all is well
BROKEN, IS_BROKEN = 15079, 15080  # the state, and its value when something is broken
UNBREAKABLE = 16683  # statistic_Object_Upgrade_GenericLockBrokenness
DIRTY = 0
SCARED = 'mood_scared'
# Ghosts the game itself does not count as dead. For a while: River Styx, WooHoo with a
# ghost, the seance table, an event. For good: Guidry, Temperance, an urban myth, a potion.
OTHER_GHOSTS = (405534, 422546, 255360, 385224, 252849, 256353, 284363, 214409)
CREATIVE_MOODS = ('inspired', 'imaginative', 'focused')
STRONG = 1  # how intense a mood must be, 0 is the weakest
GOOD_MOODS = ('happy', 'confident', 'energized', 'flirty', 'focused', 'inspired', 'imaginative',
              'playful')
BAD_MOODS = ('angry', 'bored', 'dazed', 'embarrassed', 'sad', 'scared', 'stressed', 'tense',
             'uncomfortable')


def _name(obj):
    return type(obj).__name__.lower()


def _charge(obj, tuning):
    stat = obj.get_stat_instance(tuning)
    return None if stat is None or stat.get_value() <= stat.min_value + 1 else stat


def _is_nitelite(obj):
    value = services.get_instance_manager(Types.OBJECT_STATE).get(NITELITE)
    states = obj.state_component
    return value is not None and states is not None and states.state_value_active(value)


def crystals(sim_info):
    """Pairs of each useful stone she carries and its charge, None if they have none."""
    sim = sim_info.get_sim_instance()
    if sim is None:
        return []
    tuning = services.get_instance_manager(Types.STATISTIC).get(CHARGE)
    if tuning is None:
        return [(obj, None) for obj in sim.inventory_component if _name(obj).startswith(
            tuple('object_' + stone for stone in STONES))]
    pairs = ((obj, _charge(obj, tuning)) for obj in sim.inventory_component)
    return [(obj, stat) for obj, stat in pairs if stat is not None]


def has_nitelite(sim_info):
    """A charged one, or any stone without that pack."""
    return any(stat is None or _is_nitelite(obj) for obj, stat in crystals(sim_info))


def carries(sim_info, name):
    """Whether something whose name starts like this is in the Sim's inventory."""
    sim = sim_info.get_sim_instance()
    return sim is not None and any(_name(obj).startswith(name) for obj in sim.inventory_component)


def drain(sim_info, amount):
    """Take charge from one stone, the best kind and then the fullest first."""
    if not amount:
        return
    charged = [(_is_nitelite(obj), stat.get_value(), stat)
               for obj, stat in crystals(sim_info) if stat is not None]
    if charged:
        is_best, _, stat = max(charged, key=lambda each: each[:2])
        stat.add_value(-amount * (0.5 if is_best else 1))


def _mood_name(sim_info, own_moods=False):
    mood = sim_info.get_mood()
    if mood is None:
        return None
    if own_moods and not any(buff.mood_type is mood and not buff.__name__.startswith('Gravida')
                             for buff in sim_info.Buffs.get_active_buff_types()):
        return None  # only what the pregnancy itself makes her feel
    return mood.__name__.lower().replace('mood_', '')


def _feeling(sim_info, own_moods=False):
    """'joy' or 'gloom' when a mood is strong."""
    if sim_info.get_mood_intensity() < STRONG:
        return None
    name = _mood_name(sim_info, own_moods)
    return 'joy' if name in GOOD_MOODS else 'gloom' if name in BAD_MOODS else None


def _distance(sim, thing):
    return (thing.position - sim.position).magnitude()


def people_near(sim_info):
    """Everyone else within a few steps."""
    sim = sim_info.get_sim_instance()
    if sim is None:
        return []
    return [other.sim_info for other in services.sim_info_manager().instanced_sims_gen()
            if other is not sim and other.sim_info.is_human and _distance(sim, other) <= NEAR]


def listeners(sim_info):
    """Who can hear a song: people old enough for ordinary moods."""
    return [other for other in people_near(sim_info) if other.age >= Age.CHILD]


def feelings(sim_info):
    """The strong feelings of the mother and of everyone near her, and if she is creative."""
    found = {_feeling(sim_info, own_moods=True)}
    found.update(_feeling(other) for other in people_near(sim_info))
    if _mood_name(sim_info, own_moods=True) in CREATIVE_MOODS:
        found.add('creating')
    return found - {None}


def is_ghost(sim_info):
    """Dead, or a ghost for now."""
    return sim_info.is_ghost or any(
        trait.guid64 in OTHER_GHOSTS for trait in sim_info.trait_tracker)


def calm(sim_info):
    """Take away her frights. Those without a timer have a cause that is still there."""
    frights = [buff for buff in sim_info.Buffs.get_active_buff_types()
               if buff.commodity is not None and buff.mood_type is not None
               and buff.mood_type.__name__.lower() == SCARED]
    for buff in frights:
        sim_info.remove_buff_by_type(buff)
    return bool(frights)


def _things_near(sim_info):
    """Objects of the household within a few steps, when she is at home."""
    sim, zone = sim_info.get_sim_instance(), services.current_zone()
    if sim is None or sim_info.household.home_zone_id != zone.id:
        return
    for thing in services.object_manager().get_all():
        if (not thing.is_sim and thing.is_on_active_lot() and not thing.is_hidden()
                and _distance(sim, thing) <= NEAR):
            yield thing


def _stat(thing, guid):
    tuning = services.get_instance_manager(Types.STATISTIC).get(guid)
    return thing.get_stat_instance(tuning) if thing.statistic_component is not None else None


def _is_broken(thing):
    """None when it is not a thing that breaks."""
    manager, states = services.get_instance_manager(Types.OBJECT_STATE), thing.state_component
    if states is None or not states.has_state(manager.get(BROKEN)):
        return None
    return states.state_value_active(manager.get(IS_BROKEN))


def mend(sim_info):
    """Repair something near her, or else clean something. False when all is well."""
    broken, dirty = [], []
    for thing in _things_near(sim_info):
        wear, dirt = _stat(thing, BROKENNESS), _stat(thing, DIRTINESS)
        if wear is not None and _is_broken(thing):
            broken.append(wear)
        elif dirt is not None and dirt.get_value() < DIRTY:
            dirty.append(dirt)
    if not broken and not dirty:
        return False
    stat = random.choice(broken or dirty)
    stat.set_value(stat.max_value)
    return True


def flicker(sim_info):
    """Switch one lamp near her on or off. False when there is none that works."""
    lamps = []
    for thing in _things_near(sim_info):
        lamp = thing.lighting_component
        # Leave out what the game calls lit by hand.
        if (lamp is not None and not lamp.is_power_off()
                and not thing.has_tag(lamp.MANUAL_LIGHT_TAG)):
            lamps.append(lamp)
    if not lamps:
        return False
    lamp = random.choice(lamps)
    lamp.set_light_dimmer_value(0 if lamp.get_light_dimmer_value() else 1)
    return True


def break_something(sim_info):
    """Break one thing near her that nobody is using. False when there is none."""
    whole = []
    for thing in _things_near(sim_info):
        wear, lock = _stat(thing, BROKENNESS), _stat(thing, UNBREAKABLE)
        if (wear is not None and _is_broken(thing) is False and not thing.in_use
                and (lock is None or lock.get_value() <= 0)):
            whole.append(wear)
    if not whole:
        return False
    stat = random.choice(whole)
    stat.set_value(stat.min_value)
    return True
