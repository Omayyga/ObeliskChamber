"""Tests of the characters' looks (randomizer/assets.py)."""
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
        ("e0", [["AID_ブレザ"]], None, []),   # ブレザ [Breza]; no portrait
        ("e1", [["AID_ブレザ", "SID_冥界兵"], ["PID_冥将_ブレザ"]], "ブレザ冥闘士", ["SID_冥界兵"]),   # 冥界兵 [Underworld Soldier], 冥将 [Underworld general], 冥闘士 [Underworld warrior]
        ("e2", [["AID_ドレイク"]], "ドレイク冥闘士", ["SID_冥界兵"]),   # ドレイク [Drake]; Underworld only
        ("e3", [["AID_カイ"]], "カイ", []),   # カイ [Cai]; has both looks
        ("e4", [["AID_カイ", "SID_冥界兵"]], "カイ冥闘士", ["SID_冥界兵"]),
        ("e5", [["AID_コウカ"]], "コウカ", []),   # コウカ [Hong Hua]; living only
        ("e6", [["AID_アラゴ"]], "アラゴ大王冥闘士", ["SID_冥界兵"]),   # アラゴ [King Arago]; Underworld only
    ]
    FACES = [("FID_ブレザ冥闘士", "Bre0", "168", 1), ("FID_ドレイク冥闘士", "Dra0", "166", 1), ("FID_カイ", "Kai0", "017", 0),
             ("FID_カイ冥闘士", "Kai9", "017", 1), ("FID_コウカ", "Kou0", "107", 0), ("FID_アラゴ大王冥闘士", "Mme9", "170", 1)]
    LOOKS = ["ブレザ冥闘士", "ドレイク冥闘士", "アラゴ大王冥闘士"]

    def read(self, data):
        b = gb.GameDataBin(data)
        t, f = b.table("アセットテーブル"), b.table("容姿情報")   # アセットテーブル [asset table], 容姿情報 [look info]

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

        # >> the living looks: new portraits without the tint, and the plain looks use them, without the keyword <<
        self.assertEqual(faces["FID_ブレザ"], ("Bre0", "168", 0))
        self.assertEqual(faces["FID_ドレイク"], ("Dra0", "166", 0))
        self.assertEqual(faces["FID_アラゴ大王"], ("Mme0", "170", 0))   # the living voice
        self.assertEqual(entries[0], ([["AID_ブレザ"]], "ブレザ", []))
        self.assertEqual(entries[2], ([["AID_ドレイク"]], "ドレイク", []))

        self.assertEqual(entries[1], (self.ENTRIES[1][1], "ブレザ冥闘士", ["SID_冥界兵"]))   # Breza's Underworld look stays
        self.assertEqual(faces["FID_ブレザ冥闘士"], ("Bre0", "168", 1))

        # >> Hong Hua gets an Underworld look; Cai already has one <<
        self.assertEqual(faces["FID_コウカ冥闘士"], ("Kou0", "107", 1))
        self.assertNotIn("FID_カイ冥闘士冥闘士", faces)

        added = entries[len(self.ENTRIES):]
        self.assertEqual(added, [([["AID_ドレイク", "SID_冥界兵"]], "ドレイク冥闘士", ["SID_冥界兵"]),
                                 ([["AID_アラゴ", "SID_冥界兵"]], "アラゴ大王冥闘士", ["SID_冥界兵"]),
                                 ([["AID_コウカ", "SID_冥界兵"]], "コウカ冥闘士", ["SID_冥界兵"])])
        self.assertIn("AID_カイ: skipped", changes)

        f = b.table("容姿情報")
        recs = list(f.records())
        self.assertEqual([b.u32(r + 0x10) for r in recs], [0x10000 | i for i in range(len(recs))])
        self.assertEqual(sorted(b.u32(r + 0x14) >> 16 for r in recs), list(range(3, 3 + len(recs))))
        self.assertEqual({n for _, n in b.labels if n.startswith("FID_")}, set(faces))

        # >> the vanilla portraits stay in front, in their order <<
        b0 = gb.GameDataBin(data)
        self.assertEqual([b0.key(r) for r in b0.table("容姿情報").records()], [b.key(r) for r in recs][:len(self.FACES)])

    def test_nothing_to_do(self):
        data = asset_table(self.ENTRIES, self.FACES)
        out, changes = ra.apply_assets(data, [], [])
        self.assertEqual(out, data)
        self.assertEqual(changes, [])


