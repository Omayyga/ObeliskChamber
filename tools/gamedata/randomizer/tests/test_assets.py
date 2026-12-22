# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of living and Underworld forms, cutscene portraits, the foot idle and the class outfits (randomizer/assets.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
from randomizer import units as ru, assets as ra  # noqa: E402
from randomizer.tests.builders import (GUARD, LOCO, ROMFS, ROWS, anim_asset_table, asset_table, look_entries, outfit_asset_table,  # noqa: E402
                                       outfit_entries, person)


class TestUnderworldForms(unittest.TestCase):
    ENTRIES = [
        ("e0", [["AID_ブレザ"]], None, []),                                                     # Breza's plain look: no portrait
        ("e1", [["AID_ブレザ", "SID_冥界兵"], ["PID_冥将_ブレザ"]], "ブレザ冥闘士", ["SID_冥界兵"]),   # the template
        ("e2", [["AID_ドレイク"]], "ドレイク冥闘士", ["SID_冥界兵"]),                              # Drake: Underworld only
        ("e3", [["AID_カイ"]], "カイ", []),
        ("e4", [["AID_カイ", "SID_冥界兵"]], "カイ冥闘士", ["SID_冥界兵"]),                       # Cai: has both
        ("e5", [["AID_コウカ"]], "コウカ", []),                                                 # Hong Hua: living only
        ("e6", [["AID_アラゴ"]], "アラゴ大王冥闘士", ["SID_冥界兵"]),
    ]
    FACES = [("FID_ブレザ冥闘士", "Bre0", "168", 1), ("FID_ドレイク冥闘士", "Dra0", "166", 1), ("FID_カイ", "Kai0", "017", 0),
             ("FID_カイ冥闘士", "Kai9", "017", 1), ("FID_コウカ", "Kou0", "107", 0), ("FID_アラゴ大王冥闘士", "Mme9", "170", 1)]
    LOOKS = ["ブレザ冥闘士", "ドレイク冥闘士", "アラゴ大王冥闘士"]

    def read(self, data):
        b = gb.GameDataBin(data)
        t, f = b.table("アセットテーブル"), b.table("容姿情報")

        def strs(at):
            n, arr = b.u32(at) & 0xFFFF, b.ptr(at + 8)
            return [] if arr is None else [b.string(arr + 8 * i) for i in range(n)]
        entries = []
        for r in t.records():
            word, arr = b.u32(r + 0x20), b.ptr(r + 0x28)
            entries.append(([strs(arr + 16 * i) for i in range(word & 0xFFFF)], b.string(r + 0x30), strs(r + 0x40)))
        faces = {b.key(r): (b.string(r + 0x20), b.string(r + 0x28), b.d[gb.HEADER + r + 0x30]) for r in f.records()}
        return b, entries, faces

    def test_builder(self):
        _, entries, faces = self.read(asset_table(self.ENTRIES, self.FACES))
        self.assertEqual(entries[1], (self.ENTRIES[1][1], "ブレザ冥闘士", ["SID_冥界兵"]))
        self.assertEqual(faces["FID_カイ冥闘士"], ("Kai9", "017", 1))

    def test_forms(self):
        data = asset_table(self.ENTRIES, self.FACES)
        out, changes = ra.apply_assets(data, self.LOOKS, ["コウカ", "カイ"])
        b, entries, faces = self.read(out)
        # the living looks: a new untinted portrait entry each; plain looks point at it, without the Underworld keyword
        self.assertEqual(faces["FID_ブレザ"], ("Bre0", "168", 0))
        self.assertEqual(faces["FID_ドレイク"], ("Dra0", "166", 0))
        self.assertEqual(faces["FID_アラゴ大王"], ("Mme0", "170", 0))                      # the generic voice's dry set
        self.assertEqual(entries[0], ([["AID_ブレザ"]], "ブレザ", []))
        self.assertEqual(entries[2], ([["AID_ドレイク"]], "ドレイク", []))
        self.assertEqual(entries[1], (self.ENTRIES[1][1], "ブレザ冥闘士", ["SID_冥界兵"]))  # Breza's Underworld entry stays
        self.assertEqual(faces["FID_ブレザ冥闘士"], ("Bre0", "168", 1))                     # and so does his tinted portrait
        # Hong Hua gets an Underworld form; Cai already has one
        self.assertEqual(faces["FID_コウカ冥闘士"], ("Kou0", "107", 1))
        self.assertNotIn("FID_カイ冥闘士冥闘士", faces)
        added = entries[len(self.ENTRIES):]
        self.assertEqual(added, [([["AID_ドレイク", "SID_冥界兵"]], "ドレイク冥闘士", ["SID_冥界兵"]),
                                 ([["AID_アラゴ", "SID_冥界兵"]], "アラゴ大王冥闘士", ["SID_冥界兵"]),
                                 ([["AID_コウカ", "SID_冥界兵"]], "コウカ冥闘士", ["SID_冥界兵"])])
        self.assertIn("AID_カイ: skipped", changes)
        # numbering, labels, counts
        f = b.table("容姿情報")
        recs = list(f.records())
        self.assertEqual([b.u32(r + 0x10) for r in recs], [0x10000 | i for i in range(len(recs))])
        self.assertEqual(sorted(b.u32(r + 0x14) >> 16 for r in recs), list(range(3, 3 + len(recs))))
        self.assertEqual({n for _, n in b.labels if n.startswith("FID_")}, set(faces))
        # the rest of the file reads as before
        b0 = gb.GameDataBin(data)
        self.assertEqual([b0.key(r) for r in b0.table("容姿情報").records()], [b.key(r) for r in recs][:len(self.FACES)])

    def test_nothing_to_do(self):
        data = asset_table(self.ENTRIES, self.FACES)
        out, changes = ra.apply_assets(data, [], [])
        self.assertEqual(out, data)
        self.assertEqual(changes, [])


