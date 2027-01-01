"""Give the game's clothes and bodies their share of the belly bones.

The belly of bodies without clothes is also made of smaller triangles, so bulges look round.
"""
from collections import defaultdict
import glob
import os
import struct

import numpy as np

import field
from bones import CASPART, GEOMETRY
from formats import package_entries, read_entry
from gravida.ids import fnv32

POSITION, NORMAL, UV, BONES, WEIGHTS, TANGENT, TAG = 1, 2, 3, 4, 5, 6, 7
KNOWN = {
    POSITION: ('<f4', 3),
    NORMAL: ('<f4', 3),
    UV: ('<f4', 2),
    BONES: ('u1', 4),
    WEIGHTS: ('u1', 4),
    TANGENT: ('<f4', 3),
    TAG: ('u1', 4),
}

SPINE0_HASH = fnv32('b__Spine0__')
PELVIS_HASH = fnv32('b__Pelvis__')
MAX_SHADER_BONES = 60

# Bones a mesh can do without when the belly needs the room, least noticeable first.
SPARE = [(fnv32('b__{}_{}__'.format(side, bone)), fnv32(parent.format(side)))
         for bone, parent in (('Skirt', 'b__{}_Thigh__'), ('ThighTwist', 'b__{}_Thigh__'),
                              ('Elbow', 'b__{}_Forearm__'), ('Pinky1', 'b__{}_Pinky0__'),
                              ('Ring1', 'b__{}_Ring0__'), ('Mid1', 'b__{}_Mid0__'))
         for side in 'LR']


class EditableGeom:
    """Lossless Sims 4 GEOM reader/writer supporting vertex subdivision and bone palette editing."""

    def __init__(self, data):
        self.raw_len = len(data)
        self.start = data.index(b'GEOM')
        self.version, = struct.unpack_from('<I', data, self.start + 4)
        cursor = self.start + 16
        shader, = struct.unpack_from('<I', data, cursor)
        cursor += 4
        if shader:
            cursor += 4 + struct.unpack_from('<i', data, cursor)[0]
        cursor += 8  # merge group and sort order
        self.head = data[:cursor]
        count, kinds = struct.unpack_from('<2i', data, cursor)
        cursor += 8
        self.formats = [struct.unpack_from('<iiB', data, cursor + 9 * i) for i in range(kinds)]
        cursor += 9 * kinds
        layout = []
        for i, (kind, _, size) in enumerate(self.formats):
            if kind in KNOWN and np.dtype(KNOWN[kind]).itemsize == size:
                layout.append(('f{}'.format(i), *KNOWN[kind]))
            else:
                layout.append(('f{}'.format(i), 'u1', size))
        self.dtype = np.dtype(layout)
        table = np.frombuffer(data, self.dtype, count, cursor)
        cursor += table.nbytes
        self.fields = [(kind, table['f{}'.format(i)].copy())
                       for i, (kind, _, _) in enumerate(self.formats)]
        parts, idx_size, points = struct.unpack_from('<iBi', data, cursor)
        if parts != 1 or idx_size != 2:
            raise ValueError('Unsupported face index format')
        cursor += 9
        self.faces = np.frombuffer(data, '<u2', points, cursor).reshape(-1, 3).astype(int)
        tail = data[cursor + 2 * points:]

        # Parse tail sections: stitches -> seams -> slots -> bone_hashes -> tgi_tail
        tcur = 4
        stitch_count, = struct.unpack_from('<i', tail, 0)
        for _ in range(stitch_count):
            _, n_uv = struct.unpack_from('<2i', tail, tcur)
            tcur += 8 + 8 * n_uv
        self.stitches_blob = tail[:tcur]
        seams_start = tcur
        for item_sz in (6, 66 if self.version >= 14 else 63):
            tcur += 4 + item_sz * struct.unpack_from('<i', tail, tcur)[0]
        self.seams_and_slots = tail[seams_start:tcur]
        nbones, = struct.unpack_from('<i', tail, tcur)
        tcur += 4
        self.bone_hashes = list(struct.unpack_from('<{}I'.format(nbones), tail, tcur))
        tcur += 4 * nbones
        self.tgi_tail = tail[tcur:]

    def has_skinning(self):
        kinds = {k for k, _ in self.fields}
        return POSITION in kinds and BONES in kinds and WEIGHTS in kinds

    def get(self, kind, which=0):
        matches = [vals for k, vals in self.fields if k == kind]
        return matches[which] if which < len(matches) else None

    def add_stitches(self, new_stitches):
        if not new_stitches:
            return
        old_count, = struct.unpack_from('<i', self.stitches_blob, 0)
        rows = b''.join(
            struct.pack('<2i', v, len(uvs)) + np.asarray(uvs, '<f4').tobytes()
            for v, uvs in new_stitches.items()
        )
        self.stitches_blob = (
            struct.pack('<i', old_count + len(new_stitches))
            + self.stitches_blob[4:]
            + rows
        )

    def to_bytes(self):
        count = len(self.fields[0][1])
        if count > 0xFFFF:
            raise ValueError('Too many vertices for uint16 index buffer')
        table = np.zeros(count, self.dtype)
        for i, (_, values) in enumerate(self.fields):
            table['f{}'.format(i)] = values
        mesh = (
            struct.pack('<2i', count, len(self.formats))
            + b''.join(struct.pack('<iiB', *f) for f in self.formats)
            + table.tobytes()
            + struct.pack('<iBi', 1, 2, self.faces.size)
            + self.faces.astype('<u2').tobytes()
        )
        bones_blob = struct.pack('<i{}I'.format(len(self.bone_hashes)),
                                 len(self.bone_hashes), *self.bone_hashes)
        tail = self.stitches_blob + self.seams_and_slots + bones_blob + self.tgi_tail
        result = bytearray(self.head + mesh + tail)
        grown = len(result) - self.raw_len
        for at in (self.start - 4, self.start + 8):
            struct.pack_into('<I', result, at, struct.unpack_from('<I', result, at)[0] + grown)
        return bytes(result)


