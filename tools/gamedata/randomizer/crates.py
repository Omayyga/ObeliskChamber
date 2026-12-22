# SPDX-License-Identifier: GPL-3.0-or-later
"""Crates ([fefw] randomize_crates): what each crate opens into, GameData/Item.bin. The runtime:
runtime/games/ObeliskChamber/randomizer/randomizer_crates.cpp.

How a crate works. A crate is an item (Item.bin `アイテム`, 種類 14 用途 17) whose `抽選グループ` names a group of Item.bin's `抽選`
table, of its own name; opening it gives ONE item of that group, picked by the rows' weights (`比重`; no crate row has a condition,
`条件`). The 22 crates each have their own group. Facility.bin's theatre rewards (劇場報酬 アイテム抽選) draw a gift from the Gift Box's
group too, so they follow it (owner, 2026-12-20).

What changes (owner, 2026-12-20, docs/randomizer/HANDOFF.md "### Crate randomisation"): what a crate opens into is random but tied to
its kind. A weapon's rank is the pool's (ItemPool.rank: its highest rank need) in letter bands (band(): E, D, C, B, A), but a
SPECIAL weapon (a legendary, relic or lord's own, items.py STRONG_FLAGS, or one with no real price, a Dark weapon) is A whatever it
needs (owner, 2026-12-20: many are personal weapons of rank E; "Count them as A"); weapons are the pool's (base forms, the lords' own
as their unbound copies, so apply_unbound must follow).
  - WEAPON_CRATES: every weapon row draws a pool weapon of the crate's bands (no weapon twice in a crate), a shield or staff row (用途
    EQUIPMENT_USES) one of the pool's of its 用途; any other row (the Simple crate's Lucky Coin) stays. The Simple and Quality crates get
    an extra Cleansing Blade row (CLEANSING) at their own weight ("practically vital to Part 3"; the band draws never give it there).
  - SMITHY_BOXES: every row draws a pool weapon of the box's bands (so never a special one) that has a forged copy at the box's
    level, and gives that copy (no weapon twice); then an extra row of the Cleansing Blade's copy at that level, at the box's least
    weight.
  - KIND_CRATES: the items of the crate's kind (KindRule) it lacks join it, at its least weight above 0, a weight 0 row ("never")
    gets that weight too; then the weights are shuffled among the rows (Fisher-Yates).
  - SHUFFLE_CRATES (the luxury food crates: their vanilla rare set kept): the weights are shuffled among the rows.
  - MIXED_CRATES: every row (its weight kept) is the pool's weighted draw (anything: class items included, weapons base forms).
A group that gains rows grows in place: its new rows go right after its last (a copy of it, then its own item, weight, index), and the
table's line numbers (each group's and row's sheet line, +0x14's high half) move down by the rows added before them, as a fresh export
would number them. One generator per crate ("crate|<group>"), so one crate's draw never moves another's.
"""
import struct

import gamedata_bin
import gamedata_edit

from .common import T_ITEM, SplitMix64, fnv1a64
from .items import F_DRAW_ITEM, STRONG_FLAGS, T_DRAW, UNPRICED

F_WEIGHT, F_STUFF = "比重", "素材"
CRATE_SALT = 0x435241544553               # "CRATES"
CLEANSING = "IID_清めの剣"                 # the Cleansing Blade
E, D, C, B, A = range(5)                  # rank bands: E (rank 1-2), D (3-4), C (5-6), B (7-8), A (9-10)
EQUIPMENT_USES = (26, 27)                 # 種類 13: shields, staves
# group: (bands, the Cleansing Blade row's weight or 0)
WEAPON_CRATES = {
    "質素な武具箱": ((E, D), 7),           # Simple Weapon Crate
    "良質な武具箱": ((D, C), 2),           # Quality Weapon Crate
    "高級な武具箱": ((C, B, A), 0),        # Luxury Weapon Crate
    "ダ・ミナの武具箱": ((B, A), 0),       # Da Mina Crate
}
# group: (bands, forged level)
SMITHY_BOXES = {
    "技巧青銅武具箱": ((E,), 3),           # Bronze Smithy Box
    "技巧鉄武具箱": ((D,), 3),             # Iron Smithy Box
    "技巧ダ・ミナの武具箱": ((C,), 2),     # Da Mina Smithy Box
    "技巧武具箱": ((C, D), 2),             # Craft Smithy Box
}
MATERIALS, OTHERS = "materials", "others"
# group: (the pool list, 用途, 素材 or None, key prefix, key suffix, a key prefix it must not have)
KIND_CRATES = {
    "肉箱": (MATERIALS, 20, 0, "", "", ""),                            # Meat Crate: the meats
    "魚箱": (MATERIALS, 20, 1, "", "", ""),                            # Fish Crate: the fish
    "野菜箱": (MATERIALS, 20, 2, "", "", ""),                          # Vegetable Crate: the vegetables
    "鉱石箱": (MATERIALS, 13, None, "", "", ""),                       # Ore Crate: the ores
    "祝品箱": (MATERIALS, 19, None, "", "", ""),                       # Gift Box: the gifts and cooked food (the Garums too)
    "書箱": (OTHERS, 15, None, "", "術書", "IID_秘蔵の"),              # Manual Crate: the manuals
    "秘蔵の書箱": (OTHERS, 15, None, "IID_秘蔵の", "術書", ""),        # Treatise Crate: the treatises
    "指輪箱": (OTHERS, 29, None, "", "の指輪", ""),                    # Ring Crate: the rings
    "宝珠箱": (OTHERS, 29, None, "", "の宝珠", ""),                    # Gem Box: the gems
}
SHUFFLE_CRATES = ("高級肉箱", "高級魚箱", "高級野菜箱")               # the luxury food crates
MIXED_CRATES = ("流れの木箱", "謎の箱")                                # Washed-Up Crate, Mystery Box
ROWS_PER_LINE = 40                        # the game's log keeps 30 lines of a kind: the 22 crates fit in 26
H = gamedata_bin.HEADER


