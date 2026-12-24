"""Stats and growth rates ([fefw] randomize_stats, randomize_growths): one draw per character, carried to all its records.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_stats.cpp.

    shuffle        the character's own values change places
    redistribute   its own total, split anew
    random         a total near its own (bases 20 and growths 40 either way), split at random
    class          the same kind of total, split by the class line: what its classes grow and need, the boons and the banes

HP is never part of the split. Each record keeps its own difference to the base record, so a story buff stays a buff.
The difficulty offsets follow the attack stat, and Prologue Ch. 2's flamelords and Lind have a ceiling on attack
and defence.
"""
import gamedata_bin

from .common import F_AID, F_CLASS, F_GENDER, F_IDENT, F_REUSE, SplitMix64, fnv1a64
from . import classes as rc

STATS = ["HP", "力", "魔力", "技", "速さ", "幸運", "守備", "魔防", "魅力"]   # HP, [Str], [Mag], [Dex], [Spd], [Lck], [Def], [Res], [Cha]; in the files' order
STAT_NAMES = ["HP", "Str", "Mag", "Dex", "Spd", "Lck", "Def", "Res", "Cha"]
HP, STR, MAG, DEX, SPD, LCK, DEF, RES, CHA = range(9)
BASE_BLOCK, GROWTH_BLOCK = 0, 4   # Person.bin: which block of s16 stats
OFFSET_BLOCKS = (1, 2, 3)   # the difficulty offsets; Normal, Hard and Lunatic, most likely
JOB_BONUS_BLOCK = 1   # Job.bin: a class's flat bonus

# >> Prologue Ch. 2's flamelords and Lind: on each difficulty, Strength and Magic are at most CEILING above the vanilla attack <<
# >> record: vanilla class, class plan (level, class); classes.CLASS_NAMES has the English <<
CEILING = 13
CEILING_RECORDS = {
    "PID_SC00_05_カイ": ("JID_オリハルディア", [(1, "JID_無職"), (5, "JID_飛駝兵"), (20, "JID_軽騎兵"), (35, "JID_バーディンガー"),   # [Cai]
                                             (45, "JID_オリハルディア"), (55, "JID_ザ・キャバリアー")]),
    "PID_SC00_05_ディートリヒ": ("JID_ソードマスター", [(1, "JID_無職"), (5, "JID_闘士"), (20, "JID_剣士"), (35, "JID_シドー"),   # [Dietrich]
                                                 (45, "JID_ソードマスター"), (55, "JID_ザ・ブレイド")]),
    "PID_SC00_05_セオドラ": ("JID_ホーリーランサー", [(1, "JID_無職"), (5, "JID_兵士"), (20, "JID_重装歩兵"), (35, "JID_ガーディアン"),   # [Theodora]
                                                (45, "JID_ホーリーランサー")]),
    "PID_SC00_05_レダ": ("JID_踊り子", [(1, "JID_無職"), (5, "JID_猟兵"), (20, "JID_ローグ"), (35, "JID_レンジャー"),   # [Leda]
                                      (45, "JID_シャドーシーカー"), (55, "JID_ジ・アプサラス")]),
    "PID_SC00_05_リンド": ("JID_ハイエピタフ", []),   # [Lind]
}

# >> their Defence is at most DEFENCE_MARGIN above the player team's best Strength, their Resistance above its best Magic <<
DEFENCE_MARGIN = 2
TEAM_RECORDS = {
    "PID_イシュマール": ("JID_ガーディアン", [(1, "JID_無職"), (5, "JID_兵士"), (20, "JID_重装歩兵"), (35, "JID_ガーディアン"),   # [Eshmel]
                                         (45, "JID_ホーリーランサー"), (55, "JID_ザ・トライデント")]),
    "PID_コウカ": ("JID_ウァテス", [(1, "JID_無職"), (5, "JID_呪い師"), (20, "JID_シャーマン"), (35, "JID_ウァテス"), (45, "JID_ドルイド")]),   # [Hong Hua]
    "PID_トロイア": ("JID_バトルモンク", [(1, "JID_無職"), (5, "JID_呪い師"), (20, "JID_プリースト"), (35, "JID_ビショップ"),   # [Troy]
                                       (45, "JID_バトルモンク")]),
}

