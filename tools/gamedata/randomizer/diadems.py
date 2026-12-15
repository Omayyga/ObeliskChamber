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
# vanilla one. A character may draw the one it had. Dagda's slot always gets 3 (his boss had 3).
# The Drake's treasures' Diadem (owner, 2026-11-28 and 2026-12-15): the 96 relic weapons (Item.bin 装備スキル RELIC_SKILL) all grant
# VANILLA_TREASURE (Duality); one of the 14 is drawn for them instead (draw_treasure, its own generator: seed ^ TREASURE_SALT) and
# left out of the characters' draw. Unless it is Duality, the treasures and the lords' artifact Duality (the working copies
# ARTIFACT_WORKING on their records, and what the flag-bound ARTIFACT_TRIGGERS teach) give the treasure Diadem's own record, key +
# TREASURE_SUFFIX: a copy of the Diadem that works on enemies too (owner: "always works"), as Duality does in the game; where an
# effect part (付与効果スキル) is switched off on enemies (a 無効スキル group naming ENEMY_BLOCK), the copy grants a copy of that part
# without the group. No vanilla record changes (the boss Cetus keeps his Valor as it is). Balor (not in the pool) gets the treasure
# Diadem and 2 drawn, as display-only variants like his vanilla three (key + DISPLAY_SUFFIX: no trigger, no effect, an IconBlood_
# icon); Skill.bin gains one for each Diadem that has none, made from DISPLAY_TEMPLATE. The draws have a generator of their own
# (seed ^ DIADEM_SALT), so the unit swaps never change.
DIADEMS = ["SID_魂魄の天冠", "SID_使徒の天冠", "SID_大地の天冠", "SID_勝者の天冠", "SID_勇気の天冠", "SID_天秤の天冠", "SID_永遠の天冠",
           "SID_再生の天冠", "SID_束縛の天冠", "SID_孤高の天冠", "SID_献身の天冠", "SID_預言者の天冠", "SID_無明の天冠", "SID_賢者の天冠"]
DIADEM_NAMES = ["Duality", "Apostle", "Earth", "Victor", "Valor", "Balance", "Endless", "Revival", "Fetters", "Reflection",
                "Constancy", "Augur", "Fanatic", "Sagacity"]       # the English names (Skill.msbt MSID_*Crown), for the log
DIADEM_MARK = "の天冠"
VANILLA_TREASURE = "SID_魂魄の天冠"     # what the Drake's treasures give in the game
TREASURE_SUFFIX = "[遺骸]"              # the treasure Diadem's own record: key + this
TREASURE_SALT = 0x5452454153555245      # "TREASURE"
RELIC_SKILL = "SID_遺骸"                # in a relic weapon's 装備スキル
ENEMY_BLOCK = "SID_敵軍"                # a 無効スキル group naming it switches the skill off on enemies
# the lords' artifact Duality: the copies that work (Orhel's from the start, [固定] on the later story records), and the flag-bound
# hidden ones that teach [固定] (同時習得スキル) once the story gives the lord the artifact
ARTIFACT_WORKING = ("SID_魂魄の天冠[固定]", "SID_魂魄の天冠[オルヘル]")
ARTIFACT_TRIGGERS = ("SID_魂魄の天冠[カイ]", "SID_魂魄の天冠[セオドラ]", "SID_魂魄の天冠[ベルトラン]")
DIADEM_ODDS = (35, 35, 20, 10)          # 0, 1, 2, 3 Diadems
DIADEM_FULL = {"Dag": 3}
# The lords' Duality comes from their artifacts, Drake's treasures in the story (owner): it stays, as the treasure Diadem (see above).
# Their 同時習得 [固定] stays with it; Theodora's level-up row for hers too.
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
F_EQUIP = "装備スキル"
F_EFFECT = "付与効果スキル"
F_COLEARN = "同時習得スキル"
F_DISABLE = "無効スキル"
F_ICON = "表示アイコン"
T_ITEM = "アイテム"
T_SKILL = "スキル"


def draw_treasure(seed):
    """The Diadem the Drake's treasures give: any of the 14."""
    return DIADEMS[SplitMix64(seed ^ TREASURE_SALT).next() % len(DIADEMS)]


def treasure_key(treasure):
    """The skill the treasures and the lords' artifacts give: the game's own when it is Duality, else the treasure's own record."""
    return treasure if treasure == VANILLA_TREASURE else treasure + TREASURE_SUFFIX


