# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the subquest rewards (randomizer/subquests.py)."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
import gamedata_edit  # noqa: E402
from randomizer import items as ri, subquests as rq  # noqa: E402
from randomizer.common import SplitMix64  # noqa: E402
from randomizer.tests.builders import ROMFS, Builder, table  # noqa: E402
from randomizer.tests.test_items import item_bin  # noqa: E402

QUEST_FIELDS = [("名前", "string", 8, 0x20), ("金", "u16", 2, 0x28), ("名声", "u16", 2, 0x2a), ("アイテム", "data[]", 16, 0x30)]


def subquest_bin(quests):
    """quests: (key, gold, [items]) each; the items a data[] array (16-byte elements)."""
    b, later = Builder(), []

    def quest(at, row):
        key, gold, items = row
        b.strptr(at + 0x20, "M" + key)
        struct.pack_into("<HH", b.data, at + 0x28, gold, 10)
        struct.pack_into("<I", b.data, at + 0x30, len(items) | 16 << 16)
        later.append((at, items))             # the arrays after the records (a table's records lie one after another)
    table(b, rq.T_QUEST, QUEST_FIELDS, 0x40, quests, quest)
    for at, items in later:
        if items:
            arr = len(b.data)
            b.data += bytes(16 * len(items))
            for i, s in enumerate(items):
                b.strptr(arr + 16 * i, s)
            struct.pack_into("<Q", b.data, at + 0x38, arr)
            b.rel.append(at + 0x38)
    return b.build()


def rewards(data):
    b = gb.GameDataBin(data)
    t = b.table(rq.T_QUEST)
    return [(b.key(r), b.value(r, t.field("金")), b.value(r, t.field("名声")), b.value(r, t.field("名前")), b.value(r, t.field("アイテム")))
            for r in t.records()]


QUESTS = [("SQID_A", 600, ["IID_ヤクの乳", "IID_ヤクの乳", "IID_ヤクの乳"]), ("SQID_B", 0, []),
          ("SQID_C", 1000, ["IID_傷薬", "IID_錬成石", "IID_傷薬"]), ("SQID_D", 0, ["IID_天冠の鍵"])]


