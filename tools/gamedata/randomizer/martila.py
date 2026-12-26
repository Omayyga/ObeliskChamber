"""Martila: Maria's disguise on Leda's route, so whoever replaces Maria plays her; she is also Mahna's Part 3 look.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_martila.cpp.

    Part 3 look     Mahna has none in the game, so she gets Martila's: with a class outfit in a class, else in Martila's dress
    replacement     plays Martila in their Part 3 look and own outfit, in battle too; without a Part 3 look, in their plain one
    lines           Martila's lines show the replacement's name and portrait
    profile         shows the replacement's name

In the game, the chapter flag AID_マルティラ [Martila] is set just before the battle SC14_14 and cleared after it.
"""
import struct

import gamedata_bin
import gamedata_edit

from .assets import MAHNA_AID, MARTILA_LOOK, OUTFIT_FIELDS, OUTFIT_GATE, PART3
from .common import fnv1a64
from .units import ESHMEL_AID

MARTILA_FLAG = "AID_マルティラ"   # [Martila]

# >> where a line keeps its speaker, shown name and portrait <<
SPEAKER_FIELD, DISPLAY_FIELD, PORTRAIT_FIELD = 12, 16, 20
MAHNA_SPEAKER = "マーナ"   # [Mahna]
MARTILA_DISPLAY = "Martira"
MARTILA_FILES = ["1_LED_Battle", "1_LED_c04", "1_LED_c09", "1_LED_c11", "MV14_05", "Die"]

PROFILE_TABLE = "プロフィール"   # [profile]
PROFILE_KEY = "PRF_マルティラ"   # [Martila]
ALIAS_FIELD = "偽名"   # [alias]


def replacement(mapping):
    return next((r for o, r in mapping if o.aid == MAHNA_AID and o.ident != r.ident and r.aid), None)


def _reader(data):
    b = gamedata_bin.GameDataBin(bytes(data))
    assets = b.table("アセットテーブル")   # [asset table]
    names = {f.name for f in assets.fields}
    if not {"条件", "容姿", *OUTFIT_FIELDS} <= names:   # [condition], [look]
        return None
    f_cond = assets.field("条件").off

    def strings(at):
        n, arr = b.u32(at) & 0xFFFF, b.ptr(at + 8)
        return [] if arr is None else [b.string(arr + 8 * i) for i in range(n)]

    def alts(rec):
        word, arr = b.u32(rec + f_cond), b.ptr(rec + f_cond + 8)
        return [] if arr is None else [strings(arr + (word >> 16) * i) for i in range(word & 0xFFFF)]

    entries = list(assets.records())
    return b, assets, entries, {r: alts(r) for r in entries}


def martila_look(data, aid):
    """The look aid plays Martila in: the Part 3 one, else the plain one; the last one wins."""
    read = _reader(data)
    if read is None or not aid:
        return None
    b, assets, entries, conds = read
    f_look = assets.field("容姿").off   # [look]
    for terms in ([aid, PART3], [aid]):
        found = [b.string(r + f_look) for r in entries if terms in conds[r] and b.string(r + f_look)]
        if found:
            return found[-1]
    return None


