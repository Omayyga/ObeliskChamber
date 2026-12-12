// SPDX-License-Identifier: GPL-3.0-or-later
// Combat arts ([fefw] randomize_arts): Person.bin, Growth.bin, the boost tutorial's script. randomizer/arts.py in Python.
#include <zstd.h>

#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

// Combat arts ([fefw] randomize_arts = off / shuffle / full; randomizer/arts.py, which says how and why). Every learning list's weapon
// arts are drawn again in their row's weapon (shuffle: the same tier), its support arts from one pool (at most two a character, the
// on-foot ones for on-foot lines only), pool characters with no art row get a list, forced arts are drawn again (a reclassed boss's in
// one weapon type its class can wield, which its maps then give it), excluded arts follow their row. Person.bin's edit makes the plan;
// Growth.bin's late edit draws the lists. With the duels (randomizer_duels.cpp), the arts they teach are taught nowhere else.
// The weapon arts (randomizer/arts.py WEAPON_ARTS): (name after SID_, weapon, tier, English name), in its order
struct ArtDef {
    const char* name;
    uint8_t kind, tier;
    const char* english;
};
struct ArtName {
    const char* name;
    const char* english;
};
const ArtDef kArts[] = {
    {"\xe5\x89\x9b\xe6\x92\x83", 0, 0, "Wrath Strike"},   // 剛撃
    {"\xe4\xb8\xa1\xe6\x96\xad", 0, 0, "Sunder"},   // 両断
    {"\xe9\x9c\x9e\xe5\x88\x87\xe3\x82\x8a", 0, 0, "Haze Slice"},   // 霞切り
    {"\xe5\xb3\xb0\xe6\x89\x93\xe3\x81\xa1", 0, 0, "Subdue"},   // 峰打ち
    {"\xe5\xbd\xb1\xe8\xa9\xb0\xe3\x82\x81", 0, 0, "Shadow Gambit"},   // 影詰め
    {"\xe3\x81\xb6\xe3\x81\xa3\xe3\x81\x9f\xe6\x96\xac\xe3\x82\x8a", 0, 0, "Chop"},   // ぶった斬り
    {"\xe7\x87\x95\xe8\xbf\x94\xe3\x81\x97", 0, 0, "Grounder"},   // 燕返し
    {"\xe8\x99\x8e\xe5\x88\x87\xe3\x82\x8a", 0, 0, "Tiger Slash"},   // 虎切り
    {"\xe9\x8e\xa7\xe9\x80\x9a\xe3\x81\x97", 0, 0, "Rend Armor"},   // 鎧通し
    {"\xe7\xa7\x98\xe5\x89\xa3", 0, 0, "Finesse Blade"},   // 秘剣
    {"\xe3\x82\xaf\xe3\x83\xad\xe3\x82\xb9\xe3\x83\xaf\xe3\x82\xa4\xe3\x82\xba", 0, 0, "Crosswise Cut"},   // クロスワイズ
    {"\xe3\x83\x87\xe3\x82\xb9\xe3\x83\x88\xe3\x83\xac\xe3\x83\x83\xe3\x83\x84\xe3\x82\xa1", 0, 0, "Destreza"},   // デストレッツァ
    {"\xe7\x83\x88\xe7\x82\x8e\xe3\x81\xae\xe4\xb8\x80\xe6\x92\x83", 0, 1, "Blaze Blow"},   // 烈炎の一撃
    {"\xe7\x96\xbe\xe9\xa2\xa8\xe3\x81\xae\xe4\xb8\x80\xe6\x92\x83", 0, 1, "Gale Blow"},   // 疾風の一撃
    {"\xe5\xbf\x85\xe9\x96\x83\xe3\x81\xae\xe4\xb8\x80\xe6\x92\x83", 0, 1, "Flash Blow"},   // 必閃の一撃
    {"\xe6\xb3\xa2\xe7\xb4\x8b\xe6\x96\xac\xe3\x82\x8a", 0, 1, "Ripple Slash"},   // 波紋斬り
    {"\xe6\xa5\xb5\xe4\xb8\x80\xe9\x96\x83", 0, 1, "Vicious Flash"},   // 極一閃
    {"\xe9\xad\x94\xe5\x88\x83", 0, 1, "Hexblade"},   // 魔刃
    {"\xe3\x83\x9f\xe3\x82\xb9\xe3\x83\x88\xe3\x83\xaa\xe3\x83\xbc\xe3\x83\x91\xe3\x83\xbc", 0, 1, "Mist Reaper"},   // ミストリーパー
    {"\xe7\xa9\xba\xe5\x89\xb2\xe3\x82\x8a", 0, 1, "Skysplit"},   // 空割り
    {"\xe9\xa2\xa8\xe8\x96\x99\xe3\x81\x8e", 0, 1, "Windsweep"},   // 風薙ぎ
    {"\xe5\x8f\x8c\xe5\x88\x83", 0, 1, "Twin Blades"},   // 双刃
    {"\xe9\x99\xbd\xe7\x82\x8e", 0, 1, "Heat Haze"},   // 陽炎
    {"\xe5\xa4\xa7\xe5\x89\x9b\xe6\x92\x83", 0, 1, "Furious Strike"},   // 大剛撃
    {"\xe4\xb8\x80\xe5\x88\x80\xe4\xb8\xa1\xe6\x96\xad", 0, 1, "Single Sunder"},   // 一刀両断
    {"\xe5\xa4\xa7\xe9\xad\x94\xe5\x88\x83", 0, 1, "Greater Hexblade"},   // 大魔刃
    {"\xe8\xb8\x8f\xe3\x81\xbf\xe8\xbe\xbc\xe3\x81\xbf\xe7\x83\x88\xe9\xa2\xa8", 0, 1, "Lunging Gale"},   // 踏み込み烈風
    {"\xe3\x83\x80\xe3\x83\xbc\xe3\x82\xaf\xe3\x83\xac\xe3\x82\xa4\xe3\x82\xba", 0, 1, "Dark Ray"},   // ダークレイズ
    {"\xe3\x83\x96\xe3\x83\xac\xe3\x83\xbc\xe3\x83\x89\xe3\x82\xb9\xe3\x83\xa9\xe3\x83\xa0", 0, 1, "Blade Slam"},   // ブレードスラム
    {"\xe5\x91\xbd\xe9\x81\x8b\xe3\x81\xae\xe4\xb8\x80\xe6\x92\x83", 0, 1, "Fateful Strike"},   // 命運の一撃
    {"\xe6\x97\x8b\xe9\xa2\xa8\xe6\xa7\x8d", 1, 0, "Tempest Spear"},   // 旋風槍
    {"\xe7\x83\x88\xe9\xa2\xa8\xe6\xa7\x8d", 1, 0, "Gale Spear"},   // 烈風槍
    {"\xe6\xb5\x81\xe9\xa2\xa8\xe6\xa7\x8d", 1, 0, "Flowing Spear"},   // 流風槍
    {"\xe3\x82\xb9\xe3\x83\x86\xe3\x82\xa3\xe3\x83\xb3\xe3\x82\xac\xe3\x83\xbc", 1, 0, "Stinger"},   // スティンガー
    {"\xe9\x9b\x86\xe4\xb8\xad\xe6\x8a\x95\xe6\x93\xb2", 1, 0, "Focused Throw"},   // 集中投擲
    {"\xe5\xae\x88\xe8\xad\xb7\xe7\xaa\x81\xe6\xa7\x8d", 1, 0, "Defending Spear"},   // 守護突槍
    {"\xe9\x87\x91\xe5\x89\x9b\xe3\x81\xae\xe4\xb8\x80\xe6\x92\x83", 1, 0, "Armored Blow"},   // 金剛の一撃
    {"\xe8\xad\xb7\xe8\xba\xab\xe6\xa7\x8d", 1, 0, "Protective Spear"},   // 護身槍
    {"\xe7\xaa\x81\xe3\x81\x8d\xe6\x8a\xbc\xe3\x81\x97", 1, 0, "Jab"},   // 突き押し
    {"\xe6\x97\xa9\xe7\xaa\x81\xe3\x81\x8d", 1, 0, "Quick Thrust"},   // 早突き
    {"\xe5\xae\x88\xe8\xad\xb7\xe6\x97\x8b\xe9\xa2\xa8", 1, 1, "Protective Storm"},   // 守護旋風
    {"\xe5\xa4\xa7\xe4\xb8\x80\xe7\x95\xaa\xe6\xa7\x8d", 1, 1, "Vanguard Spear"},   // 大一番槍
    {"\xe4\xba\x8c\xe9\x80\xa3\xe6\x8a\x95\xe6\x93\xb2", 1, 1, "Double Throw"},   // 二連投擲
    {"\xe8\x81\x96\xe7\xaa\x81\xe6\xa7\x8d", 1, 1, "Holy Spear"},   // 聖突槍
    {"\xe6\xb0\xb7\xe6\xa7\x8d", 1, 1, "Frozen Spear"},   // 氷槍
    {"\xe6\xb5\x81\xe9\xba\x97\xe3\x81\xae\xe4\xb8\x80\xe6\x92\x83", 1, 1, "Graceful Blow"},   // 流麗の一撃
    {"\xe5\x85\x89\xe8\xbc\x9d\xe3\x81\xae\xe4\xb8\x80\xe6\x92\x83", 1, 1, "Brilliant Strike"},   // 光輝の一撃
    {"\xe3\x83\x8f\xe3\x83\xa0\xe3\x82\xb7\xe3\x83\xb3", 1, 1, "Khamsin"},   // ハムシン
    {"\xe5\xa4\xa7\xe6\x8a\x95\xe6\x93\xb2", 1, 1, "Yawning Throw"},   // 大投擲
    {"\xe8\x91\xac\xe9\xa8\x8e\xe3\x81\xae\xe9\x80\xa3\xe6\x92\x83", 1, 1, "Knightkneel"},   // 葬騎の連撃
    {"\xe9\xa2\xa8\xe5\x88\x87\xe3\x82\x8a\xe3\x81\xae\xe6\xb0\xb7\xe6\xa7\x8d", 1, 1, "Frozen-Spear Slice"},   // 風切りの氷槍
    {"\xe7\xbf\x94\xe9\x96\x83\xe6\xa7\x8d", 1, 1, "Flying Spear"},   // 翔閃槍
    {"\xe3\x82\xbd\xe3\x83\xbc\xe3\x83\x89\xe3\x83\x96\xe3\x83\xac\xe3\x82\xa4\xe3\x82\xaf", 1, 1, "Sword Breaker"},   // ソードブレイク
    {"\xe3\x83\x86\xe3\x83\xb3\xe3\x83\x9a\xe3\x82\xb9\xe3\x83\x88", 1, 1, "Raging Tempest"},   // テンペスト
    {"\xe8\xbb\xa2\xe6\x92\x83", 1, 1, "Pivot Strike"},   // 転撃
    {"\xe3\x82\xb9\xe3\x83\x91\xe3\x82\xa4\xe3\x82\xaf", 2, 0, "Spike"},   // スパイク
    {"\xe3\x82\xb9\xe3\x83\x9e\xe3\x83\x83\xe3\x82\xb7\xe3\x83\xa5", 2, 0, "Smash"},   // スマッシュ
    {"\xe3\x83\x8f\xe3\x83\xbc\xe3\x83\x95\xe3\x82\xb9\xe3\x83\x91\xe3\x82\xa4\xe3\x82\xaf", 2, 0, "Half Spike"},   // ハーフスパイク
    {"\xe6\x8a\x95\xe6\x92\x83", 2, 0, "Hurl"},   // 投撃
    {"\xe5\x85\x9c\xe5\x89\xb2\xe3\x82\x8a", 2, 0, "Helm Splitter"},   // 兜割り
    {"\xe3\x82\xbb\xe3\x83\xbc\xe3\x83\x95\xe3\x82\xa2\xe3\x82\xbf\xe3\x83\x83\xe3\x82\xaf", 2, 0, "Careful Attack"},   // セーフアタック
    {"\xe7\x84\xa1\xe6\x88\x91\xe5\xa4\xa2\xe4\xb8\xad", 2, 0, "Wild Abandon"},   // 無我夢中
    {"\xe8\xa6\x8b\xe6\xa5\xb5\xe3\x82\x81\xe3\x81\xae\xe4\xb8\x80\xe6\x92\x83", 2, 0, "Discerning Blow"},   // 見極めの一撃
    {"\xe3\x83\x80\xe3\x83\x96\xe3\x83\xab\xe3\x82\xa2\xe3\x82\xbf\xe3\x83\x83\xe3\x82\xaf", 2, 1, "Double Attack"},   // ダブルアタック
    {"\xe3\x83\xac\xe3\x82\xa4\xe3\x82\xb8\xe3\x82\xa2\xe3\x83\x83\xe3\x83\x97", 2, 0, "Enrage"},   // レイジアップ
    {"\xe6\x8a\x95\xe3\x81\x92\xe9\xad\x94\xe6\x96\xa7", 2, 0, "Magic Throw"},   // 投げ魔斧
    {"\xe3\x83\xa9\xe3\x82\xa4\xe3\x82\xaa\xe3\x83\x83\xe3\x83\x88", 2, 1, "Riot"},   // ライオット
    {"\xe6\x88\xa6\xe5\x88\x83\xe3\x81\xae\xe4\xb8\x80\xe6\x92\x83", 2, 1, "Battleblade Strike"},   // 戦刃の一撃
    {"\xe3\x82\xac\xe3\x83\xbc\xe3\x83\x89\xe3\x82\xb9\xe3\x83\x91\xe3\x82\xa4\xe3\x82\xaf", 2, 1, "Guard Spike"},   // ガードスパイク
    {"\xe6\xa7\x8d\xe5\xb4\xa9\xe3\x81\x97", 2, 1, "Spear Buster"},   // 槍崩し
    {"\xe5\xa4\xa7\xe7\x89\xa9\xe7\xa0\x95\xe3\x81\x8d", 2, 1, "Giant Breaker"},   // 大物砕き
    {"\xe9\xad\x94\xe9\xa2\xa8\xe9\x80\xa3\xe5\x88\x83", 2, 1, "Devilwind Flurry"},   // 魔風連刃
    {"\xe3\x82\xaf\xe3\x83\xa9\xe3\x83\x83\xe3\x82\xb7\xe3\x83\xa5", 2, 1, "Crash"},   // クラッシュ
    {"\xe9\x9b\xb7\xe6\x96\xa7", 2, 1, "Lightning Axe"},   // 雷斧
    {"\xe3\x83\x91\xe3\x83\xaf\xe3\x83\xbc\xe3\x82\xb9\xe3\x83\x91\xe3\x82\xa4\xe3\x82\xaf", 2, 1, "Power Spike"},   // パワースパイク
    {"\xe3\x82\xad\xe3\x83\xa9\xe3\x83\xbc\xe3\x82\xb9\xe3\x83\x91\xe3\x82\xa4\xe3\x82\xaf", 2, 1, "Killer Spike"},   // キラースパイク
    {"\xe5\x89\x9b\xe8\x85\x95\xe6\x8a\x95\xe6\x93\xb2", 2, 1, "Power Throw"},   // 剛腕投擲
    {"\xe3\x83\x80\xe3\x83\x96\xe3\x83\xab\xe3\x82\xa4\xe3\x83\xbc\xe3\x82\xb0\xe3\x83\xab", 2, 1, "Double Swing"},   // ダブルイーグル
    {"\xe6\x98\x8e\xe9\x8f\xa1\xe6\xad\xa2\xe6\xb0\xb4", 2, 1, "Focused Strike"},   // 明鏡止水
    {"\xe3\x83\x9e\xe3\x83\xbc\xe3\x82\xb8\xe3\x83\x96\xe3\x83\xac\xe3\x82\xa4\xe3\x82\xaf", 2, 1, "Magic Breaker"},   // マージブレイク
    {"\xe7\x9e\xac\xe6\x92\x83", 2, 1, "Instant Strike"},   // 瞬撃
    {"\xe4\xb8\x89\xe6\xae\xb5\xe3\x82\xb9\xe3\x83\x91\xe3\x82\xa4\xe3\x82\xaf", 2, 1, "Triple Spike"},   // 三段スパイク
    {"\xe9\x80\x86\xe8\xbb\xa2\xe4\xb9\xb1\xe8\x88\x9e", 2, 1, "Reflecting Dance"},   // 逆転乱舞
    {"\xe8\xa1\x80\xe9\xa2\xa8\xe9\x89\x84\xe7\x81\xab", 2, 1, "Bloodbath"},   // 血風鉄火
    {"\xe6\x9b\xb2\xe5\xb0\x84", 3, 0, "Curved Shot"},   // 曲射
    {"\xe6\x80\xa5\xe6\x89\x80\xe6\x92\x83\xe3\x81\xa1", 3, 0, "Vital Shot"},   // 急所撃ち
    {"\xe8\xad\xa6\xe6\x88\x92\xe5\xb0\x84\xe6\x92\x83", 3, 0, "Warning Shot"},   // 警戒射撃
    {"\xe5\x9b\xb2\xe3\x81\x84\xe3\x81\xae\xe7\x9f\xa2", 3, 0, "Encloser"},   // 囲いの矢
    {"\xe3\x82\xb9\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x97", 3, 0, "Snipe"},   // スナイプ
    {"\xe9\x89\x9b\xe3\x81\xae\xe7\x9f\xa2", 3, 0, "Lead Arrow"},   // 鉛の矢
    {"\xe5\xa5\x87\xe8\xa5\xb2\xe3\x81\xae\xe7\x9f\xa2", 3, 0, "Surprise Shot"},   // 奇襲の矢
    {"\xe9\x9b\xa2\xe8\x84\xb1\xe5\xb0\x84\xe6\x92\x83", 3, 0, "Breakaway Shot"},   // 離脱射撃
    {"\xe8\x84\x9a\xe5\xb0\x84\xe3\x81\xa1", 3, 0, "Leg Shot"},   // 脚射ち
    {"\xe5\x85\xa8\xe5\x8a\x9b\xe4\xb8\x80\xe5\xb0\x84", 3, 1, "Mighty Shot"},   // 全力一射
    {"\xe5\xbd\xb1\xe7\x9c\xa9\xe3\x81\xbf\xe3\x81\xae\xe7\x9f\xa2", 3, 1, "Shadow Arrow"},   // 影眩みの矢
    {"\xe8\x9e\xba\xe6\x97\x8b\xe5\xb0\x84\xe3\x81\xa1", 3, 1, "Spiral Shot"},   // 螺旋射ち
    {"\xe3\x83\x8f\xe3\x82\xa4\xe3\x83\x89\xe3\x82\xb7\xe3\x83\xa7\xe3\x83\x83\xe3\x83\x88", 3, 1, "Sneaky Shot"},   // ハイドショット
    {"\xe3\x83\x96\xe3\x83\xac\xe3\x82\xa4\xe3\x82\xaf\xe3\x82\xa2\xe3\x83\xad\xe3\x83\xbc", 3, 1, "Arrowcrack"},   // ブレイクアロー
    {"\xe9\xad\x94\xe6\xb3\x95\xe3\x81\xae\xe7\x9f\xa2", 3, 1, "Magic Arrow"},   // 魔法の矢
    {"\xe6\xb5\x81\xe9\xba\x97\xe5\x8f\x8c\xe5\xb0\x84", 3, 1, "Twin-Shot Flow"},   // 流麗双射
    {"\xe5\xa4\xa7\xe5\xbc\xb7\xe5\xbc\x93", 3, 1, "Leaden Draw"},   // 大強弓
    {"\xe7\xb2\xbe\xe9\x9c\x8a\xe5\xbc\x93", 3, 1, "Spirit Bow"},   // 精霊弓
    {"\xe5\xbc\x93\xe6\xae\xba\xe3\x81\x97\xe3\x81\xae\xe7\x9f\xa2", 3, 1, "Bowbreaker Arrow"},   // 弓殺しの矢
    {"\xe4\xb9\xb1\xe5\xb0\x84", 3, 1, "Haphazard"},   // 乱射
    {"\xe5\x87\xaa\xe5\x91\xbc\xe3\x81\xb3", 3, 1, "Calm Call"},   // 凪呼び
    {"\xe5\xb0\x81\xe9\xad\x94\xe3\x81\xae\xe7\x9f\xa2", 3, 1, "Ward Arrow"},   // 封魔の矢
    {"\xe8\xb1\xaa\xe6\x8b\xb3\xe4\xb8\x80\xe6\x92\x83", 4, 0, "Mighty Fist"},   // 豪拳一撃
    {"\xe6\xb4\xbb\xe6\xae\xba\xe4\xb8\x80\xe6\x92\x83", 4, 0, "Deal Death"},   // 活殺一撃
    {"\xe7\x94\xa8\xe5\xbf\x83\xe4\xb8\x80\xe6\x92\x83", 4, 0, "Cautious Blow"},   // 用心一撃
    {"\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe3\x83\x96\xe3\x83\xad\xe3\x83\xbc", 4, 0, "Battle Blow"},   // バトルブロー
    {"\xe3\x83\x95\xe3\x82\xa7\xe3\x82\xa4\xe3\x83\xb3\xe3\x83\x88", 4, 0, "Feint"},   // フェイント
    {"\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\x9e\xe3\x83\xb3", 4, 0, "One-on-One"},   // タイマン
    {"\xe3\x83\x9e\xe3\x82\xb8\xe3\x83\x83\xe3\x82\xaf\xe3\x82\xab\xe3\x83\x83\xe3\x83\x88", 4, 0, "Curtail Magic"},   // マジックカット
    {"\xe3\x83\x90\xe3\x83\x83\xe3\x82\xaf\xe3\x83\x96\xe3\x83\xad\xe3\x83\xbc", 4, 0, "Fading Blow"},   // バックブロー
    {"\xe9\x8e\xa7\xe7\xa0\x95\xe6\x8b\xb3", 4, 0, "Crush Armor"},   // 鎧砕拳
    {"\xe3\x83\x93\xe3\x83\xbc\xe3\x83\x88\xe3\x82\xa2\xe3\x83\x83\xe3\x83\x97", 4, 0, "Beatdown"},   // ビートアップ
    {"\xe3\x83\x8e\xe3\x83\x83\xe3\x82\xaf\xe3\x82\xa2\xe3\x82\xa6\xe3\x83\x88", 4, 1, "Knockout"},   // ノックアウト
    {"\xe3\x83\x9e\xe3\x82\xb8\xe3\x83\x83\xe3\x82\xaf\xe3\x83\x96\xe3\x83\xad\xe3\x83\xbc", 4, 1, "Mystic Blow"},   // マジックブロー
    {"\xe5\x89\x83\xe5\x88\x80\xe9\x89\x84\xe6\x8b\xb3", 4, 1, "Razor Fist"},   // 剃刀鉄拳
    {"\xe7\xb2\xbe\xe9\x9c\x8a\xe6\x8b\xb3", 4, 1, "Spirit Fist"},   // 精霊拳
    {"\xe3\x82\xb8\xe3\x83\xa3\xe3\x83\x83\xe3\x82\xaf\xe3\x83\x92\xe3\x83\x83\xe3\x83\x88", 4, 1, "Jack Hit"},   // ジャックヒット
    {"\xe5\xbf\x83\xe7\x9c\xbc\xe3\x81\xae\xe4\xb8\x80\xe6\x92\x83", 4, 1, "Mind's-Eye Blow"},   // 心眼の一撃
    {"\xe3\x83\x90\xe3\x83\x83\xe3\x82\xaf\xe3\x82\xa2\xe3\x82\xb5\xe3\x83\xab\xe3\x83\x88", 4, 1, "Fading Assault"},   // バックアサルト
    {"\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe3\x83\xa9\xe3\x83\x83\xe3\x82\xb7\xe3\x83\xa5", 4, 1, "Battle Rush"},   // バトルラッシュ
    {"\xe3\x83\xaa\xe3\x83\x90\xe3\x82\xa4\xe3\x83\x90\xe3\x83\xab", 4, 1, "Revival"},   // リバイバル
    {"\xe3\x83\x91\xe3\x83\xaf\xe3\x83\xbc\xe3\x82\xb3\xe3\x83\xb3\xe3\x83\x9c", 4, 1, "Power Combo"},   // パワーコンボ
    {"\xe3\x83\x9e\xe3\x82\xb8\xe3\x83\x83\xe3\x82\xaf\xe3\x82\xb3\xe3\x83\xb3\xe3\x83\x9c", 4, 1, "Magic Combo"},   // マジックコンボ
    {"\xe6\x9a\x97\xe6\xae\xba\xe6\x8b\xb3", 4, 1, "Assassin's Fist"},   // 暗殺拳
    {"\xe7\xb2\xbe\xe9\xad\x82\xe4\xb8\x80\xe6\x92\x83", 4, 1, "Spirit Blow"},   // 精魂一撃
    {"\xe6\xb4\xbb\xe4\xba\xba\xe6\x8b\xb3", 4, 1, "Saving Fist"},   // 活人拳
    {"\xe3\x82\xab\xe3\x82\xa6\xe3\x83\xb3\xe3\x82\xbf\xe3\x83\xbc", 4, 1, "One-Two Punch"},   // カウンター
};
const ArtName kLendStats[] = {
    {"\xe6\x94\xbb\xe5\x8b\xa2\xe6\x8c\x87\xe6\x8f\xae", "Lend Strength"},   // 攻勢指揮
    {"\xe9\x98\xb2\xe8\xa1\x9b\xe6\x8c\x87\xe6\x8f\xae", "Lend Defense"},   // 防衛指揮
    {"\xe9\xad\x94\xe6\xb3\x95\xe6\x8c\x87\xe6\x8f\xae", "Lend Magic"},   // 魔法指揮
    {"\xe6\x94\xbb\xe9\x80\x9f\xe6\x8c\x87\xe6\x8f\xae", "Lend Speed"},   // 攻速指揮
    {"\xe6\x8a\x80\xe8\xa1\x93\xe6\x8c\x87\xe6\x8f\xae", "Lend Dexterity"},   // 技術指揮
    {"\xe5\x91\xbd\xe9\x81\x8b\xe6\x8c\x87\xe6\x8f\xae", "Lend Luck"},   // 命運指揮
};
const ArtName kSingleArts[] = {
    {"\xe5\x85\xa5\xe3\x82\x8c\xe6\x9b\xbf\xe3\x81\x88", "Swap"},   // 入れ替え
    {"\xe5\xbc\x95\xe3\x81\x8d\xe5\xaf\x84\xe3\x81\x9b", "Draw Back"},   // 引き寄せ
    {"\xe4\xbd\x93\xe5\xbd\x93\xe3\x81\x9f\xe3\x82\x8a", "Shove"},   // 体当たり
    {"\xe5\xae\x88\xe5\x82\x99\xe3\x81\xae\xe6\xa7\x8b\xe3\x81\x88", "Defense Stance"},   // 守備の構え
    {"\xe9\xad\x94\xe7\x9b\xbe\xe3\x81\xae\xe6\xa7\x8b\xe3\x81\x88", "Resist Stance"},   // 魔盾の構え
    {"\xe5\xbf\x9c\xe6\x80\xa5\xe6\x89\x8b\xe5\xbd\x93\xe3\x81\xae\xe6\xa7\x8b\xe3\x81\x88", "Patch-Up Stance"},   // 応急手当の構え
    {"\xe5\xae\x88\xe8\xad\xb7\xe9\xa8\x8e\xe5\xa3\xab\xe3\x81\xae\xe6\x95\x99\xe3\x81\x88", "Teach Guardian"},   // 守護騎士の教え
    {"\xe9\x8e\xa7\xe8\x91\xac\xe6\xb5\x81\xe3\x81\xae\xe6\x95\x99\xe3\x81\x88", "Teach Requiem"},   // 鎧葬流の教え
    {"\xe5\x8a\xa9\xe5\xa4\xaa\xe5\x88\x80\xe3\x81\xae\xe6\xa7\x8b\xe3\x81\x88", "Brave-Assist Stance"},   // 助太刀の構え
    {"\xe5\x85\x88\xe6\x89\x8b\xe5\xbf\x85\xe5\x8b\x9d\xe3\x81\xae\xe5\x8f\xb7\xe4\xbb\xa4", "Quick-Draw Order"},   // 先手必勝の号令
    {"\xe4\xb8\x80\xe7\x99\xba\xe5\x8b\x9d\xe8\xb2\xa0\xe3\x81\xae\xe6\x95\x99\xe3\x81\x88", "Teach One Chance"},   // 一発勝負の教え
    {"\xe7\xa0\xb4\xe6\x88\x92\xe5\x83\xa7\xe3\x81\xae\xe6\x95\x99\xe3\x81\x88", "Teach Monk Havoc"},   // 破戒僧の教え
    {"\xe5\xbc\xb7\xe8\xa1\x8c\xe7\xaa\x81\xe7\xa0\xb4\xe3\x81\xae\xe5\x8f\xb7\xe4\xbb\xa4", "Barging Order"},   // 強行突破の号令
    {"\xe5\x8f\x8d\xe6\x92\x83\xe3\x81\xae\xe5\x8f\xb7\xe4\xbb\xa4", "Counter Order"},   // 反撃の号令
    {"\xe7\x94\xa8\xe5\xbf\x83\xe6\xa3\x92\xe3\x81\xae\xe6\xa7\x8b\xe3\x81\x88", "Caretaker Stance"},   // 用心棒の構え
    {"\xe9\x9b\x86\xe4\xb8\xad\xe3\x81\xae\xe5\x8f\xb7\xe4\xbb\xa4", "Clarity Order"},   // 集中の号令
    {"\xe7\x8b\xa9\xe4\xba\xba\xe3\x81\xae\xe5\x8f\xb7\xe4\xbb\xa4", "Hunter's Order"},   // 狩人の号令
    {"\xe5\xbc\xb7\xe8\x80\x85\xe3\x81\xae\xe5\x8f\xb7\xe4\xbb\xa4", "Veteran's Order"},   // 強者の号令
    {"\xe5\xa4\xa7\xe6\x8a\x80\xe3\x81\xae\xe5\x8f\xb7\xe4\xbb\xa4", "Power-Arts Order"},   // 大技の号令
    {"\xe9\x9b\xb2\xe6\x89\x8b\xe3\x81\xae\xe6\x95\x99\xe3\x81\x88", "Teach Yun Shou"},   // 雲手の教え
    {"\xe6\x9a\xb4\xe8\x99\x90\xe3\x81\xae\xe5\x8f\xb7\xe4\xbb\xa4", "Tyranny Order"},   // 暴虐の号令
    {"\xe6\xb2\xbb\xe7\x99\x92\xe3\x81\xae\xe5\x8f\xb7\xe4\xbb\xa4", "Healing Order"},   // 治癒の号令
    {"\xe5\xae\x89\xe5\x85\xa8\xe7\xad\x96\xe3\x81\xae\xe5\x8f\xb7\xe4\xbb\xa4", "Safety-First Order"},   // 安全策の号令
    {"\xe7\x96\xbe\xe9\xa2\xa8\xe3\x81\xae\xe5\x8f\xb7\xe4\xbb\xa4", "Squall Order"},   // 疾風の号令
    {"\xe3\x81\xb6\xe3\x81\xa3\xe9\xa3\x9b\xe3\x81\xb0\xe3\x81\x97", "Propel"},   // ぶっ飛ばし
};
const char* const kFootArts[] = {"\xe5\x85\xa5\xe3\x82\x8c\xe6\x9b\xbf\xe3\x81\x88", "\xe5\xbc\x95\xe3\x81\x8d\xe5\xaf\x84\xe3\x81\x9b", "\xe4\xbd\x93\xe5\xbd\x93\xe3\x81\x9f\xe3\x82\x8a", "\xe5\xae\x88\xe5\x82\x99\xe3\x81\xae\xe6\xa7\x8b\xe3\x81\x88", "\xe9\xad\x94\xe7\x9b\xbe\xe3\x81\xae\xe6\xa7\x8b\xe3\x81\x88", "\xe3\x81\xb6\xe3\x81\xa3\xe9\xa3\x9b\xe3\x81\xb0\xe3\x81\x97"};   // 入れ替え 引き寄せ 体当たり 守備の構え 魔盾の構え ぶっ飛ばし
const char* const kLendLevels[] = {"", "\xef\xbc\x8b", "\xef\xbc\x8b\xef\xbc\x8b"};   // ＋ ＋＋
constexpr const char* kArtNewPrefix = "LID_\xe6\x88\xa6\xe6\x8a\x80_";            // LID_戦技_
constexpr const char* kArtEnemySuffix = "_\xe6\x95\xb5";                          // _敵
constexpr const char* kArtDuelPrefix = "PID_DB_";
constexpr const char* kArtListGeneric = "LID_\xe6\xb1\x8e\xe7\x94\xa8";           // LID_汎用
constexpr const char* kArtListNone = "LID_\xe7\x84\xa1\xe3\x81\x97";               // LID_無し
constexpr const char* kFieldForceArts = "\xe5\xbc\xb7\xe5\x88\xb6\xe6\x88\xa6\xe6\x8a\x80";     // 強制戦技
constexpr const char* kFieldExcludeArts = "\xe9\x99\xa4\xe5\xa4\x96\xe6\x88\xa6\xe6\x8a\x80";   // 除外戦技
constexpr const char* kArtFieldClass = "\xe5\x85\xb5\xe7\xa8\xae";                             // 兵種
constexpr const char* kArtFieldLevel = "\xe3\x83\xac\xe3\x83\x99\xe3\x83\xab";                 // レベル
constexpr const char* kArtFieldKind = "\xe6\x8a\x80\xe8\x83\xbd\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\x97";   // 技能タイプ
constexpr const char* kArtFieldRank = "\xe6\x8a\x80\xe8\x83\xbd\xe3\x83\xac\xe3\x83\x99\xe3\x83\xab";   // 技能レベル

