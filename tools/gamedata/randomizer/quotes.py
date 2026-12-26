"""Quote speakers: level-up, death, retreat and hub lines; and my eshmel's own lines.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_quotes.cpp.
"""
import struct

# >> quotes follow the look, but their speaker may look like someone else now; so name the slot with that look <<
SPEAKER_FIELD = 12
QUOTE_FILES = ["Levelup", "Die"]

# >> hub lines that follow the look; not the facilities (Meal, Bird...): already right, and renaming them crashed the game <<
HUB_FILES = ["Classchange", "GiftReaction", "Gmap_Explore", "LikesDislikes"]

QUOTE_PREFIXES = ("MID_LevelUp_", "MID_LevelUp_Min_", "MID_LevelUp_Max_", "MID_Skill_LevelUp_", "MID_Skill_LevelUp_Max_", "MID_DIE_",
                  "MID_RETREAT_")


def _voice_and_number(rest):
    """Like Kra0_01 or Ism0F_00."""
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
    """Like MID_DIE_Tah0_01."""
    return any(label.startswith(pre) and _voice_and_number(label[len(pre):]) for pre in QUOTE_PREFIXES)


def rewrite_speakers(data, renames, every=False):
    """Renames the speakers of the quotes, or of every line (HUB_FILES). Returns (bytes, lines changed)."""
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

    quotes = set()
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

    starts, i = {}, recs_end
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


# >> my eshmel has her own voice code, so she gets a copy of every line with Eshmel's <<
LABEL_HASH = 0x492


def _sections(data):
    """(header, [(name, content, rest)]) of a message file, or None."""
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
    """Copies the lines of src_voice for dst_voice, said by speaker. Returns (bytes, lines added)."""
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
    fields = [o for i, o in enumerate(offs) if (offs[i + 1] if i + 1 < len(offs) else rec) - o == 4]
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

    # >> the speakers <<
    shift = rec * k
    area = bytearray(struct.pack("<II", count + k, rec)) + atr[8:recs_end] + bytes(shift) + atr[recs_end:]

    starts = {}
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

    # >> the texts <<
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

    # >> the labels <<
    for j, (_, new) in enumerate(copies):
        buckets[label_slot(new, slots)].append((new, count + j))
    table, entries = bytearray(struct.pack("<I", slots)), bytearray()
    for bucket in buckets:
        table += struct.pack("<II", len(bucket), 4 + 8 * slots + len(entries))
        for name, index in bucket:
            entries += bytes([len(name)]) + name + struct.pack("<I", index)

    new = {b"LBL1": bytes(table + entries), b"ATR1": bytes(area), b"TSY1": new_tsy, b"TXT2": new_txt, b"AOCM": new_aocm}
    return _build(head, [(m, new.get(m, body), rest) for m, body, rest in secs]), k

