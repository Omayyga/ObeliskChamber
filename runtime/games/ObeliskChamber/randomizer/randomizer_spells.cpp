// SPDX-License-Identifier: GPL-3.0-or-later
// Spells ([fefw] randomize_spells, randomize_spell_uses): Growth.bin, Person.bin, Item.bin, Dispos/*.bin. randomizer/spells.py in Python.
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

// Spells ([fefw] randomize_spells = off / shuffle / full, randomize_spell_uses; randomizer/spells.py, which says how and why). Every
// spell list (Growth.bin 技能習得) is drawn again; pool characters with none get one; forced and excluded magic, bosses' map
// inventories and the tomes are drawn again; the cast limits (Item.bin 耐久) too, when randomize_spell_uses is on.
// Spells (randomizer/spells.py SPELLS, VARIANTS, PERSONAL): (name after SID_/IID_, type, tier, English name), in its order
struct SpellDef {
    const char* name;
    uint8_t type, tier;
    const char* english;
};
const SpellDef kSpells[] = {
    {"\xe3\x82\xa6\xe3\x82\xa3\xe3\x83\xb3\xe3\x83\x89", 5, 0, "Wind"},   // ウィンド
    {"\xe3\x83\x95\xe3\x82\xa1\xe3\x82\xa4\xe3\x82\xa2\xe3\x83\xbc", 5, 0, "Fire"},   // ファイアー
    {"\xe3\x82\xb5\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xbc", 5, 0, "Thunder"},   // サンダー
    {"\xe3\x83\x96\xe3\x83\xaa\xe3\x82\xb6\xe3\x83\xbc", 5, 0, "Blizzard"},   // ブリザー
    {"\xe3\x83\x89\xe3\x83\xbc\xe3\x83\xa9\xe2\x96\xb3", 5, 0, "Miasma"},   // ドーラ△
    {"\xe3\x82\xb9\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\xa0""B", 5, 0, "Mire"},   // スライムB
    {"\xe3\x82\xb7\xe3\x82\xa7\xe3\x82\xa4\xe3\x83\x90\xe3\x83\xbc", 5, 1, "Cutting Gale"},   // シェイバー
    {"\xe3\x83\x9c\xe3\x83\xab\xe3\x82\xac\xe3\x83\x8e\xe3\x83\xb3", 5, 1, "Bolganone"},   // ボルガノン
    {"\xe3\x82\xa2\xe3\x82\xa4\xe3\x82\xb9\xe3\x83\x96\xe3\x83\xac\xe3\x83\xbc\xe3\x83\x89", 5, 1, "Ice Blade"},   // アイスブレード
    {"\xe3\x83\x88\xe3\x83\xad\xe3\x83\xb3", 5, 1, "Thoron"},   // トロン
    {"\xe3\x82\xa2\xe3\x83\xad\xe3\x83\xbc", 5, 1, "Sagittae"},   // アロー
    {"\xe3\x82\xa8\xe3\x82\xaf\xe3\x82\xb9\xe3\x82\xab\xe3\x83\xaa\xe3\x83\x90\xe3\x83\xbc", 5, 1, "Excalibur"},   // エクスカリバー
    {"\xe3\x82\xb5\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xbc\xe3\x82\xb9\xe3\x83\x88\xe3\x83\xbc\xe3\x83\xa0", 5, 1, "Bolting"},   // サンダーストーム
    {"\xe3\x82\xa6\xe3\x82\xa9\xe3\x83\xbc\xe3\x83\xa0Z", 5, 1, "Swarm"},   // ウォームZ
    {"\xe3\x83\x90\xe3\x83\xb3\xe3\x82\xb7\xe3\x83\xbc\xce\x98", 5, 1, "Banshee"},   // バンシーΘ
    {"\xe3\x83\x87\xe3\x82\xb9\xce\x93", 5, 1, "Death"},   // デスΓ
    {"\xe3\x83\xab\xe3\x83\x8a\xce\x9b", 5, 1, "Luna"},   // ルナΛ
    {"\xe3\x83\x80\xe3\x83\xbc\xe3\x82\xaf\xe3\x82\xb9\xe3\x83\x91\xe3\x82\xa4\xe3\x82\xaf\xce\xa4", 5, 1, "Dark Spikes"},   // ダークスパイクΤ
    {"\xe5\xbd\xb7\xe5\xbe\xa8\xe3\x81\x88\xe3\x82\x8b\xe5\xa3\x81", 5, 1, "Wandering Wall"},   // 彷徨える壁
    {"\xe3\x82\xa2\xe3\x82\xb0\xe3\x83\x8d\xe3\x82\xa2\xe3\x81\xae\xe7\x9f\xa2", 5, 1, "Agnea's Arrow"},   // アグネアの矢
    {"\xe3\x83\x95\xe3\x82\xa3\xe3\x83\xb3\xe3\x83\x96\xe3\x83\xab\xe3\x81\xae\xe5\xa4\x9c", 5, 1, "Fimbulvetr"},   // フィンブルの夜
    {"\xe7\xa1\x9d\xe5\xad\x90\xe3\x81\xae\xe8\xbb\x8a\xe8\xbc\xaa", 5, 1, "Glass Wheel"},   // 硝子の車輪
    {"\xe5\xa4\xa7\xe5\x9c\xb0\xe3\x81\xae\xe9\xa1\x8e", 5, 1, "Earth's Jaws"},   // 大地の顎
    {"\xe8\xa3\x81\xe3\x81\x8d\xe3\x81\xae\xe5\x89\xa3", 5, 1, "Sword of Judgment"},   // 裁きの剣
    {"\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\x96", 6, 0, "Heal"},   // ライブ
    {"\xe3\x83\xa9\xe3\x82\xa4\xe3\x82\xa2", 6, 0, "Laia"},   // ライア
    {"\xe3\x83\xaa\xe3\x82\xb6\xe3\x82\xa4\xe3\x82\xa2", 6, 0, "Nosferatu"},   // リザイア
    {"\xe3\x83\x88\xe3\x83\xbc\xe3\x83\x81", 6, 0, "Torch"},   // トーチ
    {"\xe3\x83\xac\xe3\x82\xb9\xe3\x83\x88", 6, 0, "Restore"},   // レスト
    {"\xe3\x82\xa8\xe3\x83\xb3\xe3\x82\xb8\xe3\x82\xa7\xe3\x83\xab", 6, 1, "Seraphim"},   // エンジェル
    {"\xe3\x83\xaa\xe3\x82\xab\xe3\x83\x90\xe3\x83\xbc", 6, 1, "Recover"},   // リカバー
    {"\xe3\x83\xaa\xe3\x83\x96\xe3\x83\xad\xe3\x83\xbc", 6, 1, "Physic"},   // リブロー
    {"\xe3\x83\xaa\xe3\x82\xb8\xe3\x82\xa7\xe3\x82\xa4\xe3\x82\xa2", 6, 1, "Regenera"},   // リジェイア
    {"\xe3\x82\xa8\xe3\x83\x9e\xe3\x83\xbc\xe3\x82\xb8\xe3\x82\xb9", 6, 1, "Emergis"},   // エマージス
    {"\xe3\x82\xb5\xe3\x82\xa4\xe3\x83\xac\xe3\x82\xb9", 6, 1, "Silence"},   // サイレス
    {"\xe3\x83\x95\xe3\x83\xaa\xe3\x83\xbc\xe3\x82\xba", 6, 1, "Freeze"},   // フリーズ
    {"\xe3\x83\xac\xe3\x82\xb9\xe3\x82\xad\xe3\x82\xa2", 6, 1, "Resquia"},   // レスキア
    {"\xe3\x83\x90\xe3\x82\xb5\xe3\x83\xbc\xe3\x82\xaf", 6, 1, "Berserk"},   // バサーク
    {"\xe3\x83\x90\xe3\x83\xaa\xe3\x82\xa2\xe3\x83\xbc", 6, 1, "Barrier"},   // バリアー
    {"\xe3\x83\x9e\xe3\x82\xb8\xe3\x83\x83\xe3\x82\xaf\xe3\x82\xb7\xe3\x83\xbc\xe3\x83\xab\xe3\x83\x89", 6, 1, "Ward"},   // マジックシールド
    {"\xe3\x83\xaa\xe3\x82\xb6\xe3\x83\xbc\xe3\x83\x96", 6, 1, "Fortify"},   // リザーブ
    {"\xe3\x83\xac\xe3\x82\xb9\xe3\x82\xad\xe3\x83\xa5\xe3\x83\xbc", 6, 1, "Rescue"},   // レスキュー
    {"\xe3\x83\xaf\xe3\x83\xbc\xe3\x83\x97", 6, 1, "Warp"},   // ワープ
    {"\xe3\x82\xaa\xe3\x83\xbc\xe3\x83\xa9", 6, 1, "Aura"},   // オーラ
    {"\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\x88", 6, 1, "Starlight"},   // スターライト
    {"\xe3\x82\xbf\xe3\x83\x8a\xe3\x83\x88\xe3\x82\xb9", 6, 1, "Thanatos"},   // タナトス
};
struct SpellCopy {
    const char* name;
    const char* base;
};
const SpellCopy kSpellVariants[] = {
    {"\xe3\x82\xa6\xe3\x82\xa9\xe3\x83\xbc\xe3\x83\xa0Z_\xe6\x95\xb5", "\xe3\x82\xa6\xe3\x82\xa9\xe3\x83\xbc\xe3\x83\xa0Z"},   // ウォームZ_敵
    {"\xe3\x83\x90\xe3\x83\xb3\xe3\x82\xb7\xe3\x83\xbc\xce\x98_\xe6\x95\xb5", "\xe3\x83\x90\xe3\x83\xb3\xe3\x82\xb7\xe3\x83\xbc\xce\x98"},   // バンシーΘ_敵
    {"\xe3\x83\x90\xe3\x83\xb3\xe3\x82\xb7\xe3\x83\xbc\xce\x98_\xef\xbc\x92\xe9\x83\xa8", "\xe3\x83\x90\xe3\x83\xb3\xe3\x82\xb7\xe3\x83\xbc\xce\x98"},   // バンシーΘ_２部
    {"\xe3\x83\x87\xe3\x82\xb9\xce\x93_SC15_09", "\xe3\x83\x87\xe3\x82\xb9\xce\x93"},   // デスΓ_SC15_09
    {"\xe3\x83\x87\xe3\x82\xb9\xce\x93_SC17_13", "\xe3\x83\x87\xe3\x82\xb9\xce\x93"},   // デスΓ_SC17_13
};
const SpellCopy kSpellPersonal[] = {
    {"\xe5\xbd\xb7\xe5\xbe\xa8\xe3\x81\x88\xe3\x82\x8b\xe5\xa3\x81[\xe3\x82\xa2\xe3\x83\x8a\xe3\x83\x88\xe3\x83\xaa\xe3\x82\xa2]", "\xe5\xbd\xb7\xe5\xbe\xa8\xe3\x81\x88\xe3\x82\x8b\xe5\xa3\x81"},   // 彷徨える壁[アナトリア]
};
constexpr const char* kSpellWall = "\xe5\xbd\xb7\xe5\xbe\xa8\xe3\x81\x88\xe3\x82\x8b\xe5\xa3\x81";   // 彷徨える壁
constexpr const char* kSpellKeptCarried = "\xe3\x82\xbf\xe3\x83\x8a\xe3\x83\x88\xe3\x82\xb9";   // タナトス
constexpr const char* kSpellNoWallList = "LID_\xe3\x82\xb3\xe3\x82\xa6\xe3\x82\xab";   // LID_コウカ
const char* const kSpellTomes[] = {"IID_\xe3\x82\xa2\xe3\x82\xb0\xe3\x83\x8d\xe3\x82\xa2\xe3\x81\xae\xe6\x9b\xb8", "IID_\xe3\x83\x95\xe3\x82\xa3\xe3\x83\xb3\xe3\x83\x96\xe3\x83\xab\xe3\x81\xae\xe6\x9b\xb8"};   // IID_アグネアの書 IID_フィンブルの書
const char* const kSpellNewIdents[] = {"Sot", "Fot", "Juf", "Dag", "Lyr", "Ish", "Mna", "Sol", "Cas", "Nom", "Lon", "Cir", "Che", "Shi", "Hyo", "Gan", "Gil", "Zen", "Znz", "Kar", "Bou", "Day", "Baa", "Bjo", "Bol", "Lec", "Ma\xef\xbd\x84", "Ara", "Hno", "Lin", "Ban", "Bre", "Qui", "Dra", "Coh", "Mhm", "Ver", "Gab", "Orp", "Kat", "Han"};
constexpr const char* kSpellNewPrefix = "LID_\xe9\xad\x94\xe6\xb3\x95_";   // LID_魔法_
constexpr const char* kSpellEnemySuffix = "_\xe6\x95\xb5";   // _敵
constexpr const char* kListGeneric = "LID_\xe6\xb1\x8e\xe7\x94\xa8";   // LID_汎用
constexpr const char* kListNone = "LID_\xe7\x84\xa1\xe3\x81\x97";   // LID_無し
constexpr const char* kFieldLevel = "\xe3\x83\xac\xe3\x83\x99\xe3\x83\xab";   // レベル
constexpr const char* kFieldKind = "\xe6\x8a\x80\xe8\x83\xbd\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\x97";   // 技能タイプ
constexpr const char* kFieldRank = "\xe6\x8a\x80\xe8\x83\xbd\xe3\x83\xac\xe3\x83\x99\xe3\x83\xab";   // 技能レベル
constexpr const char* kFieldExcludeMagic = "\xe9\x99\xa4\xe5\xa4\x96\xe9\xad\x94\xe6\xb3\x95";   // 除外魔法
constexpr const char* kFieldUses = "\xe8\x80\x90\xe4\xb9\x85";   // 耐久
constexpr const char* kFieldGrant = "\xe4\xbb\x98\xe4\xb8\x8e\xe3\x82\xb9\xe3\x82\xad\xe3\x83\xab";   // 付与スキル
constexpr const char* kKeyForce = "\xe5\xbc\xb7\xe5\x88\xb6\xe9\xad\x94\xe6\xb3\x95|";   // 強制魔法|
constexpr const char* kKeyExclude = "\xe9\x99\xa4\xe5\xa4\x96\xe9\xad\x94\xe6\xb3\x95|";   // 除外魔法|

