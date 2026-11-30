// SPDX-License-Identifier: GPL-3.0-or-later
// Classes ([fefw] randomize_classes): Job.bin, Person.bin, Dispos/*.bin, and Item.bin read. randomizer/classes.py in Python, which says
// how and why: one draw per character (boons and banes, then a class line weighted by them), carried through all its records; starting
// and boss weapons drawn again so every unit can wield what it carries; the class-change bans lifted.
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

// ---- constants (randomizer/classes.py, in its order) -----------------------------------------------------------------------------------
const char* const kClassTypes[] = {"\xe5\x89\xa3", "\xe6\xa7\x8d", "\xe6\x96\xa7", "\xe5\xbc\x93", "\xe6\xa0\xbc\xe9\x97\x98", "\xe9\xbb\x92\xe9\xad\x94", "\xe7\x99\xbd\xe9\xad\x94", "\xe7\x89\xb9\xe6\xae\x8a", "\xe6\xad\xa9\xe5\x85\xb5", "\xe9\xa8\x8e\xe5\x85\xb5", "\xe9\x87\x8d\xe8\xa3\x85", "\xe9\xa3\x9b\xe8\xa1\x8c", "\xe6\x8c\x87\xe6\x8f\xae"};   // 剣 槍 斧 弓 格闘 黒魔 白魔 特殊 歩兵 騎兵 重装 飛行 指揮
const char* const kClassPersonRanks[] = {"\xe5\x89\xa3", "\xe6\xa7\x8d", "\xe6\x96\xa7", "\xe5\xbc\x93", "\xe6\xa0\xbc\xe9\x97\x98", "\xe9\xbb\x92\xe9\xad\x94", "\xe7\x99\xbd\xe9\xad\x94", "\xe7\x89\xb9\xe6\xae\x8a", "\xe6\xad\xa9\xe5\x85\xb5", "\xe9\xa8\x8e\xe9\xa6\xac", "\xe9\x87\x8d\xe8\xa3\x85", "\xe9\xa3\x9b\xe8\xa1\x8c", "\xe6\x8c\x87\xe6\x8f\xae"};   // 剣 槍 斧 弓 格闘 黒魔 白魔 特殊 歩兵 騎馬 重装 飛行 指揮
const char* const kClassNames[][2] = {
    {"\xe7\x84\xa1\xe8\x81\xb7", "Commoner"},   // 無職
    {"\xe9\x97\x98\xe5\xa3\xab", "Gladiator"},   // 闘士
    {"\xe5\x85\xb5\xe5\xa3\xab", "Soldier"},   // 兵士
    {"\xe7\x8c\x9f\xe5\x85\xb5", "Hunter"},   // 猟兵
    {"\xe5\x91\xaa\xe3\x81\x84\xe5\xb8\xab", "Diviner"},   // 呪い師
    {"\xe9\xa3\x9b\xe9\xa7\x9d\xe5\x85\xb5", "Ornius Rider"},   // 飛駝兵
    {"\xe5\x89\xa3\xe5\xa3\xab", "Myrmidon"},   // 剣士
    {"\xe3\x82\xa2\xe3\x83\xbc\xe3\x83\x81\xe3\x83\xa3\xe3\x83\xbc", "Archer"},   // アーチャー
    {"\xe3\x83\xad\xe3\x83\xbc\xe3\x82\xb0", "Rogue"},   // ローグ
    {"\xe9\x87\x8d\xe8\xa3\x85\xe6\xad\xa9\xe5\x85\xb5", "Armored Knight"},   // 重装歩兵
    {"\xe3\x83\x96\xe3\x83\xaa\xe3\x82\xac\xe3\x83\xb3\xe3\x83\x89", "Brigand"},   // ブリガンド
    {"\xe3\x82\xbb\xe3\x82\xb9\xe3\x82\xbf\xe3\x82\xb9", "Pugilist"},   // セスタス
    {"\xe3\x82\xb7\xe3\x83\xa3\xe3\x83\xbc\xe3\x83\x9e\xe3\x83\xb3", "Shaman"},   // シャーマン
    {"\xe3\x83\x97\xe3\x83\xaa\xe3\x83\xbc\xe3\x82\xb9\xe3\x83\x88", "Priest"},   // プリースト
    {"\xe9\xa8\x8e\xe7\x94\xb2\xe9\xa7\x9d\xe5\x85\xb5", "Armored Ornius Rider"},   // 騎甲駝兵
    {"\xe8\xbb\xbd\xe9\xa8\x8e\xe5\x85\xb5", "Light Cavalry"},   // 軽騎兵
    {"\xe5\xa4\xa9\xe7\xbf\xbc\xe5\x85\xb5", "Wing Soldier"},   // 天翼兵
    {"\xe6\x88\xa6\xe8\xbb\x8a\xe5\x85\xb5", "Charioteer"},   // 戦車兵
    {"\xe3\x82\xb7\xe3\x83\x89\xe3\x83\xbc", "Shido"},   // シドー
    {"\xe3\x82\xb9\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x91\xe3\x83\xbc", "Sniper"},   // スナイパー
    {"\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xac\xe3\x82\xb9\xe3\x83\x88\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x88", "Forest Knight"},   // フォレストナイト
    {"\xe3\x83\xac\xe3\x83\xb3\xe3\x82\xb8\xe3\x83\xa3\xe3\x83\xbc", "Ranger"},   // レンジャー
    {"\xe8\xb8\x8a\xe3\x82\x8a\xe5\xad\x90", "Dancer"},   // 踊り子
    {"\xe3\x82\xac\xe3\x83\xbc\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa2\xe3\x83\xb3", "Guardian"},   // ガーディアン
    {"\xe3\x83\x98\xe3\x83\xb4\xe3\x82\xa3\xe3\x82\xa2\xe3\x83\xbc\xe3\x83\x9e\xe3\x83\xbc", "Dreadnought"},   // ヘヴィアーマー
    {"\xe3\x82\xa6\xe3\x82\xa9\xe3\x83\xbc\xe3\x83\xaa\xe3\x82\xa2\xe3\x83\xbc", "Warrior"},   // ウォーリアー
    {"\xe9\x8d\x9b\xe5\x86\xb6\xe5\xb8\xab", "Blacksmith"},   // 鍛冶師
    {"\xe3\x82\xa6\xe3\x82\xa1\xe3\x83\x86\xe3\x82\xb9", "Ovate"},   // ウァテス
    {"\xe3\x83\x93\xe3\x82\xb7\xe3\x83\xa7\xe3\x83\x83\xe3\x83\x97", "Bishop"},   // ビショップ
    {"\xe3\x83\x90\xe3\x83\xbc\xe3\x83\x87\xe3\x82\xa3\xe3\x83\xb3\xe3\x82\xac\xe3\x83\xbc", "Bardinger"},   // バーディンガー
    {"\xe3\x82\xab\xe3\x82\xbf\xe3\x83\x95\xe3\x83\xa9\xe3\x82\xaf\xe3\x83\x88", "Cataphract"},   // カタフラクト
    {"\xe3\x83\x88\xe3\x83\xab\xe3\x83\x90\xe3\x83\x89\xe3\x83\xbc\xe3\x83\xab", "Troubadour"},   // トルバドール
    {"\xe3\x82\xab\xe3\x83\xa9\xe3\x83\x89\xe3\x83\xaa\xe3\x82\xaa\xe3\x82\xb9", "Caladrius"},   // カラドリオス
    {"\xe3\x83\x89\xe3\x83\xa9\xe3\x82\xb0\xe3\x83\xbc\xe3\x83\xb3", "Dragoon"},   // ドラグーン
    {"\xe6\x88\xa6\xe8\xb1\xa1\xe5\x85\xb5", "Elephant Rider"},   // 戦象兵
    {"\xe3\x82\xbd\xe3\x83\xbc\xe3\x83\x89\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", "Swordmaster"},   // ソードマスター
    {"\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc\xe3\x82\xa2\xe3\x83\xbc\xe3\x83\x81", "Bow Adept"},   // マスターアーチ
    {"\xe3\x83\x9b\xe3\x83\xbc\xe3\x83\xaa\xe3\x83\xbc\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xb5\xe3\x83\xbc", "Sentinel"},   // ホーリーランサー
    {"\xe3\x83\x8f\xe3\x82\xa4\xe3\x82\xa8\xe3\x83\x94\xe3\x82\xbf\xe3\x83\x95", "High Savant"},   // ハイエピタフ
    {"\xe3\x83\x9c\xe3\x82\xa6\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x88", "Bow Knight"},   // ボウナイト
    {"\xe3\x82\xb7\xe3\x83\xa3\xe3\x83\x89\xe3\x83\xbc\xe3\x82\xb7\xe3\x83\xbc\xe3\x82\xab\xe3\x83\xbc", "Shadow Seeker"},   // シャドーシーカー
    {"\xe3\x83\x88\xe3\x83\xaa\xe3\x83\x83\xe3\x82\xaf\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", "Trickster"},   // トリックスター
    {"\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", "Battlemaster"},   // バトルマスター
    {"\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xbc\xe3\x83\x88\xe3\x83\xac\xe3\x82\xb9", "Castle Knight"},   // フォートレス
    {"\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe3\x83\xa2\xe3\x83\xb3\xe3\x82\xaf", "War Monk"},   // バトルモンク
    {"\xe3\x83\x89\xe3\x83\xab\xe3\x82\xa4\xe3\x83\x89", "Druid"},   // ドルイド
    {"\xe3\x83\xaf\xe3\x82\xa4\xe3\x82\xba\xe3\x83\x9e\xe3\x83\xb3", "Wiseman"},   // ワイズマン
    {"\xe8\xa6\x9a\xe8\x80\x85", "Awakened"},   // 覚者
    {"\xe3\x82\xaa\xe3\x83\xaa\xe3\x83\x8f\xe3\x83\xab\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa2", "Orichaldia"},   // オリハルディア
    {"\xe3\x82\xb0\xe3\x83\xac\xe3\x83\xbc\xe3\x83\x88\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x88", "Great Knight"},   // グレートナイト
    {"\xe3\x82\xbb\xe3\x83\xbc\xe3\x83\xac", "Seere"},   // セーレ
    {"\xe3\x83\xb4\xe3\x82\xa1\xe3\x83\xab\xe3\x82\xad\xe3\x83\xa5\xe3\x83\xaa\xe3\x82\xa6\xe3\x83\xa0", "Valkyrium"},   // ヴァルキュリウム
    {"\xe3\x83\x90\xe3\x82\xa4\xe3\x83\xb4\xe3\x83\xbb\xe3\x82\xab\xe3\x83\x8f", "Badhbh Cath"},   // バイヴ・カハ
    {"\xe8\x81\x96\xe5\xa4\xa9\xe7\xbf\xbc\xe5\x85\xb5", "Celestial Trooper"},   // 聖天翼兵
    {"\xe3\x83\x89\xe3\x83\xa9\xe3\x82\xb4\xe3\x83\xb3\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", "Bau Lord"},   // ドラゴンマスター
    {"\xe3\x82\xb6\xe3\x83\xbb\xe3\x83\x96\xe3\x83\xac\xe3\x82\xa4\xe3\x83\x89", "The Blade"},   // ザ・ブレイド
    {"\xe3\x82\xb6\xe3\x83\xbb\xe3\x82\xab\xe3\x83\xa9\xe3\x83\x9f\xe3\x83\x86\xe3\x82\xa3", "The Calamity"},   // ザ・カラミティ
    {"\xe3\x82\xb6\xe3\x83\xbb\xe3\x83\x88\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\x87\xe3\x83\xb3\xe3\x83\x88", "The Trident"},   // ザ・トライデント
    {"\xe3\x82\xb8\xe3\x83\xbb\xe3\x82\xa2\xe3\x83\x97\xe3\x82\xb5\xe3\x83\xa9\xe3\x82\xb9", "The Apsara"},   // ジ・アプサラス
    {"\xe3\x82\xb8\xe3\x83\xbb\xe3\x82\xa8\xe3\x82\xbf\xe3\x83\xbc\xe3\x83\x8a\xe3\x83\xab", "The Eternal"},   // ジ・エターナル
    {"\xe3\x82\xb6\xe3\x83\xbb\xe3\x82\xb4\xe3\x83\x83\xe3\x83\x89\xe3\x83\x8f\xe3\x83\xb3\xe3\x83\x89", "The Godhand"},   // ザ・ゴッドハンド
    {"\xe3\x82\xb8\xe3\x83\xbb\xe3\x82\xa2\xe3\x83\xb4\xe3\x82\xa1\xe3\x82\xbf\xe3\x83\xbc\xe3\x83\xab", "The Avatar"},   // ジ・アヴァタール
    {"\xe3\x82\xb6\xe3\x83\xbb\xe3\x82\xad\xe3\x83\xa3\xe3\x83\x90\xe3\x83\xaa\xe3\x82\xa2\xe3\x83\xbc", "The Cavalier"},   // ザ・キャバリアー
};
constexpr const char* kTableRide = "\xe4\xb9\x97\xe3\x82\x8a\xe7\x89\xa9";   // 乗り物
constexpr const char* kFieldEarly = "\xe5\x89\x8d\xe6\x9c\x9f\xe3\x83\x87\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xab\xe3\x83\x88\xe5\x85\xb5\xe7\xa8\xae";   // 前期デフォルト兵種
constexpr const char* kFieldLate = "\xe5\xbe\x8c\xe6\x9c\x9f\xe3\x83\x87\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xab\xe3\x83\x88\xe5\x85\xb5\xe7\xa8\xae";   // 後期デフォルト兵種
constexpr const char* kFieldStartItems = "\xe5\x88\x9d\xe6\x9c\x9f\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0";   // 初期アイテム
constexpr const char* kFieldFocus = "\xe8\x87\xaa\xe5\x8b\x95\xe6\x88\x90\xe9\x95\xb7\xe9\x81\xa9\xe7\x94\xa8\xe6\x8a\x80\xe8\x83\xbd";   // 自動成長適用技能
constexpr const char* kFieldArmy = "\xe8\xbb\x8d";   // 軍
constexpr const char* kCommoner = "JID_\xe7\x84\xa1\xe8\x81\xb7";   // JID_無職
constexpr const char* kElephant = "JID_\xe6\x88\xa6\xe8\xb1\xa1\xe5\x85\xb5";   // JID_戦象兵
constexpr const char* kDismountSuffix = "\xe4\xb8\x8b\xe9\xa6\xac";   // 下馬
constexpr const char* kFieldTier = "\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xaf";   // ランク
constexpr const char* kFieldLower = "\xe4\xb8\x8b\xe7\xb4\x9a\xe8\x81\xb7";   // 下級職
constexpr const char* kFieldUpper = "\xe4\xb8\x8a\xe7\xb4\x9a\xe8\x81\xb7";   // 上級職
constexpr const char* kFieldTwin = "\xe4\xb8\x8b\xe9\xa6\xac\xe5\x85\x88";   // 下馬先
constexpr const char* kFieldFamily = "\xe7\xb3\xbb\xe7\xb5\xb1";   // 系統
constexpr const char* kFieldOwnWeapons = "\xe5\xb0\x82\xe7\x94\xa8\xe8\xa3\x85\xe5\x82\x99";   // 専用装備
constexpr const char* kFieldBans = "CC\xe7\xa6\x81\xe6\xad\xa2\xe3\x82\xad\xe3\x83\xa3\xe3\x83\xa9";   // CC禁止キャラ
constexpr const char* kFieldItemKind = "\xe7\xa8\xae\xe9\xa1\x9e";   // 種類
constexpr const char* kFieldUse = "\xe7\x94\xa8\xe9\x80\x94";   // 用途
constexpr const char* kFieldFlags = "\xe3\x83\x95\xe3\x83\xa9\xe3\x82\xb0";   // フラグ
constexpr const char* kFieldNeedSkill = "\xe5\xbf\x85\xe8\xa6\x81\xe3\x82\xb9\xe3\x82\xad\xe3\x83\xab";   // 必要スキル
const char* const kFieldDrop[] = {"\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x91", "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x92", "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x93", "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x94", "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x95"};   // 落下１ 落下２ 落下３ 落下４ 落下５
constexpr const char* kTableJob = "\xe5\x85\xb5\xe7\xa8\xae";   // 兵種 (Job.bin's classes)
constexpr const char* kFieldClass = kTableJob;   // Person.bin's class field is named as Job.bin's table: 兵種
constexpr const char* kFieldMount = kTableRide;  // a map placement's mount, named as Job.bin's mount table: 乗り物
const char* const kClassTypeNames[] = {"Sword", "Lance", "Axe", "Bow", "Gauntlets", "Black", "White", "Special", "Infantry", "Cavalry",
                                       "Armor", "Flying", "Command"};
