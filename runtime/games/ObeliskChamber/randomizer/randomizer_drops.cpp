// SPDX-License-Identifier: GPL-3.0-or-later
// Enemy drops ([fefw] randomize_enemydrops): the story maps' enemies, GameData/Dispos/*.bin. randomizer/drops.py in Python, which says
// how and why.
#include "randomizer_internal.h"

#include <unordered_set>

namespace nxrt::games::ObeliskChamber::randomizer {

// Every enemy (army kEnemyArmy) of a story chapter map (every SC* map and its _Display copy, but the opening tutorial battles) draws
// one of three outcomes: the weapon it fights with drops, a random item it gets drops, or nothing; bosses (any named character) by
// kBossOdds, generic enemies by kGenericOdds (per kRateBase). The vanilla drops stay. With randomize_classes on, an enemy the classes
// gave a drop (a mark the vanilla map does not have) gets nothing from this step: their rules come first.
namespace {
constexpr uint64_t kDropsSalt = 0x44524F5053ull;   // "DROPS"
constexpr uint64_t kRateBase = 10000;
constexpr uint64_t kBossOdds[2] = {1000, 1000};    // out of kRateBase: the weapon drops, an item is given (10 %, 10 %, 80 % nothing)
constexpr uint64_t kGenericOdds[2] = {25, 25};     // the generic enemies: 0.25 %, 0.25 %
// the item: the pool's weighted draw (weapons, equipment, consumables, materials, valuables, class items; no materials or gifts)
constexpr uint32_t kDropWeights[6] = {300, 300, 300, 0, 94, 6};
constexpr uint8_t kEnemyArmy = 1;
const char* const kTutorialMaps[] = {"SC00_00", "SC00_01", "SC00_02", "SC00_03"};
constexpr const char* kStoryPrefix = "SC";
constexpr const char* kDisplaySuffix = "_Display";
constexpr const char* kHannibalRecord = "PID_SC12_08_\xe3\x83\x8f\xe3\x83\xb3\xe3\x83\x8b\xe3\x83\x90\xe3\x83\xab";   // PID_SC12_08_ハンニバル
constexpr const char* kDropFieldClass = "\xe5\x85\xb5\xe7\xa8\xae";                         // 兵種 (Person.bin: the record's class)
constexpr const char* kDropFieldArmy = "\xe8\xbb\x8d";                                      // 軍
constexpr const char* kDropFieldX = "\xe9\x85\x8d\xe7\xbd\xae" "X";                         // 配置X
constexpr const char* kDropFieldZ = "\xe9\x85\x8d\xe7\xbd\xae" "Z";                         // 配置Z
const char* const kDropFieldMark[] = {"\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x91", "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x92", "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x93",
                                      "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x94", "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x95"};   // 落下１-５

std::unordered_set<std::string> g_named;               // the named characters' records (an identifier, or kNamedRecords)
std::unordered_map<std::string, std::string> g_job;    // each record's class, as Person.bin has it
bool g_people_known = false;

// randomizer/drops.py map_stem(): without .bin and _Display
std::string map_stem(const std::string& name) {
    std::string stem = ends_with_str(name, ".bin") ? name.substr(0, name.size() - 4) : name;
    if (ends_with_str(stem, kDisplaySuffix)) stem.erase(stem.size() - std::strlen(kDisplaySuffix));
    return stem;
}
bool in_scope(const std::string& name) {
    const std::string stem = map_stem(name);
    return stem.rfind(kStoryPrefix, 0) == 0 && std::find(std::begin(kTutorialMaps), std::end(kTutorialMaps), stem) == std::end(kTutorialMaps);
}
// randomizer/drops.py outcome(): 0 nothing, 1 the weapon drops, 2 an item is given
int outcome(uint64_t& s, bool named) {
    const uint64_t* odds = named ? kBossOdds : kGenericOdds;
    const uint64_t n = splitmix64(s) % kRateBase;
    return n < odds[0] ? 1 : n < odds[0] + odds[1] ? 2 : 0;
}
}  // namespace

// randomizer/drops.py People: Person.bin as it loads (its identifiers and classes are the ones the other edits leave)
void read_person_drops(const NxModFile* file, void*) {
    Bin b;
    Table t;
    uint32_t f_ident = 0, f_class = 0;
    if (!b.open(file->data, file->size) || !find_table(b, kTablePerson, &t) || !find_field(b, t, kFieldIdent, 8, &f_ident) ||
        !find_field(b, t, kDropFieldClass, 16, &f_class)) {
        NXLOG_W(kTag, "randomizer: %s: not the person table the randomizer knows: enemy drops are left as they are", file->path);
        return;
    }
    g_named.clear();
    g_job.clear();
    for (const std::string& k : boss_records()) g_named.insert(k);
    g_named.insert(kHannibalRecord);
    for (uint32_t i = 0; i < t.count; ++i) {
        const char* pid = b.string(t.rec(i) + 8);
        if (!pid) continue;
        const char* ident = b.string(t.rec(i) + f_ident);
        if (ident && *ident) g_named.insert(pid);
        const char* job = b.string(t.rec(i) + f_class);
        g_job[pid] = job ? job : "";
    }
    g_people_known = true;
}
bool drops_known() { return g_people_known && drop_tables_known() && pool_known(); }

// randomizer/drops.py apply_dispos()
std::vector<uint8_t> apply_dispos_drops(const std::vector<uint8_t>& vanilla, const std::vector<uint8_t>& d, uint64_t seed,
                                        const std::string& name, size_t counts[2]) {
    counts[0] = counts[1] = 0;
    if (!in_scope(name)) return d;
    Bin b, v;
    GroupTable t, tv;
    uint32_t f_person = 0, f_army = 0, f_x = 0, f_z = 0, f_items[5] = {}, f_drops[5] = {}, fv_drops[5] = {};
    if (!b.open(d.data(), d.size()) || !v.open(vanilla.data(), vanilla.size()) || !find_any_table(b, kTablePlace, &t) ||
        !find_any_table(v, kTablePlace, &tv) || !find_field(b, t, kTablePerson, 16, &f_person) ||
        !find_field(b, t, kDropFieldArmy, 1, &f_army) || !find_field(b, t, kDropFieldX, 1, &f_x) || !find_field(b, t, kDropFieldZ, 1, &f_z))
        return d;
    for (size_t k = 0; k < 5; ++k)
        if (!find_field(b, t, kFieldCarry[k], 16, &f_items[k]) || !find_field(b, t, kDropFieldMark[k], 4, &f_drops[k]) ||
            !find_field(v, tv, kDropFieldMark[k], 4, &fv_drops[k]))
            return d;
    const std::vector<uint64_t> recs = t.records();
    std::vector<uint64_t> vrecs = tv.records();
    const bool aligned = vrecs.size() == recs.size();
    const std::string stem = map_stem(name);
    std::map<std::string, size_t> seen;   // PID|x,z -> placements of it before
    Grow e(d.data(), d.size());
    for (size_t r = 0; r < recs.size(); ++r) {
        const uint64_t rec = recs[r];
        if (b.u8(rec + f_army) != kEnemyArmy) continue;
        const char* p = b.string(rec + f_person);
        const std::string pid = p ? p : "";
        const std::string at = pid + "|" + std::to_string(b.u8(rec + f_x)) + "," + std::to_string(b.u8(rec + f_z));
        const size_t n = seen[at]++;
        uint64_t s = seed ^ kDropsSalt ^ fnv1a64_str("drops|" + stem + "|" + at + "|" + std::to_string(n));
        int got = outcome(s, g_named.count(pid) != 0);
        uint32_t drops[5];
        bool given = false;   // randomize_classes gave it a drop: its rules come first
        for (size_t k = 0; k < 5; ++k) {
            drops[k] = b.u32(rec + f_drops[k]);
            if (aligned && drops[k] && !v.u32(vrecs[r] + fv_drops[k])) given = true;
        }
        if (given) continue;
        std::vector<std::string> items;
        for (uint32_t o : f_items) items.push_back(b.string(rec + o) ? b.string(rec + o) : "");
        if (got == 1) {
            std::string job = class_record_job(pid);
            if (job.empty()) {
                const auto j = g_job.find(pid);
                if (j != g_job.end()) job = j->second;
            }
            const int slot = drop_fighting_slot(job, items);
            if (slot < 0) continue;
            if (drop_never(items[slot])) {
                got = 2;
            } else if (!drops[slot]) {
                e.set_u32(rec + f_drops[slot], 1);
                ++counts[0];
            }
        }
        if (got == 2) {
            const auto empty = std::find(items.begin(), items.end(), std::string());
            if (empty == items.end()) continue;
            const size_t slot = static_cast<size_t>(empty - items.begin());
            e.set_ptr(rec + f_items[slot], pool_weighted_by(s, kDropWeights));
            e.set_u32(rec + f_drops[slot], 1);
            ++counts[1];
        }
    }
    return counts[0] || counts[1] ? e.build() : d;
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
