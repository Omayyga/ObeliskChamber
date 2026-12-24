"""Tests of the items: the pool, the weighted draw, the chests, shops, boxes and town pickups."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
from randomizer import items as ri  # noqa: E402
from randomizer.tests.builders import ROMFS, Builder, group_table, string_list, table  # noqa: E402

ITEM_FIELDS = [("種類", "u8", 1, 0x20), ("用途", "u8", 1, 0x21), ("価値", "u8", 1, 0x22), ("威力", "u8", 1, 0x23), ("フラグ", "b32", 4, 0x24),
               ("値段", "u32", 4, 0x28)] + [(n, "u8", 1, 0x2c + i) for i, n in enumerate(("剣", "槍", "斧", "弓", "格闘", "黒魔", "白魔", "特殊"))]   # [kind], [use], [value], [might], [flags], [price], then the ranks
SHOP_FIELDS = [("アイテム", "data", 16, 0x20), ("販売条件", "string[]", 16, 0x30), ("交換対象", "data[]", 16, 0x40), ("交換個数", "u8[]", 16, 0x50),
               ("値段", "u16", 2, 0x60), ("割引率", "s8", 1, 0x62), ("在庫数", "u8", 1, 0x63), ("章補給", "u8", 1, 0x64)]   # [item], [sale conditions], [trade items], [trade counts], [price], [discount], [stock], [chapter restock]
DUNGEON_FIELDS = [(n, t, 16, 0x20 + 0x30 * k + 0x10 * j) for k in range(4)
                  for j, (n, t) in enumerate((("アイテム", "string[]"), ("出現数", "s16[]"), ("確率", "s8[]")))]   # [item], [count], [chance]
DRAW_FIELDS = [("アイテム", "data", 16, 0x20), ("比重", "u16", 2, 0x30)]   # [item], [weight]
OBJECT_FIELDS = [("配置ラベル", "string", 8, 0x20), ("タイプ", "u8", 1, 0x28), ("タイプ引数", "string[]", 16, 0x30)]   # [placement label], [type], [type arguments]

# >> key, 種類 [kind], 用途 [use], フラグ [flags], 値段 [price], 価値 [value], 威力 [might], rank; some stay out of the pools <<
ITEMS = [("IID_木製の剣", 0, 1, 0, 300, 1, 2, 1), ("IID_青銅の剣", 0, 1, 0, 500, 1, 4, 1), ("IID_木製の剣＋１", 0, 1, 0, 400, 1, 3, 1), ("IID_木製の剣＋３", 0, 1, 0, 600, 1, 5, 1),   # [Wooden Sword], [Bronze Sword], [Wooden Sword +1], [Wooden Sword +3]
         ("IID_銀の槍", 1, 1, 0x400, 100, 5, 14, 9), ("IID_ソレルの輝槍_SCXX_08", 1, 1, 0),   # [Silver Spear], [Shining Spear]
         ("IID_鉄の剣_チュートリアル", 0, 1, 0x100), ("IID_ファイアー", 5, 1, 0), ("IID_鉄の盾", 13, 26, 0, 1500, 2), ("IID_傷薬", 14, 2, 0, 300, 1),   # [Iron Sword, tutorial], [Fire], [Iron Shield], [Vulnerary]
         ("IID_質素な武具箱", 14, 17, 0x20), ("IID_金塊", 14, 22, 0), ("IID_天冠の鍵", 14, 22, 0x431), ("IID_馬毛のお守り", 13, 29, 0),   # [Simple Weapon Crate], [Bullion], [Key of the Diadem], [Swift-Horse Amulet]
         ("IID_闇弦・黒曜[コーエン]", 13, 29, 0), ("IID_ジール硬貨", 14, 22, 0x2031), ("IID_錬成石", 14, 13, 0, 100, 1),   # [Dark Obsidian], [Djilu Coin], [Smithing Stone]
         ("IID_ヤクの乳", 14, 19, 0, 50, 1), ("IID_下級資格手形", 14, 14, 0, 300, 1), ("IID_復興資材", 14, 22, 0x31, 500, 1),   # [Yarc Milk], [Beginner License], [Building Materials]
         ("IID_転生の蓮華", 14, 14, 0x431, 0, 4), ("IID_馬のフン", 14, 22, 0, 10, 0), ("IID_木彫りのジュラ像", 14, 14, 0x2031)]   # [Lotus of Reincarnation], [Horse Manure], [Jurah Carving]


def item_bin(items=ITEMS, mounts=("IID_馬毛のお守り",)):
    b = Builder()

    def item(at, row):
        _, kind, use, flags, price, value, might, rank = tuple(row) + (0, 0, 0, 0)[len(row) - 4:]
        b.data[at + 0x20], b.data[at + 0x21], b.data[at + 0x22], b.data[at + 0x23] = kind, use, value, might
        struct.pack_into("<II", b.data, at + 0x24, flags, price)
        b.data[at + 0x2c + min(kind, 7)] = rank
    table(b, "アイテム", ITEM_FIELDS, 0x38, items, item)

    def draw(at, row):
        b.strptr(at + 0x20, row[1])
    group_table(b, "抽選", DRAW_FIELDS, 0x38, [("指輪箱", [(None, "IID_鉄の盾")]), ("馬_友好LV_1", [(None, m) for m in mounts])],   # [Ring Crate], [horse, friendship level 1]
                draw)
    return b.build()


def shop_bin(shops):
    """shops: (name, (item, conditions, trades, price, stock) each)."""
    b = Builder()
    rows = [(name, [(None,) + row for row in rows]) for name, rows in shops]

    def row(at, r):
        _, item, conds, trades, price, stock = r
        b.strptr(at + 0x20, item)
        string_list(b, at + 0x30, conds)
        struct.pack_into("<I", b.data, at + 0x40, len(trades) | 16 << 16)
        if trades:
            arr = len(b.data)
            b.data += bytes(16 * len(trades))
            for i, t in enumerate(trades):
                b.strptr(arr + 16 * i, t)
            struct.pack_into("<Q", b.data, at + 0x48, arr)
            b.rel.append(at + 0x48)
        struct.pack_into("<HbBB", b.data, at + 0x60, price, 25, stock, stock)

    group_table(b, "店", SHOP_FIELDS, 0x68, rows, row)   # [shop]
    return b.build()


def shop_rows(data):
    b = gb.GameDataBin(data)
    t = b.table("店")
    return [(g, [(b.value(r, t.field("アイテム")), b.value(r, t.field("販売条件")), b.value(r, t.field("交換対象")),
                  b.value(r, t.field("値段")), b.value(r, t.field("割引率")), b.value(r, t.field("在庫数")))
                 for r in recs]) for g, recs in t.groups]


def dungeon_bin(dungeons):
    """dungeons: (key, four sets of items, counts and chances)."""
    b = Builder()
    rows, later = [(k, sets) for k, sets in dungeons], []
    table(b, "各ダンジョン", DUNGEON_FIELDS, 0x20 + 0x30 * 4, rows, lambda at, row: later.append((at, row)))
    for at, (_, sets) in later:
        for k, (items, counts, chances) in enumerate(sets):
            base = at + 0x20 + 0x30 * k
            string_list(b, base, items)
            for off, vals, es, fmt in ((base + 0x10, counts, 2, "<h"), (base + 0x20, chances, 1, "<b")):
                struct.pack_into("<I", b.data, off, len(vals) | es << 16)
                arr = len(b.data)
                b.data += bytes(8)
                for i, v in enumerate(vals):
                    struct.pack_into(fmt, b.data, arr + es * i, v)
                struct.pack_into("<Q", b.data, off + 8, arr)
                b.rel.append(off + 8)
    return b.build()


def drop_sets(data):
    b = gb.GameDataBin(data)
    t = b.table("各ダンジョン")
    fields = [f for f in t.fields if f.name in ("アイテム", "出現数", "確率")]
    out = {}
    for r in t.records():
        sets = []
        for k in range(4):
            items, counts, chances = (b.value(r, fields[3 * k + j]) for j in range(3))
            sets.append((items, [int.from_bytes(bytes.fromhex(c), "little", signed=True) for c in counts],
                         [int.from_bytes(bytes.fromhex(c), "little", signed=True) for c in chances]))
        out[b.key(r)] = sets
    return out


def hub_dispos(objects):
    """objects: (type, items) each."""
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
    def test_unbound_key(self):
        self.assertEqual(ri.unbound_key("IID_アウロラの星槍"), "IID_アウロラの星槍[複製]")   # [Star Spear]
        self.assertEqual(ri.unbound_key("IID_アウロラの星槍＋３"), "IID_アウロラの星槍[複製]＋３")
        self.assertEqual(ri.unbound_key("IID_アンスウェラー改"), "IID_アンスウェラー改[複製]")   # [Answerer Arisen]

    def test_pool(self):
        pool = ri.ItemPool(item_bin())
        self.assertEqual(pool.weapons, ["IID_木製の剣", "IID_青銅の剣", "IID_銀の槍"])
        self.assertEqual(pool.others, ["IID_鉄の盾", "IID_傷薬", "IID_下級資格手形"])
        self.assertEqual(pool.materials, ["IID_錬成石", "IID_ヤクの乳"])
        self.assertEqual(pool.copies, {"IID_木製の剣": {1: "IID_木製の剣＋１", 3: "IID_木製の剣＋３"}, "IID_青銅の剣": {}, "IID_銀の槍": {}})

        self.assertEqual(pool.valuables, ["IID_質素な武具箱", "IID_金塊"])   # no manure
        self.assertEqual(pool.classes, ["IID_転生の蓮華"])   # never a subquest's item
        self.assertEqual(pool.categories, [[["IID_木製の剣", "IID_青銅の剣"], ["IID_銀の槍"]], [["IID_鉄の盾"]], [["IID_傷薬"], ["IID_下級資格手形"]],
                                           [["IID_錬成石"], ["IID_ヤクの乳"]], [["IID_質素な武具箱"], ["IID_金塊"]], [["IID_転生の蓮華"]]])

        self.assertTrue(pool.is_key("IID_天冠の鍵") and pool.is_key("IID_ジール硬貨") and pool.is_key("IID_転生の蓮華"))
        self.assertFalse(pool.is_key("IID_質素な武具箱") or pool.is_key("IID_無い"))
        self.assertTrue(pool.is_material("IID_ヤクの乳") and not pool.is_material("IID_傷薬"))
        self.assertEqual(ri.pool_line(pool), "randomizer: items: pool of 3 weapons, 3 other items, 2 materials, 2 valuables and 1 class items")

    def test_weighted(self):
        # >> how many items a kind has does not matter <<
        pool = ri.ItemPool(item_bin())
        cat = {k: i for i, c in enumerate(pool.categories) for g in c for k in g}
        rng = ri.SplitMix64(11)
        n = 40000
        for draw, weights in ((pool.weighted, ri.WEIGHTS), (pool.chest_draw, ri.CHEST_WEIGHTS)):
            seen = [0] * 6
            for _ in range(n):
                seen[cat[draw(rng)]] += 1
            for i, w in enumerate(weights):
                self.assertAlmostEqual(seen[i] / n, w / 1000, delta=0.01, msg=(draw.__name__, i))

        self.assertEqual(sum(ri.WEIGHTS), 1000)
        self.assertEqual(sum(ri.CHEST_WEIGHTS), 1000)
        self.assertEqual((ri.CHEST_WEIGHTS[3], ri.CHEST_WEIGHTS[4], ri.CHEST_WEIGHTS[5]), (0, 0, ri.WEIGHTS[5]))

        # >> two swords, one spear: still half and half <<
        swords = sum(pool.weighted(rng, (1, 0, 0, 0, 0, 0)) == "IID_銀の槍" for _ in range(4000))
        self.assertAlmostEqual(swords / 4000, 0.5, delta=0.03)

        # >> an empty category is left out <<
        no_classes = ri.ItemPool(item_bin(ITEMS[:-3]))
        self.assertEqual(no_classes.categories[5], [])
        self.assertTrue(all(no_classes.weighted(rng) in cat for _ in range(2000)))

    def test_prices(self):
        pool = ri.ItemPool(item_bin())
        self.assertEqual(pool.shop_price("IID_木製の剣"), 0)   # it has a price
        self.assertEqual(pool.shop_price("IID_銀の槍"), 15000 + 500 * 14)   # rank A, might 14
        self.assertEqual(pool.shop_price("IID_ジール硬貨"), 1000)   # no price, value 0
        self.assertTrue(pool.strong("IID_銀の槍"))
        self.assertFalse(pool.strong("IID_木製の剣") or pool.strong("IID_傷薬"))

    def test_row_stage(self):
        self.assertEqual([ri.row_stage(c) for c in ([], ["1部"], ["1部", "8章以降"], ["9章", "1部"], ["1部", "!8章以降"], ["3部"],
                                                       ["2部"], ["4章以降", "5章以前", "1部"])], [1, 1, 2, 2, 1, 4, 3, 1])

    def test_shops(self):
        pool = ri.ItemPool(item_bin())
        vanilla = shop_bin([("帝都ダグシオン_武器屋", [("IID_木製の剣", ["3部"], [], 0, 0), ("IID_木製の剣", [], [], 500, 1),   # [Dagsion, Armory]
                                                ("IID_青銅の剣", ["1部"], [], 0, 1)]),
                            ("帝都ダグシオン_道具屋", [("IID_傷薬", ["1部"], [], 0, 5)]),   # [Dagsion, Item Shop]
                            ("王都メガエラ_市場", [("IID_ヤクの乳", [], [], 0, 2), ("IID_下級資格手形", [], [], 0, 3),   # [Megaira, Market]
                                              ("IID_復興資材", ["3部"], [], 0, 3)]),
                            ("帝都ダグシオン_酒場", [("IID_ヤクの乳", [], [], 0, 2)]),   # [Dagsion, Tavern]
                            ("ブレストン商人", [("IID_質素な武具箱", [], [], 0, 1)]),   # a travelling merchant
                            ("ヴァンダル商会_001", [("IID_傷薬", [], ["IID_錬成石", "IID_ヤクの乳"], 0, 1)])])   # [Vandahl Trading Company]

        for seed in range(1, 40):
            out, shops, counts = ri.apply_shops(vanilla, seed, pool)
            before, after = shop_rows(vanilla), shop_rows(out)
            self.assertEqual(before[3:5], after[3:5])   # the tavern, and the merchant's crate
            self.assertEqual(before[2][1][1:], after[2][1][1:])   # a licence and Building Materials
            for (g, rows0), (_, rows1) in zip(before, after):
                for r0, r1 in zip(rows0, rows1):
                    self.assertEqual((r0[1], r0[4]), (r1[1], r1[4]))   # conditions and discount
            self.assertEqual(before[0][1][2], after[0][1][2])   # Dagsion's bronze weapon

            weapon = after[0][1][:2]
            self.assertTrue(all(r[0] in pool.weapons or r[0] in pool.copies["IID_木製の剣"].values() for r in weapon))
            self.assertIn(after[1][1][0][0], pool.others)
            self.assertIn(after[2][1][0][0], pool.materials)
            self.assertIn(after[5][1][0][0], pool.weapons + pool.others + list(pool.copies["IID_木製の剣"].values()))
            self.assertEqual(len(after[5][1][0][2]), 2)
            self.assertTrue(all(m in pool.materials for m in after[5][1][0][2]))

            for r0, r1 in zip(before[0][1], weapon):   # silver has no price -> priced, and a stock of 1
                self.assertEqual(r1[3], 22000 if r1[0] == "IID_銀の槍" else 0)
                self.assertEqual(r1[5], 1 if r1[0] == "IID_銀の槍" else r0[5])

            self.assertEqual(counts["kept"], 4)
            self.assertEqual(counts["trades"], 1)
            out2 = ri.apply_shops(shop_bin([("王都メガエラ_武器屋", [("IID_青銅の剣", ["1部"], [], 0, 1)])]), seed, pool)
            self.assertEqual(out2[2]["kept"], 0)   # bronze elsewhere is drawn again
            self.assertEqual(ri.apply_shops(vanilla, seed, pool)[0], out)

        lines = ri.shop_lines([("A", ["x", "y", "z"])], {"rows": 3, "kept": 1, "limited": 0, "priced": 2, "trades": 0}, b"", per_line=2)
        self.assertEqual(lines[:2], ["randomizer: shops: A: x, y", "randomizer: shops: A: z"])
        self.assertTrue(lines[2].startswith("randomizer: Item.bin: shops: 3 rows drawn again, 1 kept (licences, key items, Dagsion's "
                                            "bronze weapons, merchants' crates), 0 stock limits, 2 prices set, 0 trades (fnv1a64 "))

    def test_merchants(self):
        # >> each row draws by its vanilla item <<
        pool = ri.ItemPool(item_bin())
        self.assertEqual([ri.shop_kind(n) for n in ("ブレストン商人", "セント・メリーダ商人", "帝都ダグシオン_武器屋")],
                         ["merchant", "merchant", "weapon"])
        self.assertEqual([ri.merchant_kind(pool, k) for k in ("IID_青銅の剣", "IID_傷薬", "IID_鉄の盾", "IID_ヤクの乳", "IID_錬成石",
                                                              "IID_質素な武具箱", "IID_金塊", "IID_下級資格手形")],
                         ["weapon", "other", "other", "material", "material", None, None, "other"])   # a licence; every shop keeps it

        rows = [("IID_青銅の剣", ["6章以降"], [], 0, 1), ("IID_傷薬", [], [], 0, 3), ("IID_ヤクの乳", [], [], 0, 5),
                ("IID_質素な武具箱", [], [], 0, 3), ("IID_下級資格手形", [], [], 0, 1)]
        seen = set()
        for seed in range(1, 60):
            out, shops, counts = ri.apply_shops(shop_bin([("オレンス商人", rows)]), seed, pool)
            after = shop_rows(out)[0][1]
            base = after[0][0].rpartition(ri.UPGRADE_MARK)[0] or after[0][0]
            self.assertIn(base, pool.weapons)
            self.assertIn(after[1][0], pool.others)
            self.assertIn(after[2][0], pool.materials)
            self.assertEqual(after[3][0], "IID_質素な武具箱")   # the crate stays
            self.assertEqual(after[4][0], "IID_下級資格手形")   # the licence stays

            for r0, r1 in zip(shop_rows(shop_bin([("オレンス商人", rows)]))[0][1], after):
                self.assertEqual((r0[1], r0[4], r0[5]), (r1[1], r1[4], r1[5]))   # conditions, discount, stock
            self.assertEqual((counts["rows"], counts["kept"]), (3, 2))
            self.assertEqual(shops, [("オレンス商人", [r[0] for r in after[:3]])])
            seen.update(r[0] for r in after[:3])
        self.assertGreater(len(seen), 5)

        # >> one merchant more moves no other shop's draw <<
        town = ("王都メガエラ_武器屋", [("IID_青銅の剣", ["1部"], [], 0, 1)])   # [Megaira, Armory]
        for seed in range(1, 20):
            alone = shop_rows(ri.apply_shops(shop_bin([town]), seed, pool)[0])[0]
            both = shop_rows(ri.apply_shops(shop_bin([town, ("オレンス商人", rows)]), seed, pool)[0])[0]
            self.assertEqual(alone, both)

    def test_anna(self):
        # >> class items in Anna's shop alone, priced by their value <<
        pool = ri.ItemPool(item_bin())
        rows = [("IID_傷薬", [], [], 0, 1)] * 50
        anna, other = "帝都ダグシオン_アンナの店", "帝都ダグシオン_道具屋"   # [Dagsion, Anna's shop], [Dagsion, Item Shop]
        classes = n = 0
        for seed in range(1, 41):
            out, shops, _ = ri.apply_shops(shop_bin([(anna, rows), (other, rows)]), seed, pool)
            after = dict(shop_rows(out))
            for item, _, _, price, _, stock in after[anna]:
                n += 1
                if item in pool.classes:
                    classes += 1
                    self.assertEqual((price, stock), (10000, 1))
                else:
                    self.assertTrue(item in pool.weapons + pool.others or ri.UPGRADE_MARK in item, item)
            self.assertFalse([r for r in after[other] if r[0] in pool.classes])
        self.assertAlmostEqual(classes / n, ri.ANNA_CLASS / 1000, delta=0.012)

    def test_fixed_boxes(self):
        pool = ri.ItemPool(item_bin())
        b = Builder()
        objs = [(2, ["IID_金塊", "2"]), (2, ["10P", "1"]), (2, []), (1, ["IID_傷薬"]), (2, ["IID_傷薬", "1"])]

        def obj(at, row):
            b.data[at + 0x28] = row[1]
            string_list(b, at + 0x30, row[2])
        group_table(b, "オブジェクト", OBJECT_FIELDS, 0x40, [("オブジェクト_A1", [(None, t, a) for t, a in objs])], obj)   # [object]
        vanilla = b.build()

        # >> the two item boxes share a list, as the game's often do <<
        bb = gb.GameDataBin(vanilla)
        t = bb.table("オブジェクト")
        recs = list(t.records())
        e = __import__("gamedata_edit").Editor(vanilla)
        e.copy_ptr(recs[4] + 0x38, recs[0] + 0x38)
        e.u32(recs[4] + 0x30, 2 | 8 << 16)
        shared = e.build()

        out, boxes = ri.apply_fixed_boxes(shared, 5, pool, "Dng_040.bin")
        after = objects(out)
        self.assertEqual(len(boxes), 2)
        self.assertEqual(after[1:4], objects(shared)[1:4])
        self.assertEqual([after[0][1][1], after[4][1][1]], ["2", "2"])
        self.assertTrue(all(after[i][1][0] in pool.materials for i in (0, 4)))

        self.assertEqual([(after[0][1][0], "2"), (after[4][1][0], "2")], boxes)
        self.assertEqual(ri.apply_fixed_boxes(shared, 5, pool, "Dng_040.bin")[0], out)
        self.assertTrue(ri.fixed_boxes_line("HubDispos/Dng_040.bin", boxes, out).startswith(
            "randomizer: HubDispos/Dng_040.bin: 2 fixed boxes drawn again (%s x2, %s x2) (fnv1a64 " % (boxes[0][0], boxes[1][0])))

    def test_upgrades(self):
        pool = ri.ItemPool(item_bin())
        rng = ri.SplitMix64(3)
        self.assertEqual({pool.upgraded(rng, "IID_木製の剣", 1) for _ in range(50)}, {"IID_木製の剣"})
        self.assertEqual({pool.upgraded(rng, "IID_木製の剣", 4) for _ in range(300)}, {"IID_木製の剣", "IID_木製の剣＋１", "IID_木製の剣＋３"})
        self.assertEqual(pool.upgraded(rng, "IID_傷薬", 4), "IID_傷薬")

    def test_boxes(self):
        pool = ri.ItemPool(item_bin())
        null_only = (["Null"], [0], [100])
        vanilla = dungeon_bin([("Dng_010", [(["Null", "IID_金塊", "IID_傷薬"], [0, 1, 2], [70, 20, 10]),
                                            (["Null", "IID_金塊"], [0, 1], [90, 10]), (["IID_錬成石"], [1], [100]), null_only]),
                               ("Dng_042", [(["IID_傷薬", "IID_金塊"], [1, 3], [85, 15]), (["IID_傷薬"], [1], [100]), null_only, null_only]),
                               ("Dng_Test", [null_only, null_only, null_only, null_only])])

        out, dungeons = ri.apply_boxes(vanilla, 9, pool)
        before, after = drop_sets(vanilla), drop_sets(out)
        self.assertEqual(before["Dng_Test"], after["Dng_Test"])
        self.assertEqual([d[0] for d in dungeons], ["Dng_010", "Dng_042"])
        for key in ("Dng_010", "Dng_042"):
            self.assertEqual(before[key][2:], after[key][2:])   # the crystals' sets
            extras = next(x for k, _, x in dungeons if k == key)
            self.assertIn(len(extras), (1, 2))

            for (items0, counts0, chances0), (items1, counts1, chances1) in zip(before[key][:2], after[key][:2]):
                n = len(items0)
                self.assertEqual(items1[n:], extras)
                self.assertEqual(counts1, counts0 + [1] * len(extras))
                self.assertEqual(sum(chances1), sum(chances0))
                self.assertEqual(chances1[n:], [1] * len(extras))
                for i0, i1 in zip(items0, items1):
                    self.assertTrue(i1 == "Null" if i0 == "Null" else i1 in pool.materials)

        self.assertEqual(after["Dng_010"][0][2][0], 70 - len(dungeons[0][2]))   # from Null's chance
        self.assertEqual(after["Dng_042"][0][2][0], 85 - len(dungeons[1][2]))   # no Null -> from the likeliest
        self.assertEqual(ri.apply_boxes(vanilla, 9, pool)[0], out)
        self.assertTrue(ri.box_lines(dungeons, out)[-1].startswith("randomizer: Dungeon.bin: box drops on 2 dungeons (fnv1a64 "))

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
            self.assertIn(k, pool.weapons + pool.others + pool.classes)
        self.assertEqual(ri.apply_chests(vanilla, 7, pool, "Dng_001.bin")[0], out)
        self.assertTrue(any(ri.apply_chests(vanilla, s, pool, "Dng_001.bin")[0] != out for s in range(8, 20)))

        # >> the chests before it do not move a chest's draw <<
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
        self.assertEqual((len(p.weapons), len(p.others), len(p.materials), len(p.valuables), len(p.classes)), (117, 118, 251, 32, 10))
        self.assertEqual(sorted(p.classes), sorted(["IID_戦象兵資格手形", "IID_踊り子資格手形", "IID_転生の蓮華", "IID_ムーサの首飾り", "IID_大帝の腹帯",   # [Elephant License], [Dancer's Necklace], [Lotus of Reincarnation], [Muses' Necklace], [Emperor's Sash]
                                                    "IID_三叉の矛", "IID_闇の結晶", "IID_妖刀の鍔", "IID_神鉄の鞍", "IID_裁きの天秤"]))   # [Trident], [Crystal of Darkness], [Demonic Swordguard], [Divinium Saddle], [Scales of Judgment]

        for k in ("IID_宝の鍵", "IID_魔響石", "IID_金塊", "IID_ラッキーコイン", "IID_高級な武具箱", "IID_謎の箱"):   # [Chest Key], [Magic Echo Shard], [Bullion], [Lucky Coin], [Luxury Weapon Crate], [Mystery Box]
            self.assertIn(k, p.valuables)
        for k in ("IID_馬のフン", "IID_バウのフン", "IID_１００Ｇ", "IID_赤い宝石", "IID_闇赤の宝石", "IID_魔響石・小", "IID_ジール硬貨",   # [Horse Manure], [Bau Manure], 100G, [Red Jewel], [Dark Red Jewel], [Magic Echo Stone], [Djilu Coin]
                  "IID_金塊_SC00_09"):   # [Pirate's Riches]
            self.assertNotIn(k, p.valuables + p.classes)

        self.assertEqual([[len(g) for g in c] for c in p.categories],
                         [[28, 26, 25, 18, 20], [10, 7, 6, 38], [4, 2, 18, 4, 22, 7], [19, 127, 105], [1, 22, 9], [10]])

        for k in ("IID_アウロラの星槍[複製]", "IID_アンスウェラー[複製]", "IID_闇剣エンジュラ", "IID_カーラの聖弓", "IID_木製の剣"):   # [Star Spear], [Answerer], [Dark Angela], [Kalla's Bow], [Wooden Sword]
            self.assertIn(k, p.weapons)
        for k in ("IID_アウロラの星槍", "IID_アンスウェラー", "IID_マハマドゥの槍", "IID_ザルモクシス"):   # the lords' own: [Star Spear], [Answerer], [Mahadu's Spear], [Zalmoxis]
            self.assertNotIn(k, p.weapons)
        for k in ("IID_下級資格手形", "IID_最上級資格手形", "IID_力のしずく", "IID_傷薬", "IID_魔除けの盾", "IID_射手の指輪"):   # [Beginner License], [Master License], [Energy Drop], [Vulnerary], [Talisman Shield], [Archer's Ring]
            self.assertIn(k, p.others)
        for k in ("IID_馬毛のお守り", "IID_馬毛の友宝", "IID_天冠の鍵", "IID_ムーサの首飾り", "IID_質素な武具箱", "IID_金塊", "IID_錬成石",   # [Swift-Horse Amulet], [Swift-Horse Charm], [Key of the Diadem], [Muses' Necklace] ...
                  "IID_ファイアー", "IID_鉄の剣＋１", "IID_ソレルの輝槍_SCXX_08", "IID_戦象兵資格手形"):
            self.assertNotIn(k, p.weapons + p.others)

    def test_unbound(self):
        # >> every lord's own weapon gets an unbound copy; the pool hands out only copies <<
        with open(os.path.join(ROMFS, "GameData", "Item.bin"), "rb") as fh:
            vanilla = fh.read()
        out, line = ri.apply_unbound(vanilla)
        self.assertIn(" 21 unbound copies", line)
        self.assertEqual(ri.apply_unbound(out)[0], out)   # a second run adds nothing

        b0, b1 = gb.GameDataBin(vanilla), gb.GameDataBin(out)
        t0, t1 = b0.table(ri.T_ITEM), b1.table(ri.T_ITEM)
        r0 = {b0.key(r): b0.record(t0, r) for r in t0.records()}
        r1 = {b1.key(r): b1.record(t1, r) for r in t1.records()}

        lords = [k for k, x in r0.items() if x.get("フラグ", 0) & ri.LORD_FLAG]
        self.assertEqual(len(lords), 21)
        self.assertEqual(list(r1)[:len(r0)], list(r0))
        self.assertEqual(list(r1)[len(r0):], [ri.unbound_key(k) for k in lords])

        for k, x in r0.items():
            self.assertEqual(r1[k], x, k)   # every original stays
        for k in lords:
            c, x = dict(r1[ri.unbound_key(k)]), dict(r0[k])
            self.assertEqual(c.pop("フラグ"), x.pop("フラグ") & ~ri.LORD_FLAG)
            forge = x.pop(ri.F_FORGE, None)
            self.assertEqual(c.pop(ri.F_FORGE, None), ri.unbound_key(forge) if forge in lords else forge)
            c.pop("$key"), x.pop("$key")
            self.assertEqual(c, x, k)

        p = self.pool
        drawn = p.weapons + [x for v in p.copies.values() for x in v.values()]
        self.assertFalse([k for k in drawn if r1[k].get("フラグ", 0) & ri.LORD_FLAG])
        self.assertTrue(all(k in r1 for k in drawn))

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
                    self.assertIn(k, self.pool.weapons + self.pool.others + self.pool.classes)
                    self.assertNotIn(ri.UPGRADE_MARK, k)
            self.assertEqual(gb.GameDataBin(out).data_size, gb.GameDataBin(vanilla).data_size)
        self.assertEqual((n_drawn, n_kept), (98, 13))

    def test_shops(self):
        with open(os.path.join(ROMFS, "GameData", "Item.bin"), "rb") as fh:
            vanilla = fh.read()
        out, shops, counts = ri.apply_shops(vanilla, 2410912943095351064, self.pool)
        before, after = shop_rows(vanilla), shop_rows(out)

        for (g, rows0), (_, rows1) in zip(before, after):
            shop = ri.shop_kind(g)
            for r0, r1 in zip(rows0, rows1):
                self.assertEqual((r0[1], r0[4]), (r1[1], r1[4]))
                kind = shop
                if kind == "merchant":
                    kind = ri.merchant_kind(self.pool, r0[0])
                    if kind is None:
                        self.assertEqual(r0, r1)
                        continue
                if kind is None or self.pool.is_key(r0[0]) or self.pool.use.get(r0[0]) == ri.LICENCE_USE or \
                        (g == ri.BASIC_SHOP and ri.BASIC_MARK in r0[0] and self.pool.is_weapon(r0[0])):
                    self.assertEqual(r0, r1)
                    continue

                base = r1[0].rpartition(ri.UPGRADE_MARK)[0] or r1[0]
                if kind == "weapon":
                    self.assertIn(base, self.pool.weapons)
                elif kind == "other":
                    self.assertIn(r1[0], self.pool.others)
                elif kind == "material":
                    self.assertIn(r1[0], self.pool.materials)
                if kind == "trade":
                    self.assertEqual(len(r0[2]), len(r1[2]))
                    self.assertTrue(all(m in self.pool.materials for m in r1[2]))

        self.assertEqual(counts["rows"] + counts["kept"], sum(len(r) for g, r in before if ri.shop_kind(g)))

        # >> the 13 travelling merchants: 63 rows, 14 crates kept <<
        merchants = [(g, r0, r1) for (g, r0), (_, r1) in zip(before, after) if ri.shop_kind(g) == "merchant"]
        self.assertEqual(len(merchants), 13)
        pairs = [(a, c) for _, r0, r1 in merchants for a, c in zip(r0, r1)]
        self.assertEqual(len(pairs), 63)
        self.assertEqual(sum(a == c for a, c in pairs), 14)
        self.assertTrue(all(self.pool.use[a[0]] == 17 for a, c in pairs if a == c))
        self.assertEqual(len([g for g, _ in shops if g.endswith(ri.MERCHANT)]), 11)   # two sell only crates

    def test_fixed_boxes(self):
        root = os.path.join(ROMFS, "GameData", ri.HUB_DISPOS)
        total = 0
        for name in sorted(os.listdir(root)):
            with open(os.path.join(root, name), "rb") as fh:
                vanilla = fh.read()
            out, boxes = ri.apply_fixed_boxes(vanilla, 2410912943095351064, self.pool, name)
            total += len(boxes)
            if not boxes:
                self.assertEqual(out, vanilla)
                continue
            before, after = objects(vanilla), objects(out)
            for x, y in zip(before, after):
                if x != y:
                    self.assertEqual((x[0], len(x[1]), x[1][1:]), (ri.BOX_TYPE, len(y[1]), y[1][1:]))
                    self.assertIn(y[1][0], self.pool.materials)
        self.assertEqual(total, 17)

    def test_boxes(self):
        with open(os.path.join(ROMFS, "GameData", "Dungeon.bin"), "rb") as fh:
            vanilla = fh.read()
        out, dungeons = ri.apply_boxes(vanilla, 2410912943095351064, self.pool)
        before, after = drop_sets(vanilla), drop_sets(out)
        self.assertEqual(len(dungeons), 37)
        for key in before:
            self.assertEqual(before[key][2:], after[key][2:])
            if key.startswith(ri.TEST_DUNGEON):
                self.assertEqual(before[key], after[key])
                continue
            for (i0, c0, p0), (i1, c1, p1) in zip(before[key][:2], after[key][:2]):
                self.assertEqual(sum(p0), sum(p1))
                self.assertEqual(c1[:len(c0)], c0)

    def test_box_material_groups(self):
        # >> each group a third of the time <<
        from randomizer.common import SplitMix64
        p = self.pool
        self.assertEqual([p.use[g[0]] for g in p.material_groups], list(ri.MATERIAL_USES))
        self.assertEqual(sorted(k for g in p.material_groups for k in g), sorted(p.materials))

        rng, seen = SplitMix64(1), {u: 0 for u in ri.MATERIAL_USES}
        for _ in range(3000):
            seen[p.use[p.box_material(rng)]] += 1
        self.assertTrue(all(800 < n < 1200 for n in seen.values()), seen)

    def test_town_items(self):
        import gamedata_bin
        with open(os.path.join(ROMFS, "GameData", "Hub.bin"), "rb") as fh:
            vanilla = fh.read()
        out, lists = ri.apply_town_items(vanilla, 7, self.pool)
        self.assertEqual((len(lists), sum(len(x) for _, _, x in lists)), (79, 383))
        p = self.pool
        anything = set(p.weapons) | set(p.others) | set(p.materials) | set(p.valuables) | set(p.classes)
        self.assertTrue(all(k in anything for _, _, x in lists for k in x))

        def rows(data):
            b = gamedata_bin.GameDataBin(data)
            t = b.table(ri.T_TOWN)
            return [(g, {k: v for k, v in b.record(t, r).items() if k != ri.F_TOWN_ITEMS}, b.record(t, r)[ri.F_TOWN_ITEMS])
                    for g, recs in t.groups for r in recs]

        before, after = rows(vanilla), rows(out)
        self.assertEqual([(g, x) for g, x, _ in before], [(g, x) for g, x, _ in after])   # conditions, weights and counts stay
        self.assertEqual([len(i) for _, _, i in before], [len(i) for _, _, i in after])
        self.assertEqual([i for _, _, i in after], [x for _, _, x in lists])


if __name__ == "__main__":
    unittest.main()
