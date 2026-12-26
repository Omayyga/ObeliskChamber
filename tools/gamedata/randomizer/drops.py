"""Enemy drops ([rand] randomize_enemydrops): the story maps' enemies, Dispos/*.bin.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_drops.cpp.

Each enemy draws one of three: its weapon drops, it gets a random item that drops, or nothing. Named characters have higher odds.
A lord's own weapon or a story variant never drops; an item is given instead.
The vanilla drops stay, and randomize_classes comes first: an enemy it gave a drop gets nothing here.
A drop is a mark (落下１ .. 落下５ [drop 1-5]) beside the item in that slot.
"""
import gamedata_bin
import gamedata_edit

from .common import F_CARRY, F_CLASS, F_IDENT, F_PERSON, T_PERSON, T_PLACE, SplitMix64, fnv1a64
from .classes import BOSS_RECORDS, F_ARMY, F_DROP, F_PLACE_X, F_PLACE_Z, WEAPON_KINDS

DROPS_SALT = 0x44524F5053   # "DROPS"
RATE_BASE = 10000
BOSS_ODDS = (1000, 1000)   # 10 % the weapon, 10 % an item
GENERIC_ODDS = (25, 25)   # 0.25 % each
# >> per mille: weapons, equipment, consumables, materials, valuables, class items <<
DROP_WEIGHTS = (300, 300, 300, 0, 94, 6)

ENEMY_ARMY = 1
TUTORIAL_MAPS = ("SC00_00", "SC00_01", "SC00_02", "SC00_03")   # left out
STORY_PREFIX = "SC"
DISPLAY_SUFFIX = "_Display"
LORD_FLAG = 0x4000   # a lord's own weapon
# >> named, but with no identifier <<
NAMED_RECORDS = list(BOSS_RECORDS) + ["PID_SC12_08_ハンニバル"]   # [Hannibal]
H = gamedata_bin.HEADER


def map_stem(name):
    """SC30_06_Display.bin -> SC30_06."""
    stem = name[:-4] if name.endswith(".bin") else name
    return stem[:-len(DISPLAY_SUFFIX)] if stem.endswith(DISPLAY_SUFFIX) else stem


def in_scope(name):
    """The story maps and their _Display copies, but the tutorial battles."""
    stem = map_stem(name)
    return stem.startswith(STORY_PREFIX) and stem not in TUTORIAL_MAPS


class People:
    """Who is named, and each record's class."""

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
    """0 nothing, 1 its weapon drops, 2 an item is given."""
    weapon, item = BOSS_ODDS if named else GENERIC_ODDS
    n = rng.next() % RATE_BASE
    return 1 if n < weapon else 2 if n < weapon + item else 0


def fighting_slot(items, job, jobs, weapons):
    """The first weapon its class can use, or None."""
    j = jobs.by_key.get(job) if job else None
    if j is None:
        return None
    for i, k in enumerate(items):
        w = weapons.by_key.get(k) if k else None
        if w is not None and w.kind < WEAPON_KINDS and j.apt[w.kind] >= 0:
            return i
    return None


def never_drops(key, weapons):
    """A lord's own weapon, or a story variant."""
    w = weapons.by_key[key]
    return bool(w.flags & LORD_FLAG) or w.variant()


def apply_dispos(data, vanilla, seed, name, people, jobs, weapons, pool, records=None):
    """Returns (bytes, (weapons now dropping, items given)).
    vanilla: the map as the game has it; records: the classes' draws, when randomize_classes is on."""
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
            continue   # the classes gave it a drop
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
