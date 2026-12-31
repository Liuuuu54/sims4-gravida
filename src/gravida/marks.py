"""The traits babies are born with. Their effects on needs and skills are tuned
in Gravida_Tuning.package; without it no baby gets one."""
import services
from interactions import ParticipantType
from sickness.sickness_service import SicknessService
from sims4.resources import Types

from gravida.bloodlines import DORMANT
from gravida.hooks import replace
from gravida.ids import fnv64

TRAITS = {'robust': 'Gravida_Robust', 'frail': 'Gravida_Frail', 'premature': 'Gravida_Premature'}
EXERCISE_SKILLS = (16659, 16720)  # fitness, and motor for children
STRONG_LEVEL = 4
FRAIL_SICKNESS = 2.0


def birth_trait(mark):
    return services.get_instance_manager(Types.TRAIT).get(fnv64(TRAITS[mark]))


def has_mark(sim_info, mark):
    trait = birth_trait(mark)
    return trait is not None and sim_info.has_trait(trait)


def dormant_type(sim_info):
    """The occult type that sleeps in this Sim, such as 'VAMPIRE', or None."""
    manager = services.get_instance_manager(Types.TRAIT)
    for kind, guid in DORMANT.items():
        trait = manager.get(guid)
        if trait is not None and sim_info.has_trait(trait):
            return kind
    return None


def outgrow(sim_info):
    """Exercise turns a frail Sim into an ordinary one."""
    if not has_mark(sim_info, 'frail'):
        return
    skills = services.get_instance_manager(Types.STATISTIC)
    for key in EXERCISE_SKILLS:
        skill = sim_info.get_statistic(skills.get(key), add=False)
        if skill is not None and skill.get_user_value() >= STRONG_LEVEL:
            sim_info.remove_trait(birth_trait('frail'))
            return


def _sickness_chance(original, service, resolver):
    chance = original(service, resolver)
    sim_info = resolver.get_participant(ParticipantType.Actor)
    if chance and sim_info is not None and has_mark(sim_info, 'frail'):
        return min(chance * FRAIL_SICKNESS, 1.0)
    return chance


replace(SicknessService, 'get_sickness_chance', _sickness_chance)