class TestCutscenes(unittest.TestCase):
    """Steps 3 and 4 of apply_assets: the portraits Prologue Ch. 2's cutscene names, and the chapter flags (AID_x冥将)."""
    read = TestUnderworldForms.read
    ENTRIES = [
        ("e0", [["AID_ブレザ"]], None, []),
        ("e1", [["AID_ブレザ", "SID_冥界兵"], ["PID_冥将_ブレザ"]], "ブレザ冥闘士", ["SID_冥界兵"]),   # the template
        ("e2", [["AID_カイ"]], "カイ", []),
        ("e3", [["AID_カイ", "SID_冥界兵"], ["AID_カイ", "AID_カイ冥将"], ["PID_冥将_カイ"]], "カイ冥闘士", ["SID_冥界兵"]),
        ("e4", [["AID_レダ"]], "レダ", []),
        ("e5", [["AID_レダ", "SID_冥界兵"], ["AID_レダ", "AID_レダ冥将"]], "レダ冥闘士", ["SID_冥界兵"]),
        ("e6", [], "レダ冥闘士", ["SID_冥界兵"]),                                                 # a named look entry (レダ冥将)
        ("e7", [["AID_コウカ"]], "コウカ", []),                                                 # Hong Hua: living only
        ("e8", [["AID_ダグザ", "AID_ダグザ竜_冥将"]], "ダグザ竜冥闘士", []),                         # no SID_冥界兵 beside it: not a flag
    ]
    FACES = [("FID_ブレザ冥闘士", "Bre0", "168", 1), ("FID_カイ", "Kai0", "017", 0), ("FID_カイ冥闘士", "Kai9", "017", 1),
             ("FID_レダ", "Led0", "023", 0), ("FID_レダ冥闘士", "Led9", "023", 1), ("FID_コウカ", "Kou0", "107", 0)]

    def test_lord_played_by_another(self):
        data = asset_table(self.ENTRIES, self.FACES)
        swaps = {"AID_カイ": "AID_コウカ", "AID_コウカ": "AID_ダグザ", "AID_ダグザ": "AID_カイ"}
        out, changes = ra.apply_assets(data, [], ["コウカ"], swaps, ["カイ冥闘士", "レダ冥闘士"])
        b, entries, faces = self.read(out)
        # the cutscene's FID_カイ冥闘士 shows Hong Hua's new Underworld portrait; Cai's own, for his look in battle, is a copy
        self.assertEqual(faces["FID_カイ冥闘士"], ("Kou0", "107", 1))
        self.assertEqual(faces["FID_カイ冥闘士本人"], ("Kai9", "017", 1))
        self.assertEqual(faces["FID_コウカ冥闘士"], ("Kou0", "107", 1))
        self.assertEqual(entries[3], ([["AID_カイ", "SID_冥界兵"], ["AID_カイ", "SID_冥界兵"], ["PID_冥将_カイ"]], "カイ冥闘士本人",
                                      ["SID_冥界兵"]))
        # Leda's slot is not replaced: her portrait, flag and looks stay
        self.assertEqual(faces["FID_レダ冥闘士"], ("Led9", "023", 1))
        self.assertNotIn("FID_レダ冥闘士本人", faces)
        self.assertEqual(entries[5:7], [(self.ENTRIES[5][1], "レダ冥闘士", ["SID_冥界兵"]), ([], "レダ冥闘士", ["SID_冥界兵"])])
        self.assertEqual(entries[8], (self.ENTRIES[8][1], "ダグザ竜冥闘士", []))
        # whoever plays Cai is Underworld while his flag is set
        self.assertEqual(entries[len(self.ENTRIES):], [([["AID_コウカ", "SID_冥界兵"]], "コウカ冥闘士", ["SID_冥界兵"]),
                                                       ([["AID_コウカ", "AID_カイ冥将"]], "コウカ冥闘士", ["SID_冥界兵"])])
        self.assertIn("FID_カイ冥闘士 shows コウカ冥闘士", changes)
        self.assertEqual({n for _, n in b.labels if n.startswith("FID_")}, set(faces))

    def test_lords_swap(self):
        # Cai and Leda play each other: each portrait shows the other's vanilla one, read before either was written
        data = asset_table(self.ENTRIES, self.FACES)
        out, changes = ra.apply_assets(data, [], [], {"AID_カイ": "AID_レダ", "AID_レダ": "AID_カイ"}, ["カイ冥闘士", "レダ冥闘士"])
        b, entries, faces = self.read(out)
        self.assertEqual(faces["FID_カイ冥闘士"], ("Led9", "023", 1))
        self.assertEqual(faces["FID_レダ冥闘士"], ("Kai9", "017", 1))
        self.assertEqual(faces["FID_カイ冥闘士本人"], ("Kai9", "017", 1))
        self.assertEqual(faces["FID_レダ冥闘士本人"], ("Led9", "023", 1))
        self.assertEqual([x[1] for x in entries[3:7]], ["カイ冥闘士本人", "レダ", "レダ冥闘士本人", "レダ冥闘士本人"])
        self.assertEqual(entries[len(self.ENTRIES):], [([["AID_レダ", "AID_カイ冥将"]], "レダ冥闘士本人", ["SID_冥界兵"]),
                                                       ([["AID_カイ", "AID_レダ冥将"]], "カイ冥闘士本人", ["SID_冥界兵"])])

    def test_voiceless_replacement(self):
        # Katarina has no voice: the portrait the cutscene names loses its voice too, and the copy keeps Leda's
        faces = self.FACES + [("FID_カタリナ", None, "184", 5)]
        entries = self.ENTRIES + [("e9", [["AID_カタリナ"]], "カタリナ", [])]
        data = asset_table(entries, faces)
        out, changes = ra.apply_assets(data, [], ["カタリナ"], {"AID_レダ": "AID_カタリナ"}, ["カイ冥闘士", "レダ冥闘士"])
        b, _, got = self.read(out)
        self.assertEqual(got["FID_レダ冥闘士"], (None, "184", 1))
        self.assertEqual(got["FID_レダ冥闘士本人"], ("Led9", "023", 1))
        self.assertEqual(got["FID_カタリナ冥闘士"], (None, "184", 1))
        self.assertIn("FID_レダ冥闘士 shows カタリナ冥闘士", changes)
        self.assertNotIn(next(r for r in b.table("容姿情報").records() if b.key(r) == "FID_レダ冥闘士") + 0x20, b.ptrs)

    def test_no_mapping(self):
        data = asset_table(self.ENTRIES, self.FACES)
        self.assertEqual(ra.apply_assets(data, [], [], None), (data, []))

    def test_asset_swaps(self):
        p = ru.Person(person(ROWS))
        kai, tro, lin = p.find("Kai"), p.find("Tro"), p.find("Lin")
        self.assertEqual(ru.asset_swaps([(kai, tro), (tro, kai), (lin, lin)]), {"AID_カイ": "AID_トロイア", "AID_トロイア": "AID_カイ"})


