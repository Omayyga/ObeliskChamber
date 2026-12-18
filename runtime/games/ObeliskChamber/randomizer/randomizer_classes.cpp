// SPDX-License-Identifier: GPL-3.0-or-later
// Classes ([fefw] randomize_classes): Job.bin, Person.bin, Dispos/*.bin, and Item.bin read. randomizer/classes.py in Python, which says
// how and why: one draw per character (boons and banes, then a class line weighted by them), carried through all its records, the named
// bosses outside the pool too; starting and boss weapons drawn again so every unit can wield what it carries; the class-change bans
// lifted.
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
constexpr const char* kFieldPlan = "\xe6\x88\x90\xe9\x95\xb7\xe3\x83\xaa\xe3\x82\xb9\xe3\x83\x88";   // 成長リスト (Person.bin's GLID, Growth.bin's table)
constexpr const char* kFieldCategory = "\xe3\x82\xab\xe3\x83\x86\xe3\x82\xb4\xe3\x83\xaa";   // カテゴリ
constexpr uint8_t kPlanClasses = 0;   // a class plan's rows: カテゴリ 0, the class at each level
constexpr const char* kCommoner = "JID_\xe7\x84\xa1\xe8\x81\xb7";   // JID_無職
constexpr const char* kElephant = "JID_\xe6\x88\xa6\xe8\xb1\xa1\xe5\x85\xb5";   // JID_戦象兵
constexpr const char* kDismountSuffix = "\xe4\xb8\x8b\xe9\xa6\xac";   // 下馬
constexpr const char* kFieldTier = "\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xaf";   // ランク
constexpr const char* kFieldLower = "\xe4\xb8\x8b\xe7\xb4\x9a\xe8\x81\xb7";   // 下級職
constexpr const char* kFieldUpper = "\xe4\xb8\x8a\xe7\xb4\x9a\xe8\x81\xb7";   // 上級職
constexpr const char* kFieldTwin = "\xe4\xb8\x8b\xe9\xa6\xac\xe5\x85\x88";   // 下馬先
constexpr const char* kFieldFamily = "\xe7\xb3\xbb\xe7\xb5\xb1";   // 系統
constexpr const char* kFieldOwnWeapons = "\xe5\xb0\x82\xe7\x94\xa8\xe8\xa3\x85\xe5\x82\x99";   // 専用装備
constexpr const char* kFieldSize = "\xe5\x8d\xa0\xe6\x9c\x89\xe3\x82\xb5\xe3\x82\xa4\xe3\x82\xba";   // 占有サイズ (2: a 2x2 class)
constexpr const char* kFieldPlaceX = "\xe9\x85\x8d\xe7\xbd\xae" "X";   // 配置X
constexpr const char* kFieldPlaceZ = "\xe9\x85\x8d\xe7\xbd\xae" "Z";   // 配置Z
constexpr const char* kFieldPlaceSize = "\xe3\x82\xb5\xe3\x82\xa4\xe3\x82\xba";   // サイズ (a map placement's: 2 for a 2x2 slot)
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
constexpr uint8_t kMasterTier = 4, kDivineTier = 5, kAdvancedTier = 3;
// The line's top (randomizer/classes.py EXTRA_ADVANCED, WHITE_MASTER, WHITE_DIVINE, PULL_BASE, BALANCE: owner, 2026-12-10, plan P1f)
const std::pair<const char*, const char*> kExtraAdvanced[] = {
    {"JID_\xe3\x83\x8f\xe3\x82\xa4\xe3\x82\xa8\xe3\x83\x94\xe3\x82\xbf\xe3\x83\x95", "JID_\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xac\xe3\x82\xb9\xe3\x83\x88\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x88"},   // JID_ハイエピタフ -> JID_フォレストナイト
    {"JID_\xe8\xa6\x9a\xe8\x80\x85", "JID_\xe3\x82\xa6\xe3\x82\xa1\xe3\x83\x86\xe3\x82\xb9"},   // JID_覚者 -> JID_ウァテス
    {"JID_\xe3\x82\xbb\xe3\x83\xbc\xe3\x83\xac", "JID_\xe3\x82\xab\xe3\x82\xbf\xe3\x83\x95\xe3\x83\xa9\xe3\x82\xaf\xe3\x83\x88"},   // JID_セーレ -> JID_カタフラクト
    {"JID_\xe3\x83\x89\xe3\x83\xa9\xe3\x82\xb4\xe3\x83\xb3\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", "JID_\xe3\x82\xa6\xe3\x82\xa9\xe3\x83\xbc\xe3\x83\xaa\xe3\x82\xa2\xe3\x83\xbc"},   // JID_ドラゴンマスター -> JID_ウォーリアー
};
constexpr size_t kWhite = 6;
constexpr int kWhiteMaster = 2, kWhiteDivine = 3;
constexpr uint64_t kPullBase = 10, kPullMatch = 20;
const std::pair<const char*, uint64_t> kBalance[] = {
    {"JID_\xe3\x82\xb7\xe3\x83\x89\xe3\x83\xbc", 25},   // JID_シドー
    {"JID_\xe3\x82\xb9\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x91\xe3\x83\xbc", 103},   // JID_スナイパー
    {"JID_\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xac\xe3\x82\xb9\xe3\x83\x88\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x88", 25},   // JID_フォレストナイト
    {"JID_\xe3\x83\xac\xe3\x83\xb3\xe3\x82\xb8\xe3\x83\xa3\xe3\x83\xbc", 233},   // JID_レンジャー
    {"JID_\xe8\xb8\x8a\xe3\x82\x8a\xe5\xad\x90", 282},   // JID_踊り子
    {"JID_\xe3\x82\xac\xe3\x83\xbc\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa2\xe3\x83\xb3", 400},   // JID_ガーディアン
    {"JID_\xe3\x83\x98\xe3\x83\xb4\xe3\x82\xa3\xe3\x82\xa2\xe3\x83\xbc\xe3\x83\x9e\xe3\x83\xbc", 131},   // JID_ヘヴィアーマー
    {"JID_\xe3\x82\xa6\xe3\x82\xa9\xe3\x83\xbc\xe3\x83\xaa\xe3\x82\xa2\xe3\x83\xbc", 28},   // JID_ウォーリアー
    {"JID_\xe9\x8d\x9b\xe5\x86\xb6\xe5\xb8\xab", 400},   // JID_鍛冶師
    {"JID_\xe3\x82\xa6\xe3\x82\xa1\xe3\x83\x86\xe3\x82\xb9", 51},   // JID_ウァテス
    {"JID_\xe3\x83\x93\xe3\x82\xb7\xe3\x83\xa7\xe3\x83\x83\xe3\x83\x97", 27},   // JID_ビショップ
    {"JID_\xe3\x83\x90\xe3\x83\xbc\xe3\x83\x87\xe3\x82\xa3\xe3\x83\xb3\xe3\x82\xac\xe3\x83\xbc", 49},   // JID_バーディンガー
    {"JID_\xe3\x82\xab\xe3\x82\xbf\xe3\x83\x95\xe3\x83\xa9\xe3\x82\xaf\xe3\x83\x88", 60},   // JID_カタフラクト
    {"JID_\xe3\x83\x88\xe3\x83\xab\xe3\x83\x90\xe3\x83\x89\xe3\x83\xbc\xe3\x83\xab", 400},   // JID_トルバドール
    {"JID_\xe3\x82\xab\xe3\x83\xa9\xe3\x83\x89\xe3\x83\xaa\xe3\x82\xaa\xe3\x82\xb9", 400},   // JID_カラドリオス
    {"JID_\xe3\x83\x89\xe3\x83\xa9\xe3\x82\xb0\xe3\x83\xbc\xe3\x83\xb3", 25},   // JID_ドラグーン
    {"JID_\xe6\x88\xa6\xe8\xb1\xa1\xe5\x85\xb5", 208},   // JID_戦象兵
    {"JID_\xe3\x82\xbd\xe3\x83\xbc\xe3\x83\x89\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", 400},   // JID_ソードマスター
    {"JID_\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc\xe3\x82\xa2\xe3\x83\xbc\xe3\x83\x81", 25},   // JID_マスターアーチ
    {"JID_\xe3\x83\x9b\xe3\x83\xbc\xe3\x83\xaa\xe3\x83\xbc\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xb5\xe3\x83\xbc", 25},   // JID_ホーリーランサー
    {"JID_\xe3\x83\x8f\xe3\x82\xa4\xe3\x82\xa8\xe3\x83\x94\xe3\x82\xbf\xe3\x83\x95", 350},   // JID_ハイエピタフ
    {"JID_\xe3\x83\x9c\xe3\x82\xa6\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x88", 99},   // JID_ボウナイト
    {"JID_\xe3\x82\xb7\xe3\x83\xa3\xe3\x83\x89\xe3\x83\xbc\xe3\x82\xb7\xe3\x83\xbc\xe3\x82\xab\xe3\x83\xbc", 25},   // JID_シャドーシーカー
    {"JID_\xe3\x83\x88\xe3\x83\xaa\xe3\x83\x83\xe3\x82\xaf\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", 83},   // JID_トリックスター
    {"JID_\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", 25},   // JID_バトルマスター
    {"JID_\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xbc\xe3\x83\x88\xe3\x83\xac\xe3\x82\xb9", 25},   // JID_フォートレス
    {"JID_\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe3\x83\xa2\xe3\x83\xb3\xe3\x82\xaf", 400},   // JID_バトルモンク
    {"JID_\xe3\x83\x89\xe3\x83\xab\xe3\x82\xa4\xe3\x83\x89", 400},   // JID_ドルイド
    {"JID_\xe3\x83\xaf\xe3\x82\xa4\xe3\x82\xba\xe3\x83\x9e\xe3\x83\xb3", 284},   // JID_ワイズマン
    {"JID_\xe8\xa6\x9a\xe8\x80\x85", 126},   // JID_覚者
    {"JID_\xe3\x82\xaa\xe3\x83\xaa\xe3\x83\x8f\xe3\x83\xab\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa2", 400},   // JID_オリハルディア
    {"JID_\xe3\x82\xb0\xe3\x83\xac\xe3\x83\xbc\xe3\x83\x88\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x88", 400},   // JID_グレートナイト
    {"JID_\xe3\x82\xbb\xe3\x83\xbc\xe3\x83\xac", 105},   // JID_セーレ
    {"JID_\xe3\x83\xb4\xe3\x82\xa1\xe3\x83\xab\xe3\x82\xad\xe3\x83\xa5\xe3\x83\xaa\xe3\x82\xa6\xe3\x83\xa0", 25},   // JID_ヴァルキュリウム
    {"JID_\xe3\x83\x90\xe3\x82\xa4\xe3\x83\xb4\xe3\x83\xbb\xe3\x82\xab\xe3\x83\x8f", 34},   // JID_バイヴ・カハ
    {"JID_\xe8\x81\x96\xe5\xa4\xa9\xe7\xbf\xbc\xe5\x85\xb5", 400},   // JID_聖天翼兵
    {"JID_\xe3\x83\x89\xe3\x83\xa9\xe3\x82\xb4\xe3\x83\xb3\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", 53},   // JID_ドラゴンマスター
    {"JID_\xe3\x82\xb6\xe3\x83\xbb\xe3\x83\x96\xe3\x83\xac\xe3\x82\xa4\xe3\x83\x89", 135},   // JID_ザ・ブレイド
    {"JID_\xe3\x82\xb6\xe3\x83\xbb\xe3\x82\xab\xe3\x83\xa9\xe3\x83\x9f\xe3\x83\x86\xe3\x82\xa3", 106},   // JID_ザ・カラミティ
    {"JID_\xe3\x82\xb6\xe3\x83\xbb\xe3\x83\x88\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\x87\xe3\x83\xb3\xe3\x83\x88", 66},   // JID_ザ・トライデント
    {"JID_\xe3\x82\xb8\xe3\x83\xbb\xe3\x82\xa2\xe3\x83\x97\xe3\x82\xb5\xe3\x83\xa9\xe3\x82\xb9", 241},   // JID_ジ・アプサラス
    {"JID_\xe3\x82\xb8\xe3\x83\xbb\xe3\x82\xa8\xe3\x82\xbf\xe3\x83\xbc\xe3\x83\x8a\xe3\x83\xab", 180},   // JID_ジ・エターナル
    {"JID_\xe3\x82\xb6\xe3\x83\xbb\xe3\x82\xb4\xe3\x83\x83\xe3\x83\x89\xe3\x83\x8f\xe3\x83\xb3\xe3\x83\x89", 72},   // JID_ザ・ゴッドハンド
    {"JID_\xe3\x82\xb8\xe3\x83\xbb\xe3\x82\xa2\xe3\x83\xb4\xe3\x82\xa1\xe3\x82\xbf\xe3\x83\xbc\xe3\x83\xab", 50},   // JID_ジ・アヴァタール
    {"JID_\xe3\x82\xb6\xe3\x83\xbb\xe3\x82\xad\xe3\x83\xa3\xe3\x83\x90\xe3\x83\xaa\xe3\x82\xa2\xe3\x83\xbc", 67},   // JID_ザ・キャバリアー
};
constexpr uint32_t kNotDrawnFlags = 0x4 | 0x100 | 0x4000;
constexpr uint32_t kSignatureFlags = 0x2 | 0x400 | 0x4000;   // special weapons: The Nameless, the lords' and unique ones, their copies
constexpr uint64_t kDropOdds = 20;
// A weapon a magic-only unit cannot use becomes a random usable item (owner, 2026-12-17; randomizer/classes.py MAGIC_ONLY_WEIGHTS): the
// item pool's weighted draw by these per mille (weapons, equipment, consumables, materials, valuables, class items: class items rare)
constexpr uint32_t kMagicOnlyWeights[6] = {0, 200, 200, 0, 0, 5};
constexpr uint64_t kMagicOnlyDrop = 30;   // % of the time an enemy drops such an item when it is not a class item (a class item: always)
constexpr uint8_t kERank = 1;   // the E rank a unit gets in its class's best weapon type when it has none it can use
// Upgrade levels by story stage (randomizer/classes.py STAGE_ODDS): {level, weight out of 100} per stage 1-5; level 4 is "4 and up"
const std::vector<std::pair<int, uint64_t>> kStageOdds[] = {
    {}, {{0, 100}}, {{0, 70}, {1, 25}, {2, 5}}, {{0, 35}, {1, 30}, {2, 25}, {3, 10}}, {{0, 15}, {1, 15}, {2, 20}, {3, 20}, {4, 30}},
    {{1, 30}, {2, 20}, {3, 20}, {4, 30}}};   // 5: the Prologue, never plain (owner, 2026-12-01)
