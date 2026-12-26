"""Spells ([rand] randomize_spells, randomize_spell_uses): Growth.bin, Person.bin, Item.bin, Dispos/*.bin.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_spells.cpp.

    spell lists      drawn again, no spell twice; a row keeps its type and its rank or level
                     shuffle: a spell of the same tier; full: any spell of the type; a level row always gets a high one
    new lists        for the pool characters with none: black at D, C, B and A, then white
    other magic      forced and excluded magic, the bosses' spells and the tomes: another spell of the same type
    cast limits      randomize_spell_uses: at most 30; at least 5 for a low spell, 3 for a high one

Wandering Wall does not attack, so it is never a list's first black spell, a level row's, a boss's, a tome's or a forced one.
Enemies can also draw the enemy-only copies. Thanatos stays with its boss.
"""
import gamedata_bin
import gamedata_edit

from .common import F_CARRY, F_IDENT, F_LISTS, F_PERSON, T_ITEM, T_PLACE, SplitMix64, fnv1a64
from .units import KASUMI_SLOT, POOL

BLACK, WHITE = 5, 6
LOW, HIGH = 0, 1

# >> every spell, in the draw's order: name after SID_ and IID_, type, tier, English <<
# >> low is usually learnt at D or C, high at B, A or S; Wandering Wall is high so that it never fills a low row <<
# >> left out: the summons Hulking Help and Sandstorm Battalion, and Olympia's Song of Feeling <<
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

# >> copies that count as their spell: the enemies' own, and Anatolia's Wandering Wall (never drawn) <<
VARIANTS = [("ウォームZ_敵", "ウォームZ"), ("バンシーΘ_敵", "バンシーΘ"), ("バンシーΘ_２部", "バンシーΘ"), ("デスΓ_SC15_09", "デスΓ"),   # [Swarm, enemy], [Banshee, enemy], [Banshee, Part 2], [Death]
            ("デスΓ_SC17_13", "デスΓ")]   # [Death]
PERSONAL = [("彷徨える壁[アナトリア]", "彷徨える壁")]   # [Wandering Wall, Anatolia]

WALL = "彷徨える壁"   # [Wandering Wall]; the one black spell that does not attack
KEPT_CARRIED = ["タナトス"]   # [Thanatos]; its boss keeps it
NO_WALL_LISTS = ["LID_コウカ"]   # [Hong Hua]; no Wandering Wall, her first black spell comes at A
TOMES = ["IID_アグネアの書", "IID_フィンブルの書"]   # [Agnea Tome], [Fimbulvetr Tome]

# >> the pool characters with no spell list, in the pool's order: each gets one <<
NEW_LIST_IDENTS = """
    Sot Fot Juf Dag Lyr Ish Mna Sol Cas Nom Lon Cir Che Shi Hyo Gan Gil Zen Znz Kar Bou Day Baa Bjo Bol Lec Maｄ Ara Hno Lin Ban Bre
    Qui Dra Coh Mhm Ver Gab Orp Kat Han
""".split()

NEW_LIST_PREFIX = "LID_魔法_"   # [magic]
NEW_LIST_RANKS = [(BLACK, 3), (BLACK, 5), (BLACK, 7), (BLACK, 9), (WHITE, 3), (WHITE, 5), (WHITE, 7), (WHITE, 9)]   # type, rank: black at D, C, B and A, then white
LOW_RANK_MAX = 6   # a new list's row at C+ or below wants a low spell
NO_FILL_IDENTS = ["Ism"]   # Eshmel's Prologue records stay without spells: he is no boss
ENEMY_LIST_SUFFIX = "_敵"   # [enemy]
GENERIC_LISTS = ["LID_汎用", "LID_無し"]   # [generic], [none]

USES_MAX, USES_MIN_LOW, USES_MIN_HIGH = 30, 5, 3   # a cast limit: the most, the least for a low spell, the least for a high one
SPELL_SALT = 0x5350454C4C53   # "SPELLS"
USES_SALT = 0x5553455300   # "USES"
RANK_NAMES = {1: "E", 2: "E+", 3: "D", 4: "D+", 5: "C", 6: "C+", 7: "B", 8: "B+", 9: "A", 10: "A+", 11: "S", 12: "S+"}
MODES = ("shuffle", "full")
LINES_PER_ENTRY = 10

T_LEARN, F_LEVEL, F_KIND, F_RANK, F_SKILL = "技能習得", "レベル", "技能タイプ", "技能レベル", "スキル"   # [skill learning], [level], [skill type], [skill level], [ability]
F_FORCE, F_EXCLUDE = "強制魔法", "除外魔法"   # [forced magic], [excluded magic]
F_USES, F_GRANT = "耐久", "付与スキル"   # [durability], [granted abilities]
H = gamedata_bin.HEADER


def rng_for(seed, key):
    """The generator of one draw, by its key: a list's name, a record's PID..."""
    return SplitMix64(seed ^ SPELL_SALT ^ fnv1a64(key.encode()))


# >> the catalogue <<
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
    """What a draw can give: the type's spells; enemies can also get the enemy-only copies."""
    out = [s for s in CATALOGUE if s.type == type_]
    if enemy:
        out += [s for s in EXTRA if s.type == type_ and s.name in _VARIANT_NAMES]
    return out


def pick(rng, cands):
    return cands[rng.next() % len(cands)]


