"""Body language of the pregnancy, keyframe by keyframe. Nothing here is taken from a clip of the
game except the relaxed stance that every standing animation starts from and returns to."""
import math

import numpy as np

import field
from bones import BONES, in_parent, rest as rest_place
from skeleton import about, between, inv, mul, turn, unit

FPS = 30
UP, FRONT, LEFT = np.eye(3)  # axes of the spine bones
# How far she smiles at the end. Her attitude to the babies will decide this one day.
SMILE = 0.45
# How far the elbows stay out, so that the forearms clear a belly with three babies.
APART = {'kick': 0.3, 'roll': 0.5, 'soothe': 0.5, 'many': 1.5}
MOST = 0.030  # metres; the furthest that several kicks at once push out
HEAVY = 0.12  # seconds; how slowly hands and shoulders give way
# A hard belly draws together into a ball: higher and further out in the middle, narrower at the sides.
TIGHT = {'MC': (0, 0.004, 0.026), 'UC': (0, 0.002, 0.022), 'UL': (-0.006, 0, 0.012), 'UR': (0.006, 0, 0.012),
         'ML': (-0.010, 0.002, 0.006), 'MR': (0.010, 0.002, 0.006), 'LL': (-0.006, 0.008, 0.010), 'LR': (0.006, 0.008, 0.010)}
FINGERS = ('Index', 'Mid', 'Ring', 'Pinky')
# Where a palm goes for each part of the belly, for a Sim who is not pregnant: left, up.


def curve(*keys):
    """Smooth curve through (second, value) keys that never overshoots them."""
    t = np.array([k[0] for k in keys], float)
    v = np.array([k[1] for k in keys], float)
    step = np.diff(v, axis=0) / np.diff(t).reshape((-1,) + (1,) * (v.ndim - 1))
    slope = np.zeros_like(v)
    a, b = step[:-1], step[1:]
    with np.errstate(divide='ignore', invalid='ignore'):
        slope[1:-1] = np.where(a * b > 0, 2 * a * b / (a + b), 0)

    def at(now):
        now = min(max(now, t[0]), t[-1])
        i = min(np.searchsorted(t, now, 'right') - 1, len(t) - 2)
        h = t[i + 1] - t[i]
        u = (now - t[i]) / h
        return (v[i] * (1 + 2 * u) * (1 - u) ** 2 + slope[i] * h * u * (1 - u) ** 2
                + v[i + 1] * u * u * (3 - 2 * u) + slope[i + 1] * h * u * u * (u - 1))
    return at


def soften(rows, seconds):
    """Take the shaking out of a movement: whatever is over in less than about this time fades."""
    rows = np.asarray(rows, float)
    reach = int(math.ceil(3 * seconds * FPS))
    share = np.exp(-0.5 * (np.arange(-reach, reach + 1) / (seconds * FPS)) ** 2)
    padded = np.concatenate([np.repeat(rows[:1], reach, 0), rows, np.repeat(rows[-1:], reach, 0)])
    return np.stack([np.convolve(column, share / share.sum(), 'valid') for column in padded.T], 1)


def blend(a, b, t):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return unit(a + ((b if a @ b >= 0 else -b) - a) * t)


def frame(fingers, palm):
    """Rotation of a hand whose fingers point one way and whose palm faces another."""
    x = unit(fingers)
    y = unit(np.asarray(palm, float) - x * (np.asarray(palm, float) @ x))
    m = np.column_stack([x, y, np.cross(x, y)])
    w = math.sqrt(max(0.0, 1 + np.trace(m))) / 2
    if w > 0.05:
        return unit([(m[2, 1] - m[1, 2]) / (4 * w), (m[0, 2] - m[2, 0]) / (4 * w), (m[1, 0] - m[0, 1]) / (4 * w), w])
    values, vectors = np.linalg.eigh(np.array([
        [m[0, 0] - m[1, 1] - m[2, 2], m[0, 1] + m[1, 0], m[0, 2] + m[2, 0], m[2, 1] - m[1, 2]],
        [0, m[1, 1] - m[0, 0] - m[2, 2], m[1, 2] + m[2, 1], m[0, 2] - m[2, 0]],
        [0, 0, m[2, 2] - m[0, 0] - m[1, 1], m[1, 0] - m[0, 1]], [0, 0, 0, np.trace(m)]]), UPLO='U')
    return vectors[:, -1]


