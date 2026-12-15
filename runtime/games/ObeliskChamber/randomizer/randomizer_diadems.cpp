// SPDX-License-Identifier: GPL-3.0-or-later
// Diadems ([fefw] randomize_diadems): Person.bin, Growth.bin, Skill.bin, Item.bin. randomizer/diadems.py draw_diadems() etc. in
// Python.
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

// Diadems ([fefw] randomize_diadems; randomizer/diadems.py DIADEMS etc., which says why): every Diadem (a skill whose key has kDiademMark)
// of a pool character (not the lords' artifact Duality, kDiademArtifacts) is randomised away and 0-3 of kDiadems drawn instead (kDiademOdds, percent), the same on every record of the
// character; never the Drake's treasures' one (draw_treasure: any of the 14). Dagda's slot always 3. Balor: the treasures' one and 2
// drawn, as display-only variants (key + kDisplaySuffix), which Skill.bin gains from kDisplayTemplate where missing. Growth.bin loses
// the rows that teach a Diadem. Unless the treasures keep kVanillaTreasure (Duality), the relics (Item.bin) and the lords' artifact
// Duality (kArtifactWorking on their records, what kArtifactTriggers teach) give the treasure Diadem's own record (key +
// kTreasureSuffix), which works on enemies too: Skill.bin gains it, and a copy of each effect part it grants that a 無効スキル group
// switches off on enemies (kEnemyBlock), without those groups.
const char* const kDiadems[] = {
    "SID_\xe9\xad\x82\xe9\xad\x84\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0", "SID_\xe4\xbd\xbf\xe5\xbe\x92\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0",
    "SID_\xe5\xa4\xa7\xe5\x9c\xb0\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0", "SID_\xe5\x8b\x9d\xe8\x80\x85\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0",
    "SID_\xe5\x8b\x87\xe6\xb0\x97\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0", "SID_\xe5\xa4\xa9\xe7\xa7\xa4\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0",
    "SID_\xe6\xb0\xb8\xe9\x81\xa0\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0", "SID_\xe5\x86\x8d\xe7\x94\x9f\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0",
    "SID_\xe6\x9d\x9f\xe7\xb8\x9b\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0", "SID_\xe5\xad\xa4\xe9\xab\x98\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0",
    "SID_\xe7\x8c\xae\xe8\xba\xab\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0", "SID_\xe9\xa0\x90\xe8\xa8\x80\xe8\x80\x85\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0",
    "SID_\xe7\x84\xa1\xe6\x98\x8e\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0", "SID_\xe8\xb3\xa2\xe8\x80\x85\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0"};
const char* const kDiademNames[] = {"Duality", "Apostle", "Earth", "Victor", "Valor", "Balance", "Endless", "Revival", "Fetters",
                                    "Reflection", "Constancy", "Augur", "Fanatic", "Sagacity"};
constexpr const char* kDiademMark = "\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0";                                       // の天冠
constexpr const char* kVanillaTreasure = "SID_\xe9\xad\x82\xe9\xad\x84\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0";       // SID_魂魄の天冠
constexpr const char* kTreasureSuffix = "[\xe9\x81\xba\xe9\xaa\xb8]";                                                      // [遺骸]
constexpr uint64_t kTreasureSalt = 0x5452454153555245ull;                                                       // "TREASURE"
constexpr const char* kRelicSkill = "SID_\xe9\x81\xba\xe9\xaa\xb8";                                                      // SID_遺骸
constexpr const char* kEnemyBlock = "SID_\xe6\x95\xb5\xe8\xbb\x8d";                                                      // SID_敵軍
// the lords' artifact Duality: the copies that work ([固定], [オルヘル]) and the flag-bound hidden ones that teach [固定]
const char* const kArtifactWorking[] = {
    "SID_\xe9\xad\x82\xe9\xad\x84\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0[\xe5\x9b\xba\xe5\xae\x9a]",
    "SID_\xe9\xad\x82\xe9\xad\x84\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0[\xe3\x82\xaa\xe3\x83\xab\xe3\x83\x98\xe3\x83\xab]"};
const char* const kArtifactTriggers[] = {
    "SID_\xe9\xad\x82\xe9\xad\x84\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0[\xe3\x82\xab\xe3\x82\xa4]",                                        // [カイ]
    "SID_\xe9\xad\x82\xe9\xad\x84\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0[\xe3\x82\xbb\xe3\x82\xaa\xe3\x83\x89\xe3\x83\xa9]",                 // [セオドラ]
    "SID_\xe9\xad\x82\xe9\xad\x84\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0[\xe3\x83\x99\xe3\x83\xab\xe3\x83\x88\xe3\x83\xa9\xe3\x83\xb3]"};  // [ベルトラン]
