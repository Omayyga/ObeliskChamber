// >> the characters' looks, AssetTable.bin: living and Underworld looks, cutscene portraits, standing motions, class outfits <<
// >> a late edit: it needs Person.bin's swaps first <<
#include "randomizer_internal.h"

#include <zstd.h>

namespace nxrt::games::ObeliskChamber::randomizer {

// >> a unit of the Underworld Army has the keyword SID_冥界兵 [Underworld Soldier], which gives it its Underworld look <<
// >> these characters only have that look, so they get a living one too <<
const char* const kLivingLooks[] = {
    "\xe3\x83\x96\xe3\x83\xac\xe3\x82\xb6\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // ブレザ冥闘士 [Breza]
    "\xe3\x82\xa2\xe3\x83\xa9\xe3\x82\xb4\xe5\xa4\xa7\xe7\x8e\x8b\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // アラゴ大王冥闘士 [King Arago]
    "\xe3\x83\x8f\xe3\x83\xb3\xe3\x83\x8e\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // ハンノ冥闘士 [Hanno]
    "\xe3\x83\xb4\xe3\x82\xa1\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xab\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // ヴァンダル冥闘士 [Vandahl]
    "\xe3\x83\x89\xe3\x83\xac\xe3\x82\xa4\xe3\x82\xaf\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // ドレイク冥闘士 [Drake]
    "\xe3\x82\xb3\xe3\x83\xbc\xe3\x82\xa8\xe3\x83\xb3\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // コーエン冥闘士 [Cohen]
    "\xe3\x83\x9e\xe3\x83\x8f\xe3\x83\x9e\xe3\x83\x89\xe3\x82\xa5\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // マハマドゥ冥闘士 [Mahadu]
};

// >> the pool characters with no Underworld look: each gets one <<
const char* const kUnderworldForms[] = {
    "\xe3\x83\x94\xe3\x83\xbc\xe3\x83\x86\xe3\x83\xab",   // ピーテル [Peter]
    "\xe3\x82\xa6\xe3\x83\xab\xe3\x82\xbf\xe3\x83\xb3\xe3\x83\x89",   // ウルタンド [Ultand]
    "\xe3\x83\x9e\xe3\x82\xaf\xe3\x82\xb7\xe3\x83\xa0",   // マクシム [Maxim]
    "\xe3\x82\xb4\xe3\x83\xa9\xe3\x82\xa4\xe3\x82\xa2\xe3\x82\xb9",   // ゴライアス [Goliath]
    "\xe3\x83\x80\xe3\x83\xb3\xe3\x83\x86",   // ダンテ [Dante]
    "\xe3\x82\xa8\xe3\x82\xb9\xe3\x83\xa1\xe3\x83\xa9\xe3\x83\xab\xe3\x83\x80",   // エスメラルダ [Esmeralda]
    "\xe3\x83\x9f\xe3\x82\xab\xe3\x82\xa8\xe3\x83\xa9",   // ミカエラ [Mikaela]
    "\xe3\x82\xaa\xe3\x83\xab\xe3\x83\x98\xe3\x83\xab",   // オルヘル [Orchel]

    "\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa8\xe3\x82\xb4",   // ディエゴ [Diego]
    "\xe3\x83\xad\xe3\x83\xac\xe3\x83\x83\xe3\x82\xbf",   // ロレッタ [Loretta]
    "\xe3\x82\xbb\xe3\x83\x86\xe3\x82\xb9",   // セテス [Seteth]
    "\xe3\x83\x8b\xe3\x83\x8d",   // ニネ [Ninae]
    "\xe3\x83\xaa\xe3\x83\xaa\xe3\x82\xa2\xe3\x83\xb3",   // リリアン [Lilian]
    "\xe3\x83\xa9\xe3\x82\xa4\xe3\x82\xb5\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xbc",   // ライサンダー [Lysander]
    "\xe3\x83\xab\xe3\x83\xab\xe3\x83\x87\xe3\x82\xa3\xe3\x83\xa4\xe3\x83\xbc",   // ルルディヤー [Ludia]
    "\xe3\x82\xb7\xe3\x83\xa2\xe3\x83\xb3",   // シモン [Simon]

    "\xe3\x83\x95\xe3\x82\xa3\xe3\x82\xa2\xe3\x83\x8a",   // フィアナ [Fianna]
    "\xe3\x82\xb7\xe3\x83\xad\xe3\x83\x83\xe3\x82\xb3",   // シロッコ [Sirocco]
    "\xe3\x82\xaa\xe3\x83\xaa\xe3\x83\xb3\xe3\x83\x94\xe3\x82\xa2",   // オリンピア [Olympia]
    "\xe3\x83\xa0\xe3\x82\xa6",   // ムウ [Mu]
    "\xe3\x83\x8a\xe3\x82\xb8\xe3\x83\xa3",   // ナジャ [Nezha]
    "\xe3\x83\x80\xe3\x82\xa4\xe3\x83\x88\xe3\x82\xa6",   // ダイトウ [Dadao]
    "\xe3\x83\x8f\xe3\x83\xab\xe3\x83\xb4\xe3\x82\xa3\xe3\x83\xb3",   // ハルヴィン [Halvin]
    "\xe3\x82\xb3\xe3\x82\xa6\xe3\x82\xab",   // コウカ [Hong Hua]

    "\xe3\x83\x88\xe3\x83\xad\xe3\x82\xa4\xe3\x82\xa2",   // トロイア [Troy]
    "\xe3\x82\xbd\xe3\x83\x86\xe3\x82\xa3\xe3\x82\xb9",   // ソティス [Sothis]
    "\xe3\x83\x95\xe3\x82\xa9\xe3\x83\x88\xe3\x83\x8a",   // フォトナ [Fortuna]
    "\xe3\x83\xa6\xe3\x83\xbb\xe3\x83\x95\xe3\x82\xa1\xe3\x82\xb9",   // ユ・ファス [Yu Phas]
    "\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\xa9\xe3\x83\xbc",   // ライラー [Lyrah]
    "\xe3\x82\xa4\xe3\x82\xb7\xe3\x82\xa8\xe3\x83\x88",   // イシエト [Eishet]
    "\xe3\x82\xbd\xe3\x83\xac\xe3\x83\xab",   // ソレル [Solel]
    "\xe3\x82\xb8\xe3\x83\xa5\xe3\x83\xa9",   // ジュラ [Jurah]

    "\xe3\x83\x9e\xe3\x83\xbc\xe3\x82\xba",   // マーズ [Mars]
    "\xe3\x82\xb9\xe3\x83\x9f\xe3\x83\xab\xe3\x83\x8e\xe3\x82\xb9",   // スミルノス [Smyrnos]
    "\xe3\x82\xaf\xe3\x83\xac\xe3\x83\xbc\xe3\x83\xab",   // クレール [Credna]
    "\xe3\x82\xab\xe3\x83\xbc\xe3\x83\xa9",   // カーラ [Kalla]
    "\xe3\x82\xa2\xe3\x82\xa6\xe3\x83\xad\xe3\x83\xa9",   // アウロラ [Aurora]
    "\xe3\x82\xb0\xe3\x82\xb6\xe3\x83\xa9\xe3\x83\xb3",   // グザラン [Guzran]
    "\xe3\x83\xa8\xe3\x83\xbc\xe3\x82\xab\xe3\x82\xa4",   // ヨーカイ [Yang Jie]
    "\xe3\x82\xa4\xe3\x82\xaa",   // イオ [Io]

    "\xe3\x83\x9a\xe3\x83\x9a",   // ペペ [Peppe]
    "\xe3\x83\x8e\xe3\x82\xaf\xe3\x83\x81\xe3\x83\xa5\xe3\x83\xa9",   // ノクチュラ [Noctula]
    "\xe3\x82\xbd\xe3\x83\x95\xe3\x82\xa3\xe3\x82\xa2",   // ソフィア [Sofia]
    "\xe3\x82\xab\xe3\x82\xbf\xe3\x83\xbc\xe3\x83\x8b\xe3\x83\xa3",   // カターニャ [Catania]
    "\xe3\x83\x8c\xe3\x83\x87\xe3\x82\xa3\xe3\x83\xbc\xe3\x83\x8c",   // ヌディーヌ [Nydine]
    "\xe3\x82\xb6\xe3\x83\xbc\xe3\x82\xb3\xe3\x83\x8d",   // ザーコネ [Zarcone]
    "\xe3\x83\x9e\xe3\x82\xb8\xe3\x83\xbc\xe3\x83\x87",   // マジーデ [Majide]
    "\xe3\x83\x99\xe3\x83\xb3\xe3\x83\x87\xe3\x82\xa3\xe3\x83\x83\xe3\x83\x84",   // ベンディッツ [Benditz]

    "\xe3\x82\xa4\xe3\x83\x8b\xe3\x82\xaa\xe3\x83\x8b",   // イニオニ [Inyoni]
    "\xe3\x82\xb8\xe3\x83\xa3\xe3\x82\xb9\xe3\x83\x9f\xe3\x83\xb3",   // ジャスミン [Jasmine]
    "\xe3\x82\xa2\xe3\x83\xac\xe3\x82\xad\xe3\x82\xb5\xe3\x83\xb3\xe3\x83\x89\xe3\x83\xa9",   // アレキサンドラ [Alexandra]
    "\xe3\x83\x8c\xe3\x83\x83\xe3\x83\x84\xe3\x82\xa9",   // ヌッツォ [Nuzzuo]
    "\xe3\x82\xbb\xe3\x83\xb3\xe3\x83\x88\xe3\x83\xaa\xe3\x82\xaa\xe3\x83\xb3",   // セントリオン [Centurio]
    "\xe3\x82\xa2\xe3\x82\xb9\xe3\x83\xaf\xe3\x83\xb3",   // アスワン [Aswan]
    "\xe3\x82\xaf\xe3\x83\xac\xe3\x82\xaa\xe3\x83\x96\xe3\x83\xad\xe3\x82\xb9",   // クレオブロス [Cleobulus]
    "\xe3\x83\x9f\xe3\x83\xa5\xe3\x82\xbd\xe3\x83\xb3",   // ミュソン [Myson]

    "\xe3\x83\x8d\xe3\x82\xa4\xe3\x82\xb5\xe3\x83\xb3",   // ネイサン [Nathan]
    "\xe3\x82\xad\xe3\x83\xaa\xe3\x83\xbc\xe3\x82\xaf",   // キリーク [Creek]
    "\xe3\x82\xad\xe3\x83\xad\xe3\x82\xa4\xe3\x82\xab",   // キロイカ [Kiroc]
    "\xe3\x82\xa2\xe3\x83\xb3\xe3\x83\x8a",   // アンナ [Anna]
    "\xe3\x82\xb0\xe3\x83\xa9\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa6\xe3\x82\xb9",   // グラディウス [Gladius]
    "\xe3\x82\xaf\xe3\x83\xa9\xe3\x83\x97\xe3\x82\xab",   // クラプカ [Klapka]
    "\xe3\x82\xbf\xe3\x83\x9b\xe3\x82\xa6\xe3\x83\x8b\xe3\x82\xa2",   // タホウニア [Tahonia]
    "\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x88\xe3\x83\xbc\xe3\x83\xab",   // カストール [Castor]

    "\xe3\x83\x8e\xe3\x83\xa0\xe3\x83\xb4\xe3\x82\xa7\xe3\x83\x87",   // ノムヴェデ [Nomved]
    "\xe3\x83\xad\xe3\x83\xb3",   // ロン [Long]
    "\xe3\x82\xac\xe3\x83\xb3\xe3\x82\xb7\xe3\x83\xb3",   // ガンシン [Yanjin]
    "\xe3\x82\xbc\xe3\x83\x8e\xe3\x83\xb3",   // ゼノン [Zenon]
    "\xe3\x82\xab\xe3\x83\xbc\xe3\x83\xab",   // カール [Karle]
    "\xe3\x83\x93\xe3\x82\xb8\xe3\x83\xa7\xe3\x82\xa6",   // ビジョウ [Bjor]

    "\xe3\x83\x99\xe3\x83\xa9\xe3\x83\x95\xe3\x82\xa3",   // ベラフィ [Poloni]
    "\xe3\x82\xac\xe3\x83\x96\xe3\x83\xaa\xe3\x82\xa8\xe3\x83\xab",   // ガブリエル [Gabriel]
    "\xe3\x82\xaa\xe3\x83\xab\xe3\x83\x95\xe3\x82\xa7\xe3\x82\xa6\xe3\x82\xb9",   // オルフェウス [Orpheus]
    "\xe3\x82\xab\xe3\x82\xbf\xe3\x83\xaa\xe3\x83\x8a",   // カタリナ [Katarina]
    "\xe3\x83\x8f\xe3\x83\xb3\xe3\x83\x8b\xe3\x83\x90\xe3\x83\xab",   // ハンニバル [Hannibal]
    "\xe3\x82\xb3\xe3\x83\xb3\xe3\x83\xbb\xe3\x83\xa0\xe3\x83\xbc",   // コン・ムー [Kumos]
};

constexpr const char* kUnderworldSuffix = "\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab";   // 冥闘士 [Underworld warrior]; ends the name of an Underworld look
constexpr const char* kTemplateLook = "\xe3\x83\x96\xe3\x83\xac\xe3\x82\xb6\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab";   // ブレザ冥闘士 [Breza]; the new look entries are copies of his
constexpr const char* kTemplateAid = "AID_\xe3\x83\x96\xe3\x83\xac\xe3\x82\xb6";   // AID_ブレザ [Breza]
constexpr const char* kFieldVoice = "\xe3\x83\x9c\xe3\x82\xa4\xe3\x82\xb9";   // ボイス [voice]

constexpr const char* kTableFaces = "\xe5\xae\xb9\xe5\xa7\xbf\xe6\x83\x85\xe5\xa0\xb1";   // 容姿情報 [look info]
constexpr const char* kFieldKeywords = "\xe3\x82\xad\xe3\x83\xbc\xe3\x83\xaf\xe3\x83\xbc\xe3\x83\x89";   // キーワード [keywords]
constexpr const char* kFieldFace = "\xe3\x83\x95\xe3\x82\xa7\xe3\x82\xa4\xe3\x82\xb9";   // フェイス [face]
constexpr const char* kFieldSkin = "\xe8\x82\x8c\xe3\x82\xab\xe3\x83\xa9\xe3\x83\xbc";   // 肌カラー [skin colour]
constexpr const char* kFieldLip = "\xe5\x8f\xa3\xe7\xb4\x85\xe8\x89\xb2";   // 口紅色 [lipstick colour]
constexpr const char* kFieldHair = "\xe9\xab\xaa\xe3\x82\xab\xe3\x83\xa9\xe3\x83\xbc";   // 髪カラー [hair colour]
constexpr const char* kFieldSpecial = "\xe7\x89\xb9\xe6\xae\x8a";   // 特殊 [special]; 1 -> the Underworld tint

// >> the flamelords' Underworld looks: Prologue Ch. 2's cutscene and death quotes ask for them by name <<
const char* const kCutsceneFaces[] = {
    "\xe3\x82\xab\xe3\x82\xa4\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // カイ冥闘士 [Cai]
    "\xe3\x83\x87\xe3\x82\xa3\xe3\x83\xbc\xe3\x83\x88\xe3\x83\xaa\xe3\x83\x92\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // ディートリヒ冥闘士 [Dietrich]
    "\xe3\x82\xbb\xe3\x82\xaa\xe3\x83\x89\xe3\x83\xa9\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // セオドラ冥闘士 [Theodora]
    "\xe3\x83\xac\xe3\x83\x80\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // レダ冥闘士 [Leda]
};

constexpr const char* kOwnCopy = "\xe6\x9c\xac\xe4\xba\xba";   // 本人 [in person]; ends the name of a flamelord's own copy
constexpr const char* kFlagSuffix = "\xe5\x86\xa5\xe5\xb0\x86";   // 冥将 [Underworld general]; ends a chapter flag, like AID_リンド冥将 [Lind]

// >> these have standing motions of their own, which held in any class; on a horse they replaced the rider's <<
// >> now they need the unit to be on foot <<
struct FootSets {
    const char* aid;
    std::vector<std::string> sets;
};

const FootSets kFootSets[] = {
    {"AID_\xe3\x83\x80\xe3\x82\xb0\xe3\x82\xb6", {"AB_001MA_W#"}},   // AID_ダグザ [Dagda]
    {"AID_\xe3\x82\xbd\xe3\x83\xac\xe3\x83\xab", {"AB_003MA_W2"}},   // AID_ソレル [Solel]
    {"AID_\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\xa9\xe3\x83\xbc", {"AB_012FA_W#", "AB_102FA_W#"}},   // AID_ライラー [Lyrah]
    {"AID_\xe3\x82\xa4\xe3\x82\xb7\xe3\x82\xa8\xe3\x83\x88", {"AB_103FA_W#"}},   // AID_イシエト [Eishet]
    {"AID_\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\x8a", {"AB_104FA_W0", "AB_104FA_W#", "AB_104bFA_W#"}},   // AID_マーナ [Mahna]
    {"AID_\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x88\xe3\x83\xbc\xe3\x83\xab", {"AB_110MA_W2"}},   // AID_カストール [Castor]
    {"AID_\xe3\x82\xb0\xe3\x83\xa9\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa6\xe3\x82\xb9", {"AB_119MA_W1"}},   // AID_グラディウス [Gladius]
    {"AID_\xe3\x82\xbc\xe3\x83\xb3\xe3\x82\xbc\xe3\x83\xab", {"AB_126MA_W#"}},   // AID_ゼンゼル [Zenzele]
    {"AID_\xe3\x82\xbc\xe3\x83\x8e\xe3\x83\xb3", {"AB_126MA_W6"}},   // AID_ゼノン [Zenon]
    {"AID_\xe3\x83\xb4\xe3\x82\xa1\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xab", {"AB_171MA_W#"}},   // AID_ヴァンダル [Vandahl]
};

const char* const kFootGuard[] = {"SID_\xe6\xad\xa9\xe5\x85\xb5", "!\xe9\x87\x8d\xe8\xa3\x85\xe7\xa7\xbb\xe5\x8b\x95"};   // SID_歩兵 [Infantry], not 重装移動 [armored movement]
const char* const kFootClassTerms[] = {"SID_\xe6\xad\xa9\xe5\x85\xb5", "\xe3\x83\x87\xe3\x83\xa2", "\xe6\x8b\xa0\xe7\x82\xb9"};   // SID_歩兵 [Infantry], デモ [cutscene], 拠点 [base]; a condition with one of these stays

// >> these looks wore their own outfit in every class; now only with no class, the default outfit, in cutscenes and the base <<
// >> Goliath stays, no class outfit fits a giant; Katarina too, hers showed a bare mannequin <<
// >> my eshmel's hood follows the same rule <<
const char* const kOutfitLooks[] = {
    "\xe3\x82\xbd\xe3\x83\x86\xe3\x82\xa3\xe3\x82\xb9",   // ソティス [Sothis]
    "\xe3\x83\x80\xe3\x82\xb0\xe3\x82\xb6",   // ダグザ [Dagda]
    "\xe3\x82\xbd\xe3\x83\xac\xe3\x83\xab",   // ソレル [Solel]
    "\xe3\x83\x95\xe3\x82\xa9\xe3\x83\x88\xe3\x83\x8a",   // フォトナ [Fortuna]
    "\xe3\x83\xa6\xe3\x83\xbb\xe3\x83\x95\xe3\x82\xa1\xe3\x82\xb9",   // ユ・ファス [Yu Phas]
    "\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\xa9\xe3\x83\xbc",   // ライラー [Lyrah]
    "\xe3\x82\xa4\xe3\x82\xb7\xe3\x82\xa8\xe3\x83\x88",   // イシエト [Eishet]

    "\xe3\x83\x9e\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xa9\xe3\x83\xb3",   // マンダラン [Mandalan]
    "\xe3\x83\x99\xe3\x83\xa9\xe3\x83\x95\xe3\x82\xa3",   // ベラフィ [Poloni]
    "\xe3\x82\xac\xe3\x83\x96\xe3\x83\xaa\xe3\x82\xa8\xe3\x83\xab",   // ガブリエル [Gabriel]
    "\xe3\x82\xbc\xe3\x83\x8e\xe3\x83\xb3",   // ゼノン [Zenon]
    "\xe3\x82\xaa\xe3\x83\xab\xe3\x83\x95\xe3\x82\xa7\xe3\x82\xa6\xe3\x82\xb9",   // オルフェウス [Orpheus]
    "\xe3\x83\x89\xe3\x83\xac\xe3\x82\xa4\xe3\x82\xaf",   // ドレイク [Drake]

    "\xe3\x83\x96\xe3\x83\xac\xe3\x82\xb6",   // ブレザ [Breza]
    "\xe3\x82\xa2\xe3\x83\xa9\xe3\x82\xb4",   // アラゴ [King Arago]
    "\xe3\x83\xb4\xe3\x82\xa1\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xab",   // ヴァンダル [Vandahl]
    "\xe3\x83\x9e\xe3\x83\x8f\xe3\x83\x9e\xe3\x83\x89\xe3\x82\xa5",   // マハマドゥ [Mahadu]
    "\xe3\x82\xb3\xe3\x83\xbc\xe3\x82\xa8\xe3\x83\xb3",   // コーエン [Cohen]
    "\xe3\x83\x8f\xe3\x83\xb3\xe3\x83\x8e",   // ハンノ [Hanno]
    "\xe3\x83\x8f\xe3\x83\xb3\xe3\x83\x8b\xe3\x83\x90\xe3\x83\xab",   // ハンニバル [Hannibal]
    "\xe3\x82\xb3\xe3\x83\xb3\xe3\x83\xbb\xe3\x83\xa0\xe3\x83\xbc",   // コン・ムー [Kumos]

    // >> the named bosses <<
    "\xe3\x83\x8f\xe3\x83\xaa\xe3\x82\xbd\xe3\x83\xb3",   // ハリソン [Harrison]
    "\xe3\x83\xa4\xe3\x83\x8c\xe3\x82\xa2\xe3\x83\xaa\xe3\x82\xa6\xe3\x82\xb9",   // ヤヌアリウス [Ianuarius]
    "\xe3\x82\xa6\xe3\x82\xa4\xe3\x83\x8b\xe3\x82\xad\xe3\x82\xa6\xe3\x82\xb9",   // ウイニキウス [Vinicius]
    "\xe3\x83\xa4\xe3\x82\xb7\xe3\x83\xb3",   // ヤシン [Jarcham]
    "\xe3\x83\x8d\xe3\x83\xad",   // ネロ [Nero]
    "\xe3\x82\xa6\xe3\x82\xa3\xe3\x83\xaa\xe3\x83\xbc",   // ウィリー [Whill]
    "\xe3\x82\xbf\xe3\x83\xac\xe3\x82\xaf",   // タレク [Tarek]
    "\xe3\x82\xa4\xe3\x83\x87\xe3\x82\xa3",   // イディ [Idi]
};

// >> these wear class outfits already, but their own motions replaced the class's; now only with the default outfit <<
const char* const kFootDefaultLooks[] = {
    "\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\x8a",   // マーナ [Mahna]
    "\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x88\xe3\x83\xbc\xe3\x83\xab",   // カストール [Castor]
    "\xe3\x82\xb0\xe3\x83\xa9\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa6\xe3\x82\xb9",   // グラディウス [Gladius]
    "\xe3\x82\xbc\xe3\x83\xb3\xe3\x82\xbc\xe3\x83\xab",   // ゼンゼル [Zenzele]
};

constexpr const char* kOutfitDefault = "\xe3\x83\x87\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xab\xe3\x83\x88\xe8\xa1\xa3\xe8\xa3\x85";   // デフォルト衣装 [default outfit]
constexpr const char* kFieldAccessories = "\xe3\x82\xa2\xe3\x82\xaf\xe3\x82\xbb\xe3\x82\xb5\xe3\x83\xaa";   // アクセサリ [accessories]
constexpr const char* kOutfitNull = "null";

// >> my hooded eshmel keeps the hood's glowing eyes in a class, but not the hooded head's darker face <<
// >> so she gets a copy of her plain head with the hooded head's eye values <<
const char* const kOutfitEyes[] = {"\xe9\xa0\xad\xe3\x83\xa2\xe3\x83\x87\xe3\x83\xab", "\xe8\xa1\xa8\xe6\x83\x85\xe3\x82\xa2\xe3\x83\x8b\xe3\x83\xa1"};   // 頭モデル [head model], 表情アニメ [expressions]
constexpr const char* kKasumiEyeSource = "IsmF01";
constexpr const char* kKasumiEyeCopy = "KsmF01";
constexpr const char* kKasumiEyeMaterial = "Mat_Eye";

struct EyeValue {
    const char* name;
    std::vector<uint32_t> bits;
};
const EyeValue kKasumiEyeValues[] = {
    {"EyeGradationBottomColor", {0x3f42a993, 0x3f3bc6a8, 0x3ee50481, 0x3f800000}},   // 0.760, 0.734, 0.447, 1
    {"BlackEyeEmissionIntensity", {0x40c00000}},   // 6.0; the plain head has 1.0
};

namespace {
// >> class outfits: a look's own outfit, with its accessories and motions, moves to a new entry right after it <<
std::vector<uint8_t> assets_outfits(const std::vector<uint8_t>& d, size_t* looks, size_t* gated_n, size_t* hood_n, size_t* eyes_n,
                                    size_t* skipped, bool others) {
    *looks = *gated_n = *hood_n = *eyes_n = *skipped = 0;
    Bin b;
    Table assets;
    uint32_t f_cond = 0, f_anim = 0, f_acc = 0, f_out[std::size(kOutfitFields)] = {};
    bool ok = b.open(d.data(), d.size()) && find_table(b, kTableAssets, &assets) && assets.count &&
              find_field(b, assets, kFieldCond, 16, &f_cond) && find_field(b, assets, kFieldAnim, 16, &f_anim) &&
              find_field(b, assets, kFieldAccessories, 16, &f_acc);
    for (size_t i = 0; ok && i < std::size(kOutfitFields); ++i) ok = find_field(b, assets, kOutfitFields[i], kOutfitFieldSizes[i], &f_out[i]);
    if (!ok) {
        NXLOG_W(kTag, "randomizer: AssetTable.bin: not the asset table the randomizer knows: no class outfits");
        return d;
    }

    uint32_t f_eye[std::size(kOutfitEyes)] = {};
    bool have_eyes = true;
    for (size_t i = 0; i < std::size(kOutfitEyes); ++i) have_eyes = have_eyes && find_field(b, assets, kOutfitEyes[i], 8, &f_eye[i]);
    using Strings = std::vector<std::string>;
    const uint32_t size = assets.rec_size;

    auto strings = [&](uint64_t at) {
        Strings out;
        if (b.is_ptr(at + 8))
            for (uint32_t i = 0; i < (b.u32(at) & 0xFFFF); ++i) {
                const char* s = b.string(b.u64(at + 8) + 8ull * i);
                out.push_back(s ? s : "");
            }
        return out;
    };

    auto alts = [&](uint64_t rec) {
        std::vector<Strings> out;
        const uint32_t word = b.u32(rec + f_cond);
        if (b.is_ptr(rec + f_cond + 8))
            for (uint32_t i = 0; i < (word & 0xFFFF); ++i) out.push_back(strings(b.u64(rec + f_cond + 8) + uint64_t(word >> 16) * i));
        return out;
    };

    auto only_anim = [&](uint64_t rec) {
        for (uint32_t o = 0; o < size; o += 8)
            if (b.is_ptr(rec + o) != (o == f_cond + 8 || o == f_anim + 8)) return false;
        return true;
    };
    auto nulled = [&](const std::string& a) {
        const size_t p = a.find('(');
        return a.rfind(std::string(kOutfitNull) + "(", 0) == 0 || p == std::string::npos ? a : kOutfitNull + a.substr(p);
    };
    auto is_gate = [&](const std::string& t) {
        for (const char* g : kOutfitGate)
            if (t == g) return true;
        return false;
    };

    std::vector<uint64_t> entries;
    std::vector<std::vector<Strings>> conds;
    for (uint32_t i = 0; i < assets.count; ++i) entries.push_back(assets.rec(i)), conds.push_back(alts(assets.rec(i)));
    uint64_t tpl = 0;
    bool have_tpl = false;
    for (uint64_t r : entries)
        if (only_anim(r)) {
            tpl = r, have_tpl = true;
            break;
        }

    struct Outfit {
        uint64_t own;
        std::string aid;
        std::vector<Strings> o_alts;
        Strings o_acc, o_sets, r_acc, r_anims;
    };
    std::vector<Outfit> outfits;

    for (const char* stem : kOutfitLooks) {
        if (!others) break;
        const std::string aid = std::string("AID_") + stem;
        size_t own = entries.size();
        for (size_t i = 0; i < entries.size() && own == entries.size(); ++i)
            if (b.is_ptr(entries[i] + f_out[0]) && std::find(conds[i].begin(), conds[i].end(), Strings{aid}) != conds[i].end()) own = i;
        if (own == entries.size() || !have_tpl) {
            ++*skipped;
            continue;
        }

        Outfit o{entries[own], aid, {}, {}, {}, {}, {}};
        for (const Strings& alt : conds[own])
            for (const char* g : kOutfitGate) {
                Strings a = alt;
                a.push_back(g);
                o.o_alts.push_back(a);
            }

        for (const std::string& a : strings(o.own + f_acc)) {
            if (nulled(a) != a) o.o_acc.push_back(a);
            o.r_acc.push_back(nulled(a));
        }
        for (const std::string& a : strings(o.own + f_anim)) (a.rfind("AB_", 0) == 0 ? o.o_sets : o.r_anims).push_back(a);
        outfits.push_back(std::move(o));
    }

    std::stable_sort(outfits.begin(), outfits.end(), [](const Outfit& x, const Outfit& y) { return x.own < y.own; });
    std::vector<std::pair<uint64_t, std::vector<Strings>>> gated;
    std::vector<std::string> foot_aids;
    for (const Outfit& o : outfits) foot_aids.push_back(o.aid);
    for (const char* stem : kFootDefaultLooks) {
        if (!others) break;
        const std::string aid = std::string("AID_") + stem;
        if (std::none_of(outfits.begin(), outfits.end(), [&](const Outfit& o) { return o.aid == aid; })) foot_aids.push_back(aid);
    }

    for (const std::string& aid : foot_aids) {
        const std::vector<std::string>* sets = nullptr;
        for (const FootSets& f : kFootSets)
            if (aid == f.aid) sets = &f.sets;
        if (!sets) continue;
        for (size_t i = 0; i < entries.size(); ++i) {
            bool foot = false;
            for (const std::string& a : strings(entries[i] + f_anim))
                foot = foot || std::find(sets->begin(), sets->end(), a) != sets->end();
            if (!foot || !only_anim(entries[i])) continue;

            std::vector<Strings> now_alts;
            for (const Strings& alt : conds[i]) {
                Strings a = alt;
                if (std::find(a.begin(), a.end(), aid) != a.end() && std::none_of(a.begin(), a.end(), is_gate)) a.push_back(kOutfitDefault);
                now_alts.push_back(a);
            }
            if (now_alts != conds[i]) gated.push_back({entries[i], now_alts}), ++*gated_n;
        }
    }

    std::vector<std::pair<uint64_t, std::vector<Strings>>> eyes;
    for (size_t i = 0; i < entries.size(); ++i) {   // my eshmel's hood
        bool hood = false;
        for (const Strings& alt : conds[i]) hood = hood || std::find(alt.begin(), alt.end(), kEshmelHood) != alt.end();
        if (!hood) continue;
        std::vector<Strings> now_alts;

        for (const Strings& alt : conds[i]) {
            if (std::find(alt.begin(), alt.end(), kKasumiAid) != alt.end() && std::none_of(alt.begin(), alt.end(), is_gate)) {
                for (const char* g : kOutfitGate) {
                    Strings a = alt;
                    a.push_back(g);
                    now_alts.push_back(a);
                }
            } else {
                now_alts.push_back(alt);
            }
        }
        if (now_alts == conds[i]) continue;
        gated.push_back({entries[i], now_alts}), ++*hood_n;

        const char* hood_head = have_eyes ? b.string(entries[i] + f_eye[0]) : nullptr;
        if (!hood_head || std::string(hood_head) != std::string("HD_") + kKasumiEyeSource + "f") continue;
        std::vector<Strings> e_alts;
        for (const Strings& alt : conds[i]) {
            if (std::find(alt.begin(), alt.end(), kKasumiAid) == alt.end() || std::any_of(alt.begin(), alt.end(), is_gate)) continue;
            Strings a = alt;
            for (const char* g : kOutfitGate) a.push_back(std::string("!") + g);
            e_alts.push_back(a);
        }
        eyes.push_back({entries[i], e_alts}), ++*eyes_n;
    }

    if (outfits.empty() && gated.empty()) return d;
    auto cond_size = [](const std::vector<Strings>& a) {
        uint64_t n = 16 * a.size();
        for (const Strings& alt : a) n += 8 * alt.size();
        return n;
    };
    uint64_t aux_size = 0;
    for (const Outfit& o : outfits)
        aux_size += cond_size(o.o_alts) + 8 * (o.o_acc.size() + o.o_sets.size() + o.r_acc.size() + o.r_anims.size());
    for (const auto& [r, a] : gated) aux_size += cond_size(a);
    for (const auto& [r, a] : eyes) aux_size += cond_size(a);

    struct Insert {
        uint64_t pos;
        size_t idx;
        bool eye;
    };
    std::vector<Insert> inserts;
    for (size_t k = 0; k < outfits.size(); ++k) inserts.push_back({outfits[k].own, k, false});
    for (size_t k = 0; k < eyes.size(); ++k) inserts.push_back({eyes[k].first, k, true});
    std::stable_sort(inserts.begin(), inserts.end(), [](const Insert& x, const Insert& y) { return x.pos < y.pos; });

    const uint64_t data_end = b.data_size(), n = inserts.size();
    Grow e(d.data(), d.size());
    e.set_u32(assets.obj + 0x10, uint32_t(assets.count + n) << 16);
    e.insert(data_end, std::vector<uint8_t>(aux_size, 0));
    const std::vector<uint8_t> tpl_raw(d.data() + kHeader + tpl, d.data() + kHeader + tpl + size);
    for (size_t k = inserts.size(); k-- > 0;) e.insert(inserts[k].pos + size, tpl_raw);

    auto now = [&](uint64_t at) {
        uint64_t moved = 0;
        for (const Insert& ins : inserts)
            if (ins.pos + size <= at) moved += size;
        return at + moved + (at >= data_end ? aux_size : 0);
    };

    auto cond_list = [&](uint64_t at, const std::vector<Strings>& a) {
        uint64_t strs = at + 16 * a.size();
        for (size_t k = 0; k < a.size(); ++k) {
            e.set_u32(at + 16 * k, uint32_t(a[k].size()) | 8u << 16);
            e.set_ptr(at + 16 * k + 8, strs);
            for (size_t m = 0; m < a[k].size(); ++m) e.set_ptr(strs + 8 * m, a[k][m]);
            strs += 8 * a[k].size();
        }
        return strs;
    };

    auto string_list = [&](uint64_t field, uint64_t at, const Strings& items) {
        e.set_u32(field, uint32_t(items.size()) | 8u << 16);
        if (items.empty()) {
            e.clear_ptr(field + 8);
            std::memset(e.data().data() + field + 8, 0, 8);
            return at;
        }
        e.set_ptr(field + 8, at);
        for (size_t m = 0; m < items.size(); ++m) e.set_ptr(at + 8 * m, items[m]);
        return at + 8 * items.size();
    };

    uint64_t lists = data_end + size * n;
    for (size_t k = 0; k < inserts.size(); ++k) {
        const uint64_t pos = inserts[k].pos, rec = pos + uint64_t(size) * (k + 1), mine = pos + uint64_t(size) * k;
        if (inserts[k].eye) {   // my eshmel's glowing eyes in a class
            const std::vector<Strings>& e_alts = eyes[inserts[k].idx].second;
            e.set_u32(rec + f_cond, uint32_t(e_alts.size()) | 16u << 16);
            e.set_ptr(rec + f_cond + 8, lists);
            lists = cond_list(lists, e_alts);
            e.set_ptr(rec + f_eye[0], std::string("HD_") + kKasumiEyeCopy);   // the copy of her default head
            std::memcpy(e.data().data() + rec + f_eye[1], d.data() + kHeader + pos + f_eye[1], 8);   // the hood entry's expressions
            if (b.is_ptr(pos + f_eye[1])) e.copy_ptr(rec + f_eye[1], mine + f_eye[1]);

            lists = string_list(rec + f_acc, lists, {});
            lists = string_list(rec + f_anim, lists, {});
            continue;
        }

        const Outfit& o = outfits[inserts[k].idx];
        e.set_u32(rec + f_cond, uint32_t(o.o_alts.size()) | 16u << 16);
        e.set_ptr(rec + f_cond + 8, lists);
        lists = cond_list(lists, o.o_alts);

        for (size_t f = 0; f < std::size(kOutfitFields); ++f) {
            const uint32_t off = f_out[f], fsize = kOutfitFieldSizes[f];
            std::memcpy(e.data().data() + rec + off, d.data() + kHeader + o.own + off, fsize);
            for (uint32_t p = off; p < off + fsize; p += 8)
                if (b.is_ptr(o.own + p)) e.copy_ptr(rec + p, mine + p), e.clear_ptr(mine + p);
            std::memset(e.data().data() + mine + off, 0, fsize);
            if (fsize == 16) e.set_u32(mine + off, b.u32(o.own + off) & 0xFFFF0000u);
        }

        lists = string_list(rec + f_acc, lists, o.o_acc);
        lists = string_list(rec + f_anim, lists, o.o_sets);
        lists = string_list(mine + f_acc, lists, o.r_acc);
        lists = string_list(mine + f_anim, lists, o.r_anims);
        ++*looks;
    }

    for (const auto& [r, a] : gated) {
        e.set_u32(now(r) + f_cond, uint32_t(a.size()) | 16u << 16);
        e.set_ptr(now(r) + f_cond + 8, lists);
        lists = cond_list(lists, a);
    }

    // >> an entry's header holds its place, so all are numbered again <<
    const uint32_t last_row = b.u32(entries.back() + 0x14) >> 16;
    for (uint64_t i = 0; i < entries.size() + n; ++i) {
        const uint64_t at = entries[0] + uint64_t(size) * i;
        e.set_u32(at + 0x10, (e.u32(at + 0x10) & 0xFFFF0000u) | uint32_t(i));
        const uint32_t row = i < entries.size() ? b.u32(entries[i] + 0x14) >> 16 : last_row + 1 + uint32_t(i - entries.size());
        e.set_u32(at + 0x14, row << 16);
    }
    return e.build();
}
}  // namespace

void edit_assets(const NxModFile* file, void*) {
    Bin b;
    Table assets, faces;
    uint32_t f_cond = 0, f_look = 0, f_kw = 0, f_voice = 0, f_special = 0, f_face = 0;

    if (!b.open(file->data, file->size) || !find_table(b, kTableAssets, &assets) || !find_table(b, kTableFaces, &faces) || !faces.count ||
        !assets.count || !find_field(b, assets, kFieldCond, 16, &f_cond) || !find_field(b, assets, kFieldLook, 16, &f_look) ||
        !find_field(b, assets, kFieldKeywords, 16, &f_kw) || !find_field(b, faces, kFieldVoice, 8, &f_voice) ||
        !find_field(b, faces, kFieldSpecial, 1, &f_special) || !find_field(b, faces, kFieldFace, 8, &f_face)) {
        NXLOG_W(kTag, "randomizer: %s: not the asset table the randomizer knows: left as it is", file->path);
        return;
    }

    const bool others = g_set.on;   // units off -> only my eshmel is new: step 5 alone
    if (others && !g_mapped)
        NXLOG_W(kTag, "randomizer: %s: edited before Person.bin, so without the mapping: the cutscenes' Underworld portraits and the "
                      "chapter flags are left as they are", file->path);
    const std::unordered_map<std::string, std::string> swaps = g_mapped ? g_swaps : std::unordered_map<std::string, std::string>();

    using Strings = std::vector<std::string>;
    auto str = [&](uint64_t at) -> std::string {
        const char* s = b.string(at);
        return s ? s : "";
    };
    auto strings = [&](uint64_t at) {
        Strings v;
        if (!b.is_ptr(at + 8)) return v;
        const uint64_t arr = b.u64(at + 8);
        for (uint32_t i = 0, n = b.u32(at) & 0xFFFF; i < n; ++i) v.push_back(str(arr + 8ull * i));
        return v;
    };

    std::vector<uint64_t> entries;
    std::vector<std::vector<Strings>> conds;
    for (uint32_t i = 0; i < assets.count; ++i) {
        const uint64_t rec = assets.rec(i);
        entries.push_back(rec);
        std::vector<Strings> alts;
        if (b.is_ptr(rec + f_cond + 8)) {
            const uint32_t word = b.u32(rec + f_cond);
            const uint64_t arr = b.u64(rec + f_cond + 8);
            for (uint32_t k = 0; k < (word & 0xFFFF); ++k) alts.push_back(strings(arr + uint64_t(word >> 16) * k));
        }
        conds.push_back(std::move(alts));
    }

    auto has_alt = [&](size_t i, const Strings& alt) { return std::find(conds[i].begin(), conds[i].end(), alt) != conds[i].end(); };
    std::unordered_map<std::string, uint64_t> fids;
    for (uint32_t i = 0; i < faces.count; ++i)
        if (const char* k = b.string(faces.rec(i) + 8)) fids.emplace(k, faces.rec(i));
    const std::string underworld = kUnderworld, suffix = kUnderworldSuffix, own = kOwnCopy, flag_suffix = kFlagSuffix;

    int64_t tpl = -1;
    for (size_t i = 0; i < entries.size() && tpl < 0; ++i)
        if (str(entries[i] + f_look) == kTemplateLook && has_alt(i, {kTemplateAid, underworld})) tpl = static_cast<int64_t>(i);
    auto plain_of = [&](const std::string& aid, bool need_look) -> int64_t {
        for (size_t i = 0; i < entries.size(); ++i)
            if (has_alt(i, {aid}) && (!need_look || !str(entries[i] + f_look).empty())) return static_cast<int64_t>(i);
        return -1;
    };

    auto has_underworld = [&](const std::string& aid) {
        for (size_t i = 0; i < entries.size(); ++i)
            if (has_alt(i, {aid, underworld})) return true;
        return false;
    };

    Grow e(file->data, file->size);
    size_t changes = 0;

    struct NewFace {
        uint64_t src;
        std::string key;
        int special;
        std::string voice;
        std::string face;
    };

    struct NewLook {
        Strings terms;
        std::string look;
        bool keyword;   // with SID_冥界兵 [Underworld Soldier]
    };

    std::vector<NewFace> new_faces;
    std::vector<NewLook> new_looks;

    // >> 1. living looks <<
    for (const char* look_c : kLivingLooks) {
        if (!others) break;
        const std::string look = look_c, living = look.substr(0, look.size() - suffix.size());
        const auto src = fids.find("FID_" + look);
        std::string aid;
        for (size_t i = 0; i < entries.size() && aid.empty(); ++i)
            if (str(entries[i] + f_look) == look)
                for (const Strings& alt : conds[i])
                    if (!alt.empty() && alt[0].rfind("AID_", 0) == 0) {
                        aid = alt[0];
                        break;
                    }

        const int64_t plain = aid.empty() ? -1 : plain_of(aid, false);
        if (src == fids.end() || plain < 0 || fids.count("FID_" + living)) {
            ++changes;
            continue;
        }

        const std::string voice = str(src->second + f_voice);
        new_faces.push_back({src->second, "FID_" + living, 0,
                             !voice.empty() && voice.back() == '9' ? voice.substr(0, voice.size() - 1) + "0" : std::string(),
                             std::string()});
        const uint64_t prec = entries[static_cast<size_t>(plain)];
        e.set_ptr(prec + f_look, living);
        ++changes;

        if (strings(prec + f_kw) == Strings{underworld}) {
            e.set_u32(prec + f_kw, e.u32(prec + f_kw) & 0xFFFF0000u);
            ++changes;
        }
        if (!has_underworld(aid)) new_looks.push_back({{aid, underworld}, look, true});
    }

    // >> 2. Underworld looks <<
    for (const char* stem : kUnderworldForms) {
        if (!others) break;
        const std::string aid = std::string("AID_") + stem;
        const int64_t plain = plain_of(aid, true);
        const std::string living = plain < 0 ? std::string() : str(entries[static_cast<size_t>(plain)] + f_look);
        if (living.empty() || !fids.count("FID_" + living) || fids.count("FID_" + living + suffix) || has_underworld(aid)) {
            ++changes;
            continue;
        }

        new_faces.push_back({fids.at("FID_" + living), "FID_" + living + suffix, 1, std::string(), std::string()});
        new_looks.push_back({{aid, underworld}, living + suffix, true});
    }

    // >> 5. my eshmel: copies of the Eshmel portrait her draw names, with the face of her own rig <<
    // >> her rig's colours are read here too, for edit_kasumi_rig <<
    struct KasumiAlts {
        size_t index;
        uint64_t rec;
        std::vector<Strings> alts;
    };
    std::vector<KasumiAlts> kasumi_alts;
    for (KasumiLook& k : eshmelLooks) {
        const std::string look = k.name();
        const auto src = fids.find("FID_" + k.portrait());
        std::string face = src == fids.end() ? std::string() : str(src->second + f_face);

        if (face.find('_') == std::string::npos || fids.count("FID_" + look) || fids.count("FID_" + look + suffix)) {
            ++changes;
        } else {
            const std::string skin = face.substr(face.find('_'));
            new_faces.push_back({src->second, "FID_" + look, 0, k.voice(), k.face() + skin});
            new_faces.push_back({src->second, "FID_" + look + suffix, 1, k.voice(), k.faceUw() + skin});

            new_looks.push_back({{k.aid()}, look, false});
            new_looks.push_back({{k.aid(), underworld}, look + suffix, true});
        }

        uint32_t f_skin = 0, f_lip = 0, f_hair = 0;
        if (find_field(b, assets, kFieldSkin, 4, &f_skin) && find_field(b, assets, kFieldLip, 4, &f_lip) &&
            find_field(b, assets, kFieldHair, 4, &f_hair)) {
            Strings want_skin = {kEshmelAid, k.sex, kSkin + std::to_string(k.skin), "Spine"};
            Strings want_hair = {kEshmelAid, kHair + std::to_string(k.hair), "Spine"};
            std::sort(want_skin.begin(), want_skin.end());
            std::sort(want_hair.begin(), want_hair.end());

            auto colour = [&](uint64_t at) {
                std::string c(4, '\0');
                for (int i = 0; i < 4; ++i) c[i] = static_cast<char>(b.u8(at + i));
                return c;
            };

            for (auto& c : k.colours) c.clear();
            for (size_t i = 0; i < entries.size(); ++i)
                for (Strings alt : conds[i]) {
                    std::sort(alt.begin(), alt.end());
                    if (alt == want_skin) k.colours[0] = colour(entries[i] + f_skin), k.colours[1] = colour(entries[i] + f_lip);
                    else if (alt == want_hair) k.colours[2] = colour(entries[i] + f_hair);
                }
            for (auto& c : k.colours)
                if (c == std::string(4, '\0')) c.clear();
            k.coloured = true;
        } else {
            NXLOG_W(kTag, "randomizer: %s: no colour fields: the second Eshmel's portrait is left uncoloured", file->path);
        }

    }

    for (size_t i = 0; i < entries.size(); ++i) {
        std::vector<Strings> alts;
        for (const KasumiLook& k : eshmelLooks)
            for (Strings& alt : kasumi_alternatives(conds[i], k)) alts.push_back(std::move(alt));
        if (!alts.empty() && (b.u32(entries[i] + f_cond) >> 16) == 16) kasumi_alts.push_back({i, entries[i], std::move(alts)});
    }

    auto underworld_look = [&](const std::string& aid) {
        for (const NewLook& l : new_looks)
            if (l.terms == Strings{aid, underworld}) return l.look;
        std::string found;
        for (size_t i = 0; i < entries.size(); ++i)
            if (has_alt(i, {aid, underworld}) && !str(entries[i] + f_look).empty()) found = str(entries[i] + f_look);
        return found;
    };

    auto face_source = [&](const std::string& look, NewFace* out) {
        const auto it = fids.find("FID_" + look);
        if (it != fids.end()) {
            *out = {it->second, "", -1, "", ""};
            return true;
        }
        for (const NewFace& f : new_faces)
            if (f.key == "FID_" + look) {
                *out = f;
                return true;
            }
        return false;
    };

    // >> 3. the portraits the cutscenes name <<
    std::unordered_map<std::string, std::string> renamed;
    struct Overwrite {
        uint64_t dst;
        std::string look, shows;
        NewFace src;
    };
    std::vector<Overwrite> overwrite;

    for (const char* u_c : kCutsceneFaces) {
        const std::string u = u_c;
        std::string aid;
        for (size_t i = 0; i < entries.size() && aid.empty(); ++i)
            if (str(entries[i] + f_look) == u)
                for (const Strings& alt : conds[i])
                    if (alt.size() == 2 && alt[1] == underworld) {
                        aid = alt[0];
                        break;
                    }

        const auto sw = swaps.find(aid);
        if (aid.empty() || sw == swaps.end()) continue;
        const std::string v = underworld_look(sw->second);
        NewFace src;
        const auto dst = fids.find("FID_" + u);
        if (v.empty() || !face_source(v, &src) || dst == fids.end() || fids.count("FID_" + u + own)) {
            ++changes;
            continue;
        }

        new_faces.push_back({dst->second, "FID_" + u + own, -1, std::string(), std::string()});
        renamed[u] = u + own;
        overwrite.push_back({dst->second, u, v, src});
    }
    for (uint64_t rec : entries) {
        const auto it = renamed.find(str(rec + f_look));
        if (it == renamed.end()) continue;
        e.set_ptr(rec + f_look, it->second);
        ++changes;
    }

    // >> 4. the chapter flags <<
    std::vector<std::string> flags;
    std::vector<std::vector<Strings>> conds_now = conds;

    for (size_t i = 0; i < entries.size(); ++i) {
        const uint64_t rec = entries[i];
        const uint32_t word = b.u32(rec + f_cond);
        const uint64_t arr = b.u64(rec + f_cond + 8);
        for (size_t k = 0; k < conds[i].size(); ++k) {
            const Strings& alt = conds[i][k];
            if (alt.size() != 2 || alt[0].rfind("AID_", 0) != 0 || alt[0].ends_with(flag_suffix) || !swaps.count(alt[0]) ||
                alt[1].rfind("AID_", 0) != 0 || !alt[1].ends_with(flag_suffix) || !has_alt(i, {alt[0], underworld}))
                continue;

            e.set_ptr(b.u64(arr + uint64_t(word >> 16) * k + 8) + 8, underworld);
            conds_now[i][k][1] = underworld;
            ++changes;
            if (std::find(flags.begin(), flags.end(), alt[1]) != flags.end()) continue;
            flags.push_back(alt[1]);

            const std::string v = underworld_look(swaps.at(alt[0]));
            if (v.empty()) {
                ++changes;
                continue;
            }
            const auto rn = renamed.find(v);
            new_looks.push_back({{swaps.at(alt[0]), alt[1]}, rn == renamed.end() ? v : rn->second, true});
        }
    }

    // >> 7. Part 3: Change from vanilla, all units underworld portrait is now p3; incl. all vanilla underworld enemies too <<
    // >> a vanilla Underworld look sets the whole Part 1 body, so it no longer holds in Part 3; its motions move along <<
    uint32_t f_anim = 0;
    const bool have_anim = find_field(b, assets, kFieldAnim, 16, &f_anim);

    struct GuardAlts {
        uint64_t rec;
        std::vector<Strings> alts;
    };
    std::vector<size_t> rebuild;
    std::map<size_t, Strings> part3_anims;
    size_t part3_guarded = 0;
    const std::string part3_term = kPart3;

    std::vector<std::pair<std::string, std::string>> part3;
    for (size_t i = 0; i < entries.size(); ++i) {
        const std::string look = str(entries[i] + f_look);
        if (look.empty()) continue;
        for (const Strings& alt : conds[i]) {
            if (alt.size() != 2 || alt[0].rfind("AID_", 0) != 0 || alt[1] != part3_term) continue;
            auto it = std::find_if(part3.begin(), part3.end(), [&](const auto& p) { return p.first == alt[0]; });
            if (it == part3.end()) part3.push_back({alt[0], look});
            else it->second = look;
        }
    }

    // >> Mahna has no Part 3 look of her own: Martila's is now hers <<
    bool extra = std::none_of(part3.begin(), part3.end(), [](const auto& p) { return p.first == kMahnaAid; });
    if (extra) {
        extra = false;
        for (size_t i = 0; i < entries.size() && !extra; ++i)
            if (str(entries[i] + f_look) == kMartilaLook)
                for (const Strings& alt : conds[i]) extra = extra || (alt.size() == 2 && alt[0] == kMahnaAid);
        if (extra) part3.push_back({kMahnaAid, kMartilaLook});
    }

    size_t part3_same = 0, part3_models = 0;
    for (const auto& [aid, l3] : part3) {
        if (!others) break;
        const std::string u = underworld_look(aid);
        const auto src = fids.find("FID_" + l3);
        NewFace uw;
        if (src == fids.end() || u.empty() || !face_source(u, &uw)) continue;

        if (str(src->second + f_face) == (uw.face.empty() ? str(uw.src + f_face) : uw.face)) {
            ++changes, ++part3_same;
            continue;
        }
        if (fids.count("FID_" + l3 + suffix)) {
            ++changes;
            continue;
        }

        const std::string uw_voice = uw.voice.empty() ? str(uw.src + f_voice) : uw.voice;
        new_faces.push_back({src->second, "FID_" + l3 + suffix, 1, !uw_voice.empty() && uw_voice.back() == '9' ? uw_voice : std::string(),
                             std::string()});
        new_looks.push_back({{aid, underworld, part3_term}, l3 + suffix, true});

        // >> Mahna's Underworld entry sets no body, so it can stay <<
        for (size_t i = 0; i < entries.size() && aid != kMahnaAid; ++i) {
            if (!has_alt(i, {aid, underworld})) continue;
            for (Strings& alt : conds_now[i]) alt.push_back("!" + part3_term);
            if (std::find(rebuild.begin(), rebuild.end(), i) == rebuild.end()) rebuild.push_back(i);
            if (have_anim)
                for (const std::string& a : strings(entries[i] + f_anim))
                    if (a.rfind("AB_", 0) == 0) part3_anims[new_looks.size() - 1].push_back(a);
            ++changes, ++part3_guarded;
        }
    }

    // >> an Underworld look without the keyword gets it: Sha Lan's <<
    for (size_t i = 0; others && tpl >= 0 && i < entries.size(); ++i) {
        const uint64_t rec = entries[i];
        if (str(rec + f_look).empty() || !strings(rec + f_kw).empty()) continue;
        bool uw = false;
        for (const Strings& alt : conds[i]) uw = uw || (alt.size() == 2 && alt[0].rfind("AID_", 0) == 0 && alt[1] == underworld);
        if (!uw) continue;
        e.set_u32(rec + f_kw, (e.u32(rec + f_kw) & 0xFFFF0000u) | 1u);
        e.copy_ptr(rec + f_kw + 8, entries[static_cast<size_t>(tpl)] + f_kw + 8);
        ++changes, ++part3_models;
    }

    // >> 8. the Underworld generals' speaker records: whoever replaces the character shows up there too <<
    const std::unordered_map<std::string, std::string> generals = g_mapped ? g_generals : std::unordered_map<std::string, std::string>();
    std::vector<std::string> general_done;
    size_t general_needs = 0;

    for (size_t i = 0; i < entries.size(); ++i) {
        for (size_t k = 0; k < conds[i].size(); ++k) {
            const Strings& alt = conds[i][k];
            if (alt.size() != 1) continue;
            const auto g = generals.find(alt[0]);
            if (g == generals.end() || !swaps.count(g->second)) continue;

            const std::string pid = alt[0], aid = g->second;
            conds_now[i][k].push_back(aid);
            if (std::find(rebuild.begin(), rebuild.end(), i) == rebuild.end()) rebuild.push_back(i);
            ++changes, ++general_needs;
            if (std::find(general_done.begin(), general_done.end(), pid) != general_done.end()) continue;
            general_done.push_back(pid);

            const std::string rep = swaps.at(aid), u = underworld_look(rep);
            if (u.empty()) {
                ++changes;
                continue;
            }
            const auto rn = renamed.find(u);
            std::string p3;
            for (const NewLook& l : new_looks)
                if (p3.empty() && l.terms == Strings{rep, underworld, part3_term}) p3 = l.look;
            new_looks.push_back({{pid}, rn == renamed.end() ? u : rn->second, true});
            if (!p3.empty()) new_looks.push_back({{pid, part3_term}, p3, true});
        }
    }

    if (!new_looks.empty() && tpl < 0) {
        ++changes;
        new_looks.clear();
        rebuild.clear();
        part3_anims.clear();
    }

    const std::string general_prefix = kGeneralPrefix;
    size_t general_added = 0;
    for (const NewLook& l : new_looks) general_added += l.terms[0].rfind(general_prefix, 0) == 0;
    if (others)
        NXLOG_I(kTag, "randomizer: AssetTable.bin: Underworld generals: %zu speaker alternatives need their own look, %zu look entries added",
            general_needs, general_added);

    size_t part3_added = 0;
    for (const NewLook& l : new_looks) part3_added += l.terms.size() == 3 && l.terms[2] == part3_term;
    if (others)
        NXLOG_I(kTag,
            "randomizer: AssetTable.bin: Part 3: %zu Underworld portraits added, %zu already their Part 3 face, %zu undead models, %zu "
            "Part 1 Underworld looks not in Part 3",
            part3_added, part3_same, part3_models, part3_guarded);

    // >> 6. on foot only: an entry with nothing but motions gets the condition in place <<
    // >> else the motions move to a new entry; later entries that can hold for this look follow it again, to keep the order <<
    auto pointers_only_cond_anim = [&](uint64_t rec) {
        for (uint32_t o = 0; o < assets.rec_size; o += 8)
            if (b.is_ptr(rec + o) != (o == f_cond + 8 || o == f_anim + 8)) return false;
        return true;
    };

    int64_t anim_tpl = -1;
    for (size_t i = 0; have_anim && i < entries.size() && anim_tpl < 0; ++i)
        if (pointers_only_cond_anim(entries[i])) anim_tpl = static_cast<int64_t>(i);
    struct AnimCut {
        uint64_t rec;
        std::vector<size_t> keep;
    };
    struct AnimLook {
        std::vector<Strings> alts;
        Strings sets;
    };

    std::vector<GuardAlts> guard_alts;
    std::vector<AnimCut> anim_cuts;
    std::vector<AnimLook> anim_looks;
    size_t foot_guarded = 0, foot_moved = 0, foot_again = 0;

    std::set<std::string> look_keys;
    for (const auto& alts : conds)
        for (const Strings& alt : alts)
            if (alt.size() == 1 && alt[0].rfind("AID_", 0) == 0) look_keys.insert(alt[0]);
    auto contains = [](const Strings& v, const std::string& s) { return std::find(v.begin(), v.end(), s) != v.end(); };

    for (const FootSets& fs : others && have_anim ? std::vector<FootSets>(std::begin(kFootSets), std::end(kFootSets)) : std::vector<FootSets>()) {
        const std::string aid = fs.aid;
        std::map<size_t, AnimLook> moved;
        for (size_t i = 0; i < entries.size(); ++i) {
            const uint64_t r = entries[i];
            const Strings anims = strings(r + f_anim);
            Strings foot;
            for (const std::string& s : anims)
                if (contains(fs.sets, s)) foot.push_back(s);

            bool names = false;
            for (const Strings& alt : conds[i]) names = names || contains(alt, aid);
            bool kasumi_rec = false;
            for (const KasumiAlts& k : kasumi_alts) kasumi_rec = kasumi_rec || k.rec == r;
            if (foot.empty() || kasumi_rec || !names) continue;

            std::vector<Strings> alts;
            size_t n = 0;
            for (const Strings& alt : conds_now[i]) {
                bool classed = false;
                for (const std::string& t : alt) {
                    classed = classed || t.rfind("JID_", 0) == 0;
                    for (const char* c : kFootClassTerms) classed = classed || t == c;
                }
                Strings a = alt;
                if (contains(alt, aid) && !classed) {
                    for (const char* g : kFootGuard) a.push_back(g);
                    ++n;
                }
                alts.push_back(std::move(a));
            }
            if (!n) continue;

            ++changes;
            if (pointers_only_cond_anim(r) && foot == anims) {
                guard_alts.push_back({r, std::move(alts)});
                ++foot_guarded;
            } else if (anim_tpl >= 0) {
                AnimCut cut{r, {}};
                for (size_t k = 0; k < anims.size(); ++k)
                    if (!contains(foot, anims[k])) cut.keep.push_back(k);
                anim_cuts.push_back(std::move(cut));
                moved[i] = {std::move(alts), foot};
                ++foot_moved;
            }
        }

        if (moved.empty()) continue;
        size_t again = 0;
        for (size_t j = moved.begin()->first; j < entries.size(); ++j) {
            const auto m = moved.find(j);
            if (m != moved.end()) {
                anim_looks.push_back(m->second);
                continue;
            }

            Strings body;
            for (const std::string& s : strings(entries[j] + f_anim))
                if (s.rfind("AB_", 0) == 0) body.push_back(s);
            std::vector<Strings> alts;
            for (const Strings& alt : conds_now[j]) {
                bool other = false;
                for (const std::string& t : alt) other = other || (t != aid && look_keys.count(t));
                if (other) continue;
                Strings a = alt;
                if (!contains(a, aid)) a.push_back(aid);
                alts.push_back(std::move(a));
            }

            if (body.empty() || alts.empty()) continue;
            anim_looks.push_back({std::move(alts), std::move(body)});
            ++again;
        }
        foot_again += again;
        ++changes;
    }

    // >> the moved motions leave their entries; done in place, before the inserts <<
    for (const AnimCut& c : anim_cuts) {
        const uint32_t word = b.u32(c.rec + f_anim);
        const uint64_t arr = b.u64(c.rec + f_anim + 8);
        std::vector<std::pair<uint64_t, uint64_t>> moves;
        for (size_t j = 0; j < c.keep.size(); ++j)
            if (j != c.keep[j]) moves.push_back({arr + 8 * j, arr + 8 * c.keep[j]});

        e.copy_ptrs(moves);
        for (size_t j = c.keep.size(); j < (word & 0xFFFF); ++j) {
            e.clear_ptr(arr + 8 * j);
            std::memset(e.data().data() + arr + 8 * j, 0, 8);
        }
        e.set_u32(c.rec + f_anim, (word & 0xFFFF0000u) | uint32_t(c.keep.size()));
        if (c.keep.empty()) {
            e.clear_ptr(c.rec + f_anim + 8);
            std::memset(e.data().data() + c.rec + f_anim + 8, 0, 8);
        }
    }

    if (others)
        NXLOG_I(kTag, "randomizer: AssetTable.bin: on foot only: %zu look entries guarded, %zu moved to new ones, %zu re-added after them",
            foot_guarded, foot_moved, foot_again);

    std::unordered_map<std::string, uint64_t> labels;
    for (const Bin::Label& l : b.labels()) labels[l.name] = l.at;
    const uint64_t face_end = faces.rec(faces.count - 1) + faces.rec_size, look_end = assets.rec(assets.count - 1) + assets.rec_size,
                   data_end = b.data_size();

    // >> how much the end of the data grows <<
    size_t aux_size = 0;
    for (const NewLook& l : new_looks) aux_size += 16 + 8 * l.terms.size();
    for (const auto& [k, sets] : part3_anims) aux_size += 8 * sets.size();
    for (const KasumiAlts& k : kasumi_alts) {
        aux_size += 16 * ((b.u32(k.rec + f_cond) & 0xFFFF) + k.alts.size());
        for (const Strings& a : k.alts) aux_size += 8 * a.size();
    }

    auto list_size = [](const std::vector<Strings>& alts) {
        size_t n = 16 * alts.size();
        for (const Strings& a : alts) n += 8 * a.size();
        return n;
    };
    for (size_t i : rebuild) aux_size += list_size(conds_now[i]);
    for (const GuardAlts& g : guard_alts) aux_size += list_size(g.alts);
    for (const AnimLook& l : anim_looks) aux_size += list_size(l.alts) + 8 * l.sets.size();

    std::vector<uint8_t> face_raw, look_raw, aux_raw(aux_size, 0);
    for (const NewFace& f : new_faces) face_raw.insert(face_raw.end(), file->data + kHeader + f.src, file->data + kHeader + f.src + faces.rec_size);
    if (!new_looks.empty()) {
        const uint64_t t = entries[static_cast<size_t>(tpl)];
        for (size_t i = 0; i < new_looks.size(); ++i)
            look_raw.insert(look_raw.end(), file->data + kHeader + t, file->data + kHeader + t + assets.rec_size);
    }

    if (!anim_looks.empty()) {
        const uint64_t t = entries[static_cast<size_t>(anim_tpl)];
        for (size_t i = 0; i < anim_looks.size(); ++i)
            look_raw.insert(look_raw.end(), file->data + kHeader + t, file->data + kHeader + t + assets.rec_size);
    }

    // >> the two tables' counts first, while every place in the file still holds <<
    e.set_u32(labels.at(kTableFaces) + 0x10, uint32_t(faces.count + new_faces.size()) << 16);
    e.set_u32(labels.at(kTableAssets) + 0x10, uint32_t(assets.count + new_looks.size() + anim_looks.size()) << 16);

    // >> from the end of the file down, so that each insert lands in its old place <<
    e.insert(data_end, aux_raw);
    e.insert(face_end, face_raw);
    e.insert(look_end, look_raw);

    auto now = [&](uint64_t at) {
        return at + (at >= look_end ? look_raw.size() : 0) + (at >= face_end ? face_raw.size() : 0) + (at >= data_end ? aux_raw.size() : 0);
    };

    uint32_t face_row = 0, look_row = 0;
    for (uint32_t i = 0; i < faces.count; ++i) face_row = std::max(face_row, b.u32(faces.rec(i) + 0x14) >> 16);
    for (uint32_t i = 0; i < assets.count; ++i) look_row = std::max(look_row, b.u32(assets.rec(i) + 0x14) >> 16);

    for (size_t i = 0; i < new_faces.size(); ++i) {
        const NewFace& f = new_faces[i];
        const uint64_t rec = now(face_end) - face_raw.size() + uint64_t(faces.rec_size) * i;
        e.set_u32(rec + 0x10, 0x10000u | uint32_t(faces.count + i));
        e.set_u32(rec + 0x14, uint32_t(face_row + 1 + i) << 16);
        for (uint32_t o = 0; o < faces.rec_size; o += 8)
            if (b.is_ptr(f.src + o)) e.copy_ptr(rec + o, now(f.src + o));

        e.set_ptr(rec + 8, f.key);
        if (!f.voice.empty()) e.set_ptr(rec + f_voice, f.voice);
        if (!f.face.empty()) e.set_ptr(rec + f_face, f.face);
        if (f.special >= 0) e.data()[rec + f_special] = static_cast<uint8_t>(f.special);
        e.add_label(rec, f.key);
        ++changes;
    }

    // >> 3. reads every portrait before writing any: the flamelords can play each other <<
    // >> what the source does not have is cleared: Katarina has no voice <<
    std::vector<std::pair<uint64_t, uint64_t>> copies;
    std::vector<uint64_t> clears;
    for (const Overwrite& w : overwrite) {
        std::memcpy(e.data().data() + now(w.dst) + 0x20, file->data + kHeader + w.src.src + 0x20, faces.rec_size - 0x20);
        for (uint32_t o = 0x20; o < faces.rec_size; o += 8)
            if (b.is_ptr(w.src.src + o)) copies.push_back({now(w.dst) + o, now(w.src.src + o)});
            else if (b.is_ptr(w.dst + o)) clears.push_back(now(w.dst) + o);
    }

    e.copy_ptrs(copies);
    for (uint64_t at : clears) e.clear_ptr(at);
    for (const Overwrite& w : overwrite) {
        if (!w.src.voice.empty()) e.set_ptr(now(w.dst) + f_voice, w.src.voice);
        if (!w.src.face.empty()) e.set_ptr(now(w.dst) + f_face, w.src.face);
        if (w.src.special >= 0) e.data()[now(w.dst) + f_special] = static_cast<uint8_t>(w.src.special);
        ++changes;
        NXLOG_I(kTag, "randomizer: AssetTable.bin: FID_%s shows %s", w.look.c_str(), w.shows.c_str());
    }

    uint64_t lists = now(data_end) - aux_raw.size();
    for (size_t i = 0; i < new_looks.size(); ++i) {
        const NewLook& l = new_looks[i];
        const uint64_t rec = look_end + uint64_t(assets.rec_size) * i;
        e.set_u32(rec + 0x10, 0x10000u | uint32_t(assets.count + i));
        e.set_u32(rec + 0x14, uint32_t(look_row + 1 + i) << 16);
        e.set_u32(rec + f_cond, 1u | 16u << 16);
        e.set_ptr(rec + f_cond + 8, lists);
        e.set_ptr(rec + f_look, l.look);

        if (l.keyword) {
            e.set_u32(rec + f_kw, 1u | 8u << 16);
            e.copy_ptr(rec + f_kw + 8, now(entries[static_cast<size_t>(tpl)] + f_kw + 8));
        } else {
            e.set_u32(rec + f_kw, 8u << 16);
            std::memset(e.data().data() + rec + f_kw + 8, 0, 8);
        }

        e.set_u32(lists, uint32_t(l.terms.size()) | 8u << 16);
        e.set_ptr(lists + 8, lists + 16);
        for (size_t k = 0; k < l.terms.size(); ++k) e.set_ptr(lists + 16 + 8 * k, l.terms[k]);
        lists += 16 + 8 * l.terms.size();

        if (const auto sets = part3_anims.find(i); sets != part3_anims.end() && !sets->second.empty()) {
            e.set_u32(rec + f_anim, uint32_t(sets->second.size()) | 8u << 16);
            e.set_ptr(rec + f_anim + 8, lists);
            for (size_t m = 0; m < sets->second.size(); ++m) e.set_ptr(lists + 8 * m, sets->second[m]);
            lists += 8 * sets->second.size();
        }

        ++changes;
        if (!(l.terms.size() == 2 && l.terms[1] == underworld) && !(l.terms.size() == 3 && l.terms[2] == part3_term) &&
            l.terms[0].rfind(general_prefix, 0) != 0) {
            std::string cond;
            for (const std::string& t : l.terms) cond += (cond.empty() ? "" : " & ") + t;
            NXLOG_I(kTag, "randomizer: AssetTable.bin: %s -> %s", cond.c_str(), l.look.c_str());
        }
    }

    // >> 5. my eshmel's alternatives go after the entry's own, in a new list <<
    for (const KasumiAlts& k : kasumi_alts) {
        const uint32_t word = b.u32(k.rec + f_cond), n = word & 0xFFFF;
        const uint64_t arr = b.u64(k.rec + f_cond + 8);
        uint64_t strs = lists + 16ull * (n + k.alts.size());
        e.set_u32(now(k.rec) + f_cond, uint32_t(n + k.alts.size()) | 16u << 16);
        e.set_ptr(now(k.rec) + f_cond + 8, lists);

        for (uint32_t a = 0; a < n; ++a) {
            const uint64_t src = arr + 16ull * a;
            std::memcpy(e.data().data() + lists + 16ull * a, file->data + kHeader + src, 16);
            if (b.is_ptr(src + 8)) e.copy_ptr(lists + 16ull * a + 8, now(src + 8));
        }

        for (size_t j = 0; j < k.alts.size(); ++j) {
            const uint64_t at = lists + 16ull * (n + j);
            e.set_u32(at, uint32_t(k.alts[j].size()) | 8u << 16);
            e.set_ptr(at + 8, strs);
            for (size_t m = 0; m < k.alts[j].size(); ++m) e.set_ptr(strs + 8 * m, k.alts[j][m]);
            strs += 8 * k.alts[j].size();
        }
        lists = strs;
        ++changes;
    }

    auto cond_list = [&](uint64_t at, const std::vector<Strings>& alts) {
        uint64_t strs = at + 16ull * alts.size();
        for (size_t k = 0; k < alts.size(); ++k) {
            e.set_u32(at + 16 * k, uint32_t(alts[k].size()) | 8u << 16);
            e.set_ptr(at + 16 * k + 8, strs);
            for (size_t m = 0; m < alts[k].size(); ++m) e.set_ptr(strs + 8 * m, alts[k][m]);
            strs += 8 * alts[k].size();
        }
        return strs;
    };

    for (size_t i : rebuild) {
        e.set_u32(now(entries[i]) + f_cond, uint32_t(conds_now[i].size()) | 16u << 16);
        e.set_ptr(now(entries[i]) + f_cond + 8, lists);
        lists = cond_list(lists, conds_now[i]);
    }
    for (const GuardAlts& g : guard_alts) {
        e.set_u32(now(g.rec) + f_cond, uint32_t(g.alts.size()) | 16u << 16);
        e.set_ptr(now(g.rec) + f_cond + 8, lists);
        lists = cond_list(lists, g.alts);
    }

    for (size_t i = 0; i < anim_looks.size(); ++i) {
        const AnimLook& l = anim_looks[i];
        const uint64_t rec = look_end + uint64_t(assets.rec_size) * (new_looks.size() + i);
        e.set_u32(rec + 0x10, 0x10000u | uint32_t(assets.count + new_looks.size() + i));
        e.set_u32(rec + 0x14, uint32_t(look_row + 1 + new_looks.size() + i) << 16);
        e.set_u32(rec + f_cond, uint32_t(l.alts.size()) | 16u << 16);
        e.set_ptr(rec + f_cond + 8, lists);
        lists = cond_list(lists, l.alts);

        e.set_u32(rec + f_anim, uint32_t(l.sets.size()) | 8u << 16);
        e.set_ptr(rec + f_anim + 8, lists);
        for (size_t m = 0; m < l.sets.size(); ++m) e.set_ptr(lists + 8 * m, l.sets[m]);
        lists += 8 * l.sets.size();
    }

    for (const KasumiLook& k : eshmelLooks)
        NXLOG_I(kTag, "randomizer: AssetTable.bin: new look %s (%s): %zu look entries in all", k.name(), k.describe().c_str(), kasumi_alts.size());
    std::vector<uint8_t> out = e.build();
    NXLOG_I(kTag, "randomizer: AssetTable.bin: %zu changes (fnv1a64 %016" PRIx64 ")", changes, fnv1a64(out));

    size_t outfit_looks = 0, outfit_gated = 0, outfit_hood = 0, outfit_eyes = 0, outfit_skipped = 0;
    out = assets_outfits(out, &outfit_looks, &outfit_gated, &outfit_hood, &outfit_eyes, &outfit_skipped, others);
    NXLOG_I(kTag, "randomizer: AssetTable.bin: class outfits: %zu looks, %zu animation entries with the personal outfit only, %zu second "
            "Eshmel hood entries, %zu hooded heads in a class, %zu skipped (fnv1a64 %016" PRIx64 ")", outfit_looks, outfit_gated, outfit_hood,
            outfit_eyes, outfit_skipped, fnv1a64(out));

    if (!others) {
        if (changes || outfit_hood) file->replace(file, out.data(), out.size());
        return;
    }

    // >> Martila: Mahna's Part 3 look, and the Martila look of whoever replaces her <<
    size_t martila_added = 0;
    std::string martila_change;
    const std::vector<uint8_t> before = out;
    out = assets_martila(out, g_martila_aid, &martila_added, &martila_change);
    NXLOG_I(kTag, "randomizer: AssetTable.bin: Martila: %zu Mahna Part 3 look entries, %s (fnv1a64 %016" PRIx64 ")", martila_added,
            martila_change.empty() ? "no replacement" : martila_change.c_str(), fnv1a64(out));

    g_martila_look = martila_look(out, g_martila_aid);
    g_martila_ready = true;
    out = blazeLooks(out);
    if (changes || outfit_looks || outfit_gated || outfit_hood || out != before) file->replace(file, out.data(), out.size());
}

bool match_assets(const std::string& key) { return key == "/gamedata/assettable.bin"; }

// >> my eshmel's glowing eyes <<
namespace {
std::string kasumi_eye_path(const char* head, const char* kind) {
    return std::string("Character/HD/") + head + "/HD_" + head + "." + kind + ".zst";
}

// >> writes the eye values into the eye material; one with another length than ours is left alone <<
size_t kasumi_eye_material(std::vector<uint8_t>& d) {
    const std::string_view all(reinterpret_cast<const char*>(d.data()), d.size());
    const size_t start = all.find(std::string(kKasumiEyeMaterial) + '\0');
    if (start == std::string_view::npos) return 0;
    size_t end = all.find("Mat_", start + 1);
    if (end == std::string_view::npos) end = d.size();

    size_t n = 0;
    for (const EyeValue& v : kKasumiEyeValues) {
        const size_t at = all.substr(0, end).find(std::string(v.name) + '\0', start);
        if (at == std::string_view::npos || at + 36 + 4 * v.bits.size() > d.size()) continue;
        uint32_t count = 0;
        std::memcpy(&count, d.data() + at + 32, 4);
        if (count != v.bits.size()) continue;
        std::memcpy(d.data() + at + 36, v.bits.data(), 4 * v.bits.size());
        ++n;
    }
    return n;
}

}  // namespace

void add_kasumi_eyes() {
    bool ok = true;
    for (const char* kind : {"bfres", "matb"})
        ok = services::modapi::add_runtime_copy("randomizer", "/" + kasumi_eye_path(kKasumiEyeSource, kind),
                                                "/" + kasumi_eye_path(kKasumiEyeCopy, kind)) && ok;
    ok = add_edit(&match_kasumi_eyes, &edit_kasumi_eyes, {"the second Eshmel"}) && ok;
    if (!ok) NXLOG_W(kTag, "randomizer: too late to add the second Eshmel's glowing head");
}

bool match_kasumi_eyes(const std::string& key) {
    return key == "/" + lower(kasumi_eye_path(kKasumiEyeCopy, "matb"));
}

void edit_kasumi_eyes(const NxModFile* file, void*) {
    const std::string path = kasumi_eye_path(kKasumiEyeCopy, "matb");
    const unsigned long long size = ZSTD_getFrameContentSize(file->data, static_cast<size_t>(file->size));
    if (size == ZSTD_CONTENTSIZE_ERROR || size == ZSTD_CONTENTSIZE_UNKNOWN || size > (64ull << 20)) {
        g_damage = "not a zstd frame with its size";
        return;
    }
    std::vector<uint8_t> data(static_cast<size_t>(size));
    const size_t got = ZSTD_decompress(data.data(), data.size(), file->data, static_cast<size_t>(file->size));
    if (ZSTD_isError(got) || got != size) {
        g_damage = "does not decompress";
        return;
    }

    const size_t n = kasumi_eye_material(data);
    NXLOG_I(kTag, "randomizer: %s: a copy of HD_%s, %zu eye values (fnv1a64 %016" PRIx64 ")", path.c_str(), kKasumiEyeSource, n,
            fnv1a64(data));
    if (!n) {
        g_damage = "none of the eye values are there";
        return;
    }

    std::vector<uint8_t> comp(ZSTD_compressBound(data.size()));
    const size_t csize = ZSTD_compress(comp.data(), comp.size(), data.data(), data.size(), 3);
    if (ZSTD_isError(csize)) {
        NXLOG_W(kTag, "randomizer: %s: does not compress again: left as it is", path.c_str());
        return;
    }
    comp.resize(csize);
    file->replace(file, comp.data(), comp.size());
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