class Actor:
    """One frame of a body: start from the stance, bend it, then put hands and feet where they belong."""

    def __init__(self, rig, stance, twists=None):
        self.rig = rig
        self.twists = {} if twists is None else twists  # of the frame before, which this one replaces
        self.stance = stance
        self.place = {k: np.array(v, float) for k, v in stance[0].items()}
        self.rot = {k: np.array(v, float) for k, v in stance[1].items()}
        self.feet = {side: rig.world(*stance, 'b__{}_Foot__'.format(side)) for side in 'LR'}

    def world(self, bone):
        return self.rig.world(self.place, self.rot, bone)

    def bend(self, bone, forward=0.0, turn_left=0.0, lean_right=0.0):
        bone = 'b__' + bone + '__'
        extra = mul(mul(about(UP, turn_left), about(FRONT, lean_right)), about(LEFT, forward))
        self.rot[bone] = mul(self.rot[bone], extra)

    def shift(self, bone, up=0.0, front=0.0, left=0.0):
        self.place['b__' + bone + '__'] = self.place['b__' + bone + '__'] + (up, front, left)

    def _limb(self, upper, lower, end, goal, hint, knee):
        """Two bones that reach a goal, bending towards the hint."""
        place, rot, rig = self.place, self.rot, self.rig
        start, _ = self.world(upper)
        a, b = np.linalg.norm(place[lower]), np.linalg.norm(place[end])
        line = goal - start
        reach = min(np.linalg.norm(line), (a + b) * 0.998)
        line = unit(line)
        out = unit(np.asarray(hint, float) - line * (np.asarray(hint, float) @ line))
        cos = (a * a + reach * reach - b * b) / (2 * a * reach)
        joint = start + line * a * cos + out * a * math.sqrt(max(0.0, 1 - cos * cos))
        towards = (start + line * reach) - joint
        world = frame(joint - start, -towards if knee else towards)
        rot[upper] = mul(inv(self.world(rig.parent[upper])[1]), world)
        rot[lower] = mul(inv(world), mul(between(joint - start, towards), world))
        return joint, turn(world, FRONT)

    def reach(self, side, wrist, facing, elbow):
        n = 'b__{}_{}__'.format
        joint, y = self._limb(n(side, 'UpperArm'), n(side, 'Forearm'), n(side, 'Hand'), wrist, elbow, False)
        self.rot[n(side, 'Hand')] = mul(inv(self.world(n(side, 'Forearm'))[1]), facing)
        self._pole(n(side, 'ArmExportPole'), joint - y)
        for whole, half, share in (('Hand', 'ForearmTwist', 0.5), ('UpperArm', 'ShoulderTwist', -0.5)):
            change = mul(inv(self.stance[1][n(side, whole)]), self.rot[n(side, whole)])
            angle = 2 * math.degrees(math.atan2(change[0], change[3]))
            # Go on from the frame before: past half a turn it must not flip to the other side.
            before = self.twists.get((side, half), 0.0)
            angle = self.twists[side, half] = before + (angle - before + 180) % 360 - 180
            self.rot[n(side, half)] = mul(self.stance[1][n(side, half)], about(UP, share * angle))

    def stand(self):
        """Keep both feet where they were; the knees take up the difference."""
        for side in 'LR':
            n = ('b__' + side + '_{}__').format
            where, facing = self.feet[side]
            joint, y = self._limb(n('Thigh'), n('Calf'), n('Foot'), where, (0.05 if side == 'L' else -0.05, 0, 1), True)
            self.rot[n('Foot')] = mul(inv(self.world(n('Calf'))[1]), facing)
            self._pole(n('LegExportPole'), joint + 0.62 * y)

    def _pole(self, bone, where):
        p, q = self.world(self.rig.parent[bone])
        self.place[bone] = turn(inv(q), where - p)

    def fingers(self, side, relaxed, curl, spread):
        """relaxed 1 leaves the stance alone, 0 is a hand with the given curl and spread in degrees."""
        for i, finger in enumerate(FINGERS):
            for joint, share in enumerate((1.0, 0.8, 0.5)):
                bone = 'b__{}_{}{}__'.format(side, finger, joint)
                fan = (1.5 - i) * spread * (1 if side == 'L' else -1) if joint == 0 else 0
                goal = mul(mul(self.rig.rot[bone], about(FRONT, fan)), about(LEFT, curl * share))
                self.rot[bone] = blend(goal, self.stance[1][bone], relaxed)


class Belly:
    """The front of the body in the stance, to lay hands on. It follows the lower back."""

    # How far forward it is, in powers of the distance from its middle: rows for left squared,
    # columns for up, both in tenths of a metre.
    DEPTH = ((0.1090, 0.0007, 0.0072, 0.0063, -0.0059),
         (-0.0131, 0.0042, -0.0328, -0.0116, 0.0127),
         (-0.0240, -0.0643, 0.0083, 0.0226, -0.0006),
         (0.0056, 0.0300, 0.0075, -0.0089, -0.0042))

    def at(self, left, up):
        x, y = min(max(left / 0.1, -1.3), 1.3) ** 2, min(max((up - 1.12) / 0.1, -1.3), 1.4)
        return sum(value * x ** i * y ** j for i, row in enumerate(self.DEPTH) for j, value in enumerate(row))

    def spot(self, left, up):
        """A point on the skin and the direction straight out of it."""
        e = 0.03
        slope = (self.at(left + e, up) - self.at(left - e, up)) / (2 * e), (self.at(left, up + e) - self.at(left, up - e)) / (2 * e)
        return np.array([left, up, self.at(left, up)]), unit([-slope[0], -slope[1], 1.0])


