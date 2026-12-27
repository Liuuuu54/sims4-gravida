"""What the mother feels of her babies, instead of a panel.

The moods are tuned in Gravida_Tuning.package; without it nothing is shown.
"""
import services
from sims4.resources import Types

from gravida.ids import fnv64

TYPES = ('human', 'vampire', 'werewolf', 'mermaid', 'witch', 'alien', 'fairy')
MOODS = tuple('{}_{}'.format(who, side) for who in TYPES for side in ('care', 'harm')) + (
    'near_loss', 'near_labor', 'overdue')
PASSING = ('grief', 'chest', 'hips')  # these fade by themselves


def mood_buff(name):
    return services.get_instance_manager(Types.BUFF).get(fnv64('Gravida_Mood_' + name))


def show(sim_info, names=()):
    """Show exactly these moods. The game does not save them, so none can stay behind."""
    for name in MOODS:
        buff = mood_buff(name)
        if buff is None or sim_info.has_buff(buff) == (name in names):
            continue
        if name in names:
            sim_info.add_buff(buff)
        else:
            sim_info.remove_buff_by_type(buff)


def feel(sim_info, name):
    """Start one of the passing moods."""
    buff = mood_buff(name)
    if buff is not None:
        sim_info.add_buff_from_op(buff)  # add_buff alone would skip its timer
