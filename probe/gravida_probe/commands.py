"""In-game commands. Nothing here runs unless the player types a command."""
import math
import os
import time
import traceback
from collections import Counter

import services
import sims4.commands
import sims4.math
import sims4.resources
import terrain
from event_testing.resolver import DoubleSimResolver
from event_testing.state_tests import StateTest
from event_testing.tests import TestSetInstance
from objects.object_enums import ResetReason
from protocolbuffers import PersistenceBlobs_pb2
from routing import SurfaceIdentifier, SurfaceType
from sims.outfits.outfit_enums import OutfitCategory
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
DELIVER_BABY = 13070  # bassinet_DeliverBaby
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


def _cast(output, _connection):
    """Fill the active household with one Sim of each body type we support."""
    from sims.household_enums import HouseholdChangeOrigin
    from sims.occult.occult_enums import OccultType
    from sims.sim_info_types import Age, Gender
    from sims.sim_spawner import SimCreator, SimSpawner
    client = services.client_manager().get(_connection)
    household, position = client.household, client.active_sim.position
    for info in [i for i in household if i.first_name == 'Teen']:  # from older test saves
        if info.get_sim_instance() is not None:
            info.get_sim_instance().destroy(cause='gravida cast')
        info.remove_permanently()
    existing = {info.first_name for info in household}
    for name, gender, age, occult in (
            ('Werewolf', Gender.FEMALE, Age.YOUNGADULT, OccultType.WEREWOLF),
            ('Elder', Gender.FEMALE, Age.ELDER, None),
            ('Vampire', Gender.FEMALE, Age.YOUNGADULT, OccultType.VAMPIRE),
            ('Alien', Gender.FEMALE, Age.YOUNGADULT, OccultType.ALIEN),
            ('Mermaid', Gender.FEMALE, Age.YOUNGADULT, OccultType.MERMAID),
            ('Fairy', Gender.FEMALE, Age.YOUNGADULT, OccultType.FAIRY),
            ('Witch', Gender.FEMALE, Age.YOUNGADULT, OccultType.WITCH),
            ('Male', Gender.MALE, Age.YOUNGADULT, None)):
        if name in existing:
            continue
        SimSpawner.create_sims(
            (SimCreator(gender=gender, age=age, first_name=name, last_name='Gravida'),),
            household=household, tgt_client=client, account=client.account,
            sim_position=position, creation_source='gravida test cast',
            household_change_origin=HouseholdChangeOrigin.CHEAT_LOD_SIM_INFO)
        info = next(i for i in household if i.first_name.lower() == name.lower())
        if occult is not None:
            info.occult_tracker.add_occult_type(occult)
    output('Gravida: {}'.format(', '.join(
        '{} {!r}'.format(i.first_name, i.occult_types) for i in household)))
    return True


def _household_sims(_connection):
    household = services.client_manager().get(_connection).household
    return [i for i in household if i.get_sim_instance() is not None]


def _dry_spot():
    """Highest ground near the middle of the lot, so nobody ends up swimming."""
    centre = services.active_lot().position
    surface = SurfaceIdentifier(services.current_zone_id(), 0, SurfaceType.SURFACETYPE_WORLD)
    spots = [(terrain.get_terrain_height(centre.x + dx, centre.z + dz, surface), dx * dx + dz * dz,
              centre.x + dx, centre.z + dz)
             for dx in range(-8, 9, 2) for dz in range(-12, 13, 2)]
    _, _, x, z = max(spots, key=lambda spot: (round(spot[0], 1), -spot[1]))
    return x, z, surface


def _lineup(angle, spacing, output, _connection):
    """Stand the household in a row in everyday clothes. Use while paused."""
    sims = [i.get_sim_instance() for i in _household_sims(_connection)]
    x, z, surface = _dry_spot()
    facing = sims4.math.angle_to_yaw_quaternion(math.radians(angle))
    for index, sim in enumerate(sims):
        sim.sim_info.set_current_outfit((OutfitCategory.EVERYDAY, 0))
        sim.reset(ResetReason.RESET_EXPECTED, None, 'gravida lineup')
        spot_x = x + (index - (len(sims) - 1) / 2) * spacing
        spot = sims4.math.Vector3(spot_x, terrain.get_terrain_height(spot_x, z, surface), z)
        sim.location = sims4.math.Location(sims4.math.Transform(spot, facing), surface)
    output('Gravida: ' + ', '.join(s.sim_info.first_name for s in sims))
    return True


def _everyone(belly, chest, hips, output, _connection):
    """Set belly, chest and hips on the household. Use after gravida.lineup."""
    from gravida import shape
    for info in _household_sims(_connection):
        shape.set_amounts(info, {shape.CHEST: chest, shape.HIPS: hips})
        _set_progress(info, belly)
    output('Gravida: belly {}, chest {}, hips {}'.format(belly, chest, hips))
    return True


def _forms(output, _connection):
    """Switch every occult Sim between her human and occult form."""
    from sims.occult.occult_enums import OccultType
    for info in _household_sims(_connection):
        occult = info.occult_types & ~OccultType.HUMAN
        if occult:
            is_human = info.current_occult_types == OccultType.HUMAN
            info.occult_tracker.switch_to_occult_type(
                OccultType(int(occult)) if is_human else OccultType.HUMAN)
            output('Gravida: {} is now {!r}'.format(info.first_name, info.current_occult_types))
    return True


def _dress(output, _connection):
    """Put the clothes of the active Sim's human form on her occult form."""
    from sims.occult.occult_enums import OccultType
    info = _active_sim_info(_connection)
    human = info.occult_tracker.get_occult_sim_info(OccultType.HUMAN)
    clothes = (5, 6, 7, 8)  # full body, top, bottom, shoes
    source = next(o for o in human.save_outfits().outfits if o.category == 0)
    worn = [(b, p) for b, p in zip(source.body_types_list.body_types, source.parts.ids)
            if b in clothes]
    saved = info.save_outfits()
    for outfit in saved.outfits:
        if outfit.category != 0:
            continue
        kept = [(b, p) for b, p in zip(outfit.body_types_list.body_types, outfit.parts.ids)
                if b not in clothes]
        output('Gravida: had {}, wears {}'.format(len(outfit.parts.ids), worn))
        for field, column in ((outfit.body_types_list.body_types, 0), (outfit.parts.ids, 1)):
            del field[:]
            field.extend(row[column] for row in kept + worn)
    info.load_outfits(saved)
    info.set_outfit_dirty(OutfitCategory.EVERYDAY)
    info.set_current_outfit((OutfitCategory.EVERYDAY, 0))
    info.resend_outfits()
    return True


def _mixer(key, output, _connection):
    """Play one of the game's idle mixers, such as the pregnant ones, right now."""
    from interactions.aop import AffordanceObjectPair
    from interactions.context import InteractionContext
    from interactions.priority import Priority
    sim = _active_sim_info(_connection).get_sim_instance()
    mixer = services.get_instance_manager(sims4.resources.Types.INTERACTION).get(key)
    context = InteractionContext(sim, InteractionContext.SOURCE_SCRIPT, Priority.High)
    source = sim.posture.source_interaction
    pair = AffordanceObjectPair(mixer, sim, source.affordance, source)
    output('Gravida: {} {}'.format(mixer.__name__, pair.interaction_factory(context)))
    output('Gravida: {}'.format(pair.execute(context)))
    return True


def _clip(name, output, _connection):
    """Play one animation clip that has its own test state machine."""
    from gravida.ids import fnv64
    animations = services.get_instance_manager(sims4.resources.Types.ANIMATION)
    element = animations.get(11325)  # Buff_Pregnant_Idle, which the mixer plays
    element.asm_key = sims4.resources.Key(0x02D5DF13, fnv64('gravida_test_' + name), 0)
    element.begin_states = ('inspectStomach',)
    return _mixer(13482, output, _connection)