def on_belly(actor, belly, rest, side, spot, fingers, off=0.0):
    """Wrist and rotation for a palm that lies on the belly, wherever the body has moved to."""
    skin, out = belly.spot(*spot)
    along = np.array([(-1 if side == 'L' else 1) * fingers[0], fingers[1], 0.0])
    facing = frame(along - out * (along @ out), -out)
    palm = skin + out * (0.024 + off)
    wrist = palm - turn(facing, (0.078, 0.004, 0.0))
    p0, q0 = rest
    p, q = actor.world('b__Pelvis__')
    move = mul(q, inv(q0))
    return p + turn(move, wrist - p0), mul(move, facing)


def on_back(actor, rest, side, off=0.0):
    """Wrist and rotation for a palm that supports the small of the back, fingers inwards and a little down."""
    sign = 1 if side == 'L' else -1
    facing = frame((-0.80 * sign, -0.60, 0.0), (0.12 * sign, 0.10, 1.0))
    palm = np.array([sign * 0.085, 1.150, -0.092 - 0.030 - off])
    p0, q0 = rest
    p, q = actor.world('b__Spine0__')
    move = mul(q, inv(q0))
    return p + turn(move, palm - turn(facing, (0.078, 0.004, 0.0)) - p0), mul(move, facing)


def on_thigh(actor, side, off=0.0):
    """Wrist and rotation for a palm propped on the thigh above the knee, fingers down and a little inwards."""
    n = 'b__{}_{}__'.format
    (hip, q), (knee, _) = actor.world(n(side, 'Thigh')), actor.world(n(side, 'Calf'))
    along, front = unit(knee - hip), turn(q, FRONT)
    inwards = np.array([-1.0 if side == 'L' else 1.0, 0.0, 0.0])
    facing = frame(along + 0.45 * inwards, -front)
    palm = hip + 0.72 * (knee - hip) + front * (0.080 + off) - 0.030 * inwards
    return palm - turn(facing, (0.078, 0.004, 0.0)), facing


def on_brow(actor, head, side):
    """Wrist and rotation for a palm that holds her forehead, wherever her head goes."""
    s = 1 if side == 'L' else -1
    p0, q0 = head
    p, q = actor.world('b__Head__')
    move = mul(q, inv(q0))
    facing = frame((-0.80 * s, 0.60, 0.05), (0.15 * s, -0.10, -1.0))
    wrist = np.array([s * 0.022, 0.125, 0.130]) - turn(facing, (0.078, 0.004, 0.0))
    return p + turn(move, wrist), mul(move, facing)


def in_front(actor, chest, side, where, fingers, palm):
    """Wrist and rotation for a palm in the air in front of her, given for a Sim who stands upright."""
    facing = frame(fingers, palm)
    wrist = np.asarray(where, float) - turn(facing, (0.078, 0.004, 0.0))
    p0, q0 = chest
    p, q = actor.world('b__Spine2__')
    move = mul(q, inv(q0))
    return p + turn(move, wrist - p0), mul(move, facing)


class Hand:
    """What one hand does in one frame. on: 0 hangs, 1 lies on its spot. up: thrown up in a fright.
    apart: how far the elbow keeps away from her side, which makes room for a big belly.
    free: 1 holds it in the air instead of on its spot. air: (where, fingers, palm) there, see in_front."""

    def __init__(self, on, spot=None, fingers=(0.94, -0.10), off=0.0, up=0.0, apart=0.0, thigh=False, free=0.0, air=None, brow=False):
        self.brow = brow
        self.free, self.air = float(free), air
        self.thigh = thigh
        self.apart = float(apart)
        self.on, self.spot, self.fingers, self.off, self.up = float(on), spot, fingers, float(off), float(up)


STILL = dict(left=0.0, sink=0.0, back=0.0, fold=0.0, chest=0.0, nod=0.0, look=0.0, tilt=0.0, shrug=0.0, breath=0.0,
             fright=0.0, smile=0.0, strain=0.0, jaw=0.0, gaze=0.0, aside=0.0, lids=0.0)


class Seated(tuple):
    """The stance on a chair. The belly and the small of the back are known from the one on her feet."""

    def __new__(cls, stance, upright):
        self = super().__new__(cls, stance)
        self.upright = upright
        return self

    def __reduce__(self):
        return type(self), (tuple(self), self.upright)


