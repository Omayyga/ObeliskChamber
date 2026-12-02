# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the item randomization (randomizer/items.py): the pool and the dungeon chests."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
from randomizer import items as ri  # noqa: E402
from randomizer.tests.builders import ROMFS, Builder, group_table, string_list, table  # noqa: E402

ITEM_FIELDS = [("種類", "u8", 1, 0x20), ("用途", "u8", 1, 0x21), ("フラグ", "b32", 4, 0x24)]
DRAW_FIELDS = [("アイテム", "data", 16, 0x20), ("比重", "u16", 2, 0x30)]
OBJECT_FIELDS = [("配置ラベル", "string", 8, 0x20), ("タイプ", "u8", 1, 0x28), ("タイプ引数", "string[]", 16, 0x30)]

# (key, 種類, 用途, フラグ): two weapons, two others; the rest stay out of the pool
ITEMS = [("IID_木製の剣", 0, 1, 0), ("IID_木製の剣＋１", 0, 1, 0), ("IID_銀の槍", 1, 1, 0x400), ("IID_ソレルの輝槍_SCXX_08", 1, 1, 0),
         ("IID_鉄の剣_チュートリアル", 0, 1, 0x100), ("IID_ファイアー", 5, 1, 0), ("IID_鉄の盾", 13, 26, 0), ("IID_傷薬", 14, 2, 0),
         ("IID_質素な武具箱", 14, 17, 0x20), ("IID_金塊", 14, 22, 0), ("IID_天冠の鍵", 14, 22, 0x431), ("IID_馬毛のお守り", 13, 29, 0),
         ("IID_闇弦・黒曜[コーエン]", 13, 29, 0), ("IID_ジール硬貨", 14, 22, 0x2031)]


def item_bin(items=ITEMS, mounts=("IID_馬毛のお守り",)):
    b = Builder()

    def item(at, row):
        _, kind, use, flags = row
        b.data[at + 0x20], b.data[at + 0x21] = kind, use
        struct.pack_into("<I", b.data, at + 0x24, flags)
    table(b, "アイテム", ITEM_FIELDS, 0x28, items, item)

    def draw(at, row):
        b.strptr(at + 0x20, row[1])
    group_table(b, "抽選", DRAW_FIELDS, 0x38, [("指輪箱", [(None, "IID_鉄の盾")]), ("馬_友好LV_1", [(None, m) for m in mounts])],
                draw)
    return b.build()


def hub_dispos(objects):
    """objects: (タイプ, [item IDs]) each."""
    b = Builder()

    def obj(at, row):
        b.data[at + 0x28] = row[1]
        string_list(b, at + 0x30, row[2])
    group_table(b, "オブジェクト", OBJECT_FIELDS, 0x40, [("オブジェクト_A1", [(None, t, its) for t, its in objects])], obj)
    return b.build()


def objects(data):
    b = gb.GameDataBin(data)
    t = b.table("オブジェクト")
    return [(b.value(r, t.field("タイプ")), b.value(r, t.field("タイプ引数"))) for r in t.records()]


