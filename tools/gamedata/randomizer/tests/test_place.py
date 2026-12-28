"""Tests of the second Eshmel's own slot."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
import gamedata_edit as ge  # noqa: E402
from randomizer import assets as ra, blaze as rb, classes as rc, personal as rp, place as rpl, titles as rt, units as ru  # noqa: E402
from randomizer.tests.builders import Builder, group_table, look_entries, string_list, table  # noqa: E402

ROMFS = os.environ.get("FEFW_ROMFS", "")
HOOD = ru.draw_kasumi(1, hood=True)
MAN = ru.KasumiLook("男", "C", "E", 7, 12)   # [male]


def row_of(b, name, key):
    t = b.table(name)
    return next(b.record(t, r) for r in t.records() if b.key(r) == key)


class TestPlace(unittest.TestCase):
    def test_places(self):
        def crowd(look):
            return [(p.ident, p.look.mpid(), p.at) for p in rpl.places(look)]

        self.assertEqual(crowd(None), [("Kas", "MPID_Kasumi", (15, 14))])   # no second Eshmel -> Kasumi alone
        self.assertEqual(crowd(HOOD), [("Ksm", "MPID_Kasumi", (15, 14))])   # Kasumi is in the pool -> her replacement alone
        self.assertEqual(crowd(MAN), [("Ksm", "MPID_Eshmel", (14, 14)), ("Kas", "MPID_Kasumi", (16, 14))])

    def test_person(self):
        fields = [("名前", "data", 16, 0x20), ("識別子", "string", 8, 0x30), ("アセットフラグ", "data", 16, 0x38), ("兵種", "data", 16, 0x48),   # [name], [identifier], [asset flag], [class]
                  ("プロフィール", "data", 16, 0x58), ("死亡タイプ", "u8", 1, 0x68), ("相対成長", "s8", 1, 0x69), ("性別", "u8", 1, 0x6A),   # [profile], [death type], [relative level], [sex]
                  ("強制スキル", "data[]", 16, 0x70), ("バリエーション", "data", 16, 0x80)]   # [forced abilities], [variation]
        lists = []

        def write(at, row):
            _, aid, job, death, level, skills, variant = row
            b.strptr(at + 0x38, aid), b.strptr(at + 0x48, job), b.strptr(at + 0x80, variant)
            b.data[at + 0x68], b.data[at + 0x69], b.data[at + 0x6A] = death, level, 1
            lists.append((at + 0x70, skills))

        b = Builder()
        rows = [(rpl.BASE_RECORD, "AID_モブ", "JID_ホーリーランサー", 0, 5, ["SID_冥府の加護"], "VID_モブ敵"),   # [extra], [Sentinel], [Underworld's Blessing]
                (rpl.SKILL_RECORD, "AID_セオドラ", rpl.PLACE_CLASS, 3, 8, ["SID_ストック１", "SID_強敵"], None)]   # [Theodora], [Stock 1], [Mighty Foe]
        table(b, "個人", fields, 0x90, rows, write, label_records=True)
        for at, skills in lists:
            string_list(b, at, skills)
        data = b.build()

        out = rpl.add_person(data, rpl.places(HOOD)[0])
        g = gb.GameDataBin(out)
        self.assertEqual(ge.Editor(out).build(), out)
        self.assertEqual([row_of(g, "個人", r[0]) for r in rows], [row_of(gb.GameDataBin(data), "個人", r[0]) for r in rows])
        self.assertEqual(row_of(g, "個人", rpl.PLACE_PID), {
            "$key": rpl.PLACE_PID, "名前": "MPID_Kasumi", "識別子": "Ksm", "アセットフラグ": "AID_カスミ", "兵種": rpl.PLACE_CLASS,
            "プロフィール": rpl.PLACE_PROFILE, "死亡タイプ": 3, "相対成長": 8, "性別": 2, "強制スキル": ["SID_ストック１", "SID_強敵"]})
        self.assertIn(rpl.PLACE_PID, [name for _, name in g.labels])

    def test_unit(self):
        fields = [("個人", "data", 16, 0x20), ("配置X", "s8", 1, 0x30), ("配置Z", "s8", 1, 0x31), ("アイテム１", "data", 16, 0x38),
                  ("条件", "string", 8, 0x48), ("攻撃", "string", 8, 0x50), ("攻撃引数", "string", 8, 0x58)]

        def write(at, row):
            _, pid, x, z, item, when = row
            b.strptr(at + 0x20, pid), b.strptr(at + 0x38, item), b.strptr(at + 0x48, when)
            struct.pack_into("<bb", b.data, at + 0x30, x, z)

        b = Builder()
        groups = [("Player", [("Player", None, 1, 2, None, None)]),
                  ("Enemy", [("Enemy", "PID_A", 3, 4, "IID_A", "AI_X"), ("Enemy", rpl.BASE_ROW, 5, 6, "IID_B", "AI_Y")]),
                  ("Other", [("Other", rpl.BASE_ROW, 7, 8, "IID_C", "AI_Z")])]
        group_table(b, "配置", fields, 0x60, groups, write)
        data = b.build()

        out = rpl.add_unit(data, rpl.places(HOOD)[0])
        self.assertEqual(ge.Editor(out).build(), out)
        before, after = gb.GameDataBin(data).dump()["配置"], gb.GameDataBin(out).dump()["配置"]
        new = after["Enemy"].pop()
        self.assertEqual(after, before)   # hers is the group's last
        self.assertEqual(new, {"$key": "Enemy", "個人": rpl.PLACE_PID, "配置X": 15, "配置Z": 14, "アイテム１": rpl.PLACE_WEAPON,
                               "条件": rpl.HOLDS, "攻撃": rpl.USES_ARTS[0], "攻撃引数": "1"})


def motions(sets, looks, terms):
    """The lance motions a unit plays: entries whose conditions hold, the last one that names a motion wins."""
    out = {}
    for alts, names, _ in looks:
        if not any(all(t[1:] not in terms if t.startswith("!") else t in terms for t in alt) for alt in alts):
            continue
        for name in (n.replace("#", "2") for n in names):
            for column, text in sets.get(name, {}).items():
                if name.endswith("_W2") and column not in ("$key", "兵種名"):   # [class name]
                    out[column] = "%s_%s" % (name, column) if text == "&" else text[:-1] + "_" + column if text.endswith("W2&") else text
    return out


def deep(b, at, size):
    """The bytes of a field with what its pointers name in their place; lists within lists too."""
    out = []
    for o in range(at, at + size, 8):
        p = b.ptr(o) if o in b.ptrs else None
        if p is None:
            out.append(b.d[gb.HEADER + o:gb.HEADER + min(o + 8, at + size)].hex())
        elif gb.HEADER + p >= b.strings:
            out.append(b.string(o))
        else:
            word = b.u32(o - 8)
            out.append([deep(b, p + (word >> 16) * i, word >> 16) for i in range(word & 0xFFFF)])
    return out


@unittest.skipUnless(ROMFS, "set FEFW_ROMFS to test on the game's files")
class TestPlaceInGame(unittest.TestCase):
    @staticmethod
    def load(name):
        with open(os.path.join(ROMFS, "GameData", *name.split("/")), "rb") as fh:
            return fh.read()

    def test_only_hers_is_new(self):
        for name, edit, keys in (("Person.bin", rpl.add_person, [rpl.PLACE_PID, rpl.STAND_PID]), (rpl.PLACE_MAP, rpl.add_unit, ["Enemy"] * 2),
                                 ("Profile.bin", rpl.add_profile, [rpl.PLACE_PROFILE, rpl.STAND_PROFILE])):
            data = self.load(name)
            out = rpl.addAll(edit, data, rpl.places(MAN))
            self.assertEqual(ge.Editor(out).build(), out)
            old, new = gb.GameDataBin(data), gb.GameDataBin(out)
            self.assertEqual([t.name for t in old.tables()], [t.name for t in new.tables()])

            added = []
            for t0, t1 in zip(old.tables(), new.tables()):
                for (g0, r0), (g1, r1) in zip(t0.groups, t1.groups):
                    self.assertEqual(g0, g1)
                    added += r1[len(r0):]
                    for a, b in zip(r0, r1):
                        self.assertEqual(old.d[gb.HEADER + a + 0x10:gb.HEADER + a + 0x18], new.d[gb.HEADER + b + 0x10:gb.HEADER + b + 0x18])
                        self.assertEqual([deep(old, a + f.off, f.size) for f in t0.fields], [deep(new, b + f.off, f.size) for f in t1.fields])
            self.assertEqual([new.key(r) for r in added], keys)

    def test_tiles(self):
        """Nobody stands on anybody, the large ones included."""
        jobs = rc.Jobs(self.load("Job.bin"))
        for look in (None, HOOD, MAN):
            crowd = rpl.places(look)
            person = gb.GameDataBin(rpl.addAll(rpl.add_person, self.load("Person.bin"), crowd))
            t = person.table("個人")
            size = {person.key(r): jobs.by_key[person.string(r + t.field("兵種").off)].size for r in t.records()
                    if person.string(r + t.field("兵種").off) in jobs.by_key}
            b = gb.GameDataBin(rpl.addAll(rpl.add_unit, self.load(rpl.PLACE_MAP), crowd))
            t = b.table("配置")
            rows = [b.record(t, r) for name, recs in t.groups if name == rpl.GROUP for r in recs]
            tiles = [(r["配置X"] + x, r["配置Z"] + z) for r in rows for x in range(size[r["個人"]]) for z in range(size[r["個人"]])]
            self.assertEqual(len(set(tiles)), len(tiles))
            self.assertEqual([r["個人"] for r in rows[-len(crowd):]], [p.pid for p in crowd])

    def test_lance(self):
        sets = gb.GameDataBin(rpl.addLance(self.load("AnimSet.bin")))
        t = sets.table(rb.T_ANIMSET)
        sets = {sets.key(r): {k: v for k, v in sets.record(t, r).items() if v} for r in t.records()}
        assets, _ = ra.apply_assets(self.load("AssetTable.bin"), kasumi=[HOOD])
        looks = look_entries(rb.addLooks(ra.apply_outfits(assets)[0], [rpl.LANCE_LOOK])[0])

        trident = {rpl.PLACE_CLASS, "SID_歩兵", "SID_冥界兵", "槍"}   # [Infantry], [Underworld Soldier], [lance]
        solel = motions(sets, looks, trident | {"AID_ソレル", "男", "デフォルト衣装"})   # [Solel], [male], [default outfit]
        hers = motions(sets, looks, trident | {ru.KASUMI_AID, "女"})   # [female]
        self.assertEqual((hers["IdleLoop"], hers["Attack1"], hers["AttackC"]),
                         ("AB_016FA_W2_IdleLoop", "AB_016FA_W2_Attack1", "AB_422FA_W2_AttackC"))
        female = {"AB_015MA": "AB_016FA", "AB_422MA": "AB_422FA", "AB_998MA": "AB_998FA", "AB_999MA": "AB_999FA"}
        self.assertEqual(hers, {k: female.get(v[:8], v[:8]) + v[8:] for k, v in solel.items()})
        for name in hers.values():
            if name.startswith("AB_") and name.count("_") == 3:
                self.assertTrue(os.path.exists(os.path.join(ROMFS, *rb.motionPath(name).split("/"))), name)

        # >> another class with a lance on foot: the same; mounted, with a sword or somebody else: not <<
        blade = {"JID_ザ・ブレイド", "SID_歩兵", "女"}   # [The Blade]
        self.assertEqual(motions(sets, looks, blade | {ru.KASUMI_AID, "槍"})["AttackC"], "AB_422FA_W2_AttackC")
        for terms in ({ru.KASUMI_AID, "槍", "女", "JID_ザ・キャバリアー", "騎馬移動"},   # [The Cavalier], [cavalry movement]
                      blade | {ru.KASUMI_AID, "剣"}, trident | {"AID_ソフィア", "女"}):   # [sword], [Sophia]
            self.assertFalse([v for v in motions(sets, looks, terms).values() if v.startswith("AB_016FA")])

    def test_profile(self):
        for place, title in ((rpl.places(None)[0], "MID_RandTitle_KsmHood"), (rpl.places(MAN)[0], "MID_RandTitle_Ksm")):
            row = row_of(gb.GameDataBin(rpl.add_profile(self.load("Profile.bin"), place)), rt.F_PROFILE, place.profile)
            self.assertEqual(row[rt.F_TITLE], title)
            self.assertEqual(row["年"], 0)   # [year of birth]

    def test_somebody_else_takes_it(self):
        person = rpl.add_person(self.load("Person.bin"), rpl.places(HOOD)[0])
        for seed in range(20):
            p = ru.Person(person)
            mapping, warn = ru.make_mapping(p, seed, kasumi=ru.kasumi_character(HOOD))
            self.assertEqual((len(mapping), warn), (115, []))
            self.assertEqual({o.ident for o, _ in mapping}, set(ru.POOL) | {"Ksm"})
            self.assertEqual({r.ident for _, r in mapping}, set(ru.POOL) | {"Ksm"})
            self.assertTrue(all(o.ident != r.ident for o, r in mapping))

        rep = next(r for o, r in mapping if o.ident == "Ksm")
        b = gb.GameDataBin(ru.apply(person, mapping)[0])
        row = row_of(b, "個人", rpl.PLACE_PID)
        self.assertEqual((row["名前"], row["アセットフラグ"], row["兵種"]), (rep.mpid, rep.aid, rpl.PLACE_CLASS))

    def test_kasumi_is_never_swapped(self):
        person = rpl.addAll(rpl.add_person, self.load("Person.bin"), rpl.places(MAN))
        p = ru.Person(person)
        self.assertNotIn(ru.STAND_IDENT, p.by_ident)
        self.assertEqual(ru.make_mapping(p, 1, force=ru.parse_force("Kas=Kai, Lin=Kas")[0], kasumi=ru.kasumi_character(MAN))[1],
                         ["randomize_force: Kas=Kai: no character named Kas", "randomize_force: Lin=Kas: no character named Kas"])
        before = row_of(gb.GameDataBin(person), "個人", rpl.STAND_PID)
        for seed in range(10):
            mapping, _ = ru.make_mapping(p, seed, kasumi=ru.kasumi_character(MAN))
            self.assertEqual(row_of(gb.GameDataBin(ru.apply(person, mapping)[0]), "個人", rpl.STAND_PID), before)

    def draws(self, look, n, classes, count=150):
        """The class and weapon the n-th place draws, with its record, by seed."""
        jobs, weapons = rc.Jobs(self.load("Job.bin")), rc.Weapons(self.load("Item.bin"))
        person = rpl.addAll(rpl.add_person, self.load("Person.bin"), rpl.places(look))
        for seed in range(count):
            place = rpl.places(look)[n]
            out, job = rpl.drawClass(person, seed, jobs, weapons, place, classes, classes)
            yield jobs.by_key[job], place.weapon, weapons, gb.GameDataBin(out), place

    def test_master(self):
        spells = set(rpl.BLACK_SPELLS + rpl.WHITE_SPELLS)
        for sex in ru.SEXES:
            seen = set()
            for j, weapon, weapons, out, place in self.draws(ru.KasumiLook(sex, "A", "A", 1, 1), 0, False):
                row = row_of(out, "個人", place.pid)
                self.assertEqual((row["兵種"], row["強制スキル"]), (j.key, ["SID_内部必殺－３０", "SID_強敵", "SID_冥府の加護"]))   # one HP bar
                self.assertIn(rpl.EXTRA_BAR, row_of(out, "個人", rpl.STAND_PID)["強制スキル"])   # Kasumi beside keeps two
                self.assertEqual((j.tier, j.size), (rc.MASTER, 1))
                self.assertTrue(sex == "女" or j.sex != rc.FEMALE)   # [female]
                self.assertTrue(weapon in spells or weapon.partition("＋")[0] in rpl.SILVER, weapon)
                if weapon not in spells:
                    self.assertTrue(weapons.by_key[weapon].usable(j, j.least))
                else:
                    self.assertGreaterEqual(j.apt[rc.BLACK if weapon in rpl.BLACK_SPELLS else rc.WHITE], 0)
                seen.add(j.key)
            self.assertGreater(len(seen), 15)

    def test_divine(self):
        for look, n in ((None, 0), (HOOD, 0), (MAN, 1)):
            seen = set()
            for j, weapon, weapons, out, place in self.draws(look, n, True, 80):
                row = row_of(out, "個人", place.pid)
                self.assertEqual((row["兵種"], j.tier, j.size), (j.key, rc.DIVINE, 1))
                self.assertIn(rpl.EXTRA_BAR, row["強制スキル"])
                self.assertEqual([row.get(name, 0) for name in rc.PERSON_RANKS], j.least)
                self.assertEqual(row["自動成長適用技能"], sum(1 << i for i, x in enumerate(j.least) if x))   # [skills auto-levelling trains]
                if weapon in rpl.BLACK_SPELLS:
                    self.assertEqual(j.key, "JID_ジ・アヴァタール")   # [The Avatar]
                else:
                    self.assertIn(weapon, rpl.DARK)
                    self.assertTrue(weapons.by_key[weapon].usable(j, j.least))
                seen.add(j.key)
            self.assertEqual(len(seen), 8)

    def test_dark_weapons(self):
        weapons = rc.Weapons(self.load("Item.bin"))
        self.assertEqual([weapons.by_key[k].kind for k in rpl.DARK], list(range(rc.WEAPON_KINDS)))   # one of each type

    def test_draws_of_their_own(self):
        """A personal skill and lists for both, and nobody else's draw changes."""
        crowd = rpl.places(MAN)
        extra = [p.ident for p in crowd]
        person, job = rpl.addAll(rpl.add_person, self.load("Person.bin"), crowd), self.load("Job.bin")
        for mode in (rp.SHUFFLE, rp.RANDOM):
            plain = rp.apply_person(person, 5, mode, rp.FIT_CLASS, job)[2].new
            out, _, plan = rp.apply_person(person, 5, mode, rp.FIT_CLASS, job, extra=extra)
            mine = [rp.new_list_name(i) for i in extra]
            self.assertEqual([x for x in plan.new if x[0] not in mine], plain)
            for p in crowd:
                self.assertIn(rp.new_list_name(p.ident), row_of(gb.GameDataBin(out), "個人", p.pid)["技能習得"])   # [skill learning]


if __name__ == "__main__":
    unittest.main()