class Lying(Seated):
    """The stance half lying on a bed, with pillows behind her back and both hands on her belly."""


# On a chair her hips stay where they are, and there is less room to bend over. Less still on a bed.
SEATED_FOLD, LYING_FOLD = 0.6, 0.15
LYING_AWAY = (0.0, 0.050, 0.090)  # metres; half lying, her belly is closer to her chest


def perform(rig, stance, seconds, belly, score):
    """Turns a score, a function of the second that returns (body, hands, bumps), into the frames of a clip.

    body: values for the names in STILL; look, tilt, aside and left are positive towards the Sim's left.
    hands: {'L': Hand, 'R': Hand}. bumps: world movement of the belly bones, {key: (left, up, front)}."""
    seated, lying = isinstance(stance, Seated), isinstance(stance, Lying)
    rest, hips, chest, head = (rig.world(*(stance.upright if seated else stance), bone) for bone in ('b__Spine0__', 'b__Pelvis__', 'b__Spine2__', 'b__Head__'))
    chest0 = rig.world(*stance, 'b__Spine2__')
    dangle, bent, length = {}, {}, {}
    for side in 'LR':
        shoulder, elbow, dangle[side] = (rig.world(*stance, 'b__{}_{}__'.format(side, b)) for b in ('UpperArm', 'Forearm', 'Hand'))
        line = dangle[side][0] - shoulder[0]
        length[side] = np.linalg.norm(line)
        bent[side] = unit((elbow[0] - shoulder[0]) - unit(line) * ((elbow[0] - shoulder[0]) @ unit(line)))
    twists = {}
    poses, weight = [], {'b__L_Hand__': [], 'b__R_Hand__': []}
    bulge = {k: [] for k in BONES}
    frames = [score(tick / FPS) for tick in range(int(round(seconds * FPS)) + 1)]
    # A hand is heavy and rests on her: it gives way to a kick, but it does not shake with it. The
    # shoulders carry both hands, so they follow her glances more slowly than the head does.
    for side in 'LR':
        hands = [hands[side] for _, hands, _ in frames]
        if hands[0].spot is not None:
            for hand, row in zip(hands, soften([(*hand.spot, hand.off) for hand in hands], HEAVY)):
                hand.spot, hand.off = row[:2], row[2]
    trunk = soften([[body.get(k, 0.0) for k in ('look', 'tilt', 'left')] for body, _, _ in frames], 1.5 * HEAVY)
    for tick, ((body, hands, bumps), (turned, leaned, aside)) in enumerate(zip(frames, trunk)):
        ease = field.smoothstep(0, 0.6 * FPS, min(tick, len(frames) - 1 - tick))
        unknown = set(body) - set(STILL)
        assert not unknown, unknown
        v = {k: float(x) for k, x in dict(STILL, **body).items()}
        a = Actor(rig, stance, twists)
        if seated:
            aside = v['sink'] = v['back'] = 0.0
            share = LYING_FOLD if lying else SEATED_FOLD
            v['fold'], v['chest'] = share * v['fold'], share * v['chest']
            if lying:  # the pillows are in the way
                v['fold'] = max(v['fold'], 0.0)
        a.place['b__ROOT_bind__'] += (aside, v['sink'], v['back'])
        a.bend('Spine0', 0.45 * v['fold'], 0.15 * turned, 0.10 * leaned)
        a.bend('Spine1', 0.55 * v['fold'], 0.25 * turned, -0.25 * leaned)
        a.bend('Spine2', v['chest'] - v['breath'], 0.2 * turned)
        a.bend('Neck', 0.45 * v['nod'], 0.4 * v['look'], -0.4 * v['tilt'])
        a.bend('Head', 0.55 * v['nod'], 0.6 * v['look'], -0.6 * v['tilt'])
        for side in 'LR':
            bone = 'b__{}_Clavicle__'.format(side)
            q = a.world(rig.parent[bone])[1]
            lift = about((0, 0, 1), (1 if side == 'L' else -1) * (v['shrug'] + 3 * hands[side].on))
            a.rot[bone] = mul(inv(q), mul(lift, mul(q, a.rot[bone])))
        if not seated:
            a.stand()

        for side in 'LR':
            sign, hand = 1 if side == 'L' else -1, hands[side]
            on, up = hand.on, hand.up
            behind = hand.spot is None and not hand.thigh and not hand.brow
            if hand.thigh:
                touch, flat = on_thigh(a, side, hand.off)
            elif hand.brow:
                touch, flat = on_brow(a, head, side)
            elif behind:
                touch, flat = on_back(a, rest, side, hand.off)
            else:
                (left, height), off = hand.spot, hand.off
                if lying:  # low down her lap is in the way, and her belly is rounder
                    height, off = max(height, 1.075), off + 0.014
                touch, flat = on_belly(a, belly, hips, side, (left, height), hand.fingers, off)
                if hand.free > 0:
                    where, *held = hand.air
                    there, held = in_front(a, chest, side, np.add(where, LYING_AWAY if lying else 0.0), *held)
                    touch, flat = touch + (there - touch) * hand.free, blend(flat, held, hand.free)
            sp, sq = a.world('b__Spine2__')
            hang = sp + turn(mul(sq, inv(chest0[1])), dangle[side][0] - chest0[0])
            hang = 0.5 * (hang + dangle[side][0] + a.place['b__ROOT_bind__'] - stance[0]['b__ROOT_bind__'])
            # An arm that hangs is almost straight, where a millimetre at the wrist is a centimetre at
            # the elbow. So it swings from the shoulder and always keeps the length it has in the stance.
            shoulder = a.world('b__{}_UpperArm__'.format(side))[0]
            if seated:  # it lies on her thigh, wherever the shoulder goes
                hang = dangle[side][0]
            else:
                hang = shoulder + unit(hang - shoulder) * length[side]
            arc = 4 * on * (1 - on)
            way = np.array([sign * 0.150, 0, -0.030]) if behind or hand.thigh else np.array([sign * 0.045, 0, 0.075])
            if hand.brow:  # up past the side of a big belly
                way = np.array([sign * 0.260, 0, 0.060])
            if seated and behind:  # from her thigh around her side
                way = np.array([sign * 0.300, 0, 0.0])
            throw = np.array([sign * 0.090, 0.170, 0.110])
            if lying:  # out of her belly is upwards now
                over = mul(a.world('b__Pelvis__')[1], inv(hips[1]))
                way, throw = turn(over, way), turn(over, throw)
            wrist = hang + (touch - hang) * on + arc * way + up * throw
            if not seated and np.linalg.norm(wrist - shoulder) > length[side]:
                wrist = shoulder + unit(wrist - shoulder) * length[side]
            busy = 1 - ((1 - on) * (1 - up)) ** 2
            bend = np.array([sign, 0.0, -0.55]) if behind else np.array([sign * (0.25 + 0.75 * on + 0.5 * up), 0.0, -1.0 + 0.45 * on])
            if hand.thigh:  # elbows out to the sides, clear of the belly between the arms
                bend = np.array([sign, 0.0, -0.45])
            bend = bend + hand.apart * on * np.array([0.6 * sign, 0.5, 0.35])
            if lying:  # elbows sink towards the mattress, not up past her head
                bend = np.array([sign, -0.72 + 0.20 * min(hand.apart, 0.5), 0.0])
            if hand.brow:
                bend = np.array([sign, -0.70, 0.10])
            idle = bent[side]
            if seated:  # elbows that rest against her sides make room as soon as she moves
                idle = unit(idle + ease * np.array([0.9 * sign, 0.2, 0.0] if lying else [0.3 * sign, 0.0, 0.0]))
            a.reach(side, wrist, blend(dangle[side][1], flat, on), unit(idle + (unit(bend) - idle) * busy))
            a.fingers(side, (1 - on) * (1 - up), 4 + 8 * on * (1 - up), 3 + 5 * up)
            held = 0.0 if hand.spot is None else min(max((on - 0.25) / 0.6, 0), 1)
            # On a bed an idle hand lies on her belly too.
            # In the air it still keeps its distance from a big belly, only not as part of it.
            weight['b__{}_Hand__'.format(side)].append((max(held, 1 - on) if lying else held) * (1 - 0.1 * hand.free * on) * (1 - 0.1 * up))

        fright, glad, strain, gaze, lids = v['fright'], SMILE * v['smile'], v['strain'], v['gaze'], v['lids']
        for side in 'LR':
            sign = 1 if side == 'L' else -1
            for brow, scared, sore in (('InBrow', 1.2, 0.0016), ('MidBrow', 1.0, -0.0020), ('OutBrow', 0.7, -0.0030)):
                a.shift(side + '_' + brow, up=0.0050 * scared * fright + 0.0015 * glad + sore * strain, left=-sign * 0.0022 * strain)
            a.shift(side + '_Mouth', up=0.0060 * glad - 0.0015 * fright - 0.0022 * strain, front=-0.002 * glad,
                    left=sign * (0.0055 * glad - 0.002 * fright + 0.0015 * strain))
            a.shift(side + '_Cheek', up=0.0030 * glad + 0.0026 * strain)
            a.bend(side + '_Eye', 17 * gaze, 7 * v['aside'])
            a.bend(side + '_UpLid', 13 * gaze * (1 - 0.7 * fright) - 9 * fright * (1 - gaze) + 26 * lids * (1 - 0.35 * gaze))
        a.bend('Jaw', -9 * fright - 2 * glad - v['jaw'])

        for key, (_, parent, *_) in BONES.items():
            bulge[key].append(np.add(rest_place(key), in_parent(parent, *bumps.get(key, (0, 0, 0)))))
        poses.append((a.place, a.rot))
    return poses, weight, {BONES[k][0]: rows for k, rows in bulge.items()}


