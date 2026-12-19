# SPDX-License-Identifier: GPL-3.0-or-later
"""Hand-built GameData containers, skeletons and message files the tests share, and ROMFS (FEFW_ROMFS: a RomFS dump for the
tests that check the game's own files)."""
import os
import struct
import gamedata_bin as gb
from randomizer import assets as ra, rigs as rr


class Builder:
    """Writes a GameData container: a schema at data offset 0, then one flat table (descriptor, object, records)."""

    def __init__(self):
        self.data = bytearray()
        self.fix = []           # (data offset, string) pointers to strings
        self.rel = []           # data offsets of pointers into the data (value already written)
        self.labels = []        # (data offset, name)

    def strptr(self, at, s):
        if s is not None:
            self.fix.append((at, s))

    def build(self):
        strs = bytearray()
        where = {}

        def soff(s):
            if s not in where:
                where[s] = len(strs)
                strs.extend(s.encode("utf-8") + b"\0")
            return where[s]

        names = [soff(n) for _, n in self.labels]
        for _, s in self.fix:
            soff(s)
        nptr = len(self.fix) + len(self.rel)
        start = len(self.data) + 8 * nptr + 8 * len(self.labels)   # strings, as a data offset
        d = bytearray(self.data)
        for at, s in self.fix:
            struct.pack_into("<Q", d, at, start + where[s])
        ptrs = sorted([at for at, _ in self.fix] + self.rel)
        body = bytes(d) + b"".join(struct.pack("<Q", p) for p in ptrs)
        body += b"".join(struct.pack("<II", at, n) for (at, _), n in zip(self.labels, names)) + bytes(strs)
        hdr = struct.pack("<4I", gb.HEADER + len(body), len(self.data), nptr, len(self.labels)) + struct.pack("<IIQ", 0, 1, 0)
        return hdr + body


PERSON_FIELDS = [("名前", "string", 8, 0x20), ("識別子", "string", 8, 0x28), ("性別", "u8", 1, 0x30), ("兵種", "data", 16, 0x38),
                 ("アセット流用", "data", 16, 0x48), ("アセットフラグ", "string", 8, 0x58), ("オリジナル", "data", 16, 0x60)]


REC = 0x70


def person(rows):
    """rows: (pid, mpid, ident, gender, job, reuse, aid[, original]). Returns Person.bin bytes."""
    b = Builder()
    d = b.data
    for name, typ, size, off in PERSON_FIELDS:
        at = len(d)
        d += bytes(0x20)
        b.strptr(at, name)
        b.strptr(at + 8, typ)
        struct.pack_into("<II", d, at + 24, size, off)
    first = len(d)
    for i, row in enumerate(rows):
        pid, mpid, ident, gender, job, reuse, aid = row[:7]
        orig = row[7] if len(row) > 7 else None
        at = len(d)
        d += bytes(REC)
        b.strptr(at + 8, pid)
        struct.pack_into("<I", d, at + 0x10, 0x10000 | i)
        b.strptr(at + 0x20, mpid)
        b.strptr(at + 0x28, ident)
        d[at + 0x30] = gender
        b.strptr(at + 0x38, job)
        b.strptr(at + 0x48, reuse)
        b.strptr(at + 0x58, aid)
        b.strptr(at + 0x60, orig)
        b.labels.append((at, pid))
    desc = len(d)
    d += bytes(0x40)
    struct.pack_into("<II", d, desc, gb.TABLE_VERSION, 1)
    b.strptr(desc + 8, "個人")
    struct.pack_into("<IIQ", d, desc + 16, REC, len(PERSON_FIELDS), 0)
    b.rel.append(desc + 24)                       # the schema pointer: data offset 0
    obj = desc + 0x20
    d += bytes(0x10)
    b.strptr(obj + 8, "個人")
    struct.pack_into("<I", d, obj + 0x10, len(rows) << 16)
    struct.pack_into("<QQ", d, obj + 0x20, desc, first)
    b.rel += [obj + 0x20, obj + 0x28]
    b.labels.append((obj, "個人"))
    return b.build()


