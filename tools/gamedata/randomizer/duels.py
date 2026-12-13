# SPDX-License-Identifier: GPL-3.0-or-later
"""The Dietrich-route duels ([fefw] randomize_duels): Person.bin, Skill.bin, the duel maps (Dispos/DB_01-09.bin) and
Msg/<language>/SubQuest.msbt. The runtime: runtime/games/ObeliskChamber/randomizer/randomizer_duels.cpp.

How a duel works. Dietrich's route has nine challenge letters (Subquest.bin SQID_ディートリヒ篇_挑戦状1-9). Each duelist is one Person.bin
record (DUELS: PID_DB_0N_ツワモノ), both the NPC in the dungeon (HubDispos キャラDIT_A1) and the enemy of its map (Dispos/DB_0N.bin,
Dietrich's slot alone against it). It fights with its hidden art's enemy copy (強制戦技 SID_秘伝・X[敵]) and teaches the player version
(Subquest 習得スキル SID_秘伝・X): a level-0 row of Dietrich's list (LID_ディートリヒ and its enemy copy) that a usage flag holds back
(Skill.bin 必要フラグ 使用許可_秘伝・…, which the game turns on with the reward: it follows the art, not the duel). Only its first line
(SubQuest.msbt MID_LGV_SQID_DIT_ChallengeN_m01_001) names it, as a generic NPC (a display name, no speaker: no portrait).

What changes (owner, docs/randomizer/HANDOFF.md "### Duels: PLAN"):
  - each duel teaches an art drawn for it, nine different (draw_arts): with randomize_arts on, any art of the arts step's catalogue
    (arts.CATALOGUE) or a hidden art, and the catalogue arts drawn are taught nowhere else (arts.py leaves them out: avoid_arts); with
    it off, the nine hidden arts shuffled among the duels (the learn lists stay vanilla, so nothing is taught twice).
  - the duel's own hidden-art records keep their keys, so the reward, the flag and Dietrich's rows stay as they are, and take the drawn
    art's content from vanilla Skill.bin (apply_skill): the player version (but its flag and teaching cost, KEEP_FIELDS; its upgrade
    link only when the drawn art has an upgrade), its ＋ (from the drawn art's ＋) and its enemy copy (from the drawn art's enemy
    version: a catalogue art itself, a hidden art its [敵]).
  - the duelist wears a pool character drawn for it, nine different (draw_looks), never the look in Dietrich's slot; the second
    Eshmel may be one. With randomize_units off, the characters that have no living look or no name then (NO_UNITS_OUT) are left out.
    Person.bin: 名前, アセットフラグ and 性別 of the record; its talk line names its record as the speaker, so it shows the drawn
    character's portrait and name (apply_msbt).
  - its class: one of the duelist's vanilla tier that wields the art's weapon (aptitude >= 0; a class locked to women only for a
    woman's look), drawn at random; its ranks: the class's least, and RANK in the art's weapon and in the class's movement type.
  - its weapon (Person.bin 初期アイテム and the map's placement): a plain weapon of the art's type that its ranks can wield (as the
    classes step's: a hybrid weapon needs its other type too) at the vanilla weapon's rank band (the nearest band when none; a
    throwing weapon for THROW_ARTS), at the vanilla weapon's upgrade level (its highest copy at or below).
    The accessory stays.
  - level, stat adjustments, AI, rewards, titles and texts stay.
"""
import struct

import gamedata_bin
import gamedata_edit

from .common import SplitMix64, fnv1a64
from . import arts as ra, classes as rc
from .spells import _array, write_arrays
from .units import KASUMI_IDENT, POOL

