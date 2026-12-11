# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of stat and growth randomization (randomizer/stats.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
from randomizer import classes as rc, stats as rst  # noqa: E402
from randomizer.common import SplitMix64  # noqa: E402
from randomizer.tests.builders import ROMFS  # noqa: E402

H = gb.HEADER
CAI_BASES = [27, 10, 7, 8, 8, 6, 6, 5, 5]
CAI_GROWTHS = [45, 45, 40, 45, 45, 40, 35, 35, 40]


class TestStats(unittest.TestCase):
    def test_allocate(self):
        for seed in range(200):
            rng = SplitMix64(seed)
            v = rst.allocate(rng, 50, [1, 2, 3, 4, 5, 6, 7, 8], 1, 15)
            self.assertEqual(sum(v), 50)
            self.assertTrue(all(1 <= x <= 15 for x in v))
        self.assertEqual(rst.allocate(SplitMix64(1), 3, [1] * 8, 1, 15), [1] * 8)        # under the floor: the floor
        self.assertEqual(rst.allocate(SplitMix64(1), 200, [1] * 8, 1, 15), [15] * 8)     # over the caps: the caps

    def test_shuffle(self):
        for seed in range(100):
            for kind, v in ((rst.BASES, CAI_BASES), (rst.GROWTHS, CAI_GROWTHS)):
                new = rst.draw_vector(rst.SHUFFLE, kind, v, None, SplitMix64(seed))
                self.assertEqual(new[rst.HP], v[rst.HP])
                self.assertEqual(sorted(new[1:]), sorted(v[1:]))

    def test_redistribute(self):
        for seed in range(100):
            for kind, v in ((rst.BASES, CAI_BASES), (rst.GROWTHS, CAI_GROWTHS)):
                new = rst.draw_vector(rst.REDISTRIBUTE, kind, v, None, SplitMix64(seed))
                self.assertEqual(new[rst.HP], v[rst.HP])
                self.assertEqual(sum(new[1:]), sum(v[1:]))
                self.assertTrue(all(kind.floor <= x <= kind.cap and x % kind.step == 0 for x in new[1:]))

    def test_random_and_class(self):
        prof = rst.profile(["x"], {"x": [30, 0, 30, 0, 0, 0, 0, 30, 0]}, [5], [0], rst.STR)
        totals = {rst.BASES: set(), rst.GROWTHS: set()}
        for seed in range(400):
            for kind, v in ((rst.BASES, CAI_BASES), (rst.GROWTHS, CAI_GROWTHS)):
                for mode in (rst.RANDOM, rst.CLASS):
                    new = rst.draw_vector(mode, kind, v, prof, SplitMix64(seed))
                    self.assertTrue(kind.hp_lo <= new[rst.HP] <= kind.hp_hi)
                    self.assertTrue(all(kind.floor <= x <= kind.cap and x % kind.step == 0 for x in new[1:]))
                    self.assertLessEqual(abs(sum(new[1:]) - sum(v[1:])), kind.window)
                    totals[kind].add(sum(new[1:]) - sum(v[1:]))
        self.assertEqual(min(totals[rst.BASES]), -20)
        self.assertEqual(max(totals[rst.BASES]), 20)
        self.assertEqual(min(totals[rst.GROWTHS]), -40)
        self.assertEqual(max(totals[rst.GROWTHS]), 40)

    def test_profile(self):
        # a black magic boon and a sword bane on a line that only raises Magic (and HP): Magic and Res up, Speed and Str down
        p = rst.profile(["a", "b"], {"a": [20, 0, 30, 0, 0, 0, 0, 0, 0], "b": [10, -5, 10, 0, 0, 0, 0, 0, 0]}, [5], [0], rst.STR)
        w = dict(zip(rst.STAT_NAMES[1:], p.weights))
        f, n = rst.W_FLOOR, rst.NUDGE
        # a magic line: Defence gets MAGE_DEF_NUDGE (owner, 2026-12-04)
        self.assertEqual(w, {"Str": max(1, f - n), "Mag": f + 20 + n, "Dex": f, "Spd": max(1, f - n), "Lck": f,
                             "Def": f + rst.MAGE_DEF_NUDGE, "Res": f + n, "Cha": f})
        self.assertEqual(p.hp, 15)
        # a physical line (an axe boon: Strength above Magic) and an even one: no nudge
        self.assertEqual(rst.profile([], {}, [2], [], rst.STR).weights[rst.DEF - 1], f)
        self.assertEqual(rst.profile([], {}, [], [], rst.STR).weights[rst.DEF - 1], f)
        self.assertEqual(rst.profile([], {}, [0], [], rst.DEX).weights[rst.DEX - 1], rst.W_FLOOR + rst.NUDGE)   # the sword's pick
        self.assertEqual(rst.profile([], {}, [2, 10], [], rst.STR).hp, 2 * rst.NUDGE)                           # axe, armour: HP
        # class HP: shifted by the lean, kept in vanilla's range
        lean = rst.Profile([1] * 8, rst.HP_MID + 5 * rst.HP_SHIFT)
        flat = rst.Profile([1] * 8, rst.HP_MID)
        up = [rst.draw_vector(rst.CLASS, rst.BASES, CAI_BASES, lean, SplitMix64(s))[0] for s in range(200)]
        mid = [rst.draw_vector(rst.CLASS, rst.BASES, CAI_BASES, flat, SplitMix64(s))[0] for s in range(200)]
        self.assertGreater(sum(up), sum(mid))
        self.assertTrue(all(rst.BASES.hp_lo <= x <= rst.BASES.hp_hi for x in up))

    def test_line_types(self):
        # the line's needed weapon types push their stats; a boon in a type the line never uses does not count, a bane always does
        p = rst.profile([], {}, [5, 1], [10], rst.STR, needed=[1], used=[1])
        w = dict(zip(rst.STAT_NAMES[1:], p.weights))
        f, n = rst.W_FLOOR, rst.NUDGE
        self.assertEqual(w, {"Str": f + 2 * n, "Mag": f, "Dex": f, "Spd": f, "Lck": f, "Def": max(1, f + 2 * n - n), "Res": f,
                             "Cha": f})
        self.assertEqual(p.hp, -n)

    def test_offsets(self):
        o = [0, -8, 0, 0, -3, 0, 15, 5, 0]
        phys, magic = [0, 45, 40, 0, 0, 0, 0, 0, 0], [0, 25, 70, 0, 0, 0, 0, 0, 0]
        self.assertEqual(rst.move_offsets(o, rst.CLASS, None, phys, magic), [0, 0, -8, 0, -3, 0, 15, 5, 0])   # the nerf moves to Mag
        self.assertEqual(rst.move_offsets(o, rst.CLASS, None, phys, phys), o)
        self.assertEqual(rst.move_offsets(o, rst.OFF, None, magic, phys), [0, 0, -8, 0, -3, 0, 15, 5, 0])
        order = [2, 1, 0, 3, 4, 5, 6, 7]                                   # new Str = old Dex, new Dex = old Str
        self.assertEqual(rst.move_offsets(o, rst.SHUFFLE, order, phys, magic), [0, 0, 0, -8, -3, 0, 15, 5, 0])
        # shuffle's order is the one draw_vector uses
        for seed in range(50):
            v = list(range(10, 19))
            order = rst.shuffle_order(SplitMix64(seed), 8)
            self.assertEqual(rst.draw_vector(rst.SHUFFLE, rst.GROWTHS, v, None, SplitMix64(seed)), [v[0]] + [v[1 + k] for k in order])

    def test_modes(self):
        self.assertEqual([rst.mode_of(m) for m in rst.MODES], list(range(5)))
        self.assertEqual(rst.mode_of(None), rst.OFF)

    def test_line(self):
        line = rst.stats_line("Kai", [("bases", CAI_BASES, CAI_BASES)])
        self.assertEqual(line, "randomizer: stats:   Kai: bases 27 | 10 7 8 8 6 6 5 5 (55) -> 27 | 10 7 8 8 6 6 5 5 (55)")


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestStatsInGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def read(name):
            with open(os.path.join(ROMFS, "GameData", name), "rb") as fh:
                return fh.read()
        cls.person, cls.job = read("Person.bin"), read("Job.bin")

    def blocks(self, data):
        """{PID: (identifier, bases, growths)}"""
        b = gb.GameDataBin(data)
        t = b.table("個人")
        offs = [rst.stat_fields(t, rst.BASE_BLOCK), rst.stat_fields(t, rst.GROWTH_BLOCK)]
        f = t.field("識別子").off
        return {b.key(r): (b.string(r + f), rst.read_stats(b, r, offs[0]), rst.read_stats(b, r, offs[1])) for r in t.records()}

    def test_off(self):
        out, lines = rst.apply_person(self.person, 1, rst.OFF, rst.OFF, self.job)
        self.assertEqual(out, self.person)
        self.assertIn("0 characters", lines[0])

    def test_every_mode(self):
        before = self.blocks(self.person)
        for mode in range(1, len(rst.MODES)):
            for classes in (False, True):
                # with randomize_classes, the named bosses outside the pool with stats of their own too
                idents = set(rc.class_idents(False)) | (set(rc.BOSS_IDENTS) if classes else set())
                out, lines = rst.apply_person(self.person, 777, mode, mode, self.job, classes)
                self.assertEqual(len(out), len(self.person))
                self.assertEqual(out, rst.apply_person(self.person, 777, mode, mode, self.job, classes)[0])
                after = self.blocks(out)
                # only the two blocks of these characters' records change: every other byte is the same
                diff = [i for i in range(len(out)) if out[i] != self.person[i]]
                b = gb.GameDataBin(self.person)
                t = b.table("個人")
                spans = []
                for r in t.records():
                    for blk in (rst.BASE_BLOCK, rst.GROWTH_BLOCK) + rst.OFFSET_BLOCKS:
                        o = rst.stat_fields(t, blk)
                        spans.append((H + r + o[0], H + r + o[-1] + 2))
                spans.sort()
                self.assertTrue(all(any(a <= i < z for a, z in spans) for i in diff[:2000]))
                for pid, (ident, bases, growths) in before.items():
                    nb, ng = after[pid][1], after[pid][2]
                    if ident not in idents:
                        self.assertEqual((nb, ng), (bases, growths), pid)
                        continue
                    if not any(bases):
                        self.assertEqual(nb, bases, pid)
                    if not any(growths):
                        self.assertEqual(ng, growths, pid)
                self.assertEqual(int(lines[0].split(": ")[-1].split()[0]), 104 + (5 if classes else 0))   # Vinicius has none

    def offsets(self, data, pid):
        b = gb.GameDataBin(data)
        t = b.table("個人")
        r = next(r for r in t.records() if b.key(r) == pid)
        return [rst.read_stats(b, r, rst.stat_fields(t, k)) for k in rst.OFFSET_BLOCKS]

    def test_offsets_in_game(self):
        # Prologue Ch. 2's Cai (vanilla Str -8 on Normal and Hard): with a magic profile the nerf moves to Magic; shuffled growths:
        # the offsets in the growths' order
        before = self.offsets(self.person, "PID_SC00_05_カイ")
        saved, rst.CEILING_RECORDS = rst.CEILING_RECORDS, {}       # the offsets alone (test_ceiling checks the ceiling)
        self.addCleanup(setattr, rst, "CEILING_RECORDS", saved)
        for seed in range(1, 40):
            out, lines = rst.apply_person(self.person, seed, rst.CLASS, rst.CLASS, self.job)
            g = self.blocks(out)["PID_カイ"][2]
            after = self.offsets(out, "PID_SC00_05_カイ")
            want = [rst.move_offsets(o, rst.CLASS, None, self.blocks(self.person)["PID_カイ"][2], g) if any(o) else o for o in before]
            self.assertEqual(after, want, seed)
            self.assertIn("difficulty offsets moved on", lines[-1])
        out, _ = rst.apply_person(self.person, 3, rst.OFF, rst.SHUFFLE, self.job)
        order = rst.shuffle_order(rst.rng_for(3, "growths|Kai"), 8)
        self.assertEqual(self.offsets(out, "PID_SC00_05_カイ"), [[o[0]] + [o[1 + k] for k in order] if any(o) else o for o in before])

    def test_ceiling(self):
        # Prologue Ch. 2: on every difficulty, a ceiling record's modelled Strength and Magic stay within CEILING of its vanilla attack
        mods, tiers = rst.job_mods(self.job)
        bonus = rst.job_bonuses(self.job)
        b0 = gb.GameDataBin(self.person)
        t = b0.table("個人")
        recs = {b0.key(r): r for r in t.records()}
        f = {n: t.field(n).off for n in ("識別子", "性別", "兵種")}
        jobs = rc.Jobs(self.job)
        base_f, growth_f = rst.stat_fields(t, rst.BASE_BLOCK), rst.stat_fields(t, rst.GROWTH_BLOCK)
        offset_f = [rst.stat_fields(t, k) for k in rst.OFFSET_BLOCKS]
        capped = 0
        for seed in range(1, 31):
            for classes in (False, True):
                out, lines = rst.apply_person(self.person, seed, rst.CLASS, rst.CLASS, self.job, classes)
                capped += int(lines[-2].split(": ")[3].split()[0])
                b1 = gb.GameDataBin(out)
                for pid, (own, plan) in rst.CEILING_RECORDS.items():
                    r = recs[pid]
                    level = b0.d[H + r + t.field("固定成長").off]
                    ident = b0.string(r + f["識別子"])
                    new_plan = plan
                    if classes:
                        d = rc.draw_character(seed, ident, jobs, b0.d[H + recs[pid] + f["性別"]] == rc.FEMALE)
                        new_plan = [(at, k if tiers.get(k, 0) == 0 else d.line[tiers[k]]) for at, k in plan]
                    van = [rst.level_stat(rst.read_stats(b0, r, base_f), rst.read_stats(b0, r, growth_f), plan, own, level, mods, bonus,
                                          s) for s in (rst.STR, rst.MAG)]
                    now = [rst.level_stat(rst.read_stats(b1, r, base_f), rst.read_stats(b1, r, growth_f), new_plan,
                                          b0.string(r + f["兵種"]), level, mods, bonus, s) for s in (rst.STR, rst.MAG)]
                    for offs in offset_f:
                        vo, no = rst.read_stats(b0, r, offs), rst.read_stats(b1, r, offs)
                        cap = max(van[0] + vo[rst.STR], van[1] + vo[rst.MAG]) + rst.CEILING
                        self.assertLessEqual(now[0] + no[rst.STR], cap, (seed, pid))
                        self.assertLessEqual(now[1] + no[rst.MAG], cap, (seed, pid))
        self.assertGreater(capped, 0)

    def test_defence_ceiling(self):
        # Prologue Ch. 2 (owner, 2026-12-11): on every difficulty, a ceiling record's modelled Defence stays within the player team's
        # best Strength + DEFENCE_MARGIN and its Resistance within the team's best Magic + DEFENCE_MARGIN; nothing else changes
        mods, tiers = rst.job_mods(self.job)
        bonus = rst.job_bonuses(self.job)
        b0 = gb.GameDataBin(self.person)
        t = b0.table("個人")
        recs = {b0.key(r): r for r in t.records()}
        f = {n: t.field(n).off for n in ("識別子", "性別", "兵種")}
        jobs = rc.Jobs(self.job)
        base_f, growth_f = rst.stat_fields(t, rst.BASE_BLOCK), rst.stat_fields(t, rst.GROWTH_BLOCK)
        offset_f = [rst.stat_fields(t, k) for k in rst.OFFSET_BLOCKS]
        defence = {r + o for pid in rst.CEILING_RECORDS for offs in offset_f for o in (offs[rst.DEF], offs[rst.RES]) for r in [recs[pid]]}
        cut = 0
        for seed in range(1, 31):
            for classes in (False, True):
                out, _ = rst.apply_person(self.person, seed, rst.CLASS, rst.CLASS, self.job, classes)
                margin = rst.DEFENCE_MARGIN
                try:
                    rst.DEFENCE_MARGIN = 10 ** 4
                    free, _ = rst.apply_person(self.person, seed, rst.CLASS, rst.CLASS, self.job, classes)
                finally:
                    rst.DEFENCE_MARGIN = margin
                diff = {i - H for i in range(len(out)) if out[i] != free[i]}
                self.assertTrue(all(any(x <= i < x + 2 for x in defence) for i in diff), seed)   # only the enemies' Def/Res offsets
                cut += bool(diff)
                b1 = gb.GameDataBin(out)

                def at_level(pid, own, plan, stats):
                    r = recs[pid]
                    new_plan = plan
                    if classes:
                        d = rc.draw_character(seed, b0.string(r + f["識別子"]), jobs, b0.d[H + r + f["性別"]] == rc.FEMALE)
                        new_plan = [(at, k if tiers.get(k, 0) == 0 else d.line[tiers[k]]) for at, k in plan]
                    level = b0.d[H + r + t.field("固定成長").off]
                    return [rst.level_stat(rst.read_stats(b1, r, base_f), rst.read_stats(b1, r, growth_f), new_plan,
                                           b0.string(r + f["兵種"]), level, mods, bonus, s) for s in stats]
                team = [at_level(pid, own, plan, (rst.STR, rst.MAG)) for pid, (own, plan) in rst.TEAM_RECORDS.items()]
                cap_def = max(x[0] for x in team) + rst.DEFENCE_MARGIN
                cap_res = max(x[1] for x in team) + rst.DEFENCE_MARGIN
                for pid, (own, plan) in rst.CEILING_RECORDS.items():
                    now = at_level(pid, own, plan, (rst.DEF, rst.RES))
                    for offs in offset_f:
                        no = rst.read_stats(b1, recs[pid], offs)
                        self.assertLessEqual(now[0] + no[rst.DEF], cap_def, (seed, pid))
                        self.assertLessEqual(now[1] + no[rst.RES], cap_res, (seed, pid))
        self.assertGreater(cut, 10)

    def test_level_stat(self):
        mods = {"A": [0, 10, 0, 0, 0, 0, 0, 0, 0], "B": [0, 20, 0, 0, 0, 0, 0, 0, 0]}
        bonus = {"B": [0, 3, 0, 0, 0, 0, 0, 0, 0]}
        base, growth = [0, 10, 0, 0, 0, 0, 0, 0, 0], [0, 50, 0, 0, 0, 0, 0, 0, 0]
        # levels 1-4 in A (+60 each), 5-9 in B (+70 each): 1000 + 240 + 350 = 1590 -> 16, + B's bonus 3
        self.assertEqual(rst.level_stat(base, growth, [(1, "A"), (5, "B")], "B", 10, mods, bonus, rst.STR), 19)
        self.assertEqual(rst.level_stat(base, growth, [], "B", 10, mods, bonus, rst.STR), 16 + 3)   # no plan: 9 level-ups in B

    def test_records_follow(self):
        # every record of a character keeps its own difference to the base record (Beltran's SC13_06 boss: Def +7, Res +7)
        out, _ = rst.apply_person(self.person, 5, rst.RANDOM, rst.RANDOM, self.job)
        before, after = self.blocks(self.person), self.blocks(out)
        b0, b1 = before["PID_ベルトラン"][1], after["PID_ベルトラン"][1]
        s0, s1 = before["PID_SC13_06_ベルトラン"][1], after["PID_SC13_06_ベルトラン"][1]
        self.assertEqual([max(0, n + s - o) for n, s, o in zip(b1, s0, b0)], s1)
        for pid in ("PID_SC00_05_カイ", "PID_SC11_05_カイ"):
            self.assertEqual(after[pid][1:], after["PID_カイ"][1:], pid)

    def test_bosses_outside_the_pool(self):
        # with randomize_classes, Harrison, Gervasio, Huver, Ianuarius and Jarcham get stats and growths drawn with their class line
        # (owner, 2026-12-05); a record of theirs with no stats (Ianuarius in Part 2) and the bosses with none keep 0
        before = self.blocks(self.person)
        for classes in (False, True):
            out, lines = rst.apply_person(self.person, 11, rst.CLASS, rst.CLASS, self.job, classes)
            after = self.blocks(out)
            for ident in ("Har", "Ger", "Hoo", "Jan", "Yas"):
                self.assertEqual(any(x.startswith("randomizer: stats:   %s: " % ident) for x in lines), classes, ident)
            for pid, (ident, bases, growths) in before.items():
                if ident not in rc.BOSS_IDENTS:
                    continue
                if not classes or not any(bases + growths):
                    self.assertEqual(after[pid][1:], (bases, growths), pid)
            self.assertEqual(after["PID_SC30_00_ヤヌアリウス"][1:], before["PID_SC30_00_ヤヌアリウス"][1:])
            for pid in rc.BOSS_RECORDS:
                self.assertEqual(after[pid][1:], before[pid][1:], pid)
        self.assertNotEqual(after["PID_SCXX_06_ヤシン"][1:], before["PID_SCXX_06_ヤシン"][1:])

    def test_line_types_in_game(self):
        jobs = rc.Jobs(self.job)
        needed, used = rst.line_types(["JID_猟兵", "JID_レンジャー"], jobs)     # Hunter, Ranger: swords and bows
        self.assertEqual(needed, [0, 3])
        self.assertIn(8, used)                                                   # strong in Infantry
        self.assertNotIn(5, used)

    def test_class_leans(self):
        # over many seeds, class mode gives the characters whose line and boons favour Magic more Magic growth than the others
        mods, _ = rst.job_mods(self.job)
        mag, other = [], []
        for seed in range(1, 6):
            out, _ = rst.apply_person(self.person, seed, rst.CLASS, rst.CLASS, self.job, True)
            jobs = rc.Jobs(self.job)
            b = gb.GameDataBin(self.person)
            t = b.table("個人")
            fg = t.field("性別").off
            after = self.blocks(out)
            for ident in rc.POOL:
                pid = next((k for k, v in after.items() if v[0] == ident and any(v[2])), None)
                if pid is None:
                    continue
                rec = next(r for r in t.records() if b.key(r) == pid)
                d = rc.draw_character(seed, ident, jobs, b.d[H + rec + fg] == rc.FEMALE)
                p = rst.profile([d.line[i] for i in range(1, 6)], mods, d.boons, d.banes, rst.STR)
                (mag if p.weights[rst.MAG - 1] >= 30 else other).append(after[pid][2][rst.MAG])
        self.assertGreater(sum(mag) / len(mag), sum(other) / len(other) + 15)


if __name__ == "__main__":
    unittest.main()