constexpr size_t kTypes = std::size(kClassTypeNames);
constexpr size_t kSpecial = 7;
constexpr size_t kWeaponKinds = 5;          // Item.bin 種類 0-4: sword, lance, axe, bow, gauntlets (= the first five types)
constexpr uint8_t kItemNeedTypes = 8;       // Item.bin's rank needs: the first eight types
const std::pair<unsigned, unsigned> kBoonCounts[] = {{1, 10}, {2, 25}, {3, 45}, {4, 15}, {5, 4}, {6, 1}};
const std::pair<unsigned, unsigned> kBaneCounts[] = {{0, 50}, {1, 30}, {2, 15}, {3, 5}};
constexpr int kWeightBase = 1, kWeightMatch = 2;
constexpr uint64_t kBoonWeaponWeight = 2;
constexpr uint8_t kFemaleSex = 2;
constexpr uint8_t kMasterTier = 4, kDivineTier = 5;
constexpr uint32_t kNotDrawnFlags = 0x4 | 0x100 | 0x4000;
constexpr uint32_t kSignatureFlags = 0x2 | 0x400 | 0x4000;   // special weapons: The Nameless, the lords' and unique ones, their copies
constexpr uint64_t kDropOdds = 20;
constexpr uint8_t kPlayerArmy = 0;
constexpr const char* kEshmelIdent = "Ism";
constexpr uint64_t kClassSalt = 0x434C4153534553ull;   // "CLASSES"

