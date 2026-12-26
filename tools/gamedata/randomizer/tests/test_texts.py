"""Tests of the new names and titles in the message files (randomizer/texts.py)."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import inspect_romfs  # noqa: E402
from randomizer import texts as rx, titles as rt  # noqa: E402
from randomizer.quotes import _sections, label_slot  # noqa: E402
from randomizer.tests.builders import ROMFS, msbt_lines  # noqa: E402

TAG = "\x0e\x01\0\0\0\0\0"


def readTexts(data):
    """Label -> (its text's bytes, its string attributes and the rest of its record's bytes, style, AOCM byte)."""
    body = {magic: part for magic, part, _ in _sections(data)[1]}
    lbl, atr, txt = body[b"LBL1"], body[b"ATR1"], body[b"TXT2"]
    count, rec = struct.unpack_from("<II", atr, 0)
    offs = sorted(o for o in set(struct.unpack("<%dI" % (len(body[b"ATO1"]) // 4), body[b"ATO1"])) if o < rec)
    starts = struct.unpack_from("<%dI" % count, txt, 4) + (len(txt),)
    out = {}
    slots = struct.unpack_from("<I", lbl, 0)[0]
    for i in range(slots):
        n, q = struct.unpack_from("<II", lbl, 4 + 8 * i)
        for _ in range(n):
            end = q + 1 + lbl[q]
            assert label_slot(lbl[q + 1:end], slots) == i
            k = struct.unpack_from("<I", lbl, end)[0]
            fields = []
            for a, b in zip(offs, offs[1:] + [rec]):
                v = atr[8 + k * rec + a:8 + k * rec + b]
                at = struct.unpack("<I", v)[0] if b - a == 4 else 0
                fields.append(atr[at:atr.index(b"\0", at)] if 8 + count * rec <= at < len(atr) else v)
            out[lbl[q + 1:end].decode("utf-8")] = (txt[starts[k]:starts[k + 1]], fields, body[b"TSY1"][4 * k:4 * k + 4], body[b"AOCM"][2 + k])
            q = end + 4
    return out


class TestTexts(unittest.TestCase):
    def test_front_tags(self):
        self.assertEqual(rx.frontTags(TAG.encode() + b"Bringer of War\0"), TAG.encode())
        self.assertEqual(rx.frontTags(b"\x0e\x08\0\x03\0\x02\0ab" + TAG.encode() + b"x\0"), b"\x0e\x08\0\x03\0\x02\0ab" + TAG.encode())
        self.assertEqual(rx.frontTags(b"War " + TAG.encode() + b"\0"), b"")

    def test_add(self):
        data = msbt_lines([("MPID_Leda", "Led", TAG + "Leda"), ("MPID_Ishmal", None, "Eshmel"), ("MPID_Kai", "Kai", "Cai")])
        out, n = rx.addTexts(data, "MPID_Leda", [("New_A", "Katarina"), ("New_B", None)])
        self.assertEqual(n, 2)
        old, new = readTexts(data), readTexts(out)
        self.assertEqual({k: new[k] for k in old}, old)
        self.assertEqual(new["New_A"], ((TAG + "Katarina\0").encode(),) + old["MPID_Leda"][1:])
        self.assertEqual(new["New_B"], (b"Eshmel\0",) + old["MPID_Leda"][1:])

    def test_left_alone(self):
        data = msbt_lines([("MPID_Leda", "Led", "Leda")])
        self.assertEqual(rx.addTexts(data, "MPID_Kai", [("New", "x")]), (data, 0))
        self.assertEqual(rx.addTexts(data, "MPID_Leda", [("MPID_Leda", "x")]), (data, 0))
        self.assertEqual(rx.addTexts(b"junk", "MPID_Leda", [("New", "x")]), (b"junk", 0))


@unittest.skipUnless(ROMFS, "FEFW_ROMFS is not set")
class TestTextsInGame(unittest.TestCase):
    def test_every_language(self):
        folder = os.path.join(ROMFS, "Msg")
        langs = sorted(x for x in os.listdir(folder) if os.path.isdir(os.path.join(folder, x)))
        self.assertEqual(len(langs), 12)
        for lang in langs:
            for name in rx.TEXT_FILES:
                with open(os.path.join(folder, lang, name + ".msbt.zst"), "rb") as fh:
                    data = inspect_romfs.unzstd(fh.read())
                anchor, texts = rx.newTexts(name, lang)
                out, n = rx.addTexts(data, anchor, texts)
                old, new = readTexts(data), readTexts(out)
                self.assertEqual(n, len(texts))
                self.assertEqual({k: new[k] for k in old}, old)
                self.assertEqual(set(new) - set(old), {label for label, _ in texts})

                # >> a title goes on the same side of the name as the game's own <<
                if name == "Roster":
                    side = old[rt.TITLE_ANCHOR][0][:1] == b"\x0e"
                    self.assertEqual(side, lang[2:] not in ("ja", "ko", "zh"))
                    for label, text in texts:
                        self.assertEqual(new[label][0], (TAG if side else "").encode() + text.encode() + b"\0")


if __name__ == "__main__":
    unittest.main()
