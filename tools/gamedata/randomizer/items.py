"""Items ([rand] randomize_chests, randomize_shops, randomize_boxdrops, randomize_townitems): the item pool and what draws from it.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_items.cpp.

The pool, from Item.bin: weapons (base forms), others (equipment and consumables) and materials. A lord's own weapon is bound to
its lord, so the pool holds an unbound copy instead, which apply_unbound() adds to Item.bin.
The weighted draw: a category by its weight, one of its sub-groups, one of its items; how many items a kind has does not matter.

    chests   HubDispos/*.bin: the weighted draw; one with a key item stays
    shops    Item.bin: by the shop's kind, weapons upgraded by the story stage; conditions, licences and key items stay;
             a strong item on an unlimited row gets a stock of 1, one with no real price gets one
    boxes    Dungeon.bin: materials, and 1 or 2 items at 1 % each; HubDispos/*.bin: fixed contents become a material
    towns    Hub.bin: the weighted draw

Everything has a generator of its own, so one draw never moves another's.
"""
import types
import gamedata_bin
import gamedata_edit

from .common import T_ITEM, SplitMix64, fnv1a64
from .classes import stage_of, upgrade

T_DRAW, T_OBJECT = "抽選", "オブジェクト"   # [draw], [object]
F_KIND, F_USE, F_FLAGS, F_DRAW_ITEM = "種類", "用途", "フラグ", "アイテム"   # [kind], [use], [flags], [item]
F_TYPE, F_ARGS = "タイプ", "タイプ引数"   # [type], [type arguments]
WEAPON_KINDS = 5   # swords, spears, axes, bows, fists
NOT_POOL_KINDS = (5, 6, 7, 15)   # black and white spells, monster and skill attacks, none
OTHER_KINDS = (13, 14)   # equipment, consumables
NOT_POOL_USES = (12, 13, 17, 18, 19, 20, 21, 22, 23, 24, 25)   # of the consumables

# >> internal (0x1, 0x10), cutscene prop, story copy, subquest item <<
NOT_POOL_FLAGS = 0x1 | 0x4 | 0x10 | 0x100 | 0x2000
KEY_FLAGS = 0x31   # a key item
VARIANT_MARKS = ("_", "（", "[")
UPGRADE_MARK = "＋"
MOUNT_DRAW_MARK = "_友好LV_"   # [friendship level]; the mount charms

CHEST_TYPE = 1
CHEST_SALT = 0x434845535453   # "CHESTS"
HUB_DISPOS = "HubDispos"
MATERIAL_USES = (13, 19, 20)   # ores, cooked food and gifts, ingredients
LICENCE_USE = 14   # licences, and the Divine class-change items
F_PRICE, F_VALUE, F_MIGHT = "値段", "価値", "威力"   # [price], [value], [might]
RANK_FIELDS = ("剣", "槍", "斧", "弓", "格闘", "黒魔", "白魔", "特殊")   # [Swords], [Spears], [Axes], [Bows], [Fists], [Black Magic], [White Magic], [Special]

T_SHOP = "店"   # [shop]
F_SHOP_ITEM, F_CONDITIONS, F_TRADE, F_ROW_PRICE, F_STOCK, F_RESTOCK = "アイテム", "販売条件", "交換対象", "値段", "在庫数", "章補給"   # [item], [sale conditions], [trade items], [price], [stock], [chapter restock]
WEAPON_SHOP, ITEM_SHOP, MARKET = "_武器屋", "_道具屋", "_市場"   # [Armory], [Item Shop], [Market]
ANY_SHOPS = ("帝都ダグシオン_アンナの店",)   # [Dagsion, Anna's shop]
TRADE_SHOP = "ヴァンダル商会"   # [Vandahl Trading Company]
MERCHANT = "商人"   # [Merchant]; "<town>商人"
PART_MARK, CHAPTER_MARK, FROM_MARK = "部", "章", "以降"   # [part], [chapter], [onwards]

