"""World-map searches ([rand] randomize_searches): what is found where, Gmap.bin.
Finds trade places within their kind (plants, fish, ores, treasure), their rarity and a similar chance.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_searches.cpp.
"""
import struct

import gamedata_bin

from .common import SplitMix64, fnv1a64

T_SEARCH = "探索"   # [search]
F_ICON, F_FIND, F_CHANCE, F_RARE = "アイコン", "候補", "確率", "レア"   # [icon], [candidate], [chance], [rare]
SEARCH_SALT = 0x5345415243484553   # "SEARCHES"
SWAP_ROUNDS = 10
SPOTS_PER_LINE = 10
# >> Leda's tavern shows need these; Wonder Leaves grow in one spot only <<
TAVERN_LEAVES = ("スウィートリーフ", "スパイスリーフ", "ビターリーフ", "ワンダーリーフ")   # [Sweet Leaves], [Pepper Leaves], [Bitter Leaves], [Wonder Leaves]
H = gamedata_bin.HEADER


def chanceBand(chance, rare):
    if rare:
        return 0
    return 1 if chance >= 40 else 2 if chance >= 10 else 3


def readSpots(data):
    """[(spot, its finds)], a find being [where its item stands, item, pointer, group]; group None: it stays."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(T_SEARCH)
    icon, find, chance, rare = (t.field(n).off for n in (F_ICON, F_FIND, F_CHANCE, F_RARE))
    spots, kind = [], 0
    for r in t.records():
        if b.key(r):
            spots.append((b.key(r), []))
            kind = b.d[H + r + icon]
            continue
        item, odds = b.string(r + find), b.d[H + r + chance]
        if not spots or item is None:
            continue
        stays = not odds or item in TAVERN_LEAVES   # 0 %: a quest's find
        spots[-1][1].append([r + find, item, b.u64(r + find), None if stays else (kind, chanceBand(odds, b.d[H + r + rare]))])
    return spots


def shuffleFinds(spots, seed):
    """Swaps in place; a swap that would put an item twice in a spot is skipped."""
    rng = SplitMix64(seed ^ SEARCH_SALT)
    groups = {}
    for _, finds in spots:
        for f in finds:
            if f[3] is not None:
                groups.setdefault(f[3], []).append((f, finds))

    for _, group in sorted(groups.items()):
        for _ in range(SWAP_ROUNDS):
            for a, here in group:
                c, there = group[rng.next() % len(group)]
                if any(f[1] == c[1] for f in here) or any(f[1] == a[1] for f in there):
                    continue
                a[1:3], c[1:3] = c[1:3], a[1:3]


def applySearches(data, seed):
    """Returns (Gmap.bin, spots, finds that changed)."""
    spots = readSpots(data)
    old = [f[1] for _, finds in spots for f in finds]
    shuffleFinds(spots, seed)
    out = bytearray(data)
    for _, finds in spots:
        for at, _, pointer, _ in finds:
            struct.pack_into("<Q", out, H + at, pointer)
    new = [f[1] for _, finds in spots for f in finds]
    return bytes(out), spots, sum(x != y for x, y in zip(old, new))


def searchLines(spots, changed, out):
    texts = ["%s: %s" % (spot, ", ".join(f[1] for f in finds)) for spot, finds in spots]
    lines = ["randomizer: searches: " + "; ".join(texts[i:i + SPOTS_PER_LINE]) for i in range(0, len(texts), SPOTS_PER_LINE)]
    lines.append("randomizer: Gmap.bin: %d spots, %d finds changed (fnv1a64 %016x)" % (len(spots), changed, fnv1a64(out)))
    return lines
