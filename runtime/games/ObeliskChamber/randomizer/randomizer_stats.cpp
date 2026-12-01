// SPDX-License-Identifier: GPL-3.0-or-later
// Stats and growth rates ([fefw] randomize_stats, randomize_growths): Person.bin, and Job.bin read. randomizer/stats.py in Python,
// which says how and why: one draw per character for its bases and one for its growths (shuffle, redistribute, random or class-based),
// carried to all its records, each keeping its own difference to the base record's stats.
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

// ---- constants (randomizer/stats.py, in its order) -------------------------------------------------------------------------------------
const char* const kStatNames[] = {"HP", "\xe5\x8a\x9b", "\xe9\xad\x94\xe5\x8a\x9b", "\xe6\x8a\x80", "\xe9\x80\x9f\xe3\x81\x95",
                                  "\xe5\xb9\xb8\xe9\x81\x8b", "\xe5\xae\x88\xe5\x82\x99", "\xe9\xad\x94\xe9\x98\xb2",
                                  "\xe9\xad\x85\xe5\x8a\x9b"};   // HP 力 魔力 技 速さ 幸運 守備 魔防 魅力
constexpr size_t kStats = std::size(kStatNames);
constexpr size_t kSplit = kStats - 1;   // every stat but HP
enum Stat : size_t { kHp, kStr, kMag, kDex, kSpd, kLck, kDef, kRes, kCha };
constexpr size_t kBaseBlock = 0, kGrowthBlock = 4, kJobModBlock = 4;
const char* const kStatsModes[] = {"off", "shuffle", "redistribute", "random", "class"};

struct StatKind {
    const char* key;
    int step, floor, cap, window, hp_lo, hp_hi;
};
constexpr StatKind kBases = {"bases", 1, 1, 15, 20, 22, 32};
constexpr StatKind kGrowths = {"growths", 5, 5, 70, 40, 30, 70};
constexpr uint64_t kRandomWeight = 8;
constexpr int kWFloor = 10, kNudge = 10;
constexpr uint64_t kClassJitter = 15;
constexpr int kHpMid = 15, kHpShift = 5;
const size_t kSwordPick[] = {kStr, kDex};
constexpr size_t kNone = SIZE_MAX;   // BOON_STATS' None: the sword's pick
// The stats each boon or bane points to (randomizer/classes.py TYPES order); the sword's second is kSwordPick's draw
const std::vector<size_t> kBoonStats[] = {{kSpd, kNone}, {kStr, kDef}, {kStr, kHp}, {kDex, kStr}, {kStr, kSpd}, {kMag, kRes},
                                          {kMag, kRes},  {},           {kDex, kLck}, {kStr, kDex}, {kDef, kHp}, {kSpd, kRes},
                                          {kCha, kLck}};
constexpr uint64_t kStatsSalt = 0x5354415453ull;   // "STATS"
constexpr const char* kStatsJobTable = "\xe5\x85\xb5\xe7\xa8\xae";             // 兵種 (Job.bin's classes; Person.bin's class field)
constexpr const char* kStatsTier = "\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xaf";      // ランク
constexpr uint8_t kStatsDivine = 5, kStatsFemale = 2;

const char* stats_mode_name(int mode) { return kStatsModes[mode >= 0 && mode < 5 ? mode : 0]; }

int stats_mode(const std::string& key) {
    const std::string v = lower_nospace(config_get_str("fefw", key.c_str(), "off"));
    for (int i = 0; i < 5; ++i)
        if (v == kStatsModes[i]) return i;
    if (!(v.empty() || v == "false" || v == "0" || v == "no"))
        NXLOG_W(kTag, "randomizer: %s = \"%s\" is not off, shuffle, redistribute, random or class: off", key.c_str(), v.c_str());
    return kStatsOff;
}

// The block-th s16 field of each stat name: its offsets in a record (randomizer/stats.py stat_fields)
bool stat_fields(const Bin& b, const Table& t, size_t block, uint32_t offs[kStats]) {
    for (size_t s = 0; s < kStats; ++s) {
        size_t seen = 0;
        bool found = false;
        for (uint32_t i = 0; i < t.nfields && !found; ++i) {
            const uint64_t f = t.schema + 0x20ull * i;
            const char *n = b.string(f), *ty = b.string(f + 8);
            if (!n || !ty || std::strcmp(n, kStatNames[s]) != 0 || std::strcmp(ty, "s16") != 0) continue;
            if (seen++ != block) continue;
            offs[s] = b.u32(f + 28);
            found = offs[s] + 2 <= t.rec_size;
            if (!found) return false;
        }
        if (!found) return false;
    }
    return true;
}