constexpr uint64_t kDiademOdds[] = {35, 35, 20, 10};
constexpr const char* kDiademFullIdent = "Dag";
constexpr size_t kDiademFull = 3;
constexpr const char* kDiademBoss = "Bal";
// The lords' artifact Duality (a Drake's treasure in the story) stays, with its 同時習得 [固定]; Theodora's level-up row for hers too
struct DiademArtifact {
    const char* ident;
    const char* keys[2];
};
const DiademArtifact kDiademArtifacts[] = {
    {"Kai", "SID_\xe9\xad\x82\xe9\xad\x84\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0[\xe3\x82\xab\xe3\x82\xa4]", "SID_\xe9\xad\x82\xe9\xad\x84\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0[\xe5\x9b\xba\xe5\xae\x9a]"},   // SID_魂魄の天冠[カイ], [固定]
    {"Seo", "SID_\xe9\xad\x82\xe9\xad\x84\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0[\xe3\x82\xbb\xe3\x82\xaa\xe3\x83\x89\xe3\x83\xa9]", "SID_\xe9\xad\x82\xe9\xad\x84\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0[\xe5\x9b\xba\xe5\xae\x9a]"},   // SID_魂魄の天冠[セオドラ], [固定]
    {"Bel", "SID_\xe9\xad\x82\xe9\xad\x84\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0[\xe3\x83\x99\xe3\x83\xab\xe3\x83\x88\xe3\x83\xa9\xe3\x83\xb3]", "SID_\xe9\xad\x82\xe9\xad\x84\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0[\xe5\x9b\xba\xe5\xae\x9a]"},   // SID_魂魄の天冠[ベルトラン], [固定]
    {"Orh", "SID_\xe9\xad\x82\xe9\xad\x84\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0[\xe3\x82\xaa\xe3\x83\xab\xe3\x83\x98\xe3\x83\xab]", "SID_\xe9\xad\x82\xe9\xad\x84\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0[\xe5\x9b\xba\xe5\xae\x9a]"},   // SID_魂魄の天冠[オルヘル], [固定]
};
// Eshmel (not in the pool) gets the Diadems of Solel's slot: a copy, no draw of its own
constexpr const char* kDiademCopyIdent = "Ism";
constexpr const char* kDiademCopyFrom = "Sol";
constexpr const char* kDisplaySuffix = "[\xe3\x83\x90\xe3\x83\xad\xe3\x83\xbc\xe3\x83\xab]";                      // [バロール]
constexpr const char* kDisplayTemplate =
    "SID_\xe4\xbd\xbf\xe5\xbe\x92\xe3\x81\xae\xe5\xa4\xa9\xe5\x86\xa0[\xe3\x83\x90\xe3\x83\xad\xe3\x83\xbc\xe3\x83\xab]";   // SID_使徒の天冠[バロール]
constexpr const char* kDisplayIcon = "IconBlood_";
const char* const kDisplayFromBase[] = {
    "\xe5\x90\x8d\xe5\x89\x8d", "\xe3\x83\x98\xe3\x83\xab\xe3\x83\x97", "\xe5\xbc\x95\xe6\x95\xb0""0",
    "\xe3\x82\xb3\xe3\x83\xb3\xe3\x83\x90\xe3\x83\x83\xe3\x83\x88\xe5\xb0\x8e\xe5\x85\xa5\xe9\x9f\xb3",
    "\xe7\x99\xba\xe5\x8b\x95\xe3\x82\xa8\xe3\x83\x95\xe3\x82\xa7\xe3\x82\xaf\xe3\x83\x88",
    "\xe8\xa1\x80\xe5\x8d\xb0\xe3\x82\xa8\xe3\x83\x95\xe3\x82\xa7\xe3\x82\xaf\xe3\x83\x88",
    "\xe5\x91\xbd\xe4\xb8\xad\xe3\x82\xa8\xe3\x83\x95\xe3\x82\xa7\xe3\x82\xaf\xe3\x83\x88",
    "\xe7\x99\xba\xe5\xb0\x84(\xe7\xa7\xbb\xe5\x8b\x95)\xe3\x82\xa8\xe3\x83\x95\xe3\x82\xa7\xe3\x82\xaf\xe3\x83\x88",
    "\xe7\x9d\x80\xe5\xbc\xbe\xe3\x82\xa8\xe3\x83\x95\xe3\x82\xa7\xe3\x82\xaf\xe3\x83\x88",
    "\xe7\x8a\xb6\xe6\x85\x8b\xe3\x82\xa8\xe3\x83\x95\xe3\x82\xa7\xe3\x82\xaf\xe3\x83\x88",
    "\xe6\xbc\x94\xe5\x87\xba\xe8\xad\x98\xe5\x88\xa5\xe5\xad\x90", "\xe6\xbc\x94\xe5\x87\xba\xe3\x83\x9c\xe3\x82\xa4\xe3\x82\xb9",
    "\xe7\x99\xba\xe5\x8b\x95\xe3\x82\xb5\xe3\x82\xa6\xe3\x83\xb3\xe3\x83\x89"};
