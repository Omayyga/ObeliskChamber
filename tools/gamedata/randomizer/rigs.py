"""The portrait rigs, UI/Face/<number>: red eyes for Underworld portraits, and my eshmel's own rigs, 900 and 901.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_rigs.cpp.
"""
import math
import struct

import gamedata_bin

from .units import ESHMEL_AID

# >> the Underworld effect only turns an eye red when its slot is named 00_eye, 00_eye_w or 00_eye_hi (or with _l, _r) <<
# >> these portraits name theirs differently, so the slots are renamed <<
# >> Kalla, Ultand, Maxim, Fianna, Sirocco, Halvin, Alexandra, Cleobulus, Eishet, Hong Hua, Centurio, Gladius; Part 3: Cai, Sha Lan <<
EYE_RIGS = ["007", "027", "028", "037", "047", "054", "099", "100", "103", "107", "112", "119", "017Later5y", "052Later5y"]
EYE_SLOTS = {"eye": "00_", "eye_w": "00_", "eye_hi": "00_", "eye_l": "00_", "eye_r": "00_", "eye_w_l": "00_", "eye_w_r": "00_",
             "eye_hi_l": "00_", "eye_hi_r": "00_", "eye_highlight": "00_Eye_Hi",
             "00_eyewhite": "00_Eye_W", "00_eye_highlight": "00_Eye_Hi",
             "04_eye": "00_Eye", "04_eye_w": "00_Eye_W", "04_eye_hi": "00_Eye_Hi"}   # ends in _ -> goes in front of the name; else the new name

# >> the game tints Eshmel's portraits, rigs 015 and 016, in the save's avatar colours, and no others: my eshmel came out white <<
# >> so she has a rig of her own, with her colours in it; the game has no 9xx folder <<
KASUMI_LOOK = "カスミ"   # [Kasumi]
KASUMI_FACE = "900"
KASUMI_FACE_UW = "901"   # her Underworld portrait

CLIP_SLOT_SUFFIX = "_Clipping"
CLIP_END_SUFFIX = "_Clipping_End"

RIG_FILES = ("atlas.zst", "bntx.zst", "skel.zst", "spdb")
ATLAS_KEY = bytes.fromhex("2d7a777e3f502160393a515c7d373b2c2435497a645a705e76346969315c2724")   # an atlas is scrambled with this, repeating
BC7_UNORM = 0x2001
WHITE = bytes([255, 255, 255, 255])
TINT_SLOTS = ("_Skin", "_Lip", "_Hair")


class _SkelReader:
    """Spine 4.1 binary: big-endian, numbers of variable length, strings with their length in front."""

    def __init__(self, d):
        self.d, self.p = d, 0

    def take(self, n):
        if self.p + n > len(self.d):
            raise ValueError("past the end")
        v = self.d[self.p:self.p + n]
        self.p += n
        return v

    def varint(self):
        v, shift = 0, 0
        while True:
            b = self.take(1)[0]
            v |= (b & 0x7F) << shift
            shift += 7
            if not b & 0x80 or shift > 28:
                return v

    def string(self):
        n = self.varint()
        return None if n == 0 else self.take(n - 1).decode("utf-8", "surrogateescape") if n > 1 else ""


def _skel_string(text):
    raw = text.encode("utf-8")
    n, out = len(raw) + 1, bytearray()
    while True:
        out.append((n & 0x7F) | (0x80 if n > 0x7F else 0))
        n >>= 7
        if not n:
            return bytes(out) + raw