class TestSubquests(unittest.TestCase):
    def setUp(self):
        self.pool = ri.ItemPool(item_bin())

    def check(self, vanilla, out, quests):
        before, after = rewards(vanilla), rewards(out)
        self.assertEqual([x[:4] for x in before], [x[:4] for x in after])     # gold, fame, name kept
        for (key, drawn, extras, kept), (_, _, _, _, old), (k1, _, _, _, new) in zip(quests, before, after):
            self.assertEqual(key, k1)
            self.assertEqual(len(drawn), len(dict.fromkeys(old)))
            self.assertIn(len(extras), (0, 1, 2, 3))
            self.assertEqual(new, [i for i, c in drawn + extras for _ in range(c)])
            for (item, count), was in zip(drawn, dict.fromkeys(old)):
                if self.pool.is_key(was):
                    self.assertEqual((item, count), (was, old.count(was)))       # a key item stays
            for item, count in drawn + extras:
                self.assertEqual(count, 5 if self.pool.is_material(item) else 1, item)
                self.assertNotIn(ri.UPGRADE_MARK, item)                          # base forms only
            self.assertEqual(kept, sum(self.pool.is_key(k) for k in dict.fromkeys(old)))

    def test_rewards(self):
        vanilla = subquest_bin(QUESTS)
        extras = [0, 0, 0, 0]
        for seed in range(1, 200):
            out, quests = rq.apply_subquests(vanilla, seed, self.pool)
            self.check(vanilla, out, quests)
            for _, _, x, _ in quests:
                extras[len(x)] += 1
            self.assertEqual(rq.apply_subquests(vanilla, seed, self.pool)[0], out)
        n = sum(extras)
        for i, p in enumerate(rq.EXTRA_ODDS):
            self.assertAlmostEqual(extras[i] / n, p / 100, delta=0.04, msg=i)

    def test_own_generator(self):
        # a quest's draw is its own: the others there or not, SQID_C draws the same
        alone = rq.apply_subquests(subquest_bin(QUESTS[2:3]), 7, self.pool)[1]
        both = rq.apply_subquests(subquest_bin(QUESTS), 7, self.pool)[1]
        self.assertEqual(alone[0], both[2])

    def test_shared_array(self):
        # two records sharing one array (as route copies may): each gets its own
        vanilla = subquest_bin([("SQID_A", 0, ["IID_傷薬"]), ("SQID_A_カイ", 0, ["IID_錬成石"])])
        b = gb.GameDataBin(vanilla)
        recs = list(b.table(rq.T_QUEST).records())
        e = gamedata_edit.Editor(vanilla)
        e.copy_ptr(recs[1] + 0x38, recs[0] + 0x38)
        shared = e.build()
        for seed in range(1, 30):
            out, quests = rq.apply_subquests(shared, seed, self.pool)
            self.check(shared, out, quests)

    def test_lines(self):
        out, quests = rq.apply_subquests(subquest_bin(QUESTS), 3, self.pool)
        lines = rq.subquest_lines(quests, out)
        self.assertEqual(len(lines), len(QUESTS) + 1)
        self.assertTrue(lines[3].startswith("randomizer: subquests: SQID_D: IID_天冠の鍵; extras: "))
        self.assertTrue(lines[1].startswith("randomizer: subquests: SQID_B: -; extras: "))
        self.assertTrue(lines[-1].startswith("randomizer: Subquest.bin: 4 quests, 3 rewards drawn again, 1 key items kept, %d extras (fnv1a64 "
                                             % sum(len(x) for _, _, x, _ in quests)))
        self.assertEqual(rq.subquest_lines([("SQID_X", [("IID_a", 5), ("IID_b", 1)], [], 0)], b"")[0],
                         "randomizer: subquests: SQID_X: IID_a x5, IID_b; extras: -")

    def test_extra_count(self):
        rng = SplitMix64(5)
        self.assertEqual({rq.extra_count(rng) for _ in range(500)}, {0, 1, 2, 3})


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestSubquestsInGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROMFS, "GameData", "Item.bin"), "rb") as fh:
            cls.pool = ri.ItemPool(fh.read())
        with open(os.path.join(ROMFS, "GameData", "Subquest.bin"), "rb") as fh:
            cls.vanilla = fh.read()

    def test_rewards(self):
        p = self.pool
        anything = set(p.weapons) | set(p.others) | set(p.materials) | set(p.valuables) | set(p.classes)
        out, quests = rq.apply_subquests(self.vanilla, 2025965193944473957, p)
        self.assertEqual(len(quests), 177)
        self.assertEqual(sum(len(d) for _, d, _, _ in quests), 63)
        self.assertEqual(sum(k for _, _, _, k in quests), 1)                            # the Dancer's Necklace
        dancer = next(d for key, d, _, _ in quests if key == "SQID_レダ篇_踊り子への道")
        self.assertEqual(dancer, [("IID_踊り子資格手形", 1)])
        for key, drawn, extras, _ in quests:
            for item, count in drawn + extras:
                self.assertTrue(item in anything or item == "IID_踊り子資格手形", (key, item))
        # every other field of every record as it was
        b0, b1 = gb.GameDataBin(self.vanilla), gb.GameDataBin(out)
        t0, t1 = b0.table(rq.T_QUEST), b1.table(rq.T_QUEST)
        for r0, r1 in zip(t0.records(), t1.records()):
            x0, x1 = b0.record(t0, r0), b1.record(t1, r1)
            x0.pop(rq.F_ITEMS, None), x1.pop(rq.F_ITEMS, None)
            self.assertEqual(x0, x1)
        for name in ("納品アイテム種類", "兵種解放"):                                       # the other tables too
            self.assertEqual(b0.dump()[name], b1.dump()[name])

    def test_class_items(self):
        # about 3 % of the draws: a few class items a run, never the same count every seed
        seen = [sum(item in self.pool.classes for _, d, x, _ in rq.apply_subquests(self.vanilla, seed, self.pool)[1] for item, _ in d + x)
                for seed in range(1, 41)]
        self.assertAlmostEqual(sum(seen) / len(seen), 0.03 * (62 + 177 * 1.3), delta=2.5)
        self.assertGreater(len(set(seen)), 2)


if __name__ == "__main__":
    unittest.main()
