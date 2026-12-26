"""Subquest rewards ([rand] randomize_subquests): Subquest.bin.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_subquests.cpp.

Each different item of a quest's reward is drawn again, then 0-3 extras join. A key item, the gold and everything else stay.
A stack is the same key repeated; materials come in fives.
"""
import gamedata_bin
import gamedata_edit

from .common import SplitMix64, fnv1a64
from .spells import _array, write_arrays

T_QUEST, F_ITEMS = "サブクエスト", "アイテム"   # [subquest], [item]
EXTRA_ODDS = (25, 35, 25, 15)   # per cent: 0, 1, 2 or 3 extras
MATERIAL_COUNT = 5
SUBQUEST_SALT = 0x5355425155455354   # "SUBQUEST"


def quest_rng(seed, key):
    return SplitMix64(seed ^ SUBQUEST_SALT ^ fnv1a64(("subquest|%s" % key).encode()))


def extra_count(rng):
    n = rng.next() % 100
    for i, p in enumerate(EXTRA_ODDS):
        if n < p:
            return i
        n -= p
    return len(EXTRA_ODDS) - 1


def draw_reward(rng, pool):
    """Returns (item, count)."""
    item = pool.weighted(rng)
    return item, MATERIAL_COUNT if pool.is_material(item) else 1


def apply_subquests(data, seed, pool):
    """Returns (bytes, (record, its items drawn or kept, extras, key items kept) each)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = next((x for x in b.tables() if x.name == T_QUEST), None)
    if t is None:
        return bytes(data), []
    fi = t.field(F_ITEMS).off
    arrays, quests = [], []
    for r in t.records():
        key = b.key(r)
        old = _array(b, r + fi)
        if key is None or None in old:
            continue

        rng = quest_rng(seed, key)
        drawn = [(k, old.count(k)) if pool.is_key(k) else draw_reward(rng, pool) for k in dict.fromkeys(old)]
        extras = [draw_reward(rng, pool) for _ in range(extra_count(rng))]
        new = [item for item, count in drawn + extras for _ in range(count)]
        if new != old:
            arrays.append((r + fi, new))
        quests.append((key, drawn, extras, sum(pool.is_key(k) for k in dict.fromkeys(old))))
    if not arrays:
        return bytes(data), quests
    e = gamedata_edit.Editor(bytes(data))
    write_arrays(e, b.data_size, arrays)
    return e.build(), quests


def subquest_lines(quests, out):
    """As the runtime logs it."""
    def items(x):
        return ", ".join(item if count == 1 else "%s x%d" % (item, count) for item, count in x) or "-"
    lines = ["randomizer: subquests: %s: %s; extras: %s" % (key, items(drawn), items(extras)) for key, drawn, extras, _ in quests]
    kept = sum(k for _, _, _, k in quests)
    lines.append("randomizer: Subquest.bin: %d quests, %d rewards drawn again, %d key items kept, %d extras (fnv1a64 %016x)" % (
        len(quests), sum(len(d) for _, d, _, _ in quests) - kept, kept, sum(len(x) for _, _, x, _ in quests), fnv1a64(out)))
    return lines
