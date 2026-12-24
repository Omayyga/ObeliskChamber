"""Tests of the duels (randomizer/duels.py), and of arts.py teaching the duels' arts nowhere else."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
import inspect_romfs  # noqa: E402
from randomizer import arts as ra, classes as rc, duels as rd, units as ru  # noqa: E402
from randomizer.spells import _array  # noqa: E402
from randomizer.tests.builders import ROMFS  # noqa: E402

H = gb.HEADER


FIELDS = [rd.SPEAKER_FIELD, rd.DISPLAY_FIELD, rd.VOICE_TYPE_FIELD] + list(rd.NAME_ID_FIELDS)


def duel_msbt(lines, rec=74):
    """A file like SubQuest.msbt; lines: each line's five FIELDS strings, "" for none."""
    area, recs = bytearray(), bytearray()
    base = 8 + rec * len(lines)
    for line in lines:
        r = bytearray(rec)
        for o, s in zip(FIELDS, line):
            struct.pack_into("<I", r, o, base + len(area))
            area += s.encode() + b"\0"
        recs += r
    atr = struct.pack("<II", len(lines), rec) + recs + area

    def section(magic, data):
        out = magic + struct.pack("<I", len(data)) + bytes(8) + data
        return out + b"\xab" * (-len(out) % 16)

    body = section(b"LBL1", struct.pack("<I", 0)) + section(b"ATR1", bytes(atr)) + section(b"TXT2", b"TAILDATA")
    head = bytearray(b"MsgStdBn\xff\xfe" + bytes(22))
    struct.pack_into("<H", head, 0xE, 3)
    struct.pack_into("<I", head, 0x12, 0x20 + len(body))
    return bytes(head) + body


def msbt_fields(data):
    """Each line's FIELDS strings."""
    p = 0x20
    while data[p:p + 4] != b"ATR1":
        p = (p + 16 + struct.unpack_from("<I", data, p + 4)[0] + 15) & ~15
    area = data[p + 16:p + 16 + struct.unpack_from("<I", data, p + 4)[0]]
    count, rec = struct.unpack_from("<II", area, 0)
    out = []
    for k in range(count):
        vs = [struct.unpack_from("<I", area, 8 + k * rec + o)[0] for o in FIELDS]
        out.append([area[v:area.index(b"\0", v)].decode() for v in vs])
    return out


class FakeLook:
    def __init__(self, ident, mpid):
        self.ident, self.mpid, self.aid, self.gender = ident, mpid, "AID_" + ident, 1

    def label(self):
        return "%s(%s)" % (self.ident, self.mpid[5:])


