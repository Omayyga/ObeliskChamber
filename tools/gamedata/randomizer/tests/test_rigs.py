# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the portrait rigs: red eyes and the second Eshmel's texture bake (randomizer/rigs.py)."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
from randomizer import rigs as rr  # noqa: E402
from randomizer.tests.builders import mesh, scramble, skeleton  # noqa: E402


class TestEyeSlots(unittest.TestCase):
    def test_rename(self):
        data = skeleton(["Body", "Eye_W", "Eye", "Eye_Highlight", "EyeShadow", "Bear_Eye", "Eye_L"])
        out, renames = rr.rename_eye_slots(data)
        self.assertEqual(renames, [("Eye_W", "00_Eye_W"), ("Eye", "00_Eye"), ("Eye_Highlight", "00_Eye_Hi"), ("Eye_L", "00_Eye_L")])
        self.assertEqual(out, skeleton(["Body", "00_Eye_W", "00_Eye", "00_Eye_Hi", "EyeShadow", "Bear_Eye", "00_Eye_L"]))

    def test_long_name(self):
        # a name of 127 bytes or more takes two bytes of length
        long = "x" * 130
        data = skeleton([long, "Eye"], nonessential=False)
        out, renames = rr.rename_eye_slots(data)
        self.assertEqual(out, skeleton([long, "00_Eye"], nonessential=False))

    def test_whites_only(self):
        # Gladius (119): the iris is right, the whites are 00_EyeWhite
        out, renames = rr.rename_eye_slots(skeleton(["00_Eye", "00_EyeWhite", "Body"]))
        self.assertEqual(renames, [("00_EyeWhite", "00_Eye_W")])
        self.assertEqual(out, skeleton(["00_Eye", "00_Eye_W", "Body"]))

    def test_part3(self):
        # Sarang's Part 3 rig (052Later5y) numbers its eye slots 04_; Cai's (017Later5y) spells out its highlight
        out, renames = rr.rename_eye_slots(skeleton(["04_Eye_W", "04_Eye", "04_Eye_Hi", "04_Eye_Shadow", "00_Eyeline"]))
        self.assertEqual(renames, [("04_Eye_W", "00_Eye_W"), ("04_Eye", "00_Eye"), ("04_Eye_Hi", "00_Eye_Hi")])
        self.assertEqual(out, skeleton(["00_Eye_W", "00_Eye", "00_Eye_Hi", "04_Eye_Shadow", "00_Eyeline"]))
        out, renames = rr.rename_eye_slots(skeleton(["00_Eye_W", "00_Eye", "00_Eye_Highlight", "00_Eye_Shadow"]))
        self.assertEqual(renames, [("00_Eye_Highlight", "00_Eye_Hi")])

    def test_left_alone(self):
        for data in (skeleton(["00_Eye", "00_Eye_W", "Body"]),  # already has the names the effect looks for
                     skeleton(["Eye", "00_eye_w", "Eye_W"]),   # a new name is taken
                     skeleton(["Eye"], version="4.2.01"),      # another format
                     skeleton(["Eye"])[:40]):                  # cut short
            self.assertEqual(rr.rename_eye_slots(data), (data, []))