// 名前 ヘルプ 引数0 コンバット導入音 発動エフェクト 血印エフェクト 命中エフェクト 発射(移動)エフェクト 着弾エフェクト 状態エフェクト 演出識別子 演出ボイス 発動サウンド
constexpr const char* kFieldIcon = "\xe8\xa1\xa8\xe7\xa4\xba\xe3\x82\xa2\xe3\x82\xa4\xe3\x82\xb3\xe3\x83\xb3";   // 表示アイコン
constexpr const char* kFieldForced = "\xe5\xbc\xb7\xe5\x88\xb6\xe3\x82\xb9\xe3\x82\xad\xe3\x83\xab";           // 強制スキル
constexpr const char* kFieldEquip = "\xe8\xa3\x85\xe5\x82\x99\xe3\x82\xb9\xe3\x82\xad\xe3\x83\xab";            // 装備スキル
constexpr const char* kFieldEffect = "\xe4\xbb\x98\xe4\xb8\x8e\xe5\x8a\xb9\xe6\x9e\x9c\xe3\x82\xb9\xe3\x82\xad\xe3\x83\xab";   // 付与効果スキル
constexpr const char* kFieldColearn = "\xe5\x90\x8c\xe6\x99\x82\xe7\xbf\x92\xe5\xbe\x97\xe3\x82\xb9\xe3\x82\xad\xe3\x83\xab";  // 同時習得スキル
constexpr const char* kFieldDisable = "\xe7\x84\xa1\xe5\x8a\xb9\xe3\x82\xb9\xe3\x82\xad\xe3\x83\xab";          // 無効スキル

constexpr uint64_t kDiademSalt = 0x44494144454Dull;                                                              // "DIADEM"

Draws g_diadems;          // drawn at install when randomize_diadems is on
std::string g_treasure;   // the Drake's treasures' Diadem, drawn with them

// randomizer/diadems.py draw_treasure(): any of the 14
std::string draw_treasure(uint64_t seed) {
    uint64_t s = seed ^ kTreasureSalt;
    return kDiadems[splitmix64(s) % std::size(kDiadems)];
}

namespace {
// randomizer/diadems.py treasure_key(): the game's own when it is Duality, else the treasure's own record
std::string treasure_key(const std::string& treasure) {
    return treasure == kVanillaTreasure ? treasure : treasure + kTreasureSuffix;
}
}  // namespace

// ---- Diadems: Person.bin, Growth.bin, Skill.bin --------------------------------------------------------------------------------------
// randomizer/diadems.py draw_diadems(): the characters `idents` in order, then Balor (display-only variants)
Draws draw_diadems(uint64_t seed, const std::vector<std::string>& idents, const std::string& treasure) {
    uint64_t s = seed ^ kDiademSalt;
    std::vector<std::string> pool;
    for (const char* d : kDiadems)
        if (d != treasure) pool.push_back(d);
    auto pick = [&](size_t n) {
        std::vector<std::string> p = pool;
        for (size_t i = 0; i < n; ++i) std::swap(p[i], p[i + static_cast<size_t>(splitmix64(s) % (p.size() - i))]);
        p.resize(n);
        return p;
    };
    Draws out;
    for (const std::string& ident : idents) {
        size_t n = 0;
        if (ident == kDiademFullIdent) {
            n = kDiademFull;
        } else {
            uint64_t r = splitmix64(s) % 100;
            while (n < 3 && r >= kDiademOdds[n]) r -= kDiademOdds[n], ++n;
        }
        out.push_back({ident, pick(n)});
    }
    for (const auto& [ident, ds] : Draws(out))
        if (ident == kDiademCopyFrom) out.push_back({kDiademCopyIdent, ds});
    std::vector<std::string> boss = {treasure};
    for (const std::string& d : pick(2)) boss.push_back(d);
    for (std::string& d : boss) d += kDisplaySuffix;
    out.push_back({kDiademBoss, boss});
    return out;
}

std::string diadem_name(const std::string& key) {
    const std::string suffix = kDisplaySuffix;
    const std::string base = key.size() >= suffix.size() && key.compare(key.size() - suffix.size(), suffix.size(), suffix) == 0
                                 ? key.substr(0, key.size() - suffix.size())
                                 : key;
    for (size_t i = 0; i < std::size(kDiadems); ++i)
        if (base == kDiadems[i]) return kDiademNames[i];
    return key;
}