class TestDuels(unittest.TestCase):
    def test_arts_draw(self):
        hidden = sorted(a.sid for a in rd.hidden_arts())
        for seed in range(200):
            off = rd.draw_arts(seed, False)
            self.assertEqual(sorted(a.sid for a in off), hidden)   # the nine hidden arts, shuffled
            on = rd.draw_arts(seed, True)
            self.assertEqual(len({a.sid for a in on}), len(rd.DUELS))
            self.assertEqual(rd.avoid_arts(seed, True), {a.sid for a in on if a.art})
            self.assertEqual(rd.avoid_arts(seed, False), set())
        seen = {a.sid for seed in range(200) for a in rd.draw_arts(seed, True)}
        self.assertTrue(set(hidden) & seen)   # hidden arts can be drawn too
        self.assertGreater(len(seen), 100)

    def test_hidden_arts(self):
        self.assertEqual([a.sid for a in rd.hidden_arts()][0], "SID_秘伝・血牙")   # [Hidden Soulrend]
        self.assertEqual(rd.hidden_arts()[4].enemy_sid, "SID_秘伝・不動貫槍[敵]")   # [Hidden Windpierce, enemy]
        self.assertTrue(rd.hidden_arts()[4].throw())   # Windpierce needs a throwing spear
        throws = [a for a in ra.CATALOGUE if rd.DuelArt(art=a).throw()]
        self.assertEqual({a.kind for a in throws}, {rd.LANCE, rd.AXE})
        self.assertEqual(len(throws), 8)

    def test_looks(self):
        person = type("P", (), {})()
        person.by_ident = {i: FakeLook(i, "MPID_" + i) for i in ru.POOL}
        kasumi = FakeLook(ru.KASUMI_IDENT, "MPID_Eshmel")
        cands = rd.look_candidates(person, kasumi, "Kai")
        idents = [c.ident for c in cands]
        self.assertNotIn("Kai", idents)
        self.assertIn("Dit", idents)   # Dietrich too, when someone else is in his slot
        self.assertEqual(idents[-1], ru.KASUMI_IDENT)
        self.assertNotIn(ru.KASUMI_IDENT, [c.ident for c in rd.look_candidates(person, kasumi, ru.KASUMI_IDENT)])

        off = [c.ident for c in rd.look_candidates(person, None, "Dit", units=False)]
        self.assertFalse(set(off) & set(rd.NO_UNITS_OUT + ["Dit"]))
        for seed in range(100):
            looks = rd.draw_looks(seed, cands)
            self.assertEqual(len({x.ident for x in looks}), len(rd.DUELS))

        self.assertEqual(rd.dietrich_slot(None), "Dit")
        pair = (FakeLook("Dit", "MPID_x"), FakeLook("Sol", "MPID_y"))
        self.assertEqual(rd.dietrich_slot([pair]), "Sol")

    def test_upgrade_level(self):
        self.assertEqual(rd.upgrade_level("IID_ショートスピア＋３"), 3)   # [Short Spear +3]
        self.assertEqual(rd.upgrade_level("IID_毒の剣"), 0)   # [Venin Edge]

    def test_msbt(self):
        looks = [FakeLook("L%d" % i, "MPID_Name%d" % i) for i in range(len(rd.DUELS))]
        duels = []
        for look in looks:
            d = rd.Duel()
            d.look = look
            duels.append(d)
        dit = ["ディートリヒ", "", "", "", ""]   # [Dietrich]
        data = duel_msbt([dit, ["", "CombatMania01", "中年・男・粘着", "MPID_CombatMania01", "MPID_CombatMania01"],   # a voice type: [middle-aged, male, clingy]
                          ["", "Other", "x", "MPID_X", "MPID_X"], ["", "CombatMania09", "y", "MPID_CombatMania09", "MPID_CombatMania09"]])
        out, n = rd.apply_msbt(data, duels)
        self.assertEqual(n, 2)
        self.assertEqual(msbt_fields(out), [dit, ["DB_01_ツワモノ", "", "", "MPID_Name0", "MPID_Name0"], ["", "Other", "x", "MPID_X", "MPID_X"],
                                            ["DB_09_ツワモノ", "", "", "MPID_Name8", "MPID_Name8"]])
        self.assertTrue(out.endswith(data[-32:]))   # the parts after it only move
        self.assertEqual(struct.unpack_from("<I", out, 0x12)[0], len(out))
        self.assertEqual(rd.apply_msbt(b"not an msbt" * 4, duels), (b"not an msbt" * 4, 0))


