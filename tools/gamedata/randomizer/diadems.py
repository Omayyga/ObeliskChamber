# SPDX-License-Identifier: GPL-3.0-or-later
"""Diadems ([fefw] randomize_diadems): Person.bin, Growth.bin, Skill.bin. The runtime:
runtime/games/ObeliskChamber/randomizer/randomizer_diadems.cpp."""
import gamedata_bin
import gamedata_edit

from .common import PAIRS_PER_LINE, SplitMix64
from .units import F_IDENT, KASUMI_SLOT, POOL

# Diadems ([fefw] randomize_diadems, its own switch). A Diadem is a skill SID_<x>の天冠 in a character's forced skills (Person.bin
# 強制スキル), base and story records alike; the game also has variants (Cai's, Theodora's, Beltran's, Orhel's, a "fixed" one on story
# bosses, Eshmel's, Balor's), and a few levels-up rows that teach one (Growth.bin 技能習得: LID_セオドラ, LID_オルヘル_敵). Every Diadem
# of a pool character or Eshmel (any skill whose key has DIADEM_MARK; not the lords' artifact Duality, DIADEM_ARTIFACTS) is
# randomised away, the Growth.bin rows too, and each character (one draw
# per identifier, the same on every record of it) gets 0-3 of DIADEMS (DIADEM_ODDS, in percent; no repeats), at the place of its first
# vanilla one. A character may draw the one it had. The draw leaves out TREASURE_DIADEM, the one the Drake's treasures give: the 96
# relic weapons (装備スキル SID_遺骸) all grant Duality (the weapons step will make that one random). Dagda's slot always gets 3 (his
# boss had 3). Balor (not in the pool) gets TREASURE_DIADEM and 2 drawn, as display-only variants like his vanilla three (key +
# DISPLAY_SUFFIX: no trigger, no effect, an IconBlood_ icon); Skill.bin gains one for each Diadem that has none, made from
# DISPLAY_TEMPLATE. The draws have a generator of their own (seed ^ DIADEM_SALT), so the unit swaps never change.
DIADEMS = ["SID_魂魄の天冠", "SID_使徒の天冠", "SID_大地の天冠", "SID_勝者の天冠", "SID_勇気の天冠", "SID_天秤の天冠", "SID_永遠の天冠",
           "SID_再生の天冠", "SID_束縛の天冠", "SID_孤高の天冠", "SID_献身の天冠", "SID_預言者の天冠", "SID_無明の天冠", "SID_賢者の天冠"]
DIADEM_NAMES = ["Duality", "Apostle", "Earth", "Victor", "Valor", "Balance", "Endless", "Revival", "Fetters", "Reflection",
                "Constancy", "Augur", "Fanatic", "Sagacity"]       # the English names (Skill.msbt MSID_*Crown), for the log
DIADEM_MARK = "の天冠"
TREASURE_DIADEM = "SID_魂魄の天冠"
DIADEM_ODDS = (35, 35, 20, 10)          # 0, 1, 2, 3 Diadems
DIADEM_FULL = {"Dag": 3}
# The lords' Duality comes from their artifacts, Drake's treasures in the story (owner): it stays (the weapons step will make it the
# treasures' random Diadem). Their 同時習得 [固定] stays with it; Theodora's level-up row for hers too.
DIADEM_ARTIFACTS = {"Kai": ["SID_魂魄の天冠[カイ]", "SID_魂魄の天冠[固定]"], "Seo": ["SID_魂魄の天冠[セオドラ]", "SID_魂魄の天冠[固定]"],
                    "Bel": ["SID_魂魄の天冠[ベルトラン]", "SID_魂魄の天冠[固定]"], "Orh": ["SID_魂魄の天冠[オルヘル]", "SID_魂魄の天冠[固定]"]}
# Eshmel (the protagonist, not in the unit pool): his Diadem (Augur, in three story-flag variants) is randomised too, to the Diadems
# of Solel's slot (owner: he inherits Solel's in the story); a copy, no draw of its own
DIADEM_COPY = {"Ism": "Sol"}
DIADEM_BOSS = "Bal"
DISPLAY_SUFFIX = "[バロール]"
DISPLAY_TEMPLATE = "SID_使徒の天冠[バロール]"
DISPLAY_ICON = "IconBlood_"
# what a display-only variant takes from its Diadem (the game's three have their Diadem's): the text and the presentation
DISPLAY_FROM_BASE = ("名前", "ヘルプ", "引数0", "コンバット導入音", "発動エフェクト", "血印エフェクト", "命中エフェクト",
                     "発射(移動)エフェクト", "着弾エフェクト", "状態エフェクト", "演出識別子", "演出ボイス", "発動サウンド")
