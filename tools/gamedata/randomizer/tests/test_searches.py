"""Tests of the world-map searches (randomizer/searches.py)."""
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
from randomizer import searches as rs  # noqa: E402
from randomizer.tests.builders import ROMFS, Builder, table  # noqa: E402

FIELDS = [(rs.F_ICON, "u8", 1, 0x20), (rs.F_FIND, "data", 16, 0x28), (rs.F_CHANCE, "u8", 1, 0x38), ("初回", "bool", 1, 0x39),   # [first time]
          (rs.F_RARE, "bool", 1, 0x3a)]
# >> spot, icon, its finds (item, chance, first time, rare) <<
SPOTS = [("E_1", 0, [("a", 60, 0, 0), ("b", 30, 0, 0), ("x", 10, 1, 1), ("quest", 0, 1, 0)]),
         ("E_2", 0, [("c", 50, 1, 0), ("d", 25, 0, 0), ("a", 20, 0, 0), ("y", 5, 0, 1)]),
         ("E_3", 0, [("d", 55, 0, 0), ("ワンダーリーフ", 40, 1, 0), ("z", 5, 0, 1)]),   # [Wonder Leaves]
         ("E_4", 1, [("fish1", 95, 0, 0), ("fish2", 5, 0, 0)]),
         ("E_5", 1, [("fish3", 91, 0, 0), ("fish4", 9, 0, 0)])]


def gmap(spots=SPOTS):
    b = Builder()
    rows = []
    for spot, icon, finds in spots:
        rows.append((spot, icon, None, 0, 0, 0))
        rows += [(None, 0) + f for f in finds]

    def write(at, row):
        b.data[at + 0x20] = row[1]
        b.strptr(at + 0x28, row[2])
        b.data[at + 0x38:at + 0x3b] = bytes(row[3:])
    table(b, rs.T_SEARCH, FIELDS, 0x40, rows, write)
    return b.build()


def records(data):
    b = gb.GameDataBin(data)
    t = b.table(rs.T_SEARCH)
    return [b.record(t, r) for r in t.records()]


def groupItems(spots):
    """Which items each group holds, and how many of each."""
    return Counter((f[3], f[1]) for _, finds in spots for f in finds)


class SearchChecks(unittest.TestCase):
    def check(self, data, seed):
        out, spots, changed = rs.applySearches(data, seed)
        vanilla, edited = rs.readSpots(data), rs.readSpots(out)
        self.assertEqual(edited, spots)
        self.assertEqual(groupItems(edited), groupItems(vanilla))
        for (_, old), (spot, new) in zip(vanilla, edited):
            self.assertEqual(len({f[1] for f in new}), len(new), (seed, spot))
            self.assertEqual([f for f in old if f[3] is None], [f for f in new if f[3] is None])

        # >> nothing but the items moved <<
        self.assertEqual(len(out), len(data))
        for was, now in zip(records(data), records(out)):
            was.pop(rs.F_FIND, None), now.pop(rs.F_FIND, None)
            self.assertEqual(was, now)
        return out, spots, changed


class TestSearches(SearchChecks):
    def test_groups(self):
        data = gmap()
        seen = set()
        for seed in range(50):
            seen.add(self.check(data, seed)[0])
        self.assertGreater(len(seen), 10)

    def test_seed(self):
        data = gmap()
        self.assertEqual(rs.applySearches(data, 5), rs.applySearches(data, 5))

    def test_bands(self):
        self.assertEqual([rs.chanceBand(c, 0) for c in (100, 40, 39, 10, 9, 1)], [1, 1, 2, 2, 3, 3])
        self.assertEqual(rs.chanceBand(60, 1), 0)

    def test_nothing_to_swap(self):
        data = gmap([("E_1", 0, [("a", 100, 0, 0)])])
        self.assertEqual(rs.applySearches(data, 1)[::2], (data, 0))

    def test_lines(self):
        out, spots, changed = rs.applySearches(gmap(SPOTS * 3), 1)
        lines = rs.searchLines(spots, changed, out)
        self.assertEqual(len(lines), 3)   # 15 spots, 10 a line, and the summary
        self.assertIn("randomizer: Gmap.bin: 15 spots, %d finds changed" % changed, lines[-1])


@unittest.skipUnless(ROMFS, "FEFW_ROMFS is not set")
class TestSearchesInGame(SearchChecks):
    def test_game(self):
        with open(os.path.join(ROMFS, "GameData", "Gmap.bin"), "rb") as fh:
            data = fh.read()
        for seed in (1, 1161, 10000207053, 2025965193944473957, (1 << 64) - 1):
            out, spots, changed = self.check(data, seed)
            self.assertEqual(len(spots), 178)
            self.assertEqual(sum(f[3] is None for _, finds in spots for f in finds), 15 + 12)   # quest finds, tavern leaves
            self.assertGreater(changed, 400)
            # >> the game's log cuts lines at 4096 bytes and keeps 30 of a kind <<
            lines = rs.searchLines(spots, changed, out)
            self.assertLessEqual(len(lines), 30)
            self.assertLess(max(len(l.encode()) for l in lines), 4000)


if __name__ == "__main__":
    unittest.main()