// ---- Job.bin: the classes (randomizer/classes.py Jobs) ---------------------------------------------------------------------------------
struct ClassJob {
    std::string key, lower, upper, twin, mount;
    uint8_t tier = 0, sex = 0, family = 0;
    int apt[kTypes] = {};
    uint8_t least[kTypes] = {};
    std::vector<std::string> own;
};
struct ClassJobs {
    std::vector<ClassJob> list;
    std::unordered_map<std::string, size_t> by_key;
    std::unordered_map<std::string, int> ride_kind;
    std::set<std::string> own_weapons;
    const ClassJob* get(const std::string& k) const {
        const auto it = by_key.find(k);
        return it == by_key.end() ? nullptr : &list[it->second];
    }
    bool drawable(const std::string& k) const {
        const ClassJob* j = get(k);
        return j && j->tier >= 1 && j->tier <= kDivineTier && !ends_with_str(j->key, kDismountSuffix);
    }
    int tier_of(const std::string& k) const {   // 0 Commoner/Noble/God, a class's tier, or -1 (no class, monsters, dragons)
        if (k == kCommoner) return 0;
        const ClassJob* j = get(k);
        return j && j->tier >= 1 && j->tier <= kDivineTier ? j->tier : -1;
    }
    int mount_kind(const std::string& k) const {   // the kind of mount a class rides, -1 for none
        const ClassJob* j = get(k);
        if (!j || j->mount.empty()) return -1;
        const auto it = ride_kind.find(j->mount);
        return it == ride_kind.end() ? -1 : it->second;
    }
};
ClassJobs g_jobs;
bool g_jobs_known = false;