class TestCutscenes(unittest.TestCase):
    """Steps 3 and 4: the portraits the cutscenes name, and the chapter flags."""
    read = TestUnderworldForms.read

    ENTRIES = [
        ("e0", [["AID_ブレザ"]], None, []),   # ブレザ [Breza]
        ("e1", [["AID_ブレザ", "SID_冥界兵"], ["PID_冥将_ブレザ"]], "ブレザ冥闘士", ["SID_冥界兵"]),   # 冥界兵 [Underworld Soldier], 冥将 [Underworld general], 冥闘士 [Underworld warrior]
        ("e2", [["AID_カイ"]], "カイ", []),   # カイ [Cai]
        ("e3", [["AID_カイ", "SID_冥界兵"], ["AID_カイ", "AID_カイ冥将"], ["PID_冥将_カイ"]], "カイ冥闘士", ["SID_冥界兵"]),
        ("e4", [["AID_レダ"]], "レダ", []),   # レダ [Leda]
        ("e5", [["AID_レダ", "SID_冥界兵"], ["AID_レダ", "AID_レダ冥将"]], "レダ冥闘士", ["SID_冥界兵"]),
        ("e6", [], "レダ冥闘士", ["SID_冥界兵"]),
        ("e7", [["AID_コウカ"]], "コウカ", []),   # コウカ [Hong Hua]; living only
        ("e8", [["AID_ダグザ", "AID_ダグザ竜_冥将"]], "ダグザ竜冥闘士", []),   # ダグザ [Dagda], 竜 [dragon]; no SID_冥界兵 beside it, so not a chapter flag
    ]
    FACES = [("FID_ブレザ冥闘士", "Bre0", "168", 1), ("FID_カイ", "Kai0", "017", 0), ("FID_カイ冥闘士", "Kai9", "017", 1),
             ("FID_レダ", "Led0", "023", 0), ("FID_レダ冥闘士", "Led9", "023", 1), ("FID_コウカ", "Kou0", "107", 0)]

    def test_lord_played_by_another(self):
        data = asset_table(self.ENTRIES, self.FACES)

        swaps = {"AID_カイ": "AID_コウカ", "AID_コウカ": "AID_ダグザ", "AID_ダグザ": "AID_カイ"}
        out, changes = ra.apply_assets(data, [], ["コウカ"], swaps, ["カイ冥闘士", "レダ冥闘士"])
        b, entries, faces = self.read(out)

        # >> Hong Hua plays Cai: the cutscene shows her, and Cai's own look takes a copy <<
        self.assertEqual(faces["FID_カイ冥闘士"], ("Kou0", "107", 1))
        self.assertEqual(faces["FID_カイ冥闘士本人"], ("Kai9", "017", 1))   # 本人 [in person]
        self.assertEqual(faces["FID_コウカ冥闘士"], ("Kou0", "107", 1))
        self.assertEqual(entries[3], ([["AID_カイ", "SID_冥界兵"], ["AID_カイ", "SID_冥界兵"], ["PID_冥将_カイ"]], "カイ冥闘士本人",
                                      ["SID_冥界兵"]))

        # >> nobody replaces Leda: her portrait, flag and looks stay <<
        self.assertEqual(faces["FID_レダ冥闘士"], ("Led9", "023", 1))
        self.assertNotIn("FID_レダ冥闘士本人", faces)
        self.assertEqual(entries[5:7], [(self.ENTRIES[5][1], "レダ冥闘士", ["SID_冥界兵"]), ([], "レダ冥闘士", ["SID_冥界兵"])])
        self.assertEqual(entries[8], (self.ENTRIES[8][1], "ダグザ竜冥闘士", []))

        # >> whoever plays Cai is Underworld while Cai's flag is set <<
        self.assertEqual(entries[len(self.ENTRIES):], [([["AID_コウカ", "SID_冥界兵"]], "コウカ冥闘士", ["SID_冥界兵"]),
                                                       ([["AID_コウカ", "AID_カイ冥将"]], "コウカ冥闘士", ["SID_冥界兵"])])
        self.assertIn("FID_カイ冥闘士 shows コウカ冥闘士", changes)
        self.assertEqual({n for _, n in b.labels if n.startswith("FID_")}, set(faces))

    def test_lords_swap(self):
        # >> Cai and Leda play each other, so each portrait shows the other's vanilla one <<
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
        # >> Katarina has no voice, so the cutscene's portrait loses its voice; the copy keeps Leda's <<
        faces = self.FACES + [("FID_カタリナ", None, "184", 5)]   # カタリナ [Katarina]
        entries = self.ENTRIES + [("e9", [["AID_カタリナ"]], "カタリナ", [])]
        data = asset_table(entries, faces)
        out, changes = ra.apply_assets(data, [], ["カタリナ"], {"AID_レダ": "AID_カタリナ"}, ["カイ冥闘士", "レダ冥闘士"])
        b, _, got = self.read(out)

        self.assertEqual(got["FID_レダ冥闘士"], (None, "184", 1))
        self.assertEqual(got["FID_レダ冥闘士本人"], ("Led9", "023", 1))
        self.assertEqual(got["FID_カタリナ冥闘士"], (None, "184", 1))
        self.assertIn("FID_レダ冥闘士 shows カタリナ冥闘士", changes)
        self.assertNotIn(next(r for r in b.table("容姿情報").records() if b.key(r) == "FID_レダ冥闘士") + 0x20, b.ptrs)   # 容姿情報 [look info]

    def test_no_mapping(self):
        data = asset_table(self.ENTRIES, self.FACES)
        self.assertEqual(ra.apply_assets(data, [], [], None), (data, []))

    def test_asset_swaps(self):
        p = ru.Person(person(ROWS))
        kai, tro, lin = p.find("Kai"), p.find("Tro"), p.find("Lin")
        self.assertEqual(ru.asset_swaps([(kai, tro), (tro, kai), (lin, lin)]), {"AID_カイ": "AID_トロイア", "AID_トロイア": "AID_カイ"})   # トロイア [Troy]