// ---- combat arts: Person.bin, Growth.bin (randomizer/arts.py, step for step) --------------------------------------------------------
constexpr int kArtLow = 0, kArtHigh = 1;
constexpr size_t kArtSupportMax = 2;
const uint8_t kArtNewRanks[] = {3, 5, 7, 9};   // a new list: D, C, B, A for each weapon (randomizer/arts.py NEW_LIST_RANKS)
constexpr uint8_t kArtLowRankMax = 5;          // a new list's row at C or below wants a low art (shuffle)
constexpr uint64_t kArtSalt = 0x41525453ull;   // "ARTS"
constexpr size_t kArtsPerLine = 10;
// Smyrnos's boost tutorial (Dietrich's route; randomizer/arts.py TUTORIAL_*): its gift of magic echo shards (魔響石) covers the dearest
// art (owner, 2026-12-12: a unit holding only arts that cost more could not finish it)
constexpr const char* kTutorialScript = "Script/hub/Hub_000_DIT.bin";
constexpr const char* kTutorialItem = "\xe9\xad\x94\xe9\x9f\xbf\xe7\x9f\xb3";   // 魔響石
constexpr uint32_t kTutorialShards[2] = {40, 70};
const char* const kArtKindNames[] = {"Sword", "Lance", "Axe", "Bow", "Gauntlets"};

