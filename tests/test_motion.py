"""The gestures written here, on a skeleton made up for the test."""
import os
import random
import re
import struct
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path[:0] = [os.path.join(ROOT, 'src'), os.path.join(ROOT, 'tools', 'motion')]

try:
    import numpy as np
except ImportError:
    raise unittest.SkipTest('the package builder needs numpy')

import check_clip
import choreography
import clip_writer
import clothes
import field
import reactions
import run
import stirs
import walk
from bones import BONES, HELD, HOLD, LENT, OLD, fnv32, rest
from codec import PLACES, TURNS, pack_places, pack_turns, unpack
from gravida import womb
from gravida.gesture_data import OWN
from gravida.ledger import Fetus
from gravida.stir_data import OCCULT_STIRS, seconds
from rig import extend, parse
from skeleton import between, inv, mul, turn


def skeleton(*names):
    """A chain of bones in the game's format."""
    data = struct.pack('<3I', 4, 1, len(names))
    for i, name in enumerate(names):
        data += struct.pack('<10fI', 0, 0.1 * i, 0, 0, 0, 0, 1, 1, 1, 1, len(name)) + name.encode()
        data += struct.pack('<iiII', i, i - 1, fnv32(name), 0)
    return data + b'the rest'


class RigTests(unittest.TestCase):
    def test_bones_are_added_once(self):
        old = skeleton('b__ROOT__', 'b__Pelvis__', 'b__Spine0__')
        new = extend(old)
        bones, tail = parse(new)
        self.assertEqual([b['name'] for b in bones[3:]], [bone[0] for bone in BONES.values()] + [HOLD])
        self.assertEqual(tail, b'the rest')
        self.assertEqual(extend(new), new)
        for bone, key in zip(bones[3:], BONES):
            self.assertEqual(bones[bone['parent']]['name'], BONES[key][1])
            self.assertEqual(bones[bone['opposite']]['name'], BONES[BONES[key][2]][0])
            np.testing.assert_allclose(bone['floats'][:3], rest(key), atol=1e-6)

    def test_hands_hold_on_to_the_belly_where_they_did_before(self):
        old = skeleton('b__ROOT__', 'b__Spine0__', HELD[0], 'b__Pelvis__')
        new = extend(old)
        self.assertEqual(extend(new), new)
        bones, _ = parse(new)
        self.assertTrue(all(bone['parent'] < i for i, bone in enumerate(bones)))
        self.assertEqual([b['name'] for b in bones[:4]], ['b__ROOT__', 'b__Spine0__', OLD.format(HELD[0]), 'b__Pelvis__'])
        self.assertEqual(bones[bones[-1]['parent']]['name'], HOLD)
        self.assertEqual((bones[-1]['name'], bones[-1]['floats']), (HELD[0], bones[2]['floats']))

    def test_belly_bones_stay_within_the_reach_of_masks(self):
        old = skeleton('b__ROOT__', 'b__Spine0__', 'b__Pelvis__', *LENT.values())
        new = extend(old)
        self.assertEqual(extend(new), new)
        bones, _ = parse(new)
        names = [bone['name'] for bone in bones]
        self.assertTrue(all(bone['parent'] < i for i, bone in enumerate(bones)))
        for i, (key, slot) in enumerate(LENT.items()):
            self.assertEqual(names[3 + i], BONES[key][0])
            self.assertGreaterEqual(names.index(slot), len(parse(old)[0]))

    def test_other_bodies_are_left_alone(self):
        self.assertIsNone(extend(skeleton('b__ROOT__', 'b__Tail__')))


class CodecTests(unittest.TestCase):
    def test_there_and_back(self):
        rng = np.random.default_rng(1)
        for pack, kind, width, near in ((pack_places, PLACES, 3, 2e-3), (pack_turns, TURNS, 4, 3e-4)):
            rows = [(t, tuple(row)) for t, row in enumerate(rng.uniform(-1, 1, (20, width)))]
            offset, scale, frames = pack(rows)
            back = unpack(frames, 0, kind, offset, scale, len(rows))
            np.testing.assert_allclose([r for _, r in back], [r for _, r in rows], atol=near)