DIADEM_SALT = 0x44494144454D            # "DIADEM"
F_FORCED = "強制スキル"


def draw_diadems(seed, idents):
    """{identifier: [Diadem keys]} for the characters `idents` (in this order), DIADEM_COPY's (copies) and Balor (last; his are
    display-only variants)."""
    rng = SplitMix64(seed ^ DIADEM_SALT)
    pool = [d for d in DIADEMS if d != TREASURE_DIADEM]

    def pick(n):
        p = list(pool)
        for i in range(n):
            j = i + rng.next() % (len(p) - i)
            p[i], p[j] = p[j], p[i]
        return p[:n]

    out = {}
    for ident in idents:
        if ident in DIADEM_FULL:
            n = DIADEM_FULL[ident]
        else:
            r, n = rng.next() % 100, 0
            while r >= DIADEM_ODDS[n]:
                r -= DIADEM_ODDS[n]
                n += 1
        out[ident] = pick(n)
    for ident, src in DIADEM_COPY.items():
        if src in out:
            out[ident] = list(out[src])
    out[DIADEM_BOSS] = [d + DISPLAY_SUFFIX for d in [TREASURE_DIADEM] + pick(2)]
    return out


def diadem_idents(kasumi):
    """The characters whose Diadems are drawn, in order: the pool, then Kumos's slot while the second Eshmel is in."""
    return list(POOL) + ([KASUMI_SLOT] if kasumi else [])


def diadem_name(key):
    base = key[:-len(DISPLAY_SUFFIX)] if key.endswith(DISPLAY_SUFFIX) else key
    return DIADEM_NAMES[DIADEMS.index(base)] if base in DIADEMS else key


def diadem_lines(seed, draws):
    """The log lines of the draw: a summary, then the characters ten to a line."""
    counts = [0, 0, 0, 0]
    for ident, ds in draws.items():
        if ident != DIADEM_BOSS:
            counts[min(len(ds), 3)] += 1
    lines = ["randomizer: diadems: seed %d: %d characters (0: %d, 1: %d, 2: %d, 3: %d), the treasures' %s left out of the draw" % (
        seed, sum(counts), counts[0], counts[1], counts[2], counts[3], diadem_name(TREASURE_DIADEM))]
    items = ["%s %s" % (ident, "+".join(diadem_name(d) for d in ds) or "-") for ident, ds in draws.items()]
    for i in range(0, len(items), PAIRS_PER_LINE):
        lines.append("randomizer: diadems:   " + ", ".join(items[i:i + PAIRS_PER_LINE]))
    return lines