def _swap(mixer, element, machine, state, output, _connection):
    """Play a mixer after pointing an animation at another state machine (0 leaves it)."""
    from sims4.resources import Types
    found = services.get_instance_manager(Types.ANIMATION).get(element)
    kind = services.get_instance_manager(Types.INTERACTION).get(mixer)
    lines = ['mixer {} outcome {}'.format(kind, vars(kind.outcome) if kind else None)]
    if found is not None:
        if machine:
            found.asm_key = sims4.resources.Key(0x02D5DF13, machine, 0)
            found.begin_states = (state,)
        lines.append('animation {} asm {} begin {} end {}'.format(
            found, found.asm_key, found.begin_states, found.end_states))
    else:
        lines.append('no animation')
    _log(lines, output)
    return _mixer(mixer, output, _connection)


def _gesture(feeling, output, _connection):
    """Play what the mod would play for a feeling: 1, 2, 3, relief or a gesture."""
    from gravida import gestures
    sim_info = _active_sim_info(_connection)
    sim = sim_info.get_sim_instance()
    feeling = int(feeling) if feeling.isdigit() else feeling
    lines = ['posture {} {} seen as {}'.format(
        sim.posture.posture_type.__name__, sim.posture.name, gestures._posture(sim))]
    lines.append('running {}'.format([type(i).__name__ for i in sim.si_state]))
    lines.append('queued {}'.format(
        [(type(i).__name__, i.is_super, i.visible) for i in sim.queue]))
    lines.append('{} played {}'.format(feeling, gestures._play(sim_info, feeling)))
    return _log(lines, output)


def _gait(output, _connection):
    """Which walks she is asked to use, and whether the game knows ours."""
    import routing
    from gravida import gait
    from gravida.ids import fnv32
    sim = _active_sim_info(_connection).get_sim_instance()
    key = sim.routing_component._get_walkstyle_key()
    lines = ['{} known {}'.format(name, routing.has_walkstyle_info(fnv32(name), *key))
             for name in ['WalkPregnant'] + [name for _, name in gait.WALKS]]
    lines += ['asked for {} priority {}'.format(request.walkstyle, request.priority)
              for request in sim.routing_component._walkstyle_requests]
    lines.append('walks {}'.format(sim.routing_component.get_walkstyle()))
    from gravida.pregnancy import get_ledger
    ledger = get_ledger(sim.sim_info)
    if ledger is not None:
        lines.append('hurries {} ran {:.1f} m'.format(ledger.hurries, ledger.ran))
    return _log(lines, output)


_ways = []


def _tracks():
    """Dry, fairly level lines of 20 to 40 m that a Sim can go along, the most level first."""
    import routing
    centre = services.active_lot().position
    surface = SurfaceIdentifier(services.current_zone_id(), 0, SurfaceType.SURFACETYPE_WORLD)

    def place(x, z):
        return sims4.math.Vector3(x, terrain.get_terrain_height(x, z, surface), z)
    found = []
    for dz in range(-100, 101, 5):
        for dx in range(-100, 71, 6):
            points = [place(centre.x + dx + step, centre.z + dz) for step in range(0, 31, 3)]
            if any(terrain.get_water_depth(p.x, p.z, 0) > 0 for p in points):
                continue
            if not all(routing.test_point_placement_in_navmesh(surface, p) for p in points):
                continue
            slope = max(abs(a.y - b.y) for a, b in zip(points, points[1:]))
            found.append((slope, len(found), points[0], points[-1], surface))
    return sorted(found, key=lambda each: each[:2])


def _go(name, hurry, lane, track, place, output, _connection):
    """Send a Sim along a dry straight line. hurry: 0 walk, 1 hurry, -1 leave as is."""
    from gravida import gait
    from interactions.context import InteractionContext
    from interactions.priority import Priority
    from objects.terrain import TerrainPoint
    from routing.walkstyle.walkstyle_behavior import WalksStyleBehavior
    from server.pick_info import PickInfo, PickType
    if not _ways:
        original = WalksStyleBehavior.apply_walkstyle_to_path

        def noted(self, actor, path, time_offset=None):
            result = original(self, actor, path, time_offset=time_offset)
            if actor.is_sim:
                _ways.append((actor, path, time_offset))
                del _ways[1:-40]
            return result
        WalksStyleBehavior.apply_walkstyle_to_path = noted
        _ways.append(None)
    info = _named(name)
    sim = info.get_sim_instance()
    if hurry >= 0:
        gait.set_hurry(info, bool(hurry))
    slope, _, start, end, surface = _tracks()[track]
    if place:
        sim.reset(ResetReason.RESET_EXPECTED, None, 'gravida go')
        spot = sims4.math.Vector3(start.x, start.y, start.z + lane)
        sim.location = sims4.math.Location(sims4.math.Transform(
            spot, sims4.math.angle_to_yaw_quaternion(math.pi / 2)), surface)
        return _log(['{} at {}, slope {:.2f}'.format(name, spot, slope)], output)
    goal = start if abs(sim.position.x - end.x) < 8 else end
    goal = sims4.math.Vector3(goal.x, goal.y, goal.z + lane)
    pick = PickInfo(pick_type=PickType.PICK_TERRAIN, location=goal, routing_surface=surface)
    context = InteractionContext(sim, InteractionContext.SOURCE_PIE_MENU, Priority.High, pick=pick)
    affordance = services.get_instance_manager(sims4.resources.Types.INTERACTION).get(14410)
    target = TerrainPoint.create_for_position_and_orientation(goal, surface)
    result = sim.push_super_affordance(affordance, target, context)
    return _log(['{} goes to {}: {}'.format(name, goal, bool(result))], output)


def _show_ways(output, _connection):
    """How the last ways were covered."""
    import routing
    from gravida.ids import fnv32
    names = {fnv32(n): n for n in ('Walk', 'Run', 'Jog', 'WalkPregnant', 'WalkGravida3', 'WalkWerewolf',
                                   'RunWerewolf', 'RunWerewolfAbility', 'RunVampire', 'HoverFairy',
                                   'FlyFairy', 'HoverFairyPregnant')}
    lines = []
    for actor, path, offset in _ways[1:]:
        try:
            nodes, metres = list(path.nodes), {}
            for one, other in zip(nodes, nodes[1:]):
                gap = (sims4.math.Vector3(*one.position)
                       - sims4.math.Vector3(*other.position)).magnitude_2d()
                walk = names.get(int(one.walkstyle), str(one.walkstyle))
                metres[walk] = metres.get(walk, 0) + gap
            ledger = getattr(actor.sim_info.pregnancy_tracker, 'gravida_ledger', None)
            lines.append('{} offset {} {} in {:.2f} s, ran {}'.format(
                actor.sim_info.first_name, offset,
                {k: round(v, 1) for k, v in metres.items()}, nodes[-1].time - nodes[0].time,
                None if ledger is None else round(ledger.ran, 1)))
        except Exception as error:
            lines.append(repr(error))
    return _log(lines or ['none'], output)


def _kin(output, _connection):
    """What the children of every pair at home, and of a new part alien, would take after."""
    from sims.sim_info_types import Age, Gender
    from sims.sim_spawner import SimCreator, SimSpawner
    infos, _ = SimSpawner.create_sim_infos(
        (SimCreator(gender=Gender.MALE, age=Age.YOUNGADULT, first_name='Partalien',
                    last_name='Gravida'),), creation_source='gravida test part alien')
    infos[0].add_trait(services.get_instance_manager(sims4.resources.Types.TRAIT).get(102784))
    everyone, lines = _household_sims(_connection) + [infos[0]], []
    for index, one in enumerate(everyone):
        for other in everyone[index:]:
            odds = [[(weight, trait.__name__) for weight, trait in entry]
                    for entry in one.trait_tracker.get_inherited_traits(other)]
            lines.append('{} x {}: {}'.format(one.first_name, other.first_name, odds))
    return _log(lines, output)


def _pick(name, output, _connection):
    """Make a Sim at home, given by first name, the active one."""
    client = services.client_manager().get(_connection)
    info = next(i for i in client.household if i.first_name.lower() == name.lower())
    client.set_active_sim_by_id(info.id)
    return _log(['active ' + client.active_sim.sim_info.first_name], output)


def _play(output, _connection):
    """Run the commands listed in gravida_play.txt, one per line."""
    with open(os.path.join(_output_folder(), 'gravida_play.txt'), encoding='utf-8') as handle:
        for line in filter(None, map(str.strip, handle)):
            _log(['> ' + line], output)
            sims4.commands.execute(line, _connection)
    return True


