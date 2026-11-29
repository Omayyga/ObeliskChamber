# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of living and Underworld forms, cutscene portraits and the foot idle (randomizer/assets.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
from randomizer import units as ru, assets as ra  # noqa: E402
from randomizer.tests.builders import GUARD, LOCO, ROMFS, ROWS, anim_asset_table, asset_table, look_entries, person  # noqa: E402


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

    def resolve(self, entries, ctx):
        won = {}
        for alts, anims, _ in entries:
            if not any(all((t[1:] not in ctx) if t.startswith("!") else (t in ctx) for t in alt) for alt in alts):
                continue
            for s in anims:
                for w in range(8):
                    name = s[:-1] + str(w) if s.endswith("#") else s
                    if name[-1] != str(w):
                        continue
                    for m in self.sets.get(name, ()):
                        won[(w, m)] = s
        return won

    def test_motions(self):
        import random
        vanilla, edited = look_entries(self.vanilla), look_entries(self.edited)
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


if __name__ == "__main__":
    unittest.main()
