# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of Diadem randomization (randomizer/diadems.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
from randomizer import units as ru, diadems as rd  # noqa: E402
from randomizer.tests.builders import ROMFS  # noqa: E402


class TestDiadems(unittest.TestCase):
    def test_draw(self):
        counts = [0, 0, 0, 0]
        for seed in range(1, 1001):
            draws = rd.draw_diadems(seed, rd.diadem_idents(None))
            self.assertEqual(list(draws), ru.POOL + ["Ism", rd.DIADEM_BOSS])
            self.assertEqual(draws, rd.draw_diadems(seed, rd.diadem_idents(None)))
            self.assertEqual(draws["Ism"], draws["Sol"])
            for ident, ds in draws.items():
                self.assertEqual(len(ds), len(set(ds)))
                if ident == "Ism":
                    continue
                if ident == rd.DIADEM_BOSS:
                    self.assertEqual(len(ds), 3)
                    self.assertEqual(ds[0], rd.TREASURE_DIADEM + rd.DISPLAY_SUFFIX)
                    self.assertTrue(all(d.endswith(rd.DISPLAY_SUFFIX) and d[:-len(rd.DISPLAY_SUFFIX)] in rd.DIADEMS for d in ds))
                    continue
                self.assertTrue(all(d in rd.DIADEMS and d != rd.TREASURE_DIADEM for d in ds))
                if ident == "Dag":
                    self.assertEqual(len(ds), 3)
                else:
                    counts[len(ds)] += 1
        total = sum(counts)
        for n, want in enumerate(rd.DIADEM_ODDS):
            self.assertAlmostEqual(100 * counts[n] / total, want, delta=1.0)
        self.assertEqual(list(rd.draw_diadems(5, rd.diadem_idents(object())))[-3:], [ru.KASUMI_SLOT, "Ism", rd.DIADEM_BOSS])

    def test_lines(self):
        lines = rd.diadem_lines(7, {"Kai": ["SID_大地の天冠"], "Tia": [], "Bal": ["SID_魂魄の天冠[バロール]"]})
        self.assertEqual(lines[0], "randomizer: diadems: seed 7: 2 characters (0: 1, 1: 1, 2: 0, 3: 0), the treasures' Duality left "
                                   "out of the draw")
        self.assertEqual(lines[1], "randomizer: diadems:   Kai Earth, Tia -, Bal Duality")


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
        draws = rd.draw_diadems(1234, rd.diadem_idents(None))
        out, n = rd.apply_diadems(data, draws)
        before, after = self.forced(data), self.forced(out)
        self.assertEqual(list(before), list(after))
        changed = 0
        for key, (ident, skills) in before.items():
            new = after[key][1]
            if ident in draws:
                own = rd.DIADEM_ARTIFACTS.get(ident, [])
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
        out, n = rd.apply_growth_diadems(data)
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
        out, keys = rd.apply_skill_diadems(data)
        self.assertEqual(len(keys), 11)
        # remade under another suffix, the game's own three display-only variants come out as they are
        out2, _ = rd.apply_skill_diadems(data, "[テスト]")
        b = gb.GameDataBin(out2)
        t = b.table("スキル")
        recs = {b.key(r): b.record(t, r) for r in t.records()}
        for x in ("魂魄", "使徒", "献身"):
            a, c = recs["SID_%sの天冠[バロール]" % x], recs["SID_%sの天冠[テスト]" % x]
            self.assertEqual({k: v for k, v in a.items() if k != "$key"}, {k: v for k, v in c.items() if k != "$key"}, x)
        b1 = gb.GameDataBin(out)
        names = {b1.key(r) for r in b1.table("スキル").records()}
        self.assertTrue(all(d + rd.DISPLAY_SUFFIX in names for d in rd.DIADEMS))


if __name__ == "__main__":
    unittest.main()
