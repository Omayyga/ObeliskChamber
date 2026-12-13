# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the second Eshmel's voice clips and voice events (randomizer/voices.py)."""
import os
import struct
import sys
import unittest
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
from randomizer import voices as rv  # noqa: E402
import inspect_romfs  # noqa: E402
from randomizer.tests.builders import ROMFS, voice_elf, voice_list  # noqa: E402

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


def resolve(data):
    """The voice-event file as the game sees it, read here on its own (not with voices.py): the relocations applied, then
    ({event key: (name, keys at +0x10 and +0x30, [(clip name, key at +0x00, key at +0x20)])}, {event key: [(clip name, clip key)]})."""
    shoff, (ent, num, strndx) = struct.unpack_from("<Q", data, 0x28)[0], struct.unpack_from("<HHH", data, 0x3A)
    hdrs = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * ent) for i in range(num)]
    nm = {data[hdrs[strndx][4] + h[0]:data.index(b"\0", hdrs[strndx][4] + h[0])]: i for i, h in enumerate(hdrs)}
    dh, rh, oh, yh = (hdrs[nm[n]] for n in (b".data", b".rela.data", b".rodata.str1.1", b".symtab"))
    th = hdrs[yh[6]]
    D = bytearray(data[dh[4]:dh[4] + dh[5]])
    RO = data[oh[4]:oh[4] + oh[5]]
    syms = [struct.unpack_from("<IBBHQQ", data, yh[4] + i * 24) for i in range(yh[5] // 24)]
    DB, ROB = 1 << 40, 2 << 40
    for i in range(rh[5] // 24):
        off, info, add = struct.unpack_from("<QQq", data, rh[4] + i * 24)
        assert info & 0xFFFFFFFF == 257
        sym = syms[info >> 32]
        struct.pack_into("<Q", D, off, (DB if sym[3] == nm[b".data"] else ROB) + sym[4] + add)

    def q(p):
        return struct.unpack_from("<Q", D, p - DB)[0]

    def s(p):
        return RO[p - ROB:RO.index(b"\0", p - ROB)]
    by = {data[th[4] + y[0]:data.index(b"\0", th[4] + y[0])]: y[4] for y in syms}
    seq, voices = {}, {}
    p = DB + by[rv.SEQ_LIST.encode()]
    for i in range(q(p + 8)):
        x = q(p) + i * rv.SEQ_SIZE
        clips = [(s(q(c + 0x18)), q(c), q(c + 0x20)) for c in (q(x + 0x220) + j * rv.VOICE_SIZE for j in range(q(x + 0x228)))]
        assert q(x) not in seq
        seq[q(x)] = (s(q(x + 0x28)), q(x + 0x10), q(x + 0x30), clips)
    p = DB + by[rv.VOICE_LIST.encode()]
    for i in range(q(p + 8)):
        x = q(p) + i * rv.VOICE_SIZE
        voices.setdefault(q(x), []).append((s(q(x + 0x18)), q(x + 0x20)))
    return seq, voices


def key(name):
    return zlib.crc32(name) | zlib.crc32(name[::-1]) << 32


EVENTS = [(b"V_AV_Ism0F_Attack_L", [b"V_AV_Ism0F_Attack_L_00", b"V_AV_Ism0F_Attack_L_01"]), (b"V_AV_Kra0_Call", [b"V_AV_Kra0_Call_00"]),
          (b"V_AV_Ism0M_Attack_L", [b"V_AV_Ism0M_Attack_L_00"])]
VOICES = [(b"V_AV_Ism0F_Select_A", b"V_AV_Ism0F_Select_A_00"), (b"V_PTV_Ism0F_01", b"V_PTV_Ism0F_01"),
          (b"V_AV_Ism4F_Response", b"V_AV_Ism0F_Response_02"), (b"V_AV_Kra0_Name_00", b"V_AV_Kra0_Name_00")]


class TestEvents(unittest.TestCase):
    def test_key(self):
        # as the game's own file has it: V_AV_Dag0_Attack_L -> 3f fb ab b8 65 65 68 b9
        self.assertEqual(struct.pack("<Q", rv.sound_key(b"V_AV_Dag0_Attack_L")).hex(), "3ffbabb8656568b9")

    def test_add(self):
        data = voice_elf(EVENTS, VOICES)
        out, n = rv.add_events(data, "Ism0F", "Ksm0F")
        self.assertEqual(n, (1, 2))
        seq0, voices0 = resolve(data)
        seq, voices = resolve(out)
        for k, v in seq0.items():                                  # every event and voice as it was
            self.assertEqual(seq[k], v)
        for k, v in voices0.items():
            self.assertEqual(voices[k], v)
        k = key(b"V_AV_Ksm0F_Attack_L")
        self.assertEqual(seq[k], (b"V_AV_Ksm0F_Attack_L", k, k, [(b"V_AV_Ksm0F_Attack_L_%02d" % i, key(b"V_AV_Ksm0F_Attack_L_%02d" % i),
                                                                key(b"V_AV_Ksm0F_Attack_L_%02d" % i)) for i in range(2)]))
        self.assertEqual(voices[key(b"V_AV_Ksm0F_Select_A")], [(b"V_AV_Ksm0F_Select_A_00", key(b"V_AV_Ksm0F_Select_A_00"))])
        self.assertEqual(voices[key(b"V_PTV_Ksm0F_01")], [(b"V_PTV_Ksm0F_01", key(b"V_PTV_Ksm0F_01"))])
        self.assertEqual(len(seq), len(seq0) + 1)                   # not Ism0M's, not the Ism4F event that plays an Ism0F clip
        self.assertEqual(sum(map(len, voices.values())), sum(map(len, voices0.values())) + 2)
        self.assertEqual(rv.add_events(out, "Ism0F", "Ksm0F"), (out, (0, 0)))    # already there: left alone
        self.assertEqual(rv.add_events(data, "Ism0M", "Ksm0M")[1], (1, 0))

    def test_left_alone(self):
        data = voice_elf(EVENTS, VOICES)
        self.assertEqual(rv.add_events(data, "Bal0", "Ksm0F"), (data, (0, 0)))
        self.assertEqual(rv.add_events(data, "Ism0", "Ksm0"), (data, (0, 0)))   # a whole _-separated part only
        for bad in (data[:0x30], b"\0" + data[1:], data[:-1], data.replace(rv.SEQ_LIST.encode(), b"_ZN3snd4data18s_seqVoiceDataListX")):
            self.assertEqual(rv.add_events(bad, "Ism0F", "Ksm0F"), (bad, (0, 0)))
        wrong = bytearray(data)                                       # an event whose key is not its name's: left out
        at = wrong.index(struct.pack("<Q", key(b"V_AV_Ism0F_Attack_L")))
        wrong[at:at + 8] = struct.pack("<Q", 1)
        self.assertEqual(rv.add_events(bytes(wrong), "Ism0F", "Ksm0F")[1], (0, 2))

    def test_layout(self):
        data = voice_elf(EVENTS, VOICES, extra=b"x\0")
        self.assertEqual(rv._layout(data, rv._elf(data), {}), data)
        out, _ = rv.add_events(data, "Ism0F", "Ksm0F")
        self.assertEqual(rv._layout(out, rv._elf(out), {}), out)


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

    def test_events(self):
        # 000-025 has Eshmel's: 22 events of several clips and 65 voices a sex; every clip in both voice lists; the others have none
        vdir = os.path.join(ROMFS, "Sound", "Data", "Voice")
        lists = {}
        for name in rv.VOICE_FILES:
            with open(os.path.join(ROMFS, "Sound", name + ".bin"), "rb") as fh:
                lists[name] = fh.read()
        for name in sorted(os.listdir(vdir)):
            if not name.startswith(rv.VOICE_DATA):
                continue
            with open(os.path.join(vdir, name), "rb") as fh:
                d = inspect_romfs.unzstd(fh.read())
            for sex in "MF":
                out, n = rv.add_events(d, "Ism0" + sex, "Ksm0" + sex)
                if not name.startswith(rv.VOICE_DATA + "000-025"):
                    self.assertEqual(n, (0, 0), name)
                    continue
                self.assertEqual(n, (22, 65), sex)
                seq0, voices0 = resolve(d)
                seq, voices = resolve(out)
                self.assertTrue(all(seq[k] == v for k, v in seq0.items()) and all(voices[k] == v for k, v in voices0.items()))
                code = ("Ksm0" + sex).encode()
                clips = {c for k, v in seq.items() if k not in seq0 for c, _, _ in v[3]}
                clips |= {c for k, v in voices.items() if k not in voices0 for c, _ in v}
                self.assertEqual(len(clips), 129)
                for lname, lst in lists.items():
                    names = {r[0] for r in rv._records(rv.add_voice(lst, "Ism0" + sex, "Ksm0" + sex)[0])}
                    lang = lname.split("_")[1].encode()
                    self.assertTrue(all(code in c.split(b"_") and b"V_" + lang + b"_" + c[2:] in names for c in clips), (lname, sex))


if __name__ == "__main__":
    unittest.main()