def _nature(occult, condition, temper, output, _connection):
    """Turn every baby into one type that is doing this well, to feel what it does to her."""
    from gravida import pregnancy
    from sims.occult.occult_enums import OccultType
    ledger = pregnancy.get_ledger(_active_sim_info(_connection))
    ledger.temper = ledger.gloom = ledger.magic = temper
    for fetus in ledger.living:
        fetus.occult = 0 if occult.upper() == 'HUMAN' else int(OccultType[occult.upper()])
        fetus.condition = condition
    return _log([str((pregnancy.occult_names(f), f.age, f.condition)) for f in ledger.living],
                output)


def _dormant(kind, name, output, _connection):
    """Give this Sim, or the active one, a dormant bloodline; without a type only look."""
    from gravida import dormant, inherit, marks
    from gravida.bloodlines import DORMANT
    info = _named(name) if name else _active_sim_info(_connection)
    if kind:
        info.add_trait(inherit._trait(DORMANT[kind.upper()]))
    region = services.current_region()
    return _log(['{}: carries {}, could awaken {}'.format(
        info.first_name, marks.dormant_type(info), dormant.sleeping_kind(info)),
        'region {} {}, {}, signs {}'.format(region.__name__, region.guid64, dormant._moon(),
                                            sorted(dormant.signs(info)))], output)


def _awaken(name, now, output, _connection):
    """Ask this Sim to awaken, or with True do it at once."""
    from gravida import dormant
    info = _named(name) if name else _active_sim_info(_connection)
    kind = dormant.sleeping_kind(info)
    if kind and not now:
        dormant.ask(info, kind)
    done = dormant.awaken(info) if now else None
    return _log(['{}: {}, awakened {}, types {}'.format(info.first_name, kind, done,
                                                      info.occult_types)], output)


def _script(output, _connection):
    """Run gravida_run.py from the mod's folder; what it puts in lines is written down."""
    path, lines = os.path.join(_output_folder(), 'gravida_run.py'), []
    with open(path, encoding='utf-8') as handle:
        code = compile(handle.read(), path, 'exec')
    info = _active_sim_info(_connection)
    exec(code, {'lines': lines, 'info': info, 'sim': info.get_sim_instance(), 'named': _named,
                'services': services, 'sims4': sims4})
    return _log([str(line) for line in lines], output)


def _offers(target, names, output, _connection):
    """Whether the active Sim may use these interactions on a Sim, by the names of the tuning."""
    from gravida.ids import fnv64
    from interactions.aop import AffordanceObjectPair
    from interactions.context import InteractionContext
    from interactions.priority import Priority
    actor = _active_sim_info(_connection).get_sim_instance()
    sim = _named(target).get_sim_instance() if target else actor
    context = InteractionContext(actor, InteractionContext.SOURCE_PIE_MENU, Priority.High)
    offered, lines = set(sim.super_affordances()), []
    for name in names:
        found = services.get_instance_manager(sims4.resources.Types.INTERACTION).get(fnv64(name))
        lines.append('{}: loaded {}, offered {}, {}'.format(
            name, found is not None, found in offered, found and AffordanceObjectPair(
                found, sim, found, None).test(context)))
    lines.append(str(sorted(b.__name__ for b in sim.sim_info.Buffs.get_active_buff_types()
                            if 'regnan' in b.__name__)))
    return _log(lines, output)


def _children(one, other, output, _connection):
    """What these two Sims' children inherit."""
    entries = _named(one).trait_tracker.get_inherited_traits(_named(other))
    return _log([', '.join('{} {}'.format(weight, getattr(trait, '__name__', None))
                           for weight, trait in entry) for entry in entries] or ['nothing'], output)


def _haunt(name, output, _connection):
    """Give this Sim, by first name, a ghost's trait or take it away; without a name haunt or
    release every baby. Then list what counts as a ghost."""
    from gravida import pregnancy, surroundings
    from traits.trait_type import TraitType
    sim_info, lines = _active_sim_info(_connection), []
    traits = list(sim_info.death_tracker.DEATH_TYPE_GHOST_TRAIT_MAP.values())
    if name:
        info, trait = _named(name), traits[0]
        (info.remove_trait if info.has_trait(trait) else info.add_trait)(trait)
        lines.append('{} is a ghost: {}'.format(name, surroundings.is_ghost(info)))
    else:
        for fetus in pregnancy.get_ledger(sim_info).living:
            fetus.haunted = not fetus.haunted
    ledger = pregnancy.get_ledger(sim_info)
    lines.append('haunted {}'.format([f.haunted for f in ledger.fetuses] if ledger else None))
    known = {trait.guid64 for trait in traits} | set(surroundings.OTHER_GHOSTS)
    manager = services.get_instance_manager(sims4.resources.Types.TRAIT)
    lines.append('other ghost traits {}'.format(sorted(
        t.__name__ for t in manager.types.values()
        if t.trait_type == TraitType.GHOST and t.guid64 not in known)))
    return _log(lines, output)


def _frights(add, output, _connection):
    """List what scares her, and first give her one fright with a timer and one without."""
    from gravida import surroundings
    sim_info = _active_sim_info(_connection)

    def scares(buff):
        return buff.mood_type is not None and buff.mood_type.__name__.lower() == surroundings.SCARED
    if add:
        every = sorted((b for b in services.get_instance_manager(
            sims4.resources.Types.BUFF).types.values() if scares(b)), key=lambda b: b.__name__)
        for has_timer in (True, False):
            for buff in every:
                if (buff.commodity is not None) == has_timer:
                    (sim_info.add_buff_from_op if has_timer else sim_info.add_buff)(buff)
                    if sim_info.has_buff(buff):
                        break
    return _log(['{} timer {}'.format(b.__name__, b.commodity is not None)
                 for b in sim_info.Buffs.get_active_buff_types() if scares(b)] or ['none'], output)


def _lamps(output, _connection):
    """Flicker one lamp near her, and list the lamps before and after."""
    from gravida import surroundings
    sim_info = _active_sim_info(_connection)

    def state():
        return [(type(t).__name__, t.lighting_component.get_light_dimmer_value(),
                 t.lighting_component.is_power_off()) for t in surroundings._things_near(sim_info)
                if t.lighting_component is not None]
    before = state()
    done = surroundings.flicker(sim_info)
    return _log(['before {}'.format(before), 'flicker {}'.format(done),
                 'after {}'.format(state())], output)


def _need_values(sim_info):
    from gravida import needs
    values = {}
    for need in needs.NEEDS:
        tuning = needs._tuning(need)
        stat = sim_info.get_statistic(tuning, add=False) if tuning is not None else None
        values[need] = None if stat is None else round(stat.get_value(), 1)
    fitness = services.get_instance_manager(sims4.resources.Types.STATISTIC).get(16659)
    stat = sim_info.get_statistic(fitness, add=True)
    values[fitness.__name__] = getattr(stat, '_statistic_multiplier_increase', 'unknown')
    return values


def _hour(kinds, tight, luck, output, _connection):
    """Live one hour under some kinds, from a strength of contractions, with this luck.

    Give 'night' or 'day' among the kinds to pretend it is, and 'without' to forget what
    she ate, touched and felt lately."""
    from unittest import mock
    from gravida import moods, pregnancy
    sim_info = _active_sim_info(_connection)
    ledger = pregnancy.get_ledger(sim_info)
    pregnancy.update_care(sim_info)
    ledger.tight = tight
    commodity = sim_info.pregnancy_tracker.PREGNANCY_COMMODITY_MAP.get(sim_info.species)
    stat = sim_info.get_tracker(commodity).get_statistic(commodity)
    stat.set_value(stat.get_value() + stat.max_value / 72)
    kinds = set(kinds.replace('_', ' ').split(','))
    if 'without' in kinds:
        pregnancy._meals.pop(sim_info.sim_id, None)
    before = _need_values(sim_info)
    clock = services.time_service()
    is_day = 'night' not in kinds and ('day' in kinds or clock.is_day_time())
    with mock.patch.object(type(clock), 'is_day_time', lambda *_, **__: is_day), \
            mock.patch.object(pregnancy, 'care_conditions', lambda _: kinds), \
            mock.patch.object(pregnancy, 'early_labor_chance', lambda *_: -1), \
            mock.patch.object(pregnancy.random, 'random', lambda: luck):
        pregnancy.update_care(sim_info)
    active = [n for n in moods.MOODS + moods.PASSING if moods.mood_buff(n) is not None
              and sim_info.has_buff(moods.mood_buff(n))]
    missing = [n for n in moods.MOODS + moods.PASSING if moods.mood_buff(n) is None]
    return _log(['moon {!r}, real {}'.format(pregnancy._moon(), sorted(
        pregnancy.care_conditions(sim_info))), 'tight {}'.format(ledger.tight),
        'before {}'.format(before), 'after {}'.format(_need_values(sim_info)),
        'temper {:.1f} gloom {:.1f} magic {:.1f} stones {}'.format(
            ledger.temper, ledger.gloom, ledger.magic, _charges(sim_info)),
        'moods {} missing {}'.format(active, missing)], output)