def table(b, name, fields, rec_size, rows, write, label_records=False):
    """Adds a flat table to Builder b: schema, records (write(at, row) fills each), descriptor and object."""
    d = b.data
    schema = len(d)
    for fname, typ, size, off in fields:
        at = len(d)
        d += bytes(0x20)
        b.strptr(at, fname)
        b.strptr(at + 8, typ)
        struct.pack_into("<II", d, at + 24, size, off)
    first = len(d)
    for i, row in enumerate(rows):
        at = len(d)
        d += bytes(rec_size)
        b.strptr(at + 8, row[0])
        struct.pack_into("<II", d, at + 0x10, 0x10000 | i, (3 + i) << 16)
        if label_records and row[0]:
            b.labels.append((at, row[0]))
        write(at, row)
    desc = len(d)
    d += bytes(0x40)
    struct.pack_into("<II", d, desc, gb.TABLE_VERSION, 1)
    b.strptr(desc + 8, name)
    struct.pack_into("<IIQ", d, desc + 16, rec_size, len(fields), schema)
    b.rel.append(desc + 24)
    obj = desc + 0x20
    d += bytes(0x10)
    b.strptr(obj + 8, name)
    struct.pack_into("<I", d, obj + 0x10, len(rows) << 16)
    struct.pack_into("<QQ", d, obj + 0x20, desc, first)
    b.rel += [obj + 0x20, obj + 0x28]
    b.labels.append((obj, name))


def group_table(b, name, fields, rec_size, groups, write):
    """Adds a table of groups (depth 2, as a map's 配置 or a HubDispos file's オブジェクト) to Builder b: schema, each group's records
    (write(at, row) fills each), the groups, descriptor and object. groups: [(group name, rows)]."""
    d = b.data
    schema = len(d)
    for fname, typ, size, off in fields:
        at = len(d)
        d += bytes(0x20)
        b.strptr(at, fname)
        b.strptr(at + 8, typ)
        struct.pack_into("<II", d, at + 24, size, off)
    firsts, placed = [], []
    for gname, rows in groups:
        firsts.append(len(d) if rows else None)
        for i, row in enumerate(rows):
            at = len(d)
            d += bytes(rec_size)
            b.strptr(at + 8, row[0])
            struct.pack_into("<I", d, at + 0x10, 0x10000 | i)
            placed.append((at, row))
    for at, row in placed:          # after every record: write() may append (a string[]'s elements)
        write(at, row)
    garr = len(d)
    for g, (gname, rows) in enumerate(groups):
        go = len(d)
        d += bytes(0x30)
        b.strptr(go + 8, gname)
        struct.pack_into("<I", d, go + 0x10, len(rows) << 16 | g)
        if firsts[g] is not None:
            struct.pack_into("<Q", d, go + 0x20, firsts[g])
            b.rel.append(go + 0x20)
    desc = len(d)
    d += bytes(0x40)
    struct.pack_into("<II", d, desc, gb.TABLE_VERSION, 2)
    b.strptr(desc + 8, name)
    struct.pack_into("<IIQ", d, desc + 16, rec_size, len(fields), schema)
    b.rel.append(desc + 24)
    obj = desc + 0x20
    d += bytes(0x10)
    b.strptr(obj + 8, name)
    struct.pack_into("<I", d, obj + 0x10, len(groups) << 16)
    struct.pack_into("<QQ", d, obj + 0x20, desc, garr)
    b.rel += [obj + 0x20, obj + 0x28]
    b.labels.append((obj, name))


def string_list(b, at, items, width=8):
    """A string[] value at `at`: count | 8 << 16, then a pointer to an array of string pointers."""
    d = b.data
    struct.pack_into("<I", d, at, len(items) | width << 16)
    if not items:
        return
    arr = len(d)
    d += bytes(8 * len(items))
    for i, s in enumerate(items):
        b.strptr(arr + 8 * i, s)
    struct.pack_into("<Q", d, at + 8, arr)
    b.rel.append(at + 8)