UNPRICED = 100   # this or less -> no real price
T_TOWN, F_TOWN_TAG, F_TOWN_ITEMS = "ランダム配置", "抽選タグ名", "配置アイテム"   # [random placement], [draw tag], [placed items]
TOWN_SALT = 0x544F574E53   # "TOWNS"
WEAPON_PRICE = ((9, 15000), (7, 10000), (5, 6000), (3, 4000), (0, 2000))   # rank need from, base price
MIGHT_PRICE = 500
PRICE_CAP = 30000
VALUE_PRICE = {0: 1000, 1: 1000, 2: 3000, 3: 6000, 4: 10000, 5: 20000}

STRONG_RANK = 7
STRONG_FLAGS = 0x2 | 0x400 | 0x4000   # legendary, relic, a lord's own
LORD_FLAG = 0x4000   # a lord's own weapon, bound to its lord
UNBOUND_MARK = "[複製]"   # [copy]; goes before the ＋N
F_FORGE = "錬成先"   # [forges into]
STRONG_PRICE = 10000
SHOP_SALT = 0x53484F5053   # "SHOPS"

T_DUNGEON = "各ダンジョン"   # [each dungeon]
F_DROP_ITEMS, F_DROP_COUNTS, F_DROP_CHANCES = "アイテム", "出現数", "確率"   # [item], [count], [chance]
BOX_SETS = 2   # the others are the crystals'
NO_DROP = "Null"
TEST_DUNGEON = "Dng_Test"
BOX_EXTRAS = (1, 2)
BOX_EXTRA_CHANCE = 1   # per cent
BOX_SALT = 0x424F584553   # "BOXES"
BOX_TYPE = 2   # a breakable
BASIC_SHOP, BASIC_MARK = "帝都ダグシオン_武器屋", "青銅"   # [Dagsion, Armory], [bronze]; these stay

# >> per mille: weapons, equipment, consumables, materials, valuables, class items <<
WEIGHTS = (300, 200, 200, 185, 85, 30)
CHEST_WEIGHTS = (415, 277, 278, 0, 0, 30)
EQUIPMENT_KIND, CONSUMABLE_KIND = OTHER_KINDS
VALUABLE_USES = (12, 17, 22)   # the Chest Key, crates, sell-for-gold items
USELESS_MARK = "のフン"   # [manure]
CLASS_OUT_FLAGS = 0x4 | 0x100 | 0x2000   # cutscene prop, story copy, subquest item
ANNA_CLASS = 30   # per mille of Anna's rows; class items are in no other shop


class ItemPool:
    """Item.bin's pools, by key in file order. copies: each weapon's forged copies; categories: the weighted draw's six."""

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
                self.classes.append(key)   # a class item; the licences, with no flag, are others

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

        # >> forged copies: a key, ＋ and one full-width digit <<
        self.copies = {k: {} for k in self.weapons}
        for key in forged:
            base, _, level = key.rpartition(UPGRADE_MARK)
            if base in self.copies and len(level) == 1 and "０" <= level <= "９":
                self.copies[base][ord(level) - ord("０")] = key

        # >> the unbound copies take the lords' own weapons' places <<
        self.unbound = {k: unbound_key(k) for k, x in self.flags.items() if x & LORD_FLAG}
        for k, c in self.unbound.items():
            for d in (self.kind, self.use, self.price, self.value, self.might, self.rank):
                d[c] = d[k]
            self.flags[c] = self.flags[k] & ~LORD_FLAG
        self.weapons = [self.unbound.get(k, k) for k in self.weapons]
        self.copies = {self.unbound.get(k, k): {n: self.unbound.get(x, x) for n, x in v.items()} for k, v in self.copies.items()}

        # >> the weighted draw's categories <<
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
        """A material group first; even draws were mostly gifts."""
        group = self.material_groups[rng.next() % len(self.material_groups)]
        return group[rng.next() % len(group)]

    def draw(self, rng):
        """Half weapons, half others."""
        group = self.weapons if rng.next() % 2 == 0 else self.others
        return group[rng.next() % len(group)]

    def weighted(self, rng, weights=WEIGHTS):
        """A category by its weight, one of its sub-groups, one of its items."""
        cats = [(w, c) for w, c in zip(weights, self.categories) if w and c]
        n = rng.next() % sum(w for w, _ in cats)
        for w, c in cats:
            if n < w:
                break
            n -= w
        group = c[rng.next() % len(c)]
        return group[rng.next() % len(group)]

    def chest_draw(self, rng):
        """No materials, no valuables."""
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
        """A pool weapon's copy for the story stage; anything else as it is."""
        if key not in self.copies:
            return key
        return upgrade(rng, types.SimpleNamespace(key=key, copies=self.copies[key]), stage)

    def shop_price(self, key):
        """0 -> it has a price of its own."""
        if self.price.get(key, 0) > UNPRICED:
            return 0
        if self.is_weapon(key):
            base = next(p for r, p in WEAPON_PRICE if self.rank[key] >= r)
            return min(PRICE_CAP, base + MIGHT_PRICE * self.might[key])
        return VALUE_PRICE.get(self.value.get(key, 0), VALUE_PRICE[0])

    def strong(self, key):
        """Rank B or higher, a special weapon, or a high price."""
        price = self.shop_price(key) or self.price.get(key, 0)
        if self.is_weapon(key) and (self.rank[key] >= STRONG_RANK or self.flags[key] & STRONG_FLAGS or
                                    self.price[key] <= UNPRICED):
            return True
        return price >= STRONG_PRICE


