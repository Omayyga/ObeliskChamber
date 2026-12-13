# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the level-up, death, retreat and hub speakers and the second Eshmel's lines (randomizer/quotes.py)."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import inspect_romfs  # noqa: E402
from randomizer import units as ru, quotes as rq  # noqa: E402
from randomizer.tests.builders import ROMFS, ROWS, msbt, msbt_lines, person  # noqa: E402


def decode(data):
    """[(label, [the strings of fields 0, 4, 8, 12, 17], byte 16, TSY1 entry, AOCM byte, text)] of an msbt_lines() file, by line."""
    head, secs = rq._sections(data)
    sec = {m: b for m, b, _ in secs}
    lb, atr, tsy, txt, aocm = (sec[m] for m in (b"LBL1", b"ATR1", b"TSY1", b"TXT2", b"AOCM"))
    count, rec = struct.unpack_from("<II", atr, 0)
    labels = {}
    slots = struct.unpack_from("<I", lb, 0)[0]
    for i in range(slots):
        n, q = struct.unpack_from("<II", lb, 4 + 8 * i)
        for _ in range(n):
            name = lb[q + 1:q + 1 + lb[q]]
            assert rq.label_slot(name, slots) == i
            labels[struct.unpack_from("<I", lb, q + 1 + lb[q])[0]] = name.decode()
            q += 1 + lb[q] + 4
    assert struct.unpack_from("<I", txt, 0)[0] == count and struct.unpack_from("<H", aocm, 0)[0] == count and len(tsy) == 4 * count
    offs = list(struct.unpack_from("<%dI" % count, txt, 4))
    out = []
    for k in range(count):
        r = 8 + k * rec
        strs = [atr[v:atr.index(b"\0", v)].decode() for v in (struct.unpack_from("<I", atr, r + f)[0] for f in (0, 4, 8, 12, 17))]
        t = txt[offs[k]:txt.index(b"\0", offs[k])].decode()
        out.append((labels[k], strs, atr[r + 16], tsy[4 * k:4 * k + 4], aocm[2 + k], t))
    return out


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

    def test_every(self):
        # the hub files: every line naming a renamed speaker, whatever its label
        labels = ["MID_SV_ClassChange_Nuz0_00", "MID_GiftReaction_Gratitude_NORMAL_Jas_m01_001", "MID_SV_Bird_Answer_01"]
        data = msbt(["ヌッツォ", "ジャスミン", None], labels=labels)
        renames = {"ヌッツォ": "エスメラルダ", "ジャスミン": "ヨーカイ"}
        self.assertEqual(rq.rewrite_speakers(data, renames), (data, 0))
        out, n = rq.rewrite_speakers(data, renames, True)
        self.assertEqual(n, 2)
        self.assertEqual(self.speakers(out), ["エスメラルダ", "ヨーカイ", None])

    def test_renames(self):
        p = ru.Person(person(ROWS))
        kai, tro, lin = p.find("Kai"), p.find("Tro"), p.find("Lin")
        # Troy's slot wears Cai: Cai's lines name トロイア; Lind keeps his own
        self.assertEqual(ru.speaker_renames([(tro, kai), (kai, lin), (lin, lin)]), {"カイ": "トロイア", "リンド": "カイ"})