def _unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def _curved(a, b, na, nb, roundness=0.70):
    mid = 0.5 * (a + b)
    onto_a = mid - np.dot(mid - a, na) * na
    onto_b = mid - np.dot(mid - b, nb) * nb
    return mid + roundness * (0.5 * (onto_a + onto_b) - mid)


def _blend_bones(bones_pair, weights_pair):
    total = defaultdict(float)
    for b, w in zip(bones_pair.ravel().tolist(), weights_pair.ravel().tolist()):
        if w > 0:
            total[b] += 0.5 * w
    if not total:
        return [0, 0, 0, 0], [255, 0, 0, 0]
    best = sorted(((w, b) for b, w in total.items()), reverse=True)[:4]
    scale = 255.0 / sum(w for w, _ in best)
    shares = [int(round(w * scale)) for w, _ in best]
    shares[0] += 255 - sum(shares)
    pad = [0] * (4 - len(best))
    return [b for _, b in best] + pad, shares + pad


def densify_belly_pass(geom):
    """Subdivide interior anterior-abdomen triangles 1->4 while keeping boundary seams untouched."""
    positions = geom.get(POSITION).astype(float)
    normals = geom.get(NORMAL)
    normals = normals.astype(float) if normals is not None else np.zeros_like(positions)
    _, place = np.unique(positions.round(5), axis=0, return_inverse=True)
    place = place.ravel()

    first = np.zeros(place.max() + 1, int)
    first[place] = np.arange(len(place))
    creased = np.zeros(len(first), bool)
    if normals is not None:
        creased[place[(normals * normals[first[place]]).sum(axis=1) < 0.7]] = True

    centers = positions[geom.faces].mean(axis=1)
    cx, cy, cz = centers.T
    chosen = (np.abs(cx) < 0.165) & (cy > 0.99) & (cy < 1.265) & (cz > 0.025)
    if not chosen.any():
        return False

    sides = defaultdict(set)
    faces_at = defaultdict(int)
    split = set()
    for face, inside in zip(geom.faces, chosen):
        for a, b in zip(face, np.roll(face, -1)):
            edge = frozenset((place[a], place[b]))
            sides[edge].add(frozenset((a, b)))
            faces_at[edge] += 1
            if inside:
                split.add(edge)
    # Never split mesh border edges (waist/chest/groin seams must match adjacent parts 1-to-1!)
    split = {edge for edge in split if faces_at[edge] == 2 and len(edge) == 2}
    if not split:
        return False

    uv1 = geom.get(UV, 1)
    middle, stitches = {}, {}
    added = [[] for _ in geom.fields]
    count = len(positions)

    for edge in sorted(split, key=sorted):
        pairs = [sorted(p) for p in sorted(sides[edge], key=sorted)]
        a0, b0 = pairs[0]
        pt = 0.5 * (positions[a0] + positions[b0])
        if not (creased[place[a0]] or creased[place[b0]]) and (normals[a0] @ normals[b0] > 0.7):
            pt = _curved(positions[a0], positions[b0], normals[a0], normals[b0])
        new_verts = []
        for a, b in pairs:
            b_idx, b_wgt = _blend_bones(geom.get(BONES)[[a, b]], geom.get(WEIGHTS)[[a, b]])
            for rows, (kind, values) in zip(added, geom.fields):
                if kind == POSITION:
                    rows.append(pt)
                elif kind in (NORMAL, TANGENT):
                    rows.append(_unit(values[a].astype(float) + values[b].astype(float)))
                elif kind == BONES:
                    rows.append(b_idx)
                elif kind == WEIGHTS:
                    rows.append(b_wgt)
                else:
                    rows.append(0.5 * (values[a].astype(float) + values[b].astype(float)))
            middle[frozenset((a, b))] = count
            new_verts.append(count)
            count += 1
        if len(new_verts) > 1 and uv1 is not None:
            uvs = [0.5 * (uv1[a] + uv1[b]) for a, b in pairs]
            for v in new_verts:
                stitches[v] = [(abs(float(u)), float(vv)) for u, vv in uvs]

    if count > 0xEA00:
        return False

    new_faces = []
    for face in geom.faces.tolist():
        halves = [middle.get(frozenset((face[i], face[(i + 1) % 3]))) for i in range(3)]
        cuts = sum(h is not None for h in halves)
        if cuts == 0:
            new_faces.append(face)
        elif cuts == 3:
            (a, b, c), (ab, bc, ca) = face, halves
            new_faces += [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]
        else:
            turn = next(i for i in range(3) if halves[i] is not None and halves[i - 1] is None)
            a, b, c = face[turn:] + face[:turn]
            ab, bc, _ = halves[turn:] + halves[:turn]
            if cuts == 1:
                new_faces += [[a, ab, c], [ab, b, c]]
            else:
                new_faces += [[ab, b, bc], [a, ab, bc], [a, bc, c]]

    geom.fields = [
        (kind, np.concatenate([values, np.array(rows).astype(values.dtype)]))
        for (kind, values), rows in zip(geom.fields, added)
    ]
    geom.faces = np.array(new_faces, dtype=int)
    geom.add_stitches(stitches)
    return True


