"""Tests of the crates (randomizer/crates.py)."""
import os
import struct
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
from randomizer import crates as rc, items as ri  # noqa: E402
from randomizer.tests.builders import ROMFS, Builder, group_table, table  # noqa: E402
from randomizer.tests.test_items import DRAW_FIELDS, ITEM_FIELDS  # noqa: E402

CRATE_ITEM_FIELDS = ITEM_FIELDS + [("素材", "u8", 1, 0x34)]   # [material]
CRATE_DRAW_FIELDS = DRAW_FIELDS + [("条件", "string[]", 16, 0x38)]   # [condition]
# >> key, 種類 [kind], 用途 [use], フラグ [flags], 値段 [price], rank, 素材 [material] <<
ITEMS = [("IID_木製の剣", 0, 1, 0, 300, 1, 0), ("IID_青銅の剣", 0, 1, 0, 500, 1, 0), ("IID_清めの剣", 0, 1, 0, 900, 1, 0),   # [Wooden Sword], [Bronze Sword], [Cleansing Blade]
         ("IID_鉄の剣", 0, 1, 0, 800, 3, 0), ("IID_キルソード", 1, 1, 0, 1500, 5, 0), ("IID_銀の剣", 0, 1, 0, 2000, 7, 0),   # [Iron Sword], [Killing Edge], [Silver Sword]
         ("IID_サラマンダー", 0, 1, 0x2, 3000, 1, 0),   # [Salamander]; legendary, rank E -> band A
         ("IID_木製の剣＋３", 0, 1, 0, 300, 1, 0), ("IID_青銅の剣＋３", 0, 1, 0, 500, 1, 0), ("IID_清めの剣＋３", 0, 1, 0, 900, 1, 0),   # the same, +3
         ("IID_鉄の剣＋３", 0, 1, 0, 800, 3, 0),
         ("IID_鉄の盾", 13, 26, 0, 1500, 0, 0), ("IID_魔導の杖", 13, 27, 0, 1500, 0, 0), ("IID_傷薬", 14, 2, 0, 300, 0, 0),   # [Iron Shield], [Magic Staff], [Vulnerary]
         ("IID_ラッキーコイン", 14, 22, 0, 1000, 0, 0), ("IID_質素な武具箱", 14, 17, 0x20, 300, 0, 0),   # [Lucky Coin], [Simple Weapon Crate]
         ("IID_クマ肉", 14, 20, 0, 50, 0, 0), ("IID_オオカミ肉", 14, 20, 0, 50, 0, 0), ("IID_海獣肉", 14, 20, 0, 50, 0, 0),   # [Bear Meat], [Wolf Meat], [Sea-Beast Meat]
         ("IID_ルフ肉", 14, 20, 0, 50, 0, 0), ("IID_ゴールドトラウト", 14, 20, 0, 50, 0, 1), ("IID_馬毛のお守り", 13, 29, 0, 0, 0, 0)]   # [Rukh Meat], [Golden Trout], [Swift-Horse Amulet]
# >> group, its rows (item, weight) <<
GROUPS = [("質素な武具箱", [("IID_木製の剣", 10), ("IID_青銅の剣", 3), ("IID_ラッキーコイン", 1)]),   # [Simple Weapon Crate]
          ("高級な武具箱", [("IID_キルソード", 1), ("IID_鉄の盾", 1), ("IID_魔導の杖", 1)]),   # [Luxury Weapon Crate]
          ("技巧青銅武具箱", [("IID_青銅の剣＋３", 1), ("IID_木製の剣＋３", 1)]),   # [Bronze Smithy Box]
          ("肉箱", [("IID_クマ肉", 10), ("IID_オオカミ肉", 5), ("IID_海獣肉", 0)]),   # [Meat Crate]
          ("高級肉箱", [("IID_海獣肉", 1), ("IID_クマ肉", 2)]),   # [Luxury Meat Crate]
          ("謎の箱", [("IID_ラッキーコイン", 3), ("IID_クマ肉", 5)]),   # [Mystery Box]
          ("クマ肉", [("IID_クマ肉", 1)]),   # [Bear Meat]; a monster's drops, not a crate
          ("馬_友好LV_1", [("IID_馬毛のお守り", 1)])]   # 馬 [horse], 友好 [friendship]; not a crate


def crate_bin(groups=GROUPS):
    b = Builder()

    def item(at, row):
        _, kind, use, flags, price, rank, stuff = row
        b.data[at + 0x20], b.data[at + 0x21] = kind, use
        struct.pack_into("<II", b.data, at + 0x24, flags, price)
        b.data[at + 0x2c + min(kind, 7)] = rank
        b.data[at + 0x34] = stuff
    table(b, "アイテム", CRATE_ITEM_FIELDS, 0x38, ITEMS, item)
    line = [100]

    def draw(at, row):
        b.strptr(at + 0x20, row[1])
        struct.pack_into("<H", b.data, at + 0x30, row[2])
        struct.pack_into("<I", b.data, at + 0x38, 8 << 16)
        struct.pack_into("<I", b.data, at + 0x14, line[0] << 16 | 1)
        line[0] += 1
    group_table(b, "抽選", CRATE_DRAW_FIELDS, 0x48, [(g, [(g, k, w) for k, w in rows]) for g, rows in groups], draw)
    return b.build()