class TestCopyLines(unittest.TestCase):
    LINES = [("MID_DIE_Ism0F", None, ""), ("MID_DIE_Ism0F_01", "イシュマール", "I can't fall..."), ("MID_DIE_Kra0_01", "クラプカ", "Ugh"),
             ("MID_LevelUp_Ism0M_00", "イシュマール", "Hm."), ("MID_LevelUp_Ism0F_00", "イシュマール", "Yes!"),
             ("MID_DIE_SCXX_00_Ism_001", "イシュマール", "role")]

    def test_copy(self):
        data = msbt_lines(self.LINES)
        out, n = rq.copy_lines(data, "Ism0F", "Ksm0F", "ディートリヒ")
        self.assertEqual(n, 3)
        before, after = decode(data), decode(out)
        self.assertEqual(after[:len(before)], before)                         # the old lines as they were (strings moved with them)
        self.assertEqual([l[0] for l in after[len(before):]], ["MID_DIE_Ksm0F", "MID_DIE_Ksm0F_01", "MID_LevelUp_Ksm0F_00"])
        src = {l[0]: l for l in before}
        for line in after[len(before):]:
            s = src[line[0].replace("Ksm0F", "Ism0F")]
            self.assertEqual(line[2:], s[2:])                                 # byte field, TSY1, AOCM, text: the source's
            self.assertEqual(line[1][:3] + line[1][4:], s[1][:3] + s[1][4:])  # the other strings: the source's
            self.assertEqual(line[1][3], "ディートリヒ" if s[1][3] else "")      # the speaker: hers, none where none
        self.assertEqual(struct.unpack_from("<I", out, 0x12)[0], len(out))
        self.assertEqual(len(out) % 16, 0)
        self.assertEqual(rq.copy_lines(out, "Ism0F", "Ksm0F", "x"), (out, 0))   # already there: left alone

    def test_left_alone(self):
        data = msbt_lines(self.LINES)
        self.assertEqual(rq.copy_lines(data, "Bal0", "Ksm0F", "x"), (data, 0))   # no such voice
        old = msbt(["イシュマール"], labels=["MID_DIE_Ism0F_01"])                  # no ATO1, TSY1, AOCM
        self.assertEqual(rq.copy_lines(old, "Ism0F", "Ksm0F", "x"), (old, 0))
        self.assertEqual(rq.copy_lines(data[:-16], "Ism0F", "Ksm0F", "x"), (data[:-16], 0))

    def test_parts(self):
        # a whole _-separated part only: Ism0F is not part of Ism0FX
        data = msbt_lines([("MID_DIE_Ism0FX_01", "イシュマール", "a"), ("MID_Ism0F", "イシュマール", "b")])
        out, n = rq.copy_lines(data, "Ism0F", "Ksm0F", "x")
        self.assertEqual((n, decode(out)[-1][0]), (1, "MID_Ksm0F"))

    def test_build(self):
        data = msbt_lines(self.LINES)
        self.assertEqual(rq._build(*rq._sections(data)), data)


class TestHubFiles(unittest.TestCase):
    def test_hub_files(self):
        # the facilities pick their lines by the slot's own profile: their speakers are right as they are (owner's test, 2026-12-13)
        for name in ("Arena_Train", "Meal", "Serve", "Thermae", "Bird", "Stage_Act", "Stage_Watch", "Gmap_Wait"):
            self.assertNotIn(name, rq.HUB_FILES)


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestQuotesInGame(unittest.TestCase):
    def test_files(self):
        # every language's files are laid out so; her lines: 9 level-up, 4 death/retreat, 3 class change, for each sex
        msg = os.path.join(ROMFS, "Msg")
        for lang in sorted(os.listdir(msg)):
            if not os.path.isdir(os.path.join(msg, lang)):
                continue
            for name in rq.QUOTE_FILES + rq.HUB_FILES:
                with open(os.path.join(msg, lang, name + ".msbt.zst"), "rb") as fh:
                    d = inspect_romfs.unzstd(fh.read())
                self.assertEqual(rq._build(*rq._sections(d)), d, (lang, name))
                for sex in "MF":
                    out, n = rq.copy_lines(d, "Ism0" + sex, "Ksm0" + sex, "ディートリヒ")
                    self.assertEqual(n, {"Levelup": 9, "Die": 4, "Classchange": 3}.get(name, 0), (lang, name, sex))
                _, n = rq.rewrite_speakers(d, {"ヌッツォ": "エスメラルダ"}, name in rq.HUB_FILES)
                self.assertGreater(n, 0, (lang, name))   # Nuzzuo speaks in every one of them


if __name__ == "__main__":
    unittest.main()