using StatVec = std::array<int, kStats>;

StatVec read_stats(const Bin& b, uint64_t rec, const uint32_t offs[kStats]) {
    StatVec v{};
    for (size_t s = 0; s < kStats; ++s) v[s] = static_cast<int16_t>(b.u8(rec + offs[s]) | b.u8(rec + offs[s] + 1) << 8);
    return v;
}

bool any_stat(const StatVec& v) {
    return std::any_of(v.begin(), v.end(), [](int x) { return x != 0; });
}

// ---- Job.bin: each class's tier and growth modifiers (randomizer/stats.py job_mods) -----------------------------------------------------
struct StatJob {
    uint8_t tier = 0;
    StatVec mods{};
};
std::unordered_map<std::string, StatJob> g_stat_jobs;
bool g_stat_jobs_known = false;

void read_stat_jobs(const uint8_t* d, size_t n) {
    Bin b;
    Table t;
    uint32_t offs[kStats], f_tier = 0;
    if (!b.open(d, n) || !find_table(b, kStatsJobTable, &t) || !find_field(b, t, kStatsTier, 1, &f_tier) ||
        !stat_fields(b, t, kJobModBlock, offs)) {
        NXLOG_W(kTag, "randomizer: Job.bin: not the class table the randomizer knows: class-based stats use no class");
        return;
    }
    g_stat_jobs.clear();
    for (uint32_t i = 0; i < t.count; ++i) {
        const char* k = b.string(t.rec(i) + 8);
        if (!k) continue;
        StatJob j;
        j.tier = b.u8(t.rec(i) + f_tier);
        j.mods = read_stats(b, t.rec(i), offs);
        g_stat_jobs.emplace(k, j);
    }
    g_stat_jobs_known = true;
}

// ---- the draw (randomizer/stats.py) ------------------------------------------------------------------------------------------------------
struct StatProfile {
    std::array<int, kSplit> weights{};
    int hp = 0;
};

int floor_div(int a, int b) { return a / b - ((a % b != 0) && ((a < 0) != (b < 0))); }

// used_all: every boon counts (Job.bin was not read)
StatProfile stat_profile(const std::vector<std::string>& line, const std::vector<size_t>& boons, const std::vector<size_t>& banes, size_t sword,
                         const std::vector<size_t>& needed, const std::vector<size_t>& used, bool used_all) {
    std::vector<const StatVec*> lm;
    for (const std::string& k : line) {
        const auto it = g_stat_jobs.find(k);
        if (it != g_stat_jobs.end()) lm.push_back(&it->second.mods);
    }
    StatVec cls{}, nudge{};
    for (size_t s = 0; s < kStats; ++s) {
        int sum = 0;
        for (const StatVec* m : lm) sum += std::max(0, (*m)[s]);
        cls[s] = lm.empty() ? 0 : sum / static_cast<int>(lm.size());
    }
    std::vector<size_t> counted;
    for (size_t i : boons)
        if (used_all || std::find(used.begin(), used.end(), i) != used.end()) counted.push_back(i);
    for (const auto& [types, sign] : {std::pair<const std::vector<size_t>*, int>{&needed, 1}, {&counted, 1}, {&banes, -1}})
        for (size_t i : *types)
            for (size_t s : kBoonStats[i]) nudge[s == kNone ? sword : s] += sign * kNudge;
    StatProfile p;
    for (size_t s = kStr; s < kStats; ++s) p.weights[s - 1] = std::max(1, kWFloor + cls[s] + nudge[s]);
    p.hp = cls[kHp] + nudge[kHp];
    return p;
}

