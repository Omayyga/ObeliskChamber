# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for gamedata_bin.py and randomize_units.py on hand-built files.  python -I tools/gamedata/test_randomize_units.py"""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamedata_bin as gb  # noqa: E402
import gamedata_edit as ge  # noqa: E402
import inspect_romfs as ir  # noqa: E402
import randomize_units as ru  # noqa: E402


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
                 ("アセット流用", "data", 16, 0x48), ("アセットフラグ", "string", 8, 0x58)]
REC = 0x60


def person(rows):
    """rows: (pid, mpid, ident, gender, job, reuse, aid). Returns Person.bin bytes."""
    b = Builder()
    d = b.data
    for name, typ, size, off in PERSON_FIELDS:
        at = len(d)
        d += bytes(0x20)
        b.strptr(at, name)
        b.strptr(at + 8, typ)
        struct.pack_into("<II", d, at + 24, size, off)
    first = len(d)
    for i, (pid, mpid, ident, gender, job, reuse, aid) in enumerate(rows):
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


class TestGameDataBin(unittest.TestCase):
    def setUp(self):
        self.data = person(ROWS)
        self.b = gb.GameDataBin(self.data)

    def test_table_and_schema(self):
        t = self.b.table("個人")
        self.assertEqual((t.depth, t.rec_size), (1, REC))
        self.assertEqual([(f.name, f.type, f.size, f.off) for f in t.fields], PERSON_FIELDS)
        self.assertEqual([self.b.key(r) for r in t.records()], [r[0] for r in ROWS])

    def test_values(self):
        t = self.b.table("個人")
        kai = list(t.records())[1]
        self.assertEqual(self.b.string(kai + 0x20), "MPID_Kai")
        self.assertEqual(self.b.value(kai, t.field("性別")), 1)
        self.assertIsNone(self.b.ptr(kai + 0x48))                  # a null field is not in the pointer list
        rec = self.b.record(t, kai)
        self.assertEqual(rec["$key"], "PID_カイ")
        self.assertEqual(rec["アセットフラグ"], "AID_カイ")
        self.assertNotIn("アセット流用", rec)

    def test_not_a_container(self):
        self.assertIsNone(gb.parse(b"\x00" * 64))
        self.assertIsNone(gb.parse(self.data[:-1]))
        self.assertIsNone(gb.parse(b"MsgStdBn"))

    def test_inspect_dump(self):
        self.assertEqual(ir.kind(self.data), "gamedata")
        out = ir.decode(self.data)
        self.assertEqual(out["$gamedata"]["個人"][2]["名前"], "MPID_Troja")


class TestSplitMix(unittest.TestCase):
    def test_reference_values(self):
        r = ru.SplitMix64(1234567)   # the reference implementation's published sequence
        self.assertEqual([r.next() for _ in range(3)], [6457827717110365317, 3203168211198807973, 9817491932198370423])

    def test_fnv(self):
        self.assertEqual(ru.fnv1a64(b""), 0xCBF29CE484222325)
        self.assertEqual(ru.fnv1a64(b"a"), 0xAF63DC4C8601EC8C)


class TestMapping(unittest.TestCase):
    def setUp(self):
        self.data = person(ROWS)
        self.p = ru.Person(self.data)

    def test_characters(self):
        # base records only: an AID of their own and nothing borrowed; the mob stand-in has no identifier
        self.assertEqual([c.ident for c in self.p.chars], ["Kai", "Tro", "Lin", "Ism", "Dag"])

    def test_find(self):
        for n in ("Kai", "kai", "MPID_Troja", "troja", "PID_リンド", "リンド"):
            self.assertIsNotNone(self.p.find(n), n)
        self.assertEqual(self.p.find("Lindo").ident, "Lin")
        self.assertIsNone(self.p.find("Anatolia"))

    POOL = ["Kai", "Tro", "Lin", "Dag"]

    def idents(self, m):
        return [(o.ident, r.ident) for o, r in m]

    def test_shuffle_seeded_and_never_self(self):
        seen = set()
        for seed in range(200):
            m, warn = ru.make_mapping(self.p, seed, self.POOL)
            self.assertEqual(warn, [])
            self.assertEqual([o.ident for o, _ in m], ["Kai", "Tro", "Lin", "Dag"])      # Person.bin's order
            reps = [r.ident for _, r in m]
            self.assertEqual(sorted(reps), sorted(self.POOL))                           # a shuffle of the pool: Ism never drawn
            self.assertTrue(all(o.ident != r.ident for o, r in m), (seed, reps))
            self.assertEqual(m, ru.make_mapping(self.p, seed, self.POOL)[0])
            seen.add(tuple(reps))
        self.assertEqual(len(seen), 9)                                                  # every derangement of four turns up

    def test_draw_is_even(self):
        # each of the 9 derangements of four about equally often (a fix-up that hands a self-draw to a neighbour skews this)
        counts = {}
        for seed in range(2700):
            reps = tuple(r.ident for _, r in ru.make_mapping(self.p, seed, self.POOL)[0])
            counts[reps] = counts.get(reps, 0) + 1
        self.assertEqual(len(counts), 9)
        self.assertTrue(all(220 <= c <= 380 for c in counts.values()), counts)

    def test_one_left_keeps_itself(self):
        self.assertEqual(self.idents(ru.make_mapping(self.p, 3, ["Kai"])[0]), [("Kai", "Kai")])

    def test_force(self):
        m, warn = ru.make_mapping(self.p, 7, self.POOL, ru.parse_force("Lindo=Troy, Kai=Dagda")[0])
        self.assertEqual(len(warn), 1)                       # "Troy" is not a name the data knows (Troja is)
        m, warn = ru.make_mapping(self.p, 7, self.POOL, ru.parse_force("Lindo=Troja, Kai=Dag, Tro=Dag")[0])
        self.assertEqual(len(warn), 1)                       # Dag is taken
        pairs = self.idents(m)
        self.assertEqual(pairs[:2], [("Lin", "Tro"), ("Kai", "Dag")])
        self.assertEqual([o for o, _ in pairs[2:]], ["Tro", "Dag"])          # the rest share what is left
        self.assertEqual(sorted(r for _, r in pairs[2:]), ["Kai", "Lin"])
        self.assertEqual(ru.parse_force(" Kai , Lin = Tro,"), ([("Lin", "Tro")], ['randomize_force: "Kai" is not original=replacement']))

    def test_force_self(self):
        m, _ = ru.make_mapping(self.p, 7, self.POOL, ru.parse_force("Kai=Kai")[0])
        self.assertEqual(self.idents(m)[0], ("Kai", "Kai"))
        self.assertEqual(len(m), 4)

    def test_force_outside_pool(self):
        m, _ = ru.make_mapping(self.p, 1, [], ru.parse_force("Dag=Kai")[0])
        self.assertEqual(self.idents(m), [("Dag", "Kai")])
        for seed in range(20):   # Tro is the one original left and Kai a spare candidate: Tro never draws itself
            m, warn = ru.make_mapping(self.p, seed, ["Kai", "Tro"], ru.parse_force("Kai=Ism")[0])
            self.assertEqual((self.idents(m), warn), ([("Kai", "Ism"), ("Tro", "Kai")], []))
        m, warn = ru.make_mapping(self.p, 1, ["Kai", "Tro"], ru.parse_force("Ism=Kai")[0])   # one candidate (Tro) for two
        self.assertEqual(self.idents(m)[0], ("Ism", "Kai"))
        self.assertEqual(len(m), 2)
        self.assertEqual(warn, ["pool: no replacement left for Tro"] if m[1][0].ident == "Kai" else ["pool: no replacement left for Kai"])

    def test_missing_pool_name(self):
        _, warn = ru.make_mapping(self.p, 1, ["Kai", "Tro", "Xyz"])
        self.assertEqual(warn, ["pool: no character Xyz in Person.bin"])

    def test_pool_list(self):
        self.assertEqual(len(ru.POOL), 113)
        self.assertEqual(len(set(ru.POOL)), 113)
        for out in ("Ism", "Bal", "Oct", "Ger", "Lan"):   # Eshmel, no model (Balor, Oktar), generic (Gervasio), stock model (Randa)
            self.assertNotIn(out, ru.POOL)
        self.assertEqual(len(ru.LIVING_LOOKS), 7)                 # the pool's Underworld-only looks
        self.assertEqual(len(ru.UNDERWORLD_FORMS), 75)            # the pool characters with no Underworld form
        self.assertEqual(len(set(ru.UNDERWORLD_FORMS)), 75)
        self.assertTrue(all(x.endswith("冥闘士") for x in ru.LIVING_LOOKS))
        for kept in ("Ara", "Ban", "Dra", "Kat"):         # portraits on Underworld entries (Arago, Vandahl, Drake); Katarina
            self.assertIn(kept, ru.POOL)
        self.assertIn("Ma\uff44", ru.POOL)


class TestApply(unittest.TestCase):
    def setUp(self):
        self.data = person(ROWS)
        self.p = ru.Person(self.data)

    def pair(self, a, b):
        return (self.p.by_ident[a], self.p.by_ident[b])

    def rec(self, data, key):
        b = gb.GameDataBin(data)
        t = b.table("個人")
        for r in t.records():
            if b.key(r) == key:
                return b.record(t, r)
        raise KeyError(key)

    def look(self, data, key):
        """The model a record shows: its own AID, else the AID of the record it borrows from."""
        r = self.rec(data, key)
        return r.get("アセットフラグ") or self.rec(data, r["アセット流用"]).get("アセットフラグ")

    def test_swap(self):
        out, changed, skipped = ru.apply(self.data, [self.pair("Kai", "Tro"), self.pair("Tro", "Lin")])
        self.assertEqual(len(out), len(self.data))
        kai = self.rec(out, "PID_カイ")
        self.assertEqual((kai["名前"], kai["アセットフラグ"], kai["性別"], kai["識別子"], kai["兵種"]),
                         ("MPID_Troja", "AID_トロイア", 2, "Kai", "JID_無職"))
        sc = self.rec(out, "PID_SC00_05_カイ")
        self.assertEqual((sc["名前"], sc["アセット流用"], sc["兵種"]), ("MPID_Troja", "PID_カイ", "JID_オリハルディア"))
        tro = self.rec(out, "PID_トロイア")       # Troy takes Lind's look; Cai still got Troy's own
        self.assertEqual((tro["名前"], tro["アセットフラグ"], tro["性別"]), ("MPID_Lindo", "AID_リンド", 1))
        self.assertEqual(self.rec(out, "PID_リンド")["名前"], "MPID_Lindo")   # not in the mapping
        self.assertEqual([k for k, _ in changed], ["PID_カイ", "PID_トロイア", "PID_SC00_05_カイ"])
        self.assertEqual(dict(changed)["PID_SC00_05_カイ"], ["name"])      # it keeps borrowing PID_カイ, which now looks like Troy
        self.assertEqual(skipped, [])

    def test_chain_keeps_each_look(self):
        # The in-game seed 5664321453894125683 had Lin -> Tro and Tro -> Mhm: Lind's story slot borrowed PID_トロイア, which by then
        # looked like Mahadu. Every slot must show its own replacement's original model, however the pairs chain.
        before = {k: self.look(self.data, k) for k in ("PID_カイ", "PID_トロイア", "PID_リンド")}
        m = [self.pair("Lin", "Tro"), self.pair("Tro", "Kai"), self.pair("Kai", "Lin")]
        out, _, _ = ru.apply(self.data, m)
        self.assertEqual(self.look(out, "PID_SC00_05_リンド"), before["PID_トロイア"])
        self.assertEqual(self.look(out, "PID_リンド"), before["PID_トロイア"])
        self.assertEqual(self.look(out, "PID_トロイア"), before["PID_カイ"])
        self.assertEqual(self.look(out, "PID_SC00_05_カイ"), before["PID_リンド"])
        self.assertEqual(self.look(out, "PID_カイ"), before["PID_リンド"])
        odd = self.rec(out, "PID_SC11_05_リンド代")       # borrowed Cai's base: now its own (Lind's), which looks like Troy
        self.assertEqual((odd["アセット流用"], self.look(out, "PID_SC11_05_リンド代"), odd["名前"]),
                         ("PID_リンド", before["PID_トロイア"], "MPID_Troja"))

    def test_dragon_left_alone(self):
        out, changed, skipped = ru.apply(self.data, [self.pair("Dag", "Kai")])
        self.assertEqual(skipped, ["PID_SC00_06_ダグザ竜"])
        dragon = self.rec(out, "PID_SC00_06_ダグザ竜")
        self.assertEqual((dragon["名前"], dragon["性別"]), ("MPID_Dagda", 0))
        human = self.rec(out, "PID_SC00_06_ダグザ")
        self.assertEqual((human["名前"], human["アセット流用"], human["アセットフラグ"]), ("MPID_Kai", "PID_ダグザ", "AID_カイ"))
        self.assertEqual(self.look(out, "PID_ダグザ"), "AID_カイ")
        self.assertEqual(dict(changed)["PID_SC00_06_ダグザ"], ["name", "model"])

    def test_only_those_bytes(self):
        out, _, _ = ru.apply(self.data, [self.pair("Lin", "Kai")])
        diff = [i for i in range(len(out)) if out[i] != self.data[i]]
        b = gb.GameDataBin(self.data)
        t = b.table("個人")
        allowed = set()
        for r in t.records():
            if b.string(r + 0x28) == "Lin":
                for off, n in ((0x20, 8), (0x30, 1), (0x48, 8), (0x58, 8)):
                    allowed.update(range(gb.HEADER + r + off, gb.HEADER + r + off + n))
        self.assertTrue(diff)
        self.assertTrue(set(diff) <= allowed)

    def test_self_and_empty(self):
        out, changed, _ = ru.apply(self.data, [self.pair("Kai", "Kai")])
        self.assertEqual((out, changed), (self.data, []))

    def test_lines(self):
        m = [self.pair("Kai", "Tro")]
        self.assertEqual(ru.mapping_lines(5, m), ["randomizer: seed 5: 1 pairs", "randomizer:   Kai(Kai) -> Tro(Troja)"])
        lines = ru.mapping_lines(5, m * 21)
        self.assertEqual([len(x.split(" -> ")) - 1 for x in lines[1:]], [10, 10, 1])
        self.assertEqual(lines[0], "randomizer: seed 5: 21 pairs")
        out, changed, skipped = ru.apply(self.data, m)
        self.assertRegex(ru.summary_line(changed, skipped, out), r"^randomizer: Person.bin: 2 records changed, 0 dragon forms left as "
                                                                 r"they are \(fnv1a64 [0-9a-f]{16}\)$")


