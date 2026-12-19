// SPDX-License-Identifier: GPL-3.0-or-later
// Living and Underworld forms, cutscene portraits, the foot idle and the class outfits: AssetTable.bin (a late edit, after Person.bin's
// mapping). randomizer/assets.py apply_assets() and apply_outfits() in Python.
#include "randomizer_internal.h"

#include <zstd.h>

namespace nxrt::games::ObeliskChamber::randomizer {

// AssetTable.bin (randomizer/assets.py LIVING_LOOKS, UNDERWORLD_FORMS). The engine gives Underworld Army units the keyword SID_冥界兵, and a
// look entry "AID_x & SID_冥界兵" then gives them their Underworld look. The pool characters whose plain look is Underworld only (Breza,
// King Arago, Hanno, Vandahl, Drake, Cohen, Mahadu) get a living look for their plain one and keep the Underworld one:
const char* const kLivingLooks[] = {
    "\xe3\x83\x96\xe3\x83\xac\xe3\x82\xb6\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // ブレザ冥闘士 (Breza)
    "\xe3\x82\xa2\xe3\x83\xa9\xe3\x82\xb4\xe5\xa4\xa7\xe7\x8e\x8b\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // アラゴ大王冥闘士 (Arago)
    "\xe3\x83\x8f\xe3\x83\xb3\xe3\x83\x8e\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // ハンノ冥闘士 (Hanno)
    "\xe3\x83\xb4\xe3\x82\xa1\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xab\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // ヴァンダル冥闘士 (Vandahl)
    "\xe3\x83\x89\xe3\x83\xac\xe3\x82\xa4\xe3\x82\xaf\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // ドレイク冥闘士 (Drake)
    "\xe3\x82\xb3\xe3\x83\xbc\xe3\x82\xa8\xe3\x83\xb3\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // コーエン冥闘士 (Cohen)
    "\xe3\x83\x9e\xe3\x83\x8f\xe3\x83\x9e\xe3\x83\x89\xe3\x82\xa5\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",   // マハマドゥ冥闘士 (Mahadu)
};
// The pool characters with no Underworld form, by asset key (AID_<x>), in Person.bin's order: each gets one
const char* const kUnderworldForms[] = {
    "\xe3\x83\x94\xe3\x83\xbc\xe3\x83\x86\xe3\x83\xab",   // ピーテル
    "\xe3\x82\xa6\xe3\x83\xab\xe3\x82\xbf\xe3\x83\xb3\xe3\x83\x89",   // ウルタンド
    "\xe3\x83\x9e\xe3\x82\xaf\xe3\x82\xb7\xe3\x83\xa0",   // マクシム
    "\xe3\x82\xb4\xe3\x83\xa9\xe3\x82\xa4\xe3\x82\xa2\xe3\x82\xb9",   // ゴライアス
    "\xe3\x83\x80\xe3\x83\xb3\xe3\x83\x86",   // ダンテ
    "\xe3\x82\xa8\xe3\x82\xb9\xe3\x83\xa1\xe3\x83\xa9\xe3\x83\xab\xe3\x83\x80",   // エスメラルダ
    "\xe3\x83\x9f\xe3\x82\xab\xe3\x82\xa8\xe3\x83\xa9",   // ミカエラ
    "\xe3\x82\xaa\xe3\x83\xab\xe3\x83\x98\xe3\x83\xab",   // オルヘル
    "\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa8\xe3\x82\xb4",   // ディエゴ
    "\xe3\x83\xad\xe3\x83\xac\xe3\x83\x83\xe3\x82\xbf",   // ロレッタ
    "\xe3\x82\xbb\xe3\x83\x86\xe3\x82\xb9",   // セテス
    "\xe3\x83\x8b\xe3\x83\x8d",   // ニネ
    "\xe3\x83\xaa\xe3\x83\xaa\xe3\x82\xa2\xe3\x83\xb3",   // リリアン
    "\xe3\x83\xa9\xe3\x82\xa4\xe3\x82\xb5\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xbc",   // ライサンダー
    "\xe3\x83\xab\xe3\x83\xab\xe3\x83\x87\xe3\x82\xa3\xe3\x83\xa4\xe3\x83\xbc",   // ルルディヤー
    "\xe3\x82\xb7\xe3\x83\xa2\xe3\x83\xb3",   // シモン
    "\xe3\x83\x95\xe3\x82\xa3\xe3\x82\xa2\xe3\x83\x8a",   // フィアナ
    "\xe3\x82\xb7\xe3\x83\xad\xe3\x83\x83\xe3\x82\xb3",   // シロッコ
    "\xe3\x82\xaa\xe3\x83\xaa\xe3\x83\xb3\xe3\x83\x94\xe3\x82\xa2",   // オリンピア
    "\xe3\x83\xa0\xe3\x82\xa6",   // ムウ
    "\xe3\x83\x8a\xe3\x82\xb8\xe3\x83\xa3",   // ナジャ
    "\xe3\x83\x80\xe3\x82\xa4\xe3\x83\x88\xe3\x82\xa6",   // ダイトウ
    "\xe3\x83\x8f\xe3\x83\xab\xe3\x83\xb4\xe3\x82\xa3\xe3\x83\xb3",   // ハルヴィン
    "\xe3\x82\xb3\xe3\x82\xa6\xe3\x82\xab",   // コウカ
    "\xe3\x83\x88\xe3\x83\xad\xe3\x82\xa4\xe3\x82\xa2",   // トロイア
    "\xe3\x82\xbd\xe3\x83\x86\xe3\x82\xa3\xe3\x82\xb9",   // ソティス
    "\xe3\x83\x95\xe3\x82\xa9\xe3\x83\x88\xe3\x83\x8a",   // フォトナ
    "\xe3\x83\xa6\xe3\x83\xbb\xe3\x83\x95\xe3\x82\xa1\xe3\x82\xb9",   // ユ・ファス
    "\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\xa9\xe3\x83\xbc",   // ライラー
    "\xe3\x82\xa4\xe3\x82\xb7\xe3\x82\xa8\xe3\x83\x88",   // イシエト
    "\xe3\x82\xbd\xe3\x83\xac\xe3\x83\xab",   // ソレル
    "\xe3\x82\xb8\xe3\x83\xa5\xe3\x83\xa9",   // ジュラ
    "\xe3\x83\x9e\xe3\x83\xbc\xe3\x82\xba",   // マーズ
    "\xe3\x82\xb9\xe3\x83\x9f\xe3\x83\xab\xe3\x83\x8e\xe3\x82\xb9",   // スミルノス
    "\xe3\x82\xaf\xe3\x83\xac\xe3\x83\xbc\xe3\x83\xab",   // クレール
    "\xe3\x82\xab\xe3\x83\xbc\xe3\x83\xa9",   // カーラ
    "\xe3\x82\xa2\xe3\x82\xa6\xe3\x83\xad\xe3\x83\xa9",   // アウロラ
    "\xe3\x82\xb0\xe3\x82\xb6\xe3\x83\xa9\xe3\x83\xb3",   // グザラン
    "\xe3\x83\xa8\xe3\x83\xbc\xe3\x82\xab\xe3\x82\xa4",   // ヨーカイ
    "\xe3\x82\xa4\xe3\x82\xaa",   // イオ
    "\xe3\x83\x9a\xe3\x83\x9a",   // ペペ
    "\xe3\x83\x8e\xe3\x82\xaf\xe3\x83\x81\xe3\x83\xa5\xe3\x83\xa9",   // ノクチュラ
    "\xe3\x82\xbd\xe3\x83\x95\xe3\x82\xa3\xe3\x82\xa2",   // ソフィア
    "\xe3\x82\xab\xe3\x82\xbf\xe3\x83\xbc\xe3\x83\x8b\xe3\x83\xa3",   // カターニャ
    "\xe3\x83\x8c\xe3\x83\x87\xe3\x82\xa3\xe3\x83\xbc\xe3\x83\x8c",   // ヌディーヌ
    "\xe3\x82\xb6\xe3\x83\xbc\xe3\x82\xb3\xe3\x83\x8d",   // ザーコネ
    "\xe3\x83\x9e\xe3\x82\xb8\xe3\x83\xbc\xe3\x83\x87",   // マジーデ
    "\xe3\x83\x99\xe3\x83\xb3\xe3\x83\x87\xe3\x82\xa3\xe3\x83\x83\xe3\x83\x84",   // ベンディッツ
    "\xe3\x82\xa4\xe3\x83\x8b\xe3\x82\xaa\xe3\x83\x8b",   // イニオニ
    "\xe3\x82\xb8\xe3\x83\xa3\xe3\x82\xb9\xe3\x83\x9f\xe3\x83\xb3",   // ジャスミン
    "\xe3\x82\xa2\xe3\x83\xac\xe3\x82\xad\xe3\x82\xb5\xe3\x83\xb3\xe3\x83\x89\xe3\x83\xa9",   // アレキサンドラ
    "\xe3\x83\x8c\xe3\x83\x83\xe3\x83\x84\xe3\x82\xa9",   // ヌッツォ
    "\xe3\x82\xbb\xe3\x83\xb3\xe3\x83\x88\xe3\x83\xaa\xe3\x82\xaa\xe3\x83\xb3",   // セントリオン
    "\xe3\x82\xa2\xe3\x82\xb9\xe3\x83\xaf\xe3\x83\xb3",   // アスワン
    "\xe3\x82\xaf\xe3\x83\xac\xe3\x82\xaa\xe3\x83\x96\xe3\x83\xad\xe3\x82\xb9",   // クレオブロス
    "\xe3\x83\x9f\xe3\x83\xa5\xe3\x82\xbd\xe3\x83\xb3",   // ミュソン
    "\xe3\x83\x8d\xe3\x82\xa4\xe3\x82\xb5\xe3\x83\xb3",   // ネイサン
    "\xe3\x82\xad\xe3\x83\xaa\xe3\x83\xbc\xe3\x82\xaf",   // キリーク
    "\xe3\x82\xad\xe3\x83\xad\xe3\x82\xa4\xe3\x82\xab",   // キロイカ
    "\xe3\x82\xa2\xe3\x83\xb3\xe3\x83\x8a",   // アンナ
    "\xe3\x82\xb0\xe3\x83\xa9\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa6\xe3\x82\xb9",   // グラディウス
    "\xe3\x82\xaf\xe3\x83\xa9\xe3\x83\x97\xe3\x82\xab",   // クラプカ
    "\xe3\x82\xbf\xe3\x83\x9b\xe3\x82\xa6\xe3\x83\x8b\xe3\x82\xa2",   // タホウニア
    "\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x88\xe3\x83\xbc\xe3\x83\xab",   // カストール
    "\xe3\x83\x8e\xe3\x83\xa0\xe3\x83\xb4\xe3\x82\xa7\xe3\x83\x87",   // ノムヴェデ
    "\xe3\x83\xad\xe3\x83\xb3",   // ロン
    "\xe3\x82\xac\xe3\x83\xb3\xe3\x82\xb7\xe3\x83\xb3",   // ガンシン
    "\xe3\x82\xbc\xe3\x83\x8e\xe3\x83\xb3",   // ゼノン
    "\xe3\x82\xab\xe3\x83\xbc\xe3\x83\xab",   // カール
    "\xe3\x83\x93\xe3\x82\xb8\xe3\x83\xa7\xe3\x82\xa6",   // ビジョウ
    "\xe3\x83\x99\xe3\x83\xa9\xe3\x83\x95\xe3\x82\xa3",   // ベラフィ
    "\xe3\x82\xac\xe3\x83\x96\xe3\x83\xaa\xe3\x82\xa8\xe3\x83\xab",   // ガブリエル
    "\xe3\x82\xaa\xe3\x83\xab\xe3\x83\x95\xe3\x82\xa7\xe3\x82\xa6\xe3\x82\xb9",   // オルフェウス
    "\xe3\x82\xab\xe3\x82\xbf\xe3\x83\xaa\xe3\x83\x8a",   // カタリナ
    "\xe3\x83\x8f\xe3\x83\xb3\xe3\x83\x8b\xe3\x83\x90\xe3\x83\xab",   // ハンニバル
};
constexpr const char* kUnderworldSuffix = "\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab";                // 冥闘士
constexpr const char* kTemplateLook = "\xe3\x83\x96\xe3\x83\xac\xe3\x82\xb6\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab";   // ブレザ冥闘士
constexpr const char* kTemplateAid = "AID_\xe3\x83\x96\xe3\x83\xac\xe3\x82\xb6";                  // AID_ブレザ
constexpr const char* kFieldVoice = "\xe3\x83\x9c\xe3\x82\xa4\xe3\x82\xb9";                       // ボイス
constexpr const char* kUnderworld = "SID_\xe5\x86\xa5\xe7\x95\x8c\xe5\x85\xb5";                     // SID_冥界兵
constexpr const char* kTableFaces = "\xe5\xae\xb9\xe5\xa7\xbf\xe6\x83\x85\xe5\xa0\xb1";                // 容姿情報
constexpr const char* kFieldKeywords = "\xe3\x82\xad\xe3\x83\xbc\xe3\x83\xaf\xe3\x83\xbc\xe3\x83\x89";   // キーワード
constexpr const char* kFieldFace = "\xe3\x83\x95\xe3\x82\xa7\xe3\x82\xa4\xe3\x82\xb9";                       // フェイス
constexpr const char* kFieldSkin = "\xe8\x82\x8c\xe3\x82\xab\xe3\x83\xa9\xe3\x83\xbc";                 // 肌カラー
constexpr const char* kFieldLip = "\xe5\x8f\xa3\xe7\xb4\x85\xe8\x89\xb2";                                 // 口紅色
constexpr const char* kFieldHair = "\xe9\xab\xaa\xe3\x82\xab\xe3\x83\xa9\xe3\x83\xbc";                 // 髪カラー
constexpr const char* kFieldSpecial = "\xe7\x89\xb9\xe6\xae\x8a";                                    // 特殊
// The Underworld looks Prologue Ch. 2's cutscene and death quotes name outright (randomizer/assets.py CUTSCENE_FACES): カイ冥闘士,
// ディートリヒ冥闘士, セオドラ冥闘士, レダ冥闘士. Their battle looks take a copy, FID_<look>本人.
const char* const kCutsceneFaces[] = {
    "\xe3\x82\xab\xe3\x82\xa4\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",
    "\xe3\x83\x87\xe3\x82\xa3\xe3\x83\xbc\xe3\x83\x88\xe3\x83\xaa\xe3\x83\x92\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",
    "\xe3\x82\xbb\xe3\x82\xaa\xe3\x83\x89\xe3\x83\xa9\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",
    "\xe3\x83\xac\xe3\x83\x80\xe5\x86\xa5\xe9\x97\x98\xe5\xa3\xab",
};
constexpr const char* kOwnCopy = "\xe6\x9c\xac\xe4\xba\xba";        // 本人
constexpr const char* kFlagSuffix = "\xe5\x86\xa5\xe5\xb0\x86";     // 冥将 (a chapter flag: AID_リンド冥将)
// Part 3 (randomizer/assets.py PART3): the keyword the game adds to every condition while the story is in Part 3 (the Prologue is part
// 0). 47 characters have a look entry "AID_x & 3部" with a Part 3 portrait; in an Underworld slot in Part 3 the Underworld look entry,
// later, showed the Part 1 one. Each whose Part 3 face is not already its Underworld one gets a tinted copy and a look entry "AID_x &
// SID_冥界兵 & 3部" -> it after the Underworld one (step 7). The vanilla Underworld look entry of such a character (Cai, Dietrich and
// twelve more: it sets the whole Part 1 look) gets "!3部" in every alternative, and its body animation sets go to the new entry. The copy
// speaks with the Underworld voice set (xxx9) where the character has one. The Underworld generals' speaker records (PID_冥将_x, which
// edit_person made wear x's replacement r): every alternative exactly "PID_冥将_x" also needs AID_x, and new look entries "PID_冥将_x" ->
// r's Underworld look and "PID_冥将_x & 3部" -> r's Part 3 one (step 8).
// On foot only (randomizer/assets.py FOOT_SETS, which says why): these pool characters' own animation sets hold standing motions with no
// condition on the class, so on a horse their idle beat the rider's. Each alternative of an entry adding one of them that names the
// character and has no class term (SID_歩兵, a JID_, デモ, 拠点) gets "SID_歩兵 & !重装移動", as the lords' have. In Python's order.
struct FootSets {
    const char* aid;
    std::vector<std::string> sets;
};
const FootSets kFootSets[] = {
    {"AID_\xe3\x83\x80\xe3\x82\xb0\xe3\x82\xb6", {"AB_001MA_W#"}},                                              // AID_ダグザ
    {"AID_\xe3\x82\xbd\xe3\x83\xac\xe3\x83\xab", {"AB_003MA_W2"}},                                              // AID_ソレル
    {"AID_\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\xa9\xe3\x83\xbc", {"AB_012FA_W#", "AB_102FA_W#"}},                    // AID_ライラー
    {"AID_\xe3\x82\xa4\xe3\x82\xb7\xe3\x82\xa8\xe3\x83\x88", {"AB_103FA_W#"}},                                  // AID_イシエト
    {"AID_\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\x8a", {"AB_104FA_W0", "AB_104FA_W#", "AB_104bFA_W#"}},                // AID_マーナ
    {"AID_\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x88\xe3\x83\xbc\xe3\x83\xab", {"AB_110MA_W2"}},                      // AID_カストール
    {"AID_\xe3\x82\xb0\xe3\x83\xa9\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa6\xe3\x82\xb9", {"AB_119MA_W1"}},          // AID_グラディウス
    {"AID_\xe3\x82\xbc\xe3\x83\xb3\xe3\x82\xbc\xe3\x83\xab", {"AB_126MA_W#"}},                                  // AID_ゼンゼル
    {"AID_\xe3\x82\xbc\xe3\x83\x8e\xe3\x83\xb3", {"AB_126MA_W6"}},                                              // AID_ゼノン
    {"AID_\xe3\x83\xb4\xe3\x82\xa1\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xab", {"AB_171MA_W#"}},                      // AID_ヴァンダル
};
const char* const kFootGuard[] = {"SID_\xe6\xad\xa9\xe5\x85\xb5", "!\xe9\x87\x8d\xe8\xa3\x85\xe7\xa7\xbb\xe5\x8b\x95"};   // SID_歩兵, !重装移動
const char* const kFootClassTerms[] = {"SID_\xe6\xad\xa9\xe5\x85\xb5", "\xe3\x83\x87\xe3\x83\xa2", "\xe6\x8b\xa0\xe7\x82\xb9"};   // SID_歩兵, デモ, 拠点
constexpr const char* kFieldAnim = "\xe3\x82\xa2\xe3\x83\x8b\xe3\x83\xa1";                                    // アニメ
// Class outfits (randomizer/assets.py OUTFIT_LOOKS, which says why): these looks set their body in their own look entry, so they wore it
// in every class; the outfit moves to a new entry right after it, gated as a playable character's personal outfit is (kOutfitGate),
// and their own on-foot sets (kFootSets) need デフォルト衣装. Goliath stays (a giant's build), Katarina too (owner: her body's class outfit
// showed a bare mannequin). The 20 pool looks, then the 8 named bosses. The second Eshmel's alternatives in Eshmel's hood entries (the
// easter egg's hood; no gate, a story variable in the game) get kOutfitGate too: in a class the hood goes.
const char* const kOutfitLooks[] = {
    "\xe3\x82\xbd\xe3\x83\x86\xe3\x82\xa3\xe3\x82\xb9",   // ソティス
    "\xe3\x83\x80\xe3\x82\xb0\xe3\x82\xb6",   // ダグザ
    "\xe3\x82\xbd\xe3\x83\xac\xe3\x83\xab",   // ソレル
    "\xe3\x83\x95\xe3\x82\xa9\xe3\x83\x88\xe3\x83\x8a",   // フォトナ
    "\xe3\x83\xa6\xe3\x83\xbb\xe3\x83\x95\xe3\x82\xa1\xe3\x82\xb9",   // ユ・ファス
    "\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\xa9\xe3\x83\xbc",   // ライラー
    "\xe3\x82\xa4\xe3\x82\xb7\xe3\x82\xa8\xe3\x83\x88",   // イシエト
    "\xe3\x83\x9e\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xa9\xe3\x83\xb3",   // マンダラン
    "\xe3\x83\x99\xe3\x83\xa9\xe3\x83\x95\xe3\x82\xa3",   // ベラフィ
    "\xe3\x82\xac\xe3\x83\x96\xe3\x83\xaa\xe3\x82\xa8\xe3\x83\xab",   // ガブリエル
    "\xe3\x82\xbc\xe3\x83\x8e\xe3\x83\xb3",   // ゼノン
    "\xe3\x82\xaa\xe3\x83\xab\xe3\x83\x95\xe3\x82\xa7\xe3\x82\xa6\xe3\x82\xb9",   // オルフェウス
    "\xe3\x83\x89\xe3\x83\xac\xe3\x82\xa4\xe3\x82\xaf",   // ドレイク
    "\xe3\x83\x96\xe3\x83\xac\xe3\x82\xb6",   // ブレザ
    "\xe3\x82\xa2\xe3\x83\xa9\xe3\x82\xb4",   // アラゴ
    "\xe3\x83\xb4\xe3\x82\xa1\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xab",   // ヴァンダル
    "\xe3\x83\x9e\xe3\x83\x8f\xe3\x83\x9e\xe3\x83\x89\xe3\x82\xa5",   // マハマドゥ
    "\xe3\x82\xb3\xe3\x83\xbc\xe3\x82\xa8\xe3\x83\xb3",   // コーエン
    "\xe3\x83\x8f\xe3\x83\xb3\xe3\x83\x8e",   // ハンノ
    "\xe3\x83\x8f\xe3\x83\xb3\xe3\x83\x8b\xe3\x83\x90\xe3\x83\xab",   // ハンニバル
    "\xe3\x83\x8f\xe3\x83\xaa\xe3\x82\xbd\xe3\x83\xb3",   // ハリソン
    "\xe3\x83\xa4\xe3\x83\x8c\xe3\x82\xa2\xe3\x83\xaa\xe3\x82\xa6\xe3\x82\xb9",   // ヤヌアリウス
    "\xe3\x82\xa6\xe3\x82\xa4\xe3\x83\x8b\xe3\x82\xad\xe3\x82\xa6\xe3\x82\xb9",   // ウイニキウス
    "\xe3\x83\xa4\xe3\x82\xb7\xe3\x83\xb3",   // ヤシン
    "\xe3\x83\x8d\xe3\x83\xad",   // ネロ
    "\xe3\x82\xa6\xe3\x82\xa3\xe3\x83\xaa\xe3\x83\xbc",   // ウィリー
    "\xe3\x82\xbf\xe3\x83\xac\xe3\x82\xaf",   // タレク
    "\xe3\x82\xa4\xe3\x83\x87\xe3\x82\xa3",   // イディ
};
// Four pool looks that wear class outfits already but whose own on-foot sets (kFootSets) held in every class (randomizer/assets.py
// FOOT_DEFAULT_LOOKS, which says why): their sets get kOutfitDefault as the kOutfitLooks' do; their outfits stay where they are
const char* const kFootDefaultLooks[] = {
    "\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\x8a",                           // マーナ (Maria)
    "\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x88\xe3\x83\xbc\xe3\x83\xab",   // カストール (Castor)
    "\xe3\x82\xb0\xe3\x83\xa9\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa6\xe3\x82\xb9",   // グラディウス (Gladius)
    "\xe3\x82\xbc\xe3\x83\xb3\xe3\x82\xbc\xe3\x83\xab",               // ゼンゼル (Zenzel)
};
constexpr const char* kOutfitDefault = "\xe3\x83\x87\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xab\xe3\x83\x88\xe8\xa1\xa3\xe8\xa3\x85";   // デフォルト衣装
constexpr const char* kFieldAccessories = "\xe3\x82\xa2\xe3\x82\xaf\xe3\x82\xbb\xe3\x82\xb5\xe3\x83\xaa";   // アクセサリ
constexpr const char* kOutfitNull = "null";
// The hooded second Eshmel keeps the hood's glowing eyes in a class, without the hooded head's darker face (randomizer/assets.py
// OUTFIT_EYES, which says why): a new entry after Eshmel's hood entry for her hairstyle (head HD_<kKasumiEyeSource>f) gives her the head
// HD_<kKasumiEyeCopy> and the entry's expressions (頭モデル, 表情アニメ). That head is a copy of her plain one (add_runtime_copy): the model
// as it is (renamed inside, its textures were not found: her face showed flat dark red) and the eye material with kKasumiEyeValues (the
// hooded head's: the glow and the iris gradient; not its eye colour multiplier, which the plain head's eye shader applies around the eyes
// too).
const char* const kOutfitEyes[] = {"\xe9\xa0\xad\xe3\x83\xa2\xe3\x83\x87\xe3\x83\xab", "\xe8\xa1\xa8\xe6\x83\x85\xe3\x82\xa2\xe3\x83\x8b\xe3\x83\xa1"};
constexpr const char* kKasumiEyeSource = "IsmF01";
constexpr const char* kKasumiEyeCopy = "KsmF01";
constexpr const char* kKasumiEyeMaterial = "Mat_Eye";
struct EyeValue {
    const char* name;
    std::vector<uint32_t> bits;
};
const EyeValue kKasumiEyeValues[] = {
    {"EyeGradationBottomColor", {0x3f42a993, 0x3f3bc6a8, 0x3ee50481, 0x3f800000}},  // 0.760, 0.734, 0.447, 1
    {"BlackEyeEmissionIntensity", {0x40c00000}},                                     // 6.0 (the plain head: 1.0)
};

// ---- class outfits: AssetTable.bin, after the steps below ---------------------------------------------------------------------------
namespace {
// randomizer/assets.py apply_outfits(), step for step (its docstring says what and why): for each look of kOutfitLooks, its own look
// entry R (the first with an alternative "AID_x" alone and a body model) gets a new entry O right after it (a copy of the first entry
// with only a condition and animations: R's alternatives each times kOutfitGate, R's outfit fields, R's accessories but "null(...)"
// ones, R's AB_ sets); R loses the outfit fields and gets new lists (accessories as "null(<point>)", animations without AB_); the
// entries with only a condition and animations that add one of kFootSets' sets of x (each x, then each of kFootDefaultLooks) get
// kOutfitDefault in each alternative naming x
// with no kOutfitGate term; and in each entry with an alternative naming kEshmelHood, each alternative naming kKasumiAid with no
// kOutfitGate term becomes that alternative times kOutfitGate, in its place; when it sets a head model, a new entry E after it (the
// template) has those alternatives with every kOutfitGate term negated and its kOutfitEyes. New lists at the end of the data, O after R
// and E after its hood entry from the last up, then every look entry's header follows its position (index = position; row = the vanilla
// row of that position, then the last row + 1, + 2...).
std::vector<uint8_t> assets_outfits(const std::vector<uint8_t>& d, size_t* looks, size_t* gated_n, size_t* hood_n, size_t* eyes_n,
                                    size_t* skipped) {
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
    std::vector<std::pair<uint64_t, std::vector<Strings>>> gated;   // entry, its alternatives: its condition list, rebuilt
    std::vector<std::string> foot_aids;   // the outfits' looks, then kFootDefaultLooks (but one already among them)
    for (const Outfit& o : outfits) foot_aids.push_back(o.aid);
    for (const char* stem : kFootDefaultLooks) {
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
    std::vector<std::pair<uint64_t, std::vector<Strings>>> eyes;   // the hood entry, E's alternatives
    for (size_t i = 0; i < entries.size(); ++i) {   // the second Eshmel's hood (the easter egg's)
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
    struct Insert {   // a new entry after `pos`: outfits[idx] (O) or eyes[idx] (E)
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
        if (inserts[k].eye) {   // E: the hooded head in a class
            const std::vector<Strings>& e_alts = eyes[inserts[k].idx].second;
            e.set_u32(rec + f_cond, uint32_t(e_alts.size()) | 16u << 16);
            e.set_ptr(rec + f_cond + 8, lists);
            lists = cond_list(lists, e_alts);
            e.set_ptr(rec + f_eye[0], std::string("HD_") + kKasumiEyeCopy);   // her plain head's copy, glowing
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
        for (size_t f = 0; f < std::size(kOutfitFields); ++f) {   // O takes R's outfit fields, R loses them
            const uint32_t off = f_out[f], fsize = kOutfitFieldSizes[f];
            std::memcpy(e.data().data() + rec + off, d.data() + kHeader + o.own + off, fsize);
            for (uint32_t p = off; p < off + fsize; p += 8)
                if (b.is_ptr(o.own + p)) e.copy_ptr(rec + p, mine + p), e.clear_ptr(mine + p);
            std::memset(e.data().data() + mine + off, 0, fsize);
            if (fsize == 16) e.set_u32(mine + off, b.u32(o.own + off) & 0xFFFF0000u);   // a list: empty, its element size kept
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
    // every look entry's header follows its position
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

// ---- living and Underworld forms: AssetTable.bin ---------------------------------------------------------------------------------------
// randomizer/assets.py apply_assets(), step for step (its docstring says what and why):
//   1. each look U of kLivingLooks, L = U without 冥闘士, x its character: a new portrait entry FID_L (a copy of FID_U, 特殊 0; a voice
//      code ending in 9 ends in 0 instead); the plain look entry "AID_x" gets 容姿 L and loses a keyword list of just SID_冥界兵; and,
//      unless there is one, a new look entry "AID_x & SID_冥界兵" -> U with that keyword.
//   2. each AID_x of kUnderworldForms, L its plain look, U = L + 冥闘士: a new portrait entry FID_U (a copy of FID_L, 特殊 1) and a new
//      look entry "AID_x & SID_冥界兵" -> U with the keyword.
//   3. each look U of kCutsceneFaces whose character x is replaced by r, V = r's Underworld look: a new portrait entry FID_U本人 (a copy
//      of FID_U), every look entry showing U shows U本人, and FID_U takes the content of FID_V (all but its key; no voice when V has none).
//   4. each condition "AID_x & F" (F a chapter flag, AID_…冥将) of an entry that also has "AID_x & SID_冥界兵", x replaced by r: F
//      becomes SID_冥界兵 there, and, once per F, a new look entry "AID_r & F" -> r's Underworld look (U本人 for a U of step 3).
//   7. after 4, Part 3 (kPart3): for each AID_x with a look entry "AID_x & 3部" naming L3 (the last such) and an Underworld look U whose
//      portrait's face differs from FID_L3's: a new portrait entry FID_L3冥闘士 (a copy of FID_L3, 特殊 1) and a new look entry "AID_x &
//      SID_冥界兵 & 3部" -> L3冥闘士 with the keyword; each vanilla look entry with an alternative "AID_x & SID_冥界兵" gets "!3部" in
//      every alternative (its condition list rebuilt at the end of the data) and the new entry takes its body animation sets (AB_).
//      The copy's voice is U's portrait's when that ends in 9. Each vanilla look entry "AID_x & SID_冥界兵" with a look but no keyword
//      (Sarang's) gets the keyword (the template's list).
//   8. after 7, with g_generals ({PID_冥将_x: AID_x}): each alternative exactly "PID_冥将_x" also needs AID_x, and new look entries
//      "PID_冥将_x" -> r's Underworld look (U本人 for a U of step 3) and, when step 7 gave r one, "PID_冥将_x & 3部" -> r's Part 3
//      Underworld look, with the keyword (r = the replacement's asset key).
//   6. after 4, on foot only (kFootSets): each look entry adding one of a pool character's own on-foot animation sets gets "SID_歩兵 &
//      !重装移動" in each alternative naming the character with no class term; in place for an entry with only a condition and
//      animations, else in a new animation-only entry, followed by the later entries with body animations that may hold for that look.
// New portrait entries follow the last of 容姿情報 (labelled), new look entries the last of アセットテーブル (copies of the vanilla
// "AID_ブレザ & SID_冥界兵" entry, then step 6's: copies of the first entry with only a condition and animations), their condition lists
// the end of the data. Steps 3 and 4 need the mapping (g_swaps).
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
    if (!g_mapped)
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
    auto ends_with = [](const std::string& s, const std::string& end) {
        return s.size() >= end.size() && s.compare(s.size() - end.size(), end.size(), end) == 0;
    };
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
        int special;         // -1: keep the source's
        std::string voice;   // empty: keep the source's
        std::string face;    // empty: keep the source's
    };
    struct NewLook {
        Strings terms;      // the condition (one alternative)
        std::string look;
        bool keyword;       // with the keyword SID_冥界兵
    };
    std::vector<NewFace> new_faces;
    std::vector<NewLook> new_looks;
    for (const char* look_c : kLivingLooks) {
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
            ++changes;   // skipped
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
    std::vector<const char*> forms(std::begin(kUnderworldForms), std::end(kUnderworldForms));
    if (g_set.eshmel) forms.push_back(kKasumiSlotForm);
    for (const char* stem : forms) {
        const std::string aid = std::string("AID_") + stem;
        const int64_t plain = plain_of(aid, true);
        const std::string living = plain < 0 ? std::string() : str(entries[static_cast<size_t>(plain)] + f_look);
        if (living.empty() || !fids.count("FID_" + living) || fids.count("FID_" + living + suffix) || has_underworld(aid)) {
            ++changes;   // skipped
            continue;
        }
        new_faces.push_back({fids.at("FID_" + living), "FID_" + living + suffix, 1, std::string(), std::string()});
        new_looks.push_back({{aid, underworld}, living + suffix, true});
    }
    // 5. The second Eshmel (randomizer/assets.py apply_assets step 5): FID_カスミ and FID_カスミ冥闘士, copies of the Eshmel portrait entry
    // its draw names with the face in its own rig (UI/Face/900) and its sex's voice; look entries "AID_カスミ" -> カスミ and "AID_カスミ &
    // SID_冥界兵" -> カスミ冥闘士; an alternative beside each of Eshmel's in every look entry. And its rig's colours (randomizer/assets.py
    // kasumi_colours), from the file as it is, for edit_kasumi_rig.
    struct KasumiAlts {
        size_t index;
        uint64_t rec;
        std::vector<Strings> alts;
    };
    std::vector<KasumiAlts> kasumi_alts;
    if (g_set.eshmel) {
        const std::string look = kKasumiLook;
        const auto src = fids.find("FID_" + g_kasumi.portrait());
        std::string face = src == fids.end() ? std::string() : str(src->second + f_face);
        if (face.find('_') == std::string::npos || fids.count("FID_" + look) || fids.count("FID_" + look + suffix)) {
            ++changes;   // skipped
        } else {
            const std::string skin = face.substr(face.find('_'));
            new_faces.push_back({src->second, "FID_" + look, 0, g_kasumi.voice(), kKasumiFace + skin});
            new_faces.push_back({src->second, "FID_" + look + suffix, 1, g_kasumi.voice(), kKasumiFaceUw + skin});
            new_looks.push_back({{kKasumiAid}, look, false});
            new_looks.push_back({{kKasumiAid, underworld}, look + suffix, true});
        }
        uint32_t f_skin = 0, f_lip = 0, f_hair = 0;
        if (find_field(b, assets, kFieldSkin, 4, &f_skin) && find_field(b, assets, kFieldLip, 4, &f_lip) &&
            find_field(b, assets, kFieldHair, 4, &f_hair)) {
            Strings want_skin = {kEshmelAid, g_kasumi.sex, kSkin + std::to_string(g_kasumi.skin), "Spine"};
            Strings want_hair = {kEshmelAid, kHair + std::to_string(g_kasumi.hair), "Spine"};
            std::sort(want_skin.begin(), want_skin.end());
            std::sort(want_hair.begin(), want_hair.end());
            auto colour = [&](uint64_t at) {
                std::string c(4, '\0');
                for (int k = 0; k < 4; ++k) c[k] = static_cast<char>(b.u8(at + k));
                return c;
            };
            for (auto& c : g_kasumi_colours) c.clear();
            for (size_t i = 0; i < entries.size(); ++i)
                for (Strings alt : conds[i]) {
                    std::sort(alt.begin(), alt.end());
                    if (alt == want_skin) g_kasumi_colours[0] = colour(entries[i] + f_skin), g_kasumi_colours[1] = colour(entries[i] + f_lip);
                    else if (alt == want_hair) g_kasumi_colours[2] = colour(entries[i] + f_hair);
                }
            for (auto& c : g_kasumi_colours)
                if (c == std::string(4, '\0')) c.clear();
            g_kasumi_coloured = true;
        } else {
            NXLOG_W(kTag, "randomizer: %s: no colour fields: the second Eshmel's portrait is left uncoloured", file->path);
        }
        for (size_t i = 0; i < entries.size(); ++i) {
            std::vector<Strings> alts = kasumi_alternatives(conds[i], g_kasumi);
            if (!alts.empty() && (b.u32(entries[i] + f_cond) >> 16) == 16) kasumi_alts.push_back({i, entries[i], std::move(alts)});
        }
    }
    // aid's Underworld look after steps 1 and 2: its new look entry's, else that of the last "aid & SID_冥界兵" entry with one
    auto underworld_look = [&](const std::string& aid) {
        for (const NewLook& l : new_looks)
            if (l.terms == Strings{aid, underworld}) return l.look;
        std::string found;
        for (size_t i = 0; i < entries.size(); ++i)
            if (has_alt(i, {aid, underworld}) && !str(entries[i] + f_look).empty()) found = str(entries[i] + f_look);
        return found;
    };
    // the portrait entry FID_<look> is or is made from: (entry, 特殊 or -1, voice or ""); false when there is none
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

    // 3. the portraits the cutscenes name
    std::unordered_map<std::string, std::string> renamed;   // look -> the name of its copy
    struct Overwrite {
        uint64_t dst;          // the portrait entry FID_<look>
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
            ++changes;   // skipped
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
    // 4. the chapter flags
    std::vector<std::string> flags;
    std::vector<std::vector<Strings>> conds_now = conds;   // the conditions as this step leaves them (for step 6)
    for (size_t i = 0; i < entries.size(); ++i) {
        const uint64_t rec = entries[i];
        const uint32_t word = b.u32(rec + f_cond);
        const uint64_t arr = b.u64(rec + f_cond + 8);
        for (size_t k = 0; k < conds[i].size(); ++k) {
            const Strings& alt = conds[i][k];
            if (alt.size() != 2 || alt[0].rfind("AID_", 0) != 0 || ends_with(alt[0], flag_suffix) || !swaps.count(alt[0]) ||
                alt[1].rfind("AID_", 0) != 0 || !ends_with(alt[1], flag_suffix) || !has_alt(i, {alt[0], underworld}))
                continue;
            e.set_ptr(b.u64(arr + uint64_t(word >> 16) * k + 8) + 8, underworld);
            conds_now[i][k][1] = underworld;
            ++changes;
            if (std::find(flags.begin(), flags.end(), alt[1]) != flags.end()) continue;
            flags.push_back(alt[1]);
            const std::string v = underworld_look(swaps.at(alt[0]));
            if (v.empty()) {
                ++changes;   // skipped
                continue;
            }
            const auto rn = renamed.find(v);
            new_looks.push_back({{swaps.at(alt[0]), alt[1]}, rn == renamed.end() ? v : rn->second, true});
        }
    }
    // 7. Part 3
    uint32_t f_anim = 0;
    const bool have_anim = find_field(b, assets, kFieldAnim, 16, &f_anim);
    struct GuardAlts {
        uint64_t rec;
        std::vector<Strings> alts;
    };
    std::vector<size_t> rebuild;              // look entries whose condition list (conds_now) is rebuilt at the end of the data (7 and 8)
    std::map<size_t, Strings> part3_anims;   // index of a new look entry -> the body animation sets of the entries it guards
    size_t part3_guarded = 0;
    const std::string part3_term = kPart3;
    std::vector<std::pair<std::string, std::string>> part3;   // AID_x -> the look of its last "AID_x & 3部" entry, in the order of their first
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
    // Mahna's Part 3 look is Martila's (kMahnaAid -> kMartilaLook, assets.py PART3_EXTRA) when an entry naming it has "AID_マーナ & <a term>"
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
        const std::string u = underworld_look(aid);
        const auto src = fids.find("FID_" + l3);
        NewFace uw;
        if (src == fids.end() || u.empty() || !face_source(u, &uw)) continue;
        if (str(src->second + f_face) == (uw.face.empty() ? str(uw.src + f_face) : uw.face)) {
            ++changes, ++part3_same;   // its Part 3 face is already its Underworld one
            continue;
        }
        if (fids.count("FID_" + l3 + suffix)) {
            ++changes;   // skipped
            continue;
        }
        const std::string uw_voice = uw.voice.empty() ? str(uw.src + f_voice) : uw.voice;
        new_faces.push_back({src->second, "FID_" + l3 + suffix, 1, !uw_voice.empty() && uw_voice.back() == '9' ? uw_voice : std::string(),
                             std::string()});
        new_looks.push_back({{aid, underworld, part3_term}, l3 + suffix, true});
        // Mahna's Underworld entry sets no model: left as it is (the new entry after it wins the portrait in Part 3)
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
    for (size_t i = 0; tpl >= 0 && i < entries.size(); ++i) {
        const uint64_t rec = entries[i];
        if (str(rec + f_look).empty() || !strings(rec + f_kw).empty()) continue;
        bool uw = false;
        for (const Strings& alt : conds[i]) uw = uw || (alt.size() == 2 && alt[0].rfind("AID_", 0) == 0 && alt[1] == underworld);
        if (!uw) continue;
        e.set_u32(rec + f_kw, (e.u32(rec + f_kw) & 0xFFFF0000u) | 1u);
        e.copy_ptr(rec + f_kw + 8, entries[static_cast<size_t>(tpl)] + f_kw + 8);
        ++changes, ++part3_models;
    }
    // 8. the Underworld generals' speaker records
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
                ++changes;   // skipped
                continue;
            }
            const auto rn = renamed.find(u);
            std::string p3;   // r's Part 3 Underworld look from step 7, if any
            for (const NewLook& l : new_looks)
                if (p3.empty() && l.terms == Strings{rep, underworld, part3_term}) p3 = l.look;
            new_looks.push_back({{pid}, rn == renamed.end() ? u : rn->second, true});
            if (!p3.empty()) new_looks.push_back({{pid, part3_term}, p3, true});
        }
    }
    if (!new_looks.empty() && tpl < 0) {
        ++changes;   // no template look entry: no Underworld forms added
        new_looks.clear();
        rebuild.clear();
        part3_anims.clear();
    }
    const std::string general_prefix = kGeneralPrefix;
    size_t general_added = 0;
    for (const NewLook& l : new_looks) general_added += l.terms[0].rfind(general_prefix, 0) == 0;
    NXLOG_I(kTag, "randomizer: AssetTable.bin: Underworld generals: %zu speaker alternatives need their own look, %zu look entries added",
            general_needs, general_added);
    size_t part3_added = 0;
    for (const NewLook& l : new_looks) part3_added += l.terms.size() == 3 && l.terms[2] == part3_term;
    NXLOG_I(kTag,
            "randomizer: AssetTable.bin: Part 3: %zu Underworld portraits added, %zu already their Part 3 face, %zu undead models, %zu "
            "Part 1 Underworld looks not in Part 3",
            part3_added, part3_same, part3_models, part3_guarded);
    // 6. on foot only (kFootSets; randomizer/assets.py apply_assets step 6): in place when the entry has nothing but a condition and
    // animations; else the sets move to a new animation-only entry (a copy of the first vanilla one), and from the first moved entry on
    // every later entry with body animations (AB_) that may hold for that look follows again, with only those, for that look only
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
        std::vector<size_t> keep;   // indices of the sets it keeps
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
    for (const FootSets& fs : have_anim ? std::vector<FootSets>(std::begin(kFootSets), std::end(kFootSets)) : std::vector<FootSets>()) {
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
            } else if (anim_tpl >= 0) {   // else skipped: no template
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
    // the moved sets leave their entries: the kept ones close up, the freed pointers go (in place, before the inserts)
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
    NXLOG_I(kTag, "randomizer: AssetTable.bin: on foot only: %zu look entries guarded, %zu moved to new ones, %zu re-added after them",
            foot_guarded, foot_moved, foot_again);

    std::unordered_map<std::string, uint64_t> labels;
    for (const Bin::Label& l : b.labels()) labels[l.name] = l.at;
    const uint64_t face_end = faces.rec(faces.count - 1) + faces.rec_size, look_end = assets.rec(assets.count - 1) + assets.rec_size,
                   data_end = b.data_size();
    // the end of the data: each new look entry's condition (one alternative: its header, then its strings), then each condition list
    // the second Eshmel's alternatives make: all the alternatives' headers (the entry's own copied, then the new), then the new strings
    size_t aux_size = 0;
    for (const NewLook& l : new_looks) aux_size += 16 + 8 * l.terms.size();
    for (const auto& [k, sets] : part3_anims) aux_size += 8 * sets.size();
    for (const KasumiAlts& k : kasumi_alts) {
        aux_size += 16 * ((b.u32(k.rec + f_cond) & 0xFFFF) + k.alts.size());
        for (const Strings& a : k.alts) aux_size += 8 * a.size();
    }
    // then step 6's: each rebuilt condition list (the headers, then the strings), then each new animation entry's condition list and
    // its animation list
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
    // in place first: the record counts of the two tables
    e.set_u32(labels.at(kTableFaces) + 0x10, uint32_t(faces.count + new_faces.size()) << 16);
    e.set_u32(labels.at(kTableAssets) + 0x10, uint32_t(assets.count + new_looks.size() + anim_looks.size()) << 16);
    // the inserts, from the end of the file down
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
    // 3, the overwrites: every source is read before any is written (a lord may play another lord). A field the source has no pointer
    // in (Katarina has no voice) stops being one.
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
        } else {   // an empty list, as the game's are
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
    // the second Eshmel's alternatives: the entry's condition list moves to the end of the data, its own alternatives first (their
    // headers copied: their strings stay where they are), then the new ones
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
    // step 6: a condition list of alternatives at `at`: the headers, then the strings; returns where it ends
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
    if (g_set.eshmel)
        NXLOG_I(kTag, "randomizer: AssetTable.bin: second Eshmel (%s): %zu look entries", g_kasumi.describe().c_str(), kasumi_alts.size());
    std::vector<uint8_t> out = e.build();
    NXLOG_I(kTag, "randomizer: AssetTable.bin: %zu changes (fnv1a64 %016" PRIx64 ")", changes, fnv1a64(out));
    // the class outfits (randomizer/assets.py apply_outfits), on what the steps above left
    size_t outfit_looks = 0, outfit_gated = 0, outfit_hood = 0, outfit_eyes = 0, outfit_skipped = 0;
    out = assets_outfits(out, &outfit_looks, &outfit_gated, &outfit_hood, &outfit_eyes, &outfit_skipped);
    NXLOG_I(kTag, "randomizer: AssetTable.bin: class outfits: %zu looks, %zu animation entries with the personal outfit only, %zu second "
            "Eshmel hood entries, %zu hooded heads in a class, %zu skipped (fnv1a64 %016" PRIx64 ")", outfit_looks, outfit_gated, outfit_hood,
            outfit_eyes, outfit_skipped, fnv1a64(out));
    // Martila (randomizer/martila.py apply_assets): Mahna's Part 3 look, and her replacement's as Martila
    size_t martila_added = 0;
    std::string martila_change;
    const std::vector<uint8_t> before = out;
    out = assets_martila(out, g_martila_aid, &martila_added, &martila_change);
    NXLOG_I(kTag, "randomizer: AssetTable.bin: Martila: %zu Mahna Part 3 look entries, %s (fnv1a64 %016" PRIx64 ")", martila_added,
            martila_change.empty() ? "no replacement" : martila_change.c_str(), fnv1a64(out));
    g_martila_look = martila_look(out, g_martila_aid);
    g_martila_ready = true;
    if (changes || outfit_looks || outfit_gated || outfit_hood || out != before) file->replace(file, out.data(), out.size());
}

bool match_assets(const std::string& key) { return key == "/gamedata/assettable.bin"; }

// ---- her glowing head: Character/HD/<kKasumiEyeCopy> (randomizer/assets.py kasumi_eye_*) ------------------------------------------
namespace {
std::string kasumi_eye_path(const char* head, const char* kind) {
    return std::string("Character/HD/") + head + "/HD_" + head + "." + kind + ".zst";
}

// randomizer/assets.py kasumi_eye_material(): kKasumiEyeValues in kKasumiEyeMaterial (each parameter: its name, then at +32 u32 count
// and the values), found in that material's block before the next "Mat_", written when its count is the values'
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

std::string lower(std::string s) {
    for (char& c : s) c = static_cast<char>(c >= 'A' && c <= 'Z' ? c + 32 : c);
    return s;
}
}  // namespace

void add_kasumi_eyes() {
    bool ok = true;
    for (const char* kind : {"bfres", "matb"})
        ok = services::modapi::add_runtime_copy("randomizer", "/" + kasumi_eye_path(kKasumiEyeSource, kind),
                                                "/" + kasumi_eye_path(kKasumiEyeCopy, kind)) && ok;
    ok = services::modapi::add_runtime_edit("randomizer", &match_kasumi_eyes, &edit_kasumi_eyes, nullptr) && ok;
    if (!ok) NXLOG_W(kTag, "randomizer: too late to add the second Eshmel's glowing head");
}

bool match_kasumi_eyes(const std::string& key) {
    return key == "/" + lower(kasumi_eye_path(kKasumiEyeCopy, "matb"));     // the model: copied as it is
}

void edit_kasumi_eyes(const NxModFile* file, void*) {
    const std::string path = kasumi_eye_path(kKasumiEyeCopy, "matb");
    const unsigned long long size = ZSTD_getFrameContentSize(file->data, static_cast<size_t>(file->size));
    if (size == ZSTD_CONTENTSIZE_ERROR || size == ZSTD_CONTENTSIZE_UNKNOWN || size > (64ull << 20)) {
        NXLOG_W(kTag, "randomizer: %s: not a zstd frame with its size: left as it is", path.c_str());
        return;
    }
    std::vector<uint8_t> data(static_cast<size_t>(size));
    const size_t got = ZSTD_decompress(data.data(), data.size(), file->data, static_cast<size_t>(file->size));
    if (ZSTD_isError(got) || got != size) {
        NXLOG_W(kTag, "randomizer: %s: does not decompress: left as it is", path.c_str());
        return;
    }
    const size_t n = kasumi_eye_material(data);
    NXLOG_I(kTag, "randomizer: %s: a copy of HD_%s, %zu eye values (fnv1a64 %016" PRIx64 ")", path.c_str(), kKasumiEyeSource, n,
            fnv1a64(data));
    if (!n) return;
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
