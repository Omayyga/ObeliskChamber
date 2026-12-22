// SPDX-License-Identifier: GPL-3.0-or-later
// The Dietrich-route duels ([fefw] randomize_duels): Person.bin, Skill.bin, the duel maps, Msg/<language>/SubQuest.msbt.
// randomizer/duels.py in Python.
#include <zstd.h>

#include <cctype>

#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

// The duels ([fefw] randomize_duels = off / on; randomizer/duels.py, which says how and why). Each of the nine duels teaches an art
// drawn for it (any combat art with randomize_arts on, which then teaches it nowhere else; else the nine hidden arts shuffled): the
// duel's own hidden-art records keep their keys (the reward, the usage flag, Dietrich's rows) and take the drawn art's content. Its
// duelist wears a pool character drawn for it (never the one in Dietrich's slot), takes a class of its vanilla tier that wields the
// art's weapon, and a weapon of that type at its vanilla weapon's band and upgrade level; its talk line names the drawn character.
// Person.bin's edit draws everything; Skill.bin's edit and the late edits of the duel maps and SubQuest.msbt apply it.
struct DuelDef {
    const char* pid;
    const char* map;
    const char* hidden;   // its hidden art, after SID_秘伝・
    uint8_t kind;
    const char* english;
};
const DuelDef kDuels[] = {
    {"PID_DB_01_\xe3\x83\x84\xe3\x83\xaf\xe3\x83\xa2\xe3\x83\x8e", "DB_01", "\xe8\xa1\x80\xe7\x89\x99", 2, "Hidden Soulrend"},   // ツワモノ 血牙
    {"PID_DB_02_\xe3\x83\x84\xe3\x83\xaf\xe3\x83\xa2\xe3\x83\x8e", "DB_02", "\xe7\x87\x95\xe8\x90\xbd\xe3\x81\xa8\xe3\x81\x97", 0, "Hidden Birdbane"},   // ツワモノ 燕落とし
    {"PID_DB_03_\xe3\x83\x84\xe3\x83\xaf\xe3\x83\xa2\xe3\x83\x8e", "DB_03", "\xe6\xb5\x81\xe6\xb0\xb4", 0, "Hidden Flowform"},   // ツワモノ 流水
    {"PID_DB_04_\xe3\x83\x84\xe3\x83\xaf\xe3\x83\xa2\xe3\x83\x8e", "DB_04", "\xe5\xb7\xa8\xe6\x92\x83\xe5\x89\xb2\xe3\x82\x8a", 0, "Hidden Giantsbane"},   // ツワモノ 巨撃割り
    {"PID_DB_05_\xe3\x83\x84\xe3\x83\xaf\xe3\x83\xa2\xe3\x83\x8e", "DB_05", "\xe4\xb8\x8d\xe5\x8b\x95\xe8\xb2\xab\xe6\xa7\x8d", 1, "Hidden Windpierce"},   // ツワモノ 不動貫槍
    {"PID_DB_06_\xe3\x83\x84\xe3\x83\xaf\xe3\x83\xa2\xe3\x83\x8e", "DB_06", "\xe5\xbf\x85\xe6\xae\xba\xe7\xa0\x95\xe3\x81\x8d", 0, "Hidden Twinblade"},   // ツワモノ 必殺砕き
    {"PID_DB_07_\xe3\x83\x84\xe3\x83\xaf\xe3\x83\xa2\xe3\x83\x8e", "DB_07", "\xe9\x81\xa0\xe9\x9b\xb7", 3, "Hidden Truesnipe"},   // ツワモノ 遠雷
    {"PID_DB_08_\xe3\x83\x84\xe3\x83\xaf\xe3\x83\xa2\xe3\x83\x8e", "DB_08", "\xe7\xa0\xb4\xe9\x82\xaa\xe9\x89\x84\xe6\x8b\xb3", 4, "Hidden Evilbreak"},   // ツワモノ 破邪鉄拳
    {"PID_DB_09_\xe3\x83\x84\xe3\x83\xaf\xe3\x83\xa2\xe3\x83\x8e", "DB_09", "\xe7\xb5\xb6\xe5\x88\x83", 0, "Hidden Bladerule"},   // ツワモノ 絶刃
};
constexpr size_t kDuelCount = std::size(kDuels);
constexpr const char* kHiddenPrefix = "SID_\xe7\xa7\x98\xe4\xbc\x9d\xe3\x83\xbb";   // 秘伝・
constexpr const char* kDuelEnemySuffix = "[\xe6\x95\xb5]";   // [敵]
// the arts that need a throwing weapon, and what makes a weapon one (Item.bin 所持スキル: lance, axe)
const char* const kThrowArts[] = {"\xe9\x9b\x86\xe4\xb8\xad\xe6\x8a\x95\xe6\x93\xb2", "\xe4\xba\x8c\xe9\x80\xa3\xe6\x8a\x95\xe6\x93\xb2", "\xe5\xa4\xa7\xe6\x8a\x95\xe6\x93\xb2", "\xe9\xa2\xa8\xe5\x88\x87\xe3\x82\x8a\xe3\x81\xae\xe6\xb0\xb7\xe6\xa7\x8d", "\xe6\x8a\x95\xe6\x92\x83", "\xe6\x8a\x95\xe3\x81\x92\xe9\xad\x94\xe6\x96\xa7", "\xe5\x89\x9b\xe8\x85\x95\xe6\x8a\x95\xe6\x93\xb2", "\xe3\x83\x80\xe3\x83\x96\xe3\x83\xab\xe3\x82\xa4\xe3\x83\xbc\xe3\x82\xb0\xe3\x83\xab", "\xe4\xb8\x8d\xe5\x8b\x95\xe8\xb2\xab\xe6\xa7\x8d"};   // 集中投擲 二連投擲 大投擲 風切りの氷槍 投撃 投げ魔斧 剛腕投擲 ダブルイーグル 不動貫槍
const std::pair<size_t, const char*> kThrowSkills[] = {{1, "SID_\xe6\x8a\x95\xe6\x93\xb2\xe6\xa7\x8d"}, {2, "SID_\xe6\x8a\x95\xe6\x93\xb2\xe6\x96\xa7"}};   // 投擲槍 投擲斧
constexpr const char* kDietrich = "Dit";
// with randomize_units off: no living look for the Underworld-only characters, no name for Katarina
const char* const kNoUnitsOut[] = {"Ara", "Ban", "Bre", "Coh", "Dra", "Hno", "Mhm", "Kat"};
constexpr uint8_t kDuelRank = 9;                   // A, in the art's weapon and the class's movement type
const size_t kMoveTypes[] = {8, 9, 10, 11};        // infantry, cavalry, armour, flying
constexpr size_t kInfantry = 8;
constexpr const char* kFieldNeedFlags = "\xe5\xbf\x85\xe8\xa6\x81\xe3\x83\x95\xe3\x83\xa9\xe3\x82\xb0";   // 必要フラグ
constexpr const char* kFieldTeach = "\xe4\xbc\x9d\xe6\x8e\x88\xe7\xb4\xa0\xe6\x9d\x90";   // 伝授素材
constexpr const char* kFieldCount = "\xe7\xb4\xa0\xe6\x9d\x90\xe6\x95\xb0";       // the second one: the teaching cost's count
constexpr const char* kFieldUpgrade = "\xe5\xbc\xb7\xe5\x8c\x96\xe3\x82\xb9\xe3\x82\xad\xe3\x83\xab";   // 強化スキル
constexpr const char* kFieldHave = "\xe6\x89\x80\xe6\x8c\x81\xe3\x82\xb9\xe3\x82\xad\xe3\x83\xab";   // 所持スキル
constexpr const char* kDuelFieldClass = "\xe5\x85\xb5\xe7\xa8\xae";   // 兵種
constexpr const char* kDuelFieldItems = "\xe5\x88\x9d\xe6\x9c\x9f\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0";   // 初期アイテム
constexpr uint32_t kSkillFieldsAt = 0x20;
// SubQuest.msbt: the ATR1 fields that name the duelist (byte offset; the name ID itself, or its MPID_ suffix)
// (each the offset of a string, "" for none: randomizer/duels.py SPEAKER_FIELD...). A named character's line names its speaker's record,
// whose look gives the portrait; the duelist's, a generic NPC's, a display name and a voice type: it is made a named line, its speaker
// its own record (wearing the drawn look), its name ID fields naming the drawn character
constexpr size_t kSpeakerField = 12, kDisplayField = 16, kVoiceTypeField = 20;
const size_t kNameIdFields[] = {61, 65};
constexpr const char* kNamePrefix = "CombatMania";
constexpr uint64_t kDuelSalt = 0x4455454C53ull;   // "DUELS"

