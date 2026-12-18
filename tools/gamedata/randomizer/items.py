# SPDX-License-Identifier: GPL-3.0-or-later
"""Items ([fefw] randomize_chests, randomize_shops, randomize_boxdrops, randomize_townitems): the item pool, the dungeon chests
(GameData/HubDispos/*.bin), the shops (Item.bin `店`), the breakable boxes' drops (Dungeon.bin) and the towns' sparkling pickups (Hub.bin). The runtime: runtime/games/ObeliskChamber/randomizer/
randomizer_items.cpp.

The pool (owner, 2026-12-02), from Item.bin `アイテム` in file order: the weapons (種類 0-4, base forms only: no ＋N copy) and the
other items a player can hold and use (shields, staves, masks, accessories, healing, linking and status items, stat boosters and
manuals, archives and tomes, licences). Left out: spells (種類 5, 6), monster and skill attacks (7), IID_無し (15); in 種類 14 the
Chest Key, ores, crates, money, food and gifts, ingredients, relic items, sell-for-gold and quest items, Magic Echo, props (用途
NOT_POOL_USES); every item with a NOT_POOL_FLAGS bit (internal, cutscene prop, story copy, subquest item, key item); a map's or story's
own variant of an item (an ID with VARIANT_MARKS after its IID_); the mount charms (every item of an Item.bin `抽選` group named
"<mount>_友好LV_<n>", MOUNT_DRAW_MARK). Legendary, relic and Dark boss weapons and the lords' own weapons are in. A lord's own weapon
(Item.bin フラグ LORD_FLAG: Answerer, the Star Spear, Mahadu's Spear, Zalmoxis and their copies) is bound to its lord: given to the
party it never reached the inventory (owner's test, 2026-12-11: the Star Spear from Dng_040's rest point). So the pool holds an
unbound copy of each in its place (unbound_key(): the same record but its key, LORD_FLAG cleared and its forge target, 錬成先, the
next copy; apply_unbound() adds them to Item.bin) and every draw hands out the copies; the lords keep their own.

The WEIGHTED draw (owner, 2026-12-14: a kind of item must not weigh more because the game has more of it): a category by WEIGHTS (per
mille), then one of its sub-groups (equal), then one of its items (equal); an empty category is left out of the sum. The categories:
weapons (by type, 種類 0-4; base forms), equipment (the others of 種類 13, by 用途: shields, staves, masks, accessories), consumables (the
others of 種類 14, by 用途: healing, linking, status items, licences, stat boosters, manuals/archives/tomes), materials (the material
groups), VALUABLES (種類 14 of 用途 VALUABLE_USES, by 用途: the Chest Key, crates, sell-for-gold items and the Magic Echo Shard; with the
pool's flag and variant exclusions, and never an item with USELESS_MARK, the manures) and CLASS ITEMS (種類 14 of 用途 LICENCE_USE outside
the others: the 8 Divine class-change items, the Dancer's Necklace, the Elephant License; never one with a CLASS_OUT_FLAGS bit or a
variant). weighted() draws them all (subquests, gifts that are not weapons, town pickups); chest_draw() by CHEST_WEIGHTS: no materials
and no valuables (owner, 2026-12-14: "Keep it strictly to items / weapons"), class items still at 3 %.

The dungeon chests: in each HubDispos file's `オブジェクト` table, an object of `タイプ` CHEST_TYPE holds 1-2 item IDs in `タイプ引数`
(string[]). Each slot is a chest draw (chest_draw()); a weapon is always a base form. A chest
holding a key item (Item.bin フラグ with all of KEY_FLAGS: the Divine class-change items, Key of the Diadem) stays as it is, so the
player keeps the vanilla Divine unlocks and Diadem keys; so does a chest whose item array another object shares. Subquest pickups are
`タイプ` 4: never touched. Every chest has a generator of its own (the seed, CHEST_SALT and "chest|<file name>|<n>", n its place among
the file's chests), so one chest's draw never moves another's.

The MATERIALS pool (shops' markets, Vandahl's asked materials, the boxes' materials): 種類 14 of 用途 MATERIAL_USES (ores, cooked food
and gifts, ingredients), with the same flag and variant exclusions.

The shops (Item.bin `店`, one group per shop): every row keeps its conditions (販売条件), stock (在庫数), restock (章補給), discount
(割引率) and trade counts (交換個数); its item is drawn again by the shop's kind (its group name): weapon shops (WEAPON_SHOP) a weapon,
item shops (ITEM_SHOP) another item, markets (MARKET) a material, Anna's shop (ANY_SHOPS) and the Vandahl Company in Dagsion and its
caravans (TRADE_SHOP) anything (a weapon or another item, half and half), the Vandahl rows' asked materials (交換対象) each a material.
The travelling merchants (MERCHANT, the world map's 13 "<town>商人" shops; owner, 2026-12-18) sell a mix, so each of their rows draws by
its own vanilla item: a weapon a weapon, another pool item another, a material a material; any other row (their crates: crate
randomisation decides what a crate opens into) stays as it is.
Anna's rows alone may sell a class item (owner, 2026-12-14: class items in no other shop): ANNA_CLASS per mille of her rows draw one
(her rows have a stock of 1; its price from its value tier, the Elephant License its own), the rest draw as above.
The tavern, the drinks vendor and the licence shop stay as they are (any other shop too), and so does every row
selling a licence (種類 14, 用途 LICENCE_USE) or a key item (Building Materials), and every row of the Dagsion weapon shop (BASIC_SHOP)
selling a bronze weapon (BASIC_MARK; owner, 2026-12-02: starting weapons to buy while saving up, in Dagsion only). A drawn weapon is a base form upgraded by the row's
story stage (classes.py STAGE_ODDS: its part and chapter conditions; none: Part 1 Ch. 1). An item with no real price (Item.bin 値段 at
most UNPRICED: the legendary, relic and Dark weapons, the relics) gets one in the row's 値段: a weapon from its rank band and might
(WEAPON_PRICE + MIGHT_PRICE a point, at most PRICE_CAP), anything else from its value tier (価値, VALUE_PRICE); any other item's row
price is 0 (its own). A STRONG item (a weapon of rank B, STRONG_RANK, or higher, a legendary, relic or Dark weapon, or a price of
STRONG_PRICE or more) drawn on an unlimited row (stock 0) gets a stock of 1. Every row has a generator of its own ("shop|<shop>|<n>").

The breakable boxes (Dungeon.bin `各ダンジョン`, one record per dungeon but the test ones): of the four (アイテム, 出現数, 確率) sets, the
first two are the boxes' (the last two the crystals': untouched). Every item but Null is drawn again from the materials (count and chance
kept; ItemPool.box_material: a material group first, ores, cooked food and gifts, ingredients, a third each, then one of it), and BOX_EXTRAS (1 or 2) items from the main pool (a weapon or another item, half and half; base forms) join both sets at
BOX_EXTRA_CHANCE % each, count 1, taken from Null's chance (else from the likeliest item's). The sets are written anew at the end of the
data (arrays can be shared). A generator per dungeon ("boxes|<dungeon>").
A breakable (HubDispos `タイプ` BOX_TYPE) can hold FIXED contents in `タイプ引数` (item, count), which it drops instead: the item is
drawn again from the materials as the boxes draw (the count kept; "10P" and anything else that is not an item stay). These arrays are often shared between
boxes, so each box gets a new one at the end of the data. A generator per box ("box|<file name>|<n>", n its place among the file's
fixed boxes).

The towns' pickups (Hub.bin `ランダム配置`: per town area a group of lists, each list's conditions, items, weights and how many lie out
each chapter): every item is drawn again as anything at all (owner, 2026-12-04; gifts.py draw_anything: the weighted draw; weapons
base forms); conditions, weights and counts stay. Lists can share an array, so each gets a new one at the
end of the data. A generator per list ("town|<group>|<n>", n its place in the group).
"""
import types
import gamedata_bin
import gamedata_edit

