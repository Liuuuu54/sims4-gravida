"""Move the chest and hips of pregnant Sims, and back again after birth."""
from functools import wraps

import alarms
import clock
import services
import sims4.log
from protocolbuffers import PersistenceBlobs_pb2
from sims.sim_info_base_wrapper import SimInfoBaseWrapper
from sims.sim_info_types import Age
from zone import Zone

from gravida.body import CHEST, HIPS, next_amounts

logger = sims4.log.Logger('Gravida')
OURS = (CHEST, HIPS)
last_result = 'has not run'


class _Owner:
    """Alarms need an owner that stays alive."""


_owner = _Owner()
_alarm = None


def _read(sim_info):
    data = PersistenceBlobs_pb2.BlobSimFacialCustomizationData()
    data.MergeFromString(sim_info.facial_attributes or b'')
    return data


def get_amounts(sim_info):
    return {m.key: round(m.amount, 2) for m in _read(sim_info).body_modifiers if m.key in OURS}


def set_amounts(sim_info, amounts):
    """Replace our sliders and leave the Sim's own ones alone."""
    data = _read(sim_info)
    kept = [m for m in data.body_modifiers if m.key not in OURS]
    ours = PersistenceBlobs_pb2.BlobSimFacialCustomizationData()
    for key, amount in amounts.items():
        if amount > 0:
            modifier = ours.body_modifiers.add()
            modifier.key, modifier.amount = key, amount
    kept.extend(ours.body_modifiers)
    # Clearing the field empties the messages in it, so copy them first.
    copies = [m.SerializeToString() for m in kept]
    data.ClearField('body_modifiers')
    for copy in copies:
        data.body_modifiers.add().MergeFromString(copy)
    sim_info.facial_attributes = data.SerializeToString()
    # The game caches bodies by their sliders and forgets the belly: going back
    # to amounts used before would bring back the belly she had then. Sending
    # the belly again, even unchanged, redraws her.
    sim_info.pregnancy_progress = sim_info.pregnancy_progress


def gestational_age(sim_info):
    """0 to 1, or None when the Sim is not pregnant."""
    if not sim_info.is_pregnant:
        return None
    commodity = sim_info.pregnancy_tracker.PREGNANCY_COMMODITY_MAP.get(sim_info.species)
    tracker = sim_info.get_tracker(commodity) if commodity is not None else None
    stat = tracker.get_statistic(commodity) if tracker is not None else None
    return stat.get_value() / stat.max_value if stat is not None else 0.0


def _has_sliders(sim_info):
    # The hips are only made for female bodies. The base game has no teen pregnancy.
    return sim_info.is_human and sim_info.is_female and sim_info.age >= Age.YOUNGADULT


def update(sim_info, hour):
    """Returns True when the Sim's body changed."""
    current = get_amounts(sim_info)
    age = gestational_age(sim_info) if _has_sliders(sim_info) else None
    if age is None and not current:
        return False
    amounts = {k: v for k, v in next_amounts(current, age, hour).items() if v > 0}
    if amounts == current:
        return False
    set_amounts(sim_info, amounts)
    return True


def _update_all(_=None):
    global last_result
    hour = int(services.time_service().sim_now.absolute_hours())
    changed, failures = 0, []
    for sim in list(services.sim_info_manager().instanced_sims_gen()):
        try:
            changed += update(sim.sim_info, hour)
        except Exception as error:
            failures.append(repr(error))
            logger.exception('Could not update a body')
    last_result = 'hour {}, {} changed, {} failures {}'.format(
        hour, changed, len(failures), failures[:1] or '')


def _wrap(cls, name, after):
    """Run after(self) once the original method is done, never breaking it."""
    original = getattr(cls, name)

    @wraps(original)
    def wrapper(self, *args, **kwargs):
        result = original(self, *args, **kwargs)
        try:
            after(self)
        except Exception:
            logger.exception('Failed after {}', name)
        return result
    setattr(cls, name, wrapper)


def _start(_zone):
    global _alarm
    if _alarm is not None:
        _alarm.cancel()
    _alarm = alarms.add_alarm(_owner, clock.interval_in_sim_hours(1), _update_all, repeating=True)
    _update_all()


def _forget_inherited(sim_info):
    """Babies take after their mother's body, but not after her pregnancy."""
    if get_amounts(sim_info):
        set_amounts(sim_info, {})


_wrap(Zone, 'on_loading_screen_animation_finished', _start)
_wrap(SimInfoBaseWrapper, 'apply_genetics', _forget_inherited)