class TestItems(unittest.TestCase):
    def test_pool(self):
        pool = ri.ItemPool(item_bin())
        self.assertEqual(pool.weapons, ["IID_木製の剣", "IID_銀の槍"])
        self.assertEqual(pool.others, ["IID_鉄の盾", "IID_傷薬"])
        self.assertTrue(pool.is_key("IID_天冠の鍵") and pool.is_key("IID_ジール硬貨"))
        self.assertFalse(pool.is_key("IID_質素な武具箱") or pool.is_key("IID_無い"))
        self.assertEqual(ri.pool_line(pool), "randomizer: chests: pool of 2 weapons and 2 other items")

    def test_half_and_half(self):
        pool = ri.ItemPool(item_bin())
        rng = ri.SplitMix64(42)
        drawn = [pool.draw(rng) for _ in range(4000)]
        self.assertAlmostEqual(sum(k in pool.weapons for k in drawn) / 4000, 0.5, delta=0.03)
        self.assertEqual(set(drawn), set(pool.weapons + pool.others))

    def test_chests(self):
        pool = ri.ItemPool(item_bin())
        vanilla = hub_dispos([(0, []), (1, ["IID_傷薬", "IID_金塊"]), (1, ["IID_天冠の鍵", "IID_傷薬"]), (4, ["IID_ジール硬貨"]),
                              (2, ["10P", "1"]), (1, ["IID_鉄の盾"])])
        out, drawn, kept = ri.apply_chests(vanilla, 7, pool, "Dng_001.bin")
        self.assertEqual(len(drawn), 2)
        self.assertEqual(kept, [["IID_天冠の鍵", "IID_傷薬"]])
        before, after = objects(vanilla), objects(out)
        for i in (0, 2, 3, 4):
            self.assertEqual(before[i], after[i])
        self.assertEqual([after[1][1], after[5][1]], [new for _, new in drawn])
        self.assertEqual([len(after[1][1]), len(after[5][1])], [2, 1])
        for k in after[1][1] + after[5][1]:
            self.assertIn(k, pool.weapons + pool.others)
        self.assertEqual(ri.apply_chests(vanilla, 7, pool, "Dng_001.bin")[0], out)
        self.assertTrue(any(ri.apply_chests(vanilla, s, pool, "Dng_001.bin")[0] != out for s in range(8, 20)))
        # a chest's draw is its own: the key chest kept or not, the last chest draws the same
        alone = hub_dispos([(1, ["IID_傷薬", "IID_金塊"]), (1, ["IID_傷薬"]), (1, ["IID_鉄の盾"])])
        self.assertEqual(objects(ri.apply_chests(alone, 7, pool, "Dng_001.bin")[0])[2], after[5])
        self.assertEqual(ri.apply_chests(hub_dispos([(0, [])]), 7, pool, "Dng_001.bin"), (hub_dispos([(0, [])]), [], []))
        line = ri.chests_line("GameData/HubDispos/Dng_001.bin", drawn, kept, out)
        self.assertTrue(line.startswith("randomizer: GameData/HubDispos/Dng_001.bin: 2 chests drawn again (%s + %s, %s), 1 with a key "
                                        "item kept (fnv1a64 " % tuple(after[1][1] + after[5][1])))
        self.assertEqual(ri.chests_line("x", [], [["a"]], b""), "randomizer: x: 0 chests drawn again, 1 with a key item kept "
                                                                "(fnv1a64 cbf29ce484222325)")


@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestItemsInGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROMFS, "GameData", "Item.bin"), "rb") as fh:
            cls.pool = ri.ItemPool(fh.read())

    def test_pool(self):
        p = self.pool
        self.assertEqual((len(p.weapons), len(p.others)), (117, 118))
        for k in ("IID_アウロラの星槍", "IID_アンスウェラー", "IID_闇剣エンジュラ", "IID_カーラの聖弓", "IID_木製の剣"):
            self.assertIn(k, p.weapons)
        for k in ("IID_下級資格手形", "IID_最上級資格手形", "IID_力のしずく", "IID_傷薬", "IID_魔除けの盾", "IID_射手の指輪"):
            self.assertIn(k, p.others)
        for k in ("IID_馬毛のお守り", "IID_馬毛の友宝", "IID_天冠の鍵", "IID_ムーサの首飾り", "IID_質素な武具箱", "IID_金塊", "IID_錬成石",
                  "IID_ファイアー", "IID_鉄の剣＋１", "IID_ソレルの輝槍_SCXX_08", "IID_戦象兵資格手形"):
            self.assertNotIn(k, p.weapons + p.others)

    def test_chests(self):
        root = os.path.join(ROMFS, "GameData", ri.HUB_DISPOS)
        n_drawn = n_kept = 0
        for name in sorted(os.listdir(root)):
            with open(os.path.join(root, name), "rb") as fh:
                vanilla = fh.read()
            out, drawn, kept = ri.apply_chests(vanilla, 2410912943095351064, self.pool, name)
            n_drawn, n_kept = n_drawn + len(drawn), n_kept + len(kept)
            if name == "Dng_022.bin":
                self.assertEqual((out, len(kept)), (vanilla, 8))
            if not drawn:
                self.assertEqual(out, vanilla)
                continue
            before, after = objects(vanilla), objects(out)
            changed = [i for i, (x, y) in enumerate(zip(before, after)) if x != y]
            self.assertTrue(all(before[i][0] == ri.CHEST_TYPE and len(before[i][1]) == len(after[i][1]) for i in changed))
            for _, new in drawn:
                for k in new:
                    self.assertIn(k, self.pool.weapons + self.pool.others)
                    self.assertNotIn(ri.UPGRADE_MARK, k)
            self.assertEqual(gb.GameDataBin(out).data_size, gb.GameDataBin(vanilla).data_size)
        self.assertEqual((n_drawn, n_kept), (98, 13))


if __name__ == "__main__":
    unittest.main()