// ---- the draws (randomizer/duels.py, step for step) ----------------------------------------------------------------------------------
uint64_t duel_rng(uint64_t seed, const std::string& key) { return seed ^ kDuelSalt ^ fnv1a64_str(key); }

// randomizer/duels.py pick_n(): n different items, drawn in order (Fisher-Yates from the first)
template <class T>
std::vector<T> duel_pick(uint64_t s, std::vector<T> p, size_t n) {
    for (size_t i = 0; i < n && i < p.size(); ++i) std::swap(p[i], p[i + static_cast<size_t>(splitmix64(s) % (p.size() - i))]);
    p.resize(std::min(n, p.size()));
    return p;
}

// randomizer/duels.py DuelArt: a catalogue art (art >= 0) or a hidden one (its kDuels index)
struct DuelArt {
    int art = -1, hidden = -1;
    std::string name() const {
        if (art < 0) return kDuels[hidden].hidden;
        std::string n, e;
        int k = 0;
        art_catalogue(static_cast<size_t>(art), &n, &k, &e);
        return n;
    }
    std::string sid() const { return (art < 0 ? std::string(kHiddenPrefix) : std::string("SID_")) + name(); }
    std::string enemy_sid() const { return art < 0 ? sid() + kDuelEnemySuffix : sid(); }
    size_t kind() const {
        if (art < 0) return kDuels[hidden].kind;
        std::string n, e;
        int k = 0;
        art_catalogue(static_cast<size_t>(art), &n, &k, &e);
        return static_cast<size_t>(k);
    }
    std::string english() const {
        if (art < 0) return kDuels[hidden].english;
        std::string n, e;
        int k = 0;
        art_catalogue(static_cast<size_t>(art), &n, &k, &e);
        return e;
    }
    bool throws() const {
        const std::string n = name();
        return std::any_of(std::begin(kThrowArts), std::end(kThrowArts), [&](const char* x) { return n == x; });
    }
};