constexpr int kStageChapter = 8;        // Part 1 from this chapter on is stage 2 (owner; randomizer/classes.py STAGE_CHAPTER)
constexpr uint8_t kPrologueStage = 5;   // the Prologue's (classes.py PROLOGUE)
constexpr uint8_t kPlainStage = 1;      // plain weapons only (classes.py PLAIN_STAGE)
// Prologue Ch. 2's Flame Lords: their drawn weapons stay plain (owner, 2026-12-06: the chapter was still too hard)
const char* const kPlainWeaponRecords[] = {
    "PID_SC00_05_\xe3\x82\xab\xe3\x82\xa4",                                     // PID_SC00_05_カイ
    "PID_SC00_05_\xe3\x83\x87\xe3\x82\xa3\xe3\x83\xbc\xe3\x83\x88\xe3\x83\xaa\xe3\x83\x92",   // PID_SC00_05_ディートリヒ
    "PID_SC00_05_\xe3\x82\xbb\xe3\x82\xaa\xe3\x83\x89\xe3\x83\xa9",                 // PID_SC00_05_セオドラ
    "PID_SC00_05_\xe3\x83\xac\xe3\x83\x80",                                     // PID_SC00_05_レダ
};
constexpr const char* kUpgradeMark = "\xef\xbc\x8b";   // ＋ (a forged copy: IID_鉄の剣＋１)
// A story variant of a weapon (its key has this mark: IID_ウゴウの弓（SC11_09強）, Ugo's Bow with range 2-20): enemies may draw it, the
// player never gets it (owner, 2026-12-06): pick_weapon(player) leaves it out for the story gifts, every starting item (recruits and
// player-side story units carry theirs), the player's side on the maps and an enemy that drops a weapon; a drop is never added on it
constexpr const char* kVariantMark = "\xef\xbc\x88";   // （
// Each story map's stage and each recruit's join stage (randomizer/classes.py MAP_STAGES, RECRUIT_STAGES; generated from them)
const std::pair<const char*, uint8_t> kMapStages[] = {
    {"BD11_00", 1}, {"BD11_02", 1}, {"BD11_08", 1}, {"BD12_02", 1}, {"BD12_04", 1}, {"BD12_06", 1}, {"BD12_07", 1}, {"BD13_04", 1},
    {"BD13_05", 1}, {"BD14_02", 1}, {"BD15_08", 1}, {"DN11_00", 1}, {"DN12_00", 1}, {"DN14_00", 1}, {"SC11_01", 1}, {"SC11_03", 1},
    {"SC11_04", 1}, {"SC11_05", 1}, {"SC11_06", 1}, {"SC11_07", 1}, {"SC11_09", 1}, {"SC12_00", 1}, {"SC12_01", 1}, {"SC12_03", 1},
    {"SC12_06", 1}, {"SC12_08", 1}, {"SC12_09", 1}, {"SC12_10", 1}, {"SC13_00", 1}, {"SC13_01", 1}, {"SC13_02", 1}, {"SC13_03", 1},
    {"SC13_04", 1}, {"SC13_06", 1}, {"SC13_07", 1}, {"SC13_08", 1}, {"SC14_00", 1}, {"SC14_01", 1}, {"SC14_03", 1}, {"SC14_05", 1},
    {"SC14_06", 1}, {"SC14_08", 1}, {"SC14_09", 1}, {"WD11_08", 1}, {"WD14_02", 1}, {"WD16_06", 1}, {"BD11_10", 2}, {"BD11_12", 2},
    {"BD12_13", 2}, {"BD12_16", 2}, {"BD14_10", 2}, {"DN13_00", 2}, {"SC11_10", 2}, {"SC11_11", 2}, {"SC11_12", 2}, {"SC11_13", 2},
    {"SC11_14", 2}, {"SC12_12", 2}, {"SC12_14", 2}, {"SC12_15", 2}, {"SC12_16", 2}, {"SC12_17", 2}, {"SC13_09", 2}, {"SC13_10", 2},
    {"SC13_11", 2}, {"SC13_12", 2}, {"SC13_13", 2}, {"SC14_11", 2}, {"SC14_12", 2}, {"SC14_13", 2}, {"SC14_14", 2}, {"SC14_15", 2},
    {"SCXX_00", 2}, {"SCXX_01", 2}, {"SCXX_02", 2}, {"SCXX_03", 2}, {"SCXX_04", 2}, {"SCXX_05", 2}, {"SCXX_06", 2}, {"SCXX_07", 2},
    {"SCXX_08", 2}, {"WD15_11", 2}, {"DN20_00", 3}, {"SC30_00", 3}, {"SC30_01", 3}, {"SC30_03", 3}, {"SC30_05", 3}, {"SC30_06", 3},
    {"SC30_07", 3}, {"SC30_08", 3}, {"DN30_00", 4}, {"SC00_06", 4}, {"SC00_07", 4}, {"SC00_08", 4}, {"SC00_09", 4}, {"SC00_10", 4},
    {"SC00_11", 4}, {"SC00_12", 4}, {"SC00_13", 4}, {"SC00_14", 4}, {"SC00_15", 4}, {"SC00_16", 4}, {"DN00_00", 5}, {"SC00_00", 5},
    {"SC00_01", 5}, {"SC00_02", 5}, {"SC00_03", 5}, {"SC00_04", 5}, {"SC00_05", 5},
};
const std::pair<const char*, uint8_t> kRecruitStages[] = {
    {"Gat", 2}, {"Max", 2}, {"Dan", 2}, {"Lou", 2}, {"Sim", 2}, {"Fia", 2}, {"Sol", 2}, {"Mar", 2},
    {"Aur", 2}, {"Pep", 2}, {"Ven", 2}, {"Jas", 2}, {"Ale", 2}, {"Ann", 2}, {"Kra", 2}, {"Zen", 2},
    {"Znz", 2}, {"Qui", 2}, {"Dag", 3}, {"Lyr", 3}, {"Gil", 3}, {"Lin", 3}, {"Asw", 4}, {"Gra", 4},
    {"Tah", 4}, {"Cir", 4}, {"Che", 4}, {"Shi", 4}, {"Hyo", 4}, {"Bou", 4}, {"Ma\xef\xbd\x84", 4}, {"Ara", 4},
    {"Hno", 4}, {"Ban", 4}, {"Bre", 4}, {"Dra", 4}, {"Coh", 4}, {"Mhm", 4}, {"Kou", 5}, {"Tro", 5},
    {"Ism", 5},
};
constexpr uint8_t kPlayerArmy = 0;
constexpr uint8_t kLarge = 2;   // Job.bin 占有サイズ of a 2x2 class; a map placement's サイズ for a 2x2 slot
// The Prologue's fixed deploy maps (no preparation screen; randomizer/classes.py ROOM_MAPS) and the records that fill their open player
// slots: a player placement there whose unit will have a 2x2 class (its own record's, or for an open slot one of those) gets サイズ
// kLarge, as the game spawns a 2x2 unit only in a 2x2 slot (owner's test 2026-12-06: moved but unmarked, Troy still did not spawn).
struct RoomMap {
    const char* map;
    const char* fill[2];
};
const RoomMap kRoomMaps[] = {
    {"SC00_04", {nullptr, nullptr}},
    {"SC00_05", {"PID_\xe3\x83\x88\xe3\x83\xad\xe3\x82\xa4\xe3\x82\xa2",               // PID_トロイア
                 "PID_\xe3\x82\xb3\xe3\x82\xa6\xe3\x82\xab"}},                            // PID_コウカ
};
// Where such a unit would have no room (randomizer/classes.py ROOM_MOVES): a 2x2 unit takes its slot and the tiles at +x and +z. The
// placement (its PID, or "" for an open slot) moves from `at` to `to` only when one of the records `needs` has a 2x2 class.
struct RoomMove {
    const char* map;
    const char* pid;
    int at_x, at_z, to_x, to_z;
    const char* needs[2];
};
const RoomMove kRoomMoves[] = {
    {"SC00_04", "PID_\xe3\x82\xb3\xe3\x82\xa6\xe3\x82\xab", 15, 21, 15, 22,   // PID_コウカ: Eshmel's 2x2 would cover Hong Hua
     {"PID_\xe3\x82\xa4\xe3\x82\xb7\xe3\x83\xa5\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\xab", nullptr}},   // PID_イシュマール
    {"SC00_05", "", 11, 29, 10, 29,                                                   // an open slot beside Eshmel at (12, 29)
     {"PID_\xe3\x83\x88\xe3\x83\xad\xe3\x82\xa4\xe3\x82\xa2",               // PID_トロイア
      "PID_\xe3\x82\xb3\xe3\x82\xa6\xe3\x82\xab"}},                            // PID_コウカ
};
constexpr const char* kEshmelIdent = "Ism";
// The route lords: each route's certification tutorial has its lord take the Beginner exam, so their base records stay Commoner, in a
// standing drawn from kStandings (Person.bin 身分 1-3: the name JID_無職 shows; randomizer/classes.py EXAM_LORDS, STANDINGS)
const char* const kExamLords[] = {"Kai", "Dit", "Seo", "Led"};
const char* const kStandings[] = {"Commoner", "Noble", "God"};
constexpr const char* kFieldStanding = "\xe8\xba\xab\xe5\x88\x86";   // 身分
// The recruits who start in a Master class (owner, 2026-12-17, option B: their Master about even, steered by the boons alone): Troy and
// Tahounia draw the Master first (draw_character; randomizer/classes.py MASTER_STARTERS)
const char* const kMasterStarters[] = {"Tro", "Tah"};
// The named bosses outside the pool whose classes change too (owner, 2026-12-05): generic looks, so never swapped. With an identifier:
// Harrison, Gervasio, Huver, Ianuarius, Vinicius, Jarcham; with none, one record each (a draw each, by PID): Nero, Whill, Tarek, Idi.
const char* const kBossIdents[] = {"Har", "Ger", "Hoo", "Jan", "Win", "Yas"};
const char* const kBossRecords[] = {
    "PID_SC11_01_\xe3\x83\x8d\xe3\x83\xad",                                          // PID_SC11_01_ネロ
    "PID_SC11_03_\xe3\x83\x9c\xe3\x82\xb9",                                          // PID_SC11_03_ボス
    "PID_SC12_00_\xe3\x83\x96\xe3\x83\xaa\xe3\x82\xac\xe3\x83\xb3\xe3\x83\x89_boss",    // PID_SC12_00_ブリガンド_boss
    "PID_SC13_02_\xe7\x9b\x97\xe8\xb3\x8a\xe9\xa0\xad",                                // PID_SC13_02_盗賊頭
};
constexpr uint64_t kClassSalt = 0x434C4153534553ull;   // "CLASSES"