def apply_assets(data, rep=None):
    """Mahna's Part 3 look, and rep's as Martila. Returns (bytes, what changed).

    The new entry is a copy of the Martila entry, without the dress, so that class outfits show."""
    read = _reader(data)
    if read is None:
        return bytes(data), []
    b, assets, entries, conds = read
    f_cond, f_look = assets.field("条件").off, assets.field("容姿").off   # [condition], [look]
    outfit = [assets.field(n) for n in OUTFIT_FIELDS]
    H, size = gamedata_bin.HEADER, assets.rec_size
    changes = []

    martila = next((r for r in entries if conds[r] == [[MAHNA_AID, MARTILA_FLAG]] and b.string(r + f_look) == MARTILA_LOOK), None)
    insert = None
    rebuilt = {}
    if martila is None or any([MAHNA_AID, PART3] in conds[r] for r in entries):
        changes.append("%s & %s: skipped" % (MAHNA_AID, PART3))
    else:
        insert = martila
        rebuilt[martila] = conds[martila] + [[MAHNA_AID, PART3, g] for g in OUTFIT_GATE]
        changes.append("%s & %s -> %s (after look entry %d)" % (MAHNA_AID, PART3, MARTILA_LOOK, entries.index(martila)))

    if rep and rep != MAHNA_AID:
        if not any([rep, PART3] in conds[r] and b.string(r + f_look) for r in entries):
            changes.append("%s: no Part 3 look, its own as Martila" % rep)
        else:
            n = 0
            for r in entries:
                if r in rebuilt or any(ESHMEL_AID in alt for alt in conds[r]):
                    continue
                new, worn = [], False
                outfit_entry = [rep, PART3, OUTFIT_GATE[0]] in conds[r]

                for alt in conds[r]:
                    new.append(list(alt))
                    if rep in alt and PART3 in alt:
                        if outfit_entry and len(alt) == 3 and alt[0] == rep and alt[1] == PART3 and alt[2] in OUTFIT_GATE:
                            worn = True
                        else:
                            new.append([MARTILA_FLAG if t == PART3 else t for t in alt])
                    elif rep in alt and "!" + PART3 in alt:
                        new[-1].append("!" + MARTILA_FLAG)

                if worn:
                    new.append([rep, MARTILA_FLAG])
                if new != conds[r]:
                    rebuilt[r] = new
                    n += 1
            changes.append("%s: Part 3 look as Martila (%d look entries)" % (rep, n))

    if insert is None and not rebuilt:
        return bytes(data), changes

    def cond_size(alts):
        return 16 * len(alts) + 8 * sum(len(a) for a in alts)

    order = sorted(rebuilt, key=lambda r: (r != martila, r))
    new_alts = [[MAHNA_AID, PART3]] if insert is not None else []
    aux_size = cond_size(new_alts) + sum(cond_size(rebuilt[r]) for r in order)
    labels = {name: at for at, name in b.labels}
    data_end, n_new = b.data_size, 1 if insert is not None else 0

    e = gamedata_edit.Editor(data)
    e.u32(labels["アセットテーブル"] + 0x10, (len(entries) + n_new) << 16)   # [asset table]
    e.insert(data_end, bytes(aux_size))
    if insert is not None:
        e.insert(insert + size, bytes(b.d[H + insert:H + insert + size]))

    def now(at):
        """Where an old place in the file is now."""
        return at + (size if insert is not None and insert + size <= at else 0) + (aux_size if at >= data_end else 0)

    def cond_list(at, alts):
        strs = at + 16 * len(alts)
        for k, alt in enumerate(alts):
            e.u32(at + 16 * k, len(alt) | 8 << 16)
            e.set_ptr(at + 16 * k + 8, strs)
            for m, t in enumerate(alt):
                e.set_ptr(strs + 8 * m, t)
            strs += 8 * len(alt)
        return strs

    lists = now(data_end) - aux_size
    if insert is not None:
        rec = insert + size
        skip = {f_cond + 8} | {o for f in outfit for o in range(f.off, f.off + f.size, 8)}
        for o in range(0, size, 8):
            if insert + o in b.ptrs and o not in skip:
                e.copy_ptr(rec + o, insert + o)

        for f in outfit:
            e.data[rec + f.off:rec + f.off + f.size] = bytes(f.size)
            if f.size == 16:
                e.u32(rec + f.off, b.u32(insert + f.off) & 0xFFFF0000)

        e.u32(rec + f_cond, len(new_alts) | 16 << 16)
        e.set_ptr(rec + f_cond + 8, lists)
        lists = cond_list(lists, new_alts)

    for r in order:
        e.u32(now(r) + f_cond, len(rebuilt[r]) | 16 << 16)
        e.set_ptr(now(r) + f_cond + 8, lists)
        lists = cond_list(lists, rebuilt[r])

    rows = [b.u32(r + 0x14) >> 16 for r in entries]
    for i in range(len(entries) + n_new):
        at = entries[0] + size * i
        e.u32(at + 0x10, (e.u32(at + 0x10) & 0xFFFF0000) | i)
        e.u32(at + 0x14, (rows[i] if i < len(rows) else rows[-1] + 1 + i - len(rows)) << 16)
    return e.build(), changes


