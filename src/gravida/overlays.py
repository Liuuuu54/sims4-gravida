"""Plays what the babies do on her belly, on top of whatever she is doing.

The game shows moods on faces the same way. The clips are in Gravida_Tuning.package, and
their masks leave everything but the belly bones alone.
"""
import alarms
import clock
import services
import sims4.log
from animation.animation_interaction import AnimationInteraction
from animation.animation_overlay import AnimationOverlay
from animation.arb import Arb
from animation.arb_element import distribute_arb_element
from sims.occult.occult_enums import OccultType
from sims4.resources import Types

from gravida import settings
from gravida.ids import fnv64
from gravida.stir_data import seconds, strength

logger = sims4.log.Logger('Gravida')
_overlays = {}  # Sim id: (Sim, overlay); each new one would listen to her postures for good
_endings = {}  # Sim id: the alarm that ends it


class _Owner:
    pass


_owner = _Owner()


def play(sim_info, stir, moving):
    """moving: the babies that do it. Returns whether it was started."""
    try:
        return _play(sim_info, stir, moving)
    except Exception:  # only for show, so never let it stop anything else
        logger.exception('Could not play {}', stir)
        return False


def _play(sim_info, stir, moving):
    sim, size = sim_info.get_sim_instance(), strength(moving, settings.get('belly_movement'))
    if sim is None or size is None:
        return False
    # The usual track is the one a fairy needs for her wings.
    winged = '_winged' if sim_info.occult_types & OccultType.FAIRY else ''
    element = services.get_instance_manager(Types.ANIMATION).get(
        fnv64('Gravida_Animation_stir_' + stir + size + winged))
    if element is None:
        return False
    stop(sim_info)
    known, overlay = _overlays.get(sim_info.sim_id, (None, None))
    if known is not sim:
        overlay = AnimationOverlay(sim, _overlay_animation=element)
        _overlays[sim_info.sim_id] = sim, overlay
    overlay.start_overlay(AnimationInteraction)

    def setup(asm):
        asm.set_current_state('entry')
        asm.set_actor_parameter('x', sim, 'mood', 'happy')  # the machine asks for one
        return True

    animation = element(overlay._overlay_interaction, setup_asm_additional=setup, enable_auto_exit=False)
    asm = animation.get_asm()
    if asm is None:
        return False
    arb = Arb()
    animation.append_to_arb(asm, arb)
    distribute_arb_element(arb, master=sim)
    _endings[sim_info.sim_id] = alarms.add_alarm_real_time(
        _owner, clock.interval_in_real_seconds(seconds(stir)), lambda _: _end(sim_info, animation, asm))
    return True


def _end(sim_info, animation, asm):
    """Let go of the belly, or the bounce of her steps would stay hidden under the last frame."""
    try:
        arb = Arb()
        animation.append_exit_to_arb(asm, arb)
        distribute_arb_element(arb, master=sim_info.get_sim_instance())
    except Exception:
        logger.exception('Could not end a movement')
    stop(sim_info)


def stop(sim_info):
    ending = _endings.pop(sim_info.sim_id, None)
    if ending is not None:
        ending.cancel()
    _, overlay = _overlays.get(sim_info.sim_id, (None, None))
    if overlay is not None:
        overlay.stop_overlay()


def forget_all():
    """Another household: those Sims are gone."""
    for ending in _endings.values():
        ending.cancel()
    _endings.clear()
    _overlays.clear()