class TestPart3(unittest.TestCase):
    """Step 7 of apply_assets: Part 3 Underworld portraits, and the keyword on a vanilla Underworld look entry without one."""
    read = TestUnderworldForms.read
    ENTRIES = [
        ("e0", [["AID_ブレザ"]], None, []),
        ("e1", [["AID_ブレザ", "SID_冥界兵"], ["PID_冥将_ブレザ"]], "ブレザ冥闘士", ["SID_冥界兵"]),   # the template
        ("e2", [["AID_ノクチュラ"]], "ノクチュラ", []),                                         # Noctula: an Underworld form from step 2
        ("e3", [["AID_ノクチュラ", "3部"]], "ノクチュラ３部", []),
        ("e4", [["AID_カイ"]], "カイ", []),                                                   # Cai: a vanilla Underworld look
        ("e5", [["AID_カイ", "3部"]], "カイ３部", []),
        ("e6", [["AID_カイ", "SID_冥界兵"], ["AID_カイ", "AID_カイ冥将"]], "カイ冥闘士", ["SID_冥界兵"]),
        ("e7", [["AID_サラン"]], "サラン", []),
        ("e8", [["AID_サラン", "3部"]], "サラン３部", []),
        ("e9", [["AID_サラン", "SID_冥界兵"]], "サラン冥闘士", []),                               # Sarang: no keyword in vanilla
        ("e10", [["AID_ファビオ"]], "ファビオ", []),
        ("e11", [["AID_ファビオ", "3部"]], "ファビオ３部", []),                                   # Fabio: the same face in Part 3
        ("e12", [["AID_ファビオ", "SID_冥界兵"]], "ファビオ冥闘士", ["SID_冥界兵"]),
        ("e13", [["AID_ゴライアス", "3部"]], "ゴライアス３部", []),                                # no Underworld look: left alone
        ("e14", [["AID_カイ", "3部", "デモ"]], "カイ３部", []),                                   # not exactly "AID_x & 3部"
    ]
    FACES = [("FID_ブレザ冥闘士", "Bre0", "168", 1), ("FID_ノクチュラ", "Noc0", "090", 0), ("FID_ノクチュラ３部", "Noc0", "090Later5y", 0),
             ("FID_カイ", "Kai0", "017", 0), ("FID_カイ３部", "Kai0", "017Later5y", 0), ("FID_カイ冥闘士", "Kai9", "017", 1),
             ("FID_サラン", "Sar0", "052", 0), ("FID_サラン３部", "Sar0", "052Later5y", 0), ("FID_サラン冥闘士", "Sar0", "052", 1),
             ("FID_ファビオ", "Fab0", "032", 0), ("FID_ファビオ３部", "Fab0", "032", 0), ("FID_ファビオ冥闘士", "Fab0", "032", 1),
             ("FID_ゴライアス３部", "Gol0", "029Later5y", 0)]

    def test_part3(self):
        out, changes = ra.apply_assets(asset_table(self.ENTRIES, self.FACES), [], ["ノクチュラ"], cutscene_faces=[])
        _, entries, faces = self.read(out)
        self.assertEqual(faces["FID_ノクチュラ３部冥闘士"], ("Noc0", "090Later5y", 1))
        self.assertEqual(faces["FID_カイ３部冥闘士"], ("Kai9", "017Later5y", 1))      # Cai's Underworld voice (Kai9), not Kai0
        self.assertEqual(faces["FID_サラン３部冥闘士"], ("Sar0", "052Later5y", 1))      # her Underworld one is Sar0 here
        self.assertNotIn("FID_ファビオ３部冥闘士", faces)
        self.assertNotIn("FID_ゴライアス３部冥闘士", faces)
        added = entries[len(self.ENTRIES):]
        kw = ["SID_冥界兵"]
        self.assertEqual(added, [([["AID_ノクチュラ", "SID_冥界兵"]], "ノクチュラ冥闘士", kw),
                                 ([["AID_ノクチュラ", "SID_冥界兵", "3部"]], "ノクチュラ３部冥闘士", kw),
                                 ([["AID_カイ", "SID_冥界兵", "3部"]], "カイ３部冥闘士", kw),
                                 ([["AID_サラン", "SID_冥界兵", "3部"]], "サラン３部冥闘士", kw)])
        # the Underworld looks of the characters given a Part 3 one: not in Part 3 (Sarang's: the undead model too); Fabio's as it was
        self.assertEqual(entries[9], ([["AID_サラン", "SID_冥界兵", "!3部"]], "サラン冥闘士", kw))
        self.assertEqual(entries[6], ([["AID_カイ", "SID_冥界兵", "!3部"], ["AID_カイ", "AID_カイ冥将", "!3部"]], "カイ冥闘士", kw))
        self.assertEqual(entries[12], (self.ENTRIES[12][1], "ファビオ冥闘士", kw))
        self.assertEqual(sorted(c for c in changes if c.endswith("not in Part 3")),
                         ["look entry 6: not in Part 3", "look entry 9: not in Part 3"])
        self.assertIn("AID_ファビオ: Part 3 face already Underworld", changes)
        self.assertIn("サラン冥闘士: undead model", changes)


    def test_generals(self):
        # step 8: Cai's speaker record PID_冥将_カイ wears Noctula (Cai's slot replaced by her); Sarang's general is not replaced
        entries = list(self.ENTRIES)
        entries[6] = ("e6", [["AID_カイ", "SID_冥界兵"], ["AID_カイ", "AID_カイ冥将"], ["PID_冥将_カイ"]], "カイ冥闘士", ["SID_冥界兵"])
        entries[9] = ("e9", [["AID_サラン", "SID_冥界兵"], ["PID_冥将_サラン"]], "サラン冥闘士", [])
        out, changes = ra.apply_assets(asset_table(entries, self.FACES), [], ["ノクチュラ"], swaps={"AID_カイ": "AID_ノクチュラ"},
                                       cutscene_faces=[], generals={"PID_冥将_カイ": "AID_カイ"})
        _, got, _ = self.read(out)
        kw = ["SID_冥界兵"]
        self.assertEqual(got[6][0], [["AID_カイ", "SID_冥界兵", "!3部"], ["AID_カイ", "SID_冥界兵", "!3部"],   # step 4: the flag
                                     ["PID_冥将_カイ", "!3部", "AID_カイ"]])     # only while the record still wears Cai
        self.assertEqual(got[9][0], [["AID_サラン", "SID_冥界兵", "!3部"], ["PID_冥将_サラン", "!3部"]])
        added = got[len(entries):]
        self.assertEqual(added[-2:], [([["PID_冥将_カイ"]], "ノクチュラ冥闘士", kw), ([["PID_冥将_カイ", "3部"]], "ノクチュラ３部冥闘士", kw)])
        self.assertEqual(ra.generals_line(changes),
                         "randomizer: AssetTable.bin: Underworld generals: 1 speaker alternatives need their own look, 2 look entries added")


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestPart3InGame(unittest.TestCase):
    """The game's own AssetTable.bin: each of the 44 characters with a Part 3 face of their own gets a tinted copy (and Maria one of
    Martila's), shown by a look entry after every one of its Underworld entries; every vanilla "AID_x & SID_冥界兵" entry with a look has
    the keyword."""

    def test_part3(self):
        with open(os.path.join(ROMFS, "GameData", "AssetTable.bin"), "rb") as fh:
            vanilla = fh.read()
        out, changes = ra.apply_assets(vanilla)
        b = gb.GameDataBin(out)
        t, f = b.table("アセットテーブル"), b.table("容姿情報")
        f_cond, f_look, f_kw = (t.field(n).off for n in ("条件", "容姿", "キーワード"))
        f_face, f_special = f.field("フェイス").off, f.field("特殊").off
        f_anim = t.field("アニメ").off

        def strs(at):
            n, arr = b.u32(at) & 0xFFFF, b.ptr(at + 8)
            return [] if arr is None else [b.string(arr + 8 * i) for i in range(n)]
        entries = []
        for r in t.records():
            word, arr = b.u32(r + f_cond), b.ptr(r + f_cond + 8)
            alts = [] if arr is None else [strs(arr + (word >> 16) * i) for i in range(word & 0xFFFF)]
            entries.append((alts, b.string(r + f_look), strs(r + f_kw)))
        anims = {b.string(r + f_look): strs(r + f_anim) for r in t.records()}
        faces = {b.key(r): (None, b.string(r + f_face), b.d[gb.HEADER + r + f_special]) for r in f.records()}
        new = [k for k in faces if k.endswith("３部冥闘士")]
        self.assertEqual(len(new), 44)
        for k in new:
            self.assertEqual(faces[k][1], faces[k[:-len("冥闘士")]][1])
            self.assertEqual(faces[k][2], 1)
        self.assertEqual(sorted(c for c in changes if c.endswith("Part 3 face already Underworld")),
                         ["AID_ギルキルス: Part 3 face already Underworld", "AID_コウカ: Part 3 face already Underworld",
                          "AID_ファビオ: Part 3 face already Underworld"])
        for i, (alts, look, kws) in enumerate(entries):
            if len(alts) == 1 and len(alts[0]) == 3 and alts[0][1:] == ["SID_冥界兵", "3部"]:
                last = max(j for j, (a, l, _) in enumerate(entries)       # after every one that has a look (step 6's motions may follow)
                           if j != i and l and any(x[:2] == [alts[0][0], "SID_冥界兵"] for x in a))
                self.assertGreater(i, last, look)
                self.assertEqual(kws, ["SID_冥界兵"])
            if look and any(len(a) == 2 and a[0].startswith("AID_") and a[1] == "SID_冥界兵" for a in alts):
                self.assertEqual(kws, ["SID_冥界兵"], look)
        # the vanilla-undead characters' Underworld looks are not for Part 3: 14 of them (not Fabio's, not Gilkirus's, not Maria's: her
        # Part 3 look is Martila's, PART3_EXTRA, and her Underworld entry sets no model), the tinted copy Martila's face
        guarded = sorted(look for alts, look, _ in entries if alts and look and all(a[-1] == "!3部" for a in alts) and look.endswith("冥闘士"))
        self.assertEqual(len(guarded), 14)
        self.assertNotIn("マリア冥闘士", guarded)
        self.assertEqual(faces["FID_マルティラ冥闘士"][1:], ("105", 1))
        self.assertIn(([["AID_マーナ", "SID_冥界兵", "3部"]], "マルティラ冥闘士", ["SID_冥界兵"]), entries)
        self.assertNotIn("ファビオ冥闘士", guarded)
        self.assertNotIn("ギルキルス冥闘士", guarded)
        self.assertEqual(anims["レダ３部冥闘士"], ["AB_023bFA_W0"])           # their Underworld Blaze Arts motions follow
        self.assertEqual(anims["タリムーン３部冥闘士"], ["AB_020bMA_W0"])
        self.assertEqual(anims["カイ３部冥闘士"], [])