def _make_room(hashes, bones, weights, extra):
    """Fold spare bones into their parents, in place, until `extra` more bones fit."""
    reach = {}  # bone: the most it holds of any vertex
    for i in np.unique(bones[weights > 0]).tolist():
        reach[i] = weights[bones == i].max()
    faint = [(h, p) for h, p in ((fnv32('b__L_Thigh__'), PELVIS_HASH), (fnv32('b__R_Thigh__'), PELVIS_HASH))
             if h in hashes and reach.get(hashes.index(h), 0) < 26]
    for bone, parent in faint + SPARE:
        if len(reach) + extra <= MAX_SHADER_BONES:
            return
        if bone not in hashes or parent not in hashes:
            continue
        old, new = hashes.index(bone), hashes.index(parent)
        if old in reach and new in reach:
            bones[(bones == old) & (weights > 0)] = new
            del reach[old]


def _to_the_hips(geom, bones, weights):
    """Let the hips carry the belly alone, in place, so that it keeps its shape when she bends."""
    if SPINE0_HASH not in geom.bone_hashes:
        return
    if PELVIS_HASH not in geom.bone_hashes:
        geom.bone_hashes.append(PELVIS_HASH)
    spine, hips = geom.bone_hashes.index(SPINE0_HASH), geom.bone_hashes.index(PELVIS_HASH)
    share = field.whole(geom.get(POSITION).astype(float))
    for v in np.flatnonzero((share > 0) & ((bones == spine) & (weights > 0)).any(axis=1)):
        at = np.flatnonzero((bones[v] == spine) & (weights[v] > 0))[0]
        moved = int(round(weights[v, at] * share[v]))
        weights[v, at] -= moved
        room = np.flatnonzero((bones[v] == hips) & (weights[v] > 0))
        room = room if len(room) else np.flatnonzero(weights[v] == 0)
        to = room[0] if len(room) else at  # beside four other bones the spine keeps its part
        bones[v, to] = hips if len(room) else spine
        weights[v, to] += moved


