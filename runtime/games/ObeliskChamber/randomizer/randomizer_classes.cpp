// >> classes ([rand] randomize_classes): one draw per character, boons and banes then a class line, carried through all its records <<
// >> weapons are drawn again to match, so every unit can attack; the named bosses outside the pool change too <<
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

// >> the types, in Job.bin's order <<
const char* const kClassTypes[] = {"\xe5\x89\xa3", "\xe6\xa7\x8d", "\xe6\x96\xa7", "\xe5\xbc\x93", "\xe6\xa0\xbc\xe9\x97\x98", "\xe9\xbb\x92\xe9\xad\x94", "\xe7\x99\xbd\xe9\xad\x94", "\xe7\x89\xb9\xe6\xae\x8a", "\xe6\xad\xa9\xe5\x85\xb5", "\xe9\xa8\x8e\xe5\x85\xb5", "\xe9\x87\x8d\xe8\xa3\x85", "\xe9\xa3\x9b\xe8\xa1\x8c", "\xe6\x8c\x87\xe6\x8f\xae"};   // 剣 [Swords] 槍 [Spears] 斧 [Axes] 弓 [Bows] 格闘 [Fists] 黒魔 [Black Magic] 白魔 [White Magic] 特殊 [Special] 歩兵 [Infantry] 騎兵 [Riding] 重装 [Armored] 飛行 [Flying] 指揮 [command]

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

constexpr const char* kTableRide = "\xe4\xb9\x97\xe3\x82\x8a\xe7\x89\xa9";   // 乗り物 [mount]
constexpr const char* kFieldEarly = "\xe5\x89\x8d\xe6\x9c\x9f\xe3\x83\x87\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xab\xe3\x83\x88\xe5\x85\xb5\xe7\xa8\xae";   // 前期デフォルト兵種 [early default classes]
constexpr const char* kFieldLate = "\xe5\xbe\x8c\xe6\x9c\x9f\xe3\x83\x87\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xab\xe3\x83\x88\xe5\x85\xb5\xe7\xa8\xae";   // 後期デフォルト兵種 [late default classes]
constexpr const char* kFieldPlan = "\xe6\x88\x90\xe9\x95\xb7\xe3\x83\xaa\xe3\x82\xb9\xe3\x83\x88";   // 成長リスト [growth list]; Person.bin's field and Growth.bin's table
constexpr const char* kFieldCategory = "\xe3\x82\xab\xe3\x83\x86\xe3\x82\xb4\xe3\x83\xaa";   // カテゴリ [category]
constexpr uint8_t kPlanClasses = 0;   // a class plan's rows: the class at each level

constexpr const char* kCommoner = "JID_\xe7\x84\xa1\xe8\x81\xb7";   // JID_無職 [Commoner]
constexpr const char* kElephant = "JID_\xe6\x88\xa6\xe8\xb1\xa1\xe5\x85\xb5";   // JID_戦象兵 [Elephant Rider]
constexpr const char* kDismountSuffix = "\xe4\xb8\x8b\xe9\xa6\xac";   // 下馬 [dismounted]

constexpr const char* kFieldLower = "\xe4\xb8\x8b\xe7\xb4\x9a\xe8\x81\xb7";   // 下級職 [lower class]
constexpr const char* kFieldUpper = "\xe4\xb8\x8a\xe7\xb4\x9a\xe8\x81\xb7";   // 上級職 [higher class]
constexpr const char* kFieldTwin = "\xe4\xb8\x8b\xe9\xa6\xac\xe5\x85\x88";   // 下馬先 [dismounts into]
constexpr const char* kFieldFamily = "\xe7\xb3\xbb\xe7\xb5\xb1";   // 系統 [family]
constexpr const char* kFieldOwnWeapons = "\xe5\xb0\x82\xe7\x94\xa8\xe8\xa3\x85\xe5\x82\x99";   // 専用装備 [own weapons]

constexpr const char* kFieldSize = "\xe5\x8d\xa0\xe6\x9c\x89\xe3\x82\xb5\xe3\x82\xa4\xe3\x82\xba";   // 占有サイズ [size]; 2 -> a 2x2 class
constexpr const char* kFieldPlaceSize = "\xe3\x82\xb5\xe3\x82\xa4\xe3\x82\xba";   // サイズ [size]; 2 -> a 2x2 slot
constexpr const char* kFieldBans = "CC\xe7\xa6\x81\xe6\xad\xa2\xe3\x82\xad\xe3\x83\xa3\xe3\x83\xa9";   // CC禁止キャラ [characters it bans]
constexpr const char* kFieldNeedSkill = "\xe5\xbf\x85\xe8\xa6\x81\xe3\x82\xb9\xe3\x82\xad\xe3\x83\xab";   // 必要スキル [skill it needs]
constexpr const char* kFieldMount = kTableRide;   // 乗り物 [mount]; a placement's

const char* const kClassTypeNames[] = {"Sword", "Lance", "Axe", "Bow", "Gauntlets", "Black", "White", "Special", "Infantry", "Cavalry",
                                       "Armor", "Flying", "Command"};
constexpr size_t kTypes = std::size(kClassTypeNames);
constexpr size_t kSpecial = 7;
constexpr uint8_t kItemNeedTypes = 8;   // Item.bin's rank needs: the first eight types

const std::pair<unsigned, unsigned> kBoonCounts[] = {{1, 10}, {2, 25}, {3, 45}, {4, 15}, {5, 4}, {6, 1}};   // count, weight
const std::pair<unsigned, unsigned> kBaneCounts[] = {{0, 50}, {1, 30}, {2, 15}, {3, 5}};   // count, weight
constexpr int kWeightBase = 1, kWeightMatch = 2;   // boons that match pull, banes that match push
constexpr uint64_t kBoonWeaponWeight = 2;
constexpr uint8_t kFemaleSex = 2;
constexpr uint8_t kMasterTier = 4, kDivineTier = 5, kAdvancedTier = 3;