def draw_groups(data):
    """By group: rows of (item, weight, index, sheet line)."""
    b = gb.GameDataBin(data)
    d = b.table("抽選")
    return {g: [(b.value(r, d.field("アイテム")), b.value(r, d.field("比重")), b.u32(r + 0x10), b.u32(r + 0x14) >> 16) for r in recs]
            for g, recs in d.groups}


class TestCrates(unittest.TestCase):
    def setUp(self):
        self.vanilla = crate_bin()
        self.pool = ri.ItemPool(self.vanilla)

    def test_bands(self):
        p = self.pool
        self.assertEqual(rc.crate_band(p, "IID_木製の剣"), rc.E)
        self.assertEqual(rc.crate_band(p, "IID_鉄の剣"), rc.D)
        self.assertEqual(rc.crate_band(p, "IID_キルソード"), rc.C)
        self.assertEqual(rc.crate_band(p, "IID_銀の剣"), rc.B)
        self.assertEqual(rc.crate_band(p, "IID_サラマンダー"), rc.A)

    def test_crates(self):
        p = self.pool
        before = draw_groups(self.vanilla)
        seen = Counter()
        for seed in range(1, 150):
            out, crates = rc.apply_crates(self.vanilla, seed, p)
            self.assertEqual(rc.apply_crates(self.vanilla, seed, p)[0], out)
            g = draw_groups(out)
            self.assertEqual([c for c, _, _ in crates], [x for x, _ in GROUPS[:6]])
            for name, rows, n in crates:
                self.assertEqual([(k, w) for k, w, _, _ in g[name]], list(rows))
                self.assertEqual([i & 0xFFFF for _, _, i, _ in g[name]], list(range(len(rows))))
                self.assertEqual([i >> 16 for _, _, i, _ in g[name]], [1] * len(rows))
            simple = g["質素な武具箱"]
            self.assertEqual(len(simple), 4)
            self.assertEqual([w for _, w, _, _ in simple], [10, 3, 1, 7])
            self.assertTrue({simple[0][0], simple[1][0]} <= {"IID_木製の剣", "IID_青銅の剣", "IID_鉄の剣"})
            self.assertNotEqual(simple[0][0], simple[1][0])   # no weapon twice
            self.assertEqual(simple[2][0], "IID_ラッキーコイン")   # not a weapon -> kept
            self.assertEqual(simple[3][0], "IID_清めの剣")
            seen.update(k for k, _, _, _ in simple[:2])
            lux = g["高級な武具箱"]
            self.assertEqual(len(lux), 3)   # no Cleansing Blade here
            self.assertIn(lux[0][0], ("IID_キルソード", "IID_銀の剣", "IID_サラマンダー"))
            self.assertEqual(lux[1][0], "IID_鉄の盾")
            self.assertEqual(lux[2][0], "IID_魔導の杖")
            box = g["技巧青銅武具箱"]
            self.assertEqual(sorted(k for k, _, _, _ in box[:2]), ["IID_木製の剣＋３", "IID_青銅の剣＋３"])
            self.assertEqual(box[2][:2], ("IID_清めの剣＋３", 1))
            meat = g["肉箱"]
            self.assertEqual([k for k, _, _, _ in meat], ["IID_クマ肉", "IID_オオカミ肉", "IID_海獣肉", "IID_ルフ肉"])   # no fish
            self.assertEqual(sorted(w for _, w, _, _ in meat), [5, 5, 5, 10])   # the 0 and the missing one -> least weight
            self.assertEqual([k for k, _, _, _ in g["高級肉箱"]], ["IID_海獣肉", "IID_クマ肉"])
            self.assertEqual(sorted(w for _, w, _, _ in g["高級肉箱"]), [1, 2])
            mixed = g["謎の箱"]
            self.assertEqual([w for _, w, _, _ in mixed], [3, 5])
            for k, _, _, _ in mixed:
                self.assertTrue(k in p.weapons or k in p.others or k in p.materials or k in p.valuables or k in p.classes, k)
            for name in ("クマ肉", "馬_友好LV_1"):   # not crates -> only their lines move
                self.assertEqual([x[:3] for x in g[name]], [x[:3] for x in before[name]])
            # >> sheet lines stay in order after the added rows <<
            lines = [x[3] for name, _ in GROUPS for x in g[name]]
            self.assertEqual(lines, list(range(100, 100 + len(lines))))
            b0, b1 = gb.GameDataBin(self.vanilla), gb.GameDataBin(out)
            self.assertEqual(b0.dump()["アイテム"], b1.dump()["アイテム"])
        self.assertEqual(set(seen), {"IID_木製の剣", "IID_青銅の剣", "IID_鉄の剣"})

    def test_own_generator(self):
        """A crate's draw does not depend on the others."""
        alone = crate_bin([GROUPS[0], GROUPS[6]])
        a = rc.apply_crates(alone, 77, ri.ItemPool(alone))[1]
        b = rc.apply_crates(self.vanilla, 77, self.pool)[1]
        self.assertEqual(a[0], b[0])

    def test_lines(self):
        out, crates = rc.apply_crates(self.vanilla, 5, self.pool)
        lines = rc.crate_lines(crates, out, per_line=2)
        self.assertTrue(lines[0].startswith("randomizer: crates: 質素な武具箱 (1/2): "))
        self.assertTrue(lines[-1].startswith("randomizer: Item.bin: 6 crates drawn again, 3 rows added (fnv1a64 "))