def assets_line(changes, edited):
    added = sum(1 for c in changes if c.startswith("%s & %s -> " % (MAHNA_AID, PART3)))
    rep = next((c for c in changes if ": Part 3 look as Martila (" in c or ": no Part 3 look, its own as Martila" in c), None)
    return "randomizer: AssetTable.bin: Martila: %d Mahna Part 3 look entries, %s (fnv1a64 %016x)" % (
        added, rep or "no replacement", fnv1a64(edited))


def apply_msbt(data, look):
    """Martila's lines show the speaker's own name, and this look's portrait. Returns (bytes, lines changed, portraits changed)."""
    if len(data) < 0x20 or data[:8] != b"MsgStdBn" or data[8:10] != b"\xff\xfe" or data[0xC] != 0:
        return data, 0, 0

    nsec = struct.unpack_from("<H", data, 0xE)[0]
    p, atr = 0x20, None
    for _ in range(nsec):
        if p + 16 > len(data):
            return data, 0, 0
        size = struct.unpack_from("<I", data, p + 4)[0]
        if data[p:p + 4] == b"ATR1":
            atr = (p, size)
        p = (p + 16 + size + 15) & ~15

    if atr is None or atr[0] + 16 + atr[1] > len(data):
        return data, 0, 0
    at, size = atr
    area = bytearray(data[at + 16:at + 16 + size])
    if len(area) < 8:
        return data, 0, 0

    count, rec = struct.unpack_from("<II", area, 0)
    recs_end = 8 + count * rec
    if rec < PORTRAIT_FIELD + 4 or recs_end > len(area):
        return data, 0, 0

    starts, i = {}, recs_end
    while i < len(area):
        end = area.find(b"\0", i)
        if end < 0:
            return data, 0, 0
        starts.setdefault(bytes(area[i:end]), i)
        i = end + 1

    def text(f):
        v = struct.unpack_from("<I", area, f)[0]
        if not recs_end <= v < len(area) or (v > recs_end and area[v - 1] != 0):
            return None
        return bytes(area[v:area.index(b"\0", v)]).decode("utf-8", "surrogateescape")

    def put(f, new):
        raw = new.encode("utf-8")
        if raw not in starts:
            starts[raw] = len(area)
            area.extend(raw + b"\0")
        struct.pack_into("<I", area, f, starts[raw])

    lines = faces = 0
    for k in range(count):
        base = 8 + k * rec
        if text(base + SPEAKER_FIELD) != MAHNA_SPEAKER or text(base + DISPLAY_FIELD) != MARTILA_DISPLAY:
            continue
        put(base + DISPLAY_FIELD, "")
        lines += 1
        if text(base + PORTRAIT_FIELD) == MARTILA_LOOK:
            put(base + PORTRAIT_FIELD, look)
            faces += 1

    if not lines:
        return data, 0, 0
    out = bytearray(data[:at])
    out += data[at:at + 4] + struct.pack("<I", len(area)) + data[at + 8:at + 16] + area
    out += b"\xab" * (-len(out) % 16)
    out += data[(at + 16 + size + 15) & ~15:]
    struct.pack_into("<I", out, 0x12, len(out))
    return bytes(out), lines, faces


def msbt_line(path, lines, faces, look):
    return "randomizer: %s: Martila: %d lines with the speaker's name, %d portraits %s" % (path, lines, faces, look)


def apply_profile(data, mpid):
    """Martila's profile shows this name. Returns (bytes, whether it changed)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = next((t for t in b.tables() if t.name == PROFILE_TABLE and t.depth == 1), None)
    f = next((f for f in t.fields if f.name == ALIAS_FIELD and f.type == "string"), None) if t is not None else None
    if f is None or not mpid:
        return bytes(data), False

    rec = next((r for r in t.records() if b.key(r) == PROFILE_KEY), None)
    if rec is None or b.string(rec + f.off) == mpid:
        return bytes(data), False

    e = gamedata_edit.Editor(data)
    e.set_ptr(rec + f.off, mpid)
    return e.build(), True


def profile_line(changed, mpid, edited):
    return "randomizer: Profile.bin: Martila's profile names %s (fnv1a64 %016x)" % (mpid if changed else "nobody new", fnv1a64(edited))
