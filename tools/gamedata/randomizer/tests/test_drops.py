# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the enemy drops (randomizer/drops.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
from randomizer import classes as rc, drops as rdr, items as ri  # noqa: E402
from randomizer.tests.builders import ROMFS  # noqa: E402


class TestDropRules(unittest.TestCase):
    def test_scope(self):
        # owner, 2026-12-18: the story chapter maps (side stories too) and their _Display copies, not the tutorial battles, the
        # skirmishes, clashes or duels
        for name in ("SC00_04.bin", "SC00_16.bin", "SC11_01.bin", "SC14_15_Display.bin", "SC30_06.bin", "SCXX_08.bin",
                     "SCXX_02_Display.bin"):
            self.assertTrue(rdr.in_scope(name), name)
        for name in ("SC00_00.bin", "SC00_03.bin", "DB_01.bin", "Tr001E_01.bin", "KL_01.bin", "SL_01.bin", "M000.bin", "Dummy.bin"):
            self.assertFalse(rdr.in_scope(name), name)
        self.assertEqual(rdr.map_stem("SC30_06_Display.bin"), "SC30_06")

    def test_rates(self):
        # owner: bosses 10 % weapon, 10 % item, 80 % nothing; generic enemies 0.25 % and 0.25 %
        n = 200000
        for named, (w, i) in ((True, (0.10, 0.10)), (False, (0.0025, 0.0025))):
            got = [0, 0, 0]
            for k in range(n):
                got[rdr.outcome(rdr.drop_rng(7, "rate|%d" % k), named)] += 1
            self.assertAlmostEqual(got[1] / n, w, delta=max(0.004, w * 0.15))
            self.assertAlmostEqual(got[2] / n, i, delta=max(0.004, i * 0.15))
        self.assertEqual(sum(rdr.DROP_WEIGHTS), 1000)
        self.assertEqual(rdr.DROP_WEIGHTS[3], 0)            # no materials (the gifts are among them)


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestDropsInGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def read(*p):
            with open(os.path.join(ROMFS, "GameData", *p), "rb") as fh:
                return fh.read()
        cls.read = staticmethod(read)
        cls.person, item = read("Person.bin"), read("Item.bin")
        cls.people, cls.jobs, cls.weapons = rdr.People(cls.person), rc.Jobs(read("Job.bin")), rc.Weapons(item)
        cls.pool = ri.ItemPool(item)
        cls.maps = sorted(os.listdir(os.path.join(ROMFS, "GameData", "Dispos")))

    def placements(self, data):
        b = gb.GameDataBin(data)
        t = b.table(rc.T_PLACE)
        return [b.record(t, r) for r in t.records()]

    def check_map(self, name, before, after, vanilla, records=None):
        """Every change is one of the two outcomes, on an enemy; vanilla items and marks stay. Returns (weapons, items)."""
        old, new, van = self.placements(before), self.placements(after), self.placements(vanilla)
        self.assertEqual(len(old), len(new), name)
        usable = {k for c in (0, 1, 2, 4, 5) for g in self.pool.categories[c] for k in g}
        weapons = items = 0
        for o, x, v in zip(old, new, van):
            changed = [i for i in range(5) if (o.get(rc.F_CARRY[i]), o.get(rc.F_DROP[i])) != (x.get(rc.F_CARRY[i]), x.get(rc.F_DROP[i]))]
            if not changed:
                continue
            self.assertEqual(x.get(rc.F_ARMY), rdr.ENEMY_ARMY, (name, x.get(rc.F_PERSON)))
            self.assertEqual(len(changed), 1, (name, x.get(rc.F_PERSON)))
            # the classes gave it no drop (their rules come first)
            self.assertFalse(any(o.get(f) and not v.get(f) for f in rc.F_DROP), (name, x.get(rc.F_PERSON)))
            i = changed[0]
            self.assertEqual(x.get(rc.F_DROP[i]), 1)
            if o.get(rc.F_CARRY[i]) is None:              # an item given in an empty slot
                self.assertIn(x.get(rc.F_CARRY[i]), usable, name)
                self.assertNotIn(x.get(rc.F_CARRY[i]), self.pool.material_set, name)
                items += 1
            else:                                         # the weapon it fights with, now dropping
                self.assertEqual(o.get(rc.F_CARRY[i]), x.get(rc.F_CARRY[i]))
                self.assertFalse(o.get(rc.F_DROP[i]))
                pid = x.get(rc.F_PERSON)
                job = records[pid].job if records and pid in records else self.people.job.get(pid)
                carried = [o.get(f) for f in rc.F_CARRY]
                self.assertEqual(rdr.fighting_slot(carried, job, self.jobs, self.weapons), i, (name, pid))
                self.assertFalse(rdr.never_drops(carried[i], self.weapons), (name, pid))
                weapons += 1
        return weapons, items

    def test_maps(self):
        total = [0, 0]
        for seed in (1, 1161, 2025965193944473957):
            for name in self.maps:
                data = self.read("Dispos", name)
                out, counts = rdr.apply_dispos(data, data, seed, name, self.people, self.jobs, self.weapons, self.pool)
                if not rdr.in_scope(name):
                    self.assertEqual(out, data, name)
                    self.assertEqual(counts, (0, 0))
                    continue
                self.assertEqual(self.check_map(name, data, out, data), counts, (seed, name))
                total[0] += counts[0]
                total[1] += counts[1]
                again, _ = rdr.apply_dispos(data, data, seed, name, self.people, self.jobs, self.weapons, self.pool)
                self.assertEqual(again, out)              # the same seed, the same maps
        self.assertGreater(total[0], 20)
        self.assertGreater(total[1], 40)

    def test_display_copies(self):
        # a map and its _Display copy: the same placement (PID, tile) draws the same
        for seed in (3, 4):
            for name in self.maps:
                if not name.endswith(rdr.DISPLAY_SUFFIX + ".bin"):
                    continue
                main = name.replace(rdr.DISPLAY_SUFFIX, "")
                got = {}
                for n in (main, name):
                    data = self.read("Dispos", n)
                    out, _ = rdr.apply_dispos(data, data, seed, n, self.people, self.jobs, self.weapons, self.pool)
                    seen, marks = {}, {}
                    for o, x in zip(self.placements(data), self.placements(out)):
                        if x.get(rc.F_ARMY) != rdr.ENEMY_ARMY:
                            continue
                        at = (x.get(rc.F_PERSON), x.get(rc.F_PLACE_X, 0), x.get(rc.F_PLACE_Z, 0))
                        k = at + (seen.get(at, 0),)
                        seen[at] = k[-1] + 1
                        marks[k] = (tuple(o.get(f) for f in rc.F_CARRY), tuple(x.get(f) for f in rc.F_CARRY + rc.F_DROP))
                    got[n] = marks
                for k in set(got[main]) & set(got[name]):
                    if got[main][k][0] == got[name][k][0]:        # the same inventory: the same result
                        self.assertEqual(got[main][k][1], got[name][k][1], (seed, name, k))

    def test_classes_first(self):
        # with randomize_classes on, an enemy the classes gave a drop gets nothing from the drops; the class's draw decides the
        # weapon it fights with
        jobs, weapons = rc.Jobs(self.read("Job.bin")), rc.Weapons(self.read("Item.bin"))
        for seed in (5, 6):
            person, _, recs = rc.apply_person(self.person, seed, jobs, weapons, False, self.pool)
            for name in self.maps:
                if not rdr.in_scope(name):
                    continue
                vanilla = self.read("Dispos", name)
                mid, _ = rc.apply_dispos(vanilla, seed, recs, jobs, weapons, name, None, self.pool)
                out, counts = rdr.apply_dispos(mid, vanilla, seed, name, self.people, jobs, weapons, self.pool, recs)
                self.assertEqual(self.check_map(name, mid, out, vanilla, recs), counts, (seed, name))


if __name__ == "__main__":
    unittest.main()
