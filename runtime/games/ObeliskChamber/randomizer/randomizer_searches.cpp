// >> world-map searches ([rand] randomize_searches): what is found where, Gmap.bin <<
// >> finds trade places within their kind (plants, fish, ores, treasure), their rarity and a similar chance <<
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {
namespace {
constexpr const char* kTableSearch = "\xe6\x8e\xa2\xe7\xb4\xa2";   // 探索 [search]
constexpr const char* kFieldSpotIcon = "\xe3\x82\xa2\xe3\x82\xa4\xe3\x82\xb3\xe3\x83\xb3";   // アイコン [icon]
constexpr const char* kFieldFind = "\xe5\x80\x99\xe8\xa3\x9c";   // 候補 [candidate]
constexpr const char* kFieldChance = "\xe7\xa2\xba\xe7\x8e\x87";   // 確率 [chance]
constexpr const char* kFieldRare = "\xe3\x83\xac\xe3\x82\xa2";   // レア [rare]

constexpr uint64_t kSearchSalt = 0x5345415243484553ull;   // "SEARCHES"
constexpr int kSwapRounds = 10;
constexpr size_t kSpotsPerLine = 10;

// >> Leda's tavern shows need these; Wonder Leaves grow in one spot only <<
const char* const kTavernLeaves[] = {
    "\xe3\x82\xb9\xe3\x82\xa6\xe3\x82\xa3\xe3\x83\xbc\xe3\x83\x88\xe3\x83\xaa\xe3\x83\xbc\xe3\x83\x95",   // スウィートリーフ [Sweet Leaves]
    "\xe3\x82\xb9\xe3\x83\x91\xe3\x82\xa4\xe3\x82\xb9\xe3\x83\xaa\xe3\x83\xbc\xe3\x83\x95",   // スパイスリーフ [Pepper Leaves]
    "\xe3\x83\x93\xe3\x82\xbf\xe3\x83\xbc\xe3\x83\xaa\xe3\x83\xbc\xe3\x83\x95",   // ビターリーフ [Bitter Leaves]
    "\xe3\x83\xaf\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xbc\xe3\x83\xaa\xe3\x83\xbc\xe3\x83\x95",   // ワンダーリーフ [Wonder Leaves]
};

struct Find {
    uint64_t at = 0;
    std::string item;
    uint64_t pointer = 0;
};

struct Spot {
    std::string name;
    std::vector<Find> finds;
};

using Group = std::vector<std::pair<size_t, size_t>>;   // spot, find

int chanceBand(int chance, bool rare) {
    if (rare) return 0;
    return chance >= 40 ? 1 : chance >= 10 ? 2 : 3;
}

bool holds(const Spot& spot, const std::string& item) {
    return std::any_of(spot.finds.begin(), spot.finds.end(), [&](const Find& f) { return f.item == item; });
}

// >> a swap that would put an item twice in a spot is skipped <<
int shuffleFinds(std::vector<Spot>& spots, const std::map<std::pair<int, int>, Group>& groups) {
    const std::vector<Spot> old = spots;
    uint64_t rng = g_set.seed ^ kSearchSalt;
    for (const auto& [kind, group] : groups)
        for (int round = 0; round < kSwapRounds; ++round)
            for (const auto& [here, i] : group) {
                const auto& [there, j] = group[splitmix64(rng) % group.size()];
                Find &a = spots[here].finds[i], &c = spots[there].finds[j];
                if (holds(spots[here], c.item) || holds(spots[there], a.item)) continue;
                std::swap(a.item, c.item);
                std::swap(a.pointer, c.pointer);
            }

    int changed = 0;
    for (size_t s = 0; s < spots.size(); ++s)
        for (size_t i = 0; i < spots[s].finds.size(); ++i) changed += spots[s].finds[i].item != old[s].finds[i].item;
    return changed;
}
}  // namespace

bool matchGmap(const std::string& key) { return key == "/gamedata/gmap.bin"; }

void editSearches(const NxModFile* file, void*) {
    Bin b;
    Table t;
    uint32_t iconAt = 0, findAt = 0, chanceAt = 0, rareAt = 0;
    if (!b.open(file->data, file->size) || !find_table(b, kTableSearch, &t) || !find_field(b, t, kFieldSpotIcon, 1, &iconAt) ||
        !find_field(b, t, kFieldFind, 16, &findAt) || !find_field(b, t, kFieldChance, 1, &chanceAt) ||
        !find_field(b, t, kFieldRare, 1, &rareAt)) {
        damaged("it has no world-map searches");
        return;
    }

    std::vector<Spot> spots;
    std::map<std::pair<int, int>, Group> groups;
    int kind = 0;
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t r = t.rec(i);
        const char* name = b.string(r + 8);
        if (name && *name) {
            spots.push_back({name, {}});
            kind = b.u8(r + iconAt);
            continue;
        }

        const char* item = b.string(r + findAt);
        if (spots.empty() || !item) continue;
        const int chance = b.u8(r + chanceAt);
        const bool leaves = std::any_of(std::begin(kTavernLeaves), std::end(kTavernLeaves), [&](const char* l) { return !std::strcmp(l, item); });
        std::vector<Find>& finds = spots.back().finds;
        // >> 0 % is a quest's find, it stays <<
        if (chance && !leaves) groups[{kind, chanceBand(chance, b.u8(r + rareAt) != 0)}].push_back({spots.size() - 1, finds.size()});
        finds.push_back({r + findAt, item, b.u64(r + findAt)});
    }

    const int changed = shuffleFinds(spots, groups);
    std::vector<uint8_t> out(file->data, file->data + file->size);
    std::string line;
    for (size_t s = 0; s < spots.size(); ++s) {
        line += (line.empty() ? "" : "; ") + spots[s].name + ": ";
        for (size_t i = 0; i < spots[s].finds.size(); ++i) {
            const Find& f = spots[s].finds[i];
            std::memcpy(out.data() + kHeader + f.at, &f.pointer, 8);
            line += (i ? ", " : "") + f.item;
        }
        if ((s + 1) % kSpotsPerLine && s + 1 < spots.size()) continue;
        NXLOG_I(kTag, "randomizer: searches: %s", line.c_str());
        line.clear();
    }

    NXLOG_I(kTag, "randomizer: Gmap.bin: %zu spots, %d finds changed (fnv1a64 %016" PRIx64 ")", spots.size(), changed, fnv1a64(out));
    if (changed) file->replace(file, out.data(), out.size());
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
