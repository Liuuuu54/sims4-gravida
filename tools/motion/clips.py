"""Every clip written here, as resources for Gravida_Tuning.package."""
from concurrent.futures import ProcessPoolExecutor
import os

from bones import CLIP, CLIP_HEADER, HUMAN_RIG, RIG
from choreography import Lying, Seated
from formats import find_resource, fnv64
from gravida.gesture_data import LYING, OWN
import clip_writer
import reactions
from rig import extend
from skeleton import Rig, pose

# The game's relaxed stance: the first frame of this clip.
STANCE = 'a_motive_hunger_idle_twoHandTummyRub_x'
SEAT = 'a_motive_hunger_idle_twoHandTummyRub_seated_x'
BED = 'a2o_bed_relax_idle_breathe_x'  # the bed and she have the same origin


def clip_name(gesture):
    return 'a_gravida_' + gesture + '_x'  # gestures end in _seated when she sits, in _lying on a bed


def _seat(game):
    return find_resource(game, CLIP, fnv64(SEAT))[0]


def performances(game, only=()):
    """The skeleton, the clip that lends its stance, and each gesture's name and frames, standing, seated and lying."""
    rig = Rig(extend(find_resource(game, RIG, HUMAN_RIG)[0]))
    template, _ = find_resource(game, CLIP, fnv64(STANCE))
    stance = pose(rig, template, 0)[:2]
    seat = Seated(pose(rig, _seat(game), 0)[:2], stance)
    bed = Lying(pose(rig, find_resource(game, CLIP, fnv64(BED))[0], 0)[:2], stance)
    jobs = [(name + ending, name, where) for where, ending, names in
            ((stance, '', OWN), (seat, '_seated', OWN), (bed, '_lying', LYING)) for name in names]
    jobs = [job for job in jobs if not only or job[0] in only]
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        found = list(pool.map(reactions.perform_one, [job[1] for job in jobs], [rig] * len(jobs), [job[2] for job in jobs]))
    return rig, template, [(job[0], each) for job, each in zip(jobs, found)]


def build(game):
    rig, template, gestures = performances(game)
    resources, seat = {}, _seat(game)
    for gesture, performance in gestures:
        name = clip_name(gesture)
        clip, header = clip_writer.write(rig, template, name, *performance, seat=seat if gesture.endswith('_seated') else None)
        resources[CLIP, 0, fnv64(name)] = clip
        resources[CLIP_HEADER, 0, fnv64(name)] = header
    return resources