class FieldTests(unittest.TestCase):
    def test_weights_follow_the_place_alone(self):
        spots = np.array([(x, y, z) for x in (-0.3, -0.1, 0, 0.1) for y in (0.8, 1.05, 1.14, 1.4)
                          for z in (-0.1, 0.1)])
        found = field.weights(spots)
        self.assertTrue((found >= 0).all() and (found.sum(axis=1) <= 1).all())
        self.assertTrue(((found > 0).sum(axis=1) <= 3).all())
        self.assertTrue((found[spots[:, 2] < 0] == 0).all())


class Cloth:
    """A few points on her front, held by the bones named."""

    def __init__(self, names, points):
        self.bone_hashes, self.points = [clothes.fnv32(name) for name in names], np.array(points)

    def get(self, kind):
        return self.points


class HipsTests(unittest.TestCase):
    def test_the_hips_carry_the_belly_and_nothing_gets_lost(self):
        cloth = Cloth(['b__Spine0__', 'b__Pelvis__', 'b__Spine1__', 'b__L_Thigh__', 'b__R_Thigh__'],
                      [(0, 1.14, 0.1), (0, 1.14, 0.1), (0, 1.14, 0.1), (0, 1.14, -0.1), (0, 1.40, 0.1)])
        bones = np.array([[0, 1, 0, 0], [0, 0, 0, 0], [0, 2, 3, 4], [0, 1, 0, 0], [0, 2, 0, 0]])
        weights = np.array([[155, 100, 0, 0], [255, 0, 0, 0], [100, 50, 50, 55], [155, 100, 0, 0], [155, 100, 0, 0]])
        clothes._to_the_hips(cloth, bones, weights)
        self.assertEqual(weights.sum(1).tolist(), [255] * 5)
        held = [sum(w for b, w in zip(*row) if b == 1) for row in zip(bones, weights)]
        self.assertEqual(held, [255, 255, 100, 100, 0])  # her back and her ribs stay as they were

    def test_hips_are_added_where_a_piece_has_none(self):
        cloth = Cloth(['b__Spine0__'], [(0, 1.14, 0.1)])
        bones, weights = np.zeros((1, 4), int), np.array([[255, 0, 0, 0]])
        clothes._to_the_hips(cloth, bones, weights)
        self.assertEqual(cloth.bone_hashes[bones[0, 0]], clothes.PELVIS_HASH)

    def test_every_belly_bone_hangs_from_the_hips(self):
        self.assertEqual({parent for _, parent, *_ in BONES.values()}, {'b__Pelvis__'})


class WalkTests(unittest.TestCase):
    def test_the_belly_gives_a_little_and_every_step_joins_the_next(self):
        step = np.arange(13) / 12
        up = walk.give(0.02 * np.sin(2 * np.pi * step))
        self.assertEqual(len(up), 13)
        self.assertAlmostEqual(up[0], up[-1])
        self.assertTrue(0.002 < np.abs(up).max() < 0.008)
        side = walk.give(-0.03 * np.cos(np.pi * step), mirrored=True)
        self.assertAlmostEqual(side[0], -side[-1])

    def test_the_mod_asks_for_the_walks_that_are_built(self):
        with open(os.path.join(ROOT, 'src', 'gravida', 'gait.py'), encoding='utf-8') as handle:
            asked = set(re.findall(r"'(WalkGravida\d)'", handle.read()))
        self.assertEqual(asked, {'WalkGravida{}'.format(level) for level in walk.SHOWN})

    def test_the_mod_asks_for_the_runs_that_are_built(self):
        with open(os.path.join(ROOT, 'src', 'gravida', 'gait.py'), encoding='utf-8') as handle:
            asked = set(re.findall(r"'(JogGravida\d)'", handle.read()))
        self.assertEqual(asked, {'JogGravida{}'.format(level) for level in run.HOLDS})
        for sex, short in run.SEXES.items():
            self.assertEqual(len(short.format(2)), len(sex))

    def test_our_name_is_as_long_as_the_old_one(self):
        for level in walk.SHOWN:
            self.assertEqual(walk._renamed(b'WalkPregnant a_loco_walk_pregnant_x', level),
                             'WalkGravida{0} a_loco_walk_gravida{0}_x'.format(level).encode())

    def test_a_belly_at_rest_stays_where_it_is(self):
        np.testing.assert_allclose(walk.give(np.full(13, 1.1)), 0, atol=1e-12)


