"""Grows a GameData file: inserts bytes; adds pointers, labels and strings.

    insert(at, raw)      everything at or after `at` moves by len(raw)
    set_ptr(at, target)  points at a data offset (int) or a string (str; reused when the file has it)
    copy_ptr(at, from)   points where `from` does; copy_ptrs reads all before writing any
    clear_ptr(at)        no longer a pointer; its bytes stay
    add_label(at, name)  names the object at `at`
    build()              the new file

Runtime twin: Grow in runtime/games/ObeliskChamber/randomizer/randomizer_internal.h; both must give the same bytes.
"""
import struct

HEADER = 0x20


class Editor:
    def __init__(self, data):
        size, dsz, nptr, nlab = struct.unpack_from("<4I", data, 0)
        rel = HEADER + dsz
        self.head = bytes(data[:HEADER])
        self.data = bytearray(data[HEADER:rel])
        self.old_strings = rel + 8 * nptr + 8 * nlab   # where the strings began
        self.pool = bytes(data[self.old_strings:])
        self.old_dsz = dsz
        self.ptrs = list(struct.unpack_from("<%dQ" % nptr, data, rel))   # in the file's order, not sorted
        self.labels = [struct.unpack_from("<II", data, rel + 8 * nptr + 8 * i) for i in range(nlab)]

        # >> pointer -> ("data", offset), ("pool", offset) or ("new", text); new ones go last <<
        self.vals = {}
        for p in self.ptrs:
            v = struct.unpack_from("<Q", self.data, p)[0]
            self.vals[p] = ("data", v) if v < dsz else ("pool", v + HEADER - self.old_strings)

        self.label_names = {}   # data offset -> text
        self.new_strings = []   # added to the pool, in order
        self.index = {}   # text -> where the pool has it first

        i = 0
        while i < len(self.pool):
            end = self.pool.index(b"\0", i)
            self.index.setdefault(self.pool[i:end].decode("utf-8", "surrogateescape"), i)
            i = end + 1

    # >> edits <<
    def insert(self, at, raw):
        n = len(raw)
        self.data[at:at] = raw

        def mv(o):
            return o + n if o >= at else o
        self.vals = {mv(p): (("data", mv(v[1])) if v[0] == "data" else v) for p, v in self.vals.items()}
        self.labels = [(mv(o), name) for o, name in self.labels]
        self.label_names = {mv(o): t for o, t in self.label_names.items()}

    def set_ptr(self, at, target):
        self.vals[at] = ("data", target) if isinstance(target, int) else self.string_ref(target)

    def copy_ptr(self, at, from_at):
        self.vals[at] = self.vals[from_at]

    def copy_ptrs(self, pairs):
        vals = [self.vals[f] for _, f in pairs]
        for (at, _), v in zip(pairs, vals):
            self.vals[at] = v

    def clear_ptr(self, at):
        self.vals.pop(at, None)

    def string_ref(self, text):
        """The pool's first such string, or a new one."""
        if text in self.index:
            return ("pool", self.index[text])
        if text not in self.new_strings:
            self.new_strings.append(text)
        return ("new", text)

    def add_label(self, at, text):
        self.string_ref(text)
        self.label_names[at] = text

    def u32(self, at, value=None):
        if value is not None:
            struct.pack_into("<I", self.data, at, value)
        return struct.unpack_from("<I", self.data, at)[0]

    def u64(self, at):
        return struct.unpack_from("<Q", self.data, at)[0]

    # >> the file <<
    def build(self):
        pool = bytearray(self.pool)
        new_at = {}
        for text in self.new_strings:
            new_at[text] = len(pool)
            pool += text.encode("utf-8") + b"\0"

        labels = list(self.labels)
        for o, text in self.label_names.items():
            kind, v = self.string_ref(text)
            labels.append((o, v if kind == "pool" else new_at[v]))
        labels.sort(key=lambda x: x[0])

        ptrs = list(self.vals)
        dsz = len(self.data)
        strings = HEADER + dsz + 8 * len(ptrs) + 8 * len(labels)
        data = bytearray(self.data)

        for p in ptrs:
            kind, v = self.vals[p]
            if kind == "data":
                value = v
            elif kind == "pool":
                value = strings - HEADER + v
            else:
                value = strings - HEADER + new_at[v]
            struct.pack_into("<Q", data, p, value)

        head = bytearray(self.head)
        struct.pack_into("<4I", head, 0, strings + len(pool), dsz, len(ptrs), len(labels))
        out = bytes(head) + bytes(data) + b"".join(struct.pack("<Q", p) for p in ptrs)
        out += b"".join(struct.pack("<II", o, n) for o, n in labels) + bytes(pool)
        return out
