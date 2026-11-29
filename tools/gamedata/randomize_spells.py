# SPDX-License-Identifier: GPL-3.0-or-later
"""Spell randomization, in Python: the test oracle for the spell part of runtime/games/ObeliskChamber/ObeliskChamber_randomizer.cpp
([fefw] randomize_spells, randomize_spell_uses). randomize_units.py calls it (--spells shuffle|full, --spell-uses).

How spells work. A spell is a skill (SID_ファイアー) whose 強制装備 is the spell item (IID_ファイアー, Item.bin 種類 5 black magic, 6 white);
the item's 耐久 is its cast limit, one value for the whole game. Units learn spells from learning lists (Growth.bin, table 技能習得, one
group per list, LID_カイ): a row with 技能タイプ 5 (black) or 6 (white) teaches its spell at that skill rank (技能レベル 1 E, 2 E+, 3 D,
4 D+, 5 C, 6 C+, 7 B, 8 B+, 9 A, 10 A+, 11 S, 12 S+); a row with type 0 teaches it at a character level (レベル; 0: from the start).
Each Person.bin record names its lists (技能習得), and may force spells on (強制魔法) or block them (除外魔法). Bosses also carry spell items
in their map inventories (Dispos/*.bin, 配置, アイテム１-５). Tomes (Item.bin 付与スキル) teach a spell.

What changes (the owner's rules, docs/randomizer/HANDOFF.md step 4):
  - every list with a spell row is drawn again, each with a generator of its own (the seed, SPELL_SALT and the list's name): the rank
    rows in row order, then the level rows. A rank row keeps its rank and type (black stays black). "shuffle": a spell of the same tier
    as the one it replaces (SPELLS: low = usually learnt at D/C, high = B/A/S); "full": any spell of that type. A level row gets a high
    spell (both modes). No spell twice in a list (an enemy-only variant counts as its spell). Enemy lists (LID_…_敵) may also draw the
    enemy-only variants (VARIANTS). Wandering Wall (WALL) is never the first black spell (the lowest black rank row), never a level
    row's (a spell from the start), and never in Hong Hua's list (NO_WALL_LISTS).
  - each pool character with no spell list at all (NEW_LIST_IDENTS; Kumos too while the second Eshmel is in) gets a new list,
    "LID_魔法_<identifier>", with the layout most units have (NEW_LIST_RANKS: black D/C/B/A, then white D/C/B/A; low tier at D and C),
    on every record; a record of a pool character whose lists teach no spell gets the character's main list (Mars's dragon form).
  - forced magic (強制魔法) of pool characters' records: each spell becomes a random spell of its type (never Wandering Wall; the
    summons are not spells here and stay); excluded magic (除外魔法): each blocked spell becomes a random one of its type.
  - bosses' map inventories (a placement whose 個人 is a pool character's record): each spell item but Thanatos becomes a random spell
    item of its type (enemy-only variants allowed, never Wandering Wall); generic enemies stay as they are. One draw per boss record
    and inventory, so a map's _Display copy gets the same.
  - the tomes (TOMES) teach a random spell of their spell's type (never Wandering Wall).
  - randomize_spell_uses: every spell's cast limit (Item.bin 耐久) is drawn: USES_MAX at most, at least USES_MIN_LOW for a low spell
    and USES_MIN_HIGH for a high one; an enemy-only variant takes its spell's.
None of it depends on the unit swap or the Diadems (generators of their own), and every draw depends only on the seed and what it
replaces, so each file can be edited on its own.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamedata_bin  # noqa: E402
import gamedata_edit  # noqa: E402

BLACK, WHITE = 5, 6
LOW, HIGH = 0, 1
# Every spell in the draw, in this order (a draw picks by index): (skill, item suffix after SID_/IID_, type, tier, English name).
# Tiers: the rank each is usually learnt at in vanilla (D/C low, B/A/S high); the seven no list teaches by rank are high (owner), and
# so is Wandering Wall (owner: so it never fills a low row). Left out: Solid Giant (Hulking Help) and Sandstorm Battalion
# (Anhatolyah's summons, owner), Olympia's song (情動の呪歌, no spell item).
SPELLS = [
    ("ウィンド", BLACK, LOW, "Wind"), ("ファイアー", BLACK, LOW, "Fire"), ("サンダー", BLACK, LOW, "Thunder"),
    ("ブリザー", BLACK, LOW, "Blizzard"), ("ドーラ△", BLACK, LOW, "Miasma"), ("スライムB", BLACK, LOW, "Mire"),
    ("シェイバー", BLACK, HIGH, "Cutting Gale"), ("ボルガノン", BLACK, HIGH, "Bolganone"), ("アイスブレード", BLACK, HIGH, "Ice Blade"),
    ("トロン", BLACK, HIGH, "Thoron"), ("アロー", BLACK, HIGH, "Sagittae"), ("エクスカリバー", BLACK, HIGH, "Excalibur"),
    ("サンダーストーム", BLACK, HIGH, "Bolting"), ("ウォームZ", BLACK, HIGH, "Swarm"), ("バンシーΘ", BLACK, HIGH, "Banshee"),
    ("デスΓ", BLACK, HIGH, "Death"), ("ルナΛ", BLACK, HIGH, "Luna"), ("ダークスパイクΤ", BLACK, HIGH, "Dark Spikes"),
    ("彷徨える壁", BLACK, HIGH, "Wandering Wall"), ("アグネアの矢", BLACK, HIGH, "Agnea's Arrow"),
    ("フィンブルの夜", BLACK, HIGH, "Fimbulvetr"), ("硝子の車輪", BLACK, HIGH, "Glass Wheel"), ("大地の顎", BLACK, HIGH, "Earth's Jaws"),
    ("裁きの剣", BLACK, HIGH, "Sword of Judgment"),
    ("ライブ", WHITE, LOW, "Heal"), ("ライア", WHITE, LOW, "Laia"), ("リザイア", WHITE, LOW, "Nosferatu"), ("トーチ", WHITE, LOW, "Torch"),
    ("レスト", WHITE, LOW, "Restore"),
    ("エンジェル", WHITE, HIGH, "Seraphim"), ("リカバー", WHITE, HIGH, "Recover"), ("リブロー", WHITE, HIGH, "Physic"),
    ("リジェイア", WHITE, HIGH, "Regenera"), ("エマージス", WHITE, HIGH, "Emergis"), ("サイレス", WHITE, HIGH, "Silence"),
    ("フリーズ", WHITE, HIGH, "Freeze"), ("レスキア", WHITE, HIGH, "Resquia"), ("バサーク", WHITE, HIGH, "Berserk"),
    ("バリアー", WHITE, HIGH, "Barrier"), ("マジックシールド", WHITE, HIGH, "Ward"), ("リザーブ", WHITE, HIGH, "Fortify"),
    ("レスキュー", WHITE, HIGH, "Rescue"), ("ワープ", WHITE, HIGH, "Warp"), ("オーラ", WHITE, HIGH, "Aura"),
    ("スターライト", WHITE, HIGH, "Starlight"), ("タナトス", WHITE, HIGH, "Thanatos"),
]
# Enemy-only copies of a spell (their own skill and item; placed enemies carry them): drawn only for enemies, never for a playable
# list. And Anhatolyah's own Wandering Wall, which no draw gives (her level row with it is drawn again). Each counts as its spell.
VARIANTS = [("ウォームZ_敵", "ウォームZ"), ("バンシーΘ_敵", "バンシーΘ"), ("バンシーΘ_２部", "バンシーΘ"), ("デスΓ_SC15_09", "デスΓ"),
            ("デスΓ_SC17_13", "デスΓ")]
PERSONAL = [("彷徨える壁[アナトリア]", "彷徨える壁")]
WALL = "彷徨える壁"                       # the one black spell that does not attack
KEPT_CARRIED = ["タナトス"]               # the boss carrying Thanatos keeps it (owner)
NO_WALL_LISTS = ["LID_コウカ"]            # Hong Hua: her first black row is at A, so Wandering Wall is left out of her list (owner)
TOMES = ["IID_アグネアの書", "IID_フィンブルの書"]
# The pool characters with no spell list on any record, in POOL order: each gets one (Kumos too while the second Eshmel is in)
NEW_LIST_IDENTS = """
    Sot Fot Juf Dag Lyr Ish Mna Sol Cas Nom Lon Cir Che Shi Hyo Gan Gil Zen Znz Kar Bou Day Baa Bjo Bol Lec Maｄ Ara Hno Lin Ban Bre
    Qui Dra Coh Mhm Ver Gab Orp Kat Han
