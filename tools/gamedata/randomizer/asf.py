# SPDX-License-Identifier: GPL-3.0-or-later
"""The game's compiled scripts (Script/bmap, Script/cmdbtl, Script/hub: <name>.bin.zst, "ASF"), just enough to change the strings of
their constants table. The runtime: runtime/games/ObeliskChamber/randomizer/randomizer_gifts.cpp (Asf). docs/randomizer/HANDOFF.md
"5i + battle-map chests: findings" has what is known of the format.

    0x00    "ASF\\0", u32 header size (0x2010), u32 body size (the file's size less the header), u32 import count
    0x10    64 import slots of 0x80 bytes (Script/bmap/BmapCommon.bin...)
    0x2010  the body: a stream of varints and strings (types, functions, the imports' declarations), then the CONSTANTS TABLE (a varint
            count, then each constant: a string, or a back-reference to a string met earlier), then a short tail (a varint count, then
            entries 0x6f <varint> 0x00 <varint>: small numbers, no file offsets)

A varint is 1 byte below 0x40, 2 bytes from 0x40 ((b & 0x3f) << 8 | next), 3 bytes from 0x80, 4 from 0xc0. Strings are interned across
the whole body: an even varint 2n starts a new string of n UTF-8 bytes, an odd one 2k+1 refers back to string k. The code loads a
constant by its index in the table (62 <varint 2k>), so a constant's string can change length in place: nothing before the table moves,
and the tail holds no offsets. Only the body size (0x08) follows. One constant is one string: every place that loads it gets the new one.

A talk pickup (RegisterTalkImpl, Dng_040's rest point) passes its count as an integer literal pushed right before the item's constant:
02 <n> 04 <r> 62 <varint 2k> (02 <varint> an integer, 02 78/f8 <f32> a float). counts() finds those of one constant (a one-byte n of
2 or more); its byte changes in place (owner, 2026-12-11: the Star Spear came x5, the vanilla 5 Sandworm Meat).

The code is AngelScript bytecode (02 pushes a constant dword, 04 a variable's address): a function's length and its jumps count
instructions, not bytes, so a pushed count may also take more bytes (set_count(): 40 -> 70 is 02 28 -> 02 40 46). Some scripts
(Hub_000_DIT) have tail entries 0x6f <varint> <string> <string> (a string: an even varint 2n and n bytes, or an odd back-reference);
constants() reads those when the usual tail does not parse.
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
    """The table's n constants from offset i: [(offset, text or None for a back-reference)], and the offset after them; None when they
    do not parse (a string that is not UTF-8, or past the end)."""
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
    """A script's constants table: `start` (its count's offset), `entries` [(offset, text or None)], `end` (the tail's offset)."""

    def __init__(self, start, entries, end):
        self.start, self.entries, self.end = start, entries, end

    def index(self, text):
        """The index of the constant holding `text` (a string written there, not a back-reference), or None."""
        return next((n for n, (_, t) in enumerate(self.entries) if t == text), None)


def _tail_end_strings(d, i):
    """The end of a tail of string entries (0x6f <varint> <string> <string>) starting at i, or None."""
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
    """The constants table of script `d` (decompressed), or None: the first offset from the body on where a count, that many
    constants and a tail parse and the tail ends at the end of the file (the usual tail; else a tail of string entries)."""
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
    """The offsets of the counts pushed right before constant `n` (of `table`, constants(d)) is loaded: 02 <c> 04 <r> 62 <2n>, c a
    one-byte varint of 2 or more."""
    d = bytes(d)
    load = bytes([LOAD_CONSTANT]) + encode(2 * n)
    out, i = [], d.find(load, HEADER_SIZE)
    while 0 <= i < table.start:
        if i >= HEADER_SIZE + 4 and d[i - 4] == PUSH_INT and d[i - 2] == PUSH_MARK and 2 <= d[i - 3] < 0x40:
            out.append(i - 3)
        i = d.find(load, i + 1)
    return out


def set_count(d, text, old, new):
    """Script `d` (decompressed) with every count `old` pushed right before constant `text` is loaded (02 <old> 04 <varint> 62
    <varint 2n>) pushed as `new` (its varint may be longer: the body size follows). Returns (bytes, how many changed)."""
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
    """Script `d` with constants changed: changes {index: new text} (each a string constant of `table`, constants(d)). Returns bytes."""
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
