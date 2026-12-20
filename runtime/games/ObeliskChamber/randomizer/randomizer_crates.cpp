// SPDX-License-Identifier: GPL-3.0-or-later
// Crates ([fefw] randomize_crates): what each crate opens into, GameData/Item.bin. randomizer/crates.py in Python, which says how and why.
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

// Every crate's group of Item.bin's 抽選 table (one item a crate, by the rows' 比重) drawn again by its kind: weapon crates by rank band
// (a special weapon counts as A), with a Cleansing Blade row in the Simple and Quality crates; the smithy boxes a band's weapons at their
// forged level, with a Cleansing Blade row; the kind crates gain the items of their kind they lack and shuffle their weights; the luxury
// food crates shuffle theirs; the mixed crates are the weighted draw. A group that gains rows grows in place (crates.py apply_crates()).
namespace {
constexpr const char* kTableDraw = "\xe6\x8a\xbd\xe9\x81\xb8";                                         // 抽選
constexpr const char* kFieldWeight = "\xe6\xaf\x94\xe9\x87\x8d";                                       // 比重
constexpr const char* kFieldStuff = "\xe7\xb4\xa0\xe6\x9d\x90";                                        // 素材
constexpr uint64_t kCrateSalt = 0x435241544553ull;                                                     // "CRATES"
constexpr const char* kCleansing = "IID_\xe6\xb8\x85\xe3\x82\x81\xe3\x81\xae\xe5\x89\xa3";              // IID_清めの剣
constexpr int kE = 0, kD = 1, kC = 2, kB = 3, kA = 4;   // rank bands: E (rank 1-2), D (3-4), C (5-6), B (7-8), A (9-10)
constexpr int kEquipmentUses[] = {26, 27};              // 種類 13: shields, staves
constexpr size_t kRowsPerLine = 40;   // the game's log keeps 30 lines of a kind: the 22 crates fit in 26
struct WeaponCrate {
    const char* group;
    std::vector<int> bands;
    uint16_t cleansing;   // the Cleansing Blade row's weight, 0 for none
};
const WeaponCrate kWeaponCrates[] = {
    {"\xe8\xb3\xaa\xe7\xb4\xa0\xe3\x81\xaa\xe6\xad\xa6\xe5\x85\xb7\xe7\xae\xb1", {kE, kD}, 7},   // 質素な武具箱 Simple Weapon Crate (E, D)
    {"\xe8\x89\xaf\xe8\xb3\xaa\xe3\x81\xaa\xe6\xad\xa6\xe5\x85\xb7\xe7\xae\xb1", {kD, kC}, 2},   // 良質な武具箱 Quality Weapon Crate (D, C)
    {"\xe9\xab\x98\xe7\xb4\x9a\xe3\x81\xaa\xe6\xad\xa6\xe5\x85\xb7\xe7\xae\xb1", {kC, kB, kA}, 0},   // 高級な武具箱 Luxury Weapon Crate (C, B, A)
    {"\xe3\x83\x80\xe3\x83\xbb\xe3\x83\x9f\xe3\x83\x8a\xe3\x81\xae\xe6\xad\xa6\xe5\x85\xb7\xe7\xae\xb1", {kB, kA}, 0},   // ダ・ミナの武具箱 Da Mina Crate (B, A)
};
struct SmithyBox {
    const char* group;
    std::vector<int> bands;
    int level;
};
const SmithyBox kSmithyBoxes[] = {
    {"\xe6\x8a\x80\xe5\xb7\xa7\xe9\x9d\x92\xe9\x8a\x85\xe6\xad\xa6\xe5\x85\xb7\xe7\xae\xb1", {kE}, 3},   // 技巧青銅武具箱 Bronze Smithy Box (E +3)
    {"\xe6\x8a\x80\xe5\xb7\xa7\xe9\x89\x84\xe6\xad\xa6\xe5\x85\xb7\xe7\xae\xb1", {kD}, 3},   // 技巧鉄武具箱 Iron Smithy Box (D +3)
    {"\xe6\x8a\x80\xe5\xb7\xa7\xe3\x83\x80\xe3\x83\xbb\xe3\x83\x9f\xe3\x83\x8a\xe3\x81\xae\xe6\xad\xa6\xe5\x85\xb7\xe7\xae\xb1", {kC}, 2},   // 技巧ダ・ミナの武具箱 Da Mina Smithy Box (C +2)
    {"\xe6\x8a\x80\xe5\xb7\xa7\xe6\xad\xa6\xe5\x85\xb7\xe7\xae\xb1", {kC, kD}, 2},   // 技巧武具箱 Craft Smithy Box (C, D +2)
};
struct KindRule {
    const char* group;
    bool materials;   // the pool's materials, else its others
    int use, stuff;   // 用途, 素材 (-1: any)
    const char* prefix;
    const char* suffix;
    const char* not_prefix;
};
const KindRule kKindCrates[] = {
    {"\xe8\x82\x89\xe7\xae\xb1", true, 20, 0, "", "", ""},   // 肉箱 Meat Crate: the meats
    {"\xe9\xad\x9a\xe7\xae\xb1", true, 20, 1, "", "", ""},   // 魚箱 Fish Crate: the fish
    {"\xe9\x87\x8e\xe8\x8f\x9c\xe7\xae\xb1", true, 20, 2, "", "", ""},   // 野菜箱 Vegetable Crate: the vegetables
    {"\xe9\x89\xb1\xe7\x9f\xb3\xe7\xae\xb1", true, 13, -1, "", "", ""},   // 鉱石箱 Ore Crate: the ores
    {"\xe7\xa5\x9d\xe5\x93\x81\xe7\xae\xb1", true, 19, -1, "", "", ""},   // 祝品箱 Gift Box: the gifts and cooked food (the Garums too)
    {"\xe6\x9b\xb8\xe7\xae\xb1", false, 15, -1, "", "\xe8\xa1\x93\xe6\x9b\xb8", "IID_\xe7\xa7\x98\xe8\x94\xb5\xe3\x81\xae"},   // 書箱 Manual Crate: the manuals
    {"\xe7\xa7\x98\xe8\x94\xb5\xe3\x81\xae\xe6\x9b\xb8\xe7\xae\xb1", false, 15, -1, "IID_\xe7\xa7\x98\xe8\x94\xb5\xe3\x81\xae", "\xe8\xa1\x93\xe6\x9b\xb8", ""},   // 秘蔵の書箱 Treatise Crate: the treatises
    {"\xe6\x8c\x87\xe8\xbc\xaa\xe7\xae\xb1", false, 29, -1, "", "\xe3\x81\xae\xe6\x8c\x87\xe8\xbc\xaa", ""},   // 指輪箱 Ring Crate: the rings
    {"\xe5\xae\x9d\xe7\x8f\xa0\xe7\xae\xb1", false, 29, -1, "", "\xe3\x81\xae\xe5\xae\x9d\xe7\x8f\xa0", ""},   // 宝珠箱 Gem Box: the gems
};
const char* const kShuffleCrates[] = {
    "\xe9\xab\x98\xe7\xb4\x9a\xe8\x82\x89\xe7\xae\xb1",   // 高級肉箱 Luxury Meat Crate
    "\xe9\xab\x98\xe7\xb4\x9a\xe9\xad\x9a\xe7\xae\xb1",   // 高級魚箱 Luxury Fish Crate
    "\xe9\xab\x98\xe7\xb4\x9a\xe9\x87\x8e\xe8\x8f\x9c\xe7\xae\xb1",   // 高級野菜箱 Luxury Veg. Crate
};
const char* const kMixedCrates[] = {
    "\xe6\xb5\x81\xe3\x82\x8c\xe3\x81\xae\xe6\x9c\xa8\xe7\xae\xb1",   // 流れの木箱 Washed-Up Crate
    "\xe8\xac\x8e\xe3\x81\xae\xe7\xae\xb1",   // 謎の箱 Mystery Box
};

bool starts(const std::string& s, const char* p) { return s.compare(0, std::strlen(p), p) == 0; }
bool ends(const std::string& s, const char* p) {
    const size_t n = std::strlen(p);
    return s.size() >= n && s.compare(s.size() - n, n, p) == 0;
}
// randomizer/crates.py crate_band(): A for a special weapon, else its rank's band
int crate_band(const std::string& key) { return pool_special(key) ? kA : (pool_rank(key) - 1) / 2; }
bool in_bands(const std::vector<int>& bands, int b) { return std::find(bands.begin(), bands.end(), b) != bands.end(); }
// randomizer/crates.py pick(): one of `candidates` not in `used` (all of them when every one is), noted in `used`
std::string pick(uint64_t& s, const std::vector<std::string>& candidates, std::set<std::string>& used) {
    std::vector<std::string> fresh;
    for (const std::string& k : candidates)
        if (!used.count(k)) fresh.push_back(k);
    const std::vector<std::string>& from = fresh.empty() ? candidates : fresh;
    std::string k = from[static_cast<size_t>(splitmix64(s) % from.size())];
    used.insert(k);
    return k;
}
// randomizer/crates.py shuffle(): Fisher-Yates
void shuffle(uint64_t& s, std::vector<uint16_t>& w) {
    for (size_t i = w.size(); i-- > 1;) std::swap(w[i], w[static_cast<size_t>(splitmix64(s) % (i + 1))]);
}
using Rows = std::vector<std::pair<std::string, uint16_t>>;
// randomizer/crates.py draw_crate()
Rows draw_crate(uint64_t& s, const std::string& group, Rows rows, const std::unordered_map<std::string, int>& stuff) {
    const std::vector<std::string>& weapons_all = pool_weapons();
    const bool cleansing_in = std::find(weapons_all.begin(), weapons_all.end(), kCleansing) != weapons_all.end();
    for (const WeaponCrate& c : kWeaponCrates) {
        if (group != c.group) continue;
        std::vector<std::string> weapons;
        for (const std::string& w : weapons_all)
            if (in_bands(c.bands, crate_band(w)) && w != kCleansing) weapons.push_back(w);
        std::set<std::string> used;
        for (auto& r : rows) {
            const std::string k = r.first;
            if (pool_kind(k) < 5) {
                r.first = pick(s, weapons, used);
            } else if (pool_kind(k) == 13 &&
                       std::find(std::begin(kEquipmentUses), std::end(kEquipmentUses), pool_use(k)) != std::end(kEquipmentUses)) {
                std::vector<std::string> same;
                for (const std::string& x : pool_others())
                    if (pool_kind(x) == 13 && pool_use(x) == pool_use(k)) same.push_back(x);
                r.first = pick(s, same, used);
            }
        }
        if (c.cleansing && cleansing_in) rows.push_back({kCleansing, c.cleansing});
        return rows;
    }
    for (const SmithyBox& c : kSmithyBoxes) {
        if (group != c.group) continue;
        std::vector<std::string> weapons;
        for (const std::string& w : weapons_all)
            if (in_bands(c.bands, crate_band(w)) && !pool_copy(w, c.level).empty() && w != kCleansing) weapons.push_back(w);
        std::set<std::string> used;
        uint16_t least = 0xFFFF;
        for (auto& r : rows) {
            r.first = pool_copy(pick(s, weapons, used), c.level);
            least = std::min(least, r.second);
        }
        const std::string blade = pool_copy(kCleansing, c.level);
        if (!blade.empty()) rows.push_back({blade, least});
        return rows;
    }
    for (const KindRule& c : kKindCrates) {
        if (group != c.group) continue;
        uint16_t least = 0;
        for (const auto& r : rows)
            if (r.second && (!least || r.second < least)) least = r.second;
        if (!least) least = 1;
        std::set<std::string> have;
        for (auto& r : rows) {
            if (!r.second) r.second = least;
            have.insert(r.first);
        }
        for (const std::string& k : c.materials ? pool_materials() : pool_others()) {
            if (pool_use(k) != c.use || !starts(k, c.prefix) || !ends(k, c.suffix) || (*c.not_prefix && starts(k, c.not_prefix))) continue;
            if (c.stuff >= 0) {
                const auto it = stuff.find(k);
                if (it == stuff.end() || it->second != c.stuff) continue;
            }
            if (!have.count(k)) rows.push_back({k, least});
        }
        std::vector<uint16_t> w;
        for (const auto& r : rows) w.push_back(r.second);
        shuffle(s, w);
        for (size_t i = 0; i < rows.size(); ++i) rows[i].second = w[i];
        return rows;
    }
    for (const char* g : kShuffleCrates) {
        if (group != g) continue;
        std::vector<uint16_t> w;
        for (const auto& r : rows) w.push_back(r.second);
        shuffle(s, w);
        for (size_t i = 0; i < rows.size(); ++i) rows[i].second = w[i];
        return rows;
    }
    for (const char* g : kMixedCrates) {
        if (group != g) continue;
        for (auto& r : rows) r.first = pool_weighted(s);
        return rows;
    }
    return rows;
}
bool known_crate(const std::string& g) {
    for (const WeaponCrate& c : kWeaponCrates)
        if (g == c.group) return true;
    for (const SmithyBox& c : kSmithyBoxes)
        if (g == c.group) return true;
    for (const KindRule& c : kKindCrates)
        if (g == c.group) return true;
    for (const char* c : kShuffleCrates)
        if (g == c) return true;
    for (const char* c : kMixedCrates)
        if (g == c) return true;
    return false;
}
uint16_t rd16(const Bin& b, uint64_t at) { return static_cast<uint16_t>(b.u8(at) | b.u8(at + 1) << 8); }
void wr16(Grow& e, uint64_t at, uint16_t v) { std::memcpy(e.data().data() + at, &v, 2); }
}  // namespace

