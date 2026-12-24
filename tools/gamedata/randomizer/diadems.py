"""Diadems ([fefw] randomize_diadems): Person.bin, Growth.bin, Skill.bin, Item.bin.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_diadems.cpp.

Every pool character loses its Diadems and draws 0 to 3 new ones, the same on all its records; Dagda always gets 3.
The Drake's treasures, the 96 relic weapons, all give Duality in the game; here they give one of the 14, left out of that draw.
So do the artifacts of Cai, Theodora, Bertrand and Orchel, which are treasures in the story.
Theirs works on enemies too, as Duality does in the game, so it is a record of its own.
Balor shows the treasures' one and 2 drawn, as copies that are only for display.
"""
import gamedata_bin
import gamedata_edit

from .common import F_FORCED, F_IDENT, PAIRS_PER_LINE, T_ITEM, T_SKILL, SplitMix64
from .units import KASUMI_SLOT, POOL

# >> the 14, in the draw's order; their English names follow <<
DIADEMS = ["SID_魂魄の天冠", "SID_使徒の天冠", "SID_大地の天冠", "SID_勝者の天冠", "SID_勇気の天冠", "SID_天秤の天冠", "SID_永遠の天冠",
           "SID_再生の天冠", "SID_束縛の天冠", "SID_孤高の天冠", "SID_献身の天冠", "SID_預言者の天冠", "SID_無明の天冠", "SID_賢者の天冠"]
DIADEM_NAMES = ["Duality", "Apostle", "Earth", "Victor", "Valor", "Balance", "Endless", "Revival", "Fetters", "Reflection",
                "Constancy", "Augur", "Fanatic", "Sagacity"]   # for the log

DIADEM_MARK = "の天冠"   # [Diadem of]; in every Diadem's key
VANILLA_TREASURE = "SID_魂魄の天冠"   # [Diadem of Duality]; what the treasures give in the game
TREASURE_SUFFIX = "[遺骸]"   # [remains]; ends the key of the treasures' own record
TREASURE_SALT = 0x5452454153555245   # "TREASURE"
RELIC_SKILL = "SID_遺骸"   # [remains]; marks a relic weapon
ENEMY_BLOCK = "SID_敵軍"   # [enemy army]; switches an ability off on enemies

# >> the lords' artifact Duality: the copies that work, and the hidden ones <<
# >> the hidden ones teach [fixed] once the story gives the artifact <<
ARTIFACT_WORKING = ("SID_魂魄の天冠[固定]", "SID_魂魄の天冠[オルヘル]")   # [fixed], [Orchel]
ARTIFACT_TRIGGERS = ("SID_魂魄の天冠[カイ]", "SID_魂魄の天冠[セオドラ]", "SID_魂魄の天冠[ベルトラン]")   # [Cai], [Theodora], [Bertrand]

DIADEM_ODDS = (35, 35, 20, 10)   # percent for 0, 1, 2 and 3 Diadems
DIADEM_FULL = {"Dag": 3}   # Dagda

# >> the lords keep their artifact Duality, as the treasures' Diadem <<
DIADEM_ARTIFACTS = {"Kai": ["SID_魂魄の天冠[カイ]", "SID_魂魄の天冠[固定]"], "Seo": ["SID_魂魄の天冠[セオドラ]", "SID_魂魄の天冠[固定]"],   # [Cai], [Theodora]
                    "Bel": ["SID_魂魄の天冠[ベルトラン]", "SID_魂魄の天冠[固定]"], "Orh": ["SID_魂魄の天冠[オルヘル]", "SID_魂魄の天冠[固定]"]}   # [Bertrand], [Orchel]

# >> Eshmel gets the Diadems of Solel's slot, because he inherits Solel's in the story <<
DIADEM_COPY = {"Ism": "Sol"}

DIADEM_BOSS = "Bal"   # Balor
DISPLAY_SUFFIX = "[バロール]"   # [Balor]; ends a display copy's key
DISPLAY_TEMPLATE = "SID_使徒の天冠[バロール]"   # [Diadem of the Apostle, Balor]
DISPLAY_ICON = "IconBlood_"

# >> what a display copy takes from its Diadem: the texts and the presentation <<
DISPLAY_FROM_BASE = ("名前", "ヘルプ", "引数0", "コンバット導入音", "発動エフェクト", "血印エフェクト", "命中エフェクト",   # [name], [help], [argument 0], [combat intro sound], [trigger effect], [blood mark effect], [hit effect]
                     "発射(移動)エフェクト", "着弾エフェクト", "状態エフェクト", "演出識別子", "演出ボイス", "発動サウンド")   # [launch (travel) effect], [impact effect], [status effect], [staging identifier], [staging voice], [trigger sound]