def band(rank):
    """A rank need's letter band: E 0 (1-2), D 1 (3-4), C 2 (5-6), B 3 (7-8), A 4 (9-10)."""
    return (rank - 1) // 2


def crate_band(pool, key):
    """A pool weapon's band for the crates: A for a special weapon (STRONG_FLAGS, or no real price), else its rank's."""
    if pool.flags[key] & STRONG_FLAGS or pool.price[key] <= UNPRICED:
        return A
    return band(pool.rank[key])


def crate_rng(seed, group):
    return SplitMix64(seed ^ CRATE_SALT ^ fnv1a64(("crate|%s" % group).encode()))


def pick(rng, candidates, used):
    """One of `candidates` not in `used` (all of them when every one is), noted in `used`."""
    fresh = [k for k in candidates if k not in used] or candidates
    k = fresh[rng.next() % len(fresh)]
    used.add(k)
    return k


def shuffle(rng, weights):
    """Fisher-Yates, in place."""
    for i in range(len(weights) - 1, 0, -1):
        j = rng.next() % (i + 1)
        weights[i], weights[j] = weights[j], weights[i]


def kind_items(pool, stuff, rule):
    """The pool's items of a KindRule, in pool order. stuff: Item.bin 素材 by key."""
    which, use, material, prefix, suffix, not_prefix = rule
    return [k for k in (pool.materials if which == MATERIALS else pool.others)
            if pool.use[k] == use and (material is None or stuff.get(k) == material) and k.startswith(prefix) and
            k.endswith(suffix) and not (not_prefix and k.startswith(not_prefix))]


def draw_crate(rng, group, rows, pool, stuff):
    """A crate's new rows [(item, weight)] from its vanilla ones."""
    rows = [list(r) for r in rows]
    if group in WEAPON_CRATES:
        bands, cleansing = WEAPON_CRATES[group]
        weapons = [w for w in pool.weapons if crate_band(pool, w) in bands and w != CLEANSING]
        used = set()
        for r in rows:
            k = r[0]
            if pool.kind.get(k, 255) < 5:
                r[0] = pick(rng, weapons, used)
            elif pool.kind.get(k) == 13 and pool.use[k] in EQUIPMENT_USES:
                r[0] = pick(rng, [x for x in pool.others if pool.kind[x] == 13 and pool.use[x] == pool.use[k]], used)
        if cleansing and CLEANSING in pool.copies:
            rows.append([CLEANSING, cleansing])
    elif group in SMITHY_BOXES:
        bands, level = SMITHY_BOXES[group]
        weapons = [w for w in pool.weapons if crate_band(pool, w) in bands and level in pool.copies[w] and w != CLEANSING]
        used = set()
        for r in rows:
            r[0] = pool.copies[pick(rng, weapons, used)][level]
        if level in pool.copies.get(CLEANSING, {}):
            rows.append([pool.copies[CLEANSING][level], min(w for _, w in rows)])
    elif group in KIND_CRATES:
        least = min((w for _, w in rows if w), default=1)
        for r in rows:
            r[1] = r[1] or least
        have = {k for k, _ in rows}
        rows += [[k, least] for k in kind_items(pool, stuff, KIND_CRATES[group]) if k not in have]
        weights = [w for _, w in rows]
        shuffle(rng, weights)
        for r, w in zip(rows, weights):
            r[1] = w
    elif group in SHUFFLE_CRATES:
        weights = [w for _, w in rows]
        shuffle(rng, weights)
        for r, w in zip(rows, weights):
            r[1] = w
    elif group in MIXED_CRATES:
        for r in rows:
            r[0] = pool.weighted(rng)
    return [tuple(r) for r in rows]


