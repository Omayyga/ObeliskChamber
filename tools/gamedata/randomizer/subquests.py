# SPDX-License-Identifier: GPL-3.0-or-later
"""Subquest rewards ([fefw] randomize_subquests): GameData/Subquest.bin. The runtime: runtime/games/ObeliskChamber/randomizer/
randomizer_subquests.cpp.

How a reward is stored. Subquest.bin `サブクエスト` has one record per subquest (177); its item reward is the data[] array `アイテム`, of
any length and with no count field: a stack is the same key repeated (村の防衛依頼: Jyoppa five times). Its gold (`金`), fame, mounts,
arts (`習得スキル`), class unlocks and flags are fields of their own. Subquest_P1.bin (the bonus companies' gifts, with items of
Item_P1.bin) is left as it is.

What changes (owner, 2026-12-14, docs/randomizer/HANDOFF.md "### Subquest reward randomiser"):
  - every record, the shop tutorials, negotiations, lessons, shows and duels included;
  - each different item of its vanilla reward is drawn again (items.py ItemPool.weighted: a category by its weight, a sub-group, an
    item; class items included, weapons base forms), in the order they first appear; but a key item stays, with its vanilla count
    (ItemPool.is_key, as the chests and shops keep theirs: the Dancer's Necklace of レダ篇_踊り子への道 goes with its Dancer unlock);
  - then EXTRA_ODDS (per cent for 0, 1, 2, 3) give 0-3 extra items, each a weighted draw too (duplicates allowed);
  - each drawn item comes MATERIAL_COUNT times when it is a material, once otherwise (a weapon, any other item);
  - the gold, fame, mounts, arts, class unlocks and flags stay. A record whose array names no item at some place stays as it is.
The array is written anew at the end of the data (spells.py write_arrays: records can share one). One generator per record
("subquest|<record key>"), so one quest's draw never moves another's.
"""
import gamedata_bin
import gamedata_edit

from .common import SplitMix64, fnv1a64
from .spells import _array, write_arrays

T_QUEST, F_ITEMS = "サブクエスト", "アイテム"
EXTRA_ODDS = (25, 35, 25, 15)             # per cent: 0, 1, 2 or 3 extra items
MATERIAL_COUNT = 5
SUBQUEST_SALT = 0x5355425155455354        # "SUBQUEST"


def quest_rng(seed, key):
    return SplitMix64(seed ^ SUBQUEST_SALT ^ fnv1a64(("subquest|%s" % key).encode()))


def extra_count(rng):
    """How many extras (EXTRA_ODDS)."""
    n = rng.next() % 100
    for i, p in enumerate(EXTRA_ODDS):
        if n < p:
            return i
        n -= p
    return len(EXTRA_ODDS) - 1


def draw_reward(rng, pool):
    """One reward: (item, count)."""
    item = pool.weighted(rng)
    return item, MATERIAL_COUNT if pool.is_material(item) else 1


def apply_subquests(data, seed, pool):
    """Subquest.bin with every record's item reward drawn again and its extras added. Returns (bytes, [(record key, [(item, count)]
    for its vanilla items (drawn, or a key item kept), [(item, count)] extras, how many key items kept)])."""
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
    """The log lines: each quest's rewards (its vanilla items' draws, then its extras), then the summary."""
    def items(x):
        return ", ".join(item if count == 1 else "%s x%d" % (item, count) for item, count in x) or "-"
    lines = ["randomizer: subquests: %s: %s; extras: %s" % (key, items(drawn), items(extras)) for key, drawn, extras, _ in quests]
    kept = sum(k for _, _, _, k in quests)
    lines.append("randomizer: Subquest.bin: %d quests, %d rewards drawn again, %d key items kept, %d extras (fnv1a64 %016x)" % (
        len(quests), sum(len(d) for _, d, _, _ in quests) - kept, kept, sum(len(x) for _, _, x, _ in quests), fnv1a64(out)))
    return lines