class TestArtsAvoid(unittest.TestCase):
    """arts.weapon_arts: no row teaches an art to avoid, and none is taught twice.
    With nothing to avoid it matches weapon_art; a fixed row keeps what Person.bin's edit settled."""
    LIST = ["SID_" + n for n in ("剛撃", "ぶった斬り", "空割り", "風薙ぎ", "曲射", "離脱射撃", "全力一射", "精霊弓", "旋風槍", "スパイク")]   # [Wrath Strike], [Chop], [Skysplit], [Windsweep], [Curved Shot], [Breakaway Shot], [Mighty Shot], [Spirit Bow], [Tempest Spear], [Spike]

    def test_nothing_to_avoid(self):
        for mode in ra.MODES:
            for seed in range(100):
                got = ra.weapon_arts(seed, mode, "LID_x", self.LIST)
                self.assertEqual({s: a.sid for s, a in got.items()},
                                 {s: ra.weapon_art(seed, mode, "LID_x", s).sid for s in self.LIST})

    def test_avoid(self):
        for mode in ra.MODES:
            for seed in range(300):
                avoid = rd.avoid_arts(seed, True) | {ra.weapon_art(seed, mode, "LID_x", self.LIST[seed % 4]).sid}
                got = ra.weapon_arts(seed, mode, "LID_x", self.LIST, avoid)
                sids = [a.sid for a in got.values()]
                self.assertFalse(set(sids) & avoid)
                self.assertEqual(len(sids), len(set(sids)))

                for s, a in got.items():
                    self.assertEqual(a.kind, ra.art_by_sid(s).kind)
                    old = ra.weapon_art(seed, mode, "LID_x", s)
                    if old.sid not in avoid:
                        self.assertEqual(a, old)   # only the rows that must change do

                rows = [(k, r, None) for k, r in ra.NEW_LIST_RANKS]
                new = ra.draw_list(seed, mode, "LID_new", rows, False, avoid=avoid)
                self.assertFalse(set(new) & avoid)
                _, forced = ra.draw_forced(seed, "PID_x", ["SID_剛撃", "SID_空割り"], None, avoid)   # [Wrath Strike], [Skysplit]
                self.assertFalse(set(forced) & avoid)

                fixed = {}
                for s in (self.LIST[0], self.LIST[2], "SID_旋風槍", "SID_霞切り"):   # [Tempest Spear], [Haze Slice]; the list does not have the last one
                    fixed[s] = ra.excluded_art(seed, mode, "LID_x", s, avoid, set(fixed.values())).sid
                got = ra.weapon_arts(seed, mode, "LID_x", self.LIST, avoid, fixed)
                sids = [a.sid for a in got.values()]
                self.assertFalse(set(sids) & avoid)
                self.assertEqual(len(sids), len(set(sids)))

                for s in fixed:
                    if s in self.LIST:
                        self.assertEqual(got[s].sid, fixed[s])
                self.assertNotIn(fixed["SID_霞切り"], sids)   # an excluded art's stand-in is not taught either


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestDuelsInGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def read(*p):
            with open(os.path.join(ROMFS, *p), "rb") as fh:
                return fh.read()
        cls.read = staticmethod(read)
        cls.person, cls.job, cls.item, cls.skill, cls.growth = (read("GameData", n) for n in (
            "Person.bin", "Job.bin", "Item.bin", "Skill.bin", "Growth.bin"))
        cls.jobs, cls.weapons, cls.thrown = rc.Jobs(cls.job), rc.Weapons(cls.item), rd.throwing(cls.item)
        cls.cands = rd.look_candidates(ru.Person(cls.person))

    def plan(self, seed, arts_on):
        return rd.plan(seed, self.person, self.job, self.item, rd.draw_looks(seed, self.cands), rd.draw_arts(seed, arts_on))

    def test_records(self):
        b = gb.GameDataBin(self.person)
        t = b.table(rc.T_PERSON)
        keys = {b.key(r): r for r in t.records()}
        f_force = t.field("強制戦技").off   # [forced arts]
        for pid, _, hidden, _, _ in rd.DUELS:
            self.assertEqual(_array(b, keys[pid] + f_force), [rd.HIDDEN_PREFIX + hidden + rd.ENEMY_SUFFIX])

        s = gb.GameDataBin(self.skill)
        st = s.table("スキル")   # [ability]
        sk = {s.key(r): r for r in st.records()}
        for a in rd.hidden_arts():
            for k in (a.sid, a.sid + "＋", a.enemy_sid):
                self.assertIn(k, sk)
        self.assertEqual({k for k, v in self.thrown.items() if v == rd.LANCE} >= {"IID_手槍", "IID_ショートスピア"}, True)   # [Javelin], [Short Spear]

    def test_plan(self):
        b = gb.GameDataBin(self.person)
        t = b.table(rc.T_PERSON)
        keys = {b.key(r): r for r in t.records()}
        f_class = t.field("兵種").off   # [class]
        for seed in range(40):
            for arts_on in (False, True):
                for d in self.plan(seed, arts_on):
                    j = self.jobs.by_key[d.job]
                    old = self.jobs.by_key[b.string(keys[d.pid] + f_class)]
                    self.assertEqual(j.tier, old.tier)
                    self.assertGreaterEqual(j.apt[d.art.kind], 0)
                    self.assertTrue(j.sex != rc.FEMALE or d.look.gender == rc.FEMALE)
                    self.assertEqual(d.ranks[d.art.kind], rd.RANK)

                    w = self.weapons.by_key[d.weapon]
                    self.assertEqual(w.kind, d.art.kind)
                    self.assertTrue(w.wieldable(d.ranks))
                    if d.art.throw():
                        self.assertEqual(self.thrown.get(d.weapon.split(rc.UPGRADE_MARK)[0]), d.art.kind)
                    self.assertLessEqual(rd.upgrade_level(d.weapon), rd.upgrade_level(d.old_weapon))

    def test_person(self):
        duels = self.plan(7, True)
        out, _ = rd.apply_person(self.person, duels)
        v = gb.GameDataBin(self.person)
        vrec = {v.key(r): r for r in v.table(rc.T_PERSON).records()}
        b = gb.GameDataBin(out)
        t = b.table(rc.T_PERSON)
        keys = {b.key(r): r for r in t.records()}
        for d in duels:
            rec = keys[d.pid]
            self.assertEqual(b.string(rec + t.field("名前").off), d.look.mpid)   # [name]
            self.assertEqual(b.string(rec + t.field("アセットフラグ").off), d.look.aid)   # [asset flag]
            self.assertEqual(b.string(rec + t.field("兵種").off), d.job)   # [class]
            items = _array(b, rec + t.field("初期アイテム").off)   # [starting items]
            vanilla = _array(v, vrec[d.pid] + t.field("初期アイテム").off)
            self.assertEqual(items, [d.weapon] + vanilla[1:])   # the accessory stays

    def test_skill(self):
        for seed in (3, 11):
            duels = self.plan(seed, True)
            out, _ = rd.apply_skill(self.skill, duels)
            v, s = gb.GameDataBin(self.skill), gb.GameDataBin(out)
            t = s.table("スキル")   # [ability]
            recs, vrecs = {s.key(r): r for r in t.records()}, {v.key(r): r for r in v.table("スキル").records()}

            def val(b, rec, name):
                return b.value(rec, t.field(name))

            for d in duels:
                own = rd.HIDDEN_PREFIX + d.hidden
                if d.art.sid == own:
                    continue
                self.assertEqual(val(s, recs[own], "名前"), val(v, vrecs[d.art.sid], "名前"))
                self.assertEqual(val(s, recs[own], "必要スキル"), val(v, vrecs[d.art.sid], "必要スキル"))   # [ability it needs]
                self.assertEqual(val(s, recs[own], "必要フラグ"), val(v, vrecs[own], "必要フラグ"))   # [needed flag]; stays
                self.assertEqual(val(s, recs[own], "伝授素材"), val(v, vrecs[own], "伝授素材"))   # [teaching materials]

                plus = val(v, vrecs[d.art.sid], "強化スキル")   # [upgraded ability]
                self.assertEqual(val(s, recs[own], "強化スキル"), own + "＋" if plus else None)
                self.assertEqual(val(s, recs[own + rd.ENEMY_SUFFIX], "名前"), val(v, vrecs[d.art.enemy_sid], "名前"))

    def test_dispos_and_msbt(self):
        duels = self.plan(5, True)
        for d in duels:
            out, n = rd.apply_dispos(self.read("GameData", "Dispos", d.map + ".bin"), duels, d.map + ".bin")
            self.assertEqual(n, 1)
        data = inspect_romfs.unzstd(self.read("Msg", "USen", "SubQuest.msbt.zst"))
        out, n = rd.apply_msbt(data, duels)
        self.assertEqual(n, len(rd.DUELS))
        fields = msbt_fields(out)
        self.assertFalse(any(x[1].startswith(rd.NAME_PREFIX) for x in fields))
        for i, d in enumerate(duels):
            line = next(x for x in fields if x[0] == rd.DUELS[i][0][4:])   # its own record speaks
            self.assertEqual(line[1:], ["", "", d.look.mpid, d.look.mpid])

    def test_arts_left_out(self):
        """With the duels on, no row and no forced art teaches a duel's art; excluded arts still name what their row teaches."""
        g = gb.GameDataBin(self.growth)
        _, t = ra._learn_table(g)
        f = t.field("スキル").off
        vanilla = {name: [g.string(r + f) for r in recs] for name, recs in t.groups}

        for seed, mode in ((1, "shuffle"), (2, "full"), (9, "shuffle"), (4, "full")):
            avoid = frozenset(rd.avoid_arts(seed, True))
            person, _, plan = ra.apply_person(self.person, seed, mode, self.job, self.item, False, False, avoid)
            growth, _ = ra.apply_growth(self.growth, seed, mode, plan, avoid)

            g = gb.GameDataBin(growth)
            _, t = ra._learn_table(g)
            f = t.field("スキル").off
            now = {name: [g.string(r + f) for r in recs] for name, recs in t.groups}
            for name, sids in now.items():
                self.assertFalse(set(sids) & avoid, name)
                arts = [s for s in sids if ra.art_by_sid(s)]
                self.assertEqual(len(arts), len(set(arts)), name)

            p = gb.GameDataBin(person)
            pt = p.table(rc.T_PERSON)
            vp = gb.GameDataBin(self.person)
            vrec = {vp.key(r): r for r in vp.table(rc.T_PERSON).records()}

            for r in pt.records():
                self.assertFalse(set(_array(p, r + pt.field("強制戦技").off)) & avoid)   # [forced arts]
                excl = _array(p, r + pt.field("除外戦技").off)   # [excluded arts]
                own = next((x for x in _array(p, r + pt.field("技能習得").off) if x and x not in ra.GENERIC_LISTS), None)   # [skill learning]
                for old, new in zip(_array(vp, vrec[p.key(r)] + pt.field("除外戦技").off), excl):
                    if ra.art_by_sid(old) and old in vanilla.get(own, []):
                        self.assertIn(new, now[own])


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestTutorialInGame(unittest.TestCase):
    """arts.apply_tutorial: the boost tutorial gives 70 shards; the script grows by one byte and nothing else changes."""

    def test_tutorial(self):
        from randomizer import asf
        with open(os.path.join(ROMFS, ra.TUTORIAL_SCRIPT + ".zst"), "rb") as fh:
            d = inspect_romfs.unzstd(fh.read())
        table = asf.constants(d)
        self.assertIsNotNone(table)   # the script ends in its string table
        out, line = ra.apply_tutorial(d)
        self.assertIn("gives 70", line)
        self.assertEqual(len(out), len(d) + 1)
        self.assertEqual(struct.unpack_from("<I", out, 8)[0], len(out) - asf.HEADER_SIZE)

        n = table.index(ra.TUTORIAL_ITEM)
        load = bytes([asf.LOAD_CONSTANT]) + asf.encode(2 * n)
        at = d.find(bytes([asf.PUSH_INT, 40, asf.PUSH_MARK]))
        self.assertEqual(out[:8] + out[12:at], d[:8] + d[12:at])   # but the body's size
        self.assertEqual(out[at:at + 4], bytes([asf.PUSH_INT, 0x40, 70, asf.PUSH_MARK]))
        self.assertEqual(out[at + 4:], d[at + 3:])
        self.assertIn(load, out[at:at + 12])

        again = asf.constants(out)
        self.assertEqual([t for _, t in again.entries], [t for _, t in table.entries])
        self.assertEqual(asf.set_count(out, ra.TUTORIAL_ITEM, 40, 70)[1], 0)   # nothing left to change


if __name__ == "__main__":
    unittest.main()