// randomizer/duels.py draw_arts(): the art each duel teaches: from the catalogue then the hidden arts (arts_on), else the hidden arts
std::vector<DuelArt> draw_duel_arts(uint64_t seed, bool arts_on) {
    std::vector<DuelArt> pool;
    if (arts_on)
        for (size_t i = 0; i < art_catalogue_size(); ++i) pool.push_back({static_cast<int>(i), -1});
    for (size_t i = 0; i < kDuelCount; ++i) pool.push_back({-1, static_cast<int>(i)});
    return duel_pick(duel_rng(seed, "arts"), pool, kDuelCount);
}

std::vector<std::string> duel_avoid_arts(uint64_t seed) {
    std::vector<std::string> out;
    for (const DuelArt& a : draw_duel_arts(seed, true))
        if (a.art >= 0) out.push_back(a.sid());
    return out;
}

// A look a duelist wears (randomizer/duels.py Look)
struct DuelLook {
    std::string ident, mpid, aid, label;
    uint8_t gender = 0;
};

// randomizer/duels.py look_candidates(): the pool's characters in its order (the second Eshmel last), but the one in Dietrich's slot
// and, with units off, kNoUnitsOut
std::vector<DuelLook> duel_look_candidates(const std::vector<Character>& cs, const Character* kasumi, const std::string& dietrich,
                                           bool units) {
    std::vector<DuelLook> out;
    for (const char* ident : kPool) {
        const auto c = std::find_if(cs.begin(), cs.end(), [&](const Character& x) { return x.ident == ident; });
        if (c == cs.end() || c->ident == dietrich) continue;
        if (!units && std::any_of(std::begin(kNoUnitsOut), std::end(kNoUnitsOut), [&](const char* x) { return c->ident == x; })) continue;
        out.push_back({c->ident, c->mpid, c->aid, c->label(), c->gender});
    }
    if (kasumi && dietrich != kKasumiIdent) out.push_back({kasumi->ident, kasumi->mpid, kasumi->aid, kasumi->label(), kasumi->gender});
    return out;
}

// One duel's draw (randomizer/duels.py Duel)
struct DuelDraw {
    size_t index = 0;
    DuelArt art;
    DuelLook look;
    std::string job, old_weapon, weapon;
    std::vector<uint8_t> ranks;
};
std::vector<DuelDraw> g_duels;
bool g_duels_known = false;
std::unordered_map<std::string, size_t> g_thrown;   // the throwing weapons: key -> the type they throw as (randomizer/duels.py throwing)

void read_duel_items(const uint8_t* d, size_t n) {
    Bin b;
    Table t;
    uint32_t f = 0;
    g_thrown.clear();
    if (!b.open(d, n) || !find_table(b, kTableItem, &t) || !find_field(b, t, kFieldHave, 16, &f)) return;
    for (uint32_t i = 0; i < t.count; ++i) {
        const char* key = b.string(t.rec(i) + 8);
        if (!key) continue;
        for (const std::string& s : str_array(b, t.rec(i) + f))
            for (const auto& [kind, skill] : kThrowSkills)
                if (s == skill) g_thrown[key] = kind;
    }
}