def apply_diadems(data, draws):
    """Person.bin with each drawn character's Diadems: on every record of it, the forced skills (強制スキル, data[]: 16-byte elements,
    a pointer to the key string and 8 bytes the game fills in) lose every Diadem but its artifact's (DIADEM_ARTIFACTS) and get the
    draw where the first one removed was (else at the end). Changed lists are written anew at the end of the data. Returns (bytes,
    records changed)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = next(iter(b.tables()))
    f_ident, f_forced = t.field(F_IDENT).off, t.field(F_FORCED).off
    lists = []      # (record, [skills])
    for rec in t.records():
        ds = draws.get(b.string(rec + f_ident))
        if ds is None:
            continue
        word, arr = b.u32(rec + f_forced), b.ptr(rec + f_forced + 8)
        skills = [] if arr is None else [b.string(arr + (word >> 16) * i) for i in range(word & 0xFFFF)]
        own = DIADEM_ARTIFACTS.get(b.string(rec + f_ident), ())
        gone = [DIADEM_MARK in (s or "") and s not in own for s in skills]
        kept = [s for s, g in zip(skills, gone) if not g]
        at = sum(1 for g in gone[:gone.index(True)] if not g) if True in gone else len(kept)
        new = kept[:at] + list(ds) + kept[at:]
        if new != skills:
            lists.append((rec, new))
    if not lists:
        return bytes(data), 0
    e = gamedata_edit.Editor(bytes(data))
    end = b.data_size
    e.insert(end, bytes(sum(16 * len(new) for _, new in lists)))
    for rec, new in lists:
        e.u32(rec + f_forced, len(new) | 16 << 16)
        if new:
            e.set_ptr(rec + f_forced + 8, end)
        else:
            e.clear_ptr(rec + f_forced + 8)
            e.data[rec + f_forced + 8:rec + f_forced + 16] = bytes(8)
        for i, s in enumerate(new):
            e.set_ptr(end + 16 * i, s)
        end += 16 * len(new)
    return e.build(), len(lists)


def apply_growth_diadems(data):
    """Growth.bin without the level-up rows (技能習得) that teach a Diadem (but a lord's artifact one, DIADEM_ARTIFACTS): the rows
    after one move up and the list's count drops. Returns (bytes, rows removed)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = next((t for t in b.tables() if t.name == "技能習得"), None)
    if t is None or t.depth != 2:
        return bytes(data), 0
    f_skill = t.field("スキル").off
    artifacts = {k for ks in DIADEM_ARTIFACTS.values() for k in ks}
    first = b.ptr(next(at for at, name in b.labels if name == "技能習得") + 0x28)
    e = gamedata_edit.Editor(bytes(data))
    removed = 0
    for g, (_, recs) in enumerate(t.groups):
        keep = [r for r in recs if DIADEM_MARK not in (b.string(r + f_skill) or "") or b.string(r + f_skill) in artifacts]
        if len(keep) == len(recs):
            continue
        copies, clears = [], []
        for j, src in enumerate(keep):
            dst = recs[j]
            if dst == src:
                continue
            e.data[dst + 0x20:dst + t.rec_size] = b.d[gamedata_bin.HEADER + src + 0x20:gamedata_bin.HEADER + src + t.rec_size]
            for o in range(0x20, t.rec_size, 8):
                if src + o in b.ptrs:
                    copies.append((dst + o, src + o))
                elif dst + o in b.ptrs:
                    clears.append(dst + o)
        e.copy_ptrs(copies)         # every source read before any is written (a row is the source of the one before it)
        for at in clears:
            e.clear_ptr(at)
        go = first + 0x30 * g
        e.u32(go + 0x10, (e.u32(go + 0x10) & 0xFFFF) | len(keep) << 16)
        removed += len(recs) - len(keep)
    return (e.build(), removed) if removed else (bytes(data), 0)


def apply_skill_diadems(data, suffix=DISPLAY_SUFFIX):
    """Skill.bin with a display-only variant (key + `suffix`) of every Diadem that has none: a copy of DISPLAY_TEMPLATE with the
    Diadem's own DISPLAY_FROM_BASE fields and its IconBlood_ icon, after the last record of スキル (labelled, as every record is).
    Returns (bytes, keys added)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table("スキル")
    recs = {b.key(r): r for r in t.records()}
    tpl = recs.get(DISPLAY_TEMPLATE)
    want = [d for d in DIADEMS if d in recs and d + suffix not in recs]
    if tpl is None or not want:
        return bytes(data), []
    from_base = [f for f in t.fields if f.name in DISPLAY_FROM_BASE]
    f_icon = t.field("表示アイコン").off
    H = gamedata_bin.HEADER
    end = list(t.records())[-1] + t.rec_size
    row = max(b.u32(r + 0x14) >> 16 for r in t.records())
    count = len(list(t.records()))
    e = gamedata_edit.Editor(bytes(data))
    e.u32(next(at for at, name in b.labels if name == "スキル") + 0x10, (count + len(want)) << 16)
    e.insert(end, bytes(b.d[H + tpl:H + tpl + t.rec_size]) * len(want))
    for i, d in enumerate(want):
        rec, base = end + t.rec_size * i, recs[d]
        copies = [(rec + o, tpl + o) for o in range(0, t.rec_size, 8) if tpl + o in b.ptrs]
        e.copy_ptrs(copies)
        e.u32(rec + 0x10, 0x10000 | (count + i))
        e.u32(rec + 0x14, (row + 1 + i) << 16 | (b.u32(tpl + 0x14) & 0xFFFF))
        e.set_ptr(rec + 8, d + suffix)
        for f in from_base:
            e.data[rec + f.off:rec + f.off + f.size] = b.d[H + base + f.off:H + base + f.off + f.size]
            for o in range(f.off - f.off % 8, f.off + f.size, 8):
                if base + o in b.ptrs:
                    e.copy_ptr(rec + o, base + o)
                elif rec + o in e.vals:
                    e.clear_ptr(rec + o)
        e.set_ptr(rec + f_icon, DISPLAY_ICON + d)
        e.add_label(rec, d + suffix)
    return e.build(), [d + suffix for d in want]