SWORD, LANCE, AXE, BOW, GAUNTLETS = range(5)
# The duels in order: (record, map, its hidden art without SID_秘伝・, the art's weapon, the art's English name)
DUELS = [("PID_DB_01_ツワモノ", "DB_01", "血牙", AXE, "Hidden Soulrend"),
         ("PID_DB_02_ツワモノ", "DB_02", "燕落とし", SWORD, "Hidden Birdbane"),
         ("PID_DB_03_ツワモノ", "DB_03", "流水", SWORD, "Hidden Flowform"),
         ("PID_DB_04_ツワモノ", "DB_04", "巨撃割り", SWORD, "Hidden Giantsbane"),
         ("PID_DB_05_ツワモノ", "DB_05", "不動貫槍", LANCE, "Hidden Windpierce"),
         ("PID_DB_06_ツワモノ", "DB_06", "必殺砕き", SWORD, "Hidden Twinblade"),
         ("PID_DB_07_ツワモノ", "DB_07", "遠雷", BOW, "Hidden Truesnipe"),
         ("PID_DB_08_ツワモノ", "DB_08", "破邪鉄拳", GAUNTLETS, "Hidden Evilbreak"),
         ("PID_DB_09_ツワモノ", "DB_09", "絶刃", SWORD, "Hidden Bladerule")]
HIDDEN_PREFIX = "SID_秘伝・"
ENEMY_SUFFIX = "[敵]"
# The arts that need a throwing weapon (Skill.bin 必要スキル: a throwing lance or axe, found 2026-12-12), and what makes a weapon one
# (Item.bin 所持スキル)
THROW_ARTS = {"集中投擲", "二連投擲", "大投擲", "風切りの氷槍", "投撃", "投げ魔斧", "剛腕投擲", "ダブルイーグル", "不動貫槍"}
THROW_SKILLS = {LANCE: "SID_投擲槍", AXE: "SID_投擲斧"}
DIETRICH = "Dit"
# With randomize_units off nothing gives the Underworld-only characters a living look (assets.LIVING_LOOKS) nor Katarina a name
NO_UNITS_OUT = ["Ara", "Ban", "Bre", "Coh", "Dra", "Hno", "Mhm", "Kat"]
RANK = 9                                 # the duelists' rank in their weapon and movement type (A)
MOVE_TYPES = (8, 9, 10, 11)              # classes.TYPES: infantry, cavalry, armour, flying
INFANTRY = 8
# Skill.bin fields a hidden art keeps (offset, size): its usage flag (必要フラグ) and its teaching cost (伝授素材, 素材数); its upgrade
# link (強化スキル) when the drawn art has one
KEEP_FIELDS = [("必要フラグ", 0), ("伝授素材", 0), ("素材数", 1)]     # (name, which of the fields so named)
UPGRADE_FIELD = "強化スキル"
SKILL_FIELDS_AT = 0x20                   # a Skill.bin record's fields start here (before: its key and its place)
# SubQuest.msbt: the attribute fields (byte offsets in an ATR1 record; each the offset of a string, "" for none). A named character's
# line names its speaker's record (PID_<speaker>), whose look gives the portrait; a generic NPC's, like the duelist's, a display name
# (MPID_ suffix) and a voice type instead, and shows none (owner, 2026-12-13: "portraits aren't appearing"). The duelist's line then
# names its own record (which wears the drawn look) and drops those two; its name ID fields (twice) name the drawn character.
SPEAKER_FIELD, DISPLAY_FIELD, VOICE_TYPE_FIELD = 12, 16, 20
NAME_ID_FIELDS = (61, 65)
NAME_PREFIX = "CombatMania"
MSG_FILE = "SubQuest"
DUEL_SALT = 0x4455454C53                 # "DUELS"

F_NAME, F_GENDER, F_AID, F_CLASS, F_ITEMS = "名前", "性別", "アセットフラグ", "兵種", "初期アイテム"
F_PERSON, F_CARRY = "個人", rc.F_CARRY
H = gamedata_bin.HEADER


def rng_for(seed, key):
    """The generator of one draw: the seed, DUEL_SALT and the draw's key ("arts", "looks", "class|<PID>", "weapon|<PID>")."""
    return SplitMix64(seed ^ DUEL_SALT ^ fnv1a64(key.encode()))


def pick_n(rng, items, n):
    """n different items, drawn in order (Fisher-Yates from the first)."""
    p = list(items)
    for i in range(n):
        j = i + rng.next() % (len(p) - i)
        p[i], p[j] = p[j], p[i]
    return p[:n]


