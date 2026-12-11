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
constexpr size_t kOffsetBlocks[] = {1, 2, 3};   // the difficulty offsets (Normal, Hard, Lunatic most likely)
constexpr size_t kJobBonusBlock = 1;             // Job.bin: a class's flat bonus
// Prologue Ch. 2's ceiling (randomizer/stats.py CEILING_RECORDS): on each difficulty, a record's modelled Strength and Magic stay at most
// kCeiling above its vanilla attack; the records, their vanilla class and their class plan (level -> class)
constexpr int kCeiling = 13;
struct CeilingRecord {
    const char* pid;
    const char* own;
    std::vector<std::pair<int, const char*>> plan;
};
const CeilingRecord kCeilingRecords[] = {
    {"PID_SC00_05_\xe3\x82\xab\xe3\x82\xa4", "JID_\xe3\x82\xaa\xe3\x83\xaa\xe3\x83\x8f\xe3\x83\xab\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa2", {{1, "JID_\xe7\x84\xa1\xe8\x81\xb7"}, {5, "JID_\xe9\xa3\x9b\xe9\xa7\x9d\xe5\x85\xb5"}, {20, "JID_\xe8\xbb\xbd\xe9\xa8\x8e\xe5\x85\xb5"}, {35, "JID_\xe3\x83\x90\xe3\x83\xbc\xe3\x83\x87\xe3\x82\xa3\xe3\x83\xb3\xe3\x82\xac\xe3\x83\xbc"}, {45, "JID_\xe3\x82\xaa\xe3\x83\xaa\xe3\x83\x8f\xe3\x83\xab\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa2"}, {55, "JID_\xe3\x82\xb6\xe3\x83\xbb\xe3\x82\xad\xe3\x83\xa3\xe3\x83\x90\xe3\x83\xaa\xe3\x82\xa2\xe3\x83\xbc"}}},   // PID_SC00_05_カイ JID_無職 JID_飛駝兵 JID_軽騎兵 JID_バーディンガー JID_オリハルディア JID_ザ・キャバリアー
    {"PID_SC00_05_\xe3\x83\x87\xe3\x82\xa3\xe3\x83\xbc\xe3\x83\x88\xe3\x83\xaa\xe3\x83\x92", "JID_\xe3\x82\xbd\xe3\x83\xbc\xe3\x83\x89\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", {{1, "JID_\xe7\x84\xa1\xe8\x81\xb7"}, {5, "JID_\xe9\x97\x98\xe5\xa3\xab"}, {20, "JID_\xe5\x89\xa3\xe5\xa3\xab"}, {35, "JID_\xe3\x82\xb7\xe3\x83\x89\xe3\x83\xbc"}, {45, "JID_\xe3\x82\xbd\xe3\x83\xbc\xe3\x83\x89\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc"}, {55, "JID_\xe3\x82\xb6\xe3\x83\xbb\xe3\x83\x96\xe3\x83\xac\xe3\x82\xa4\xe3\x83\x89"}}},   // PID_SC00_05_ディートリヒ JID_無職 JID_闘士 JID_剣士 JID_シドー JID_ソードマスター JID_ザ・ブレイド
    {"PID_SC00_05_\xe3\x82\xbb\xe3\x82\xaa\xe3\x83\x89\xe3\x83\xa9", "JID_\xe3\x83\x9b\xe3\x83\xbc\xe3\x83\xaa\xe3\x83\xbc\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xb5\xe3\x83\xbc", {{1, "JID_\xe7\x84\xa1\xe8\x81\xb7"}, {5, "JID_\xe5\x85\xb5\xe5\xa3\xab"}, {20, "JID_\xe9\x87\x8d\xe8\xa3\x85\xe6\xad\xa9\xe5\x85\xb5"}, {35, "JID_\xe3\x82\xac\xe3\x83\xbc\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa2\xe3\x83\xb3"}, {45, "JID_\xe3\x83\x9b\xe3\x83\xbc\xe3\x83\xaa\xe3\x83\xbc\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xb5\xe3\x83\xbc"}}},   // PID_SC00_05_セオドラ JID_無職 JID_兵士 JID_重装歩兵 JID_ガーディアン JID_ホーリーランサー
    {"PID_SC00_05_\xe3\x83\xac\xe3\x83\x80", "JID_\xe8\xb8\x8a\xe3\x82\x8a\xe5\xad\x90", {{1, "JID_\xe7\x84\xa1\xe8\x81\xb7"}, {5, "JID_\xe7\x8c\x9f\xe5\x85\xb5"}, {20, "JID_\xe3\x83\xad\xe3\x83\xbc\xe3\x82\xb0"}, {35, "JID_\xe3\x83\xac\xe3\x83\xb3\xe3\x82\xb8\xe3\x83\xa3\xe3\x83\xbc"}, {45, "JID_\xe3\x82\xb7\xe3\x83\xa3\xe3\x83\x89\xe3\x83\xbc\xe3\x82\xb7\xe3\x83\xbc\xe3\x82\xab\xe3\x83\xbc"}, {55, "JID_\xe3\x82\xb8\xe3\x83\xbb\xe3\x82\xa2\xe3\x83\x97\xe3\x82\xb5\xe3\x83\xa9\xe3\x82\xb9"}}},   // PID_SC00_05_レダ JID_無職 JID_猟兵 JID_ローグ JID_レンジャー JID_シャドーシーカー JID_ジ・アプサラス
    {"PID_SC00_05_\xe3\x83\xaa\xe3\x83\xb3\xe3\x83\x89", "JID_\xe3\x83\x8f\xe3\x82\xa4\xe3\x82\xa8\xe3\x83\x94\xe3\x82\xbf\xe3\x83\x95", {}},   // PID_SC00_05_リンド 
};
// Prologue Ch. 2's defence ceiling (randomizer/stats.py DEFENCE_MARGIN, TEAM_RECORDS): on each difficulty, a ceiling record's modelled
// Defence stays at most the player team's best Strength + kDefenceMargin, its Resistance the team's best Magic + kDefenceMargin; the
// team (Eshmel and the two open slots, Hong Hua and Troy), their vanilla class and class plan
constexpr int kDefenceMargin = 2;
const CeilingRecord kTeamRecords[] = {
    {"PID_\xe3\x82\xa4\xe3\x82\xb7\xe3\x83\xa5\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\xab", "JID_\xe3\x82\xac\xe3\x83\xbc\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa2\xe3\x83\xb3", {{1, "JID_\xe7\x84\xa1\xe8\x81\xb7"}, {5, "JID_\xe5\x85\xb5\xe5\xa3\xab"}, {20, "JID_\xe9\x87\x8d\xe8\xa3\x85\xe6\xad\xa9\xe5\x85\xb5"}, {35, "JID_\xe3\x82\xac\xe3\x83\xbc\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa2\xe3\x83\xb3"}, {45, "JID_\xe3\x83\x9b\xe3\x83\xbc\xe3\x83\xaa\xe3\x83\xbc\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xb5\xe3\x83\xbc"}, {55, "JID_\xe3\x82\xb6\xe3\x83\xbb\xe3\x83\x88\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\x87\xe3\x83\xb3\xe3\x83\x88"}}},   // PID_イシュマール JID_無職 JID_兵士 JID_重装歩兵 JID_ガーディアン JID_ホーリーランサー JID_ザ・トライデント
    {"PID_\xe3\x82\xb3\xe3\x82\xa6\xe3\x82\xab", "JID_\xe3\x82\xa6\xe3\x82\xa1\xe3\x83\x86\xe3\x82\xb9", {{1, "JID_\xe7\x84\xa1\xe8\x81\xb7"}, {5, "JID_\xe5\x91\xaa\xe3\x81\x84\xe5\xb8\xab"}, {20, "JID_\xe3\x82\xb7\xe3\x83\xa3\xe3\x83\xbc\xe3\x83\x9e\xe3\x83\xb3"}, {35, "JID_\xe3\x82\xa6\xe3\x82\xa1\xe3\x83\x86\xe3\x82\xb9"}, {45, "JID_\xe3\x83\x89\xe3\x83\xab\xe3\x82\xa4\xe3\x83\x89"}}},   // PID_コウカ JID_無職 JID_呪い師 JID_シャーマン JID_ウァテス JID_ドルイド
    {"PID_\xe3\x83\x88\xe3\x83\xad\xe3\x82\xa4\xe3\x82\xa2", "JID_\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe3\x83\xa2\xe3\x83\xb3\xe3\x82\xaf", {{1, "JID_\xe7\x84\xa1\xe8\x81\xb7"}, {5, "JID_\xe5\x91\xaa\xe3\x81\x84\xe5\xb8\xab"}, {20, "JID_\xe3\x83\x97\xe3\x83\xaa\xe3\x83\xbc\xe3\x82\xb9\xe3\x83\x88"}, {35, "JID_\xe3\x83\x93\xe3\x82\xb7\xe3\x83\xa7\xe3\x83\x83\xe3\x83\x97"}, {45, "JID_\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe3\x83\xa2\xe3\x83\xb3\xe3\x82\xaf"}}},   // PID_トロイア JID_無職 JID_呪い師 JID_プリースト JID_ビショップ JID_バトルモンク
};
constexpr const char* kFieldFixedLevel = "\xe5\x9b\xba\xe5\xae\x9a\xe6\x88\x90\xe9\x95\xb7";   // 固定成長
const char* const kStatsModes[] = {"off", "shuffle", "redistribute", "random", "class"};