def asset_table(entries, faces):
    """entries: (key, [[condition strings], ...], look, [keywords]); faces: (FID key, voice, face, 特殊), each labelled as in the game.
    Returns AssetTable.bin bytes."""
    b = Builder()
    lists = []          # string lists to lay out after the tables: (at, items)
    conds = []          # (at, alternatives)

    def write_entry(at, row):
        _, alts, look, kws = row
        conds.append((at + 0x20, alts))
        b.strptr(at + 0x30, look)
        lists.append((at + 0x40, kws))

    def write_face(at, row):
        b.strptr(at + 0x20, row[1])
        b.strptr(at + 0x28, row[2])
        b.data[at + 0x30] = row[3]

    table(b, "アセットテーブル", [("条件", "string[,]", 16, 0x20), ("容姿", "data", 16, 0x30), ("キーワード", "string[]", 16, 0x40)],
          0x50, entries, write_entry)
    table(b, "容姿情報", [("ボイス", "string", 8, 0x20), ("フェイス", "string", 8, 0x28), ("特殊", "u8", 1, 0x30)], 0x38, faces, write_face,
          label_records=True)
    for at, alts in conds:
        struct.pack_into("<I", b.data, at, len(alts) | 16 << 16)
        arr = len(b.data)
        b.data += bytes(16 * len(alts))
        struct.pack_into("<Q", b.data, at + 8, arr)
        b.rel.append(at + 8)
        for i, alt in enumerate(alts):
            string_list(b, arr + 16 * i, alt)
    for at, items in lists:
        string_list(b, at, items)
    b.labels.sort()
    return b.build()


ROWS = [
    ("PID_無し", None, None, 0, None, None, None),
    ("PID_カイ", "MPID_Kai", "Kai", 1, "JID_無職", None, "AID_カイ"),
    ("PID_トロイア", "MPID_Troja", "Tro", 2, "JID_バトルモンク", None, "AID_トロイア"),
    ("PID_リンド", "MPID_Lindo", "Lin", 1, None, None, "AID_リンド"),
    ("PID_イシュマール", "MPID_Ishmal", "Ism", 1, None, None, "AID_イシュマール"),
    ("PID_ダグザ", "MPID_Dagda", "Dag", 1, None, None, "AID_ダグザ"),
    ("PID_SC00_05_カイ", "MPID_Kai", "Kai", 1, "JID_オリハルディア", "PID_カイ", None),
    ("PID_SC00_05_リンド", "MPID_Lindo", "Lin", 1, "JID_ハイエピタフ", "PID_リンド", None),
    ("PID_SC00_06_ダグザ竜", "MPID_Dagda", "Dag", 0, "JID_ダグザ竜", None, None),
    ("PID_SC00_06_ダグザ", "MPID_Dagda", "Dag", 1, "JID_ジ・エターナル", "PID_ダグザ", "AID_ダグザ_冥将"),
    ("PID_SC00_13_アナトリア替", "MPID_WhitePeople", None, 1, None, None, "AID_モブ"),
    ("PID_SC11_05_リンド代", "MPID_Lindo", "Lin", 1, None, "PID_カイ", None),     # borrows another character's base (as SC11_05_ザーコネ)
]


def skeleton(slots, version="4.1.24", nonessential=True, bones=2, strings=("00_Eye", "x")):
    """A Spine binary skeleton up to its slots (then a byte the edit must keep): slot names as given, each on bone 0."""
    s = rr._skel_string
    out = b"\x11" * 8 + s(version) + struct.pack(">4f", 0, 0, 100, 100) + bytes([nonessential])
    if nonessential:
        out += struct.pack(">f", 30) + s("./images/") + s("")
    out += bytes([len(strings)]) + b"".join(s(x) for x in strings)  # the string table (attachment names)
    out += bytes([bones])
    for i in range(bones):
        out += s("bone%d" % i) + (bytes([0]) if i else b"") + bytes(32) + bytes([0, 1]) + (b"\xff" * 4 if nonessential else b"")
    out += bytes([len(slots)])
    for name in slots:
        out += s(name) + bytes([0]) + b"\xff" * 8 + bytes([1, 0])
    return out + b"\x7e"


