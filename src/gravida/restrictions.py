"""Lift pregnancy restrictions once the game's tuning has loaded."""
import services
import sims4.commands
import sims4.log
import sims4.math
from event_testing.state_tests import StateTest
from event_testing.tests import TestSetInstance
from sims.sim_info_tests import BuffTest
from sims4.resources import Types

from gravida import __version__, shape, woohoo
from gravida.relax import Relaxer, relax_all

logger = sims4.log.Logger('Gravida')
LABOR_STATE = 75273  # Pregnant_InLabor
FIRST_TRIMESTER = 'Pregnant_FirstTrimester'
last_result = 'has not run'


def _lift(manager):
    global last_result
    try:
        labor = services.get_instance_manager(Types.OBJECT_STATE).get(LABOR_STATE)
        if getattr(labor, '__name__', '') != 'Pregnant_InLabor':
            last_result = 'skipped: the labor state was not found in this game version'
            return
        first = next(s for s in labor.state.values if s.__name__ == FIRST_TRIMESTER)
        operators = sims4.math.Operator
        relaxer = Relaxer(StateTest, BuffTest, labor, *(
            (o.function, o) for o in (operators.LESS_OR_EQUAL, operators.NOTEQUAL)), first_trimester=first)
        snippets = services.get_instance_manager(Types.SNIPPET).types.values()
        test_sets = [s for s in snippets if issubclass(s, TestSetInstance)]
        failures = relax_all(test_sets, list(manager.types.values()), relaxer)
        last_result = 'relaxed {} tests, {} failures {}'.format(
            relaxer.changed, len(failures), failures[:3] or '')
    except Exception as error:
        # Never stop the game from loading over this.
        last_result = 'failed: {!r}'.format(error)
        logger.exception('Could not lift pregnancy restrictions')


services.get_instance_manager(Types.INTERACTION).add_on_load_complete(_lift)


@sims4.commands.Command('gravida.status', command_type=sims4.commands.CommandType.Live)
def gravida_status(_connection=None):
    output = sims4.commands.CheatOutput(_connection)
    output('Gravida ' + __version__)
    output('Gravida: restrictions: ' + last_result)
    output('Gravida: chest and hips: ' + shape.last_result)
    output('Gravida: WooHoo: {}; {}'.format(woohoo.status, woohoo.last_result))
    return True
