"""New texts in the game's message files: Katarina's and the second Eshmel's names, and the titles.
Runtime twin: runtime/games/ObeliskChamber/ObeliskChamber_msg.cpp.
"""
import struct

from .quotes import _build, _sections, label_slot
from .titles import TITLE_ANCHOR, titleTexts
from .units import ESHMEL_MPID, KASUMI_MPID

NAME_ANCHOR = "MPID_Leda"
PLAYER_NAME = "MPID_Ishmal"   # Eshmel, or what the player called them
NAMES = {   # by language folder; the rest is in English
    "JPja": ("カタリナ", "かすみ"), "KRko": ("카타리나", "카스미"), "CNzh": ("卡塔琳娜", "霞"), "TWzh": ("卡塔琳娜", "霞"),   # [Katarina, Kasumi]
}
TEXT_FILES = ("Person", "Roster")


def newTexts(name, lang):
    """(the label to copy, [(label, text)]) of a file; a text of None is the player's name."""
    if name == "Roster":
        return TITLE_ANCHOR, titleTexts()
    katarina, kasumi = NAMES.get(lang, ("Katarina", "Kasumi"))
    return NAME_ANCHOR, [("MPID_Katarina", katarina), (KASUMI_MPID, kasumi), (ESHMEL_MPID, None)]


def frontTags(text):
    """The control tags a text starts with: 0E, then group, type and size as u16. In front of a title they put it after the name."""
    p = 0
    while text[p:p + 1] == b"\x0e" and p + 7 <= len(text):
        p += 7 + struct.unpack_from("<H", text, p + 5)[0]
    return text[:p]


def addTexts(data, anchor, texts):
    """Adds texts with the anchor's attributes and front tags. Returns (bytes, texts added)."""
    parsed = _sections(data)
    if parsed is None:
        return data, 0
    head, secs = parsed
    body = {magic: part for magic, part, _ in secs}
    if any(m not in body for m in (b"LBL1", b"ATO1", b"ATR1", b"TSY1", b"TXT2", b"AOCM")):
        return data, 0
    lbl, ato, atr, tsy, txt, aocm = (body[m] for m in (b"LBL1", b"ATO1", b"ATR1", b"TSY1", b"TXT2", b"AOCM"))

    slots = struct.unpack_from("<I", lbl, 0)[0]
    buckets = []
    for i in range(slots):
        n, q = struct.unpack_from("<II", lbl, 4 + 8 * i)
        buckets.append([])
        for _ in range(n):
            end = q + 1 + lbl[q]
            buckets[-1].append((lbl[q + 1:end].decode("utf-8"), struct.unpack_from("<I", lbl, end)[0]))
            q = end + 4
    index = dict(x for bucket in buckets for x in bucket)
    if anchor not in index or any(label in index for label, _ in texts):
        return data, 0
    src, k = index[anchor], len(texts)

    # >> labels <<
    count, rec = struct.unpack_from("<II", atr, 0)
    for j, (label, _) in enumerate(texts):
        buckets[label_slot(label.encode("utf-8"), slots)].append((label, count + j))
    table, names = b"", b""
    for bucket in buckets:
        table += struct.pack("<II", len(bucket), 4 + 8 * slots + len(names))
        for label, i in bucket:
            raw = label.encode("utf-8")
            names += bytes([len(raw)]) + raw + struct.pack("<I", i)
    body[b"LBL1"] = struct.pack("<I", slots) + table + names

    # >> attributes; those that point at a string move with the records added <<
    end = 8 + count * rec
    records = bytearray(atr[8:end] + atr[8 + src * rec:8 + (src + 1) * rec] * k)
    offs = sorted(o for o in set(struct.unpack("<%dI" % (len(ato) // 4), ato)) if o < rec)
    for f in (a for a, b in zip(offs, offs[1:] + [rec]) if b - a == 4):
        for r in range(count + k):
            v = struct.unpack_from("<I", records, r * rec + f)[0]
            if end <= v < len(atr):
                struct.pack_into("<I", records, r * rec + f, v + k * rec)
    body[b"ATR1"] = struct.pack("<II", count + k, rec) + records + atr[end:]
    body[b"TSY1"] = tsy + tsy[4 * src:4 * src + 4] * k
    body[b"AOCM"] = struct.pack("<H", count + k) + aocm[2:] + aocm[2 + src:3 + src] * k

    # >> texts <<
    starts = struct.unpack_from("<%dI" % count, txt, 4)
    ends = sorted(set(starts)) + [len(txt)]

    def old(i):
        return txt[starts[i]:ends[ends.index(starts[i]) + 1]]

    pool, new = txt[4 + 4 * count:], [s + 4 * k for s in starts]
    for _, text in texts:
        new.append(4 + 4 * (count + k) + len(pool))
        pool += old(index[PLAYER_NAME]) if text is None else frontTags(old(src)) + text.encode("utf-8") + b"\0"
    body[b"TXT2"] = struct.pack("<%dI" % (1 + count + k), count + k, *new) + pool
    return _build(head, [(magic, body[magic], rest) for magic, _, rest in secs]), k