std::unordered_map<std::string, int> g_art_kinds;
// The plan (apply_person_arts -> edit_growth_arts, a late edit): the lists that may draw the on-foot arts, the pinned support units of
// each list, the characters that get a new list
std::unordered_map<std::string, bool> g_art_foot;
std::unordered_map<std::string, std::set<std::string>> g_art_pins;
std::vector<std::string> g_art_new;
bool g_art_known = false;
// With the duels: what each list's rows of its excluded arts teach, settled by Person.bin's edit (catalogue indices: vanilla -> now)
std::unordered_map<std::string, std::map<int, int>> g_art_fixed;

// An entry of the support pool (randomizer/arts.py POOL): a Lend chain (its three levels) or a single art
struct ArtSupport {
    std::vector<std::string> names;
    std::string english;
    bool chain = false, foot = false;
    std::string sid(size_t level = 0) const { return "SID_" + names[std::min(level, names.size() - 1)]; }
};
const std::vector<ArtSupport>& art_pool() {
    static const std::vector<ArtSupport> v = [] {
        std::vector<ArtSupport> out;
        for (const ArtName& n : kLendStats) {
            ArtSupport s;
            for (const char* x : kLendLevels) s.names.push_back(std::string(n.name) + x);
            s.english = n.english, s.chain = true;
            out.push_back(std::move(s));
        }
        for (const ArtName& n : kSingleArts) {
            ArtSupport s;
            s.names = {n.name}, s.english = n.english;
            s.foot = std::any_of(std::begin(kFootArts), std::end(kFootArts), [&](const char* f) { return s.names[0] == f; });
            out.push_back(std::move(s));
        }
        return out;
    }();
    return v;
}