class TestEditor(unittest.TestCase):
    def test_round_trip(self):
        data = person(ROWS)
        self.assertEqual(ge.Editor(data).build(), data)

    def test_insert_moves_what_follows(self):
        data = person(ROWS)
        b = gb.GameDataBin(data)
        t = b.table("個人")
        recs = list(t.records())
        e = ge.Editor(data)
        e.insert(recs[3], bytes(0x40))                          # 0x40 bytes before Lind's base record
        e.set_ptr(recs[3], "PID_新しい")                        # a new pointer to a new string, in the inserted bytes
        e.set_ptr(recs[3] + 8, "PID_カイ")                      # one to a string the pool already has
        e.add_label(recs[3], "新しい")
        out = gb.GameDataBin(e.build())
        t2 = out.table("個人")
        # the table still counts its records from the same first one: the inserted bytes now sit where Lind's base record was, and
        # their key field was just pointed at PID_カイ
        self.assertEqual([out.key(r) for r in t2.records()][:4], [r[0] for r in ROWS][:3] + ["PID_カイ"])
        self.assertEqual(out.string(recs[3]), "PID_新しい")
        self.assertEqual(out.string(recs[3] + 8), "PID_カイ")
        moved = recs[3] + 0x40
        self.assertEqual(out.key(moved), "PID_リンド")
        self.assertEqual(out.string(moved + 0x20), "MPID_Lindo")
        self.assertIn((recs[3], "新しい"), out.labels)
        self.assertIn((moved, "PID_リンド"), out.labels)        # labels at or after the insert move
        self.assertEqual(len(out.ptrs), len(b.ptrs) + 2)


class TestUnderworldForms(unittest.TestCase):
    ENTRIES = [
        ("e0", [["AID_ブレザ"]], None, []),                                                     # Breza's plain look: no portrait
        ("e1", [["AID_ブレザ", "SID_冥界兵"], ["PID_冥将_ブレザ"]], "ブレザ冥闘士", ["SID_冥界兵"]),   # the template
        ("e2", [["AID_ドレイク"]], "ドレイク冥闘士", ["SID_冥界兵"]),                              # Drake: Underworld only
        ("e3", [["AID_カイ"]], "カイ", []),
        ("e4", [["AID_カイ", "SID_冥界兵"]], "カイ冥闘士", ["SID_冥界兵"]),                       # Cai: has both
        ("e5", [["AID_コウカ"]], "コウカ", []),                                                 # Hong Hua: living only
        ("e6", [["AID_アラゴ"]], "アラゴ大王冥闘士", ["SID_冥界兵"]),
    ]
    FACES = [("FID_ブレザ冥闘士", "Bre0", "168", 1), ("FID_ドレイク冥闘士", "Dra0", "166", 1), ("FID_カイ", "Kai0", "017", 0),
             ("FID_カイ冥闘士", "Kai9", "017", 1), ("FID_コウカ", "Kou0", "107", 0), ("FID_アラゴ大王冥闘士", "Mme9", "170", 1)]
    LOOKS = ["ブレザ冥闘士", "ドレイク冥闘士", "アラゴ大王冥闘士"]

    def read(self, data):
        b = gb.GameDataBin(data)
        t, f = b.table("アセットテーブル"), b.table("容姿情報")

        def strs(at):
            n, arr = b.u32(at) & 0xFFFF, b.ptr(at + 8)
            return [] if arr is None else [b.string(arr + 8 * i) for i in range(n)]
        entries = []
        for r in t.records():
            word, arr = b.u32(r + 0x20), b.ptr(r + 0x28)
            entries.append(([strs(arr + 16 * i) for i in range(word & 0xFFFF)], b.string(r + 0x30), strs(r + 0x40)))
        faces = {b.key(r): (b.string(r + 0x20), b.string(r + 0x28), b.d[gb.HEADER + r + 0x30]) for r in f.records()}
        return b, entries, faces

    def test_builder(self):
        _, entries, faces = self.read(asset_table(self.ENTRIES, self.FACES))
        self.assertEqual(entries[1], (self.ENTRIES[1][1], "ブレザ冥闘士", ["SID_冥界兵"]))
        self.assertEqual(faces["FID_カイ冥闘士"], ("Kai9", "017", 1))

    def test_forms(self):
        data = asset_table(self.ENTRIES, self.FACES)
        out, changes = ru.apply_assets(data, self.LOOKS, ["コウカ", "カイ"])
        b, entries, faces = self.read(out)
        # the living looks: a new untinted portrait entry each; plain looks point at it, without the Underworld keyword
        self.assertEqual(faces["FID_ブレザ"], ("Bre0", "168", 0))
        self.assertEqual(faces["FID_ドレイク"], ("Dra0", "166", 0))
        self.assertEqual(faces["FID_アラゴ大王"], ("Mme0", "170", 0))                      # the generic voice's dry set
        self.assertEqual(entries[0], ([["AID_ブレザ"]], "ブレザ", []))
        self.assertEqual(entries[2], ([["AID_ドレイク"]], "ドレイク", []))
        self.assertEqual(entries[1], (self.ENTRIES[1][1], "ブレザ冥闘士", ["SID_冥界兵"]))  # Breza's Underworld entry stays
        self.assertEqual(faces["FID_ブレザ冥闘士"], ("Bre0", "168", 1))                     # and so does his tinted portrait
        # Hong Hua gets an Underworld form; Cai already has one
        self.assertEqual(faces["FID_コウカ冥闘士"], ("Kou0", "107", 1))
        self.assertNotIn("FID_カイ冥闘士冥闘士", faces)
        added = entries[len(self.ENTRIES):]
        self.assertEqual(added, [([["AID_ドレイク", "SID_冥界兵"]], "ドレイク冥闘士", ["SID_冥界兵"]),
                                 ([["AID_アラゴ", "SID_冥界兵"]], "アラゴ大王冥闘士", ["SID_冥界兵"]),
                                 ([["AID_コウカ", "SID_冥界兵"]], "コウカ冥闘士", ["SID_冥界兵"])])
        self.assertIn("AID_カイ: skipped", changes)
        # numbering, labels, counts
        f = b.table("容姿情報")
        recs = list(f.records())
        self.assertEqual([b.u32(r + 0x10) for r in recs], [0x10000 | i for i in range(len(recs))])
        self.assertEqual(sorted(b.u32(r + 0x14) >> 16 for r in recs), list(range(3, 3 + len(recs))))
        self.assertEqual({n for _, n in b.labels if n.startswith("FID_")}, set(faces))
        # the rest of the file reads as before
        b0 = gb.GameDataBin(data)
        self.assertEqual([b0.key(r) for r in b0.table("容姿情報").records()], [b.key(r) for r in recs][:len(self.FACES)])

    def test_nothing_to_do(self):
        data = asset_table(self.ENTRIES, self.FACES)
        out, changes = ru.apply_assets(data, [], [])
        self.assertEqual(out, data)
        self.assertEqual(changes, [])


