"""WooHoo during pregnancy may add a baby.

The chance is what this WooHoo would normally have, times the ledger's share
for a second conception. WooHoo that cannot lead to pregnancy stays at zero.
"""
import random
import sys

import sims4.log
from interactions.base.super_interaction import SuperInteraction
from sims.sim_info import SimInfo
from sims.sim_info_types import Species
from sims4.resources import Types
from tag import Tag

from gravida.hooks import replace, run_after, when_loaded
from gravida.birth import woohoo_labor_chance
from gravida.pregnancy import conceive, get_ledger, now, risk_early_labor

logger = sims4.log.Logger('Gravida')
TRY_FOR_BABY = 0.8  # the base game's own chance
SAME_COUPLE_HOURS = 8  # one roll per couple, also skips the WooHoo that began it
WW_HELPER = 'wickedwhims.sex.integral.sex_handlers.active_sex.helpers.pregnancy'
last_result = 'no WooHoo during pregnancy yet'
status = 'WickedWhims not found'
_last_roll = {}


def consider(mother, father, ordinary):
    """Roll once for an extra baby. ordinary is this WooHoo's normal chance."""
    global last_result
    if ordinary <= 0 or not mother.is_pregnant or mother is father:
        return []
    ledger = get_ledger(mother)
    if ledger is None:
        return []
    time, couple = now(), (mother.sim_id, father.sim_id)
    recent = [f.conceived_at for f in ledger.fetuses if f.father_id == father.sim_id]
    # A loaded save can be earlier than the last roll, so compare both ways.
    if any(abs(time - past) < SAME_COUPLE_HOURS
           for past in recent + [_last_roll.get(couple, -SAME_COUPLE_HOURS)]):
        return []
    _last_roll[couple] = time
    chance = ordinary * ledger.chance(time)
    added = conceive(mother, father) if random.random() < chance else []
    last_result = 'chance {:.1%} of an ordinary {:.0%}, {}'.format(
        chance, ordinary, 'a baby was added' if added else 'nothing happened')
    return added


def _late_woohoo(mother):
    ledger = get_ledger(mother)
    if ledger is not None:
        risk_early_labor(mother, woohoo_labor_chance(ledger))


def _can_father(sim_info):
    return any(t.__name__ == 'trait_GenderOptions_Pregnancy_CanImpregnate'
               for t in sim_info.trait_tracker.equipped_traits)


def _ordinary_chance(sim_info, is_trying):
    """MC Command Center has settings for this; the base game only has trying."""
    settings = getattr(sys.modules.get('mc_woohoo'), 'SETTINGS', None)
    if settings is not None:
        try:
            percent = (settings.get_woohoo_try_for_baby_percent() if is_trying
                       else settings.get_risky_woohoo_percent_for_age(sim_info.age))
            return percent / 100
        except Exception:
            logger.exception('Could not read the MC Command Center settings')
    return TRY_FOR_BABY if is_trying else 0.0


def _after_interaction(interaction):
    tags = interaction.interaction_category_tags
    if Tag.Social_Woohoo not in tags or not getattr(interaction, 'initiated', True):
        return
    if not interaction.uncanceled:
        return
    couple = [getattr(s, 'sim_info', None) for s in (interaction.sim, interaction.target)]
    if not all(isinstance(s, SimInfo) and s.species == Species.HUMAN for s in couple):
        return
    is_trying = Tag.Interaction_TryForBaby in tags
    for mother, father in (couple, reversed(couple)):
        if not mother.is_pregnant:
            continue
        _late_woohoo(mother)
        if _can_father(father):
            consider(mother, father, _ordinary_chance(mother, is_trying))


def _after_ww(original, helper, actor_id, turbo_sim):
    """WickedWhims rolls for pregnant Sims too, then drops the result."""
    was_pregnant = turbo_sim.is_pregnant()
    result = original(helper, actor_id, turbo_sim)
    try:
        if was_pregnant:
            _late_woohoo(turbo_sim.get_sim_info())
        conceived, partner = result[0], result[4]
        if was_pregnant and conceived and partner is not None:
            # Its own roll already passed, birth control and fertility included.
            consider(turbo_sim.get_sim_info(), partner.get_sim_info(), 1.0)
    except Exception:
        logger.exception('Could not follow WickedWhims')
    return result


def _connect_ww():
    global status
    module = sys.modules.get(WW_HELPER)
    if module is None:
        return
    try:
        replace(module.SexInstancePregnancyHelper, '_try_impregnate_sim', _after_ww)
        status = 'WickedWhims connected'
    except AttributeError:
        status = 'this WickedWhims version is not supported'


run_after(SuperInteraction, '_post_perform', _after_interaction)
when_loaded(Types.INTERACTION, _connect_ww)