// the catalogue's art a key (SID_x) names, or -1
int art_by_sid(const std::string& sid) {
    if (sid.compare(0, 4, "SID_") != 0) return -1;
    for (size_t i = 0; i < std::size(kArts); ++i)
        if (sid.size() == 4 + std::strlen(kArts[i].name) && sid.compare(4, std::string::npos, kArts[i].name) == 0)
            return static_cast<int>(i);
    return -1;
}
// a support art: (its pool entry, its Lend level, or 0), or entry -1
std::pair<int, size_t> art_support(const std::string& sid) {
    const std::vector<ArtSupport>& p = art_pool();
    for (size_t e = 0; e < p.size(); ++e)
        for (size_t lv = 0; lv < p[e].names.size(); ++lv)
            if (sid == "SID_" + p[e].names[lv]) return {static_cast<int>(e), lv};
    return {-1, 0};
}
bool is_art_row(const std::string& sid) { return art_by_sid(sid) >= 0 || art_support(sid).first >= 0; }
// randomizer/arts.py unit_key(): a Lend chain by its stat, any other art by itself
std::string art_unit_key(const std::string& sid) {
    const auto [e, lv] = art_support(sid);
    return e >= 0 && art_pool()[static_cast<size_t>(e)].chain ? art_pool()[static_cast<size_t>(e)].names[0] : sid;
}
std::string art_english(const std::string& sid) {
    const int a = art_by_sid(sid);
    if (a >= 0) return kArts[a].english;
    const auto [e, lv] = art_support(sid);
    if (e >= 0) {
        const ArtSupport& p = art_pool()[static_cast<size_t>(e)];
        return p.english + (p.chain ? std::string(lv, '+') : "");
    }
    return sid.empty() ? "-" : sid.substr(4);
}