// >> beside Job.bin's own links, these Masters can also follow these Advanced classes <<
const std::pair<const char*, const char*> kExtraAdvanced[] = {
    {"JID_\xe3\x83\x8f\xe3\x82\xa4\xe3\x82\xa8\xe3\x83\x94\xe3\x82\xbf\xe3\x83\x95", "JID_\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xac\xe3\x82\xb9\xe3\x83\x88\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x88"},   // JID_ハイエピタフ [High Savant] -> JID_フォレストナイト [Forest Knight]
    {"JID_\xe8\xa6\x9a\xe8\x80\x85", "JID_\xe3\x82\xa6\xe3\x82\xa1\xe3\x83\x86\xe3\x82\xb9"},   // JID_覚者 [Awakened] -> JID_ウァテス [Ovate]
    {"JID_\xe3\x82\xbb\xe3\x83\xbc\xe3\x83\xac", "JID_\xe3\x82\xab\xe3\x82\xbf\xe3\x83\x95\xe3\x83\xa9\xe3\x82\xaf\xe3\x83\x88"},   // JID_セーレ [Seere] -> JID_カタフラクト [Cataphract]
    {"JID_\xe3\x83\x89\xe3\x83\xa9\xe3\x82\xb4\xe3\x83\xb3\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", "JID_\xe3\x82\xa6\xe3\x82\xa9\xe3\x83\xbc\xe3\x83\xaa\xe3\x82\xa2\xe3\x83\xbc"},   // JID_ドラゴンマスター [Bau Lord] -> JID_ウォーリアー [Warrior]
};

// >> a Master strong in White Magic can also take a Divine class strong in it <<
constexpr size_t kWhite = 6;
constexpr int kWhiteMaster = 2, kWhiteDivine = 3;
// >> how much the boons pull a class, in tenths; scaled so every class is as easy to pull <<
constexpr uint64_t kPullBase = 10, kPullMatch = 20;

// >> in hundredths; fitted so the classes of a tier come out about even <<
const std::pair<const char*, uint64_t> kBalance[] = {
    {"JID_\xe3\x82\xb7\xe3\x83\x89\xe3\x83\xbc", 25},   // JID_シドー [Shido]
    {"JID_\xe3\x82\xb9\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x91\xe3\x83\xbc", 103},   // JID_スナイパー [Sniper]
    {"JID_\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xac\xe3\x82\xb9\xe3\x83\x88\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x88", 25},   // JID_フォレストナイト [Forest Knight]
    {"JID_\xe3\x83\xac\xe3\x83\xb3\xe3\x82\xb8\xe3\x83\xa3\xe3\x83\xbc", 233},   // JID_レンジャー [Ranger]
    {"JID_\xe8\xb8\x8a\xe3\x82\x8a\xe5\xad\x90", 282},   // JID_踊り子 [Dancer]
    {"JID_\xe3\x82\xac\xe3\x83\xbc\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa2\xe3\x83\xb3", 400},   // JID_ガーディアン [Guardian]

    {"JID_\xe3\x83\x98\xe3\x83\xb4\xe3\x82\xa3\xe3\x82\xa2\xe3\x83\xbc\xe3\x83\x9e\xe3\x83\xbc", 131},   // JID_ヘヴィアーマー [Dreadnought]
    {"JID_\xe3\x82\xa6\xe3\x82\xa9\xe3\x83\xbc\xe3\x83\xaa\xe3\x82\xa2\xe3\x83\xbc", 28},   // JID_ウォーリアー [Warrior]
    {"JID_\xe9\x8d\x9b\xe5\x86\xb6\xe5\xb8\xab", 400},   // JID_鍛冶師 [Blacksmith]
    {"JID_\xe3\x82\xa6\xe3\x82\xa1\xe3\x83\x86\xe3\x82\xb9", 51},   // JID_ウァテス [Ovate]
    {"JID_\xe3\x83\x93\xe3\x82\xb7\xe3\x83\xa7\xe3\x83\x83\xe3\x83\x97", 27},   // JID_ビショップ [Bishop]
    {"JID_\xe3\x83\x90\xe3\x83\xbc\xe3\x83\x87\xe3\x82\xa3\xe3\x83\xb3\xe3\x82\xac\xe3\x83\xbc", 49},   // JID_バーディンガー [Bardinger]

    {"JID_\xe3\x82\xab\xe3\x82\xbf\xe3\x83\x95\xe3\x83\xa9\xe3\x82\xaf\xe3\x83\x88", 60},   // JID_カタフラクト [Cataphract]
    {"JID_\xe3\x83\x88\xe3\x83\xab\xe3\x83\x90\xe3\x83\x89\xe3\x83\xbc\xe3\x83\xab", 400},   // JID_トルバドール [Troubadour]
    {"JID_\xe3\x82\xab\xe3\x83\xa9\xe3\x83\x89\xe3\x83\xaa\xe3\x82\xaa\xe3\x82\xb9", 400},   // JID_カラドリオス [Caladrius]
    {"JID_\xe3\x83\x89\xe3\x83\xa9\xe3\x82\xb0\xe3\x83\xbc\xe3\x83\xb3", 25},   // JID_ドラグーン [Dragoon]
    {"JID_\xe6\x88\xa6\xe8\xb1\xa1\xe5\x85\xb5", 208},   // JID_戦象兵 [Elephant Rider]

    {"JID_\xe3\x82\xbd\xe3\x83\xbc\xe3\x83\x89\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", 400},   // JID_ソードマスター [Swordmaster]
    {"JID_\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc\xe3\x82\xa2\xe3\x83\xbc\xe3\x83\x81", 25},   // JID_マスターアーチ [Bow Adept]
    {"JID_\xe3\x83\x9b\xe3\x83\xbc\xe3\x83\xaa\xe3\x83\xbc\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xb5\xe3\x83\xbc", 25},   // JID_ホーリーランサー [Sentinel]
    {"JID_\xe3\x83\x8f\xe3\x82\xa4\xe3\x82\xa8\xe3\x83\x94\xe3\x82\xbf\xe3\x83\x95", 350},   // JID_ハイエピタフ [High Savant]
    {"JID_\xe3\x83\x9c\xe3\x82\xa6\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x88", 99},   // JID_ボウナイト [Bow Knight]
    {"JID_\xe3\x82\xb7\xe3\x83\xa3\xe3\x83\x89\xe3\x83\xbc\xe3\x82\xb7\xe3\x83\xbc\xe3\x82\xab\xe3\x83\xbc", 25},   // JID_シャドーシーカー [Shadow Seeker]

    {"JID_\xe3\x83\x88\xe3\x83\xaa\xe3\x83\x83\xe3\x82\xaf\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", 83},   // JID_トリックスター [Trickster]
    {"JID_\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", 25},   // JID_バトルマスター [Battlemaster]
    {"JID_\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xbc\xe3\x83\x88\xe3\x83\xac\xe3\x82\xb9", 25},   // JID_フォートレス [Castle Knight]
    {"JID_\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe3\x83\xa2\xe3\x83\xb3\xe3\x82\xaf", 400},   // JID_バトルモンク [War Monk]
    {"JID_\xe3\x83\x89\xe3\x83\xab\xe3\x82\xa4\xe3\x83\x89", 400},   // JID_ドルイド [Druid]
    {"JID_\xe3\x83\xaf\xe3\x82\xa4\xe3\x82\xba\xe3\x83\x9e\xe3\x83\xb3", 284},   // JID_ワイズマン [Wiseman]
    {"JID_\xe8\xa6\x9a\xe8\x80\x85", 126},   // JID_覚者 [Awakened]

    {"JID_\xe3\x82\xaa\xe3\x83\xaa\xe3\x83\x8f\xe3\x83\xab\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa2", 400},   // JID_オリハルディア [Orichaldia]
    {"JID_\xe3\x82\xb0\xe3\x83\xac\xe3\x83\xbc\xe3\x83\x88\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x88", 400},   // JID_グレートナイト [Great Knight]
    {"JID_\xe3\x82\xbb\xe3\x83\xbc\xe3\x83\xac", 105},   // JID_セーレ [Seere]
    {"JID_\xe3\x83\xb4\xe3\x82\xa1\xe3\x83\xab\xe3\x82\xad\xe3\x83\xa5\xe3\x83\xaa\xe3\x82\xa6\xe3\x83\xa0", 25},   // JID_ヴァルキュリウム [Valkyrium]
    {"JID_\xe3\x83\x90\xe3\x82\xa4\xe3\x83\xb4\xe3\x83\xbb\xe3\x82\xab\xe3\x83\x8f", 34},   // JID_バイヴ・カハ [Badhbh Cath]
    {"JID_\xe8\x81\x96\xe5\xa4\xa9\xe7\xbf\xbc\xe5\x85\xb5", 400},   // JID_聖天翼兵 [Celestial Trooper]
    {"JID_\xe3\x83\x89\xe3\x83\xa9\xe3\x82\xb4\xe3\x83\xb3\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", 53},   // JID_ドラゴンマスター [Bau Lord]

    {"JID_\xe3\x82\xb6\xe3\x83\xbb\xe3\x83\x96\xe3\x83\xac\xe3\x82\xa4\xe3\x83\x89", 135},   // JID_ザ・ブレイド [The Blade]
    {"JID_\xe3\x82\xb6\xe3\x83\xbb\xe3\x82\xab\xe3\x83\xa9\xe3\x83\x9f\xe3\x83\x86\xe3\x82\xa3", 106},   // JID_ザ・カラミティ [The Calamity]
    {"JID_\xe3\x82\xb6\xe3\x83\xbb\xe3\x83\x88\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\x87\xe3\x83\xb3\xe3\x83\x88", 66},   // JID_ザ・トライデント [The Trident]
    {"JID_\xe3\x82\xb8\xe3\x83\xbb\xe3\x82\xa2\xe3\x83\x97\xe3\x82\xb5\xe3\x83\xa9\xe3\x82\xb9", 241},   // JID_ジ・アプサラス [The Apsara]
    {"JID_\xe3\x82\xb8\xe3\x83\xbb\xe3\x82\xa8\xe3\x82\xbf\xe3\x83\xbc\xe3\x83\x8a\xe3\x83\xab", 180},   // JID_ジ・エターナル [The Eternal]
    {"JID_\xe3\x82\xb6\xe3\x83\xbb\xe3\x82\xb4\xe3\x83\x83\xe3\x83\x89\xe3\x83\x8f\xe3\x83\xb3\xe3\x83\x89", 72},   // JID_ザ・ゴッドハンド [The Godhand]
    {"JID_\xe3\x82\xb8\xe3\x83\xbb\xe3\x82\xa2\xe3\x83\xb4\xe3\x82\xa1\xe3\x82\xbf\xe3\x83\xbc\xe3\x83\xab", 50},   // JID_ジ・アヴァタール [The Avatar]
    {"JID_\xe3\x82\xb6\xe3\x83\xbb\xe3\x82\xad\xe3\x83\xa3\xe3\x83\x90\xe3\x83\xaa\xe3\x82\xa2\xe3\x83\xbc", 67},   // JID_ザ・キャバリアー [The Cavalier]
};