class TestBake(unittest.TestCase):
    SQUARE = (0, 0, 1, 0, 1, 1, 0, 1)

    def test_atlas(self):
        text = ("p.png\nsize:16,8\nfilter:Linear,Linear\npma:true\nA_Hair\nbounds:0,0,8,4\noffsets:1,2,10,6\nrotate:90\nB_Skin\n"
                "bounds:8,0,4,4\nrotate:true\nC\nbounds:12,4,4,4\n")
        w, h, regions = rr.atlas_regions(scramble(text))
        self.assertEqual((w, h), (16, 8))
        self.assertEqual(regions, {"A_Hair": (0, 0, 8, 4, 1, 2, 10, 6, 90), "B_Skin": (8, 0, 4, 4, 0, 0, 4, 4, 90),
                                   "C": (12, 4, 4, 4, 0, 0, 4, 4, 0)})
        self.assertNotIn("C", rr.atlas_regions(scramble(text + "C\nbounds:0,0,1,1\n"))[2])      # named twice
        self.assertIsNone(rr.atlas_regions(scramble(text + "\nq.png\nsize:4,4\n")))           # a second page
        self.assertIsNone(rr.atlas_regions(scramble("p.png\nA\nbounds:0,0,1,1\n")))          # no size
        self.assertIsNone(rr.atlas_regions(bytes([0xff]) + scramble(text)[1:]))                 # not text
        self.assertIsNone(rr.atlas_regions(scramble(text + "D\nbounds:0,0,1\n")))           # three bounds

    def test_meshes(self):
        # strings: 1 x, 2 Body_Skin, 3 Hair, 4 BHoodOff; slots Body_Skin, A_Hair, Cloth; default skin: Body_Skin mesh (key 2), Cloth mesh
        # (key 1); skin BHoodOff: A_Hair mesh (key 3), and a linked mesh in Body_Skin (key 1, path 3) of the default skin's mesh 2
        head = skeleton(["Body_Skin", "A_Hair", "Cloth"], strings=("x", "Body_Skin", "Hair", "BHoodOff"))[:-1] + bytes([0, 0, 0])
        tri = (0, 1, 2)
        default = bytes([2, 0, 1]) + mesh(2, self.SQUARE, tri) + bytes([2, 1]) + mesh(1, self.SQUARE, tri)
        linked = bytes([1, 0, 3, 3]) + b"\xff" * 4 + bytes([0, 2, 0, 0]) + bytes(8)
        named = bytes([4, 0, 0, 0, 0, 2, 1, 1]) + mesh(3, (0, 0, 1, 0, 0, 1), (0, 1, 2)) + bytes([0, 1]) + linked
        skel = head + default + bytes([1]) + named + b"TAIL"
        got = rr._skel_meshes(skel)
        self.assertEqual([(k, r, tuple(t)) for k, r, _, t in got], [(0, "Body_Skin", tri), (3, "x", tri), (2, "Hair", tri),
                                                                    (0, "Hair", tri)])
        self.assertEqual(got[3][2], got[0][2])                                  # the parent's uvs
        self.assertEqual([r for _, r, _, _ in rr._skel_meshes(skel, ("default",))], ["Body_Skin", "x"])
        self.assertIsNone(rr._skel_meshes(skel[:-10]))
        self.assertIsNone(rr._skel_meshes(skeleton(["a"], version="4.2.0")))

    def test_cover(self):
        maps, touched = [bytearray(16 * 8) for _ in range(4)], set()
        rr._cover(maps, touched, 16, 8, 2, (4, 0, 8, 8, 0, 0, 8, 8, 0), self.SQUARE, (0, 1, 2, 0, 2, 3))
        rows = [bytes(maps[2][r * 16:(r + 1) * 16]) for r in range(8)]
        self.assertEqual(rows, [bytes(4) + b"\1" * 8 + bytes(4)] * 8)        # the whole region, nothing outside it
        self.assertEqual(touched, {1, 2, 5, 6})
        # a half square (one triangle) of a region stripped and rotated 90: original 8 x 8, packed 4 wide 8 tall at (0, 0)
        maps, touched = [bytearray(16 * 8) for _ in range(4)], set()
        rr._cover(maps, touched, 16, 8, 3, (0, 0, 8, 4, 0, 4, 8, 8, 90), self.SQUARE, (0, 1, 2))
        self.assertEqual(touched, set())                                        # not a tint kind
        # uv (0, 0), (1, 0), (1, 1) land on (0, 8), (0, 0), (8, 0): the centres with x + y <= 8, inside the packed 4 x 8
        self.assertEqual([[maps[3][r * 16 + c] for c in range(16)] for r in range(8)],
                         [[int(c < 4 and c + r <= 7) for c in range(16)] for r in range(8)])
        # degenerate and out-of-range triangles: nothing
        maps = [bytearray(16 * 8) for _ in range(4)]
        rr._cover(maps, set(), 16, 8, 0, (0, 0, 8, 8, 0, 0, 8, 8, 0), self.SQUARE, (0, 0, 1, 0, 1, 9))
        self.assertEqual(sum(maps[0]), 0)
        # a vertex far off the page: the mesh is left out
        rr._cover(maps, set(), 16, 8, 0, (0, 0, 8, 8, 0, 0, 8, 8, 0), (0, 0, 1, 0, 1, 1, 1e6, 0), (0, 1, 2))
        rr._cover(maps, set(), 16, 8, 0, (0, 0, 8, 8, 0, 0, 8, 8, 0), (0, 0, 1, 0, 1, 1, float("nan"), 0), (0, 1, 2))
        self.assertEqual(sum(maps[0]), 0)

    def test_blocks(self):
        regions = {"S": (0, 0, 8, 4, 0, 0, 8, 4, 0), "H": (0, 4, 4, 4, 0, 0, 4, 4, 0), "O": (4, 4, 4, 4, 0, 0, 4, 4, 0),
                   "L": (8, 0, 2, 4, 0, 0, 2, 4, 0)}
        sq = (0, 1, 2, 0, 2, 3)
        meshes = [(0, "S", self.SQUARE, sq), (2, "H", self.SQUARE, sq), (3, "O", self.SQUARE, sq), (1, "L", self.SQUARE, sq),
                  (0, "missing", self.SQUARE, sq)]
        # block 2 (x 8-11, rows 0-3): lip covers 8 pixels, nothing else; block 5 (x 4-7, rows 4-7): only the other part
        self.assertEqual(rr.bake_blocks(16, 8, regions, meshes), {0: 0, 1: 0, 2: 1, 4: 2})
        # a tie between a kind and the other attachments goes to the kind (S also drawn by another slot)
        self.assertEqual(rr.bake_blocks(16, 8, regions, meshes + [(3, "S", self.SQUARE, sq)]), {0: 0, 1: 0, 2: 1, 4: 2})
        # hair on one column of block 5, the other part on all of it: left; skin and hair, 8 pixels each: skin (TINT_SLOTS order)
        regions.update({"h": (4, 4, 1, 4, 0, 0, 1, 4, 0), "s": (12, 0, 4, 2, 0, 0, 4, 2, 0), "t": (12, 2, 4, 2, 0, 0, 4, 2, 0)})
        meshes += [(2, "h", self.SQUARE, sq), (2, "s", self.SQUARE, sq), (0, "t", self.SQUARE, sq)]
        self.assertEqual(rr.bake_blocks(16, 8, regions, meshes), {0: 0, 1: 0, 2: 1, 3: 0, 4: 2})

    def test_block_linear(self):
        # in a GOB: row bit 0 (16), row bit 1 (32), the next 16 bytes (64), row bit 2 (128), the other 32-byte half (256)
        self.assertEqual([rr.block_linear(x, y, 512, 16) for x, y in ((0, 0), (0, 1), (0, 2), (1, 0), (0, 4), (2, 0), (4, 0), (0, 8),
                                                                      (0, 128))],
                         [0, 16, 32, 64, 128, 256, 16 * 512, 512, 128 * 16 * 512])

    @staticmethod
    def block(fields):
        """A BC7 block from (value, bits) fields, first in the lowest bits."""
        v, pos = 0, 0
        for value, bits in fields:
            v |= value << pos
            pos += bits
        return v.to_bytes(16, "little")

    def test_bc7(self):
        # mode 6: R, G, B, A endpoints of 7 bits, p-bits 1 and 0, 63 index bits
        blk = self.block([(1 << 6, 7), (100, 7), (20, 7), (64, 7), (0, 7), (127, 7), (127, 7), (127, 7), (90, 7), (1, 1), (0, 1),
                          (0x5A5A5A5A5A5A5A5A >> 1, 63)])
        self.assertEqual(rr.bc7_tint(blk, (255, 255, 255)), blk)
        # fields R0 R1 G0 G1 B0 B1 A0 A1, endpoint 0 with p-bit 1, endpoint 1 with 0: values 201, 40, 129, 0, 255, 254 (alpha 255, 180)
        # times 128 / 255: 101 (50 p1), 20 (10 p0), 65 (32 p1), 0, 128 and 127 (63: 127 and 126 the nearest, the lower q on a tie)
        tail = [(127, 7), (90, 7), (1, 1), (0, 1), (0x5A5A5A5A5A5A5A5A >> 1, 63)]
        self.assertEqual(rr.bc7_tint(blk, (128, 128, 128)),
                         self.block([(1 << 6, 7), (50, 7), (10, 7), (32, 7), (0, 7), (63, 7), (63, 7)] + tail))
        self.assertEqual(rr.bc7_tint(blk, (128, 128, 0)), self.block([(1 << 6, 7), (50, 7), (10, 7), (32, 7), (0, 7), (0, 7), (0, 7)] + tail))
        # mode 5, rotation 1 (alpha and red swapped): red lives in the 8-bit alpha field, the 7-bit "red" is alpha
        blk = self.block([(1 << 5, 6), (1, 2), (100, 7), (100, 7), (60, 7), (60, 7), (30, 7), (30, 7), (200, 8), (40, 8), (0, 62)])
        want = self.block([(1 << 5, 6), (1, 2), (100, 7), (100, 7), (30, 7), (30, 7), (15, 7), (15, 7), (100, 8), (20, 8), (0, 62)])
        self.assertEqual(rr.bc7_tint(blk, (128, 128, 128)), want)
        # mode 1: 6-bit colours, a p-bit per subset; the partition, indices kept
        blk = self.block([(1 << 1, 2), (13, 6), (63, 6), (0, 6), (10, 6), (20, 6), (30, 6), (40, 6), (50, 6), (60, 6), (5, 6), (15, 6),
                          (25, 6), (35, 6), (1, 1), (0, 1), (0x2AAAAAAAAAAA, 46)])
        out = rr.bc7_tint(blk, (255, 255, 255))
        self.assertEqual(out, blk)
        self.assertEqual(rr.bc7_tint(bytes(16), (1, 2, 3)), bytes(16))         # mode 8: as it is

    @staticmethod
    def bntx(width, height, blocks):
        """A minimal BNTX: BRTI at 0x20 (2D, block linear, 1 mip, BC7, GOB height 1), the mip table at 0xa0, data at 0x100."""
        brti = bytearray(0x80)
        brti[0:4] = b"BRTI"
        struct.pack_into("<HxxH", brti, 0x12, 0, 1)
        struct.pack_into("<I", brti, 0x1C, rr.BC7_UNORM)
        struct.pack_into("<II", brti, 0x24, width, height)
        struct.pack_into("<I", brti, 0x50, len(blocks))
        struct.pack_into("<Q", brti, 0x70, 0xA0)
        return b"BNTX" + bytes(0x1C) + bytes(brti) + struct.pack("<Q", 0x100) + bytes(0x58) + blocks

    def test_texture(self):
        bw = 4
        size = rr.block_linear(bw - 1, 1, bw, 1) + 16
        blk = self.block([(1 << 6, 7), (100, 7), (100, 7), (100, 7), (100, 7), (100, 7), (100, 7), (127, 7), (127, 7), (0, 2),
                          (0, 63)])
        data = self.bntx(16, 8, blk * (size // 16))
        self.assertEqual(rr.bntx_texture(data), (rr.BC7_UNORM, 16, 8, 1, 0x100, size))
        atlas = scramble("p.png\nsize:16,8\nH_Hair\nbounds:0,0,4,4\n")
        head = skeleton(["H_Hair"], strings=("H_Hair",))[:-1] + bytes([0, 0, 0])
        skel = head + bytes([1, 0, 1]) + mesh(1, self.SQUARE, (0, 1, 2, 0, 2, 3)) + bytes([0])
        colours = [None, None, bytes([128, 255, 0, 255])]
        out, note = rr.bake_texture(data, atlas, skel, colours)
        self.assertEqual(note, "blocks tinted: skin 0, lip 0, hair 1 (1 meshes)")
        tinted = rr.bc7_tint(blk, colours[2])
        self.assertNotEqual(tinted, blk)
        self.assertEqual(out[0x100:0x110], tinted)                              # block (0, 0)
        self.assertEqual(out[0x110:], data[0x110:])
        self.assertEqual(rr.bake_texture(data, atlas, skel, [None] * 3)[0], data)
        self.assertEqual(rr.bake_texture(data, scramble("p.png\nsize:8,8\nH\nbounds:0,0,4,4\n"), skel, colours),
                         (None, "the atlas does not read as one page the texture's size"))
        self.assertEqual(rr.bake_texture(data, atlas, skel[:-3], colours), (None, "the skeleton's skins do not read"))
        self.assertEqual(rr.bake_texture(data[:-16], atlas, skel, colours)[0], None)
        # through kasumi_rig_file: the texture renamed (the BNTX name), then baked
        named = data[:0x18] + b"\x03\x00016\x00" + data[0x1E:]
        out, note = rr.kasumi_rig_file("bntx.zst", named, "016", colours, "901", True, (atlas, skel, ("default",)))
        self.assertEqual(note, "texture 901; blocks tinted: skin 0, lip 0, hair 1 (1 meshes)")
        self.assertEqual(out[0x18:0x1E], b"\x03\x00901\x00")
        self.assertEqual(out[0x100:0x110], tinted)
        out, note = rr.kasumi_rig_file("bntx.zst", named, "016", colours, "901", True, (atlas[:3], skel, None))
        self.assertTrue(note.startswith("texture 901; not baked: "), note)


if __name__ == "__main__":
    unittest.main()
