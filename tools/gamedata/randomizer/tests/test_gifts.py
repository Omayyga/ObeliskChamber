# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the story gifts and battle-map chests (randomizer/gifts.py) and of the compiled scripts' constants table (randomizer/asf.py)."""
import os
import struct
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
from randomizer import asf, gifts as rg  # noqa: E402
from randomizer.common import SplitMix64  # noqa: E402
from randomizer.tests.builders import ROMFS  # noqa: E402


def script(constants, code=b"\x62\x02\x3e\x10\x3f" * 40, tail=((0x23, 0x2d), (0x25, 0x2f))):
    """A compiled script: the header, some code, the constants table (str: a string, int k: a back-reference to string k), a tail."""
    body = bytearray(code)
    body += asf.encode(len(constants))
    for c in constants:
        if isinstance(c, str):
            raw = c.encode()
            body += asf.encode(2 * len(raw)) + raw
        else:
            body += asf.encode(2 * c + 1)
    body += asf.encode(len(tail))
    for a, b in tail:
        body += bytes([asf.TAIL_MARK]) + asf.encode(a) + bytes([asf.TAIL_SEP]) + asf.encode(b)
    head = bytearray(asf.HEADER_SIZE)
    head[:4] = asf.MAGIC
    struct.pack_into("<III", head, 4, asf.HEADER_SIZE, len(body), 1)
    head[0x10:0x10 + 26] = b"Script/bmap/BmapCommon.bin"
    return bytes(head + body)


class TestAsf(unittest.TestCase):
    def test_varint(self):
        for v in (0, 0x3F, 0x40, 0x3FFF, 0x4000, 0x3FFFFF, 0x400000):
            self.assertEqual(asf.varint(asf.encode(v) + b"\0", 0), (v, len(asf.encode(v))))

    def test_constants(self):
        d = script(["PID_カイ", 3, "IID_鉄の盾", "", "MID_SC00_00_e01"])
        t = asf.constants(d)
        self.assertIsNotNone(t)
        self.assertEqual([x for _, x in t.entries], ["PID_カイ", None, "IID_鉄の盾", "", "MID_SC00_00_e01"])
        self.assertEqual(t.index("IID_鉄の盾"), 2)
        self.assertIsNone(t.index("IID_斬馬刀"))

    def test_not_a_script(self):
        self.assertIsNone(asf.constants(b"ASF\0" + bytes(0x3000)))
        d = bytearray(script(["IID_鉄の盾"]))
        d[8] ^= 1                       # the body size no longer matches
        self.assertIsNone(asf.constants(bytes(d)))

    def test_set_constants(self):
        d = script(["PID_カイ", 0, "IID_鉄の盾", "MID_x"])
        t = asf.constants(d)
        long = "IID_" + "あ" * 30         # 94 bytes: a two-byte length
        out = asf.set_constants(d, t, {2: long})
        t2 = asf.constants(out)
        self.assertEqual([x for _, x in t2.entries], ["PID_カイ", None, long, "MID_x"])
        self.assertEqual(out[:t.entries[2][0]], d[:8] + out[8:12] + d[12:t.entries[2][0]])   # nothing before it moves
        self.assertEqual(out[t2.end:], d[t.end:])                                         # the tail as it was
        self.assertEqual(struct.unpack_from("<I", out, 8)[0], len(out) - asf.HEADER_SIZE)
        self.assertEqual(asf.set_constants(d, t, {}), d)
        self.assertEqual(asf.set_constants(out, t2, {2: "IID_鉄の盾"}), d)