def bump(left, height, push):
    """The belly bones around one point pushed outwards by a baby."""
    return field.bulge(left, height, push)


def soothe(rig, stance, belly):
    """Calms the babies: one hand holds the belly from below, the other strokes slow circles, two deep breaths."""
    end = 8.4
    lay = {'R': curve((0, 0), (0.2, 0), (1.2, 1), (7.0, 1), (8.1, 0), (end, 0)),
           'L': curve((0, 0), (0.45, 0), (1.55, 1), (6.75, 1), (7.85, 0), (end, 0))}
    turns = curve((0, 0), (1.1, 0), (2.4, 0.45), (6.0, 2.3), (7.0, 2.5), (end, 2.5))
    wide = curve((0, 0), (1.1, 0), (2.0, 1), (6.2, 1), (7.0, 0), (end, 0))
    air = curve((0, 0), (0.9, 0), (2.4, 1), (2.8, 1), (4.3, -0.15), (4.6, -0.15), (5.9, 1), (6.2, 1), (7.6, 0), (end, 0))
    settle = curve((0, 0), (0.4, 0), (1.8, 1), (6.6, 1), (7.9, 0), (end, 0))
    sway = curve((0, 0), (0.8, 0), (2.2, 1), (4.1, -1), (6.0, 1), (7.6, 0), (end, 0))
    nod = curve((0, 0), (0.3, 0), (1.4, 14), (2.4, 9), (4.2, 15), (5.8, 10), (6.9, 15), (7.9, 0), (end, 0))
    tilt = curve((0, 0), (0.8, 0), (2.0, 5), (4.2, 2), (6.0, 7), (7.7, 0), (end, 0))
    lids = curve((0, 0), (1.9, 0), (2.4, 1), (5.9, 1), (6.4, 0), (end, 0))
    gaze = curve((0, 0), (0.5, 0), (0.9, 1), (7.2, 1), (7.6, 0), (end, 0))
    smile = curve((0, 0), (1.5, 0), (3.2, 0.45), (6.2, 0.6), (6.9, 1), (7.6, 0.7), (8.3, 0), (end, 0))
    puff = curve((0, 0), (2.8, 0), (3.2, 3.5), (4.1, 0), (6.2, 0), (6.6, 3), (7.4, 0), (end, 0))

    def score(now):
        angle, r = 2 * math.pi * turns(now), wide(now)
        full = float(air(now))
        body = dict(left=0.016 * sway(now), sink=-0.010 * settle(now) + 0.004 * full * settle(now), back=-0.012 * settle(now),
                    fold=3 * settle(now) - 2.5 * full, chest=1.5 * settle(now), breath=5.5 * full, shrug=4.5 * full,
                    nod=nod(now), tilt=tilt(now), look=-4 * settle(now), smile=smile(now), gaze=gaze(now), lids=lids(now),
                    jaw=puff(now))
        lift = 0.004 * full
        hands = {'R': Hand(lay['R'](now), (-0.018 + 0.036 * r * math.sin(angle), 1.125 + 0.030 * r * math.cos(angle)),
                           (0.95, -0.08 + 0.10 * r * math.sin(angle)), 0.020 + lift, apart=APART['soothe']),
                 'L': Hand(lay['L'](now), (0.055, 1.040), (0.88, -0.42), 0.022 + lift, apart=APART['soothe'])}
        # The babies answer with a small stretch while she breathes out for the first time.
        calm = 0.22 * math.exp(-((now - 3.4) / 0.45) ** 2)
        return body, hands, bump(0.02, 1.13, calm)

    return perform(rig, stance, end, belly, score) + ([],)


