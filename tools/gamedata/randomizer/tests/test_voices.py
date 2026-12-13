# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the second Eshmel's voice clips (randomizer/voices.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
from randomizer import voices as rv  # noqa: E402
from randomizer.tests.builders import ROMFS, voice_list  # noqa: E402

NAMES = [("V_EN_AV_Ale0_Attack_H_00", 1), ("V_EN_AV_Ism0F_Attack_H_00", 1), ("V_EN_AV_Ism0M_Attack_H_00", 1), ("V_EN_AV_Kra0_Call_00", 1),
         ("V_EN_MID_DIE_Ism0F_01", 1), ("V_EN_MID_DIE_SCXX_00_Anh_001", 2), ("V_EN_MV00_00", 6), ("V_EN_PTV_Ism0F_01", 1)]


class TestVoices(unittest.TestCase):
    def test_add(self):
        data = voice_list(NAMES)
        out, n = rv.add_voice(data, "Ism0F", "Ksm0F")
        self.assertEqual(n, 3)
        recs = rv._records(out)
        self.assertEqual([r[0].upper() for r in recs], sorted(r[0].upper() for r in recs))   # upper-cased name order kept
        new = {r[0].decode(): r for r in recs if b"Ksm0F" in r[0]}
        self.assertEqual(sorted(new), ["V_EN_AV_Ksm0F_Attack_H_00", "V_EN_MID_DIE_Ksm0F_01", "V_EN_PTV_Ksm0F_01"])
        for name, (_, path, kind) in new.items():                                           # Eshmel's clip and kind
            self.assertEqual((path.decode(), kind), ("stream/%s.opus" % name.replace("Ksm0F", "Ism0F"), 1))
        self.assertEqual([r for r in recs if b"Ksm0F" not in r[0]], rv._records(data))       # the others as they were
        # Ksm0F sorts after Kra0, before MID: V_EN_AV_Kra0_Call_00 < V_EN_AV_Ksm0F_Attack_H_00
        self.assertEqual([r[0].decode() for r in recs][3:5], ["V_EN_AV_Kra0_Call_00", "V_EN_AV_Ksm0F_Attack_H_00"])
        self.assertEqual(rv.add_voice(out, "Ism0F", "Ksm0F"), (out, 0))                    # already there: left alone

    def test_left_alone(self):
        data = voice_list(NAMES)
        self.assertEqual(rv.add_voice(data, "Bal0", "Ksm0F"), (data, 0))
        self.assertEqual(rv.add_voice(data, "Ism0", "Ksm0"), (data, 0))                     # a whole _-separated part only
        for bad in (data[:-1], b"\0" + data[1:], data[:-6] + bytes(4)):
            self.assertEqual(rv.add_voice(bad, "Ism0F", "Ksm0F"), (bad, 0))

    def test_round_trip(self):
        data = voice_list(NAMES)
        self.assertEqual(rv.add_voice(data, "Ism0F", "Ksm0F")[0][:1], b"\1")
        self.assertEqual(len(rv._records(data)), len(NAMES))


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestVoicesInGame(unittest.TestCase):
    def test_lists(self):
        # 148 clips a language and sex (81 battle, 53 PTV, 14 level-up, death, retreat, class change), in order, the rest as it was
        for name in rv.VOICE_FILES:
            with open(os.path.join(ROMFS, "Sound", name + ".bin"), "rb") as fh:
                d = fh.read()
            recs = rv._records(d)
            for sex in "MF":
                out, n = rv.add_voice(d, "Ism0" + sex, "Ksm0" + sex)
                self.assertEqual(n, 148, (name, sex))
                got = rv._records(out)
                self.assertEqual([r[0].upper() for r in got], sorted(r[0].upper() for r in got))
                self.assertEqual([r for r in got if b"Ksm0" not in r[0]], recs)


if __name__ == "__main__":
    unittest.main()