// ---- spells: Growth.bin, Person.bin, Item.bin, Dispos/*.bin (randomizer/spells.py, step for step) ------------------------------------
constexpr uint8_t kBlack = 5, kWhite = 6, kLow = 0, kHigh = 1;
// A new list's rows: black D/C/B/A, then white D/C/B/A (randomizer/spells.py NEW_LIST_RANKS); a row at C+ or below wants a low spell
const std::pair<uint8_t, uint8_t> kSpellNewRanks[] = {{5, 3}, {5, 5}, {5, 7}, {5, 9}, {6, 3}, {6, 5}, {6, 7}, {6, 9}};
constexpr uint8_t kSpellLowRankMax = 6;
constexpr const char* kSpellNoFillIdent = "Ism";   // Eshmel's Prologue records (LID_無し) stay without spells: he is no boss
constexpr unsigned kUsesMax = 30, kUsesMinLow = 5, kUsesMinHigh = 3;
constexpr uint64_t kSpellSalt = 0x5350454C4C53ull;   // "SPELLS"
constexpr uint64_t kUsesSalt = 0x5553455300ull;      // "USES"
constexpr size_t kSpellsPerLine = 10;

struct Spell {
    std::string name, base, english;
    uint8_t type = 0, tier = 0;
    bool variant = false;   // an enemy-only copy (kSpellVariants)
};
// The catalogue (kSpells, the draw's order), then the variants and the personal copy (each counts as its base spell)
const std::vector<Spell>& spell_list() {
    static const std::vector<Spell> v = [] {
        std::vector<Spell> out;
        for (const SpellDef& s : kSpells) out.push_back({s.name, s.name, s.english, s.type, s.tier, false});
        auto base_of = [&](const char* b) -> const Spell& {
            for (const Spell& s : out)
                if (s.name == b) return s;
            return out.front();
        };
        for (const SpellCopy& c : kSpellVariants) {
            const Spell& b = base_of(c.base);
            out.push_back({c.name, b.name, b.english, b.type, b.tier, true});
        }
        for (const SpellCopy& c : kSpellPersonal) {
            const Spell& b = base_of(c.base);
            out.push_back({c.name, b.name, b.english, b.type, b.tier, false});
        }
        return out;
    }();
    return v;
}
constexpr size_t kCatalogue = std::size(kSpells);