// randomizer/diadems.py diadem_lines()
void log_diadems(uint64_t seed, const Draws& draws, const std::string& treasure) {
    size_t counts[4] = {};
    for (const auto& [ident, ds] : draws)
        if (ident != kDiademBoss) ++counts[std::min<size_t>(ds.size(), 3)];
    NXLOG_I(kTag, "randomizer: diadems: seed %" PRIu64 ": %zu characters (0: %zu, 1: %zu, 2: %zu, 3: %zu), the treasures' %s left out of "
            "the draw", seed, counts[0] + counts[1] + counts[2] + counts[3], counts[0], counts[1], counts[2], counts[3],
            diadem_name(treasure).c_str());
    for (size_t i = 0; i < draws.size(); i += kPairsPerLine) {
        std::string line;
        for (size_t j = i; j < std::min(i + kPairsPerLine, draws.size()); ++j) {
            std::string names;
            for (const std::string& d : draws[j].second) names += (names.empty() ? "" : "+") + diadem_name(d);
            line += (j == i ? "" : ", ") + draws[j].first + " " + (names.empty() ? "-" : names);
        }
        NXLOG_I(kTag, "randomizer: diadems:   %s", line.c_str());
    }
}

// randomizer/diadems.py apply_diadems(): on every record of a drawn character, the forced skills lose every Diadem and get the draw where
// the first one was (else at the end), and an artifact's working copy becomes the treasure's (once, where the first was); changed lists
// are written anew at the end of the data
std::vector<uint8_t> apply_diadems(const std::vector<uint8_t>& d, const Draws& draws, const std::string& treasure, size_t* changed) {
    const std::string tkey = treasure_key(treasure);
    *changed = 0;
    Bin b;
    PersonTable t;
    std::string why;
    uint32_t f_forced = 0;
    if (!b.open(d.data(), d.size()) || !find_person(b, &t, &why) || !find_field(b, t, kFieldForced, 16, &f_forced)) {
        NXLOG_W(kTag, "randomizer: Person.bin: no forced skills field: the Diadems are left as they are");
        return d;
    }
    std::unordered_map<std::string, const std::vector<std::string>*> by;
    for (const auto& [ident, ds] : draws) by.emplace(ident, &ds);
    std::vector<std::pair<uint64_t, std::vector<std::string>>> lists;
    size_t total = 0;
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t rec = t.rec(i);
        const char* ident = b.string(rec + t.f_ident);
        const auto it = ident ? by.find(ident) : by.end();
        if (it == by.end()) continue;
        const uint32_t word = b.u32(rec + f_forced);
        std::vector<std::string> skills, kept;
        if (b.is_ptr(rec + f_forced + 8)) {
            const uint64_t arr = b.u64(rec + f_forced + 8);
            for (uint32_t k = 0; k < (word & 0xFFFF); ++k) {
                const char* sk = b.string(arr + uint64_t(word >> 16) * k);
                skills.push_back(sk ? sk : "");
            }
        }
        auto artifact = [&](const std::string& sk) {
            for (const DiademArtifact& a : kDiademArtifacts)
                if (std::strcmp(a.ident, ident) == 0 && (sk == a.keys[0] || sk == a.keys[1])) return true;
            return false;
        };
        size_t at = std::string::npos;   // where the first Diadem removed was, among the skills kept
        for (size_t k = 0; k < skills.size(); ++k) {
            if (skills[k].find(kDiademMark) == std::string::npos || artifact(skills[k])) kept.push_back(skills[k]);
            else if (at == std::string::npos) at = kept.size();
        }
        if (at == std::string::npos) at = kept.size();
        std::vector<std::string> now(kept.begin(), kept.begin() + static_cast<std::ptrdiff_t>(std::min(at, kept.size())));
        now.insert(now.end(), it->second->begin(), it->second->end());
        now.insert(now.end(), kept.begin() + static_cast<std::ptrdiff_t>(std::min(at, kept.size())), kept.end());
        if (tkey != kVanillaTreasure) {
            std::vector<std::string> once;
            bool seen = false;
            for (std::string sk : now) {
                for (const char* w : kArtifactWorking)
                    if (sk == w) sk = tkey;
                if (sk == tkey && seen) continue;
                seen = seen || sk == tkey;
                once.push_back(std::move(sk));
            }
            now = std::move(once);
        }
        if (now == skills) continue;
        total += now.size();
        lists.push_back({rec, std::move(now)});
    }
    if (lists.empty()) return d;
    Grow e(d.data(), d.size());
    uint64_t end = b.data_size();
    e.insert(end, std::vector<uint8_t>(16 * total, 0));
    for (const auto& [rec, now] : lists) {
        e.set_u32(rec + f_forced, uint32_t(now.size()) | 16u << 16);
        if (!now.empty()) {
            e.set_ptr(rec + f_forced + 8, end);
        } else {
            e.clear_ptr(rec + f_forced + 8);
            std::memset(e.data().data() + rec + f_forced + 8, 0, 8);
        }
        for (size_t k = 0; k < now.size(); ++k) e.set_ptr(end + 16 * k, now[k]);
        end += 16 * now.size();
    }
    *changed = lists.size();
    return e.build();
}