def draw_diadems(seed, idents, treasure):
    """{identifier: [Diadem keys]} for the characters `idents` (in this order), DIADEM_COPY's (copies) and Balor (last; his are
    display-only variants). `treasure`: draw_treasure's, left out."""
    rng = SplitMix64(seed ^ DIADEM_SALT)
    pool = [d for d in DIADEMS if d != treasure]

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
    out[DIADEM_BOSS] = [d + DISPLAY_SUFFIX for d in [treasure] + pick(2)]
    return out


def diadem_idents(kasumi):
    """The characters whose Diadems are drawn, in order: the pool, then Kumos's slot while the second Eshmel is in."""
    return list(POOL) + ([KASUMI_SLOT] if kasumi else [])


def diadem_name(key):
    base = key[:-len(DISPLAY_SUFFIX)] if key.endswith(DISPLAY_SUFFIX) else key
    return DIADEM_NAMES[DIADEMS.index(base)] if base in DIADEMS else key


def diadem_lines(seed, draws, treasure):
    """The log lines of the draw: a summary, then the characters ten to a line."""
    counts = [0, 0, 0, 0]
    for ident, ds in draws.items():
        if ident != DIADEM_BOSS:
            counts[min(len(ds), 3)] += 1
    lines = ["randomizer: diadems: seed %d: %d characters (0: %d, 1: %d, 2: %d, 3: %d), the treasures' %s left out of the draw" % (
        seed, sum(counts), counts[0], counts[1], counts[2], counts[3], diadem_name(treasure))]
    items = ["%s %s" % (ident, "+".join(diadem_name(d) for d in ds) or "-") for ident, ds in draws.items()]
    for i in range(0, len(items), PAIRS_PER_LINE):
        lines.append("randomizer: diadems:   " + ", ".join(items[i:i + PAIRS_PER_LINE]))
    return lines


def apply_diadems(data, draws, treasure):
    """Person.bin with each drawn character's Diadems: on every record of it, the forced skills (強制スキル, data[]: 16-byte elements,
    a pointer to the key string and 8 bytes the game fills in) lose every Diadem but its artifact's (DIADEM_ARTIFACTS) and get the
    draw where the first one removed was (else at the end); an artifact's working copy (ARTIFACT_WORKING) becomes the treasure's
    (treasure_key; once, where the first was). Changed lists are written anew at the end of the data. Returns (bytes, records
    changed)."""
    tkey = treasure_key(treasure)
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
        if tkey != VANILLA_TREASURE:
            new = [tkey if x in ARTIFACT_WORKING else x for x in new]
            new = [x for i, x in enumerate(new) if x != tkey or tkey not in new[:i]]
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


def apply_item_diadems(data, treasure):
    """Item.bin: every relic (装備スキル naming RELIC_SKILL) grants treasure_key(treasure) where it granted VANILLA_TREASURE (the
    list's element now points to that key; nothing moves). Returns (bytes, relics changed)."""
    tkey = treasure_key(treasure)
    if tkey == VANILLA_TREASURE:
        return bytes(data), 0
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(T_ITEM)
    f_equip = t.field(F_EQUIP).off
    e = gamedata_edit.Editor(bytes(data))
    n = 0
    for rec in t.records():
        word, arr = b.u32(rec + f_equip), b.ptr(rec + f_equip + 8)
        if arr is None:
            continue
        at = [arr + (word >> 16) * i for i in range(word & 0xFFFF)]
        skills = [b.string(x) for x in at]
        if RELIC_SKILL not in skills or VANILLA_TREASURE not in skills:
            continue
        for x, s in zip(at, skills):
            if s == VANILLA_TREASURE:
                e.set_ptr(x, tkey)
        n += 1
    return (e.build(), n) if n else (bytes(data), 0)


def _elements(b, at):
    """The elements of the list field at data offset `at`: (element size, [element offsets])."""
    word, arr = b.u32(at), b.ptr(at + 8)
    return word >> 16, [] if arr is None else [arr + (word >> 16) * i for i in range(word & 0xFFFF)]


def _blocks_enemies(b, group):
    """Whether the 無効スキル group (an element: a list of skill keys) names ENEMY_BLOCK."""
    _, at = _elements(b, group)
    return any(b.string(x) == ENEMY_BLOCK for x in at)


