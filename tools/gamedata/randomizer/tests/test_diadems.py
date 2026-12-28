"""Tests of the Diadems (randomizer/diadems.py)."""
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
            treasure = rd.draw_treasure(seed)
            draws = rd.draw_diadems(seed, rd.POOL, treasure)
            self.assertEqual(list(draws), ru.POOL + ["Ism", rd.DIADEM_BOSS])
            self.assertEqual(draws, rd.draw_diadems(seed, rd.POOL, treasure))
            self.assertEqual(draws["Ism"], draws["Sol"])

            for ident, ds in draws.items():
                self.assertEqual(len(ds), len(set(ds)))
                if ident == "Ism":
                    continue
                if ident == rd.DIADEM_BOSS:
                    self.assertEqual(len(ds), 3)
                    self.assertEqual(ds[0], treasure + rd.DISPLAY_SUFFIX)
                    self.assertTrue(all(d.endswith(rd.DISPLAY_SUFFIX) and d[:-len(rd.DISPLAY_SUFFIX)] in rd.DIADEMS for d in ds))
                    continue
                self.assertTrue(all(d in rd.DIADEMS and d != treasure for d in ds))
                if ident == "Dag":
                    self.assertEqual(len(ds), 3)
                else:
                    counts[len(ds)] += 1

        total = sum(counts)
        for n, want in enumerate(rd.DIADEM_ODDS):
            self.assertAlmostEqual(100 * counts[n] / total, want, delta=1.0)
        self.assertEqual(list(rd.draw_diadems(5, rd.POOL, rd.draw_treasure(5)))[-3:],
                         ["Kon", "Ism", rd.DIADEM_BOSS])

    def test_extra(self):
        treasure = rd.draw_treasure(5)
        draws, more = rd.draw_diadems(5, rd.POOL, treasure), rd.draw_diadems(5, rd.POOL, treasure, ["Ksm", "Kas"])
        self.assertEqual(list(more)[-2:], ["Ksm", "Kas"])
        self.assertEqual({k: more[k] for k in draws}, draws)   # nobody else's change

    def test_treasure(self):
        counts = {}
        for seed in range(1, 14001):
            d = rd.draw_treasure(seed)
            counts[d] = counts.get(d, 0) + 1
        self.assertEqual(set(counts), set(rd.DIADEMS))   # Duality too
        self.assertTrue(all(abs(n - 1000) < 100 for n in counts.values()), counts)
        self.assertEqual(rd.treasure_key(rd.VANILLA_TREASURE), rd.VANILLA_TREASURE)
        self.assertEqual(rd.treasure_key("SID_大地の天冠"), "SID_大地の天冠" + rd.TREASURE_SUFFIX)   # [Diadem of the Earth]

        # >> when it is Duality, the characters draw from the other 13 <<
        seed = next(s for s in range(1, 1000) if rd.draw_treasure(s) == rd.VANILLA_TREASURE)
        draws = rd.draw_diadems(seed, rd.POOL, rd.VANILLA_TREASURE)
        self.assertFalse(any(rd.VANILLA_TREASURE in ds for ident, ds in draws.items() if ident != rd.DIADEM_BOSS))

    def test_lines(self):
        lines = rd.diadem_lines(7, {"Kai": ["SID_大地の天冠"], "Tia": [], "Bal": ["SID_魂魄の天冠[バロール]"]}, rd.VANILLA_TREASURE)   # [Diadem of the Earth], [Diadem of Duality, Balor]
        self.assertEqual(lines[0], "randomizer: diadems: seed 7: 2 characters (0: 1, 1: 1, 2: 0, 3: 0), the treasures' Duality left "
                                   "out of the draw")
        self.assertEqual(lines[1], "randomizer: diadems:   Kai Earth, Tia -, Bal Duality")


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestDiademsInGame(unittest.TestCase):
    @staticmethod
    def forced(data):
        b = gb.GameDataBin(data)
        t = next(iter(b.tables()))
        f_ident, f_forced = t.field("識別子").off, t.field("強制スキル").off   # [identifier], [forced abilities]
        out = {}
        for rec in t.records():
            word, arr = b.u32(rec + f_forced), b.ptr(rec + f_forced + 8)
            out[b.key(rec)] = (b.string(rec + f_ident), [] if arr is None else [b.string(arr + 16 * i) for i in range(word & 0xFFFF)])
        return out

    def test_person(self):
        with open(os.path.join(ROMFS, "GameData", "Person.bin"), "rb") as fh:
            data = fh.read()
        draws = rd.draw_diadems(1234, rd.POOL, rd.VANILLA_TREASURE)
        out, n = rd.apply_diadems(data, draws, rd.VANILLA_TREASURE)
        before, after = self.forced(data), self.forced(out)
        self.assertEqual(list(before), list(after))
        changed = 0

        for key, (ident, skills) in before.items():
            new = after[key][1]
            if ident in draws:
                own = rd.DIADEM_ARTIFACTS.get(ident, [])
                self.assertEqual([s for s in new if "の天冠" in s and s not in own], draws[ident], key)   # [Diadem of]
                self.assertEqual([s for s in new if "の天冠" not in s or s in own], [s for s in skills if "の天冠" not in s or s in own], key)
                changed += new != skills
            else:
                self.assertEqual(new, skills, key)   # the beasts and the generic units keep theirs
        self.assertEqual(n, changed)
        self.assertGreater(n, 200)

        # >> every other field stays <<
        b0, b1 = gb.GameDataBin(data), gb.GameDataBin(out)
        t0, t1 = next(iter(b0.tables())), next(iter(b1.tables()))
        for r0, r1 in zip(t0.records(), t1.records()):
            a, c = b0.record(t0, r0), b1.record(t1, r1)
            a.pop("強制スキル", None), c.pop("強制スキル", None)
            self.assertEqual({k: v for k, v in a.items() if not isinstance(v, list) or not v or not isinstance(v[0], str) or
                              not all(len(x) == 32 for x in v)},
                             {k: v for k, v in c.items() if not isinstance(v, list) or not v or not isinstance(v[0], str) or
                              not all(len(x) == 32 for x in v)}, b0.key(r0))

    def test_person_treasure(self):
        """With another treasure, the lords' working artifact copies become it, once, where the first was."""
        with open(os.path.join(ROMFS, "GameData", "Person.bin"), "rb") as fh:
            data = fh.read()
        treasure = "SID_大地の天冠"   # [Diadem of the Earth]
        tkey = rd.treasure_key(treasure)
        draws = rd.draw_diadems(1234, rd.POOL, treasure)
        before, after = self.forced(data), self.forced(rd.apply_diadems(data, draws, treasure)[0])
        same = self.forced(rd.apply_diadems(data, draws, rd.VANILLA_TREASURE)[0])
        holders = 0

        for key, (ident, skills) in before.items():
            new, old = after[key][1], same[key][1]
            if any(s in rd.ARTIFACT_WORKING for s in old):
                holders += 1
                at = next(i for i, s in enumerate(old) if s in rd.ARTIFACT_WORKING)
                want = [s for s in old if s not in rd.ARTIFACT_WORKING]
                self.assertEqual(new, want[:at] + [tkey] + want[at:], key)
            else:
                self.assertEqual(new, old, key)
            self.assertFalse(any(d == treasure for d in new), key)   # nobody draws the treasures' own
        self.assertGreater(holders, 30)   # the story records of Cai, Theodora, Bertrand and Orchel

    def test_item(self):
        with open(os.path.join(ROMFS, "GameData", "Item.bin"), "rb") as fh:
            data = fh.read()
        self.assertEqual(rd.apply_item_diadems(data, rd.VANILLA_TREASURE), (data, 0))
        out, n = rd.apply_item_diadems(data, "SID_勇気の天冠")   # [Diadem of Valor]
        self.assertEqual(n, 96)
        b0, b1 = gb.GameDataBin(data), gb.GameDataBin(out)
        t0, t1 = b0.table("アイテム"), b1.table("アイテム")   # [item]
        relics = 0

        for r0, r1 in zip(t0.records(), t1.records()):
            a, c = b0.record(t0, r0), b1.record(t1, r1)
            if rd.RELIC_SKILL in (a.get("装備スキル") or []):
                relics += 1
                self.assertEqual(c["装備スキル"], [rd.treasure_key("SID_勇気の天冠") if s == rd.VANILLA_TREASURE else s   # [equipped abilities]
                                                for s in a["装備スキル"]], a["$key"])
            else:
                self.assertEqual(a, c, a["$key"])
        self.assertEqual(relics, 96)

    def test_skill_treasure(self):
        with open(os.path.join(ROMFS, "GameData", "Skill.bin"), "rb") as fh:
            data, _ = rd.apply_skill_diadems(fh.read())
        self.assertEqual(rd.apply_skill_treasure(data, rd.VANILLA_TREASURE), (data, 0, 0))

        def lists(b, r, name, t):
            """A list field; a 無効スキル [switched off by] group is a list of keys itself."""
            f = t.field(name).off
            word, arr = b.u32(r + f), b.ptr(r + f + 8)
            items = [] if arr is None else [arr + (word >> 16) * i for i in range(word & 0xFFFF)]
            if name != "無効スキル":
                return [b.string(x) for x in items]
            return [[b.string(b.ptr(x + 8) + 16 * j) for j in range(b.u32(x) & 0xFFFF)] for x in items]

        def records(d):
            b = gb.GameDataBin(d)
            t = b.table("スキル")
            out = {}
            for r in t.records():
                rec = {k: v for k, v in b.record(t, r).items() if not (isinstance(v, list) and v and all(len(x) == 32 for x in v))}
                rec.update({n: lists(b, r, n, t) for n in ("無効スキル", "付与効果スキル", "同時習得スキル")})   # [switched off by], [granted effects], [learnt together]
                out[b.key(r)] = rec
            return out

        before = records(data)
        # >> an effect of these is switched off on enemies <<
        blocked = {"SID_大地の天冠", "SID_勝者の天冠", "SID_勇気の天冠", "SID_束縛の天冠", "SID_無明の天冠", "SID_賢者の天冠"}   # [Earth], [Victor], [Valor], [Fetters], [Fanatic], [Sagacity]
        for treasure in rd.DIADEMS[1:]:
            out, added, triggers = rd.apply_skill_treasure(data, treasure)
            tkey = rd.treasure_key(treasure)
            after = records(out)
            self.assertEqual(triggers, 3, treasure)
            self.assertEqual(added, 2 if treasure in blocked else 1, treasure)
            self.assertEqual(list(after)[:len(before)], list(before))

            for key, rec in before.items():
                if key in rd.ARTIFACT_TRIGGERS:
                    self.assertEqual(after[key], dict(rec, 同時習得スキル=[tkey]), key)
                else:
                    self.assertEqual(after[key], rec, key)   # the other vanilla records stay

            base, own = before[treasure], after[tkey]
            effect = base["付与効果スキル"]
            want = dict(base, **{"$key": tkey, "表示アイコン": rd.DISPLAY_ICON + treasure})   # [icon]
            if treasure in blocked:
                [part] = effect
                want["付与効果スキル"] = [part + rd.TREASURE_SUFFIX]
                self.assertEqual(before[part]["無効スキル"], [[rd.ENEMY_BLOCK]])
                self.assertEqual(after[part + rd.TREASURE_SUFFIX], dict(before[part], **{"$key": part + rd.TREASURE_SUFFIX,
                                                                                          "無効スキル": []}))
            self.assertEqual(own, want, treasure)

    def test_growth(self):
        with open(os.path.join(ROMFS, "GameData", "Growth.bin"), "rb") as fh:
            data = fh.read()
        out, n = rd.apply_growth_diadems(data)
        self.assertEqual(n, 1)   # the enemy Orchel's Apostle; Theodora's artifact Duality stays
        g0, g1 = gb.GameDataBin(data), gb.GameDataBin(out)
        for t0, t1 in zip(g0.tables(), g1.tables()):
            rows0 = {g: [g0.record(t0, r) for r in rs] for g, rs in t0.groups}
            rows1 = {g: [g1.record(t1, r) for r in rs] for g, rs in t1.groups}
            if t0.name != "技能習得":
                self.assertEqual(rows0, rows1)
                continue
            for g in rows0:
                self.assertEqual([r for r in rows0[g] if "の天冠" not in (r["スキル"] or "") or r["スキル"] == "SID_魂魄の天冠[セオドラ]"],   # [Theodora]
                                 rows1[g], g)

    def test_skill(self):
        with open(os.path.join(ROMFS, "GameData", "Skill.bin"), "rb") as fh:
            data = fh.read()
        out, keys = rd.apply_skill_diadems(data)
        self.assertEqual(len(keys), 11)

        # >> made again with another suffix, the game's own three display copies come out the same <<
        out2, _ = rd.apply_skill_diadems(data, "[テスト]")   # [test]
        b = gb.GameDataBin(out2)
        t = b.table("スキル")
        recs = {b.key(r): b.record(t, r) for r in t.records()}
        for x in ("魂魄", "使徒", "献身"):   # [Duality], [Apostle], [Constancy]
            a, c = recs["SID_%sの天冠[バロール]" % x], recs["SID_%sの天冠[テスト]" % x]
            self.assertEqual({k: v for k, v in a.items() if k != "$key"}, {k: v for k, v in c.items() if k != "$key"}, x)

        b1 = gb.GameDataBin(out)
        names = {b1.key(r) for r in b1.table("スキル").records()}
        self.assertTrue(all(d + rd.DISPLAY_SUFFIX in names for d in rd.DIADEMS))


if __name__ == "__main__":
    unittest.main()