""".split()
NEW_LIST_PREFIX = "LID_魔法_"
NEW_LIST_RANKS = [(BLACK, 3), (BLACK, 5), (BLACK, 7), (BLACK, 9), (WHITE, 3), (WHITE, 5), (WHITE, 7), (WHITE, 9)]
LOW_RANK_MAX = 6                         # a new list's row at C+ or below wants a low spell (shuffle)
NO_FILL_IDENTS = ["Ism"]                 # Eshmel's Prologue records (LID_無し) stay without spells: he is no boss
ENEMY_LIST_SUFFIX = "_敵"
USES_MAX, USES_MIN_LOW, USES_MIN_HIGH = 30, 5, 3
SPELL_SALT = 0x5350454C4C53              # "SPELLS"
USES_SALT = 0x5553455300                 # "USES"
RANK_NAMES = {1: "E", 2: "E+", 3: "D", 4: "D+", 5: "C", 6: "C+", 7: "B", 8: "B+", 9: "A", 10: "A+", 11: "S", 12: "S+"}
MODES = ("shuffle", "full")
LINES_PER_ENTRY = 10

T_LEARN, F_LEVEL, F_KIND, F_RANK, F_SKILL = "技能習得", "レベル", "技能タイプ", "技能レベル", "スキル"
F_LISTS, F_FORCE, F_EXCLUDE, F_IDENT = "技能習得", "強制魔法", "除外魔法", "識別子"
T_ITEM, F_USES, F_GRANT = "アイテム", "耐久", "付与スキル"
T_PLACE, F_PERSON = "配置", "個人"
F_CARRY = ["アイテム１", "アイテム２", "アイテム３", "アイテム４", "アイテム５"]
H = gamedata_bin.HEADER
MASK64 = (1 << 64) - 1


class SplitMix64:
    def __init__(self, seed):
        self.s = seed & MASK64

    def next(self):
        self.s = (self.s + 0x9E3779B97F4A7C15) & MASK64
        z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
        return z ^ (z >> 31)


def fnv1a64(data):
    h = 0xCBF29CE484222325
    for b in data:
        h = ((h ^ b) * 0x100000001B3) & MASK64
    return h


def rng_for(seed, key):
    """The generator of one draw: the seed, SPELL_SALT and the draw's key (a list's name, a record's PID...)."""
    return SplitMix64(seed ^ SPELL_SALT ^ fnv1a64(key.encode()))


