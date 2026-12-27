"""Notice when a Sim nurses a child. Not saved: a feeding only counts for a day."""
import services
from interactions.base.interaction import Interaction
from interactions.base.super_interaction import SuperInteraction
from sims.sim_info_types import Age

from gravida.body import is_nursing_name
from gravida.hooks import run_after

NURSING_HOURS = 24
_fed = {}  # Sim id: hour of the last feeding


def _hour():
    return services.time_service().sim_now.absolute_hours()


def nursed(sim_info):
    _fed[sim_info.sim_id] = _hour()


def is_nursing(sim_info):
    # Another save can be earlier than the feeding, so compare both ways.
    return 0 <= _hour() - _fed.get(sim_info.sim_id, float('inf')) < NURSING_HOURS


def _after_feeding(interaction):
    if not is_nursing_name(type(interaction).__name__):
        return
    # Either side can start it, so look for the adult.
    for sim in (interaction.sim, interaction.target):
        sim_info = getattr(sim, 'sim_info', None)
        if sim_info is not None and sim_info.is_human and sim_info.age >= Age.YOUNGADULT:
            nursed(sim_info)
            return


# Super interactions have their own version of this method.
run_after(Interaction, '_post_perform', _after_feeding)
run_after(SuperInteraction, '_post_perform', _after_feeding)