class TestGifts(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(rg.split_level("IID_サラマンダー＋３"), ("IID_サラマンダー", 3))
        self.assertEqual(rg.split_level("IID_鉄の剣"), ("IID_鉄の剣", 0))
        self.assertEqual(rg.split_level("IID_鉄の剣＋x"), ("IID_鉄の剣＋x", 0))
        copies = {1: "w＋１", 2: "w＋２"}
        self.assertEqual(rg.at_level("w", copies, 3), "w＋２")   # its highest copy below
        self.assertEqual(rg.at_level("w", copies, 1), "w＋１")
        self.assertEqual(rg.at_level("w", copies, 0), "w")
        self.assertEqual(rg.at_level("w", {}, 3), "w")

    def test_bare(self):
        self.assertEqual(rg.full_key("サラマンダー＋３"), ("IID_サラマンダー＋３", True))
        self.assertEqual(rg.full_key("IID_鉄の盾"), ("IID_鉄の盾", False))
        self.assertEqual(rg.as_written("IID_斧", True), "斧")
        self.assertEqual(rg.as_written("IID_斧", False), "IID_斧")

    def test_script_paths(self):
        chests = rg.script_paths(True, False)
        self.assertTrue(all(m in rg.MAP_MODES for _, es in chests for _, m, _ in es))
        gifts = rg.script_paths(False, True)
        self.assertTrue(all(m not in rg.MAP_MODES for _, es in gifts for _, m, _ in es))
        both = rg.script_paths(True, True)
        self.assertEqual(sum(len(es) for _, es in both), len(rg.SCRIPTS))
        self.assertEqual([p for p, _ in both], sorted((p for p, _ in both), key=str.lower))
        self.assertTrue(all(who for _, _, m, who in rg.SCRIPTS if m == rg.GIFT))


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestGiftsInGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import inspect_romfs
        from randomizer import classes as rc, items as ri

        def read(name):
            with open(os.path.join(ROMFS, "GameData", name), "rb") as fh:
                return fh.read()
        item = read("Item.bin")
        cls.read = staticmethod(read)
        cls.g = rg.Gifts(ri.ItemPool(item), rc.Weapons(item), rc.Jobs(read("Job.bin")), read("Person.bin"), item)
        cls.scripts = {}
        for path, _ in rg.script_paths(True, True):
            with open(os.path.join(ROMFS, path + rg.SCRIPT_ZST), "rb") as fh:
                cls.scripts[path] = inspect_romfs.unzstd(fh.read())

    def test_listed_constants(self):
        # every listed constant is a string of its script's constants table, written once
        for path, text, _, _ in rg.SCRIPTS:
            t = asf.constants(self.scripts[path])
            self.assertIsNotNone(t, path)
            self.assertEqual(sum(1 for _, x in t.entries if x == text), 1, (path, text))
            self.assertIn(rg.full_key(text)[0], self.g.pool.kind, text)

    def test_scripts(self):
        for seed in (1, 7, 2410912943095351064):
            for path, entries in rg.script_paths(True, True):
                d = self.scripts[path]
                out, done = rg.apply_script(d, seed, self.g, path, entries)
                self.assertTrue(all(new is not None for _, new, _, _, _ in done), path)
                t, t2 = asf.constants(d), asf.constants(out)
                self.assertEqual(len(t.entries), len(t2.entries), path)
                self.assertEqual(out[t2.end:], d[t.end:], path)
                counted = [at for text, _, _, _, c in done if c for at in asf.counts(d, t, t.index(text))]
                self.assertEqual([i for i in range(12, t.start) if out[i] != d[i]], counted, path)   # only the counts, to 1
                self.assertTrue(all(out[at] == 1 for at in counted), path)
                for text, new, _, _, _ in done:
                    self.assertEqual(text.startswith("IID_"), new.startswith("IID_"), (path, text, new))   # bare stays bare
                    self.assertIn(rg.full_key(new)[0], self.g.pool.kind, new)

    def test_receivers_get_usable_weapons(self):
        g = self.g
        for seed in range(1, 40):
            for path, entries in rg.script_paths(False, True):
                _, done = rg.apply_script(self.scripts[path], seed, g, path, entries)
                for text, new, mode, who, _ in done:
                    old = rg.full_key(text)[0]
                    if mode != rg.GIFT or g.pool.kind[old] >= rg.WEAPON_KINDS:
                        continue
                    r = g.receivers[who]
                    base, level = rg.split_level(rg.full_key(new)[0])
                    self.assertIn(base, g.weapons.by_key, (path, new))
                    self.assertTrue(g.weapons.by_key[base].usable(g.jobs.by_key[r.job], r.ranks), (seed, who, r.job, new))
                    self.assertLessEqual(level, rg.split_level(old)[1], new)
                    if rg.split_level(old)[1] and g.weapons.by_key[base].copies:
                        self.assertEqual(level, max(n for n in g.weapons.by_key[base].copies if n <= rg.split_level(old)[1]))

    def test_never_a_joining_weapon(self):
        # owner, 2026-12-10: a known receiver's gift weapon is never one it joins with (its base record's starting weapons, plain
        # form), with the classes' starting weapons as well as vanilla's
        from randomizer import classes as rc, items as ri
        item, person = self.read("Item.bin"), self.read("Person.bin")
        jobs, weapons = rc.Jobs(self.read("Job.bin")), rc.Weapons(item)
        hit = 0
        # the scripts are the same for every seed: each one's constants table is parsed once (nearly all of this test's time)
        tables = {d: asf.constants(d) for d in self.scripts.values()}
        for seed in range(1, 40):
            edited, _, _ = rc.apply_person(person, seed, jobs, weapons)
            for g in (self.g, rg.Gifts(ri.ItemPool(item), weapons, jobs, edited, item)):
                for path, entries in rg.script_paths(False, True):
                    with mock.patch.object(asf, "constants", tables.__getitem__):
                        _, done = rg.apply_script(self.scripts[path], seed, g, path, entries)
                    for text, new, mode, who, _ in done:
                        if mode != rg.GIFT or g.pool.kind[rg.full_key(text)[0]] >= rg.WEAPON_KINDS:
                            continue
                        hit += 1
                        self.assertNotIn(rg.split_level(rg.full_key(new)[0])[0], g.receivers[who].owned, (seed, who, new))
        self.assertGreater(hit, 300)

    def test_one_draw_per_receiver(self):
        # Hong Hua's Salamander+3: Kunlun's pickup and offer and Part 3 Ch. 1's re-gift name the same weapon
        for seed in (1, 2, 3, 2410912943095351064):
            got = set()
            for path, entries in rg.script_paths(False, True):
                _, done = rg.apply_script(self.scripts[path], seed, self.g, path, entries)
                got |= {new for text, new, _, who, _ in done if who == "Kou"}
            self.assertEqual(len(got), 1, got)

    def test_counts(self):
        # owner, 2026-12-11: Dng_040's rest point passes 5 (vanilla 5 Sandworm Meat): 1 unless the new item is a material; no other
        # listed constant has a count of 2 or more
        path = "Script/hub/Dng_040.bin"
        d = self.scripts[path]
        t = asf.constants(d)
        at = asf.counts(d, t, t.index("砂虫肉"))
        self.assertEqual(len(at), 1)
        self.assertEqual(d[at[0]], 5)
        for other, text, _, _ in rg.SCRIPTS:
            if (other, text) != (path, "砂虫肉"):
                u = asf.constants(self.scripts[other])
                self.assertEqual(asf.counts(self.scripts[other], u, u.index(text)), [], (other, text))
        seen = set()
        for seed in range(1, 60):
            out, done = rg.apply_script(d, seed, self.g, path, [("砂虫肉", rg.ANY, None)])
            new = rg.full_key(done[0][1])[0]
            material = new in self.g.pool.materials
            seen.add(material)
            self.assertEqual(out[at[0]], 5 if material else 1, (seed, new))
            self.assertEqual(done[0][4], None if material else 5)
        self.assertEqual(seen, {True, False})
        # the owner's seed (2026-12-11: a Star Spear came x5); since the weighted draw (2026-12-14) it draws something else, so the
        # rule itself: anything but a material comes once
        out, done = rg.apply_script(d, 17943407074539531472, self.g, path, [("砂虫肉", rg.ANY, None)])
        material = rg.full_key(done[0][1])[0] in self.g.pool.materials
        self.assertEqual((done[0][4], out[at[0]]), (None, 5) if material else (5, 1))

    def test_tables(self):
        g = self.g
        for name in rg.TABLE_FILES:
            d = self.read(name)
            out, done = rg.apply_table_file(d, 7, g, name)
            self.assertTrue(done, name)
            for where, old, new in done:
                self.assertEqual(old.startswith("IID_"), new.startswith("IID_"), (name, old, new))   # 神殿 names items bare
                o, n = rg.full_key(old)[0], rg.full_key(new)[0]
                self.assertIn(n, g.pool.kind, new)
                if g.pool.kind.get(o, 255) < rg.WEAPON_KINDS:
                    self.assertLess(g.pool.kind[n], rg.WEAPON_KINDS, (name, where, old, new))   # a weapon stays a weapon

    def test_never_a_story_variant(self):
        # Ugo's Bow with range 20 (IID_ウゴウの弓（SC11_09強）): enemies may draw it, a gift never is it (owner, 2026-12-06)
        from randomizer import classes as rc
        g = self.g
        variants = [w for k in range(rc.WEAPON_KINDS) for w in g.weapons.pool[k] if w.variant()]
        self.assertEqual([w.key for w in variants], ["IID_ウゴウの弓（SC11_09強）"])
        v = variants[0]
        ranks = [0] * len(rc.PERSON_RANKS)
        ranks[v.kind] = v.need[v.kind]
        archer = next(j.key for j in g.jobs.list if g.jobs.drawable(j.key) and j.least[v.kind] and j.apt[v.kind] >= 0
                      and all(not j.least[k] for k in range(rc.WEAPON_KINDS) if k != v.kind))
        enemy = {rc.pick_weapon(SplitMix64(n), g.weapons, g.jobs, archer, ranks, []).key for n in range(300)}
        player = {rc.pick_weapon(SplitMix64(n), g.weapons, g.jobs, archer, ranks, [], player=True).key for n in range(300)}
        self.assertIn(v.key, enemy)
        self.assertNotIn(v.key, player)
        self.assertEqual(enemy - player, {v.key})
        same_band = [w.key for w in g.weapons.pool[v.kind] if w.need[v.kind] == v.need[v.kind] and not w.variant()]
        for n in range(300):
            for old in same_band:
                self.assertFalse(rc.VARIANT_MARK in (g.supply(n, "supply|%d" % n, old, 0) or ""), (n, old))
            for who in g.receivers:
                self.assertNotIn(rc.VARIANT_MARK, g.draw(n, "gift|%s|%d" % (who, n), v.key, who), (n, who))

    def test_supply(self):
        import gamedata_bin
        g = self.g
        b = gamedata_bin.GameDataBin(self.read("Growth.bin"))
        t = b.table(rg.T_SUPPLY)
        kinds = {b.key(r): b.d[gamedata_bin.HEADER + r + t.field(rg.F_SUPPLY_KIND).off] for r in t.records()}
        for seed in (1, 7, 99):
            _, done = rg.apply_table_file(self.read("Growth.bin"), seed, g, rg.GROWTH)
            for where, old, new in done:
                if g.pool.kind[old] >= rg.WEAPON_KINDS:
                    self.assertTrue(new in g.pool.others or new in g.pool.materials, (old, new))
                    continue
                ob, ol = rg.split_level(old)
                nb, nl = rg.split_level(new)
                w, v = g.weapons.by_key[ob], g.weapons.by_key[nb]
                self.assertEqual((w.kind, w.need[w.kind]), (v.kind, v.need[v.kind]), (old, new))
                self.assertLessEqual(nl, ol)
                if kinds[where] in rg.SUPPLY_THROW:
                    self.assertGreaterEqual(g.range[nb], rg.THROW_RANGE, new)


if __name__ == "__main__":
    unittest.main()