# ---- the catalogue -------------------------------------------------------------------------------------------------------------------
class Spell:
    def __init__(self, name, type_, tier, english, base=None):
        self.name, self.type, self.tier, self.english, self.base = name, type_, tier, english, base or name

    @property
    def sid(self):
        return "SID_" + self.name

    @property
    def iid(self):
        return "IID_" + self.name


CATALOGUE = [Spell(*s) for s in SPELLS]
_BY_NAME = {s.name: s for s in CATALOGUE}
EXTRA = [Spell(n, _BY_NAME[b].type, _BY_NAME[b].tier, _BY_NAME[b].english, b) for n, b in VARIANTS + PERSONAL]
_ALL = {s.name: s for s in CATALOGUE + EXTRA}
_VARIANT_NAMES = {n for n, _ in VARIANTS}


def spell_by_sid(sid):
    return _ALL.get(sid[4:]) if sid and sid.startswith("SID_") else None


def spell_by_iid(iid):
    return _ALL.get(iid[4:]) if iid and iid.startswith("IID_") else None


def candidates(type_, enemy):
    """The spells a draw of this type may give, in order: the catalogue's, then (enemies) the enemy-only variants."""
    out = [s for s in CATALOGUE if s.type == type_]
    if enemy:
        out += [s for s in EXTRA if s.type == type_ and s.name in _VARIANT_NAMES]
    return out