bool read_jobs(const Bin& b, ClassJobs* out) {
    Table t, rt;
    uint32_t f_tier, f_sex, f_lower, f_upper, f_twin, f_mount, f_family, f_own, f_kind, apt[kTypes], least[kTypes];
    if (!find_table(b, kTableJob, &t) || !find_field(b, t, kFieldTier, 1, &f_tier) || !find_field(b, t, kFieldGender, 1, &f_sex) ||
        !find_field(b, t, kFieldLower, 8, &f_lower) || !find_field(b, t, kFieldUpper, 8, &f_upper) || !find_field(b, t, kFieldTwin, 8, &f_twin) ||
        !find_field(b, t, kFieldMount, 16, &f_mount) || !find_field(b, t, kFieldFamily, 1, &f_family) ||
        !find_field(b, t, kFieldOwnWeapons, 16, &f_own) || !find_table(b, kTableRide, &rt) || !find_field(b, rt, kFieldItemKind, 1, &f_kind))
        return false;
    for (size_t i = 0; i < kTypes; ++i)
        if (!find_typed_field(b, t, kClassTypes[i], "s8", &apt[i]) || !find_typed_field(b, t, kClassTypes[i], "u8", &least[i])) return false;
    std::unordered_map<uint64_t, std::string> by_rec;
    for (uint32_t i = 0; i < t.count; ++i)
        if (const char* k = b.string(t.rec(i) + 8)) by_rec[t.rec(i)] = k;
    auto link = [&](uint64_t at) -> std::string {
        if (!b.is_ptr(at)) return "";
        const auto it = by_rec.find(b.u64(at));
        return it == by_rec.end() ? "" : it->second;
    };
    out->list.clear(), out->by_key.clear(), out->ride_kind.clear(), out->own_weapons.clear();
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t r = t.rec(i);
        ClassJob j;
        j.key = b.string(r + 8) ? b.string(r + 8) : "";
        j.tier = b.u8(r + f_tier), j.sex = b.u8(r + f_sex), j.family = b.u8(r + f_family);
        j.lower = link(r + f_lower), j.upper = link(r + f_upper), j.twin = link(r + f_twin);
        j.mount = b.string(r + f_mount) ? b.string(r + f_mount) : "";
        for (size_t k = 0; k < kTypes; ++k) j.apt[k] = static_cast<int8_t>(b.u8(r + apt[k])), j.least[k] = b.u8(r + least[k]);
        for (const std::string& x : str_array(b, r + f_own))
            if (!x.empty()) j.own.push_back(x), out->own_weapons.insert(x);
        out->by_key[j.key] = out->list.size();
        out->list.push_back(std::move(j));
    }
    for (uint32_t i = 0; i < rt.count; ++i)
        if (const char* k = b.string(rt.rec(i) + 8)) out->ride_kind[k] = b.u8(rt.rec(i) + f_kind);
    return true;
}