DIADEM_SALT = 0x44494144454D   # "DIADEM"
F_EQUIP = "装備スキル"   # [equipped abilities]
F_EFFECT = "付与効果スキル"   # [granted effects]
F_COLEARN = "同時習得スキル"   # [learnt together]
F_DISABLE = "無効スキル"   # [switched off by]
F_ICON = "表示アイコン"   # [icon]


def draw_treasure(seed):
    """Any of the 14."""
    return DIADEMS[SplitMix64(seed ^ TREASURE_SALT).next() % len(DIADEMS)]


def treasure_key(treasure):
    """What the treasures and artifacts give: the game's own when it is Duality, else their own record."""
    return treasure if treasure == VANILLA_TREASURE else treasure + TREASURE_SUFFIX


def draw_diadems(seed, idents, treasure):
    """{identifier: [Diadems]}: the characters in order, then Eshmel's copy, then Balor's display copies."""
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
    """Who draws: the pool, and Kumos's slot while my eshmel is in."""
    return list(POOL) + ([KASUMI_SLOT] if kasumi else [])


def diadem_name(key):
    base = key[:-len(DISPLAY_SUFFIX)] if key.endswith(DISPLAY_SUFFIX) else key
    return DIADEM_NAMES[DIADEMS.index(base)] if base in DIADEMS else key


def diadem_lines(seed, draws, treasure):
    """As the runtime logs it."""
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
    """The draw takes the place of a record's first Diadem, or goes to the end. Returns (bytes, records changed).
    An artifact's working copy becomes the treasures' Diadem, once."""
    tkey = treasure_key(treasure)
    b = gamedata_bin.GameDataBin(bytes(data))
    t = next(iter(b.tables()))
    f_ident, f_forced = t.field(F_IDENT).off, t.field(F_FORCED).off
    lists = []   # record, its new abilities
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
    """The rows that teach a Diadem go, except the artifacts', and the rows after them move up. Returns (bytes, rows removed)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = next((t for t in b.tables() if t.name == "技能習得"), None)   # [skill learning]
    if t is None or t.depth != 2:
        return bytes(data), 0
    f_skill = t.field("スキル").off   # [ability]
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

        e.copy_ptrs(copies)   # reads every source first: a row is the source of the one before it
        for at in clears:
            e.clear_ptr(at)
        go = first + 0x30 * g
        e.u32(go + 0x10, (e.u32(go + 0x10) & 0xFFFF) | len(keep) << 16)
        removed += len(recs) - len(keep)
    return (e.build(), removed) if removed else (bytes(data), 0)


def apply_skill_diadems(data, suffix=DISPLAY_SUFFIX):
    """Adds a display copy of each Diadem that has none. Returns (bytes, keys added).
    It is DISPLAY_TEMPLATE with the Diadem's own texts, effects and icon."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table("スキル")   # [ability]
    recs = {b.key(r): r for r in t.records()}
    tpl = recs.get(DISPLAY_TEMPLATE)
    want = [d for d in DIADEMS if d in recs and d + suffix not in recs]
    if tpl is None or not want:
        return bytes(data), []

    from_base = [f for f in t.fields if f.name in DISPLAY_FROM_BASE]
    f_icon = t.field("表示アイコン").off   # [icon]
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
    """Each relic gives the treasures' Diadem instead of Duality. Returns (bytes, relics changed)."""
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
    """A list field: the size of an element, and where each one is."""
    word, arr = b.u32(at), b.ptr(at + 8)
    return word >> 16, [] if arr is None else [arr + (word >> 16) * i for i in range(word & 0xFFFF)]


def _blocks_enemies(b, group):
    """Whether a 無効スキル [switched off by] group names the enemy army."""
    _, at = _elements(b, group)
    return any(b.string(x) == ENEMY_BLOCK for x in at)


def apply_skill_treasure(data, treasure):
    """The treasures' own Diadem, unless it is Duality; it also works on enemies. Returns (bytes, records added, artifacts changed).
    An effect of it that is switched off on enemies gets a copy that is not; the lords' hidden artifacts then teach it."""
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
    new = [(treasure, tkey)] + [(k, k + TREASURE_SUFFIX) for k in copies]   # source, key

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

    # >> the new lists: where, the element's size, its elements (source, new key or None) <<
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