def _stones(names, charge, nitelite, output, _connection):
    """Put objects in her pockets, by definition id, with this much charge or as they come."""
    from gravida import surroundings
    from objects.system import create_object
    sim_info = _active_sim_info(_connection)
    sim = sim_info.get_sim_instance()
    lines = []
    for name in names.split(','):
        obj = create_object(int(name))
        placed = sim.inventory_component.player_try_add_object(obj)
        stat = obj.get_stat_instance(
            services.get_instance_manager(sims4.resources.Types.STATISTIC).get(surroundings.CHARGE))
        lines.append('{} placed {} charge {}'.format(
            type(obj).__name__, placed, None if stat is None else stat.get_value()))
        if nitelite:
            value = services.get_instance_manager(
                sims4.resources.Types.OBJECT_STATE).get(surroundings.NITELITE)
            obj.set_state(value.state, value)
        if stat is not None and charge >= 0:
            stat.set_value(charge)
    lines.append('useful {}'.format(_charges(sim_info)))
    return _log(lines, output)


def _charges(sim_info):
    from gravida import surroundings
    return [(type(obj).__name__, stat and round(stat.get_value(), 1),
             bool(surroundings._is_nitelite(obj)))
            for obj, stat in surroundings.crystals(sim_info)]


def _things(definitions, output, _connection):
    """Put objects beside her, by definition id, and show what near her can break or get dirty."""
    from gravida import surroundings
    from objects.system import create_object
    sim_info = _active_sim_info(_connection)
    sim = sim_info.get_sim_instance()
    for index, name in enumerate(filter(None, definitions.split(','))):
        obj = create_object(int(name))
        spot = sim.position + sims4.math.Vector3(2 + index, 0, 1)
        obj.location = sims4.math.Location(
            sims4.math.Transform(spot, sim.orientation), sim.routing_surface)
    lines = ['home {} here {}'.format(
        sim_info.household.home_zone_id, services.current_zone().id)]
    for thing in surroundings._things_near(sim_info):
        stats = [surroundings._stat(thing, guid) for guid in (
            surroundings.BROKENNESS, surroundings.DIRTINESS)]
        if any(stats):
            lines.append('{} broken {} values {} used {}'.format(
                type(thing).__name__, surroundings._is_broken(thing),
                [stat and round(stat.get_value(), 1) for stat in stats], thing.in_use))
    return _log(lines, output)


def _magic(kind, output, _connection):
    """Break or mend something near her, as her baby would."""
    from gravida import surroundings
    act = surroundings.mend if kind == 'mend' else surroundings.break_something
    return _log(['{} {}'.format(kind, act(_active_sim_info(_connection)))], output)


def _feelings(output, _connection):
    """What the active Sim and the people near her feel, and what a baby makes of it."""
    from gravida import surroundings
    sim_info = _active_sim_info(_connection)
    sim, lines = sim_info.get_sim_instance(), []
    for other in services.sim_info_manager().instanced_sims_gen():
        lines.append('{} {} {} at {:.1f}'.format(
            other.sim_info.first_name, other.sim_info.get_mood().__name__,
            other.sim_info.get_mood_intensity(), (other.position - sim.position).magnitude()))
    lines.append('found {}'.format(sorted(surroundings.feelings(sim_info))))
    tracker = sim_info.luck_tracker
    lines.append('luck level {}'.format(tracker and tracker.try_get_luck_level_index()))
    return _log(lines, output)


def _alone(output, _connection):
    """Send everyone but the active Sim away, so nobody gets in the picture."""
    for info in _household_sims(_connection):
        if info is not _active_sim_info(_connection):
            info.get_sim_instance().destroy(cause='gravida clip test')
    return True


def _moon(phase, output, _connection):
    """Set the moon: 0 is new, 4 is full."""
    from lunar_cycle.lunar_cycle_enums import LunarPhaseType
    service = services.lunar_cycle_service()
    service.set_phase(LunarPhaseType(phase))
    output('Gravida: {!r}'.format(service.current_phase))
    return True


def _sit(output, _connection):
    """Put a dining chair beside the active Sim and send her to sit on it."""
    from interactions.aop import AffordanceObjectPair
    from interactions.context import InteractionContext
    from interactions.priority import Priority
    from objects.system import create_object
    sim = _active_sim_info(_connection).get_sim_instance()
    chair = create_object(1536)
    spot = sim.position + sims4.math.Vector3(1.5, 0, 0)
    chair.location = sims4.math.Location(
        sims4.math.Transform(spot, sim.orientation), sim.routing_surface)
    context = InteractionContext(sim, InteractionContext.SOURCE_PIE_MENU, Priority.High)
    lines = []
    for affordance in chair.super_affordances():
        if 'sit' in affordance.__name__.lower():
            result = AffordanceObjectPair(
                affordance, chair, affordance, None).test_and_execute(context)
            lines.append('{} {}'.format(affordance.__name__, result))
            if result:
                break
    return _log(lines or ['nothing to sit on'], output)


def _parts(output, _connection):
    """List what the active Sim's body is made of."""
    info = _active_sim_info(_connection)
    category, index = info.get_current_outfit()
    outfit = info.get_outfit(category, index)
    lines = ['{} {!r} {!r} age {!r}'.format(
        info.first_name, info.gender, info.current_occult_types, info.age)]
    lines.append('outfit {!r} {}'.format(category, index))
    lines.append('parts ' + ' '.join(hex(p) for p in outfit.part_ids))
    lines.append('traits ' + ' '.join(t.__name__ for t in info.trait_tracker.equipped_traits
                                      if 'Gender' in t.__name__ or 'Frame' in t.__name__))
    from gravida import shape
    lines.append('sliders ' + ' '.join('{:x}={:.2f}'.format(m.key, m.amount)
                                       for m in shape._read(info).body_modifiers))
    with open(os.path.join(_output_folder(), 'gravida_parts.txt'), 'a') as handle:
        handle.write('\n'.join(lines) + '\n\n')
    output('Gravida: wrote gravida_parts.txt')
    return True


def _describe(sim_info):
    """The mother's ledger as text lines."""
    from gravida import pregnancy
    ledger = pregnancy.get_ledger(sim_info)
    if ledger is None:
        return ['no ledger']
    lines = []
    for fetus in ledger.fetuses:
        father = services.sim_info_manager().get(fetus.father_id)
        lines.append('{} {} father {} age {:.3f} size {:.3f} care {:+.3f}{} '
                     'seed {} conceived {:.1f} occult {}'.format(
            'extra' if fetus.extra else 'first', 'boy' if fetus.is_male else 'girl',
            father.first_name if father else fetus.father_id, fetus.age, fetus.size,
            fetus.condition, ' LOST' if fetus.lost else '', fetus.seed, fetus.conceived_at, fetus.occult))
    lines.append('overdue {} in labor {}'.format(ledger.overdue, ledger.in_labor))
    lines.append('belly wanted {:.3f} shown {:.3f}'.format(
        ledger.belly(), sim_info.pregnancy_progress or 0))
    return lines


def _log(lines, output):
    with open(os.path.join(_output_folder(), 'gravida_ledger.txt'), 'a', encoding='utf-8') as handle:
        handle.write('\n'.join(lines) + '\n\n')
    for line in lines:
        output(line)
    return True


def _ledger(output, _connection):
    sim_info = _active_sim_info(_connection)
    return _log([sim_info.first_name] + _describe(sim_info), output)