class TestFootSets(unittest.TestCase):
    ENTRIES = [
        ([["SID_歩兵", "AID_ゴライアス", "!重装移動"]], ["AB_720MA_W#"], None),          # 0: the template (condition and animations only)
        ([["AID_ダグザ"]], ["AE_001M", "AB_001MA_W#"], "CD_001"),                      # 1: a model too: the set moves
        ([["AID_グラディウス"]], ["AE_119M"], "CD_119"),                                 # 2: Gladius's plain entry (a look key)
        ([["AID_グラディウス", "デフォルト衣装", "剣"]], ["AB_119MA_W1"], None),            # 3: animations only: guarded in place
        ([["AID_マーナ", "JID_無職"], ["AID_マーナ", "デフォルト衣装"], ["AID_マーナ", "デモ"]], ["AB_104FA_W#"], "CD_104"),
        ([["短斧", "男", "SID_歩兵", "!重装移動"]], ["AB_W05MA_W3"], None),               # 5, 6: later: again after Dagda's and Maria's
        ([["ロンスカ", "男"], ["AID_グラディウス", "マント"]], ["AE_x", "AB_700MA_W#"], None),
        ([["AID_ロクサーナ"]], ["AB_999FA_W0"], None),                                   # 7: another look's: not again
        ([["AID_カストール", "JID_ガーディアン", "槍"]], ["AB_110MA_W2"], None),            # 8: a class term already: left alone
        ([["男", "ダンジョン"]], ["AE_999M"], None),                                     # 9: no body animations: not again
        ([["AID_マーナ"]], ["AE_104F"], "HD_104"),                                       # 10, 11: plain entries (look keys)
        ([["AID_カストール"]], ["AE_110M"], "HD_110"),
    ]

    def test_entries(self):
        out, changes = ra.apply_assets(anim_asset_table(self.ENTRIES), looks=[], forms=[], cutscene_faces=[])
        got = look_entries(out)
        self.assertEqual(got[1], ([["AID_ダグザ"]], ["AE_001M"], "CD_001"))
        self.assertEqual(got[3], ([["AID_グラディウス", "デフォルト衣装", "剣"] + GUARD], ["AB_119MA_W1"], None))
        self.assertEqual(got[4], (self.ENTRIES[4][0], [], "CD_104"))
        for i in (0, 2, 5, 6, 7, 8, 9, 10, 11):
            self.assertEqual(got[i], self.ENTRIES[i])
        # the new entries, in FOOT_SETS's order: Dagda's set and the later entries again (3 for Gladius, an alternative this look has
        # not: left out; 7 another look's), then Maria's likewise
        self.assertEqual(got[12:], [
            ([["AID_ダグザ"] + GUARD], ["AB_001MA_W#"], None),
            ([["短斧", "男", "SID_歩兵", "!重装移動", "AID_ダグザ"]], ["AB_W05MA_W3"], None),
            ([["ロンスカ", "男", "AID_ダグザ"]], ["AB_700MA_W#"], None),
            ([["AID_マーナ", "JID_無職"], ["AID_マーナ", "デフォルト衣装"] + GUARD, ["AID_マーナ", "デモ"]], ["AB_104FA_W#"], None),
            ([["短斧", "男", "SID_歩兵", "!重装移動", "AID_マーナ"]], ["AB_W05MA_W3"], None),
            ([["ロンスカ", "男", "AID_マーナ"]], ["AB_700MA_W#"], None),
        ])
        self.assertEqual(ra.foot_line(changes),
                         "randomizer: AssetTable.bin: on foot only: 1 look entries guarded, 2 moved to new ones, 4 re-added after them")

    def test_no_animation_field(self):
        data = asset_table([("", [["AID_マーナ"]], None, [])], [("FID_カイ", "Kai0", "017_Std", 0)])
        out, changes = ra.apply_assets(data, looks=[], forms=[], cutscene_faces=[])
        self.assertEqual(out, data)
        self.assertEqual(changes, [])


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestFootSetsInGame(unittest.TestCase):
    """The game's own AssetTable.bin and AnimSet.bin: which set each motion comes from, for each FOOT_SETS character, in contexts drawn
    from the terms that matter (the entries' later sets override earlier ones, motion by motion). On foot (SID_歩兵, not armoured)
    nothing changes; with no class term at all (mounted, flying), none of the character's own on-foot sets is left."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROMFS, "GameData", "AssetTable.bin"), "rb") as fh:
            cls.vanilla = fh.read()
        cls.edited, _ = ra.apply_assets(cls.vanilla, looks=[], forms=[], cutscene_faces=[])
        with open(os.path.join(ROMFS, "GameData", "AnimSet.bin"), "rb") as fh:
            a = gb.GameDataBin(fh.read())
        t = next(iter(a.tables()))
        cls.sets = {}
        for rec in t.records():
            r = a.record(t, rec)
            cls.sets[a.key(rec)] = {m for m, v in r.items() if m not in ("$key", "兵種名") and v not in (None, "", 0)}

    def motions(self, s):
        """{(weapon slot, motion): s} for every motion set s has"""
        out = {}
        for w in range(8):
            name = s[:-1] + str(w) if s.endswith("#") else s
            if name[-1] == str(w):
                out.update({(w, m): s for m in self.sets.get(name, ())})
        return out

    def prepared(self, data):
        """The look entries as resolve() reads them (worked out once, not in each of its thousands of calls): each condition as the terms
        it needs and the terms it must not have, and the motions the entry's sets give."""
        out = []
        for alts, anims, _ in look_entries(data):
            won = {}
            for s in anims:
                won.update(self.motions(s))
            out.append(([({t for t in alt if not t.startswith("!")}, {t[1:] for t in alt if t.startswith("!")}) for alt in alts], won))
        return out

    def resolve(self, entries, ctx):
        won = {}
        for alts, motions in entries:
            if any(need <= ctx and unwanted.isdisjoint(ctx) for need, unwanted in alts):
                won.update(motions)
        return won

    def test_motions(self):
        import random
        vanilla, edited = self.prepared(self.vanilla), self.prepared(self.edited)
        terms = ["SID_歩兵", "重装移動", "騎馬移動", "デフォルト衣装", "デモ", "拠点", "JID_無職", "短斧", "ロンスカ", "ロンスカデフォ",
                 "ダンジョン", "SID_冥界兵", "剣", "槍", "黒魔", "AID_ラクシャ", "AID_イリアナ", "AID_マリア冥将"]
        rnd = random.Random(1)
        for aid, sets in ra.FOOT_SETS.items():
            for sex in ("男", "女"):
                for _ in range(600):
                    ctx = {aid, sex} | {t for t in terms if rnd.random() < 0.4}
                    before, after = self.resolve(vanilla, ctx), self.resolve(edited, ctx)
                    if "SID_歩兵" in ctx and "重装移動" not in ctx:
                        self.assertEqual(before, after, (aid, sorted(ctx)))
                    elif not ctx & {"SID_歩兵", "デモ", "拠点", "JID_無職"}:
                        mine = {k: s for k, s in after.items() if s in sets and k[1] in LOCO}
                        self.assertEqual(mine, {}, (aid, sorted(ctx)))
                        for k, s in after.items():
                            if s not in sets:
                                self.assertEqual(before.get(k), s, (aid, sorted(ctx), k)) if before.get(k) not in sets else None