# ---- the arts ------------------------------------------------------------------------------------------------------------------------
class DuelArt:
    """An art a duel teaches: a catalogue art (arts.Art) or a hidden one (its DUELS index)."""

    def __init__(self, art=None, hidden=None):
        self.art, self.hidden = art, hidden

    @property
    def name(self):
        return self.art.name if self.art else DUELS[self.hidden][2]

    @property
    def sid(self):
        """The player version."""
        return self.art.sid if self.art else HIDDEN_PREFIX + self.name

    @property
    def enemy_sid(self):
        return self.art.sid if self.art else HIDDEN_PREFIX + self.name + ENEMY_SUFFIX

    @property
    def kind(self):
        return self.art.kind if self.art else DUELS[self.hidden][3]

    @property
    def english(self):
        return self.art.english if self.art else DUELS[self.hidden][4]

    def throw(self):
        return self.name in THROW_ARTS


def hidden_arts():
    return [DuelArt(hidden=i) for i in range(len(DUELS))]


def draw_arts(seed, arts_on):
    """The art each duel teaches, in DUELS' order: from the catalogue then the hidden arts (arts_on), else the hidden arts."""
    pool = ([DuelArt(art=a) for a in ra.CATALOGUE] if arts_on else []) + hidden_arts()
    return pick_n(rng_for(seed, "arts"), pool, len(DUELS))


def avoid_arts(seed, arts_on):
    """The catalogue arts the duels teach (taught nowhere else: arts.py leaves them out); none with randomize_arts off."""
    return {a.sid for a in draw_arts(seed, arts_on) if a.art} if arts_on else set()


# ---- the looks -----------------------------------------------------------------------------------------------------------------------
class Look:
    """A character a duelist wears: its identifier, name ID, look key, sex and log label."""

    def __init__(self, ident, mpid, aid, gender, label):
        self.ident, self.mpid, self.aid, self.gender, self.label = ident, mpid, aid, gender, label


def look_candidates(person, kasumi=None, dietrich=DIETRICH, units=True):
    """The characters a duelist may wear, in the pool's order (the second Eshmel last): all but the one in Dietrich's slot (dietrich:
    its identifier) and, with units off, NO_UNITS_OUT. person: units.Person of vanilla Person.bin; kasumi: units.kasumi_character()."""
    out = []
    for ident in POOL:
        c = person.by_ident.get(ident)
        if c is None or ident == dietrich or (not units and ident in NO_UNITS_OUT):
            continue
        out.append(Look(ident, c.mpid, c.aid, c.gender, c.label()))
    if kasumi is not None and dietrich != KASUMI_IDENT:
        out.append(Look(KASUMI_IDENT, kasumi.mpid, kasumi.aid, kasumi.gender, kasumi.label()))
    return out


def dietrich_slot(mapping):
    """The identifier of the character in Dietrich's slot (units.make_mapping's pairs; Dietrich himself without them)."""
    for o, r in mapping or ():
        if o.ident == DIETRICH:
            return r.ident
    return DIETRICH


def draw_looks(seed, cands):
    return pick_n(rng_for(seed, "looks"), cands, len(DUELS))


# ---- the duelists --------------------------------------------------------------------------------------------------------------------
class Duel:
    """One duel's draw: its record, map, hidden art (key without SID_秘伝・), the art it teaches, the look, class, ranks and weapon (the
    vanilla one and the new one)."""
    __slots__ = ("pid", "map", "hidden", "art", "look", "job", "ranks", "old_weapon", "weapon")


def throwing(item_data):
    """{weapon key: the weapon type it throws as} (Item.bin 所持スキル names a THROW_SKILLS skill)."""
    b = gamedata_bin.GameDataBin(bytes(item_data))
    t = b.table(rc.T_ITEM)
    f = t.field("所持スキル").off
    kinds = {s: k for k, s in THROW_SKILLS.items()}
    out = {}
    for r in t.records():
        for s in _array(b, r + f):
            if s in kinds:
                out[b.key(r)] = kinds[s]
    return out