constexpr uint32_t kNotDrawnFlags = 0x4 | 0x100 | 0x4000;   // cutscene and monster weapons, story copies, a lord's own
constexpr uint32_t kSignatureFlags = 0x2 | 0x400 | 0x4000;   // legendary, unique and lords' weapons, and their copies; these stay
constexpr uint64_t kDropOdds = 20;   // 1 in 20 enemies with no drop drops its weapon

// >> a magic-only unit gets an item instead of a weapon it cannot use <<
// >> per mille: weapons, equipment, consumables, materials, valuables, class items <<
constexpr uint32_t kMagicOnlyWeights[6] = {0, 200, 200, 0, 0, 5};
constexpr uint64_t kMagicOnlyDrop = 30;   // per cent, for an enemy's item; a class item always drops
constexpr uint8_t kERank = 1;   // for a unit with no rank its class can use

// >> upgrade level and its weight, by story stage: Part 1, its late chapters, Part 2, Part 3, the Prologue; 4 is "4 and up" <<
const std::vector<std::pair<int, uint64_t>> kStageOdds[] = {
    {}, {{0, 100}}, {{0, 70}, {1, 25}, {2, 5}}, {{0, 35}, {1, 30}, {2, 25}, {3, 10}}, {{0, 15}, {1, 15}, {2, 20}, {3, 20}, {4, 30}},
    {{1, 30}, {2, 20}, {3, 20}, {4, 30}}};   // the Prologue is never plain
constexpr int kStageChapter = 8;   // Part 1 is stage 2 from this chapter on
constexpr uint8_t kPrologueStage = 5;
constexpr uint8_t kPlainStage = 1;   // plain weapons only