@unittest.skipUnless(ROMFS, "set FEFW_ROMFS to the RomFS dump")
class TestCratesInGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROMFS, "GameData", "Item.bin"), "rb") as fh:
            cls.vanilla = fh.read()
        cls.pool = ri.ItemPool(cls.vanilla)

    def test_crates(self):
        p, v = self.pool, self.vanilla
        before = draw_groups(v)
        b0 = gb.GameDataBin(v)
        t = b0.table("アイテム")
        stuff = {b0.key(r): b0.value(r, t.field("素材")) for r in t.records()}
        for seed in (1, 2025965193944473957, 10000207053):
            out, crates = rc.apply_crates(v, seed, p)
            self.assertEqual(len(crates), 22)
            self.assertEqual(sum(len(r) - n for _, r, n in crates), 28)
            g = draw_groups(out)
            for name, rows, n in crates:
                old = before[name]
                if name in rc.WEAPON_CRATES:
                    bands, cleansing = rc.WEAPON_CRATES[name]
                    self.assertEqual(len(rows), n + (1 if cleansing else 0))
                    self.assertEqual([w for _, w in rows[:n]], [w for _, w, _, _ in old])
                    for (k, _), (was, _, _, _) in zip(rows, old):
                        if p.kind[was] < 5:
                            self.assertIn(rc.crate_band(p, k), bands, (name, k))
                            self.assertNotEqual(k, rc.CLEANSING)
                        elif p.kind[was] == 13:
                            self.assertEqual(p.use[k], p.use[was])
                        else:
                            self.assertEqual(k, was)
                    weapons = [k for k, _ in rows[:n] if p.kind[k] < 5]
                    self.assertEqual(len(weapons), len(set(weapons)))
                    if cleansing:
                        self.assertEqual(rows[-1], (rc.CLEANSING, cleansing))
                elif name in rc.SMITHY_BOXES:
                    bands, level = rc.SMITHY_BOXES[name]
                    self.assertEqual(len(rows), n + 1)
                    for k, _ in rows[:n]:
                        base = next(w for w in p.weapons if p.copies[w].get(level) == k)
                        self.assertIn(rc.crate_band(p, base), bands)
                    self.assertEqual(rows[-1], (p.copies[rc.CLEANSING][level], 1))
                elif name in rc.KIND_CRATES:
                    kind = rc.kind_items(p, stuff, rc.KIND_CRATES[name])
                    self.assertEqual(set(k for k, _ in rows), set(kind) | {k for k, _, _, _ in old})
                    least = min(w for _, w, _, _ in old if w)
                    self.assertEqual(sorted(w for _, w in rows), sorted([w or least for _, w, _, _ in old] + [least] * (len(rows) - n)))
                    self.assertNotIn(0, [w for _, w in rows])
                elif name in rc.SHUFFLE_CRATES:
                    self.assertEqual(rows, [(k, w) for k, w, _, _ in old])   # all weight 1 -> as vanilla
                else:
                    self.assertIn(name, rc.MIXED_CRATES)
                    self.assertEqual([w for _, w in rows], [w for _, w, _, _ in old])
            added = {name: len(r) - n for name, r, n in crates}
            self.assertEqual(added, {**{c: 0 for c, _, _ in crates}, "質素な武具箱": 1, "良質な武具箱": 1, "技巧青銅武具箱": 1,
                                     "技巧鉄武具箱": 1, "技巧武具箱": 1, "技巧ダ・ミナの武具箱": 1, "魚箱": 3, "野菜箱": 9,
                                     "鉱石箱": 1, "祝品箱": 7, "指輪箱": 1, "宝珠箱": 1})
            # >> other groups: only their lines move, by the rows added before them <<
            shift = 0
            for name in before:
                if name not in added:
                    self.assertEqual([x[:3] for x in g[name]], [x[:3] for x in before[name]])
                self.assertEqual([x[3] for x in g[name][:len(before[name])]], [x[3] + shift for x in before[name]])
                shift += added.get(name, 0)
            b1 = gb.GameDataBin(out)
            for name in ("アイテム", "店", "価値", "分類"):   # [item], [shop], [value], [category]
                self.assertEqual(b0.dump()[name], b1.dump()[name])