def _make_room():
    from sims.household import Household
    Household.MAXIMUM_SIZE = 16  # only until the game is closed


def _two_fathers(occult_name, twins, output, _connection):
    """Make the active Sim pregnant by one man, then add an occult's twins."""
    from gravida import pregnancy
    from sims.occult.occult_enums import OccultType
    from sims.sim_info_types import Age, Gender
    from sims.sim_spawner import SimCreator, SimSpawner
    mother = _active_sim_info(_connection)
    if mother.is_pregnant:
        output('Gravida: already pregnant')
        return False
    _make_room()
    fathers = []
    for name, occult in (('Fatherone', None), ('Fathertwo', OccultType[occult_name.upper()])):
        infos, _ = SimSpawner.create_sim_infos(
            (SimCreator(gender=Gender.MALE, age=Age.YOUNGADULT, first_name=name,
                        last_name='Gravida'),), creation_source='gravida test fathers')
        if occult is not None:
            infos[0].occult_tracker.add_occult_type(occult)
        fathers.append(infos[0])
    mother.pregnancy_tracker.start_pregnancy(mother, fathers[0])
    lines = ['start ' + mother.first_name] + _describe(mother)
    added = pregnancy.conceive(mother, fathers[1], identical=twins) if twins else []
    lines += ['added {}'.format(len(added))] + _describe(mother)
    return _log(lines, output)


def _named(name):
    return next(i for i in services.sim_info_manager().values() if i.first_name.lower() == name.lower())


def _add(name, output, _connection):
    """Add one baby by a Sim, given by first name."""
    from gravida import pregnancy
    mother = _active_sim_info(_connection)
    added = pregnancy.conceive(mother, _named(name))
    return _log(['added {}'.format(len(added))] + _describe(mother), output)


def _milk(meals, nurse, output, _connection):
    """Give the active Sim dairy meals and maybe a feeding, then one hourly update."""
    from gravida import milk, pregnancy, shape
    sim_info = _active_sim_info(_connection)
    before = shape.get_amounts(sim_info)
    if nurse:
        milk.nursed(sim_info)
    for _ in range(meals):
        pregnancy.ate(sim_info, ['recipe_Drink_Snack_Milk'])
    shape.update(sim_info, int(pregnancy.now()))
    return _log(['chest {} -> {}; dairy meals {}, nursing {}'.format(
        before.get(shape.CHEST, 0), shape.get_amounts(sim_info).get(shape.CHEST, 0),
        pregnancy.dairy_meals(sim_info), milk.is_nursing(sim_info))], output)


def _older(hours, output, _connection):
    """Pretend everything so far was conceived this many hours earlier."""
    from gravida import pregnancy
    sim_info = _active_sim_info(_connection)
    for fetus in pregnancy.get_ledger(sim_info).fetuses:
        fetus.conceived_at -= hours
    return _log(['older by {}'.format(hours)] + _describe(sim_info), output)


def _odds(name, sure, output, _connection):
    """Show the chances with a partner; sure makes every allowed roll succeed."""
    import sys
    from gravida import ledger, pregnancy, woohoo
    mother, father = _active_sim_info(_connection), _named(name)
    if sure:
        ledger.CHANCES = dict.fromkeys(ledger.CHANCES, 1.0)
        ledger.CHANCE_AFTER_SUCCESS = 1.0
        woohoo._last_roll.clear()
    lines = ['share {} trying {} plain {} can father {}; {}; {}'.format(
        pregnancy.get_ledger(mother).chance(pregnancy.now()),
        woohoo._ordinary_chance(mother, True), woohoo._ordinary_chance(mother, False),
        woohoo._can_father(father), woohoo.status, woohoo.last_result)]
    module = sys.modules.get(woohoo.WW_HELPER)
    if module is not None:
        turbo = [module.TurboSim(i) for i in (mother, father)]
        lines.append('WickedWhims chance {} {} can get pregnant {}'.format(
            *[module.get_sim_current_pregnancy_chance(t) for t in turbo],
            module.can_sim_get_pregnant(turbo[0], household_limit=False)))
    return _log(lines, output)


def _ww(name, output, _connection):
    """Run WickedWhims' own pregnancy roll without its scene."""
    import sys
    from types import SimpleNamespace
    from gravida import woohoo
    mother, father = _active_sim_info(_connection), _named(name)
    module = sys.modules[woohoo.WW_HELPER]
    helper = SimpleNamespace(_get_possible_partners=lambda *_: [(father.sim_id, True)])
    result = module.SexInstancePregnancyHelper._try_impregnate_sim(
        helper, 0, module.TurboSim(mother))
    return _log(['WickedWhims {}'.format(result[:3]), woohoo.last_result]
                + _describe(mother), output)


def _log_woohoo():
    """Write down how every WooHoo interaction ends."""
    from gravida import woohoo
    from gravida.hooks import run_after
    from interactions.base.super_interaction import SuperInteraction
    from tag import Tag

    def ended(interaction):
        if Tag.Social_Woohoo in interaction.interaction_category_tags:
            _log(['ended {} by {} with {} initiated {} uncanceled {} trying {}; {}'.format(
                type(interaction).__name__, interaction.sim, interaction.target,
                getattr(interaction, 'initiated', None), interaction.uncanceled,
                Tag.Interaction_TryForBaby in interaction.interaction_category_tags,
                woohoo.last_result)], lambda line: None)
    run_after(SuperInteraction, '_post_perform', ended)


def _woohoo(name, interaction, output, _connection):
    """Send the active Sim to a double bed with a partner."""
    from interactions.context import InteractionContext
    from interactions.priority import Priority
    from objects.system import create_object
    from relationships.relationship_track import RelationshipTrack
    from tag import Tag
    mother, father = _active_sim_info(_connection), _named(name)
    for track in (RelationshipTrack.FRIENDSHIP_TRACK, RelationshipTrack.ROMANCE_TRACK):
        mother.relationship_tracker.add_relationship_score(father.sim_id, 90, track)
    sim, target = mother.get_sim_instance(), father.get_sim_instance()
    for info in _household_sims(_connection):  # nobody else may interrupt
        if info not in (mother, father):
            info.get_sim_instance().destroy(cause='gravida woohoo test')
    _log_woohoo()
    beds = [d for t in Tag if 'bed' in t.name.lower()
            for d in services.definition_manager().get_definitions_for_tags_gen({t})
            if 'beddouble' in d.cls.__name__.lower()]
    output('Gravida: {} beds'.format(len(beds)))
    bed = create_object(beds[0])
    x, z, surface = _dry_spot()
    z += 4
    spot = sims4.math.Vector3(x, terrain.get_terrain_height(x, z, surface), z)
    bed.location = sims4.math.Location(
        sims4.math.Transform(spot, sim.orientation), surface)
    output('Gravida: {} at {}'.format(bed, bed.position))
    affordance = services.get_instance_manager(
        sims4.resources.Types.INTERACTION).get(interaction)
    context = InteractionContext(sim, InteractionContext.SOURCE_SCRIPT, Priority.High)
    result = sim.push_super_affordance(affordance, target, context, picked_object=bed)
    return _log([str(result)], output)


def _age(value, output, _connection):
    """Move the active Sim's pregnancy to an age from 0 to 1."""
    from gravida import pregnancy
    sim_info = _active_sim_info(_connection)
    commodity = sim_info.pregnancy_tracker.PREGNANCY_COMMODITY_MAP.get(sim_info.species)
    stat = sim_info.get_tracker(commodity).get_statistic(commodity)
    stat.set_value(stat.max_value * value)
    pregnancy.update_belly(sim_info)
    return _log(['age {}'.format(value)] + _describe(sim_info), output)


def _care(kinds, hours, output, _connection):
    """Show what counts as care now, or live some hours under given kinds.

    kinds is separated by commas, with _ for spaces; 'now' uses the real ones.
    """
    from gravida import pregnancy
    sim_info = _active_sim_info(_connection)
    real = pregnancy.care_conditions
    lines = ['care now {}'.format(sorted(real(sim_info))), 'before'] + _describe(sim_info)
    if kinds != 'now':
        pregnancy.care_conditions = lambda _: set(kinds.replace('_', ' ').split(','))
    commodity = sim_info.pregnancy_tracker.PREGNANCY_COMMODITY_MAP.get(sim_info.species)
    stat = sim_info.get_tracker(commodity).get_statistic(commodity)
    try:
        pregnancy.update_care(sim_info)
        for _ in range(hours):
            stat.set_value(stat.get_value() + stat.max_value / 72)
            pregnancy.update_care(sim_info)
    finally:
        pregnancy.care_conditions = real
    pregnancy.update_belly(sim_info)
    return _log(lines + ['after {} hours of {}'.format(hours, kinds)] + _describe(sim_info), output)