class TestCutscenes(unittest.TestCase):
    """Steps 3 and 4 of apply_assets: the portraits Prologue Ch. 2's cutscene names, and the chapter flags (AID_x冥将)."""
    read = TestUnderworldForms.read
    ENTRIES = [
        ("e0", [["AID_ブレザ"]], None, []),
        ("e1", [["AID_ブレザ", "SID_冥界兵"], ["PID_冥将_ブレザ"]], "ブレザ冥闘士", ["SID_冥界兵"]),   # the template
        ("e2", [["AID_カイ"]], "カイ", []),
        ("e3", [["AID_カイ", "SID_冥界兵"], ["AID_カイ", "AID_カイ冥将"], ["PID_冥将_カイ"]], "カイ冥闘士", ["SID_冥界兵"]),
        ("e4", [["AID_レダ"]], "レダ", []),
        ("e5", [["AID_レダ", "SID_冥界兵"], ["AID_レダ", "AID_レダ冥将"]], "レダ冥闘士", ["SID_冥界兵"]),
        ("e6", [], "レダ冥闘士", ["SID_冥界兵"]),                                                 # a named look entry (レダ冥将)
        ("e7", [["AID_コウカ"]], "コウカ", []),                                                 # Hong Hua: living only
        ("e8", [["AID_ダグザ", "AID_ダグザ竜_冥将"]], "ダグザ竜冥闘士", []),                         # no SID_冥界兵 beside it: not a flag
    ]
    FACES = [("FID_ブレザ冥闘士", "Bre0", "168", 1), ("FID_カイ", "Kai0", "017", 0), ("FID_カイ冥闘士", "Kai9", "017", 1),
             ("FID_レダ", "Led0", "023", 0), ("FID_レダ冥闘士", "Led9", "023", 1), ("FID_コウカ", "Kou0", "107", 0)]

    def test_lord_played_by_another(self):
        data = asset_table(self.ENTRIES, self.FACES)
        swaps = {"AID_カイ": "AID_コウカ", "AID_コウカ": "AID_ダグザ", "AID_ダグザ": "AID_カイ"}
        out, changes = ru.apply_assets(data, [], ["コウカ"], swaps, ["カイ冥闘士", "レダ冥闘士"])
        b, entries, faces = self.read(out)
        # the cutscene's FID_カイ冥闘士 shows Hong Hua's new Underworld portrait; Cai's own, for his look in battle, is a copy
        self.assertEqual(faces["FID_カイ冥闘士"], ("Kou0", "107", 1))
        self.assertEqual(faces["FID_カイ冥闘士本人"], ("Kai9", "017", 1))
        self.assertEqual(faces["FID_コウカ冥闘士"], ("Kou0", "107", 1))
        self.assertEqual(entries[3], ([["AID_カイ", "SID_冥界兵"], ["AID_カイ", "SID_冥界兵"], ["PID_冥将_カイ"]], "カイ冥闘士本人",
                                      ["SID_冥界兵"]))
        # Leda's slot is not replaced: her portrait, flag and looks stay
        self.assertEqual(faces["FID_レダ冥闘士"], ("Led9", "023", 1))
        self.assertNotIn("FID_レダ冥闘士本人", faces)
        self.assertEqual(entries[5:7], [(self.ENTRIES[5][1], "レダ冥闘士", ["SID_冥界兵"]), ([], "レダ冥闘士", ["SID_冥界兵"])])
        self.assertEqual(entries[8], (self.ENTRIES[8][1], "ダグザ竜冥闘士", []))
        # whoever plays Cai is Underworld while his flag is set
        self.assertEqual(entries[len(self.ENTRIES):], [([["AID_コウカ", "SID_冥界兵"]], "コウカ冥闘士", ["SID_冥界兵"]),
                                                       ([["AID_コウカ", "AID_カイ冥将"]], "コウカ冥闘士", ["SID_冥界兵"])])
        self.assertIn("FID_カイ冥闘士 shows コウカ冥闘士", changes)
        self.assertEqual({n for _, n in b.labels if n.startswith("FID_")}, set(faces))

    def test_lords_swap(self):
        # Cai and Leda play each other: each portrait shows the other's vanilla one, read before either was written
        data = asset_table(self.ENTRIES, self.FACES)
        out, changes = ru.apply_assets(data, [], [], {"AID_カイ": "AID_レダ", "AID_レダ": "AID_カイ"}, ["カイ冥闘士", "レダ冥闘士"])
        b, entries, faces = self.read(out)
        self.assertEqual(faces["FID_カイ冥闘士"], ("Led9", "023", 1))
        self.assertEqual(faces["FID_レダ冥闘士"], ("Kai9", "017", 1))
        self.assertEqual(faces["FID_カイ冥闘士本人"], ("Kai9", "017", 1))
        self.assertEqual(faces["FID_レダ冥闘士本人"], ("Led9", "023", 1))
        self.assertEqual([x[1] for x in entries[3:7]], ["カイ冥闘士本人", "レダ", "レダ冥闘士本人", "レダ冥闘士本人"])
        self.assertEqual(entries[len(self.ENTRIES):], [([["AID_レダ", "AID_カイ冥将"]], "レダ冥闘士本人", ["SID_冥界兵"]),
                                                       ([["AID_カイ", "AID_レダ冥将"]], "カイ冥闘士本人", ["SID_冥界兵"])])

    def test_voiceless_replacement(self):
        # Katarina has no voice: the portrait the cutscene names loses its voice too, and the copy keeps Leda's
        faces = self.FACES + [("FID_カタリナ", None, "184", 5)]
        entries = self.ENTRIES + [("e9", [["AID_カタリナ"]], "カタリナ", [])]
        data = asset_table(entries, faces)
        out, changes = ru.apply_assets(data, [], ["カタリナ"], {"AID_レダ": "AID_カタリナ"}, ["カイ冥闘士", "レダ冥闘士"])
        b, _, got = self.read(out)
        self.assertEqual(got["FID_レダ冥闘士"], (None, "184", 1))
        self.assertEqual(got["FID_レダ冥闘士本人"], ("Led9", "023", 1))
        self.assertEqual(got["FID_カタリナ冥闘士"], (None, "184", 1))
        self.assertIn("FID_レダ冥闘士 shows カタリナ冥闘士", changes)
        self.assertNotIn(next(r for r in b.table("容姿情報").records() if b.key(r) == "FID_レダ冥闘士") + 0x20, b.ptrs)

    def test_no_mapping(self):
        data = asset_table(self.ENTRIES, self.FACES)
        self.assertEqual(ru.apply_assets(data, [], [], None), (data, []))

    def test_asset_swaps(self):
        p = ru.Person(person(ROWS))
        kai, tro, lin = p.find("Kai"), p.find("Tro"), p.find("Lin")
        self.assertEqual(ru.asset_swaps([(kai, tro), (tro, kai), (lin, lin)]), {"AID_カイ": "AID_トロイア", "AID_トロイア": "AID_カイ"})


def skeleton(slots, version="4.1.24", nonessential=True, bones=2, strings=("00_Eye", "x")):
    """A Spine binary skeleton up to its slots (then a byte the edit must keep): slot names as given, each on bone 0."""
    s = ru._skel_string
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


class TestEyeSlots(unittest.TestCase):
    def test_rename(self):
        data = skeleton(["Body", "Eye_W", "Eye", "Eye_Highlight", "EyeShadow", "Bear_Eye", "Eye_L"])
        out, renames = ru.rename_eye_slots(data)
        self.assertEqual(renames, [("Eye_W", "00_Eye_W"), ("Eye", "00_Eye"), ("Eye_Highlight", "00_Eye_Hi"), ("Eye_L", "00_Eye_L")])
        self.assertEqual(out, skeleton(["Body", "00_Eye_W", "00_Eye", "00_Eye_Hi", "EyeShadow", "Bear_Eye", "00_Eye_L"]))

    def test_long_name(self):
        # a name of 127 bytes or more takes two bytes of length
        long = "x" * 130
        data = skeleton([long, "Eye"], nonessential=False)
        out, renames = ru.rename_eye_slots(data)
        self.assertEqual(out, skeleton([long, "00_Eye"], nonessential=False))

    def test_whites_only(self):
        # Gladius (119): the iris is right, the whites are 00_EyeWhite
        out, renames = ru.rename_eye_slots(skeleton(["00_Eye", "00_EyeWhite", "Body"]))
        self.assertEqual(renames, [("00_EyeWhite", "00_Eye_W")])
        self.assertEqual(out, skeleton(["00_Eye", "00_Eye_W", "Body"]))

    def test_left_alone(self):
        for data in (skeleton(["00_Eye", "00_Eye_W", "Body"]),  # already has the names the effect looks for
                     skeleton(["Eye", "00_eye_w", "Eye_W"]),   # a new name is taken
                     skeleton(["Eye"], version="4.2.01"),      # another format
                     skeleton(["Eye"])[:40]):                  # cut short
            self.assertEqual(ru.rename_eye_slots(data), (data, []))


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


class TestSpeakers(unittest.TestCase):
    def speakers(self, data):
        p, atr = 0x20, None
        for _ in range(struct.unpack_from("<H", data, 0xE)[0]):
            size = struct.unpack_from("<I", data, p + 4)[0]
            if data[p:p + 4] == b"ATR1":
                atr = data[p + 16:p + 16 + size]
            p = (p + 16 + size + 15) & ~15
        n, rec = struct.unpack_from("<II", atr, 0)
        out = []
        for k in range(n):
            v = struct.unpack_from("<I", atr, 8 + k * rec + 12)[0]
            out.append(None if v == 0 else atr[v:atr.index(b"\0", v)].decode())
        return out

    def test_rewrite(self):
        data = msbt(["クラプカ", "クラプカ", None, "カイ", "ライラー"])
        out, n = ru.rewrite_speakers(data, {"クラプカ": "ライラー", "カイ": "マーナ", "ハンノ": "カイ"})
        self.assertEqual(n, 3)
        self.assertEqual(self.speakers(out), ["ライラー", "ライラー", None, "マーナ", "ライラー"])
        self.assertEqual(struct.unpack_from("<I", out, 0x12)[0], len(out))
        self.assertEqual(len(out) % 16, 0)
        self.assertTrue(out.endswith(b"TAILDATA" + b"\xab" * 8))       # TXT2 moved, kept whole
        self.assertEqual(len(out) - len(data), 16)                     # マーナ appended (10 bytes): one more 16-byte line
        p, magics = 0x20, []
        for _ in range(3):
            magics.append(out[p:p + 4])
            p = (p + 16 + struct.unpack_from("<I", out, p + 4)[0] + 15) & ~15
        self.assertEqual((magics, p), ([b"LBL1", b"ATR1", b"TXT2"], len(out)))

    def test_reuse(self):
        # ライラー is already in the area: no growth
        data = msbt(["クラプカ", "ライラー"])
        out, n = ru.rewrite_speakers(data, {"クラプカ": "ライラー"})
        self.assertEqual((n, len(out)), (1, len(data)))
        self.assertEqual(self.speakers(out), ["ライラー", "ライラー"])

    def test_left_alone(self):
        data = msbt(["イシュマール", None])
        self.assertEqual(ru.rewrite_speakers(data, {"クラプカ": "ライラー"}), (data, 0))
        self.assertEqual(ru.rewrite_speakers(data[:40], {"イシュマール": "x"}), (data[:40], 0))
        utf16 = bytearray(data)
        utf16[0xC] = 1
        self.assertEqual(ru.rewrite_speakers(bytes(utf16), {"イシュマール": "x"}), (bytes(utf16), 0))

    def test_only_quotes(self):
        # Die.msbt: the voice quotes change; the story's own deaths (a role, as in cutscenes) and the header labels do not
        labels = ["MID_DIE_Kra0", "MID_DIE_Kra0_01", "MID_RETREAT_Kra0_01", "MID_DIE_SCXX_00_Kai_001", "MID_EV_DIE_SC00_05_Kai_001",
                  "MID_LevelUp_Max_Kai0_00", "MID_Skill_LevelUp_Ism0M_00"]
        data = msbt(["クラプカ"] * 3 + ["カイ"] * 4, labels=labels)
        out, n = ru.rewrite_speakers(data, {"クラプカ": "ライラー", "カイ": "マーナ"})
        self.assertEqual(n, 4)
        self.assertEqual(self.speakers(out), ["クラプカ", "ライラー", "ライラー", "カイ", "カイ", "マーナ", "マーナ"])

    def test_quote_labels(self):
        for label in ("MID_LevelUp_Kra0_00", "MID_LevelUp_Min_Ism0F_02", "MID_LevelUp_Max0_00", "MID_LevelUp_Max_Max0_00",
                      "MID_Skill_LevelUp_Max_Kai1_00", "MID_DIE_Tah0_01", "MID_RETREAT_Tah0_01"):
            self.assertTrue(ru.is_quote_label(label), label)
        for label in ("MID_DIE_Tah0", "MID_DIE_SCXX_00_Kai_001", "MID_EV_DIE_SC00_05_Kai_001", "MID_EV_RETREAT_SC30_00_Nat_001",
                      "MID_LevelUp_Max", "MID_DIE_Tah0_", "MID_DIE_Tah0_01x", "MID_DIE_SCXX_Termination", "MID_LevelUp_Kra00_00"):
            self.assertFalse(ru.is_quote_label(label), label)

    def test_renames(self):
        p = ru.Person(person(ROWS))
        kai, tro, lin = p.find("Kai"), p.find("Tro"), p.find("Lin")
        # Troy's slot wears Cai: Cai's lines name トロイア; Lind keeps his own
        self.assertEqual(ru.speaker_renames([(tro, kai), (kai, lin), (lin, lin)]), {"カイ": "トロイア", "リンド": "カイ"})


KON = ("PID_コン・ムー", "MPID_KonMoe", "Kon", 1, None, None, "AID_コン・ムー")


