# SPDX-License-Identifier: GPL-3.0-or-later
"""Level-up, death and retreat speakers: Msg/<language>/Levelup.msbt and Die.msbt; the hub's lines picked by the look (HUB_FILES); the
second Eshmel's own lines (copy_lines). The runtime: runtime/games/ObeliskChamber/randomizer/randomizer_quotes.cpp."""
import struct

# Level-up, death and retreat quotes (Msg/<language>/Levelup.msbt MID_LevelUp_[Min_|Max_]<voice>_NN and MID_Skill_LevelUp_[Max_]<voice>_NN,
# Die.msbt MID_DIE_<voice>_NN and MID_RETREAT_<voice>_NN) are picked by the unit's voice code, which follows its look; but each line names its speaker (attribute field 3,
# e.g. クラプカ), and the game shows the speaker's slot (PID_クラプカ), which wears someone else. speaker_renames() / rewrite_speakers() name
# the slot that now wears that look instead, so the speaker is the unit on screen. Only those lines: Die.msbt also has the story's own
# deaths (MID_DIE_SCXX_00_Kai_001, MID_EV_DIE_SC00_05_Kai), whose speaker is a role, as in cutscenes.
SPEAKER_FIELD = 12          # byte offset of the speaker's string offset in an ATR1 record
QUOTE_FILES = ["Levelup", "Die"]
# The hub's lines picked by the look, with the same speaker field: Classchange by the voice code (MID_SV_ClassChange_Nuz0_00);
# GiftReaction, Gmap_Explore and LikesDislikes by the facility key (Profile.bin 施設会話用識別子) that the game reaches through the unit's
# look (one builder, 0x98b150 in the executable: MID_GiftReaction_Gratitude_NORMAL_Jas_m01_001, MID_Gmap_Explore_GOOD_Kai0_001). Every
# line of these files naming a speaker is such a line (pair lines name one of the two), so every one is rewritten, whatever its label.
# The facilities (Arena_Train, Meal, Serve, Thermae, Bird, Stage_Act, Stage_Watch) build their labels from the unit's own profile
# (0x14c5c80), which the swap leaves the slot's: their lines are the slot's own and already name it, so they stay as they are (owner's
# test, 2026-12-13: renamed, they showed the wrong portrait and crashed). Gmap_Wait (labels from GmapEvent.bin 待機会話, by facility key)
# is not traced, and stays as it is too. Left out (owner, 2026-12-13: no problem seen there): Scout, the LG_* monthly hub talk,
# Audience, SubQuest, Gmap_CaptureAnimal.
HUB_FILES = ["Classchange", "GiftReaction", "Gmap_Explore", "LikesDislikes"]
QUOTE_PREFIXES = ("MID_LevelUp_", "MID_LevelUp_Min_", "MID_LevelUp_Max_", "MID_Skill_LevelUp_", "MID_Skill_LevelUp_Max_", "MID_DIE_",
                  "MID_RETREAT_")


def _voice_and_number(rest):
    """A voice code (letters, a digit, at most one letter: Kra0, Ism0F), _, digits."""
    i = 0
    while i < len(rest) and rest[i].isascii() and rest[i].isalpha():
        i += 1
    if i == 0 or i >= len(rest) or not rest[i].isdigit():
        return False
    i += 1
    if i < len(rest) and rest[i].isascii() and rest[i].isalpha():
        i += 1
    if i >= len(rest) or rest[i] != "_" or i + 1 >= len(rest):
        return False
    return all(c.isascii() and c.isdigit() for c in rest[i + 1:])


def is_quote_label(label):
    """One of QUOTE_PREFIXES, then a voice code and a line number (MID_DIE_Tah0_01, MID_LevelUp_Max_Kai0_00)."""
    return any(label.startswith(pre) and _voice_and_number(label[len(pre):]) for pre in QUOTE_PREFIXES)