from .common import SplitMix64, fnv1a64
from .classes import STAGE_ODDS, stage_of, upgrade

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
MATERIAL_USES = (13, 19, 20)              # 種類 14: ores, cooked food and gifts, ingredients
LICENCE_USE = 14                          # 種類 14: licences (and the Divine class-change items, key items)
F_PRICE, F_VALUE, F_MIGHT = "値段", "価値", "威力"
RANK_FIELDS = ("剣", "槍", "斧", "弓", "格闘", "黒魔", "白魔", "特殊")
T_SHOP = "店"
F_SHOP_ITEM, F_CONDITIONS, F_TRADE, F_ROW_PRICE, F_STOCK, F_RESTOCK = "アイテム", "販売条件", "交換対象", "値段", "在庫数", "章補給"
WEAPON_SHOP, ITEM_SHOP, MARKET = "_武器屋", "_道具屋", "_市場"
ANY_SHOPS = ("帝都ダグシオン_アンナの店",)
TRADE_SHOP = "ヴァンダル商会"
MERCHANT = "商人"                         # a travelling merchant's shop: "<town>商人"
PART_MARK, CHAPTER_MARK, FROM_MARK = "部", "章", "以降"
UNPRICED = 100
T_TOWN, F_TOWN_TAG, F_TOWN_ITEMS = "ランダム配置", "抽選タグ名", "配置アイテム"
TOWN_SALT = 0x544F574E53                  # "TOWNS"
WEAPON_PRICE = ((9, 15000), (7, 10000), (5, 6000), (3, 4000), (0, 2000))   # (rank from, base price): A, B, C, D, E
MIGHT_PRICE = 500
PRICE_CAP = 30000
VALUE_PRICE = {0: 1000, 1: 1000, 2: 3000, 3: 6000, 4: 10000, 5: 20000}
STRONG_RANK = 7
STRONG_FLAGS = 0x2 | 0x400 | 0x4000      # legendary, unique and relic weapons, the lords' own
LORD_FLAG = 0x4000                        # a lord's own weapon (bound to its lord): the pool holds an unbound copy instead
UNBOUND_MARK = "[複製]"                   # a copy's key: the original's with this before its ＋N (IID_アウロラの星槍[複製]＋１)
F_FORGE = "錬成先"
STRONG_PRICE = 10000
SHOP_SALT = 0x53484F5053                  # "SHOPS"
T_DUNGEON = "各ダンジョン"
F_DROP_ITEMS, F_DROP_COUNTS, F_DROP_CHANCES = "アイテム", "出現数", "確率"
BOX_SETS = 2                              # the first two sets: the boxes'
NO_DROP = "Null"
TEST_DUNGEON = "Dng_Test"
BOX_EXTRAS = (1, 2)
BOX_EXTRA_CHANCE = 1
BOX_SALT = 0x424F584553                   # "BOXES"
BOX_TYPE = 2
BASIC_SHOP, BASIC_MARK = "帝都ダグシオン_武器屋", "青銅"
# The weighted draw (see the module's docstring): per mille for weapons, equipment, consumables, materials, valuables, class items
WEIGHTS = (300, 200, 200, 185, 85, 30)
CHEST_WEIGHTS = (415, 277, 278, 0, 0, 30)
EQUIPMENT_KIND, CONSUMABLE_KIND = OTHER_KINDS
VALUABLE_USES = (12, 17, 22)              # 種類 14: the Chest Key, crates, sell-for-gold items (and the Magic Echo Shard)
USELESS_MARK = "のフン"                    # the manures (sell-for-gold, of no other use: owner, 2026-12-14)
CLASS_OUT_FLAGS = 0x4 | 0x100 | 0x2000    # a cutscene prop, a story's copy or a subquest's item is never a class item
ANNA_CLASS = 30                           # per mille of Anna's rows that draw a class item