std::array<int, kSplit> allocate(uint64_t& rng, int units, const std::array<uint64_t, kSplit>& weights, int floor, int cap, bool share) {
    std::array<int, kSplit> vals;
    vals.fill(floor);
    int left = units - floor * static_cast<int>(kSplit);
    if (share && left > 0) {
        uint64_t total = 0;
        for (uint64_t w : weights) total += w;
        int added = 0;
        for (size_t i = 0; i < kSplit; ++i) {
            const int add = std::min(cap - vals[i], static_cast<int>(static_cast<uint64_t>(left) * weights[i] / total));
            vals[i] += add, added += add;
        }
        left -= added;
    }
    while (left > 0) {
        uint64_t total = 0;
        for (size_t i = 0; i < kSplit; ++i)
            if (vals[i] < cap) total += weights[i];
        if (!total) break;
        uint64_t r = splitmix64(rng) % total;
        size_t pick = 0;
        for (size_t i = 0; i < kSplit; ++i) {
            if (vals[i] >= cap) continue;
            pick = i;
            if (r < weights[i]) break;
            r -= weights[i];
        }
        ++vals[pick], --left;
    }
    return vals;
}

StatVec draw_vector(int mode, const StatKind& kind, const StatVec& vanilla, const StatProfile& prof, uint64_t rng) {
    StatVec out = vanilla;
    if (mode == kStatsShuffle) {
        for (size_t i = 1; i + 1 < kStats; ++i) {
            const size_t j = i + static_cast<size_t>(splitmix64(rng) % (kStats - i));
            std::swap(out[i], out[j]);
        }
        return out;
    }
    if (mode == kStatsRandom || mode == kStatsClass) {
        out[kHp] = kind.hp_lo + kind.step * static_cast<int>(splitmix64(rng) % static_cast<uint64_t>((kind.hp_hi - kind.hp_lo) / kind.step + 1));
        if (mode == kStatsClass)
            out[kHp] = std::min(kind.hp_hi, std::max(kind.hp_lo, out[kHp] + kind.step * floor_div(prof.hp - kHpMid, kHpShift)));
    }
    int total = 0;
    for (size_t s = 1; s < kStats; ++s) total += vanilla[s];
    int units = floor_div(total, kind.step);
    if (mode == kStatsRandom || mode == kStatsClass) {
        const int w = kind.window / kind.step;
        units += static_cast<int>(splitmix64(rng) % static_cast<uint64_t>(2 * w + 1)) - w;
    }
    std::array<uint64_t, kSplit> weights;
    for (size_t i = 0; i < kSplit; ++i)
        weights[i] = mode == kStatsClass ? static_cast<uint64_t>(prof.weights[i]) + splitmix64(rng) % kClassJitter
                                         : 1 + splitmix64(rng) % kRandomWeight;
    const std::array<int, kSplit> vals = allocate(rng, units, weights, kind.floor / kind.step, kind.cap / kind.step, mode == kStatsClass);
    for (size_t i = 0; i < kSplit; ++i) out[i + 1] = vals[i] * kind.step;
    return out;
}

uint64_t stats_rng(uint64_t seed, const std::string& key) { return seed ^ kStatsSalt ^ fnv1a64_str(key); }

std::string show_stats(const StatVec& v) {
    std::string s = std::to_string(v[kHp]) + " |";
    int sum = 0;
    for (size_t i = 1; i < kStats; ++i) s += " " + std::to_string(v[i]), sum += v[i];
    return s + " (" + std::to_string(sum) + ")";
}