size_t art_catalogue_size() { return std::size(kArts); }
void art_catalogue(size_t i, std::string* name, int* kind, std::string* english) {
    *name = kArts[i].name, *kind = kArts[i].kind, *english = kArts[i].english;
}

// the duels' arts (randomizer/duels.py avoid_arts), as catalogue indices: none unless randomize_duels is on
std::set<int> art_avoid() {
    std::set<int> out;
    if (g_set.duels && g_set.arts)
        for (const std::string& sid : duel_avoid_arts(g_set.seed)) out.insert(art_by_sid(sid));
    return out;
}

// randomizer/arts.py weapon_pool(): the catalogue's arts of a weapon and tier (-1: any), in order
std::vector<int> art_weapon_pool(int kind, int tier) {
    std::vector<int> out;
    for (size_t i = 0; i < std::size(kArts); ++i)
        if (kArts[i].kind == kind && (tier < 0 || kArts[i].tier == tier)) out.push_back(static_cast<int>(i));
    return out;
}

// randomizer/arts.py permutation(): list `name`'s shuffle of the pool of a weapon and tier (-1: any), Fisher-Yates from the last
std::vector<int> art_permutation(uint64_t seed, const std::string& name, int kind, int tier) {
    std::vector<int> out = art_weapon_pool(kind, tier);
    uint64_t s = seed ^ kArtSalt ^ fnv1a64_str(name + "|" + std::to_string(kind) + "|" + (tier < 0 ? "-" : std::to_string(tier)));
    for (size_t i = out.size(); i-- > 1;) std::swap(out[i], out[static_cast<size_t>(splitmix64(s) % (i + 1))]);
    return out;
}

// randomizer/arts.py weapon_art(): the art list `name`'s row of vanilla art `a` teaches now
int art_weapon_art(uint64_t seed, int mode, const std::string& name, int a) {
    const int tier = mode == 2 ? -1 : kArts[a].tier;
    const std::vector<int> pool = art_weapon_pool(kArts[a].kind, tier), out = art_permutation(seed, name, kArts[a].kind, tier);
    return out[static_cast<size_t>(std::find(pool.begin(), pool.end(), a) - pool.begin())];
}

// randomizer/arts.py _walk(): the next art of list `name`'s shuffle after vanilla art `a`'s image (around), in neither `avoid` nor `used`;
// none left: the weapon's catalogue order, any tier
int art_walk(uint64_t seed, int mode, const std::string& name, int a, const std::set<int>& avoid, const std::set<int>& used) {
    const int tier = mode == 2 ? -1 : kArts[a].tier;
    const std::vector<int> pool = art_weapon_pool(kArts[a].kind, tier), perm = art_permutation(seed, name, kArts[a].kind, tier);
    const size_t i = static_cast<size_t>(std::find(pool.begin(), pool.end(), a) - pool.begin());
    std::vector<int> cands;
    for (size_t k = 1; k < perm.size(); ++k) cands.push_back(perm[(i + k) % perm.size()]);
    for (int c : art_weapon_pool(kArts[a].kind, -1)) cands.push_back(c);
    return *std::find_if(cands.begin(), cands.end(), [&](int c) { return !avoid.count(c) && !used.count(c); });
}

// randomizer/arts.py excluded_art(): what list `name`'s row of excluded art `a` teaches, settled without the list: art_weapon_art's,
// unless in `avoid` or `taken` (the list's excluded arts settled before): then art_walk's
int art_excluded(uint64_t seed, int mode, const std::string& name, int a, const std::set<int>& avoid, const std::set<int>& taken) {
    const int x = art_weapon_art(seed, mode, name, a);
    return !avoid.count(x) && !taken.count(x) ? x : art_walk(seed, mode, name, a, avoid, taken);
}

// randomizer/arts.py weapon_arts(): what list `name`'s rows of its weapon arts `arts` (catalogue indices) teach now. fixed: the rows
// Person.bin's edit settled (art_excluded). Every other row: art_weapon_art's, unless in `avoid` or fixed: then art_walk's (not one the
// list teaches already), rows taken in the pool's order
std::map<int, int> art_weapon_arts(uint64_t seed, int mode, const std::string& name, const std::vector<int>& arts,
                                   const std::set<int>& avoid, const std::map<int, int>& fixed) {
    std::map<int, int> out;
    std::vector<std::pair<std::pair<int, int>, std::vector<int>>> groups;
    for (int a : arts) {
        const std::pair<int, int> key = {kArts[a].kind, mode == 2 ? -1 : kArts[a].tier};
        auto g = std::find_if(groups.begin(), groups.end(), [&](const auto& x) { return x.first == key; });
        if (g == groups.end()) groups.push_back({key, {a}});
        else if (std::find(g->second.begin(), g->second.end(), a) == g->second.end()) g->second.push_back(a);
    }
    for (auto& [key, group] : groups) {
        const std::vector<int> pool = art_weapon_pool(key.first, key.second), perm = art_permutation(seed, name, key.first, key.second);
        auto index = [&](int a) { return static_cast<size_t>(std::find(pool.begin(), pool.end(), a) - pool.begin()); };
        std::set<int> used;
        for (const auto& [from, to] : fixed) used.insert(to);
        std::sort(group.begin(), group.end(), [&](int x, int y) { return index(x) < index(y); });
        std::vector<int> rest;
        for (int a : group) {
            if (fixed.count(a)) out[a] = fixed.at(a);
            else rest.push_back(a);
        }
        for (int a : rest) {
            const int x = perm[index(a)];
            if (!avoid.count(x) && !used.count(x)) out[a] = x, used.insert(x);
        }
        for (int a : rest)
            if (!out.count(a)) used.insert(out[a] = art_walk(seed, mode, name, a, avoid, used));
    }
    return out;
}