// randomizer/classes.py apply_job(): every class-change ban lifted. Job.bin is edited before Person.bin, which reads the classes.
void edit_job(const NxModFile* file, void*) {
    Bin b;
    Table t;
    uint32_t f_bans = 0;
    if (!b.open(file->data, file->size) || !read_jobs(b, &g_jobs) || !find_table(b, kTableJob, &t) || !find_field(b, t, kFieldBans, 16, &f_bans)) {
        NXLOG_W(kTag, "randomizer: %s: not the class table the randomizer knows: classes are not randomized", file->path);
        return;
    }
    g_jobs_known = true;
    Grow e(file->data, file->size);
    size_t lifted = 0;
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t at = t.rec(i) + f_bans;
        if (!(b.u32(at) & 0xFFFF)) continue;
        e.set_u32(at, b.u32(at) & 0xFFFF0000u);   // count 0, the element size kept (as a vanilla empty array)
        std::memset(e.data().data() + at + 8, 0, 8);
        e.clear_ptr(at + 8);
        ++lifted;
    }
    const std::vector<uint8_t> out = lifted ? e.build() : std::vector<uint8_t>(file->data, file->data + file->size);
    NXLOG_I(kTag, "randomizer: Job.bin: class-change bans lifted on %zu classes (fnv1a64 %016" PRIx64 ")", lifted, fnv1a64(out));
    if (lifted) file->replace(file, out.data(), out.size());
}
bool match_job(const std::string& key) { return key == "/gamedata/job.bin"; }

// ---- Item.bin: the weapons (randomizer/classes.py Weapons) ------------------------------------------------------------------------------
struct ClassWeapon {
    std::string key;
    uint8_t kind = 0;
    uint8_t need[kTypes] = {};
    uint32_t flags = 0;
    bool skill = false;
    bool drawn() const { return kind < kWeaponKinds && !skill && !(flags & kNotDrawnFlags); }
    bool signature() const { return skill || (flags & kSignatureFlags); }
    bool wieldable(const uint8_t* ranks) const {
        for (size_t i = 0; i < kTypes; ++i)
            if (need[i] && ranks[i] < need[i]) return false;
        return true;
    }
};
struct ClassWeapons {
    std::vector<ClassWeapon> list;
    std::unordered_map<std::string, size_t> by_key;
    std::vector<size_t> pool[kWeaponKinds];   // indices into list, file order
    const ClassWeapon* get(const std::string& k) const {
        const auto it = by_key.find(k);
        return it == by_key.end() ? nullptr : &list[it->second];
    }
};
ClassWeapons g_weapons;
bool g_weapons_known = false;

void read_class_weapons(const uint8_t* d, size_t n) {
    Bin b;
    Table t;
    uint32_t fk, fu, ff, fs, need[kItemNeedTypes];
    if (!b.open(d, n) || !find_table(b, kTableItem, &t) || !find_field(b, t, kFieldItemKind, 1, &fk) || !find_field(b, t, kFieldUse, 1, &fu) ||
        !find_field(b, t, kFieldFlags, 4, &ff) || !find_field(b, t, kFieldNeedSkill, 16, &fs)) {
        NXLOG_W(kTag, "randomizer: Item.bin: not the item table the randomizer knows: classes are not randomized");
        return;
    }
    for (size_t i = 0; i < kItemNeedTypes; ++i)
        if (!find_field(b, t, kClassTypes[i], 1, &need[i])) return;
    ClassWeapons& w = g_weapons;
    w = ClassWeapons();
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t r = t.rec(i);
        const uint8_t kind = b.u8(r + fk), use = b.u8(r + fu);
        if (use != 1 || !(kind < kWeaponKinds || kind == 7)) continue;
        ClassWeapon x;
        x.key = b.string(r + 8) ? b.string(r + 8) : "";
        x.kind = kind;
        for (size_t k = 0; k < kItemNeedTypes; ++k) x.need[k] = b.u8(r + need[k]);
        x.flags = b.u32(r + ff);
        x.skill = (b.u32(r + fs) & 0xFFFF) != 0;
        w.by_key[x.key] = w.list.size();
        w.list.push_back(std::move(x));
    }
    for (size_t i = 0; i < w.list.size(); ++i)
        if (w.list[i].drawn()) w.pool[w.list[i].kind].push_back(i);
    g_weapons_known = true;
}

// ---- the draw (randomizer/classes.py draw_character) -------------------------------------------------------------------------------
struct ClassDraw {
    std::vector<size_t> boons, banes;
    std::string line[kDivineTier + 1];   // [1..5]
    int aptitude(size_t i) const {
        if (std::find(boons.begin(), boons.end(), i) != boons.end()) return 1;
        if (std::find(banes.begin(), banes.end(), i) != banes.end()) return -1;
        return 0;
    }
    std::string reclass(const ClassJobs& jobs, const std::string& old) const {
        std::string now = line[std::max(jobs.tier_of(old), 1)];
        if (ends_with_str(old, kDismountSuffix)) {
            const ClassJob* j = jobs.get(now);
            if (j && !j->twin.empty()) now = j->twin;
        }
        return now;
    }
    uint16_t focus(const ClassJobs& jobs) const {
        uint32_t bits = 0;
        for (int tier = 1; tier <= kDivineTier; ++tier)
            if (const ClassJob* j = jobs.get(line[tier]))
                for (size_t i = 0; i < kTypes; ++i)
                    if (j->least[i]) bits |= 1u << i;
        for (size_t i : boons) bits |= 1u << i;
        return static_cast<uint16_t>(bits);
    }
};

template <size_t N>
unsigned class_count(uint64_t& s, const std::pair<unsigned, unsigned> (&table)[N]) {
    unsigned total = 0;
    for (const auto& p : table) total += p.second;
    uint64_t r = splitmix64(s) % total;
    for (const auto& p : table) {
        if (r < p.second) return p.first;
        r -= p.second;
    }
    return table[N - 1].first;
}

int class_weight(const ClassJob& j, const std::vector<size_t>& boons, const std::vector<size_t>& banes) {
    int good = 0, bad = 0;
    for (size_t i : boons) good += std::max(0, j.apt[i]);
    for (size_t i : banes) bad += std::max(0, j.apt[i]);
    return std::max(1, kWeightBase + kWeightMatch * (good - bad));
}

