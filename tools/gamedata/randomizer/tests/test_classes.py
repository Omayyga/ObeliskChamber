# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of class randomization (randomizer/classes.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
import gamedata_edit as ge  # noqa: E402
from randomizer import classes as rc, spells as rs, units as ru  # noqa: E402
from randomizer.common import SplitMix64  # noqa: E402
from randomizer.tests.builders import ROMFS, ROWS, person  # noqa: E402

H = gb.HEADER


class FakeJob:
    def __init__(self, key, tier=1, least=None, own=()):
        self.key, self.tier, self.own = key, tier, list(own)
        self.least = least or [0] * len(rc.TYPES)
        self.apt = [0] * len(rc.TYPES)


class FakeWeapon(rc.Weapon):
    def __init__(self, key, kind, need, flags=0, skill=False):
        self.key, self.kind, self.flags, self.skill, self.copies = key, kind, flags, skill, {}
        self.need = [0] * len(rc.TYPES)
        self.need[kind if kind < rc.WEAPON_KINDS else 0] = need


class Fakes:
    """A few classes and weapons: a sword class, a magic class, the Elephant Rider (its own weapon)."""

    def __init__(self):
        sword = [0] * len(rc.TYPES)
        sword[0] = 3
        magic = [0] * len(rc.TYPES)
        magic[5] = 3
        self.jobs = type("J", (), {})()
        self.jobs.by_key = {"JID_剣": FakeJob("JID_剣", least=sword), "JID_魔": FakeJob("JID_魔", least=magic),
                            rc.ELEPHANT: FakeJob(rc.ELEPHANT, 3, own=["IID_鼻撃"])}
        self.jobs.own_weapons = {"IID_鼻撃"}
        ws = [FakeWeapon("IID_木剣", 0, 1), FakeWeapon("IID_鉄剣", 0, 3), FakeWeapon("IID_銀剣", 0, 7), FakeWeapon("IID_木槍", 1, 1),
              FakeWeapon("IID_専用", 0, 1, 0x4000), FakeWeapon("IID_鼻撃", 7, 0), FakeWeapon("IID_鉄剣＋１", 0, 3),
              FakeWeapon("IID_鉄剣＋３", 0, 3), FakeWeapon("IID_鉄剣＋５", 0, 3)]
        self.weapons = type("W", (), {})()
        self.weapons.list = ws
        self.weapons.by_key = {w.key: w for w in ws}
        self.weapons.pool = {k: [w for w in ws if w.drawn() and w.kind == k and rc.UPGRADE_MARK not in w.key]
                             for k in range(rc.WEAPON_KINDS)}
        self.weapons.by_key["IID_鉄剣"].copies = {1: "IID_鉄剣＋１", 3: "IID_鉄剣＋３", 5: "IID_鉄剣＋５"}


class TestRecords(unittest.TestCase):
    """The lookups of Person.bin the parts share."""

    def test_own_records(self):
        b = gb.GameDataBin(person(ROWS))
        t = b.table("個人")
        f = {n: t.field(n).off for n in (rc.F_IDENT, rc.F_AID, rc.F_REUSE)}
        recs, base = rc.own_records(b, t, f)
        for ident, rs in recs.items():
            self.assertTrue(all(b.string(r + f[rc.F_IDENT]) == ident for r in rs))
        self.assertEqual({i: b.key(r) for i, r in base.items()},
                         {row[2]: row[0] for row in reversed(ROWS) if row[2] and row[6] and not row[5]})     # own model, none borrowed
        self.assertEqual(set(rc.own_records(b, t, f, ["Kai"])[0]), {"Kai"})


