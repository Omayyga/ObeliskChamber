"""Tests of the script's part of randomize_bal: the new function runs here in a small interpreter."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
from randomizer import classes as rc, place as rpl  # noqa: E402
from randomizer.Randomise_Bal import Randomise_Bal as rb, script as rs  # noqa: E402
from randomizer.tests.builders import ROMFS  # noqa: E402

NAMES = {code: name for name, code in rb.OPS.items()}


class Machine:
    """Runs one function; the game's commands are the methods below."""

    def __init__(self, script, rows, joined=(), variables=(), lost=(), classic=True):
        """rows: {group: [(who, x, z)]}; lost: {who: their class}."""
        self.lost, self.classic = dict(lost), classic
        self.script, self.rows, self.joined, self.variables, self.log, self.taken = script, rows, set(joined), dict(variables), [], set()
        self.standing = set()

    def VariableGet(self, name):
        return self.variables.get(name, 0)

    def VariableSet(self, name, value):
        self.variables[name] = value

    def VariableEntry(self, name, value):
        self.variables.setdefault(name, value)

    def UnitIsJoined(self, pid):
        return int(pid in self.joined or pid in self.lost)

    def GameModeGet(self):
        return 0 if self.classic else 1

    def UnitGetForce(self, pid):
        return rb.DEAD if pid in self.lost else 0 if pid in self.joined else -1

    def UnitGetJID(self, pid):
        return self.lost[pid]

    def DisposSingle(self, group, x, z, flags, effect):
        """The game places every row of the group: they come from this tile and end on their row's own, if it is free."""
        assert (flags, effect) == (15, rb.EFFECT)
        assert self.rows[group][0][1:] == (x, z), group
        for who, *spot in self.rows[group]:
            if self.UnitGetIndex(*spot) == -1:
                self.log.append((who, *spot))
                self.standing.add(tuple(spot))

    def UnitGetIndex(self, x, z):
        return 0 if (x, z) in self.taken | self.standing else -1

    def DisposGetPosX(self, group, row):
        return self.rows[group][row][1]

    def DisposGetPosZ(self, group, row):
        return self.rows[group][row][2]

    def UnitExistOnMap(self, pid):
        return int(pid in [x[0] for x in self.log])

    def CameraWait(self):
        pass

    def waves(self, spots):
        """Everybody has left a spot before its next wave."""
        for spot in spots:
            if spot[1] == 0:
                self.standing.clear()
            self.run("BalPlace", *spot)

    def run(self, name, *args):
        sections = self.script.sections
        ops = self.script.function(name).ops
        local, stack, register, at, last = {-i: v for i, v in enumerate(args)}, [], 0, 0, 0
        for _ in range(100000):
            op, a = NAMES[ops[at][0]], ops[at][1]
            at += 1
            if op == "RET":
                assert not stack and all(v is None or isinstance(v, int) for v in local.values()), (stack, local)
                return
            if op == "PGA":
                stack.append(sections["constants"][a[0] // 2][0][1].decode())
            elif op == "PSF":
                stack.append(("at", a[0]))
            elif op == "VAR":
                stack.append(("var", a[0]))
            elif op in ("PshV4", "PshV8", "PshVPtr"):
                stack.append(local[a[0]])
            elif op == "PshC4":
                stack.append(a[0])
            elif op == "SetV4":
                local[a[0]] = a[1]
            elif op == "iTOi64":
                local[a[0]] = local[a[1]]
            elif op in ("MULIi", "ADDIi", "SUBIi"):
                local[a[0]] = {"MULIi": local[a[1]] * a[2], "ADDIi": local[a[1]] + a[2], "SUBIi": local[a[1]] - a[2]}[op]
            elif op == "CpyVtoV4":
                local[a[0]] = local[a[1]]
            elif op == "ADDi":
                local[a[0]] = local[a[1]] + local[a[2]]
            elif op == "CpyGtoV4":
                name = sections["engineGlobals"][a[1] // 2][0][1]
                local[a[0]] = 0 if name == b"Classic" else 1 << rb.FLAG_NAMES.index(name)
            elif op == "CpyRtoV4":
                local[a[0]] = register
            elif op == "CMPIi":
                last = local[a[0]] - a[1]
            elif op == "CMPi":
                last = local[a[0]] - local[a[1]]
            elif op in ("JMP", "JZ", "JNZ", "JLowNZ"):
                at += a[0] if {"JMP": True, "JZ": last == 0, "JNZ": last != 0, "JLowNZ": register != 0}[op] else 0
            elif op == "ALLOC":
                source, target = stack.pop(), stack.pop()
                assert local.get(target[1]) is None
                local[target[1]] = local[source[1]]
            elif op == "GETOBJ":
                kind, where = stack[-1 - a[0]]
                assert kind == "var"
                stack[-1 - a[0]], local[where] = local[where], None
            elif op == "FREE":
                local[a[0]] = None
            elif op == "CALLSYS":
                name = sections["used"][a[0]][1][1]
                if name == b"opEquals":
                    register = int(local[stack.pop()[1]] == stack.pop())
                else:
                    self.system(name, stack, local)
            elif op == "CALLBND":
                item = sections["imports"][a[0]]
                target = stack.pop() if item[2] == rs.TEXT else None   # a text it returns goes there
                register = getattr(self, item[1][1].decode())(*[stack.pop() for _ in range(item[3][1])])
                if target:
                    assert local.get(target[1]) is None
                    local[target[1]] = register
            else:
                assert op == "SUSPEND", op
        raise AssertionError("it never ends")

    @staticmethod
    def system(name, stack, local):
        this = stack.pop()
        text = this if isinstance(this, str) else local.get(this[1])
        if name == b"$beh0":
            assert text is None
            local[this[1]] = stack.pop()
        elif name == b"$beh2":
            assert text is not None
            local[this[1]] = None
        else:
            target, number = stack.pop(), stack.pop()
            local[target[1]] = text + str(number)


@unittest.skipUnless(ROMFS, "set FEFW_ROMFS to test on the game's files")
class TestBalScriptInGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import inspect_romfs
        with open(os.path.join(ROMFS, "Script/bmap/SC00_15.bin.zst"), "rb") as fh:
            cls.data = inspect_romfs.unzstd(fh.read())

        def load(name):
            with open(os.path.join(ROMFS, "GameData", *name.split("/")), "rb") as fh:
                return fh.read()
        cls.person, cls.map = load("Person.bin"), load(rpl.PLACE_MAP)
        cls.fighters = rb.drawFighters(cls.person, 5, rc.Jobs(load("Job.bin")), rc.Weapons(load("Item.bin")), True)
        b = gb.GameDataBin(cls.person)
        cls.pids = {x.ident: b.key(x.rec) for x in cls.fighters}
        cls.out = rb.applyScript(cls.data, 5, cls.pids)

        b = gb.GameDataBin(rb.addRows(cls.map, cls.fighters))
        t = b.table("配置")   # [placement]
        cls.rows = {name: [(q.get("個人"), q["配置X"], q["配置Z"]) for q in (b.record(t, r) for r in recs)] for name, recs in t.groups}   # [person]
        cls.wave = [(name, i, x, z) for name, recs in cls.rows.items() if rb.WAVE.fullmatch(name) for i, (_, x, z) in enumerate(recs)]

    def own(self, spot):
        """The row as the game has it."""
        return self.rows[spot[0]][spot[1]]

    def test_waves(self):
        """One at a time, in the seed's order, and each once."""
        away = {"Kai", "Tia", "Nin"}
        m = Machine(rs.read(self.out), self.rows, {self.pids[i] for i in away})
        waves = self.wave * 3
        m.waves(waves)

        order = [k for k in rb.order(5) if rb.IDENTS[k] not in away]
        self.assertEqual(sorted(order[-4:]), list(range(len(rb.RECRUITS), rb.PAIR + 1)))
        expected, together = [], False
        for spot in waves:
            if spot[1] == 0 and order:
                expected.append((rb.PID_PREFIX + str(order[0]), *spot[2:]))
                together = order.pop(0) == rb.PAIR
            elif spot[1] == 1 and together:
                expected.append((rb.PID_PREFIX + str(rb.PAIR + 1), *spot[2:]))
                together = False
            else:
                expected.append(self.own(spot))
        self.assertEqual(m.log, expected)
        self.assertEqual(order, [])

    def test_pair(self):
        """Both or neither: a taken spot of the two, and they come next time."""
        pair = [rb.PID_PREFIX + str(rb.PAIR + i) for i in (0, 1)]
        gate, later = [[spot for spot in self.wave if spot[0].endswith(name)] for name in ("_DS0", "_LS0")]
        joined = {pid for ident, pid in self.pids.items() if ident != "Ish"}
        for row in (0, 1):
            m = Machine(rs.read(self.out), self.rows, joined)
            m.taken.add(gate[row][2:])
            m.waves(gate)
            self.assertEqual(m.log, [self.own(spot) for k, spot in enumerate(gate) if k != row])
            m.log.clear()
            m.waves(later * 2)
            self.assertEqual([x[0] for x in m.log], pair + [self.own(spot)[0] for spot in later[2:] + later])

    def test_taken(self):
        """A taken spot: again next time."""
        m = Machine(rs.read(self.out), self.rows)
        gates = [spot for spot in self.wave if spot[1] == 0]
        first = [spot for spot in gates if spot[2:] != gates[0][2:]]
        m.taken.add(gates[0][2:])
        m.run("BalPlace", *gates[0])
        self.assertEqual(m.log, [])
        m.waves(first[:2])
        self.assertEqual([x[0] for x in m.log], [rb.PID_PREFIX + str(k) for k in rb.order(5)[:2]])

    def number(self, ident, job):
        return rb.PID_PREFIX + str(len(rb.IDENTS) + rb.IDENTS.index(ident) * len(rb.CLASSES) + rb.CLASSES.index(job))

    def test_lost(self):
        """On Classic they come before the others, each once."""
        gates = [spot for spot in self.wave if spot[1] == 0][::4]
        away = [rb.IDENTS[k] for k in rb.order(5)[:3]]
        jobs = ["JID_ドルイド", "JID_ザ・ブレイド", "JID_グレートナイト" + rc.DISMOUNT_SUFFIX]   # [Druid], [The Blade], [Great Knight]
        lost = {self.pids[i]: job for i, job in zip(away, jobs)}
        theirs = [self.number(away[0], jobs[0]), rb.PID_PREFIX + str(rb.IDENTS.index(away[1])), self.number(away[2], "JID_グレートナイト")]
        rest = [rb.PID_PREFIX + str(k) for k in rb.order(5)[3:]]
        for classic, expected in ((True, theirs + rest), (False, rest)):
            m = Machine(rs.read(self.out), self.rows, lost=lost, classic=classic)
            m.waves(gates)
            self.assertEqual([x[0] for x in m.log], expected[:len(gates)])

    def test_lost_later(self):
        """At the next gate, or the one after if their spot is taken."""
        gates = [spot for spot in self.wave if spot[1] == 0][::4]
        m = Machine(rs.read(self.out), self.rows, self.pids.values())
        m.waves(gates[:1])
        m.lost[self.pids["Kai"]] = "JID_ワイズマン"   # [Wiseman]
        m.taken.add(gates[1][2:])
        m.waves(gates[1:4])
        self.assertEqual([x[0] for x in m.log], [self.own(gates[0])[0], self.number("Kai", "JID_ワイズマン"), self.own(gates[3])[0]])
        self.assertEqual(m.variables["Bal"], 68)

    def test_every_class(self):
        script, gate = rs.read(self.out), self.wave[0]
        for ident in rb.RECRUITS[::7]:
            for job in rb.CLASSES:
                m = Machine(script, self.rows, lost={self.pids[ident]: job})
                m.waves([gate])
                self.assertEqual(m.log, [(self.number(ident, job), *gate[2:])])

    def test_lords(self):
        """Never beside a row of their own."""
        gates = [spot for spot in self.wave * 2 if spot[1] == 0]
        for ident, (name, gate) in rb.LORDS.items():
            pid = rb.PID_PREFIX + str(rb.IDENTS.index(ident))
            for hostile, cleared, comes in ((0, 0, True), (1, 1, True), (1, 0, False)):
                m = Machine(rs.read(self.out), self.rows, variables={"敵対_" + name: hostile, "第%d門クリア" % gate: cleared})   # [hostile], [gate cleared]
                m.waves(gates[:68])
                self.assertEqual(pid in [x[0] for x in m.log], comes, (ident, hostile, cleared))

    def test_all_joined(self):
        m = Machine(rs.read(self.out), self.rows, self.pids.values())
        m.waves(self.wave[:3])
        self.assertEqual((m.log, m.variables), ([self.own(spot) for spot in self.wave[:3]], {"Bal": 68}))

    def test_only_these_change(self):
        old, new = rs.read(self.data), rs.read(self.out)
        changed = [f.name for f, g in zip(old.sections["functions"], new.sections["functions"]) if f.tokens() != g.tokens()]
        self.assertEqual(changed, ["Startup_VariableEntry", "SummonGateDisposNormalChk"])
        self.assertEqual([f.name for f in new.sections["functions"][len(old.sections["functions"]):]], ["BalPlace"])
        for name in ("Startup_VariableEntry", "SummonGateDisposNormalChk"):
            for f in (old.function(name), new.function(name)):
                self.assertTrue(all(0 <= x + 1 + a[0] < len(f.ops) for x, (c, a) in enumerate(f.ops) if c in rs.JUMPS))
        self.assertIsNone(rb.applyScript(self.data[:-1], 5, self.pids))

    def test_groups(self):
        """One row each, on its own spot; the pair's have two."""
        spots = {spot[2:] for spot in self.wave if spot[1] == 0}
        self.assertEqual((len(spots), len(self.wave)), (9, 122))
        for who, x in enumerate(self.fighters):
            paired = who in (rb.PAIR, rb.PAIR + 1)
            for spot in spots:
                rows = self.rows.get(rb.groupName(who, *spot), [])
                self.assertEqual(rows[:1], [] if paired and who != rb.PAIR else [(x.pid, *spot)])
                self.assertEqual([q[0] for q in rows[1:]], [self.fighters[who + 1].pid] if who == rb.PAIR else [])
        for spot in self.wave:
            self.assertEqual(self.rows[spot[0] + str(spot[1])], [self.own(spot)])


if __name__ == "__main__":
    unittest.main()