def upgrade_level(key):
    """A forged copy's level (IID_ショートスピア＋３: 3), 0 for a plain weapon."""
    base, mark, digit = key.rpartition(rc.UPGRADE_MARK)
    if not mark or len(digit) != 1 or not "０" <= digit <= "９":
        return 0
    return ord(digit) - ord("０")


def duel_classes(jobs, tier, kind, female):
    """The classes a duelist may draw: of `tier`, drawable, wielding `kind`, a woman's class only for a woman's look; Job.bin order."""
    return [j for j in jobs.list if jobs.drawable(j.key) and j.tier == tier and j.apt[kind] >= 0 and (j.sex != rc.FEMALE or female)]


def duel_ranks(job, kind):
    """The class's least ranks, RANK in `kind` and in its movement type (the first MOVE_TYPES it needs a rank in, else infantry)."""
    ranks = list(job.least)
    ranks[kind] = RANK
    ranks[next((i for i in MOVE_TYPES if job.least[i]), INFANTRY)] = RANK
    return ranks


def duel_weapon(rng, weapons, thrown, kind, throw, band, level, ranks):
    """A plain weapon of `kind` that a unit with `ranks` can wield (a throwing one when `throw`; never a story variant) at rank band
    `band` (else the nearest, the lower on a tie), drawn at random, then its copy at `level` (its highest at or below)."""
    pool = [w for w in weapons.pool[kind] if not w.variant() and w.wieldable(ranks) and (not throw or thrown.get(w.key) == kind)]
    best = min(abs(w.need[kind] - band) * 2 + (w.need[kind] > band) for w in pool)
    pool = [w for w in pool if abs(w.need[kind] - band) * 2 + (w.need[kind] > band) == best]
    w = pool[rng.next() % len(pool)]
    below = [n for n in w.copies if n <= level]
    return w.copies[max(below)] if below else w.key


def plan(seed, person_data, job_data, item_data, looks, arts):
    """Each duel's draw (Duel, DUELS' order). person_data, job_data, item_data: vanilla Person.bin, Job.bin, Item.bin; looks, arts: the
    draws (draw_looks, draw_arts)."""
    b = gamedata_bin.GameDataBin(bytes(person_data))
    t = b.table(rc.T_PERSON)
    f_class, f_items = t.field(F_CLASS).off, t.field(F_ITEMS).off
    recs = {b.key(r): r for r in t.records()}
    jobs, weapons, thrown = rc.Jobs(job_data), rc.Weapons(item_data), throwing(item_data)
    out = []
    for (pid, name, hidden, _, _), look, art in zip(DUELS, looks, arts):
        rec = recs[pid]
        d = Duel()
        d.pid, d.map, d.hidden, d.art, d.look = pid, name, hidden, art, look
        cands = duel_classes(jobs, jobs.by_key[b.string(rec + f_class)].tier, art.kind, look.gender == rc.FEMALE)
        j = cands[rng_for(seed, "class|" + pid).next() % len(cands)]
        d.job, d.ranks = j.key, duel_ranks(j, art.kind)
        d.old_weapon = next(k for k in _array(b, rec + f_items) if rc.is_weapon(k, weapons, jobs))
        old = weapons.by_key[d.old_weapon]
        d.weapon = duel_weapon(rng_for(seed, "weapon|" + pid), weapons, thrown, art.kind, art.throw(), old.need[old.kind],
                               upgrade_level(d.old_weapon), d.ranks)
        out.append(d)
    return out


def duel_lines(seed, arts_on, duels):
    head = "randomizer: duels: seed %d: %d duels, arts %s" % (seed, len(duels), "from every combat art" if arts_on else
                                                                "shuffled among the hidden arts")
    return [head] + ["randomizer: duels:   %s: %s, %s, %s, %s (was %s)" % (d.map, d.look.label, rc.class_name(d.job), d.weapon,
                                                                         d.art.english, DUELS[i][4]) for i, d in enumerate(duels)]