def pick(rng, cands):
    return cands[rng.next() % len(cands)]


def draw_list(seed, mode, name, slots):
    """New spells for the spell rows of list `name`. slots: [(level row?, type, rank, vanilla Spell or None)] in row order. Returns
    [Spell] (the vanilla one where nothing could be drawn)."""
    rng = rng_for(seed, name)
    enemy = name.endswith(ENEMY_LIST_SUFFIX)
    no_wall = name in NO_WALL_LISTS
    blacks = [(rank, i) for i, (lv, t, rank, _) in enumerate(slots) if not lv and t == BLACK]
    first_black = min(blacks)[1] if blacks else -1
    out = [s[3] for s in slots]
    used = set()
    for level_pass in (False, True):
        for i, (lv, t, rank, van) in enumerate(slots):
            if lv != level_pass:
                continue
            cands = [c for c in candidates(t, enemy) if c.base not in used]
            if no_wall or lv or i == first_black:
                cands = [c for c in cands if c.base != WALL]
            if lv:
                tier = HIGH
            elif mode == "shuffle":
                tier = van.tier if van is not None else (LOW if rank <= LOW_RANK_MAX else HIGH)
            else:
                tier = None
            tc = [c for c in cands if tier is None or c.tier == tier] or cands
            if not tc:
                continue
            out[i] = pick(rng, tc)
            used.add(out[i].base)
    return out


def draw_items(seed, key, items, carried=False, allow_wall=False):
    """New items for a list of item keys (forced or excluded magic, a boss's inventory): each spell item (but Thanatos, carried)
    becomes a random spell item of its type, none twice; others stay. Returns the new list."""
    rng = rng_for(seed, key)
    spells = [spell_by_iid(i) for i in items]
    redraw = [s is not None and not (carried and s.name in KEPT_CARRIED) for s in spells]
    used = {s.base for s, r in zip(spells, redraw) if s is not None and not r}
    out = list(items)
    for k, s in enumerate(spells):
        if not redraw[k]:
            continue
        cands = [c for c in candidates(s.type, carried) if c.base not in used and (allow_wall or c.base != WALL)]
        if not cands:
            continue
        c = pick(rng, cands)
        used.add(c.base)
        out[k] = c.iid
    return out


def new_list_name(ident):
    return NEW_LIST_PREFIX + ident


def new_list_idents(kasumi):
    from randomize_units import KASUMI_SLOT
    return list(NEW_LIST_IDENTS) + ([KASUMI_SLOT] if kasumi else [])


def person_idents(kasumi):
    """The characters whose Person.bin records and map inventories change: the pool, Kumos's slot while the second Eshmel is in."""
    from randomize_units import POOL, KASUMI_SLOT
    return list(POOL) + ([KASUMI_SLOT] if kasumi else [])


def _spell_line(entries):
    return "randomizer: spells:   " + entries


def _short(slots, spells):
    parts = {BLACK: [], WHITE: []}
    for (lv, t, rank, _), s in zip(slots, spells):
        parts[t].append(("Lv%d " % rank if lv else RANK_NAMES.get(rank, str(rank)) + " ") + (s.english if s else "-"))
    return " | ".join(", ".join(parts[t]) for t in (BLACK, WHITE) if parts[t])


# ---- Growth.bin ------------------------------------------------------------------------------------------------------------------------
def _learn_table(b):
    at = next((at for at, name in b.labels if name == T_LEARN), None)
    if at is None:
        return None, None
    t = next((t for t in b.tables() if t.name == T_LEARN), None)
    if t is None or t.depth != 2:
        return None, None
    return at, t


