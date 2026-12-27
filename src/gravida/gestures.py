"""Short animations for what the mother feels. They only play when she is free.

They are the game's own, played through mixers in Gravida_Tuning.package.
"""
import random

import services
import sims4.common
import sims4.log
from interactions.aop import AffordanceObjectPair
from interactions.context import InteractionContext
from interactions.priority import Priority
from sims4.resources import Types

from gravida.gesture_data import GESTURES, choices
from gravida.ids import fnv64

logger = sims4.log.Logger('Gravida')


def _has_pack(name):
    return name is None or sims4.common.is_available_pack(getattr(sims4.common.Pack, name))


def _posture(sim):
    """'stand' or 'sit' when nothing else is going on, or None."""
    posture = sim.posture
    name = posture.posture_type.__name__.lower()
    kind = next((k for k in ('stand', 'sit') if name in (k, 'posture_' + k)), None)
    if kind is None or sim.is_moving or posture.source_interaction is None:
        return None
    if any(target is not None for target in sim.posture_state.carry_targets):
        return None
    busy = [i for i in sim.si_state if i is not posture.source_interaction]
    # The game always queues hidden idles, like the pregnant back rub. They don't count.
    waiting = [i for i in sim.queue if i.is_super and i.visible]
    return None if busy or waiting else kind


def play(sim_info, feeling):
    """Returns the name of the gesture that was started, or None."""
    try:
        return _play(sim_info, feeling)
    except Exception:  # only for show, so never let it stop anything else
        logger.exception('Could not play {}', feeling)
        return None


def _play(sim_info, feeling):
    sim = sim_info.get_sim_instance()
    kind = _posture(sim) if sim is not None else None
    if kind is None:
        return None
    names = choices(feeling, kind == 'sit', _has_pack)
    if not names:
        return None
    name = random.choice(names)
    mixer = services.get_instance_manager(Types.INTERACTION).get(
        fnv64('Gravida_Gesture_' + name))
    if mixer is None:
        return None
    source = sim.posture.source_interaction
    context = InteractionContext(sim, InteractionContext.SOURCE_SCRIPT, Priority.High)
    result = AffordanceObjectPair(mixer, sim, source.affordance, source).test_and_execute(context)
    return name if result else None