// randomizer/duels.py upgrade_level(): a forged copy's level (IID_ショートスピア＋３: 3), 0 for a plain weapon
int duel_upgrade_level(const std::string& key) {
    const std::string mark = "\xef\xbc\x8b";   // ＋
    const size_t at = key.rfind(mark);
    if (at == std::string::npos) return 0;
    const std::string d = key.substr(at + mark.size());
    if (d.size() != 3 || uint8_t(d[0]) != 0xEF || uint8_t(d[1]) != 0xBC || uint8_t(d[2]) < 0x90 || uint8_t(d[2]) > 0x99) return 0;
    return uint8_t(d[2]) - 0x90;
}

// randomizer/duels.py duel_ranks(): the class's least ranks, kDuelRank in `kind` and in its movement type (else infantry)
std::vector<uint8_t> duel_ranks(const std::string& job, size_t kind) {
    std::vector<uint8_t> r = class_least(job);
    if (r.empty()) return r;
    r[kind] = kDuelRank;
    size_t move = kInfantry;
    for (size_t i : kMoveTypes)
        if (r[i]) {
            move = i;
            break;
        }
    r[move] = kDuelRank;
    return r;
}

std::string duel_log_line(const DuelDraw& d) {
    return std::string(kDuels[d.index].map) + ": " + d.look.label + ", " + class_name(d.job) + ", " + d.weapon + ", " + d.art.english() +
           " (was " + kDuels[d.index].english + ")";
}