def apply_skill_treasure(data, treasure):
    """Skill.bin, unless the treasures keep Duality: the treasure Diadem's own record (treasure_key: a copy of the Diadem) and a copy
    (key + TREASURE_SUFFIX) of each of its effect parts (付与効果スキル) that a 無効スキル group switches off on enemies (ENEMY_BLOCK),
    without those groups, granted by the copy in their place; the hidden lords' variants (ARTIFACT_TRIGGERS) teach the treasure
    record where they taught ARTIFACT_WORKING's. New records go after the last of スキル (labelled), new lists at the end of the data.
    Returns (bytes, records added, variants changed)."""
    tkey = treasure_key(treasure)
    if tkey == VANILLA_TREASURE:
        return bytes(data), 0, 0
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(T_SKILL)
    recs = {b.key(r): r for r in t.records()}
    if treasure not in recs or tkey in recs:
        return bytes(data), 0, 0
    f_effect, f_colearn, f_disable, f_icon = (t.field(f).off for f in (F_EFFECT, F_COLEARN, F_DISABLE, F_ICON))
    _, eff_at = _elements(b, recs[treasure] + f_effect)
    effects = [b.string(x) for x in eff_at]
    copies = [k for k in effects if k in recs and any(_blocks_enemies(b, g) for g in _elements(b, recs[k] + f_disable)[1])]
    new = [(treasure, tkey)] + [(k, k + TREASURE_SUFFIX) for k in copies]       # (source, key)
    H, size = gamedata_bin.HEADER, t.rec_size
    end = list(t.records())[-1] + size
    row = max(b.u32(r + 0x14) >> 16 for r in t.records())
    count = len(list(t.records()))
    grow = size * len(new)

    def mv(o):
        return o + grow if o >= end else o
    e = gamedata_edit.Editor(bytes(data))
    e.u32(next(at for at, name in b.labels if name == T_SKILL) + 0x10, (count + len(new)) << 16)
    e.insert(end, b"".join(bytes(b.d[H + recs[src]:H + recs[src] + size]) for src, _ in new))
    for i, (src, key) in enumerate(new):
        rec = end + size * i
        e.copy_ptrs([(rec + o, mv(recs[src] + o)) for o in range(0, size, 8) if recs[src] + o in b.ptrs])
        e.u32(rec + 0x10, 0x10000 | (count + i))
        e.u32(rec + 0x14, (row + 1 + i) << 16 | (b.u32(recs[src] + 0x14) & 0xFFFF))
        e.set_ptr(rec + 8, key)
        e.add_label(rec, key)
    e.set_ptr(end + f_icon, DISPLAY_ICON + treasure)
    # the new lists: (field offset in the edited data, element size, [(source element, key to point to or None)])
    lists = []
    for i, (src, _) in enumerate(new):
        es, groups = _elements(b, recs[src] + f_disable)
        if any(_blocks_enemies(b, g) for g in groups):
            lists.append((end + size * i + f_disable, es, [(g, None) for g in groups if not _blocks_enemies(b, g)]))
    if copies:
        es, at = _elements(b, recs[treasure] + f_effect)
        lists.append((end + f_effect, es, [(x, k + TREASURE_SUFFIX if k in copies else None) for x, k in zip(at, effects)]))
    triggers = 0
    for k in ARTIFACT_TRIGGERS:
        if k not in recs:
            continue
        es, at = _elements(b, recs[k] + f_colearn)
        keys = [b.string(x) for x in at]
        if any(x in ARTIFACT_WORKING for x in keys):
            lists.append((mv(recs[k] + f_colearn), es, [(x, tkey if s in ARTIFACT_WORKING else None) for x, s in zip(at, keys)]))
            triggers += 1
    pos = b.data_size + grow
    e.insert(pos, bytes(sum(es * len(els) for _, es, els in lists)))
    for at, es, els in lists:
        e.u32(at, len(els) | es << 16)
        if not els:
            e.clear_ptr(at + 8)
            e.data[at + 8:at + 16] = bytes(8)
            continue
        e.set_ptr(at + 8, pos)
        for src, key in els:
            e.data[pos:pos + es] = b.d[H + src:H + src + es]
            e.copy_ptrs([(pos + o, mv(src + o)) for o in range(0, es, 8) if src + o in b.ptrs])
            if key is not None:
                e.set_ptr(pos, key)
            pos += es
    return e.build(), len(new), triggers
