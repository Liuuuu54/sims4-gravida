"""What the player can do with her belly: feel the babies, soothe them, nudge one over.

The interactions are in Gravida_Tuning.package. Here they reach the Sims and do their work.
"""
import random

import alarms
import clock
import services
import sims4.log
from interactions.base.super_interaction import SuperInteraction
from interactions.social.social_mixer_interaction import SocialMixerInteraction
from sims4.resources import Types
from zone import Zone

from gravida import drains, gait, moods, needs, overlays, position, womb
from gravida.gesture_data import PACES, TOUCHES
from gravida.hooks import run_after
from gravida.ids import fnv64
from gravida.pregnancy import care_conditions, get_ledger, in_labor
from gravida.sensations import movement, strain
from gravida.shape import update_motion

logger = sims4.log.Logger('Gravida')
SIM_OBJECT = 14965
# The game's own socials where another Sim feels her belly: she offers, they ask, and a third way.
FELT_BY_OTHERS = {36730, 75299, 14126}
UNTIL_THEIR_HAND = 2.9  # seconds; it lies on her from 4.3 to 6.5, and a baby waits 1.7 before it pushes
IDS = {fnv64('Gravida_Touch_' + name): name for name in list(TOUCHES) + list(PACES)}
IDS.update({fnv64('Gravida_Touch_' + name + '_lying'): name for name in TOUCHES})

COMFORTS = {'feel': {'social': 6, 'fun': 4}, 'soothe': {'fun': 6}}
_waiting = {}  # Sim id: the alarm that lets a baby push back


class _Owner:
    pass


_owner = _Owner()


def _add_to_sims(_zone=None):
    manager = services.get_instance_manager(Types.INTERACTION)
    ours = [found for found in map(manager.get, IDS) if found is not None]
    # get() would answer with a definition, not with the class that holds the interactions.
    sim_class = next((cls for key, cls in services.get_instance_manager(Types.OBJECT).types.items()
                      if key.instance == SIM_OBJECT), None)
    # Sims copy the list when they are built, so those already here need it too.
    for owner in [sim_class] + list(services.sim_info_manager().instanced_sims_gen()):
        if owner is not None:
            own = owner._super_affordances
            missing = [each for each in ours if each not in own]
            if missing:
                owner._super_affordances = type(own)(list(own) + missing)


def touch(sim_info, name):
    ledger = get_ledger(sim_info)
    if ledger is None or not ledger.living:
        return
    if name in PACES:
        gait.set_hurry(sim_info, PACES[name])
        return
    if name == 'feel':
        moods.feel(sim_info, movement([random.choice(ledger.living)]), 'touch')
    elif name == 'nudge':
        gave_way = position.nudge(ledger.living)
        moods.feel(sim_info, 'nudged' if gave_way else 'nudge_stuck', 'touch')
        if not in_labor(sim_info, ledger):
            drains.update(sim_info, ledger)
            drains.show(sim_info, ledger)
    elif name == 'soothe':
        # It helps against practice contractions, but not while she keeps pushing on.
        still_strained = strain(care_conditions(sim_info)) is not None
        ledger.tight = max(ledger.tight - 1, 0) if still_strained else 0
        moods.feel(sim_info, 'soothed', 'touch')
    if name in COMFORTS:
        _comfort(sim_info, ledger, COMFORTS[name])
    update_motion(sim_info)


def _comfort(sim_info, ledger, gains):
    """Company, of a kind. Once an hour, or she would need nobody else."""
    hour = int(services.time_service().sim_now.absolute_hours())
    if ledger.comforted != hour:
        ledger.comforted = hour
        for need, amount in gains.items():
            needs.change(sim_info, need, amount)


def _answer(sim_info):
    """She waits with her hand on her belly, and a baby pushes back."""
    ledger = get_ledger(sim_info)
    if ledger is not None and ledger.living:
        overlays.play(sim_info, 'answer', [womb.answer(ledger.living)])


def _after_interaction(interaction):
    name = IDS.get(getattr(interaction, 'guid64', None))
    if name in TOUCHES:
        touch(interaction.sim.sim_info, name)


def _at_once(interaction):
    """What has to happen first. Interactions that take no time never reach the end the others have."""
    name = IDS.get(getattr(interaction, 'guid64', None))
    if name in PACES:
        touch(interaction.sim.sim_info, name)
    elif name == 'feel':
        _answer(interaction.sim.sim_info)


def _felt_by_other(interaction):
    """Their hand is on her belly, and a baby pushes back. The game's own animation goes on as it is."""
    if getattr(interaction, 'guid64', None) not in FELT_BY_OTHERS:
        return
    for sim in (interaction.sim, interaction.target):
        sim_info = getattr(sim, 'sim_info', None)
        if sim_info is not None and get_ledger(sim_info) is not None:
            _waiting[sim_info.sim_id] = alarms.add_alarm_real_time(
                _owner, clock.interval_in_real_seconds(UNTIL_THEIR_HAND), lambda _: _answer(sim_info))
            return


run_after(Zone, 'on_loading_screen_animation_finished', _add_to_sims)
run_after(SuperInteraction, '_post_perform', _after_interaction)
run_after(SuperInteraction, '_trigger_interaction_start_event', _at_once)
run_after(SocialMixerInteraction, '_trigger_interaction_start_event', _felt_by_other)