// >> Prologue Ch. 2's Flame Lords draw plain weapons; the chapter is hard enough <<
const char* const kPlainWeaponRecords[] = {
    "PID_SC00_05_\xe3\x82\xab\xe3\x82\xa4",   // PID_SC00_05_カイ [Cai]
    "PID_SC00_05_\xe3\x83\x87\xe3\x82\xa3\xe3\x83\xbc\xe3\x83\x88\xe3\x83\xaa\xe3\x83\x92",   // PID_SC00_05_ディートリヒ [Dietrich]
    "PID_SC00_05_\xe3\x82\xbb\xe3\x82\xaa\xe3\x83\x89\xe3\x83\xa9",   // PID_SC00_05_セオドラ [Theodora]
    "PID_SC00_05_\xe3\x83\xac\xe3\x83\x80",   // PID_SC00_05_レダ [Leda]
};

// >> a story variant, such as IID_ウゴウの弓（SC11_09強） [Ugo's Bow, strong]: enemies only, and it never drops <<
constexpr const char* kVariantMark = "\xef\xbc\x88";   // （

// >> each story map's stage, and the stage each recruit joins in; classes.py story_stages() works them out <<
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
constexpr uint8_t kLarge = 2;   // a 2x2 class or slot

// >> the Prologue's fixed deploy maps, and who fills their open slots; a 2x2 unit only spawns in a 2x2 slot <<
struct RoomMap {
    const char* map;
    const char* fill[2];
};
const RoomMap kRoomMaps[] = {
    {"SC00_04", {nullptr, nullptr}},
    {"SC00_05", {"PID_\xe3\x83\x88\xe3\x83\xad\xe3\x82\xa4\xe3\x82\xa2",   // PID_トロイア [Troy]
                 "PID_\xe3\x82\xb3\xe3\x82\xa6\xe3\x82\xab"}},   // PID_コウカ [Hong Hua]
};

// >> a 2x2 unit also takes the tiles at +x and +z; where it has no room, this slot moves (pid "" -> an open slot) <<
struct RoomMove {
    const char* map;
    const char* pid;
    int at_x, at_z, to_x, to_z;
    const char* needs[2];
};
const RoomMove kRoomMoves[] = {
    {"SC00_04", "PID_\xe3\x82\xb3\xe3\x82\xa6\xe3\x82\xab", 15, 21, 15, 22,   // PID_コウカ [Hong Hua]; Eshmel's 2x2 would cover this slot
     {"PID_\xe3\x82\xa4\xe3\x82\xb7\xe3\x83\xa5\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\xab", nullptr}},   // PID_イシュマール [Eshmel]
    {"SC00_05", "", 11, 29, 10, 29,   // an open slot beside Eshmel
     {"PID_\xe3\x83\x88\xe3\x83\xad\xe3\x82\xa4\xe3\x82\xa2",   // PID_トロイア [Troy]
      "PID_\xe3\x82\xb3\xe3\x82\xa6\xe3\x82\xab"}},   // PID_コウカ [Hong Hua]
};
constexpr const char* kEshmelIdent = "Ism";

// >> the flamelords stay Commoner until their tutorial's exam; their standing is drawn <<
const char* const kExamLords[] = {"Kai", "Dit", "Seo", "Led"};
const char* const kStandings[] = {"Commoner", "Noble", "God"};
constexpr const char* kFieldStanding = "\xe8\xba\xab\xe5\x88\x86";   // 身分 [standing]

// >> recruits who start in a Master class: their Master is drawn first <<
const char* const kMasterStarters[] = {"Tro", "Tah"};

// >> named bosses outside the pool: they keep their looks, but their classes change <<
const char* const kBossIdents[] = {"Har", "Ger", "Hoo", "Jan", "Win", "Yas"};   // Harrison, Gervasio, Huver, Ianuarius, Vinicius, Jarcham
const char* const kBossRecords[] = {
    "PID_SC11_01_\xe3\x83\x8d\xe3\x83\xad",   // PID_SC11_01_ネロ [Nero]
    "PID_SC11_03_\xe3\x83\x9c\xe3\x82\xb9",   // PID_SC11_03_ボス [Whill]
    "PID_SC12_00_\xe3\x83\x96\xe3\x83\xaa\xe3\x82\xac\xe3\x83\xb3\xe3\x83\x89_boss",   // PID_SC12_00_ブリガンド_boss [Tarek]
    "PID_SC13_02_\xe7\x9b\x97\xe8\xb3\x8a\xe9\xa0\xad",   // PID_SC13_02_盗賊頭 [Idi]
};
constexpr uint64_t kClassSalt = 0x434C4153534553ull;   // "CLASSES"

// >> Job.bin: the classes <<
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
        return j && j->tier >= 1 && j->tier <= kDivineTier && !j->key.ends_with(kDismountSuffix);
    }
    int tier_of(const std::string& k) const {   // Commoner is 0; no class, monsters and dragons are -1
        if (k == kCommoner) return 0;
        const ClassJob* j = get(k);
        return j && j->tier >= 1 && j->tier <= kDivineTier ? j->tier : -1;
    }
    int mount_kind(const std::string& k) const {   // the kind of mount a class rides; -1 -> none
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

// >> lifts every class-change ban; Job.bin comes before Person.bin, which reads the classes <<
void edit_job(const NxModFile* file, void*) {
    Bin b;
    Table t;
    uint32_t f_bans = 0;
    const bool read = b.open(file->data, file->size) && read_jobs(b, &g_jobs);
    if (g_set.stats || g_set.growths) read_stat_jobs(file->data, file->size);   // randomizer_stats.cpp reads it too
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
        e.set_u32(at, b.u32(at) & 0xFFFF0000u);   // count 0, as the game's own empty arrays
        std::memset(e.data().data() + at + 8, 0, 8);
        e.clear_ptr(at + 8);
        ++lifted;
    }

    const std::vector<uint8_t> out = lifted ? e.build() : std::vector<uint8_t>(file->data, file->data + file->size);
    NXLOG_I(kTag, "randomizer: Job.bin: class-change bans lifted on %zu classes (fnv1a64 %016" PRIx64 ")", lifted, fnv1a64(out));
    if (lifted) file->replace(file, out.data(), out.size());
}

bool match_job(const std::string& key) { return key == "/gamedata/job.bin"; }

// >> Item.bin: the weapons <<
struct ClassWeapon {
    std::string key;
    uint8_t kind = 0;
    uint8_t need[kTypes] = {};
    uint32_t flags = 0;
    bool skill = false;
    std::map<int, size_t> copies;   // level -> forged copy, as an index into the list
    bool drawn() const { return kind < kWeaponKinds && !skill && !(flags & kNotDrawnFlags); }
    bool signature() const { return skill || (flags & kSignatureFlags); }
    bool variant() const { return key.find(kVariantMark) != std::string::npos; }   // a story variant; enemies only