// randomizer/diadems.py apply_growth_diadems(): the level-up rows (技能習得, a table of groups) that teach a Diadem go: the rows after
// one move up and the group's count drops. Returns whether it changed the file (then *out is the new one).
bool growth_diadems(const NxModFile* file, std::vector<uint8_t>* out_p) {
    Bin b;
    if (!b.open(file->data, file->size)) return false;
    const Bin::Label* label = nullptr;
    for (const Bin::Label& l : b.labels())
        if (std::strcmp(l.name, kTableLearn) == 0) {
            label = &l;
            break;
        }
    Table t;
    uint32_t f_skill = 0;
    if (label && label->at >= 0x20) {
        const uint64_t desc = label->at - 0x20;
        t.rec_size = b.u32(desc + 16), t.nfields = b.u32(desc + 20), t.schema = b.u64(desc + 24);
        t.obj = label->at, t.count = b.u32(label->at + 0x10) >> 16, t.first = b.u64(label->at + 0x28);
        if (b.u32(desc) != kTableVersion || b.u32(desc + 4) != 2 || !find_field(b, t, kTableSkill, 16, &f_skill)) label = nullptr;
    }
    if (!label) {
        NXLOG_W(kTag, "randomizer: %s: no level-up skill table: the Diadem rows are left as they are", file->path);
        return false;
    }
    Grow e(file->data, file->size);
    size_t removed = 0;
    for (uint32_t g = 0; g < t.count; ++g) {
        const uint64_t go = t.first + 0x30ull * g;
        const uint32_t n = b.u32(go + 0x10) >> 16;
        if (!b.is_ptr(go + 0x20)) continue;
        const uint64_t child = b.u64(go + 0x20);
        std::vector<uint64_t> keep;
        for (uint32_t i = 0; i < n; ++i) {
            const char* sk = b.string(child + uint64_t(t.rec_size) * i + f_skill);
            bool artifact = false;
            for (const DiademArtifact& a : kDiademArtifacts)
                artifact = artifact || (sk && (std::strcmp(sk, a.keys[0]) == 0 || std::strcmp(sk, a.keys[1]) == 0));
            if (!sk || !std::strstr(sk, kDiademMark) || artifact) keep.push_back(child + uint64_t(t.rec_size) * i);
        }
        if (keep.size() == n) continue;
        std::vector<std::pair<uint64_t, uint64_t>> copies;
        std::vector<uint64_t> clears;
        for (size_t j = 0; j < keep.size(); ++j) {
            const uint64_t dst = child + uint64_t(t.rec_size) * j, src = keep[j];
            if (dst == src) continue;
            std::memcpy(e.data().data() + dst + 0x20, file->data + kHeader + src + 0x20, t.rec_size - 0x20);
            for (uint32_t o = 0x20; o < t.rec_size; o += 8)
                if (b.is_ptr(src + o)) copies.push_back({dst + o, src + o});
                else if (b.is_ptr(dst + o)) clears.push_back(dst + o);
        }
        e.copy_ptrs(copies);   // every source read before any is written (a row is the source of the one before it)
        for (uint64_t at : clears) e.clear_ptr(at);
        e.set_u32(go + 0x10, (e.u32(go + 0x10) & 0xFFFF) | uint32_t(keep.size()) << 16);
        removed += n - keep.size();
    }
    const std::vector<uint8_t> out = removed ? e.build() : std::vector<uint8_t>(file->data, file->data + file->size);
    NXLOG_I(kTag, "randomizer: Growth.bin: %zu Diadem rows removed (fnv1a64 %016" PRIx64 ")", removed, fnv1a64(out));
    if (removed) *out_p = out;
    return removed != 0;
}

// Growth.bin: the Diadem rows (randomize_diadems), then the spells (randomize_spells), as randomizer/diadems.py does
void edit_growth(const NxModFile* file, void*) {
    std::vector<uint8_t> out(file->data, file->data + file->size);
    bool changed = g_set.diadems && growth_diadems(file, &out);
    if (g_set.spells || g_set.classes) {
        // with randomize_classes and no randomize_spells: the new lists only (a magic class must have spells to attack with)
        bool spells = false;
        out = apply_growth_spells(out, g_set.seed, g_set.spells ? g_set.spells : 1, g_set.eshmel != 0, &spells, !g_set.spells);
        changed = changed || spells;
    }
    if (changed) file->replace(file, out.data(), out.size());
}
bool match_growth(const std::string& key) { return key == "/gamedata/growth.bin"; }

