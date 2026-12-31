"""Tests of the characters' second records."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
import gamedata_edit as ge  # noqa: E402
from randomizer import assets as ra, classes as rc, place as rpl, units as ru  # noqa: E402
from randomizer.Randomise_Bal import Randomise_Bal as rb  # noqa: E402
from randomizer.tests.builders import ROMFS, Builder, group_table, table  # noqa: E402


class TestBal(unittest.TestCase):
    def test_people(self):
        fields = [("名前", "data", 16, 0x20), ("識別子", "string", 8, 0x30), ("アセットフラグ", "data", 16, 0x38), ("兵種", "data", 16, 0x48),   # [name], [identifier], [asset flag], [class]
                  ("プロフィール", "data", 16, 0x58), ("バリエーション", "data", 16, 0x68), ("性別", "u8", 1, 0x78), ("HP", "u8", 1, 0x79), ("強制スキル", "data[]", 16, 0x80), ("死亡タイプ", "u8", 1, 0x7A)]   # [profile], [variation], [sex], [forced abilities], [death type]

        def write(at, row):
            _, name, ident, aid, job, profile, variant, sex, hp = row
            for off, text in ((0x20, name), (0x30, ident), (0x38, aid), (0x48, job), (0x58, profile), (0x68, variant)):
                b.strptr(at + off, text)
            b.data[at + 0x78], b.data[at + 0x79] = sex, hp

        b = Builder()
        rows = [("PID_カイ", "MPID_Kai", "Kai", "AID_カイ", "JID_無職", "PRF_カイ", None, 2, 27),   # [Cai], [Commoner]
                (rpl.BASE_RECORD, "MPID_Hellsoldier", None, "AID_モブ", "JID_ホーリーランサー", None, "VID_モブ敵", 1, 0)]   # [extra], [Sentinel]
        table(b, "個人", fields, 0x90, rows, write, label_records=True)
        data = b.build()
        g = gb.GameDataBin(data)
        kai = next(r for r in g.table("個人").records() if g.key(r) == "PID_カイ")

        out = rb.addPeople(data, [rb.Fighter("Kai", kai, "JID_ドルイド", []), rb.Fighter("Tia", kai, "JID_ワイズマン", [])])   # [Druid], [Wiseman]
        self.assertEqual(ge.Editor(out).build(), out)
        g = gb.GameDataBin(out)
        got = [g.record(g.table("個人"), r) for r in g.table("個人").records()]
        self.assertEqual([r["$key"] for r in got], ["PID_カイ", rpl.BASE_RECORD, "PID_SC00_15_Bal_48", "PID_SC00_15_Bal_42"])
        self.assertEqual(got[2], {"$key": "PID_SC00_15_Bal_48", "名前": "MPID_Kai", "識別子": "Kai", "アセットフラグ": "AID_カイ",
                                  "兵種": "JID_ドルイド", "プロフィール": "PRF_カイ", "性別": 2, "HP": 0, "強制スキル": [rb.STRONG], "死亡タイプ": 3})
        self.assertIn("PID_SC00_15_Bal_42", [name for _, name in g.labels])

    def test_rows(self):
        names = (rb.F_PERSON, *rb.F_CARRY[:2])
        fields = [(n, "data", 16, 0x20 + 16 * i) for i, n in enumerate(names)] + [
            (n, "string", 8, 0x50 + 8 * i) for i, n in enumerate((rb.F_WHEN, rb.F_ATTACK, rb.F_ATTACK_ARG, rb.F_MOVE))] + [
            (n, "s8", 1, 0x70 + i) for i, n in enumerate((rb.F_X, rb.F_Z, rb.F_TURNED))]

        def write(at, row):
            for i, text in enumerate(row[1:4]):
                b.strptr(at + 0x20 + 16 * i, text)
            for i, text in enumerate(row[4:8]):
                b.strptr(at + 0x50 + 8 * i, text)
            b.data[at + 0x70:at + 0x73] = bytes(row[8])

        plain = ("AI_AC_Everytime", "AI_AT_Attack", None, "AI_MV_Hero")
        b = Builder()
        group_table(b, "配置", fields, 0x78, [("A", [("A", "PID_A", "IID_A", None, "AI_X", None, None, None, (9, 9, 9))]),
                                            ("BS3", [("BS3", "PID_B", "IID_B", "IID_C", *plain, (1, 2, 4)), ("BS3", "PID_C", "IID_D", None, *plain, (3, 4, 8))]),
                                            ("BS2", [("BS2", "PID_B", "IID_B", None, *plain, (1, 2, 4))])], write)
        data = b.build()
        out = rb.addRows(data, [rb.Fighter("Kai", 0, None, ["IID_銀の剣"]), rb.Fighter("Tia", 0, None, ["IID_オーラ", rb.HEAL_SPELL])])   # [Silver Sword], [Aura]
        self.assertEqual(ge.Editor(out).build(), out)

        before, after = gb.GameDataBin(data).dump()["配置"], gb.GameDataBin(out).dump()["配置"]
        shown = (rb.F_PERSON, *rb.F_CARRY[:2], rb.F_ATTACK, rb.F_ATTACK_ARG, rb.F_MOVE, rb.F_X, rb.F_Z, rb.F_TURNED)
        x, z, turned = 1, 2, 4
        for who, row in enumerate((("PID_SC00_15_Bal_48", "IID_銀の剣", None, "AI_AT_Attack", None, "AI_MV_Hero"),
                                   ("PID_SC00_15_Bal_42", "IID_オーラ", "IID_リカバー", "AI_AT_HealToAttack", "1", "AI_MV_Hero"))):   # [Recover]
            self.assertEqual([tuple(r.get(n) for n in shown) for r in after.pop(rb.groupName(who, x, z))], [(*row, x, z, turned)])
        copies = {"BS30": before["BS3"][0], "BS31": before["BS3"][1], "BS20": before["BS2"][0]}
        self.assertEqual(after, {**before, **{name: [{**row, "$key": name}] for name, row in copies.items()}})

        pair = [rb.Fighter(i, 0, None, ["IID_銀の剣"]) for i in ("Ish", "Gan")]   # [Silver Sword]
        out = rb.addRows(data, pair)
        self.assertEqual(ge.Editor(out).build(), out)
        b = gb.GameDataBin(out)
        groups = dict(b.table("配置").groups)   # [placement]
        self.assertEqual(len(groups), 3 + 3 + 1)
        rows = [b.record(b.table("配置"), r) for r in groups[rb.groupName(0, 1, 2)]]
        self.assertEqual([(r[rb.F_PERSON], r[rb.F_X], r[rb.F_Z], r[rb.F_TURNED]) for r in rows], [(pair[0].pid, 1, 2, 4), (pair[1].pid, 3, 4, 8)])


@unittest.skipUnless(ROMFS, "set FEFW_ROMFS to test on the game's files")
class TestBalInGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def load(name):
            with open(os.path.join(ROMFS, "GameData", *name.split("/")), "rb") as fh:
                return fh.read()
        cls.load = staticmethod(load)
        cls.person, cls.map = load("Person.bin"), load(rpl.PLACE_MAP)
        cls.jobs, cls.weapons = rc.Jobs(load("Job.bin")), rc.Weapons(load("Item.bin"))

    def check(self, seed, classes, person):
        fighters = rb.drawFighters(person, seed, self.jobs, self.weapons, classes)
        self.assertEqual([x.ident for x in fighters[:69]], rb.IDENTS)
        self.assertEqual([(x.ident, x.job) for x in fighters[69:]], [(ident, job) for ident in rb.RECRUITS for job in rb.CLASSES])
        self.assertEqual([x.pid for x in fighters], [rb.PID_PREFIX + str(i) for i in range(69 + 64 * 20)])
        b = gb.GameDataBin(person)
        sex = gb.HEADER + b.table("個人").field("性別").off   # [person], [sex]
        for x in fighters:
            job = self.jobs.by_key[x.job]
            self.assertEqual(job.tier, rc.MASTER)
            if classes and x in fighters[:69]:
                self.assertTrue(job.sex != rc.FEMALE or b.d[sex + x.rec] == rc.FEMALE, x.job)
            if x.items[0] in rb.ARMS:
                self.assertTrue(self.weapons.by_key[x.items[0]].usable(job, job.least))
            else:
                self.assertTrue(job.least[rc.BLACK] if x.items == [rb.BLACK_SPELL] else x.items[1] == rb.HEAL_SPELL and job.least[rc.BLACK + 1], x.job)
        return fighters

    def test_classes(self):
        self.assertEqual(sorted(rb.CLASSES), sorted(j.key for j in self.jobs.list if j.tier == rc.MASTER and self.jobs.drawable(j.key)))

    def test_own_classes(self):
        """MASTERS is what Growth.bin's level-up plans say."""
        b, p = gb.GameDataBin(self.load("Growth.bin")), gb.GameDataBin(self.person)
        t = next(t for t in b.tables() if t.name == rc.T_PLAN)
        category, levels = t.field("カテゴリ").off, [f.off for f in t.fields if f.type == "string"]   # [category]
        plans = {plan: {"JID_" + (b.string(r + x) or "") for r in recs if b.d[gb.HEADER + r + category] == rc.PLAN_CLASSES for x in levels}
                 for plan, recs in t.groups}
        plan = p.table("個人").field(rc.F_PLAN).off
        for x in self.check(1, False, self.person)[:len(rb.RECRUITS)]:
            masters = [k for k in plans[p.string(x.rec + plan)] if self.jobs.tier_of(k) == rc.MASTER]
            self.assertEqual(masters, [x.job] if x.ident != "Ven" else [])

    def test_seeds(self):
        carried = {tuple(x.items) for seed in range(1, 40) for x in self.check(seed, True, self.person)}
        self.assertEqual(len(carried), len(rb.ARMS) + 1 + len(rpl.WHITE_SPELLS))

    def test_only_theirs_are_new(self):
        fighters = self.check(5, True, self.person)
        for data, edit, name, count in ((self.person, rb.addPeople, "個人", 1349), (self.map, rb.addRows, "配置", 1349 * 9 + 122)):   # [person], [placement]
            out = edit(data, fighters)
            self.assertEqual(ge.Editor(out).build(), out)
            old, new = gb.GameDataBin(data), gb.GameDataBin(out)
            t0, t1 = old.table(name), new.table(name)
            before, after = [old.record(t0, r) for r in t0.records()], [new.record(t1, r) for r in t1.records()]
            self.assertEqual((after[:len(before)], len(after)), (before, len(before) + count))

    def test_swapped(self):
        """They follow the unit swap."""
        person = ru.Person(self.person)
        mapping, _ = ru.make_mapping(person, 3, ru.POOL, [], None)
        edited = ru.apply(self.person, mapping)[0]
        out = rb.addPeople(edited, self.check(3, True, edited))
        b = gb.GameDataBin(out)
        t = b.table("個人")
        recs = {b.key(r): b.record(t, r) for r in t.records()}
        plain = recs[rpl.BASE_RECORD]
        for ident, rep in ((o.ident, r) for o, r in mapping if o.ident in rb.IDENTS):
            got = recs[rb.PID_PREFIX + str(rb.IDENTS.index(ident))]
            self.assertEqual((got["識別子"], got["名前"], got["アセットフラグ"]), (ident, rep.mpid, rep.aid))
            self.assertEqual([got[k] for k in ("所属", "相対成長", "HP")], [plain[k] for k in ("所属", "相対成長", "HP")])   # [affiliation], [relative level]
            self.assertEqual(got["強制スキル"], plain["強制スキル"] + [rb.STRONG])   # [forced abilities]
            self.assertEqual(got[rpl.F_DEATH], recs[rpl.SKILL_RECORD][rpl.F_DEATH])

    def test_looks(self):
        """With the units off too, each has an Underworld look."""
        b = gb.GameDataBin(ra.apply_assets(self.load("AssetTable.bin"), others=False, undead=True)[0])
        t = b.table("アセットテーブル")   # [asset table]
        at = t.field("条件").off
        looks = set()
        for r in t.records():
            word, arr = b.u32(r + at), b.ptr(r + at + 8)
            for i in range(word & 0xFFFF if arr is not None else 0):
                n, alt = b.u32(arr + (word >> 16) * i) & 0xFFFF, b.ptr(arr + (word >> 16) * i + 8)
                looks.add(tuple(b.string(alt + 8 * k) for k in range(n)) if alt is not None else ())

        p = gb.GameDataBin(self.person)
        t = p.table("個人")
        for r in t.records():
            row = p.record(t, r)
            if row.get("識別子") in rb.IDENTS and "_" not in row["$key"][4:]:
                aid = row["アセットフラグ"]
                self.assertTrue((aid, ra.UNDERWORLD) in looks or (aid, ra.UNDERWORLD, "!" + ra.PART3) in looks, aid)


if __name__ == "__main__":
    unittest.main()
