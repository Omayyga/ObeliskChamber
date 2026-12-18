# SPDX-License-Identifier: GPL-3.0-or-later
"""Enemy drops ([fefw] randomize_enemydrops): the story maps' enemies (GameData/Dispos/*.bin). The runtime:
runtime/games/ObeliskChamber/randomizer/randomizer_drops.cpp.

How a drop is stored. A map's placement (配置) carries up to five items (アイテム１-５), each with a drop mark (落下１-５, a b32): 1 and
the unit drops that item when beaten (every vanilla mark is 1; there is no chance value). Person.bin's own drop lists (落下アイテム,
落下アイテム3部: Magic Echo Stones, Bullion, subquest items) and its random meat and pearl rolls (抽選落下) are left as they are.

What changes (owner, 2026-12-18, docs/randomizer/HANDOFF.md "### Guaranteed enemy drops: findings"):
  - the story chapter maps only (IN_SCOPE: every SC* map, the Prologue, Parts 1-3 and the nine side stories, with their _Display
    copies) but the opening tutorial battles (TUTORIAL_MAPS); not the skirmishes, clashes, duels or trials;
  - every enemy (army ENEMY_ARMY) draws one of three outcomes: (1) the weapon it fights with drops, at whatever upgrade it has; (2) it
    gets a random item that drops; (3) nothing. Bosses (any named character: a record with an identifier, the named bosses with none,
    NAMED_RECORDS) by BOSS_ODDS, the generic enemies by GENERIC_ODDS (per RATE_BASE);
  - the weapon it fights with: its first sword, lance, axe, bow or gauntlets of a type its class can use (aptitude >= 0; its class is
    the classes' draw when randomize_classes reclassed it, else Person.bin's). None (a monster, a mage): outcome 1 gives nothing. A
    lord's own weapon (flag LORD_FLAG) or a story variant (Ugo's Bow with range 20) never drops: outcome 1 gives the item instead. A
    weapon that drops already keeps its mark (nothing new);
  - the random item: the item pool's weighted draw by DROP_WEIGHTS (no materials, so no gifts; plain weapons, equipment,
    consumables, valuables, class items rare), in its first empty slot with the mark; five full slots: nothing;
  - the vanilla drops stay as they are (an enemy may end up dropping two things). With randomize_classes on, its own drop rules come
    first (the 1-in-20 weapon drop, the magic-only units' items): an enemy it gave a drop (a mark set that the vanilla map does not
    have) draws, but gets nothing from this step.
One generator per placement ("drops|<map>|<PID>|<x>,<z>|<n>": the map's name without _Display, so a copy's same placement draws the
same; n counts the same PID on the same tile before it), so one enemy's draw never moves another's, and it does not depend on the
other options.
"""
import gamedata_bin
import gamedata_edit

from .common import SplitMix64, fnv1a64
from .classes import (BOSS_RECORDS, F_ARMY, F_CARRY, F_DROP, F_PERSON, F_PLACE_X, F_PLACE_Z, T_PLACE, WEAPON_KINDS, Jobs, Weapons)

DROPS_SALT = 0x44524F5053                  # "DROPS"
RATE_BASE = 10000
BOSS_ODDS = (1000, 1000)                   # out of RATE_BASE: the weapon drops, an item is given (owner: 10 % and 10 %, 80 % nothing)
GENERIC_ODDS = (25, 25)                    # the generic enemies (owner: 0.25 % and 0.25 %)
# The item: items.ItemPool.weighted's per mille for weapons, equipment, consumables, materials, valuables, class items (owner,
# 2026-12-18: weapons, equipment and consumables 30 % each, valuables 9.4 %, class items 0.6 %; no materials or gifts)
DROP_WEIGHTS = (300, 300, 300, 0, 94, 6)
ENEMY_ARMY = 1
TUTORIAL_MAPS = ("SC00_00", "SC00_01", "SC00_02", "SC00_03")
STORY_PREFIX = "SC"
DISPLAY_SUFFIX = "_Display"
LORD_FLAG = 0x4000                         # Item.bin フラグ: a lord's own weapon
# The named characters with no identifier: the one-off named bosses (classes.BOSS_RECORDS) and Hannibal's Trial's record
NAMED_RECORDS = list(BOSS_RECORDS) + ["PID_SC12_08_ハンニバル"]
T_PERSON, F_IDENT, F_CLASS = "個人", "識別子", "兵種"
H = gamedata_bin.HEADER


def map_stem(name):
    """A map's name without .bin and _Display (SC30_06_Display.bin -> SC30_06)."""
    stem = name[:-4] if name.endswith(".bin") else name
    return stem[:-len(DISPLAY_SUFFIX)] if stem.endswith(DISPLAY_SUFFIX) else stem


def in_scope(name):
    """A story chapter map (or its _Display copy), but the opening tutorial battles."""
    stem = map_stem(name)
    return stem.startswith(STORY_PREFIX) and stem not in TUTORIAL_MAPS


