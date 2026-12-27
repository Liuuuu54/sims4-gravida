"""In-game commands. Nothing here runs unless the player types a command."""
import os
import time
import traceback
from collections import Counter

import services
import sims4.commands
import sims4.resources
from event_testing.resolver import DoubleSimResolver
from event_testing.state_tests import StateTest
from event_testing.tests import TestSetInstance
from protocolbuffers import PersistenceBlobs_pb2
from sims.pregnancy import pregnancy_client_mixin
from sims.sim_info_tests import BuffTest, TraitTest

from gravida_probe.classify import BLOCKS
from gravida_probe.walker import Walker

try:
    # Imported first so a scan sees the game after restrictions are lifted.
    from gravida import restrictions
except ImportError:
    restrictions = None

MAX_BELLY = 3.0
SCAN_SECONDS = 45
LABOR_STATE = 75273  # Pregnant_InLabor
# Development only: when this file sits next to the mod, scan during startup.
AUTOSCAN_FLAG = 'gravida_autoscan.flag'
_original_progress = {}
_original_sliders = {}


def _output_folder():
    marker = '.ts4script'
    index = __file__.lower().find(marker)
    if index < 0:
        return os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(__file__[:index + len(marker)])


def _run(name, func, _connection, *args, output=None):
    """Run a command body, writing errors to a file instead of hiding them."""
    output = output or sims4.commands.CheatOutput(_connection)
    try:
        return func(*args, output=output, _connection=_connection)
    except Exception:
        path = os.path.join(_output_folder(), 'gravida_probe_error.txt')
        with open(path, 'a', encoding='utf-8') as handle:
            handle.write(name + '\n' + traceback.format_exc() + '\n')
        output('Gravida: error, see gravida_probe_error.txt')
        return False


def _active_sim_info(_connection):
    client = services.client_manager().get(_connection)
    sim = client.active_sim if client is not None else None
    return sim.sim_info if sim is not None else None


def _set_progress(sim_info, value):
    """Send a belly value to the client, bypassing the script-side 0..1 clamp."""
    original = pregnancy_client_mixin.clamp
    pregnancy_client_mixin.clamp = lambda low, number, high: number
    try:
        sim_info.pregnancy_progress = value
    finally:
        pregnancy_client_mixin.clamp = original


def _belly(value, output, _connection):
    sim_info = _active_sim_info(_connection)
    if sim_info is None:
        output('Gravida: no active Sim')
        return False
    if not 0 <= value <= MAX_BELLY:
        output('Gravida: use a value from 0 to {}'.format(MAX_BELLY))
        return False
    _original_progress.setdefault(sim_info.sim_id, sim_info.pregnancy_progress)
    _set_progress(sim_info, value)
    output('Gravida: belly = {} (pregnant: {})'.format(
        sim_info.pregnancy_progress, sim_info.is_pregnant))
    return True


def _belly_reset(output, _connection):
    sim_info = _active_sim_info(_connection)
    if sim_info is None or sim_info.sim_id not in _original_progress:
        output('Gravida: nothing to reset for this Sim')
        return False
    _set_progress(sim_info, _original_progress.pop(sim_info.sim_id))
    output('Gravida: belly restored to {}'.format(sim_info.pregnancy_progress))
    return True


def _slider(key, amount, output, _connection):
    """Add one body slider on top of the Sim's own; 0 restores the original."""
    sim_info = _active_sim_info(_connection)
    if sim_info is None:
        output('Gravida: no active Sim')
        return False
    original = _original_sliders.setdefault(sim_info.sim_id, sim_info.facial_attributes)
    data = PersistenceBlobs_pb2.BlobSimFacialCustomizationData()
    data.MergeFromString(original)
    if amount:
        modifier = data.body_modifiers.add()
        modifier.key = int(key, 16)
        modifier.amount = amount
    sim_info.facial_attributes = data.SerializeToString()
    output('Gravida: slider {} = {} ({} body sliders)'.format(
        key, amount, len(data.body_modifiers)))
    return True


def _check(output, _connection):
    """Run real interaction tests at every pregnancy stage, then restore the Sim."""
    sim_info = _active_sim_info(_connection)
    sim = sim_info.get_sim_instance() if sim_info is not None else None
    if sim is None:
        output('Gravida: no active Sim')
        return False
    states = services.get_instance_manager(sims4.resources.Types.OBJECT_STATE)
    stages = list(states.get(LABOR_STATE).state.values)
    current = sim.get_state(stages[0].state)
    # The Sim is also its own target, so tests on the target are covered too.
    resolver = DoubleSimResolver(sim_info, sim_info)
    manager = services.get_instance_manager(sims4.resources.Types.INTERACTION)
    shared = {}
    for cls in manager.types.values():
        for test in getattr(cls, 'test_globals', None) or ():
            name = getattr(getattr(test, '_test_set', test), '__name__', '')
            if name.lower().startswith('testset_') and 'preg' in name.lower():
                shared.setdefault((name, 'death' in cls.__name__.lower()), test)
    path = os.path.join(_output_folder(), 'gravida_check.tsv')
    with open(path, 'w', encoding='utf-8') as handle:
        try:
            for stage in stages:
                sim.set_state(stage.state, stage, force_update=True)
                for (name, death), test in sorted(shared.items(), key=lambda i: i[0]):
                    handle.write('{}\t{}\t{}\t{}\n'.format(
                        sim.get_state(stage.state).__name__, name,
                        'death' if death else 'normal', bool(resolver(test))))
        finally:
            sim.set_state(current.state, current, force_update=True)
    output('Gravida: wrote gravida_check.tsv next to the mod')
    return True