F_LEVEL = "固定成長"   # [fixed level]
JOB_MOD_BLOCK = 4   # Job.bin: a class's growth modifiers
MODES = ["off", "shuffle", "redistribute", "random", "class"]
OFF, SHUFFLE, REDISTRIBUTE, RANDOM, CLASS = range(5)


class Kind:
    """A split's step, a stat's least and most, how far the total can move, HP's range."""

    def __init__(self, key, step, floor, cap, window, hp_lo, hp_hi):
        self.key, self.step, self.floor, self.cap, self.window, self.hp_lo, self.hp_hi = key, step, floor, cap, window, hp_lo, hp_hi


# >> the game's own ranges <<
BASES = Kind("bases", 1, 1, 15, 20, 22, 32)
GROWTHS = Kind("growths", 5, 5, 70, 40, 30, 70)
RANDOM_WEIGHT = 8   # redistribute and random: weights from 1 to this
W_FLOOR, NUDGE = 10, 10   # class: a stat's least weight, and what a boon adds

# >> class: extra Defence weight for a magic line; mages could not survive a hit <<
MAGE_DEF_NUDGE = 15
CLASS_JITTER = 15   # class: up to this much more weight, at random
HP_MID, HP_SHIFT = 15, 5   # class: HP moves a step for every 5 the line's HP is above or below 15
SWORD_PICK = (STR, DEX)   # the sword's second stat, drawn per character
LINE_TYPES = 7   # the weapon and magic types: classes.TYPES 0-6

# >> the stats each type's boon or bane points to; None is the sword's draw <<
BOON_STATS = [[SPD, None], [STR, DEF], [STR, HP], [DEX, STR], [STR, SPD], [MAG, RES], [MAG, RES], [], [DEX, LCK], [STR, DEX],
              [DEF, HP], [SPD, RES], [CHA, LCK]]
STATS_SALT = 0x5354415453   # "STATS"
H = gamedata_bin.HEADER


def mode_of(name):
    return MODES.index(name or "off")


def rng_for(seed, key):
    return SplitMix64(seed ^ STATS_SALT ^ fnv1a64(key.encode()))


def stat_fields(t, block):
    """Where a record has the block's stats."""
    return [[f for f in t.fields if f.name == n and f.type == "s16"][block].off for n in STATS]


def read_stats(b, rec, offs):
    return [int.from_bytes(b.d[H + rec + o:H + rec + o + 2], "little", signed=True) for o in offs]


def job_mods(job_data):
    """Returns ({class: growth modifiers}, {class: tier})."""
    b = gamedata_bin.GameDataBin(bytes(job_data))
    t = b.table(rc.T_JOB)
    offs = stat_fields(t, JOB_MOD_BLOCK)
    tier = t.field("ランク").off
    return {b.key(r): read_stats(b, r, offs) for r in t.records()}, {b.key(r): b.d[H + r + tier] for r in t.records()}


def job_bonuses(job_data):
    """Returns {class: flat bonuses}."""
    b = gamedata_bin.GameDataBin(bytes(job_data))
    t = b.table(rc.T_JOB)
    offs = stat_fields(t, JOB_BONUS_BLOCK)
    return {b.key(r): read_stats(b, r, offs) for r in t.records()}


def level_stat(base, growth, plan, own, level, mods, bonus, s):
    """A stat at this level, levelled up through the class plan, plus own's flat bonus."""
    tot = base[s] * 100
    for lv in range(1, level):
        cls = own
        for at, k in plan:
            if at <= lv:
                cls = k
        tot += growth[s] + mods.get(cls, [0] * len(STATS))[s]
    return (tot + 50) // 100 + bonus.get(own, [0] * len(STATS))[s]


class Profile:
    """The class mode's weights, one per split stat, and how far HP leans."""

    def __init__(self, weights, hp):
        self.weights, self.hp = weights, hp