struct ArtRow {
    uint8_t kind = 0, rank = 0;
    std::string sid;   // the vanilla art; "" for a new list's row
};

// randomizer/arts.py draw_list(): new arts for the art rows of list `name` ("" for a row that goes)
// avoid, fixed: the arts no row may teach and the rows Person.bin's edit settled (art_weapon_arts; a new list's rows skip `avoid`)
std::vector<std::string> draw_art_list(uint64_t seed, int mode, const std::string& name, const std::vector<ArtRow>& rows, bool foot,
                                       const std::set<std::string>& pins, const std::set<int>& avoid, const std::map<int, int>& fixed) {
    std::vector<std::string> out(rows.size());
    std::map<std::pair<int, int>, size_t> taken_new;
    std::vector<int> weapon;
    for (const ArtRow& r : rows)
        if (const int a = art_by_sid(r.sid); a >= 0) weapon.push_back(a);
    const std::map<int, int> images = art_weapon_arts(seed, mode, name, weapon, avoid, fixed);
    for (size_t i = 0; i < rows.size(); ++i) {
        if (rows[i].sid.empty()) {
            const int tier = mode == 2 ? -1 : (rows[i].rank <= kArtLowRankMax ? kArtLow : kArtHigh);
            std::vector<int> perm;
            for (int a : art_permutation(seed, name, rows[i].kind, tier))
                if (!avoid.count(a)) perm.push_back(a);
            out[i] = std::string("SID_") + kArts[perm[taken_new[{rows[i].kind, tier}]++]].name;
        } else if (const int a = art_by_sid(rows[i].sid); a >= 0) {
            out[i] = std::string("SID_") + kArts[images.at(a)].name;
        }
    }
    std::vector<std::pair<std::string, std::vector<size_t>>> units;
    for (size_t i = 0; i < rows.size(); ++i) {
        if (art_support(rows[i].sid).first < 0) continue;
        const std::string key = art_unit_key(rows[i].sid);
        auto u = std::find_if(units.begin(), units.end(), [&](const auto& x) { return x.first == key; });
        if (u == units.end()) units.push_back({key, {i}});
        else u->second.push_back(i);
    }
    if (units.size() > kArtSupportMax) units.resize(kArtSupportMax);
    const std::vector<ArtSupport>& pool = art_pool();
    std::set<int> taken;
    for (const auto& [key, idx] : units)
        if (pins.count(key)) taken.insert(art_support(rows[idx[0]].sid).first);
    uint64_t s = seed ^ kArtSalt ^ fnv1a64_str(name);
    for (const auto& [key, idx] : units) {
        if (pins.count(key)) {
            for (size_t i : idx) out[i] = rows[i].sid;
            continue;
        }
        std::vector<int> cands;
        for (size_t e = 0; e < pool.size(); ++e)
            if (!taken.count(static_cast<int>(e)) && (foot || !pool[e].foot)) cands.push_back(static_cast<int>(e));
        const ArtSupport& e = pool[static_cast<size_t>(cands[static_cast<size_t>(splitmix64(s) % cands.size())])];
        taken.insert(static_cast<int>(&e - pool.data()));
        if (e.chain) {
            for (size_t j = 0; j < idx.size(); ++j) {
                const auto [oe, lv] = art_support(rows[idx[j]].sid);
                out[idx[j]] = e.sid(pool[static_cast<size_t>(oe)].chain ? lv : j);
            }
        } else {
            out[idx[0]] = e.sid();
        }
    }
    return out;
}

// randomizer/arts.py draw_forced(): a record's forced arts drawn again; kinds: the weapon types its class can wield (one is drawn and
// every weapon art becomes of it), or empty (each keeps its type); never an art of `avoid` (the duels'). Returns the type drawn, or -1.
int draw_forced_arts(uint64_t seed, const std::string& pid, std::vector<std::string>& arts, const std::vector<size_t>& kinds,
                     const std::set<int>& avoid) {
    uint64_t s = seed ^ kArtSalt ^ fnv1a64_str("forced|" + pid);
    const int want = kinds.empty() ? -1 : static_cast<int>(kinds[static_cast<size_t>(splitmix64(s) % kinds.size())]);
    std::set<int> used;
    for (std::string& sid : arts) {
        const int a = art_by_sid(sid);
        if (a < 0) continue;
        const int kind = want < 0 ? kArts[a].kind : want;
        std::vector<int> cands;
        for (int c : art_weapon_pool(kind, kArts[a].tier))
            if (!used.count(c) && !avoid.count(c)) cands.push_back(c);
        if (cands.empty())
            for (int c : art_weapon_pool(kind, -1))
                if (!used.count(c) && !avoid.count(c)) cands.push_back(c);
        const int c = cands[static_cast<size_t>(splitmix64(s) % cands.size())];
        used.insert(c);
        sid = std::string("SID_") + kArts[c].name;
    }
    return want;
}

std::string art_mode_name(int mode) { return mode == 2 ? "full" : "shuffle"; }

// randomizer/arts.py new_list_idents(): spells.py's 41 (and Kumos's slot while the second Eshmel is in), who have no art row either
std::vector<std::string> art_new_idents(bool kasumi) { return spell_new_idents(kasumi); }

