"""Story gifts and battle-map chests ([rand] randomize_gifts, randomize_mapchests): the scripts' items (asf.py) and the gift tables.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_gifts.cpp.

    CHEST, PICKUP   on a battle map: drawn as a dungeon chest
    GIFT            to a known character: a weapon becomes one it can use and does not join with; one draw per character and item
    ANY             to no one known: a weapon becomes any weapon, anything else anything

A weapon keeps the gift's upgrade level and is never a story variant. The tables' items are ANY, but a notice that names one
character is a GIFT, and Part 2's supply keeps its weapon type and rank.
"""
import gamedata_bin
import gamedata_edit

from . import asf
from .common import F_AID, F_CLASS, F_EARLY, F_IDENT, F_ITEMS, F_REUSE, T_ITEM, T_PERSON, SplitMix64, fnv1a64
from .classes import COMMONER, E_RANK, PERSON_RANKS, SPECIAL, TYPES, WEAPON_KINDS, best_weapon_kind, pick_weapon, typed_field
from .spells import _array, write_arrays

GIFT_SALT = 0x4749465453   # "GIFTS"
CHEST, PICKUP, GIFT, ANY = "chest", "pickup", "gift", "any"
MAP_MODES = (CHEST, PICKUP)   # randomize_mapchests; the others are randomize_gifts
IID = "IID_"
UPGRADE_MARK = "＋"
SCRIPT_ZST = ".zst"   # as the RomFS has them

# >> script (without .zst), constant as it writes it, mode, receiver; only these are edited <<
SCRIPTS = [
    # >> battle-map chests <<
    ("Script/bmap/SC11_06.bin", "IID_鉄の盾", CHEST, None),   # [Iron Shield]; Cai Ch. 5, Dietrich Ch. 4
    ("Script/bmap/SC11_06.bin", "IID_斬馬刀", CHEST, None),   # [Zanbato]
    ("Script/bmap/SC11_07.bin", "IID_金塊", CHEST, None),   # [Bullion]; Cai Ch. 6
    ("Script/bmap/SC14_01.bin", "IID_ショートボウ", CHEST, None),   # [Mini Bow]; Leda Ch. 2
    ("Script/bmap/SC14_15.bin", "IID_高級な武具箱", CHEST, None),   # [Luxury Weapon Crate]; Leda Ch. 12, both chests
    ("Script/bmap/SCXX_06.bin", "IID_聖水", CHEST, None),   # [Pure Water]; Orchel's side story, both chests

    # >> items lying on battle maps <<
    ("Script/bmap/SC11_06.bin", "IID_金塊", PICKUP, None),   # [Bullion]
    ("Script/bmap/SC11_09.bin", "IID_清めの剣", PICKUP, None),   # [Cleansing Blade]
    ("Script/bmap/SC11_12.bin", "IID_ハンマー", PICKUP, None),   # [Hammer]
    ("Script/bmap/SC11_12.bin", "IID_サンダーソード", PICKUP, None),   # [Levin Sword]
    ("Script/bmap/SC12_10.bin", "IID_良質な武具箱", PICKUP, None),   # [Quality Weapon Crate]
    ("Script/bmap/SC14_06.bin", "IID_良質な武具箱", PICKUP, None),   # [Quality Weapon Crate]

    # >> gifts to a known character <<
    ("Script/bmap/SC12_01.bin", "IID_シンザのモリ", GIFT, "Dit"),   # [Sinza's Trident]; Dietrich Ch. 2
    ("Script/bmap/SC12_12.bin", "IID_魔槍グランシーダ", GIFT, "Esm"),   # [Grasitha]; Dietrich Ch. 8, to Esmeralda
    ("Script/bmap/SC13_00.bin", "IID_マハマドゥの槍", GIFT, "Seo"),   # [Mahadu's Spear]; Theodora Ch. 1
    ("Script/bmap/SC14_06.bin", "IID_ハンマー", GIFT, "Led"),   # [Hammer]; Leda Ch. 5
    ("Script/hub/Hub_Btl_250.bin", "サラマンダー＋３", GIFT, "Kou"),   # [Salamander +3]; Prologue Ch. 2, to Hong Hua
    ("Script/bmap/SC00_06.bin", "サラマンダー＋３", GIFT, "Kou"),   # [Salamander +3]; Part 3 Ch. 1, if Hong Hua lacks it

    # >> gifts to the convoy or to no one known <<
    ("Script/bmap/SC30_06.bin", "IID_ダグザの棍棒", ANY, None),   # [Dagda's Club]; Part 2 Ch. 5, to whoever defeats Dagda
    ("Script/bmap/SCXX_07.bin", "IID_マジックアレイ", ANY, None),   # [Spellshard]; Anatolia's paralogue
    ("Script/bmap/SCXX_07.bin", "IID_安寧の露", ANY, None),   # [Dew of Peace]
    ("Script/bmap/SC12_08.bin", "玉鋼", ANY, None),   # [Black-Sand Steel]
    ("Script/bmap/SCXX_08.bin", "玉鋼", ANY, None),   # [Black-Sand Steel]
    ("Script/hub/Hub_Btl_250.bin", "砂虫肉", ANY, None),   # [Sandworm Meat]; Prologue Ch. 2
    ("Script/hub/Dng_040.bin", "砂虫肉", ANY, None),   # [Sandworm Meat]; the Prologue's first dungeon

    ("Script/hub/Hub_000_KAI.bin", "熟成ゴーシュ", ANY, None),   # [Mature Ghosh]; a scouting reward
    ("Script/hub/Hub_000_KAI.bin", "下級資格手形", ANY, None),   # [Beginner License]; an exam reward
    ("Script/hub/Hub_000_LED.bin", "真紅の薔薇の花束", ANY, None),   # [Red-Rose Bouquet]
    ("Script/hub/Hub_000_LED.bin", "下級資格手形", ANY, None),   # [Beginner License]
    ("Script/hub/Hub_000_SEO.bin", "サラミスの菓子", ANY, None),   # [Saraminian Sweets]
    ("Script/hub/Hub_000_SEO.bin", "下級資格手形", ANY, None),   # [Beginner License]
]