def _eat(name, really, output, _connection):
    """Create food by its recipe's name and show how we read it, or eat it."""
    from crafting.crafting_interactions import create_craftable
    from gravida import care, pregnancy
    from interactions.context import InteractionContext
    from interactions.priority import Priority
    from sims4.resources import Types
    sim = _active_sim_info(_connection).get_sim_instance()
    recipes = services.get_instance_manager(Types.RECIPE).types.values()
    recipe = next((r for r in recipes if r.__name__.lower() == name), None)
    if recipe is None:
        return _log(['no recipe ' + name], output)
    food = create_craftable(recipe, sim)
    names = pregnancy._food_names(food)
    lines = [' '.join(names), 'kinds {}, consumable {}'.format(
        sorted(care.kinds_of_food(names)), food.has_component(pregnancy.CONSUMABLE_COMPONENT))]
    if not really:
        food.destroy(cause='Gravida probe')
        return _log(lines, output)
    food.location = sim.location
    context = InteractionContext(sim, InteractionContext.SOURCE_SCRIPT, Priority.High)
    affordance = food.get_consume_affordance(context)
    lines.append('{} {}'.format(affordance, sim.push_super_affordance(affordance, food, context)))
    return _log(lines, output)


def _moods(name, reason, output, _connection):
    """Show the active Sim's moods from Gravida, or give her one until the next hour."""
    from gravida import moods
    sim_info = _active_sim_info(_connection)
    if name in moods.PASSING:
        moods.feel(sim_info, name, reason.replace('_', ' ') or None)
    elif name:
        moods.show(sim_info, {name: reason.replace('_', ' ') or 'overdue'})
    lines = []
    for each in moods.MOODS + moods.PASSING:
        buff = moods.mood_buff(each)
        if buff is None or sim_info.has_buff(buff):
            stat = sim_info.get_statistic(buff.commodity, add=False) if buff and buff.commodity else None
            lines.append('{} {}{}'.format(
                each, 'is not installed' if buff is None else 'active',
                '' if stat is None else ', {:.0f} minutes left'.format(stat.get_value())))
    lines.append('mood {}'.format(sim_info.get_mood().__name__))
    lines.append('needs {}'.format(_need_values(sim_info)))
    return _log(lines, output)


def _pandasama(output, _connection):
    """Would the active Sim get each trait of Pandasama with our switches on and off?"""
    from gravida import pandasama, settings
    from sims4.resources import Types
    tracker = _active_sim_info(_connection).trait_tracker
    settings.get('pregnancy_loss')
    before, lines = dict(settings._values), []
    try:
        for key, switch in pandasama.SWITCHES.items():
            trait = services.get_instance_manager(Types.TRAIT).get(key)
            answers = []
            for value in (True, False):
                settings._values[switch] = value
                answers.append(trait is not None and tracker.can_add_trait(trait))
            lines.append('{}: on {}, off {}'.format(trait, *answers))
    finally:
        settings._values.update(before)
    return _log(lines, output)


def _labor(output, _connection):
    """Start early labor now, whatever the odds."""
    from gravida import pregnancy
    sim_info = _active_sim_info(_connection)
    started = pregnancy.risk_early_labor(sim_info, 1.1)
    return _log(['early labor {}'.format(started)] + _describe(sim_info), output)


def _marks(name, mark, output, _connection):
    """Show a Sim's birth trait and its effects, or give them one first."""
    from gravida import marks
    from sims4.resources import Types
    sim_info = _named(name)
    if mark:
        lines = ['added {}'.format(sim_info.add_trait(marks.birth_trait(mark)))]
    else:
        lines = []
    stats = services.get_instance_manager(Types.STATISTIC)
    for kind in marks.TRAITS:
        trait = marks.birth_trait(kind)
        if sim_info.has_trait(trait):
            for buff in trait.buffs:
                lines.append('{} active {}'.format(
                    buff.buff_type, sim_info.has_buff(buff.buff_type)))
                if not sim_info.has_buff(buff.buff_type):
                    lines.append('adding: {}'.format(sim_info.add_buff(buff.buff_type)))
    for kind in marks.TRAITS:
        lines.append('{} {}'.format(kind, marks.has_mark(sim_info, kind)))
    for key in (16656, 16654, 16659, 16720):
        stat = sim_info.get_statistic(stats.get(key))
        if stat is not None:
            lines.append('{} decay x{} skill x{}'.format(
                type(stat).__name__, stat.get_decay_rate_modifier(),
                getattr(stat, '_statistic_multiplier_increase', '?')))
    return _log(lines, output)


def _babies(output, _connection):
    """List the active Sim's children: parents, occult, traits, relationship."""
    mother = _active_sim_info(_connection)
    manager = services.sim_info_manager()
    lines = ['children of {}, pregnant {}'.format(mother.first_name, mother.is_pregnant)]
    for info in list(manager.values()):
        parents = [manager.get(i) for i in info.genealogy.get_parent_sim_ids_gen()]
        if mother not in parents:
            continue
        lines.append('{} {!r} {!r} parents {} occult {!r} household {} traits {}'.format(
            info.first_name, info.gender, info.age,
            [p.first_name if p else None for p in parents], info.occult_types,
            info.household is mother.household,
            ' '.join(t.__name__ for t in info.trait_tracker.equipped_traits
                     if 'ccult' in t.__name__ or 'Gravida' in t.__name__ or 'ersonality' in str(t.trait_type)
                     or 'ERSONALITY' in str(t.trait_type))))
        for other in parents:
            if other is not None:
                bits = info.relationship_tracker.get_all_bits(other.sim_id)
                lines.append('  to {}: {}'.format(
                    other.first_name, ' '.join(sorted(b.__name__ for b in bits))))
    return _log(lines, output)


def _birth(output, _connection):
    """Give birth at once, the way the game does for Sims out of sight."""
    _make_room()
    mother = _active_sim_info(_connection)
    tracker = mother.pregnancy_tracker
    sims = tracker._create_and_name_offspring()
    tracker.complete_pregnancy(sims)
    tracker.clear_pregnancy()
    return _babies(output, _connection)


def _flip(output, _connection):
    """Push the game's gender chance to each end and see what would be born."""
    from sims.sim_info_types import Gender
    sim_info = _active_sim_info(_connection)
    tracker = sim_info.pregnancy_tracker
    stat = sim_info.get_statistic(tracker.GENDER_CHANCE_STAT)
    original = stat.get_value()
    lines = ['{} is {} from {} to {}'.format(
        tracker.GENDER_CHANCE_STAT.__name__, original, stat.min_value, stat.max_value)]
    for value in (stat.min_value, stat.max_value, original):
        stat.set_value(value)
        tracker.create_offspring_data()
        lines.append('{}: {}'.format(value, ' '.join(
            'boy' if d.gender == Gender.MALE else 'girl' for d in tracker._offspring_data)))
        tracker._offspring_data = []
    before = _describe(sim_info)
    tracker._seed += 1  # what another mod's reroll looks like
    lines.append('same after a reroll: {}'.format(_describe(sim_info) == before))
    return _log(lines, output)


def _deliver(output, _connection):
    """Send the active Sim to give birth at a bassinet, the normal way."""
    from interactions.context import InteractionContext
    from interactions.priority import Priority
    from objects.system import create_object
    from sims.baby.baby_tuning import BabyTuning
    _make_room()
    sim = _active_sim_info(_connection).get_sim_instance()
    bassinet = create_object(next(iter(BabyTuning.BABY_BASSINET_DEFINITION_MAP.values())))
    spot = sims4.math.Vector3(sim.position.x, sim.position.y, sim.position.z + 2)
    bassinet.location = sims4.math.Location(
        sims4.math.Transform(spot, sim.orientation), sim.routing_surface)
    affordance = services.get_instance_manager(
        sims4.resources.Types.INTERACTION).get(DELIVER_BABY)
    context = InteractionContext(sim, InteractionContext.SOURCE_SCRIPT, Priority.High)
    output('Gravida: {}'.format(sim.push_super_affordance(affordance, bassinet, context)))
    return True