class StirTests(unittest.TestCase):
    def test_every_stir_starts_and_ends_with_a_quiet_belly_and_never_jumps(self):
        for name, stir in stirs.stirs().items():
            belly, palms = stirs.frames(*stir)
            for rows in (*belly.values(), *palms.values()):
                np.testing.assert_allclose(rows[[0, -1]], 0, atol=1e-9, err_msg=name)
                self.assertLess(np.linalg.norm(np.diff(rows, axis=0), axis=1).max(), 0.025, name)
                self.assertLess(np.linalg.norm(rows, axis=1).max(), stirs.MOST, name)

    def test_the_skin_comes_out_where_the_baby_pushes(self):
        for spot in stirs.SPOTS.values():
            moved = stirs.bump(*spot, 1)
            self.assertGreater(stirs.skin(moved, *spot)[2], 0.01)
            other = stirs.skin(moved, -0.08 if spot[0] >= 0 else 0.08, 1.13)
            self.assertLess(np.linalg.norm(other), 0.5 * np.linalg.norm(stirs.skin(moved, *spot)))

    def test_both_sides_do_the_same(self):
        found = stirs.stirs()
        left, right = (stirs.frames(*found[name])[0] for name in ('relay_lr', 'relay_rl'))
        np.testing.assert_allclose(left['UL'] * (-1, 1, 1), right['UR'], atol=1e-9)


class GestureTests(unittest.TestCase):
    def test_softening_takes_out_shaking_and_keeps_the_way(self):
        second = np.arange(120) / 30
        slow, shaking = second[:, None] * 0.01, 0.01 * np.sin(2 * np.pi * 6 * second)[:, None]
        found = choreography.soften(slow + shaking, 0.12)[15:-15]
        self.assertLess(np.abs(found - slow[15:-15]).max(), 0.001)

    def test_curves_pass_through_their_keys_and_never_overshoot(self):
        keys = ((0, 0), (0.4, 1), (0.6, 1), (1.5, -2), (2, 0))
        at = choreography.curve(*keys)
        for second, value in keys:
            self.assertAlmostEqual(at(second), value)
        values = [at(t / 100) for t in range(201)]
        self.assertTrue(-2 <= min(values) and max(values) <= 1)

    def test_the_mod_and_the_choreography_agree(self):
        self.assertEqual(set(reactions.MOVES), set(OWN))

    def test_the_mod_only_asks_for_movements_that_exist(self):
        rng, asked = random.Random(2), set()
        for seed in range(4000):
            babies = [Fetus(1, 0, seed + i, False, age=0.9, natural=1.0) for i in range(rng.choice((1, 1, 1, 2, 3)))]
            asked.add(womb.stir(babies, (), rng))
        self.assertEqual(asked | {'answer'} | set(OCCULT_STIRS.values()), set(stirs.stirs()))
        for name, (long, _) in stirs.stirs().items():
            self.assertAlmostEqual(seconds(name), stirs.LEAD + long + stirs.REST, msg=name)

    def test_the_belly_gives_way_all_around_a_push(self):
        found = {key: np.linalg.norm(move) for key, move in field.bulge(0.084, 1.16).items()}
        self.assertEqual(max(found, key=found.get), 'ML')
        self.assertTrue(all(found[key] > 0.3 * found['ML'] for key in ('UL', 'MC', 'LL')))
        self.assertLess(found['ML'], 0.03)

    def test_turns(self):
        q = between((1, 0, 0), (0, 1, 0))
        np.testing.assert_allclose(turn(q, (1, 0, 0)), (0, 1, 0), atol=1e-9)
        np.testing.assert_allclose(mul(q, inv(q)), (0, 0, 0, 1), atol=1e-9)


