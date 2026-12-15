// SPDX-License-Identifier: GPL-3.0-or-later
// Subquest rewards ([fefw] randomize_subquests): GameData/Subquest.bin. randomizer/subquests.py in Python, which says how and why.
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

// Every subquest's item reward (Subquest.bin サブクエスト アイテム: a data[] array, a stack the same key repeated) drawn again: each
// different vanilla item by the weighted draw (a key item stays, with its vanilla count: the Dancer's Necklace), then 0-3 extras
// (kExtraOdds), each kMaterialCount times when a material, once otherwise. Gold, fame, mounts, arts, class unlocks and flags stay. The
// arrays are written anew at the end of the data (records can share one). Subquest_P1.bin is left as it is.
namespace {
constexpr const char* kTableQuest = "\xe3\x82\xb5\xe3\x83\x96\xe3\x82\xaf\xe3\x82\xa8\xe3\x82\xb9\xe3\x83\x88";   // サブクエスト
constexpr uint64_t kExtraOdds[] = {25, 35, 25, 15};   // per cent: 0, 1, 2 or 3 extra items
constexpr int kMaterialCount = 5;
constexpr uint64_t kSubquestSalt = 0x5355425155455354ull;   // "SUBQUEST"

// randomizer/subquests.py extra_count()
size_t extra_count(uint64_t& s) {
    uint64_t n = splitmix64(s) % 100;
    for (size_t i = 0; i < std::size(kExtraOdds); ++i) {
        if (n < kExtraOdds[i]) return i;
        n -= kExtraOdds[i];
    }
    return std::size(kExtraOdds) - 1;
}
// randomizer/subquests.py draw_reward(): (item, count)
std::pair<std::string, int> draw_reward(uint64_t& s) {
    std::string item = pool_weighted(s);
    const int count = pool_material(item) ? kMaterialCount : 1;
    return {std::move(item), count};
}
std::string reward_list(const std::vector<std::pair<std::string, int>>& x) {
    std::string out;
    for (const auto& [item, count] : x) out += (out.empty() ? "" : ", ") + item + (count == 1 ? "" : " x" + std::to_string(count));
    return out.empty() ? "-" : out;
}
}  // namespace

// randomizer/subquests.py apply_subquests(): a late edit of Subquest.bin, after Item.bin (the pool)
void edit_subquests(const NxModFile* file, void*) {
    if (!pool_known()) {
        NXLOG_W(kTag, "randomizer: Subquest.bin: no item pool (Item.bin not read): the subquest rewards are left as they are");
        return;
    }
    const std::vector<uint8_t> d(file->data, file->data + file->size);
    Bin b;
    Table t;
    uint32_t f_items = 0;
    if (!b.open(d.data(), d.size()) || !find_table(b, kTableQuest, &t) || !find_field(b, t, kTableItem, 16, &f_items)) {
        NXLOG_W(kTag, "randomizer: Subquest.bin: not the subquest table the randomizer knows: the rewards are left as they are");
        return;
    }
    std::vector<std::pair<uint64_t, std::vector<std::string>>> arrays;
    std::vector<std::string> lines;
    size_t quests = 0, drawn_n = 0, kept_n = 0, extras_n = 0;
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t r = t.rec(i);
        const char* k = b.string(r + 8);
        const std::vector<std::string> old = str_array(b, r + f_items);
        if (!k || std::find(old.begin(), old.end(), std::string()) != old.end()) continue;
        const std::string key = k;
        uint64_t s = g_set.seed ^ kSubquestSalt ^ fnv1a64_str("subquest|" + key);
        std::vector<std::string> distinct;
        for (const std::string& x : old)
            if (std::find(distinct.begin(), distinct.end(), x) == distinct.end()) distinct.push_back(x);
        std::vector<std::pair<std::string, int>> drawn, extras;
        for (const std::string& x : distinct) {
            if (pool_is_key(x)) {
                drawn.push_back({x, static_cast<int>(std::count(old.begin(), old.end(), x))});
                ++kept_n;
            } else {
                drawn.push_back(draw_reward(s));
                ++drawn_n;
            }
        }
        const size_t n_extras = extra_count(s);
        for (size_t j = 0; j < n_extras; ++j) extras.push_back(draw_reward(s));
        std::vector<std::string> now;
        for (const auto* list : {&drawn, &extras})
            for (const auto& [item, count] : *list)
                for (int c = 0; c < count; ++c) now.push_back(item);
        if (now != old) arrays.push_back({r + f_items, now});
        lines.push_back(key + ": " + reward_list(drawn) + "; extras: " + reward_list(extras));
        ++quests, extras_n += extras.size();
    }
    std::vector<uint8_t> out = d;
    if (!arrays.empty()) {
        Grow e(d.data(), d.size());
        write_arrays(e, b.data_size(), arrays);
        out = e.build();
    }
    for (const std::string& l : lines) NXLOG_I(kTag, "randomizer: subquests: %s", l.c_str());
    NXLOG_I(kTag, "randomizer: Subquest.bin: %zu quests, %zu rewards drawn again, %zu key items kept, %zu extras (fnv1a64 %016" PRIx64 ")",
            quests, drawn_n, kept_n, extras_n, fnv1a64(out));
    if (!arrays.empty()) file->replace(file, out.data(), out.size());
}
// "/gamedata/subquest.bin" (not Subquest_P1.bin)
bool match_subquest(const std::string& key) { return key == "/gamedata/subquest.bin"; }

}  // namespace nxrt::games::ObeliskChamber::randomizer