// the spell a key (SID_x / IID_x, by `prefix`) names, or -1
int spell_by_key(const std::string& key, const char* prefix) {
    const size_t n = std::strlen(prefix);
    if (key.compare(0, n, prefix) != 0) return -1;
    const std::vector<Spell>& v = spell_list();
    for (size_t i = 0; i < v.size(); ++i)
        if (key.size() == n + v[i].name.size() && key.compare(n, std::string::npos, v[i].name) == 0) return static_cast<int>(i);
    return -1;
}
int spell_by_sid(const std::string& key) { return spell_by_key(key, "SID_"); }
int spell_by_iid(const std::string& key) { return spell_by_key(key, "IID_"); }

// randomizer/spells.py candidates(): the catalogue's spells of the type, then (enemies) the enemy-only variants
std::vector<int> spell_candidates(uint8_t type, bool enemy) {
    const std::vector<Spell>& v = spell_list();
    std::vector<int> out;
    for (size_t i = 0; i < kCatalogue; ++i)
        if (v[i].type == type) out.push_back(static_cast<int>(i));
    if (enemy)
        for (size_t i = kCatalogue; i < v.size(); ++i)
            if (v[i].type == type && v[i].variant) out.push_back(static_cast<int>(i));
    return out;
}

uint64_t fnv1a64_str(const std::string& s) {
    uint64_t h = 0xCBF29CE484222325ull;
    for (unsigned char b : s) h = (h ^ b) * 0x100000001B3ull;
    return h;
}