// randomizer/arts.py apply_person(): the new lists named on their characters' records, forced and excluded arts drawn again; the plan
// for Growth.bin, and the bosses' weapon types for the classes' maps (g_art_kinds)
std::vector<uint8_t> apply_person_arts(const std::vector<uint8_t>& d, uint64_t seed, int mode, bool kasumi, bool* changed) {
    *changed = false;
    g_art_kinds.clear(), g_art_foot.clear(), g_art_pins.clear(), g_art_new.clear(), g_art_fixed.clear();
    Bin b;
    PersonTable t;
    std::string why;
    uint32_t f_class = 0, f_lists = 0, f_force = 0, f_excl = 0;
    if (!b.open(d.data(), d.size()) || !find_person(b, &t, &why) || !find_field(b, t, kArtFieldClass, 16, &f_class) ||
        !find_field(b, t, kTableLearn, 16, &f_lists) || !find_field(b, t, kFieldForceArts, 16, &f_force) ||
        !find_field(b, t, kFieldExcludeArts, 16, &f_excl)) {
        NXLOG_W(kTag, "randomizer: Person.bin: no combat art fields: the arts are left as they are");
        return d;
    }
    const bool classes = g_set.classes;
    const std::set<int> avoid = art_avoid();
    const std::vector<std::string> drawn = class_idents(kasumi);
    std::set<std::string> keys(drawn.begin(), drawn.end());
    for (const std::string& k : boss_keys()) keys.insert(k);   // randomizer/arts.py reclassed(): the classes' characters and bosses
    std::unordered_map<std::string, std::vector<uint64_t>> recs;
    std::unordered_map<std::string, uint64_t> base;
    std::vector<std::pair<std::string, std::vector<std::string>>> owners;   // list -> its characters, in first-named order
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t rec = t.rec(i);
        const char* id = b.string(rec + t.f_ident);
        if (!id || !*id) continue;
        const std::string ident = id;
        recs[ident].push_back(rec);
        if (!base.count(ident) && b.is_ptr(rec + t.f_aid) && !b.is_ptr(rec + t.f_reuse)) base[ident] = rec;
        for (const std::string& x : str_array(b, rec + f_lists)) {
            if (x.empty() || x == kArtListGeneric || x == kArtListNone) continue;
            auto o = std::find_if(owners.begin(), owners.end(), [&](const auto& y) { return y.first == x; });
            if (o == owners.end()) owners.push_back({x, {ident}});
            else if (std::find(o->second.begin(), o->second.end(), ident) == o->second.end()) o->second.push_back(ident);
        }
    }
    auto foot_of = [&](const std::string& ident) {
        const auto r = recs.find(ident);
        if (r == recs.end()) return false;
        const uint64_t first = base.count(ident) ? base[ident] : r->second.front();
        std::vector<std::string> line;
        if (classes && std::find(drawn.begin(), drawn.end(), ident) != drawn.end()) {
            std::vector<size_t> boons, banes;
            if (!stats_class_line(seed, ident, b.u8(first + t.f_gender) == 2, &line, &boons, &banes)) return false;
        } else {
            for (uint64_t rec : r->second) {
                const std::string k = b.string(rec + f_class) ? b.string(rec + f_class) : "";
                const int tier = job_tier(k);
                if (tier >= 1 && tier <= 5 && std::find(line.begin(), line.end(), k) == line.end()) line.push_back(k);
            }
        }
        return !line.empty() && std::none_of(line.begin(), line.end(), [](const std::string& k) { return class_mounted(k); });
    };
    std::unordered_map<std::string, bool> feet;
    for (const auto& [name, who] : owners) {
        bool foot = true;
        for (const std::string& i : who) {
            if (!feet.count(i)) feet[i] = foot_of(i);
            if (!feet[i]) {
                foot = false;
                break;
            }
        }
        g_art_foot[name] = foot;
    }
    for (const std::string& i : art_new_idents(kasumi))
        if (recs.count(i)) g_art_new.push_back(i);
    std::vector<std::pair<uint64_t, std::vector<std::string>>> arrays;
    std::vector<std::string> forced_lines;
    size_t named = 0, n_forced = 0, n_kind = 0, n_excl = 0;
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t rec = t.rec(i);
        const std::string pid = b.string(rec + 8) ? b.string(rec + 8) : "";
        const std::string ident = b.string(rec + t.f_ident) ? b.string(rec + t.f_ident) : "";
        const std::vector<std::string> lists = str_array(b, rec + f_lists);
        const bool null_list = std::any_of(lists.begin(), lists.end(), [](const std::string& x) { return x.empty(); });
        if (!ident.empty() && std::find(g_art_new.begin(), g_art_new.end(), ident) != g_art_new.end() && !null_list &&
            std::find(lists.begin(), lists.end(), kArtNewPrefix + ident) == lists.end()) {
            std::vector<std::string> now = lists;
            now.push_back(kArtNewPrefix + ident);
            arrays.push_back({rec + f_lists, now});
            ++named;
        }
        std::vector<std::string> forced = str_array(b, rec + f_force);
        if (pid.compare(0, std::strlen(kArtDuelPrefix), kArtDuelPrefix) != 0 &&
            std::none_of(forced.begin(), forced.end(), [](const std::string& x) { return x.empty(); }) &&
            std::any_of(forced.begin(), forced.end(), [](const std::string& x) { return art_by_sid(x) >= 0; })) {
            std::vector<size_t> kinds;
            if (classes && keys.count(ident.empty() ? pid : ident)) kinds = record_wield_kinds(b, t, rec);
            const std::vector<std::string> before = forced;
            const int want = draw_forced_arts(seed, pid, forced, kinds, avoid);
            if (forced != before) arrays.push_back({rec + f_force, forced});
            ++n_forced;
            if (want >= 0) {
                ++n_kind;
                g_art_kinds[pid] = want;
            }
            std::string entry = pid + " " + (want >= 0 ? std::string(kArtKindNames[want]) + ": " : "");
            bool first = true;
            for (const std::string& x : forced)
                if (art_by_sid(x) >= 0) entry += (first ? "" : ", ") + art_english(x), first = false;
            forced_lines.push_back(entry);
        }
        const std::vector<std::string> excl = str_array(b, rec + f_excl);
        std::string own;
        for (const std::string& x : lists)
            if (!x.empty() && x != kArtListGeneric && x != kArtListNone) {
                own = x;
                break;
            }
        if (!own.empty() && std::none_of(excl.begin(), excl.end(), [](const std::string& x) { return x.empty(); }) &&
            std::any_of(excl.begin(), excl.end(), [](const std::string& x) { return is_art_row(x); })) {
            std::map<int, int>& fixed = g_art_fixed[own];
            std::vector<std::string> now;
            for (const std::string& x : excl) {
                std::string n = x;
                if (const int a = art_by_sid(x); a >= 0 && !avoid.empty()) {
                    if (!fixed.count(a)) {
                        std::set<int> taken;
                        for (const auto& [from, to] : fixed) taken.insert(to);
                        fixed[a] = art_excluded(seed, mode, own, a, avoid, taken);
                    }
                    n = std::string("SID_") + kArts[fixed[a]].name;
                } else if (a >= 0) {
                    n = std::string("SID_") + kArts[art_weapon_art(seed, mode, own, a)].name;
                }
                if (art_support(x).first >= 0) g_art_pins[own].insert(art_unit_key(x));
                if (std::find(now.begin(), now.end(), n) == now.end()) now.push_back(n);
            }
            if (now != excl) arrays.push_back({rec + f_excl, now});
            ++n_excl;
        }
    }
    Grow e(d.data(), d.size());
    write_arrays(e, b.data_size(), arrays);
    const std::vector<uint8_t> out = arrays.empty() ? d : e.build();
    g_art_known = true;
    NXLOG_I(kTag, "randomizer: arts: seed %" PRIu64 ", %s: forced arts on %zu records (%zu in a weapon type of their class)", seed,
            art_mode_name(mode).c_str(), n_forced, n_kind);
    for (size_t i = 0; i < forced_lines.size(); i += kArtsPerLine) {
        std::string line;
        for (size_t j = i; j < std::min(i + kArtsPerLine, forced_lines.size()); ++j) line += (j == i ? "" : "; ") + forced_lines[j];
        NXLOG_I(kTag, "randomizer: arts:   %s", line.c_str());
    }
    NXLOG_I(kTag,
            "randomizer: Person.bin: arts: a new list on %zu records, forced arts drawn on %zu, excluded on %zu "
            "(fnv1a64 %016" PRIx64 ")",
            named, n_forced, n_excl, fnv1a64(out));
    *changed = !arrays.empty();
    return out;
}

// randomizer/arts.py _list_line(): "LID_カイ: Sword D Haze Slice, C ... | Lance ... | Support Lend Magic, -"
std::string art_list_line(const std::string& name, const std::vector<ArtRow>& rows, const std::vector<std::string>& now) {
    std::string out;
    for (int kind = 0; kind < 5; ++kind) {
        std::string part;
        for (size_t i = 0; i < rows.size(); ++i) {
            const int a = art_by_sid(rows[i].sid);
            if (a >= 0 ? kArts[a].kind != kind : !(rows[i].sid.empty() && rows[i].kind == kind)) continue;
            part += (part.empty() ? "" : ", ") + spell_rank_name(rows[i].rank) + " " + art_english(now[i]);
        }
        if (!part.empty()) out += (out.empty() ? "" : " | ") + std::string(kArtKindNames[kind]) + " " + part;
    }
    std::string sup;
    for (size_t i = 0; i < rows.size(); ++i)
        if (art_support(rows[i].sid).first >= 0)
            sup += (sup.empty() ? "" : ", ") + (now[i].empty() ? std::string("-") : art_english(now[i]));
    if (!sup.empty()) out += (out.empty() ? "" : " | ") + std::string("Support ") + sup;
    return name + ": " + out;
}