def contraction(rig, stance, belly):
    """A practice contraction: stops short, a hand to the small of the back, the belly rises hard, she breathes it away."""
    end = 8.0
    lay = {'L': curve((0, 0), (0.45, 0), (1.15, 1), (6.4, 1), (7.4, 0), (end, 0)),
           'R': curve((0, 0), (0.75, 0), (1.65, 1), (6.1, 1), (7.2, 0), (end, 0))}
    hard = curve((0, 0), (0.25, 0), (1.5, 1), (4.4, 1), (6.0, 0), (end, 0))
    strain = curve((0, 0), (0.35, 0), (1.0, 0.7), (1.8, 1), (2.6, 0.75), (3.4, 0.95), (4.4, 0.7), (5.4, 0), (end, 0))
    sink = curve((0, 0), (0.35, 0), (1.3, -0.030), (2.4, -0.024), (3.4, -0.030), (5.0, -0.012), (6.9, 0), (end, 0))
    hips = curve((0, 0), (0.35, 0), (1.5, 0.030), (4.4, 0.034), (5.8, 0.012), (7.2, 0), (end, 0))
    side = curve((0, 0), (0.6, 0), (1.7, -0.014), (3.2, 0.008), (4.6, -0.010), (6.4, 0), (end, 0))
    fold = curve((0, 0), (0.3, 0), (0.9, 8), (1.9, -5), (3.0, -3), (4.2, -6), (5.6, -2), (7.0, 0), (end, 0))
    air = curve((0, 0), (0.3, 0), (0.8, 0.5), (1.7, 0.9), (2.5, -0.3), (3.2, 0.9), (4.2, -0.4), (5.0, 1), (6.3, -0.2), (7.2, 0), (end, 0))
    nod = curve((0, 0), (0.3, 0), (0.9, 15), (1.8, 9), (2.5, 13), (3.2, 5), (4.2, 11), (5.0, -5), (5.8, 7), (6.8, 6), (7.6, 0), (end, 0))
    tilt = curve((0, 0), (0.6, 0), (1.7, -4), (3.4, 3), (5.0, 0), (end, 0))
    lids = curve((0, 0), (1.1, 0), (1.6, 1), (2.7, 1), (3.0, 0.1), (3.3, 0.9), (4.2, 1), (4.6, 0), (5.0, 0.6), (5.7, 0), (end, 0))
    gaze = curve((0, 0), (0.45, 0), (0.75, 1), (4.5, 0.8), (5.0, 0), (5.6, 1), (6.7, 1), (7.1, 0), (end, 0))
    puff = curve((0, 0), (0.4, 0), (0.7, 5), (1.3, 1), (1.8, 1), (2.2, 6), (2.7, 1), (3.3, 1), (3.8, 6), (4.4, 1), (5.1, 1),
                 (5.6, 7), (6.4, 0), (end, 0))
    smile = curve((0, 0), (5.5, 0), (6.3, 0.45), (7.0, 0.45), (7.8, 0), (end, 0))

    def score(now):
        full, h = float(air(now)), float(hard(now))
        body = dict(left=side(now), sink=sink(now), back=hips(now), fold=fold(now), chest=0.8 * max(0.0, fold(now)),
                    breath=3.2 * full, shrug=5 * strain(now) + 2.5 * full, nod=nod(now), tilt=tilt(now), strain=strain(now),
                    smile=smile(now), gaze=gaze(now), lids=lids(now), jaw=puff(now))
        hands = {'L': Hand(lay['L'](now)),
                 'R': Hand(lay['R'](now), (-0.012, 1.085), (0.93, -0.22), 0.014 + 0.014 * h)}
        return body, hands, {k: np.array(b) * h for k, b in TIGHT.items()}

    return perform(rig, stance, end, belly, score) + ([],)