bool ends_with_str(const std::string& s, const std::string& end) {
    return s.size() >= end.size() && s.compare(s.size() - end.size(), end.size(), end) == 0;
}

struct SpellSlot {
    bool level;     // a level row (type 0: from a character level); else a rank row
    uint8_t type;   // black or white
    uint8_t rank;   // the skill rank (a rank row) or the character level (a level row)
    int van;        // the vanilla spell, or -1 (a new list)
};

// randomizer/spells.py draw_list()
std::vector<int> draw_spell_list(uint64_t seed, int mode, const std::string& name, const std::vector<SpellSlot>& slots) {
    uint64_t s = seed ^ kSpellSalt ^ fnv1a64_str(name);
    const std::vector<Spell>& v = spell_list();
    const bool enemy = ends_with_str(name, kSpellEnemySuffix), no_wall = name == kSpellNoWallList;
    int first_black = -1;
    for (size_t i = 0; i < slots.size(); ++i)
        if (!slots[i].level && slots[i].type == kBlack &&
            (first_black < 0 || slots[i].rank < slots[static_cast<size_t>(first_black)].rank))
            first_black = static_cast<int>(i);
    std::vector<int> out;
    for (const SpellSlot& sl : slots) out.push_back(sl.van);
    std::vector<std::string> used;
    for (const bool level_pass : {false, true}) {
        for (size_t i = 0; i < slots.size(); ++i) {
            const SpellSlot& sl = slots[i];
            if (sl.level != level_pass) continue;
            std::vector<int> cands;
            for (int c : spell_candidates(sl.type, enemy)) {
                if (std::find(used.begin(), used.end(), v[c].base) != used.end()) continue;
                if ((no_wall || sl.level || static_cast<int>(i) == first_black) && v[c].base == kSpellWall) continue;
                cands.push_back(c);
            }
            int tier = -1;
            if (sl.level) tier = kHigh;
            else if (mode == 1) tier = sl.van >= 0 ? v[sl.van].tier : (sl.rank <= kSpellLowRankMax ? kLow : kHigh);
            std::vector<int> tc;
            for (int c : cands)
                if (tier < 0 || v[c].tier == tier) tc.push_back(c);
            if (tc.empty()) tc = cands;
            if (tc.empty()) continue;
            out[i] = tc[static_cast<size_t>(splitmix64(s) % tc.size())];
            used.push_back(v[out[i]].base);
        }
    }
    return out;
}

// randomizer/spells.py draw_items(): each spell item (but Thanatos, carried) of a list of item keys becomes a random spell item of its
// type, none twice; the others stay
std::vector<std::string> draw_spell_items(uint64_t seed, const std::string& key, const std::vector<std::string>& items, bool carried,
                                          bool allow_wall) {
    uint64_t s = seed ^ kSpellSalt ^ fnv1a64_str(key);
    const std::vector<Spell>& v = spell_list();
    std::vector<int> sp;
    std::vector<bool> redraw;
    std::vector<std::string> used;
    for (const std::string& it : items) {
        const int i = spell_by_iid(it);
        sp.push_back(i);
        redraw.push_back(i >= 0 && !(carried && v[i].name == kSpellKeptCarried));
        if (i >= 0 && !redraw.back() && std::find(used.begin(), used.end(), v[i].base) == used.end()) used.push_back(v[i].base);
    }
    std::vector<std::string> out = items;
    for (size_t k = 0; k < items.size(); ++k) {
        if (!redraw[k]) continue;
        std::vector<int> cands;
        for (int c : spell_candidates(v[sp[k]].type, carried))
            if (std::find(used.begin(), used.end(), v[c].base) == used.end() && (allow_wall || v[c].base != kSpellWall)) cands.push_back(c);
        if (cands.empty()) continue;
        const int c = cands[static_cast<size_t>(splitmix64(s) % cands.size())];
        used.push_back(v[c].base);
        out[k] = "IID_" + v[c].name;
    }
    return out;
}

// A data[] field's strings ("" for a null element)
std::vector<std::string> str_array(const Bin& b, uint64_t at) {
    std::vector<std::string> out;
    if (!b.is_ptr(at + 8)) return out;
    const uint32_t word = b.u32(at);
    const uint64_t arr = b.u64(at + 8);
    for (uint32_t k = 0; k < (word & 0xFFFF); ++k) {
        const char* s = b.string(arr + uint64_t(word >> 16) * k);
        out.push_back(s ? s : "");
    }
    return out;
}

// randomizer/spells.py write_arrays(): each (field, strings) points at a new data[] array at the end of the data, `end` (records can
// share an array, so an edited one is never written in place)
void write_arrays(Grow& e, uint64_t end, const std::vector<std::pair<uint64_t, std::vector<std::string>>>& arrays) {
    if (arrays.empty()) return;
    size_t total = 0;
    for (const auto& a : arrays) total += a.second.size();
    e.insert(end, std::vector<uint8_t>(16 * total, 0));
    for (const auto& [at, now] : arrays) {
        e.set_u32(at, uint32_t(now.size()) | 16u << 16);
        e.set_ptr(at + 8, end);
        for (size_t i = 0; i < now.size(); ++i) e.set_ptr(end + 16 * i, now[i]);
        end += 16 * now.size();
    }
}

std::string spell_rank_name(unsigned rank) {
    static const char* const names[] = {"E", "E+", "D", "D+", "C", "C+", "B", "B+", "A", "A+", "S", "S+"};
    return rank >= 1 && rank <= 12 ? names[rank - 1] : std::to_string(rank);
}

// randomizer/spells.py _short(): "D Fire, C Thunder | D Heal" (black, then white; a level row "Lv45 Glass Wheel")
std::string spell_short(const std::vector<SpellSlot>& slots, const std::vector<int>& spells) {
    std::string parts[2];
    for (size_t i = 0; i < slots.size(); ++i) {
        std::string& p = parts[slots[i].type == kBlack ? 0 : 1];
        p += (p.empty() ? "" : ", ") + (slots[i].level ? "Lv" + std::to_string(slots[i].rank) + " " : spell_rank_name(slots[i].rank) + " ") +
             (spells[i] >= 0 ? spell_list()[static_cast<size_t>(spells[i])].english : std::string("-"));
    }
    std::string out;
    for (const std::string& p : parts)
        if (!p.empty()) out += (out.empty() ? "" : " | ") + p;
    return out;
}

