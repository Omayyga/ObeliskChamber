"""Tests of the script reader that adds commands and functions."""
import glob
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
from randomizer.Randomise_Bal import script as rs  # noqa: E402
from randomizer.common import fnv1a64  # noqa: E402
from randomizer.tests.builders import ROMFS  # noqa: E402

CALL, RET, JMP, JNZ, CALLSYS, CALLBND, SUSPEND, JMPP = 9, 10, 11, 13, 61, 62, 63, 57
PROVEN = 0x2eea7d9a95418ada   # the file the game was seen to run


def text(s):
    return bytes([2 * len(s)]) + s


def small(published=b"\x01r\x00"):
    """Main() { Log(); }, with every number written by hand."""
    body = b"\x01" + bytes(5)   # no enums, classes, funcdefs, typedefs, globals
    body += b"\x01f" + text(b"Main") + b"\x00\x40\x50\x00" + b"\x00\x01\x00\x00" + b"\x00\x03\x3f\x3e\x00\x0a\x00" + b"\x00"
    body += published
    body += b"\x01f" + text(b"Log") + b"\x01" + b"\x00\x05\x00\x00" + text(b"Common")   # its type is number 1
    body += b"\x00\x00\x00\x00"   # no types, type numbers, used functions, engine globals
    body += b"\x02" + text(b"MID_a") + b"\x03"   # the second constant is string 1, Log
    body += b"\x00"
    head = bytearray(rs.HEADER_SIZE)
    head[:4] = rs.MAGIC
    struct.pack_into("<II", head, 4, rs.HEADER_SIZE, len(body))
    return bytes(head) + body


def newImport(name):
    return [("b", ord("f")), ("s", name), rs.INT, ("v", 0), ("v", rs.IMPORT_KIND), ("b", 0), ("s", b""), ("s", b"BmapCommon")]


class TestScript(unittest.TestCase):
    def test_numbers(self):
        edges = [s * ((1 << k) + x) for k in range(63) for x in (-1, 0) for s in (1, -1)]
        for v in edges:
            r = rs._Reader(bytes(rs.HEADER_SIZE) + rs.encode(v))
            self.assertEqual((r.number(), r.i), (v, len(r.d)))
        self.assertEqual([rs.encode(v) for v in (0x3F, 0x40, -1, 0x2000)], [b"\x3f", b"\x40\x40", b"\x81", b"\x60\x20\x00"])

    def test_read(self):
        s = rs.read(small())
        self.assertEqual(s.function("Main").ops, [(SUSPEND, []), (CALLBND, [0]), (RET, [0])])
        self.assertEqual(s.sections["constants"], [[("s", b"MID_a")], [("s", b"Log")]])
        self.assertIsNone(s.function("main"))

    def test_damaged(self):
        d = small()
        for n in range(len(d)):
            self.assertIsNone(rs.read(d[:n]))
        self.assertIsNone(rs.read(d + b"\0"))
        self.assertIsNone(rs.read(small(published=b"\x01r\x80")))   # -0 is never written
        for at in range(rs.HEADER_SIZE, len(d)):
            for value in (0x00, 0x7F, 0x80, 0xFF):
                changed = d[:at] + bytes([value]) + d[at + 1:]
                s = rs.read(changed)
                self.assertTrue(s is None or s.write() == changed)

    def test_add(self):
        s = rs.read(small())
        command = s.addItem("imports", newImport(b"GameModeGet"))
        self.assertEqual((command, s.addItem("imports", newImport(b"GameModeGet"))), (1, 1))
        call = s.addFunction("Added", [(CALLBND, [command]), (RET, [0])])
        self.assertTrue(s.insertOps("Main", 2, [(CALL, [call])]))

        s = rs.read(s.write())
        self.assertEqual([f.name for f in s.sections["functions"]], ["Main", "Added"])
        self.assertEqual(s.function("Main").ops, [(SUSPEND, []), (CALLBND, [0]), (CALL, [call]), (RET, [0])])
        self.assertEqual(s.sections["published"][1], [("b", ord("r")), ("v", 1)])
        self.assertEqual(s.sections["constants"], [[("s", b"MID_a")], [("s", b"Log")]])   # numbered anew, still Log

    def test_insert(self):
        def script(ops, blocks=()):
            s = rs.read(small())
            f = s.function("Main")
            f.ops, f.objects, f.blocks = [(c, list(a)) for c, a in ops], [("v", 0)], list(blocks)
            return s, f

        two = [(SUSPEND, []), (SUSPEND, [])]
        ops = [(JNZ, [2]), (SUSPEND, []), (SUSPEND, []), (JMP, [-4]), (RET, [0])]   # to 3, to 0
        for at, jumps in ((0, (2, -6)), (1, (4, -6)), (3, (2, -6)), (4, (2, -4))):
            s, f = script(ops, [(1, 4, 1), (3, 4, 0)])
            self.assertTrue(s.insertOps("Main", at, two))
            self.assertEqual(tuple(a[0] for c, a in f.ops if c in rs.JUMPS), jumps, at)
            self.assertEqual([x for x, _, _ in f.blocks], [x + 2 if x >= at else x for x in (1, 3)])

        table = [(JMPP, [4]), (JMP, [2]), (JMP, [1]), (SUSPEND, []), (RET, [0])]
        self.assertEqual([script(table)[0].insertOps("Main", at, two) for at in range(7)], [True, False, False, True, True, True, False])
        self.assertFalse(script(ops)[0].insertOps("None", 0, two))


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestScriptInGame(unittest.TestCase):
    def test_scripts(self):
        import inspect_romfs
        found = 0
        for path in glob.glob(os.path.join(ROMFS, "Script", "*", "*.bin.zst")):
            with open(path, "rb") as fh:
                found += rs.read(inspect_romfs.unzstd(fh.read())) is not None
        self.assertEqual(found, 136)   # the other 47 define a class

    def test_proven(self):
        """Turn 1's first line twice in Classic mode."""
        import inspect_romfs
        with open(os.path.join(ROMFS, "Script/bmap/SC00_15.bin.zst"), "rb") as fh:
            s = rs.read(inspect_romfs.unzstd(fh.read()))

        mode = s.addItem("imports", newImport(b"GameModeGet"))
        classic = s.addItem("engineGlobals", [("s", b"Classic"), ("s", b"game::gamemode"), rs.CONST_INT, ("b", 0)])
        line = [(c, a) for c, a in s.function("Turn1P").ops[38:49]]
        ops = [(SUSPEND, []), (CALLBND, [mode]), (85, [12]), (87, [16, 2 * classic + 1]), (53, [12, 16]), (JNZ, [12]), (SUSPEND, []), *line,
               (SUSPEND, []), (RET, [0])]
        objects = [("v", 2), *rs.STRING, ("v", 8), *rs.STRING, ("v", 4), ("v", 1)]

        call = s.addFunction("Turn1PClassic", ops, 16, objects, [(6, 0, 2), (11, 4, 1), (15, 4, 0), (18, 0, 3)])
        self.assertTrue(s.insertOps("Turn1P", 49, [(SUSPEND, []), (CALL, [call])]))
        self.assertEqual(fnv1a64(s.write()), PROVEN)


if __name__ == "__main__":
    unittest.main()