class TestKasumi(unittest.TestCase):
    """The second Eshmel ([fefw] randomize_eshmel): its look, its place in the mapping, Person.bin and AssetTable.bin."""
    EGG = ru.KasumiLook(*ru.KASUMI_EGG, hood=True)
    LOOK = ru.KasumiLook("男", "C", "E", 7, 12)

    def test_draw(self):
        looks = [ru.draw_kasumi(seed) for seed in range(5000)]
        self.assertEqual([x.describe() for x in looks[:50]], [ru.draw_kasumi(s).describe() for s in range(50)])   # seeded
        eggs = [x for x in looks if x.hood]
        self.assertTrue(60 <= len(eggs) <= 140, len(eggs))                       # about 1 in 50
        self.assertTrue(all(x.describe() == "女 頭部B 身体B 肌色2 髪色3 フード" for x in eggs))
        rest = [x for x in looks if not x.hood]
        self.assertEqual({x.sex for x in rest}, {"男", "女"})
        self.assertEqual({x.head for x in rest}, set("ABCD"))
        self.assertEqual({x.body for x in rest}, set("ABCDE"))
        self.assertEqual({x.skin for x in rest}, set(range(1, 13)))
        self.assertEqual({x.hair for x in rest}, set(range(1, 17)))
        self.assertTrue(all(ru.draw_kasumi(s, hood=True).describe() == self.EGG.describe() for s in range(20)))
        self.assertEqual((self.LOOK.gender(), self.EGG.gender()), (1, 2))

    def test_name(self):
        # a random draw is named Eshmel (each language's vanilla text, copied at run time); only the hooded easter egg is Kasumi
        self.assertEqual((self.LOOK.mpid(), self.EGG.mpid()), ("MPID_Eshmel", "MPID_Kasumi"))
        self.assertEqual(ru.kasumi_character(self.LOOK).label(), "Ksm(Eshmel)")
        self.assertEqual(ru.kasumi_character(self.EGG).label(), "Ksm(Kasumi)")
        self.assertEqual(ru.kasumi_line(self.LOOK), "randomizer: second Eshmel Ksm(Eshmel): 男 頭部C 身体E 肌色7 髪色12")
        self.assertEqual(ru.kasumi_line(self.EGG), "randomizer: second Eshmel Ksm(Kasumi): 女 頭部B 身体B 肌色2 髪色3 フード")
        for name in ("Ksm", "kasumi", "MPID_Kasumi"):                                         # whatever the draw is named
            self.assertTrue(ru.is_kasumi_name(name))
        for name in ("Eshmel", "MPID_Eshmel", "Ism"):                                         # not the player's Eshmel's names
            self.assertFalse(ru.is_kasumi_name(name))

    def test_alternatives(self):
        alts = [["AID_イシュマール", "男"], ["AID_イシュマール", "女"], ["AID_イシュマール", "男", "頭部C"], ["AID_イシュマール", "男", "頭部A"],
                ["JID_闘士", "男", "AID_イシュマール", "頭部C", "3部"], ["AID_イシュマール", "髪色12", "Spine"], ["AID_イシュマール", "髪色1"],
                ["AID_イシュマール", "AID_イシュマールフード", "男", "頭部C", "!Spine", "!AID_フード無し"], ["AID_イシュマール", "男", "AID_イシュマール浮遊"],
                ["AID_イシュマール", "1部", "!イシュマール支援"], ["AID_イシュマール", "男", "身体E", "デモ"], ["AID_イシュマール", "男", "身体E", "拠点"],
                ["AID_オルヘル", "3部"], ["AID_イシュマール", "肌色7", "肌色7"]]
        self.assertEqual(ru.kasumi_alternatives(alts, self.LOOK),
                         [["AID_カスミ"], ["JID_闘士", "AID_カスミ", "3部"], ["AID_カスミ", "Spine"], ["AID_カスミ", "デモ"],
                          ["AID_カスミ", "拠点"]])
        hood = ru.kasumi_alternatives([["AID_イシュマール", "AID_イシュマールフード", "女", "頭部B", "!Spine", "!AID_フード無し"]], self.EGG)
        self.assertEqual(hood, [["AID_カスミ", "!Spine", "!AID_フード無し"]])
        self.assertEqual(ru.kasumi_alternatives([["AID_カイ"], ["AID_イシュマール", "頭部E"]], self.LOOK),
                         [["AID_カスミ", "頭部E"]])        # no hairstyle E: not a part, so kept as any other condition
        self.assertTrue(ru.is_avatar_term("髪色16") and ru.is_avatar_term("身体E") and not ru.is_avatar_term("頭部E"))

    def test_mapping(self):
        p = ru.Person(person(ROWS + [KON]))
        pool = ["Kai", "Tro", "Lin", "Dag"]
        k = ru.kasumi_character(self.LOOK)
        seen = set()
        for seed in range(100):
            m, warn = ru.make_mapping(p, seed, pool, kasumi=k)
            self.assertEqual(warn, [])
            self.assertEqual([o.ident for o, _ in m], ["Kai", "Tro", "Lin", "Dag", "Kon"])   # Kumos: a slot only
            self.assertEqual(sorted(r.ident for _, r in m), sorted(pool + ["Ksm"]))         # Kasumi: a look only
            seen.add(next(o.ident for o, r in m if r is k))
        self.assertEqual(seen, {"Kai", "Tro", "Lin", "Dag", "Kon"})
        self.assertEqual([(o.ident, r.ident) for o, r in ru.make_mapping(p, 1, pool)[0]].count(("Kon", "Kai")), 0)   # off: no Kumos
        m, warn = ru.make_mapping(p, 1, pool, ru.parse_force("Lin=Kasumi, Ksm=Kai")[0], k)
        self.assertEqual((m[0][0].ident, m[0][1]), ("Lin", k))
        self.assertEqual(warn, ["randomize_force: Ksm=Kai: no character named Ksm"])           # it has no slot
        self.assertEqual(ru.make_mapping(p, 1, pool, ru.parse_force("Lin=Ksm")[0])[1],
                         ["randomize_force: Lin=Ksm: no character named Ksm"])                 # off: no such character
        self.assertEqual(ru.mapping_lines(1, [(m[0][0], k)])[1], "randomizer:   Lin(Lindo) -> Ksm(Eshmel)")
        egg = ru.kasumi_character(self.EGG)
        self.assertEqual(ru.mapping_lines(1, [(m[0][0], egg)])[1], "randomizer:   Lin(Lindo) -> Ksm(Kasumi)")

    def test_person(self):
        data = person(ROWS)
        for look, mpid, gender in ((self.EGG, "MPID_Kasumi", 2), (self.LOOK, "MPID_Eshmel", 1)):
            p = ru.Person(data)
            k = ru.kasumi_character(look)
            out, changed, _ = ru.apply(data, [(p.find("Lin"), k), (p.find("Kai"), p.find("Tro"))])
            t = TestApply()
            rows = lambda _, d, key: TestApply.rec(t, d, key)  # noqa: E731
            self.assertEqual({x: rows(t, out, "PID_リンド").get(x) for x in ("名前", "アセットフラグ", "性別")},
                             {"名前": mpid, "アセットフラグ": "AID_カスミ", "性別": gender})
            story = rows(t, out, "PID_SC00_05_リンド")
            self.assertEqual((story["名前"], story["アセット流用"], story["性別"]), (mpid, "PID_リンド", gender))
            self.assertEqual(rows(t, out, "PID_カイ")["アセットフラグ"], "AID_トロイア")
            self.assertEqual(rows(t, out, "PID_トロイア")["アセットフラグ"], "AID_トロイア")       # untouched
            self.assertEqual(len(out), len(data) + len((mpid + "\0AID_カスミ\0").encode("utf-8")))   # only the two strings
            self.assertEqual(ru.Person(out).find("Lin").aid, "AID_カスミ")

    ENTRIES = [
        ("e0", [["AID_ブレザ", "SID_冥界兵"]], "ブレザ冥闘士", ["SID_冥界兵"]),                        # the template
        ("e1", [["JID_闘士", "女", "AID_イシュマール", "頭部B"], ["JID_闘士", "女", "AID_オルヘル"]], None, []),
        ("e2", [["AID_イシュマール", "女"]], None, []),
        ("e3", [["AID_イシュマール", "女", "頭部B"]], "イシュマール女B", []),
        ("e4", [["AID_イシュマール", "AID_イシュマールフード", "女", "頭部B", "!Spine", "!AID_フード無し"]], "イシュマール女Bフード", []),
        ("e5", [["AID_イシュマール", "男", "頭部C"]], "イシュマール男C", []),
        ("e6", [["AID_リンド"]], "リンド", []),
        ("e7", [["AID_リンド", "SID_冥界兵"], ["AID_リンド", "AID_リンド冥将"]], "リンド冥闘士", ["SID_冥界兵"]),
        ("e8", [["AID_コン・ムー"]], "コン・ムー", []),                                          # Kumos: living only
    ]
    FACES = [("FID_ブレザ冥闘士", "Bre0", "168", 1), ("FID_リンド", "Lin0", "030", 0), ("FID_リンド冥闘士", "Lin9", "030", 1),
             ("FID_コン・ムー", "Kon0", "155", 0)] + [
        ("FID_イシュマール%s%s" % (s, h), "Ism0" + ("M" if s == "男" else "F"), "%s_%sHoodOff" % ("015" if s == "男" else "016", h), 0)
        for s in "男女" for h in "ABCD"] + [("FID_イシュマール女Bフード", "Ism4F", "016_BHoodOn", 0)]
    read = TestUnderworldForms.read

    def test_assets(self):
        data = asset_table(self.ENTRIES, self.FACES)
        for look, face in ((self.EGG, ("Ism0F", "BHoodOn")), (ru.KasumiLook("男", "C", "A", 1, 1), ("Ism0M", "CHoodOff"))):
            out, changes = ru.apply_assets(data, [], [], {"AID_リンド": "AID_カスミ"}, [], kasumi=look)
            b, entries, faces = self.read(out)
            # its own portraits: copies of the Eshmel one its draw names, in its own rig, with its sex's voice
            self.assertEqual(faces["FID_カスミ"], (face[0], "900_" + face[1], 0))
            self.assertEqual(faces["FID_カスミ冥闘士"], (face[0], "901_" + face[1], 1))           # its own rig, without clipping
            self.assertEqual(faces["FID_イシュマール女Bフード"], ("Ism4F", "016_BHoodOn", 0))          # Eshmel's stay as they are
            self.assertFalse([k for k in faces if k.startswith("FID_イシュマール") and k.endswith("冥闘士")])
            self.assertEqual({n for _, n in b.labels if n.startswith("FID_")}, set(faces))
            # Eshmel's alternatives stay, the second Eshmel's follow them
            self.assertEqual(entries[1][0], self.ENTRIES[1][1] + ([["JID_闘士", "AID_カスミ"]] if look.hood else []))
            self.assertEqual(entries[2][0], self.ENTRIES[2][1] + ([["AID_カスミ"]] if look.hood else []))
            self.assertEqual(entries[4][0], self.ENTRIES[4][1] + ([["AID_カスミ", "!Spine", "!AID_フード無し"]] if look.hood else []))
            self.assertEqual(entries[5][0], self.ENTRIES[5][1] + ([] if look.hood else [["AID_カスミ"]]))
            self.assertEqual([x[1:] for x in entries[:len(self.ENTRIES)]], [x[2:] for x in self.ENTRIES])   # looks, keywords as were
            self.assertEqual(faces["FID_コン・ムー冥闘士"], ("Kon0", "155", 1))                   # Kumos: an Underworld form
            self.assertEqual(entries[len(self.ENTRIES):], [
                ([["AID_コン・ムー", "SID_冥界兵"]], "コン・ムー冥闘士", ["SID_冥界兵"]),
                ([["AID_カスミ"]], "カスミ", []),                                                # after Eshmel's: her own portrait
                ([["AID_カスミ", "SID_冥界兵"]], "カスミ冥闘士", ["SID_冥界兵"]),
                ([["AID_カスミ", "AID_リンド冥将"]], "カスミ冥闘士", ["SID_冥界兵"])])            # step 4, as for anyone
            self.assertEqual(entries[7][0], [["AID_リンド", "SID_冥界兵"], ["AID_リンド", "SID_冥界兵"]])
            self.assertEqual(ge.Editor(out).build(), out)                                       # a well-formed container
        # Kasumi plays a lord: the portrait the cutscene names shows hers, face and all
        lord = asset_table(self.ENTRIES + [("e9", [["AID_カイ"]], "カイ", []), ("e10", [["AID_カイ", "SID_冥界兵"]], "カイ冥闘士", ["SID_冥界兵"])],
                           self.FACES + [("FID_カイ", "Kai0", "017", 0), ("FID_カイ冥闘士", "Kai9", "017", 1)])
        _, _, faces = self.read(ru.apply_assets(lord, [], [], {"AID_カイ": "AID_カスミ"}, ["カイ冥闘士"], kasumi=self.EGG)[0])
        self.assertEqual(faces["FID_カイ冥闘士"], ("Ism0F", "901_BHoodOn", 1))
        self.assertEqual(faces["FID_カイ冥闘士本人"], ("Kai9", "017", 1))
        self.assertEqual(ru.apply_assets(data, [], [], None, []), (data, []))                  # off: nothing

    def test_colours(self):
        """kasumi_colours: from the "& Spine" colour entries of the look's sex, skin and hair; later entries win."""
        b = Builder()
        conds = []
        rows = [("c0", [["AID_イシュマール", "女", "肌色2", "Spine"]], "11223344", "55667788", "00000000"),
                ("c1", [["AID_イシュマール", "女", "肌色2"]], "aaaaaaaa", "aaaaaaaa", "00000000"),          # not the portrait's
                ("c2", [["AID_イシュマール", "男", "肌色2", "Spine"]], "bbbbbbbb", "bbbbbbbb", "00000000"),  # the other sex
                ("c3", [["AID_イシュマール", "髪色3", "Spine"]], "00000000", "00000000", "9bc0d1ff"),
                ("c4", [["AID_イシュマール", "髪色3", "Spine"]], "00000000", "00000000", "4a505cff")]       # later wins

        def write(at, row):
            conds.append((at + 0x20, row[1]))
            for k, off in enumerate((0x30, 0x34, 0x38)):
                b.data[at + off:at + off + 4] = bytes.fromhex(row[2 + k])
        table(b, "アセットテーブル", [("条件", "string[,]", 16, 0x20), ("肌カラー", "color", 4, 0x30), ("口紅色", "color", 4, 0x34),
                                     ("髪カラー", "color", 4, 0x38)], 0x40, rows, write)
        for at, alts in conds:
            struct.pack_into("<I", b.data, at, len(alts) | 16 << 16)
            arr = len(b.data)
            b.data += bytes(16 * len(alts))
            struct.pack_into("<Q", b.data, at + 8, arr)
            b.rel.append(at + 8)
            for i, alt in enumerate(alts):
                string_list(b, arr + 16 * i, alt)
        b.labels.sort()
        got = ru.kasumi_colours(b.build(), ru.KasumiLook("女", "B", "B", 2, 3))
        self.assertEqual(got, [bytes.fromhex("11223344"), bytes.fromhex("55667788"), bytes.fromhex("4a505cff")])
        self.assertEqual(ru.kasumi_colours(b.build(), ru.KasumiLook("女", "B", "B", 5, 9)), [None, None, None])

    def test_rig_files(self):
        key = ru.ATLAS_KEY
        atlas = bytes(x ^ y for x, y in zip(b"016.png\nsize: 4096", key * 3))
        out, _ = ru.kasumi_rig_file("atlas.zst", atlas, "016")
        self.assertEqual(bytes(x ^ y for x, y in zip(out, key * 3)), b"900.png\nsize: 4096")
        self.assertEqual(ru.kasumi_rig_file("atlas.zst", atlas, "015")[0], None)                  # another rig's
        bntx = b"BNTX....\x03\x00016\x00\x00_DIC"
        self.assertEqual(ru.kasumi_rig_file("bntx.zst", bntx, "016")[0], b"BNTX....\x03\x00900\x00\x00_DIC")
        self.assertEqual(ru.kasumi_rig_file("bntx.zst", bntx * 2, "016")[0], None)               # not there once
        spdb = b"\x0d\x00\x00\x00016/016.atlas\x0c\x00\x00\x00016/016.skel"
        self.assertEqual(ru.kasumi_rig_file("spdb", spdb, "016")[0], b"\x0d\x00\x00\x00900/900.atlas\x0c\x00\x00\x00900/900.skel")
        skel = skeleton(["Body02_Skin", "A_TopHair_Hair", "A_TopHair_Highlight", "Mouth_n00_Lip", "00_Eye"])
        colours = [bytes.fromhex("dcba9eff"), bytes.fromhex("da9681ff"), bytes.fromhex("9bc0d1ff")]
        out, note = ru.kasumi_rig_file("skel.zst", skel, "016", colours)
        slots = dict(ru._skel_slot_colours(out))
        self.assertEqual({n: out[at:at + 8].hex() for n, at in slots.items()},
                         {"Body02_Skin": "dcba9effffffffff", "A_TopHair_Hair": "9bc0d1ffffffffff", "A_TopHair_Highlight": "ffffffffffffffff",
                          "Mouth_n00_Lip": "da9681ffffffffff", "00_Eye": "ffffffffffffffff"})
        self.assertEqual(len(out), len(skel))
        self.assertEqual(note, "slots coloured: skin 1 (dcba9eff), lip 1 (da9681ff), hair 1 (9bc0d1ff)")
        self.assertEqual(ru.kasumi_rig_file("skel.zst", skeleton(["x_Hair"], version="4.2.01"), "016", colours)[0], None)
        # the Underworld rig without skins: nothing to collapse, the file as it was (colours apart)
        clipped = skeleton(["Hood_Clipping", "A_TopHair_Hair", "Hood_Clipping_End"])
        out, note = ru.kasumi_rig_file("skel.zst", clipped, "016", colours, "901", collapse_ends=True)
        self.assertEqual(note, "slots coloured: skin 0 (dcba9eff), lip 0 (da9681ff), hair 1 (9bc0d1ff); clip end markers collapsed: 0 "
                               "(0 clipping attachments kept)")
        self.assertEqual(out, ru.kasumi_rig_file("skel.zst", clipped, "016", colours)[0])
        # in a skin: the clipping attachment, alone in its slot group, goes; the group stays with no attachment
        head = skeleton(["Hood_Clipping", "A_TopHair_Hair", "Hood_Clipping_End"],
                        strings=("00_Eye", "x", "Hood_Clipping", "Clipping_End"))[:-1]
        # a skin: slot 0 holds the clipping attachment (key ref 3, no name, type 6, end slot 2, 3 unweighted vertices, a colour), slot 1
        # a region, slot 2 the end marker (key ref 4, no name, type 2 mesh: no path, colour, 4 vertices, uvs, 2 triangles, unweighted
        # vertices, hull 4, no sequence, edges, width, height); then whatever follows the skins
        clip = bytes([3, 0, 6, 2, 3, 0]) + struct.pack(">6f", 0, 0, 1, 0, 0, 1) + b"\xff" * 4
        other = bytes([1, 1, 2, 0, 0])
        end = (bytes([4, 0, 2, 0]) + b"\xff" * 4 + bytes([4]) + struct.pack(">8f", 1, 1, 0, 1, 0, 0, 1, 0) + bytes([6])
               + struct.pack(">6H", 0, 1, 2, 2, 3, 0) + bytes([0]) + struct.pack(">8f", 8, -8, -8, -8, -8, 8, 8, 8) + bytes([4, 0])
               + bytes([8]) + struct.pack(">8H", 0, 1, 1, 2, 2, 3, 3, 0) + struct.pack(">2f", 16, 16))
        skel = head + bytes([3]) + bytes([0, 1]) + clip + other + bytes([2, 1]) + end + b"TAIL"
        start = len(head) + 3
        end_at = start + len(clip) + len(other) + 2
        self.assertEqual(ru._clipping_entries(skel, ru._skel_slot_colours(skel)),
                         [(start - 1, start, start + len(clip)), (end_at - 1, end_at, end_at + len(end))])
        out, note = ru.kasumi_rig_file("skel.zst", skel, "016", colours, "901", collapse_ends=True)
        self.assertTrue(note.endswith("clip end markers collapsed: 1 (1 clipping attachments kept)"), note)
        collapsed = end.replace(struct.pack(">8f", 8, -8, -8, -8, -8, 8, 8, 8), bytes(32))
        self.assertTrue(out.endswith(bytes([3]) + bytes([0, 1]) + clip + other + bytes([2, 1]) + collapsed + b"TAIL"))
        self.assertEqual(len(out), len(skel))
        weighted = bytearray(skel)                               # weighted vertices: left as they are
        weighted[end_at + 54] = 1                                # (key, name, type, path, colour, 4 vertices, uvs, 6 triangles)
        self.assertIn("collapsed: 0 (1", ru.kasumi_rig_file("skel.zst", bytes(weighted), "016", colours, "901", collapse_ends=True)[1])
        self.assertEqual(ru._clipping_entries(skel[:start + 10], ru._skel_slot_colours(skel)), [])   # cut short: not taken
        bad = bytearray(skel)
        bad[start + 3] = 1                                       # the end slot is not Hood_Clipping_End
        self.assertEqual(ru._clipping_entries(bytes(bad), ru._skel_slot_colours(skel)), [(end_at - 1, end_at, end_at + len(end))])
        bad[end_at + 2] = 6                                      # an end marker that is not a mesh
        self.assertEqual(ru._clipping_entries(bytes(bad), ru._skel_slot_colours(skel)), [])
        self.assertEqual(ru.kasumi_rig_file("spdb", spdb, "016", dst="901")[0], b"\x0d\x00\x00\x00901/901.atlas\x0c\x00\x00\x00901/901.skel")

    def test_look_helpers(self):
        self.assertEqual((self.EGG.portrait(), self.EGG.voice(), self.EGG.rig()), ("イシュマール女Bフード", "Ism0F", "016"))
        self.assertEqual((self.LOOK.portrait(), self.LOOK.voice(), self.LOOK.rig()), ("イシュマール男C", "Ism0M", "015"))
        self.assertEqual((self.EGG.face_skin(), self.LOOK.face_skin()), ("BHoodOn", "CHoodOff"))