class WriterTests(unittest.TestCase):
    def test_the_header_is_what_the_game_expects(self):
        names = ['b__ROOT__', 'b__ROOT_bind__', 'b__Pelvis__', 'b__Spine0__']
        names += ['b__{}_{}'.format(s, n) for s in 'LR' for n in
                  ('Hand__', 'Foot__', 'BellyTarget_slot', 'HandDangle_slot', 'ThighFrontTarget_slot')]
        from skeleton import Rig
        rig = Rig(extend(skeleton(*names)))
        still = rig.rest()
        hands = {hand: [0.0, 0.5, 1.0] for hand in clip_writer.HANDS}
        template = struct.pack('<I', 18) + bytes(52) + bytes(8) + bytes(4) + b'_pilC3S_'
        bulges = {bone[0]: [rest(key)] * 3 for key, bone in BONES.items()}
        clip, header = clip_writer.write(rig, template, 'a_test_x', [still] * 3, hands, bulges,
                                         [(0.1, 'a_sound')])
        for data in (clip, header):
            out = check_clip.check(data, 'a_test_x')
            self.assertEqual(len(out['events']), 1)
        self.assertAlmostEqual(struct.unpack_from('<f', clip, 8)[0], 2 / 30, places=6)

        # A clip in which she sits lends how her hips hold on to the chair.
        hips = fnv32('b__ROOT_bind__'), 0.25, 1.0, 2, PLACES, 27, bytes(16)
        moving = fnv32('b__Spine0__'), 0.0, 1.0, 1, PLACES, 1, bytes(8)
        seat = template[:-8] + clip_writer._blob([hips, moving], b'a_seat\0gravida\0', 6, 1 / 30, 2)[4:]
        clip, _ = clip_writer.write(rig, template, 'a_test_seated_x', [still] * 3, hands, bulges, seat=seat)
        out = check_clip.check(clip, 'a_test_seated_x')
        self.assertEqual(out['others'], ['x', clip_writer.CHAIR])
        kept = [row for row in clip_writer._raw(clip) if row[0] == hips[0] and row[5] >= 14]
        self.assertEqual(kept, [hips[:3] + (1,) + hips[4:6] + (bytes(8),)])


    def test_a_clip_of_the_game_keeps_what_we_do_not_know(self):
        from skeleton import Rig, pose
        names = ['b__ROOT__', 'b__ROOT_bind__', 'b__Pelvis__', 'b__Spine0__']
        names += ['b__{}_{}'.format(s, n) for s in 'LR' for n in
                  ('Hand__', 'Foot__', 'BellyTarget_slot', 'HandDangle_slot')]
        rig = Rig(extend(skeleton(*names)))
        odd = 12345, 0.0, 1.0, 3, 3, 1, bytes(range(12))
        texts = b'a_old\0x.ma\0'
        words = clip_writer._text
        outer = (struct.pack('<I', 18) + bytes(52) + words('a_old') + words('x') + struct.pack('<2I', 0, 1)
                 + struct.pack('<2H', 1, 0) + words('x') + words('b__ROOT__') + struct.pack('<I', 0) + bytes(8))
        old = outer + clip_writer._blob([odd], texts, 5, 1 / 30, 3, b'numbers!')
        place, rot = rig.rest()
        place['b__Spine0__'] = place['b__Spine0__'] + (0.01, 0, 0)
        hands = {hand: [1.0] * 3 for hand in clip_writer.HANDS}
        new, top = clip_writer.rewrite(rig, old, old, 'a_old', 'a_new', [(place, rot)] * 3, hands, {})
        for data in (new, top):
            self.assertIn(odd, list(clip_writer._raw(data)))
            self.assertEqual(clip_writer._palette(data), b'numbers!')
            self.assertEqual(len(check_clip.check(data, 'a_new')['targets']), len(clip_writer.TARGETS))
        np.testing.assert_allclose(pose(rig, new, 1)[0]['b__Spine0__'], place['b__Spine0__'], atol=1e-3)


if __name__ == '__main__':
    unittest.main()