F_RANGE = "外射程"   # [outer range]
SIDE_STORY, T_SIDE_STORY, F_SIDE_ITEMS = "SideStory.bin", "外伝", "アイテム"   # [Paralogue], [item]
REWARD, T_NOTICE, T_RENOWN, F_TARGETS, F_REWARD_ITEMS = "Reward.bin", "通知", "名声", "報酬対象", "報酬アイテム"   # [notice], [Renown], [reward target], [reward items]
FACILITY, T_LESSON, T_TEMPLE, F_LESSON_ITEM, F_TEMPLE_ITEMS = "Facility.bin", "稽古", "神殿", "報酬アイテム", "獲得アイテム"   # [Mentoring], [Temple], [reward items], [items gained]
GROWTH, T_SUPPLY, F_SUPPLY_KIND, F_SUPPLY_ITEMS = "Growth.bin", "2部支給アイテム", "種類", "アイテム"   # [Part 2 supply items], [kind], [item]
SUPPLY_THROW = (5, 6)   # javelins, hand axes; 0-4 are the weapon types
THROW_RANGE = 2
TABLE_FILES = (FACILITY, GROWTH, REWARD, SIDE_STORY)   # in path order
H = gamedata_bin.HEADER


def full_key(text):
    """Returns (item ID, whether the text left IID_ out)."""
    return (text, False) if text.startswith(IID) else (IID + text, True)


def as_written(key, bare):
    return key[len(IID):] if bare else key


def gift_rng(seed, key):
    return SplitMix64(seed ^ GIFT_SALT ^ fnv1a64(key.encode()))


def split_level(key):
    """IID_鉄の剣＋３ [Iron Sword +3] -> (IID_鉄の剣, 3)."""
    base, mark, level = key.rpartition(UPGRADE_MARK)
    if mark and len(level) == 1 and "０" <= level <= "９":
        return base, ord(level) - ord("０")
    return key, 0


def at_level(key, copies, level):
    """The weapon's copy at this level, else its highest below, else itself."""
    below = [n for n in copies if n <= level]
    return copies[max(below)] if level > 0 and below else key


def draw_anything(rng, pool):
    """The weighted draw."""
    return pool.weighted(rng)


class Receiver:
    """From the finished Person.bin; owned: what the character joins with, never a gift."""
    __slots__ = ("job", "ranks", "boons", "owned")