class TestOutfits(unittest.TestCase):
    G = list(ra.OUTFIT_GATE)
    ENTRIES = [
        ([["SID_歩兵", "AID_ゴライアス", "!重装移動"]], ["AB_720MA_W#"], None, None, None, [], []),          # 0: the template
        ([["JID_闘士", "男"]], [], "CD_304#", "Boots", "MetalArmor1", [], []),                           # 1: a class entry
        ([["AID_ドレイク"]], [], "CD_400a", "Boots", "Clothes2", [], ["AC_400a(Jnt_C_Head)"]),           # 2: Drake's own
        ([["AID_ドレイク", "SID_冥界兵"]], [], None, None, None, [], []),                                 # 3: later: stays after O
        ([["AID_コーエン"]], ["AB_175MA_W0", "AE_175M"], "CD_418d", "Boots", "MetalClothes1", ["Eff_A (Jnt_L_Foot)"],
         ["AC_175(Jnt_C_Head)", "null(Loc_C_Quiver)"]),                                                # 4: Cohen's own
        ([["AID_ザーコネ"]], ["AE_094M"], None, None, None, [], ["null(Jnt_C_Head)"]),                    # 5: playable: no body
        ([["AID_ゴライアス"]], [], "CD_029", "BarefootH", "MetalArmor3", [], []),                         # 6: not in the list
        ([["AID_ダグザ", "SID_歩兵", "!重装移動"], ["男", "ダンジョン"]], ["AB_001MA_W#"], None, None, None, [], []),   # 7: Dagda's set
        ([["AID_ダグザ", "デフォルト衣装", "SID_歩兵"]], ["AB_001MA_W#"], None, None, None, [], []),         # 8: already gated
        ([["AID_ダグザ"], ["AID_ダグザ", "Spine"]], ["AE_001M"], "CD_001", "Barefoot", "Clothes3", [], []),   # 9: Dagda's own
    ]

    def test_outfits(self):
        out, changes = ra.apply_outfits(outfit_asset_table(self.ENTRIES), looks=["ドレイク", "コーエン", "ダグザ"])
        got, heads = outfit_entries(out)
        x = self.ENTRIES
        nothing = (None, None, None, [])
        self.assertEqual(got, [
            x[0], x[1],
            ([["AID_ドレイク"]], [], *nothing, ["null(Jnt_C_Head)"]),
            ([["AID_ドレイク", g] for g in self.G], [], "CD_400a", "Boots", "Clothes2", [], ["AC_400a(Jnt_C_Head)"]),
            x[3],
            ([["AID_コーエン"]], ["AE_175M"], *nothing, ["null(Jnt_C_Head)", "null(Loc_C_Quiver)"]),
            ([["AID_コーエン", g] for g in self.G], ["AB_175MA_W0"], "CD_418d", "Boots", "MetalClothes1", ["Eff_A (Jnt_L_Foot)"],
             ["AC_175(Jnt_C_Head)"]),
            x[5], x[6],
            ([["AID_ダグザ", "SID_歩兵", "!重装移動", "デフォルト衣装"], ["男", "ダンジョン"]], ["AB_001MA_W#"], *nothing, []),
            x[8],
            ([["AID_ダグザ"], ["AID_ダグザ", "Spine"]], ["AE_001M"], *nothing, []),
            ([["AID_ダグザ", g] for g in self.G] + [["AID_ダグザ", "Spine", g] for g in self.G], [], "CD_001", "Barefoot", "Clothes3",
             [], []),
        ])
        # the headers follow the positions: index, and the rows the builder gave (3, 4, ...), the last + 1, + 2, + 3 for the new ones
        self.assertEqual(heads, [(0x10000 | i, (3 + i) << 16) for i in range(len(got))])
        self.assertEqual(ra.outfit_line(changes, out).split(" (fnv1a64")[0],
                         "randomizer: AssetTable.bin: class outfits: 3 looks, 1 animation entries with the personal outfit only, 0 second "
                         "Eshmel hood entries, 0 hooded heads in a class, 0 skipped")

    def test_foot_only(self):
        """FOOT_DEFAULT_LOOKS: Maria's own on-foot sets get the personal outfit gate, her outfit stays where it is."""
        entries = [self.ENTRIES[0],
                   ([["AID_マーナ"]], [], None, None, None, [], []),                                              # her own: no body
                   ([["AID_マーナ", "SID_冥界兵", "SID_歩兵", "!重装移動"], ["AID_マーナ", "デモ"]], ["AB_104bFA_W#"], None, None, None,
                    [], []),
                   ([["AID_マーナ", g] for g in self.G], ["AB_104FA_W#"], "CD_104", None, None, [], [])]          # gated already
        out, changes = ra.apply_outfits(outfit_asset_table(entries), looks=[], foot=["マーナ"])
        got, _ = outfit_entries(out)
        self.assertEqual(got[2][0], [["AID_マーナ", "SID_冥界兵", "SID_歩兵", "!重装移動", "デフォルト衣装"], ["AID_マーナ", "デモ"]])
        self.assertEqual([got[0], got[1], got[3]], [entries[0], entries[1], entries[3]])
        self.assertEqual(changes, ["look entry 2: AB_104bFA_W# with the personal outfit only"])

    def test_nothing_to_do(self):
        data = outfit_asset_table(self.ENTRIES)
        out, changes = ra.apply_outfits(data, looks=["ザーコネ", "ハリソン"])     # no body in its own entry; none at all
        self.assertEqual(out, data)
        self.assertEqual(changes, ["AID_ザーコネ: skipped", "AID_ハリソン: skipped"])
        data = asset_table([("", [["AID_ドレイク"]], None, [])], [("FID_カイ", "Kai0", "017_Std", 0)])
        self.assertEqual(ra.apply_outfits(data), (data, []))                       # not the fields this reads

    def test_hood(self):
        """The second Eshmel's alternatives in Eshmel's hood entries get the gate, in their place; Eshmel's stay as they are."""
        hood = ["AID_イシュマール", "AID_イシュマールフード", "女", "身体B", "!AID_フード無し"]
        entries = [self.ENTRIES[0],
                   ([hood, ["AID_カスミ", "!AID_フード無し"], ["AID_カスミ", "デモ"]], [], "CD_IsmF01 (-A)", None, None, [], []),
                   ([["AID_イシュマール", "女", "身体B", "マント無し"], ["AID_カスミ", "マント無し"]], [], "CD_IsmF01 (-AB)", None, None,
                    [], [])]           # no hood alternative: left as it is
        out, changes = ra.apply_outfits(outfit_asset_table(entries), looks=[])
        got, _ = outfit_entries(out)
        self.assertEqual(got[1][0], [hood] + [["AID_カスミ", "!AID_フード無し", g] for g in self.G] + [["AID_カスミ", "デモ"]])
        self.assertEqual(got[1][1:], entries[1][1:])
        self.assertEqual([got[0], got[2]], [entries[0], entries[2]])
        self.assertEqual(changes, ["look entry 1: the second Eshmel's hood, personal outfit only"])


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestOutfitsInGame(unittest.TestCase):
    """The game's AssetTable.bin after apply_assets: only the 28 own entries, the 7 animation entries and the 28 new entries change;
    in a class each look wears a class outfit, with the personal outfit (cutscenes, the hub, no class) its own as before."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROMFS, "GameData", "AssetTable.bin"), "rb") as fh:
            cls.before, _ = ra.apply_assets(fh.read())
        cls.after, cls.changes = ra.apply_outfits(cls.before)

    @staticmethod
    def wears(entries, ctx):
        body = None
        for alts, _, b, *_ in entries:
            if b and any(alt and all((t[1:] not in ctx) if t.startswith("!") else (t in ctx) for t in alt) for alt in alts):
                body = b
        return body

    def test_entries(self):
        before, _ = outfit_entries(self.before)
        after, heads = outfit_entries(self.after)
        self.assertEqual(len(after), len(before) + len(ra.OUTFIT_LOOKS))
        self.assertEqual(heads, [(0x10000 | i, h) for i, (_, h) in enumerate(heads)])
        self.assertEqual(ra.outfit_line(self.changes, self.after).split(" (fnv1a64")[0],
                         "randomizer: AssetTable.bin: class outfits: 28 looks, 7 animation entries with the personal outfit only, 0 second "
                         "Eshmel hood entries, 0 hooded heads in a class, 0 skipped")
        owns = {"AID_" + n for n in ra.OUTFIT_LOOKS}
        gated_looks = owns | {"AID_" + n for n in ra.FOOT_DEFAULT_LOOKS}
        j = changed = gated = 0
        for i, e in enumerate(after):
            if any(len(alt) == 2 and alt[0] in owns and alt[1] in ra.OUTFIT_GATE for alt in e[0]) and e[2]:
                continue                                    # a new entry O (checked below)
            old = before[j]
            j += 1
            if e == old:
                continue
            if [alt for alt in old[0] if len(alt) == 1] and old[0][0][0] in owns:
                changed += 1
                self.assertEqual((e[0], e[2], e[3], e[4], e[5]), (old[0], None, None, None, []))
                self.assertTrue(all(a.startswith("null(") for a in e[6]))
                self.assertEqual(e[1], [s for s in old[1] if not s.startswith("AB_")])
                o = after[i + 1]
                self.assertEqual(o[0], [alt + [g] for alt in old[0] for g in ra.OUTFIT_GATE])
                self.assertEqual(o[2:6], old[2:6])
                self.assertEqual(o[1], [s for s in old[1] if s.startswith("AB_")])
                self.assertEqual(o[6], [a for a in old[6] if not a.startswith("null(")])
            else:
                gated += 1
                self.assertEqual((e[1:]), old[1:])
                self.assertEqual(e[0], [alt + ["デフォルト衣装"] if any(t in gated_looks for t in alt) and
                                        not any(g in alt for g in ra.OUTFIT_GATE) else alt for alt in old[0]])
        # 3 of OUTFIT_LOOKS', 4 of FOOT_DEFAULT_LOOKS' (Maria's living and Underworld sets, Castor's, Zenzel's; Gladius's has it already)
        self.assertEqual((j, changed, gated), (len(before), 28, 7))

    def test_hood(self):
        """With the hooded second Eshmel, her alternatives in Eshmel's two hood entries (the hood with its head, the hooded body) get
        the gate: in a class she wears the class outfit and no hood; with the personal outfit her hooded look, as before."""
        with open(os.path.join(ROMFS, "GameData", "AssetTable.bin"), "rb") as fh:
            before, _ = ra.apply_assets(fh.read(), kasumi=ru.draw_kasumi(1, hood=True))
        after, changes = ra.apply_outfits(before)
        self.assertIn(", 2 second Eshmel hood entries, 1 hooded heads in a class, ", ra.outfit_line(changes, after))
        b, a = outfit_entries(before)[0], outfit_entries(after)[0]
        owns = {"AID_" + n for n in ra.OUTFIT_LOOKS}
        own = [e for e in a if e[2] and any(len(alt) == 2 and alt[0] in owns and alt[1] in ra.OUTFIT_GATE for alt in e[0])]
        not_gate = ["!" + g for g in ra.OUTFIT_GATE]
        eyes = [i for i, e in enumerate(a) if e[0] and all(alt[0] == ru.KASUMI_AID and alt[-4:] == not_gate for alt in e[0])]
        self.assertEqual(len(eyes), 1)
        # E: right after the hood entry of her hairstyle, her alternatives there in a class; no model, sets, footprints or accessories
        self.assertTrue(any(ru.ESHMEL_HOOD in alt for alt in a[eyes[0] - 1][0]))
        self.assertEqual(a[eyes[0]][1:], ([], None, None, None, [], []))
        hooded_alts = [alt[:-1] for alt in a[eyes[0] - 1][0] if alt[0] == ru.KASUMI_AID and alt[-1] == ra.OUTFIT_GATE[0]]
        self.assertEqual([alt[:-4] for alt in a[eyes[0]][0]], hooded_alts)
        a = [e for i, e in enumerate(a) if e not in own and i != eyes[0]]    # without the new entries, the rest lines up
        self.assertEqual(len(a), len(b))
        hooded = [i for i, e in enumerate(b) if any(ru.ESHMEL_HOOD in alt for alt in e[0]) and e != a[i]]
        self.assertEqual(len(hooded), 2)
        for i in hooded:
            self.assertEqual(a[i][1:], b[i][1:])
            self.assertEqual([alt for alt in a[i][0] if ru.KASUMI_AID not in alt], [alt for alt in b[i][0] if ru.KASUMI_AID not in alt])
            self.assertTrue(all(any(g in alt for g in ra.OUTFIT_GATE) for alt in a[i][0] if ru.KASUMI_AID in alt))
        ctx = {ru.KASUMI_AID, "女", "JID_ドルイド"}
        self.assertTrue(self.wears(outfit_entries(after)[0], ctx).startswith("CD_4"))
        self.assertEqual(self.wears(outfit_entries(before)[0], ctx), "CD_IsmF01 (-A)")
        for extra in ({"デフォルト衣装"}, {"デモ", "デフォルト衣装"}, {"拠点"}):
            self.assertEqual(self.wears(outfit_entries(after)[0], ctx | extra), "CD_IsmF01 (-A)")
        # her head in a class: the copy of her plain one with the hood's glowing eyes (HD_KsmF01); with the hood, the hooded head
        bb = gb.GameDataBin(after)
        t = bb.table("アセットテーブル")
        f_head = t.field("頭モデル").off
        heads = [(bb.string(r + f_head), e[0]) for r, e in zip(t.records(), outfit_entries(after)[0])]

        def head(context):
            got = None
            for h, alts in heads:
                if h and any(alt and all((x[1:] not in context) if x.startswith("!") else (x in context) for x in alt) for alt in alts):
                    got = h
            return got
        self.assertEqual(head(ctx), "HD_" + ra.KASUMI_EYE_COPY)
        self.assertEqual(head(ctx | {"デフォルト衣装"}), "HD_" + ra.KASUMI_EYE_SOURCE + "f")

    def test_eye_files(self):
        """Her glowing head's two files: the model is her plain head's as it is (no edit; it keeps its own name inside), the material
        differs only in the two eye values, which are the hooded head's; its eye colour multiplier stays the plain head's."""
        import inspect_romfs
        import struct

        def read(path):
            with open(os.path.join(ROMFS, path), "rb") as fh:
                return inspect_romfs.unzstd(fh.read())
        paths = ra.kasumi_eye_paths()
        self.assertEqual(sorted(paths), ["Character/HD/KsmF01/HD_KsmF01.bfres.zst", "Character/HD/KsmF01/HD_KsmF01.matb.zst"])
        self.assertEqual(paths["Character/HD/KsmF01/HD_KsmF01.bfres.zst"], "Character/HD/IsmF01/HD_IsmF01.bfres.zst")
        self.assertIn(b"\x09\x00HD_IsmF01\x00", read(paths["Character/HD/KsmF01/HD_KsmF01.bfres.zst"]))
        self.assertFalse(hasattr(ra, "kasumi_eye_model"))
        material = read(paths["Character/HD/KsmF01/HD_KsmF01.matb.zst"])
        out, n = ra.kasumi_eye_material(material)
        self.assertEqual(n, 2)
        hooded = read("Character/HD/IsmF01f/HD_IsmF01f.matb.zst")

        def values(d, name):
            eye = d[d.index(b"Mat_Eye\0"):d.index(b"Mat_Face\0")]
            at = eye.index(name.encode() + b"\0")
            return struct.unpack_from("<%dI" % struct.unpack_from("<I", eye, at + 32)[0], eye, at + 36)
        for name, bits in ra.KASUMI_EYE_VALUES:
            self.assertEqual(values(out, name), bits)
            self.assertEqual(values(hooded, name), bits)        # the hooded head's own
        self.assertEqual(values(out, "BaseColorMultiplier0"), values(material, "BaseColorMultiplier0"))
        changed = {i for i in range(len(material)) if material[i] != out[i]}
        self.assertTrue(changed and len(out) == len(material))
        self.assertEqual(ra.kasumi_eye_material(b"no material")[1], 0)

    def test_what_they_wear(self):
        before, _ = outfit_entries(self.before)
        after, _ = outfit_entries(self.after)
        b = gb.GameDataBin(self.before)
        with open(os.path.join(ROMFS, "GameData", "Person.bin"), "rb") as fh:
            p = gb.GameDataBin(fh.read())
        t = next(iter(p.tables()))
        sex = {}
        for rec in t.records():
            sex.setdefault(p.string(rec + t.field("アセットフラグ").off), p.u32(rec + t.field("性別").off) & 0xFF)
        for n in ra.OUTFIT_LOOKS + ["ゴライアス", "ザーコネ", "カイ"]:
            aid = "AID_" + n
            s = "男" if sex.get(aid) == 1 else "女"
            for job in ("JID_闘士", "JID_ブリガンド", "JID_ドルイド"):
                ctx = {aid, s, job, "SID_歩兵"}
                worn = self.wears(after, ctx)
                if n == "ゴライアス":
                    self.assertEqual(worn, self.wears(before, ctx))
                else:
                    self.assertTrue(worn is not None and worn.startswith(("CD_3", "CD_4")), (n, job, worn))   # a class outfit
                for extra in ({"デフォルト衣装"}, {"デモ", "デフォルト衣装"}, {"拠点", "デフォルト衣装"}, {"JID_無職"}):
                    self.assertEqual(self.wears(after, (ctx - {job} if "JID_無職" in extra else ctx) | extra),
                                     self.wears(before, (ctx - {job} if "JID_無職" in extra else ctx) | extra), (n, extra))


if __name__ == "__main__":
    unittest.main()