// gamedata_bin.py tables(): a table of depth 1 or 2 by its label
bool find_any_table(const Bin& b, const char* name, GroupTable* t) {
    for (const Bin::Label& l : b.labels()) {
        if (std::strcmp(l.name, name) != 0 || l.at < 0x20) continue;
        const uint64_t desc = l.at - 0x20;
        if (!b.is_ptr(l.at + 0x20) || b.u64(l.at + 0x20) != desc || b.u32(desc) != kTableVersion) continue;
        t->depth = b.u32(desc + 4);
        t->rec_size = b.u32(desc + 16), t->nfields = b.u32(desc + 20), t->schema = b.u64(desc + 24);
        t->obj = l.at, t->count = b.u32(l.at + 0x10) >> 16;
        t->first = b.is_ptr(l.at + 0x28) ? b.u64(l.at + 0x28) : 0;
        t->groups.clear();
        g_damage = std::string("its table ") + name + " does not fit it";   // until it is found to fit
        if (!schema_fits(b, *t)) return false;
        if (!b.is_ptr(l.at + 0x28) || t->rec_size < 0x20) return g_damage.clear(), true;
        if (!b.has(t->first, uint64_t(t->depth == 2 ? 0x30 : t->rec_size) * t->count)) return false;
        if (t->depth == 1) {
            t->groups.push_back({"", t->first, t->count, true});
        } else if (t->depth == 2) {
            for (uint32_t g = 0; g < t->count; ++g) {
                const uint64_t go = t->first + 0x30ull * g;
                GroupTable::Group gr;
                gr.name = b.string(go + 8) ? b.string(go + 8) : "";
                gr.n = b.u32(go + 0x10) >> 16;
                gr.has_child = b.is_ptr(go + 0x20);
                gr.child = gr.has_child ? b.u64(go + 0x20) : 0;
                if (gr.has_child && !b.has(gr.child, uint64_t(t->rec_size) * gr.n)) return false;
                t->groups.push_back(gr);
            }
        }
        g_damage.clear();
        return true;
    }
    return false;
}

std::string spell_mode_name(int mode) { return mode == 2 ? "full" : "shuffle"; }

// randomizer/classes.py FORCED_SPELLS: the low-tier black spells (every one attacks), in the catalogue's order, as items
std::vector<std::string> forced_attack_spells() {
    std::vector<std::string> out;
    for (size_t i = 0; i < kCatalogue; ++i) {
        const Spell& s = spell_list()[i];
        if (s.type == kBlack && s.tier == kLow && s.base != kSpellWall) out.push_back("IID_" + s.name);
    }
    return out;
}

// randomizer/classes.py has_attack_spell(): a list of items holds a black spell that attacks (any but Wandering Wall)
bool has_attack_spell(const std::vector<std::string>& items) {
    for (const std::string& it : items) {
        const int i = spell_by_iid(it);
        if (i >= 0 && spell_list()[static_cast<size_t>(i)].type == kBlack && spell_list()[static_cast<size_t>(i)].base != kSpellWall)
            return true;
    }
    return false;
}

std::vector<std::string> spell_new_idents(bool kasumi) {
    std::vector<std::string> out(std::begin(kSpellNewIdents), std::end(kSpellNewIdents));
    if (kasumi) out.push_back(kKasumiSlot);
    return out;
}
std::vector<std::string> spell_person_idents(bool kasumi) {
    std::vector<std::string> out(std::begin(kPool), std::end(kPool));
    if (kasumi) out.push_back(kKasumiSlot);
    return out;
}