def pang(rig, stance, belly):
    """A pain that takes her breath: she bends over, props her hands on her thighs, and slowly comes up again."""
    end = 9.0
    lay = {'L': curve((0, 0), (0.35, 0), (1.25, 1), (5.0, 1), (6.4, 0), (end, 0)),
           'R': curve((0, 0), (0.50, 0), (1.45, 1), (5.2, 1), (6.6, 0), (end, 0))}
    hard = curve((0, 0), (0.15, 0), (1.3, 1), (4.6, 1), (6.4, 0), (end, 0))
    down = curve((0, 0), (0.25, 0), (1.35, 1), (2.6, 0.93), (3.7, 1), (5.2, 0.92), (7.6, 0), (end, 0))
    strain = curve((0, 0), (0.15, 0), (0.8, 0.8), (1.9, 1), (2.7, 0.75), (3.6, 1), (4.7, 0.7), (5.9, 0), (end, 0))
    side = curve((0, 0), (1.2, 0), (2.3, -0.016), (3.6, 0.012), (4.9, -0.008), (6.5, 0), (end, 0))
    air = curve((0, 0), (0.2, 0), (0.7, 1), (1.7, 0.1), (2.4, 1), (3.2, -0.3), (3.9, 1), (4.9, -0.4), (5.9, 1), (7.3, -0.2), (8.3, 0), (end, 0))
    # Bent over she looks at the floor, not at her own feet.
    nod = curve((0, 0), (0.2, 0), (0.9, 12), (1.8, 4), (2.7, -8), (3.7, 8), (5.0, -6), (6.4, 4), (7.6, 6), (8.4, 0), (end, 0))
    tilt = curve((0, 0), (1.0, 0), (2.2, -5), (3.6, 4), (5.0, 0), (end, 0))
    lids = curve((0, 0), (0.7, 0), (1.2, 1), (2.4, 1), (2.8, 0.2), (3.3, 1), (4.5, 1), (5.0, 0.1), (5.8, 0.5), (6.6, 0), (end, 0))
    gaze = curve((0, 0), (0.3, 0), (0.6, 1), (5.4, 0.6), (6.6, 1), (7.9, 1), (8.3, 0), (end, 0))
    puff = curve((0, 0), (0.7, 0), (1.2, 7), (2.0, 2), (2.8, 8), (3.4, 2), (4.4, 8), (5.2, 2), (6.4, 6), (7.4, 0), (end, 0))
    smile = curve((0, 0), (7.0, 0), (7.8, 0.5), (8.3, 0.5), (8.9, 0), (end, 0))

    def score(now):
        full, low = float(air(now)), float(down(now))
        body = dict(left=side(now), sink=-0.115 * low, back=-0.125 * low, fold=38 * low, chest=9 * low, breath=3.5 * full * (1 - 0.4 * low),
                    shrug=5 * strain(now) + 2 * full, nod=nod(now), tilt=tilt(now), strain=strain(now), smile=smile(now),
                    gaze=gaze(now), lids=lids(now), jaw=puff(now))
        h = float(hard(now))
        return body, {s: Hand(lay[s](now), thigh=True, apart=APART['kick']) for s in 'LR'}, {k: np.array(b) * h for k, b in TIGHT.items()}

    return perform(rig, stance, end, belly, score) + ([],)