class ItemPool:
    """Item.bin's pools: `weapons`, `others` and `materials` (keys, file order), `valuables` and `classes` (the weighted draw's own);
    of every item (key -> value) `kind`, `use`, `flags`, `price`, `value`, `might`, `rank` (its highest rank requirement); `copies` of
    each pool weapon ({level: ＋N copy's key}); `categories`: the weighted draw's six, each a list of non-empty sub-groups."""

    def __init__(self, data):
        b = gamedata_bin.GameDataBin(bytes(data))
        t = b.table(T_ITEM)
        H = gamedata_bin.HEADER
        fk, fu, ff = (t.field(n).off for n in (F_KIND, F_USE, F_FLAGS))
        fp, fv, fm = (t.field(n).off for n in (F_PRICE, F_VALUE, F_MIGHT))
        fr = [t.field(n).off for n in RANK_FIELDS]
        mounts = set()
        d = next((x for x in b.tables() if x.name == T_DRAW), None)
        if d is not None:
            fi = d.field(F_DRAW_ITEM).off
            for name, recs in d.groups:
                if name and MOUNT_DRAW_MARK in name:
                    mounts.update(b.string(r + fi) for r in recs)
        self.weapons, self.others, self.materials, self.valuables, self.classes = [], [], [], [], []
        self.kind, self.use, self.flags, self.price, self.value, self.might, self.rank = {}, {}, {}, {}, {}, {}, {}
        forged = []
        for r in t.records():
            key = b.key(r)
            kind, use, flags = b.d[H + r + fk], b.d[H + r + fu], b.u32(r + ff)
            self.kind[key], self.use[key], self.flags[key] = kind, use, flags
            self.price[key], self.value[key], self.might[key] = b.u32(r + fp), b.d[H + r + fv], b.d[H + r + fm]
            self.rank[key] = max(b.d[H + r + o] for o in fr)
            variant = any(m in key[4:] for m in VARIANT_MARKS)
            if kind == CONSUMABLE_KIND and use == LICENCE_USE and flags & NOT_POOL_FLAGS and not flags & CLASS_OUT_FLAGS and \
                    not variant and key not in mounts:
                self.classes.append(key)    # a class item: the licences themselves (no flag) are others
            if kind in NOT_POOL_KINDS or flags & NOT_POOL_FLAGS or key in mounts or variant:
                continue
            if kind < WEAPON_KINDS:
                (forged if UPGRADE_MARK in key else self.weapons).append(key)
            elif kind == 14 and use in MATERIAL_USES:
                self.materials.append(key)
            elif kind == CONSUMABLE_KIND and use in VALUABLE_USES:
                if USELESS_MARK not in key:
                    self.valuables.append(key)
            elif kind in OTHER_KINDS and not (kind == 14 and use in NOT_POOL_USES):
                self.others.append(key)
        self.material_groups = [[k for k in self.materials if self.use[k] == u] for u in MATERIAL_USES]
        self.material_groups = [g for g in self.material_groups if g]
        # each pool weapon's forged copies (its key + ＋ + one full-width digit)
        self.copies = {k: {} for k in self.weapons}
        for key in forged:
            base, _, level = key.rpartition(UPGRADE_MARK)
            if base in self.copies and len(level) == 1 and "０" <= level <= "９":
                self.copies[base][ord(level) - ord("０")] = key
        # a lord's own weapon: its unbound copy in its place (same draws, the copy's key)
        self.unbound = {k: unbound_key(k) for k, x in self.flags.items() if x & LORD_FLAG}
        for k, c in self.unbound.items():
            for d in (self.kind, self.use, self.price, self.value, self.might, self.rank):
                d[c] = d[k]
            self.flags[c] = self.flags[k] & ~LORD_FLAG
        self.weapons = [self.unbound.get(k, k) for k in self.weapons]
        self.copies = {self.unbound.get(k, k): {n: self.unbound.get(x, x) for n, x in v.items()} for k, v in self.copies.items()}
        # the weighted draw's categories (WEIGHTS' order), each its non-empty sub-groups in file order
        def by(keys, field, values):
            return [g for g in ([k for k in keys if field[k] == v] for v in values) if g]
        others = {kd: [k for k in self.others if self.kind[k] == kd] for kd in OTHER_KINDS}
        self.categories = [
            by(self.weapons, self.kind, range(WEAPON_KINDS)),
            by(others[EQUIPMENT_KIND], self.use, sorted({self.use[k] for k in others[EQUIPMENT_KIND]})),
            by(others[CONSUMABLE_KIND], self.use, sorted({self.use[k] for k in others[CONSUMABLE_KIND]})),
            list(self.material_groups),
            by(self.valuables, self.use, VALUABLE_USES),
            [self.classes] if self.classes else []]
        self.material_set = set(self.materials)
        self.other_set = set(self.others)

    def box_material(self, rng):
        """A box's material: one of the material groups first (ores, cooked food and gifts, ingredients: a third each; owner,
        2026-12-02: uniform draws were mostly gifts), then one of it."""
        group = self.material_groups[rng.next() % len(self.material_groups)]
        return group[rng.next() % len(group)]

    def draw(self, rng):
        """One item: a weapon or another item, half and half, then one of them (box extras, the Vandahl Company, Anna's shop)."""
        group = self.weapons if rng.next() % 2 == 0 else self.others
        return group[rng.next() % len(group)]

    def weighted(self, rng, weights=WEIGHTS):
        """The weighted draw: a category by `weights` (per mille; the empty ones left out), one of its sub-groups, one of its items."""
        cats = [(w, c) for w, c in zip(weights, self.categories) if w and c]
        n = rng.next() % sum(w for w, _ in cats)
        for w, c in cats:
            if n < w:
                break
            n -= w
        group = c[rng.next() % len(c)]
        return group[rng.next() % len(group)]

    def chest_draw(self, rng):
        """A chest's item: the weighted draw by CHEST_WEIGHTS (no materials, no valuables)."""
        return self.weighted(rng, CHEST_WEIGHTS)

    def is_material(self, key):
        return key in self.material_set

    def is_other(self, key):
        return key in self.other_set

    def is_key(self, key):
        return (self.flags.get(key, 0) & KEY_FLAGS) == KEY_FLAGS

    def is_weapon(self, key):
        return self.kind.get(key, 255) < WEAPON_KINDS

    def upgraded(self, rng, key, stage):
        """A pool weapon's copy for the story stage (classes.py upgrade(): STAGE_ODDS); anything else as it is."""
        if key not in self.copies:
            return key
        return upgrade(rng, types.SimpleNamespace(key=key, copies=self.copies[key]), stage)

    def shop_price(self, key):
        """The row price for `key`: 0 (its own price) when it has a real one, else one from its rank and might (a weapon) or its value."""
        if self.price.get(key, 0) > UNPRICED:
            return 0
        if self.is_weapon(key):
            base = next(p for r, p in WEAPON_PRICE if self.rank[key] >= r)
            return min(PRICE_CAP, base + MIGHT_PRICE * self.might[key])
        return VALUE_PRICE.get(self.value.get(key, 0), VALUE_PRICE[0])

    def strong(self, key):
        """A weapon of rank B or higher, a legendary, relic or Dark weapon (no real price), or a price of STRONG_PRICE or more."""
        price = self.shop_price(key) or self.price.get(key, 0)
        if self.is_weapon(key) and (self.rank[key] >= STRONG_RANK or self.flags[key] & STRONG_FLAGS or
                                    self.price[key] <= UNPRICED):
            return True
        return price >= STRONG_PRICE


