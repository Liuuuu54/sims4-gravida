"""What the mother feels of her babies, instead of a panel.

The moods are tuned in Gravida_Tuning.package; without it nothing is shown.
"""
import services
from protocolbuffers.Localization_pb2 import LocalizedString
from sims4.resources import Types

from gravida.ids import fnv64, text_key

TYPES = ('human', 'vampire', 'werewolf', 'mermaid', 'witch', 'alien', 'fairy')
MOODS = tuple('{}_{}'.format(who, side) for who in TYPES for side in ('care', 'harm')) + (
    'near_loss', 'near_labor', 'overdue', 'tight', 'tight_strong',
    'press_bladder', 'press_back', 'press_stomach', 'press_many',
    'vampire_need', 'vampire_gift', 'vampire_toll', 'werewolf_need', 'werewolf_gift',
    'alien_need', 'alien_gift', 'alien_toll',
    'fairy_need', 'fairy_gloom', 'fairy_gift', 'fairy_toll',
    'mermaid_need', 'mermaid_gift', 'mermaid_toll', 'witch_need',
    'ghost_gift', 'ghost_toll')
# These fade by themselves.
PASSING = ('grief', 'chest', 'hips', 'kicks', 'kicks_strong', 'kicks_weak', 'kicks_many', 'soothed', 'nudged', 'nudge_stuck',
           'werewolf_rage', 'fairy_overflow', 'witch_help', 'witch_burst',
           'mermaid_song', 'mermaid_shriek')  # the last two are for the people around her
_reasons = {}  # (Sim id, mood): what it says it comes from


def mood_buff(name):
    return services.get_instance_manager(Types.BUFF).get(fnv64('Gravida_Mood_' + name))


def _reason(name):
    """The '(From ...)' line."""
    text = LocalizedString()
    text.hash = text_key('from_' + name.replace(' ', '_'))
    return text


def show(sim_info, reasons=None, among=MOODS):
    """Show exactly these moods, given as {name: where it comes from}, and leave alone what is not among them.

    The game does not save them, so none can stay behind.
    """
    reasons = reasons or {}
    for name in among:
        buff = mood_buff(name)
        if buff is None:
            continue
        reason, key = reasons.get(name), (sim_info.sim_id, name)
        if not sim_info.has_buff(buff):
            if reason is not None:
                sim_info.add_buff(buff, buff_reason=_reason(reason))
        elif reason is None:
            sim_info.remove_buff_by_type(buff)
        elif _reasons.get(key) != reason:
            sim_info.set_buff_reason(buff, _reason(reason), use_replacement=False)
        _reasons[key] = reason


# One ends the other.
OPPOSITES = {'mermaid_song': 'mermaid_shriek', 'mermaid_shriek': 'mermaid_song',
             'nudged': 'nudge_stuck', 'nudge_stuck': 'nudged'}


def feel(sim_info, name, reason=None):
    """Start one of the passing moods."""
    opposite = mood_buff(OPPOSITES[name]) if name in OPPOSITES else None
    if opposite is not None and sim_info.has_buff(opposite):
        sim_info.remove_buff_by_type(opposite)
    buff = mood_buff(name)
    if buff is not None:
        # add_buff alone would skip its timer.
        sim_info.add_buff_from_op(buff, buff_reason=_reason(reason or name))