def nudge(rig, stance, belly):
    """She coaxes a baby from her right side to the middle: one hand holds from below, the other pushes twice."""
    end = 7.0
    lay = {'L': curve((0, 0), (0.25, 0), (1.10, 1), (5.70, 1), (6.70, 0), (end, 0)),
           'R': curve((0, 0), (0.55, 0), (1.45, 1), (5.45, 1), (6.45, 0), (end, 0))}
    # The hand goes back between the pushes; the baby does not.
    hand = curve((0, -0.082), (1.70, -0.082), (2.60, -0.050), (3.10, -0.070), (3.40, -0.070), (4.40, -0.028), (end, -0.028))
    baby = curve((0, -0.100), (1.85, -0.100), (2.65, -0.062), (3.45, -0.056), (4.45, 0.000), (end, 0.000))
    effort = curve((0, 0), (1.55, 0), (2.10, 1), (2.60, 0.8), (3.05, 0), (3.40, 0.1), (3.95, 1), (4.40, 0.8), (4.85, 0), (end, 0))
    swell = curve((0, 0), (0.80, 0), (1.60, 0.7), (4.40, 0.75), (5.30, 0.2), (6.00, 0), (end, 0))
    pat = curve((0, 0), (4.70, 0), (4.85, 1), (5.00, 0), (5.15, 1), (5.32, 0), (end, 0))
    settle = curve((0, 0), (0.30, 0), (1.40, 1), (4.80, 1), (6.30, 0), (end, 0))
    nod = curve((0, 0), (0.25, 0), (1.10, 18), (4.50, 20), (5.20, 14), (6.20, 0), (end, 0))
    look = curve((0, 0), (0.30, 0), (1.20, -10), (2.60, -7), (3.40, -8), (4.50, 0), (end, 0))
    gaze = curve((0, 0), (0.40, 0), (0.70, 1), (5.60, 1), (5.95, 0), (end, 0))
    lids = curve((0, 0), (1.35, 0), (1.45, 1), (1.56, 0), (3.10, 0), (3.20, 1), (3.31, 0), (5.65, 0), (5.75, 1), (5.87, 0), (end, 0))
    smile = curve((0, 0), (3.90, 0), (4.90, 1), (6.00, 0.8), (6.80, 0), (end, 0))

    def score(now):
        push, set_ = float(effort(now)), float(settle(now))
        turned = float(look(now))
        body = dict(left=-0.014 * set_ + 0.020 * push, sink=-0.014 * set_ - 0.008 * push, back=-0.016 * set_,
                    fold=5 * set_ + 2.5 * push, chest=2 * set_, nod=nod(now), look=turned, tilt=-3 * set_ + 4 * push,
                    shrug=2 * push, breath=-1.5 * push, strain=0.35 * push, smile=smile(now), gaze=gaze(now),
                    aside=turned / 11 * gaze(now), lids=lids(now))
        x = float(hand(now))
        hands = {'R': Hand(lay['R'](now), (x, 1.100), (0.90, -0.20), 0.028 - 0.006 * push + 0.018 * pat(now)),
                 'L': Hand(lay['L'](now), (0.060, 1.042), (0.88, -0.42), 0.022)}
        return body, hands, bump(float(baby(now)), 1.105, float(swell(now)))

    return perform(rig, stance, end, belly, score) + ([],)