class TestPart3(unittest.TestCase):
    """Step 7: Part 3 portraits for Underworld units, and the keyword for a look without it."""
    read = TestUnderworldForms.read
    ENTRIES = [
        ("e0", [["AID_ブレザ"]], None, []),   # ブレザ [Breza]
        ("e1", [["AID_ブレザ", "SID_冥界兵"], ["PID_冥将_ブレザ"]], "ブレザ冥闘士", ["SID_冥界兵"]),   # 冥界兵 [Underworld Soldier], 冥将 [Underworld general], 冥闘士 [Underworld warrior]
        ("e2", [["AID_ノクチュラ"]], "ノクチュラ", []),   # ノクチュラ [Noctula]; gets her Underworld look in step 2
        ("e3", [["AID_ノクチュラ", "3部"]], "ノクチュラ３部", []),   # 3部 [Part 3]

        ("e4", [["AID_カイ"]], "カイ", []),   # カイ [Cai]; has an Underworld look
        ("e5", [["AID_カイ", "3部"]], "カイ３部", []),
        ("e6", [["AID_カイ", "SID_冥界兵"], ["AID_カイ", "AID_カイ冥将"]], "カイ冥闘士", ["SID_冥界兵"]),

        ("e7", [["AID_サラン"]], "サラン", []),   # サラン [Sha Lan]
        ("e8", [["AID_サラン", "3部"]], "サラン３部", []),
        ("e9", [["AID_サラン", "SID_冥界兵"]], "サラン冥闘士", []),

        ("e10", [["AID_ファビオ"]], "ファビオ", []),   # ファビオ [Fabio]
        ("e11", [["AID_ファビオ", "3部"]], "ファビオ３部", []),   # the same face in Part 3
        ("e12", [["AID_ファビオ", "SID_冥界兵"]], "ファビオ冥闘士", ["SID_冥界兵"]),
        ("e13", [["AID_ゴライアス", "3部"]], "ゴライアス３部", []),   # ゴライアス [Goliath]; no Underworld look: left alone
        ("e14", [["AID_カイ", "3部", "デモ"]], "カイ３部", []),   # デモ [cutscene]; one term too many: left alone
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
        self.assertEqual(faces["FID_カイ３部冥闘士"], ("Kai9", "017Later5y", 1))   # Cai's Underworld voice
        self.assertEqual(faces["FID_サラン３部冥闘士"], ("Sar0", "052Later5y", 1))
        self.assertNotIn("FID_ファビオ３部冥闘士", faces)
        self.assertNotIn("FID_ゴライアス３部冥闘士", faces)

        added = entries[len(self.ENTRIES):]
        kw = ["SID_冥界兵"]
        self.assertEqual(added, [([["AID_ノクチュラ", "SID_冥界兵"]], "ノクチュラ冥闘士", kw),
                                 ([["AID_ノクチュラ", "SID_冥界兵", "3部"]], "ノクチュラ３部冥闘士", kw),
                                 ([["AID_カイ", "SID_冥界兵", "3部"]], "カイ３部冥闘士", kw),
                                 ([["AID_サラン", "SID_冥界兵", "3部"]], "サラン３部冥闘士", kw)])

        # >> who got a Part 3 look: the old Underworld one no longer holds in Part 3; Fabio's stays <<
        self.assertEqual(entries[9], ([["AID_サラン", "SID_冥界兵", "!3部"]], "サラン冥闘士", kw))
        self.assertEqual(entries[6], ([["AID_カイ", "SID_冥界兵", "!3部"], ["AID_カイ", "AID_カイ冥将", "!3部"]], "カイ冥闘士", kw))
        self.assertEqual(entries[12], (self.ENTRIES[12][1], "ファビオ冥闘士", kw))

        self.assertEqual(sorted(c for c in changes if c.endswith("not in Part 3")),
                         ["look entry 6: not in Part 3", "look entry 9: not in Part 3"])
        self.assertIn("AID_ファビオ: Part 3 face already Underworld", changes)
        self.assertIn("サラン冥闘士: undead model", changes)


    def test_generals(self):
        # >> step 8: Noctula replaces Cai, so Cai's speaker record shows her; nobody replaces Sha Lan <<
        entries = list(self.ENTRIES)
        entries[6] = ("e6", [["AID_カイ", "SID_冥界兵"], ["AID_カイ", "AID_カイ冥将"], ["PID_冥将_カイ"]], "カイ冥闘士", ["SID_冥界兵"])
        entries[9] = ("e9", [["AID_サラン", "SID_冥界兵"], ["PID_冥将_サラン"]], "サラン冥闘士", [])
        out, changes = ra.apply_assets(asset_table(entries, self.FACES), [], ["ノクチュラ"], swaps={"AID_カイ": "AID_ノクチュラ"},
                                       cutscene_faces=[], generals={"PID_冥将_カイ": "AID_カイ"})

        _, got, _ = self.read(out)
        kw = ["SID_冥界兵"]
        self.assertEqual(got[6][0], [["AID_カイ", "SID_冥界兵", "!3部"], ["AID_カイ", "SID_冥界兵", "!3部"],   # from step 4
                                     ["PID_冥将_カイ", "!3部", "AID_カイ"]])   # only while the record still wears Cai's look
        self.assertEqual(got[9][0], [["AID_サラン", "SID_冥界兵", "!3部"], ["PID_冥将_サラン", "!3部"]])

        added = got[len(entries):]
        self.assertEqual(added[-2:], [([["PID_冥将_カイ"]], "ノクチュラ冥闘士", kw), ([["PID_冥将_カイ", "3部"]], "ノクチュラ３部冥闘士", kw)])
        self.assertEqual(ra.generals_line(changes),
                         "randomizer: AssetTable.bin: Underworld generals: 1 speaker alternatives need their own look, 2 look entries added")


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestPart3InGame(unittest.TestCase):
    """The game's file: 44 characters get a Part 3 Underworld portrait and Mahna gets Martila's.
    Each comes after the character's other Underworld looks, and every Underworld look has the keyword."""

    def test_part3(self):
        with open(os.path.join(ROMFS, "GameData", "AssetTable.bin"), "rb") as fh:
            vanilla = fh.read()
        out, changes = ra.apply_assets(vanilla)
        b = gb.GameDataBin(out)
        t, f = b.table("アセットテーブル"), b.table("容姿情報")   # アセットテーブル [asset table], 容姿情報 [look info]
        f_cond, f_look, f_kw = (t.field(n).off for n in ("条件", "容姿", "キーワード"))   # 条件 [condition], 容姿 [look], キーワード [keywords]
        f_face, f_special = f.field("フェイス").off, f.field("特殊").off   # フェイス [face], 特殊 [special]
        f_anim = t.field("アニメ").off   # アニメ [animations]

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

        new = [k for k in faces if k.endswith("３部冥闘士")]   # ３部 [Part 3], 冥闘士 [Underworld warrior]
        self.assertEqual(len(new), 44)
        for k in new:
            self.assertEqual(faces[k][1], faces[k[:-len("冥闘士")]][1])
            self.assertEqual(faces[k][2], 1)

        self.assertEqual(sorted(c for c in changes if c.endswith("Part 3 face already Underworld")),
                         ["AID_ギルキルス: Part 3 face already Underworld", "AID_コウカ: Part 3 face already Underworld",   # ギルキルス [Gilchris], コウカ [Hong Hua]
                          "AID_ファビオ: Part 3 face already Underworld"])   # ファビオ [Fabio]

        for i, (alts, look, kws) in enumerate(entries):
            if len(alts) == 1 and len(alts[0]) == 3 and alts[0][1:] == ["SID_冥界兵", "3部"]:   # 冥界兵 [Underworld Soldier]
                last = max(j for j, (a, l, _) in enumerate(entries)   # step 6's motions can come after it
                           if j != i and l and any(x[:2] == [alts[0][0], "SID_冥界兵"] for x in a))
                self.assertGreater(i, last, look)
                self.assertEqual(kws, ["SID_冥界兵"])
            if look and any(len(a) == 2 and a[0].startswith("AID_") and a[1] == "SID_冥界兵" for a in alts):
                self.assertEqual(kws, ["SID_冥界兵"], look)

        # >> 14 vanilla Underworld looks no longer hold in Part 3; Fabio's, Gilchris's and Mahna's still do <<
        guarded = sorted(look for alts, look, _ in entries if alts and look and all(a[-1] == "!3部" for a in alts) and look.endswith("冥闘士"))
        self.assertEqual(len(guarded), 14)
        self.assertNotIn("マリア冥闘士", guarded)   # マリア [Maria]
        self.assertEqual(faces["FID_マルティラ冥闘士"][1:], ("105", 1))   # マルティラ [Martila]
        self.assertIn(([["AID_マーナ", "SID_冥界兵", "3部"]], "マルティラ冥闘士", ["SID_冥界兵"]), entries)   # マーナ [Mahna]
        self.assertNotIn("ファビオ冥闘士", guarded)
        self.assertNotIn("ギルキルス冥闘士", guarded)

        self.assertEqual(anims["レダ３部冥闘士"], ["AB_023bFA_W0"])   # レダ [Leda]; the motions of her Underworld Blaze Arts move along
        self.assertEqual(anims["タリムーン３部冥闘士"], ["AB_020bMA_W0"])   # タリムーン [Talimun]
        self.assertEqual(anims["カイ３部冥闘士"], [])   # カイ [Cai]


class TestFootSets(unittest.TestCase):
    ENTRIES = [
        ([["SID_歩兵", "AID_ゴライアス", "!重装移動"]], ["AB_720MA_W#"], None),   # 0: the template; 歩兵 [Infantry], ゴライアス [Goliath], 重装移動 [armored movement]
        ([["AID_ダグザ"]], ["AE_001M", "AB_001MA_W#"], "CD_001"),   # 1: has a body, so its motions move; ダグザ [Dagda]
        ([["AID_グラディウス"]], ["AE_119M"], "CD_119"),   # 2: グラディウス [Gladius]
        ([["AID_グラディウス", "デフォルト衣装", "剣"]], ["AB_119MA_W1"], None),   # 3: only motions, so changed in place; デフォルト衣装 [default outfit], 剣 [sword]
        ([["AID_マーナ", "JID_無職"], ["AID_マーナ", "デフォルト衣装"], ["AID_マーナ", "デモ"]], ["AB_104FA_W#"], "CD_104"),   # 4: マーナ [Mahna], 無職 [no class], デモ [cutscene]

        ([["短斧", "男", "SID_歩兵", "!重装移動"]], ["AB_W05MA_W3"], None),   # 5 and 6: later, so added again after 1 and 4; 短斧 [hand axe], 男 [male]
        ([["ロンスカ", "男"], ["AID_グラディウス", "マント"]], ["AE_x", "AB_700MA_W#"], None),   # ロンスカ [long skirt], マント [cloak]
        ([["AID_ロクサーナ"]], ["AB_999FA_W0"], None),   # 7: another look, so not again; ロクサーナ [Roxana]
        ([["AID_カストール", "JID_ガーディアン", "槍"]], ["AB_110MA_W2"], None),   # 8: has a class already, left alone; カストール [Castor], ガーディアン [Guardian], 槍 [spear]
        ([["男", "ダンジョン"]], ["AE_999M"], None),   # 9: no body motions, so not again; ダンジョン [dungeon]
        ([["AID_マーナ"]], ["AE_104F"], "HD_104"),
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

        # >> the new entries: Dagda's motions, then the later entries again; the same for Mahna <<
        # >> not repeated: 7 is another look, 3 and half of 6 need Gladius <<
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
        data = asset_table([("", [["AID_マーナ"]], None, [])], [("FID_カイ", "Kai0", "017_Std", 0)])   # カイ [Cai]
        out, changes = ra.apply_assets(data, looks=[], forms=[], cutscene_faces=[])
        self.assertEqual(out, data)
        self.assertEqual(changes, [])


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestFootSetsInGame(unittest.TestCase):
    """The game's files, in random situations: on foot nothing changes.
    In a mounted or flying class none of a character's own standing motions is left."""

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
            cls.sets[a.key(rec)] = {m for m, v in r.items() if m not in ("$key", "兵種名") and v not in (None, "", 0)}   # 兵種名 [class name]

    def motions(self, s):
        out = {}
        for w in range(8):
            name = s[:-1] + str(w) if s.endswith("#") else s
            if name[-1] == str(w):
                out.update({(w, m): s for m in self.sets.get(name, ())})
        return out

    def prepared(self, data):
        """The entries worked out once, because resolve runs thousands of times."""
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
        terms = ["SID_歩兵", "重装移動", "騎馬移動", "デフォルト衣装", "デモ", "拠点", "JID_無職", "短斧", "ロンスカ", "ロンスカデフォ",   # 歩兵 [Infantry], 重装移動 [armored movement], 騎馬移動 [mounted movement], デフォルト衣装 [default outfit], デモ [cutscene], 拠点 [base], 無職 [no class], 短斧 [hand axe], ロンスカ [long skirt], ロンスカデフォ [default long skirt]
                 "ダンジョン", "SID_冥界兵", "剣", "槍", "黒魔", "AID_ラクシャ", "AID_イリアナ", "AID_マリア冥将"]   # ダンジョン [dungeon], 冥界兵 [Underworld Soldier], 剣 [sword], 槍 [spear], 黒魔 [black magic], ラクシャ [Raksha], イリアナ [Iliana], マリア [Maria], 冥将 [Underworld general]
        rnd = random.Random(1)

        for aid, sets in ra.FOOT_SETS.items():
            for sex in ("男", "女"):   # 男 [male], 女 [female]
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
        ([["SID_歩兵", "AID_ゴライアス", "!重装移動"]], ["AB_720MA_W#"], None, None, None, [], []),   # 0: the template; 歩兵 [Infantry], ゴライアス [Goliath], 重装移動 [armored movement]
        ([["JID_闘士", "男"]], [], "CD_304#", "Boots", "MetalArmor1", [], []),   # 1: a class outfit; 闘士 [Gladiator], 男 [male]
        ([["AID_ドレイク"]], [], "CD_400a", "Boots", "Clothes2", [], ["AC_400a(Jnt_C_Head)"]),   # 2: an own entry; ドレイク [Drake]
        ([["AID_ドレイク", "SID_冥界兵"]], [], None, None, None, [], []),   # 3: later, so it stays after the new one; 冥界兵 [Underworld Soldier]
        ([["AID_コーエン"]], ["AB_175MA_W0", "AE_175M"], "CD_418d", "Boots", "MetalClothes1", ["Eff_A (Jnt_L_Foot)"],   # コーエン [Cohen]
         ["AC_175(Jnt_C_Head)", "null(Loc_C_Quiver)"]),   # 4: an own entry

        ([["AID_ザーコネ"]], ["AE_094M"], None, None, None, [], ["null(Jnt_C_Head)"]),   # 5: playable, so no body; ザーコネ [Zarcone]
        ([["AID_ゴライアス"]], [], "CD_029", "BarefootH", "MetalArmor3", [], []),   # 6: not in looks
        ([["AID_ダグザ", "SID_歩兵", "!重装移動"], ["男", "ダンジョン"]], ["AB_001MA_W#"], None, None, None, [], []),   # 7: standing motions; ダグザ [Dagda], ダンジョン [dungeon]
        ([["AID_ダグザ", "デフォルト衣装", "SID_歩兵"]], ["AB_001MA_W#"], None, None, None, [], []),   # 8: has the condition already; デフォルト衣装 [default outfit]
        ([["AID_ダグザ"], ["AID_ダグザ", "Spine"]], ["AE_001M"], "CD_001", "Barefoot", "Clothes3", [], []),   # 9: an own entry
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

        # >> the headers are numbered by place, and so are their rows <<
        self.assertEqual(heads, [(0x10000 | i, (3 + i) << 16) for i in range(len(got))])
        self.assertEqual(ra.outfit_line(changes, out).split(" (fnv1a64")[0],
                         "randomizer: AssetTable.bin: class outfits: 3 looks, 1 animation entries with the personal outfit only, 0 second "
                         "Eshmel hood entries, 0 hooded heads in a class, 0 skipped")

    def test_foot_only(self):
        """Mahna's own motions need the default outfit; her outfit stays where it is."""
        entries = [self.ENTRIES[0],
                   ([["AID_マーナ"]], [], None, None, None, [], []),   # マーナ [Mahna]; no body
                   ([["AID_マーナ", "SID_冥界兵", "SID_歩兵", "!重装移動"], ["AID_マーナ", "デモ"]], ["AB_104bFA_W#"], None, None, None,   # デモ [cutscene]
                    [], []),
                   ([["AID_マーナ", g] for g in self.G], ["AB_104FA_W#"], "CD_104", None, None, [], [])]   # has the condition already
        out, changes = ra.apply_outfits(outfit_asset_table(entries), looks=[], foot=["マーナ"])
        got, _ = outfit_entries(out)
        self.assertEqual(got[2][0], [["AID_マーナ", "SID_冥界兵", "SID_歩兵", "!重装移動", "デフォルト衣装"], ["AID_マーナ", "デモ"]])
        self.assertEqual([got[0], got[1], got[3]], [entries[0], entries[1], entries[3]])
        self.assertEqual(changes, ["look entry 2: AB_104bFA_W# with the personal outfit only"])

    def test_nothing_to_do(self):
        data = outfit_asset_table(self.ENTRIES)
        out, changes = ra.apply_outfits(data, looks=["ザーコネ", "ハリソン"])   # ザーコネ [Zarcone] has no body, ハリソン [Harrison] no entry
        self.assertEqual(out, data)
        self.assertEqual(changes, ["AID_ザーコネ: skipped", "AID_ハリソン: skipped"])

        data = asset_table([("", [["AID_ドレイク"]], None, [])], [("FID_カイ", "Kai0", "017_Std", 0)])   # カイ [Cai]
        self.assertEqual(ra.apply_outfits(data), (data, []))   # not the fields we know

    def test_hood(self):
        """My eshmel's alternatives in Eshmel's hood entries get the condition, in their place; Eshmel's stay."""
        hood = ["AID_イシュマール", "AID_イシュマールフード", "女", "身体B", "!AID_フード無し"]   # イシュマール [Eshmel], フード [hood], 女 [female], 身体 [body], フード無し [no hood]
        entries = [self.ENTRIES[0],
                   ([hood, ["AID_カスミ", "!AID_フード無し"], ["AID_カスミ", "デモ"]], [], "CD_IsmF01 (-A)", None, None, [], []),   # カスミ [Kasumi]
                   ([["AID_イシュマール", "女", "身体B", "マント無し"], ["AID_カスミ", "マント無し"]], [], "CD_IsmF01 (-AB)", None, None,   # マント無し [no cloak]
                    [], [])]   # no hood: left alone
        out, changes = ra.apply_outfits(outfit_asset_table(entries), looks=[])
        got, _ = outfit_entries(out)
        self.assertEqual(got[1][0], [hood] + [["AID_カスミ", "!AID_フード無し", g] for g in self.G] + [["AID_カスミ", "デモ"]])
        self.assertEqual(got[1][1:], entries[1][1:])
        self.assertEqual([got[0], got[2]], [entries[0], entries[2]])
        self.assertEqual(changes, ["look entry 1: the second Eshmel's hood, personal outfit only"])


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestOutfitsInGame(unittest.TestCase):
    """The game's file: in a class each look wears a class outfit; with the default outfit its own, as before."""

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
                         "randomizer: AssetTable.bin: class outfits: 29 looks, 7 animation entries with the personal outfit only, 0 second "
                         "Eshmel hood entries, 0 hooded heads in a class, 0 skipped")

        owns = {"AID_" + n for n in ra.OUTFIT_LOOKS}
        gated_looks = owns | {"AID_" + n for n in ra.FOOT_DEFAULT_LOOKS}
        j = changed = gated = 0
        for i, e in enumerate(after):
            if any(len(alt) == 2 and alt[0] in owns and alt[1] in ra.OUTFIT_GATE for alt in e[0]) and e[2]:
                continue   # a new entry, checked below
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
                self.assertEqual(e[0], [alt + ["デフォルト衣装"] if any(t in gated_looks for t in alt) and   # デフォルト衣装 [default outfit]
                                        not any(g in alt for g in ra.OUTFIT_GATE) else alt for alt in old[0]])

        # >> 29 own entries; 7 with motions: 3 of OUTFIT_LOOKS and 4 of FOOT_DEFAULT_LOOKS <<
        self.assertEqual((j, changed, gated), (len(before), 29, 7))

    def test_hood(self):
        """My hooded eshmel: in a class she wears the class outfit and no hood; with the default outfit her hood, as before."""
        with open(os.path.join(ROMFS, "GameData", "AssetTable.bin"), "rb") as fh:
            before, _ = ra.apply_assets(fh.read(), kasumi=[ru.draw_kasumi(1, hood=True)])
        after, changes = ra.apply_outfits(before)
        self.assertIn(", 2 second Eshmel hood entries, 1 hooded heads in a class, ", ra.outfit_line(changes, after))

        b, a = outfit_entries(before)[0], outfit_entries(after)[0]
        owns = {"AID_" + n for n in ra.OUTFIT_LOOKS}
        own = [e for e in a if e[2] and any(len(alt) == 2 and alt[0] in owns and alt[1] in ra.OUTFIT_GATE for alt in e[0])]
        not_gate = ["!" + g for g in ra.OUTFIT_GATE]
        eyes = [i for i, e in enumerate(a) if e[0] and all(alt[0] == ru.KASUMI_AID and alt[-4:] == not_gate for alt in e[0])]
        self.assertEqual(len(eyes), 1)

        # >> the new entry comes right after the hood's, with her alternatives there but in a class; it only sets the head <<
        self.assertTrue(any(ru.ESHMEL_HOOD in alt for alt in a[eyes[0] - 1][0]))
        self.assertEqual(a[eyes[0]][1:], ([], None, None, None, [], []))
        hooded_alts = [alt[:-1] for alt in a[eyes[0] - 1][0] if alt[0] == ru.KASUMI_AID and alt[-1] == ra.OUTFIT_GATE[0]]
        self.assertEqual([alt[:-4] for alt in a[eyes[0]][0]], hooded_alts)

        a = [e for i, e in enumerate(a) if e not in own and i != eyes[0]]   # without the new entries the rest lines up
        self.assertEqual(len(a), len(b))
        hooded = [i for i, e in enumerate(b) if any(ru.ESHMEL_HOOD in alt for alt in e[0]) and e != a[i]]
        self.assertEqual(len(hooded), 2)
        for i in hooded:
            self.assertEqual(a[i][1:], b[i][1:])
            self.assertEqual([alt for alt in a[i][0] if ru.KASUMI_AID not in alt], [alt for alt in b[i][0] if ru.KASUMI_AID not in alt])
            self.assertTrue(all(any(g in alt for g in ra.OUTFIT_GATE) for alt in a[i][0] if ru.KASUMI_AID in alt))

        ctx = {ru.KASUMI_AID, "女", "JID_ドルイド"}   # 女 [female], ドルイド [Druid]
        self.assertTrue(self.wears(outfit_entries(after)[0], ctx).startswith("CD_4"))
        self.assertEqual(self.wears(outfit_entries(before)[0], ctx), "CD_IsmF01 (-A)")
        for extra in ({"デフォルト衣装"}, {"デモ", "デフォルト衣装"}, {"拠点"}):   # デモ [cutscene], 拠点 [base]
            self.assertEqual(self.wears(outfit_entries(after)[0], ctx | extra), "CD_IsmF01 (-A)")

        # >> her head: in a class the copy with the glowing eyes, with the hood the hooded one <<
        bb = gb.GameDataBin(after)
        t = bb.table("アセットテーブル")   # アセットテーブル [asset table]
        f_head = t.field("頭モデル").off   # 頭モデル [head model]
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
        """Her glowing head: the model is her plain head's, untouched; the material only takes the hooded head's two eye values."""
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
            self.assertEqual(values(hooded, name), bits)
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
            sex.setdefault(p.string(rec + t.field("アセットフラグ").off), p.u32(rec + t.field("性別").off) & 0xFF)   # アセットフラグ [asset flag], 性別 [sex]

        for n in ra.OUTFIT_LOOKS + ["ゴライアス", "ザーコネ", "カイ"]:   # ゴライアス [Goliath], ザーコネ [Zarcone], カイ [Cai]
            aid = "AID_" + n
            s = "男" if sex.get(aid) == 1 else "女"   # 男 [male]
            for job in ("JID_闘士", "JID_ブリガンド", "JID_ドルイド"):   # 闘士 [Gladiator], ブリガンド [Brigand]
                ctx = {aid, s, job, "SID_歩兵"}   # 歩兵 [Infantry]
                worn = self.wears(after, ctx)
                if n == "ゴライアス":
                    self.assertEqual(worn, self.wears(before, ctx))
                else:
                    self.assertTrue(worn is not None and worn.startswith(("CD_3", "CD_4")), (n, job, worn))   # CD_3 and CD_4: the class outfits

                for extra in ({"デフォルト衣装"}, {"デモ", "デフォルト衣装"}, {"拠点", "デフォルト衣装"}, {"JID_無職"}):   # 無職 [no class]
                    self.assertEqual(self.wears(after, (ctx - {job} if "JID_無職" in extra else ctx) | extra),
                                     self.wears(before, (ctx - {job} if "JID_無職" in extra else ctx) | extra), (n, extra))


if __name__ == "__main__":
    unittest.main()