// randomizer/arts.py apply_growth(): every list with an art row drawn again, the rows that go removed, the new lists added. A late edit
// of Growth.bin, after Person.bin (the plan)
void edit_growth_arts(const NxModFile* file, void*) {
    if (!g_art_known) {
        NXLOG_W(kTag, "randomizer: %s: Person.bin was not edited first: the arts are left as they are", file->path);
        return;
    }
    Bin b;
    GroupTable t;
    uint32_t f_level = 0, f_kind = 0, f_rank = 0, f_skill = 0;
    if (!b.open(file->data, file->size) || !find_any_table(b, kTableLearn, &t) || t.depth != 2 ||
        !find_field(b, t, kArtFieldLevel, 1, &f_level) || !find_field(b, t, kArtFieldKind, 1, &f_kind) ||
        !find_field(b, t, kArtFieldRank, 1, &f_rank) || !find_field(b, t, kTableSkill, 16, &f_skill)) {
        NXLOG_W(kTag, "randomizer: Growth.bin: no level-up skill table: the arts are left as they are");
        return;
    }
    const int mode = g_set.arts;
    const uint64_t seed = g_set.seed;
    auto foot_of = [&](const std::string& name) {
        const auto it = g_art_foot.find(name);
        if (it != g_art_foot.end()) return it->second;
        if (!ends_with_str(name, kArtEnemySuffix)) return false;
        const auto base = g_art_foot.find(name.substr(0, name.size() - std::strlen(kArtEnemySuffix)));
        return base != g_art_foot.end() && base->second;
    };
    static const std::set<std::string> no_pins;
    static const std::map<int, int> no_fixed;
    const std::set<int> avoid = art_avoid();
    Grow e(file->data, file->size);
    std::vector<std::string> lines;
    size_t lists = 0, n_arts = 0, changed = 0, removed = 0;
    for (uint32_t g = 0; g < t.count; ++g) {
        const GroupTable::Group& gr = t.groups[g];
        std::vector<uint64_t> recs, art_recs;
        std::vector<ArtRow> rows;
        for (uint32_t i = 0; gr.has_child && i < gr.n; ++i) {
            const uint64_t r = gr.child + uint64_t(t.rec_size) * i;
            recs.push_back(r);
            const std::string sk = b.string(r + f_skill) ? b.string(r + f_skill) : "";
            if (!is_art_row(sk)) continue;
            art_recs.push_back(r);
            rows.push_back({b.u8(r + f_kind), b.u8(r + f_rank), sk});
        }
        if (rows.empty()) continue;
        const auto pins = g_art_pins.find(gr.name);
        const auto fixed = g_art_fixed.find(gr.name);
        const std::vector<std::string> now = draw_art_list(seed, mode, gr.name, rows, foot_of(gr.name),
                                                           pins == g_art_pins.end() ? no_pins : pins->second, avoid,
                                                           fixed == g_art_fixed.end() ? no_fixed : fixed->second);
        ++lists;
        for (const std::string& x : now) n_arts += !x.empty();
        lines.push_back(art_list_line(gr.name, rows, now));
        std::set<uint64_t> drop;
        for (size_t i = 0; i < rows.size(); ++i) {
            if (now[i].empty()) drop.insert(art_recs[i]);
            else if (now[i] != rows[i].sid) e.set_ptr(art_recs[i] + f_skill, now[i]), ++changed;
        }
        if (drop.empty()) continue;
        std::vector<uint64_t> keep;
        for (uint64_t r : recs)
            if (!drop.count(r)) keep.push_back(r);
        std::vector<std::pair<uint64_t, uint64_t>> copies;
        std::vector<uint64_t> clears;
        for (size_t j = 0; j < keep.size(); ++j) {
            const uint64_t dst = recs[j], src = keep[j];
            if (dst == src) continue;
            std::memcpy(e.data().data() + dst + 0x20, file->data + kHeader + src + 0x20, t.rec_size - 0x20);
            for (uint32_t o = 0x20; o < t.rec_size; o += 8)
                if (b.is_ptr(src + o)) copies.push_back({dst + o, src + o});
                else if (b.is_ptr(dst + o)) clears.push_back(dst + o);
        }
        e.copy_ptrs(copies);
        for (uint64_t at : clears) e.clear_ptr(at);
        const uint64_t go = t.first + 0x30ull * g;
        e.set_u32(go + 0x10, (e.u32(go + 0x10) & 0xFFFF) | uint32_t(keep.size()) << 16);
        removed += drop.size();
    }
    std::vector<std::pair<std::string, std::vector<ArtRow>>> fresh;
    for (const std::string& ident : g_art_new) {
        const std::string name = kArtNewPrefix + ident;
        if (std::any_of(t.groups.begin(), t.groups.end(), [&](const GroupTable::Group& g) { return g.name == name; })) continue;
        std::vector<ArtRow> rows;
        for (uint8_t kind = 0; kind < 5; ++kind)
            for (uint8_t rank : kArtNewRanks) rows.push_back({kind, rank, ""});
        const std::vector<std::string> now = draw_art_list(seed, mode, name, rows, false, no_pins, avoid, no_fixed);
        lines.push_back(art_list_line(name, rows, now));
        for (size_t i = 0; i < rows.size(); ++i) rows[i].sid = now[i];
        fresh.push_back({name, rows});
    }
    if (!fresh.empty()) {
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
        e.set_u32(t.obj + 0x10, (b.u32(t.obj + 0x10) & 0xFFFF) | uint32_t(t.count + fresh.size()) << 16);
        e.insert(gend, std::vector<uint8_t>(0x30 * fresh.size(), 0));
        const uint64_t rec = t.rec_size;
        uint64_t k = e.data().size();
        size_t total = 0;
        for (const auto& nl : fresh) total += nl.second.size();
        e.insert(k, std::vector<uint8_t>(rec * total, 0));
        for (size_t j = 0; j < fresh.size(); ++j) {
            const std::string& name = fresh[j].first;
            const std::vector<ArtRow>& rows = fresh[j].second;
            const uint64_t go = gend + 0x30 * j;
            ++row;
            e.set_ptr(go + 8, name);
            e.set_u32(go + 0x10, uint32_t(t.count + j) | uint32_t(rows.size()) << 16);
            e.set_u32(go + 0x14, row << 16);
            e.set_ptr(go + 0x20, k);
            e.add_label(go, name);
            for (size_t i = 0; i < rows.size(); ++i) {
                std::memcpy(e.data().data() + k + 0x20, file->data + kHeader + tpl + 0x20, rec - 0x20);
                ++row;
                e.set_ptr(k + 8, name);
                e.set_u32(k + 0x10, 0x10000u | uint32_t(i));
                e.set_u32(k + 0x14, row << 16 | 1);
                e.data()[k + f_level] = 0;
                e.data()[k + f_kind] = rows[i].kind;
                e.data()[k + f_rank] = rows[i].rank;
                e.set_ptr(k + f_skill, rows[i].sid);
                k += rec;
            }
        }
    }
    const bool edited = changed || removed || !fresh.empty();
    const std::vector<uint8_t> out = edited ? e.build() : std::vector<uint8_t>(file->data, file->data + file->size);
    NXLOG_I(kTag, "randomizer: arts: seed %" PRIu64 ", %s: %zu lists drawn again (%zu arts, %zu support rows go), %zu new lists", seed,
            art_mode_name(mode).c_str(), lists, n_arts, removed, fresh.size());
    for (const std::string& l : lines) NXLOG_I(kTag, "randomizer: arts:   %s", l.c_str());
    NXLOG_I(kTag, "randomizer: Growth.bin: arts (fnv1a64 %016" PRIx64 ")", fnv1a64(out));
    if (edited) file->replace(file, out.data(), out.size());
}

// "/script/hub/hub_000_dit.bin.zst"
bool match_tutorial_script(const std::string& key) { return key == "/script/hub/hub_000_dit.bin.zst"; }

// randomizer/arts.py apply_tutorial(): Smyrnos's boost tutorial gives kTutorialShards[1] shards
void edit_tutorial_script(const NxModFile* file, void*) {
    const std::string path = std::string(kTutorialScript) + ".zst";
    const unsigned long long size = ZSTD_getFrameContentSize(file->data, static_cast<size_t>(file->size));
    if (size == ZSTD_CONTENTSIZE_ERROR || size == ZSTD_CONTENTSIZE_UNKNOWN || size > (64ull << 20)) {
        NXLOG_W(kTag, "randomizer: %s: not a zstd frame with its size: left as it is", path.c_str());
        return;
    }
    std::vector<uint8_t> d(static_cast<size_t>(size));
    const size_t got = ZSTD_decompress(d.data(), d.size(), file->data, static_cast<size_t>(file->size));
    if (ZSTD_isError(got) || got != size) {
        NXLOG_W(kTag, "randomizer: %s: does not decompress: left as it is", path.c_str());
        return;
    }
    size_t n = 0;
    const std::vector<uint8_t> out = asf_set_count(d, kTutorialItem, kTutorialShards[0], kTutorialShards[1], &n);
    if (!n) {
        NXLOG_I(kTag, "randomizer: %s: arts: no boost tutorial gift found, left as it is", path.c_str());
        return;
    }
    NXLOG_I(kTag, "randomizer: %s: arts: the boost tutorial gives %u magic echo shards (was %u) (fnv1a64 %016" PRIx64 ")", path.c_str(),
            kTutorialShards[1], kTutorialShards[0], fnv1a64(out));
    std::vector<uint8_t> comp(ZSTD_compressBound(out.size()));
    const size_t csize = ZSTD_compress(comp.data(), comp.size(), out.data(), out.size(), 3);
    if (ZSTD_isError(csize)) {
        NXLOG_W(kTag, "randomizer: %s: does not compress again: left as it is", path.c_str());
        return;
    }
    file->replace(file, comp.data(), csize);
}

// randomize_arts: off, shuffle (within each tier) or full (any art of the row's weapon)
int art_mode() {
    const std::string v = lower_nospace(config_get_str("fefw", "randomize_arts", "off"));
    if (v == "shuffle") return 1;
    if (v == "full") return 2;
    if (!(v.empty() || v == "off" || v == "false" || v == "0" || v == "no"))
        NXLOG_W(kTag, "randomizer: randomize_arts = \"%s\" is not off, shuffle or full: off", v.c_str());
    return 0;
}

}  // namespace nxrt::games::ObeliskChamber::randomizer