// ---- Person.bin (randomizer/stats.py apply_person) --------------------------------------------------------------------------------------
std::vector<uint8_t> apply_person_stats(const std::vector<uint8_t>& d, uint64_t seed, bool kasumi, bool* changed) {
    *changed = false;
    const int modes[2] = {g_set.stats, g_set.growths};
    const StatKind* kinds[2] = {&kBases, &kGrowths};
    const bool class_mode = g_set.stats == kStatsClass || g_set.growths == kStatsClass;
    Bin b;
    PersonTable t;
    std::string why;
    uint32_t offs[2][kStats], f_class = 0;
    if (!b.open(d.data(), d.size()) || !find_person(b, &t, &why) || !find_field(b, t, kStatsJobTable, 16, &f_class) ||
        !stat_fields(b, t, kBaseBlock, offs[0]) || !stat_fields(b, t, kGrowthBlock, offs[1])) {
        NXLOG_W(kTag, "randomizer: Person.bin: no stat fields: stats are not randomized");
        return d;
    }
    if (class_mode && !g_stat_jobs_known) NXLOG_W(kTag, "randomizer: Person.bin: Job.bin was not read first: class-based stats use no class");
    const std::vector<std::string> idents = class_idents(kasumi);
    std::unordered_map<std::string, std::vector<uint64_t>> recs;
    std::unordered_map<std::string, uint64_t> base;
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t rec = t.rec(i);
        const char* ident = b.string(rec + t.f_ident);
        if (!ident || std::find(idents.begin(), idents.end(), ident) == idents.end()) continue;
        recs[ident].push_back(rec);
        if (!base.count(ident) && b.is_ptr(rec + t.f_aid) && !b.is_ptr(rec + t.f_reuse)) base[ident] = rec;
    }
    std::vector<uint8_t> out = d;
    std::vector<std::string> lines;
    size_t n_recs = 0, drawn = 0;
    for (const std::string& ident : idents) {
        const auto rs = recs.find(ident);
        if (rs == recs.end()) continue;
        const auto bi = base.find(ident);
        const uint64_t first = bi != base.end() ? bi->second : rs->second.front();
        StatProfile prof;
        if (class_mode) {
            uint64_t sr = stats_rng(seed, "statline|" + ident);
            const size_t sword = kSwordPick[splitmix64(sr) % std::size(kSwordPick)];
            std::vector<std::string> line;
            std::vector<size_t> boons, banes;
            if (!(g_set.classes && stats_class_line(seed, ident, b.u8(first + t.f_gender) == kStatsFemale, &line, &boons, &banes))) {
                line.clear();
                for (const uint64_t rec : rs->second) {
                    const char* k = b.string(rec + f_class);
                    if (!k) continue;
                    const auto it = g_stat_jobs.find(k);
                    if (it == g_stat_jobs.end() || it->second.tier < 1 || it->second.tier > kStatsDivine) continue;
                    if (std::find(line.begin(), line.end(), k) == line.end()) line.push_back(k);
                }
                stats_person_traits(b, t, first, &boons, &banes);
            }
            std::vector<size_t> needed, used;
            const bool known = stats_line_types(line, &needed, &used);
            prof = stat_profile(line, boons, banes, sword, needed, used, !known);
        }
        std::string parts;
        std::set<uint64_t> touched;
        for (int k = 0; k < 2; ++k) {
            if (modes[k] == kStatsOff) continue;
            StatVec ref = read_stats(b, first, offs[k]);
            bool have = any_stat(ref);
            for (size_t i = 0; !have && i < rs->second.size(); ++i) {
                ref = read_stats(b, rs->second[i], offs[k]);
                have = any_stat(ref);
            }
            if (!have) continue;
            const StatVec now = draw_vector(modes[k], *kinds[k], ref, prof, stats_rng(seed, std::string(kinds[k]->key) + "|" + ident));
            if (!parts.empty()) parts += "; ";
            parts += std::string(kinds[k]->key) + " " + show_stats(ref) + " -> " + show_stats(now);
            for (const uint64_t rec : rs->second) {
                const StatVec v = read_stats(b, rec, offs[k]);
                if (!any_stat(v)) continue;
                for (size_t s = 0; s < kStats; ++s) {
                    const int x = std::max(0, now[s] + v[s] - ref[s]);
                    out[kHeader + rec + offs[k][s]] = static_cast<uint8_t>(x & 0xFF);
                    out[kHeader + rec + offs[k][s] + 1] = static_cast<uint8_t>((x >> 8) & 0xFF);
                }
                touched.insert(rec);
            }
        }
        if (!parts.empty()) {
            ++drawn;
            n_recs += touched.size();
            lines.push_back("randomizer: stats:   " + ident + ": " + parts);
        }
    }
    NXLOG_I(kTag, "randomizer: stats: seed %" PRIu64 ": bases %s, growths %s: %zu characters", seed, stats_mode_name(g_set.stats),
            stats_mode_name(g_set.growths), drawn);
    for (const std::string& l : lines) NXLOG_I(kTag, "%s", l.c_str());
    NXLOG_I(kTag, "randomizer: Person.bin: stats on %zu records (fnv1a64 %016" PRIx64 ")", n_recs, fnv1a64(out));
    *changed = out != d;
    return out;
}

}  // namespace nxrt::games::ObeliskChamber::randomizer