def apply_growth(data, seed, mode, kasumi=False):
    """Growth.bin with every spell list drawn again and the new lists (NEW_LIST_IDENTS) added. Returns (bytes, log lines)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    at, t = _learn_table(b)
    if t is None:
        return bytes(data), ["randomizer: Growth.bin: no level-up skill table: the spells are left as they are"]
    f = {n: t.field(n).off for n in (F_LEVEL, F_KIND, F_RANK, F_SKILL)}
    e = gamedata_edit.Editor(bytes(data))
    lines, redrawn, spells_n = [], 0, 0
    for name, recs in t.groups:
        slots, rows = [], []
        for r in recs:
            s = spell_by_sid(b.string(r + f[F_SKILL]))
            if s is None:
                continue
            kind, rank = b.d[H + r + f[F_KIND]], b.d[H + r + f[F_RANK]]
            if kind in (BLACK, WHITE) and rank:
                slots.append((False, kind, rank, s))
            else:
                slots.append((True, s.type, b.d[H + r + f[F_LEVEL]], s))
            rows.append(r)
        if not slots:
            continue
        new = draw_list(seed, mode, name, slots)
        for r, s, old in zip(rows, new, slots):
            if s is not old[3]:
                e.set_ptr(r + f[F_SKILL], s.sid)
        redrawn += 1
        spells_n += len(slots)
        lines.append(_spell_line("%s: %s" % (name, _short(slots, new))))
    idents = new_list_idents(kasumi)
    groups = list(t.groups)
    names = {g for g, _ in groups}
    idents = [i for i in idents if new_list_name(i) not in names]
    if idents:
        first = b.ptr(at + 0x28)
        count = b.u32(at + 0x10) >> 16
        row = 0
        for g in range(count):
            go = first + 0x30 * g
            row = max(row, b.u32(go + 0x14) >> 16)
            child, n = b.ptr(go + 0x20), b.u32(go + 0x10) >> 16
            for i in range(n if child is not None else 0):
                row = max(row, b.u32(child + t.rec_size * i + 0x14) >> 16)
        tpl = next(r for _, recs in groups for r in recs)       # a vanilla row: its fields' bytes (an empty 必要条件)
        gend = first + 0x30 * count
        e.u32(at + 0x10, (b.u32(at + 0x10) & 0xFFFF) | (count + len(idents)) << 16)   # before the insert: the table follows the groups
        e.insert(gend, bytes(0x30 * len(idents)))
        rows_at = len(e.data)
        rec = t.rec_size
        e.insert(rows_at, bytes(rec * len(NEW_LIST_RANKS) * len(idents)))
        k = rows_at
        for j, ident in enumerate(idents):
            name = new_list_name(ident)
            slots = [(False, ty, rank, None) for ty, rank in NEW_LIST_RANKS]
            new = draw_list(seed, mode, name, slots)
            go = gend + 0x30 * j
            row += 1
            e.set_ptr(go + 8, name)
            e.u32(go + 0x10, (count + j) | len(slots) << 16)
            e.u32(go + 0x14, row << 16)
            e.set_ptr(go + 0x20, k)
            e.add_label(go, name)
            for i, ((_, ty, rank, _), s) in enumerate(zip(slots, new)):
                e.data[k + 0x20:k + rec] = b.d[H + tpl + 0x20:H + tpl + rec]
                row += 1
                e.set_ptr(k + 8, name)
                e.u32(k + 0x10, 0x10000 | i)
                e.u32(k + 0x14, row << 16 | 1)
                e.data[k + f[F_LEVEL]] = 0
                e.data[k + f[F_KIND]] = ty
                e.data[k + f[F_RANK]] = rank
                e.set_ptr(k + f[F_SKILL], s.sid)
                k += rec
            lines.append(_spell_line("%s: %s" % (name, _short(slots, new))))
    out = e.build() if (redrawn or idents) else bytes(data)
    head = "randomizer: spells: seed %d, %s: %d lists drawn again (%d spells), %d new lists" % (
        seed, mode, redrawn, spells_n, len(idents))
    return out, [head] + lines + ["randomizer: Growth.bin: spells (fnv1a64 %016x)" % fnv1a64(out)]


# ---- Person.bin ------------------------------------------------------------------------------------------------------------------------
def _array(b, at):
    """A data[] field's strings."""
    word, arr = b.u32(at), b.ptr(at + 8)
    return [] if arr is None else [b.string(arr + (word >> 16) * i) for i in range(word & 0xFFFF)]


