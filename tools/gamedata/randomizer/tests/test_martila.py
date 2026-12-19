# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of Martila, played by Maria's replacement, and Mahna's Part 3 look (randomizer/martila.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
from randomizer import assets as ra, martila as rm  # noqa: E402
from randomizer.tests.builders import (ROMFS, martila_asset_table, martila_entries, profile_table, story_fields,  # noqa: E402
                                       story_msbt)

G = list(ra.OUTFIT_GATE)
NOC = "AID_ノクチュラ"
FLAG = rm.MARTILA_FLAG


class TestMartilaAssets(unittest.TestCase):
    ENTRIES = [
        ([["AID_マーナ"]], "マリア", None, None, None, "HD_104"),                                          # 0: Maria's own
        ([["AID_マーナ", g] for g in G], None, "CD_104", "Heels", "Clothes2", None),                        # 1: her personal outfit
        ([["AID_マーナ", FLAG]], "マルティラ", "CD_105", "Heels", "Clothes2", "HD_104"),                    # 2: Martila
        ([[NOC, "3部"]], "ノクチュラ３部", None, None, None, "HD_090"),                                      # 3: Noctula's Part 3 look
        ([[NOC, "3部", "デモ"]], None, None, None, None, None),                                             # 4: her cutscene faces
        ([[NOC, "3部", g] for g in G], None, "CD_090y", "Heels", "MetalClothes1", None),                    # 5: her Part 3 outfit
        ([["女", "拠点", "テルマエ", NOC, "!3部"]], None, None, None, None, None),                          # 6: Part 1 only
        ([["JID_剣士", "AID_イシュマール"], ["JID_剣士", NOC, "3部"]], None, "CD_301#", None, None, None),   # 7: an Eshmel alternative
        ([[NOC]], "ノクチュラ", None, None, None, "HD_090"),                                                # 8: Noctula's own
    ]

    def test_both(self):
        out, changes = rm.apply_assets(martila_asset_table(self.ENTRIES), NOC)
        got, heads = martila_entries(out)
        x = self.ENTRIES
        self.assertEqual(got, [
            x[0], x[1],
            (x[2][0] + [["AID_マーナ", "3部", g] for g in G],) + x[2][1:],              # the dress in Part 3 with the personal outfit
            ([["AID_マーナ", "3部"]], "マルティラ", None, None, None, "HD_104"),           # new: Mahna's Part 3 look, no outfit
            ([[NOC, "3部"], [NOC, FLAG]],) + x[3][1:],
            ([[NOC, "3部", "デモ"], [NOC, FLAG, "デモ"]],) + x[4][1:],                    # a cutscene entry: only a twin
            (x[5][0] + [[NOC, FLAG]],) + x[5][1:],                                       # the outfit in battle too
            ([["女", "拠点", "テルマエ", NOC, "!3部", "!" + FLAG]],) + x[6][1:],
            x[7], x[8],
        ])
        self.assertEqual(heads, [(0x10000 | i, (3 + i) << 16) for i in range(9)] + [(0x10009, 12 << 16)])
        self.assertEqual(changes, ["AID_マーナ & 3部 -> マルティラ (after look entry 2)", "AID_ノクチュラ: Part 3 look as Martila (4 look entries)"])
        self.assertEqual(rm.assets_line(changes, out).split(" (fnv1a64")[0],
                         "randomizer: AssetTable.bin: Martila: 1 Mahna Part 3 look entries, AID_ノクチュラ: Part 3 look as Martila (4 look "
                         "entries)")
        self.assertEqual(rm.martila_look(out, NOC), "ノクチュラ３部")

    def test_no_part3(self):
        """Troy has no Part 3 look: he plays Martila in his own; Mahna's Part 3 look as ever."""
        entries = self.ENTRIES[:3] + [([["AID_トロイア"]], "トロイア", None, None, None, "HD_002")]
        out, changes = rm.apply_assets(martila_asset_table(entries), "AID_トロイア")
        got, _ = martila_entries(out)
        self.assertEqual(len(got), 5)
        self.assertEqual(got[4], entries[3])
        self.assertEqual(changes[1], "AID_トロイア: no Part 3 look, its own as Martila")
        self.assertEqual(rm.martila_look(out, "AID_トロイア"), "トロイア")
        self.assertIsNone(rm.martila_look(out, "AID_カイ"))

    def test_nothing_to_do(self):
        data = martila_asset_table(self.ENTRIES[:2])                     # no Martila entry
        self.assertEqual(rm.apply_assets(data), (data, ["AID_マーナ & 3部: skipped"]))
        done, _ = rm.apply_assets(martila_asset_table(self.ENTRIES))
        again, changes = rm.apply_assets(done)                           # her Part 3 entry is there already
        self.assertEqual(again, done)
        self.assertEqual(changes, ["AID_マーナ & 3部: skipped"])

    def test_last_plain_look(self):
        """The second Eshmel shares Eshmel's early entries; her own look entry comes later and wins."""
        entries = [([["AID_カスミ"]], "イシュマール女B", None, None, None, None), ([["AID_カスミ"]], "カスミ", None, None, None, None)]
        self.assertEqual(rm.martila_look(martila_asset_table(entries), "AID_カスミ"), "カスミ")


