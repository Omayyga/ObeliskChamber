"""Tests of the combat arts (randomizer/arts.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
import gamedata_edit as ge  # noqa: E402
from randomizer import arts as ra, classes as rc, units as ru  # noqa: E402
from randomizer.place import add_person, addAll, places  # noqa: E402
from randomizer.tests.builders import ROMFS  # noqa: E402

H = gb.HEADER


def sid(name):
    return "SID_" + name


class TestArts(unittest.TestCase):
    # >> like most lists: a sword and a bow at D, C, B and A; then two support units, Lend Strength and Swap, and a third <<
    ROWS = [(0, 3, sid("剛撃")), (0, 5, sid("ぶった斬り")), (0, 7, sid("空割り")), (0, 9, sid("風薙ぎ")),   # [Wrath Strike], [Chop], [Skysplit], [Windsweep]
            (3, 3, sid("曲射")), (3, 5, sid("離脱射撃")), (3, 7, sid("全力一射")), (3, 9, sid("精霊弓")),   # [Curved Shot], [Breakaway Shot], [Mighty Shot], [Spirit Bow]
            (12, 5, sid("攻勢指揮")), (12, 7, sid("入れ替え")), (12, 9, sid("攻勢指揮＋")), (12, 11, sid("攻勢指揮＋＋")),   # [Lend Strength], [Swap], [Lend Strength+], [Lend Strength++]
            (12, 11, sid("守護騎士の教え"))]   # [Teach Guardian]

    def test_catalogue(self):
        names = [a.name for a in ra.CATALOGUE]
        self.assertEqual(len(names), 131)
        self.assertEqual(len(names), len(set(names)))
        for kind in range(5):
            for tier in (ra.LOW, ra.HIGH):
                self.assertGreaterEqual(len(ra.weapon_pool(kind, tier)), 9, (kind, tier))
        self.assertFalse(any("秘伝" in n for n in names))   # [Hidden]
        self.assertEqual(len(ra.POOL), 6 + len(ra.SINGLE_ARTS))
        self.assertEqual(sum(p.foot for p in ra.POOL), len(ra.FOOT_ARTS))

    def test_permutation(self):
        for mode in ra.MODES:
            for seed in range(50):
                for kind in range(5):
                    tier = None if mode == "full" else seed % 2
                    pool, out = ra.permutation(seed, "LID_x", kind, tier)
                    self.assertEqual(sorted(a.name for a in pool), sorted(a.name for a in out))   # one to one
        self.assertNotEqual([ra.permutation(s, "LID_a", 0, 0)[1] for s in range(10)],
                            [ra.permutation(s, "LID_b", 0, 0)[1] for s in range(10)])

    def test_list_rules(self):
        for mode in ra.MODES:
            for seed in range(300):
                for foot in (False, True):
                    out = ra.draw_list(seed, mode, "LID_テスト", self.ROWS, foot)   # [test]
                    weapons = [s for s in out if ra.art_by_sid(s)]
                    self.assertEqual(len(weapons), len(set(weapons)))

                    for (kind, rank, old), s in zip(self.ROWS[:8], out[:8]):
                        a, b = ra.art_by_sid(old), ra.art_by_sid(s)
                        self.assertEqual(b.kind, a.kind)
                        if mode == "shuffle":
                            self.assertEqual(b.tier, a.tier)

                    self.assertIsNone(out[12])   # the third unit goes
                    sup = [s for s in out[8:] if s]
                    units = {ra.unit_key(s) for s in sup}
                    self.assertEqual(len(units), 2, (seed, sup))
                    if not foot:
                        self.assertFalse(any(s[4:] in ra.FOOT_ARTS for s in sup))

                    chain = [s for s in (out[8], out[10], out[11]) if s]
                    if ra.unit_key(out[8]) in dict(ra.LEND_STATS):   # a Lend art keeps the vanilla levels
                        self.assertEqual([ra._LEND_OF[s][1] for s in chain], [0, 1, 2])
                    else:   # a single art takes the unit's first row
                        self.assertEqual(chain, [out[8]])
                    self.assertIsNotNone(out[9])

        # >> a pinned unit stays, and nothing else draws it <<
        for seed in range(200):
            out = ra.draw_list(seed, "full", "LID_テスト", self.ROWS, True, {"攻勢指揮"})
            self.assertEqual([out[8], out[10], out[11]], [r[2] for r in (self.ROWS[8], self.ROWS[10], self.ROWS[11])])
            self.assertNotIn(out[9], [sid("攻勢指揮"), sid("攻勢指揮＋"), sid("攻勢指揮＋＋")])

    def test_new_list(self):
        rows = [(kind, rank, None) for kind, rank in ra.NEW_LIST_RANKS]
        for mode in ra.MODES:
            for seed in range(100):
                out = ra.draw_list(seed, mode, "LID_戦技_X", rows, False)
                self.assertEqual(len(set(out)), len(out))
                for (kind, rank, _), s in zip(rows, out):
                    a = ra.art_by_sid(s)
                    self.assertEqual(a.kind, kind)
                    if mode == "shuffle":
                        self.assertEqual(a.tier, ra.LOW if rank <= ra.LOW_RANK_MAX else ra.HIGH)

    def test_forced(self):
        forced = [sid("剛撃"), sid("熱狂の歌"), sid("大剛撃"), sid("曲射")]   # [Wrath Strike], [Song of Passion], [Furious Strike], [Curved Shot]
        for seed in range(300):
            want, out = ra.draw_forced(seed, "PID_x", forced, None)
            self.assertIsNone(want)
            self.assertEqual(out[1], forced[1])   # not a weapon art: stays
            for old, new in zip(forced, out):
                if ra.art_by_sid(old):
                    a, c = ra.art_by_sid(old), ra.art_by_sid(new)
                    self.assertEqual((c.kind, c.tier), (a.kind, a.tier))

            want, out = ra.draw_forced(seed, "PID_x", forced, [1, 4])
            self.assertIn(want, (1, 4))
            arts = [ra.art_by_sid(s) for s in out if ra.art_by_sid(s)]
            self.assertTrue(all(a.kind == want for a in arts))
            self.assertEqual([a.tier for a in arts], [ra.LOW, ra.HIGH, ra.LOW])
            self.assertEqual(len({a.name for a in arts}), 3)


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestArtsInGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def read(*p):
            with open(os.path.join(ROMFS, "GameData", *p), "rb") as fh:
                return fh.read()
        cls.read = staticmethod(read)
        cls.growth, cls.person, cls.job, cls.item, cls.skill = (read(n) for n in ("Growth.bin", "Person.bin", "Job.bin", "Item.bin",
                                                                                   "Skill.bin"))

    @staticmethod
    def lists(data):
        b = gb.GameDataBin(data)
        t = b.table("技能習得")   # [skill learning]
        f = {n: t.field(n).off for n in ("レベル", "技能タイプ", "技能レベル", "スキル")}   # [level], [skill type], [skill level], [ability]
        return {name: [(b.d[H + r + f["レベル"]], b.d[H + r + f["技能タイプ"]], b.d[H + r + f["技能レベル"]], b.string(r + f["スキル"]))
                       for r in recs] for name, recs in t.groups}

    @staticmethod
    def records(data):
        b = gb.GameDataBin(data)
        t = b.table("個人")   # [person]
        return {b.key(rec): b.record(t, rec) for rec in t.records()}

    def test_catalogue_matches_the_files(self):
        b = gb.GameDataBin(self.skill)
        t = b.table("スキル")
        kinds = {"SID_剣": 0, "SID_槍": 1, "SID_斧": 2, "SID_弓": 3, "SID_格闘": 4}   # [Swords], [Spears], [Axes], [Bows], [Fists]
        recs = {b.key(r): r for r in t.records()}
        f_kind, f_need = t.field("種類").off, t.field("必要スキル").off   # [kind], [ability it needs]
        for a in ra.CATALOGUE:
            r = recs[a.sid]
            self.assertEqual(b.d[H + r + f_kind], 2, a.name)
            arr = b.ptr(r + f_need + 8)   # its first alternative
            inner = b.ptr(arr + 8)
            need = [b.string(inner + 16 * i) for i in range(b.u32(arr) & 0xFFFF)]
            self.assertEqual(kinds[need[0]], a.kind, a.name)

        for p in ra.POOL:
            for n in p.names:
                self.assertEqual(b.d[H + recs["SID_" + n] + f_kind], 2, n)

        # >> a weapon row teaches a weapon art, any other art row a support art; the hidden arts are neither <<
        for name, rows in self.lists(self.growth).items():
            for lv, kind, rank, s in rows:
                if s in recs and b.d[H + recs[s] + f_kind] == 2 and "秘伝" not in s and s != "SID_情動の呪歌":   # [Hidden], [Song of Feeling]
                    if kind <= 4 and rank:
                        self.assertIsNotNone(ra.art_by_sid(s), (name, s))
                        self.assertEqual(ra.art_by_sid(s).kind, kind, (name, s))
                    else:
                        self.assertIn(s, ra._SUPPORT_SIDS, (name, s))

    def check(self, seed, mode, classes, extra):
        person, plines, plan = ra.apply_person(self.person, seed, mode, self.job, self.item, classes, extra)
        growth, glines = ra.apply_growth(self.growth, seed, mode, plan)
        before, after = self.lists(self.growth), self.lists(growth)
        self.assertEqual(list(after)[:len(before)], list(before))
        self.assertEqual(list(after)[len(before):], [ra.new_list_name(i) for i in ra.new_list_idents(extra)])

        for name, rows in after.items():
            old = before.get(name)
            if old is None:
                self.assertEqual([(r[1], r[2]) for r in rows], ra.NEW_LIST_RANKS)
                continue
            self.assertEqual([r for r in rows if not ra.is_art_row(r[3])], [r for r in old if not ra.is_art_row(r[3])], name)

            ow = [r for r in old if ra.art_by_sid(r[3])]
            nw = [r for r in rows if ra.art_by_sid(r[3])]
            self.assertEqual([r[:3] for r in nw], [r[:3] for r in ow], name)
            self.assertEqual(len({r[3] for r in nw}), len(nw), name)
            for a, c in zip(ow, nw):
                if mode == "shuffle":
                    self.assertEqual(ra.art_by_sid(c[3]).tier, ra.art_by_sid(a[3]).tier, name)

            units = {ra.unit_key(r[3]) for r in rows if r[3] in ra._SUPPORT_SIDS}
            self.assertLessEqual(len(units), ra.SUPPORT_MAX, name)
            if not plan.foot_of(name):
                drawn = [r[3] for r in rows if r[3] in ra._SUPPORT_SIDS and r not in old]
                self.assertFalse(any(s[4:] in ra.FOOT_ARTS for s in drawn), name)

        # >> Person.bin: the new lists are named, forced arts keep their tier, excluded arts follow their rows <<
        # >> a reclassed record's forced arts are all of one weapon type <<
        recs0, recs1 = self.records(self.person), self.records(person)
        self.assertEqual(list(recs0), list(recs1))
        new_idents = set(ra.new_list_idents(extra))
        keys = ra.reclassed()

        for key, x in recs1.items():
            x0 = recs0[key]
            ident = x.get("識別子")   # [identifier]
            lists0 = x0.get("技能習得", [])   # [skill learning]
            if ident in new_idents:
                self.assertEqual(x.get("技能習得"), lists0 + [ra.new_list_name(ident)], key)
            else:
                self.assertEqual(x.get("技能習得", []), lists0, key)

            f0, f1 = x0.get("強制戦技", []), x.get("強制戦技", [])   # [forced arts]
            self.assertEqual(len(f0), len(f1), key)
            kinds = {ra.art_by_sid(s).kind for s in f1 if ra.art_by_sid(s)}
            for a, c in zip(f0, f1):
                if not ra.art_by_sid(a) or key.startswith(ra.DUEL_PREFIX):
                    self.assertEqual(a, c, key)
                    continue
                self.assertEqual(ra.art_by_sid(c).tier, ra.art_by_sid(a).tier, key)
                if not (classes and (ident or key) in keys):
                    self.assertEqual(ra.art_by_sid(c).kind, ra.art_by_sid(a).kind, key)
            if classes and (ident or key) in keys:
                self.assertLessEqual(len(kinds), 1, key)

            e0, e1 = x0.get("除外戦技", []), x.get("除外戦技", [])   # [excluded arts]
            own = next((l for l in lists0 if l not in ra.GENERIC_LISTS), None)
            for a, c in zip(e0, e1):
                if ra.art_by_sid(a) and own in before:
                    w0 = [r[3] for r in before[own] if ra.art_by_sid(r[3])]
                    w1 = [r[3] for r in after[own] if ra.art_by_sid(r[3])]
                    if a in w0:
                        self.assertEqual(w1[w0.index(a)], c, key)   # what the excluded art's row teaches now
                    else:
                        self.assertNotIn(c, w1, key)
                elif not ra.art_by_sid(a):
                    self.assertEqual(a, c, key)

            for f in [k for k in x0 if k not in ("技能習得", "強制戦技", "除外戦技")]:
                if not (isinstance(x0[f], list) and x0[f] and all(len(str(v)) == 32 for v in x0[f])):
                    self.assertEqual(x0[f], x.get(f), (key, f))
        return plines + glines

    def test_shuffle(self):
        self.check(777, "shuffle", False, ())

    def test_full_classes_extra(self):
        self.person = addAll(add_person, self.person, places(None))   # with a slot outside the pool
        self.check(42, "full", True, ["Kas"])

    def test_forced_kinds_on_the_maps(self):
        # >> with the classes on, every such boss carries a weapon for its forced arts <<
        jobs, weapons = rc.Jobs(self.job), rc.Weapons(self.item)
        for seed in (5, 99):
            edited, _, records = rc.apply_person(self.person, seed, jobs, weapons)
            want = ra.forced_kinds(edited, seed, self.job, self.item)
            self.assertGreater(len(want), 20)

            person, _, _ = ra.apply_person(edited, seed, "shuffle", self.job, self.item, True)
            for pid, x in self.records(person).items():
                if pid in want:
                    self.assertEqual({ra.art_by_sid(s).kind for s in x["強制戦技"] if ra.art_by_sid(s)}, {want[pid]}, pid)

            root = os.path.join(ROMFS, "GameData", "Dispos")
            seen = 0
            for name in sorted(os.listdir(root)):
                out, _ = rc.apply_dispos(self.read("Dispos", name), seed, records, jobs, weapons, name, want)
                b = gb.parse(out)
                t = next((t for t in b.tables() if t.name == "配置"), None) if b else None   # [placement]
                if t is None:
                    continue

                fp, fi = t.field("個人").off, [t.field(n).off for n in rc.F_CARRY]   # [person]
                for r in t.records():
                    pid = b.string(r + fp)
                    if pid in want:
                        seen += 1
                        carried = [weapons.by_key[k].kind for k in (b.string(r + o) for o in fi) if k in weapons.by_key]
                        self.assertIn(want[pid], carried, (name, pid))
            self.assertGreater(seen, 30)

    def test_round_trip(self):
        person, _, plan = ra.apply_person(self.person, 3, "full", self.job, self.item, True)
        growth, _ = ra.apply_growth(self.growth, 3, "full", plan)
        for data in (person, growth):
            self.assertEqual(ge.Editor(data).build(), data)


if __name__ == "__main__":
    unittest.main()