def write_arrays(e, end, arrays):
    """Each (field, [strings]) of `arrays` points at a new data[] array (16-byte elements) at the end of the data, `end`: records can
    share an array (Dante's stand-in has his excluded magic), so an edited one is never written in place."""
    if not arrays:
        return
    e.insert(end, bytes(sum(16 * len(x) for _, x in arrays)))
    for at, new in arrays:
        e.u32(at, len(new) | 16 << 16)
        e.set_ptr(at + 8, end)
        for i, s in enumerate(new):
            e.set_ptr(end + 16 * i, s)
        end += 16 * len(new)


def person_spell_lists(growth_data):
    """The names of the lists that teach a spell (in a vanilla or edited Growth.bin)."""
    b = gamedata_bin.GameDataBin(bytes(growth_data))
    _, t = _learn_table(b)
    f = t.field(F_SKILL).off
    return {name for name, recs in t.groups if any(spell_by_sid(b.string(r + f)) for r in recs)}


def main_lists(b, t, idents):
    """{identifier: the list a record of it with no spell list gets}: its new list, or the own list most of its records name
    (not an enemy list; the first in file order on a tie)."""
    f_ident, f_lists = t.field(F_IDENT).off, t.field(F_LISTS).off
    counts = {}
    for rec in t.records():
        ident = b.string(rec + f_ident)
        if ident not in idents:
            continue
        for x in _array(b, rec + f_lists):
            if x and x not in ("LID_汎用", "LID_無し") and not x.endswith(ENEMY_LIST_SUFFIX):
                counts.setdefault(ident, {}).setdefault(x, 0)
                counts[ident][x] += 1
    out = {}
    for ident in idents:
        c = counts.get(ident)
        if c:
            best = max(c.values())
            out[ident] = next(x for x in c if c[x] == best)
    return out


def apply_person(data, seed, kasumi=False):
    """Person.bin: the new lists on their characters' records (and a character's main list on a record of it that teaches no spell),
    forced and excluded magic drawn again. Returns (bytes, log lines)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table("個人")
    f_ident, f_lists = t.field(F_IDENT).off, t.field(F_LISTS).off
    f_force, f_excl = t.field(F_FORCE).off, t.field(F_EXCLUDE).off
    idents = person_idents(kasumi)
    new_idents = set(new_list_idents(kasumi))
    known = {i: new_list_name(i) for i in new_idents}
    main = main_lists(b, t, [i for i in idents if i not in new_idents])
    main.update(known)
    arrays, appended, forced, excluded = [], 0, 0, 0
    for rec in t.records():
        ident = b.string(rec + f_ident)
        if ident not in idents:
            continue
        pid = b.key(rec)
        lists = _array(b, rec + f_lists)
        own = [x for x in lists if x and x not in ("LID_汎用", "LID_無し")]
        if ident not in NO_FILL_IDENTS and ident in main and (ident in new_idents or not own) and main[ident] not in lists:
            arrays.append((rec + f_lists, lists + [main[ident]]))
            appended += 1
        for fld, key, allow in ((f_force, "強制魔法|", False), (f_excl, "除外魔法|", True)):
            items = _array(b, rec + fld)
            if not any(spell_by_iid(i) for i in items):
                continue
            new = draw_items(seed, key + pid, items, allow_wall=allow)
            if new != items:
                arrays.append((rec + fld, new))
            if fld == f_force:
                forced += 1
            else:
                excluded += 1
    e = gamedata_edit.Editor(bytes(data))
    write_arrays(e, b.data_size, arrays)
    out = e.build() if arrays else bytes(data)
    return out, ["randomizer: Person.bin: spells: a spell list added to %d records, forced magic drawn on %d, excluded on %d "
                 "(fnv1a64 %016x)" % (appended, forced, excluded, fnv1a64(out))]


def boss_pids(person_data, kasumi=False):
    """{PID: identifier} of the pool characters' records (the bosses, in a map)."""
    b = gamedata_bin.GameDataBin(bytes(person_data))
    t = b.table("個人")
    f_ident = t.field(F_IDENT).off
    idents = set(person_idents(kasumi))
    out = {}
    for rec in t.records():
        ident = b.string(rec + f_ident)
        if ident in idents:
            out[b.key(rec)] = ident
    return out