class TestMartilaPart3Underworld(unittest.TestCase):
    """Step 7 of assets.apply_assets counts Martila as Mahna's Part 3 look (PART3_EXTRA): a tinted copy with her Underworld voice."""

    def test_step7(self):
        from randomizer.tests.builders import asset_table
        entries = [("e0", [["AID_ブレザ", "SID_冥界兵"]], "ブレザ冥闘士", ["SID_冥界兵"]),          # the template
                   ("e1", [["AID_マーナ"]], "マリア", []),
                   ("e2", [["AID_マーナ", "SID_冥界兵"], ["PID_冥将_マリア"]], "マリア冥闘士", ["SID_冥界兵"]),
                   ("e3", [["AID_マーナ", FLAG]], "マルティラ", [])]
        faces = [("FID_ブレザ冥闘士", "Bre0", "168", 1), ("FID_マリア", "Mna0", "104", 0), ("FID_マリア冥闘士", "Mna9", "104", 1),
                 ("FID_マルティラ", "Mna0", "105", 0)]
        out, changes = ra.apply_assets(asset_table(entries, faces), [], [], cutscene_faces=[])
        b = gb.GameDataBin(out)
        f = b.table("容姿情報")
        got = {b.key(r): (b.string(r + 0x20), b.string(r + 0x28), b.d[gb.HEADER + r + 0x30]) for r in f.records()}
        self.assertEqual(got["FID_マルティラ冥闘士"], ("Mna9", "105", 1))
        self.assertNotIn("look entry 2: not in Part 3", changes)        # her Underworld entry sets no model: left as it is
        self.assertIn("AID_マーナ & SID_冥界兵 & 3部 -> マルティラ冥闘士", changes)
        # without the Martila entry nothing happens for her
        out, changes = ra.apply_assets(asset_table(entries[:3], faces[:3]), [], [], cutscene_faces=[])
        self.assertFalse(any("マルティラ" in c for c in changes))


class TestMartilaLines(unittest.TestCase):
    LINES = [("MID_SC14_14_m02_001", "マーナ", "Martira", "マルティラ"),          # battle: name and portrait
             ("MID_EV14_058_m01_001", "マーナ", "Martira", ""),                   # cutscene: the name, the look gives the portrait
             ("MID_SC14_14_m01_001", "マーナ", "Maria", ""),                      # her alias elsewhere: kept
             ("MID_SC14_14_m05_001", "レダ", "Martira", "マルティラ")]             # not Maria's slot

    def test_lines(self):
        data = story_msbt(self.LINES)
        out, lines, faces = rm.apply_msbt(data, "ノクチュラ３部")
        self.assertEqual((lines, faces), (2, 1))
        self.assertEqual(story_fields(out), [("マーナ", "", "ノクチュラ３部", "真剣"), ("マーナ", "", "", "真剣"),
                                             ("マーナ", "Maria", "", "真剣"), ("レダ", "Martira", "マルティラ", "真剣")])
        self.assertTrue(out.endswith(data[-16:]))          # TXT2, after ATR1, moved as it is
        self.assertEqual(rm.msbt_line("Msg/USen/1_LED_Battle.msbt.zst", lines, faces, "ノクチュラ３部"),
                         "randomizer: Msg/USen/1_LED_Battle.msbt.zst: Martila: 2 lines with the speaker's name, 1 portraits ノクチュラ３部")

    def test_nothing_to_do(self):
        data = story_msbt(self.LINES[2:])
        self.assertEqual(rm.apply_msbt(data, "トロイア"), (data, 0, 0))
        self.assertEqual(rm.apply_msbt(b"not an msbt file", "トロイア"), (b"not an msbt file", 0, 0))


