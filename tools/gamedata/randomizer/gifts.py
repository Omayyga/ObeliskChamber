# SPDX-License-Identifier: GPL-3.0-or-later
"""Story gifts and battle-map chests ([fefw] randomize_gifts, randomize_mapchests): the items the story hands out (the compiled scripts'
constants, asf.py, and five GameData tables), the chests on battle maps and the items lying on them. The runtime:
runtime/games/ObeliskChamber/randomizer/randomizer_gifts.cpp. Owner's design, 2026-12-04 (docs/randomizer/HANDOFF.md "5i + battle-map
chests").

The scripts (SCRIPTS, found by hand: a constant is edited only when listed there; some scripts name an item without its IID_, the
engine adds it, and the replacement is written the same way):
  - CHEST: a battle-map chest (EventEntryTbox), PICKUP: an item lying on a battle map (TerrainTrickSetItem): any item, as a dungeon
    chest draws (items.py ItemPool.draw: a weapon or another item, half and half; base forms). [fefw] randomize_mapchests. Two chests
    naming one constant get the same item (owner: OK).
  - GIFT: given to a known character (its identifier): a weapon becomes a weapon that character can wield, drawn as classes.py draws a
    starting weapon for its class, ranks and boons (pick_weapon()), from its base record in Person.bin as the other parts left it (with
    no rank in any weapon type its class can use, E in the class's best type, as classes.py gives a record: vanilla Hong Hua), never
    a weapon it joins with (owner, 2026-12-10: its base record's starting weapons, 初期アイテム, by their plain form: Hong Hua's
    Salamander+3 was often her own starting weapon); a gift
    that is not a weapon becomes anything (draw_anything()). One draw per character and item ("gift|<identifier>|<item>"), so every place
    giving that item to that character gives the same one (Hong Hua's Salamander+3: Kunlun's pickup and offer, Part 3 Ch. 1's re-gift).
  - ANY: no known receiver (the convoy, whoever defeats Dagda): a weapon becomes any pool weapon, anything else anything.
  A gift is never a story variant of a weapon (classes.py VARIANT_MARK: Ugo's Bow with range 20; owner, 2026-12-06: enemies only).
  A weapon keeps the gift's upgrade level: a ＋3 gift becomes the new weapon's ＋3 copy, or its highest copy below that (none: plain).
  The rest stays (the owner's choices): the Prologue's tutorial Vulnerary, the lords' rejoin items (Growth.bin 自動成長主人公付与アイテム),
  key items, objectives, checks of what a unit holds, enemies' weapons.
The GameData tables ([fefw] randomize_gifts), each item drawn as ANY unless said:
  - SideStory.bin 外伝 アイテム: the side stories' rewards;
  - Reward.bin 通知 報酬アイテム: story rewards (a row naming one character in 報酬対象 is a GIFT to it: Lulu's Spear for Ludia);
    名声 報酬アイテム: the renown levels' rewards;
  - Facility.bin 稽古 報酬アイテム: the lessons' rewards; 神殿 獲得アイテム (both fields): the gods' trials;
  - Growth.bin 2部支給アイテム: Part 2's supply. The game hands each unit the row of its weapon type, so a weapon stays usable by the
    same units: a weapon of the same type and the same rank requirement (classes.py Weapons pool), a ranged one (外射程 2 or more) in the
    throwing rows (SUPPLY_THROW), at the gift's upgrade level; another pool item becomes one of its own pool (others, materials);
    anything else (licences, Magic Echo) stays.
Every draw has a generator of its own: the seed, GIFT_SALT and its key.
"""
import gamedata_bin
import gamedata_edit

from . import asf
from .common import SplitMix64, fnv1a64
from .classes import COMMONER, E_RANK, PERSON_RANKS, SPECIAL, TYPES, WEAPON_KINDS, best_weapon_kind, pick_weapon, typed_field
from .spells import _array, write_arrays

GIFT_SALT = 0x4749465453                  # "GIFTS"
CHEST, PICKUP, GIFT, ANY = "chest", "pickup", "gift", "any"
MAP_MODES = (CHEST, PICKUP)               # randomize_mapchests; the others: randomize_gifts
IID = "IID_"
UPGRADE_MARK = "＋"
SCRIPT_ZST = ".zst"                        # the scripts are zstd-compressed in the RomFS