def unbound_key(key):
    """IID_アウロラの星槍＋３ [Star Spear +3] -> IID_アウロラの星槍[複製]＋３."""
    base, mark, level = key.rpartition(UPGRADE_MARK)
    if mark and len(level) == 1 and "０" <= level <= "９":
        return base + UNBOUND_MARK + mark + level
    return key + UNBOUND_MARK


def apply_unbound(data):
    """A copy of every lord's own weapon: the same record, not bound to its lord. Returns (bytes, log line)."""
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
    """Returns (bytes, (old, new) of each chest drawn, the items of each one kept)."""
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
    """As the runtime logs it."""
    return "randomizer: %s: %d chests drawn again%s%s (fnv1a64 %016x)" % (
        rel, len(drawn), " (%s)" % ", ".join(" + ".join(new) for _, new in drawn) if drawn else "",
        ", %d with a key item kept" % len(kept) if kept else "", fnv1a64(out))


# >> the shops <<
def shop_kind(name):
    """What a shop's rows draw, by its name; None -> it stays."""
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
    """By the row's vanilla item; None -> it stays (the crates)."""
    if pool.is_weapon(key):
        return "weapon"
    if pool.is_other(key):
        return "other"
    if pool.is_material(key):
        return "material"
    return None


def row_stage(conditions):
    """From the N部 [part N] and N章 [chapter N] conditions; none -> Part 1 Ch. 1."""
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
    """Returns (bytes, (shop, new items) each, counts)."""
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
    """As the runtime logs it."""
    lines = []
    for name, items in shops:
        for i in range(0, len(items), per_line):
            lines.append("randomizer: shops: %s: %s" % (name, ", ".join(items[i:i + per_line])))
    lines.append("randomizer: Item.bin: shops: %d rows drawn again, %d kept (licences, key items, Dagsion's bronze weapons, merchants' crates), %d stock limits, %d prices set, "
                 "%d trades (fnv1a64 %016x)" % (counts["rows"], counts["kept"], counts["limited"], counts["priced"], counts["trades"],
                                                fnv1a64(out)))
    return lines


# >> the breakable boxes <<
def box_rng(seed, dungeon):
    return SplitMix64(seed ^ BOX_SALT ^ fnv1a64(("boxes|%s" % dungeon).encode()))


def _pad8(n):
    return (n + 7) & ~7


def apply_boxes(data, seed, pool):
    """Returns (bytes, (dungeon, materials, extras) each)."""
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

    sets, out_lines = [], []   # record, set, its items, counts and chances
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

        # >> their chance comes from Null's, else from the likeliest item's <<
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
    """A box's item becomes a material, its count stays. Returns (bytes, (new item, count) each)."""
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


# >> the towns' pickups <<
def town_rng(seed, group, n):
    return SplitMix64(seed ^ TOWN_SALT ^ fnv1a64(("town|%s|%d" % (group, n)).encode()))


def apply_town_items(data, seed, pool):
    """Returns (bytes, (group, tag, new items) each)."""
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
