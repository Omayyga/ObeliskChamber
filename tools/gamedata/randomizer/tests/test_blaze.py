"""Tests of the Blaze Arts and Overblaze animations (randomizer/blaze.py)."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
import inspect_romfs  # noqa: E402
from randomizer import assets as ra, blaze as rb  # noqa: E402
from randomizer.tests.builders import ROMFS, Builder, anim_asset_table, look_entries, table  # noqa: E402

CAI, DIT, SEO, LED, MNA = "AID_カイ", "AID_ディートリヒ", "AID_セオドラ", "AID_レダ", "AID_マーナ"   # カイ [Cai], ディートリヒ [Dietrich], セオドラ [Theodora], レダ [Leda], マーナ [Mahna]
NAZ, SOT, UW = "AID_ナジャ", "AID_ソティス", "SID_冥界兵"   # ナジャ [Nezha], ソティス [Sothis], 冥界兵 [Underworld Soldier]
TAL, ORH, FOT = "AID_タリムーン", "AID_オルヘル", "AID_フォトナ"   # タリムーン [Talimun], オルヘル [Orchel], フォトナ [Fortuna]
MOTIONS = ("OverBlaze1",) + rb.MOTIONS


class Unit:
    def __init__(self, ident, aid, gender):
        self.ident, self.aid, self.gender = ident, aid, gender


def animSets(names):
    b = Builder()
    columns = [("IdleLoop", "string", 8, 0x20)] + [(m, "string", 8, 0x28 + 8 * i) for i, m in enumerate(MOTIONS)]

    def write(at, row):
        for i, value in enumerate(("&", "&", "&", "&", "&BlazeArts2")):
            b.strptr(at + 0x20 + 8 * i, value)

    table(b, rb.T_ANIMSET, columns, 0x48, [(n,) for n in names], write, label_records=True)
    b.labels.sort()
    return b.build()


def readSets(data):
    b = gb.GameDataBin(data)
    t = b.table(rb.T_ANIMSET)
    return {b.key(r): {f.name: b.string(r + f.off) for f in t.fields if b.string(r + f.off) is not None} for r in t.records()}


class TestBlazeSwaps(unittest.TestCase):
    def test_swaps(self):
        dit, naz, seo, sot = Unit("Dit", DIT, 1), Unit("Naz", NAZ, 1), Unit("Seo", SEO, 2), Unit("Sot", SOT, 2)
        self.assertEqual(rb.blazeSwaps([(dit, naz), (seo, sot), (naz, dit)]), [(DIT, NAZ, "Dit -> Naz", False), (SEO, SOT, "Seo -> Sot", False)])
        self.assertEqual(rb.blazeSwaps([(dit, sot), (seo, naz)]), [(DIT, SOT, "Dit -> Sot", True), (SEO, NAZ, "Seo -> Naz", True)])
        self.assertEqual(rb.blazeSwaps([(dit, dit)]), [])

    def test_entries(self):
        self.assertEqual(rb.lookEntries([(DIT, NAZ, "", False)]), [([NAZ], "AB_019MA_W0")])
        self.assertEqual(rb.lookEntries([(CAI, DIT, "", False)]), [([DIT], "AB_017kMA_W0"), ([DIT, "AID_カイ1章"], "AB_717kMA_W0")])   # 1章 [chapter 1]
        self.assertEqual(rb.lookEntries([(LED, "AID_カスミ", "", False)]),   # カスミ [Kasumi]
                         [(["AID_カスミ"], "AB_023kFA_W0"), (["AID_カスミ", UW], "AB_023bFA_W0"), (["AID_カスミ", "AID_レダ冥将"], "AB_023bFA_W0")])   # 冥将 [Underworld general]

        # >> Mahna has no Overblaze -> she takes Theodora's; Mahna's replacement does not take her idle <<
        self.assertEqual(rb.lookEntries([(SEO, MNA, "", False)]), [([MNA], "AB_022FA_W0")])
        self.assertEqual(rb.lookEntries([(MNA, SOT, "", False)])[0], ([SOT], "AB_104kFA_W0"))

    def test_crossed(self):
        self.assertEqual(rb.lookEntries([(DIT, SOT, "", True)]), [([SOT], "AB_019FA_W0")])
        self.assertEqual(rb.lookEntries([(LED, DIT, "", True)])[:2], [([DIT], "AB_023kMA_W0"), ([DIT, UW], "AB_023bMA_W0")])
        self.assertEqual(rb.lookEntries([(MNA, NAZ, "", True)])[0], ([NAZ], "AB_104kMA_W0"))


class TestBlazeFiles(unittest.TestCase):
    def test_sets(self):
        data = animSets(["AB_999MA_W0"] + list(rb.FILES))
        out, n = rb.applySets(data)
        old, new = readSets(data), readSets(out)
        self.assertEqual(n, 34)
        self.assertEqual({k: new[k] for k in old}, old)
        self.assertEqual(new["AB_019kMA_W0"], {"BlazeArts1": "AB_019MA_W0&", "BlazeArts2": "AB_019MA_W0&", "BlazeArts3": "AB_019MA_W0_BlazeArts2"})
        self.assertEqual(new["AB_019FA_W0"], {"BlazeArts1": "AB_019FA_W0&", "BlazeArts2": "AB_019FA_W0&", "BlazeArts3": "AB_019FA_W0_BlazeArts2",
                                              "OverBlaze1": "AB_019FA_W0&"})
        self.assertEqual(new["AB_019kFA_W0"], {"BlazeArts1": "AB_019FA_W0&", "BlazeArts2": "AB_019FA_W0&", "BlazeArts3": "AB_019FA_W0_BlazeArts2"})

        b = gb.GameDataBin(out)
        recs = list(b.table(rb.T_ANIMSET).records())
        self.assertEqual([b.u32(r + 0x10) for r in recs], [0x10000 | i for i in range(len(recs))])
        self.assertLessEqual({(r, b.key(r)) for r in recs}, set(b.labels))
        self.assertEqual(rb.applySets(out), (out, 0))
        self.assertEqual(rb.applySets(animSets(["AB_999MA_W0"]))[1], 0)

    def test_looks(self):
        entries = [([[DIT]], ["AB_019MA_W0"], "CD_019"), ([["SID_歩兵"]], ["AB_999MA_W0"], None), ([[NAZ]], [], "CD_051")]   # 歩兵 [Infantry]
        data = anim_asset_table(entries)
        swaps = [(DIT, NAZ, "Dit -> Naz", False), (CAI, SOT, "Kai -> Sot", True)]
        out, n = rb.applyLooks(data, swaps)
        self.assertEqual(look_entries(out), look_entries(data) + [([terms], [name], None) for terms, name in rb.lookEntries(swaps)])
        self.assertEqual(rb.looksLine(swaps, n, out).split(" (fnv1a64")[0],
                         "randomizer: AssetTable.bin: Blaze Arts: Dit -> Naz, Kai -> Sot (fitted); 3 look entries")

        self.assertEqual(rb.applyLooks(data, []), (data, 0))
        noTemplate = anim_asset_table(entries[:1])
        self.assertEqual(rb.applyLooks(noTemplate, swaps), (noTemplate, 0))


def motionFile(name, bones):
    out = bytearray(b"FRES" + bytes(12) + b"FSKA" + bytes(0x5C))
    struct.pack_into("<Q", out, 0x10 + 0x28, len(out))
    struct.pack_into("<H", out, 0x10 + 0x4C, len(bones))
    at = len(out)
    out += bytes(rb.BONE_SIZE * len(bones))

    for i, (bone, (position, curves)) in enumerate(bones.items()):
        base = len(out)
        out += struct.pack("<10f", 1, 1, 1, 0, 0, 0, 1, *position)
        first = len(out)
        for axis, offset in curves.items():
            out += struct.pack("<2Q2HI5fI", 0, 0, 6, 2, rb.POSITION + 4 * axis, 0, 100, 0.5, offset, 2, 0)
        struct.pack_into("<3Q", out, at + rb.BONE_SIZE * i, len(out), first, base)
        out[at + rb.BONE_SIZE * i + 46] = len(curves)
        out += struct.pack("<H", len(bone)) + bone.encode() + b"\0"
    return bytes(out) + name.encode() + b"\0" + name.encode() + b".json\0"


class TestBlazeMotions(unittest.TestCase):
    OWN = {"Jnt_C_Hip": (0, 1, 0), "Jnt_C_Neck": (0.25, 0, 0), "Jnt_L_Leg2": (0.5, 0, 0), "Jnt_L_Foot": (0.5, 0, 0)}
    OTHER = {"Jnt_C_Hip": (0, 1, 0), "Jnt_C_Neck": (0.125, 0, 0), "Jnt_L_Leg2": (0.25, 0, 0), "Jnt_L_Foot": (0.25, 0, 0)}   # legs half as long

    def test_fit(self):
        name = "AB_019MA_W0_BlazeArts1"
        data = motionFile(name, {"Loc_C_Trans": ((0, 0, 1), {2: 1.5}), "Jnt_C_Hip": ((0, 1, 0.5), {1: 1.0}), "Jnt_C_Neck": ((0.25, 0, 0), {0: 0.25}),
                                 "Loc_L_CameraEye": ((3, 2, 4), {1: 2.0}), "Jnt_L_Bust": ((1, 1, 1), {})})
        out = rb.fitMotion(data, name, self.OWN, self.OTHER)
        self.assertEqual(len(out), len(data))
        self.assertTrue(out.endswith(b"AB_019FA_W0_BlazeArts1\0AB_019FA_W0_BlazeArts1.json\0"))

        got = {bone: (struct.unpack_from("<3f", out, base + 28), [struct.unpack_from("<3f", out, c + 32) for c in curves])
               for bone, (base, curves) in rb.motionBones(out).items()}
        self.assertEqual(got, {
            "Loc_C_Trans": ((0, 0, 1), [(0.5, 1.5, 2)]),
            "Jnt_C_Hip": ((0, 0.5, 0.25), [(0.25, 0.5, 1)]),
            "Jnt_C_Neck": ((0.125, 0, 0), [(0.5, 0.125, 2)]),   # moved, not scaled
            "Loc_L_CameraEye": ((3, 1, 4), [(0.25, 1.0, 1)]),
            "Jnt_L_Bust": ((1, 1, 1), []),
        })

    def test_missing(self):
        def load(path):
            raise FileNotFoundError(path)
        self.assertEqual(rb.fitMotions(load), {})


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestBlazeInGame(unittest.TestCase):
    """The game's files: the motion each unit ends up with, and whether its file exists."""

    def test_motions(self):
        def vanilla(name):
            with open(os.path.join(ROMFS, "GameData", name), "rb") as fh:
                return fh.read()

        def load(path):
            with open(os.path.join(ROMFS, path), "rb") as fh:
                return inspect_romfs.unzstd(fh.read())

        fitted = rb.fitMotions(load)
        self.assertEqual(len(fitted), 30)
        bodies = {sex: rb.bonePositions(load(rb.motionPath(name))) for sex, name in rb.BODIES.items()}
        for name, data in fitted.items():
            bones, sex = rb.bonePositions(data), name[name.index("A_W") - 1]
            for bone in ("Jnt_C_Neck", "Jnt_L_Clavicle", "Jnt_L_Arm1", "Jnt_L_Leg1", "Jnt_L_Leg2", "Jnt_L_Foot"):
                for got, want in zip(bones[bone], bodies[sex][bone]):
                    self.assertAlmostEqual(got, want, 5)

        swaps = [(DIT, NAZ, "", False), (CAI, DIT, "", False), (SEO, SOT, "", False), (LED, SEO, "", False), (MNA, LED, "", False),
                 (ORH, TAL, "", True), (TAL, FOT, "", True)]
        sets, n = rb.applySets(vanilla("AnimSet.bin"))
        self.assertEqual(n, 34)
        assets, _ = ra.apply_outfits(ra.apply_assets(vanilla("AssetTable.bin"), swaps={s[0]: s[1] for s in swaps})[0])
        sets, looks = readSets(sets), look_entries(rb.applyLooks(assets, swaps)[0])

        def motions(*terms):
            """The files it plays; a later entry wins."""
            found = {}
            for alts, names, _ in looks:
                if any(set(alt) <= set(terms) for alt in alts):
                    for name in names:
                        for m in MOTIONS:
                            value = sets.get(name, {}).get(m)
                            if value:
                                own = name + "_" + m if value == "&" else name + "_" + value[1:] if value[0] == "&" else value
                                found[m] = own[:-1] + "_" + m if own.endswith("&") else own

            for path in found.values():
                _, body, weapon, _ = path.split("_")
                self.assertTrue(path in fitted or os.path.exists(os.path.join(ROMFS, "Animation", "AB", body, weapon, path + ".bfres.zst")), path)
            return [found.get(m, "")[3:] for m in MOTIONS]

        self.assertEqual(motions("AID_ゴライアス"), [""] * 4)   # ゴライアス [Goliath]
        self.assertEqual(motions(NAZ), ["019MA_W0_OverBlaze1", "019MA_W0_BlazeArts1", "019MA_W0_BlazeArts2", "019MA_W0_BlazeArts2"])
        self.assertEqual(motions(DIT), ["019MA_W0_OverBlaze1", "017MA_W0_BlazeArts1", "017MA_W0_BlazeArts2", "017MA_W0_BlazeArts2"])
        self.assertEqual(motions(DIT, "AID_カイ1章")[:2], ["019MA_W0_OverBlaze1", "717MA_W0_BlazeArts1"])   # 1章 [chapter 1]
        self.assertEqual(motions(SEO)[:2], ["022FA_W0_OverBlaze1", "023FA_W0_BlazeArts1"])
        self.assertEqual(motions(SEO, UW)[:2], ["022FA_W0_OverBlaze1", "023bFA_W0_BlazeArts1"])
        self.assertEqual(motions(SEO, UW, "3部")[:2], ["022FA_W0_OverBlaze1", "023bFA_W0_BlazeArts1"])   # 3部 [Part 3]
        self.assertEqual(motions(LED, UW)[:2], ["023FA_W0_OverBlaze1", "104bFA_W0_BlazeArts1"])
        self.assertEqual(motions(FOT), ["020FA_W0_OverBlaze1"] + ["020FA_W0_BlazeArts1"] * 3)
        self.assertEqual(motions(FOT, UW)[:2], ["020FA_W0_OverBlaze1", "020bFA_W0_BlazeArts1"])
        self.assertEqual(motions(TAL)[:2], ["020MA_W0_OverBlaze1", "021MA_W0_BlazeArts1"])


if __name__ == "__main__":
    unittest.main()
