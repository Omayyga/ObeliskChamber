"""Tests of the second Eshmel's own place in the last battle."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
import gamedata_edit as ge  # noqa: E402
from randomizer import place as rpl, titles as rt, units as ru  # noqa: E402
from randomizer.tests.builders import Builder, group_table, string_list, table  # noqa: E402

ROMFS = os.environ.get("FEFW_ROMFS", "")
HOOD = ru.draw_kasumi(1, hood=True)


def row_of(b, name, key):
    t = b.table(name)
    return next(b.record(t, r) for r in t.records() if b.key(r) == key)


class TestPlace(unittest.TestCase):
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
        rows = [(rpl.SOLDIER, "AID_モブ", "JID_ホーリーランサー", 0, 5, ["SID_冥府の加護"], "VID_モブ敵"),   # [extra], [Sentinel], [Underworld's Blessing]
                (rpl.LORD, "AID_セオドラ", rpl.PLACE_CLASS, 3, 8, ["SID_ストック１", "SID_強敵"], None)]   # [Theodora], [Stock 1], [Mighty Foe]
        table(b, "個人", fields, 0x90, rows, write, label_records=True)
        for at, skills in lists:
            string_list(b, at, skills)
        data = b.build()

        out = rpl.add_person(data, HOOD)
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
                  ("Enemy", [("Enemy", "PID_A", 3, 4, "IID_A", "AI_X"), ("Enemy", rpl.GUARD, 5, 6, "IID_B", "AI_Y")]),
                  ("Reinforcement", [("Reinforcement", rpl.GUARD, 7, 8, "IID_C", "AI_Z")])]
        group_table(b, "配置", fields, 0x60, groups, write)
        data = b.build()

        out = rpl.add_unit(data)
        self.assertEqual(ge.Editor(out).build(), out)
        before, after = gb.GameDataBin(data).dump()["配置"], gb.GameDataBin(out).dump()["配置"]
        new = after["Enemy"].pop()
        self.assertEqual(after, before)   # hers is the group's last
        self.assertEqual(new, {"$key": "Enemy", "個人": rpl.PLACE_PID, "配置X": 15, "配置Z": 14, "アイテム１": rpl.PLACE_WEAPON,
                               "条件": rpl.HOLDS, "攻撃": rpl.USES_ARTS[0], "攻撃引数": "1"})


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
        for name, edit, key in (("Person.bin", lambda d: rpl.add_person(d, HOOD), rpl.PLACE_PID),
                                (rpl.PLACE_MAP, rpl.add_unit, "Enemy"),
                                ("Profile.bin", lambda d: rpl.add_profile(d, HOOD), rpl.PLACE_PROFILE)):
            data = self.load(name)
            out = edit(data)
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
            self.assertEqual([new.key(r) for r in added], [key])

    def test_alone_in_front_of_balor(self):
        b = gb.GameDataBin(rpl.add_unit(self.load(rpl.PLACE_MAP)))
        t = b.table("配置")
        rows = [b.record(t, r) for name, recs in t.groups if name == rpl.ENEMIES for r in recs]
        at = {(r["配置X"], r["配置Z"]): r["個人"] for r in rows}
        self.assertEqual(len(at), len(rows))
        self.assertEqual(at[14, 11], "PID_SC00_15_バロール")   # [Balor]; three by three, so up to 16, 13
        self.assertEqual(at[rpl.PLACE_AT], rpl.PLACE_PID)
        self.assertIn((15, 15), at)   # a guard between her and the player

    def test_profile(self):
        for look, title in ((HOOD, "MID_RandTitle_KsmHood"), (ru.KasumiLook("男", "C", "E", 7, 12), "MID_RandTitle_Ksm")):   # [male]
            row = row_of(gb.GameDataBin(rpl.add_profile(self.load("Profile.bin"), look)), rt.F_PROFILE, rpl.PLACE_PROFILE)
            self.assertEqual(row[rt.F_TITLE], title)
            self.assertEqual(row["年"], 0)   # [year of birth]

    def test_somebody_else_takes_it(self):
        person = rpl.add_person(self.load("Person.bin"), HOOD)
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


if __name__ == "__main__":
    unittest.main()