// randomizer/spells.py apply_growth(): every spell list drawn again, the new lists added (new_only: the new lists only)
std::vector<uint8_t> apply_growth_spells(const std::vector<uint8_t>& d, uint64_t seed, int mode, bool kasumi, bool* changed, bool new_only) {
    *changed = false;
    Bin b;
    GroupTable t;
    uint32_t f_level = 0, f_kind = 0, f_rank = 0, f_skill = 0;
    if (!b.open(d.data(), d.size()) || !find_any_table(b, kTableLearn, &t) || t.depth != 2 || !find_field(b, t, kFieldLevel, 1, &f_level) ||
        !find_field(b, t, kFieldKind, 1, &f_kind) || !find_field(b, t, kFieldRank, 1, &f_rank) ||
        !find_field(b, t, kTableSkill, 16, &f_skill)) {
        NXLOG_W(kTag, "randomizer: Growth.bin: no level-up skill table: the spells are left as they are");
        return d;
    }
    const std::vector<Spell>& v = spell_list();
    Grow e(d.data(), d.size());
    std::vector<std::string> lines;
    size_t redrawn = 0, spells_n = 0;
    for (const GroupTable::Group& g : t.groups) {
        if (new_only) break;
        std::vector<SpellSlot> slots;
        std::vector<uint64_t> rows;
        for (uint32_t i = 0; g.has_child && i < g.n; ++i) {
            const uint64_t r = g.child + uint64_t(t.rec_size) * i;
            const char* sk = b.string(r + f_skill);
            const int s = sk ? spell_by_sid(sk) : -1;
            if (s < 0) continue;
            const uint8_t kind = b.u8(r + f_kind), rank = b.u8(r + f_rank);
            if ((kind == kBlack || kind == kWhite) && rank) slots.push_back({false, kind, rank, s});
            else slots.push_back({true, v[s].type, b.u8(r + f_level), s});
            rows.push_back(r);
        }
        if (slots.empty()) continue;
        const std::vector<int> now = draw_spell_list(seed, mode, g.name, slots);
        for (size_t i = 0; i < rows.size(); ++i)
            if (now[i] != slots[i].van) e.set_ptr(rows[i] + f_skill, "SID_" + v[now[i]].name);
        ++redrawn;
        spells_n += slots.size();
        lines.push_back(g.name + ": " + spell_short(slots, now));
    }
    std::vector<std::string> idents;
    for (const std::string& ident : spell_new_idents(kasumi))
        if (std::none_of(t.groups.begin(), t.groups.end(), [&](const GroupTable::Group& g) { return g.name == kSpellNewPrefix + ident; }))
            idents.push_back(ident);
    if (!idents.empty()) {
        uint32_t row = 0;
        uint64_t tpl = 0;
        bool have_tpl = false;
        for (uint32_t g = 0; g < t.count; ++g) {
            const uint64_t go = t.first + 0x30ull * g;
            row = std::max(row, b.u32(go + 0x14) >> 16);
            if (!b.is_ptr(go + 0x20)) continue;
            const uint64_t child = b.u64(go + 0x20);
            const uint32_t n = b.u32(go + 0x10) >> 16;
            for (uint32_t i = 0; i < n; ++i) row = std::max(row, b.u32(child + uint64_t(t.rec_size) * i + 0x14) >> 16);
        }
        for (const GroupTable::Group& g : t.groups)
            if (!have_tpl && g.has_child && g.n) tpl = g.child, have_tpl = true;
        const uint64_t gend = t.first + 0x30ull * t.count;
        e.set_u32(t.obj + 0x10, (b.u32(t.obj + 0x10) & 0xFFFF) | uint32_t(t.count + idents.size()) << 16);   // before the insert
        e.insert(gend, std::vector<uint8_t>(0x30 * idents.size(), 0));
        const uint64_t rows_at = e.data().size();
        const uint64_t rec = t.rec_size;
        e.insert(rows_at, std::vector<uint8_t>(rec * std::size(kSpellNewRanks) * idents.size(), 0));
        uint64_t k = rows_at;
        for (size_t j = 0; j < idents.size(); ++j) {
            const std::string name = kSpellNewPrefix + idents[j];
            std::vector<SpellSlot> slots;
            for (const auto& [ty, rank] : kSpellNewRanks) slots.push_back({false, ty, rank, -1});
            const std::vector<int> now = draw_spell_list(seed, mode, name, slots);
            const uint64_t go = gend + 0x30 * j;
            ++row;
            e.set_ptr(go + 8, name);
            e.set_u32(go + 0x10, uint32_t(t.count + j) | uint32_t(slots.size()) << 16);
            e.set_u32(go + 0x14, row << 16);
            e.set_ptr(go + 0x20, k);
            e.add_label(go, name);
            for (size_t i = 0; i < slots.size(); ++i) {
                std::memcpy(e.data().data() + k + 0x20, d.data() + kHeader + tpl + 0x20, rec - 0x20);
                ++row;
                e.set_ptr(k + 8, name);
                e.set_u32(k + 0x10, 0x10000u | uint32_t(i));
                e.set_u32(k + 0x14, row << 16 | 1);
                e.data()[k + f_level] = 0;
                e.data()[k + f_kind] = slots[i].type;
                e.data()[k + f_rank] = slots[i].rank;
                if (now[i] >= 0) e.set_ptr(k + f_skill, "SID_" + v[now[i]].name);
                k += rec;
            }
            lines.push_back(name + ": " + spell_short(slots, now));
        }
    }
    const std::vector<uint8_t> out = (redrawn || !idents.empty()) ? e.build() : d;
    NXLOG_I(kTag, "randomizer: spells: seed %" PRIu64 ", %s: %zu lists drawn again (%zu spells), %zu new lists", seed,
            new_only ? "new lists for the classes" : spell_mode_name(mode).c_str(), redrawn, spells_n, idents.size());
    for (const std::string& l : lines) NXLOG_I(kTag, "randomizer: spells:   %s", l.c_str());
    NXLOG_I(kTag, "randomizer: Growth.bin: spells (fnv1a64 %016" PRIx64 ")", fnv1a64(out));
    *changed = out != d;
    return out;
}

// randomizer/spells.py apply_person(): the new lists on their characters' records (a character's main list on a record of it that
// teaches no spell), forced and excluded magic drawn again (new_only: the new lists on their characters' records only); and the bosses
// (PID -> identifier) for the maps
std::unordered_map<std::string, std::string> g_spell_bosses;
bool g_spell_bosses_known = false;
std::vector<uint8_t> apply_person_spells(const std::vector<uint8_t>& d, uint64_t seed, bool kasumi, bool* changed, bool new_only) {
    *changed = false;
    Bin b;
    PersonTable t;
    std::string why;
    uint32_t f_lists = 0, f_force = 0, f_excl = 0;
    if (!b.open(d.data(), d.size()) || !find_person(b, &t, &why) || !find_field(b, t, kTableLearn, 16, &f_lists) ||
        !find_field(b, t, kFieldForceMagic, 16, &f_force) || !find_field(b, t, kFieldExcludeMagic, 16, &f_excl)) {
        NXLOG_W(kTag, "randomizer: Person.bin: no spell fields: the spells are left as they are");
        return d;
    }
    const std::vector<std::string> idents = spell_person_idents(kasumi), new_idents = spell_new_idents(kasumi);
    auto in = [](const std::vector<std::string>& v, const std::string& s) { return std::find(v.begin(), v.end(), s) != v.end(); };
    // main lists: the own list most of a character's records name (not an enemy list; the first seen on a tie)
    std::unordered_map<std::string, std::vector<std::pair<std::string, int>>> counts;
    g_spell_bosses.clear();
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t rec = t.rec(i);
        const char* ident = b.string(rec + t.f_ident);
        if (!ident || !in(idents, ident)) continue;
        if (const char* key = b.string(rec + 8)) g_spell_bosses[key] = ident;
        if (in(new_idents, ident)) continue;
        for (const std::string& x : str_array(b, rec + f_lists)) {
            if (x.empty() || x == kListGeneric || x == kListNone || ends_with_str(x, kSpellEnemySuffix)) continue;
            auto& c = counts[ident];
            auto it = std::find_if(c.begin(), c.end(), [&](const auto& p) { return p.first == x; });
            if (it == c.end()) c.push_back({x, 1});
            else ++it->second;
        }
    }
    g_spell_bosses_known = true;
    std::unordered_map<std::string, std::string> main;
    for (const auto& [ident, c] : counts) {
        int best = 0;
        for (const auto& p : c) best = std::max(best, p.second);
        for (const auto& p : c)
            if (p.second == best) {
                main[ident] = p.first;
                break;
            }
    }
    for (const std::string& ident : new_idents) main[ident] = kSpellNewPrefix + ident;
    std::vector<std::pair<uint64_t, std::vector<std::string>>> arrays;
    size_t appended = 0, forced = 0, excluded = 0;
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t rec = t.rec(i);
        const char* ident_c = b.string(rec + t.f_ident);
        if (!ident_c || !in(idents, ident_c) || (new_only && !in(new_idents, ident_c))) continue;
        const std::string ident = ident_c, pid = b.string(rec + 8) ? b.string(rec + 8) : "";
        const std::vector<std::string> lists = str_array(b, rec + f_lists);
        bool own = false;
        for (const std::string& x : lists) own = own || (!x.empty() && x != kListGeneric && x != kListNone);
        const auto m = main.find(ident);
        if (ident != kSpellNoFillIdent && m != main.end() && (in(new_idents, ident) || !own) && !in(lists, m->second)) {
            std::vector<std::string> now = lists;
            now.push_back(m->second);
            arrays.push_back({rec + f_lists, now});
            ++appended;
        }
        for (const auto& [fld, key, allow] : {std::make_tuple(f_force, kKeyForce, false), std::make_tuple(f_excl, kKeyExclude, true)}) {
            if (new_only) break;
            const std::vector<std::string> items = str_array(b, rec + fld);
            if (std::none_of(items.begin(), items.end(), [](const std::string& s) { return spell_by_iid(s) >= 0; })) continue;
            const std::vector<std::string> now = draw_spell_items(seed, key + pid, items, false, allow);
            if (now != items) arrays.push_back({rec + fld, now});
            ++(fld == f_force ? forced : excluded);
        }
    }
    std::vector<uint8_t> out = d;
    if (!arrays.empty()) {
        Grow e(d.data(), d.size());
        write_arrays(e, b.data_size(), arrays);
        out = e.build();
    }
    NXLOG_I(kTag, "randomizer: Person.bin: spells: a spell list added to %zu records, forced magic drawn on %zu, excluded on %zu (fnv1a64 "
            "%016" PRIx64 ")", appended, forced, excluded, fnv1a64(out));
    *changed = out != d;
    return out;
}

