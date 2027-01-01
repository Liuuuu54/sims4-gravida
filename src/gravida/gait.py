"""How she walks: the belly gives with every step, and she can run if the player lets her.

The game asks for its pregnant walk while she has one of the pregnancy buffs. We swap in our copy of
that walk. If another mod takes the pregnant walk away, there is nothing to swap, and she keeps
whatever that mod gives her.

The same buffs forbid her to run. While she hurries we leave out both the walk and the ban, so she
is as fast as anyone, but from the second trimester on she holds her belly. Labor has a buff of its own, which we leave alone.
"""
from types import SimpleNamespace

import routing
import services
from buffs.buff import Buff
from routing.walkstyle.walkstyle_behavior import WalksStyleBehavior
from routing.walkstyle.walkstyle_enums import (WalkStyleRunAllowedFlags,
                                               WalkstyleBehaviorOverridePriority)
from routing.walkstyle.walkstyle_tuning import Walkstyle
from sims.pregnancy.pregnancy_tracker import PregnancyTracker
from sims.sim_info_types import Age
from sims4.math import Vector3
from sims4.resources import Types
from zone import Zone

from gravida import settings
from gravida.hooks import replace, run_after
from gravida.ids import fnv32, fnv64
from gravida.needs import TRIMESTERS
from gravida.pregnancy import gestational_age, get_ledger

PREGNANT_WALK = fnv32('WalkPregnant')
# From this age on: the name of the walk. tools/motion/walk.py makes them.
WALKS = ((2 / 3, 'WalkGravida3'),)
RUNS = ((2 / 3, 'JogGravida3'), (1 / 3, 'JogGravida2'))  # and of the run, by tools/motion/run.py
# How much of the way strains her. Vampires run by their powers, which is easier on her. A flying
# fairy is not in the list: nothing shakes the belly.
EFFORT = {fnv32(name): 1.0 for name in (
    'Run', 'RunSlow', 'RunPanic', 'RunBlizzard', 'RunEnergyBoost', 'Jog', 'RunWerewolf',
    'RunWerewolfAbility', *(name for _, name in RUNS))}
EFFORT[fnv32('RunVampire')] = 0.5
# Others only run outdoors, and only far. The player asked her to, so she also does it for less.
HURRY = dict(
    walkstyle_behavior_priority=WalkstyleBehaviorOverridePriority.DEFAULT,
    run_required_total_distance=8, run_required_segment_distance=4,
    short_walkstyle=None, wading_walkstyle=None,
    additional_run_flags=(WalkStyleRunAllowedFlags.RUN_ALLOWED_INDOORS
                          | WalkStyleRunAllowedFlags.RUN_ALLOWED_OUTDOORS),
    removed_run_flags=0)


def pick(age, ways=WALKS):
    """The name of the walk or run for this far into a pregnancy, or None for the game's own."""
    return next((name for start, name in sorted(ways, reverse=True) if age is not None and age >= start), None)


def _known(sim, ways):
    """Our walk or run for her, or None. The game knows only those it found when it started."""
    name = pick(gestational_age(sim.sim_info), ways)
    if name is None or sim.sim_info.age < Age.YOUNGADULT:
        return None
    way = Walkstyle(name, fnv32(name))
    return way if routing.has_walkstyle_info(way, *sim.routing_component._get_walkstyle_key()) else None


def _combine(original, behavior, highest, walks, *args, **kwargs):
    """The game knows which walks go together, such as a pregnant fairy's hover, but not ours."""
    ours = {fnv32(name) for _, name in WALKS}
    theirs = Walkstyle('WalkPregnant', PREGNANT_WALK)
    highest, *walks = [theirs if int(walk) in ours else walk for walk in (highest, *walks)]
    return original(behavior, highest, walks, *args, **kwargs)


def _carried(sim_info):
    """Her ledger, or None. Asked for every walk, so it has to be quick."""
    tracker = sim_info.pregnancy_tracker
    ledger = getattr(tracker, 'gravida_ledger', None)
    return ledger if ledger is not None and tracker.is_pregnant else None


def _hurried(sim_info):
    """The same, but only while she hurries."""
    ledger = _carried(sim_info)
    return ledger if ledger is not None and ledger.hurries else None


def _swap(buff):
    request = buff._walkstyle_request
    if request is not None and buff.guid64 in TRIMESTERS:
        sim = request._obj()
        if sim is not None and _hurried(sim.sim_info) is not None:
            buff._release_walkstyle()
            return
    if request is None or int(request.walkstyle) != PREGNANT_WALK or not settings.get('belly_movement'):
        return
    sim = request._obj()
    if sim is None or sim.sim_info.age < Age.YOUNGADULT:
        return
    walk = _known(sim, WALKS)
    if walk is not None:
        request.stop()
        request.walkstyle = walk
        request.start()


def set_hurry(sim_info, hurries):
    ledger = get_ledger(sim_info)
    if ledger is None:
        return
    ledger.hurries = hurries
    _show_pace(sim_info, hurries)
    sim = sim_info.get_sim_instance()
    for buff in list(sim_info.Buffs):
        if sim is not None and buff.guid64 in TRIMESTERS:
            buff._release_walkstyle()
            buff._apply_walkstyle(sim)  # and _swap has its say


def _show_pace(sim_info, hurries):
    """The menu offers one of its two paces by this hidden buff. The game does not save it."""
    buff = services.get_instance_manager(Types.BUFF).get(fnv64('Gravida_Buff_Hurrying'))
    if buff is None or sim_info.has_buff(buff) == hurries:
        return
    if hurries:
        sim_info.add_buff(buff)
    else:
        sim_info.remove_buff_by_type(buff)


def _after_loading(_zone):
    for sim in list(services.sim_info_manager().instanced_sims_gen()):
        if _hurried(sim.sim_info) is not None:
            set_hurry(sim.sim_info, True)


def _overrides(original, behavior, actor):
    if not actor.is_sim or _hurried(actor.sim_info) is None:
        return original(behavior, actor)
    # Everything else that keeps her from running still does.
    kept = [buff.walkstyle_behavior_override for buff in actor.get_active_buff_types()
            if buff.guid64 not in TRIMESTERS]
    return tuple(each for each in kept if each is not None) + (
        SimpleNamespace(run_walkstyle=_known(actor, RUNS), **HURRY),)


def _strain(nodes):
    """Metres of the way that strain her, by how she covers them."""
    return sum((Vector3(*node.position) - Vector3(*following.position)).magnitude_2d()
               * EFFORT.get(int(node.walkstyle), 0) for node, following in zip(nodes, nodes[1:]))


def _set_out(original, behavior, actor, path, time_offset=None):
    result = original(behavior, actor, path, time_offset=time_offset)
    # With an offset it is a way she is on already, and that has been counted.
    if time_offset is None and actor.is_sim:
        ledger = _carried(actor.sim_info)
        if ledger is not None:
            ledger.ran += _strain(list(path.nodes))
    return result


run_after(Buff, '_apply_walkstyle', _swap)
run_after(Zone, 'on_loading_screen_animation_finished', _after_loading)
run_after(PregnancyTracker, 'clear_pregnancy',
          lambda tracker: _show_pace(tracker._sim_info, False))
replace(WalksStyleBehavior, 'get_combo_replacement', _combine)
replace(WalksStyleBehavior, '_get_walkstyle_overrides', _overrides)
replace(WalksStyleBehavior, 'apply_walkstyle_to_path', _set_out)
