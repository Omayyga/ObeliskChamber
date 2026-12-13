# SPDX-License-Identifier: GPL-3.0-or-later
"""The second Eshmel's voice ([fefw] randomize_eshmel): Sound/V_EN.bin and V_JP.bin. The runtime:
runtime/games/ObeliskChamber/randomizer/randomizer_voices.cpp.

Her portrait entries have a voice code of her own (units.KasumiLook.voice(): Ksm0M, Ksm0F), so that her quotes name her slot (quotes.py
copy_lines) and not the player's Eshmel. The game finds a voice clip by name in its language's voice list: V_<language>.bin, a byte
(1), then records (each text byte inverted, ~b: the name, 0, the clip's path, 0, a kind byte, 0) in the order of their names upper-cased,
then 4 zero bytes. add_voice() adds, for each record whose name has Eshmel's code of her sex as one of its _-separated parts
(V_EN_AV_Ism0F_Attack_H_00, 148 a language and sex), one with her code in its place and the same clip and kind, at its place in that
order: she speaks with Eshmel's voice, as before. The lip sync file (Sound/lipsync/V/<language>/..., the clip's path with lipsync/ and
.lips) is left as it is: its path is the clip's, which stays Eshmel's (to confirm in game: her mouth moves).
"""
import bisect

VOICE_FILES = ["V_EN", "V_JP"]      # Sound/<name>.bin
HEAD, TAIL = 1, b"\0\0\0\0"


def _records(data):
    """[(name, path, kind)] (texts decoded) of a voice list, or None when it is not laid out as one."""
    if len(data) < 5 or data[0] != HEAD or data[-4:] != TAIL:
        return None
    body, out, i = data[1:-4], [], 0
    while i < len(body):
        a = body.find(b"\0", i)
        b = body.find(b"\0", a + 1) if a >= 0 else -1
        if a < 0 or b < 0 or b + 2 >= len(body) or body[b + 2] != 0:
            return None
        out.append((bytes(~c & 0xFF for c in body[i:a]), bytes(~c & 0xFF for c in body[a + 1:b]), body[b + 1]))
        i = b + 3
    return out


def add_voice(data, src_voice, dst_voice):
    """A voice list with a record for `dst_voice` beside each of `src_voice` (same clip and kind), and how many were added; the data as
    it is and 0 when there is none, one is already there, or the file is not laid out as a voice list."""
    recs = _records(data)
    if recs is None:
        return data, 0
    src, dst = src_voice.encode(), dst_voice.encode()
    names = set(r[0] for r in recs)
    new = [(b"_".join(dst if p == src else p for p in name.split(b"_")), path, kind)
           for name, path, kind in recs if src in name.split(b"_")]
    if not new or any(n[0] in names for n in new):
        return data, 0
    keys = [r[0].upper() for r in recs]
    for rec in new:
        at = bisect.bisect_right(keys, rec[0].upper())
        keys.insert(at, rec[0].upper())
        recs.insert(at, rec)
    out = bytearray([HEAD])
    for name, path, kind in recs:
        out += bytes(~c & 0xFF for c in name) + b"\0" + bytes(~c & 0xFF for c in path) + b"\0" + bytes([kind]) + b"\0"
    return bytes(out + TAIL), len(new)


def voices_line(name, src_voice, dst_voice, n):
    return "randomizer: Sound/%s.bin: %d clips of %s added as %s" % (name, n, src_voice, dst_voice)