class TestClasses(unittest.TestCase):
    def test_counts(self):
        seen = set()
        for seed in range(2000):
            seen.add(rc.count(SplitMix64(seed), rc.BOON_COUNTS))
        self.assertEqual(seen, {n for n, _ in rc.BOON_COUNTS})

    def test_weight(self):
        j = FakeJob("JID_x")
        j.apt[0] = 4
        self.assertEqual(rc.weight(j, [0], []), 1 + 2 * 4)
        self.assertEqual(rc.weight(j, [], [0]), 1)
        self.assertEqual(rc.weight(j, [1], []), 1)

    def test_weapons(self):
        f = Fakes()
        ranks = [0] * len(rc.TYPES)
        ranks[0] = 3
        for seed in range(200):
            rng = SplitMix64(seed)
            # a sword unit at D: a D sword (its own level: never wooden, never silver, never the lord's own); the lord's own weapon
            # stays
            out, n, _ = rc.new_items(rng, ["IID_木槍", "IID_専用", "IID_傷薬"], f.weapons, f.jobs, "JID_剣", ranks, [], True, False, 1)
            self.assertEqual(out, ["IID_鉄剣", "IID_専用", "IID_傷薬"])
            # a special weapon alone: it stays and a random weapon comes with it (owner: "the random weapon + The Nameless")
            out, n, _ = rc.new_items(rng, ["IID_専用", "IID_傷薬"], f.weapons, f.jobs, "JID_剣", ranks, [], False, False, 1)
            self.assertEqual((out, n), (["IID_専用", "IID_傷薬", "IID_鉄剣"], 1))
            # a recruit with no weapon gets one; a map's slots take it in the first empty one
            out, n, _ = rc.new_items(rng, ["IID_傷薬"], f.weapons, f.jobs, "JID_剣", ranks, [], True, False, 1)
            self.assertEqual(out, ["IID_傷薬", "IID_鉄剣"])
            out, n, _ = rc.new_items(rng, ["IID_傷薬", None, None, None, None], f.weapons, f.jobs, "JID_剣", ranks, [], True, True, 1)
            self.assertEqual(out[1], "IID_鉄剣")
            # the Elephant Rider gets its own weapon
            out, n, _ = rc.new_items(rng, ["IID_木剣", None, None, None, None], f.weapons, f.jobs, rc.ELEPHANT, ranks, [], True, True, 4)
            self.assertEqual(out[0], "IID_鼻撃")
            # a unit with no rank in any weapon gets none
            out, n, _ = rc.new_items(rng, ["IID_木剣"], f.weapons, f.jobs, "JID_魔", [0] * len(rc.TYPES), [], True, False, 1)
            self.assertEqual((out, n), (["IID_木剣"], 0))
            # with the item pool, that weapon becomes a random usable item (owner, 2026-12-17: a magic-only unit)
            pool = type("P", (), {"classes": [], "weighted": lambda self, r, w: "IID_傷薬" if w == rc.MAGIC_ONLY_WEIGHTS else None})()
            out, n, swapped = rc.new_items(rng, ["IID_木剣"], f.weapons, f.jobs, "JID_魔", [0] * len(rc.TYPES), [], True, False, 1,
                                           pool=pool)
            self.assertEqual((out, n, swapped), (["IID_傷薬"], 0, [0]))
            # A: a special weapon it cannot use stays, an item comes beside it; B: a recruit with no weapon gets one; else nothing
            out, n, swapped = rc.new_items(rng, ["IID_専用"], f.weapons, f.jobs, "JID_魔", [0] * len(rc.TYPES), [], False, False, 1,
                                           pool=pool)
            self.assertEqual((out, swapped), (["IID_専用", "IID_傷薬"], [1]))
            out, n, swapped = rc.new_items(rng, ["IID_傷薬", None, None, None, None], f.weapons, f.jobs, "JID_魔", [0] * len(rc.TYPES), [],
                                           True, True, 1, pool=pool, recruit=True)
            self.assertEqual((out[:2], swapped), (["IID_傷薬", "IID_傷薬"], [1]))
            out, n, swapped = rc.new_items(rng, ["IID_傷薬"], f.weapons, f.jobs, "JID_魔", [0] * len(rc.TYPES), [], True, False, 1,
                                           pool=pool)
            self.assertEqual((out, swapped), (["IID_傷薬"], []))
        # upgrades by stage: 1 plain only; 2 up to ＋2 (the copy at or below: ＋1); 3 up to ＋3; 4 anything, ＋4 and up -> ＋5
        seen = {st: set() for st in rc.STAGE_ODDS}
        for seed in range(3000):
            for st in rc.STAGE_ODDS:
                seen[st].add(rc.upgrade(SplitMix64(seed), f.weapons.by_key["IID_鉄剣"], st))
        self.assertEqual(seen[1], {"IID_鉄剣"})
        self.assertEqual(seen[2], {"IID_鉄剣", "IID_鉄剣＋１"})
        self.assertEqual(seen[3], {"IID_鉄剣", "IID_鉄剣＋１", "IID_鉄剣＋３"})
        self.assertEqual(seen[4], {"IID_鉄剣", "IID_鉄剣＋１", "IID_鉄剣＋３", "IID_鉄剣＋５"})
        self.assertEqual(seen[5], {"IID_鉄剣＋１", "IID_鉄剣＋３", "IID_鉄剣＋５"})   # the Prologue: never plain
        # a weapon with no copies stays plain, even in the Prologue
        self.assertEqual(rc.upgrade(SplitMix64(1), f.weapons.by_key["IID_木剣"], rc.PROLOGUE), "IID_木剣")

    def test_stages(self):
        self.assertEqual([rc.stage_of(*pc) for pc in ((0, 1), (1, 1), (1, 7), (1, 8), (1, 12), (2, 3), (3, 7))], [5, 1, 1, 2, 2, 3, 4])
        self.assertEqual(rc.map_stage("SC11_10_Display.bin"), 2)
        self.assertEqual(rc.map_stage("SC00_00.bin"), 5)
        self.assertEqual(rc.map_stage("SC00_06.bin"), 4)
        self.assertEqual(rc.map_stage("DB_01.bin"), 1)
        self.assertEqual(rc.record_stage("PID_SC30_01_ボナパルテ", "Bon", False), 3)
        self.assertEqual(rc.record_stage("PID_WD_カイ", "Kai", False), 1)
        self.assertEqual(rc.record_stage("PID_コウカ", "Kou", True), 5)
        self.assertEqual(rc.record_stage("PID_イシュマール", "Ism", True), 5)


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestClassesInGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def read(*p):
            with open(os.path.join(ROMFS, "GameData", *p), "rb") as fh:
                return fh.read()
        cls.read = staticmethod(read)
        cls.job, cls.item, cls.person = read("Job.bin"), read("Item.bin"), read("Person.bin")
        cls.jobs, cls.weapons = rc.Jobs(cls.job), rc.Weapons(cls.item)

    def test_exam_lords(self):
        """The route lords' base records stay Commoner in a drawn standing, their early list holding the drawn Beginner class (their
        exam's) and their weapons wieldable in it; their story records and every other record are reclassed as before; the story
        gifts draw for them as the Beginner class."""
        from randomizer import gifts as rg
        seen = set()
        for seed in range(1, 30):
            out, lines, _ = rc.apply_person(self.person, seed, self.jobs, self.weapons)
            b = gb.GameDataBin(out)
            t = b.table(rc.T_PERSON)
            f = {n: t.field(n).off for n in ("兵種", "前期デフォルト兵種", "初期アイテム", "身分", "識別子")}
            bases = {"PID_カイ": "Kai", "PID_ディートリヒ": "Dit", "PID_セオドラ": "Seo", "PID_レダ": "Led"}
            receivers, _ = rg.receivers(out, self.jobs, True)
            for r in t.records():
                pid = b.key(r)
                if pid not in bases:
                    if b.string(r + f["識別子"]) in bases.values():
                        self.assertNotEqual(b.string(r + f["兵種"]), rc.COMMONER, pid)      # story records: reclassed
                    continue
                self.assertEqual(b.string(r + f["兵種"]), rc.COMMONER)
                standing = b.d[gb.HEADER + r + f["身分"]]
                self.assertIn(standing, (1, 2, 3))
                seen.add(standing)
                early = rs._array(b, r + f["前期デフォルト兵種"])
                beginner = early[1]
                self.assertEqual(early[0], rc.COMMONER)
                self.assertEqual(self.jobs.tier_of(beginner), 1)
                self.assertEqual(receivers[bases[pid]].job, beginner)
                for k in rs._array(b, r + f["初期アイテム"]):
                    w = self.weapons.by_key.get(k)
                    if w is not None and w.kind < rc.WEAPON_KINDS and not w.signature():
                        self.assertGreaterEqual(self.jobs.by_key[beginner].apt[w.kind], 0, (pid, k))
            self.assertEqual(sum("route lords" in x for x in lines), 1)
        self.assertEqual(seen, {1, 2, 3})

    MAX_LEVEL = {1: 0, 2: 2, 3: 3, 4: 9, 5: 9}

    def check_level(self, key, stage, what):
        level = int(key.rpartition(rc.UPGRADE_MARK)[2]) if rc.UPGRADE_MARK in key else 0
        self.assertLessEqual(level, self.MAX_LEVEL[stage], (what, key, stage))
        if stage == rc.PROLOGUE and self.weapons.by_key[key].copies:
            self.assertGreater(level, 0, (what, key))   # the Prologue: a weapon that has copies is never plain

    def band(self, kind, ranks):
        return max(w.need[kind] for w in self.weapons.pool[kind] if w.wieldable(ranks))

    def can_wield(self, ranks):
        return any(w.wieldable(ranks) for k in range(rc.WEAPON_KINDS) for w in self.weapons.pool[k])

    def check_line(self, d, female):
        jobs = self.jobs
        self.assertEqual(len(d.boons) + len(d.banes), len(set(d.boons + d.banes)))
        self.assertNotIn(rc.SPECIAL, d.boons + d.banes)
        self.assertIn(len(d.boons), [n for n, _ in rc.BOON_COUNTS])
        self.assertIn(len(d.banes), [n for n, _ in rc.BANE_COUNTS])
        needed = {i for k in d.line.values() for i in rc.BOON_TYPES if jobs.by_key[k].least[i]}
        self.assertEqual(needed & set(d.banes), set(), d.line)       # no bane in a type the line needs
        for tier, k in d.line.items():
            j = jobs.by_key[k]
            self.assertTrue(jobs.drawable(k), k)
            self.assertEqual(j.tier, 3 if (k == rc.ELEPHANT and tier == rc.MASTER) else tier, (tier, k))
            if not female:
                self.assertNotEqual(j.sex, rc.FEMALE, k)
        # the top (Advanced class, Master, Divine) is one of the lines top_lines() lists (plan P1f)
        tops = {(a.key, m.key, x.key) for a, m, x in rc.top_lines(jobs, female)}
        self.assertIn((d.line[rc.ADVANCED], d.line[rc.MASTER], d.line[rc.DIVINE]), tops)
        for tier in (2, 1):
            up, down = jobs.by_key[d.line[tier + 1]], jobs.by_key[d.line[tier]]
            if up.key == down.key:
                continue
            linked = down.key == up.lower or down.upper == up.key
            self.assertTrue(linked or (not female and down.family == up.family), (up.key, down.key))

    def test_lines(self):
        for seed in range(150):
            for female in (False, True):
                self.check_line(rc.draw_character(seed, "Kai", self.jobs, female), female)
        # every drawable class but the Divine fallbacks comes up
        seen = set()
        for seed in range(3000):
            seen |= set(rc.draw_character(seed, "Kai", self.jobs, seed % 2 == 0).line.values())
        self.assertEqual({j.key for j in self.jobs.list if self.jobs.drawable(j.key)} - seen, set())

    def test_banes_off_the_line(self):
        # the owner's report (2026-12-01: a Ranger line with a Bow bane): Hong Hua's slot, seed 0, draws a Bow bane and the Elephant
        # Rider's line (the Charioteer needs bows): the bane moves to a type the line does not need
        d = rc.draw_character(0, "Kou", self.jobs, True)
        self.assertEqual([rc.class_name(d.line[t]) for t in range(1, 6)],
                         ["Soldier", "Charioteer", "Elephant Rider", "Elephant Rider", "The Trident"])
        self.assertNotIn(3, d.banes)
        self.assertEqual(len(d.banes), 1)

    def test_master_starters(self):
        # owner, 2026-12-17 (option B): Troy and Tahounia draw their Master first, by its boon pull alone: every Master comes up about
        # evenly for either look (before: Druid 2.5% .. Badhbh Cath 11.4% for a woman's look), the line still one top_lines() lists
        for ident in rc.MASTER_STARTERS:
            for female in (False, True):
                masters = {x[1].key for x in rc.top_lines(self.jobs, female)}
                count = {}
                n = 1500
                for seed in range(n):
                    d = rc.draw_character(seed, ident, self.jobs, female)
                    self.check_line(d, female)
                    count[d.line[rc.MASTER]] = count.get(d.line[rc.MASTER], 0) + 1
                self.assertEqual(set(count), masters, (ident, female))
                for k, c in count.items():
                    self.assertTrue(0.6 < c * len(masters) / n < 1.5, (ident, female, rc.class_name(k), c))

    def test_magic_only_items(self):
        # owner, 2026-12-17: a weapon a magic-only unit (Troubadour, Valkyrium) cannot use becomes a random usable item (equipment, a
        # consumable, rarely a class item; never a weapon, material or valuable); an enemy's drops always when it is a class item;
        # without the pool the weapon stays, as before
        from randomizer import items as ri
        pool = ri.ItemPool(self.item)
        usable = {k for c in (1, 2, 5) for g in pool.categories[c] for k in g}
        swapped = drops = enemy = given = 0
        maps = sorted(os.listdir(os.path.join(ROMFS, "GameData", "Dispos")))
        for seed in range(4):
            out, lines, recs = rc.apply_person(self.person, seed, self.jobs, self.weapons, False, pool)
            self.assertIn("items given to magic-only units", lines[-1])
            b = gb.GameDataBin(out)
            t = b.table(rc.T_PERSON)
            fi = t.field(rc.F_ITEMS).off
            for r in t.records():
                rec = recs.get(b.key(r))
                if rec is None:
                    continue
                j = self.jobs.by_key[rec.job]
                got = rs._array(b, r + fi)
                for k in got:
                    w = self.weapons.by_key.get(k)
                    if w is not None and w.kind < rc.WEAPON_KINDS and not w.signature():
                        self.assertGreaterEqual(j.apt[w.kind], 0, (seed, b.key(r), k))   # no weapon its class cannot use
                # A and B (owner, 2026-12-17): a magic-only recruit, or one keeping a special weapon, has an item from the draw
                if rc.best_weapon_kind(j) is None and not j.own and (rec.base and rec.ident in rc.class_idents(False) or any(
                        k in self.weapons.by_key and self.weapons.by_key[k].signature() for k in got)):
                    self.assertTrue(any(k in usable for k in got), (seed, b.key(r), got))
                    given += 1
            for name in maps:
                data = self.read("Dispos", name)
                new, counts = rc.apply_dispos(data, seed, recs, self.jobs, self.weapons, name, None, pool)
                swapped += counts[4]
                db = gb.GameDataBin(new)
                dt = db.table("配置")
                for r in dt.records():
                    x = db.record(dt, r)
                    rr = recs.get(x.get("個人"))
                    if rr is None or rc.best_weapon_kind(self.jobs.by_key[rr.job]) is not None or self.jobs.by_key[rr.job].own:
                        continue
                    for i, f in enumerate(rc.F_CARRY):
                        k = x.get(f)
                        w = self.weapons.by_key.get(k)
                        if w is not None and w.kind < rc.WEAPON_KINDS:
                            self.assertTrue(w.signature(), (seed, name, k))
                        elif k in usable and x.get("軍", 0) != rc.PLAYER_ARMY:
                            enemy += 1
                            drops += bool(x.get(rc.F_DROP[i]))
                            if k in pool.classes:
                                self.assertTrue(x.get(rc.F_DROP[i]), (seed, name, k))
        self.assertGreater(swapped, 0)
        self.assertGreater(given, 0)
        self.assertTrue(0 < drops < enemy, (drops, enemy))
        # without the pool: the weapon stays (the old behaviour; the runtime when the pool is not read)
        out, lines, _ = rc.apply_person(self.person, 0, self.jobs, self.weapons)
        self.assertIn(" 0 items given to magic-only units", lines[-1])
        for i in range(2000):
            k = pool.weighted(SplitMix64(i), rc.MAGIC_ONLY_WEIGHTS)
            self.assertIn(k, usable)

    def test_balance(self):
        # plan P1f (owner, 2026-12-10): over many characters the Advanced, Master and Divine classes come out about even; every
        # class of BALANCE is a drawable class of those tiers, its factor within 25..400 (1/4..4)
        jobs = self.jobs
        for k, f in rc.BALANCE.items():
            self.assertIn(jobs.by_key[k].tier, (rc.ADVANCED, rc.MASTER, rc.DIVINE), k)
            self.assertTrue(25 <= f <= 400, k)
        count = {t: {} for t in (rc.ADVANCED, rc.MASTER, rc.DIVINE)}
        n = 0
        for seed in range(30):
            for k, ident in enumerate(rc.class_idents(False)):
                line = rc.draw_character(seed, ident, jobs, (seed + k) % 5 < 2).line
                n += 1
                for t in count:
                    count[t][line[t]] = count[t].get(line[t], 0) + 1
        # the average distance of a class's share from an even one, in points (before the plan: Advanced 2.3, Divine 5.2)
        for t, c in count.items():
            classes = [j.key for j in jobs.list if jobs.drawable(j.key) and j.tier == t]
            total = sum(c.get(k, 0) for k in classes)
            off = sum(abs(100 * c.get(k, 0) / total - 100 / len(classes)) for k in classes) / len(classes)
            self.assertLess(off, 1.5, t)

    def test_growth_plans(self):
        # every drawn character's class plan follows its line; the shared plan and everything else stay
        growth = self.read("Growth.bin")
        draws, shared = rc.plan_draws(self.person, 5, self.jobs, False)
        self.assertEqual(shared, ["GLID_ザーコネ"])
        self.assertGreater(len(draws), 60)
        out, line = rc.apply_growth_plans(growth, draws, shared, self.jobs)
        self.assertIn("class plans: ", line)
        b0, b1 = gb.GameDataBin(growth), gb.GameDataBin(out)
        for t0, t1 in zip(b0.tables(), b1.tables()):
            rows0 = {g: [b0.record(t0, r) for r in rs] for g, rs in t0.groups}
            rows1 = {g: [b1.record(t1, r) for r in rs] for g, rs in t1.groups}
            if t0.name != rc.T_PLAN:
                self.assertEqual(rows0, rows1, t0.name)
                continue
            for g in rows0:
                for r0, r1 in zip(rows0[g], rows1[g]):
                    if g not in draws or r0["カテゴリ"] != rc.PLAN_CLASSES:
                        self.assertEqual(r0, r1, g)
                        continue
                    d = draws[g]
                    allowed = set(d.line.values()) | {self.jobs.by_key[k].twin for k in d.line.values()}
                    for c in map(str, range(1, 81)):
                        old, new = r0.get(c), r1.get(c)
                        if old is None or "JID_" + old == rc.COMMONER:
                            self.assertEqual(old, new, (g, c))
                        else:
                            self.assertIn("JID_" + new, allowed, (g, c, old, new))
        # Hong Hua's plan (Curse Mage at 5, Shaman at 20, Vates at 35) becomes her line's classes of those tiers
        d = draws["GLID_コウカ"]
        row = next(b1.record(t, r) for t in b1.tables() if t.name == rc.T_PLAN for g, rs in t.groups if g == "GLID_コウカ"
                   for r in rs if b1.record(t, r)["カテゴリ"] == 0)
        self.assertEqual(["JID_" + row[c] for c in ("5", "20", "35")], [d.line[1], d.line[2], d.line[3]])

    @staticmethod
    def records(data):
        b = gb.GameDataBin(data)
        t = b.table("個人")
        return b, t, {b.key(r): r for r in t.records()}

    def check(self, seed, kasumi, units):
        person = self.person
        look = None
        if units:
            look = ru.draw_kasumi(seed, False) if kasumi else None
            p = ru.Person(person)
            mapping, _ = ru.make_mapping(p, seed, ru.POOL, {}, ru.kasumi_character(look) if look else None)
            person, _, _ = ru.apply(person, mapping)
        out, lines, recs = rc.apply_person(person, seed, self.jobs, self.weapons, kasumi)
        self.assertEqual(ge.Editor(out).build(), out)
        b0, t0, r0 = self.records(person)
        b1, t1, r1 = self.records(out)
        self.assertEqual(list(r0), list(r1))
        idents = rc.class_idents(kasumi)
        keys = idents + rc.boss_keys()
        draws = {}
        f_ident, f_gender = t0.field("識別子").off, t0.field("性別").off
        for ident in keys:
            if ident in rc.BOSS_RECORDS:
                base = r0[ident]                         # a boss with no identifier: its own record
            else:
                base = next((r for r in t0.records() if b0.string(r + f_ident) == ident and b0.ptr(r + t0.field("アセットフラグ").off)
                             is not None and b0.ptr(r + t0.field("アセット流用").off) is None), None)
            if base is not None:
                draws[ident] = rc.draw_character(seed, ident, self.jobs, b0.d[H + base + f_gender] == rc.FEMALE)
                self.check_line(draws[ident], b0.d[H + base + f_gender] == rc.FEMALE)
                if ident == rc.ESHMEL:
                    self.assertTrue(all(self.jobs.by_key[k].sex != rc.FEMALE for k in draws[ident].line.values()))
        rank_f = [rc.typed_field(t1, n, "u8").off for n in rc.PERSON_RANKS]
        apt_f = [rc.typed_field(t1, n, "s8").off for n in rc.TYPES]
        reclassed = 0
        for key, r in r1.items():
            x0, x1 = b0.record(t0, r0[key]), b1.record(t1, r)
            ident = x0.get("識別子") or (key if key in rc.BOSS_RECORDS else None)
            old = x0.get("兵種")
            if ident not in keys or self.jobs.tier_of(old) is None:
                self.assertEqual(x0, x1, key)          # other characters, dragons, records with no class: as they were
                continue
            d = draws[ident]
            new = x1["兵種"]
            if ident in rc.EXAM_LORDS and old == rc.COMMONER and recs[key].base:
                self.assertEqual(new, rc.COMMONER, key)    # a route lord waits for its exam; the rest follows the drawn class
                self.assertIn(x1["身分"], (1, 2, 3), key)
                new = d.reclass(self.jobs, old)
            self.assertEqual(new, d.reclass(self.jobs, old), key)
            if ident not in idents:                    # a boss outside the pool keeps its tier (the Elephant Rider stands for a Master)
                self.assertTrue(self.jobs.tier_of(new) == self.jobs.tier_of(old) or new == rc.ELEPHANT, (key, old, new))
            reclassed += 1
            least = self.jobs.by_key[new].least
            ranks = [b1.d[H + r + o] for o in rank_f]
            want = [max(b0.d[H + r0[key] + o], least[i]) for i, o in enumerate(rank_f)]
            nj = self.jobs.by_key[new]
            best = rc.best_weapon_kind(nj)
            if best is not None and not any(want[k] and nj.apt[k] >= 0 for k in range(rc.WEAPON_KINDS)):
                want[best] = rc.E_RANK              # no rank in a type its class can use: E in the class's best type
            self.assertEqual(ranks, want, key)
            for i, o in enumerate(apt_f):
                v = b1.d[H + r + o]
                if i == rc.SPECIAL:
                    self.assertEqual(v, b0.d[H + r0[key] + o], key)
                else:
                    self.assertEqual(v - 256 if v > 127 else v, d.aptitude(i), key)
            self.assertEqual(recs[key].job, new)
            items0, items1 = x0.get("初期アイテム", []), x1.get("初期アイテム", [])
            for k in items0:
                w = self.weapons.by_key.get(k)
                if w is not None and w.signature():
                    self.assertIn(k, items1, key)      # a signature weapon stays
            weapons = [self.weapons.by_key[k] for k in items1 if rc.is_weapon(k, self.weapons, self.jobs)]
            self.assertFalse(any(w.variant() and w.key not in items0 for w in weapons), key)   # starting items: no story variant
            nj = self.jobs.by_key[new]
            # every unit can attack: a weapon type its class can use with a rank, or (magic-only classes) a forced attack spell
            best = rc.best_weapon_kind(nj)
            if best is not None:
                self.assertTrue(any(ranks[k] and nj.apt[k] >= 0 for k in range(rc.WEAPON_KINDS)), key)
            elif not nj.own:
                self.assertTrue(rc.has_attack_spell(x1.get("強制魔法", [])), key)
            for w in weapons:
                # a magic-only class keeps what it carried (it attacks with its forced spell)
                self.assertTrue(w.signature() or w.usable(nj, ranks) or w.key in self.jobs.own_weapons or
                                (best is None and w.key in items0), (key, w.key))
                if not w.signature() and w.key not in self.jobs.own_weapons and w.wieldable(ranks) and items1 != items0:
                    self.assertEqual(w.need[w.kind], self.band(w.kind, ranks), (key, w.key))   # the unit's own level
                    self.check_level(w.key, rc.weapon_stage(key, rc.record_stage(key, ident, recs[key].base)), key)
            if any(self.weapons.by_key[k].signature() for k in items0 if k in self.weapons.by_key) and best is not None:
                self.assertGreaterEqual(len(weapons), 2, key)        # the special weapon and a random one
            if recs[key].base and best is not None and not nj.own:
                self.assertTrue(any(w.usable(nj, ranks) for w in weapons), key)   # a recruit can always attack
        self.assertGreater(reclassed, 400)
        # the maps: bosses wield what they carry, drops stay, mounts fit
        n_drops = n_maps = 0
        root = os.path.join(ROMFS, "GameData", "Dispos")
        for name in sorted(os.listdir(root)):
            with open(os.path.join(root, name), "rb") as fh:
                data = fh.read()
            new, counts = rc.apply_dispos(data, seed, recs, self.jobs, self.weapons, name)
            if not any(counts):
                self.assertEqual(new, data)
                continue
            n_maps += 1
            n_drops += counts[1]
            self.assertEqual(ge.Editor(new).build(), new)
            b, bn = gb.GameDataBin(data), gb.GameDataBin(new)
            t, tn = b.table("配置"), bn.table("配置")
            for r, rn in zip(t.records(), tn.records()):
                pid = b.value(r, t.field("個人"))
                x, xn = b.record(t, r), bn.record(tn, rn)
                rec = recs.get(pid)
                if rec is None or (x.get("軍") == rc.PLAYER_ARMY and rec.base):
                    self.assertEqual(x, xn)
                    continue
                for c, d in zip(rc.F_CARRY, rc.F_DROP):
                    k0, k1 = x.get(c), xn.get(c)
                    if rc.is_weapon(k0, self.weapons, self.jobs) and x.get(d):
                        self.assertEqual(xn.get(d), 1)  # a dropped weapon's slot still drops
                    if k1 != k0 and k1 in self.weapons.by_key and self.weapons.by_key[k1].variant():
                        # a story variant: an enemy's, and one that drops nothing
                        self.assertNotEqual(x.get("軍"), rc.PLAYER_ARMY, (name, pid))
                        self.assertFalse(any(xn.get(dd) for dd in rc.F_DROP), (name, pid))
                    if rc.is_weapon(k1, self.weapons, self.jobs):
                        w = self.weapons.by_key[k1]
                        if k1 != k0 and not w.signature() and k1 not in self.jobs.own_weapons:
                            self.assertEqual(w.need[w.kind], self.band(w.kind, rec.ranks), (name, pid, k1))
                            self.check_level(k1, rc.weapon_stage(pid, rc.map_stage(name)), (name, pid))
                        # a unit that can wield no weapon at all (a mage) keeps what it carried: it attacks with spells
                        none = not any(v.usable(self.jobs.by_key[rec.job], rec.ranks) for k in range(rc.WEAPON_KINDS)
                                       for v in self.weapons.pool[k])
                        self.assertTrue(w.signature() or w.usable(self.jobs.by_key[rec.job], rec.ranks) or (none and k1 == k0),
                                        (name, pid, k1))
                    elif k0 != k1:
                        self.assertFalse(rc.is_weapon(k0, self.weapons, self.jobs) and k1 is None)
                mount = xn.get("乗り物")
                if mount:
                    self.assertEqual(self.jobs.ride_kind.get(mount), self.jobs.mount_kind(rec.job))
        self.assertGreater(n_maps, 50)
        return lines

    def test_vanilla(self):
        self.check(777, False, False)

    def test_story_variant_enemies_only(self):
        # Ugo's Bow with range 20 (owner, 2026-12-06): enemies that drop nothing still draw it; check() tests nobody else does
        hits = 0
        root = os.path.join(ROMFS, "GameData", "Dispos")
        maps = {}
        for name in sorted(os.listdir(root)):
            with open(os.path.join(root, name), "rb") as fh:
                maps[name] = fh.read()
        for seed in range(6):
            _, _, recs = rc.apply_person(self.person, seed, self.jobs, self.weapons)
            for name, data in maps.items():
                new, _ = rc.apply_dispos(data, seed, recs, self.jobs, self.weapons, name)
                if new == data:
                    continue
                b, bn = gb.GameDataBin(data), gb.GameDataBin(new)
                t, tn = b.table("配置"), bn.table("配置")
                for r, rn in zip(t.records(), tn.records()):
                    x, xn = b.record(t, r), bn.record(tn, rn)
                    hits += sum(1 for c in rc.F_CARRY if xn.get(c) != x.get(c) and xn.get(c) in self.weapons.by_key
                                and self.weapons.by_key[xn[c]].variant())
        self.assertGreater(hits, 0)

    def test_room_for_2x2(self):
        # the Prologue's fixed deploy slots (owner, 2026-12-06): a slot whose unit will have a 2x2 class becomes a 2x2 slot (サイズ 2), and
        # moves where that unit would have no room; nothing changes otherwise
        self.assertEqual(self.jobs.by_key[rc.ELEPHANT].size, rc.LARGE)
        self.assertTrue(all(j.size < rc.LARGE for j in self.jobs.list if self.jobs.drawable(j.key) and j.key != rc.ELEPHANT))
        self.assertTrue(all(m in rc.ROOM_MAPS for m, *_ in rc.ROOM_MOVES))

        def slots(name, recs):
            with open(os.path.join(ROMFS, "GameData", "Dispos", name + ".bin"), "rb") as fh:
                data = fh.read()
            new, counts = rc.apply_dispos(data, 1, recs, self.jobs, self.weapons, name + ".bin")
            b = gb.GameDataBin(new)
            t = b.table("配置")
            return sorted(((x.get("個人") or "", x.get("配置X"), x.get("配置Z"), x.get("サイズ")) for x in (b.record(t, r) for r in t.records())
                           if x.get("軍", 0) == rc.PLAYER_ARMY)), counts[3]

        def record(job):
            r = rc.Record()
            r.ident, r.job, r.ranks, r.boons, r.base = "x", job, [0] * len(rc.PERSON_RANKS), [], True
            return r
        small, large = record("JID_兵士"), record(rc.ELEPHANT)
        esh, kou, tro = "PID_イシュマール", "PID_コウカ", "PID_トロイア"
        for who in (tro, kou):    # either of the open slots' units: both open slots 2x2, the one beside Eshmel moved
            self.assertEqual(slots("SC00_05", {who: large, esh: small}), ([("", 10, 29, 2), ("", 14, 29, 2), (esh, 12, 29, 0)], 2))
        self.assertEqual(slots("SC00_05", {tro: small, kou: small, esh: large}), ([("", 11, 29, 0), ("", 14, 29, 0), (esh, 12, 29, 2)], 1))
        self.assertEqual(slots("SC00_05", {tro: small, kou: small, esh: small}), ([("", 11, 29, 0), ("", 14, 29, 0), (esh, 12, 29, 0)], 0))
        self.assertEqual(slots("SC00_04", {esh: large, kou: small}), ([(esh, 15, 20, 2), (kou, 15, 22, 0)], 2))
        self.assertEqual(slots("SC00_04", {esh: small, kou: large}), ([(esh, 15, 20, 0), (kou, 15, 21, 2)], 1))
        self.assertEqual(slots("SC00_04", {esh: large, kou: large}), ([(esh, 15, 20, 2), (kou, 15, 22, 2)], 2))
        # every 2x2 slot has room beside the others: its tile and those at +x and +z hold no other unit's tile (a 2x2's own four)
        for name, recs in (("SC00_05", {tro: large, kou: large, esh: large}), ("SC00_04", {esh: large, kou: large})):
            got, _ = slots(name, recs)
            cover = [{(x + dx, z + dz) for dx in range(size or 1) for dz in range(size or 1)} for _, x, z, size in got]
            for i, c in enumerate(cover):
                for j, o in enumerate(cover):
                    if i != j:
                        self.assertFalse(c & o, (name, got[i], got[j]))

    def test_flame_lords_plain(self):
        # Prologue Ch. 2 (owner, 2026-12-06): the Flame Lords keep their own weapon and draw a plain one beside it, never a forged copy
        b0, t0, r0 = self.records(self.person)
        with open(os.path.join(ROMFS, "GameData", "Dispos", "SC00_05.bin"), "rb") as fh:
            data = fh.read()
        n_drawn = 0
        for seed in range(40):
            _, _, recs = rc.apply_person(self.person, seed, self.jobs, self.weapons)
            new, _ = rc.apply_dispos(data, seed, recs, self.jobs, self.weapons, "SC00_05.bin")
            b = gb.GameDataBin(new)
            t = b.table("配置")
            lords = 0
            for r in t.records():
                x = b.record(t, r)
                if x.get("個人") not in rc.PLAIN_WEAPON_RECORDS:
                    continue
                lords += 1
                drawn = [x.get(c) for c in rc.F_CARRY if rc.is_weapon(x.get(c), self.weapons, self.jobs)
                         and not self.weapons.by_key[x[c]].signature()]
                n_drawn += len(drawn)            # none for a magic-only class: it attacks with its forced spell
                for k in drawn:
                    self.assertNotIn(rc.UPGRADE_MARK, k, (seed, x["個人"]))
            self.assertEqual(lords, 4)
        self.assertGreater(n_drawn, 80)

    def test_bosses_outside_the_pool(self):
        # the named bosses outside the pool (owner, 2026-12-05): a draw each, logged; one line across a boss's records, each record
        # keeping its tier; the Dietrich route duelists and the other bosses stay as they were
        b0, t0, r0 = self.records(self.person)
        seen = {}
        for seed in range(30):
            out, lines, recs = rc.apply_person(self.person, seed, self.jobs, self.weapons)
            self.assertIn(": 114 characters, 10 bosses outside the pool", lines[0])
            for k in rc.boss_keys():
                self.assertEqual(sum(x.startswith("randomizer: classes:   %s: " % k) for x in lines), 1, k)
            b1, t1, r1 = self.records(out)
            for key, r in r0.items():
                x0 = b0.record(t0, r)
                if key.startswith("PID_DB_0") or x0.get("識別子") is None and key not in rc.BOSS_RECORDS:
                    self.assertEqual(x0, b1.record(t1, r1[key]), key)
                    continue
                if (x0.get("識別子") in rc.BOSS_IDENTS or key in rc.BOSS_RECORDS) and x0.get("兵種"):
                    self.assertIn(key, recs)
                    self.assertFalse(recs[key].base, key)
                    seen.setdefault(key, set()).add(b1.record(t1, r1[key])["兵種"])
        # every boss record with a class (check() tests that a boss's records follow its one line) lands on several classes
        self.assertEqual(len(seen), 14)
        self.assertTrue(all(len(v) > 3 for v in seen.values()), seen)

    def test_units_and_kasumi(self):
        self.check(42, True, True)

    def test_magic_only_classes(self):
        # seeds until some record lands on a class that can use no weapon type (Troubadour, Valkyrium)
        for seed in range(1, 40):
            lines = self.check(seed, False, False)
            if not lines[-1].split("drawn, ")[1].startswith("0 attack"):
                return
        self.fail("no magic-only class in 39 seeds")

    def test_story_stages(self):
        root = os.path.join(ROMFS, "GameData")
        maps, recruits = rc.story_stages(lambda n: open(os.path.join(root, n), "rb").read(),
                                         sorted(os.listdir(os.path.join(root, "Dispos"))), rc.class_idents(True))
        self.assertEqual({m: st for st, ms in rc.MAP_STAGES.items() for m in ms}, maps)
        self.assertEqual({i: st for i, st in recruits.items() if st != 1},
                         {i: st for st, ids in rc.RECRUIT_STAGES.items() for i in ids})

    def test_job(self):
        out, lines = rc.apply_job(self.job)
        self.assertEqual(ge.Editor(out).build(), out)
        b0, b1 = gb.GameDataBin(self.job), gb.GameDataBin(out)
        t0, t1 = b0.table("兵種"), b1.table("兵種")
        for r0, r1 in zip(t0.records(), t1.records()):
            x0, x1 = b0.record(t0, r0), b1.record(t1, r1)
            self.assertNotIn("CC禁止キャラ", x1)
            x0.pop("CC禁止キャラ", None)
            self.assertEqual(x0, x1)

    def test_new_spell_lists_only(self):
        # with randomize_spells off, the classes add only the new lists: every vanilla list stays as it is
        growth = self.read("Growth.bin")
        out, lines = rs.apply_growth(growth, 5, "shuffle", False, new_only=True)
        b0, b1 = gb.GameDataBin(growth), gb.GameDataBin(out)
        g0 = dict(b0.table("技能習得").groups)
        g1 = dict(b1.table("技能習得").groups)
        self.assertEqual(set(g1) - set(g0), {rs.new_list_name(i) for i in rs.NEW_LIST_IDENTS})
        t0, t1 = b0.table("技能習得"), b1.table("技能習得")
        for name, recs in g0.items():
            self.assertEqual([b0.record(t0, r) for r in recs], [b1.record(t1, r) for r in g1[name]])
        person, _ = rs.apply_person(self.person, 5, False, new_only=True)
        _, t, r0 = self.records(self.person)
        bp, tp, r1 = self.records(person)
        b0p = gb.GameDataBin(self.person)
        for key, r in r1.items():
            x0, x1 = b0p.record(t, r0[key]), bp.record(tp, r)
            if x0.get("識別子") not in rs.NEW_LIST_IDENTS:
                self.assertEqual(x0, x1, key)


if __name__ == "__main__":
    unittest.main()