def rename_eye_slots(data):
    """Renames the eye slots. Returns (bytes, [(old, new)]); unchanged if it is another format or a name is taken."""
    r = _SkelReader(data)
    try:
        r.take(8)   # hash
        if not (r.string() or "").startswith("4.1."):
            return data, []
        r.take(16)   # x, y, width, height
        nonessential = r.take(1)[0] != 0
        if nonessential:
            r.take(4)
            r.string()
            r.string()

        for _ in range(r.varint()):   # the string table
            r.string()
        for i in range(r.varint()):   # bones
            r.string()
            if i:
                r.varint()
            r.take(32)   # rotation, x, y, scale x, y, shear x, y, length
            r.varint()   # transform mode
            r.take(1)   # skin required
            if nonessential:
                r.take(4)

        slots = []
        for _ in range(r.varint()):
            at = r.p
            name = r.string()
            slots.append((name, at, r.p))
            r.varint()   # bone
            r.take(8)   # colour, dark colour
            r.varint()   # attachment
            r.varint()   # blend mode
    except (ValueError, IndexError, UnicodeDecodeError):
        return data, []

    names = {(n or "").lower() for n, _, _ in slots}
    renames = []
    for name, at, end in slots:
        new = EYE_SLOTS.get((name or "").lower())
        if new is None:
            continue
        new = new + name if new.endswith("_") else new
        if new.lower() in names:
            return data, []
        renames.append((at, end, name, new))

    out = bytearray(data)
    for at, end, _, new in reversed(renames):
        out[at:end] = _skel_string(new)
    return bytes(out), [(old, new) for _, _, old, new in renames]