def scramble(text):
    return bytes(b ^ ru.ATLAS_KEY[i % len(ru.ATLAS_KEY)] for i, b in enumerate(text.encode()))


def mesh(key, uvs, tris, kind=2, path=0):
    """A skin entry: a mesh (key ref, no name, type 2, path ref, colour, uvs, triangles, unweighted vertices, hull, no sequence, no
    edges, width, height; nonessential)."""
    n = len(uvs) // 2
    return (bytes([key, 0, kind, path]) + b"\xff" * 4 + bytes([n]) + struct.pack(">%df" % len(uvs), *uvs) + bytes([len(tris)])
            + struct.pack(">%dH" % len(tris), *tris) + bytes([0]) + bytes(8 * n) + bytes([n, 0, 0]) + bytes(8))


class TestBake(unittest.TestCase):
    SQUARE = (0, 0, 1, 0, 1, 1, 0, 1)

    def test_atlas(self):
        text = ("p.png\nsize:16,8\nfilter:Linear,Linear\npma:true\nA_Hair\nbounds:0,0,8,4\noffsets:1,2,10,6\nrotate:90\nB_Skin\n"
                "bounds:8,0,4,4\nrotate:true\nC\nbounds:12,4,4,4\n")
        w, h, regions = ru.atlas_regions(scramble(text))
        self.assertEqual((w, h), (16, 8))
        self.assertEqual(regions, {"A_Hair": (0, 0, 8, 4, 1, 2, 10, 6, 90), "B_Skin": (8, 0, 4, 4, 0, 0, 4, 4, 90),
                                   "C": (12, 4, 4, 4, 0, 0, 4, 4, 0)})
        self.assertNotIn("C", ru.atlas_regions(scramble(text + "C\nbounds:0,0,1,1\n"))[2])      # named twice
        self.assertIsNone(ru.atlas_regions(scramble(text + "\nq.png\nsize:4,4\n")))           # a second page
        self.assertIsNone(ru.atlas_regions(scramble("p.png\nA\nbounds:0,0,1,1\n")))          # no size
        self.assertIsNone(ru.atlas_regions(bytes([0xff]) + scramble(text)[1:]))                 # not text
        self.assertIsNone(ru.atlas_regions(scramble(text + "D\nbounds:0,0,1\n")))           # three bounds

    def test_meshes(self):
        # strings: 1 x, 2 Body_Skin, 3 Hair, 4 BHoodOff; slots Body_Skin, A_Hair, Cloth; default skin: Body_Skin mesh (key 2), Cloth mesh
        # (key 1); skin BHoodOff: A_Hair mesh (key 3), and a linked mesh in Body_Skin (key 1, path 3) of the default skin's mesh 2
        head = skeleton(["Body_Skin", "A_Hair", "Cloth"], strings=("x", "Body_Skin", "Hair", "BHoodOff"))[:-1] + bytes([0, 0, 0])
        tri = (0, 1, 2)
        default = bytes([2, 0, 1]) + mesh(2, self.SQUARE, tri) + bytes([2, 1]) + mesh(1, self.SQUARE, tri)
        linked = bytes([1, 0, 3, 3]) + b"\xff" * 4 + bytes([0, 2, 0, 0]) + bytes(8)
        named = bytes([4, 0, 0, 0, 0, 2, 1, 1]) + mesh(3, (0, 0, 1, 0, 0, 1), (0, 1, 2)) + bytes([0, 1]) + linked
        skel = head + default + bytes([1]) + named + b"TAIL"
        got = ru._skel_meshes(skel)
        self.assertEqual([(k, r, tuple(t)) for k, r, _, t in got], [(0, "Body_Skin", tri), (3, "x", tri), (2, "Hair", tri),
                                                                    (0, "Hair", tri)])
        self.assertEqual(got[3][2], got[0][2])                                  # the parent's uvs
        self.assertEqual([r for _, r, _, _ in ru._skel_meshes(skel, ("default",))], ["Body_Skin", "x"])
        self.assertIsNone(ru._skel_meshes(skel[:-10]))
        self.assertIsNone(ru._skel_meshes(skeleton(["a"], version="4.2.0")))

    def test_cover(self):
        maps, touched = [bytearray(16 * 8) for _ in range(4)], set()
        ru._cover(maps, touched, 16, 8, 2, (4, 0, 8, 8, 0, 0, 8, 8, 0), self.SQUARE, (0, 1, 2, 0, 2, 3))
        rows = [bytes(maps[2][r * 16:(r + 1) * 16]) for r in range(8)]
        self.assertEqual(rows, [bytes(4) + b"\1" * 8 + bytes(4)] * 8)        # the whole region, nothing outside it
        self.assertEqual(touched, {1, 2, 5, 6})
        # a half square (one triangle) of a region stripped and rotated 90: original 8 x 8, packed 4 wide 8 tall at (0, 0)
        maps, touched = [bytearray(16 * 8) for _ in range(4)], set()
        ru._cover(maps, touched, 16, 8, 3, (0, 0, 8, 4, 0, 4, 8, 8, 90), self.SQUARE, (0, 1, 2))
        self.assertEqual(touched, set())                                        # not a tint kind
        # uv (0, 0), (1, 0), (1, 1) land on (0, 8), (0, 0), (8, 0): the centres with x + y <= 8, inside the packed 4 x 8
        self.assertEqual([[maps[3][r * 16 + c] for c in range(16)] for r in range(8)],
                         [[int(c < 4 and c + r <= 7) for c in range(16)] for r in range(8)])
        # degenerate and out-of-range triangles: nothing
        maps = [bytearray(16 * 8) for _ in range(4)]
        ru._cover(maps, set(), 16, 8, 0, (0, 0, 8, 8, 0, 0, 8, 8, 0), self.SQUARE, (0, 0, 1, 0, 1, 9))
        self.assertEqual(sum(maps[0]), 0)
        # a vertex far off the page: the mesh is left out
        ru._cover(maps, set(), 16, 8, 0, (0, 0, 8, 8, 0, 0, 8, 8, 0), (0, 0, 1, 0, 1, 1, 1e6, 0), (0, 1, 2))
        ru._cover(maps, set(), 16, 8, 0, (0, 0, 8, 8, 0, 0, 8, 8, 0), (0, 0, 1, 0, 1, 1, float("nan"), 0), (0, 1, 2))
        self.assertEqual(sum(maps[0]), 0)

    def test_blocks(self):
        regions = {"S": (0, 0, 8, 4, 0, 0, 8, 4, 0), "H": (0, 4, 4, 4, 0, 0, 4, 4, 0), "O": (4, 4, 4, 4, 0, 0, 4, 4, 0),
                   "L": (8, 0, 2, 4, 0, 0, 2, 4, 0)}
        sq = (0, 1, 2, 0, 2, 3)
        meshes = [(0, "S", self.SQUARE, sq), (2, "H", self.SQUARE, sq), (3, "O", self.SQUARE, sq), (1, "L", self.SQUARE, sq),
                  (0, "missing", self.SQUARE, sq)]
        # block 2 (x 8-11, rows 0-3): lip covers 8 pixels, nothing else; block 5 (x 4-7, rows 4-7): only the other part
        self.assertEqual(ru.bake_blocks(16, 8, regions, meshes), {0: 0, 1: 0, 2: 1, 4: 2})
        # a tie between a kind and the other attachments goes to the kind (S also drawn by another slot)
        self.assertEqual(ru.bake_blocks(16, 8, regions, meshes + [(3, "S", self.SQUARE, sq)]), {0: 0, 1: 0, 2: 1, 4: 2})
        # hair on one column of block 5, the other part on all of it: left; skin and hair, 8 pixels each: skin (TINT_SLOTS order)
        regions.update({"h": (4, 4, 1, 4, 0, 0, 1, 4, 0), "s": (12, 0, 4, 2, 0, 0, 4, 2, 0), "t": (12, 2, 4, 2, 0, 0, 4, 2, 0)})
        meshes += [(2, "h", self.SQUARE, sq), (2, "s", self.SQUARE, sq), (0, "t", self.SQUARE, sq)]
        self.assertEqual(ru.bake_blocks(16, 8, regions, meshes), {0: 0, 1: 0, 2: 1, 3: 0, 4: 2})

    def test_block_linear(self):
        # in a GOB: row bit 0 (16), row bit 1 (32), the next 16 bytes (64), row bit 2 (128), the other 32-byte half (256)
        self.assertEqual([ru.block_linear(x, y, 512, 16) for x, y in ((0, 0), (0, 1), (0, 2), (1, 0), (0, 4), (2, 0), (4, 0), (0, 8),
                                                                      (0, 128))],
                         [0, 16, 32, 64, 128, 256, 16 * 512, 512, 128 * 16 * 512])

    @staticmethod
    def block(fields):
        """A BC7 block from (value, bits) fields, first in the lowest bits."""
        v, pos = 0, 0
        for value, bits in fields:
            v |= value << pos
            pos += bits
        return v.to_bytes(16, "little")

    def test_bc7(self):
        # mode 6: R, G, B, A endpoints of 7 bits, p-bits 1 and 0, 63 index bits
        blk = self.block([(1 << 6, 7), (100, 7), (20, 7), (64, 7), (0, 7), (127, 7), (127, 7), (127, 7), (90, 7), (1, 1), (0, 1),
                          (0x5A5A5A5A5A5A5A5A >> 1, 63)])
        self.assertEqual(ru.bc7_tint(blk, (255, 255, 255)), blk)
        # fields R0 R1 G0 G1 B0 B1 A0 A1, endpoint 0 with p-bit 1, endpoint 1 with 0: values 201, 40, 129, 0, 255, 254 (alpha 255, 180)
        # times 128 / 255: 101 (50 p1), 20 (10 p0), 65 (32 p1), 0, 128 and 127 (63: 127 and 126 the nearest, the lower q on a tie)
        tail = [(127, 7), (90, 7), (1, 1), (0, 1), (0x5A5A5A5A5A5A5A5A >> 1, 63)]
        self.assertEqual(ru.bc7_tint(blk, (128, 128, 128)),
                         self.block([(1 << 6, 7), (50, 7), (10, 7), (32, 7), (0, 7), (63, 7), (63, 7)] + tail))
        self.assertEqual(ru.bc7_tint(blk, (128, 128, 0)), self.block([(1 << 6, 7), (50, 7), (10, 7), (32, 7), (0, 7), (0, 7), (0, 7)] + tail))
        # mode 5, rotation 1 (alpha and red swapped): red lives in the 8-bit alpha field, the 7-bit "red" is alpha
        blk = self.block([(1 << 5, 6), (1, 2), (100, 7), (100, 7), (60, 7), (60, 7), (30, 7), (30, 7), (200, 8), (40, 8), (0, 62)])
        want = self.block([(1 << 5, 6), (1, 2), (100, 7), (100, 7), (30, 7), (30, 7), (15, 7), (15, 7), (100, 8), (20, 8), (0, 62)])
        self.assertEqual(ru.bc7_tint(blk, (128, 128, 128)), want)
        # mode 1: 6-bit colours, a p-bit per subset; the partition, indices kept
        blk = self.block([(1 << 1, 2), (13, 6), (63, 6), (0, 6), (10, 6), (20, 6), (30, 6), (40, 6), (50, 6), (60, 6), (5, 6), (15, 6),
                          (25, 6), (35, 6), (1, 1), (0, 1), (0x2AAAAAAAAAAA, 46)])
        out = ru.bc7_tint(blk, (255, 255, 255))
        self.assertEqual(out, blk)
        self.assertEqual(ru.bc7_tint(bytes(16), (1, 2, 3)), bytes(16))         # mode 8: as it is

    @staticmethod
    def bntx(width, height, blocks):
        """A minimal BNTX: BRTI at 0x20 (2D, block linear, 1 mip, BC7, GOB height 1), the mip table at 0xa0, data at 0x100."""
        brti = bytearray(0x80)
        brti[0:4] = b"BRTI"
        struct.pack_into("<HxxH", brti, 0x12, 0, 1)
        struct.pack_into("<I", brti, 0x1C, ru.BC7_UNORM)
        struct.pack_into("<II", brti, 0x24, width, height)
        struct.pack_into("<I", brti, 0x50, len(blocks))
        struct.pack_into("<Q", brti, 0x70, 0xA0)
        return b"BNTX" + bytes(0x1C) + bytes(brti) + struct.pack("<Q", 0x100) + bytes(0x58) + blocks

    def test_texture(self):
        bw = 4
        size = ru.block_linear(bw - 1, 1, bw, 1) + 16
        blk = self.block([(1 << 6, 7), (100, 7), (100, 7), (100, 7), (100, 7), (100, 7), (100, 7), (127, 7), (127, 7), (0, 2),
                          (0, 63)])
        data = self.bntx(16, 8, blk * (size // 16))
        self.assertEqual(ru.bntx_texture(data), (ru.BC7_UNORM, 16, 8, 1, 0x100, size))
        atlas = scramble("p.png\nsize:16,8\nH_Hair\nbounds:0,0,4,4\n")
        head = skeleton(["H_Hair"], strings=("H_Hair",))[:-1] + bytes([0, 0, 0])
        skel = head + bytes([1, 0, 1]) + mesh(1, self.SQUARE, (0, 1, 2, 0, 2, 3)) + bytes([0])
        colours = [None, None, bytes([128, 255, 0, 255])]
        out, note = ru.bake_texture(data, atlas, skel, colours)
        self.assertEqual(note, "blocks tinted: skin 0, lip 0, hair 1 (1 meshes)")
        tinted = ru.bc7_tint(blk, colours[2])
        self.assertNotEqual(tinted, blk)
        self.assertEqual(out[0x100:0x110], tinted)                              # block (0, 0)
        self.assertEqual(out[0x110:], data[0x110:])
        self.assertEqual(ru.bake_texture(data, atlas, skel, [None] * 3)[0], data)
        self.assertEqual(ru.bake_texture(data, scramble("p.png\nsize:8,8\nH\nbounds:0,0,4,4\n"), skel, colours),
                         (None, "the atlas does not read as one page the texture's size"))
        self.assertEqual(ru.bake_texture(data, atlas, skel[:-3], colours), (None, "the skeleton's skins do not read"))
        self.assertEqual(ru.bake_texture(data[:-16], atlas, skel, colours)[0], None)
        # through kasumi_rig_file: the texture renamed (the BNTX name), then baked
        named = data[:0x18] + b"\x03\x00016\x00" + data[0x1E:]
        out, note = ru.kasumi_rig_file("bntx.zst", named, "016", colours, "901", True, (atlas, skel, ("default",)))
        self.assertEqual(note, "texture 901; blocks tinted: skin 0, lip 0, hair 1 (1 meshes)")
        self.assertEqual(out[0x18:0x1E], b"\x03\x00901\x00")
        self.assertEqual(out[0x100:0x110], tinted)
        out, note = ru.kasumi_rig_file("bntx.zst", named, "016", colours, "901", True, (atlas[:3], skel, None))
        self.assertTrue(note.startswith("texture 901; not baked: "), note)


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


GUARD = ru.FOOT_GUARD


class TestFootSets(unittest.TestCase):
    ENTRIES = [
        ([["SID_歩兵", "AID_ゴライアス", "!重装移動"]], ["AB_720MA_W#"], None),          # 0: the template (condition and animations only)
        ([["AID_ダグザ"]], ["AE_001M", "AB_001MA_W#"], "CD_001"),                      # 1: a model too: the set moves
        ([["AID_グラディウス"]], ["AE_119M"], "CD_119"),                                 # 2: Gladius's plain entry (a look key)
        ([["AID_グラディウス", "デフォルト衣装", "剣"]], ["AB_119MA_W1"], None),            # 3: animations only: guarded in place
        ([["AID_マーナ", "JID_無職"], ["AID_マーナ", "デフォルト衣装"], ["AID_マーナ", "デモ"]], ["AB_104FA_W#"], "CD_104"),
        ([["短斧", "男", "SID_歩兵", "!重装移動"]], ["AB_W05MA_W3"], None),               # 5, 6: later: again after Dagda's and Maria's
        ([["ロンスカ", "男"], ["AID_グラディウス", "マント"]], ["AE_x", "AB_700MA_W#"], None),
        ([["AID_ロクサーナ"]], ["AB_999FA_W0"], None),                                   # 7: another look's: not again
        ([["AID_カストール", "JID_ガーディアン", "槍"]], ["AB_110MA_W2"], None),            # 8: a class term already: left alone
        ([["男", "ダンジョン"]], ["AE_999M"], None),                                     # 9: no body animations: not again
        ([["AID_マーナ"]], ["AE_104F"], "HD_104"),                                       # 10, 11: plain entries (look keys)
        ([["AID_カストール"]], ["AE_110M"], "HD_110"),
    ]

    def test_entries(self):
        out, changes = ru.apply_assets(anim_asset_table(self.ENTRIES), looks=[], forms=[], cutscene_faces=[])
        got = look_entries(out)
        self.assertEqual(got[1], ([["AID_ダグザ"]], ["AE_001M"], "CD_001"))
        self.assertEqual(got[3], ([["AID_グラディウス", "デフォルト衣装", "剣"] + GUARD], ["AB_119MA_W1"], None))
        self.assertEqual(got[4], (self.ENTRIES[4][0], [], "CD_104"))
        for i in (0, 2, 5, 6, 7, 8, 9, 10, 11):
            self.assertEqual(got[i], self.ENTRIES[i])
        # the new entries, in FOOT_SETS's order: Dagda's set and the later entries again (3 for Gladius, an alternative this look has
        # not: left out; 7 another look's), then Maria's likewise
        self.assertEqual(got[12:], [
            ([["AID_ダグザ"] + GUARD], ["AB_001MA_W#"], None),
            ([["短斧", "男", "SID_歩兵", "!重装移動", "AID_ダグザ"]], ["AB_W05MA_W3"], None),
            ([["ロンスカ", "男", "AID_ダグザ"]], ["AB_700MA_W#"], None),
            ([["AID_マーナ", "JID_無職"], ["AID_マーナ", "デフォルト衣装"] + GUARD, ["AID_マーナ", "デモ"]], ["AB_104FA_W#"], None),
            ([["短斧", "男", "SID_歩兵", "!重装移動", "AID_マーナ"]], ["AB_W05MA_W3"], None),
            ([["ロンスカ", "男", "AID_マーナ"]], ["AB_700MA_W#"], None),
        ])
        self.assertEqual(ru.foot_line(changes),
                         "randomizer: AssetTable.bin: on foot only: 1 look entries guarded, 2 moved to new ones, 4 re-added after them")

    def test_no_animation_field(self):
        data = asset_table([("", [["AID_マーナ"]], None, [])], [("FID_カイ", "Kai0", "017_Std", 0)])
        out, changes = ru.apply_assets(data, looks=[], forms=[], cutscene_faces=[])
        self.assertEqual(out, data)
        self.assertEqual(changes, [])


class TestDiadems(unittest.TestCase):
    def test_draw(self):
        counts = [0, 0, 0, 0]
        for seed in range(1, 1001):
            draws = ru.draw_diadems(seed, ru.diadem_idents(None))
            self.assertEqual(list(draws), ru.POOL + ["Ism", ru.DIADEM_BOSS])
            self.assertEqual(draws, ru.draw_diadems(seed, ru.diadem_idents(None)))
            self.assertEqual(draws["Ism"], draws["Sol"])
            for ident, ds in draws.items():
                self.assertEqual(len(ds), len(set(ds)))
                if ident == "Ism":
                    continue
                if ident == ru.DIADEM_BOSS:
                    self.assertEqual(len(ds), 3)
                    self.assertEqual(ds[0], ru.TREASURE_DIADEM + ru.DISPLAY_SUFFIX)
                    self.assertTrue(all(d.endswith(ru.DISPLAY_SUFFIX) and d[:-len(ru.DISPLAY_SUFFIX)] in ru.DIADEMS for d in ds))
                    continue
                self.assertTrue(all(d in ru.DIADEMS and d != ru.TREASURE_DIADEM for d in ds))
                if ident == "Dag":
                    self.assertEqual(len(ds), 3)
                else:
                    counts[len(ds)] += 1
        total = sum(counts)
        for n, want in enumerate(ru.DIADEM_ODDS):
            self.assertAlmostEqual(100 * counts[n] / total, want, delta=1.0)
        self.assertEqual(list(ru.draw_diadems(5, ru.diadem_idents(object())))[-3:], [ru.KASUMI_SLOT, "Ism", ru.DIADEM_BOSS])

    def test_lines(self):
        lines = ru.diadem_lines(7, {"Kai": ["SID_大地の天冠"], "Tia": [], "Bal": ["SID_魂魄の天冠[バロール]"]})
        self.assertEqual(lines[0], "randomizer: diadems: seed 7: 2 characters (0: 1, 1: 1, 2: 0, 3: 0), the treasures' Duality left "
                                   "out of the draw")
        self.assertEqual(lines[1], "randomizer: diadems:   Kai Earth, Tia -, Bal Duality")


ROMFS = os.environ.get("FEFW_ROMFS")


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestDiademsInGame(unittest.TestCase):
    @staticmethod
    def forced(data):
        b = gb.GameDataBin(data)
        t = next(iter(b.tables()))
        f_ident, f_forced = t.field("識別子").off, t.field("強制スキル").off
        out = {}
        for rec in t.records():
            word, arr = b.u32(rec + f_forced), b.ptr(rec + f_forced + 8)
            out[b.key(rec)] = (b.string(rec + f_ident), [] if arr is None else [b.string(arr + 16 * i) for i in range(word & 0xFFFF)])
        return out

    def test_person(self):
        with open(os.path.join(ROMFS, "GameData", "Person.bin"), "rb") as fh:
            data = fh.read()
        draws = ru.draw_diadems(1234, ru.diadem_idents(None))
        out, n = ru.apply_diadems(data, draws)
        before, after = self.forced(data), self.forced(out)
        self.assertEqual(list(before), list(after))
        changed = 0
        for key, (ident, skills) in before.items():
            new = after[key][1]
            if ident in draws:
                own = ru.DIADEM_ARTIFACTS.get(ident, [])
                self.assertEqual([s for s in new if "の天冠" in s and s not in own], draws[ident], key)
                self.assertEqual([s for s in new if "の天冠" not in s or s in own], [s for s in skills if "の天冠" not in s or s in own], key)
                changed += new != skills
            else:
                self.assertEqual(new, skills, key)      # Eshmel, the beasts and the generic units keep theirs
        self.assertEqual(n, changed)
        self.assertGreater(n, 200)
        # every other field of every record is as it was
        b0, b1 = gb.GameDataBin(data), gb.GameDataBin(out)
        t0, t1 = next(iter(b0.tables())), next(iter(b1.tables()))
        for r0, r1 in zip(t0.records(), t1.records()):
            a, c = b0.record(t0, r0), b1.record(t1, r1)
            a.pop("強制スキル", None), c.pop("強制スキル", None)
            self.assertEqual({k: v for k, v in a.items() if not isinstance(v, list) or not v or not isinstance(v[0], str) or
                              not all(len(x) == 32 for x in v)},
                             {k: v for k, v in c.items() if not isinstance(v, list) or not v or not isinstance(v[0], str) or
                              not all(len(x) == 32 for x in v)}, b0.key(r0))

    def test_growth(self):
        with open(os.path.join(ROMFS, "GameData", "Growth.bin"), "rb") as fh:
            data = fh.read()
        out, n = ru.apply_growth_diadems(data)
        self.assertEqual(n, 1)          # enemy Orhel's Apostle; Theodora's artifact Duality stays
        g0, g1 = gb.GameDataBin(data), gb.GameDataBin(out)
        for t0, t1 in zip(g0.tables(), g1.tables()):
            rows0 = {g: [g0.record(t0, r) for r in rs] for g, rs in t0.groups}
            rows1 = {g: [g1.record(t1, r) for r in rs] for g, rs in t1.groups}
            if t0.name != "技能習得":
                self.assertEqual(rows0, rows1)
                continue
            for g in rows0:
                self.assertEqual([r for r in rows0[g] if "の天冠" not in (r["スキル"] or "") or r["スキル"] == "SID_魂魄の天冠[セオドラ]"],
                                 rows1[g], g)

    def test_skill(self):
        with open(os.path.join(ROMFS, "GameData", "Skill.bin"), "rb") as fh:
            data = fh.read()
        out, keys = ru.apply_skill_diadems(data)
        self.assertEqual(len(keys), 11)
        # remade under another suffix, the game's own three display-only variants come out as they are
        out2, _ = ru.apply_skill_diadems(data, "[テスト]")
        b = gb.GameDataBin(out2)
        t = b.table("スキル")
        recs = {b.key(r): b.record(t, r) for r in t.records()}
        for x in ("魂魄", "使徒", "献身"):
            a, c = recs["SID_%sの天冠[バロール]" % x], recs["SID_%sの天冠[テスト]" % x]
            self.assertEqual({k: v for k, v in a.items() if k != "$key"}, {k: v for k, v in c.items() if k != "$key"}, x)
        b1 = gb.GameDataBin(out)
        names = {b1.key(r) for r in b1.table("スキル").records()}
        self.assertTrue(all(d + ru.DISPLAY_SUFFIX in names for d in ru.DIADEMS))
LOCO = ("IdleStart", "IdleLoop", "IdleDStart", "IdleDLoop", "RunStart", "RunLoop", "WalkLoop", "WalkLLoop", "WalkRLoop")


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestFootSetsInGame(unittest.TestCase):
    """The game's own AssetTable.bin and AnimSet.bin: which set each motion comes from, for each FOOT_SETS character, in contexts drawn
    from the terms that matter (the entries' later sets override earlier ones, motion by motion). On foot (SID_歩兵, not armoured)
    nothing changes; with no class term at all (mounted, flying), none of the character's own on-foot sets is left."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROMFS, "GameData", "AssetTable.bin"), "rb") as fh:
            cls.vanilla = fh.read()
        cls.edited, _ = ru.apply_assets(cls.vanilla, looks=[], forms=[], cutscene_faces=[])
        with open(os.path.join(ROMFS, "GameData", "AnimSet.bin"), "rb") as fh:
            a = gb.GameDataBin(fh.read())
        t = next(iter(a.tables()))
        cls.sets = {}
        for rec in t.records():
            r = a.record(t, rec)
            cls.sets[a.key(rec)] = {m for m, v in r.items() if m not in ("$key", "兵種名") and v not in (None, "", 0)}

    def resolve(self, entries, ctx):
        won = {}
        for alts, anims, _ in entries:
            if not any(all((t[1:] not in ctx) if t.startswith("!") else (t in ctx) for t in alt) for alt in alts):
                continue
            for s in anims:
                for w in range(8):
                    name = s[:-1] + str(w) if s.endswith("#") else s
                    if name[-1] != str(w):
                        continue
                    for m in self.sets.get(name, ()):
                        won[(w, m)] = s
        return won

    def test_motions(self):
        import random
        vanilla, edited = look_entries(self.vanilla), look_entries(self.edited)
        terms = ["SID_歩兵", "重装移動", "騎馬移動", "デフォルト衣装", "デモ", "拠点", "JID_無職", "短斧", "ロンスカ", "ロンスカデフォ",
                 "ダンジョン", "SID_冥界兵", "剣", "槍", "黒魔", "AID_ラクシャ", "AID_イリアナ", "AID_マリア冥将"]
        rnd = random.Random(1)
        for aid, sets in ru.FOOT_SETS.items():
            for sex in ("男", "女"):
                for _ in range(600):
                    ctx = {aid, sex} | {t for t in terms if rnd.random() < 0.4}
                    before, after = self.resolve(vanilla, ctx), self.resolve(edited, ctx)
                    if "SID_歩兵" in ctx and "重装移動" not in ctx:
                        self.assertEqual(before, after, (aid, sorted(ctx)))
                    elif not ctx & {"SID_歩兵", "デモ", "拠点", "JID_無職"}:
                        mine = {k: s for k, s in after.items() if s in sets and k[1] in LOCO}
                        self.assertEqual(mine, {}, (aid, sorted(ctx)))
                        for k, s in after.items():
                            if s not in sets:
                                self.assertEqual(before.get(k), s, (aid, sorted(ctx), k)) if before.get(k) not in sets else None


import randomize_spells as rs  # noqa: E402


class TestSpells(unittest.TestCase):
    def slots(self):
        sp = {s.name: s for s in rs.CATALOGUE}
        return [(False, rs.BLACK, 3, sp["ファイアー"]), (False, rs.BLACK, 5, sp["サンダー"]), (False, rs.BLACK, 7, sp["ボルガノン"]),
                (False, rs.BLACK, 9, sp["トロン"]), (False, rs.WHITE, 3, sp["ライブ"]), (False, rs.WHITE, 5, sp["リザイア"]),
                (False, rs.WHITE, 7, sp["エンジェル"]), (True, rs.BLACK, 0, sp["スターライト"])]

    def test_catalogue(self):
        names = [s.name for s in rs.CATALOGUE]
        self.assertEqual(len(names), len(set(names)))
        self.assertIn(rs.WALL, names)
        self.assertNotIn("無垢なる巨人", names)
        self.assertNotIn("砂嵐の大隊", names)
        for s in rs.EXTRA:
            self.assertIn(s.base, names)

    def test_list_rules(self):
        for mode in rs.MODES:
            for seed in range(400):
                slots = self.slots()
                for name in ("LID_テスト", "LID_テスト_敵", rs.NO_WALL_LISTS[0]):
                    out = rs.draw_list(seed, mode, name, slots)
                    bases = [s.base for s in out]
                    self.assertEqual(len(bases), len(set(bases)), (seed, name))
                    self.assertNotEqual(out[0].base, rs.WALL)               # the first black spell attacks
                    self.assertNotEqual(out[7].base, rs.WALL)               # a level row's spell is there from the start
                    self.assertEqual(out[7].tier, rs.HIGH)
                    if name == rs.NO_WALL_LISTS[0]:
                        self.assertNotIn(rs.WALL, bases)
                    for (lv, t, rank, van), s in zip(slots, out):
                        self.assertEqual(s.type, t)
                        if mode == "shuffle" and not lv:
                            self.assertEqual(s.tier, van.tier)
                    if not name.endswith("_敵"):
                        self.assertFalse(any(s.name != s.base for s in out))
        # the draw depends on the seed and the list's name only
        self.assertEqual(rs.draw_list(5, "full", "LID_a", self.slots()), rs.draw_list(5, "full", "LID_a", self.slots()))
        self.assertNotEqual([rs.draw_list(s, "full", "LID_a", self.slots()) for s in range(20)],
                            [rs.draw_list(s, "full", "LID_b", self.slots()) for s in range(20)])

    def test_items(self):
        for seed in range(300):
            out = rs.draw_items(seed, "k", ["IID_タナトス", "IID_ファイアー", "IID_鉄の剣", "IID_ライブ"], carried=True)
            self.assertEqual(out[0], "IID_タナトス")
            self.assertEqual(out[2], "IID_鉄の剣")
            self.assertEqual(rs.spell_by_iid(out[1]).type, rs.BLACK)
            self.assertEqual(rs.spell_by_iid(out[3]).type, rs.WHITE)
            self.assertNotEqual(rs.spell_by_iid(out[1]).base, rs.WALL)
            forced = rs.draw_items(seed, "k", ["IID_無垢なる巨人", "IID_ファイアー"])
            self.assertEqual(forced[0], "IID_無垢なる巨人")
            self.assertIsNone(rs.spell_by_iid(forced[1]).name in rs._VARIANT_NAMES or None)

    def test_uses(self):
        for seed in range(300):
            u = rs.draw_uses(seed)
            for s in rs.CATALOGUE:
                self.assertLessEqual(u[s.name], rs.USES_MAX)
                self.assertGreaterEqual(u[s.name], rs.USES_MIN_LOW if s.tier == rs.LOW else rs.USES_MIN_HIGH)
            for s in rs.EXTRA:
                self.assertEqual(u[s.name], u[s.base])


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestSpellsInGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def read(*p):
            with open(os.path.join(ROMFS, "GameData", *p), "rb") as fh:
                return fh.read()
        cls.read = staticmethod(read)
        cls.growth, cls.person, cls.item, cls.skill = read("Growth.bin"), read("Person.bin"), read("Item.bin"), read("Skill.bin")

    @staticmethod
    def lists(data):
        b = gb.GameDataBin(data)
        t = b.table("技能習得")
        f = {n: t.field(n).off for n in ("レベル", "技能タイプ", "技能レベル", "スキル")}
        out = {}
        for name, recs in t.groups:
            out[name] = [(b.d[gb.HEADER + r + f["レベル"]], b.d[gb.HEADER + r + f["技能タイプ"]], b.d[gb.HEADER + r + f["技能レベル"]],
                          b.string(r + f["スキル"])) for r in recs]
        return out

    @staticmethod
    def records(data):
        b = gb.GameDataBin(data)
        t = b.table("個人")
        out = {}
        for rec in t.records():
            x = b.record(t, rec)
            out[x["$key"]] = x
        return out

    def test_catalogue_matches_the_files(self):
        b = gb.GameDataBin(self.skill)
        t = b.table("スキル")
        sk = {b.key(r): b.record(t, r) for r in t.records()}
        ib = gb.GameDataBin(self.item)
        it = ib.table("アイテム")
        items = {ib.key(r): ib.record(it, r) for r in it.records()}
        for s in rs.CATALOGUE + rs.EXTRA:
            self.assertEqual(sk[s.sid].get("強制装備"), s.iid, s.name)
            self.assertEqual(items[s.iid]["種類"], s.type, s.name)
        # every spell a list teaches, a map gives or a record forces is in the catalogue (or the summons / the song)
        lists = self.lists(self.growth)
        for rows in lists.values():
            for lv, kind, rank, sid in rows:
                if kind in (5, 6) and rank and sid not in ("SID_情動の呪歌",) and not sid.startswith(("SID_黒魔術", "SID_白魔術")):
                    self.assertIsNotNone(rs.spell_by_sid(sid), sid)
        # the characters with no spell list are NEW_LIST_IDENTS
        spell_lists = rs.person_spell_lists(self.growth)
        has = {}
        for x in self.records(self.person).values():
            ident = x.get("識別子")
            if ident in ru.POOL:
                has[ident] = has.get(ident, False) or any(l in spell_lists for l in x.get("技能習得", []))
        self.assertEqual([i for i in ru.POOL if not has[i]], rs.NEW_LIST_IDENTS)

    def check(self, seed, mode, kasumi):
        growth, glines = rs.apply_growth(self.growth, seed, mode, kasumi)
        before, after = self.lists(self.growth), self.lists(growth)
        self.assertEqual(list(after)[:len(before)], list(before))
        idents = rs.new_list_idents(kasumi)
        self.assertEqual(list(after)[len(before):], [rs.new_list_name(i) for i in idents])
        for name, rows in after.items():
            old = before.get(name)
            if old is not None:
                self.assertEqual([r[:3] for r in rows], [r[:3] for r in old], name)       # level, type and rank stay
                self.assertEqual([r[3] for r in rows if not rs.spell_by_sid(r[3])], [r[3] for r in old if not rs.spell_by_sid(r[3])])
            else:
                self.assertEqual([(r[1], r[2]) for r in rows], rs.NEW_LIST_RANKS, name)
            spells = [(lv, kind, rank, rs.spell_by_sid(sid)) for lv, kind, rank, sid in rows if rs.spell_by_sid(sid)]
            bases = [s.base for *_, s in spells]
            self.assertEqual(len(bases), len(set(bases)), name)
            blacks = [(rank, i) for i, (lv, kind, rank, s) in enumerate(spells) if kind == 5 and rank]
            if blacks:
                self.assertNotEqual(spells[min(blacks)[1]][3].base, rs.WALL, name)
            for i, (lv, kind, rank, s) in enumerate(spells):
                if not (kind in (5, 6) and rank):
                    self.assertEqual(s.tier, rs.HIGH, name)
                    self.assertNotEqual(s.base, rs.WALL, name)
                    self.assertNotEqual(s.name, "彷徨える壁[アナトリア]", name)
                else:
                    self.assertEqual(s.type, kind, name)
                    if mode == "shuffle" and old is not None:
                        self.assertEqual(s.tier, rs.spell_by_sid(old[[r for r in range(len(rows)) if rs.spell_by_sid(rows[r][3])][i]][3]).tier)
                if not name.endswith("_敵"):
                    self.assertEqual(s.name, s.base, name)
            if name in rs.NO_WALL_LISTS:
                self.assertNotIn(rs.WALL, bases)
        # Person.bin: every record of a pool character but Eshmel's names a list that teaches a spell
        person, plines = rs.apply_person(self.person, seed, kasumi)
        spell_lists = set(n for n, rows in after.items() if any(rs.spell_by_sid(r[3]) for r in rows))
        recs0, recs1 = self.records(self.person), self.records(person)
        self.assertEqual(list(recs0), list(recs1))
        persons = set(rs.person_idents(kasumi))
        for key, x in recs1.items():
            x0 = recs0[key]
            ident = x.get("識別子")
            if ident in persons:
                self.assertTrue(any(l in spell_lists for l in x.get("技能習得", [])), key)
                self.assertEqual(x.get("技能習得", [])[:len(x0.get("技能習得", []))], x0.get("技能習得", []), key)
                for f in ("強制魔法", "除外魔法"):
                    for a, c in zip(x0.get(f, []), x.get(f, [])):
                        sa, sc = rs.spell_by_iid(a), rs.spell_by_iid(c)
                        self.assertEqual(sa is None, sc is None, key)
                        if sa:
                            self.assertEqual(sa.type, sc.type, key)
                            self.assertEqual(sc.name, sc.base, key)
                            if f == "強制魔法":
                                self.assertNotEqual(sc.base, rs.WALL, key)
                        else:
                            self.assertEqual(a, c, key)
            else:
                self.assertEqual(x, x0, key)       # generic units, Eshmel and the beasts: as they were
            for f in [k for k in x0 if k not in ("技能習得", "強制魔法", "除外魔法")]:
                if not (isinstance(x0[f], list) and x0[f] and all(len(str(v)) == 32 for v in x0[f])):
                    self.assertEqual(x0[f], x.get(f), (key, f))
        # Item.bin: uses in range, tomes teach a spell of their type
        item, ilines = rs.apply_item(self.item, seed, mode, True)
        ib0, ib1 = gb.GameDataBin(self.item), gb.GameDataBin(item)
        it0, it1 = ib0.table("アイテム"), ib1.table("アイテム")
        for r0, r1 in zip(it0.records(), it1.records()):
            a, c = ib0.record(it0, r0), ib1.record(it1, r1)
            s = rs.spell_by_iid(a["$key"])
            if s is not None:
                self.assertTrue((rs.USES_MIN_LOW if s.tier == rs.LOW else rs.USES_MIN_HIGH) <= c["耐久"] <= rs.USES_MAX, s.name)
                a.pop("耐久"), c.pop("耐久")
            if a["$key"] in rs.TOMES:
                g0, g1 = a.pop("付与スキル"), c.pop("付与スキル")
                self.assertEqual(len(g0), len(g1))
                for x0_, x1_ in zip(g0, g1):
                    self.assertEqual(rs.spell_by_sid(x0_).type, rs.spell_by_sid(x1_).type)
                    self.assertNotEqual(rs.spell_by_sid(x1_).base, rs.WALL)
            self.assertEqual(a, c)
        # the maps: only bosses' spells change
        bosses = rs.boss_pids(self.person, kasumi)
        root = os.path.join(ROMFS, "GameData", "Dispos")
        total = 0
        for name in sorted(os.listdir(root)):
            d = self.read("Dispos", name)
            out, n = rs.apply_dispos(d, seed, bosses)
            total += n
            if not n:
                self.assertEqual(out, d)
                continue
            b0, b1 = gb.GameDataBin(d), gb.GameDataBin(out)
            t0, t1 = b0.table("配置"), b1.table("配置")
            for r0, r1 in zip(t0.records(), t1.records()):
                a, c = b0.record(t0, r0), b1.record(t1, r1)
                for f in rs.F_CARRY:
                    if a.get(f) == c.get(f):
                        continue
                    self.assertIn(a.get("個人"), bosses, (name, f))
                    sa, sc = rs.spell_by_iid(a.get(f)), rs.spell_by_iid(c.get(f))
                    self.assertEqual(sa.type, sc.type)
                    self.assertNotEqual(sa.name, "タナトス")
                    self.assertNotEqual(sc.base, rs.WALL)
                    a.pop(f), c.pop(f)
                self.assertEqual(a, c)
        self.assertGreater(total, 40)
        return glines + plines + ilines

    def test_shuffle(self):
        self.check(777, "shuffle", False)

    def test_full_kasumi(self):
        self.check(42, "full", True)

    def test_round_trip(self):
        # the edited files are well-formed containers: a no-op edit of each gives the same bytes
        for data in (rs.apply_growth(self.growth, 3, "full", True)[0], rs.apply_person(self.person, 3, True)[0],
                     rs.apply_item(self.item, 3, "full", True)[0]):
            self.assertEqual(ge.Editor(data).build(), data)


if __name__ == "__main__":
    unittest.main()
