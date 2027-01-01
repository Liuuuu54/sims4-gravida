"""Looks at every pregnant Sim now and then, and lets her babies move."""
import random

import alarms
import clock
import services
import sims4.log
from zone import Zone

from gravida import drains, gestures, overlays, stir_data, womb
from gravida.gesture_data import reaction
from gravida.hooks import run_after
from gravida.pregnancy import get_ledger, in_labor, occult_names
from gravida.shape import update_motion

logger = sims4.log.Logger('Gravida')
_alarm = None


class _Owner:
    pass


_owner = _Owner()


def what_she_does(sim):
    running = [each for each in list(sim.si_state) + [sim.queue.running] if each is not None]
    return stir_data.doing([type(each).__name__ for each in running], sim.is_moving,
                           any(each.is_social for each in running),
                           sim.posture.posture_type.__name__.lower().startswith(('sit', 'sleep', 'bed')))


def look_at(sim_info):
    """Returns the movement, if there was one."""
    sim = sim_info.get_sim_instance()
    ledger = get_ledger(sim_info) if sim is not None and sim_info.is_pregnant else None
    if ledger is None or in_labor(sim_info, ledger) or sim_info.pregnancy_tracker.gravida_born:
        overlays.stop(sim_info)
        return None
    what, is_night = what_she_does(sim), not services.time_service().is_day_time()
    moving = [f for f in ledger.living if random.random() < stir_data.stir_chance(f, what, is_night)]
    if not moving:
        return None
    stir = womb.stir(moving, what, occult=occult_names(moving[0]))
    drains.update(sim_info, ledger)  # it may lie elsewhere now
    drains.show(sim_info, ledger)
    if overlays.play(sim_info, stir, moving):
        update_motion(sim_info)
        # What an occult baby does is rare, and made for two.
        if stir in stir_data.OCCULT_STIRS.values() or random.random() < stir_data.REACTS:
            gestures.play(sim_info, reaction(stir))
    return stir


def _look_around(_=None):
    for sim in list(services.sim_info_manager().instanced_sims_gen()):
        try:
            look_at(sim.sim_info)
        except Exception:
            logger.exception('Could not move a baby')


def _start(_zone):
    global _alarm
    if _alarm is not None:
        _alarm.cancel()
    overlays.forget_all()
    _alarm = alarms.add_alarm(_owner, clock.interval_in_sim_minutes(stir_data.EVERY), _look_around,
                              repeating=True)


run_after(Zone, 'on_loading_screen_animation_finished', _start)