def unbound_key(key):
    """A lord's own weapon's unbound copy: UNBOUND_MARK before its ＋N, or at its end."""
    base, mark, level = key.rpartition(UPGRADE_MARK)
    if mark and len(level) == 1 and "０" <= level <= "９":
        return base + UNBOUND_MARK + mark + level
    return key + UNBOUND_MARK


def apply_unbound(data):
    """Item.bin with an unbound copy of every lord's own weapon (LORD_FLAG), after the last item, in file order: the same record but
    its key (unbound_key()), LORD_FLAG cleared and its forge target (錬成先), when a lord's own, the next copy. Returns (bytes, log line)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(T_ITEM)
    recs = list(t.records())
    keys = {b.key(r) for r in recs}
    ff, fg = t.field(F_FLAGS).off, t.field(F_FORGE).off
    want = [r for r in recs if b.u32(r + ff) & LORD_FLAG and unbound_key(b.key(r)) not in keys]
    if not want:
        return bytes(data), "randomizer: Item.bin: 0 unbound copies of the lords' own weapons added (fnv1a64 %016x)" % fnv1a64(data)
    end = recs[-1] + t.rec_size
    row = max(b.u32(r + 0x14) >> 16 for r in recs)
    count = len(recs)
    e = gamedata_edit.Editor(bytes(data))
    e.u32(next(at for at, name in b.labels if name == T_ITEM) + 0x10, (count + len(want)) << 16)
    e.insert(end, b"".join(bytes(b.d[gamedata_bin.HEADER + r:gamedata_bin.HEADER + r + t.rec_size]) for r in want))
    lord = {b.key(r) for r in recs if b.u32(r + ff) & LORD_FLAG}
    for i, src in enumerate(want):
        rec = end + t.rec_size * i
        e.copy_ptrs([(rec + o, src + o) for o in range(0, t.rec_size, 8) if src + o in b.ptrs])
        e.u32(rec + 0x10, 0x10000 | (count + i))
        e.u32(rec + 0x14, (row + 1 + i) << 16 | (b.u32(src + 0x14) & 0xFFFF))
        key = unbound_key(b.key(src))
        e.set_ptr(rec + 8, key)
        e.u32(rec + ff, b.u32(src + ff) & ~LORD_FLAG)
        forge = b.string(src + fg)
        if forge in lord:
            e.set_ptr(rec + fg, unbound_key(forge))
        e.add_label(rec, key)
    out = e.build()
    return out, "randomizer: Item.bin: %d unbound copies of the lords' own weapons added (fnv1a64 %016x)" % (len(want), fnv1a64(out))


def chest_rng(seed, name, n):
    return SplitMix64(seed ^ CHEST_SALT ^ fnv1a64(("chest|%s|%d" % (name, n)).encode()))


def pool_line(pool):
    return "randomizer: items: pool of %d weapons, %d other items, %d materials, %d valuables and %d class items" % (
        len(pool.weapons), len(pool.others), len(pool.materials), len(pool.valuables), len(pool.classes))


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
        new = [pool.chest_draw(rng) for _ in old]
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


# ---- the shops ---------------------------------------------------------------------------------------------------------------------
def shop_kind(name):
    """What a shop's rows draw: "weapon", "other", "material", "any" (Anna's), "trade" (the Vandahl Company), "merchant" (a travelling
    merchant: by each row's own item, merchant_kind()), or None (as it is)."""
    if name.startswith(TRADE_SHOP):
        return "trade"
    if name.endswith(MERCHANT):
        return "merchant"
    if name in ANY_SHOPS:
        return "any"
    for mark, kind in ((WEAPON_SHOP, "weapon"), (ITEM_SHOP, "other"), (MARKET, "material")):
        if name.endswith(mark):
            return kind
    return None


def merchant_kind(pool, key):
    """What a travelling merchant's row draws, by its vanilla item: "weapon", "other", "material", or None (as it is: the crates)."""
    if pool.is_weapon(key):
        return "weapon"
    if pool.is_other(key):
        return "other"
    if pool.is_material(key):
        return "material"
    return None


def row_stage(conditions):
    """A row's story stage from its conditions: the part (N部) and the chapter (N章 or N章以降); none: Part 1 Ch. 1."""
    def number(t):
        return int(t) if t and all("0" <= ch <= "9" for ch in t) else None
    part = chapter = None
    for c in conditions:
        if c.startswith("!"):
            continue
        if c.endswith(PART_MARK) and number(c[:-1]) is not None:
            part = number(c[:-1])
        n = c[:-len(FROM_MARK)] if c.endswith(FROM_MARK) else c
        if n.endswith(CHAPTER_MARK) and number(n[:-1]) is not None:
            chapter = number(n[:-1])
    return stage_of(1 if part is None else part, 1 if chapter is None else chapter)


def shop_rng(seed, shop, n):
    return SplitMix64(seed ^ SHOP_SALT ^ fnv1a64(("shop|%s|%d" % (shop, n)).encode()))


def apply_shops(data, seed, pool):
    """Item.bin (as the spells left it) with its shops' rows drawn again. Returns (bytes, [(shop, [new items])], counts): counts =
    {"rows", "kept", "limited", "priced", "trades"}."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = next((x for x in b.tables() if x.name == T_SHOP), None)
    counts = {"rows": 0, "kept": 0, "limited": 0, "priced": 0, "trades": 0}
    if t is None or t.depth != 2:
        return bytes(data), [], counts
    H = gamedata_bin.HEADER
    fi, ft, f_cond = t.field(F_SHOP_ITEM).off, t.field(F_TRADE).off, t.field(F_CONDITIONS)
    fp, fs = t.field(F_ROW_PRICE).off, t.field(F_STOCK).off
    e = gamedata_edit.Editor(bytes(data))
    shops, arrays = [], []
    for name, recs in t.groups:
        kind = shop_kind(name or "")
        if kind is None:
            continue
        drawn = []
        for n, r in enumerate(recs):
            old = b.string(r + fi)
            rng = shop_rng(seed, name, n)
            if old is None or old not in pool.kind or pool.is_key(old) or (pool.kind[old] == 14 and pool.use[old] == LICENCE_USE) or \
                    (name == BASIC_SHOP and BASIC_MARK in old and pool.is_weapon(old)) or \
                    (kind == "merchant" and merchant_kind(pool, old) is None):
                counts["kept"] += 1
                continue
            stage = row_stage(b.value(r, f_cond))
            row_kind = merchant_kind(pool, old) if kind == "merchant" else kind
            if row_kind == "weapon":
                new = pool.weapons[rng.next() % len(pool.weapons)]
            elif row_kind == "other":
                new = pool.others[rng.next() % len(pool.others)]
            elif row_kind == "material":
                new = pool.materials[rng.next() % len(pool.materials)]
            elif kind == "any" and pool.classes and rng.next() % 1000 < ANNA_CLASS:
                new = pool.classes[rng.next() % len(pool.classes)]
            else:
                new = pool.draw(rng)
            new = pool.upgraded(rng, new, stage)
            e.set_ptr(r + fi, new)
            price = pool.shop_price(new)
            e.data[r + fp:r + fp + 2] = price.to_bytes(2, "little")
            counts["priced"] += bool(price)
            if b.d[H + r + fs] == 0 and pool.strong(new):
                e.data[r + fs] = 1
                counts["limited"] += 1
            if kind == "trade":
                word, arr = b.u32(r + ft), b.ptr(r + ft + 8)
                if arr is not None and word & 0xFFFF:
                    arrays.append((r + ft, [pool.materials[rng.next() % len(pool.materials)] for _ in range(word & 0xFFFF)]))
                    counts["trades"] += 1
            counts["rows"] += 1
            drawn.append(new)
        if drawn:
            shops.append((name, drawn))
    from .spells import write_arrays
    write_arrays(e, b.data_size, arrays)
    return e.build(), shops, counts


def shop_lines(shops, counts, out, per_line=20):
    """The log lines: each shop's new items, per_line to a line, then the summary."""
    lines = []
    for name, items in shops:
        for i in range(0, len(items), per_line):
            lines.append("randomizer: shops: %s: %s" % (name, ", ".join(items[i:i + per_line])))
    lines.append("randomizer: Item.bin: shops: %d rows drawn again, %d kept (licences, key items, Dagsion's bronze weapons, merchants' crates), %d stock limits, %d prices set, "
                 "%d trades (fnv1a64 %016x)" % (counts["rows"], counts["kept"], counts["limited"], counts["priced"], counts["trades"],
                                                fnv1a64(out)))
    return lines


# ---- the breakable boxes -------------------------------------------------------------------------------------------------------------
def box_rng(seed, dungeon):
    return SplitMix64(seed ^ BOX_SALT ^ fnv1a64(("boxes|%s" % dungeon).encode()))


def _pad8(n):
    return (n + 7) & ~7


def apply_boxes(data, seed, pool):
    """Dungeon.bin with each dungeon's box sets drawn again. Returns (bytes, [(dungeon, [materials], [extras])])."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = next((x for x in b.tables() if x.name == T_DUNGEON), None)
    if t is None:
        return bytes(data), []
    H = gamedata_bin.HEADER
    fi = [f.off for f in t.fields if f.name == F_DROP_ITEMS][:BOX_SETS]
    fn = [f.off for f in t.fields if f.name == F_DROP_COUNTS][:BOX_SETS]
    fc = [f.off for f in t.fields if f.name == F_DROP_CHANCES][:BOX_SETS]
    if len(fi) < BOX_SETS or len(fn) < BOX_SETS or len(fc) < BOX_SETS:
        return bytes(data), []

    def arr(r, off, es):
        word, at = b.u32(r + off), b.ptr(r + off + 8)
        if at is None:
            return []
        return [b.d[H + at + es * i:H + at + es * (i + 1)] for i in range(word & 0xFFFF)]
    sets, out_lines = [], []         # (record, set index, [items, counts (s16), chances (s8)])
    for r in t.records():
        key = b.key(r) or ""
        if key.startswith(TEST_DUNGEON):
            continue
        rng = box_rng(seed, key)
        mats, ok, old = [], True, []
        for k in range(BOX_SETS):
            word, at = b.u32(r + fi[k]), b.ptr(r + fi[k] + 8)
            items = [b.string(at + 8 * i) for i in range(word & 0xFFFF)] if at is not None else []
            cnts = [int.from_bytes(x, "little", signed=True) for x in arr(r, fn[k], 2)]
            chs = [int.from_bytes(x, "little", signed=True) for x in arr(r, fc[k], 1)]
            if not items or None in items or len(cnts) != len(items) or len(chs) != len(items):
                ok = False
            old.append((items, cnts, chs))
        if not ok:
            continue
        new_sets = []
        for items, cnts, chs in old:
            items = list(items)
            for i, it in enumerate(items):
                if it != NO_DROP:
                    items[i] = pool.box_material(rng)
                    mats.append(items[i])
            new_sets.append([items, list(cnts), list(chs)])
        extras = [pool.draw(rng) for _ in range(BOX_EXTRAS[rng.next() % len(BOX_EXTRAS)])]
        for items, cnts, chs in new_sets:
            for x in extras:
                src = items.index(NO_DROP) if NO_DROP in items and chs[items.index(NO_DROP)] >= BOX_EXTRA_CHANCE else \
                    max(range(len(chs)), key=lambda i: (chs[i], -i))
                chs[src] -= BOX_EXTRA_CHANCE
                items.append(x)
                cnts.append(1)
                chs.append(BOX_EXTRA_CHANCE)
        for k, s in enumerate(new_sets):
            sets.append((r, k, s))
        out_lines.append((key, mats, extras))
    if not sets:
        return bytes(data), []
    e = gamedata_edit.Editor(bytes(data))
    end = b.data_size
    size = sum(_pad8(8 * len(s[0])) + _pad8(2 * len(s[0])) + _pad8(len(s[0])) for _, _, s in sets)
    e.insert(end, bytes(size))
    for r, k, (items, cnts, chs) in sets:
        n = len(items)
        e.u32(r + fi[k], n | 8 << 16)
        e.set_ptr(r + fi[k] + 8, end)
        for i, it in enumerate(items):
            e.set_ptr(end + 8 * i, it)
        end += _pad8(8 * n)
        e.u32(r + fn[k], n | 2 << 16)
        e.set_ptr(r + fn[k] + 8, end)
        for i, c in enumerate(cnts):
            e.data[end + 2 * i:end + 2 * i + 2] = c.to_bytes(2, "little", signed=True)
        end += _pad8(2 * n)
        e.u32(r + fc[k], n | 1 << 16)
        e.set_ptr(r + fc[k] + 8, end)
        for i, c in enumerate(chs):
            e.data[end + i] = c & 0xFF
        end += _pad8(n)
    return e.build(), out_lines


def box_lines(dungeons, out):
    lines = ["randomizer: boxes: %s: materials %s; at %d%%: %s" % (key, ", ".join(mats) or "-", BOX_EXTRA_CHANCE, " + ".join(extras))
             for key, mats, extras in dungeons]
    lines.append("randomizer: Dungeon.bin: box drops on %d dungeons (fnv1a64 %016x)" % (len(dungeons), fnv1a64(out)))
    return lines


def apply_fixed_boxes(data, seed, pool, name):
    """A HubDispos file (`name`: its file name) with its fixed boxes' items drawn again from the materials. Returns (bytes,
    [(new item, count)])."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = next((x for x in b.tables() if x.name == T_OBJECT), None)
    if t is None:
        return bytes(data), []
    ft, fa = t.field(F_TYPE).off, t.field(F_ARGS).off
    boxes, n = [], 0
    for r in t.records():
        if b.d[gamedata_bin.HEADER + r + ft] != BOX_TYPE:
            continue
        word, arr = b.u32(r + fa), b.ptr(r + fa + 8)
        if arr is None or not word & 0xFFFF or word >> 16 != 8:
            continue
        args = [b.string(arr + 8 * i) for i in range(word & 0xFFFF)]
        if args[0] is None or args[0] not in pool.kind or None in args:
            continue
        rng = SplitMix64(seed ^ BOX_SALT ^ fnv1a64(("box|%s|%d" % (name, n)).encode()))
        n += 1
        if pool.is_key(args[0]):
            continue
        boxes.append((r, [pool.box_material(rng)] + args[1:]))
    if not boxes:
        return bytes(data), []
    e = gamedata_edit.Editor(bytes(data))
    end = b.data_size
    e.insert(end, bytes(sum(8 * len(args) for _, args in boxes)))
    for r, args in boxes:
        e.u32(r + fa, len(args) | 8 << 16)
        e.set_ptr(r + fa + 8, end)
        for i, a in enumerate(args):
            e.set_ptr(end + 8 * i, a)
        end += 8 * len(args)
    return e.build(), [(args[0], args[1] if len(args) > 1 else "1") for _, args in boxes]