def _nurse(name, output, _connection):
    """List the interactions on the active Sim's youngest child, or do one."""
    from gravida import milk
    from interactions.aop import AffordanceObjectPair
    from interactions.context import InteractionContext
    from interactions.priority import Priority
    mother = _active_sim_info(_connection)
    sim, manager = mother.get_sim_instance(), services.sim_info_manager()
    child = next(i for i in sorted(manager.values(), key=lambda i: i.age)
                 if i.household is mother.household and mother.sim_id in
                 set(i.genealogy.get_parent_sim_ids_gen()))
    target = child.get_sim_instance() or services.object_manager().get(child.sim_id)
    context = InteractionContext(sim, InteractionContext.SOURCE_SCRIPT, Priority.High)
    lines = ['{} {!r} {}, nursing {}'.format(
        child.first_name, child.age, target, milk.is_nursing(mother))]
    for affordance in target.super_affordances(context):
        found = affordance.__name__
        if found.lower() == name:
            lines.append('push {}'.format(sim.push_super_affordance(affordance, target, context)))
        elif not name:
            lines.append(found)
    running = [i for i in sim.si_state if type(i).__name__ == 'baby_HeldActions']
    if name == 'now' and running:
        mixer = next(i for i in services.get_instance_manager(
            sims4.resources.Types.INTERACTION).types.values()
                     if i.__name__ == 'baby_Mixer_BabyFeed_Body_Succeed')
        pair = AffordanceObjectPair(mixer, target, running[0].affordance, running[0])
        lines.append('feed {}'.format(pair.test_and_execute(context)))
    lines.append('running {}'.format([type(i).__name__ for i in sim.si_state]))
    return _log(lines, output)


def _home(output, _connection):
    """Move the active Sim onto her own lot."""
    sim = _active_sim_info(_connection).get_sim_instance()
    spot = services.active_lot().get_default_position()
    sim.location = sims4.math.Location(
        sims4.math.Transform(spot, sim.orientation), sim.routing_surface)
    output('Gravida: moved to {}'.format(spot))
    return True


def _body(chest, hips, output, _connection):
    """Show chest and hips amounts until the mod's next hourly update."""
    from gravida import shape
    sim_info = _active_sim_info(_connection)
    if sim_info is None:
        output('Gravida: no active Sim')
        return False
    own = [(hex(m.key), round(m.amount, 2)) for m in shape._read(sim_info).body_modifiers]
    shape.set_amounts(sim_info, shape._for_form(
        sim_info, {shape.CHEST: chest, shape.HIPS: hips}))
    output('Gravida: before {}, now {}'.format(own, shape.get_amounts(sim_info)))
    return True


def _cycle(output, _connection):
    """Run the chest and hips through a real pregnancy and back, then restore."""
    from gravida import shape
    sim_info = _active_sim_info(_connection)
    if sim_info is None or sim_info.is_pregnant:
        output('Gravida: needs an active Sim who is not pregnant')
        return False
    original = sim_info.facial_attributes
    tracker = sim_info.pregnancy_tracker
    commodity = tracker.PREGNANCY_COMMODITY_MAP.get(sim_info.species)
    lines = []

    def step(label, hour):
        shape.update(sim_info, hour)
        amounts = shape.get_amounts(sim_info)
        lines.append('{}\t{}\tchest {}\thips {}\tother sliders kept {}'.format(
            label, shape.gestational_age(sim_info), amounts.get(shape.CHEST, 0),
            amounts.get(shape.HIPS, 0), len(shape._read(sim_info).body_modifiers) - len(amounts)))
        return amounts
    try:
        step('not pregnant', 0)
        tracker.start_pregnancy(sim_info, sim_info)
        tracker.enable_pregnancy()
        stat = sim_info.get_tracker(commodity).get_statistic(commodity)
        for percent in (0, 10, 25, 50, 75, 99):
            stat.set_value(stat.max_value * percent / 100)
            step('{}%'.format(percent), 1)
        shape._forget_inherited(sim_info)
        lines.append('stripped like a baby\t{}'.format(shape.get_amounts(sim_info)))
        step('again', 1)
        tracker.clear_pregnancy()
        for hour in range(0, 24 * 7, 12):
            if not step('{} h after'.format(hour), hour):
                break
    finally:
        if sim_info.is_pregnant:
            tracker.clear_pregnancy()
        lines.append('original restored exactly\t{}'.format(sim_info.facial_attributes == original))
        sim_info.facial_attributes = original
        with open(os.path.join(_output_folder(), 'gravida_cycle.tsv'), 'w') as handle:
            handle.write('\n'.join(lines) + '\n')
    output('Gravida: wrote gravida_cycle.tsv next to the mod')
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


@sims4.commands.Command('gravida.gait', command_type=_LIVE)
def gravida_gait(_connection=None):
    return _run('gravida.gait', _gait, _connection)


@sims4.commands.Command('gravida.go', command_type=_LIVE)
def gravida_go(name: str = '', hurry: int = -1, lane: float = 0.0, track: int = 0,
               place: bool = False, _connection=None):
    return _run('gravida.go', _go, _connection, name, hurry, lane, track, place)


@sims4.commands.Command('gravida.ways', command_type=_LIVE)
def gravida_ways(_connection=None):
    return _run('gravida.ways', _show_ways, _connection)


@sims4.commands.Command('gravida.belly', command_type=_LIVE)
def gravida_belly(value: float = 1.0, _connection=None):
    return _run('gravida.belly', _belly, _connection, value)


@sims4.commands.Command('gravida.belly_reset', command_type=_LIVE)
def gravida_belly_reset(_connection=None):
    return _run('gravida.belly_reset', _belly_reset, _connection)


@sims4.commands.Command('gravida.slider', command_type=_LIVE)
def gravida_slider(key: str = '0', amount: float = 1.0, _connection=None):
    return _run('gravida.slider', _slider, _connection, key, amount)


@sims4.commands.Command('gravida.cast', command_type=_LIVE)
def gravida_cast(_connection=None):
    return _run('gravida.cast', _cast, _connection)


@sims4.commands.Command('gravida.lineup', command_type=_LIVE)
def gravida_lineup(angle: float = 0.0, spacing: float = 1.0, _connection=None):
    return _run('gravida.lineup', _lineup, _connection, angle, spacing)


@sims4.commands.Command('gravida.everyone', command_type=_LIVE)
def gravida_everyone(belly: float = 0.0, chest: float = 0.0, hips: float = 0.0, _connection=None):
    return _run('gravida.everyone', _everyone, _connection, belly, chest, hips)


@sims4.commands.Command('gravida.forms', command_type=_LIVE)
def gravida_forms(_connection=None):
    return _run('gravida.forms', _forms, _connection)


@sims4.commands.Command('gravida.dress', command_type=_LIVE)
def gravida_dress(_connection=None):
    return _run('gravida.dress', _dress, _connection)


@sims4.commands.Command('gravida.mixer', command_type=_LIVE)
def gravida_mixer(key: int = 13482, _connection=None):
    return _run('gravida.mixer', _mixer, _connection, key)


@sims4.commands.Command('gravida.clip', command_type=_LIVE)
def gravida_clip(name: str = '', _connection=None):
    return _run('gravida.clip', _clip, _connection, name)


@sims4.commands.Command('gravida.swap', command_type=_LIVE)
def gravida_swap(mixer: int = 0, element: int = 0, machine: int = 0,
                 state: str = 'PregnancyBuff', _connection=None):
    return _run('gravida.swap', _swap, _connection, mixer, element, machine, state)


@sims4.commands.Command('gravida.gesture', command_type=_LIVE)
def gravida_gesture(feeling: str = 'kick_ml', _connection=None):
    return _run('gravida.gesture', _gesture, _connection, feeling)


@sims4.commands.Command('gravida.kin', command_type=_LIVE)
def gravida_kin(_connection=None):
    return _run('gravida.kin', _kin, _connection)