// ---- Job.bin: the classes (randomizer/classes.py Jobs) ---------------------------------------------------------------------------------
struct ClassJob {
    std::string key, lower, upper, twin, mount;
    uint8_t tier = 0, sex = 0, family = 0, size = 1;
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
    uint32_t f_tier, f_sex, f_lower, f_upper, f_twin, f_mount, f_family, f_own, f_size, f_kind, apt[kTypes], least[kTypes];
    if (!find_table(b, kTableJob, &t) || !find_field(b, t, kFieldTier, 1, &f_tier) || !find_field(b, t, kFieldGender, 1, &f_sex) ||
        !find_field(b, t, kFieldLower, 8, &f_lower) || !find_field(b, t, kFieldUpper, 8, &f_upper) || !find_field(b, t, kFieldTwin, 8, &f_twin) ||
        !find_field(b, t, kFieldMount, 16, &f_mount) || !find_field(b, t, kFieldFamily, 1, &f_family) ||
        !find_field(b, t, kFieldOwnWeapons, 16, &f_own) || !find_field(b, t, kFieldSize, 1, &f_size) || !find_table(b, kTableRide, &rt) ||
        !find_field(b, rt, kFieldItemKind, 1, &f_kind))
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
        j.tier = b.u8(r + f_tier), j.sex = b.u8(r + f_sex), j.family = b.u8(r + f_family), j.size = b.u8(r + f_size);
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
    const bool read = b.open(file->data, file->size) && read_jobs(b, &g_jobs);
    if (g_set.stats || g_set.growths) read_stat_jobs(file->data, file->size);   // randomizer_stats.cpp (modifiers, flat bonuses)
    if (!g_set.classes) return;
    if (!read || !find_table(b, kTableJob, &t) || !find_field(b, t, kFieldBans, 16, &f_bans)) {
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
    std::map<int, size_t> copies;   // a plain weapon's drawn forged copies: level -> index into the list
    bool drawn() const { return kind < kWeaponKinds && !skill && !(flags & kNotDrawnFlags); }
    bool signature() const { return skill || (flags & kSignatureFlags); }
    bool variant() const { return key.find(kVariantMark) != std::string::npos; }   // a story variant: for enemies only
    // a unit of class `j` with `ranks` can attack with it: its ranks, and a type the class can use (aptitude >= 0) or the class's own
    bool usable(const ClassJob& j, const uint8_t* ranks) const {
        if (kind >= kWeaponKinds) return std::find(j.own.begin(), j.own.end(), key) != j.own.end();
        return j.apt[kind] >= 0 && wieldable(ranks);
    }
    bool wieldable(const uint8_t* ranks) const {
        for (size_t i = 0; i < kTypes; ++i)
            if (need[i] && ranks[i] < need[i]) return false;
        return true;
    }
};
struct ClassWeapons {
    std::vector<ClassWeapon> list;
    std::unordered_map<std::string, size_t> by_key;
    std::vector<size_t> pool[kWeaponKinds];   // the plain weapons a draw picks from: indices into list, file order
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
        if (w.list[i].drawn() && w.list[i].key.find(kUpgradeMark) == std::string::npos) w.pool[w.list[i].kind].push_back(i);
    // each forged copy (key = plain key + ＋ + a full-width digit) on its plain weapon
    const std::string mark = kUpgradeMark;
    for (size_t i = 0; i < w.list.size(); ++i) {
        const ClassWeapon& c = w.list[i];
        const size_t at = c.key.rfind(mark);
        if (!c.drawn() || at == std::string::npos) continue;
        const std::string digits = c.key.substr(at + mark.size());
        if (digits.size() != 3 || static_cast<uint8_t>(digits[0]) != 0xEF || static_cast<uint8_t>(digits[1]) != 0xBC) continue;
        const int d = static_cast<uint8_t>(digits[2]) - 0x90;   // ０-９: EF BC 90-99
        const auto b = w.by_key.find(c.key.substr(0, at));
        if (d < 0 || d > 9 || b == w.by_key.end() || !w.list[b->second].drawn()) continue;
        w.list[b->second].copies[d] = i;
    }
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

// randomizer/classes.py pick_by(): the index of one of the weights ws, drawn (the last when none is reached)
size_t pick_by(uint64_t& s, const std::vector<uint64_t>& ws) {
    uint64_t total = 0;
    for (uint64_t w : ws) total += w;
    uint64_t r = splitmix64(s) % total;
    for (size_t i = 0; i < ws.size(); ++i) {
        if (r < ws[i]) return i;
        r -= ws[i];
    }
    return ws.size() - 1;
}

// randomizer/classes.py aptitude_total(): what a class's boons can pull on
uint64_t aptitude_total(const ClassJob& j) {
    uint64_t t = 0;
    for (size_t i = 0; i < kTypes; ++i)
        if (i != kSpecial) t += static_cast<uint64_t>(std::max(0, j.apt[i]));
    return t;
}

// randomizer/classes.py tier_mean(): (numerator, denominator) of a tier's mean aptitude_total() (Master: and the Elephant Rider)
std::pair<uint64_t, uint64_t> tier_mean(const ClassJobs& jobs, uint8_t tier) {
    uint64_t sum = 0, n = 0;
    for (const ClassJob& j : jobs.list)
        if (jobs.drawable(j.key) && (j.tier == tier || (tier == kMasterTier && j.key == kElephant))) sum += aptitude_total(j), ++n;
    return {sum, n};
}

// randomizer/classes.py pull(): a class's boon pull, in tenths
uint64_t class_pull(const ClassJob& j, const std::pair<uint64_t, uint64_t>& mean, const ClassDraw& d) {
    int g = 0;
    for (size_t i : d.boons) g += std::max(0, j.apt[i]);
    for (size_t i : d.banes) g -= std::max(0, j.apt[i]);
    if (g <= 0) return kPullBase;
    return kPullBase + kPullMatch * static_cast<uint64_t>(g) * mean.first / (aptitude_total(j) * mean.second);
}

// randomizer/classes.py linked(): Job.bin links `low` below `up`
bool class_linked(const ClassJob& up, const ClassJob& low) { return up.lower == low.key || low.upper == up.key; }

struct TopLine {
    const ClassJob *a, *m, *d;   // the Advanced class, the Master (the Elephant Rider's own line: itself), the Divine
};

// randomizer/classes.py top_lines(): every line a character may draw, in the same order
std::vector<TopLine> top_lines(const ClassJobs& jobs, bool female) {
    auto tier = [&](uint8_t t) {
        std::vector<const ClassJob*> out;
        for (const ClassJob& j : jobs.list)
            if (jobs.drawable(j.key) && j.tier == t && (j.sex != kFemaleSex || female)) out.push_back(&j);
        return out;
    };
    const std::vector<const ClassJob*> advs = tier(kAdvancedTier), divs = tier(kDivineTier);
    auto in = [](const std::vector<const ClassJob*>& v, const ClassJob* j) { return std::find(v.begin(), v.end(), j) != v.end(); };
    std::vector<TopLine> out;
    for (const ClassJob* m : tier(kMasterTier)) {
        std::vector<const ClassJob*> below;
        for (const ClassJob* a : advs)
            if (class_linked(*m, *a)) below.push_back(a);
        for (const auto& [mk, ak] : kExtraAdvanced) {
            const ClassJob* extra = m->key == mk ? jobs.get(ak) : nullptr;
            if (extra && in(advs, extra) && !in(below, extra)) below.push_back(extra);
        }
        const bool white = m->apt[kWhite] >= kWhiteMaster &&
                           std::any_of(divs.begin(), divs.end(), [&](const ClassJob* d) { return class_linked(*d, *m); });
        for (const ClassJob* a : below) {
            std::vector<const ClassJob*> above;
            for (const ClassJob* d : divs)
                if (class_linked(*d, *m) || class_linked(*d, *a)) above.push_back(d);
            if (white)
                for (const ClassJob* d : divs)
                    if (!in(above, d) && d->apt[kWhite] >= kWhiteDivine) above.push_back(d);
            for (const ClassJob* d : above.empty() ? divs : above) out.push_back({a, m, d});
        }
    }
    const ClassJob* el = jobs.get(kElephant);
    if (el && in(advs, el))
        for (const ClassJob* d : divs) out.push_back({el, el, d});
    return out;
}

uint64_t class_balance(const std::string& key) {
    for (const auto& [k, f] : kBalance)
        if (key == k) return f;
    return 100;
}

// randomizer/classes.py line_weight(): BALANCE's factors times the pulls; the Elephant Rider's line counts it once
uint64_t line_weight(const TopLine& l, const std::pair<uint64_t, uint64_t> means[kDivineTier + 1], const ClassDraw& d) {
    uint64_t w = class_balance(l.a->key) * class_balance(l.d->key) * class_pull(*l.a, means[kAdvancedTier], d) *
                 class_pull(*l.d, means[kDivineTier], d);
    if (l.m != l.a) w *= class_balance(l.m->key) * class_pull(*l.m, means[kMasterTier], d);
    else w *= 100 * kPullBase;
    return w;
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
    // the line's top: one draw among top_lines() (plan P1f), then down the tree from its Advanced class
    const std::vector<TopLine> lines = top_lines(jobs, female);
    std::pair<uint64_t, uint64_t> means[kDivineTier + 1] = {};
    for (uint8_t t : {kAdvancedTier, kMasterTier, kDivineTier}) means[t] = tier_mean(jobs, t);
    std::vector<TopLine> pool = lines;
    if (std::any_of(std::begin(kMasterStarters), std::end(kMasterStarters), [&](const char* x) { return ident == x; })) {
        // the Master first, by its boon pull alone (the Elephant Rider's line counts as its Master), in top_lines() order
        std::vector<const ClassJob*> masters;
        for (const TopLine& l : lines)
            if (std::find(masters.begin(), masters.end(), l.m) == masters.end()) masters.push_back(l.m);
        std::vector<uint64_t> mw;
        for (const ClassJob* m : masters) mw.push_back(class_pull(*m, means[kMasterTier], d));
        const ClassJob* master = masters[pick_by(s, mw)];
        pool.clear();
        for (const TopLine& l : lines)
            if (l.m == master) pool.push_back(l);
    }
    std::vector<uint64_t> ws;
    for (const TopLine& l : pool) ws.push_back(line_weight(l, means, d));
    const TopLine top = pool[pick_by(s, ws)];
    d.line[kAdvancedTier] = top.a->key, d.line[kMasterTier] = top.m->key, d.line[kDivineTier] = top.d->key;
    const ClassJob* cur = top.a;
    for (uint8_t tier = 2; tier >= 1; --tier) {
        const std::vector<const ClassJob*> allowed = drawable(tier);
        std::vector<const ClassJob*> cands;
        for (const ClassJob* j : allowed)
            if (class_linked(*cur, *j)) cands.push_back(j);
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
    // a bane in a type the line needs (owner, 2026-12-01: a Ranger with a Bow bane) moves to a type the line does not need, nor a boon
    // or bane has; none left: it goes
    bool needed[kTypes] = {};
    for (int tier = 1; tier <= kDivineTier; ++tier)
        if (const ClassJob* j = jobs.get(d.line[tier]))
            for (size_t i = 0; i < kTypes; ++i)
                if (i != kSpecial && j->least[i]) needed[i] = true;
    constexpr size_t kGone = SIZE_MAX;
    auto has = [](const std::vector<size_t>& v, size_t i) { return std::find(v.begin(), v.end(), i) != v.end(); };
    for (size_t k = 0; k < d.banes.size(); ++k) {
        if (!needed[d.banes[k]]) continue;
        std::vector<size_t> free;
        for (size_t i = 0; i < kTypes; ++i)
            if (i != kSpecial && !needed[i] && !has(d.boons, i) && !has(d.banes, i)) free.push_back(i);
        d.banes[k] = free.empty() ? kGone : free[static_cast<size_t>(splitmix64(s) % free.size())];
    }
    d.banes.erase(std::remove(d.banes.begin(), d.banes.end(), kGone), d.banes.end());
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

// ---- story stages (randomizer/classes.py map_stage, record_stage, upgrade) ------------------------------------------------------------
uint8_t map_stage(std::string name) {
    if (ends_with_str(name, ".bin")) name.erase(name.size() - 4);
    if (ends_with_str(name, "_Display")) name.erase(name.size() - 8);
    for (const auto& [m, st] : kMapStages)
        if (name == m) return st;
    return 1;
}

uint8_t recruit_stage(const std::string& ident) {
    for (const auto& [i, st] : kRecruitStages)
        if (ident == i) return st;
    return 1;
}

// randomizer/classes.py weapon_stage(): kPlainStage for kPlainWeaponRecords, else `stage` (its record's or map's)
uint8_t weapon_stage(const std::string& pid, uint8_t stage) {
    const bool plain = std::find(std::begin(kPlainWeaponRecords), std::end(kPlainWeaponRecords), pid) != std::end(kPlainWeaponRecords);
    return plain ? kPlainStage : stage;
}

// a recruit's (base record) when it joins; a story record's, the map its PID names (PID_SC11_05_カイ); else its character's
uint8_t record_stage(const std::string& pid, const std::string& ident, bool base) {
    if (!base && pid.rfind("PID_", 0) == 0) {
        const std::string rest = pid.substr(4);
        const size_t a = rest.find('_'), b = a == std::string::npos ? a : rest.find('_', a + 1);
        const std::string head = rest.substr(0, 2);
        if (b != std::string::npos && (head == "SC" || head == "BD" || head == "WD" || head == "DN")) {
            const std::string m = rest.substr(0, b);
            for (const auto& [k, st] : kMapStages)
                if (m == k) return st;
        }
    }
    return recruit_stage(ident);
}

// randomizer/classes.py stage_of(): the story stage of a part and chapter (kStageOdds)
uint8_t stage_of(int part, int chapter) {
    if (part == 1) return chapter < kStageChapter ? 1 : 2;
    return part == 0 ? kPrologueStage : part == 2 ? 3 : part == 3 ? 4 : 1;
}

// An upgrade level drawn by kStageOdds for `stage` (4: "4 and up"); the first step of randomizer/classes.py upgrade()
int upgrade_level(uint64_t& s, uint8_t stage) {
    const auto& odds = kStageOdds[stage];
    uint64_t r = splitmix64(s) % 100;
    int level = odds.back().first;
    for (const auto& [lv, weight] : odds) {
        if (r < weight) {
            level = lv;
            break;
        }
        r -= weight;
    }
    return level;
}

// the copy of plain weapon `w` a draw at `stage` gives: its upgrade level by kStageOdds, the highest copy at or below it (4: any copy from
// ＋4, else the highest)
std::string upgrade(uint64_t& s, const ClassWeapon& w, uint8_t stage) {
    const int level = upgrade_level(s, stage);
    if (level >= 4) {
        std::vector<size_t> high;
        for (const auto& [n, i] : w.copies)
            if (n >= 4) high.push_back(i);
        if (!high.empty()) return g_weapons.list[high[static_cast<size_t>(splitmix64(s) % high.size())]].key;
    }
    const ClassWeapon* best = &w;
    for (const auto& [n, i] : w.copies)
        if (n <= level) best = &g_weapons.list[i];
    return best->key;
}

// randomizer/classes.py wield_kinds(): the weapon types a unit of class `job` with `ranks` draws its weapons from: the types its class
// needs that it has a rank in, else any type its class can use that it has a rank in; only the types with a weapon it can wield (but
// `exclude`'s plain weapons)
std::vector<size_t> wield_kinds(const std::string& job, const uint8_t* ranks, bool player, const std::set<std::string>* exclude = nullptr) {
    const ClassJob& j = *g_jobs.get(job);
    auto drawable = [&](size_t i) {
        return !(player && g_weapons.list[i].variant()) && !(exclude && exclude->count(g_weapons.list[i].key));
    };
    std::vector<size_t> kinds;
    for (size_t k = 0; k < kWeaponKinds; ++k)
        if (j.least[k] && ranks[k] && j.apt[k] >= 0) kinds.push_back(k);
    if (kinds.empty())
        for (size_t k = 0; k < kWeaponKinds; ++k)
            if (ranks[k] && j.apt[k] >= 0) kinds.push_back(k);
    std::vector<size_t> usable;
    for (size_t k : kinds)
        if (std::any_of(g_weapons.pool[k].begin(), g_weapons.pool[k].end(),
                        [&](size_t i) { return drawable(i) && g_weapons.list[i].wieldable(ranks); }))
            usable.push_back(k);
    return usable;
}

// randomizer/classes.py pick_weapon(): a plain weapon a unit of class `job` with `ranks` can wield, of the highest rank band in its type
// it can wield (its own level), or nullptr; with `player` (the story gifts), never a story variant; `only`: of that type, when it is one;
// `exclude`: plain weapons left out (a story gift's receiver's own)
const ClassWeapon* pick_weapon(uint64_t& s, const std::string& job, const uint8_t* ranks, const std::vector<size_t>& boons,
                               bool player = false, int only = -1, const std::set<std::string>* exclude = nullptr) {
    auto drawable = [&](size_t i) {
        return !(player && g_weapons.list[i].variant()) && !(exclude && exclude->count(g_weapons.list[i].key));
    };
    std::vector<size_t> usable = wield_kinds(job, ranks, player, exclude);
    if (usable.empty()) return nullptr;
    if (only >= 0 && std::find(usable.begin(), usable.end(), static_cast<size_t>(only)) != usable.end())
        usable = {static_cast<size_t>(only)};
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
        if (drawable(i) && g_weapons.list[i].wieldable(ranks)) band = std::max(band, g_weapons.list[i].need[kind]);
    std::vector<size_t> pool;
    for (size_t i : g_weapons.pool[kind])
        if (drawable(i) && g_weapons.list[i].wieldable(ranks) && g_weapons.list[i].need[kind] == band) pool.push_back(i);
    return &g_weapons.list[pool[static_cast<size_t>(splitmix64(s) % pool.size())]];
}

// a weapon a unit of class `job` with `ranks` can wield (pick_weapon; `player`: no story variant; `only`: of that type), upgraded by
// the story stage, or ""
std::string draw_weapon(uint64_t& s, const std::string& job, const uint8_t* ranks, const std::vector<size_t>& boons, uint8_t stage,
                        bool player, int only = -1) {
    const ClassWeapon* w = pick_weapon(s, job, ranks, boons, player, only);
    return w ? upgrade(s, *w, stage) : std::string();
}

// ---- story gifts (randomizer/gifts.py): what they read of the classes' data -----------------------------------------------------------
namespace {
// randomizer/gifts.py at_level(): a plain class weapon at `level`: its copy there, else its highest below, else itself
std::string class_at_level(const ClassWeapon& w, int level) {
    const ClassWeapon* best = &w;
    for (const auto& [n, i] : w.copies)
        if (level > 0 && n <= level) best = &g_weapons.list[i];
    return best->key;
}
}  // namespace

bool gift_classes_known() { return !g_jobs.list.empty() && g_weapons_known; }

// randomizer/gifts.py split_level()'s key: a forged copy's plain key (IID_鉄の剣＋３ -> IID_鉄の剣), any other key as it is
std::string plain_key(const std::string& key) {
    const std::string mark = kUpgradeMark;
    const size_t at = key.rfind(mark);
    if (at == std::string::npos) return key;
    const std::string d = key.substr(at + mark.size());
    if (d.size() != 3 || uint8_t(d[0]) != 0xEF || uint8_t(d[1]) != 0xBC || uint8_t(d[2]) < 0x90 || uint8_t(d[2]) > 0x99) return key;
    return key.substr(0, at);
}

// randomizer/gifts.py receivers(): each character's base record (its own model, none borrowed; the first) and every record's identifier
void gift_receivers(const std::vector<uint8_t>& person, std::unordered_map<std::string, GiftReceiver>* out,
                    std::unordered_map<std::string, std::string>* idents) {
    out->clear(), idents->clear();
    Bin b;
    PersonTable t;
    std::string why;
    uint32_t f_class = 0, f_items = 0, f_early = 0, rank[kTypes] = {}, apt[kTypes] = {};
    if (!b.open(person.data(), person.size()) || !find_person(b, &t, &why) || !find_field(b, t, kFieldClass, 16, &f_class) ||
        !find_field(b, t, kFieldStartItems, 16, &f_items) || !find_field(b, t, kFieldEarly, 16, &f_early))
        return;
    for (size_t i = 0; i < kTypes; ++i)
        if (!find_typed_field(b, t, kClassPersonRanks[i], "u8", &rank[i]) || !find_typed_field(b, t, kClassTypes[i], "s8", &apt[i])) return;
    for (uint32_t n = 0; n < t.count; ++n) {
        const uint64_t rec = t.rec(n);
        const char* ident = b.string(rec + t.f_ident);
        const char* pid = b.string(rec + 8);
        if (!ident) continue;
        if (pid) (*idents)[pid] = ident;
        if (out->count(ident) || !b.is_ptr(rec + t.f_aid) || b.is_ptr(rec + t.f_reuse)) continue;
        GiftReceiver r;
        r.job = b.string(rec + f_class) ? b.string(rec + f_class) : "";
        // randomizer/gifts.py receivers(): with the classes, a Commoner is a route lord waiting for its exam: its drawn Beginner class
        if (g_set.classes && r.job == kCommoner)
            for (const std::string& x : str_array(b, rec + f_early))
                if (!x.empty() && g_jobs.tier_of(x) > 0) {
                    r.job = x;
                    break;
                }
        for (size_t i = 0; i < kTypes; ++i) {
            r.ranks[i] = b.u8(rec + rank[i]);
            const uint8_t a = b.u8(rec + apt[i]);
            if (i != kSpecial && a > 0 && a < 128) r.boons.push_back(i);
        }
        for (const std::string& x : str_array(b, rec + f_items))
            if (!x.empty()) r.owned.insert(plain_key(x));
        // randomizer/classes.py apply_person's rule: no rank in any weapon type the class can use: E in its best one
        if (const ClassJob* j = g_jobs.get(r.job)) {
            int best = -1;
            bool any = false;
            for (size_t k = 0; k < kWeaponKinds; ++k) {
                if (j->apt[k] < 0) continue;
                if (best < 0 || j->apt[k] > j->apt[best]) best = static_cast<int>(k);
                any = any || r.ranks[k];
            }
            if (best >= 0 && !any) r.ranks[best] = kERank;
        }
        (*out)[ident] = std::move(r);
    }
}

// randomizer/gifts.py Gifts.draw(), a known receiver's part: a weapon it can wield at `level`, or "" (its class unknown, or none fits)
std::string gift_weapon(uint64_t& s, const GiftReceiver& r, int level) {
    if (!g_jobs.get(r.job)) return "";
    const ClassWeapon* w = pick_weapon(s, r.job, r.ranks, r.boons, true, -1, &r.owned);
    return w ? class_at_level(*w, level) : std::string();
}

// randomizer/gifts.py Gifts.supply(), a weapon's part: a plain weapon of `base`'s type and rank need (a ranged one, outer range >=
// `min_range`), at `level`; "" when it stays
std::string supply_weapon(uint64_t& s, const std::string& base, int level, uint8_t min_range,
                          const std::unordered_map<std::string, uint8_t>& range) {
    const ClassWeapon* plain = g_weapons.get(base);
    if (!plain || plain->kind >= kWeaponKinds) return "";
    const size_t k = plain->kind;
    const uint8_t band = plain->need[k];
    std::vector<size_t> cands;
    for (size_t i : g_weapons.pool[k]) {
        const auto it = range.find(g_weapons.list[i].key);
        if (g_weapons.list[i].need[k] == band && !g_weapons.list[i].variant() && (it == range.end() ? 0 : it->second) >= min_range)
            cands.push_back(i);
    }
    if (cands.empty()) return "";
    return class_at_level(g_weapons.list[cands[static_cast<size_t>(splitmix64(s) % cands.size())]], level);
}

// randomizer/classes.py new_items(): a special weapon stays, any other becomes the class's own or a random one; one is added when a special
// weapon stayed and nothing was drawn beside it, or (ensure) when none can be wielded. items: "" for an empty map slot. player: the
// weapons may end up with the player (no story variant). want: a weapon type the unit must carry (its forced combat arts' type,
// randomizer_arts.cpp), or -1: the first weapon drawn is of that type, else one of it is added. A weapon that cannot be drawn again (no
// type the unit can wield) becomes a random usable item (kMagicOnlyWeights) when the item pool is known; such a unit with no item that
// way gets one added beside a special weapon it cannot use, or (recruit: a playable character's base record) anyway. The slots that now
// hold such an item go in `swapped`. Returns how many weapons were drawn or added.
size_t new_items(uint64_t& s, std::vector<std::string>& out, const std::string& job, const uint8_t* ranks, const std::vector<size_t>& boons,
                 bool ensure, bool fixed, uint8_t stage, bool player, int want, std::vector<size_t>& swapped, bool recruit = false) {
    const ClassJob& j = *g_jobs.get(job);
    const std::vector<std::string> items = out;
    size_t changed = 0;
    std::vector<std::string> own = j.own;
    bool usable = false, kept = false, has_want = want < 0;
    for (size_t i = 0; i < items.size(); ++i) {
        if (!is_class_weapon(items[i])) continue;
        const ClassWeapon& w = *g_weapons.get(items[i]);
        if (w.signature()) {
            usable = usable || w.usable(j, ranks);
            has_want = has_want || (static_cast<int>(w.kind) == want && w.usable(j, ranks));
            kept = true;
            continue;
        }
        std::string n;
        if (!own.empty()) n = own.front(), own.erase(own.begin());
        else n = draw_weapon(s, job, ranks, boons, stage, player, has_want ? -1 : want);
        if (n.empty()) {
            if (pool_known()) out[i] = pool_weighted_by(s, kMagicOnlyWeights), swapped.push_back(i);
            continue;
        }
        out[i] = n;
        ++changed;
        usable = true;
        has_want = has_want || static_cast<int>(g_weapons.get(n)->kind) == want;
    }
    if (has_want && !(kept && !changed) && !(ensure && !usable)) return changed;
    std::string add = !has_want             ? draw_weapon(s, job, ranks, boons, stage, player, want)
                      : !j.own.empty() ? j.own.front()
                                       : draw_weapon(s, job, ranks, boons, stage, player);
    const bool item = add.empty();
    if (item) {
        // no weapon it can wield (magic only) and no item from a swap: one beside a special weapon it cannot use, or (recruit) anyway
        if (!pool_known() || !swapped.empty() || !((kept && !usable) || recruit)) return changed;
        add = pool_weighted_by(s, kMagicOnlyWeights);
    }
    size_t at = out.size();
    if (!fixed) {
        out.push_back(add);
    } else {
        const auto empty = std::find(out.begin(), out.end(), std::string());
        if (empty == out.end()) return changed;
        at = static_cast<size_t>(empty - out.begin());
        *empty = add;
    }
    if (item) {
        swapped.push_back(at);
        return changed;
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
// The class plans to remap (apply_person_classes -> edit_growth_plans, a late edit): GLID -> its character's draw; how many GLIDs two
// characters share (left as they are)
std::unordered_map<std::string, ClassDraw> g_plan_draws;
size_t g_plan_shared = 0;
bool g_plan_known = false;

std::vector<std::string> class_idents(bool kasumi) {
    std::vector<std::string> out(std::begin(kPool), std::end(kPool));
    out.push_back(kEshmelIdent);
    if (kasumi) out.push_back(kKasumiSlot);
    return out;
}

std::vector<std::string> boss_idents() { return {std::begin(kBossIdents), std::end(kBossIdents)}; }

// randomizer/classes.py boss_keys(): the bosses outside the pool, in draw order: kBossIdents, then kBossRecords (by PID)
std::vector<std::string> boss_keys() {
    std::vector<std::string> out = boss_idents();
    out.insert(out.end(), std::begin(kBossRecords), std::end(kBossRecords));
    return out;
}

bool is_boss_record(const std::string& key) {
    return std::find(std::begin(kBossRecords), std::end(kBossRecords), key) != std::end(kBossRecords);
}

// The stats' class-based mode (randomizer/stats.py apply_person): a character's drawn line (Beginner to Divine) and boons/banes, the
// same draw as apply_person_classes'; false when Job.bin was not read.
bool stats_class_line(uint64_t seed, const std::string& ident, bool female, std::vector<std::string>* line, std::vector<size_t>* boons,
                      std::vector<size_t>* banes) {
    if (!g_jobs_known) return false;
    const ClassDraw dr = draw_character(seed, ident, g_jobs, female);
    line->assign(dr.line + 1, dr.line + kDivineTier + 1);
    *boons = dr.boons, *banes = dr.banes;
    return true;
}

// randomizer/stats.py line_types(): the weapon and magic types some class of the line needs, and every type one of them needs or is
// strong in; false when Job.bin was not read
bool stats_line_types(const std::vector<std::string>& line, std::vector<size_t>* needed, std::vector<size_t>* used) {
    if (g_jobs.list.empty()) return false;
    needed->clear(), used->clear();
    std::vector<const ClassJob*> js;
    for (const std::string& k : line)
        if (const ClassJob* j = g_jobs.get(k)) js.push_back(j);
    for (size_t i = 0; i < kTypes; ++i) {
        bool need = false, strong = false;
        for (const ClassJob* j : js) need = need || j->least[i], strong = strong || j->apt[i] > 0;
        if (i < 7 && need) needed->push_back(i);
        if (i != kSpecial && (need || strong)) used->push_back(i);
    }
    return true;
}

// A class's tier (-1: no class Job.bin knows) and whether a line has a class that rides (a horse, ornius, pegasus...); for the personal
// skills (randomizer/personal.py Line)
int job_tier(const std::string& key) {
    const ClassJob* j = g_jobs.get(key);
    return j ? j->tier : -1;
}
bool line_mounted(const std::vector<std::string>& line) {
    return std::any_of(line.begin(), line.end(), [](const std::string& k) { return g_jobs.mount_kind(k) >= 0; });
}
// randomizer/arts.py _mounted(): a class with a mount, or a dismounted twin (its rider dismounted)
bool class_mounted(const std::string& key) { return g_jobs.mount_kind(key) >= 0 || ends_with_str(key, kDismountSuffix); }

// randomizer/arts.py forced_kinds() and apply_person: the weapon types a record's class on it can wield (wield_kinds, from its class
// and ranks in Person.bin); empty when its class is none (monsters, dragons) or Job.bin and Item.bin were not read
std::vector<size_t> record_wield_kinds(const Bin& b, const Table& t, uint64_t rec) {
    uint32_t f_class = 0, rank[kTypes] = {};
    if (!g_jobs_known || !g_weapons_known || !find_field(b, t, kFieldClass, 16, &f_class)) return {};
    for (size_t i = 0; i < kTypes; ++i)
        if (!find_typed_field(b, t, kClassPersonRanks[i], "u8", &rank[i])) return {};
    const std::string job = b.string(rec + f_class) ? b.string(rec + f_class) : "";
    if (g_jobs.tier_of(job) < 0) return {};
    uint8_t ranks[kTypes] = {};
    for (size_t i = 0; i < kTypes; ++i) ranks[i] = b.u8(rec + rank[i]);
    return wield_kinds(job, ranks, false);
}

// A record's boons and banes as Person.bin gives them (aptitude +1 / -1, every type but Special), in the types' order
bool stats_person_traits(const Bin& b, const Table& t, uint64_t rec, std::vector<size_t>* boons, std::vector<size_t>* banes) {
    boons->clear(), banes->clear();
    for (size_t i = 0; i < kTypes; ++i) {
        uint32_t off = 0;
        if (!find_typed_field(b, t, kClassTypes[i], "s8", &off)) return false;
        const int apt = static_cast<int8_t>(b.u8(rec + off));
        if (i == kSpecial) continue;
        if (apt > 0) boons->push_back(i);
        else if (apt < 0) banes->push_back(i);
    }
    return true;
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
    uint32_t f_class, f_early, f_late, f_items, f_focus, f_force, f_standing, rank_f[kTypes], apt_f[kTypes];
    if (!b.open(d.data(), d.size()) || !find_person(b, &t, &why) || !find_field(b, t, kFieldClass, 16, &f_class) ||
        !find_field(b, t, kFieldEarly, 16, &f_early) || !find_field(b, t, kFieldLate, 16, &f_late) ||
        !find_field(b, t, kFieldStartItems, 16, &f_items) || !find_field(b, t, kFieldFocus, 2, &f_focus) ||
        !find_field(b, t, kFieldForceMagic, 16, &f_force) || !find_field(b, t, kFieldStanding, 1, &f_standing)) {
        NXLOG_W(kTag, "randomizer: Person.bin: no class fields: classes are not randomized");
        return d;
    }
    for (size_t i = 0; i < kTypes; ++i)
        if (!find_typed_field(b, t, kClassPersonRanks[i], "u8", &rank_f[i]) || !find_typed_field(b, t, kClassTypes[i], "s8", &apt_f[i])) {
            NXLOG_W(kTag, "randomizer: Person.bin: no rank fields: classes are not randomized");
            return d;
        }
    const std::vector<std::string> idents = class_idents(kasumi);
    std::vector<std::string> keys = idents;
    for (const std::string& k : boss_keys()) keys.push_back(k);
    std::unordered_map<std::string, std::vector<uint64_t>> recs;
    std::unordered_map<std::string, uint64_t> base;
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t rec = t.rec(i);
        const char* id = b.string(rec + t.f_ident);
        const char* pid = b.string(rec + 8);
        const std::string ident = id && *id ? id : (pid ? pid : "");   // a boss with no identifier goes by its PID
        if (ident.empty() || std::find(keys.begin(), keys.end(), ident) == keys.end()) continue;
        recs[ident].push_back(rec);
        if (is_boss_record(ident)) continue;                         // a story record alone: no base record
        if (!base.count(ident) && b.is_ptr(rec + t.f_aid) && !b.is_ptr(rec + t.f_reuse)) base[ident] = rec;
    }
    Grow e(d.data(), d.size());
    std::vector<std::pair<uint64_t, std::vector<std::string>>> arrays;
    std::vector<std::string> lines;
    std::string lords;   // the route lords' drawn standings, for the log
    g_class_records.clear();
    size_t n_recs = 0, n_weapons = 0, n_spells = 0, n_swapped = 0, drawn = 0, bosses = 0;
    const std::vector<std::string> forced_spells = forced_attack_spells();
    // the class plans (randomizer/classes.py plan_draws): each GLID the characters' records name, with its character's draw
    uint32_t f_plan = 0;
    const bool plans = find_field(b, t, kFieldPlan, 16, &f_plan);
    std::unordered_map<std::string, size_t> owners;
    g_plan_draws.clear();
    for (const std::string& ident : keys) {
        const auto rs = recs.find(ident);
        if (rs == recs.end()) continue;
        const auto bi = base.find(ident);
        const uint64_t first = bi != base.end() ? bi->second : rs->second.front();
        const ClassDraw dr = draw_character(seed, ident, g_jobs, b.u8(first + t.f_gender) == kFemaleSex);
        const bool pool = std::find(idents.begin(), idents.end(), ident) != idents.end();
        ++(pool ? drawn : bosses);
        std::vector<std::string> glids;   // the class plans are the pool's only (randomizer/classes.py plan_draws)
        for (const uint64_t rec : rs->second)
            if (const char* g = plans && pool ? b.string(rec + f_plan) : nullptr)
                if (*g && std::find(glids.begin(), glids.end(), g) == glids.end()) glids.push_back(g);
        for (const std::string& g : glids) ++owners[g], g_plan_draws.emplace(g, dr);
        lines.push_back(class_draw_line(ident, dr));
        const uint16_t focus = dr.focus(g_jobs);
        for (const uint64_t rec : rs->second) {
            const char* old_c = b.string(rec + f_class);
            if (!old_c || g_jobs.tier_of(old_c) < 0) continue;
            const std::string old = old_c, now = dr.reclass(g_jobs, old);
            ++n_recs;
            // a route lord's base record stays Commoner for its exam, in a drawn standing (randomizer/classes.py EXAM_LORDS)
            const bool exam = old == kCommoner && bi != base.end() && rec == bi->second &&
                              std::any_of(std::begin(kExamLords), std::end(kExamLords), [&](const char* x) { return ident == x; });
            if (now != old && !exam) e.set_ptr(rec + f_class, now);
            if (exam) {
                uint64_t s = seed ^ kClassSalt ^ fnv1a64_str("standing|" + ident);
                const size_t standing = static_cast<size_t>(splitmix64(s) % std::size(kStandings));
                e.data()[rec + f_standing] = static_cast<uint8_t>(1 + standing);
                lords += (lords.empty() ? "" : ", ") + ident + " " + kStandings[standing];
            }
            for (size_t i = 0; i < kTypes; ++i)
                if (i != kSpecial) e.data()[rec + apt_f[i]] = static_cast<uint8_t>(dr.aptitude(i));
            const ClassJob& nj = *g_jobs.get(now);
            ClassRecord cr;
            for (size_t i = 0; i < kTypes; ++i) cr.ranks[i] = std::max(b.u8(rec + rank_f[i]), nj.least[i]);
            // a weapon it can use: with no rank in a type its class can use, E in the class's best usable type (randomizer/classes.py
            // best_weapon_kind: highest aptitude >= 0, the first on a tie)
            int best = -1;
            bool any = false;
            for (size_t k = 0; k < kWeaponKinds; ++k) {
                if (nj.apt[k] < 0) continue;
                if (best < 0 || nj.apt[k] > nj.apt[best]) best = static_cast<int>(k);
                any = any || cr.ranks[k];
            }
            if (best >= 0 && !any) cr.ranks[best] = kERank;
            for (size_t i = 0; i < kTypes; ++i) e.data()[rec + rank_f[i]] = cr.ranks[i];
            // a class that can use no weapon type (magic only): a forced black attack spell, unless it has one
            const std::vector<std::string> forced = str_array(b, rec + f_force);
            if (best < 0 && nj.own.empty() && std::none_of(forced.begin(), forced.end(), [](const std::string& x) { return x.empty(); }) &&
                !has_attack_spell(forced)) {
                const char* fp = b.string(rec + 8);
                uint64_t s = seed ^ kClassSalt ^ fnv1a64_str(std::string("magic|") + (fp ? fp : ""));
                std::vector<std::string> now_forced = forced;
                now_forced.push_back(forced_spells[static_cast<size_t>(splitmix64(s) % forced_spells.size())]);
                arrays.push_back({rec + f_force, now_forced});
                ++n_spells;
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
                std::vector<size_t> swapped;
                const size_t n = new_items(s, now_items, now, cr.ranks, dr.boons, is_base, false,
                                           weapon_stage(pid ? pid : "", record_stage(pid ? pid : "", ident, is_base)), true, -1, swapped,
                                           is_base && pool);
                if (now_items != items) {
                    arrays.push_back({rec + f_items, now_items});
                    n_weapons += n;
                    n_swapped += swapped.size();
                }
            }
            cr.job = now, cr.boons = dr.boons, cr.base = is_base;
            if (const char* pid = b.string(rec + 8)) g_class_records[pid] = cr;
        }
    }
    g_plan_shared = 0;
    for (const auto& [g, n] : owners)
        if (n > 1) g_plan_draws.erase(g), ++g_plan_shared;
    g_plan_known = plans;
    write_arrays(e, b.data_size(), arrays);
    const std::vector<uint8_t> out = e.build();
    g_class_records_known = true;
    NXLOG_I(kTag, "randomizer: classes: seed %" PRIu64 ": %zu characters, %zu bosses outside the pool", seed, drawn, bosses);
    for (const std::string& l : lines) NXLOG_I(kTag, "randomizer: classes:   %s", l.c_str());
    if (!lords.empty()) NXLOG_I(kTag, "randomizer: classes: route lords start in their standing until their exam: %s", lords.c_str());
    NXLOG_I(kTag, "randomizer: Person.bin: classes on %zu records, %zu weapons drawn, %zu items given to magic-only units, %zu attack "
            "spells forced (fnv1a64 %016" PRIx64 ")", n_recs, n_weapons, n_swapped, n_spells, fnv1a64(out));
    *changed = out != d;
    return out;
}

// ---- Growth.bin: the class plans (randomizer/classes.py apply_growth_plans): a late edit, after Person.bin -----------------------------
void edit_growth_plans(const NxModFile* file, void*) {
    if (!g_plan_known) {
        NXLOG_W(kTag, "randomizer: %s: Person.bin was not reclassed first: the class plans stay", file->path);
        return;
    }
    Bin b;
    GroupTable t;
    uint32_t f_cat = 0;
    if (!b.open(file->data, file->size) || !find_any_table(b, kFieldPlan, &t) || t.depth != 2 || !find_field(b, t, kFieldCategory, 1, &f_cat)) {
        NXLOG_I(kTag, "randomizer: Growth.bin: no class plans");
        return;
    }
    std::vector<uint32_t> cols;   // the string fields (the levels), in schema order
    for (uint32_t i = 0; i < t.nfields; ++i) {
        const char* ty = b.string(t.schema + 0x20ull * i + 8);
        if (ty && std::strcmp(ty, "string") == 0) cols.push_back(b.u32(t.schema + 0x20ull * i + 28));
    }
    Grow e(file->data, file->size);
    size_t plans = 0, cells = 0;
    for (const GroupTable::Group& g : t.groups) {
        const auto it = g_plan_draws.find(g.name);
        if (it == g_plan_draws.end() || !g.has_child) continue;
        for (uint32_t i = 0; i < g.n; ++i) {
            const uint64_t rec = g.child + uint64_t(t.rec_size) * i;
            if (b.u8(rec + f_cat) != kPlanClasses) continue;
            bool changed = false;
            for (const uint32_t c : cols) {
                const char* name = b.string(rec + c);
                if (!name || !*name) continue;
                const std::string key = std::string("JID_") + name;
                if (key == kCommoner || g_jobs.tier_of(key) < 0) continue;
                const std::string now = it->second.reclass(g_jobs, key).substr(4);
                if (now == name) continue;
                e.set_ptr(rec + c, now);
                ++cells, changed = true;
            }
            plans += changed;
        }
    }
    const std::vector<uint8_t> out = cells ? e.build() : std::vector<uint8_t>(file->data, file->data + file->size);
    NXLOG_I(kTag, "randomizer: Growth.bin: class plans: %zu remapped (%zu levels), %zu shared left as they are (fnv1a64 %016" PRIx64 ")", plans,
            cells, g_plan_shared, fnv1a64(out));
    if (cells) file->replace(file, out.data(), out.size());
}

// ---- Dispos/*.bin (randomizer/classes.py apply_dispos): a late edit, after Person.bin --------------------------------------------------
std::vector<uint8_t> apply_dispos_classes(const std::vector<uint8_t>& d, uint64_t seed, size_t counts[6], const std::string& name) {
    const uint8_t stage = map_stage(name);
    counts[0] = counts[1] = counts[2] = counts[3] = counts[4] = counts[5] = 0;
    Bin b;
    GroupTable t;
    uint32_t f_person = 0, f_army = 0, f_mount = 0, f_x = 0, f_z = 0, f_size = 0, f_items[5] = {}, f_drops[5] = {};
    if (!b.open(d.data(), d.size()) || !find_any_table(b, kTablePlace, &t) || !find_field(b, t, kTablePerson, 16, &f_person) ||
        !find_field(b, t, kFieldArmy, 1, &f_army) || !find_field(b, t, kFieldMount, 16, &f_mount) ||
        !find_field(b, t, kFieldPlaceX, 1, &f_x) || !find_field(b, t, kFieldPlaceZ, 1, &f_z) || !find_field(b, t, kFieldPlaceSize, 1, &f_size))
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
        bool had = false;
        for (size_t i : slots) had = had || b.u32(rec + f_drops[i]) != 0;
        const bool player = army == kPlayerArmy || had;   // its weapons may end up with the player
        const auto wi = g_art_kinds.find(pid);   // the weapon type its forced combat arts were drawn in (randomizer_arts.cpp)
        std::vector<size_t> swapped;
        counts[0] += new_items(s, now, r.job, r.ranks, r.boons, true, true, weapon_stage(pid, stage), player,
                               wi == g_art_kinds.end() ? -1 : wi->second, swapped);
        counts[4] += swapped.size();
        for (size_t k = 0; k < 5; ++k)
            if (now[k] != items[k]) e.set_ptr(rec + f_items[k], now[k]);
        if (army != kPlayerArmy) {
            size_t first = 5;
            for (size_t i = 0; i < 5 && first == 5; ++i)
                if (is_class_weapon(now[i])) first = i;
            if (!had && first < 5 && splitmix64(s) % kDropOdds == 0 && !g_weapons.get(now[first])->variant()) {
                e.set_u32(rec + f_drops[first], 1);
                ++counts[1];
            }
            for (size_t i : swapped) {   // the item a magic-only enemy carries instead: a class item always drops, another kMagicOnlyDrop %
                const bool dropped = b.u32(rec + f_drops[i]) != 0;
                if (dropped || pool_class_item(now[i]) || splitmix64(s) % 100 < kMagicOnlyDrop) {
                    if (!dropped) e.set_u32(rec + f_drops[i], 1);
                    ++counts[5];
                }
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
    const std::string here = ends_with_str(name, ".bin") ? name.substr(0, name.size() - 4) : name;
    auto large = [](const char* pid) {
        const auto ri = pid ? g_class_records.find(pid) : g_class_records.end();
        const ClassJob* j = ri == g_class_records.end() ? nullptr : g_jobs.get(ri->second.job);
        return j && j->size >= kLarge;
    };
    const RoomMap* room = nullptr;
    for (const RoomMap& r : kRoomMaps)
        if (here == r.map) room = &r;
    std::set<uint64_t> changed;   // the placements changed for a 2x2 class
    if (room) {
        for (const RoomMove& m : kRoomMoves) {
            if (here != m.map || !std::any_of(std::begin(m.needs), std::end(m.needs), large)) continue;
            for (const uint64_t rec : t.records()) {
                const char* pid = b.string(rec + f_person);
                if (std::string(pid ? pid : "") != m.pid || b.u8(rec + f_army) != kPlayerArmy) continue;
                if (b.u8(rec + f_x) != m.at_x || b.u8(rec + f_z) != m.at_z) continue;
                e.data()[rec + f_x] = static_cast<uint8_t>(m.to_x), e.data()[rec + f_z] = static_cast<uint8_t>(m.to_z);
                changed.insert(rec);
            }
        }
        for (const uint64_t rec : t.records()) {
            if (b.u8(rec + f_army) != kPlayerArmy || b.u8(rec + f_size) == kLarge) continue;
            const char* pid = b.string(rec + f_person);
            if (pid ? large(pid) : std::any_of(std::begin(room->fill), std::end(room->fill), large)) {
                e.data()[rec + f_size] = kLarge;
                changed.insert(rec);
            }
        }
    }
    counts[3] = changed.size();
    return counts[0] || counts[1] || counts[2] || counts[3] || counts[4] ? e.build() : d;
}

// ---- the enemy drops (randomizer_drops.cpp, randomizer/drops.py): what they read of the classes' tables -----------------------------
bool drop_tables_known() { return !g_jobs.list.empty() && g_weapons_known; }

// randomizer/drops.py fighting_slot(): the slot of the weapon a unit of class `job` fights with, its first sword, lance, axe, bow or
// gauntlets of a type the class can use, or -1
int drop_fighting_slot(const std::string& job, const std::vector<std::string>& items) {
    const ClassJob* j = job.empty() ? nullptr : g_jobs.get(job);
    if (!j) return -1;
    for (size_t i = 0; i < items.size(); ++i) {
        const ClassWeapon* w = items[i].empty() ? nullptr : g_weapons.get(items[i]);
        if (w && w->kind < kWeaponKinds && j->apt[w->kind] >= 0) return static_cast<int>(i);
    }
    return -1;
}

// randomizer/drops.py never_drops(): a lord's own weapon (flag 0x4000) or a story variant
bool drop_never(const std::string& key) {
    const ClassWeapon* w = g_weapons.get(key);
    return w && ((w->flags & 0x4000u) || w->variant());
}

// the class randomize_classes drew for a record (its PID), or "" when it reclassed none
std::string class_record_job(const std::string& pid) {
    const auto it = g_class_records.find(pid);
    return it == g_class_records.end() ? "" : it->second.job;
}

const std::vector<std::string>& boss_records() {
    static const std::vector<std::string> v(std::begin(kBossRecords), std::end(kBossRecords));
    return v;
}

// ---- the duels (randomizer/duels.py): the classes and weapons they draw from ----------------------------------------------------------
bool duel_classes_known() { return !g_jobs.list.empty() && g_weapons_known; }

// randomizer/duels.py duel_classes(): of `tier`, drawable, wielding `kind`, a woman's class only for a woman's look; Job.bin order
std::vector<std::string> duel_classes(int tier, size_t kind, bool female) {
    std::vector<std::string> out;
    for (const ClassJob& j : g_jobs.list)
        if (g_jobs.drawable(j.key) && j.tier == tier && j.apt[kind] >= 0 && (j.sex != kFemaleSex || female)) out.push_back(j.key);
    return out;
}

std::vector<uint8_t> class_least(const std::string& job) {
    const ClassJob* j = g_jobs.get(job);
    return j ? std::vector<uint8_t>(std::begin(j->least), std::end(j->least)) : std::vector<uint8_t>();
}

std::string first_class_weapon(const std::vector<std::string>& items) {
    for (const std::string& k : items)
        if (is_class_weapon(k)) return k;
    return "";
}

int weapon_band(const std::string& key) {
    const ClassWeapon* w = g_weapons.get(key);
    return w && w->kind < kWeaponKinds ? w->need[w->kind] : -1;
}

// randomizer/duels.py duel_weapon(): a plain weapon of `kind` a unit with `ranks` can wield (thrown as `kind` when `throw_only`; never a
// story variant) at rank band `band` (else the nearest, the lower on a tie), drawn at random, then its copy at `level` (its highest at
// or below)
std::string duel_weapon(uint64_t& s, size_t kind, const std::unordered_map<std::string, size_t>& thrown, bool throw_only, int band,
                        int level, const std::vector<uint8_t>& ranks) {
    std::vector<const ClassWeapon*> pool;
    for (size_t i : g_weapons.pool[kind]) {
        const ClassWeapon& w = g_weapons.list[i];
        const auto t = thrown.find(w.key);
        if (!w.variant() && w.wieldable(ranks.data()) && (!throw_only || (t != thrown.end() && t->second == kind))) pool.push_back(&w);
    }
    if (pool.empty()) return "";
    auto score = [&](const ClassWeapon* w) { return std::abs(int(w->need[kind]) - band) * 2 + (int(w->need[kind]) > band); };
    int best = score(pool[0]);
    for (const ClassWeapon* w : pool) best = std::min(best, score(w));
    pool.erase(std::remove_if(pool.begin(), pool.end(), [&](const ClassWeapon* w) { return score(w) != best; }), pool.end());
    const ClassWeapon* w = pool[static_cast<size_t>(splitmix64(s) % pool.size())];
    const ClassWeapon* out = w;
    for (const auto& [n, i] : w->copies)
        if (n <= level) out = &g_weapons.list[i];
    return out->key;
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
