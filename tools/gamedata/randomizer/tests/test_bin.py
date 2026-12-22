# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the GameData container reader and grower (gamedata_bin.py, gamedata_edit.py) and the seeded generator."""
import contextlib
import io
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
import gamedata_edit as ge  # noqa: E402
import inspect_romfs as ir  # noqa: E402
from randomizer import cli, common as rc  # noqa: E402
from randomizer.tests.builders import PERSON_FIELDS, REC, ROWS, person  # noqa: E402


class TestGameDataBin(unittest.TestCase):
    def setUp(self):
        self.data = person(ROWS)
        self.b = gb.GameDataBin(self.data)

    def test_table_and_schema(self):
        t = self.b.table("個人")
        self.assertEqual((t.depth, t.rec_size), (1, REC))
        self.assertEqual([(f.name, f.type, f.size, f.off) for f in t.fields], PERSON_FIELDS)
        self.assertEqual([self.b.key(r) for r in t.records()], [r[0] for r in ROWS])

    def test_values(self):
        t = self.b.table("個人")
        kai = list(t.records())[1]
        self.assertEqual(self.b.string(kai + 0x20), "MPID_Kai")
        self.assertEqual(self.b.value(kai, t.field("性別")), 1)
        self.assertIsNone(self.b.ptr(kai + 0x48))                  # a null field is not in the pointer list
        rec = self.b.record(t, kai)
        self.assertEqual(rec["$key"], "PID_カイ")
        self.assertEqual(rec["アセットフラグ"], "AID_カイ")
        self.assertNotIn("アセット流用", rec)

    def test_not_a_container(self):
        self.assertIsNone(gb.parse(b"\x00" * 64))
        self.assertIsNone(gb.parse(self.data[:-1]))
        self.assertIsNone(gb.parse(b"MsgStdBn"))

    def test_pointer_outside_the_data(self):
        dsz = self.b.data_size
        for at, ok in ((dsz - 8, True), (dsz - 7, False), (2 ** 64 - 1, False)):
            d = bytearray(self.data)
            struct.pack_into("<Q", d, gb.HEADER + dsz, at)     # the first of the pointer list
            self.assertEqual(gb.parse(bytes(d)) is not None, ok, at)

    def test_table_outside_the_data(self):
        obj = next(at for at, name in self.b.labels if name == "個人")
        schema = self.b.ptr(obj - 0x20 + 24)
        for at in (schema + 28, obj - 0x20 + 20, obj + 0x10):      # a field's offset, the number of fields, the number of records
            d = bytearray(self.data)
            struct.pack_into("<I", d, gb.HEADER + at, 0xFFFFFFF0)
            b = gb.parse(bytes(d))
            self.assertEqual(b.tables(), [])
            with self.assertRaises(gb.FormatError):
                b.table("個人")

    def test_inspect_dump(self):
        self.assertEqual(ir.kind(self.data), "gamedata")
        out = ir.decode(self.data)
        self.assertEqual(out["$gamedata"]["個人"][2]["名前"], "MPID_Troja")


class TestDamagedFiles(unittest.TestCase):
    """The command line names a damaged file of the dump."""

    def dump(self, folder, person_bin):
        os.makedirs(os.path.join(folder, "GameData", "Gmap"))
        for name, data in (("Person.bin", person_bin), ("Good.bin", person(ROWS)), (os.path.join("Gmap", "Data.bin"), b"no table file")):
            with open(os.path.join(folder, "GameData", name), "wb") as fh:
                fh.write(data)

    def test_named(self):
        good = person(ROWS)
        with tempfile.TemporaryDirectory() as folder:
            self.dump(folder, good)
            self.assertEqual(cli.damaged_files(folder), [])
        with tempfile.TemporaryDirectory() as folder:
            self.dump(folder, good[:-9])
            self.assertEqual(cli.damaged_files(folder), ["GameData/Person.bin: header sizes do not match the file"])
            with contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO())), self.assertRaises(SystemExit) as stopped:
                cli.main([folder, "--seed", "1", "--no-units"])
            self.assertIn("GameData/Person.bin: header sizes", str(stopped.exception))


class TestSplitMix(unittest.TestCase):
    def test_reference_values(self):
        r = rc.SplitMix64(1234567)   # the reference implementation's published sequence
        self.assertEqual([r.next() for _ in range(3)], [6457827717110365317, 3203168211198807973, 9817491932198370423])

    def test_fnv(self):
        self.assertEqual(rc.fnv1a64(b""), 0xCBF29CE484222325)
        self.assertEqual(rc.fnv1a64(b"a"), 0xAF63DC4C8601EC8C)


class TestEditor(unittest.TestCase):
    def test_round_trip(self):
        data = person(ROWS)
        self.assertEqual(ge.Editor(data).build(), data)

    def test_insert_moves_what_follows(self):
        data = person(ROWS)
        b = gb.GameDataBin(data)
        t = b.table("個人")
        recs = list(t.records())
        e = ge.Editor(data)
        e.insert(recs[3], bytes(0x40))                          # 0x40 bytes before Lind's base record
        e.set_ptr(recs[3], "PID_新しい")                        # a new pointer to a new string, in the inserted bytes
        e.set_ptr(recs[3] + 8, "PID_カイ")                      # one to a string the pool already has
        e.add_label(recs[3], "新しい")
        out = gb.GameDataBin(e.build())
        t2 = out.table("個人")
        # the table still counts its records from the same first one: the inserted bytes now sit where Lind's base record was, and
        # their key field was just pointed at PID_カイ
        self.assertEqual([out.key(r) for r in t2.records()][:4], [r[0] for r in ROWS][:3] + ["PID_カイ"])
        self.assertEqual(out.string(recs[3]), "PID_新しい")
        self.assertEqual(out.string(recs[3] + 8), "PID_カイ")
        moved = recs[3] + 0x40
        self.assertEqual(out.key(moved), "PID_リンド")
        self.assertEqual(out.string(moved + 0x20), "MPID_Lindo")
        self.assertIn((recs[3], "新しい"), out.labels)
        self.assertIn((moved, "PID_リンド"), out.labels)        # labels at or after the insert move
        self.assertEqual(len(out.ptrs), len(b.ptrs) + 2)


if __name__ == "__main__":
    unittest.main()