def line_types(line, jobs):
    """The weapon and magic types the line needs, and every type it needs or is strong in."""
    js = [jobs.by_key[k] for k in line if k in jobs.by_key]
    needed = [i for i in range(LINE_TYPES) if any(j.least[i] for j in js)]
    used = [i for i in rc.BOON_TYPES if any(j.least[i] or j.apt[i] > 0 for j in js)]
    return needed, used


def profile(line, mods, boons, banes, sword, needed=(), used=None):
    """The weights from the line's classes, the types it needs, its boons and its banes; used None -> every boon counts."""
    lm = [mods[k] for k in line if k in mods]
    cls = [sum(max(0, m[s]) for m in lm) // len(lm) if lm else 0 for s in range(len(STATS))]

    nudge = [0] * len(STATS)
    for types, sign in ((needed, 1), ([i for i in boons if used is None or i in used], 1), (banes, -1)):
        for i in types:
            for s in BOON_STATS[i]:
                nudge[sword if s is None else s] += sign * NUDGE

    weights = [max(1, W_FLOOR + cls[s] + nudge[s]) for s in range(STR, len(STATS))]
    if weights[MAG - STR] > weights[0]:
        weights[DEF - STR] += MAGE_DEF_NUDGE
    return Profile(weights, cls[HP] + nudge[HP])


def allocate(rng, units, weights, floor, cap, share=False):
    """Each stat gets the floor, then (share) its part by weight, then the rest goes one step at a time."""
    vals = [floor] * len(weights)
    left = units - floor * len(weights)
    if share and left > 0:
        total = sum(weights)
        for i, w in enumerate(weights):
            add = min(cap - vals[i], left * w // total)
            vals[i] += add
        left -= sum(vals) - floor * len(weights)

    while left > 0:
        open_ = [i for i in range(len(weights)) if vals[i] < cap]
        if not open_:
            break
        r = rng.next() % sum(weights[i] for i in open_)
        for i in open_:
            if r < weights[i]:
                break
            r -= weights[i]
        vals[i] += 1
        left -= 1
    return vals


def shuffle_order(rng, n):
    """New stat i takes old stat order[i]."""
    order = list(range(n))
    for i in range(n - 1):
        j = i + rng.next() % (n - i)
        order[i], order[j] = order[j], order[i]
    return order


def draw_vector(mode, kind, vanilla, prof, rng):
    if mode == SHUFFLE:
        order = shuffle_order(rng, len(STATS) - 1)
        return [vanilla[HP]] + [vanilla[1 + k] for k in order]
    hp = vanilla[HP]
    if mode in (RANDOM, CLASS):
        hp = kind.hp_lo + kind.step * (rng.next() % ((kind.hp_hi - kind.hp_lo) // kind.step + 1))
        if mode == CLASS:
            hp = min(kind.hp_hi, max(kind.hp_lo, hp + kind.step * ((prof.hp - HP_MID) // HP_SHIFT)))

    units = sum(vanilla[1:]) // kind.step
    if mode in (RANDOM, CLASS):
        w = kind.window // kind.step
        units += rng.next() % (2 * w + 1) - w

    if mode == CLASS:
        weights = [w + rng.next() % CLASS_JITTER for w in prof.weights]
    else:
        weights = [1 + rng.next() % RANDOM_WEIGHT for _ in range(len(STATS) - 1)]
    vals = allocate(rng, units, weights, kind.floor // kind.step, kind.cap // kind.step, mode == CLASS)
    return [hp] + [u * kind.step for u in vals]


def stats_line(ident, parts):
    """As the runtime logs it."""
    def show(v):
        return "%d | %s (%d)" % (v[HP], " ".join(str(x) for x in v[1:]), sum(v[1:]))
    return "randomizer: stats:   %s: %s" % (ident, "; ".join("%s %s -> %s" % (k, show(a), show(b)) for k, a, b in parts))


def primary(v):
    """The attack stat: Strength or Magic, whichever is higher."""
    return STR if v[STR] >= v[MAG] else MAG


def move_offsets(o, growths, order, before, after):
    """Shuffled growths: in their order; else Strength and Magic swap when the attack stat changed."""
    if growths == SHUFFLE and order is not None:
        return [o[HP]] + [o[1 + k] for k in order]
    if primary(before) != primary(after):
        o = list(o)
        o[STR], o[MAG] = o[MAG], o[STR]
    return list(o)


def apply_person(data, seed, stats, growths, job_data, classes=False, kasumi=False):
    """Returns (bytes, log lines); stats and growths are modes, job_data is the vanilla Job.bin."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(rc.T_PERSON)
    f = {n: t.field(n).off for n in (F_IDENT, F_GENDER, F_AID, F_REUSE, F_CLASS)}
    apt_f = [rc.typed_field(t, n, "s8").off for n in rc.TYPES]

    blocks = [(BASES, stats, stat_fields(t, BASE_BLOCK)), (GROWTHS, growths, stat_fields(t, GROWTH_BLOCK))]
    offset_blocks = [stat_fields(t, k) for k in OFFSET_BLOCKS]
    mods, tiers = job_mods(job_data)
    jobs = rc.Jobs(job_data) if CLASS in (stats, growths) else None
    idents = rc.class_idents(kasumi) + (rc.BOSS_IDENTS if classes else [])
    recs, base = rc.own_records(b, t, f, idents)

    out = bytearray(data)
    lines, n_recs, drawn, moved = [], 0, 0, 0
    lines_of = {}
    for ident in idents:
        rs = recs.get(ident)
        if not rs:
            continue

        first = base.get(ident, rs[0])
        prof = None
        if CLASS in (stats, growths):
            sword = SWORD_PICK[rng_for(seed, "statline|" + ident).next() % len(SWORD_PICK)]
            if classes:
                d = rc.draw_character(seed, ident, jobs, b.d[H + first + f[F_GENDER]] == rc.FEMALE)
                line, boons, banes = [d.line[tier] for tier in range(1, rc.DIVINE + 1)], d.boons, d.banes
            else:
                line = rc.own_classes(b, f, rs, jobs)
                apt = [int.from_bytes(b.d[H + first + o:H + first + o + 1], "little", signed=True) for o in apt_f]
                boons = [i for i in rc.BOON_TYPES if apt[i] > 0]
                banes = [i for i in rc.BOON_TYPES if apt[i] < 0]
            prof = profile(line, mods, boons, banes, sword, *line_types(line, jobs))

        parts, touched = [], set()
        for kind, mode, offs in blocks:
            if mode == OFF:
                continue
            ref = read_stats(b, first, offs)
            if not any(ref):
                ref = next((v for v in (read_stats(b, r, offs) for r in rs) if any(v)), None)
            if ref is None:
                continue

            new = draw_vector(mode, kind, ref, prof, rng_for(seed, kind.key + "|" + ident))
            parts.append((kind.key, ref, new))
            for rec in rs:
                v = read_stats(b, rec, offs)
                if not any(v):
                    continue
                for s, o in enumerate(offs):
                    x = max(0, new[s] + v[s] - ref[s])
                    out[H + rec + o:H + rec + o + 2] = x.to_bytes(2, "little", signed=True)
                touched.add(rec)

        if parts:
            drawn += 1
            n_recs += len(touched)
            lines.append(stats_line(ident, parts))
            if classes and any(b.key(r) in CEILING_RECORDS or b.key(r) in TEAM_RECORDS for r in rs):
                if jobs is None:
                    jobs = rc.Jobs(job_data)
                d = rc.draw_character(seed, ident, jobs, b.d[H + first + f[F_GENDER]] == rc.FEMALE)
                lines_of[ident] = d.line

            # >> the difficulty offsets follow the draw <<
            by = {k: (ref, new) for k, ref, new in parts}
            before, after = by.get(GROWTHS.key) or by[BASES.key]
            order = shuffle_order(rng_for(seed, GROWTHS.key + "|" + ident), len(STATS) - 1) \
                if growths == SHUFFLE and GROWTHS.key in by else None
            for rec in rs:
                changed = False
                for offs in offset_blocks:
                    o = read_stats(b, rec, offs)
                    if not any(o):
                        continue
                    n = move_offsets(o, growths, order, before, after)
                    if n != o:
                        for s, x in zip(offs, n):
                            out[H + rec + s:H + rec + s + 2] = x.to_bytes(2, "little", signed=True)
                        changed = True
                moved += changed

    capped, capped_recs, caps = 0, 0, None
    if drawn:
        capped, capped_recs, caps = apply_ceiling(b, t, f, out, mods, tiers, job_bonuses(job_data), lines_of)
    out = bytes(out)
    head = "randomizer: stats: seed %d: bases %s, growths %s: %d characters" % (seed, MODES[stats], MODES[growths], drawn)
    return out, [head] + lines + [
        "randomizer: Person.bin: Prologue Ch. 2 ceiling: %d stats capped on %d records%s" % (
            capped, capped_recs, " (Def <= %d, Res <= %d)" % caps if caps else ""),
        "randomizer: Person.bin: stats on %d records, difficulty offsets moved on %d (fnv1a64 %016x)" % (n_recs, moved, fnv1a64(out))]


def apply_ceiling(b, t, f, out, mods, tiers, bonus, lines_of):
    """Lowers CEILING_RECORDS' offsets where they pass a ceiling. b: the vanilla stats; out: the drawn ones.
    Returns (stats capped, records, (Defence cap, Resistance cap) or None)."""
    f_level = t.field(F_LEVEL).off
    base_f, growth_f = stat_fields(t, BASE_BLOCK), stat_fields(t, GROWTH_BLOCK)
    offset_f = [stat_fields(t, k) for k in OFFSET_BLOCKS]
    nb = gamedata_bin.GameDataBin(bytes(out))

    def plan_of(rec, plan):
        line = lines_of.get(b.string(rec + f[F_IDENT]))
        if line is None:
            return plan
        return [(at, k if tiers.get(k, 0) == 0 else line[max(tiers.get(k, 1), 1)]) for at, k in plan]

    def drawn_at_level(rec, own, plan, stats):
        level = b.d[H + rec + f_level]
        nbase, ngrowth = read_stats(nb, rec, base_f), read_stats(nb, rec, growth_f)
        return [level_stat(nbase, ngrowth, plan_of(rec, plan), b.string(rec + f[F_CLASS]) or own, level, mods, bonus, s) for s in stats]

    team = [drawn_at_level(rec, *TEAM_RECORDS[b.key(rec)], (STR, MAG)) for rec in t.records() if b.key(rec) in TEAM_RECORDS]
    caps = (max(x[0] for x in team) + DEFENCE_MARGIN, max(x[1] for x in team) + DEFENCE_MARGIN) if team else None

    capped = recs_n = 0
    for rec in t.records():
        pid = b.key(rec)
        if pid not in CEILING_RECORDS:
            continue
        own, plan = CEILING_RECORDS[pid]
        level = b.d[H + rec + f_level]
        vb, vg = read_stats(b, rec, base_f), read_stats(b, rec, growth_f)
        vanilla = [level_stat(vb, vg, plan, own, level, mods, bonus, s) for s in (STR, MAG)]
        drawn_ = drawn_at_level(rec, own, plan, (STR, MAG, DEF, RES))

        changed = False
        for offs in offset_f:
            vo, no = read_stats(b, rec, offs), read_stats(nb, rec, offs)
            cap = max(vanilla[0] + vo[STR], vanilla[1] + vo[MAG]) + CEILING
            limits = [(STR, cap), (MAG, cap)] + ([(DEF, caps[0]), (RES, caps[1])] if caps else [])
            for i, (s, limit) in enumerate(limits):
                over = drawn_[i] + no[s] - limit
                if over > 0:
                    x = no[s] - over
                    o = offs[s]
                    out[H + rec + o:H + rec + o + 2] = x.to_bytes(2, "little", signed=True)
                    capped += 1
                    changed = True
        recs_n += changed
    return capped, recs_n, caps