// randomizer/spells.py draw_uses(): every spell's cast limit, in the catalogue's order; a variant takes its spell's
std::vector<unsigned> draw_spell_uses(uint64_t seed) {
    uint64_t s = seed ^ kUsesSalt;
    const std::vector<Spell>& v = spell_list();
    std::vector<unsigned> out(v.size(), 0);
    for (size_t i = 0; i < kCatalogue; ++i) {
        const unsigned lo = v[i].tier == kLow ? kUsesMinLow : kUsesMinHigh;
        out[i] = lo + static_cast<unsigned>(splitmix64(s) % (kUsesMax + 1 - lo));
    }
    for (size_t i = kCatalogue; i < v.size(); ++i)
        for (size_t j = 0; j < kCatalogue; ++j)
            if (v[j].name == v[i].base) out[i] = out[j];
    return out;
}

// randomizer/spells.py apply_item(): the tomes' spells and the cast limits. With randomize_classes, the classes read the weapons first
// (Item.bin is edited before Person.bin, which needs them).
void edit_item(const NxModFile* file, void*) {
    // the classes', the story gifts' and the duels' weapons
    if (g_set.classes || g_set.gifts || g_set.duels || g_set.drops) read_class_weapons(file->data, file->size);
    if (g_set.duels) read_duel_items(file->data, file->size);   // the throwing weapons (randomizer_duels.cpp)
    if (!g_set.spells && !g_set.spell_uses) return;
    Bin b;
    Table t;
    uint32_t f_uses = 0, f_grant = 0;
    if (!b.open(file->data, file->size) || !find_table(b, kTableItem, &t) || !find_field(b, t, kFieldUses, 1, &f_uses) ||
        !find_field(b, t, kFieldGrant, 16, &f_grant)) {
        NXLOG_W(kTag, "randomizer: %s: not the item table the randomizer knows: spells and cast limits are left as they are", file->path);
        return;
    }
    const uint64_t seed = g_set.seed;
    const std::vector<uint8_t> d(file->data, file->data + file->size);
    const std::vector<Spell>& v = spell_list();
    std::unordered_map<std::string, uint64_t> recs;
    for (uint32_t i = 0; i < t.count; ++i)
        if (const char* k = b.string(t.rec(i) + 8)) recs[k] = t.rec(i);
    Grow e(d.data(), d.size());
    bool changed = false;
    if (g_set.spells) {
        std::vector<std::string> tomes;
        std::vector<std::pair<uint64_t, std::vector<std::string>>> arrays;
        for (const char* tome : kSpellTomes) {
            const auto r = recs.find(tome);
            if (r == recs.end()) continue;
            const std::vector<std::string> grants = str_array(b, r->second + f_grant);
            std::vector<std::string> now;
            for (size_t k = 0; k < grants.size(); ++k) {
                const int s = spell_by_sid(grants[k]);
                if (s < 0) {
                    now.push_back(grants[k]);
                    continue;
                }
                const std::vector<std::string> got =
                    draw_spell_items(seed, "tome|" + std::string(tome) + "|" + std::to_string(k), {"IID_" + v[s].name}, false, false);
                const int n = spell_by_iid(got[0]);
                now.push_back("SID_" + v[n].name);
                tomes.push_back(v[s].english + " -> " + v[n].english);
            }
            if (now != grants) arrays.push_back({r->second + f_grant, now});
        }
        write_arrays(e, b.data_size(), arrays);
        changed = !arrays.empty();
        std::string list;
        for (const std::string& x : tomes) list += (list.empty() ? "" : ", ") + x;
        NXLOG_I(kTag, "randomizer: spells: tomes: %s", list.empty() ? "none found" : list.c_str());
    }
    if (g_set.spell_uses) {
        const std::vector<unsigned> limits = draw_spell_uses(seed);
        std::vector<std::string> entries;
        for (size_t i = 0; i < v.size(); ++i) {
            const auto r = recs.find("IID_" + v[i].name);
            if (r == recs.end()) continue;
            e.data()[r->second + f_uses] = static_cast<uint8_t>(limits[i]);
            changed = true;
            if (v[i].base == v[i].name) entries.push_back(v[i].english + " " + std::to_string(limits[i]));
        }
        NXLOG_I(kTag, "randomizer: spell uses: seed %" PRIu64 ": %zu spells", seed, entries.size());
        for (size_t i = 0; i < entries.size(); i += kSpellsPerLine) {
            std::string line;
            for (size_t j = i; j < std::min(i + kSpellsPerLine, entries.size()); ++j) line += (j == i ? "" : ", ") + entries[j];
            NXLOG_I(kTag, "randomizer: spell uses:   %s", line.c_str());
        }
    }
    const std::vector<uint8_t> out = changed ? e.build() : d;
    NXLOG_I(kTag, "randomizer: Item.bin: spells (fnv1a64 %016" PRIx64 ")", fnv1a64(out));
    if (changed) file->replace(file, out.data(), out.size());
}
bool match_item(const std::string& key) { return key == "/gamedata/item.bin"; }