@sims4.commands.Command('gravida.pick', command_type=_LIVE)
def gravida_pick(name: str = '', _connection=None):
    return _run('gravida.pick', _pick, _connection, name)


@sims4.commands.Command('gravida.play', command_type=_LIVE)
def gravida_play(_connection=None):
    return _run('gravida.play', _play, _connection)


@sims4.commands.Command('gravida.stones', command_type=_LIVE)
def gravida_stones(names: str = '', charge: float = -1.0, nitelite: bool = False,
                   _connection=None):
    return _run('gravida.stones', _stones, _connection, names, charge, nitelite)


@sims4.commands.Command('gravida.things', command_type=_LIVE)
def gravida_things(definitions: str = '', _connection=None):
    return _run('gravida.things', _things, _connection, definitions)


@sims4.commands.Command('gravida.magic', command_type=_LIVE)
def gravida_magic(kind: str = 'mend', _connection=None):
    return _run('gravida.magic', _magic, _connection, kind)


@sims4.commands.Command('gravida.feelings', command_type=_LIVE)
def gravida_feelings(_connection=None):
    return _run('gravida.feelings', _feelings, _connection)


@sims4.commands.Command('gravida.nature', command_type=_LIVE)
def gravida_nature(occult: str = 'VAMPIRE', condition: float = 0.0, temper: float = 0.0,
                   _connection=None):
    return _run('gravida.nature', _nature, _connection, occult, condition, temper)


@sims4.commands.Command('gravida.haunt', command_type=_LIVE)
def gravida_haunt(name: str = '', _connection=None):
    return _run('gravida.haunt', _haunt, _connection, name)


@sims4.commands.Command('gravida.frights', command_type=_LIVE)
def gravida_frights(add: bool = False, _connection=None):
    return _run('gravida.frights', _frights, _connection, add)


@sims4.commands.Command('gravida.lamps', command_type=_LIVE)
def gravida_lamps(_connection=None):
    return _run('gravida.lamps', _lamps, _connection)


@sims4.commands.Command('gravida.hour', command_type=_LIVE)
def gravida_hour(kinds: str = 'none', tight: int = 0, luck: float = 0.0, _connection=None):
    return _run('gravida.hour', _hour, _connection, kinds, tight, luck)


@sims4.commands.Command('gravida.alone', command_type=_LIVE)
def gravida_alone(_connection=None):
    return _run('gravida.alone', _alone, _connection)


@sims4.commands.Command('gravida.moon', command_type=_LIVE)
def gravida_moon(phase: int = 0, _connection=None):
    return _run('gravida.moon', _moon, _connection, phase)


@sims4.commands.Command('gravida.sit', command_type=_LIVE)
def gravida_sit(_connection=None):
    return _run('gravida.sit', _sit, _connection)


@sims4.commands.Command('gravida.parts', command_type=_LIVE)
def gravida_parts(_connection=None):
    return _run('gravida.parts', _parts, _connection)


@sims4.commands.Command('gravida.ledger', command_type=_LIVE)
def gravida_ledger(_connection=None):
    return _run('gravida.ledger', _ledger, _connection)


@sims4.commands.Command('gravida.two_fathers', command_type=_LIVE)
def gravida_two_fathers(occult: str = 'VAMPIRE', twins: int = 2, _connection=None):
    return _run('gravida.two_fathers', _two_fathers, _connection, occult, twins)


@sims4.commands.Command('gravida.age', command_type=_LIVE)
def gravida_age(value: float = 0.0, _connection=None):
    return _run('gravida.age', _age, _connection, value)


@sims4.commands.Command('gravida.add', command_type=_LIVE)
def gravida_add(name: str = 'Male', _connection=None):
    return _run('gravida.add', _add, _connection, name)


@sims4.commands.Command('gravida.older', command_type=_LIVE)
def gravida_older(hours: float = 30.0, _connection=None):
    return _run('gravida.older', _older, _connection, hours)


@sims4.commands.Command('gravida.odds', command_type=_LIVE)
def gravida_odds(name: str = 'Male', sure: bool = False, _connection=None):
    return _run('gravida.odds', _odds, _connection, name, sure)


@sims4.commands.Command('gravida.ww', command_type=_LIVE)
def gravida_ww(name: str = 'Male', _connection=None):
    return _run('gravida.ww', _ww, _connection, name)


@sims4.commands.Command('gravida.woohoo', command_type=_LIVE)
def gravida_woohoo(name: str = 'Male', interaction: int = 13097, _connection=None):
    return _run('gravida.woohoo', _woohoo, _connection, name, interaction)


@sims4.commands.Command('gravida.care', command_type=_LIVE)
def gravida_care(kinds: str = 'now', hours: int = 0, _connection=None):
    return _run('gravida.care', _care, _connection, kinds, hours)


@sims4.commands.Command('gravida.milk', command_type=_LIVE)
def gravida_milk(meals: int = 0, nurse: bool = False, _connection=None):
    return _run('gravida.milk', _milk, _connection, meals, nurse)


@sims4.commands.Command('gravida.eat', command_type=_LIVE)
def gravida_eat(name: str = '', really: bool = False, _connection=None):
    return _run('gravida.eat', _eat, _connection, name, really)


@sims4.commands.Command('gravida.moods', command_type=_LIVE)
def gravida_moods(name: str = '', reason: str = '', _connection=None):
    return _run('gravida.moods', _moods, _connection, name, reason)


@sims4.commands.Command('gravida.pandasama', command_type=_LIVE)
def gravida_pandasama(_connection=None):
    return _run('gravida.pandasama', _pandasama, _connection)


@sims4.commands.Command('gravida.labor', command_type=_LIVE)
def gravida_labor(_connection=None):
    return _run('gravida.labor', _labor, _connection)


@sims4.commands.Command('gravida.marks', command_type=_LIVE)
def gravida_marks(name: str = '', mark: str = '', _connection=None):
    return _run('gravida.marks', _marks, _connection, name, mark)


@sims4.commands.Command('gravida.babies', command_type=_LIVE)
def gravida_babies(_connection=None):
    return _run('gravida.babies', _babies, _connection)


@sims4.commands.Command('gravida.birth', command_type=_LIVE)
def gravida_birth(_connection=None):
    return _run('gravida.birth', _birth, _connection)


@sims4.commands.Command('gravida.flip', command_type=_LIVE)
def gravida_flip(_connection=None):
    return _run('gravida.flip', _flip, _connection)


@sims4.commands.Command('gravida.deliver', command_type=_LIVE)
def gravida_deliver(_connection=None):
    return _run('gravida.deliver', _deliver, _connection)


@sims4.commands.Command('gravida.home', command_type=_LIVE)
def gravida_home(_connection=None):
    return _run('gravida.home', _home, _connection)


@sims4.commands.Command('gravida.nurse', command_type=_LIVE)
def gravida_nurse(name: str = '', _connection=None):
    return _run('gravida.nurse', _nurse, _connection, name)


@sims4.commands.Command('gravida.body', command_type=_LIVE)
def gravida_body(chest: float = 0.0, hips: float = 0.0, _connection=None):
    return _run('gravida.body', _body, _connection, chest, hips)


@sims4.commands.Command('gravida.dormant', command_type=_LIVE)
def gravida_dormant(kind: str = '', name: str = '', _connection=None):
    return _run('gravida.dormant', _dormant, _connection, kind, name)


@sims4.commands.Command('gravida.awaken', command_type=_LIVE)
def gravida_awaken(name: str = '', now: bool = False, _connection=None):
    return _run('gravida.awaken', _awaken, _connection, name, now)


@sims4.commands.Command('gravida.run', command_type=_LIVE)
def gravida_run(_connection=None):
    return _run('gravida.run', _script, _connection)


@sims4.commands.Command('gravida.offers', command_type=_LIVE)
def gravida_offers(target: str = '', *names, _connection=None):
    return _run('gravida.offers', _offers, _connection, target, names)


@sims4.commands.Command('gravida.children', command_type=_LIVE)
def gravida_children(one: str, other: str, _connection=None):
    return _run('gravida.children', _children, _connection, one, other)


@sims4.commands.Command('gravida.cycle', command_type=_LIVE)
def gravida_cycle(_connection=None):
    return _run('gravida.cycle', _cycle, _connection)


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