# (script, constant, mode, receiver): the script's path in the RomFS (without .zst), the constant's text as the script writes it
SCRIPTS = [
    # battle-map chests (EventEntryTbox)
    ("Script/bmap/SC11_06.bin", "IID_鉄の盾", CHEST, None),          # Qualifier: Thundercloud Knights (Cai Ch. 5, Dietrich Ch. 4)
    ("Script/bmap/SC11_06.bin", "IID_斬馬刀", CHEST, None),
    ("Script/bmap/SC11_07.bin", "IID_金塊", CHEST, None),            # Battle vs. the Har Hali (Cai Ch. 6)
    ("Script/bmap/SC14_01.bin", "IID_ショートボウ", CHEST, None),      # Battle vs. Balboa (Leda Ch. 2)
    ("Script/bmap/SC14_15.bin", "IID_高級な武具箱", CHEST, None),      # Finals: Battle vs. Bertrand (Leda Ch. 12): both chests
    ("Script/bmap/SCXX_06.bin", "IID_聖水", CHEST, None),            # Orchel's Regret (side story): both chests
    # items lying on battle maps (TerrainTrickSetItem)
    ("Script/bmap/SC11_06.bin", "IID_金塊", PICKUP, None),
    ("Script/bmap/SC11_09.bin", "IID_清めの剣", PICKUP, None),
    ("Script/bmap/SC11_12.bin", "IID_ハンマー", PICKUP, None),
    ("Script/bmap/SC11_12.bin", "IID_サンダーソード", PICKUP, None),
    ("Script/bmap/SC12_10.bin", "IID_良質な武具箱", PICKUP, None),
    ("Script/bmap/SC14_06.bin", "IID_良質な武具箱", PICKUP, None),
    # gifts to a known character ("" in ItemGain: the route's hero)
    ("Script/bmap/SC12_01.bin", "IID_シンザのモリ", GIFT, "Dit"),      # Dietrich Ch. 2, Ending
    ("Script/bmap/SC12_12.bin", "IID_魔槍グランシーダ", GIFT, "Esm"),   # Dietrich Ch. 8, Ending: Esmeralda (the hero when she is full)
    ("Script/bmap/SC13_00.bin", "IID_マハマドゥの槍", GIFT, "Seo"),    # Theodora Ch. 1: given and equipped
    ("Script/bmap/SC14_06.bin", "IID_ハンマー", GIFT, "Led"),         # Leda Ch. 5: "Consider it an offering from me"
    ("Script/hub/Hub_Btl_250.bin", "サラマンダー＋３", GIFT, "Kou"),    # Kunlun (Prologue Ch. 2): found in the sand, offered to Hong Hua
    ("Script/bmap/SC00_06.bin", "サラマンダー＋３", GIFT, "Kou"),       # Part 3 Ch. 1: given to Hong Hua again if she lacks it
    # gifts to the convoy or to no one known
    ("Script/bmap/SC30_06.bin", "IID_ダグザの棍棒", ANY, None),        # Part 2 Ch. 5: to whoever defeats Dagda
    ("Script/bmap/SCXX_07.bin", "IID_マジックアレイ", ANY, None),       # Anatolia's side story, Ending
    ("Script/bmap/SCXX_07.bin", "IID_安寧の露", ANY, None),
    ("Script/bmap/SC12_08.bin", "玉鋼", ANY, None),                   # Black-Sand Steel to Dietrich (not a weapon)
    ("Script/bmap/SCXX_08.bin", "玉鋼", ANY, None),
    ("Script/hub/Hub_Btl_250.bin", "砂虫肉", ANY, None),             # Kunlun: Sandworm Meat
    ("Script/hub/Dng_040.bin", "砂虫肉", ANY, None),                 # the Prologue's first dungeon: Sandworm Meat at the rest point
    ("Script/hub/Hub_000_KAI.bin", "熟成ゴーシュ", ANY, None),          # scouting reward
    ("Script/hub/Hub_000_KAI.bin", "下級資格手形", ANY, None),          # licence exam reward
    ("Script/hub/Hub_000_LED.bin", "真紅の薔薇の花束", ANY, None),
    ("Script/hub/Hub_000_LED.bin", "下級資格手形", ANY, None),
    ("Script/hub/Hub_000_SEO.bin", "サラミスの菓子", ANY, None),
    ("Script/hub/Hub_000_SEO.bin", "下級資格手形", ANY, None),
]

T_PERSON, F_IDENT, F_CLASS, F_AID, F_REUSE, F_ITEMS = "個人", "識別子", "兵種", "アセットフラグ", "アセット流用", "初期アイテム"
F_EARLY = "前期デフォルト兵種"
T_ITEM, F_RANGE = "アイテム", "外射程"
SIDE_STORY, T_SIDE_STORY, F_SIDE_ITEMS = "SideStory.bin", "外伝", "アイテム"
REWARD, T_NOTICE, T_RENOWN, F_TARGETS, F_REWARD_ITEMS = "Reward.bin", "通知", "名声", "報酬対象", "報酬アイテム"
FACILITY, T_LESSON, T_TEMPLE, F_LESSON_ITEM, F_TEMPLE_ITEMS = "Facility.bin", "稽古", "神殿", "報酬アイテム", "獲得アイテム"
GROWTH, T_SUPPLY, F_SUPPLY_KIND, F_SUPPLY_ITEMS = "Growth.bin", "2部支給アイテム", "種類", "アイテム"
SUPPLY_THROW = (5, 6)                     # 2部支給アイテム 種類: javelins, hand axes (sword..gauntlets are 0-4, = the weapon types)
THROW_RANGE = 2
TABLE_FILES = (FACILITY, GROWTH, REWARD, SIDE_STORY)   # path order
H = gamedata_bin.HEADER