def draw_list(seed, mode, name, slots):
    """A list's new spells, in its rows' order. slots: (level row, type, rank, vanilla Spell or None).
    The rank rows draw first, then the level rows."""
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
    """Each spell item becomes another of its type, none twice; other items stay, and so does a carried Thanatos."""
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
    return list(NEW_LIST_IDENTS) + ([KASUMI_SLOT] if kasumi else [])


def person_idents(kasumi):
    """Whose records and bosses change: the pool's, and Kumos's while my eshmel is in."""
    return list(POOL) + ([KASUMI_SLOT] if kasumi else [])


def _spell_line(entries):
    return "randomizer: spells:   " + entries


def _short(slots, spells):
    parts = {BLACK: [], WHITE: []}
    for (lv, t, rank, _), s in zip(slots, spells):
        parts[t].append(("Lv%d " % rank if lv else RANK_NAMES.get(rank, str(rank)) + " ") + (s.english if s else "-"))
    return " | ".join(", ".join(parts[t]) for t in (BLACK, WHITE) if parts[t])


# >> Growth.bin <<
def _learn_table(b):
    at = next((at for at, name in b.labels if name == T_LEARN), None)
    if at is None:
        return None, None
    t = next((t for t in b.tables() if t.name == T_LEARN), None)
    if t is None or t.depth != 2:
        return None, None
    return at, t


def apply_growth(data, seed, mode, kasumi=False, new_only=False):
    """Draws every spell list again and adds the new ones. Returns (bytes, log lines).
    new_only: only the new lists; for randomize_classes without randomize_spells, so that a magic class can attack."""
    b = gamedata_bin.GameDataBin(bytes(data))
    at, t = _learn_table(b)
    if t is None:
        return bytes(data), ["randomizer: Growth.bin: no level-up skill table: the spells are left as they are"]
    f = {n: t.field(n).off for n in (F_LEVEL, F_KIND, F_RANK, F_SKILL)}
    e = gamedata_edit.Editor(bytes(data))
    lines, redrawn, spells_n = [], 0, 0

    for name, recs in [] if new_only else t.groups:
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

        tpl = next(r for _, recs in groups for r in recs)   # a vanilla row; the new rows copy its other fields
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
        seed, "new lists for the classes" if new_only else mode, redrawn, spells_n, len(idents))
    return out, [head] + lines + ["randomizer: Growth.bin: spells (fnv1a64 %016x)" % fnv1a64(out)]


# >> Person.bin <<
def _array(b, at):
    """A list field's strings."""
    word, arr = b.u32(at), b.ptr(at + 8)
    return [] if arr is None else [b.string(arr + (word >> 16) * i) for i in range(word & 0xFFFF)]


def write_arrays(e, end, arrays):
    """New lists go to the end of the data: records can share one, so none is edited in place."""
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
    """The lists that teach a spell."""
    b = gamedata_bin.GameDataBin(bytes(growth_data))
    _, t = _learn_table(b)
    f = t.field(F_SKILL).off
    return {name for name, recs in t.groups if any(spell_by_sid(b.string(r + f)) for r in recs)}


def main_lists(b, t, idents):
    """{identifier: the list most of its records name}; never an enemy list, the first on a tie."""
    f_ident, f_lists = t.field(F_IDENT).off, t.field(F_LISTS).off
    counts = {}
    for rec in t.records():
        ident = b.string(rec + f_ident)
        if ident not in idents:
            continue
        for x in _array(b, rec + f_lists):
            if x and x not in GENERIC_LISTS and not x.endswith(ENEMY_LIST_SUFFIX):
                counts.setdefault(ident, {}).setdefault(x, 0)
                counts[ident][x] += 1

    out = {}
    for ident in idents:
        c = counts.get(ident)
        if c:
            best = max(c.values())
            out[ident] = next(x for x in c if c[x] == best)
    return out


def apply_person(data, seed, kasumi=False, new_only=False):
    """Adds the new lists to their characters' records and draws forced and excluded magic again. Returns (bytes, log lines).
    A record that teaches no spell gets its character's main list; new_only: the new lists alone."""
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
        if ident not in idents or (new_only and ident not in new_idents):
            continue
        pid = b.key(rec)
        lists = _array(b, rec + f_lists)
        own = [x for x in lists if x and x not in GENERIC_LISTS]
        if ident not in NO_FILL_IDENTS and ident in main and (ident in new_idents or not own) and main[ident] not in lists:
            arrays.append((rec + f_lists, lists + [main[ident]]))
            appended += 1

        for fld, key, allow in () if new_only else ((f_force, "強制魔法|", False), (f_excl, "除外魔法|", True)):   # [forced magic], [excluded magic]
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
    """{PID: identifier} of the pool characters' records: the bosses, on a map."""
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


# >> Item.bin <<
def draw_uses(seed):
    """{spell: cast limit}, in the catalogue's order; a copy takes its spell's."""
    rng = SplitMix64(seed ^ USES_SALT)
    out = {}
    for s in CATALOGUE:
        lo = USES_MIN_LOW if s.tier == LOW else USES_MIN_HIGH
        out[s.name] = lo + rng.next() % (USES_MAX + 1 - lo)
    for s in EXTRA:
        out[s.name] = out[s.base]
    return out


def apply_item(data, seed, mode, uses):
    """The tomes' spells (mode) and the cast limits (uses). Returns (bytes, log lines)."""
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


# >> Dispos/*.bin <<
def apply_dispos(data, seed, bosses):
    """Draws the bosses' spells on a map again; bosses: {PID: identifier}. Returns (bytes, spells changed)."""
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
