"""The game's compiled scripts (Script/*/<name>.bin.zst, "ASF"): just enough to change their constants.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_gifts.cpp.

    0x00    "ASF\\0", u32 header size (0x2010), u32 body size, u32 import count
    0x10    64 import slots of 0x80 bytes
    0x2010  body: varints and strings; then the constants: a varint count, then a string or a back-reference each; then the tail:
            a varint count, then entries 0x6f <varint> 0x00 <varint>, in some scripts 0x6f <varint> <string> <string>

    varint  1 byte below 0x40, 2 from 0x40, 3 from 0x80, 4 from 0xc0; the top two bits only say how many
    string  an even varint 2n, then n bytes of UTF-8; an odd one, 2k+1, is string k again
    code    AngelScript: 62 <varint 2k> loads constant k, 02 <varint> pushes a number, 04 <varint> a variable's address

The code names constants by index and counts in instructions, so a string or a number may change length: only the body size follows.
"""
import struct

MAGIC = b"ASF\0"
HEADER_SIZE = 0x2010
MAX_CONSTANTS = 20000
TAIL_MARK, TAIL_SEP = 0x6F, 0x00


def varint(d, i):
    """(value, next offset); IndexError past the end."""
    b = d[i]
    if b < 0x40:
        return b, i + 1
    if b < 0x80:
        return (b & 0x3F) << 8 | d[i + 1], i + 2
    if b < 0xC0:
        return (b & 0x3F) << 16 | d[i + 1] << 8 | d[i + 2], i + 3
    return (b & 0x3F) << 24 | d[i + 1] << 16 | d[i + 2] << 8 | d[i + 3], i + 4


def encode(v):
    if v < 0x40:
        return bytes([v])
    if v < 0x4000:
        return bytes([0x40 | v >> 8, v & 0xFF])
    if v < 0x400000:
        return bytes([0x80 | v >> 16, v >> 8 & 0xFF, v & 0xFF])
    return bytes([0xC0 | v >> 24, v >> 16 & 0xFF, v >> 8 & 0xFF, v & 0xFF])


def _entries(d, i, n):
    """Returns ((offset, text or None for a back-reference) each, the offset after them); None -> they do not read."""
    out = []
    for _ in range(n):
        v, j = varint(d, i)
        if v % 2:
            out.append((i, None))
            i = j
            continue
        raw = d[j:j + v // 2]
        if len(raw) < v // 2:
            return None
        try:
            out.append((i, raw.decode("utf-8")))
        except UnicodeDecodeError:
            return None
        i = j + v // 2
    return out, i


def _tail_end(d, i):
    """The end of a tail starting at i, or None."""
    t, k = varint(d, i)
    for _ in range(t):
        if d[k] != TAIL_MARK:
            return None
        _, k = varint(d, k + 1)
        if d[k] != TAIL_SEP:
            return None
        _, k = varint(d, k + 1)
    return k


class Constants:
    """start: the count's offset; entries: (offset, text or None) each; end: the tail's offset."""

    def __init__(self, start, entries, end):
        self.start, self.entries, self.end = start, entries, end

    def index(self, text):
        """Of a string written there, not a back-reference; None -> not found."""
        return next((n for n, (_, t) in enumerate(self.entries) if t == text), None)


def _tail_end_strings(d, i):
    """The same for a tail of string entries."""
    t, k = varint(d, i)
    for _ in range(t):
        if d[k] != TAIL_MARK:
            return None
        _, k = varint(d, k + 1)
        for _ in range(2):
            v, k = varint(d, k)
            k += 0 if v % 2 else v // 2
    return k


def constants(d):
    """The first place where a count, its constants and a tail run to the end of the file, or None."""
    d = bytes(d)
    if len(d) < HEADER_SIZE or d[:4] != MAGIC or struct.unpack_from("<I", d, 8)[0] != len(d) - HEADER_SIZE:
        return None
    for tail_end in (_tail_end, _tail_end_strings):
        for s in range(HEADER_SIZE, len(d) - 1):
            try:
                n, i = varint(d, s)
                if not 0 < n <= MAX_CONSTANTS:
                    continue
                got = _entries(d, i, n)
                if got is None:
                    continue
                entries, e = got
                if e < len(d) and tail_end(d, e) == len(d):
                    return Constants(s, entries, e)
            except IndexError:
                continue
    return None


LOAD_CONSTANT, PUSH_INT, PUSH_MARK = 0x62, 0x02, 0x04


def counts(d, table, n):
    """Where a count of 2 or more is pushed right before constant n: 02 <count> 04 <r> 62 <2n>."""
    d = bytes(d)
    load = bytes([LOAD_CONSTANT]) + encode(2 * n)
    out, i = [], d.find(load, HEADER_SIZE)
    while 0 <= i < table.start:
        if i >= HEADER_SIZE + 4 and d[i - 4] == PUSH_INT and d[i - 2] == PUSH_MARK and 2 <= d[i - 3] < 0x40:
            out.append(i - 3)
        i = d.find(load, i + 1)
    return out


def set_count(d, text, old, new):
    """Every count old pushed before text becomes new, which may take more bytes. Returns (bytes, how many)."""
    d = bytes(d)
    table = constants(d)
    n = table.index(text) if table is not None else None
    if n is None:
        return d, 0
    load = bytes([LOAD_CONSTANT]) + encode(2 * n)
    found, i = [], d.find(load, HEADER_SIZE)
    while 0 <= i < table.start:
        for p in range(max(HEADER_SIZE, i - 10), i - 3):
            try:
                if d[p] != PUSH_INT:
                    continue
                c, q = varint(d, p + 1)
                if d[q] != PUSH_MARK:
                    continue
                _, r = varint(d, q + 1)
            except IndexError:
                continue
            if r == i and c == old:
                found.append((p + 1, q))
                break
        i = d.find(load, i + 1)

    if not found:
        return d, 0
    out = bytearray(d)
    for a, b in reversed(found):
        out[a:b] = encode(new)
    struct.pack_into("<I", out, 8, len(out) - HEADER_SIZE)
    return bytes(out), len(found)


def set_constants(d, table, changes):
    """changes: {index: new text}."""
    d = bytes(d)
    out = bytearray(d[:table.entries[0][0]] if table.entries else d[:table.end])
    for n, (at, text) in enumerate(table.entries):
        nxt = table.entries[n + 1][0] if n + 1 < len(table.entries) else table.end
        if n in changes:
            raw = changes[n].encode("utf-8")
            out += encode(2 * len(raw)) + raw
        else:
            out += d[at:nxt]
    out += d[table.end:]
    struct.pack_into("<I", out, 8, len(out) - HEADER_SIZE)
    return bytes(out)