def reweight_belly(geom):
    """Give the belly bones the share field asks for, taken from all other bones alike."""
    if not geom.has_skinning():
        return False
    share = field.weights(geom.get(POSITION).astype(float))
    active = np.flatnonzero(share.sum(axis=1) > 0.012)
    if not len(active):
        return False
    old_bones, old_weights = geom.get(BONES).astype(int), geom.get(WEIGHTS).astype(int)
    if SPINE0_HASH not in geom.bone_hashes and PELVIS_HASH not in geom.bone_hashes:
        return False

    old_bones, old_weights = old_bones.copy(), old_weights.copy()
    _to_the_hips(geom, old_bones, old_weights)
    wanted = [k for k in range(len(field.KEYS)) if (share[:, k] > 0).any()]
    _make_room(geom.bone_hashes, old_bones, old_weights,
               sum(field.BONE_HASHES[k] not in geom.bone_hashes for k in wanted))

    # Bones without any weight only take up room in the palette.
    used = np.unique(old_bones[old_weights > 0]).tolist()
    palette = [geom.bone_hashes[i] for i in used]
    remap = np.zeros(256, int)
    remap[used] = np.arange(len(used))
    bones = np.where(old_weights > 0, remap[old_bones], 0)
    weights = old_weights.copy()
    if len(palette) + sum(field.BONE_HASHES[k] not in palette for k in wanted) > MAX_SHADER_BONES:
        return False  # half a set would pull this layer away from the others
    slot = {}
    for k in wanted:
        if field.BONE_HASHES[k] not in palette:
            palette.append(field.BONE_HASHES[k])
        slot[k] = palette.index(field.BONE_HASHES[k])

    for v in active:
        total = int(old_weights[v].sum())
        belly = {slot[k]: share[v, k] * total for k in wanted if share[v, k] > 0}
        rest = defaultdict(float)
        for b, w in zip(bones[v].tolist(), weights[v].tolist()):
            if w:
                rest[b] += w * (1.0 - share[v].sum())
        # Four bones per vertex: the smallest go, and their own group takes over what they held.
        while len(belly) + len(rest) > 4:
            group = min((g for g in (belly, rest) if len(g) > 1), key=lambda g: min(g.values()))
            lost = group.pop(min(group, key=group.get))
            scale = 1.0 + lost / sum(group.values())
            for b in group:
                group[b] *= scale
        row = sorted(((w, b) for g in (belly, rest) for b, w in g.items()), reverse=True)
        whole = [int(round(w)) for w, _ in row]
        whole[0] += total - sum(whole)
        bones[v] = [b for _, b in row] + [0] * (4 - len(row))
        weights[v] = whole + [0] * (4 - len(row))

    for i, (kind, _) in enumerate(geom.fields):
        if kind == BONES:
            geom.fields[i] = (BONES, bones.astype(np.uint8))
        elif kind == WEIGHTS:
            geom.fields[i] = (WEIGHTS, weights.astype(np.uint8))
    geom.bone_hashes = palette
    return True


def _caspart_name(data):
    if len(data) <= 40:
        return ''
    length, start = data[12], 13
    if length & 0x80:
        length, start = (length & 0x7F) | (data[13] << 7), 14
    return data[start:start + length].decode('utf-16-be', 'replace')


def _is_adult_clothing_name(name):
    low = name.lower()
    if not (low.startswith('yf') or low.startswith('ym') or low.startswith('yu')):
        return False
    return any(low.startswith(p) for p in (
        'yftop', 'ymtop', 'yutop',
        'yfbody', 'ymbody', 'yubody',
        'yfbottom', 'ymbottom', 'yubottom',
    ))


def _is_nude_body_name(name):
    low = name.lower()
    return ('nude' in low and any(low.startswith(p) for p in (
        'yftop_nude', 'ymtop_nude', 'yftop_tubesweetheart_nude', 'ymtop_tubesweetheart_nude',
        'yfbottom_nude', 'ymbottom_nude', 'yfbody_nude', 'ymbody_nude',
    )))