class People:
    """What the drops need from the vanilla Person.bin: the named characters' PIDs (`named`) and each record's class (`job`)."""

    def __init__(self, data):
        b = gamedata_bin.GameDataBin(bytes(data))
        t = b.table(T_PERSON)
        fi, fc = t.field(F_IDENT).off, t.field(F_CLASS).off
        self.named, self.job = set(NAMED_RECORDS), {}
        for r in t.records():
            pid = b.key(r)
            if b.string(r + fi):
                self.named.add(pid)
            self.job[pid] = b.string(r + fc)


def drop_rng(seed, key):
    return SplitMix64(seed ^ DROPS_SALT ^ fnv1a64(("drops|%s" % key).encode()))


def outcome(rng, named):
    """0 nothing, 1 the weapon drops, 2 an item is given (BOSS_ODDS or GENERIC_ODDS)."""
    weapon, item = BOSS_ODDS if named else GENERIC_ODDS
    n = rng.next() % RATE_BASE
    return 1 if n < weapon else 2 if n < weapon + item else 0


def fighting_slot(items, job, jobs, weapons):
    """The slot of the weapon a unit of class `job` fights with: its first sword, lance, axe, bow or gauntlets of a type the class can
    use, or None."""
    j = jobs.by_key.get(job) if job else None
    if j is None:
        return None
    for i, k in enumerate(items):
        w = weapons.by_key.get(k) if k else None
        if w is not None and w.kind < WEAPON_KINDS and j.apt[w.kind] >= 0:
            return i
    return None


def never_drops(key, weapons):
    """A lord's own weapon or a story variant (classes.VARIANT_MARK: for enemies only)."""
    w = weapons.by_key[key]
    return bool(w.flags & LORD_FLAG) or w.variant()


def apply_dispos(data, vanilla, seed, name, people, jobs, weapons, pool, records=None):
    """A map (`data`, after the spells' and the classes' edits; `vanilla`: the map as the game has it; `name`: its file name) with its
    enemies' drops drawn (see the module's rules). records: the classes' {PID: Record} (randomize_classes on), whose class wins over
    Person.bin's. Returns (bytes, (weapons now dropping, items given))."""
    none = (bytes(data), (0, 0))
    if not in_scope(name):
        return none
    b, v = gamedata_bin.parse(bytes(data)), gamedata_bin.parse(bytes(vanilla))
    if b is None or v is None:
        return none
    t = next((x for x in b.tables() if x.name == T_PLACE), None)
    tv = next((x for x in v.tables() if x.name == T_PLACE), None)
    if t is None or tv is None:
        return none
    try:
        f_person, f_army, f_x, f_z = (t.field(n).off for n in (F_PERSON, F_ARMY, F_PLACE_X, F_PLACE_Z))
        f_items = [t.field(n).off for n in F_CARRY]
        f_drops = [t.field(n).off for n in F_DROP]
        fv_drops = [tv.field(n).off for n in F_DROP]
    except KeyError:
        return none
    recs, vrecs = list(t.records()), list(tv.records())
    if len(vrecs) != len(recs):
        vrecs = [None] * len(recs)
    stem = map_stem(name)
    seen = {}
    e = gamedata_edit.Editor(bytes(data))
    n_weapons = n_items = 0
    for rec, vrec in zip(recs, vrecs):
        if b.d[H + rec + f_army] != ENEMY_ARMY:
            continue
        pid = b.string(rec + f_person) or ""
        at = (pid, b.d[H + rec + f_x], b.d[H + rec + f_z])
        n = seen.get(at, 0)
        seen[at] = n + 1
        rng = drop_rng(seed, "%s|%s|%d,%d|%d" % (stem, pid, at[1], at[2], n))
        got = outcome(rng, pid in people.named)
        drops = [b.u32(rec + o) for o in f_drops]
        if vrec is not None and any(d and not v.u32(vrec + o) for d, o in zip(drops, fv_drops)):
            continue    # randomize_classes gave it a drop: its rules come first
        items = [b.string(rec + o) for o in f_items]
        if got == 1:
            job = records[pid].job if records and pid in records else people.job.get(pid)
            slot = fighting_slot(items, job, jobs, weapons)
            if slot is None:
                continue
            if never_drops(items[slot], weapons):
                got = 2
            elif not drops[slot]:
                e.u32(rec + f_drops[slot], 1)
                n_weapons += 1
        if got == 2 and None in items:
            slot = items.index(None)
            e.set_ptr(rec + f_items[slot], pool.weighted(rng, DROP_WEIGHTS))
            e.u32(rec + f_drops[slot], 1)
            n_items += 1
    if not (n_weapons or n_items):
        return none
    return e.build(), (n_weapons, n_items)


def dispos_line(rel, counts, out):
    return "randomizer: %s: enemy drops: %d weapons dropping, %d items given (fnv1a64 %016x)" % ((rel,) + tuple(counts) + (fnv1a64(out),))