def rewrite_speakers(data, renames, every=False):
    """An MSBT file (uncompressed) whose lines naming a speaker of `renames` name the new one, and how many lines changed; the data as it
    is and 0 when nothing changes or the file is not laid out as Levelup.msbt is (UTF-8, ATR1 with a string area that every speaker
    field points into). Only lines whose label is_quote_label() (LBL1), or every line (`every`: HUB_FILES). A new speaker's string is
    one the string area already has (its first), else one appended to it; ATR1 grows, the sections after it move. The runtime does the
    same (edit_quotes)."""
    if len(data) < 0x20 or data[:8] != b"MsgStdBn" or data[8:10] != b"\xff\xfe" or data[0xC] != 0:
        return data, 0
    nsec = struct.unpack_from("<H", data, 0xE)[0]
    p, atr, lbl = 0x20, None, None
    for _ in range(nsec):
        if p + 16 > len(data):
            return data, 0
        size = struct.unpack_from("<I", data, p + 4)[0]
        if data[p:p + 4] == b"ATR1":
            atr = (p, size)
        elif data[p:p + 4] == b"LBL1":
            lbl = (p, size)
        p = (p + 16 + size + 15) & ~15
    if atr is None or lbl is None or atr[0] + 16 + atr[1] > len(data) or lbl[0] + 16 + lbl[1] > len(data):
        return data, 0
    quotes = set()                              # the indices of the lines whose label is a quote's
    lb = data[lbl[0] + 16:lbl[0] + 16 + lbl[1]]
    if len(lb) < 4:
        return data, 0
    slots = struct.unpack_from("<I", lb, 0)[0]
    if 4 + 8 * slots > len(lb):
        return data, 0
    for i in range(slots):
        n, q = struct.unpack_from("<II", lb, 4 + 8 * i)
        for _ in range(n):
            if q >= len(lb) or q + 1 + lb[q] + 4 > len(lb):
                return data, 0
            name = lb[q + 1:q + 1 + lb[q]].decode("utf-8", "surrogateescape")
            if is_quote_label(name):
                quotes.add(struct.unpack_from("<I", lb, q + 1 + lb[q])[0])
            q += 1 + lb[q] + 4
    at, size = atr
    area = bytearray(data[at + 16:at + 16 + size])
    if len(area) < 8:
        return data, 0
    count, rec = struct.unpack_from("<II", area, 0)
    recs_end = 8 + count * rec
    if rec < SPEAKER_FIELD + 4 or recs_end > len(area):
        return data, 0
    starts, i = {}, recs_end                    # text -> its first offset in the string area
    while i < len(area):
        end = area.find(b"\0", i)
        if end < 0:
            return data, 0
        starts.setdefault(bytes(area[i:end]), i)
        i = end + 1
    changed = 0
    for k in range(count):
        f = 8 + k * rec + SPEAKER_FIELD
        v = struct.unpack_from("<I", area, f)[0]
        if v == 0 or v == 0xFFFFFFFF or (not every and k not in quotes):
            continue
        if not recs_end <= v < len(area) or (v > recs_end and area[v - 1] != 0):
            return data, 0
        old = bytes(area[v:area.index(b"\0", v)]).decode("utf-8", "surrogateescape")
        new = renames.get(old)
        if new is None or new == old:
            continue
        raw = new.encode("utf-8")
        if raw not in starts:
            starts[raw] = len(area)
            area += raw + b"\0"
        struct.pack_into("<I", area, f, starts[raw])
        changed += 1
    if not changed:
        return data, 0
    out = bytearray(data[:at])
    out += data[at:at + 4] + struct.pack("<I", len(area)) + data[at + 8:at + 16] + area
    out += b"\xab" * (-len(out) % 16)
    out += data[(at + 16 + size + 15) & ~15:]
    struct.pack_into("<I", out, 0x12, len(out))
    return bytes(out), changed


# The second Eshmel's own lines (owner, 2026-12-13). Her portrait entries have a voice code of her own (units.KasumiLook.voice(): Ksm0M,
# Ksm0F; voices.py gives it Eshmel's audio), so the game looks for lines labelled with it: copy_lines() copies each line whose label has
# Eshmel's code of her sex (MID_LevelUp_Ism0F_00 -> MID_LevelUp_Ksm0F_00; only Levelup.msbt, Die.msbt and Classchange.msbt have such
# labels), naming as its speaker the slot that wears her (lines without a speaker, the MID_DIE_Ism0F headers, keep none). Eshmel's own
# lines name イシュマール, the player, whose portrait the game draws from the save: before this the second Eshmel showed the player.
LABEL_HASH = 0x492          # an LBL1 label's slot: h = h * LABEL_HASH + byte, over the label's bytes (32 bits), modulo the slot count


