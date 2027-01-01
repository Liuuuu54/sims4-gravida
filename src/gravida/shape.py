"""Move the chest and hips of pregnant Sims, and back again after birth.

This also gives the beast form of female werewolves a chest.
"""
import alarms
import clock
import services
import sims4.log
from protocolbuffers import PersistenceBlobs_pb2
from sims.occult.occult_enums import OccultType
from sims.occult.occult_tracker import OccultTracker
from sims.sim_info_base_wrapper import SimInfoBaseWrapper
from sims.sim_info_types import Age
from zone import Zone

from gravida import drains, moods, settings, womb
from gravida.body import (CHEST, HIPS, WOLF_CHEST, WOLF_GROWTH, WOLF_LARGE, WOLF_SMALL,
                          next_amounts, noticed, with_wolf_chest,
                          without_wolf_chest)
from gravida.hooks import replace, run_after
from gravida.marks import outgrow
from gravida.milk import is_nursing
from gravida.pregnancy import (dairy_meals, gestational_age, get_ledger, update_belly,
                               update_care)

logger = sims4.log.Logger('Gravida')
OURS = (CHEST, HIPS, WOLF_CHEST, WOLF_GROWTH)
last_result = 'has not run'


class _Owner:
    """Alarms need an owner that stays alive."""


_owner = _Owner()
_alarm = None
EASE = 0.4  # real seconds between two small steps of the belly
_easing = {}  # {sim id: the alarm that takes them}
_dairy = {}  # Sim id: dairy meals counted last time


def _read(sim_info):
    data = PersistenceBlobs_pb2.BlobSimFacialCustomizationData()
    data.MergeFromString(sim_info.facial_attributes or b'')
    return data


def get_amounts(sim_info, sliders=OURS):
    return {m.key: round(m.amount, 2) for m in _read(sim_info).body_modifiers if m.key in sliders}


def set_amounts(sim_info, amounts, sliders=OURS):
    """Replace these sliders and leave all others alone."""
    data = _read(sim_info)
    kept = [m for m in data.body_modifiers if m.key not in sliders]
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


def _own_chest(sim_info):
    """The large and small chest amounts the player chose for the beast form."""
    own = {m.key: m.amount for m in _read(sim_info).body_modifiers}
    return own.get(WOLF_LARGE, 0.0), own.get(WOLF_SMALL, 0.0)


def _chest_and_hips(sim_info):
    """How far her chest and hips have grown, in whichever form she is."""
    return without_wolf_chest(get_amounts(sim_info), _own_chest(sim_info)[0])


def _for_form(sim_info, amounts):
    """The sliders for the form she is in, from the chest and hips amounts."""
    amounts = {k: v for k, v in amounts.items() if v > 0}
    if (sim_info.current_occult_types == OccultType.WEREWOLF and _has_sliders(sim_info)
            and settings.get('wolf_form_chest')):
        return with_wolf_chest(amounts, *_own_chest(sim_info))
    return amounts


def _switch_form(original, tracker, occult_type):
    """Each form keeps a body of its own; carry our sliders over to the new one."""
    sim_info = tracker._sim_info
    amounts = _chest_and_hips(sim_info)
    original(tracker, occult_type)
    try:
        amounts = _for_form(sim_info, amounts)
        if amounts != get_amounts(sim_info):
            set_amounts(sim_info, amounts)
        update_motion(sim_info, at_once=True)
    except Exception:
        logger.exception('Could not carry the body over')


def update(sim_info, hour):
    """Returns True when the Sim's body changed."""
    current = _chest_and_hips(sim_info)
    grows = _has_sliders(sim_info)
    age = gestational_age(sim_info) if grows else None
    nursing = grows and is_nursing(sim_info)
    dairy = dairy_meals(sim_info)
    dairy_before, _dairy[sim_info.sim_id] = _dairy.get(sim_info.sim_id, 0), dairy
    amounts = next_amounts(current, age, hour, nursing, dairy)
    sliders = _for_form(sim_info, amounts)
    if sliders == get_amounts(sim_info):
        return False
    set_amounts(sim_info, sliders)
    felt = {part: part for part in noticed(current, amounts)}
    if amounts.get(CHEST, 0.0) > current.get(CHEST, 0.0):
        if dairy > dairy_before:
            felt['chest'] = 'dairy'
        elif age is None:
            felt['chest'] = 'nursing'
    for part, reason in felt.items():
        moods.feel(sim_info, part, reason)
    return True


def _belly_goal(sim_info):
    """The sliders for where the babies lie."""
    ledger, amounts = get_ledger(sim_info), {}
    # Once the first baby is out, the birth animation hides the belly.
    if ledger is not None and not sim_info.pregnancy_tracker.gravida_born:
        womb.make_room(ledger.living)
        amounts = womb.sliders(ledger.living, gestational_age(sim_info), ledger.tight,
                               settings.get('belly_movement'), sim_info.is_female, ledger.belly())
    return amounts


def update_motion(sim_info, at_once=False):
    """Shape the belly by where the babies lie. Returns True when it changed.

    Where the player can see it, it takes many small steps; the rest follow by themselves."""
    now, goal = get_amounts(sim_info, womb.SLIDERS), _belly_goal(sim_info)
    if now == goal:
        _stop_easing(sim_info)
        return False
    # With the babies out there is nothing left to show, and the birth hides the change.
    at_once = at_once or not goal or not sim_info.is_instanced()
    set_amounts(sim_info, goal if at_once else womb.ease(now, goal), womb.SLIDERS)
    if at_once:
        _stop_easing(sim_info)
    elif sim_info.sim_id not in _easing:
        _easing[sim_info.sim_id] = alarms.add_alarm_real_time(
            _owner, clock.interval_in_real_seconds(EASE), lambda _: _ease_on(sim_info), repeating=True)
    return True


def _ease_on(sim_info):
    try:
        update_motion(sim_info)
    except Exception:
        _stop_easing(sim_info)
        logger.exception('Could not move the belly')


def _stop_easing(sim_info):
    alarm = _easing.pop(sim_info.sim_id, None)
    if alarm is not None:
        alarm.cancel()


def _update_all(_=None):
    global last_result
    hour = int(services.time_service().sim_now.absolute_hours())
    changed, failures = 0, []
    for sim in list(services.sim_info_manager().instanced_sims_gen()):
        try:
            update_care(sim.sim_info)
            outgrow(sim.sim_info)
            changed += (update(sim.sim_info, hour) | update_belly(sim.sim_info)
                        | update_motion(sim.sim_info))
        except Exception as error:
            failures.append(repr(error))
            logger.exception('Could not update a body')
    last_result = 'hour {}, {} changed, {} failures {}'.format(
        hour, changed, len(failures), failures[:1] or '')


def _start(_zone):
    global _alarm
    drains.forget_all()
    settings.get('premature_births')  # writes the settings file on the first run
    if _alarm is not None:
        _alarm.cancel()
    while _easing:  # they belong to the household played before
        _easing.popitem()[1].cancel()
    _alarm = alarms.add_alarm(_owner, clock.interval_in_sim_hours(1), _update_all, repeating=True)
    _update_all()


def _forget_inherited(sim_info):
    """Babies take after their mother's body, but not after her pregnancy."""
    for sliders in (OURS, womb.SLIDERS):
        if get_amounts(sim_info, sliders):
            set_amounts(sim_info, {}, sliders)


replace(OccultTracker, '_switch_to_occult_type_internal', _switch_form)
run_after(Zone, 'on_loading_screen_animation_finished', _start)
run_after(SimInfoBaseWrapper, 'apply_genetics', _forget_inherited)