const ClassJob* pick_weighted(uint64_t& s, const std::vector<const ClassJob*>& cands, const ClassDraw& d) {
    uint64_t total = 0;
    std::vector<uint64_t> ws;
    for (const ClassJob* c : cands) ws.push_back(static_cast<uint64_t>(class_weight(*c, d.boons, d.banes))), total += ws.back();
    uint64_t r = splitmix64(s) % total;
    for (size_t i = 0; i < cands.size(); ++i) {
        if (r < ws[i]) return cands[i];
        r -= ws[i];
    }
    return cands.back();
}

ClassDraw draw_character(uint64_t seed, const std::string& ident, const ClassJobs& jobs, bool female) {
    uint64_t s = seed ^ kClassSalt ^ fnv1a64_str("class|" + ident);
    ClassDraw d;
    const unsigned nb = class_count(s, kBoonCounts), nn = class_count(s, kBaneCounts);
    std::vector<size_t> free;
    for (size_t i = 0; i < kTypes; ++i)
        if (i != kSpecial) free.push_back(i);
    std::vector<size_t> picked;
    for (unsigned k = 0; k < nb + nn; ++k) {
        const size_t at = static_cast<size_t>(splitmix64(s) % free.size());
        picked.push_back(free[at]);
        free.erase(free.begin() + static_cast<std::ptrdiff_t>(at));
    }
    d.boons.assign(picked.begin(), picked.begin() + nb);
    d.banes.assign(picked.begin() + nb, picked.end());
    auto ok = [&](const ClassJob& j) { return j.sex != kFemaleSex || female; };
    auto drawable = [&](uint8_t tier) {
        std::vector<const ClassJob*> out;
        for (const ClassJob& j : jobs.list)
            if (jobs.drawable(j.key) && j.tier == tier && ok(j)) out.push_back(&j);
        return out;
    };
    std::vector<const ClassJob*> masters;
    for (const ClassJob& j : jobs.list)
        if (jobs.drawable(j.key) && ok(j) && (j.tier == kMasterTier || j.key == kElephant)) masters.push_back(&j);
    const ClassJob* cur = pick_weighted(s, masters, d);
    d.line[kMasterTier] = cur->key;
    for (uint8_t tier = 3; tier >= 1; --tier) {
        if (cur->tier == tier) {   // the Elephant Rider: its own line's Advanced class too
            d.line[tier] = cur->key;
            continue;
        }
        const std::vector<const ClassJob*> allowed = drawable(tier);
        std::vector<const ClassJob*> cands;
        for (const ClassJob* j : allowed)
            if (j->key == cur->lower || j->upper == cur->key) cands.push_back(j);
        if (cands.empty())
            for (const ClassJob* j : allowed)
                if (j->family == cur->family) cands.push_back(j);
        if (cands.empty()) cands = allowed;
        if (cands.empty()) {
            d.line[tier] = cur->key;
            continue;
        }
        cur = pick_weighted(s, cands, d);
        d.line[tier] = cur->key;
    }
    const std::vector<const ClassJob*> divine = drawable(kDivineTier);
    std::vector<const ClassJob*> above;
    const ClassJob* tops[] = {jobs.get(d.line[kMasterTier]), jobs.get(d.line[3])};
    for (const ClassJob* j : divine)
        for (const ClassJob* t : tops)
            if (t && (j->lower == t->key || t->upper == j->key)) {
                above.push_back(j);
                break;
            }
    if (above.empty()) above = divine;
    d.line[kDivineTier] = above.empty() ? d.line[kMasterTier] : pick_weighted(s, above, d)->key;
    return d;
}

std::string class_name(const std::string& key) {
    const std::string k = key.rfind("JID_", 0) == 0 ? key.substr(4) : key;
    for (const auto& n : kClassNames)
        if (k == n[0]) return n[1];
    return key;
}

// randomizer/classes.py draw_line()
std::string class_draw_line(const std::string& ident, const ClassDraw& d) {
    std::string traits;
    for (size_t i : d.boons) traits += (traits.empty() ? "+" : " +") + std::string(kClassTypeNames[i]);
    for (size_t i : d.banes) traits += (traits.empty() ? "-" : " -") + std::string(kClassTypeNames[i]);
    if (traits.empty()) traits = "-";
    std::string line;
    for (int tier = 1; tier <= kDivineTier; ++tier) line += (tier == 1 ? "" : " > ") + class_name(d.line[tier]);
    return ident + ": " + traits + " | " + line;
}

// ---- weapons (randomizer/classes.py draw_weapon, is_weapon, new_items) ---------------------------------------------------------------
bool is_class_weapon(const std::string& k) {
    const ClassWeapon* w = k.empty() ? nullptr : g_weapons.get(k);
    return w && (w->kind < kWeaponKinds || g_jobs.own_weapons.count(k));
}

// a weapon a unit of class `job` with `ranks` can wield, of the highest rank band in its type it can wield (its own level), or "" 
std::string draw_weapon(uint64_t& s, const std::string& job, const uint8_t* ranks, const std::vector<size_t>& boons) {
    const ClassJob& j = *g_jobs.get(job);
    std::vector<size_t> kinds;
    for (size_t k = 0; k < kWeaponKinds; ++k)
        if (j.least[k] && ranks[k]) kinds.push_back(k);
    if (kinds.empty())
        for (size_t k = 0; k < kWeaponKinds; ++k)
            if (ranks[k]) kinds.push_back(k);
    std::vector<size_t> usable;
    for (size_t k : kinds)
        if (std::any_of(g_weapons.pool[k].begin(), g_weapons.pool[k].end(), [&](size_t i) { return g_weapons.list[i].wieldable(ranks); }))
            usable.push_back(k);
    if (usable.empty()) return "";
    std::vector<uint64_t> ws;
    uint64_t total = 0;
    for (size_t k : usable) {
        ws.push_back(std::find(boons.begin(), boons.end(), k) != boons.end() ? kBoonWeaponWeight : 1);
        total += ws.back();
    }
    uint64_t r = splitmix64(s) % total;
    size_t kind = usable.back();
    for (size_t i = 0; i < usable.size(); ++i) {
        if (r < ws[i]) {
            kind = usable[i];
            break;
        }
        r -= ws[i];
    }
    uint8_t band = 0;
    for (size_t i : g_weapons.pool[kind])
        if (g_weapons.list[i].wieldable(ranks)) band = std::max(band, g_weapons.list[i].need[kind]);
    std::vector<size_t> pool;
    for (size_t i : g_weapons.pool[kind])
        if (g_weapons.list[i].wieldable(ranks) && g_weapons.list[i].need[kind] == band) pool.push_back(i);
    return g_weapons.list[pool[static_cast<size_t>(splitmix64(s) % pool.size())]].key;
}