# ---- Person.bin ----------------------------------------------------------------------------------------------------------------------
def apply_person(data, duels):
    """Person.bin with each duelist's look, name, sex, class, ranks and weapon. Returns (bytes, log line)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(rc.T_PERSON)
    f = {n: t.field(n).off for n in (F_NAME, F_GENDER, F_AID, F_CLASS, F_ITEMS)}
    rank_f = [rc.typed_field(t, n, "u8").off for n in rc.PERSON_RANKS]
    recs = {b.key(r): r for r in t.records()}
    e = gamedata_edit.Editor(bytes(data))
    arrays = []
    for d in duels:
        rec = recs[d.pid]
        e.set_ptr(rec + f[F_NAME], d.look.mpid)
        e.set_ptr(rec + f[F_AID], d.look.aid)
        e.data[rec + f[F_GENDER]] = d.look.gender
        e.set_ptr(rec + f[F_CLASS], d.job)
        for o, n in zip(rank_f, d.ranks):
            e.data[rec + o] = n
        items = _array(b, rec + f[F_ITEMS])
        arrays.append((rec + f[F_ITEMS], [d.weapon if k == d.old_weapon else k for k in items]))
    write_arrays(e, b.data_size, arrays)
    out = e.build()
    return out, "randomizer: Person.bin: duels: %d duelists (fnv1a64 %016x)" % (len(duels), fnv1a64(out))


# ---- Skill.bin -----------------------------------------------------------------------------------------------------------------------
def _field_at(t, name, nth):
    fs = [f for f in t.fields if f.name == name]
    return fs[nth].off, fs[nth].size


def apply_skill(data, duels):
    """Skill.bin with each duel's hidden-art records (player, ＋, enemy copy) holding the drawn art's content (see the module's
    rules); a duel that drew its own art keeps them. Every copy reads vanilla data. Returns (bytes, log line)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table("スキル")
    recs = {b.key(r): r for r in t.records()}
    keep = [_field_at(t, n, i) for n, i in KEEP_FIELDS]
    up = _field_at(t, UPGRADE_FIELD, 0)
    e = gamedata_edit.Editor(bytes(data))
    copies, clears, n = [], [], 0

    def copy(dst, src, kept):
        nonlocal n
        e.data[dst + SKILL_FIELDS_AT:dst + t.rec_size] = b.d[H + src + SKILL_FIELDS_AT:H + src + t.rec_size]
        for o, size in kept:
            e.data[dst + o:dst + o + size] = b.d[H + dst + o:H + dst + o + size]
        for o in range(SKILL_FIELDS_AT, t.rec_size, 8):
            s = dst if any(ko <= o < ko + ks for ko, ks in kept) else src
            if s + o in b.ptrs:
                copies.append((dst + o, s + o))
            elif dst + o in b.ptrs:
                clears.append(dst + o)
        n += 1

    for d in duels:
        if d.art.sid == HIDDEN_PREFIX + d.hidden:
            continue
        own = HIDDEN_PREFIX + d.hidden
        src = recs[d.art.sid]
        plus = b.string(src + up[0])
        copy(recs[own], src, keep + ([up] if plus else []))
        if plus:
            copy(recs[b.string(recs[own] + up[0])], recs[plus], keep)
        copy(recs[own + ENEMY_SUFFIX], recs[d.art.enemy_sid], [])
    e.copy_ptrs(copies)
    for at in clears:
        e.clear_ptr(at)
    out = e.build() if n else bytes(data)
    return out, "randomizer: Skill.bin: duels: %d hidden-art records teach their duel's art (fnv1a64 %016x)" % (n, fnv1a64(out))


