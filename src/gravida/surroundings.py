"""What the mother carries and who is around her, for babies who care."""
import services
from sims4.resources import Types

# From Crystal Creations, where only cut gemstones and jewelry hold a charge.
CHARGE = 351241  # commodity_Object_CrystalCharge
NITELITE = 352858  # crystalType_Nitelite: alien energy, it lasts twice as long
STONES = ('collectible_crystal', 'collectible_metal')  # good enough without that pack
NEAR = 8  # meters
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


def drain(sim_info, amount):
    """Take charge from one stone, the best kind and then the fullest first."""
    if not amount:
        return
    charged = [(_is_nitelite(obj), stat.get_value(), stat)
               for obj, stat in crystals(sim_info) if stat is not None]
    if charged:
        is_best, _, stat = max(charged, key=lambda each: each[:2])
        stat.add_value(-amount * (0.5 if is_best else 1))


def _feeling(sim_info, own_moods=False):
    """'joy' or 'gloom' when a mood is strong."""
    mood = sim_info.get_mood()
    if mood is None or sim_info.get_mood_intensity() < STRONG:
        return None
    if own_moods and not any(buff.mood_type is mood and not buff.__name__.startswith('Gravida')
                             for buff in sim_info.Buffs.get_active_buff_types()):
        return None  # only what the pregnancy itself makes her feel
    name = mood.__name__.lower().replace('mood_', '')
    return 'joy' if name in GOOD_MOODS else 'gloom' if name in BAD_MOODS else None


def feelings(sim_info):
    """The strong feelings of the mother and of everyone near her."""
    found = {_feeling(sim_info, own_moods=True)}
    sim = sim_info.get_sim_instance()
    if sim is not None:
        for other in services.sim_info_manager().instanced_sims_gen():
            if (other is not sim and other.sim_info.is_human
                    and (other.position - sim.position).magnitude() <= NEAR):
                found.add(_feeling(other.sim_info))
    return found - {None}
