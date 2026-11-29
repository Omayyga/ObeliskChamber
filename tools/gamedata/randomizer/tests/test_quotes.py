# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the level-up, death and retreat speakers (randomizer/quotes.py)."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
from randomizer import units as ru, quotes as rq  # noqa: E402
from randomizer.tests.builders import ROWS, msbt, person  # noqa: E402


class TestSpeakers(unittest.TestCase):
    def speakers(self, data):
        p, atr = 0x20, None
        for _ in range(struct.unpack_from("<H", data, 0xE)[0]):
            size = struct.unpack_from("<I", data, p + 4)[0]
            if data[p:p + 4] == b"ATR1":
                atr = data[p + 16:p + 16 + size]
            p = (p + 16 + size + 15) & ~15
        n, rec = struct.unpack_from("<II", atr, 0)
        out = []
        for k in range(n):
            v = struct.unpack_from("<I", atr, 8 + k * rec + 12)[0]
            out.append(None if v == 0 else atr[v:atr.index(b"\0", v)].decode())
        return out

    def test_rewrite(self):
        data = msbt(["クラプカ", "クラプカ", None, "カイ", "ライラー"])
        out, n = rq.rewrite_speakers(data, {"クラプカ": "ライラー", "カイ": "マーナ", "ハンノ": "カイ"})
        self.assertEqual(n, 3)
        self.assertEqual(self.speakers(out), ["ライラー", "ライラー", None, "マーナ", "ライラー"])
        self.assertEqual(struct.unpack_from("<I", out, 0x12)[0], len(out))
        self.assertEqual(len(out) % 16, 0)
        self.assertTrue(out.endswith(b"TAILDATA" + b"\xab" * 8))       # TXT2 moved, kept whole
        self.assertEqual(len(out) - len(data), 16)                     # マーナ appended (10 bytes): one more 16-byte line
        p, magics = 0x20, []
        for _ in range(3):
            magics.append(out[p:p + 4])
            p = (p + 16 + struct.unpack_from("<I", out, p + 4)[0] + 15) & ~15
        self.assertEqual((magics, p), ([b"LBL1", b"ATR1", b"TXT2"], len(out)))

    def test_reuse(self):
        # ライラー is already in the area: no growth
        data = msbt(["クラプカ", "ライラー"])
        out, n = rq.rewrite_speakers(data, {"クラプカ": "ライラー"})
        self.assertEqual((n, len(out)), (1, len(data)))
        self.assertEqual(self.speakers(out), ["ライラー", "ライラー"])

    def test_left_alone(self):
        data = msbt(["イシュマール", None])
        self.assertEqual(rq.rewrite_speakers(data, {"クラプカ": "ライラー"}), (data, 0))
        self.assertEqual(rq.rewrite_speakers(data[:40], {"イシュマール": "x"}), (data[:40], 0))
        utf16 = bytearray(data)
        utf16[0xC] = 1
        self.assertEqual(rq.rewrite_speakers(bytes(utf16), {"イシュマール": "x"}), (bytes(utf16), 0))

    def test_only_quotes(self):
        # Die.msbt: the voice quotes change; the story's own deaths (a role, as in cutscenes) and the header labels do not
        labels = ["MID_DIE_Kra0", "MID_DIE_Kra0_01", "MID_RETREAT_Kra0_01", "MID_DIE_SCXX_00_Kai_001", "MID_EV_DIE_SC00_05_Kai_001",
                  "MID_LevelUp_Max_Kai0_00", "MID_Skill_LevelUp_Ism0M_00"]
        data = msbt(["クラプカ"] * 3 + ["カイ"] * 4, labels=labels)
        out, n = rq.rewrite_speakers(data, {"クラプカ": "ライラー", "カイ": "マーナ"})
        self.assertEqual(n, 4)
        self.assertEqual(self.speakers(out), ["クラプカ", "ライラー", "ライラー", "カイ", "カイ", "マーナ", "マーナ"])

    def test_quote_labels(self):
        for label in ("MID_LevelUp_Kra0_00", "MID_LevelUp_Min_Ism0F_02", "MID_LevelUp_Max0_00", "MID_LevelUp_Max_Max0_00",
                      "MID_Skill_LevelUp_Max_Kai1_00", "MID_DIE_Tah0_01", "MID_RETREAT_Tah0_01"):
            self.assertTrue(rq.is_quote_label(label), label)
        for label in ("MID_DIE_Tah0", "MID_DIE_SCXX_00_Kai_001", "MID_EV_DIE_SC00_05_Kai_001", "MID_EV_RETREAT_SC30_00_Nat_001",
                      "MID_LevelUp_Max", "MID_DIE_Tah0_", "MID_DIE_Tah0_01x", "MID_DIE_SCXX_Termination", "MID_LevelUp_Kra00_00"):
            self.assertFalse(rq.is_quote_label(label), label)

    def test_renames(self):
        p = ru.Person(person(ROWS))
        kai, tro, lin = p.find("Kai"), p.find("Tro"), p.find("Lin")
        # Troy's slot wears Cai: Cai's lines name トロイア; Lind keeps his own
        self.assertEqual(ru.speaker_renames([(tro, kai), (kai, lin), (lin, lin)]), {"カイ": "トロイア", "リンド": "カイ"})


if __name__ == "__main__":
    unittest.main()