def receivers(person_data, jobs, classes=False):
    """Returns ({identifier: Receiver}, {PID: identifier}), from the base records.
    classes: a Commoner is a flamelord before the exam, so it draws as its Beginner class."""
    b = gamedata_bin.GameDataBin(bytes(person_data))
    t = b.table(T_PERSON)
    f = {n: t.field(n).off for n in (F_IDENT, F_CLASS, F_AID, F_REUSE, F_ITEMS, F_EARLY)}
    rank_f = [typed_field(t, n, "u8").off for n in PERSON_RANKS]
    apt_f = [typed_field(t, n, "s8").off for n in TYPES]
    out, idents = {}, {}
    for rec in t.records():
        ident = b.string(rec + f[F_IDENT])
        if ident is None:
            continue
        idents[b.key(rec)] = ident
        if ident in out or b.ptr(rec + f[F_AID]) is None or b.ptr(rec + f[F_REUSE]) is not None:
            continue

        r = Receiver()
        r.job = b.string(rec + f[F_CLASS])
        if classes and r.job == COMMONER:
            r.job = next((x for x in _array(b, rec + f[F_EARLY]) if x and jobs.tier_of(x)), r.job)
        r.ranks = [b.d[H + rec + o] for o in rank_f]
        r.boons = [i for i, o in enumerate(apt_f) if i != SPECIAL and 0 < b.d[H + rec + o] < 128]
        r.owned = {split_level(x)[0] for x in _array(b, rec + f[F_ITEMS]) if x}

        j = jobs.by_key.get(r.job)
        if j is not None:
            best = best_weapon_kind(j)
            if best is not None and not any(r.ranks[k] and j.apt[k] >= 0 for k in range(WEAPON_KINDS)):
                r.ranks[best] = E_RANK
        out[ident] = r
    return out, idents


class Gifts:
    """What every draw reads."""

    def __init__(self, pool, weapons, jobs, person_data, item_data, classes=False):
        self.pool, self.weapons, self.jobs = pool, weapons, jobs
        self.receivers, self.idents = receivers(person_data, jobs, classes)
        b = gamedata_bin.GameDataBin(bytes(item_data))
        t = b.table(T_ITEM)
        fr = t.field(F_RANGE).off
        self.range = {b.key(r): b.d[H + r + fr] for r in t.records()}

    def draw(self, seed, key, old, receiver=None):
        """The item that replaces old; the module's rules."""
        rng = gift_rng(seed, key)
        pool = self.pool
        if pool.kind.get(old, 255) >= WEAPON_KINDS:
            return draw_anything(rng, pool)
        _, level = split_level(old)

        r = self.receivers.get(receiver) if receiver else None
        if r is not None and r.job in self.jobs.by_key:
            w = pick_weapon(rng, self.weapons, self.jobs, r.job, r.ranks, r.boons, player=True, exclude=r.owned)
            if w is not None:
                return at_level(w.key, w.copies, level)
        w = pool.weapons[rng.next() % len(pool.weapons)]
        return at_level(w, pool.copies[w], level)

    def chest(self, seed, key):
        return self.pool.chest_draw(gift_rng(seed, key))

    def supply(self, seed, key, old, row_kind):
        """Part 2's supply stays within its kind; None -> it stays."""
        rng = gift_rng(seed, key)
        pool = self.pool
        if pool.kind.get(old, 255) < WEAPON_KINDS:
            base, level = split_level(old)
            plain = self.weapons.by_key.get(base)
            if plain is None:
                return None
            k, band = plain.kind, plain.need[plain.kind]
            cands = [w for w in self.weapons.pool[k] if w.need[k] == band and not w.variant() and
                     (row_kind not in SUPPLY_THROW or self.range.get(w.key, 0) >= THROW_RANGE)]
            if not cands:
                return None
            w = cands[rng.next() % len(cands)]
            return at_level(w.key, w.copies, level)

        for group in (pool.others, pool.materials):
            if old in group:
                return group[rng.next() % len(group)]
        return None


# >> the scripts <<
def script_paths(chests, gifts):
    """The scripts to edit, in path order, with their entries."""
    out = {}
    for path, text, mode, who in SCRIPTS:
        if (mode in MAP_MODES and chests) or (mode not in MAP_MODES and gifts):
            out.setdefault(path, []).append((text, mode, who))
    return sorted(out.items(), key=lambda x: x[0].lower())


def apply_script(data, seed, g, path, entries):
    """Returns (bytes, (old, new, mode, receiver, count) each); new None -> not found.
    A count the script passes becomes 1, unless the new item is a material."""
    table = asf.constants(data)
    data = bytearray(data)
    name = path.rsplit("/", 1)[-1]
    changes, done = {}, []
    for text, mode, who in entries:
        n = table.index(text) if table is not None else None
        if n is None:
            done.append((text, None, mode, who, None))
            continue

        old, bare = full_key(text)
        if mode in MAP_MODES:
            new = g.chest(seed, "mapchest|%s|%s" % (name, old))
        elif mode == GIFT:
            new = g.draw(seed, "gift|%s|%s" % (who, old), old, who)
        else:
            new = g.draw(seed, "gift|%s|%s" % (name, old), old)
        changes[n] = as_written(new, bare)

        count = None
        if new not in g.pool.materials:
            for at in asf.counts(data, table, n):
                count, data[at] = data[at], 1
        done.append((text, changes[n], mode, who, count))

    if not changes:
        return bytes(data), done
    return asf.set_constants(data, table, changes), done