// ---- Person.bin ----------------------------------------------------------------------------------------------------------------------
// randomizer/duels.py plan() and apply_person(): the draws (from the vanilla file: the characters' own looks, the duelists' classes and
// weapons) and each duelist's look, name, sex, class, ranks and weapon
std::vector<uint8_t> apply_person_duels(const std::vector<uint8_t>& d, const Bin& vb, const PersonTable& vt, bool* changed) {
    *changed = false;
    g_duels.clear(), g_duels_known = false;
    Bin b;
    PersonTable t;
    std::string why;
    uint32_t f_class = 0, f_items = 0, vf_class = 0, vf_items = 0, rank[13] = {};
    const char* const ranks[] = {"\xe5\x89\xa3", "\xe6\xa7\x8d", "\xe6\x96\xa7", "\xe5\xbc\x93", "\xe6\xa0\xbc\xe9\x97\x98", "\xe9\xbb\x92\xe9\xad\x94", "\xe7\x99\xbd\xe9\xad\x94", "\xe7\x89\xb9\xe6\xae\x8a", "\xe6\xad\xa9\xe5\x85\xb5", "\xe9\xa8\x8e\xe9\xa6\xac", "\xe9\x87\x8d\xe8\xa3\x85", "\xe9\xa3\x9b\xe8\xa1\x8c", "\xe6\x8c\x87\xe6\x8f\xae"};   // 剣 槍 斧 弓 格闘 黒魔 白魔 特殊 歩兵 騎馬 重装 飛行 指揮
    if (!b.open(d.data(), d.size()) || !find_person(b, &t, &why) || !find_field(b, t, kDuelFieldClass, 16, &f_class) ||
        !find_field(b, t, kDuelFieldItems, 16, &f_items) || !find_field(vb, vt, kDuelFieldClass, 16, &vf_class) ||
        !find_field(vb, vt, kDuelFieldItems, 16, &vf_items) || !duel_classes_known()) {
        NXLOG_W(kTag, "randomizer: Person.bin: no duelist fields, or Job.bin and Item.bin were not read: the duels are left as they are");
        return d;
    }
    for (size_t i = 0; i < std::size(ranks); ++i)
        if (!find_typed_field(b, t, ranks[i], "u8", &rank[i])) return d;
    const uint64_t seed = g_set.seed;
    // the character in Dietrich's slot (randomizer/duels.py dietrich_slot): who wears his look's replacement
    const std::vector<Character> cs = characters(vb, vt);
    Character kasumi;
    kasumi.ident = kKasumiIdent, kasumi.mpid = g_kasumi.mpid(), kasumi.aid = kKasumiAid, kasumi.gender = g_kasumi.gender();
    kasumi.kasumi = true;
    std::string dietrich = kDietrich;
    if (g_set.on) {
        const auto dit = std::find_if(cs.begin(), cs.end(), [](const Character& c) { return c.ident == kDietrich; });
        const auto sw = dit == cs.end() ? g_swaps.end() : g_swaps.find(dit->aid);
        if (sw != g_swaps.end()) {
            if (sw->second == kKasumiAid) dietrich = kKasumiIdent;
            for (const Character& c : cs)
                if (c.aid == sw->second) dietrich = c.ident;
        }
    }
    const std::vector<DuelLook> looks =
        duel_pick(duel_rng(seed, "looks"), duel_look_candidates(cs, g_set.eshmel ? &kasumi : nullptr, dietrich, g_set.on), kDuelCount);
    const std::vector<DuelArt> arts = draw_duel_arts(seed, g_set.arts != 0);
    std::unordered_map<std::string, uint64_t> vrecs, recs;
    for (uint32_t i = 0; i < vt.count; ++i)
        if (const char* k = vb.string(vt.rec(i) + 8)) vrecs[k] = vt.rec(i);
    for (uint32_t i = 0; i < t.count; ++i)
        if (const char* k = b.string(t.rec(i) + 8)) recs[k] = t.rec(i);
    if (looks.size() < kDuelCount) return d;
    for (size_t i = 0; i < kDuelCount; ++i) {
        const auto v = vrecs.find(kDuels[i].pid);
        if (v == vrecs.end() || !recs.count(kDuels[i].pid)) {
            NXLOG_W(kTag, "randomizer: Person.bin: no duelist %s: the duels are left as they are", kDuels[i].pid);
            return d;
        }
        DuelDraw x;
        x.index = i, x.art = arts[i], x.look = looks[i];
        const std::string old = vb.string(v->second + vf_class) ? vb.string(v->second + vf_class) : "";
        const std::vector<std::string> cands = duel_classes(job_tier(old), x.art.kind(), x.look.gender == 2);
        if (cands.empty()) return d;
        uint64_t s = duel_rng(seed, std::string("class|") + kDuels[i].pid);
        x.job = cands[static_cast<size_t>(splitmix64(s) % cands.size())];
        x.ranks = duel_ranks(x.job, x.art.kind());
        x.old_weapon = first_class_weapon(str_array(vb, v->second + vf_items));
        uint64_t w = duel_rng(seed, std::string("weapon|") + kDuels[i].pid);
        x.weapon = duel_weapon(w, x.art.kind(), g_thrown, x.art.throws(), weapon_band(x.old_weapon), duel_upgrade_level(x.old_weapon),
                               x.ranks);
        if (x.old_weapon.empty() || x.weapon.empty() || x.ranks.empty()) return d;
        g_duels.push_back(std::move(x));
    }
    Grow e(d.data(), d.size());
    std::vector<std::pair<uint64_t, std::vector<std::string>>> arrays;
    for (const DuelDraw& x : g_duels) {
        const uint64_t rec = recs[kDuels[x.index].pid];
        e.set_ptr(rec + t.f_name, x.look.mpid);
        e.set_ptr(rec + t.f_aid, x.look.aid);
        e.data()[rec + t.f_gender] = x.look.gender;
        e.set_ptr(rec + f_class, x.job);
        for (size_t i = 0; i < std::size(ranks); ++i) e.data()[rec + rank[i]] = x.ranks[i];
        std::vector<std::string> items = str_array(b, rec + f_items);
        for (std::string& k : items)
            if (k == x.old_weapon) k = x.weapon;
        arrays.push_back({rec + f_items, items});
    }
    write_arrays(e, b.data_size(), arrays);
    const std::vector<uint8_t> out = e.build();
    g_duels_known = true;
    NXLOG_I(kTag, "randomizer: duels: seed %" PRIu64 ": %zu duels, arts %s", seed, g_duels.size(),
            g_set.arts ? "from every combat art" : "shuffled among the hidden arts");
    for (const DuelDraw& x : g_duels) NXLOG_I(kTag, "randomizer: duels:   %s", duel_log_line(x).c_str());
    NXLOG_I(kTag, "randomizer: Person.bin: duels: %zu duelists (fnv1a64 %016" PRIx64 ")", g_duels.size(), fnv1a64(out));
    *changed = true;
    return out;
}

// ---- Skill.bin -----------------------------------------------------------------------------------------------------------------------
// a field by name, the nth so named (randomizer/duels.py _field_at)
bool duel_field_at(const Bin& b, const Table& t, const char* name, int nth, uint32_t* off, uint32_t* size) {
    for (uint32_t i = 0; i < t.nfields; ++i) {
        const uint64_t f = t.schema + 0x20ull * i;
        const char* n = b.string(f);
        if (!n || std::strcmp(n, name) != 0 || nth-- > 0) continue;
        *size = b.u32(f + 24), *off = b.u32(f + 28);
        return *off + *size <= t.rec_size;
    }
    return false;
}

