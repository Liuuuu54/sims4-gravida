"""Move the chest and hips of pregnant Sims, and back again after birth."""
import alarms
import clock
import services
import sims4.log
from protocolbuffers import PersistenceBlobs_pb2
from sims.sim_info_base_wrapper import SimInfoBaseWrapper
from sims.sim_info_types import Age
from zone import Zone

from gravida import moods, settings
from gravida.body import CHEST, HIPS, next_amounts, noticed
from gravida.hooks import run_after
from gravida.marks import outgrow
from gravida.pregnancy import gestational_age, update_belly, update_care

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
    for part in noticed(current, amounts):
        moods.feel(sim_info, part)
    return True


def _update_all(_=None):
    global last_result
    hour = int(services.time_service().sim_now.absolute_hours())
    changed, failures = 0, []
    for sim in list(services.sim_info_manager().instanced_sims_gen()):
        try:
            update_care(sim.sim_info)
            outgrow(sim.sim_info)
            changed += update(sim.sim_info, hour) | update_belly(sim.sim_info)
        except Exception as error:
            failures.append(repr(error))
            logger.exception('Could not update a body')
    last_result = 'hour {}, {} changed, {} failures {}'.format(
        hour, changed, len(failures), failures[:1] or '')


def _start(_zone):
    global _alarm
    settings.get('premature_births')  # writes the settings file on the first run
    if _alarm is not None:
        _alarm.cancel()
    _alarm = alarms.add_alarm(_owner, clock.interval_in_sim_hours(1), _update_all, repeating=True)
    _update_all()


def _forget_inherited(sim_info):
    """Babies take after their mother's body, but not after her pregnancy."""
    if get_amounts(sim_info):
        set_amounts(sim_info, {})


run_after(Zone, 'on_loading_screen_animation_finished', _start)
run_after(SimInfoBaseWrapper, 'apply_genetics', _forget_inherited)