# ---- Dispos/DB_0N.bin ----------------------------------------------------------------------------------------------------------------
def apply_dispos(data, duels, name):
    """A duel map (name: its file name) with its duelist's weapon. Returns (bytes, how many placements changed)."""
    here = name[:-4] if name.endswith(".bin") else name
    d = next((d for d in duels if d.map == here), None)
    b = gamedata_bin.parse(bytes(data)) if d is not None else None
    t = next((t for t in b.tables() if t.name == rc.T_PLACE), None) if b is not None else None
    if t is None:
        return bytes(data), 0
    f_person = t.field(F_PERSON).off
    f_items = [t.field(n).off for n in F_CARRY]
    e = gamedata_edit.Editor(bytes(data))
    n = 0
    for rec in t.records():
        if b.string(rec + f_person) != d.pid:
            continue
        for o in f_items:
            if b.string(rec + o) == d.old_weapon:
                e.set_ptr(rec + o, d.weapon)
                n += 1
    return (e.build(), n) if n else (bytes(data), 0)


def dispos_line(rel, out):
    return "randomizer: %s: duels: the duelist's weapon (fnv1a64 %016x)" % (rel, fnv1a64(out))


# ---- Msg/<language>/SubQuest.msbt ----------------------------------------------------------------------------------------------------
def apply_msbt(data, duels):
    """SubQuest.msbt (uncompressed) whose duelists' lines (DISPLAY_FIELD naming CombatMania0N) name duelist N's record as the speaker,
    with no display name or voice type, and its name ID fields (MPID_CombatMania0N) naming duel N's look. A string is one the
    attribute area already has (its first), else one appended; ATR1 grows, the sections after it move. Returns (bytes, lines changed);
    the data as it is and 0 when the file is not laid out as expected."""
    if len(data) < 0x20 or data[:8] != b"MsgStdBn" or data[8:10] != b"\xff\xfe" or data[0xC] != 0:
        return data, 0
    nsec = struct.unpack_from("<H", data, 0xE)[0]
    p, atr = 0x20, None
    for _ in range(nsec):
        if p + 16 > len(data):
            return data, 0
        size = struct.unpack_from("<I", data, p + 4)[0]
        if data[p:p + 4] == b"ATR1":
            atr = (p, size)
        p = (p + 16 + size + 15) & ~15
    if atr is None or atr[0] + 16 + atr[1] > len(data):
        return data, 0
    at, size = atr
    area = bytearray(data[at + 16:at + 16 + size])
    if len(area) < 8:
        return data, 0
    count, rec = struct.unpack_from("<II", area, 0)
    recs_end = 8 + count * rec
    if rec < max(NAME_ID_FIELDS) + 4 or recs_end > len(area):
        return data, 0
    starts, i = {}, recs_end
    while i < len(area):
        end = area.find(b"\0", i)
        if end < 0:
            return data, 0
        starts.setdefault(bytes(area[i:end]), i)
        i = end + 1
    def text(f):
        v = struct.unpack_from("<I", area, f)[0]
        if not recs_end <= v < len(area) or (v > recs_end and area[v - 1] != 0):
            return None
        return bytes(area[v:area.index(b"\0", v)]).decode("utf-8", "surrogateescape")

    def put(f, new):
        raw = new.encode("utf-8")
        if raw not in starts:
            starts[raw] = len(area)
            area.extend(raw + b"\0")
        struct.pack_into("<I", area, f, starts[raw])

    which = {"%s%02d" % (NAME_PREFIX, i + 1): i for i in range(len(duels))}
    changed = 0
    for k in range(count):
        base = 8 + k * rec
        i = which.get(text(base + DISPLAY_FIELD))
        if i is None:
            continue
        put(base + SPEAKER_FIELD, DUELS[i][0][len("PID_"):])
        put(base + DISPLAY_FIELD, "")
        put(base + VOICE_TYPE_FIELD, "")
        for o in NAME_ID_FIELDS:
            if text(base + o) == "MPID_%s%02d" % (NAME_PREFIX, i + 1):
                put(base + o, duels[i].look.mpid)
        changed += 1
    if not changed:
        return data, 0
    out = bytearray(data[:at])
    out += data[at:at + 4] + struct.pack("<I", len(area)) + data[at + 8:at + 16] + area
    out += b"\xab" * (-len(out) % 16)
    out += data[(at + 16 + size + 15) & ~15:]
    struct.pack_into("<I", out, 0x12, len(out))
    return bytes(out), changed
