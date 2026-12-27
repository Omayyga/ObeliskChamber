"""Tests of the character titles (randomizer/titles.py)."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
from randomizer import titles as rt, units as ru  # noqa: E402
from randomizer.tests.builders import ROMFS, Builder, table  # noqa: E402
from randomizer.place import add_person, add_profile, addAll, places  # noqa: E402

CAI, GUZ, TRO, MNA = "PRF_カイ", "PRF_グザラン", "PRF_トロイア", "PRF_マーナ"   # カイ [Cai], グザラン [Guzran], トロイア [Troy], マーナ [Mahna]
FROM1, FROM2, IN3, OWN = "1部以降", "2部以降", "3部", "2部クリア_カイ篇"   # [from Part 1 on], [from Part 2 on], [Part 3], [Cai's route cleared]

ROWS = [(CAI, [], None, "Kai1"), (CAI + "（即位後）", ["同期_日付"], None, "Kai2"), (CAI + "（第二部）", [FROM2], None, "Kai3"),   # [after the coronation], [Part 2]
        (CAI + "（第三部）", [IN3], None, "Kai4"), (CAI + "（正式）", [IN3, OWN], None, "Kai5"),   # [Part 3], [official]
        (GUZ, [], None, "Guz1"), (GUZ + "（第三部）", [IN3], None, "Guz3"),
        (TRO, [], None, "Tro0"), (TRO + "（第一部）", [FROM1], None, "Tro1"),   # [Part 1]
        (MNA, [], MNA, None), ("PRF_マルティラ", ["AID_マルティラ"], MNA, None),   # マルティラ [Martila]
        ("PRF_カーラ", [], None, None)]   # カーラ [Kalla]


def titleTable(rows):
    """Profile.bin from (key, conditions, group, title)."""
    b = Builder()
    lists = []
    for row in rows:
        lists.append(len(b.data))
        for i, term in enumerate(row[1]):
            b.strptr(len(b.data), term)
            b.data += bytes(8)

    def write(at, row):
        struct.pack_into("<I", b.data, at + 0x20, len(row[1]) | 8 << 16)
        if row[1]:
            struct.pack_into("<Q", b.data, at + 0x28, lists[rows.index(row)])
            b.rel.append(at + 0x28)
        b.strptr(at + 0x30, row[2])
        b.strptr(at + 0x40, row[3])

    fields = [(rt.F_TERMS + "\n※", "string[]", 16, 0x20), (rt.F_GROUP, "data", 16, 0x30), (rt.F_TITLE, "string", 8, 0x40)]
    table(b, rt.F_PROFILE, fields, 0x48, rows, write, label_records=True)
    b.labels.sort()
    return b.build()


def readTitles(data):
    b = gb.GameDataBin(data)
    t = b.table(rt.F_PROFILE)
    return {b.key(r): b.string(r + t.field(rt.F_TITLE).off) for r in t.records()}


class TestTitles(unittest.TestCase):
    def swap(self, slot, rep, fixed=None):
        out, _ = rt.applyTitles(titleTable(ROWS), [(slot, rep, fixed)])
        titles = readTitles(out)
        vanilla = {row[0]: row[3] for row in ROWS}
        changed = {k for k in titles if titles[k] != vanilla[k]}
        self.assertTrue(all(k.split("（")[0] == slot or (slot == MNA and "マルティラ" in k) for k in changed))
        return [titles[k] for k in titles if k.split("（")[0] == slot]

    def test_follow_story(self):
        self.assertEqual(self.swap(CAI, GUZ), ["Guz1", "Guz1", "Guz1", "Guz3", "Guz3"])
        self.assertEqual(self.swap(GUZ, CAI), ["Kai1", "Kai4"])

    def test_prologue(self):
        self.assertEqual(self.swap(TRO, CAI), ["Kai1", "Kai1"])
        self.assertEqual(self.swap(GUZ, TRO), ["Tro1", "Tro1"])

    def test_set_title(self):
        self.assertEqual(self.swap(CAI, None, "New"), ["New"] * 5)

    def test_other_guise(self):
        titles = readTitles(rt.applyTitles(titleTable(ROWS), [(MNA, CAI, None)])[0])
        self.assertEqual((titles[MNA], titles["PRF_マルティラ"]), ("Kai1", "Kai1"))

    def test_no_title(self):
        self.assertEqual(self.swap(GUZ, "PRF_カーラ"), [rt.NO_TITLE] * 2)
        data = titleTable(ROWS)
        self.assertEqual(rt.applyTitles(data, [("PRF_カーラ", MNA, None)]), (data, 0))


@unittest.skipUnless(ROMFS, "FEFW_ROMFS is not set")
class TestTitlesInGame(unittest.TestCase):
    def test_everyone(self):
        def load(name):
            with open(os.path.join(ROMFS, "GameData", name), "rb") as fh:
                return fh.read()

        for seed in range(1, 6):
            look = ru.draw_kasumi(seed, seed == 1)
            crowd = places(look)
            person, data = ru.Person(addAll(add_person, load("Person.bin"), crowd)), addAll(add_profile, load("Profile.bin"), crowd)
            vanilla = gb.GameDataBin(data)
            t = vanilla.table(rt.F_PROFILE)
            mapping, _ = ru.make_mapping(person, seed, kasumi=ru.kasumi_character(look))
            swaps = rt.titleSwaps(person, mapping)
            self.assertEqual(len(swaps), 112)   # Orpheus, Katarina and Hannibal have no profile
            out, n = rt.applyTitles(data, swaps)
            edited = gb.GameDataBin(out)
            self.assertGreater(n, 200)

            touched = set()
            for slot, rep, fixed in swaps:
                theirs = {r.title for r in rt.profileRows(vanilla, t, rep)} if rep else set()
                for r in rt.profileRows(edited, edited.table(rt.F_PROFILE), slot):
                    touched.add(r.at)
                    self.assertTrue(r.title == fixed if fixed else r.title in theirs and r.title != rt.NO_TITLE, (seed, slot, rep, r.title))
            for rec in t.records():
                if rec not in touched:
                    self.assertEqual(vanilla.record(t, rec), edited.record(edited.table(rt.F_PROFILE), rec))


if __name__ == "__main__":
    unittest.main()