# ---- Item.bin ---------------------------------------------------------------------------------------------------------------------------
def draw_uses(seed):
    """{spell name: cast limit} for every spell of the catalogue (in its order), and its variants (their spell's)."""
    rng = SplitMix64(seed ^ USES_SALT)
    out = {}
    for s in CATALOGUE:
        lo = USES_MIN_LOW if s.tier == LOW else USES_MIN_HIGH
        out[s.name] = lo + rng.next() % (USES_MAX + 1 - lo)
    for s in EXTRA:
        out[s.name] = out[s.base]
    return out


def apply_item(data, seed, mode, uses):
    """Item.bin: the tomes' spells (mode) and the cast limits (uses). Returns (bytes, log lines)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(T_ITEM)
    f_uses, f_grant = t.field(F_USES).off, t.field(F_GRANT).off
    recs = {b.key(r): r for r in t.records()}
    e = gamedata_edit.Editor(bytes(data))
    lines = []
    changed = False
    if mode:
        tomes, arrays = [], []
        for tome in TOMES:
            r = recs.get(tome)
            if r is None:
                continue
            grants = _array(b, r + f_grant)
            news = []
            for k, sid in enumerate(grants):
                s = spell_by_sid(sid)
                if s is None:
                    news.append(sid)
                    continue
                [iid] = draw_items(seed, "tome|%s|%d" % (tome, k), [s.iid])
                n = spell_by_iid(iid)
                news.append(n.sid)
                tomes.append("%s -> %s" % (s.english, n.english))
            if news != grants:
                arrays.append((r + f_grant, news))
        write_arrays(e, b.data_size, arrays)
        changed = bool(arrays)
        lines.append("randomizer: spells: tomes: " + (", ".join(tomes) or "none found"))
    if uses:
        limits = draw_uses(seed)
        entries = []
        for s in CATALOGUE + EXTRA:
            r = recs.get(s.iid)
            if r is None:
                continue
            e.data[r + f_uses] = limits[s.name]
            changed = True
            if s.base == s.name:
                entries.append("%s %d" % (s.english, limits[s.name]))
        lines.append("randomizer: spell uses: seed %d: %d spells" % (seed, len(entries)))
        for i in range(0, len(entries), LINES_PER_ENTRY):
            lines.append("randomizer: spell uses:   " + ", ".join(entries[i:i + LINES_PER_ENTRY]))
    out = e.build() if changed else bytes(data)
    lines.append("randomizer: Item.bin: spells (fnv1a64 %016x)" % fnv1a64(out))
    return out, lines


# ---- Dispos/*.bin ----------------------------------------------------------------------------------------------------------------------
def apply_dispos(data, seed, bosses):
    """A map's placements: every boss's (bosses: {PID: identifier}) spell items drawn again. Returns (bytes, spells changed)."""
    b = gamedata_bin.parse(bytes(data))
    if b is None:
        return bytes(data), 0
    t = next((t for t in b.tables() if t.name == T_PLACE), None)
    if t is None:
        return bytes(data), 0
    try:
        f_person = t.field(F_PERSON).off
        f_items = [t.field(n).off for n in F_CARRY]
    except KeyError:
        return bytes(data), 0
    e = gamedata_edit.Editor(bytes(data))
    changed = 0
    for rec in t.records():
        pid = b.string(rec + f_person)
        if pid not in bosses:
            continue
        items = [b.string(rec + o) for o in f_items]
        if not any(spell_by_iid(i) for i in items):
            continue
        new = draw_items(seed, "carry|%s|%s" % (pid, "|".join(i or "" for i in items)), items, carried=True)
        for o, old, now in zip(f_items, items, new):
            if now != old:
                e.set_ptr(rec + o, now)
                changed += 1
    return (e.build(), changed) if changed else (bytes(data), 0)


def dispos_line(rel, changed, out):
    return "randomizer: %s: %d boss spells drawn again (fnv1a64 %016x)" % (rel, changed, fnv1a64(out))