def from_game(game, all_packs):
    """{resource: data} for every adult top, bottom and full outfit that covers the belly."""
    if all_packs:
        pkg_paths = (
            sorted(glob.glob(os.path.join(game, 'Delta/*/ClientDeltaBuild*.package')))
            + sorted(glob.glob(os.path.join(game, 'Data/Client/ClientDeltaBuild*.package')))
            + sorted(glob.glob(os.path.join(game, '*/ClientFullBuild*.package')))
            + sorted(glob.glob(os.path.join(game, 'Data/Client/ClientFullBuild*.package')))
        )
    else:
        pkg_paths = (
            sorted(glob.glob(os.path.join(game, 'Data/Client/ClientDeltaBuild*.package')))
            + sorted(glob.glob(os.path.join(game, 'Data/Client/ClientFullBuild*.package')))
        )

    # Pass 1: discover target GEOM TGIs from adult clothing CASParts (Delta wins over Full)
    wanted_geoms = set()
    nude_lod0_candidates = defaultdict(list)  # caspart_name -> [(inst, grp)]
    seen_casparts = set()

    for path in pkg_paths:
        with open(path, 'rb') as f:
            for entry in list(package_entries(f)):
                if entry[0] != CASPART or entry[4] < 40 or entry[2] in seen_casparts:
                    continue
                seen_casparts.add(entry[2])
                data = read_entry(f, entry)
                name = _caspart_name(data)
                if not _is_adult_clothing_name(name):
                    continue
                tgi_start = 8 + struct.unpack_from('<I', data, 4)[0]
                if tgi_start >= len(data):
                    continue
                n_tgi = data[tgi_start]
                is_nude = _is_nude_body_name(name)
                for i in range(n_tgi):
                    off = tgi_start + 1 + 16 * i
                    if off + 16 > len(data):
                        break
                    inst, grp, kind = struct.unpack_from('<QII', data, off)
                    if kind == GEOMETRY and inst != 0:
                        wanted_geoms.add((grp, inst))
                        if is_nude:
                            nude_lod0_candidates[name].append((grp, inst))

    # Pass 2: load latest (Delta-first) raw GEOM bytes for wanted_geoms
    raw_geoms = {}
    for path in pkg_paths:
        with open(path, 'rb') as f:
            for entry in list(package_entries(f)):
                if entry[0] == GEOMETRY and (entry[1], entry[2]) in wanted_geoms and entry[4]:
                    raw_geoms.setdefault((entry[1], entry[2]), read_entry(f, entry))

    # Identify highest-vertex LOD0 mesh for each Nude body part for subdivision
    nude_lod0_keys = set()
    for name, keys in nude_lod0_candidates.items():
        best_key, best_v = None, -1
        for key in keys:
            if key in raw_geoms:
                try:
                    nv = len(EditableGeom(raw_geoms[key]).get(POSITION))
                    if nv > best_v:
                        best_key, best_v = key, nv
                except Exception:
                    continue
        if best_key is not None:
            nude_lod0_keys.add(best_key)

    # Pass 3: subdivide nude LOD0 meshes & reweight all clothing GEOMs with anterior belly vertices
    resources = {}
    subdivided_count = 0
    reweighted_count = 0
    skipped_limit = 0

    for (grp, inst), blob in raw_geoms.items():
        try:
            gm = EditableGeom(blob)
        except Exception:
            continue
        if not gm.has_skinning():
            continue

        did_sub = False
        if (grp, inst) in nude_lod0_keys:
            # 2 passes of smooth curved Pn subdivision -> up to 16x finer bare belly triangles!
            for _ in range(2):
                if densify_belly_pass(gm):
                    did_sub = True
            if did_sub:
                subdivided_count += 1

        did_rw = reweight_belly(gm)
        if did_rw:
            reweighted_count += 1
            resources[(GEOMETRY, grp, inst)] = gm.to_bytes()
        elif did_sub:
            resources[(GEOMETRY, grp, inst)] = gm.to_bytes()
        else:
            # check if skipped due to 60-bone limit
            pos = gm.get(POSITION)
            if pos is not None and ((np.abs(pos[:, 0]) < 0.14) & (pos[:, 1] > 1.02) & (pos[:, 1] < 1.24) & (pos[:, 2] > 0.04)).any():
                if len(gm.bone_hashes) > 52:
                    skipped_limit += 1

    print('{} meshes, {} finer bodies, {} skipped for having too many bones'.format(
        reweighted_count, subdivided_count, skipped_limit))
    return resources


def from_packages(paths):
    """The same for clothes made by other players."""
    resources = {}
    for path in sorted(paths):
        with open(path, 'rb') as f:
            for entry in list(package_entries(f)):
                if entry[0] == GEOMETRY and entry[4]:
                    try:
                        gm = EditableGeom(read_entry(f, entry))
                        if reweight_belly(gm):
                            resources[(GEOMETRY, entry[1], entry[2])] = gm.to_bytes()
                    except Exception:
                        continue
    return resources