class TestMartilaProfile(unittest.TestCase):
    def test_profile(self):
        data = profile_table([("PRF_マーナ", "MPID_Maria"), ("PRF_マルティラ", "MPID_Martira")])
        out, changed = rm.apply_profile(data, "MPID_Noctura")
        self.assertTrue(changed)
        b = gb.GameDataBin(out)
        t = b.table("プロフィール")
        self.assertEqual([(b.key(r), b.string(r + 0x20)) for r in t.records()],
                         [("PRF_マーナ", "MPID_Maria"), ("PRF_マルティラ", "MPID_Noctura")])
        self.assertEqual(rm.profile_line(changed, "MPID_Noctura", out).split(" (fnv1a64")[0],
                         "randomizer: Profile.bin: Martila's profile names MPID_Noctura")
        data = profile_table([("PRF_マーナ", "MPID_Maria")])
        self.assertEqual(rm.apply_profile(data, "MPID_Noctura"), (data, False))

    def test_replacement(self):
        class C:
            def __init__(self, ident, aid):
                self.ident, self.aid = ident, aid
        mna, noc, kai = C("Mna", "AID_マーナ"), C("Noc", NOC), C("Kai", "AID_カイ")
        self.assertIs(rm.replacement([(kai, mna), (mna, noc)]), noc)
        self.assertIsNone(rm.replacement([(mna, mna), (kai, noc)]))


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestMartilaInGame(unittest.TestCase):
    """The game's own files, Noctula in Maria's slot: the new entry right after Martila's, the 11 entries that give Noctula her Part 3
    look as Martila, the 47 lines a language (11 portraits), her name in the profile."""

    def test_files(self):
        import inspect_romfs
        with open(os.path.join(ROMFS, "GameData", "AssetTable.bin"), "rb") as fh:
            vanilla = fh.read()
        assets, _ = ra.apply_assets(vanilla, swaps={"AID_マーナ": NOC})
        assets, _ = ra.apply_outfits(assets)
        out, changes = rm.apply_assets(assets, NOC)
        self.assertEqual(changes[1], "AID_ノクチュラ: Part 3 look as Martila (11 look entries)")
        b = gb.GameDataBin(out)
        t = b.table("アセットテーブル")
        f_cond, f_look = t.field("条件").off, t.field("容姿").off

        def strs(at):
            n, arr = b.u32(at) & 0xFFFF, b.ptr(at + 8)
            return [] if arr is None else [b.string(arr + 8 * i) for i in range(n)]
        recs = list(t.records())
        alts = [[strs(b.ptr(r + f_cond + 8) + 16 * k) for k in range(b.u32(r + f_cond) & 0xFFFF)] for r in recs]
        i = next(k for k, a in enumerate(alts) if a and a[0] == ["AID_マーナ", FLAG])
        self.assertEqual(alts[i + 1], [["AID_マーナ", "3部"]])
        self.assertEqual(b.string(recs[i + 1] + f_look), "マルティラ")
        self.assertIsNone(b.string(recs[i + 1] + t.field("体モデル").off))
        self.assertEqual(b.string(recs[i + 1] + t.field("髪モデル").off), "HR_105")
        self.assertEqual([b.u32(r + 0x10) & 0xFFFF for r in recs], list(range(len(recs))))
        self.assertTrue(any(a == [["AID_マーナ", "SID_冥界兵", "3部"]] and b.string(r + f_look) == "マルティラ冥闘士"
                            for a, r in zip(alts, recs)))
        face = rm.martila_look(out, NOC)
        self.assertEqual(face, "ノクチュラ３部")
        counts = {}
        for name in rm.MARTILA_FILES:
            with open(os.path.join(ROMFS, "Msg", "USen", name + ".msbt.zst"), "rb") as fh:
                _, lines, faces = rm.apply_msbt(inspect_romfs.unzstd(fh.read()), face)
            counts[name] = (lines, faces)
        self.assertEqual(counts, {"1_LED_Battle": (10, 10), "1_LED_c04": (1, 0), "1_LED_c09": (3, 0), "1_LED_c11": (28, 0),
                                  "MV14_05": (4, 0), "Die": (1, 1)})
        with open(os.path.join(ROMFS, "GameData", "Profile.bin"), "rb") as fh:
            _, changed = rm.apply_profile(fh.read(), "MPID_Noctura")
        self.assertTrue(changed)


if __name__ == "__main__":
    unittest.main()