// randomizer/duels.py apply_skill(): each duel's hidden-art records (player, ＋, enemy copy) hold the drawn art's content; their keys,
// usage flag and teaching cost stay (and the upgrade link when the drawn art has one). Every copy reads the file as it came.
void edit_skill_duels(const NxModFile* file, void*) {
    if (!g_duels_known) {
        NXLOG_W(kTag, "randomizer: %s: Person.bin was not edited first: the duels' arts are left as they are", file->path);
        return;
    }
    Bin b;
    Table t;
    std::pair<uint32_t, uint32_t> keep[3], up;
    if (!b.open(file->data, file->size) || !find_table(b, kTableSkill, &t) ||
        !duel_field_at(b, t, kFieldNeedFlags, 0, &keep[0].first, &keep[0].second) ||
        !duel_field_at(b, t, kFieldTeach, 0, &keep[1].first, &keep[1].second) ||
        !duel_field_at(b, t, kFieldCount, 1, &keep[2].first, &keep[2].second) ||
        !duel_field_at(b, t, kFieldUpgrade, 0, &up.first, &up.second)) {
        NXLOG_W(kTag, "randomizer: Skill.bin: not the skill table the randomizer knows: the duels' arts are left as they are");
        return;
    }
    std::unordered_map<std::string, uint64_t> recs;
    for (uint32_t i = 0; i < t.count; ++i)
        if (const char* k = b.string(t.rec(i) + 8)) recs[k] = t.rec(i);
    Grow e(file->data, file->size);
    std::vector<std::pair<uint64_t, uint64_t>> copies;
    std::vector<uint64_t> clears;
    size_t n = 0;
    auto copy = [&](uint64_t dst, uint64_t src, const std::vector<std::pair<uint32_t, uint32_t>>& kept) {
        std::memcpy(e.data().data() + dst + kSkillFieldsAt, file->data + kHeader + src + kSkillFieldsAt, t.rec_size - kSkillFieldsAt);
        for (const auto& [o, size] : kept) std::memcpy(e.data().data() + dst + o, file->data + kHeader + dst + o, size);
        for (uint32_t o = kSkillFieldsAt; o < t.rec_size; o += 8) {
            const bool in = std::any_of(kept.begin(), kept.end(), [&](const auto& k) { return k.first <= o && o < k.first + k.second; });
            const uint64_t s = in ? dst : src;
            if (b.is_ptr(s + o)) copies.push_back({dst + o, s + o});
            else if (b.is_ptr(dst + o)) clears.push_back(dst + o);
        }
        ++n;
    };
    const std::vector<std::pair<uint32_t, uint32_t>> base(std::begin(keep), std::end(keep));
    for (const DuelDraw& x : g_duels) {
        const std::string own = std::string(kHiddenPrefix) + kDuels[x.index].hidden;
        if (x.art.sid() == own) continue;
        const auto src = recs.find(x.art.sid()), dst = recs.find(own), en = recs.find(own + kDuelEnemySuffix),
                   esrc = recs.find(x.art.enemy_sid());
        if (src == recs.end() || dst == recs.end() || en == recs.end() || esrc == recs.end()) {
            NXLOG_W(kTag, "randomizer: Skill.bin: no %s or %s: that duel's art is left as it is", x.art.sid().c_str(), own.c_str());
            continue;
        }
        const char* plus = b.string(src->second + up.first);
        std::vector<std::pair<uint32_t, uint32_t>> kept = base;
        if (plus) kept.push_back(up);
        copy(dst->second, src->second, kept);
        if (plus) {
            const char* own_plus = b.string(dst->second + up.first);
            const auto pd = own_plus ? recs.find(own_plus) : recs.end(), ps = recs.find(plus);
            if (pd != recs.end() && ps != recs.end()) copy(pd->second, ps->second, base);
        }
        copy(en->second, esrc->second, {});
    }
    e.copy_ptrs(copies);
    for (uint64_t at : clears) e.clear_ptr(at);
    const std::vector<uint8_t> out = n ? e.build() : std::vector<uint8_t>(file->data, file->data + file->size);
    NXLOG_I(kTag, "randomizer: Skill.bin: duels: %zu hidden-art records teach their duel's art (fnv1a64 %016" PRIx64 ")", n, fnv1a64(out));
    if (n) file->replace(file, out.data(), out.size());
}

// ---- Dispos/DB_0N.bin ----------------------------------------------------------------------------------------------------------------
bool match_duel_map(const std::string& key) {
    for (const DuelDef& x : kDuels) {
        std::string k = std::string("/gamedata/dispos/") + x.map + ".bin";
        for (char& c : k) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
        if (key == k) return true;
    }
    return false;
}