def full_key(text):
    """(the item ID, whether the text left its IID_ out): scripts and a few tables (Facility.bin 神殿) name items without it."""
    return (text, False) if text.startswith(IID) else (IID + text, True)


def as_written(key, bare):
    return key[len(IID):] if bare else key


def gift_rng(seed, key):
    return SplitMix64(seed ^ GIFT_SALT ^ fnv1a64(key.encode()))


def split_level(key):
    """(the key without its upgrade, the level): IID_鉄の剣＋３ -> (IID_鉄の剣, 3); a plain key: (key, 0)."""
    base, mark, level = key.rpartition(UPGRADE_MARK)
    if mark and len(level) == 1 and "０" <= level <= "９":
        return base, ord(level) - ord("０")
    return key, 0


def at_level(key, copies, level):
    """Plain weapon `key` at `level`: its copy there (copies {level: key}), else its highest below, else itself."""
    below = [n for n in copies if n <= level]
    return copies[max(below)] if level > 0 and below else key


def draw_anything(rng, pool):
    """Anything at all: a weapon, another item or a material (a third each), then one of them; weapons base forms."""
    group = (pool.weapons, pool.others, pool.materials)[rng.next() % 3]
    return group[rng.next() % len(group)]


class Receiver:
    """A character's base record as the other parts left Person.bin: its class, ranks (classes.py PERSON_RANKS), boons and the plain
    forms of the items it joins with (owned)."""
    __slots__ = ("job", "ranks", "boons", "owned")


def receivers(person_data, jobs, classes=False):
    """{identifier: Receiver} from each character's base record (its own model, none borrowed; the first in file order), and
    {PID: identifier} of every record. A record with no rank in any weapon type its class can use gets E in the class's best one
    (classes.py apply_person's rule). classes: randomize_classes is on, so a Commoner receiver is a route lord waiting for its exam
    (classes.EXAM_LORDS): it draws as its drawn Beginner class (the first class with a tier in its 前期デフォルト兵種)."""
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
    """What every draw reads: the item pool (items.py ItemPool), the classes' weapons and jobs (classes.py), the receivers and each
    weapon's outer range."""

    def __init__(self, pool, weapons, jobs, person_data, item_data, classes=False):
        self.pool, self.weapons, self.jobs = pool, weapons, jobs
        self.receivers, self.idents = receivers(person_data, jobs, classes)
        b = gamedata_bin.GameDataBin(bytes(item_data))
        t = b.table(T_ITEM)
        fr = t.field(F_RANGE).off
        self.range = {b.key(r): b.d[H + r + fr] for r in t.records()}

    def draw(self, seed, key, old, receiver=None):
        """The item replacing `old` (an item ID), drawn with generator `key`: see the module's rules."""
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
        return self.pool.draw(gift_rng(seed, key))

    def supply(self, seed, key, old, row_kind):
        """Part 2's supply: `old` drawn again within its kind (see the module's rules), or None when it stays."""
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


# ---- the scripts ---------------------------------------------------------------------------------------------------------------------
def script_paths(chests, gifts):
    """The scripts to edit, in path order, with their entries."""
    out = {}
    for path, text, mode, who in SCRIPTS:
        if (mode in MAP_MODES and chests) or (mode not in MAP_MODES and gifts):
            out.setdefault(path, []).append((text, mode, who))
    return sorted(out.items(), key=lambda x: x[0].lower())


def apply_script(data, seed, g, path, entries):
    """A script (decompressed; path: its RomFS path without .zst) with its listed constants drawn again, and a count the script passes
    with one (asf.counts(): Dng_040's rest point, 5) set to 1 unless the new item is a material (owner, 2026-12-11). Returns (bytes,
    [(old, new, mode, receiver, count)]), count the old count set to 1 or None; the bytes as they were when a constant is missing (each
    one missing is listed with new None)."""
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


# ---- the GameData tables ---------------------------------------------------------------------------------------------------------------
def _fields(t, name):
    return [f.off for f in t.fields if f.name == name]


def apply_table_file(data, seed, g, name):
    """One of TABLE_FILES with its gifts drawn again. Returns (bytes, [(where, old, new)])."""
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