def kasumi_colours(data, look):
    """Her [skin, lip, hair] colours, from Eshmel's look entries for her sex, skin and hair; the last one wins."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table("アセットテーブル")   # [asset table]
    f_cond = t.field("条件").off   # [condition]
    f_skin, f_lip, f_hair = (t.field(n).off for n in ("肌カラー", "口紅色", "髪カラー"))   # [skin colour], [lipstick colour], [hair colour]
    want_skin = sorted([ESHMEL_AID, look.sex, "肌色%d" % look.skin, "Spine"])   # [skin colour]
    want_hair = sorted([ESHMEL_AID, "髪色%d" % look.hair, "Spine"])   # [hair colour]

    H = gamedata_bin.HEADER
    out = [None, None, None]

    for rec in t.records():
        word, arr = b.u32(rec + f_cond), b.ptr(rec + f_cond + 8)
        for k in range(word & 0xFFFF if arr is not None else 0):
            at = arr + (word >> 16) * k
            n, sarr = b.u32(at) & 0xFFFF, b.ptr(at + 8)
            alt = sorted(b.string(sarr + 8 * i) or "" for i in range(n)) if sarr is not None else []
            if alt == want_skin:
                out[0], out[1] = bytes(b.d[H + rec + f_skin:H + rec + f_skin + 4]), bytes(b.d[H + rec + f_lip:H + rec + f_lip + 4])
            elif alt == want_hair:
                out[2] = bytes(b.d[H + rec + f_hair:H + rec + f_hair + 4])
    return [c if c and any(c) else None for c in out]


def _skel_slot_colours(data):
    r = _SkelReader(data)
    try:
        r.take(8)
        if not (r.string() or "").startswith("4.1."):
            return None
        r.take(16)
        nonessential = r.take(1)[0] != 0
        if nonessential:
            r.take(4)
            r.string()
            r.string()

        for _ in range(r.varint()):
            r.string()
        for i in range(r.varint()):
            r.string()
            if i:
                r.varint()
            r.take(32)
            r.varint()
            r.take(1)
            if nonessential:
                r.take(4)

        out = []
        for _ in range(r.varint()):
            name = r.string() or ""
            r.varint()
            out.append((name, r.p))
            r.take(8)
            r.varint()
            r.varint()
        return out
    except (ValueError, IndexError, UnicodeDecodeError):
        return None


def _varint(v):
    out = bytearray()
    while True:
        out.append((v & 0x7F) | (0x80 if v > 0x7F else 0))
        v >>= 7
        if not v:
            return bytes(out)


def _read_varint(d, q):
    v, shift = 0, 0
    while True:
        b = d[q]
        q += 1
        v |= (b & 0x7F) << shift
        shift += 7
        if not b & 0x80 or shift > 28:
            return v, q


def _clipping_entries(data, slots):
    """The clips and their end quads, found by their bytes and then checked field by field.

    Returns [(where its count is, start, end)]."""
    r = _SkelReader(data)
    r.take(8)
    r.string()
    r.take(16)
    nonessential = r.take(1)[0] != 0
    if nonessential:
        r.take(4)
        r.string()
        r.string()

    strings = [r.string() for _ in range(r.varint())]
    names = [n for n, _ in slots]
    clip_refs = [i + 1 for i, t in enumerate(strings) if (t or "").endswith(CLIP_SLOT_SUFFIX)]
    end_refs = [i + 1 for i, t in enumerate(strings) if (t or "").endswith("Clipping_End")]
    found = set()

    def vertices(q, vc):
        weighted = data[q]
        q += 1
        for _ in range(vc if weighted else 0):
            bones, q = _read_varint(data, q)
            for _ in range(bones):
                _, q = _read_varint(data, q)
                q += 12
        return q + (0 if weighted else 8 * vc)

    for k, name in enumerate(names):
        if name.endswith(CLIP_END_SUFFIX):
            refs, mesh = end_refs, True
        elif name.endswith(CLIP_SLOT_SUFFIX):
            refs, mesh = clip_refs, False
        else:
            continue

        for ref in refs:
            head = _varint(k) + b"\x01" + _varint(ref)
            i = data.find(head)
            while i >= 0:
                count_at = i + len(_varint(k))
                at = count_at + 1
                try:
                    q = at + len(_varint(ref))
                    nref, q = _read_varint(data, q)
                    ok = (nref == 0 or nref in refs) and data[q] == (2 if mesh else 6)
                    if ok and mesh:
                        _, q = _read_varint(data, q + 1)   # path
                        q += 4   # colour
                        vc, q = _read_varint(data, q)
                        ok = 3 <= vc <= 4096
                        if ok:
                            q += 8 * vc   # uvs
                            tris, q = _read_varint(data, q)
                            q = vertices(q + 2 * tris, vc)
                            _, q = _read_varint(data, q)   # hull length
                            if data[q]:
                                q += 1
                                for _ in range(4):
                                    _, q = _read_varint(data, q)
                            else:
                                q += 1
                            if nonessential:
                                edges, q = _read_varint(data, q)
                                q += 2 * edges + 8
                            if q <= len(data):
                                found.add((count_at, at, q))

                    elif ok:
                        endslot, q = _read_varint(data, q + 1)
                        vc, q = _read_varint(data, q)
                        if endslot < len(names) and names[endslot] == name + "_End" and 3 <= vc <= 4096 and data[q] in (0, 1):
                            q = vertices(q, vc)
                            q += 4 if nonessential else 0
                            if q <= len(data):
                                found.add((count_at, at, q))
                except IndexError:
                    pass
                i = data.find(head, i + 1)
    return sorted(found)


def atlas_regions(data):
    """(page width, page height, {part: (x, y, width, height, offset x, offset y, original width, original height, degrees)}).
    None if it does not read as one page; a part named twice is left out."""
    try:
        text = bytes(b ^ ATLAS_KEY[i % len(ATLAS_KEY)] for i, b in enumerate(data)).decode("ascii")
    except UnicodeDecodeError:
        return None

    size, regions, cur, twice, gap = None, {}, None, set(), False
    for line in text.split("\n")[1:]:
        line = line.strip()
        if not line:
            gap = cur is not None
            continue
        if gap:
            return None

        key, sep, value = line.partition(":")
        try:
            values = [v.strip() for v in value.split(",")]
            if not sep:
                if line in regions:
                    twice.add(line)
                cur = regions[line] = [None, None, None, None, None, None, None, None, 0]
            elif cur is None:
                if key == "size":
                    size = tuple(int(v) for v in values)
                    if len(size) != 2:
                        return None
            elif key in ("bounds", "offsets"):
                if len(values) != 4:
                    return None
                at = 0 if key == "bounds" else 4
                cur[at:at + 4] = [int(v) for v in values]
            elif key == "rotate":
                cur[8] = {"true": 90, "false": 0}.get(value.strip(), None)
                cur[8] = int(value) if cur[8] is None else cur[8]
        except ValueError:
            return None

    if size is None:
        return None
    out = {}
    for name, r in regions.items():
        if name in twice or None in r[0:4] or r[8] not in (0, 90, 180, 270):
            continue
        if r[4] is None:
            r[4:8] = [0, 0, r[2], r[3]]
        out[name] = tuple(r)
    return size[0], size[1], out


def _skel_meshes(data, skins=None):
    """The meshes of these skins (None: all): [(kind, region, uvs, triangles)]; kind: 0 skin, 1 lip, 2 hair, 3 anything else.
    A linked mesh has its parent's shape; one with a sequence is left out, because its regions are numbered."""
    r = _SkelReader(data)
    try:
        r.take(8)
        if not (r.string() or "").startswith("4.1."):
            return None
        r.take(16)
        nonessential = r.take(1)[0] != 0
        if nonessential:
            r.take(4)
            r.string()
            r.string()
        strings = [r.string() for _ in range(r.varint())]

        def ref():
            n = r.varint()
            return None if n == 0 else strings[n - 1]

        for i in range(r.varint()):   # bones
            r.string()
            if i:
                r.varint()
            r.take(32)
            r.varint()
            r.take(1)
            if nonessential:
                r.take(4)

        slots = []
        for _ in range(r.varint()):
            slots.append(r.string() or "")
            r.varint()
            r.take(8)
            r.varint()
            r.varint()

        for varints, size in ((1, 12), (1, 50), (4, 24)):   # ik, transform, path constraints
            for _ in range(r.varint()):
                r.string()
                r.varint()
                r.take(1)
                for _ in range(r.varint()):
                    r.varint()
                for _ in range(varints):
                    r.varint()
                r.take(size)

        def vertices(n):
            if r.take(1)[0]:
                for _ in range(n):
                    for _ in range(r.varint()):
                        r.varint()
                        r.take(12)
            else:
                r.take(8 * n)

        def sequence():
            if r.take(1)[0]:
                for _ in range(4):
                    r.varint()
                return True
            return False

        meshes, linked = {}, []

        def kind(slot):
            return next((k for k, s in enumerate(TINT_SLOTS) if slots[slot].endswith(s)), 3)

        def skin(name):
            for _ in range(r.varint()):
                k = r.varint()
                if k >= len(slots):
                    raise ValueError("no slot %d" % k)
                for _ in range(r.varint()):
                    key = ref()
                    region = ref() or key
                    t = r.take(1)[0]
                    if t == 0:
                        ref()
                        r.take(32)
                        sequence()

                    elif t == 1:
                        vertices(r.varint())
                        r.take(4 if nonessential else 0)

                    elif t == 2:   # mesh: path, colour, uvs, triangles, vertices, hull, sequence
                        region = ref() or region
                        r.take(4)
                        vc = r.varint()
                        uvs = struct.unpack(">%df" % (2 * vc), r.take(8 * vc))
                        n = r.varint()
                        tris = struct.unpack(">%dH" % n, r.take(2 * n))
                        vertices(vc)
                        r.varint()
                        if not sequence():
                            meshes[(name, k, key)] = (kind(k), region, uvs, tris, name)
                        if nonessential:
                            r.take(2 * r.varint())
                            r.take(8)

                    elif t == 3:   # linked mesh: path, colour, skin, parent, timelines, sequence
                        region = ref() or region
                        r.take(4)
                        of, parent = ref(), ref()
                        r.take(1)
                        if not sequence():
                            linked.append((kind(k), region, of or "default", k, parent, name))
                        r.take(8 if nonessential else 0)

                    elif t == 4:
                        r.take(2)
                        vc = r.varint()
                        vertices(vc)
                        r.take(4 * (vc // 3))
                        r.take(4 if nonessential else 0)

                    elif t == 5:
                        r.take(12 + (4 if nonessential else 0))

                    elif t == 6:
                        r.varint()
                        vertices(r.varint())
                        r.take(4 if nonessential else 0)

                    else:
                        raise ValueError("attachment type %d" % t)

        skin("default")
        for _ in range(r.varint()):
            name = ref() or ""
            for _ in range(4):
                for _ in range(r.varint()):
                    r.varint()
            skin(name)
    except (ValueError, IndexError, UnicodeDecodeError, struct.error):
        return None

    out = [m[:4] for m in meshes.values() if skins is None or m[4] in skins]
    for k, region, of, slot, parent, name in linked:
        m = meshes.get((of, slot, parent))
        if m is not None and (skins is None or name in skins):
            out.append((k, region, m[2], m[3]))
    return out


def _cover(maps, touched, width, height, k, region, uvs, tris):
    """Marks the pixels a mesh covers in its part of the atlas (maps[k]); for skin, lip and hair also the 4x4 blocks (touched).
    The test is in whole numbers, so that the runtime gets the same pixels."""
    x, y, w, h, ox, oy, ow, oh, deg = region
    pw, ph = (h, w) if deg in (90, 270) else (w, h)
    rx0, ry0, rx1, ry1 = max(x, 0), max(y, 0), min(x + pw, width) - 1, min(y + ph, height) - 1

    pts = []
    for i in range(0, len(uvs) - 1, 2):
        u, v = uvs[i], uvs[i + 1]
        if deg == 90:
            px, py = x - (oh - oy - h) + v * oh, y - (ow - ox - w) + (1 - u) * ow
        elif deg == 180:
            px, py = x - (ow - ox - w) + (1 - u) * ow, y - oy + (1 - v) * oh
        elif deg == 270:
            px, py = x - oy + (1 - v) * oh, y - ox + u * ow
        else:
            px, py = x - ox + u * ow, y - (oh - oy - h) + v * oh
        if not (abs(px) < 1 << 20 and abs(py) < 1 << 20):
            return
        pts.append((math.floor(px * 256 + 0.5), math.floor(py * 256 + 0.5)))

    m = maps[k]
    bw = (width + 3) // 4
    for t in range(0, len(tris) - 2, 3):
        a, b, c = tris[t], tris[t + 1], tris[t + 2]
        if max(a, b, c) >= len(pts):
            continue
        (x0, y0), (x1, y1), (x2, y2) = pts[a], pts[b], pts[c]
        area = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
        if area == 0:
            continue
        if area < 0:
            x1, y1, x2, y2 = x2, y2, x1, y1

        edges = ((x0, y0, x1, y1), (x1, y1, x2, y2), (x2, y2, x0, y0))
        lo_y = max(ry0, -((128 - min(y0, y1, y2)) // 256))
        hi_y = min(ry1, (max(y0, y1, y2) - 128) // 256)

        for row in range(lo_y, hi_y + 1):
            yc = row * 256 + 128
            lo, hi = rx0, rx1
            for xa, ya, xb, yb in edges:   # the pixel has to be on the inner side of all three
                den = 256 * (ya - yb)
                num = -((xb - xa) * (yc - ya) + (yb - ya) * xa) - 128 * (ya - yb)
                if den > 0:
                    lo = max(lo, -((-num) // den))
                elif den < 0:
                    hi = min(hi, num // den)
                elif num > 0:
                    hi = lo - 1

            if lo <= hi:
                m[row * width + lo:row * width + hi + 1] = b"\1" * (hi - lo + 1)
                if k < 3:
                    touched.update(range((row // 4) * bw + lo // 4, (row // 4) * bw + hi // 4 + 1))


def bake_blocks(width, height, regions, meshes):
    """{block: kind}, the blocks to tint: each takes the colour that covers most of it, unless other art covers more."""
    maps = [bytearray(width * height) for _ in range(4)]
    touched = set()
    for k, region, uvs, tris in meshes:
        if region in regions:
            _cover(maps, touched, width, height, k, regions[region], uvs, tris)

    bw = (width + 3) // 4
    out = {}
    for blk in sorted(touched):
        by, bx = divmod(blk, bw)
        cnt = [0, 0, 0, 0]
        for k in range(4):
            for row in range(4 * by, min(4 * by + 4, height)):
                s = row * width + 4 * bx
                cnt[k] += maps[k][s:min(s + 4, (row + 1) * width)].count(1)

        best = max(range(3), key=lambda k: (cnt[k], -k))
        if cnt[best] and cnt[best] >= cnt[3]:
            out[blk] = best
    return out


def bntx_texture(data):
    """(format, width, height, GOBs per block, data offset, data size) of the one texture in a BNTX file, or None."""
    i = data.find(b"BRTI")
    if i < 0 or data.find(b"BRTI", i + 4) >= 0 or i + 0x78 > len(data):
        return None

    tile, mips = struct.unpack_from("<HxxH", data, i + 0x12)
    fmt, = struct.unpack_from("<I", data, i + 0x1C)
    width, height = struct.unpack_from("<II", data, i + 0x24)
    layout, = struct.unpack_from("<I", data, i + 0x34)
    size, = struct.unpack_from("<I", data, i + 0x50)
    table, = struct.unpack_from("<Q", data, i + 0x70)

    if tile != 0 or mips < 1 or table + 8 > len(data):
        return None
    at, = struct.unpack_from("<Q", data, table)
    if at + size > len(data):
        return None
    return fmt, width, height, 1 << (layout & 7), at, size


def block_linear(bx, by, bw, gob_y, bpb=16):
    """Switch 2 orders the rows of a texture differently to Switch 1."""
    x = bx * bpb
    row_gobs = (bw * bpb + 63) // 64
    return ((by // (8 * gob_y)) * row_gobs * gob_y * 512 + (x // 64) * gob_y * 512 + ((by % (8 * gob_y)) // 8) * 512
            + ((x % 64) // 32) * 256 + ((by % 8) // 4) * 128 + ((x % 32) // 16) * 64 + ((by % 4) // 2) * 32 + (by % 2) * 16 + (x % 16))


# >> per mode: subsets, then the bits of partition, rotation, index selection, colour, alpha, and the two kinds of p-bit <<
BC7_MODES = ((3, 4, 0, 0, 4, 0, 1, 0), (2, 6, 0, 0, 6, 0, 0, 1), (3, 6, 0, 0, 5, 0, 0, 0), (2, 6, 0, 0, 7, 0, 1, 0),
             (1, 0, 2, 1, 5, 6, 0, 0), (1, 0, 2, 0, 7, 8, 0, 0), (1, 0, 0, 0, 7, 7, 1, 0), (2, 6, 0, 0, 5, 5, 1, 0))
_BC7_NEAREST = {}


def _bc7_value(q, n):
    q <<= 8 - n
    return q | (q >> n)


def _bc7_nearest(bits, p):
    """For each 8-bit value, the nearest one the mode can hold; on a tie the lower one."""
    if (bits, p) not in _BC7_NEAREST:
        n = bits + (p is not None)
        vals = [_bc7_value((q << 1 | p) if p is not None else q, n) for q in range(1 << bits)]
        _BC7_NEAREST[(bits, p)] = [min(range(1 << bits), key=lambda q: (abs(vals[q] - t), q)) for t in range(256)]
    return _BC7_NEAREST[(bits, p)]


def bc7_tint(block, rgb):
    """Tints one BC7 block: its end colours times rgb, rounded to what the block's mode can hold."""
    v = int.from_bytes(block, "little")
    if v & 0xFF == 0:
        return bytes(block)
    mode = (v & -v).bit_length() - 1

    ns, pb, rb, isb, cb, ab, epb, spb = BC7_MODES[mode]
    pos = mode + 1 + pb
    rot = (v >> pos) & ((1 << rb) - 1)
    pos += rb + isb
    colour = [[[pos + ((ch * ns + s) * 2 + e) * cb for e in range(2)] for s in range(ns)] for ch in range(3)]
    pos += 6 * ns * cb
    alpha = [[pos + (s * 2 + e) * ab for e in range(2)] for s in range(ns)]
    pos += 2 * ns * ab
    pbit = [[(v >> (pos + 2 * s + e)) & 1 if epb else (v >> (pos + s)) & 1 if spb else None for e in range(2)] for s in range(ns)]

    for ch in range(3):
        swapped = rot == ch + 1
        bits = ab if swapped else cb
        for s in range(ns):
            for e in range(2):
                at = alpha[s][e] if swapped else colour[ch][s][e]
                p = pbit[s][e]
                q = (v >> at) & ((1 << bits) - 1)
                value = _bc7_value((q << 1 | p) if p is not None else q, bits + (p is not None))
                q = _bc7_nearest(bits, p)[(value * rgb[ch] + 127) // 255]
                v = (v & ~(((1 << bits) - 1) << at)) | (q << at)
    return v.to_bytes(16, "little")


def bake_texture(data, atlas, skel, colours, skins=None):
    """The Underworld effect paints every slot in one grey, so slot colours cannot carry hers: they go into the texture.
    skins: only the ones her portrait shows; in another skin the same part can be hair or skin.
    Returns (bytes, what was tinted) or (None, why not)."""
    tex = bntx_texture(data)
    if tex is None or tex[0] != BC7_UNORM:
        return None, "not one BC7 block-linear texture"
    _, width, height, gob_y, at, size = tex

    page = atlas_regions(atlas)
    if page is None or page[0:2] != (width, height):
        return None, "the atlas does not read as one page the texture's size"

    meshes = _skel_meshes(skel, skins)
    if meshes is None:
        return None, "the skeleton's skins do not read"

    bw, bh = (width + 3) // 4, (height + 3) // 4
    if block_linear(bw - 1, bh - 1, bw, gob_y) + 16 > size:
        return None, "the texture data is too short"

    out = bytearray(data)
    counts = [0, 0, 0]
    for blk, k in bake_blocks(width, height, page[2], meshes).items():
        if colours[k] is None:
            continue
        o = at + block_linear(blk % bw, blk // bw, bw, gob_y)
        out[o:o + 16] = bc7_tint(out[o:o + 16], colours[k])
        counts[k] += 1
    return bytes(out), "blocks tinted: skin %d, lip %d, hair %d (%d meshes)" % (counts[0], counts[1], counts[2], len(meshes))


def kasumi_rig_file(kind, data, src, colours=None, dst=KASUMI_FACE, collapse_ends=False, bake=None):
    """One file of my eshmel's rigs, made from Eshmel's rig src: the folder name inside it changes, and her colours go in.
    Returns (bytes, note) or (None, why not)."""
    out = bytearray(data)
    if kind == "atlas.zst":
        if bytes(x ^ y for x, y in zip(data[:8], ATLAS_KEY)) != (src + ".png\n").encode():
            return None, "the first line is not %s.png" % src
        for i in range(len(src)):
            out[i] ^= ord(src[i]) ^ ord(dst[i])
        return bytes(out), "page %s.png" % dst

    if kind == "bntx.zst":
        old, new = b"\x03\x00" + src.encode() + b"\x00", b"\x03\x00" + dst.encode() + b"\x00"
        if data.count(old) != 1:
            return None, "the texture name %s is not there once" % src
        out, note = data.replace(old, new), "texture %s" % dst
        if bake:
            baked, why = bake_texture(out, bake[0], bake[1], colours or [None, None, None], bake[2] if len(bake) > 2 else None)
            out, note = (baked, note + "; " + why) if baked else (out, note + "; not baked: " + why)
        return out, note

    if kind == "spdb":
        for ext in (".atlas", ".skel"):
            old, new = ("%s/%s%s" % (src, src, ext)).encode(), ("%s/%s%s" % (dst, dst, ext)).encode()
            if bytes(out).count(old) != 1:
                return None, "%s is not there once" % old.decode()
            out = bytearray(bytes(out).replace(old, new))
        return bytes(out), "%s/%s.atlas, %s/%s.skel" % (dst, dst, dst, dst)

    if kind == "skel.zst":
        slots = _skel_slot_colours(data)
        if slots is None:
            return None, "not a Spine 4.1 skeleton"

        counts = [0, 0, 0]
        for name, at in slots:
            for k, suffix in enumerate(TINT_SLOTS):
                if name.endswith(suffix) and colours and colours[k]:
                    out[at:at + 4] = colours[k]
                    counts[k] += 1

        note = "slots coloured: skin %d (%s), lip %d (%s), hair %d (%s)" % tuple(
            x for k in range(3) for x in (counts[k], colours[k].hex() if colours and colours[k] else "none"))
        if collapse_ends:
            collapsed = kept = 0
            for _, at, _ in _clipping_entries(bytes(out), slots):
                _, q = _read_varint(out, at)   # key
                _, q = _read_varint(out, q)   # name
                if out[q] != 2:   # a clip: stays
                    kept += 1
                    continue
                _, q = _read_varint(out, q + 1)   # path
                vc, q = _read_varint(out, q + 4)   # past the colour
                tris, q = _read_varint(out, q + 8 * vc)   # past the uvs
                q += 2 * tris
                if out[q] == 0:   # unweighted: x and y per vertex
                    out[q + 1:q + 1 + 8 * vc] = bytes(8 * vc)
                    collapsed += 1
            note += "; clip end markers collapsed: %d (%d clipping attachments kept)" % (collapsed, kept)
        return bytes(out), note

    return None, "not a rig file"