// randomizer/duels.py apply_dispos(): a duel map with its duelist's weapon. A late edit, after Person.bin (the draws)
void edit_duel_map(const NxModFile* file, void*) {
    std::string path = file->path ? file->path : "";
    if (!path.empty() && path[0] == '/') path.erase(0, 1);
    if (!g_duels_known) {
        NXLOG_W(kTag, "randomizer: %s: Person.bin was not edited first: the duelist's weapon is left as it is", path.c_str());
        return;
    }
    const std::string name = path.substr(path.rfind('/') + 1);
    const auto x =
        std::find_if(g_duels.begin(), g_duels.end(), [&](const DuelDraw& d) { return name == std::string(kDuels[d.index].map) + ".bin"; });
    Bin b;
    GroupTable t;
    uint32_t f_person = 0, f_items[5] = {};
    if (x == g_duels.end() || !b.open(file->data, file->size)) return;
    bool known = find_any_table(b, kTablePlace, &t) && find_field(b, t, kTablePerson, 16, &f_person);
    for (size_t k = 0; known && k < 5; ++k) known = find_field(b, t, kFieldCarry[k], 16, &f_items[k]);
    if (!known) {
        NXLOG_W(kTag, "randomizer: %s: not the placement table the randomizer knows: the duelist's weapon is left as it is", path.c_str());
        return;
    }
    Grow e(file->data, file->size);
    size_t n = 0;
    for (const uint64_t rec : t.records()) {
        const char* pid = b.string(rec + f_person);
        if (!pid || std::strcmp(pid, kDuels[x->index].pid) != 0) continue;
        for (uint32_t o : f_items) {
            const char* k = b.string(rec + o);
            if (k && x->old_weapon == k) e.set_ptr(rec + o, x->weapon), ++n;
        }
    }
    if (!n) return;
    const std::vector<uint8_t> out = e.build();
    const std::string rel = path.rfind("GameData/", 0) == 0 ? path.substr(9) : path;
    NXLOG_I(kTag, "randomizer: %s: duels: the duelist's weapon (fnv1a64 %016" PRIx64 ")", rel.c_str(), fnv1a64(out));
    file->replace(file, out.data(), out.size());
}

// ---- Msg/<language>/SubQuest.msbt ----------------------------------------------------------------------------------------------------
// randomizer/duels.py apply_msbt(): each duelist's line (kDisplayField naming CombatMania0N) names duelist N's record as its speaker, with
// no display name or voice type, and its name ID fields (MPID_CombatMania0N) duel N's look; a string is one the attribute area has (its
// first), else one appended; ATR1 grows. Empty when nothing changes or the file is not laid out as expected.
std::vector<uint8_t> rename_duelists(const std::vector<uint8_t>& d, int* changed) {
    *changed = 0;
    auto rd32 = [&](size_t at) {
        uint32_t v = 0;
        if (at + 4 <= d.size()) std::memcpy(&v, d.data() + at, 4);
        return v;
    };
    if (d.size() < 0x20 || std::memcmp(d.data(), "MsgStdBn", 8) != 0 || d[8] != 0xFF || d[9] != 0xFE || d[0xC] != 0) return damaged("not laid out as a message file");
    const uint16_t nsec = static_cast<uint16_t>(d[0xE] | d[0xF] << 8);
    size_t p = 0x20, at = 0, size = 0;
    bool found = false;
    for (uint16_t i = 0; i < nsec; ++i) {
        if (p + 16 > d.size()) return damaged("not laid out as a message file");
        const uint32_t sz = rd32(p + 4);
        if (std::memcmp(d.data() + p, "ATR1", 4) == 0) at = p, size = sz, found = true;
        p = (p + 16 + sz + 15) & ~size_t(15);
    }
    if (!found || at + 16 + size > d.size()) return damaged("not laid out as a message file");
    std::vector<uint8_t> area(d.begin() + static_cast<std::ptrdiff_t>(at + 16), d.begin() + static_cast<std::ptrdiff_t>(at + 16 + size));
    if (area.size() < 8) return damaged("not laid out as a message file");
    uint32_t count = 0, rec = 0;
    std::memcpy(&count, area.data(), 4), std::memcpy(&rec, area.data() + 4, 4);
    const size_t recs_end = 8 + size_t(count) * rec;
    if (rec < 65 + 4 || recs_end > area.size()) return damaged("not laid out as a message file");
    std::map<std::string, size_t> starts;
    for (size_t i = recs_end; i < area.size();) {
        const auto z = std::find(area.begin() + static_cast<std::ptrdiff_t>(i), area.end(), 0);
        if (z == area.end()) return damaged("not laid out as a message file");
        starts.emplace(std::string(reinterpret_cast<const char*>(area.data() + i), static_cast<size_t>(z - area.begin()) - i), i);
        i = static_cast<size_t>(z - area.begin()) + 1;
    }
    auto text = [&](size_t f, std::string* out) {
        uint32_t v = 0;
        std::memcpy(&v, area.data() + f, 4);
        if (!(recs_end <= v && v < area.size()) || (v > recs_end && area[v - 1] != 0)) return false;
        const auto z = std::find(area.begin() + v, area.end(), 0);
        out->assign(reinterpret_cast<const char*>(area.data() + v), static_cast<size_t>(z - area.begin()) - v);
        return true;
    };
    auto put = [&](size_t f, const std::string& now) {
        auto s = starts.find(now);
        if (s == starts.end()) {
            s = starts.emplace(now, area.size()).first;
            area.insert(area.end(), now.begin(), now.end());
            area.push_back(0);
        }
        const uint32_t nv = static_cast<uint32_t>(s->second);
        std::memcpy(area.data() + f, &nv, 4);
    };
    for (uint32_t k = 0; k < count; ++k) {
        const size_t base = 8 + size_t(k) * rec;
        std::string shown;
        if (!text(base + kDisplayField, &shown)) continue;
        size_t i = 0;
        char name[32] = {};
        for (; i < g_duels.size(); ++i) {
            std::snprintf(name, sizeof(name), "%s%02zu", kNamePrefix, i + 1);
            if (shown == name) break;
        }
        if (i == g_duels.size()) continue;
        put(base + kSpeakerField, std::string(kDuels[g_duels[i].index].pid).substr(4));
        put(base + kDisplayField, "");
        put(base + kVoiceTypeField, "");
        for (const size_t o : kNameIdFields) {
            std::string now;
            if (text(base + o, &now) && now == std::string("MPID_") + name) put(base + o, g_duels[i].look.mpid);
        }
        ++*changed;
    }
    if (!*changed) return {};
    std::vector<uint8_t> out(d.begin(), d.begin() + static_cast<std::ptrdiff_t>(at + 16));
    const uint32_t asz = static_cast<uint32_t>(area.size());
    std::memcpy(out.data() + at + 4, &asz, 4);
    out.insert(out.end(), area.begin(), area.end());
    while (out.size() % 16) out.push_back(0xAB);
    out.insert(out.end(), d.begin() + static_cast<std::ptrdiff_t>(std::min(d.size(), (at + 16 + size + 15) & ~size_t(15))), d.end());
    const uint32_t total = static_cast<uint32_t>(out.size());
    std::memcpy(out.data() + 0x12, &total, 4);
    return out;
}