// randomizer/classes.py new_items(): a special weapon stays, any other becomes the class's own or a random one; one is added when a special
// weapon stayed and nothing was drawn beside it, or (ensure) when none can be wielded. items: "" for an empty map slot. Returns how many
// weapons were drawn or added.
size_t new_items(uint64_t& s, std::vector<std::string>& out, const std::string& job, const uint8_t* ranks, const std::vector<size_t>& boons,
                 bool ensure, bool fixed) {
    const ClassJob& j = *g_jobs.get(job);
    const std::vector<std::string> items = out;
    size_t changed = 0;
    std::vector<std::string> own = j.own;
    bool usable = false, kept = false;
    for (size_t i = 0; i < items.size(); ++i) {
        if (!is_class_weapon(items[i])) continue;
        const ClassWeapon& w = *g_weapons.get(items[i]);
        if (w.signature()) {
            usable = usable || w.wieldable(ranks);
            kept = true;
            continue;
        }
        std::string n;
        if (!own.empty()) n = own.front(), own.erase(own.begin());
        else n = draw_weapon(s, job, ranks, boons);
        if (n.empty()) continue;
        out[i] = n;
        ++changed;
        usable = true;
    }
    if (!(kept && !changed) && !(ensure && !usable)) return changed;
    const std::string add = !j.own.empty() ? j.own.front() : draw_weapon(s, job, ranks, boons);
    if (add.empty()) return changed;
    if (!fixed) {
        out.push_back(add);
    } else {
        const auto empty = std::find(out.begin(), out.end(), std::string());
        if (empty == out.end()) return changed;
        *empty = add;
    }
    return changed + 1;
}

// ---- Person.bin (randomizer/classes.py apply_person) ---------------------------------------------------------------------------------
struct ClassRecord {
    std::string job;
    uint8_t ranks[kTypes] = {};
    std::vector<size_t> boons;
    bool base = false;
};
std::unordered_map<std::string, ClassRecord> g_class_records;
bool g_class_records_known = false;

std::vector<std::string> class_idents(bool kasumi) {
    std::vector<std::string> out(std::begin(kPool), std::end(kPool));
    out.push_back(kEshmelIdent);
    if (kasumi) out.push_back(kKasumiSlot);
    return out;
}

std::vector<uint8_t> apply_person_classes(const std::vector<uint8_t>& d, uint64_t seed, bool kasumi, bool* changed) {
    *changed = false;
    if (!g_jobs_known || !g_weapons_known) {
        NXLOG_W(kTag, "randomizer: Person.bin: Job.bin or Item.bin was not read first: classes are not randomized");
        return d;
    }
    Bin b;
    PersonTable t;
    std::string why;
    uint32_t f_class, f_early, f_late, f_items, f_focus, rank_f[kTypes], apt_f[kTypes];
    if (!b.open(d.data(), d.size()) || !find_person(b, &t, &why) || !find_field(b, t, kFieldClass, 16, &f_class) ||
        !find_field(b, t, kFieldEarly, 16, &f_early) || !find_field(b, t, kFieldLate, 16, &f_late) ||
        !find_field(b, t, kFieldStartItems, 16, &f_items) || !find_field(b, t, kFieldFocus, 2, &f_focus)) {
        NXLOG_W(kTag, "randomizer: Person.bin: no class fields: classes are not randomized");
        return d;
    }
    for (size_t i = 0; i < kTypes; ++i)
        if (!find_typed_field(b, t, kClassPersonRanks[i], "u8", &rank_f[i]) || !find_typed_field(b, t, kClassTypes[i], "s8", &apt_f[i])) {
            NXLOG_W(kTag, "randomizer: Person.bin: no rank fields: classes are not randomized");
            return d;
        }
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
    Grow e(d.data(), d.size());
    std::vector<std::pair<uint64_t, std::vector<std::string>>> arrays;
    std::vector<std::string> lines;
    g_class_records.clear();
    size_t n_recs = 0, n_weapons = 0, drawn = 0;
    for (const std::string& ident : idents) {
        const auto rs = recs.find(ident);
        if (rs == recs.end()) continue;
        const auto bi = base.find(ident);
        const uint64_t first = bi != base.end() ? bi->second : rs->second.front();
        const ClassDraw dr = draw_character(seed, ident, g_jobs, b.u8(first + t.f_gender) == kFemaleSex);
        ++drawn;
        lines.push_back(class_draw_line(ident, dr));
        const uint16_t focus = dr.focus(g_jobs);
        for (const uint64_t rec : rs->second) {
            const char* old_c = b.string(rec + f_class);
            if (!old_c || g_jobs.tier_of(old_c) < 0) continue;
            const std::string old = old_c, now = dr.reclass(g_jobs, old);
            ++n_recs;
            if (now != old) e.set_ptr(rec + f_class, now);
            for (size_t i = 0; i < kTypes; ++i)
                if (i != kSpecial) e.data()[rec + apt_f[i]] = static_cast<uint8_t>(dr.aptitude(i));
            const ClassJob& nj = *g_jobs.get(now);
            ClassRecord cr;
            for (size_t i = 0; i < kTypes; ++i) {
                cr.ranks[i] = std::max(b.u8(rec + rank_f[i]), nj.least[i]);
                e.data()[rec + rank_f[i]] = cr.ranks[i];
            }
            std::memcpy(e.data().data() + rec + f_focus, &focus, 2);
            for (const uint32_t fld : {f_early, f_late}) {
                const std::vector<std::string> old_list = str_array(b, rec + fld);
                if (std::any_of(old_list.begin(), old_list.end(), [](const std::string& x) { return x.empty(); })) continue;
                std::vector<std::string> now_list;
                for (const std::string& k : old_list) {
                    const std::string m = (k == kCommoner || g_jobs.tier_of(k) < 0) ? k : dr.reclass(g_jobs, k);
                    if (now_list.empty() || now_list.back() != m) now_list.push_back(m);
                }
                if (now_list != old_list) arrays.push_back({rec + fld, now_list});
            }
            const std::vector<std::string> items = str_array(b, rec + f_items);
            const bool is_base = bi != base.end() && rec == bi->second;
            const bool nulls = std::any_of(items.begin(), items.end(), [](const std::string& x) { return x.empty(); });
            if ((!items.empty() || is_base) && !nulls) {
                const char* pid = b.string(rec + 8);
                uint64_t s = seed ^ kClassSalt ^ fnv1a64_str(std::string("items|") + (pid ? pid : ""));
                std::vector<std::string> now_items = items;
                const size_t n = new_items(s, now_items, now, cr.ranks, dr.boons, is_base, false);
                if (now_items != items) {
                    arrays.push_back({rec + f_items, now_items});
                    n_weapons += n;
                }
            }
            cr.job = now, cr.boons = dr.boons, cr.base = is_base;
            if (const char* pid = b.string(rec + 8)) g_class_records[pid] = cr;
        }
    }
    write_arrays(e, b.data_size(), arrays);
    const std::vector<uint8_t> out = e.build();
    g_class_records_known = true;
    NXLOG_I(kTag, "randomizer: classes: seed %" PRIu64 ": %zu characters", seed, drawn);
    for (const std::string& l : lines) NXLOG_I(kTag, "randomizer: classes:   %s", l.c_str());
    NXLOG_I(kTag, "randomizer: Person.bin: classes on %zu records, %zu weapons drawn (fnv1a64 %016" PRIx64 ")", n_recs, n_weapons,
            fnv1a64(out));
    *changed = out != d;
    return out;
}