namespace {
// randomizer/diadems.py _elements(): a list field's element size and its elements
std::pair<uint32_t, std::vector<uint64_t>> elements(const Bin& b, uint64_t at) {
    const uint32_t word = b.u32(at);
    std::vector<uint64_t> out;
    if (b.is_ptr(at + 8))
        for (uint32_t i = 0; i < (word & 0xFFFF); ++i) out.push_back(b.u64(at + 8) + uint64_t(word >> 16) * i);
    return {word >> 16, out};
}

// randomizer/diadems.py _blocks_enemies(): whether the 無効スキル group (an element: a list of skill keys) names kEnemyBlock
bool blocks_enemies(const Bin& b, uint64_t group) {
    for (uint64_t x : elements(b, group).second)
        if (const char* s = b.string(x); s && std::strcmp(s, kEnemyBlock) == 0) return true;
    return false;
}

// randomizer/diadems.py apply_skill_treasure(): unless the treasures keep Duality, the treasure Diadem's own record (a copy of the Diadem)
// and a copy (key + kTreasureSuffix) of each effect part it grants that a 無効スキル group switches off on enemies, without those
// groups, granted by the copy in their place; the hidden lords' variants (kArtifactTriggers) teach the treasure record where they taught
// a working copy. New records after the last of スキル (labelled), new lists at the end of the data.
std::vector<uint8_t> apply_skill_treasure(const std::vector<uint8_t>& d, const std::string& treasure, size_t* added, size_t* triggers) {
    *added = *triggers = 0;
    const std::string tkey = treasure_key(treasure);
    if (tkey == kVanillaTreasure) return d;
    Bin b;
    Table t;
    uint32_t f_effect = 0, f_colearn = 0, f_disable = 0, f_icon = 0;
    if (!b.open(d.data(), d.size()) || !find_table(b, kTableSkill, &t) || !t.count || !find_field(b, t, kFieldEffect, 16, &f_effect) ||
        !find_field(b, t, kFieldColearn, 16, &f_colearn) || !find_field(b, t, kFieldDisable, 16, &f_disable) ||
        !find_field(b, t, kFieldIcon, 8, &f_icon)) {
        NXLOG_W(kTag, "randomizer: Skill.bin: not the skill table the randomizer knows: no record for the treasures' Diadem");
        return d;
    }
    std::unordered_map<std::string, uint64_t> recs;
    uint32_t row = 0;
    for (uint32_t i = 0; i < t.count; ++i) {
        if (const char* k = b.string(t.rec(i) + 8)) recs[k] = t.rec(i);
        row = std::max(row, b.u32(t.rec(i) + 0x14) >> 16);
    }
    if (!recs.count(treasure) || recs.count(tkey)) return d;
    const auto key_of = [&](uint64_t at) {
        const char* s = b.string(at);
        return std::string(s ? s : "");
    };
    const auto blocked = [&](uint64_t rec) {
        for (uint64_t g : elements(b, rec + f_disable).second)
            if (blocks_enemies(b, g)) return true;
        return false;
    };
    const auto [effect_es, effect_at] = elements(b, recs.at(treasure) + f_effect);
    std::vector<std::string> effects, copies;
    for (uint64_t x : effect_at) effects.push_back(key_of(x));
    for (const std::string& k : effects)
        if (recs.count(k) && blocked(recs.at(k))) copies.push_back(k);
    std::vector<std::pair<std::string, std::string>> fresh = {{treasure, tkey}};   // (source, key)
    for (const std::string& k : copies) fresh.push_back({k, k + kTreasureSuffix});
    const uint32_t size = t.rec_size;
    const uint64_t end = t.rec(t.count - 1) + size, grow = uint64_t(size) * fresh.size();
    const auto mv = [&](uint64_t o) { return o >= end ? o + grow : o; };
    Grow e(d.data(), d.size());
    e.set_u32(t.obj + 0x10, uint32_t(t.count + fresh.size()) << 16);
    std::vector<uint8_t> raw;
    for (const auto& [src, key] : fresh)
        raw.insert(raw.end(), d.data() + kHeader + recs.at(src), d.data() + kHeader + recs.at(src) + size);
    e.insert(end, raw);
    for (size_t i = 0; i < fresh.size(); ++i) {
        const uint64_t rec = end + uint64_t(size) * i, src = recs.at(fresh[i].first);
        std::vector<std::pair<uint64_t, uint64_t>> ptrs;
        for (uint32_t o = 0; o < size; o += 8)
            if (b.is_ptr(src + o)) ptrs.push_back({rec + o, mv(src + o)});
        e.copy_ptrs(ptrs);
        e.set_u32(rec + 0x10, 0x10000u | uint32_t(t.count + i));
        e.set_u32(rec + 0x14, uint32_t(row + 1 + i) << 16 | (b.u32(src + 0x14) & 0xFFFF));
        e.set_ptr(rec + 8, fresh[i].second);
        e.add_label(rec, fresh[i].second);
    }
    e.set_ptr(end + f_icon, std::string(kDisplayIcon) + treasure);
    // the new lists: the field (in the edited data), the element size, (source element, key to point to or "")
    struct List {
        uint64_t at;
        uint32_t es;
        std::vector<std::pair<uint64_t, std::string>> els;
    };
    std::vector<List> lists;
    for (size_t i = 0; i < fresh.size(); ++i) {
        const auto [es, groups] = elements(b, recs.at(fresh[i].first) + f_disable);
        bool any = false;
        for (uint64_t g : groups) any = any || blocks_enemies(b, g);
        if (!any) continue;
        List l{end + uint64_t(size) * i + f_disable, es, {}};
        for (uint64_t g : groups)
            if (!blocks_enemies(b, g)) l.els.push_back({g, ""});
        lists.push_back(std::move(l));
    }
    if (!copies.empty()) {
        List l{end + f_effect, effect_es, {}};
        for (size_t k = 0; k < effect_at.size(); ++k)
            l.els.push_back({effect_at[k], std::find(copies.begin(), copies.end(), effects[k]) != copies.end()
                                                   ? effects[k] + kTreasureSuffix
                                                   : std::string()});
        lists.push_back(std::move(l));
    }
    auto working = [](const std::string& k) {
        for (const char* w : kArtifactWorking)
            if (k == w) return true;
        return false;
    };
    for (const char* k : kArtifactTriggers) {
        if (!recs.count(k)) continue;
        const auto [es, at] = elements(b, recs.at(k) + f_colearn);
        bool any = false;
        for (uint64_t x : at) any = any || working(key_of(x));
        if (!any) continue;
        List l{mv(recs.at(k) + f_colearn), es, {}};
        for (uint64_t x : at) l.els.push_back({x, working(key_of(x)) ? tkey : std::string()});
        lists.push_back(std::move(l));
        ++*triggers;
    }
    uint64_t pos = uint64_t(b.data_size()) + grow, total = 0;
    for (const List& l : lists) total += uint64_t(l.es) * l.els.size();
    e.insert(pos, std::vector<uint8_t>(total, 0));
    for (const List& l : lists) {
        e.set_u32(l.at, uint32_t(l.els.size()) | l.es << 16);
        if (l.els.empty()) {
            e.clear_ptr(l.at + 8);
            std::memset(e.data().data() + l.at + 8, 0, 8);
            continue;
        }
        e.set_ptr(l.at + 8, pos);
        for (const auto& [src, key] : l.els) {
            std::memcpy(e.data().data() + pos, d.data() + kHeader + src, l.es);
            std::vector<std::pair<uint64_t, uint64_t>> ptrs;
            for (uint32_t o = 0; o < l.es; o += 8)
                if (b.is_ptr(src + o)) ptrs.push_back({pos + o, mv(src + o)});
            e.copy_ptrs(ptrs);
            if (!key.empty()) e.set_ptr(pos, key);
            pos += l.es;
        }
    }
    *added = fresh.size();
    return e.build();
}

// Skill.bin after the display-only Diadems (`out`; `edited`: they changed it): the treasure Diadem's records, logged as
// randomizer/cli.py diadems_main() prints them, then the file replaced if either changed it
void skill_treasure(const NxModFile* file, std::vector<uint8_t>& out, bool edited) {
    size_t added = 0, triggers = 0;
    out = apply_skill_treasure(out, g_treasure, &added, &triggers);
    NXLOG_I(kTag, "randomizer: Skill.bin: the treasures' %s: %zu records added, %zu lords' variants teach it (fnv1a64 %016" PRIx64 ")",
            diadem_name(g_treasure).c_str(), added, triggers, fnv1a64(out));
    if (edited || added) file->replace(file, out.data(), out.size());
}

// randomizer/diadems.py apply_item_diadems(): every relic (装備スキル naming kRelicSkill) grants treasure_key() where it granted
// kVanillaTreasure (the list's element points to that key; nothing moves)
std::vector<uint8_t> apply_item_diadems(const std::vector<uint8_t>& d, const std::string& treasure, size_t* changed) {
    *changed = 0;
    const std::string tkey = treasure_key(treasure);
    if (tkey == kVanillaTreasure) return d;
    Bin b;
    Table t;
    uint32_t f_equip = 0;
    if (!b.open(d.data(), d.size()) || !find_table(b, kTableItem, &t) || !find_field(b, t, kFieldEquip, 16, &f_equip)) {
        NXLOG_W(kTag, "randomizer: Item.bin: not the item table the randomizer knows: the Drake's treasures give Duality");
        return d;
    }
    Grow e(d.data(), d.size());
    for (uint32_t i = 0; i < t.count; ++i) {
        const auto [es, at] = elements(b, t.rec(i) + f_equip);
        bool relic = false, vanilla = false;
        for (uint64_t x : at) {
            const char* s = b.string(x);
            relic = relic || (s && std::strcmp(s, kRelicSkill) == 0);
            vanilla = vanilla || (s && std::strcmp(s, kVanillaTreasure) == 0);
        }
        if (!relic || !vanilla) continue;
        for (uint64_t x : at)
            if (const char* s = b.string(x); s && std::strcmp(s, kVanillaTreasure) == 0) e.set_ptr(x, tkey);
        ++*changed;
    }
    return *changed ? e.build() : d;
}
}  // namespace