def fixed_boxes_line(rel, boxes, out):
    return "randomizer: %s: %d fixed boxes drawn again (%s) (fnv1a64 %016x)" % (
        rel, len(boxes), ", ".join("%s x%s" % x for x in boxes), fnv1a64(out))


# ---- the towns' pickups --------------------------------------------------------------------------------------------------------------
def town_rng(seed, group, n):
    return SplitMix64(seed ^ TOWN_SALT ^ fnv1a64(("town|%s|%d" % (group, n)).encode()))


def apply_town_items(data, seed, pool):
    """Hub.bin with every town pickup list's items drawn again (anything at all). Returns (bytes, [(group, tag, [new items])])."""
    from .gifts import draw_anything
    from .spells import _array, write_arrays
    b = gamedata_bin.GameDataBin(bytes(data))
    t = next((x for x in b.tables() if x.name == T_TOWN), None)
    if t is None or t.depth != 2:
        return bytes(data), []
    ft, fi = t.field(F_TOWN_TAG).off, t.field(F_TOWN_ITEMS).off
    arrays, lists = [], []
    for group, recs in t.groups:
        for n, r in enumerate(recs):
            old = _array(b, r + fi)
            if not old or None in old:
                continue
            rng = town_rng(seed, group, n)
            new = [draw_anything(rng, pool) for _ in old]
            arrays.append((r + fi, new))
            lists.append((group, b.string(r + ft), new))
    if not arrays:
        return bytes(data), []
    e = gamedata_edit.Editor(bytes(data))
    write_arrays(e, b.data_size, arrays)
    return e.build(), lists


def town_lines(lists, out):
    lines = ["randomizer: towns: %s %s: %s" % (group, tag, ", ".join(items)) for group, tag, items in lists]
    lines.append("randomizer: Hub.bin: town pickups: %d lists, %d items drawn again (fnv1a64 %016x)" % (
        len(lists), sum(len(x) for _, _, x in lists), fnv1a64(out)))
    return lines
