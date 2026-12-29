"""Reads a whole compiled script, so that commands and functions can be added to it; asf.py only changes constants.
Runtime twin: runtime/games/ObeliskChamber/randomizer/Randomise_Bal/script.cpp.

After the header: the byte 1, then SECTIONS, each a count and its items.
Strings and types are numbered where they first appear, so write() numbers them anew.
"""
import struct

from ..asf import HEADER_SIZE, MAGIC

SECTIONS = ("enums", "classes", "funcdefs", "typedefs", "globals", "functions", "published", "imports", "types", "typeIds", "used",
            "engineGlobals", "constants", "properties")

# >> how many arguments each instruction has <<
ARGS = ("0111101121111111110000001110000000000111333333211022222221001110221111011011122222112112111111111112"
        "11111111122222233333333333333333333321111122122221212211100133333333333221011121333333211232333333331")
JUMP, TABLE_JUMP = 11, 57
JUMPS = (11, 12, 13, 14, 15, 16, 17, 187, 188)

LOCALS = 8   # the function has objects of its own
SCRIPT_KIND, IMPORT_KIND = 1, 5
MAX_DEPTH = 16
MAX_VALUE = (1 << 63) - 1

# >> a token: (kind, value); b: a byte, v: a number, s: a string, t: a type <<
VOID = ("t", (("v", 0x50), ("b", 0)))
INT = ("t", (("v", 0x44), ("b", 0)))
CONST_INT = ("t", (("v", 0x44), ("b", 8)))
STRING = (("b", ord("o")), ("s", b"string"), ("s", b""))
TEXT = ("t", (("v", 5), *STRING, ("b", 0)))


def encode(v):
    sign, v = (0x80, -v) if v < 0 else (0, v)
    for n in range(1, 8):
        if v < 1 << 7 * n - 1:
            raw = bytearray(v.to_bytes(n, "big"))
            raw[0] |= 0x7F & ~(0xFF >> n) | sign
            return bytes(raw)
    return bytes([0x7F | sign]) + v.to_bytes(8, "big")


class Function:
    """blocks: (instruction, stack offset, what happens there) each."""

    def __init__(self, head, ops, space, objects, blocks):
        self.head, self.ops, self.space, self.objects, self.blocks = head, ops, space, objects, blocks

    @property
    def name(self):
        return self.head[1][1].decode("utf-8", "replace")

    def tokens(self):
        out = self.head + [("b", 0 if self.objects is None else LOCALS), ("v", len(self.ops))]
        for code, args in self.ops:
            out.append(("b", code))
            out += [("v", a) for a in args]
        out.append(("v", self.space))
        if self.objects is not None:
            out += self.objects + [("v", len(self.blocks))] + [("v", x) for b in self.blocks for x in b]
        return out


