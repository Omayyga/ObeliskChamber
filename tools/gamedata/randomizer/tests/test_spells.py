"""Tests of the spells (randomizer/spells.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
import gamedata_edit as ge  # noqa: E402
from randomizer import units as ru, spells as rs  # noqa: E402
from randomizer.place import add_person, addAll, places  # noqa: E402
from randomizer.tests.builders import ROMFS  # noqa: E402


class TestSpells(unittest.TestCase):
    def slots(self):
        sp = {s.name: s for s in rs.CATALOGUE}
        return [(False, rs.BLACK, 3, sp["ファイアー"]), (False, rs.BLACK, 5, sp["サンダー"]), (False, rs.BLACK, 7, sp["ボルガノン"]),   # [Fire], [Thunder], [Bolganone]
                (False, rs.BLACK, 9, sp["トロン"]), (False, rs.WHITE, 3, sp["ライブ"]), (False, rs.WHITE, 5, sp["リザイア"]),   # [Thoron], [Heal], [Nosferatu]
                (False, rs.WHITE, 7, sp["エンジェル"]), (True, rs.BLACK, 0, sp["スターライト"])]   # [Seraphim], [Starlight]

    def test_catalogue(self):
        names = [s.name for s in rs.CATALOGUE]
        self.assertEqual(len(names), len(set(names)))
        self.assertIn(rs.WALL, names)
        self.assertNotIn("無垢なる巨人", names)   # [Hulking Help]
        self.assertNotIn("砂嵐の大隊", names)   # [Sandstorm Battalion]
        for s in rs.EXTRA:
            self.assertIn(s.base, names)

    def test_list_rules(self):
        for mode in rs.MODES:
            for seed in range(400):
                slots = self.slots()
                for name in ("LID_テスト", "LID_テスト_敵", rs.NO_WALL_LISTS[0]):   # [test], [test, enemy]
                    out = rs.draw_list(seed, mode, name, slots)
                    bases = [s.base for s in out]
                    self.assertEqual(len(bases), len(set(bases)), (seed, name))

                    self.assertNotEqual(out[0].base, rs.WALL)   # the first black spell attacks
                    self.assertNotEqual(out[7].base, rs.WALL)   # a level row's spell comes early, so it attacks too
                    self.assertEqual(out[7].tier, rs.HIGH)
                    if name == rs.NO_WALL_LISTS[0]:
                        self.assertNotIn(rs.WALL, bases)

                    for (lv, t, rank, van), s in zip(slots, out):
                        self.assertEqual(s.type, t)
                        if mode == "shuffle" and not lv:
                            self.assertEqual(s.tier, van.tier)
                    if not name.endswith("_敵"):
                        self.assertFalse(any(s.name != s.base for s in out))

        # >> only the seed and the list's name decide the draw <<
        self.assertEqual(rs.draw_list(5, "full", "LID_a", self.slots()), rs.draw_list(5, "full", "LID_a", self.slots()))
        self.assertNotEqual([rs.draw_list(s, "full", "LID_a", self.slots()) for s in range(20)],
                            [rs.draw_list(s, "full", "LID_b", self.slots()) for s in range(20)])

    def test_items(self):
        for seed in range(300):
            out = rs.draw_items(seed, "k", ["IID_タナトス", "IID_ファイアー", "IID_鉄の剣", "IID_ライブ"], carried=True)   # [Thanatos], [Fire], [Iron Sword], [Heal]
            self.assertEqual(out[0], "IID_タナトス")
            self.assertEqual(out[2], "IID_鉄の剣")
            self.assertEqual(rs.spell_by_iid(out[1]).type, rs.BLACK)
            self.assertEqual(rs.spell_by_iid(out[3]).type, rs.WHITE)
            self.assertNotEqual(rs.spell_by_iid(out[1]).base, rs.WALL)

            forced = rs.draw_items(seed, "k", ["IID_無垢なる巨人", "IID_ファイアー"])   # [Hulking Help], [Fire]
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
        t = b.table("技能習得")   # [skill learning]
        f = {n: t.field(n).off for n in ("レベル", "技能タイプ", "技能レベル", "スキル")}   # [level], [skill type], [skill level], [ability]
        out = {}
        for name, recs in t.groups:
            out[name] = [(b.d[gb.HEADER + r + f["レベル"]], b.d[gb.HEADER + r + f["技能タイプ"]], b.d[gb.HEADER + r + f["技能レベル"]],
                          b.string(r + f["スキル"])) for r in recs]
        return out

    @staticmethod
    def records(data):
        b = gb.GameDataBin(data)
        t = b.table("個人")   # [person]
        out = {}
        for rec in t.records():
            x = b.record(t, rec)
            out[x["$key"]] = x
        return out

    def test_catalogue_matches_the_files(self):
        b = gb.GameDataBin(self.skill)
        t = b.table("スキル")   # [ability]
        sk = {b.key(r): b.record(t, r) for r in t.records()}
        ib = gb.GameDataBin(self.item)
        it = ib.table("アイテム")   # [item]
        items = {ib.key(r): ib.record(it, r) for r in it.records()}
        for s in rs.CATALOGUE + rs.EXTRA:
            self.assertEqual(sk[s.sid].get("強制装備"), s.iid, s.name)   # [forced equipment]
            self.assertEqual(items[s.iid]["種類"], s.type, s.name)   # [kind]

        # >> every spell a list teaches is in the catalogue, but Song of Feeling and the magic abilities <<
        lists = self.lists(self.growth)
        for rows in lists.values():
            for lv, kind, rank, sid in rows:
                if kind in (5, 6) and rank and sid not in ("SID_情動の呪歌",) and not sid.startswith(("SID_黒魔術", "SID_白魔術")):   # [Song of Feeling], [black magic], [white magic]
                    self.assertIsNotNone(rs.spell_by_sid(sid), sid)

        # >> NEW_LIST_IDENTS are the characters with no spell list <<
        spell_lists = rs.person_spell_lists(self.growth)
        has = {}
        for x in self.records(self.person).values():
            ident = x.get("識別子")   # [identifier]
            if ident in ru.POOL:
                has[ident] = has.get(ident, False) or any(l in spell_lists for l in x.get("技能習得", []))
        self.assertEqual([i for i in ru.POOL if not has[i]], rs.NEW_LIST_IDENTS)

    def check(self, seed, mode, extra):
        growth, glines = rs.apply_growth(self.growth, seed, mode, extra)
        before, after = self.lists(self.growth), self.lists(growth)
        self.assertEqual(list(after)[:len(before)], list(before))
        idents = rs.new_list_idents(extra)
        self.assertEqual(list(after)[len(before):], [rs.new_list_name(i) for i in idents])

        for name, rows in after.items():
            old = before.get(name)
            if old is not None:
                self.assertEqual([r[:3] for r in rows], [r[:3] for r in old], name)   # level, type and rank stay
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
                    self.assertNotEqual(s.name, "彷徨える壁[アナトリア]", name)   # Anatolia's own copy
                else:
                    self.assertEqual(s.type, kind, name)
                    if mode == "shuffle" and old is not None:
                        self.assertEqual(s.tier, rs.spell_by_sid(old[[r for r in range(len(rows)) if rs.spell_by_sid(rows[r][3])][i]][3]).tier)
                if not name.endswith("_敵"):
                    self.assertEqual(s.name, s.base, name)
            if name in rs.NO_WALL_LISTS:
                self.assertNotIn(rs.WALL, bases)

        # >> Person.bin: every pool character's record names a list that teaches a spell <<
        person, plines = rs.apply_person(self.person, seed, extra)
        spell_lists = set(n for n, rows in after.items() if any(rs.spell_by_sid(r[3]) for r in rows))
        recs0, recs1 = self.records(self.person), self.records(person)
        self.assertEqual(list(recs0), list(recs1))
        persons = set(rs.person_idents(extra))

        for key, x in recs1.items():
            x0 = recs0[key]
            ident = x.get("識別子")
            if ident in persons:
                self.assertTrue(any(l in spell_lists for l in x.get("技能習得", [])), key)
                self.assertEqual(x.get("技能習得", [])[:len(x0.get("技能習得", []))], x0.get("技能習得", []), key)
                for f in ("強制魔法", "除外魔法"):   # [forced magic], [excluded magic]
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
                self.assertEqual(x, x0, key)   # the generic units, Eshmel and the beasts stay
            for f in [k for k in x0 if k not in ("技能習得", "強制魔法", "除外魔法")]:
                if not (isinstance(x0[f], list) and x0[f] and all(len(str(v)) == 32 for v in x0[f])):
                    self.assertEqual(x0[f], x.get(f), (key, f))

        # >> Item.bin: the cast limits are in range, the tomes' spells keep their type <<
        item, ilines = rs.apply_item(self.item, seed, mode, True)
        ib0, ib1 = gb.GameDataBin(self.item), gb.GameDataBin(item)
        it0, it1 = ib0.table("アイテム"), ib1.table("アイテム")

        for r0, r1 in zip(it0.records(), it1.records()):
            a, c = ib0.record(it0, r0), ib1.record(it1, r1)
            s = rs.spell_by_iid(a["$key"])
            if s is not None:
                self.assertTrue((rs.USES_MIN_LOW if s.tier == rs.LOW else rs.USES_MIN_HIGH) <= c["耐久"] <= rs.USES_MAX, s.name)
                a.pop("耐久"), c.pop("耐久")   # [durability]
            if a["$key"] in rs.TOMES:
                g0, g1 = a.pop("付与スキル"), c.pop("付与スキル")   # [granted abilities]
                self.assertEqual(len(g0), len(g1))
                for x0_, x1_ in zip(g0, g1):
                    self.assertEqual(rs.spell_by_sid(x0_).type, rs.spell_by_sid(x1_).type)
                    self.assertNotEqual(rs.spell_by_sid(x1_).base, rs.WALL)
            self.assertEqual(a, c)

        # >> the maps: only the bosses' spells change <<
        bosses = rs.boss_pids(self.person)
        self.assertEqual(set(rs.boss_pids(self.person, ["Ism"]).values()) - set(bosses.values()), {"Ism"})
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
            t0, t1 = b0.table("配置"), b1.table("配置")   # [placement]
            for r0, r1 in zip(t0.records(), t1.records()):
                a, c = b0.record(t0, r0), b1.record(t1, r1)
                for f in rs.F_CARRY:
                    if a.get(f) == c.get(f):
                        continue
                    self.assertIn(a.get("個人"), bosses, (name, f))
                    sa, sc = rs.spell_by_iid(a.get(f)), rs.spell_by_iid(c.get(f))
                    self.assertEqual(sa.type, sc.type)
                    self.assertNotEqual(sa.name, "タナトス")   # [Thanatos]
                    self.assertNotEqual(sc.base, rs.WALL)
                    a.pop(f), c.pop(f)
                self.assertEqual(a, c)
        self.assertGreater(total, 40)
        return glines + plines + ilines

    def test_shuffle(self):
        self.check(777, "shuffle", ())

    def test_full_extra(self):
        self.person = addAll(add_person, self.person, places(None))   # with a slot outside the pool
        self.check(42, "full", ["Kas"])

    def test_round_trip(self):
        # >> an edit that changes nothing gives the same bytes <<
        for data in (rs.apply_growth(self.growth, 3, "full", ["Ksm"])[0], rs.apply_person(self.person, 3, ["Ksm"])[0],
                     rs.apply_item(self.item, 3, "full", True)[0]):
            self.assertEqual(ge.Editor(data).build(), data)


if __name__ == "__main__":
    unittest.main()
