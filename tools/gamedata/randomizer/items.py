# SPDX-License-Identifier: GPL-3.0-or-later
"""Items ([fefw] randomize_chests): the item pool, and the dungeon chests (GameData/HubDispos/*.bin). The runtime:
runtime/games/ObeliskChamber/randomizer/randomizer_items.cpp.

The pool (owner, 2026-12-02), from Item.bin `アイテム` in file order: the weapons (種類 0-4, base forms only: no ＋N copy) and the
other items a player can hold and use (shields, staves, masks, accessories, healing, linking and status items, stat boosters and
manuals, archives and tomes, licences). Left out: spells (種類 5, 6), monster and skill attacks (7), IID_無し (15); in 種類 14 the
Chest Key, ores, crates, money, food and gifts, ingredients, relic items, sell-for-gold and quest items, Magic Echo, props (用途
NOT_POOL_USES); every item with a NOT_POOL_FLAGS bit (internal, cutscene prop, story copy, subquest item, key item); a map's or story's
own variant of an item (an ID with VARIANT_MARKS after its IID_); the mount charms (every item of an Item.bin `抽選` group named
"<mount>_友好LV_<n>", MOUNT_DRAW_MARK). Legendary, relic and Dark boss weapons and the lords' own weapons are in.

The dungeon chests: in each HubDispos file's `オブジェクト` table, an object of `タイプ` CHEST_TYPE holds 1-2 item IDs in `タイプ引数`
(string[]). Each slot draws a weapon or another item, half and half, then one of them, uniformly; a weapon is always a base form. A chest
holding a key item (Item.bin フラグ with all of KEY_FLAGS: the Divine class-change items, Key of the Diadem) stays as it is, so the
player keeps the vanilla Divine unlocks and Diadem keys; so does a chest whose item array another object shares. Subquest pickups are
`タイプ` 4: never touched. Every chest has a generator of its own (the seed, CHEST_SALT and "chest|<file name>|<n>", n its place among
the file's chests), so one chest's draw never moves another's.
"""
import gamedata_bin
import gamedata_edit

from .common import SplitMix64, fnv1a64

T_ITEM, T_DRAW, T_OBJECT = "アイテム", "抽選", "オブジェクト"
F_KIND, F_USE, F_FLAGS, F_DRAW_ITEM = "種類", "用途", "フラグ", "アイテム"
F_TYPE, F_ARGS = "タイプ", "タイプ引数"
WEAPON_KINDS = 5                          # 種類 0-4: sword, lance, axe, bow, gauntlets
NOT_POOL_KINDS = (5, 6, 7, 15)            # black and white spells, monster and skill attacks, IID_無し
OTHER_KINDS = (13, 14)                    # equipment (shields, staves, masks, accessories) and consumables
NOT_POOL_USES = (12, 13, 17, 18, 19, 20, 21, 22, 23, 24, 25)   # 種類 14: see the module's docstring
# フラグ bits: 0x1 and 0x10 internal, 0x4 cutscene prop, 0x100 a story's copy, 0x2000 a subquest's item (key items have 0x31)
NOT_POOL_FLAGS = 0x1 | 0x4 | 0x10 | 0x100 | 0x2000
KEY_FLAGS = 0x31
VARIANT_MARKS = ("_", "（", "[")
UPGRADE_MARK = "＋"
MOUNT_DRAW_MARK = "_友好LV_"
CHEST_TYPE = 1
CHEST_SALT = 0x434845535453               # "CHESTS"
HUB_DISPOS = "HubDispos"


class ItemPool:
    """Item.bin's pool: `weapons` and `others` (keys, file order), and `flags` of every item (key -> フラグ)."""

    def __init__(self, data):
        b = gamedata_bin.GameDataBin(bytes(data))
        t = b.table(T_ITEM)
        fk, fu, ff = (t.field(n).off for n in (F_KIND, F_USE, F_FLAGS))
        mounts = set()
        d = next((x for x in b.tables() if x.name == T_DRAW), None)
        if d is not None:
            fi = d.field(F_DRAW_ITEM).off
            for name, recs in d.groups:
                if name and MOUNT_DRAW_MARK in name:
                    mounts.update(b.string(r + fi) for r in recs)
        self.weapons, self.others, self.flags = [], [], {}
        for r in t.records():
            key = b.key(r)
            kind, use, flags = b.d[gamedata_bin.HEADER + r + fk], b.d[gamedata_bin.HEADER + r + fu], b.u32(r + ff)
            self.flags[key] = flags
            if kind in NOT_POOL_KINDS or flags & NOT_POOL_FLAGS or key in mounts:
                continue
            if any(m in key[4:] for m in VARIANT_MARKS):
                continue
            if kind < WEAPON_KINDS:
                if UPGRADE_MARK not in key:
                    self.weapons.append(key)
            elif kind in OTHER_KINDS and not (kind == 14 and use in NOT_POOL_USES):
                self.others.append(key)

    def draw(self, rng):
        """One item: a weapon or another item, half and half, then one of them."""
        group = self.weapons if rng.next() % 2 == 0 else self.others
        return group[rng.next() % len(group)]

    def is_key(self, key):
        return (self.flags.get(key, 0) & KEY_FLAGS) == KEY_FLAGS


def chest_rng(seed, name, n):
    return SplitMix64(seed ^ CHEST_SALT ^ fnv1a64(("chest|%s|%d" % (name, n)).encode()))


def pool_line(pool):
    return "randomizer: chests: pool of %d weapons and %d other items" % (len(pool.weapons), len(pool.others))


def apply_chests(data, seed, pool, name):
    """A HubDispos file (`name`: its file name, Dng_001.bin) with its chests drawn again. Returns (bytes, [(old items, new items)] for
    each chest drawn, [old items] for each chest kept)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = next((x for x in b.tables() if x.name == T_OBJECT), None)
    if t is None:
        return bytes(data), [], []
    ft, fa = t.field(F_TYPE).off, t.field(F_ARGS).off
    recs = list(t.records())
    users = {}
    for r in recs:
        arr = b.ptr(r + fa + 8)
        if arr is not None:
            users[arr] = users.get(arr, 0) + 1
    e, drawn, kept, n = None, [], [], 0
    for r in recs:
        if b.d[gamedata_bin.HEADER + r + ft] != CHEST_TYPE:
            continue
        word, arr = b.u32(r + fa), b.ptr(r + fa + 8)
        count, es = word & 0xFFFF, word >> 16
        old = [b.string(arr + es * i) for i in range(count)] if arr is not None else []
        rng = chest_rng(seed, name, n)
        n += 1
        if not old or None in old or any(pool.is_key(k) for k in old) or users.get(arr, 0) > 1:
            kept.append(old)
            continue
        new = [pool.draw(rng) for _ in old]
        if e is None:
            e = gamedata_edit.Editor(bytes(data))
        for i, k in enumerate(new):
            e.set_ptr(arr + es * i, k)
        drawn.append((old, new))
    return (e.build() if e is not None else bytes(data)), drawn, kept


def chests_line(rel, drawn, kept, out):
    """The log line of one file: its chests' new items, chest by chest (a + b), and how many were kept."""
    return "randomizer: %s: %d chests drawn again%s%s (fnv1a64 %016x)" % (
        rel, len(drawn), " (%s)" % ", ".join(" + ".join(new) for _, new in drawn) if drawn else "",
        ", %d with a key item kept" % len(kept) if kept else "", fnv1a64(out))