def _sections(data):
    """[(magic, section data)] of an MSBT file and its header, or None when it is not laid out as one (sections padded to 16 bytes)."""
    if len(data) < 0x20 or data[:8] != b"MsgStdBn" or data[8:10] != b"\xff\xfe" or data[0xC] != 0:
        return None
    nsec = struct.unpack_from("<H", data, 0xE)[0]
    p, out = 0x20, []
    for _ in range(nsec):
        if p + 16 > len(data):
            return None
        size = struct.unpack_from("<I", data, p + 4)[0]
        if p + 16 + size > len(data):
            return None
        out.append((data[p:p + 4], data[p + 16:p + 16 + size], data[p + 8:p + 16]))
        p = (p + 16 + size + 15) & ~15
    return (data[:0x20], out) if p == len(data) else None


def _build(head, sections):
    out = bytearray(head)
    for magic, body, rest in sections:
        out += magic + struct.pack("<I", len(body)) + rest + body
        out += b"\xab" * (-len(out) % 16)
    struct.pack_into("<I", out, 0x12, len(out))
    return bytes(out)


def label_slot(label, slots):
    h = 0
    for c in label:
        h = (h * LABEL_HASH + c) & 0xFFFFFFFF
    return h % slots


def copy_lines(data, src_voice, dst_voice, speaker):
    """An MSBT file (uncompressed) with a copy of each line whose label has `src_voice` as one of its _-separated parts, labelled with
    `dst_voice` in its place and naming `speaker` (a base PID without PID_) where the line names one; and how many lines were added. The
    data as it is and 0 when there is none, a copy's label is already there, or the file is not laid out as Levelup.msbt is: sections
    LBL1, ATO1 (the record's fields: byte offsets, sizes from the next), ATR1 (records, then the strings every 4-byte field points to),
    TSY1 (4 bytes a line), TXT2 (count, offsets from the section's start, texts), AOCM (count, 1 byte a line). The new lines go after the
    others, in the order of their sources; ATR1's records grow, so every string offset moves by the records added; LBL1 is laid out
    again (slots in order, each slot's labels in order, the new ones last in theirs). The runtime does the same (copy_lines)."""
    parsed = _sections(data)
    if parsed is None:
        return data, 0
    head, secs = parsed
    at = {magic: i for i, (magic, _, _) in enumerate(secs)}
    if any(m not in at for m in (b"LBL1", b"ATO1", b"ATR1", b"TSY1", b"TXT2", b"AOCM")):
        return data, 0
    lb, ato, atr = secs[at[b"LBL1"]][1], secs[at[b"ATO1"]][1], secs[at[b"ATR1"]][1]
    tsy, txt, aocm = secs[at[b"TSY1"]][1], secs[at[b"TXT2"]][1], secs[at[b"AOCM"]][1]
    if len(lb) < 4 or len(atr) < 8 or len(txt) < 4 or len(aocm) < 2:
        return data, 0
    count, rec = struct.unpack_from("<II", atr, 0)
    recs_end = 8 + count * rec
    if (recs_end > len(atr) or len(tsy) != 4 * count or struct.unpack_from("<I", txt, 0)[0] != count or 4 + 4 * count > len(txt)
            or struct.unpack_from("<H", aocm, 0)[0] != count or len(aocm) != 2 + count or len(ato) % 4):
        return data, 0
    offs = sorted(set(v for v in struct.unpack_from("<%dI" % (len(ato) // 4), ato) if v != 0xFFFFFFFF))
    if not offs or offs[-1] >= rec or rec < SPEAKER_FIELD + 4:
        return data, 0
    fields = [o for i, o in enumerate(offs) if (offs[i + 1] if i + 1 < len(offs) else rec) - o == 4]   # the string offsets
    if SPEAKER_FIELD not in fields:
        return data, 0
    slots = struct.unpack_from("<I", lb, 0)[0]
    if slots == 0 or 4 + 8 * slots > len(lb):
        return data, 0
    buckets, names = [], set()
    for i in range(slots):
        n, q = struct.unpack_from("<II", lb, 4 + 8 * i)
        bucket = []
        for _ in range(n):
            if q >= len(lb) or q + 1 + lb[q] + 4 > len(lb):
                return data, 0
            name = lb[q + 1:q + 1 + lb[q]]
            bucket.append((name, struct.unpack_from("<I", lb, q + 1 + lb[q])[0]))
            names.add(name)
            q += 1 + lb[q] + 4
        buckets.append(bucket)
    src, dst = src_voice.encode(), dst_voice.encode()
    copies = sorted((index, b"_".join(dst if part == src else part for part in name.split(b"_")))
                    for bucket in buckets for name, index in bucket if src in name.split(b"_"))
    if not copies or any(new in names or len(new) > 255 or index >= count for index, new in copies):
        return data, 0
    toff = list(struct.unpack_from("<%dI" % count, txt, 4))
    if any(not 4 + 4 * count <= o < len(txt) for o in toff):
        return data, 0
    k = len(copies)
    # ATR1: every record's strings move by the k records added; the copies' speaker
    shift = rec * k
    area = bytearray(struct.pack("<II", count + k, rec)) + atr[8:recs_end] + bytes(shift) + atr[recs_end:]
    starts = {}                                 # text -> its first offset in the string area
    i = recs_end + shift
    while i < len(area):
        end = area.find(b"\0", i)
        if end < 0:
            return data, 0
        starts.setdefault(bytes(area[i:end]), i)
        i = end + 1
    for j, (index, _) in enumerate(copies):
        area[8 + (count + j) * rec:8 + (count + j + 1) * rec] = atr[8 + index * rec:8 + (index + 1) * rec]
    for r in range(count + k):
        for f in fields:
            v = struct.unpack_from("<I", area, 8 + r * rec + f)[0]
            if recs_end <= v < len(atr):
                struct.pack_into("<I", area, 8 + r * rec + f, v + shift)
    raw = speaker.encode("utf-8")
    for j in range(k):
        f = 8 + (count + j) * rec + SPEAKER_FIELD
        v = struct.unpack_from("<I", area, f)[0]
        if 0xFFFFFFFF > v >= len(area):
            return data, 0
        if v == 0 or v == 0xFFFFFFFF or area[v] == 0:
            continue
        if raw not in starts:
            starts[raw] = len(area)
            area += raw + b"\0"
        struct.pack_into("<I", area, f, starts[raw])
    # TSY1 and AOCM: the source's entry; TXT2: the source's text, the offsets after a table k entries longer
    new_tsy = bytes(tsy) + b"".join(tsy[4 * index:4 * index + 4] for index, _ in copies)
    new_aocm = struct.pack("<H", count + k) + aocm[2:] + bytes(aocm[2 + index] for index, _ in copies)
    ends = sorted(set(toff + [len(txt)]))
    texts = bytearray(txt[4 + 4 * count:])
    new_off = [o + 4 * k for o in toff]
    for index, _ in copies:
        o = toff[index]
        new_off.append(4 + 4 * (count + k) + len(texts))
        texts += txt[o:ends[ends.index(o) + 1]]
    new_txt = struct.pack("<I", count + k) + struct.pack("<%dI" % (count + k), *new_off) + texts
    # LBL1: laid out again, the new labels last in their slots
    for j, (_, new) in enumerate(copies):
        buckets[label_slot(new, slots)].append((new, count + j))
    table, entries = bytearray(struct.pack("<I", slots)), bytearray()
    for bucket in buckets:
        table += struct.pack("<II", len(bucket), 4 + 8 * slots + len(entries))
        for name, index in bucket:
            entries += bytes([len(name)]) + name + struct.pack("<I", index)
    new = {b"LBL1": bytes(table + entries), b"ATR1": bytes(area), b"TSY1": new_tsy, b"TXT2": new_txt, b"AOCM": new_aocm}
    return _build(head, [(m, new.get(m, body), rest) for m, body, rest in secs]), k