// randomizer/crates.py apply_crates(): Item.bin, after the shops' edit (the item pool read from the vanilla file)
void edit_crates(const NxModFile* file, void*) {
    if (!pool_known()) {
        NXLOG_W(kTag, "randomizer: Item.bin: no item pool: the crates are left as they are");
        return;
    }
    const std::vector<uint8_t> d(file->data, file->data + file->size);
    Bin b;
    GroupTable t;
    Table items;
    uint32_t f_item = 0, f_weight = 0, f_stuff = 0;
    if (!b.open(d.data(), d.size()) || !find_any_table(b, kTableDraw, &t) || t.depth != 2 || !find_field(b, t, kTableItem, 16, &f_item) ||
        !find_field(b, t, kFieldWeight, 2, &f_weight) || !find_table(b, kTableItem, &items) ||
        !find_field(b, items, kFieldStuff, 1, &f_stuff)) {
        NXLOG_W(kTag, "randomizer: Item.bin: not the draw table the randomizer knows: the crates are left as they are");
        return;
    }
    std::unordered_map<std::string, int> stuff;
    for (uint32_t i = 0; i < items.count; ++i)
        if (const char* k = b.string(items.rec(i) + 8)) stuff[k] = b.u8(items.rec(i) + f_stuff);
    struct Crate {
        size_t g;
        Rows rows;
        size_t n;
    };
    std::vector<Crate> crates;
    std::map<size_t, Rows> plans;
    for (size_t g = 0; g < t.groups.size(); ++g) {
        const GroupTable::Group& gr = t.groups[g];
        if (!known_crate(gr.name) || !gr.has_child || !gr.n) continue;
        Rows old;
        bool ok = true;
        for (uint32_t i = 0; i < gr.n; ++i) {
            const uint64_t r = gr.child + uint64_t(t.rec_size) * i;
            const char* k = b.string(r + f_item);
            if (!k) ok = false;
            old.push_back({k ? k : "", rd16(b, r + f_weight)});
        }
        if (!ok) continue;
        uint64_t s = g_set.seed ^ kCrateSalt ^ fnv1a64_str("crate|" + gr.name);
        Rows now = draw_crate(s, gr.name, old, stuff);
        if (now != old) plans[g] = now;
        crates.push_back({g, std::move(now), old.size()});
    }
    std::vector<uint8_t> out = d;
    if (!plans.empty()) {
        Grow e(d.data(), d.size());
        // every in-place write before the first insert: the grown groups' counts and the line numbers after a grown group
        std::vector<uint32_t> added(t.groups.size(), 0);
        for (const auto& [g, rows] : plans) added[g] = static_cast<uint32_t>(rows.size() > t.groups[g].n ? rows.size() - t.groups[g].n : 0);
        uint32_t shift = 0;
        for (size_t g = 0; g < t.groups.size(); ++g) {
            const GroupTable::Group& gr = t.groups[g];
            const uint64_t o = t.first + 0x30ull * g;
            if (added[g]) e.set_u32(o + 0x10, ((gr.n + added[g]) & 0xFFFF) << 16 | (b.u32(o + 0x10) & 0xFFFF));
            if (shift) {
                std::vector<uint64_t> at = {o};
                for (uint32_t i = 0; gr.has_child && i < gr.n; ++i) at.push_back(gr.child + uint64_t(t.rec_size) * i);
                for (const uint64_t x : at) {
                    const uint32_t v = b.u32(x + 0x14);
                    e.set_u32(x + 0x14, (((v >> 16) + shift) & 0xFFFF) << 16 | (v & 0xFFFF));
                }
            }
            shift += added[g];
        }
        std::vector<size_t> order;
        for (const auto& [g, rows] : plans) order.push_back(g);
        std::sort(order.begin(), order.end(), [&](size_t x, size_t y) { return t.groups[x].child > t.groups[y].child; });
        for (const size_t g : order) {
            const GroupTable::Group& gr = t.groups[g];
            const Rows& rows = plans[g];
            for (uint32_t i = 0; i < gr.n; ++i) {
                const uint64_t r = gr.child + uint64_t(t.rec_size) * i;
                const char* k = b.string(r + f_item);
                if (!k || rows[i].first != k) e.set_ptr(r + f_item, rows[i].first);
                wr16(e, r + f_weight, rows[i].second);
            }
            if (rows.size() <= gr.n) continue;
            const size_t extra = rows.size() - gr.n;
            const uint64_t last = gr.child + uint64_t(t.rec_size) * (gr.n - 1), end = last + t.rec_size;
            const std::vector<uint8_t> row(e.data().begin() + static_cast<std::ptrdiff_t>(last),
                                           e.data().begin() + static_cast<std::ptrdiff_t>(end));
            std::vector<uint8_t> raw;
            for (size_t i = 0; i < extra; ++i) raw.insert(raw.end(), row.begin(), row.end());
            e.insert(end, raw);
            std::vector<uint32_t> ptrs;
            for (uint32_t o = 0; o < t.rec_size; o += 8)
                if (e.is_ptr(last + o)) ptrs.push_back(o);
            const uint32_t line = e.u32(last + 0x14), index = e.u32(last + 0x10);
            for (size_t i = 0; i < extra; ++i) {
                const uint64_t r = end + uint64_t(t.rec_size) * i;
                std::vector<std::pair<uint64_t, uint64_t>> pairs;
                for (const uint32_t o : ptrs) pairs.push_back({r + o, last + o});
                e.copy_ptrs(pairs);
                e.set_ptr(r + f_item, rows[gr.n + i].first);
                wr16(e, r + f_weight, rows[gr.n + i].second);
                e.set_u32(r + 0x10, (index & 0xFFFF0000u) | static_cast<uint32_t>(gr.n + i));
                e.set_u32(r + 0x14, (((line >> 16) + 1 + static_cast<uint32_t>(i)) & 0xFFFF) << 16 | (line & 0xFFFF));
            }
        }
        out = e.build();
    }
    size_t rows_added = 0;
    for (const Crate& c : crates) {
        const std::string& name = t.groups[c.g].name;
        const size_t parts = (c.rows.size() + kRowsPerLine - 1) / kRowsPerLine;
        for (size_t p = 0; p < parts; ++p) {
            std::string line;
            for (size_t i = p * kRowsPerLine; i < std::min(c.rows.size(), (p + 1) * kRowsPerLine); ++i)
                line += (line.empty() ? "" : ", ") + c.rows[i].first + " " + std::to_string(c.rows[i].second);
            const std::string part = parts > 1 ? " (" + std::to_string(p + 1) + "/" + std::to_string(parts) + ")" : "";
            NXLOG_I(kTag, "randomizer: crates: %s%s: %s", name.c_str(), part.c_str(), line.c_str());
        }
        rows_added += c.rows.size() - c.n;
    }
    NXLOG_I(kTag, "randomizer: Item.bin: %zu crates drawn again, %zu rows added (fnv1a64 %016" PRIx64 ")", crates.size(), rows_added,
            fnv1a64(out));
    if (!plans.empty()) file->replace(file, out.data(), out.size());
}

}  // namespace nxrt::games::ObeliskChamber::randomizer