def apply_crates(data, seed, pool):
    """Item.bin with every crate's group drawn again (see the module's rules). Returns (bytes, [(group, [(item, weight)], vanilla row
    count)]) in the table's group order."""
    b = gamedata_bin.GameDataBin(bytes(data))
    d = next((x for x in b.tables() if x.name == T_DRAW), None)
    t = next((x for x in b.tables() if x.name == T_ITEM), None)
    if d is None or t is None or d.depth != 2:
        return bytes(data), []
    fi, fw = d.field(F_DRAW_ITEM).off, d.field(F_WEIGHT).off
    fs = t.field(F_STUFF).off
    stuff = {b.key(r): b.d[H + r + fs] for r in t.records()}
    at = next(o for o, name in b.labels if name == T_DRAW)
    first = b.ptr(at + 0x28)
    known = set(WEAPON_CRATES) | set(SMITHY_BOXES) | set(KIND_CRATES) | set(SHUFFLE_CRATES) | set(MIXED_CRATES)
    crates, plans = [], {}
    for g, (name, recs) in enumerate(d.groups):
        if name not in known or not recs:
            continue
        old = [(b.string(r + fi), struct.unpack_from("<H", b.d, H + r + fw)[0]) for r in recs]
        if None in (k for k, _ in old):
            continue
        new = draw_crate(crate_rng(seed, name), name, old, pool, stuff)
        crates.append((name, new, len(old)))
        if new != old:
            plans[g] = new
    if not plans:
        return bytes(data), crates
    e = gamedata_edit.Editor(bytes(data))
    groups = d.groups
    added = [len(plans[g]) - len(groups[g][1]) if g in plans else 0 for g in range(len(groups))]
    # every in-place write before the first insert (an insert moves the bytes after it, written or not): the grown groups' counts
    # (+0x10's high half) and the line numbers (+0x14's high half) of the headers and rows after a grown group's
    shift = 0
    for g, (name, recs) in enumerate(groups):
        o = first + 0x30 * g
        if added[g]:
            e.u32(o + 0x10, ((len(recs) + added[g]) & 0xFFFF) << 16 | (b.u32(o + 0x10) & 0xFFFF))
        if shift:
            for x in [o] + recs:
                v = b.u32(x + 0x14)
                e.u32(x + 0x14, (((v >> 16) + shift) & 0xFFFF) << 16 | (v & 0xFFFF))
        shift += added[g]
    for g in sorted(plans, key=lambda g: groups[g][1][0], reverse=True):   # the last first: an insert moves only what follows it
        recs, new = groups[g][1], plans[g]
        for r, (item, weight) in zip(recs, new):
            if b.string(r + fi) != item:
                e.set_ptr(r + fi, item)
            struct.pack_into("<H", e.data, r + fw, weight)
        extra = new[len(recs):]
        if not extra:
            continue
        last = recs[-1]
        end = last + d.rec_size
        e.insert(end, bytes(e.data[last:end]) * len(extra))
        ptrs = [o for o in range(0, d.rec_size, 8) if last + o in e.vals]
        line = e.u32(last + 0x14)
        for i, (item, weight) in enumerate(extra):
            r = end + d.rec_size * i
            e.copy_ptrs([(r + o, last + o) for o in ptrs])
            e.set_ptr(r + fi, item)
            struct.pack_into("<H", e.data, r + fw, weight)
            e.u32(r + 0x10, (e.u32(last + 0x10) & 0xFFFF0000) | (len(recs) + i))
            e.u32(r + 0x14, (((line >> 16) + 1 + i) & 0xFFFF) << 16 | (line & 0xFFFF))
    return e.build(), crates


def crate_lines(crates, out, per_line=ROWS_PER_LINE):
    """The log lines: each crate's rows (item weight), ROWS_PER_LINE a line, then the summary."""
    lines = []
    for name, rows, n in crates:
        parts = [rows[i:i + per_line] for i in range(0, len(rows), per_line)]
        for i, part in enumerate(parts):
            lines.append("randomizer: crates: %s%s: %s" % (name, " (%d/%d)" % (i + 1, len(parts)) if len(parts) > 1 else "",
                                                          ", ".join("%s %d" % r for r in part)))
    lines.append("randomizer: Item.bin: %d crates drawn again, %d rows added (fnv1a64 %016x)" % (
        len(crates), sum(len(r) - n for _, r, n in crates), fnv1a64(out)))
    return lines