// "/msg/<language>/subquest.msbt.zst"
bool match_duel_msg(const std::string& key) {
    const std::string tail = "/subquest.msbt.zst";
    return key.rfind("/msg/", 0) == 0 && key.size() > tail.size() + 5 && key.compare(key.size() - tail.size(), tail.size(), tail) == 0 &&
           key.find('/', 5) == key.size() - tail.size();
}

void edit_duel_msg(const NxModFile* file, void*) {
    std::string path = file->path ? file->path : "";
    if (!path.empty() && path[0] == '/') path.erase(0, 1);
    if (!g_duels_known) {
        NXLOG_W(kTag, "randomizer: %s: Person.bin was not edited first: the duelists' names are left as they are", path.c_str());
        return;
    }
    const unsigned long long size = ZSTD_getFrameContentSize(file->data, static_cast<size_t>(file->size));
    if (size == ZSTD_CONTENTSIZE_ERROR || size == ZSTD_CONTENTSIZE_UNKNOWN || size > (64ull << 20)) {
        g_damage = "not a zstd frame with its size";
        return;
    }
    std::vector<uint8_t> msbt(static_cast<size_t>(size));
    const size_t got = ZSTD_decompress(msbt.data(), msbt.size(), file->data, static_cast<size_t>(file->size));
    if (ZSTD_isError(got) || got != size) {
        g_damage = "does not decompress";
        return;
    }
    int changed = 0;
    const std::vector<uint8_t> out = rename_duelists(msbt, &changed);
    NXLOG_I(kTag, "randomizer: %s: duels: %d lines name the drawn duelist", path.c_str(), changed);
    if (out.empty()) return;
    std::vector<uint8_t> comp(ZSTD_compressBound(out.size()));
    const size_t csize = ZSTD_compress(comp.data(), comp.size(), out.data(), out.size(), 3);
    if (ZSTD_isError(csize)) {
        NXLOG_W(kTag, "randomizer: %s: does not compress again: left as it is", path.c_str());
        return;
    }
    file->replace(file, comp.data(), csize);
}

}  // namespace nxrt::games::ObeliskChamber::randomizer