    // >> a unit of class j can attack with it <<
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
    std::vector<size_t> pool[kWeaponKinds];   // the plain weapons, by type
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

    // >> each forged copy goes to its plain weapon <<
    for (size_t i = 0; i < w.list.size(); ++i) {
        const ClassWeapon& c = w.list[i];
        const auto [plain, d] = split_level(c.key);
        const auto b = w.by_key.find(plain);
        if (!c.drawn() || plain == c.key || b == w.by_key.end() || !w.list[b->second].drawn()) continue;
        w.list[b->second].copies[d] = i;
    }
    g_weapons_known = true;
}

// >> the draw <<
struct ClassDraw {
    std::vector<size_t> boons, banes;
    std::string line[kDivineTier + 1];   // Beginner to Divine, from 1

    int aptitude(size_t i) const {
        if (std::find(boons.begin(), boons.end(), i) != boons.end()) return 1;
        if (std::find(banes.begin(), banes.end(), i) != banes.end()) return -1;
        return 0;
    }

    std::string reclass(const ClassJobs& jobs, const std::string& old) const {
        std::string now = line[std::max(jobs.tier_of(old), 1)];
        if (old.ends_with(kDismountSuffix)) {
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

// >> an index, drawn by these weights <<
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

// >> what a class's boons can pull on <<
uint64_t aptitude_total(const ClassJob& j) {
    uint64_t t = 0;
    for (size_t i = 0; i < kTypes; ++i)
        if (i != kSpecial) t += static_cast<uint64_t>(std::max(0, j.apt[i]));
    return t;
}

// >> a tier's mean aptitude_total, as a fraction; the Elephant Rider counts as a Master too <<
std::pair<uint64_t, uint64_t> tier_mean(const ClassJobs& jobs, uint8_t tier) {
    uint64_t sum = 0, n = 0;
    for (const ClassJob& j : jobs.list)
        if (jobs.drawable(j.key) && (j.tier == tier || (tier == kMasterTier && j.key == kElephant))) sum += aptitude_total(j), ++n;
    return {sum, n};
}

// >> in tenths <<
uint64_t class_pull(const ClassJob& j, const std::pair<uint64_t, uint64_t>& mean, const ClassDraw& d) {
    int g = 0;
    for (size_t i : d.boons) g += std::max(0, j.apt[i]);
    for (size_t i : d.banes) g -= std::max(0, j.apt[i]);
    if (g <= 0) return kPullBase;
    return kPullBase + kPullMatch * static_cast<uint64_t>(g) * mean.first / (aptitude_total(j) * mean.second);
}

// >> Job.bin links low below up <<
bool class_linked(const ClassJob& up, const ClassJob& low) { return up.lower == low.key || low.upper == up.key; }

struct TopLine {
    const ClassJob *a, *m, *d;   // Advanced, Master, Divine; the Elephant Rider is its own Master
};

// >> every line a character can draw; their order is part of every seed <<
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

// >> the Elephant Rider's line has no Master, so it counts only once <<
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

    // >> the top first (Advanced, Master and Divine as one), then down the tree <<
    const std::vector<TopLine> lines = top_lines(jobs, female);
    std::pair<uint64_t, uint64_t> means[kDivineTier + 1] = {};
    for (uint8_t t : {kAdvancedTier, kMasterTier, kDivineTier}) means[t] = tier_mean(jobs, t);
    std::vector<TopLine> pool = lines;
    if (std::any_of(std::begin(kMasterStarters), std::end(kMasterStarters), [&](const char* x) { return ident == x; })) {
        // >> the Master first, by the boons alone <<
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

    // >> a bane the line cannot have, such as Bows on a Ranger, moves to a free type or goes away <<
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

std::string class_draw_line(const std::string& ident, const ClassDraw& d) {
    std::string traits;
    for (size_t i : d.boons) traits += (traits.empty() ? "+" : " +") + std::string(kClassTypeNames[i]);
    for (size_t i : d.banes) traits += (traits.empty() ? "-" : " -") + std::string(kClassTypeNames[i]);
    if (traits.empty()) traits = "-";
    std::string line;
    for (int tier = 1; tier <= kDivineTier; ++tier) line += (tier == 1 ? "" : " > ") + class_name(d.line[tier]);
    return ident + ": " + traits + " | " + line;
}

// >> a unit's attack: one of the five weapon types, or a class's own weapon <<
bool is_class_weapon(const std::string& k) {
    const ClassWeapon* w = k.empty() ? nullptr : g_weapons.get(k);
    return w && (w->kind < kWeaponKinds || g_jobs.own_weapons.count(k));
}

// >> the story stages <<
uint8_t map_stage(std::string name) {
    if (name.ends_with(".bin")) name.erase(name.size() - 4);
    if (name.ends_with("_Display")) name.erase(name.size() - 8);
    for (const auto& [m, st] : kMapStages)
        if (name == m) return st;
    return 1;
}

uint8_t recruit_stage(const std::string& ident) {
    for (const auto& [i, st] : kRecruitStages)
        if (ident == i) return st;
    return 1;
}

// >> the Flame Lords stay at plain weapons <<
uint8_t weapon_stage(const std::string& pid, uint8_t stage) {
    const bool plain = std::find(std::begin(kPlainWeaponRecords), std::end(kPlainWeaponRecords), pid) != std::end(kPlainWeaponRecords);
    return plain ? kPlainStage : stage;
}

// >> a recruit: when it joins; a story record: its map's stage, which its PID names <<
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

// >> the story stage of a part and chapter <<
uint8_t stage_of(int part, int chapter) {
    if (part == 1) return chapter < kStageChapter ? 1 : 2;
    return part == 0 ? kPrologueStage : part == 2 ? 3 : part == 3 ? 4 : 1;
}

// >> 4 -> "4 and up" <<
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

// >> the copy of a plain weapon this stage gives: the highest one up to the level drawn <<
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

// >> the weapon types a unit draws from: the ones its class needs, else any it can use, with a rank and a weapon to wield <<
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

// >> a plain weapon of the unit's own level, or none <<
// >> player: no story variant; only: this type, if possible; exclude: what the receiver already has <<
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

// >> pick_weapon, upgraded by the story stage; "" -> none <<
std::string draw_weapon(uint64_t& s, const std::string& job, const uint8_t* ranks, const std::vector<size_t>& boons, uint8_t stage,
                        bool player, int only = -1) {
    const ClassWeapon* w = pick_weapon(s, job, ranks, boons, player, only);
    return w ? upgrade(s, *w, stage) : std::string();
}

// >> what the story gifts read <<
namespace {
// >> the copy at this level, else its highest below, else the plain one <<
std::string class_at_level(const ClassWeapon& w, int level) {
    const ClassWeapon* best = &w;
    for (const auto& [n, i] : w.copies)
        if (level > 0 && n <= level) best = &g_weapons.list[i];
    return best->key;
}
}  // namespace

bool gift_classes_known() { return !g_jobs.list.empty() && g_weapons_known; }

// >> from the base records: a model of their own, nothing borrowed <<
void gift_receivers(const std::vector<uint8_t>& person, std::unordered_map<std::string, GiftReceiver>* out,
                    std::unordered_map<std::string, std::string>* idents) {
    out->clear(), idents->clear();
    Bin b;
    PersonTable t;
    std::string why;
    uint32_t f_class = 0, f_items = 0, f_early = 0, rank[kTypes] = {}, apt[kTypes] = {};
    if (!b.open(person.data(), person.size()) || !find_person(b, &t, &why) || !find_field(b, t, kTableJob, 16, &f_class) ||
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
        // >> a Commoner is a flamelord before the exam: draws as its Beginner class <<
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
            if (!x.empty()) r.owned.insert(split_level(x).first);

        // >> no rank its class can use -> E in its best type <<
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

// >> "" -> none fits <<
std::string gift_weapon(uint64_t& s, const GiftReceiver& r, int level) {
    if (!g_jobs.get(r.job)) return "";
    const ClassWeapon* w = pick_weapon(s, r.job, r.ranks, r.boons, true, -1, &r.owned);
    return w ? class_at_level(*w, level) : std::string();
}

// >> same type and rank need as base; "" -> it stays <<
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

// >> special weapons stay, the others are drawn again; returns how many were drawn or added <<
// >> one is added beside a special weapon on its own, or (ensure) when the unit has none it can wield <<
// >> want: a type it must carry, for its forced arts; -1 -> any <<
// >> a magic-only unit gets a usable item instead, and swapped names its slot; a recruit always gets one <<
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
        // >> magic only: one item at most <<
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

// >> Person.bin <<
struct ClassRecord {
    std::string job;
    uint8_t ranks[kTypes] = {};
    std::vector<size_t> boons;
    bool base = false;
};

std::unordered_map<std::string, ClassRecord> g_class_records;
bool g_class_records_known = false;

// >> for edit_growth_plans: a class plan -> its character's draw; a plan two characters share stays <<
std::unordered_map<std::string, ClassDraw> g_plan_draws;
size_t g_plan_shared = 0;
bool g_plan_known = false;

std::vector<std::string> class_idents() {
    std::vector<std::string> out(std::begin(kPool), std::end(kPool));
    out.push_back(kEshmelIdent);
    return out;
}

std::vector<std::string> boss_idents() { return {std::begin(kBossIdents), std::end(kBossIdents)}; }

// >> in the order drawn <<
std::vector<std::string> boss_keys() {
    std::vector<std::string> out = boss_idents();
    out.insert(out.end(), std::begin(kBossRecords), std::end(kBossRecords));
    return out;
}

bool is_boss_record(const std::string& key) {
    return std::find(std::begin(kBossRecords), std::end(kBossRecords), key) != std::end(kBossRecords);
}

// >> for the stats: the same draw the classes use; false -> Job.bin was not read <<
bool stats_class_line(uint64_t seed, const std::string& ident, bool female, std::vector<std::string>* line, std::vector<size_t>* boons,
                      std::vector<size_t>* banes) {
    if (!g_jobs_known) return false;
    const ClassDraw dr = draw_character(seed, ident, g_jobs, female);
    line->assign(dr.line + 1, dr.line + kDivineTier + 1);
    *boons = dr.boons, *banes = dr.banes;
    return true;
}

// >> needed: weapon and magic types the line needs; used: every type it needs or is strong in <<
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

// >> -1 -> no such class <<
int job_tier(const std::string& key) {
    const ClassJob* j = g_jobs.get(key);
    return j ? j->tier : -1;
}

// >> a class of the line rides <<
bool line_mounted(const std::vector<std::string>& line) {
    return std::any_of(line.begin(), line.end(), [](const std::string& k) { return g_jobs.mount_kind(k) >= 0; });
}

// >> with a mount, or its dismounted twin <<
bool class_mounted(const std::string& key) { return g_jobs.mount_kind(key) >= 0 || key.ends_with(kDismountSuffix); }

// >> the weapon types a record's class can wield; empty -> no class, or not known <<
std::vector<size_t> record_wield_kinds(const Bin& b, const Table& t, uint64_t rec) {
    uint32_t f_class = 0, rank[kTypes] = {};
    if (!g_jobs_known || !g_weapons_known || !find_field(b, t, kTableJob, 16, &f_class)) return {};
    for (size_t i = 0; i < kTypes; ++i)
        if (!find_typed_field(b, t, kClassPersonRanks[i], "u8", &rank[i])) return {};

    const std::string job = b.string(rec + f_class) ? b.string(rec + f_class) : "";
    if (g_jobs.tier_of(job) < 0) return {};
    uint8_t ranks[kTypes] = {};
    for (size_t i = 0; i < kTypes; ++i) ranks[i] = b.u8(rec + rank[i]);
    return wield_kinds(job, ranks, false);
}

// >> a record's boons and banes: aptitude above and below 0 <<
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

std::vector<uint8_t> apply_person_classes(const std::vector<uint8_t>& d, uint64_t seed, bool* changed) {
    *changed = false;
    if (!g_jobs_known || !g_weapons_known) {
        NXLOG_W(kTag, "randomizer: Person.bin: Job.bin or Item.bin was not read first: classes are not randomized");
        return d;
    }

    Bin b;
    PersonTable t;
    std::string why;
    uint32_t f_class, f_early, f_late, f_items, f_focus, f_force, f_standing, rank_f[kTypes], apt_f[kTypes];
    if (!b.open(d.data(), d.size()) || !find_person(b, &t, &why) || !find_field(b, t, kTableJob, 16, &f_class) ||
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

    const std::vector<std::string> idents = class_idents();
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
        if (is_boss_record(ident)) continue;   // a story record on its own; no base record
        if (!base.count(ident) && b.is_ptr(rec + t.f_aid) && !b.is_ptr(rec + t.f_reuse)) base[ident] = rec;
    }

    Grow e(d.data(), d.size());
    std::vector<std::pair<uint64_t, std::vector<std::string>>> arrays;
    std::vector<std::string> lines;
    std::string lords;   // the flamelords' standings, for the log
    g_class_records.clear();
    size_t n_recs = 0, n_weapons = 0, n_spells = 0, n_swapped = 0, drawn = 0, bosses = 0;
    const std::vector<std::string> forced_spells = forced_attack_spells();

    // >> the class plans each character's records name <<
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
        std::vector<std::string> glids;   // only the pool has class plans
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

            // >> a flamelord waits for the exam, in a drawn standing <<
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

            // >> no rank its class can use -> E in its best type <<
            int best = -1;
            bool any = false;
            for (size_t k = 0; k < kWeaponKinds; ++k) {
                if (nj.apt[k] < 0) continue;
                if (best < 0 || nj.apt[k] > nj.apt[best]) best = static_cast<int>(k);
                any = any || cr.ranks[k];
            }
            if (best >= 0 && !any) cr.ranks[best] = kERank;
            for (size_t i = 0; i < kTypes; ++i) e.data()[rec + rank_f[i]] = cr.ranks[i];

            // >> magic only: a forced attack spell, unless it has one <<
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

// >> Growth.bin: the class plans follow each character's line; late: after Person.bin <<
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

    std::vector<uint32_t> cols;   // the levels, in schema order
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

// >> the maps; late: after Person.bin <<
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

        // >> the key names weapons only: the spells edit the same map first <<
        std::string key = std::string("carry|") + pid + "|";
        for (size_t k = 0; k < slots.size(); ++k) key += (k ? "|" : "") + std::to_string(slots[k]) + ":" + items[slots[k]];
        uint64_t s = seed ^ kClassSalt ^ fnv1a64_str(key);

        std::vector<std::string> now = items;
        bool had = false;
        for (size_t i : slots) had = had || b.u32(rec + f_drops[i]) != 0;
        const bool player = army == kPlayerArmy || had;   // its weapons may end up with the player
        const auto wi = g_art_kinds.find(pid);   // the type its forced arts need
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
            for (size_t i : swapped) {   // a class item always drops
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

    const std::string here = name.ends_with(".bin") ? name.substr(0, name.size() - 4) : name;
    auto large = [](const char* pid) {
        const auto ri = pid ? g_class_records.find(pid) : g_class_records.end();
        const ClassJob* j = ri == g_class_records.end() ? nullptr : g_jobs.get(ri->second.job);
        return j && j->size >= kLarge;
    };

    const RoomMap* room = nullptr;
    for (const RoomMap& r : kRoomMaps)
        if (here == r.map) room = &r;
    std::set<uint64_t> changed;   // placements changed for a 2x2 class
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

// >> what the enemy drops read <<
bool drop_tables_known() { return !g_jobs.list.empty() && g_weapons_known; }

// >> the slot of the weapon it fights with, the first its class can use; -1 -> none <<
int drop_fighting_slot(const std::string& job, const std::vector<std::string>& items) {
    const ClassJob* j = job.empty() ? nullptr : g_jobs.get(job);
    if (!j) return -1;
    for (size_t i = 0; i < items.size(); ++i) {
        const ClassWeapon* w = items[i].empty() ? nullptr : g_weapons.get(items[i]);
        if (w && w->kind < kWeaponKinds && j->apt[w->kind] >= 0) return static_cast<int>(i);
    }
    return -1;
}

// >> a lord's own weapon, or a story variant <<
bool drop_never(const std::string& key) {
    const ClassWeapon* w = g_weapons.get(key);
    return w && ((w->flags & 0x4000u) || w->variant());
}

// >> "" -> not reclassed <<
std::string class_record_job(const std::string& pid) {
    const auto it = g_class_records.find(pid);
    return it == g_class_records.end() ? "" : it->second.job;
}

const std::vector<std::string>& boss_records() {
    static const std::vector<std::string> v(std::begin(kBossRecords), std::end(kBossRecords));
    return v;
}

// >> what a Master class carries here: the best that is neither cursed nor legendary, forged up to +3 <<
const std::set<std::string> kSilver = {
    "IID_\xe9\x8a\x80\xe3\x81\xae\xe5\x89\xa3",   // IID_銀の剣 [Silver Sword]
    "IID_\xe9\x8a\x80\xe3\x81\xae\xe6\xa7\x8d",   // IID_銀の槍 [Silver Spear]
    "IID_\xe9\x8a\x80\xe3\x81\xae\xe6\x96\xa7",   // IID_銀の斧 [Silver Axe]
    "IID_\xe9\x8a\x80\xe3\x81\xae\xe5\xbc\x93",   // IID_銀の弓 [Silver Bow]
    "IID_\xe9\x8a\x80\xe3\x81\xae\xe7\xb1\xa0\xe6\x89\x8b",   // IID_銀の籠手 [Silver Gauntlets]
};
// >> without a weapon type: strong, accurate and more than one cast <<
constexpr const char* kStrongBlack[] = {
    "IID_\xe3\x82\xa8\xe3\x82\xaf\xe3\x82\xb9\xe3\x82\xab\xe3\x83\xaa\xe3\x83\x90\xe3\x83\xbc",   // IID_エクスカリバー [Excalibur]
    "IID_\xe3\x82\xa2\xe3\x83\xad\xe3\x83\xbc",   // IID_アロー [Sagittae]
    "IID_\xe3\x83\x87\xe3\x82\xb9\xce\x93",   // IID_デスΓ [Death]
    "IID_\xe7\xa1\x9d\xe5\xad\x90\xe3\x81\xae\xe8\xbb\x8a\xe8\xbc\xaa",   // IID_硝子の車輪 [Glass Wheel]
    "IID_\xe3\x82\xa2\xe3\x82\xa4\xe3\x82\xb9\xe3\x83\x96\xe3\x83\xac\xe3\x83\xbc\xe3\x83\x89",   // IID_アイスブレード [Ice Blade]
};
constexpr const char* kStrongWhite[] = {
    "IID_\xe3\x82\xaa\xe3\x83\xbc\xe3\x83\xa9",   // IID_オーラ [Aura]
    "IID_\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\x88",   // IID_スターライト [Starlight]
};
// >> what a Divine class carries: the strongest dark weapon of each type <<
constexpr const char* kDark[] = {
    "IID_\xe3\x83\x9e\xe3\x83\xbc\xe3\x82\xba\xe3\x81\xae\xe9\x97\x87\xe5\x89\xa3",   // IID_マーズの闇剣 [Shadowing Sword]
    "IID_\xe9\x97\x87\xe6\xa7\x8d\xe3\x83\xb4\xe3\x82\xa7\xe3\x83\xb3\xe3\x83\x87\xe3\x83\x83\xe3\x82\xbf",   // IID_闇槍ヴェンデッタ [Dark Vendetta]
    "IID_\xe8\xb5\xa4\xe3\x81\x8d\xe9\x97\x87\xe6\x96\xa7",   // IID_赤き闇斧 [Dark Bloodaxe]
    "IID_\xe3\x83\x98\xe3\x83\x80\xe3\x82\xb0\xe3\x81\xae\xe9\x97\x87\xe5\xbc\x93",   // IID_ヘダグの闇弓 [Hedagg's Dark Bow]
    "IID_\xe9\x97\x87\xe7\x94\xb2\xe3\x83\x89\xe3\x83\xb3\xe3\x83\x87\xe3\x83\x9c\xe3\x83\x83\xe3\x82\xaf",   // IID_闇甲ドンデボック [Dark Dondebok]
};
constexpr size_t kBlackMagic = 5;   // in kClassPersonRanks
constexpr int kPlaceTries = 100;

// >> what the plain soldiers carry there <<
constexpr const char* kArms[] = {
    "IID_\xe9\x8a\x80\xe3\x81\xae\xe5\x89\xa3",   // IID_銀の剣 [Silver Sword]
    "IID_\xe9\x8a\x80\xe3\x81\xae\xe6\xa7\x8d",   // IID_銀の槍 [Silver Spear]
    "IID_\xe3\x82\xb9\xe3\x83\xac\xe3\x83\xb3\xe3\x83\x89\xe3\x82\xb9\xe3\x83\x94\xe3\x82\xa2",   // IID_スレンドスピア [Slend Spear]
    "IID_\xe9\x8a\x80\xe3\x81\xae\xe6\x96\xa7",   // IID_銀の斧 [Silver Axe]
    "IID_\xe3\x82\xb5\xe3\x82\xac\xe3\x83\xaa\xe3\x82\xb9",   // IID_サガリス [Sagaris]
    "IID_\xe9\x8a\x80\xe3\x81\xae\xe5\xbc\x93",   // IID_銀の弓 [Silver Bow]
    "IID_\xe9\x8a\x80\xe3\x81\xae\xe7\xb1\xa0\xe6\x89\x8b",   // IID_銀の籠手 [Silver Gauntlets]
};
constexpr const char* kBlackSpell = "IID_\xe3\x83\x9c\xe3\x83\xab\xe3\x82\xac\xe3\x83\x8e\xe3\x83\xb3";   // IID_ボルガノン [Bolganone]

bool lineDraw(uint64_t seed, std::string ident, bool female, uint8_t tier, ClassDraw* draw) {
    *draw = draw_character(seed, ident, g_jobs, female);
    for (int i = 0; g_jobs.tier_of(draw->line[tier]) != tier; ++i) {   // the Elephant Rider's line has no Master class
        if (i == kPlaceTries) return false;
        ident += "+";
        *draw = draw_character(seed, ident, g_jobs, female);
    }
    return true;
}

std::string placeWeapon(uint64_t s, const std::string& job, const std::vector<size_t>& boons, int tier) {
    const ClassJob& j = *g_jobs.get(job);
    if (tier == kDivineTier) {
        std::vector<std::string> dark;
        for (const char* key : kDark)
            if (const ClassWeapon* w = g_weapons.get(key); w && w->usable(j, j.least)) dark.push_back(key);
        if (!dark.empty()) return dark[static_cast<size_t>(splitmix64(s) % dark.size())];
    } else {
        std::set<std::string> others;
        for (const ClassWeapon& w : g_weapons.list)
            if (!kSilver.count(w.key)) others.insert(w.key);
        if (const ClassWeapon* silver = pick_weapon(s, job, j.least, boons, false, -1, &others)) return upgrade(s, *silver, map_stage("SC00_15"));
    }
    if (j.least[kBlackMagic]) return kStrongBlack[splitmix64(s) % std::size(kStrongBlack)];
    return kStrongWhite[splitmix64(s) % std::size(kStrongWhite)];
}

bool placeTables() { return !g_jobs.list.empty() && g_weapons_known; }

bool placeClass(uint64_t seed, const std::string& ident, const std::string& pid, bool master, bool female, std::string* job, std::string* weapon) {
    const uint8_t tier = master ? kMasterTier : kDivineTier;
    ClassDraw draw;
    if (!lineDraw(seed, ident, female, tier, &draw)) return false;
    *job = draw.line[tier];
    *weapon = placeWeapon(seed ^ kClassSalt ^ fnv1a64_str("place|" + pid), *job, draw.boons, tier);
    return true;
}

uint64_t balSeed(uint64_t seed, const std::string& key) { return seed ^ kClassSalt ^ fnv1a64_str("bal|" + key); }

bool balKit(uint64_t seed, const std::string& ident, bool female, std::string* job, std::vector<std::string>* items) {
    if (job->empty()) {
        ClassDraw draw;
        if (!lineDraw(seed, ident, female, kMasterTier, &draw)) return false;
        *job = draw.line[kMasterTier];
    }

    const ClassJob* j = g_jobs.get(*job);
    if (!j) return false;
    uint64_t s = balSeed(seed, ident);
    std::vector<const char*> arms;
    for (const char* key : kArms)
        if (const ClassWeapon* w = g_weapons.get(key); w && w->usable(*j, j->least)) arms.push_back(key);
    if (!arms.empty()) *items = {arms[splitmix64(s) % arms.size()]};
    else if (j->least[kBlackMagic]) *items = {kBlackSpell};
    else *items = {kStrongWhite[splitmix64(s) % std::size(kStrongWhite)], kHealSpell};
    return true;
}

// >> what the duels draw from <<
bool duel_classes_known() { return !g_jobs.list.empty() && g_weapons_known; }

// >> of this tier, and able to use this weapon type <<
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

// >> a plain weapon nearest this rank band (the lower on a tie), then its copy at this level; "" -> none <<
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