def script_line(path, done, out):
    def what(mode, who):
        return "%s %s" % (mode, who) if who else mode
    return "randomizer: %s%s: %s (fnv1a64 %016x)" % (
        path, SCRIPT_ZST, ", ".join("%s -> %s (%s%s)" % (old, new if new is not None else "not found, left as it is", what(mode, who),
                                                         ", x%d -> x1" % count if count else "")
                                    for old, new, mode, who, count in done), fnv1a64(out))


# >> the gift tables <<
def _fields(t, name):
    return [f.off for f in t.fields if f.name == name]


def apply_table_file(data, seed, g, name):
    """Returns (bytes, (where, old, new) each)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    tables = {t.name: t for t in b.tables()}
    arrays, singles, done = [], [], []

    def redraw(at, where, key_of, receiver_of=None, kind=None):
        old = _array(b, at)
        if not old or None in old:
            return
        new = list(old)
        for i, text in enumerate(old):
            k, bare = full_key(text)
            if kind is not None:
                n = g.supply(seed, key_of(i), k, kind)
            else:
                who = receiver_of() if receiver_of else None
                n = g.draw(seed, "gift|%s|%s" % (who, k) if who else key_of(i), k, who)
            if n is not None:
                new[i] = as_written(n, bare)
                done.append((where, text, new[i]))
        if new != old:
            arrays.append((at, new))

    if name == SIDE_STORY and T_SIDE_STORY in tables:
        t = tables[T_SIDE_STORY]
        for r in t.records():
            key = b.key(r)
            for o in _fields(t, F_SIDE_ITEMS):
                redraw(r + o, key, lambda i, key=key: "gift|side|%s|%d" % (key, i))
    elif name == REWARD:
        if T_NOTICE in tables:
            t = tables[T_NOTICE]
            ft = _fields(t, F_TARGETS)
            for r in t.records():
                key = b.key(r)
                targets = _array(b, r + ft[0]) if ft else []

                def who(targets=targets):
                    i = g.idents.get(targets[0]) if len(targets) == 1 else None
                    return i if i in g.receivers else None
                for o in _fields(t, F_REWARD_ITEMS):
                    redraw(r + o, key, lambda i, key=key: "gift|notice|%s|%d" % (key, i), who)

        if T_RENOWN in tables:
            t = tables[T_RENOWN]
            for n, r in enumerate(t.records()):
                for o in _fields(t, F_REWARD_ITEMS):
                    redraw(r + o, "renown %d" % (n + 1), lambda i, n=n: "gift|renown|%d|%d" % (n, i))
    elif name == FACILITY:
        if T_LESSON in tables:
            t = tables[T_LESSON]
            for r in t.records():
                key = b.key(r)
                for o in _fields(t, F_LESSON_ITEM):
                    text = b.string(r + o)
                    if text is None or full_key(text)[0] not in g.pool.kind:
                        continue
                    k, bare = full_key(text)
                    new = as_written(g.draw(seed, "gift|lesson|%s" % key, k), bare)
                    singles.append((r + o, new))
                    done.append((key, text, new))

        if T_TEMPLE in tables:
            t = tables[T_TEMPLE]
            for r in t.records():
                key = b.key(r)
                for k, o in enumerate(_fields(t, F_TEMPLE_ITEMS)):
                    redraw(r + o, key, lambda i, key=key, k=k: "gift|temple|%s|%d|%d" % (key, k, i))
    elif name == GROWTH and T_SUPPLY in tables:
        t = tables[T_SUPPLY]
        fk = t.field(F_SUPPLY_KIND).off
        for r in t.records():
            key = b.key(r)
            for o in _fields(t, F_SUPPLY_ITEMS):
                redraw(r + o, key, lambda i, key=key: "gift|supply|%s|%d" % (key, i), kind=b.d[H + r + fk])

    if not arrays and not singles:
        return bytes(data), done
    e = gamedata_edit.Editor(bytes(data))
    for at, new in singles:
        e.set_ptr(at, new)
    write_arrays(e, b.data_size, arrays)
    return e.build(), done


def table_line(name, done, out):
    return "randomizer: %s: gifts: %d drawn again%s (fnv1a64 %016x)" % (
        name, len(done), " (%s)" % ", ".join("%s: %s -> %s" % x for x in done) if done else "", fnv1a64(out))