def _stage(index, output, _connection):
    """Put the active Sim in pregnancy stage 0 (not pregnant) to 5 (in labor)."""
    sim_info = _active_sim_info(_connection)
    sim = sim_info.get_sim_instance() if sim_info is not None else None
    if sim is None:
        output('Gravida: no active Sim')
        return False
    labor = services.get_instance_manager(sims4.resources.Types.OBJECT_STATE).get(LABOR_STATE)
    stage = list(labor.state.values)[index]
    sim.set_state(stage.state, stage, force_update=True)
    output('Gravida: {}'.format(sim.get_state(stage.state).__name__))
    return True


def _scan(output, _connection):
    walker = Walker(StateTest, TraitTest, BuffTest, TestSetInstance)
    manager = services.get_instance_manager(sims4.resources.Types.INTERACTION)
    started = time.time()
    rows, failures, counts, blocked = [], [], Counter(), set()
    classes = list(manager.types.values())
    scanned = 0
    for cls in classes:
        if time.time() - started > SCAN_SECONDS:
            break
        scanned += 1
        try:
            findings = walker.scan_class(cls)
        except Exception as error:
            failures.append((cls.__name__, repr(error)))
            continue
        for item in findings:
            counts[item.category] += 1
            if item.category == BLOCKS:
                blocked.add(cls.__name__)
            rows.append((item.category, cls.__name__, str(cls.guid64), item.kind,
                         item.participant, item.detail, str(item.inverted), item.path))
    rows.sort()
    path = os.path.join(_output_folder(), 'gravida_restrictions.tsv')
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write('category\tinteraction\tid\tkind\tparticipant\tdetail\tinverted\tpath\n')
        for row in rows:
            handle.write('\t'.join(row) + '\n')
        for name, error in failures:
            handle.write('scan_error\t{}\t\t\t\t{}\t\t\n'.format(name, error))
    output('Gravida: scanned {} of {} interactions in {:.1f}s, {} failed, {} truncated'.format(
        scanned, len(classes), time.time() - started, len(failures), walker.truncated))
    output('Gravida: {} interactions block pregnant Sims; tests found: {}'.format(
        len(blocked), dict(counts)))
    output('Gravida: wrote gravida_restrictions.tsv next to the mod')
    return True


# The game reads these signatures to parse console arguments and does not look
# through decorators, so each command is a plain function with annotations.
_LIVE = sims4.commands.CommandType.Live


@sims4.commands.Command('gravida.belly', command_type=_LIVE)
def gravida_belly(value: float = 1.0, _connection=None):
    return _run('gravida.belly', _belly, _connection, value)


@sims4.commands.Command('gravida.belly_reset', command_type=_LIVE)
def gravida_belly_reset(_connection=None):
    return _run('gravida.belly_reset', _belly_reset, _connection)


@sims4.commands.Command('gravida.slider', command_type=_LIVE)
def gravida_slider(key: str = '0', amount: float = 1.0, _connection=None):
    return _run('gravida.slider', _slider, _connection, key, amount)


@sims4.commands.Command('gravida.check', command_type=_LIVE)
def gravida_check(_connection=None):
    return _run('gravida.check', _check, _connection)


@sims4.commands.Command('gravida.stage', command_type=_LIVE)
def gravida_stage(index: int = 0, _connection=None):
    return _run('gravida.stage', _stage, _connection, index)


@sims4.commands.Command('gravida.scan', command_type=_LIVE)
def gravida_scan(_connection=None):
    return _run('gravida.scan', _scan, _connection)


def _autoscan(manager):
    path = os.path.join(_output_folder(), 'gravida_autoscan.txt')
    with open(path, 'w', encoding='utf-8') as handle:
        def write(text):
            handle.write(text + '\n')
            handle.flush()
        write('Gravida: autoscan started')
        if restrictions is not None:
            write('Gravida: restrictions: ' + restrictions.last_result)
        _run('autoscan', _scan, None, output=write)
        write('Gravida: autoscan finished')


if os.path.exists(os.path.join(_output_folder(), AUTOSCAN_FLAG)):
    services.get_instance_manager(
        sims4.resources.Types.INTERACTION).add_on_load_complete(_autoscan)