class _Reader:
    def __init__(self, d):
        self.d, self.i = d, HEADER_SIZE
        self.strings, self.types, self.out = [], [], []

    def byte(self):
        v = self.d[self.i]
        self.i += 1
        self.out.append(("b", v))
        return v

    def number(self):
        lead = self.d[self.i]
        low = lead & 0x7F
        n = next((k for k in range(7) if not low & 0x40 >> k), 8)
        if self.i + 1 + n > len(self.d):
            raise IndexError
        v = (low & 0x3F >> n) << 8 * n | int.from_bytes(self.d[self.i + 1:self.i + 1 + n], "big")
        self.i += 1 + n
        if v > MAX_VALUE:
            raise ValueError("a number out of range")
        return -v if lead & 0x80 else v

    def value(self):
        v = self.number()
        self.out.append(("v", v))
        return v

    def index(self):
        v = self.number()
        if v < 0:
            raise ValueError("a negative count")
        return v

    def count(self):
        v = self.index()
        self.out.append(("v", v))
        return v

    def string(self):
        v = self.index()
        if v % 2:
            s = self.strings[v // 2]
        else:
            s = bytes(self.d[self.i:self.i + v // 2])
            if len(s) < v // 2:
                raise IndexError
            self.i += v // 2
            if s:
                self.strings.append(s)
        self.out.append(("s", s))

    def type(self, depth=0):
        v = self.index()
        if v:
            t = self.types[v - 1]
            if t is None:
                raise ValueError("a type inside itself")
        else:
            at, outer = len(self.types), self.out
            self.types.append(None)
            self.out = []
            if self.value() == 5:
                self.object(depth + 1)
            self.byte()
            t = self.types[at] = ("t", tuple(self.out))
            self.out = outer
        self.out.append(t)

    def object(self, depth=0):
        if depth > MAX_DEPTH:
            raise ValueError("types too deep")
        kind = self.byte()
        if kind == ord("l"):
            self.object(depth + 1)
        elif kind == ord("o"):
            self.string(), self.string()
        elif kind == ord("a"):
            self.string(), self.string()
            for _ in range(self.count()):
                part = self.byte()
                if part == ord("s"):
                    self.type(depth + 1)
                elif part == ord("t"):
                    self.value()
                else:
                    raise ValueError("an unknown type")
        elif kind:
            raise ValueError("an unknown type")
        return kind

    def signature(self):
        self.string(), self.type()
        params = self.count()
        for _ in range(params):
            self.type()
        if params:
            for _ in range(self.count()):
                self.value()
        kind = self.value()
        if params:
            for _ in range(self.count()):
                self.string()   # default values
        if self.object():
            self.byte()
        else:
            self.string()
        return kind

    def function(self):
        if self.byte() != ord("f"):
            raise ValueError("not a function")
        if self.signature() != SCRIPT_KIND:
            raise ValueError("a function without code")
        head, self.out = self.out, []
        bits = self.byte()
        if bits not in (0, LOCALS):
            raise ValueError("an unknown function")

        ops = []
        for _ in range(self.count()):
            code = self.byte()
            if code >= len(ARGS):
                raise ValueError("an unknown instruction")
            ops.append((code, [self.value() for _ in range(int(ARGS[code]))]))
        space, self.out = self.value(), []
        if not bits:
            return Function(head, ops, space, None, [])

        n = self.count()
        for _ in range(n):
            self.object(), self.value()
        if n:
            self.value()
        objects, self.out = self.out, []
        return Function(head, ops, space, objects, [tuple(self.value() for _ in range(3)) for _ in range(self.count())])

    def item(self, section):
        self.out = []
        if section == "enums":
            self.string()
            for _ in range(4):
                self.byte()
            self.value(), self.string()
            for _ in range(self.count()):
                self.string()
                for _ in range(4):
                    self.byte()
        elif section == "globals":
            self.string(), self.string(), self.type()
            if self.d[self.i]:
                head = self.out
                self.out = []
                return head + self.function().tokens()
            self.byte()
        elif section == "functions":
            return self.function()
        elif section == "published":
            if self.byte() != ord("r"):
                raise ValueError("a function where its number belongs")
            self.count()
        elif section == "imports":
            if self.byte() != ord("f") or self.signature() != IMPORT_KIND:
                raise ValueError("not an import")
            self.string()
        elif section == "types":
            self.object()
        elif section == "typeIds":
            self.type()
        elif section == "used":
            if self.byte() not in b"am":
                raise ValueError("an unknown function")
            self.signature()
        elif section == "engineGlobals":
            self.string(), self.string(), self.type(), self.byte()
        elif section == "constants":
            self.string()
        elif section == "properties":
            self.object(), self.string()
        else:
            raise ValueError("classes, funcdefs and typedefs are not read")
        return self.out


class Script:
    def __init__(self, header, sections):
        self.header, self.sections = header, sections

    def write(self):
        out, strings, types = bytearray([1]), {}, {}

        def put(tokens):
            for kind, v in tokens:
                if kind == "b":
                    out.append(v)
                elif kind == "v":
                    out.extend(encode(v))
                elif kind == "t":
                    if v in types:
                        out.extend(encode(types[v] + 1))
                    else:
                        types[v] = len(types)
                        out.append(0)
                        put(v)
                elif v in strings:
                    out.extend(encode(2 * strings[v] + 1))
                else:
                    out.extend(encode(2 * len(v)) + v)
                    if v:
                        strings[v] = len(strings)

        for name in SECTIONS:
            out.extend(encode(len(self.sections[name])))
            for item in self.sections[name]:
                put(item.tokens() if name == "functions" else item)
        header = bytearray(self.header)
        struct.pack_into("<I", header, 8, len(out))
        return bytes(header + out)

    def function(self, name):
        return next((f for f in self.sections["functions"] if f.name == name), None)

    def addItem(self, section, item):
        items = self.sections[section]
        if item not in items:
            items.append(item)
        return items.index(item)

    def addFunction(self, name, ops, space=0, objects=None, blocks=(), params=()):
        """Returns its number for the CALL instruction."""
        none = [("v", 0)] if params else []
        head = [("s", name.encode()), VOID, ("v", len(params)), *params, *none, ("v", SCRIPT_KIND), *none, ("b", 0), ("s", b"")]
        saved = len(self.sections["functions"]) + sum(1 for g in self.sections["globals"] if g[3] != ("b", 0))
        self.sections["functions"].append(Function([("b", ord("f"))] + head, ops, space, objects, list(blocks)))
        self.sections["published"].append([("b", ord("r")), ("v", saved)])
        return self.addItem("used", [("b", ord("m"))] + head)

    def insertOps(self, name, at, ops):
        """Before number at; a jump to it runs the new ones too."""
        f = self.function(name)
        if f is None or at > len(f.ops) or inTable(f.ops, at):
            return False
        n = len(ops)
        for x, (code, args) in enumerate(f.ops):
            if code in JUMPS:
                target = x + 1 + args[0]
                args[0] += n if x < at < target else -n if target <= at <= x else 0
        f.ops[at:at] = [(code, list(args)) for code, args in ops]
        f.blocks = [(x + n if x >= at else x, offset, what) for x, offset, what in f.blocks]
        return True


def inTable(ops, at):
    """Between the jumps of a switch, which must stay together."""
    if at == len(ops) or ops[at][0] != JUMP:
        return False
    while at and ops[at - 1][0] == JUMP:
        at -= 1
    return at > 0 and ops[at - 1][0] == TABLE_JUMP


def read(d):
    """Only a script that can be written back as it was."""
    d = bytes(d)
    if len(d) <= HEADER_SIZE or d[:4] != MAGIC or d[HEADER_SIZE] != 1:
        return None
    r = _Reader(d)
    r.i += 1
    try:
        script = Script(d[:HEADER_SIZE], {name: [r.item(name) for _ in range(r.index())] for name in SECTIONS})
    except (IndexError, ValueError):
        return None
    return script if r.i == len(d) and script.write() == d else None