def msbt(speakers, rec=20, tail=b"TAILDATA", labels=None):
    """An MSBT file like Levelup.msbt: LBL1 (the labels, one hash slot; MID_LevelUp_Kra0_00, _01... unless given), ATR1 with a record a
    line whose field 3 is the offset of its speaker's string in the area after the records (0 for none), and TXT2 (filler, `tail`)."""
    labels = labels or ["MID_LevelUp_Kra0_%02d" % i for i in range(len(speakers))]
    lbl = struct.pack("<III", 1, len(labels), 12)
    for i, name in enumerate(labels):
        lbl += bytes([len(name)]) + name.encode() + struct.pack("<I", i)
    area = bytearray()
    recs = bytearray()
    base = 8 + rec * len(speakers)
    for sp in speakers:
        r = bytearray(rec)
        if sp is not None:
            struct.pack_into("<I", r, 12, base + len(area))
            area += sp.encode() + b"\0"
        recs += r
    atr = struct.pack("<II", len(speakers), rec) + recs + area

    def section(magic, data):
        out = magic + struct.pack("<I", len(data)) + bytes(8) + data
        return out + b"\xab" * (-len(out) % 16)
    body = section(b"LBL1", lbl) + section(b"ATR1", bytes(atr)) + section(b"TXT2", tail)
    head = bytearray(b"MsgStdBn\xff\xfe" + bytes(22))
    head[0xC] = 0
    struct.pack_into("<H", head, 0xE, 3)
    struct.pack_into("<I", head, 0x12, 0x20 + len(body))
    return bytes(head) + body


def msbt_lines(lines, slots=3):
    """An MSBT file laid out as Levelup.msbt is: LBL1 (`slots` hash slots, labels by quotes.label_slot), ATO1 (fields at 0, 4, 8, 12, 16
    (1 byte) and 17: a 21-byte record), ATR1 (fields 0, 4, 8 point to "", 12 to the speaker or "", 16 the line's index, 17 to "z<index>"),
    TSY1 (the index, 4 bytes), TXT2 (UTF-8 texts) and AOCM (the index + 0x10). lines: [(label, speaker or None, text)]."""
    from randomizer.quotes import label_slot
    rec = 21
    buckets = [[] for _ in range(slots)]
    for i, (label, _, _) in enumerate(lines):
        buckets[label_slot(label.encode(), slots)].append((label.encode(), i))
    table, entries = struct.pack("<I", slots), b""
    for b in buckets:
        table += struct.pack("<II", len(b), 4 + 8 * slots + len(entries))
        for name, i in b:
            entries += bytes([len(name)]) + name + struct.pack("<I", i)
    ato = struct.pack("<6I", 0, 4, 8, 12, 16, 17) + struct.pack("<I", 0xFFFFFFFF)
    base = 8 + rec * len(lines)
    area, at = bytearray(b"\0"), {}               # "" first

    def string(text):
        if text not in at:
            at[text] = base + len(area)
            area.extend(text.encode() + b"\0")
        return at[text]
    at[""] = base
    recs = bytearray()
    for i, (_, sp, _) in enumerate(lines):
        recs += struct.pack("<IIII", base, base, base, string(sp or "")) + bytes([i]) + struct.pack("<I", string("z%d" % i))
    atr = struct.pack("<II", len(lines), rec) + bytes(recs) + bytes(area)
    texts = [t.encode() + b"\0" for _, _, t in lines]
    offs, o = [], 4 + 4 * len(lines)
    for t in texts:
        offs.append(o)
        o += len(t)
    txt = struct.pack("<I", len(lines)) + struct.pack("<%dI" % len(lines), *offs) + b"".join(texts)
    tsy = b"".join(struct.pack("<I", i) for i in range(len(lines)))
    aocm = struct.pack("<H", len(lines)) + bytes(0x10 + i for i in range(len(lines)))

    def section(magic, data):
        out = magic + struct.pack("<I", len(data)) + bytes(8) + data
        return out + b"\xab" * (-len(out) % 16)
    body = (section(b"LBL1", table + entries) + section(b"ATO1", ato) + section(b"ATR1", atr) + section(b"TSY1", tsy)
            + section(b"TXT2", txt) + section(b"AOCM", aocm))
    head = bytearray(b"MsgStdBn\xff\xfe" + bytes(22))
    struct.pack_into("<H", head, 0xE, 6)
    struct.pack_into("<I", head, 0x12, 0x20 + len(body))
    return bytes(head) + body


def voice_list(names):
    """A voice list (Sound/V_EN.bin): (name, kind) records as given, each with the path stream/<name>.opus."""
    out = bytearray([1])
    for name, kind in names:
        out += bytes(~c & 0xFF for c in name.encode()) + b"\0" + bytes(~c & 0xFF for c in ("stream/%s.opus" % name).encode()) + b"\0"
        out += bytes([kind, 0])
    return bytes(out) + bytes(4)