// ---- Dispos/*.bin (randomizer/classes.py apply_dispos): a late edit, after Person.bin --------------------------------------------------
std::vector<uint8_t> apply_dispos_classes(const std::vector<uint8_t>& d, uint64_t seed, size_t counts[3]) {
    counts[0] = counts[1] = counts[2] = 0;
    Bin b;
    GroupTable t;
    uint32_t f_person = 0, f_army = 0, f_mount = 0, f_items[5] = {}, f_drops[5] = {};
    if (!b.open(d.data(), d.size()) || !find_any_table(b, kTablePlace, &t) || !find_field(b, t, kTablePerson, 16, &f_person) ||
        !find_field(b, t, kFieldArmy, 1, &f_army) || !find_field(b, t, kFieldMount, 16, &f_mount))
        return d;
    for (size_t k = 0; k < 5; ++k)
        if (!find_field(b, t, kFieldCarry[k], 16, &f_items[k]) || !find_field(b, t, kFieldDrop[k], 4, &f_drops[k])) return d;
    Grow e(d.data(), d.size());
    for (const uint64_t rec : t.records()) {
        const char* pid = b.string(rec + f_person);
        const auto ri = pid ? g_class_records.find(pid) : g_class_records.end();
        if (ri == g_class_records.end()) continue;
        const ClassRecord& r = ri->second;
        const uint8_t army = b.u8(rec + f_army);
        if (army == kPlayerArmy && r.base) continue;
        std::vector<std::string> items;
        for (uint32_t o : f_items) items.push_back(b.string(rec + o) ? b.string(rec + o) : "");
        std::vector<size_t> slots;
        for (size_t i = 0; i < 5; ++i)
            if (is_class_weapon(items[i])) slots.push_back(i);
        // the key names the weapons only: the spells' edit of the same map (first) changes the spell items
        std::string key = std::string("carry|") + pid + "|";
        for (size_t k = 0; k < slots.size(); ++k) key += (k ? "|" : "") + std::to_string(slots[k]) + ":" + items[slots[k]];
        uint64_t s = seed ^ kClassSalt ^ fnv1a64_str(key);
        std::vector<std::string> now = items;
        counts[0] += new_items(s, now, r.job, r.ranks, r.boons, true, true);
        for (size_t k = 0; k < 5; ++k)
            if (now[k] != items[k]) e.set_ptr(rec + f_items[k], now[k]);
        if (army != kPlayerArmy) {
            bool had = false;
            for (size_t i : slots) had = had || b.u32(rec + f_drops[i]) != 0;
            size_t first = 5;
            for (size_t i = 0; i < 5 && first == 5; ++i)
                if (is_class_weapon(now[i])) first = i;
            if (!had && first < 5 && splitmix64(s) % kDropOdds == 0) {
                e.set_u32(rec + f_drops[first], 1);
                ++counts[1];
            }
        }
        const char* mount = b.string(rec + f_mount);
        if (mount) {
            const auto rk = g_jobs.ride_kind.find(mount);
            if ((rk == g_jobs.ride_kind.end() ? -1 : rk->second) != g_jobs.mount_kind(r.job)) {
                std::memset(e.data().data() + rec + f_mount, 0, 8);
                e.clear_ptr(rec + f_mount);
                ++counts[2];
            }
        }
    }
    return counts[0] || counts[1] || counts[2] ? e.build() : d;
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
