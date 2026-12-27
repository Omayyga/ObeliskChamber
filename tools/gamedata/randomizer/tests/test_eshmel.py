"""Tests of the second Eshmel: its draw, look entries, name and portrait rigs."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_edit as ge  # noqa: E402
from randomizer import units as ru, assets as ra, rigs as rr  # noqa: E402
from randomizer.tests import test_assets, test_units  # noqa: E402  (helpers of their test classes)
from randomizer.tests.builders import Builder, KON, KSM, ROWS, asset_table, person, skeleton, string_list, table  # noqa: E402


class TestKasumi(unittest.TestCase):
    EGG = ru.KasumiLook(*ru.KASUMI_EGG, hood=True)
    LOOK = ru.KasumiLook("男", "C", "E", 7, 12)   # [male]
    MAN = ru.KasumiLook("男", "C", "A", 1, 1)

    def test_draw(self):
        looks = [ru.draw_kasumi(seed) for seed in range(5000)]
        self.assertEqual([x.describe() for x in looks[:50]], [ru.draw_kasumi(s).describe() for s in range(50)])   # seeded
        eggs = [x for x in looks if x.hood]
        self.assertTrue(60 <= len(eggs) <= 140, len(eggs))   # about 1 in 50
        self.assertTrue(all(x.describe() == "女 頭部B 身体B 肌色2 髪色3 フード" for x in eggs))   # [female], [head], [body], [skin colour], [hair colour], [hood]

        rest = [x for x in looks if not x.hood]
        self.assertEqual({x.sex for x in rest}, {"男", "女"})
        self.assertEqual({x.head for x in rest}, set("ABCD"))
        self.assertEqual({x.body for x in rest}, set("ABCDE"))
        self.assertEqual({x.skin for x in rest}, set(range(1, 13)))
        self.assertEqual({x.hair for x in rest}, set(range(1, 17)))
        self.assertTrue(all(ru.draw_kasumi(s, hood=True).describe() == self.EGG.describe() for s in range(20)))
        self.assertEqual((self.LOOK.gender(), self.EGG.gender()), (1, 2))

    def test_name(self):
        # >> only my eshmel is Kasumi <<
        self.assertEqual((self.LOOK.mpid(), self.EGG.mpid()), ("MPID_Eshmel", "MPID_Kasumi"))
        self.assertEqual(ru.kasumi_character(self.LOOK).label(), "Ksm(Eshmel)")
        self.assertEqual(ru.kasumi_character(self.EGG).label(), "Ksm(Kasumi)")
        self.assertEqual(ru.kasumi_line(self.LOOK), "randomizer: second Eshmel Ksm(Eshmel): 男 頭部C 身体E 肌色7 髪色12")
        self.assertEqual(ru.kasumi_line(self.EGG), "randomizer: second Eshmel Ksm(Kasumi): 女 頭部B 身体B 肌色2 髪色3 フード")

        for name in ("Ksm", "kasumi", "MPID_Kasumi"):   # whatever the draw is named
            self.assertTrue(ru.is_kasumi_name(name))
        for name in ("Eshmel", "MPID_Eshmel", "Ism"):   # the player's own Eshmel
            self.assertFalse(ru.is_kasumi_name(name))

    def test_alternatives(self):
        alts = [["AID_イシュマール", "男"], ["AID_イシュマール", "女"], ["AID_イシュマール", "男", "頭部C"], ["AID_イシュマール", "男", "頭部A"],
                ["JID_闘士", "男", "AID_イシュマール", "頭部C", "3部"], ["AID_イシュマール", "髪色12", "Spine"], ["AID_イシュマール", "髪色1"],
                ["AID_イシュマール", "AID_イシュマールフード", "男", "頭部C", "!Spine", "!AID_フード無し"], ["AID_イシュマール", "男", "AID_イシュマール浮遊"],
                ["AID_イシュマール", "1部", "!イシュマール支援"], ["AID_イシュマール", "男", "身体E", "デモ"], ["AID_イシュマール", "男", "身体E", "拠点"],
                ["AID_オルヘル", "3部"], ["AID_イシュマール", "肌色7", "肌色7"]]

        self.assertEqual(ru.kasumi_alternatives(alts, self.LOOK),
                         [[ru.SECOND_AID], ["JID_闘士", ru.SECOND_AID, "3部"], [ru.SECOND_AID, "Spine"], [ru.SECOND_AID, "デモ"],
                          [ru.SECOND_AID, "拠点"]])

        hood = ru.kasumi_alternatives([["AID_イシュマール", "AID_イシュマールフード", "女", "頭部B", "!Spine", "!AID_フード無し"]], self.EGG)
        self.assertEqual(hood, [["AID_カスミ", "!Spine", "!AID_フード無し"]])
        self.assertEqual(ru.kasumi_alternatives([["AID_カイ"], ["AID_イシュマール", "頭部E"]], self.LOOK),
                         [[ru.SECOND_AID, "頭部E"]])   # no hairstyle E -> an ordinary condition
        self.assertTrue(ru.is_avatar_term("髪色16") and ru.is_avatar_term("身体E") and not ru.is_avatar_term("頭部E"))

    def test_mapping(self):
        p = ru.Person(person(ROWS + [KON, KSM]))
        pool = ["Kai", "Tro", "Lin", "Dag", "Kon"]
        k = ru.kasumi_character(self.LOOK)
        seen = set()

        for seed in range(100):
            m, warn = ru.make_mapping(p, seed, pool, kasumi=k)
            self.assertEqual(warn, [])
            self.assertEqual([o.ident for o, _ in m], pool + ["Ksm"])   # hers is a slot too
            self.assertEqual(sorted(r.ident for _, r in m), sorted(pool + ["Ksm"]))
            self.assertTrue(all(o.ident != r.ident for o, r in m))
            seen.add(next(o.ident for o, r in m if r is k))

        self.assertEqual(seen, {"Kai", "Tro", "Lin", "Dag", "Kon"})
        self.assertEqual(sorted(r.ident for _, r in ru.make_mapping(p, 1, pool)[0]), sorted(pool))   # off -> Kumos is a look too
        m, warn = ru.make_mapping(p, 1, pool, ru.parse_force("Lin=Kasumi, Ksm=Kai")[0], k)
        self.assertEqual((m[0][0].ident, m[0][1]), ("Lin", k))
        self.assertEqual((m[1][0].ident, m[1][1].ident, warn), ("Ksm", "Kai", []))
        self.assertEqual(ru.make_mapping(ru.Person(person(ROWS + [KON])), 1, pool, ru.parse_force("Lin=Ksm")[0])[1],
                         ["randomize_force: Lin=Ksm: no character named Ksm"])   # off -> no such character
        self.assertEqual(ru.mapping_lines(1, [(m[0][0], k)])[1], "randomizer:   Lin(Lindo) -> Ksm(Eshmel)")

        egg = ru.kasumi_character(self.EGG)
        self.assertEqual(ru.mapping_lines(1, [(m[0][0], egg)])[1], "randomizer:   Lin(Lindo) -> Ksm(Kasumi)")

        # >> her lines name the slot that wears her <<
        self.assertEqual(ru.kasumi_speaker(m), "リンド")
        self.assertIsNone(ru.kasumi_speaker(ru.make_mapping(p, 1, pool)[0]))

    def test_person(self):
        data = person(ROWS)
        for look, mpid, gender in ((self.EGG, "MPID_Kasumi", 2), (self.LOOK, "MPID_Eshmel", 1)):
            p = ru.Person(data)
            k = ru.kasumi_character(look)
            out, changed, _ = ru.apply(data, [(p.find("Lin"), k), (p.find("Kai"), p.find("Tro"))])
            t = test_units.TestApply()
            rows = lambda _, d, key: test_units.TestApply.rec(t, d, key)  # noqa: E731
            self.assertEqual({x: rows(t, out, "PID_リンド").get(x) for x in ("名前", "アセットフラグ", "性別")},
                             {"名前": mpid, "アセットフラグ": look.aid(), "性別": gender})

            story = rows(t, out, "PID_SC00_05_リンド")
            self.assertEqual((story["名前"], story["アセット流用"], story["性別"]), (mpid, "PID_リンド", gender))
            self.assertEqual(rows(t, out, "PID_カイ")["アセットフラグ"], "AID_トロイア")
            self.assertEqual(rows(t, out, "PID_トロイア")["アセットフラグ"], "AID_トロイア")   # untouched
            self.assertEqual(len(out), len(data) + len((mpid + "\0" + look.aid() + "\0").encode("utf-8")))   # only the two strings
            self.assertEqual(ru.Person(out).find("Lin").aid, look.aid())

    ENTRIES = [
        ("e0", [["AID_ブレザ", "SID_冥界兵"]], "ブレザ冥闘士", ["SID_冥界兵"]),   # [Breza], [Underworld Soldier]; the template
        ("e1", [["JID_闘士", "女", "AID_イシュマール", "頭部B"], ["JID_闘士", "女", "AID_オルヘル"]], None, []),   # [Gladiator], [Eshmel], [Orchel]
        ("e2", [["AID_イシュマール", "女"]], None, []),
        ("e3", [["AID_イシュマール", "女", "頭部B"]], "イシュマール女B", []),
        ("e4", [["AID_イシュマール", "AID_イシュマールフード", "女", "頭部B", "!Spine", "!AID_フード無し"]], "イシュマール女Bフード", []),
        ("e5", [["AID_イシュマール", "男", "頭部C"]], "イシュマール男C", []),
        ("e6", [["AID_リンド"]], "リンド", []),
        ("e7", [["AID_リンド", "SID_冥界兵"], ["AID_リンド", "AID_リンド冥将"]], "リンド冥闘士", ["SID_冥界兵"]),
        ("e8", [["AID_コン・ムー"]], "コン・ムー", []),   # [Kumos]; living only
    ]

    FACES = [("FID_ブレザ冥闘士", "Bre0", "168", 1), ("FID_リンド", "Lin0", "030", 0), ("FID_リンド冥闘士", "Lin9", "030", 1),
             ("FID_コン・ムー", "Kon0", "155", 0)] + [
        ("FID_イシュマール%s%s" % (s, h), "Ism0" + ("M" if s == "男" else "F"), "%s_%sHoodOff" % ("015" if s == "男" else "016", h), 0)
        for s in "男女" for h in "ABCD"] + [("FID_イシュマール女Bフード", "Ism4F", "016_BHoodOn", 0)]

    read = test_assets.TestUnderworldForms.read

    def test_assets(self):
        data = asset_table(self.ENTRIES, self.FACES)
        for look, aid, name, face in ((self.EGG, "AID_カスミ", "カスミ", ("Ksm0F", "900_BHoodOn", "901_BHoodOn")),
                                      (self.MAN, "AID_イシュマール2", "イシュマール2", ("Ksm0M", "902_CHoodOff", "903_CHoodOff"))):
            out, changes = ra.apply_assets(data, [], ["コン・ムー"], {"AID_リンド": aid}, [], kasumi=[look])
            b, entries, faces = self.read(out)

            # >> her portraits: copies of Eshmel's, in her own rig <<
            self.assertEqual(faces["FID_" + name], (face[0], face[1], 0))
            self.assertEqual(faces["FID_%s冥闘士" % name], (face[0], face[2], 1))   # its own rig; no clipping
            self.assertEqual(faces["FID_イシュマール女Bフード"], ("Ism4F", "016_BHoodOn", 0))   # Eshmel's stay
            self.assertFalse([k for k in faces if k.startswith(("FID_イシュマール男", "FID_イシュマール女")) and k.endswith("冥闘士")])
            self.assertEqual({n for _, n in b.labels if n.startswith("FID_")}, set(faces))

            # >> hers follow Eshmel's <<
            self.assertEqual(entries[1][0], self.ENTRIES[1][1] + ([["JID_闘士", aid]] if look.hood else []))
            self.assertEqual(entries[2][0], self.ENTRIES[2][1] + ([[aid]] if look.hood else []))
            self.assertEqual(entries[4][0], self.ENTRIES[4][1] + ([[aid, "!Spine", "!AID_フード無し"]] if look.hood else []))
            self.assertEqual(entries[5][0], self.ENTRIES[5][1] + ([] if look.hood else [[aid]]))
            self.assertEqual([x[1:] for x in entries[:len(self.ENTRIES)]], [x[2:] for x in self.ENTRIES])   # looks and keywords stay

            self.assertEqual(faces["FID_コン・ムー冥闘士"], ("Kon0", "155", 1))   # Kumos gets an Underworld form
            self.assertEqual(entries[len(self.ENTRIES):], [
                ([["AID_コン・ムー", "SID_冥界兵"]], "コン・ムー冥闘士", ["SID_冥界兵"]),
                ([[aid]], name, []),   # after Eshmel's
                ([[aid, "SID_冥界兵"]], name + "冥闘士", ["SID_冥界兵"]),
                ([[aid, "AID_リンド冥将"]], name + "冥闘士", ["SID_冥界兵"])])   # step 4, as for anyone
            self.assertEqual(entries[7][0], [["AID_リンド", "SID_冥界兵"], ["AID_リンド", "SID_冥界兵"]])
            self.assertEqual(ge.Editor(out).build(), out)   # a well-formed file

        # >> both in one game: each has a look and portraits of its own <<
        b, entries, faces = self.read(ra.apply_assets(data, [], [], {}, [], kasumi=[self.MAN, self.EGG])[0])
        self.assertEqual((faces["FID_イシュマール2"], faces["FID_カスミ"]), (("Ksm0M", "902_CHoodOff", 0), ("Ksm0F", "900_BHoodOn", 0)))
        self.assertEqual(entries[2][0], self.ENTRIES[2][1] + [["AID_カスミ"]])
        self.assertEqual(entries[5][0], self.ENTRIES[5][1] + [["AID_イシュマール2"]])
        self.assertEqual([x[0][0][0] for x in entries[len(self.ENTRIES):]], ["AID_イシュマール2"] * 2 + ["AID_カスミ"] * 2)

        # >> as a lord: the cutscene's portrait shows hers <<
        lord = asset_table(self.ENTRIES + [("e9", [["AID_カイ"]], "カイ", []), ("e10", [["AID_カイ", "SID_冥界兵"]], "カイ冥闘士", ["SID_冥界兵"])],
                           self.FACES + [("FID_カイ", "Kai0", "017", 0), ("FID_カイ冥闘士", "Kai9", "017", 1)])
        _, _, faces = self.read(ra.apply_assets(lord, [], [], {"AID_カイ": "AID_カスミ"}, ["カイ冥闘士"], kasumi=[self.EGG])[0])
        self.assertEqual(faces["FID_カイ冥闘士"], ("Ksm0F", "901_BHoodOn", 1))
        self.assertEqual(faces["FID_カイ冥闘士本人"], ("Kai9", "017", 1))
        self.assertEqual(ra.apply_assets(data, [], [], None, []), (data, []))   # off -> nothing

    def test_colours(self):
        """From the look's "& Spine" entries; later ones win."""
        b = Builder()
        conds = []
        rows = [("c0", [["AID_イシュマール", "女", "肌色2", "Spine"]], "11223344", "55667788", "00000000"),
                ("c1", [["AID_イシュマール", "女", "肌色2"]], "aaaaaaaa", "aaaaaaaa", "00000000"),   # not the portrait's
                ("c2", [["AID_イシュマール", "男", "肌色2", "Spine"]], "bbbbbbbb", "bbbbbbbb", "00000000"),   # the other sex
                ("c3", [["AID_イシュマール", "髪色3", "Spine"]], "00000000", "00000000", "9bc0d1ff"),
                ("c4", [["AID_イシュマール", "髪色3", "Spine"]], "00000000", "00000000", "4a505cff")]   # later wins

        def write(at, row):
            conds.append((at + 0x20, row[1]))
            for k, off in enumerate((0x30, 0x34, 0x38)):
                b.data[at + off:at + off + 4] = bytes.fromhex(row[2 + k])
        table(b, "アセットテーブル", [("条件", "string[,]", 16, 0x20), ("肌カラー", "color", 4, 0x30), ("口紅色", "color", 4, 0x34),
                                     ("髪カラー", "color", 4, 0x38)], 0x40, rows, write)   # [skin colour], [lipstick colour], [hair colour]

        for at, alts in conds:
            struct.pack_into("<I", b.data, at, len(alts) | 16 << 16)
            arr = len(b.data)
            b.data += bytes(16 * len(alts))
            struct.pack_into("<Q", b.data, at + 8, arr)
            b.rel.append(at + 8)
            for i, alt in enumerate(alts):
                string_list(b, arr + 16 * i, alt)
        b.labels.sort()

        got = rr.kasumi_colours(b.build(), ru.KasumiLook("女", "B", "B", 2, 3))
        self.assertEqual(got, [bytes.fromhex("11223344"), bytes.fromhex("55667788"), bytes.fromhex("4a505cff")])
        self.assertEqual(rr.kasumi_colours(b.build(), ru.KasumiLook("女", "B", "B", 5, 9)), [None, None, None])

    def test_rig_files(self):
        key = rr.ATLAS_KEY
        atlas = bytes(x ^ y for x, y in zip(b"016.png\nsize: 4096", key * 3))
        out, _ = rr.kasumi_rig_file("atlas.zst", atlas, "016")
        self.assertEqual(bytes(x ^ y for x, y in zip(out, key * 3)), b"900.png\nsize: 4096")
        self.assertEqual(rr.kasumi_rig_file("atlas.zst", atlas, "015")[0], None)   # another rig's

        bntx = b"BNTX....\x03\x00016\x00\x00_DIC"
        self.assertEqual(rr.kasumi_rig_file("bntx.zst", bntx, "016")[0], b"BNTX....\x03\x00900\x00\x00_DIC")
        self.assertEqual(rr.kasumi_rig_file("bntx.zst", bntx * 2, "016")[0], None)   # not there once

        spdb = b"\x0d\x00\x00\x00016/016.atlas\x0c\x00\x00\x00016/016.skel"
        self.assertEqual(rr.kasumi_rig_file("spdb", spdb, "016")[0], b"\x0d\x00\x00\x00900/900.atlas\x0c\x00\x00\x00900/900.skel")

        skel = skeleton(["Body02_Skin", "A_TopHair_Hair", "A_TopHair_Highlight", "Mouth_n00_Lip", "00_Eye"])
        colours = [bytes.fromhex("dcba9eff"), bytes.fromhex("da9681ff"), bytes.fromhex("9bc0d1ff")]
        out, note = rr.kasumi_rig_file("skel.zst", skel, "016", colours)
        slots = dict(rr._skel_slot_colours(out))

        self.assertEqual({n: out[at:at + 8].hex() for n, at in slots.items()},
                         {"Body02_Skin": "dcba9effffffffff", "A_TopHair_Hair": "9bc0d1ffffffffff", "A_TopHair_Highlight": "ffffffffffffffff",
                          "Mouth_n00_Lip": "da9681ffffffffff", "00_Eye": "ffffffffffffffff"})
        self.assertEqual(len(out), len(skel))
        self.assertEqual(note, "slots coloured: skin 1 (dcba9eff), lip 1 (da9681ff), hair 1 (9bc0d1ff)")
        self.assertEqual(rr.kasumi_rig_file("skel.zst", skeleton(["x_Hair"], version="4.2.01"), "016", colours)[0], None)

        # >> no skins -> nothing to collapse, only colours <<
        clipped = skeleton(["Hood_Clipping", "A_TopHair_Hair", "Hood_Clipping_End"])
        out, note = rr.kasumi_rig_file("skel.zst", clipped, "016", colours, "901", collapse_ends=True)
        self.assertEqual(note, "slots coloured: skin 0 (dcba9eff), lip 0 (da9681ff), hair 1 (9bc0d1ff); clip end markers collapsed: 0 "
                               "(0 clipping attachments kept)")
        self.assertEqual(out, rr.kasumi_rig_file("skel.zst", clipped, "016", colours)[0])

        # >> in a skin: the end marker collapses, the clipping attachment stays <<
        head = skeleton(["Hood_Clipping", "A_TopHair_Hair", "Hood_Clipping_End"],
                        strings=("00_Eye", "x", "Hood_Clipping", "Clipping_End"))[:-1]
        # >> slot 0 the clipping attachment, slot 1 a region, slot 2 the end marker (a 4-vertex mesh), then what follows the skins <<
        clip = bytes([3, 0, 6, 2, 3, 0]) + struct.pack(">6f", 0, 0, 1, 0, 0, 1) + b"\xff" * 4
        other = bytes([1, 1, 2, 0, 0])
        end = (bytes([4, 0, 2, 0]) + b"\xff" * 4 + bytes([4]) + struct.pack(">8f", 1, 1, 0, 1, 0, 0, 1, 0) + bytes([6])
               + struct.pack(">6H", 0, 1, 2, 2, 3, 0) + bytes([0]) + struct.pack(">8f", 8, -8, -8, -8, -8, 8, 8, 8) + bytes([4, 0])
               + bytes([8]) + struct.pack(">8H", 0, 1, 1, 2, 2, 3, 3, 0) + struct.pack(">2f", 16, 16))

        skel = head + bytes([3]) + bytes([0, 1]) + clip + other + bytes([2, 1]) + end + b"TAIL"
        start = len(head) + 3
        end_at = start + len(clip) + len(other) + 2
        self.assertEqual(rr._clipping_entries(skel, rr._skel_slot_colours(skel)),
                         [(start - 1, start, start + len(clip)), (end_at - 1, end_at, end_at + len(end))])

        out, note = rr.kasumi_rig_file("skel.zst", skel, "016", colours, "901", collapse_ends=True)
        self.assertTrue(note.endswith("clip end markers collapsed: 1 (1 clipping attachments kept)"), note)
        collapsed = end.replace(struct.pack(">8f", 8, -8, -8, -8, -8, 8, 8, 8), bytes(32))
        self.assertTrue(out.endswith(bytes([3]) + bytes([0, 1]) + clip + other + bytes([2, 1]) + collapsed + b"TAIL"))
        self.assertEqual(len(out), len(skel))

        weighted = bytearray(skel)   # weighted -> left as it is
        weighted[end_at + 54] = 1   # past the key, type, path, colour, uvs and triangles
        self.assertIn("collapsed: 0 (1", rr.kasumi_rig_file("skel.zst", bytes(weighted), "016", colours, "901", collapse_ends=True)[1])
        self.assertEqual(rr._clipping_entries(skel[:start + 10], rr._skel_slot_colours(skel)), [])   # cut short -> not taken

        bad = bytearray(skel)
        bad[start + 3] = 1   # the end slot is not Hood_Clipping_End
        self.assertEqual(rr._clipping_entries(bytes(bad), rr._skel_slot_colours(skel)), [(end_at - 1, end_at, end_at + len(end))])
        bad[end_at + 2] = 6   # not a mesh
        self.assertEqual(rr._clipping_entries(bytes(bad), rr._skel_slot_colours(skel)), [])

        self.assertEqual(rr.kasumi_rig_file("spdb", spdb, "016", dst="901")[0], b"\x0d\x00\x00\x00901/901.atlas\x0c\x00\x00\x00901/901.skel")

    def test_look_helpers(self):
        self.assertEqual((self.EGG.portrait(), self.EGG.voice(), self.EGG.rig()), ("イシュマール女Bフード", "Ksm0F", "016"))
        self.assertEqual((self.LOOK.portrait(), self.LOOK.voice(), self.LOOK.rig()), ("イシュマール男C", "Ksm0M", "015"))
        self.assertEqual((self.EGG.eshmel_voice(), self.LOOK.eshmel_voice()), ("Ism0F", "Ism0M"))
        self.assertEqual((self.EGG.face_skin(), self.LOOK.face_skin()), ("BHoodOn", "CHoodOff"))


if __name__ == "__main__":
    unittest.main()