def voice_elf(events, voices, extra=b""):
    """A V_System voice-event file (randomizer/voices.py add_events() describes the layout): events [(name, [clip names])], voices
    [(event name, clip name)], each entry with a pointer to "" at +0x58 as the game's have; `extra` is appended to .rodata.str1.1
    unreferenced. Laid out as add_events() lays a file out (sections in order, each at its alignment)."""
    from randomizer import voices as rv
    ro = bytearray(b"\0")
    where = {b"": 0}

    def sref(text):
        if text not in where:
            where[text] = len(ro)
            ro.extend(text + b"\0")
        return where[text]
    data = bytearray(16)                                     # s_voiceDataList
    seq_at = len(data)
    data += bytes(rv.SEQ_SIZE * len(events))
    seq_list = len(data)
    data += bytes(16)
    voice_at = len(data)
    data += bytes(rv.VOICE_SIZE * len(voices))
    rel = []                                                 # (offset, symbol: 1 .data / 2 .rodata, addend)

    def entry(at, key_fields, keys, name_field, name):
        for f, k in zip(key_fields, keys):
            struct.pack_into("<Q", data, at + f, k)
        rel.append((at + name_field, 2, sref(name)))
        rel.append((at + 0x58, 2, 0))
    for i, (ev, clips) in enumerate(events):
        at = seq_at + i * rv.SEQ_SIZE
        entry(at, rv.SEQ_KEYS, [rv.sound_key(ev)] * 3, rv.SEQ_NAME, ev)
        arr = len(data)
        data += bytes(rv.VOICE_SIZE * len(clips))
        for j, c in enumerate(clips):
            entry(arr + j * rv.VOICE_SIZE, (0, 0x20), [rv.sound_key(c)] * 2, rv.VOICE_NAME, c)
        rel.append((at + rv.SEQ_CLIPS, 1, arr))
        struct.pack_into("<Q", data, at + rv.SEQ_COUNT, len(clips))
    for i, (ev, c) in enumerate(voices):
        entry(voice_at + i * rv.VOICE_SIZE, (0, 0x20), [rv.sound_key(ev), rv.sound_key(c)], rv.VOICE_NAME, c)
    rel += [(0, 1, voice_at), (seq_list, 1, seq_at)]
    struct.pack_into("<Q", data, 8, len(voices))
    struct.pack_into("<Q", data, seq_list + 8, len(events))
    ro += extra
    rel.sort()
    strtab = bytearray(b"\0")

    def name(text):
        strtab.extend(text + b"\0")
        return len(strtab) - len(text) - 1
    sec_names = [name(n) for n in (b".strtab", b".text", b".data", b".rela.data", b".rodata.str1.1", b".symtab")]
    syms = [(0, 0, 0, 0, 0), (0, 3, 3, 0, 0), (0, 3, 5, 0, 0),
            (name(rv.VOICE_LIST.encode()), 0x11, 3, 0, 16), (name(rv.SEQ_LIST.encode()), 0x11, 3, seq_list, 16)]
    symtab = b"".join(struct.pack("<IBBHQQ", n, info, 0, shn, v, sz) for n, info, shn, v, sz in syms)
    rela = b"".join(struct.pack("<QQq", o, (s << 32) | rv.R_ABS64, a) for o, s, a in rel)
    # sections: 1 .strtab, 2 .text, 3 .data, 4 .rela.data, 5 .rodata.str1.1, 6 .symtab; file order .text .data .rodata .symtab .rela .strtab
    bodies = {1: bytes(strtab), 2: b"", 3: bytes(data), 4: rela, 5: bytes(ro), 6: symtab}
    kinds = {1: (3, 1, 0, 0, 0), 2: (1, 4, 0, 0, 0), 3: (1, 8, 0, 0, 0), 4: (4, 8, 6, 3, 24), 5: (1, 1, 0, 0, 1), 6: (2, 8, 1, 3, 24)}
    out = bytearray(rv.ELF_HEAD)
    offs = {}
    for i in (2, 3, 5, 6, 4, 1):
        a = kinds[i][1]
        out += bytes((len(out) + a - 1) // a * a - len(out))
        offs[i] = len(out)
        out += bodies[i]
    out += bytes((len(out) + 7) // 8 * 8 - len(out))
    shoff = len(out)
    out += bytes(rv.SHDR)
    for i in range(1, 7):
        typ, align, link, info, ent = kinds[i]
        out += struct.pack("<IIQQQQIIQQ", sec_names[i - 1], typ, 0, 0, offs[i], len(bodies[i]), link, info, align, ent)
    out[:16] = b"\x7fELF\x02\x01\x01" + bytes(9)
    struct.pack_into("<HHIQQQIHHHHHH", out, 16, 1, 183, 1, 0, 0, shoff, 0, rv.ELF_HEAD, 0, 0, rv.SHDR, 7, 1)
    return bytes(out)


KON = ("PID_コン・ムー", "MPID_KonMoe", "Kon", 1, None, None, "AID_コン・ムー")


def scramble(text):
    return bytes(b ^ rr.ATLAS_KEY[i % len(rr.ATLAS_KEY)] for i, b in enumerate(text.encode()))


def mesh(key, uvs, tris, kind=2, path=0):
    """A skin entry: a mesh (key ref, no name, type 2, path ref, colour, uvs, triangles, unweighted vertices, hull, no sequence, no
    edges, width, height; nonessential)."""
    n = len(uvs) // 2
    return (bytes([key, 0, kind, path]) + b"\xff" * 4 + bytes([n]) + struct.pack(">%df" % len(uvs), *uvs) + bytes([len(tris)])
            + struct.pack(">%dH" % len(tris), *tris) + bytes([0]) + bytes(8 * n) + bytes([n, 0, 0]) + bytes(8))


def anim_asset_table(entries):
    """entries: ([[condition strings], ...], [animation sets], body model or None). Returns AssetTable.bin bytes: look entries with a
    condition, a body model and animations (one portrait entry, which apply_assets needs)."""
    b = Builder()
    late = []           # (at, alternatives or None, items)

    def write_entry(at, row):
        alts, anims, body = row[1:]
        late.append((at + 0x20, alts, None))
        late.append((at + 0x30, None, anims))
        b.strptr(at + 0x40, body)

    def write_face(at, row):
        b.strptr(at + 0x20, "Kai0")
        b.strptr(at + 0x28, "017_Std")

    table(b, "アセットテーブル", [("条件", "string[,]", 16, 0x20), ("アニメ", "string[]", 16, 0x30), ("体モデル", "string", 8, 0x40),
                                ("容姿", "data", 16, 0x48), ("キーワード", "string[]", 16, 0x58)], 0x68,
          [(None,) + tuple(row) for row in entries], write_entry)
    table(b, "容姿情報", [("ボイス", "string", 8, 0x20), ("フェイス", "string", 8, 0x28), ("特殊", "u8", 1, 0x30)], 0x38,
          [("FID_カイ",)], write_face, label_records=True)
    for at, alts, items in late:
        if alts is None:
            string_list(b, at, items)
            continue
        struct.pack_into("<I", b.data, at, len(alts) | 16 << 16)
        arr = len(b.data)
        b.data += bytes(16 * len(alts))
        struct.pack_into("<Q", b.data, at + 8, arr)
        b.rel.append(at + 8)
        for i, alt in enumerate(alts):
            string_list(b, arr + 16 * i, alt)
    b.labels.sort()
    return b.build()



OUTFIT_COLUMNS = (("条件", "string[,]", 16, 0x20), ("アニメ", "string[]", 16, 0x30), ("体モデル", "string", 8, 0x40),
                  ("足音", "string", 8, 0x48), ("鎧(服)材質", "string", 8, 0x50), ("足跡エフェクト", "string[]", 16, 0x58),
                  ("アクセサリ", "string[]", 16, 0x68))


def outfit_asset_table(entries):
    """entries: ([[condition strings], ...], [animation sets], body model, footsteps, material, [footprints], [accessories]) (None:
    no value). Returns AssetTable.bin bytes: look entries with the fields apply_outfits reads (rows 3, 4, 5...)."""
    b = Builder()
    late = []           # (at, alternatives or None, items)

    def write_entry(at, row):
        alts, anims, body, sound, material, foot, acc = row[1:]
        late.append((at + 0x20, alts, None))
        late.append((at + 0x30, None, anims))
        b.strptr(at + 0x40, body)
        b.strptr(at + 0x48, sound)
        b.strptr(at + 0x50, material)
        late.append((at + 0x58, None, foot))
        late.append((at + 0x68, None, acc))

    table(b, "アセットテーブル", list(OUTFIT_COLUMNS), 0x78, [(None,) + tuple(row) for row in entries], write_entry)
    for at, alts, items in late:
        if alts is None:
            string_list(b, at, items)
            continue
        struct.pack_into("<I", b.data, at, len(alts) | 16 << 16)
        arr = len(b.data)
        b.data += bytes(16 * len(alts))
        struct.pack_into("<Q", b.data, at + 8, arr)
        b.rel.append(at + 8)
        for i, alt in enumerate(alts):
            string_list(b, arr + 16 * i, alt)
    b.labels.sort()
    return b.build()


def outfit_entries(data):
    """[(alternatives, sets, body, footsteps, material, footprints, accessories)] of an AssetTable.bin's look entries, and their
    headers [(u32 at 0x10, u32 at 0x14)], read by field name."""
    b = gb.GameDataBin(data)
    t = b.table("アセットテーブル")
    off = {f.name: f.off for f in t.fields}

    def strings(at):
        arr = b.ptr(at + 8)
        return [] if arr is None else [b.string(arr + 8 * i) for i in range(b.u32(at) & 0xFFFF)]

    out, heads = [], []
    for rec in t.records():
        word, arr = b.u32(rec + off["条件"]), b.ptr(rec + off["条件"] + 8)
        alts = [] if arr is None else [strings(arr + (word >> 16) * k) for k in range(word & 0xFFFF)]
        out.append((alts, strings(rec + off["アニメ"]), b.string(rec + off["体モデル"]), b.string(rec + off["足音"]),
                    b.string(rec + off["鎧(服)材質"]), strings(rec + off["足跡エフェクト"]), strings(rec + off["アクセサリ"])))
        heads.append((b.u32(rec + 0x10), b.u32(rec + 0x14)))
    return out, heads


def look_entries(data):
    """[(alternatives, animation sets, body model)] of an AssetTable.bin's look entries."""
    b = gb.GameDataBin(data)
    t = b.table("アセットテーブル")
    f_cond, f_anim = t.field("条件").off, t.field("アニメ").off
    f_body = next((f.off for f in t.fields if f.name == "体モデル"), None)

    def strings(at):
        arr = b.ptr(at + 8)
        return [] if arr is None else [b.string(arr + 8 * i) for i in range(b.u32(at) & 0xFFFF)]

    out = []
    for rec in t.records():
        word, arr = b.u32(rec + f_cond), b.ptr(rec + f_cond + 8)
        alts = [] if arr is None else [strings(arr + (word >> 16) * k) for k in range(word & 0xFFFF)]
        out.append((alts, strings(rec + f_anim), b.string(rec + f_body) if f_body is not None else None))
    return out


GUARD = ra.FOOT_GUARD


ROMFS = os.environ.get("FEFW_ROMFS")


LOCO = ("IdleStart", "IdleLoop", "IdleDStart", "IdleDLoop", "RunStart", "RunLoop", "WalkLoop", "WalkLLoop", "WalkRLoop")


MARTILA_COLUMNS = (("条件", "string[,]", 16, 0x20), ("容姿", "data", 16, 0x30), ("体モデル", "string", 8, 0x40), ("足音", "string", 8, 0x48),
                   ("鎧(服)材質", "string", 8, 0x50), ("足跡エフェクト", "string[]", 16, 0x58), ("頭モデル", "string", 8, 0x68))


def martila_asset_table(entries):
    """entries: ([[condition strings], ...], look, body model, footsteps, material, head) (None: no value). Returns AssetTable.bin
    bytes: look entries with the fields martila.apply_assets reads (rows 3, 4, 5...), no footprints."""
    b = Builder()
    late = []

    def write_entry(at, row):
        alts, look, body, sound, material, head = row[1:]
        late.append((at + 0x20, alts))
        b.strptr(at + 0x30, look)
        b.strptr(at + 0x40, body)
        b.strptr(at + 0x48, sound)
        b.strptr(at + 0x50, material)
        struct.pack_into("<I", b.data, at + 0x58, 8 << 16)
        b.strptr(at + 0x68, head)

    table(b, "アセットテーブル", list(MARTILA_COLUMNS), 0x70, [(None,) + tuple(row) for row in entries], write_entry)
    for at, alts in late:
        struct.pack_into("<I", b.data, at, len(alts) | 16 << 16)
        arr = len(b.data)
        b.data += bytes(16 * len(alts))
        struct.pack_into("<Q", b.data, at + 8, arr)
        b.rel.append(at + 8)
        for i, alt in enumerate(alts):
            string_list(b, arr + 16 * i, alt)
    b.labels.sort()
    return b.build()


def martila_entries(data):
    """[(alternatives, look, body, footsteps, material, head)] of martila_asset_table's look entries, and their headers."""
    b = gb.GameDataBin(data)
    t = b.table("アセットテーブル")
    off = {f.name: f.off for f in t.fields}

    def strings(at):
        arr = b.ptr(at + 8)
        return [] if arr is None else [b.string(arr + 8 * i) for i in range(b.u32(at) & 0xFFFF)]

    out, heads = [], []
    for rec in t.records():
        word, arr = b.u32(rec + off["条件"]), b.ptr(rec + off["条件"] + 8)
        alts = [] if arr is None else [strings(arr + (word >> 16) * k) for k in range(word & 0xFFFF)]
        out.append((alts, b.string(rec + off["容姿"]), b.string(rec + off["体モデル"]), b.string(rec + off["足音"]),
                    b.string(rec + off["鎧(服)材質"]), b.string(rec + off["頭モデル"])))
        heads.append((b.u32(rec + 0x10), b.u32(rec + 0x14)))
    return out, heads


def story_msbt(lines, tail=b"TAILDATA"):
    """An MSBT file like a story file (1_LED_Battle.msbt): LBL1 (one hash slot), ATR1 with a 28-byte record a line whose fields 12
    (speaker), 16 (display name), 20 (portrait) and 24 (expression) point to strings in the area after the records ("" first), and
    TXT2 (filler, `tail`). lines: [(label, speaker, display, portrait)]."""
    lbl = struct.pack("<III", 1, len(lines), 12)
    for i, (name, *_) in enumerate(lines):
        lbl += bytes([len(name.encode())]) + name.encode() + struct.pack("<I", i)
    rec = 28
    base = 8 + rec * len(lines)
    area, at = bytearray(b"\0"), {"": base}

    def string(text):
        if text not in at:
            at[text] = base + len(area)
            area.extend(text.encode() + b"\0")
        return at[text]
    recs = bytearray()
    for _, speaker, display, portrait in lines:
        recs += struct.pack("<7I", base, base, base, string(speaker), string(display), string(portrait), string("真剣"))
    atr = struct.pack("<II", len(lines), rec) + bytes(recs) + bytes(area)

    def section(magic, data):
        out = magic + struct.pack("<I", len(data)) + bytes(8) + data
        return out + b"\xab" * (-len(out) % 16)
    body = section(b"LBL1", lbl) + section(b"ATR1", atr) + section(b"TXT2", tail)
    head = bytearray(b"MsgStdBn\xff\xfe" + bytes(22))
    struct.pack_into("<H", head, 0xE, 3)
    struct.pack_into("<I", head, 0x12, 0x20 + len(body))
    return bytes(head) + body


def story_fields(data):
    """[(speaker, display, portrait, expression)] of story_msbt's lines (read back from the file as it is)."""
    p = 0x20
    for _ in range(struct.unpack_from("<H", data, 0xE)[0]):
        size = struct.unpack_from("<I", data, p + 4)[0]
        if data[p:p + 4] == b"ATR1":
            area = data[p + 16:p + 16 + size]
            count, rec = struct.unpack_from("<II", area, 0)

            def s(v):
                return area[v:area.index(b"\0", v)].decode()
            return [tuple(s(struct.unpack_from("<I", area, 8 + k * rec + o)[0]) for o in (12, 16, 20, 24)) for k in range(count)]
        p = (p + 16 + size + 15) & ~15
    return None


def profile_table(rows):
    """Profile.bin bytes: one table プロフィール of (key, 偽名) rows, the keys labelled."""
    b = Builder()

    def write(at, row):
        b.strptr(at + 0x20, row[1])
    table(b, "プロフィール", [("偽名", "string", 8, 0x20), ("身長(cm)", "u8", 1, 0x28)], 0x30, rows, write, label_records=True)
    b.labels.sort()
    return b.build()