// randomizer/spells.py apply_dispos(): a map's placements, every boss's spell items drawn again (a late edit: the bosses come from
// Person.bin)
std::vector<uint8_t> apply_dispos_spells(const std::vector<uint8_t>& d, uint64_t seed, size_t* changed) {
    *changed = 0;
    Bin b;
    GroupTable t;
    uint32_t f_person = 0, f_items[5] = {};
    if (!b.open(d.data(), d.size()) || !find_any_table(b, kTablePlace, &t) || !find_field(b, t, kTablePerson, 16, &f_person)) return d;
    for (size_t k = 0; k < 5; ++k)
        if (!find_field(b, t, kFieldCarry[k], 16, &f_items[k])) return d;
    Grow e(d.data(), d.size());
    for (const uint64_t rec : t.records()) {
        const char* pid = b.string(rec + f_person);
        if (!pid || !g_spell_bosses.count(pid)) continue;
        std::vector<std::string> items;
        for (uint32_t o : f_items) items.push_back(b.string(rec + o) ? b.string(rec + o) : "");
        if (std::none_of(items.begin(), items.end(), [](const std::string& s) { return spell_by_iid(s) >= 0; })) continue;
        std::string key = std::string("carry|") + pid;
        for (const std::string& it : items) key += "|" + it;
        const std::vector<std::string> now = draw_spell_items(seed, key, items, true, false);
        for (size_t k = 0; k < 5; ++k)
            if (now[k] != items[k]) {
                e.set_ptr(rec + f_items[k], now[k]);
                ++*changed;
            }
    }
    return *changed ? e.build() : d;
}

// A map: the bosses' spells (randomize_spells), then their weapons (randomize_classes, randomizer_classes.cpp), then the enemies' drops
// (randomize_enemydrops, randomizer_drops.cpp); the CLI's maps_main()
void edit_dispos(const NxModFile* file, void*) {
    std::string path = file->path ? file->path : "";
    if (!path.empty() && path[0] == '/') path.erase(0, 1);
    const size_t gd = path.find("GameData/");
    const std::string rel = gd == std::string::npos ? path : path.substr(gd + 9);
    if ((g_set.spells && !g_spell_bosses_known) || (g_set.classes && !g_class_records_known) || (g_set.drops && !drops_known())) {
        NXLOG_W(kTag, "randomizer: %s: edited before Person.bin, so without the bosses: left as it is", rel.c_str());
        return;
    }
    const std::vector<uint8_t> vanilla(file->data, file->data + file->size);
    Bin b;
    GroupTable t;
    uint32_t f_person = 0;
    if (b.open(vanilla.data(), vanilla.size()) &&
        (!find_any_table(b, kTablePlace, &t) || !find_field(b, t, kTablePerson, 16, &f_person))) {
        NXLOG_W(kTag, "randomizer: %s: not the placement table the randomizer knows: its enemies are left as they are", rel.c_str());
        return;
    }
    std::vector<uint8_t> out = vanilla;
    bool changed = false;
    if (g_set.spells) {
        size_t n = 0;
        out = apply_dispos_spells(out, g_set.seed, &n);
        if (n) {
            NXLOG_I(kTag, "randomizer: %s: %zu boss spells drawn again (fnv1a64 %016" PRIx64 ")", rel.c_str(), n, fnv1a64(out));
            changed = true;
        }
    }
    if (g_set.classes) {
        size_t n[6] = {0, 0, 0, 0, 0, 0};
        out = apply_dispos_classes(out, g_set.seed, n, rel.substr(rel.rfind('/') + 1));
        if (n[0] || n[1] || n[2] || n[3] || n[4]) {
            std::string moved = n[3] ? ", " + std::to_string(n[3]) + " slots changed for a 2x2 class" : "";
            if (n[4])
                moved += ", " + std::to_string(n[4]) + " items given to magic-only units (" + std::to_string(n[5]) + " dropping)";
            NXLOG_I(kTag, "randomizer: %s: classes: %zu boss weapons drawn, %zu drops added, %zu mounts removed%s (fnv1a64 %016" PRIx64 ")",
                    rel.c_str(), n[0], n[1], n[2], moved.c_str(), fnv1a64(out));
            changed = true;
        }
    }
    if (g_set.drops) {
        size_t n[2] = {0, 0};
        out = apply_dispos_drops(vanilla, out, g_set.seed, rel.substr(rel.rfind('/') + 1), n);
        if (n[0] || n[1]) {
            NXLOG_I(kTag, "randomizer: %s: enemy drops: %zu weapons dropping, %zu items given (fnv1a64 %016" PRIx64 ")", rel.c_str(), n[0],
                    n[1], fnv1a64(out));
            changed = true;
        }
    }
    if (changed) file->replace(file, out.data(), out.size());
}
// "/gamedata/dispos/<map>.bin"
bool match_dispos(const std::string& key) {
    const std::string head = "/gamedata/dispos/";
    return key.rfind(head, 0) == 0 && ends_with_str(key, ".bin") && key.find('/', head.size()) == std::string::npos;
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
