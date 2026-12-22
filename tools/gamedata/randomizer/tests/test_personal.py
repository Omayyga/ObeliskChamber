# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of personal skill randomization (randomizer/personal.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
import gamedata_edit as ge  # noqa: E402
from randomizer import classes as rc, personal as rp, spells  # noqa: E402
from randomizer.tests.builders import ROMFS  # noqa: E402

H = gb.HEADER


class FakeLine:
    def __init__(self, used=(), keys=(), mounted=False):
        self.used, self.keys, self.mounted = set(used), list(keys), mounted


class TestPersonal(unittest.TestCase):
    def item(self, key):
        return next(i for i in rp.ITEMS if i.personal[0] == key)

    def test_catalogue(self):
        self.assertEqual(len(rp.ITEMS), 85)
        self.assertEqual(len(rp.SINGLE_ITEMS), 17)
        keys = [i.personal[0] for i in rp.ITEMS]
        self.assertEqual(len(keys), len(set(keys)))
        for k in rp.FORCED_PERSONAL[2:] + ["SID_救世の光", "SID_毒攻撃", "SID_[e]生命力", "SID_水渡り", "SID_守護結界"]:
            self.assertNotIn(k, keys)
        for o in rp.LORDS:
            self.assertEqual(next(i for i in rp.ITEMS if i.owner == o).follow, [], o)

    def test_meets(self):
        axe, bow_arts, chariot = self.item("SID_暴れ斧"), self.item("SID_狙い撃ち"), self.item("SID_車上の戦闘術")
        heavy, brio = self.item(rp.HEAVYWEIGHT), self.item("SID_活発")
        self.assertTrue(rp.meets(axe, FakeLine(used=[2]), rp.FIT_CLASS))
        self.assertFalse(rp.meets(axe, FakeLine(used=[0, 1]), rp.FIT_CLASS))
        self.assertTrue(rp.meets(axe, FakeLine(used=[0, 1]), rp.FIT_RANDOM))
        self.assertTrue(rp.meets(bow_arts, FakeLine(used=[3]), rp.FIT_CLASS))     # combat arts: any line
        self.assertTrue(rp.meets(chariot, FakeLine(keys=["JID_戦車兵"]), rp.FIT_CLASS))
        self.assertFalse(rp.meets(chariot, FakeLine(used=[9]), rp.FIT_CLASS))
        self.assertTrue(rp.meets(brio, FakeLine(), rp.FIT_CLASS))
        for fit in (rp.FIT_RANDOM, rp.FIT_CLASS):                                   # Heavyweight Class: never on a mounted line
            self.assertFalse(rp.meets(heavy, FakeLine(mounted=True), fit))
            self.assertTrue(rp.meets(heavy, FakeLine(), fit))
        magic = self.item("SID_朱き魔力")
        self.assertTrue(rp.meets(magic, FakeLine(used=[6]), rp.FIT_CLASS))
        self.assertFalse(rp.meets(self.item("SID_淑光"), FakeLine(used=[5]), rp.FIT_CLASS))   # healing needs white magic

    def test_shuffle(self):
        idents = [o for o in dict.fromkeys(i.owner for i in rp.ITEMS if i.owner)] + ["X%d" % n for n in range(30)]
        for seed in range(30):
            draws, extra, repeats = rp.draw(seed, rp.SHUFFLE, rp.FIT_RANDOM, {i: FakeLine() for i in idents}, FakeLine())
            self.assertEqual(list(draws), idents)
            got = [id(it) for it in draws.values()]
            self.assertEqual(len(set(got)), len(rp.ITEMS))                          # every item dealt once ...
            self.assertEqual(repeats, len(idents) - len(rp.ITEMS))                  # ... then repeats
            self.assertTrue(all(it.owner != i for i, it in draws.items()))
            self.assertIn(extra, rp.SINGLE_ITEMS)
            self.assertEqual(draws, rp.draw(seed, rp.SHUFFLE, rp.FIT_RANDOM, {i: FakeLine() for i in idents}, FakeLine())[0])

    def test_random_and_fit(self):
        lines = {"A": FakeLine(used=[0]), "B": FakeLine(mounted=True)}
        for seed in range(200):
            draws, extra, _ = rp.draw(seed, rp.RANDOM, rp.FIT_CLASS, lines, FakeLine(used=[0]))
            self.assertTrue(rp.meets(draws["A"], lines["A"], rp.FIT_CLASS))
            self.assertNotEqual(draws["B"].personal[0], rp.HEAVYWEIGHT)
            self.assertTrue(rp.meets(extra, FakeLine(used=[0]), rp.FIT_CLASS))

    def test_modes(self):
        self.assertEqual([rp.mode_of(m) for m in rp.MODES], [0, 1, 2])
        self.assertEqual([rp.fit_of(m) for m in rp.FITS], [0, 1])


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestPersonalInGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def read(name):
            with open(os.path.join(ROMFS, "GameData", name), "rb") as fh:
                return fh.read()
        cls.read = staticmethod(read)
        cls.person, cls.growth, cls.job, cls.skill = read("Person.bin"), read("Growth.bin"), read("Job.bin"), read("Skill.bin")

    def test_catalogue_matches_the_files(self):
        s = gb.GameDataBin(self.skill)
        st = s.table("スキル")
        kind = {s.key(r): s.d[H + r + st.field("種類").off] for r in st.records()}
        for it in rp.ITEMS:
            for k in it.personal:
                self.assertEqual(kind[k], 10 if it.owner else 1, k)
            for _, k in it.follow:
                self.assertEqual(kind[k], 1, k)
        # every personal skill (種類 10) a drawing character learns or carries is in a kit, but the ones left out
        p = gb.GameDataBin(self.person)
        t = p.table("個人")
        g = gb.GameDataBin(self.growth)
        gt = g.table("技能習得")
        rows = {n: [g.string(r + gt.field("スキル").off) for r in rs] for n, rs in gt.groups}
        idents = set(rp.personal_idents(False))
        seen = set()
        for r in t.records():
            if p.string(r + t.field("識別子").off) not in idents:
                continue
            for x in rp._array(p, r + t.field("技能習得").off):
                if x not in spells.GENERIC_LISTS:
                    seen |= {k for k in rows.get(x, []) if kind.get(k) == 10}
            seen |= {k for k in rp._array(p, r + t.field("強制スキル").off) if kind.get(k) == 10}
        kits = {k for it in rp.ITEMS if it.owner for k in it.personal}
        self.assertEqual(seen - kits, set(rp.FORCED_PERSONAL[2:]))
        self.assertEqual(kits - seen, set())

    def lists(self, data):
        b = gb.GameDataBin(data)
        t = b.table("個人")
        fi, fl, ff = t.field("識別子").off, t.field("技能習得").off, t.field("強制スキル").off
        return {b.key(r): (b.string(r + fi), rp._array(b, r + fl), rp._array(b, r + ff)) for r in t.records()}

    def test_files(self):
        for mode, fit, classes in ((rp.SHUFFLE, rp.FIT_CLASS, True), (rp.RANDOM, rp.FIT_RANDOM, False)):
            person, lines, plan = rp.apply_person(self.person, 42, mode, fit, self.job, classes)
            self.assertEqual(ge.Editor(person).build(), person)
            growth, line = rp.apply_growth(self.growth, plan)
            self.assertEqual(ge.Editor(growth).build(), growth)
            self.assertIn("114 new lists", line)
            before, after = self.lists(self.person), self.lists(person)
            idents = set(rp.personal_idents(False))
            for pid, (ident, ls, forced) in before.items():
                ls1, forced1 = after[pid][1], after[pid][2]
                if ident in idents or ident == rp.ESHMEL:
                    if None not in ls:
                        self.assertEqual(ls1, ls + [rp.new_list_name(ident)], pid)
                        self.assertEqual(forced1, [x for x in forced if x not in rp.FORCED_PERSONAL], pid)
                elif ls1 != ls:      # a stand-in naming a list of one character alone gets its new list
                    self.assertEqual(len(ls1), len(ls) + 1, pid)
                    self.assertTrue(ls1[-1].startswith(rp.NEW_LIST_PREFIX), pid)
                    self.assertEqual(forced1, forced, pid)
                else:
                    self.assertEqual(forced1, forced, pid)
            # Growth.bin: the cleared lists lost exactly their kit rows; the new lists teach their items; everything else stays
            g0, g1 = gb.GameDataBin(self.growth), gb.GameDataBin(growth)
            t0, t1 = g0.table("技能習得"), g1.table("技能習得")
            rows0 = {n: [g0.record(t0, r) for r in rs] for n, rs in t0.groups}
            rows1 = {n: [g1.record(t1, r) for r in rs] for n, rs in t1.groups}
            for n, rs in rows0.items():
                want = [r for r in rs if r["スキル"] not in rp.KIT_SKILLS] if n in plan.clear else rs
                self.assertEqual(rows1[n], want, n)
            for n, rows in plan.new:
                self.assertEqual([(r["レベル"], r["スキル"], r["技能タイプ"], r["技能レベル"]) for r in rows1[n]],
                                 [(lv, s, 0, 0) for lv, s in rows], n)
            for t0x, t1x in zip(g0.tables(), g1.tables()):
                if t0x.name != "技能習得":
                    self.assertEqual([g0.record(t0x, r) for r in t0x.records()], [g1.record(t1x, r) for r in t1x.records()])
            self.assertTrue(any(n == rp.new_list_name(rp.ESHMEL) for n, _ in plan.new))
            self.assertTrue(lines[0].startswith("randomizer: personal: seed 42"))

    def test_skill_copies(self):
        out, line = rp.apply_skill(self.skill)
        self.assertIn("27 copies added", line)
        self.assertEqual(ge.Editor(out).build(), out)
        b0, b1 = gb.GameDataBin(self.skill), gb.GameDataBin(out)
        t0, t1 = b0.table("スキル"), b1.table("スキル")
        def plain(rec):     # raw nested arrays (data[,]: offsets that move with the insert) left out
            return {k: v for k, v in rec.items() if not (isinstance(v, list) and v and isinstance(v[0], str) and
                                                         all(len(x) == 32 and "_" not in x for x in v))}
        r0 = {b0.key(r): plain(b0.record(t0, r)) for r in t0.records()}
        r1 = {b1.key(r): plain(b1.record(t1, r)) for r in t1.records()}
        self.assertEqual({k: v for k, v in r1.items() if k in r0}, r0)        # every vanilla skill as it was
        for k, _, _ in rp.SINGLES:
            copy = dict(r1[k + rp.PERSONAL_SUFFIX])
            self.assertEqual((copy["種類"], copy["排他習得"], copy["装備優先"]), (10, 0, 0), k)
            self.assertEqual(copy["表示アイコン"], rp.ICON_PREFIX + k)      # its original's sprite
            for f in ("$key", "種類", "排他習得", "装備優先", "表示アイコン"):
                copy.pop(f, None)
            want = {f: v for f, v in r0[k].items() if f not in ("$key", "種類", "排他習得", "装備優先", "表示アイコン")}
            self.assertEqual(copy, want, k)
            lasting = r1.get(k + rp.LASTING_SUFFIX)
            if rp.THERMAE_MARK in k:
                self.assertEqual((lasting["種類"], lasting["排他習得"], lasting["表示アイコン"]),
                                 (r0[k]["種類"], 0, rp.ICON_PREFIX + k), k)
            else:
                self.assertIsNone(lasting, k)
        # a drawn single is learnt as its personal copy; Eshmel's thermae extra as its lasting copy
        single = rp.SINGLE_ITEMS[0]
        self.assertEqual(single.rows(1), [(1, single.personal[0] + rp.PERSONAL_SUFFIX)])
        thermae = next(i for i in rp.SINGLE_ITEMS if rp.THERMAE_MARK in i.personal[0])
        self.assertEqual(thermae.extra_rows(1), [(1, thermae.personal[0] + rp.LASTING_SUFFIX)])
        self.assertEqual(single.extra_rows(1), [(1, single.personal[0])])

    def test_lords_and_fit_in_game(self):
        person, _, plan = rp.apply_person(self.person, 9, rp.SHUFFLE, rp.FIT_CLASS, self.job, True)
        new = dict(plan.new)
        for lord in rp.LORDS:
            self.assertTrue(all(lv == 0 for lv, s in new[rp.new_list_name(lord)] if lv < 20), lord)
        jobs = rc.Jobs(self.job)
        mounted = 0
        for seed in range(1, 21):
            _, _, plan = rp.apply_person(self.person, seed, rp.RANDOM, rp.FIT_RANDOM, self.job, True)
            for n, rows in plan.new:
                if rows[0][1] == rp.HEAVYWEIGHT:
                    ident = n[len(rp.NEW_LIST_PREFIX):]
                    b = gb.GameDataBin(self.person)
                    t = b.table("個人")
                    rec = next(r for r in t.records() if b.string(r + t.field("識別子").off) == ident)
                    d = rc.draw_character(seed, ident, jobs, b.d[H + rec + t.field("性別").off] == rc.FEMALE)
                    mounted += any(jobs.mount_kind(k) is not None for k in d.line.values())
        self.assertEqual(mounted, 0)


if __name__ == "__main__":
    unittest.main()