struct StatKind {
    const char* key;
    int step, floor, cap, window, hp_lo, hp_hi;
};
constexpr StatKind kBases = {"bases", 1, 1, 15, 20, 22, 32};
constexpr StatKind kGrowths = {"growths", 5, 5, 70, 40, 30, 70};
constexpr uint64_t kRandomWeight = 8;
constexpr int kWFloor = 10, kNudge = 10;
constexpr int kMageDefNudge = 15;   // a magic line (Magic's weight above Strength's) adds this to Defence (randomizer/stats.py MAGE_DEF_NUDGE)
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
    StatVec mods{}, bonus{};
};
std::unordered_map<std::string, StatJob> g_stat_jobs;
bool g_stat_jobs_known = false;

void read_stat_jobs(const uint8_t* d, size_t n) {
    Bin b;
    Table t;
    uint32_t offs[kStats], boffs[kStats], f_tier = 0;
    if (!b.open(d, n) || !find_table(b, kStatsJobTable, &t) || !find_field(b, t, kStatsTier, 1, &f_tier) ||
        !stat_fields(b, t, kJobModBlock, offs) || !stat_fields(b, t, kJobBonusBlock, boffs)) {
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
        j.bonus = read_stats(b, t.rec(i), boffs);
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
    if (p.weights[kMag - 1] > p.weights[kStr - 1]) p.weights[kDef - 1] += kMageDefNudge;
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

// randomizer/stats.py level_stat(): stat s at `level`, levelled up through `plan` (none: `own`), plus `own`'s flat bonus
int level_stat(const StatVec& base, const StatVec& growth, const std::vector<std::pair<int, std::string>>& plan, const std::string& own,
               int level, size_t s) {
    int tot = base[s] * 100;
    for (int lv = 1; lv < level; ++lv) {
        std::string cls = own;
        for (const auto& [at, k] : plan)
            if (at <= lv) cls = k;
        const auto it = g_stat_jobs.find(cls);
        tot += growth[s] + (it == g_stat_jobs.end() ? 0 : it->second.mods[s]);
    }
    const auto it = g_stat_jobs.find(own);
    return floor_div(tot + 50, 100) + (it == g_stat_jobs.end() ? 0 : it->second.bonus[s]);
}

// randomizer/stats.py shuffle_order(): new split stat i takes old split stat order[i] (the same draws as draw_vector's shuffle)
std::array<size_t, kSplit> shuffle_order(uint64_t rng) {
    std::array<size_t, kSplit> order;
    for (size_t i = 0; i < kSplit; ++i) order[i] = i;
    for (size_t i = 0; i + 1 < kSplit; ++i) std::swap(order[i], order[i + static_cast<size_t>(splitmix64(rng) % (kSplit - i))]);
    return order;
}

// randomizer/stats.py primary(), move_offsets(): the difficulty offsets follow the draw
size_t primary(const StatVec& v) { return v[kStr] >= v[kMag] ? kStr : kMag; }
StatVec move_offsets(const StatVec& o, int growths, const std::array<size_t, kSplit>* order, const StatVec& before, const StatVec& after) {
    StatVec n = o;
    if (growths == kStatsShuffle && order) {
        for (size_t i = 0; i < kSplit; ++i) n[1 + i] = o[1 + (*order)[i]];
        return n;
    }
    if (primary(before) != primary(after)) std::swap(n[kStr], n[kMag]);
    return n;
}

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
    uint32_t offs[2][kStats], off_blocks[std::size(kOffsetBlocks)][kStats], f_class = 0;
    auto offset_fields = [&] {
        for (size_t k = 0; k < std::size(kOffsetBlocks); ++k)
            if (!stat_fields(b, t, kOffsetBlocks[k], off_blocks[k])) return false;
        return true;
    };
    if (!b.open(d.data(), d.size()) || !find_person(b, &t, &why) || !find_field(b, t, kStatsJobTable, 16, &f_class) ||
        !stat_fields(b, t, kBaseBlock, offs[0]) || !stat_fields(b, t, kGrowthBlock, offs[1]) || !offset_fields()) {
        NXLOG_W(kTag, "randomizer: Person.bin: no stat fields: stats are not randomized");
        return d;
    }
    if (class_mode && !g_stat_jobs_known) NXLOG_W(kTag, "randomizer: Person.bin: Job.bin was not read first: class-based stats use no class");
    // the pool and, with randomize_classes, the named bosses outside the pool with stats of their own (randomizer/stats.py)
    std::vector<std::string> idents = class_idents(kasumi);
    if (g_set.classes)
        for (const std::string& k : boss_idents()) idents.push_back(k);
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
    size_t n_recs = 0, drawn = 0, moved = 0;
    std::set<std::string> drawn_idents;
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
        bool drew[2] = {false, false};
        StatVec refs[2], nows[2];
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
            drew[k] = true, refs[k] = ref, nows[k] = now;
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
            drawn_idents.insert(ident);
            n_recs += touched.size();
            lines.push_back("randomizer: stats:   " + ident + ": " + parts);
            // the difficulty offsets follow (randomizer/stats.py apply_person)
            const int k = drew[1] ? 1 : 0;
            std::array<size_t, kSplit> order{};
            const bool shuffled = g_set.growths == kStatsShuffle && drew[1];
            if (shuffled) order = shuffle_order(stats_rng(seed, std::string(kGrowths.key) + "|" + ident));
            for (const uint64_t rec : rs->second) {
                bool rec_changed = false;
                for (const auto& ob : off_blocks) {
                    const StatVec o = read_stats(b, rec, ob);
                    if (!any_stat(o)) continue;
                    const StatVec n = move_offsets(o, g_set.growths, shuffled ? &order : nullptr, refs[k], nows[k]);
                    if (n == o) continue;
                    for (size_t s = 0; s < kStats; ++s) {
                        out[kHeader + rec + ob[s]] = static_cast<uint8_t>(n[s] & 0xFF);
                        out[kHeader + rec + ob[s] + 1] = static_cast<uint8_t>((n[s] >> 8) & 0xFF);
                    }
                    rec_changed = true;
                }
                moved += rec_changed;
            }
        }
    }
    // Prologue Ch. 2's ceiling (randomizer/stats.py apply_ceiling): `b` has the vanilla stats, `out` the drawn ones and moved offsets
    size_t capped = 0, capped_recs = 0;
    bool have_caps = false;
    int caps_def = 0, caps_res = 0;
    if (drawn) {
        uint32_t f_level = 0, off_cls = 0;
        find_field(b, t, kFieldFixedLevel, 1, &f_level);
        find_field(b, t, kStatsJobTable, 16, &off_cls);
        Bin nb;
        nb.open(out.data(), out.size());
        // a record's drawn stats at its level (randomizer/stats.py apply_ceiling drawn_at_level): its plan remapped to its drawn line
        auto at_level = [&](uint64_t rec, const CeilingRecord& cr, const std::vector<size_t>& stats) {
            std::vector<std::pair<int, std::string>> plan;
            for (const auto& [at, k] : cr.plan) plan.push_back({at, k});
            const char* idp = b.string(rec + t.f_ident);
            const std::string ident = idp ? idp : "";
            std::vector<std::string> line;
            std::vector<size_t> bo, ba;
            if (g_set.classes && drawn_idents.count(ident)) {
                const auto bi = base.find(ident);
                const uint64_t first = bi != base.end() ? bi->second : recs[ident].front();
                if (stats_class_line(seed, ident, b.u8(first + t.f_gender) == kStatsFemale, &line, &bo, &ba))
                    for (auto& [at, k] : plan) {
                        const auto it = g_stat_jobs.find(k);
                        const int tier = it == g_stat_jobs.end() ? 0 : it->second.tier;
                        if (tier != 0) k = line[static_cast<size_t>(std::max(tier, 1)) - 1];
                    }
            }
            const char* nc = b.string(rec + off_cls);
            const std::string now_own = nc ? nc : cr.own;
            const int level = b.u8(rec + f_level);
            const StatVec nbase = read_stats(nb, rec, offs[0]), ngrowth = read_stats(nb, rec, offs[1]);
            std::vector<int> v;
            for (size_t s : stats) v.push_back(level_stat(nbase, ngrowth, plan, now_own, level, s));
            return v;
        };
        // the defence ceiling: the player team's best Strength and Magic at their level (none found: no defence ceiling)
        bool have_team = false;
        int cap_def = 0, cap_res = 0;
        for (uint32_t i = 0; i < t.count; ++i) {
            const uint64_t rec = t.rec(i);
            const char* pid = b.string(rec + 8);
            for (const CeilingRecord& c : kTeamRecords) {
                if (!pid || std::strcmp(pid, c.pid) != 0) continue;
                const std::vector<int> v = at_level(rec, c, {kStr, kMag});
                cap_def = have_team ? std::max(cap_def, v[0] + kDefenceMargin) : v[0] + kDefenceMargin;
                cap_res = have_team ? std::max(cap_res, v[1] + kDefenceMargin) : v[1] + kDefenceMargin;
                have_team = true;
            }
        }
        for (uint32_t i = 0; i < t.count; ++i) {
            const uint64_t rec = t.rec(i);
            const char* pid = b.string(rec + 8);
            const CeilingRecord* cr = nullptr;
            for (const CeilingRecord& c : kCeilingRecords)
                if (pid && std::strcmp(pid, c.pid) == 0) cr = &c;
            if (!cr) continue;
            std::vector<std::pair<int, std::string>> plan;
            for (const auto& [at, k] : cr->plan) plan.push_back({at, k});
            const int level = b.u8(rec + f_level);
            const StatVec vb = read_stats(b, rec, offs[0]), vg = read_stats(b, rec, offs[1]);
            const int van[2] = {level_stat(vb, vg, plan, cr->own, level, kStr), level_stat(vb, vg, plan, cr->own, level, kMag)};
            const size_t ss[4] = {kStr, kMag, kDef, kRes};
            const std::vector<int> now = at_level(rec, *cr, {kStr, kMag, kDef, kRes});
            bool rec_changed = false;
            for (const auto& ob : off_blocks) {
                const StatVec vo = read_stats(b, rec, ob), no = read_stats(nb, rec, ob);
                const int cap = std::max(van[0] + vo[kStr], van[1] + vo[kMag]) + kCeiling;
                const int limits[4] = {cap, cap, cap_def, cap_res};
                for (int k2 = 0; k2 < (have_team ? 4 : 2); ++k2) {
                    const int over = now[k2] + no[ss[k2]] - limits[k2];
                    if (over <= 0) continue;
                    const int x = no[ss[k2]] - over;
                    out[kHeader + rec + ob[ss[k2]]] = static_cast<uint8_t>(x & 0xFF);
                    out[kHeader + rec + ob[ss[k2]] + 1] = static_cast<uint8_t>((x >> 8) & 0xFF);
                    ++capped;
                    rec_changed = true;
                }
            }
            capped_recs += rec_changed;
        }
        have_caps = have_team, caps_def = cap_def, caps_res = cap_res;
    }
    NXLOG_I(kTag, "randomizer: stats: seed %" PRIu64 ": bases %s, growths %s: %zu characters", seed, stats_mode_name(g_set.stats),
            stats_mode_name(g_set.growths), drawn);
    for (const std::string& l : lines) NXLOG_I(kTag, "%s", l.c_str());
    const std::string caps = have_caps ? " (Def <= " + std::to_string(caps_def) + ", Res <= " + std::to_string(caps_res) + ")" : "";
    NXLOG_I(kTag, "randomizer: Person.bin: Prologue Ch. 2 ceiling: %zu stats capped on %zu records%s", capped, capped_recs, caps.c_str());
    NXLOG_I(kTag, "randomizer: Person.bin: stats on %zu records, difficulty offsets moved on %zu (fnv1a64 %016" PRIx64 ")", n_recs, moved,
            fnv1a64(out));
    *changed = out != d;
    return out;
}

}  // namespace nxrt::games::ObeliskChamber::randomizer