// Item.bin: the relics' Diadem (the first Item.bin edit: randomizer/cli.py diadems_main() edits it before the others)
void edit_item_diadems(const NxModFile* file, void*) {
    size_t n = 0;
    const std::vector<uint8_t> out = apply_item_diadems(std::vector<uint8_t>(file->data, file->data + file->size), g_treasure, &n);
    NXLOG_I(kTag, "randomizer: Item.bin: the Drake's treasures give %s: %zu relics changed (fnv1a64 %016" PRIx64 ")",
            diadem_name(g_treasure).c_str(), n, fnv1a64(out));
    if (n) file->replace(file, out.data(), out.size());
}

// randomizer/diadems.py apply_skill_diadems(): a display-only variant (key + kDisplaySuffix) of every Diadem that has none, a copy of
// kDisplayTemplate with the Diadem's own kDisplayFromBase fields and its IconBlood_ icon, after the last skill record (labelled)
void edit_skill(const NxModFile* file, void*) {
    Bin b;
    Table t;
    uint32_t f_icon = 0;
    if (!b.open(file->data, file->size) || !find_table(b, kTableSkill, &t) || !t.count || !find_field(b, t, kFieldIcon, 8, &f_icon)) {
        NXLOG_W(kTag, "randomizer: %s: not the skill table the randomizer knows: Balor's Diadems stay as they are", file->path);
        return;
    }
    std::unordered_map<std::string, uint64_t> recs;
    uint32_t row = 0;
    for (uint32_t i = 0; i < t.count; ++i) {
        if (const char* k = b.string(t.rec(i) + 8)) recs[k] = t.rec(i);
        row = std::max(row, b.u32(t.rec(i) + 0x14) >> 16);
    }
    const auto tpl_it = recs.find(kDisplayTemplate);
    std::vector<std::string> want;
    for (const char* d : kDiadems)
        if (recs.count(d) && !recs.count(std::string(d) + kDisplaySuffix)) want.push_back(d);
    std::vector<uint8_t> out(file->data, file->data + file->size);
    if (tpl_it == recs.end() || want.empty()) {
        NXLOG_I(kTag, "randomizer: Skill.bin: 0 display-only Diadems added (fnv1a64 %016" PRIx64 ")", fnv1a64(out));
        skill_treasure(file, out, false);
        return;
    }
    const uint64_t tpl = tpl_it->second, end = t.rec(t.count - 1) + t.rec_size;
    std::vector<std::pair<uint32_t, uint32_t>> from_base;   // (offset, size), in schema order
    for (uint32_t i = 0; i < t.nfields; ++i) {
        const uint64_t f = t.schema + 0x20ull * i;
        const char* n = b.string(f);
        for (const char* want_name : kDisplayFromBase)
            if (n && std::strcmp(n, want_name) == 0) from_base.push_back({b.u32(f + 28), b.u32(f + 24)});
    }
    Grow e(file->data, file->size);
    e.set_u32(t.obj + 0x10, uint32_t(t.count + want.size()) << 16);
    std::vector<uint8_t> raw;
    for (size_t i = 0; i < want.size(); ++i) raw.insert(raw.end(), file->data + kHeader + tpl, file->data + kHeader + tpl + t.rec_size);
    e.insert(end, raw);
    for (size_t i = 0; i < want.size(); ++i) {
        const uint64_t rec = end + uint64_t(t.rec_size) * i, base = recs.at(want[i]);
        std::vector<std::pair<uint64_t, uint64_t>> copies;
        for (uint32_t o = 0; o < t.rec_size; o += 8)
            if (b.is_ptr(tpl + o)) copies.push_back({rec + o, tpl + o});
        e.copy_ptrs(copies);
        e.set_u32(rec + 0x10, 0x10000u | uint32_t(t.count + i));
        e.set_u32(rec + 0x14, uint32_t(row + 1 + i) << 16 | (b.u32(tpl + 0x14) & 0xFFFF));
        e.set_ptr(rec + 8, want[i] + kDisplaySuffix);
        for (const auto& [off, size] : from_base) {
            std::memcpy(e.data().data() + rec + off, file->data + kHeader + base + off, size);
            for (uint32_t o = off - off % 8; o < off + size; o += 8)
                if (b.is_ptr(base + o)) e.copy_ptr(rec + o, base + o);
                else if (e.is_ptr(rec + o)) e.clear_ptr(rec + o);
        }
        e.set_ptr(rec + f_icon, kDisplayIcon + want[i]);
        e.add_label(rec, want[i] + kDisplaySuffix);
    }
    out = e.build();
    NXLOG_I(kTag, "randomizer: Skill.bin: %zu display-only Diadems added (fnv1a64 %016" PRIx64 ")", want.size(), fnv1a64(out));
    skill_treasure(file, out, true);
}
bool match_skill(const std::string& key) { return key == "/gamedata/skill.bin"; }
}  // namespace nxrt::games::ObeliskChamber::randomizer
