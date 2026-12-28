// >> personal skills ([rand] randomize_personal, randomize_personal_fit): everyone draws a kit, or a master or thermae skill <<
// >> a kit is a character's personal skill and its level 20 and 35 skills; Eshmel keeps Light of Salvation and draws one extra <<
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

// >> everything that can be drawn; the English name on each line is the personal skill's <<
struct PersonalItem {
    const char* owner;   // nullptr -> a master or thermae skill
    const char* name;
    std::vector<const char*> personal;
    std::vector<std::pair<int, const char*>> follow;   // the later skills, by level
    std::vector<std::vector<const char*>> conditions;   // what the class line must be able to do, as alternatives
};
const PersonalItem kPersonalItems[] = {
    {"Kai", "Brio", {"SID_\xe6\xb4\xbb\xe7\x99\xba"}, {}, {}},   // SID_活発
    {"Tia", "Tactician's Wit", {"SID_\xe8\xbb\x8d\xe5\xb8\xab\xe3\x81\xae\xe6\x89\x8d"}, {{20, "SID_\xe8\xbb\x8d\xe5\xb8\xab\xe3\x81\xae\xe7\x82\xaf\xe7\x9c\xbc"}, {35, "SID_\xe8\xbb\x8d\xe5\xb8\xab\xe3\x81\xae\xe7\x82\xaf\xe7\x9c\xbc\xef\xbc\x8b"}}, {{"SID_\xe6\x88\xa6\xe6\x8a\x80[\xe8\xa3\x9c]"}}},   // SID_軍師の才, then SID_軍師の炯眼 [Tactician's Insight] and its ＋
    {"Pet", "Steady Aim", {"SID_\xe7\x8b\x99\xe3\x81\x84\xe6\x92\x83\xe3\x81\xa1"}, {{20, "SID_\xe8\xaa\xa4\xe5\xb7\xae\xe4\xbf\xae\xe6\xad\xa3"}, {35, "SID_\xe8\xaa\xa4\xe5\xb7\xae\xe4\xbf\xae\xe6\xad\xa3\xef\xbc\x8b"}}, {{"SID_\xe5\xbc\x93", "SID_\xe6\x88\xa6\xe6\x8a\x80[\xe6\x94\xbb]"}}},   // SID_狙い撃ち, then SID_誤差修正 [Correct for Drift] and its ＋
    {"Hur", "Patch Up", {"SID_\xe5\xbf\x9c\xe6\x80\xa5\xe6\x89\x8b\xe5\xbd\x93"}, {{20, "SID_\xe7\x84\xa1\xe4\xba\x8b\xe3\x81\xae\xe7\xa5\x88\xe3\x82\x8a"}, {35, "SID_\xe7\x84\xa1\xe4\xba\x8b\xe3\x81\xae\xe7\xa5\x88\xe3\x82\x8a\xef\xbc\x8b"}}, {}},   // SID_応急手当, then SID_無事の祈り [Pray for Safety] and its ＋
    {"Bel", "Requiem Style", {"SID_\xe9\x8e\xa7\xe8\x91\xac\xe6\xb5\x81"}, {{35, "SID_\xe5\x85\x88\xe3\x81\xae\xe5\x85\x88"}}, {}},   // SID_鎧葬流, then SID_先の先 [Sen No Sen]
    {"Gat", "Brave Assist", {"SID_\xe5\x8a\xa9\xe5\xa4\xaa\xe5\x88\x80"}, {{20, "SID_\xe7\x89\x99\xe9\x96\x83"}, {35, "SID_\xe7\x89\x99\xe9\x96\x83\xef\xbc\x8b"}}, {}},   // SID_助太刀, then SID_牙閃 [Flashing Fang] and its ＋
    {"Max", "Blink of an Eye", {"SID_\xe7\x9e\xac\xe8\xbb\xa2"}, {{20, "SID_\xe7\x9e\xac\xe5\x88\x83"}, {35, "SID_\xe7\x9e\xac\xe5\x88\x83\xef\xbc\x8b"}}, {}},   // SID_瞬転, then SID_瞬刃 [Flickering Edge] and its ＋
    {"Gol", "Heavyweight Class", {"SID_\xe9\x87\x8d\xe9\x87\x8f\xe7\xb4\x9a\xe3\x81\xae\xe6\x88\xa6\xe5\xa3\xab"}, {{20, "SID_\xe6\x8a\x91\xe3\x81\x88\xe3\x81\xa4\xe3\x81\x91"}, {35, "SID_\xe6\x8a\x91\xe3\x81\x88\xe3\x81\xa4\xe3\x81\x91\xef\xbc\x8b"}}, {}},   // SID_重量級の戦士, then SID_抑えつけ [Pin Down] and its ＋

    {"Dan", "Stage Directions", {"SID_\xe6\x88\xa6\xe5\xa0\xb4\xe3\x81\xae\xe4\xbd\x9c\xe5\x8a\x87"}, {{20, "SID_\xe8\xbf\xbd\xe5\x8a\xa0\xe6\xbc\x94\xe5\x87\xba"}, {35, "SID_\xe8\xbf\xbd\xe5\x8a\xa0\xe6\xbc\x94\xe5\x87\xba\xef\xbc\x8b"}}, {}},   // SID_戦場の作劇, then SID_追加演出 [Dramatic Effect] and its ＋
    {"Dit", "Murderous Intent", {"SID_\xe6\xae\xba\xe6\x84\x8f"}, {}, {}},   // SID_殺意
    {"Fab", "Dark Calling", {"SID_\xe9\x97\x87\xe5\x91\xbc\xe3\x81\xb3"}, {{20, "SID_\xe9\x97\x87\xe3\x81\xae\xe7\xa7\x98\xe8\xa1\x93"}, {35, "SID_\xe9\x97\x87\xe3\x81\xae\xe7\xa7\x98\xe8\xa1\x93\xef\xbc\x8b"}}, {}},   // SID_闇呼び, then SID_闇の秘術 [Dark Secrets] and its ＋
    {"Esm", "Brawn", {"SID_\xe6\x80\xaa\xe5\x8a\x9b"}, {{20, "SID_\xe6\xa7\x8d\xe6\x8a\x95\xe3\x81\x92\xe3\x81\xae\xe9\x81\x94\xe4\xba\xba"}, {35, "SID_\xe6\xa7\x8d\xe6\x8a\x95\xe3\x81\x92\xe3\x81\xae\xe9\x81\x94\xe4\xba\xba\xef\xbc\x8b"}}, {}},   // SID_怪力, then SID_槍投げの達人 [Throwing Arm] and its ＋
    {"Mic", "Veteran's Mettle", {"SID_\xe6\xad\xb4\xe6\x88\xa6\xe3\x81\xae\xe5\xbc\xb7\xe8\x80\x85"}, {{20, "SID_\xe9\x89\x84\xe8\xa1\x80"}, {35, "SID_\xe9\x89\x84\xe8\xa1\x80\xef\xbc\x8b"}}, {}},   // SID_歴戦の強者, then SID_鉄血 [Redblade's Will] and its ＋
    {"Orh", "Solid and Sturdy", {"SID_\xe6\xa9\x9f\xe6\xa2\xb0\xe3\x81\xae\xe4\xbd\x93"}, {{20, "SID_\xe8\xaa\xbf\xe9\xad\x82\xef\xbc\x8b"}, {35, "SID_\xe6\xa9\x9f\xe6\xa7\x8b\xe5\x85\xb1\xe9\xb3\xb4"}}, {}},   // SID_機械の体, then SID_調魂＋ [Harmonic Soul], SID_機構共鳴 [Self-Repair]
    {"Die", "Caretaker", {"SID_\xe7\x94\xa8\xe5\xbf\x83\xe6\xa3\x92"}, {{20, "SID_\xe5\xae\xb9\xe8\xb5\xa6\xe7\x84\xa1\xe3\x81\x97"}, {35, "SID_\xe5\xae\xb9\xe8\xb5\xa6\xe7\x84\xa1\xe3\x81\x97\xef\xbc\x8b"}}, {}},   // SID_用心棒, then SID_容赦無し [No Mercy] and its ＋
    {"Lor", "Steadfast", {"SID_\xe5\xbf\x83\xe3\x81\xae\xe4\xbd\x99\xe8\xa3\x95"}, {{20, "SID_\xe7\xb5\xb6\xe5\xa5\xbd\xe8\xaa\xbf"}, {35, "SID_\xe7\xb5\xb6\xe5\xa5\xbd\xe8\xaa\xbf\xef\xbc\x8b"}}, {}},   // SID_心の余裕, then SID_絶好調 [Peak Form] and its ＋

    {"Set", "Ready for Battle", {"SID_\xe8\x87\xa8\xe6\x88\xa6\xe6\x85\x8b\xe5\x8b\xa2"}, {{20, "SID_\xe6\xad\xa3\xe7\xbe\xa9\xe3\x81\xae\xe5\x9f\xb7\xe8\xa1\x8c"}, {35, "SID_\xe6\xad\xa3\xe7\xbe\xa9\xe3\x81\xae\xe5\x9f\xb7\xe8\xa1\x8c\xef\xbc\x8b"}}, {}},   // SID_臨戦態勢, then SID_正義の執行 [Pass Judgment] and its ＋
    {"Nin", "Spirits' Voices", {"SID_\xe7\xb2\xbe\xe9\x9c\x8a\xe3\x81\xae\xe5\xa3\xb0"}, {{20, "SID_\xe7\xb2\xbe\xe9\x9c\x8a\xe3\x81\xae\xe5\xb0\x8e\xe3\x81\x8d"}, {35, "SID_\xe7\xb2\xbe\xe9\x9c\x8a\xe3\x81\xae\xe5\xb0\x8e\xe3\x81\x8d\xef\xbc\x8b"}}, {}},   // SID_精霊の声, then SID_精霊の導き [Spirits' Guidance] and its ＋
    {"Seo", "Royal Resolve", {"SID_\xe4\xb8\x8d\xe9\x80\x80\xe3\x81\xae\xe8\xa6\x9a\xe6\x82\x9f"}, {}, {}},   // SID_不退の覚悟
    {"Bon", "Sage Advice", {"SID_\xe5\x85\xa5\xe3\x82\x8c\xe7\x9f\xa5\xe6\x81\xb5"}, {{20, "SID_\xe8\xa3\x9c\xe8\xb6\xb3\xe8\xaa\xac\xe6\x98\x8e"}, {35, "SID_\xe8\xa3\x9c\xe8\xb6\xb3\xe8\xaa\xac\xe6\x98\x8e\xef\xbc\x8b"}}, {}},   // SID_入れ知恵, then SID_補足説明 [Additional Intel] and its ＋
    {"Tob", "Power Arts", {"SID_\xe5\xa4\xa7\xe6\x8a\x80"}, {{20, "SID_\xe6\x9c\xac\xe6\xb0\x97\xe3\x81\xae\xe4\xb8\x80\xe7\x99\xba"}, {35, "SID_\xe6\x9c\xac\xe6\xb0\x97\xe3\x81\xae\xe4\xb8\x80\xe7\x99\xba\xef\xbc\x8b"}}, {{"SID_\xe6\x88\xa6\xe6\x8a\x80[\xe6\x94\xbb]"}}},   // SID_大技, then SID_本気の一発 [All-Out Attack] and its ＋
    {"Lil", "Safety First", {"SID_\xe5\xae\x89\xe5\x85\xa8\xe7\xad\x96"}, {{20, "SID_\xe3\x81\xaa\xe3\x82\x93\xe3\x81\x8b\xe3\x81\x84\xe3\x81\x84\xe6\x84\x9f\xe3\x81\x98"}, {35, "SID_\xe3\x81\xaa\xe3\x82\x93\xe3\x81\x8b\xe3\x81\x84\xe3\x81\x84\xe6\x84\x9f\xe3\x81\x98\xef\xbc\x8b"}}, {}},   // SID_安全策, then SID_なんかいい感じ [Upper Hand] and its ＋
    {"Lys", "Racing Attack", {"SID_\xe7\x96\xbe\xe8\xb5\xb0\xe6\x94\xbb\xe6\x92\x83"}, {{20, "SID_\xe5\x8a\xa0\xe9\x80\x9f"}, {35, "SID_\xe5\x8a\xa0\xe9\x80\x9f\xef\xbc\x8b"}}, {}},   // SID_疾走攻撃, then SID_加速 [Accelerate] and its ＋
    {"Tal", "Swashbuckler's Luck", {"SID_\xe5\x86\x92\xe9\x99\xba\xe7\x8e\x8b\xe3\x81\xae\xe8\x8b\xb1\xe9\x81\x8b"}, {{20, "SID_\xe5\x8b\x9d\xe5\x88\xa9\xe3\x81\xae\xe9\xa2\xa8"}}, {}},   // SID_冒険王の英運, then SID_勝利の風 [Winds of Victory]

    {"Urs", "Management Skills", {"SID_\xe5\x95\x86\xe4\xbc\x9a\xe3\x81\xae\xe6\x94\xaf\xe9\x85\x8d\xe4\xba\xba"}, {{20, "SID_\xe5\xa5\xbd\xe6\xa9\x9f"}, {35, "SID_\xe5\xa5\xbd\xe6\xa9\x9f\xef\xbc\x8b"}}, {}},   // SID_商会の支配人, then SID_好機 [Seize the Chance] and its ＋
    {"Lou", "Falcon", {"SID_\xe3\x81\xaf\xe3\x82\x84\xe3\x81\xb6\xe3\x81\x95"}, {{20, "SID_\xe8\xa6\x8b\xe5\x88\x87\xe3\x82\x8a"}, {35, "SID_\xe8\xa6\x8b\xe5\x88\x87\xe3\x82\x8a\xef\xbc\x8b"}}, {}},   // SID_はやぶさ, then SID_見切り [Perception] and its ＋
    {"Sim", "Close Call", {"SID_\xe6\xad\xbb\xe3\x81\xab\xe3\x81\x9d\xe3\x81\xb3\xe3\x82\x8c"}, {{20, "SID_\xe6\x82\xaa\xe9\x81\x8b"}, {35, "SID_\xe6\x82\xaa\xe9\x81\x8b\xef\xbc\x8b"}}, {}},   // SID_死にそびれ, then SID_悪運 [Devil's Luck] and its ＋
    {"Fia", "Graceful Light", {"SID_\xe6\xb7\x91\xe5\x85\x89"}, {{20, "SID_\xe4\xbf\xa1\xe4\xbb\xb0\xe3\x81\xae\xe8\xb3\x9c\xe7\x89\xa9"}, {35, "SID_\xe4\xbf\xa1\xe4\xbb\xb0\xe3\x81\xae\xe8\xb3\x9c\xe7\x89\xa9\xef\xbc\x8b"}}, {{"SID_\xe5\x9b\x9e\xe5\xbe\xa9\xe9\xad\x94\xe6\xb3\x95"}}},   // SID_淑光, then SID_信仰の賜物 [Gift of Faith] and its ＋
    {"Led", "Blindside", {"SID_\xe9\x97\x87\xe8\xa8\x8e\xe3\x81\xa1"}, {}, {}},   // SID_闇討ち
    {"Buc", "Guardian's Duty", {"SID_\xe5\xae\x88\xe8\xad\xb7\xe9\xa8\x8e\xe5\xa3\xab\xe3\x81\xae\xe5\x8b\x99\xe3\x82\x81"}, {{20, "SID_\xe8\xbf\x94\xe7\xa4\xbc\xe3\x81\xae\xe4\xb8\x80\xe6\x92\x83"}, {35, "SID_\xe8\xbf\x94\xe7\xa4\xbc\xe3\x81\xae\xe4\xb8\x80\xe6\x92\x83\xef\xbc\x8b"}}, {}},   // SID_守護騎士の務め, then SID_返礼の一撃 [Retaliatory Blow] and its ＋
    {"Sci", "Goddess's Favor", {"SID_\xe5\xa5\xb3\xe7\xa5\x9e\xe3\x81\xae\xe6\x81\xa9\xe5\xaf\xb5"}, {{20, "SID_\xe9\xa2\xa8\xe4\xbb\xbb\xe3\x81\x9b"}, {35, "SID_\xe9\xa2\xa8\xe4\xbb\xbb\xe3\x81\x9b\xef\xbc\x8b"}}, {}},   // SID_女神の恩寵, then SID_風任せ [Wind's Caprice] and its ＋
    {"Oly", "Competitive Zeal", {"SID_\xe8\xb2\xa0\xe3\x81\x91\xe3\x81\x9a\xe5\xab\x8c\xe3\x81\x84"}, {{20, "SID_\xe6\x83\x85\xe5\x8b\x95\xe3\x81\xae\xe3\x83\xaa\xe3\x82\xb6\xe3\x82\xa4\xe3\x82\xa2"}, {35, "SID_\xe6\x83\x85\xe5\x8b\x95\xe3\x81\xae\xe3\x83\xaa\xe3\x82\xb6\xe3\x82\xa4\xe3\x82\xa2\xef\xbc\x8b"}}, {{"SID_\xe9\xad\x94\xe6\xb3\x95[\xe5\x85\xa8]"}}},   // SID_負けず嫌い, then SID_情動のリザイア [Ardent Nosferatu] and its ＋

    {"Moo", "Signs of Growth", {"SID_\xe6\x88\x90\xe9\x95\xb7\xe3\x81\xae\xe5\x85\x86\xe3\x81\x97"}, {{20, "SID_\xe5\xbc\xb7\xe6\x88\xa6\xe5\xa3\xab\xe3\x81\xae\xe8\xa1\x80"}, {35, "SID_\xe5\xbc\xb7\xe6\x88\xa6\xe5\xa3\xab\xe3\x81\xae\xe8\xa1\x80\xef\xbc\x8b"}}, {}},   // SID_成長の兆し, then SID_強戦士の血 [Warrior's Blood] and its ＋
    {"Anh", "Celestial Flow", {"SID_\xe6\xb5\x81\xe6\xb0\x97\xe5\x8a\x9f\xef\xbc\x91", "SID_\xe6\xb5\x81\xe6\xb0\x97\xe5\x8a\x9f\xef\xbc\x92", "SID_\xe6\xb5\x81\xe6\xb0\x97\xe5\x8a\x9f\xef\xbc\x93"}, {{20, "SID_\xe9\x80\xa3\xe8\xb2\xab\xe5\x86\x86\xe6\xbb\x91\xef\xbc\x8b"}, {35, "SID_\xe7\xb5\x8c\xe8\xb7\xaf\xe5\xa2\x97\xe7\xaf\x89"}}, {}},   // SID_流気功１ SID_流気功２ SID_流気功３, then SID_連貫円滑＋ [Continuum], SID_経路増築 [Meridian Expansion]
    {"Naz", "Quick Draw", {"SID_\xe5\x85\x88\xe6\x89\x8b\xe5\xbf\x85\xe5\x8b\x9d"}, {{20, "SID_\xe4\xbf\xba\xe3\x81\xaf\xe6\xad\xa2\xe3\x81\xbe\xe3\x82\x89\xe3\x81\xad\xe3\x81\x87"}, {35, "SID_\xe4\xbf\xba\xe3\x81\xaf\xe6\xad\xa2\xe3\x81\xbe\xe3\x82\x89\xe3\x81\xad\xe3\x81\x87\xef\xbc\x8b"}}, {}},   // SID_先手必勝, then SID_俺は止まらねぇ [Never Stop] and its ＋
    {"Sar", "Cooler Heads", {"SID_\xe5\xbc\x95\xe3\x81\x8d\xe7\x95\x99\xe3\x82\x81\xe5\xbd\xb9"}, {{20, "SID_\xe6\xb3\xa8\xe6\x84\x8f\xe5\x96\x9a\xe8\xb5\xb7"}, {35, "SID_\xe6\xb3\xa8\xe6\x84\x8f\xe5\x96\x9a\xe8\xb5\xb7\xef\xbc\x8b"}}, {}},   // SID_引き留め役, then SID_注意喚起 [Watchfulness] and its ＋
    {"Dai", "One Chance", {"SID_\xe4\xb8\x80\xe7\x99\xba\xe5\x8b\x9d\xe8\xb2\xa0"}, {{20, "SID_\xe5\x85\xa8\xe5\x8a\x9b"}, {35, "SID_\xe5\x85\xa8\xe5\x8a\x9b\xef\xbc\x8b"}}, {}},   // SID_一発勝負, then SID_全力 [Full Strength] and its ＋
    {"Hal", "Adaptability", {"SID_\xe9\xa0\x86\xe5\xbf\x9c"}, {{20, "SID_\xe8\xb6\xb3\xe6\xad\xa2\xe3\x82\x81"}, {35, "SID_\xe8\xb6\xb3\xe6\xad\xa2\xe3\x82\x81\xef\xbc\x8b"}}, {}},   // SID_順応, then SID_足止め [Halt Advance] and its ＋
    {"Kou", "Zhu Ming", {"SID_\xe6\x9c\xb1\xe3\x81\x8d\xe9\xad\x94\xe5\x8a\x9b"}, {}, {{"SID_\xe9\xad\x94\xe6\xb3\x95[\xe5\x85\xa8]"}}},   // SID_朱き魔力
    {"Tro", "Yun Shou", {"SID_\xe9\x9b\xb2\xe6\x89\x8b"}, {}, {{"SID_\xe6\xa0\xbc\xe9\x97\x98"}}},   // SID_雲手

    {"Mar", "Warrior's Eyes", {"SID_\xe6\x88\xa6\xe7\xa5\x9e\xe3\x81\xae\xe7\x9c\xbc"}, {}, {}},   // SID_戦神の眼
    {"Aur", "Blinking Star", {"SID_\xe7\xa5\x9e\xe7\xa7\x98\xe3\x81\xae\xe5\x8a\xa0\xe8\xad\xb7"}, {}, {}},   // SID_神秘の加護
    {"Guj", "Hot-Headed", {"SID_\xe6\xb0\x97\xe5\x88\x86\xe5\xb1\x8b"}, {{20, "SID_\xe6\xb0\x97\xe5\x88\x86\xe3\x81\xaf\xe4\xb8\x8a\xe3\x80\x85"}, {35, "SID_\xe6\xb0\x97\xe5\x88\x86\xe3\x81\xaf\xe4\xb8\x8a\xe3\x80\x85\xef\xbc\x8b"}}, {}},   // SID_気分屋, then SID_気分は上々 [Top Form] and its ＋
    {"Yan", "Monkly Havoc", {"SID_\xe7\xa0\xb4\xe6\x88\x92\xe5\x83\xa7"}, {{20, "SID_\xe6\xb4\xbb\xe5\x8a\x9b\xe7\xb5\x90\xe7\x95\x8c"}, {35, "SID_\xe6\xb4\xbb\xe5\x8a\x9b\xe7\xb5\x90\xe7\x95\x8c\xef\xbc\x8b"}}, {{"SID_\xe6\x92\x83\xe7\xa0\xb4\xe6\xb8\x88\xe3\x81\xbf"}}},   // SID_破戒僧, then SID_活力結界 [Robust Health] and its ＋
    {"Iio", "With My Steed", {"SID_\xe6\x84\x9b\xe9\xa6\xac\xe3\x81\xa8\xe3\x81\xae\xe9\x80\xa3\xe6\x90\xba"}, {{20, "SID_\xe9\xa8\x8e\xe4\xb9\x97\xe7\xaa\x81\xe6\x92\x83"}, {35, "SID_\xe9\xa8\x8e\xe4\xb9\x97\xe7\xaa\x81\xe6\x92\x83\xef\xbc\x8b"}}, {{"SID_\xe9\xa8\x8e\xe5\x85\xb5"}}},   // SID_愛馬との連携, then SID_騎乗突撃 [Mounted Push] and its ＋
    {"Pep", "Hunter's Snare", {"SID_\xe7\x8b\xa9\xe4\xba\xba\xe3\x81\xae\xe5\xbe\x85\xe3\x81\xa1\xe4\xbc\x8f\xe3\x81\x9b"}, {{20, "SID_\xe7\x8e\x8b\xe3\x81\xae\xe5\xa8\x81\xe5\x85\x89"}, {35, "SID_\xe7\x8e\x8b\xe3\x81\xae\xe5\xa8\x81\xe5\x85\x89\xef\xbc\x8b"}}, {}},   // SID_狩人の待ち伏せ, then SID_王の威光 [King's Majesty] and its ＋
    {"Noc", "Warrior's Clarity", {"SID_\xe9\x9b\x86\xe4\xb8\xad"}, {{20, "SID_\xe3\x82\xbe\xe3\x83\xbc\xe3\x83\xb3"}, {35, "SID_\xe3\x82\xbe\xe3\x83\xbc\xe3\x83\xb3\xef\xbc\x8b"}}, {}},   // SID_集中, then SID_ゾーン [Attuned] and its ＋
    {"Sop", "Healing Knowledge", {"SID_\xe6\xb2\xbb\xe7\x99\x92\xe3\x81\xae\xe5\xbf\x83\xe5\xbe\x97"}, {{20, "SID_\xe9\x81\xa0\xe9\x9a\x94\xe6\xb2\xbb\xe7\x99\x92"}, {35, "SID_\xe9\x81\xa0\xe9\x9a\x94\xe6\xb2\xbb\xe7\x99\x92\xef\xbc\x8b"}}, {{"SID_\xe5\x9b\x9e\xe5\xbe\xa9\xe9\xad\x94\xe6\xb3\x95"}}},   // SID_治癒の心得, then SID_遠隔治癒 [Distant Healing] and its ＋

    {"Cat", "Punishing Squall", {"SID_\xe7\x96\xbe\xe9\xa2\xa8"}, {{20, "SID_\xe9\xa2\xa8\xe3\x82\x92\xe5\x91\xb3\xe6\x96\xb9\xe3\x81\xab"}, {35, "SID_\xe9\xa2\xa8\xe3\x82\x92\xe5\x91\xb3\xe6\x96\xb9\xe3\x81\xab\xef\xbc\x8b"}}, {}},   // SID_疾風, then SID_風を味方に [Wind My Friend] and its ＋
    {"Ned", "Barge Through", {"SID_\xe5\xbc\xb7\xe8\xa1\x8c\xe7\xaa\x81\xe7\xa0\xb4"}, {{20, "SID_\xe7\x96\xbe\xe9\xa7\x86"}, {35, "SID_\xe7\x96\xbe\xe9\xa7\x86\xef\xbc\x8b"}}, {{"SID_\xe9\xa8\x8e\xe5\x85\xb5"}}},   // SID_強行突破, then SID_疾駆 [At a Gallop] and its ＋
    {"Zac", "Hatchet Man", {"SID_\xe6\x96\xa7\xe5\x8c\x85\xe4\xb8\x81"}, {{20, "SID_\xe5\x8d\x91\xe5\x8a\xa3"}, {35, "SID_\xe5\x8d\x91\xe5\x8a\xa3\xef\xbc\x8b"}}, {{"SID_\xe6\x96\xa7"}}},   // SID_斧包丁, then SID_卑劣 [Vulgar Conduct] and its ＋
    {"Maj", "Hellbent Axe", {"SID_\xe6\x9a\xb4\xe3\x82\x8c\xe6\x96\xa7"}, {{20, "SID_\xe6\x81\x90\xe3\x82\x8c\xe7\x9f\xa5\xe3\x82\x89\xe3\x81\x9a"}, {35, "SID_\xe6\x81\x90\xe3\x82\x8c\xe7\x9f\xa5\xe3\x82\x89\xe3\x81\x9a\xef\xbc\x8b"}}, {{"SID_\xe6\x96\xa7"}}},   // SID_暴れ斧, then SID_恐れ知らず [Fear Nothing] and its ＋
    {"Ven", "Wheeled Warrior", {"SID_\xe8\xbb\x8a\xe4\xb8\x8a\xe3\x81\xae\xe6\x88\xa6\xe9\x97\x98\xe8\xa1\x93"}, {{20, "SID_\xe6\x88\xa6\xe8\xbb\x8a\xe4\xb9\x97\xe3\x82\x8a"}, {35, "SID_\xe6\x88\xa6\xe8\xbb\x8a\xe4\xb9\x97\xe3\x82\x8a\xef\xbc\x8b"}}, {{"SID_\xe6\x88\xa6\xe8\xbb\x8a\xe5\x85\xb5\xe5\xb0\x82\xe7\x94\xa8"}}},   // SID_車上の戦闘術, then SID_戦車乗り [Chariot Stagger] and its ＋
    {"Ini", "Heavy-Bow User", {"SID_\xe5\xbc\xb7\xe5\xbc\x93\xe4\xbd\xbf\xe3\x81\x84"}, {{20, "SID_\xe3\x81\xb6\xe3\x81\xa1\xe6\x8a\x9c\xe3\x81\x8d"}, {35, "SID_\xe3\x81\xb6\xe3\x81\xa1\xe6\x8a\x9c\xe3\x81\x8d\xef\xbc\x8b"}}, {{"SID_\xe5\xbc\x93"}}},   // SID_強弓使い, then SID_ぶち抜き [Pierce] and its ＋
    {"Jas", "Expert Counter", {"SID_\xe7\x86\x9f\xe7\xb7\xb4\xe3\x81\xae\xe5\x8f\x8d\xe6\x92\x83\xe8\xa1\x93"}, {{20, "SID_\xe6\x80\x92\xe6\xb6\x9b\xe3\x81\xae\xe5\x8f\x8d\xe6\x92\x83"}, {35, "SID_\xe6\x80\x92\xe6\xb6\x9b\xe3\x81\xae\xe5\x8f\x8d\xe6\x92\x83\xef\xbc\x8b"}}, {}},   // SID_熟練の反撃術, then SID_怒涛の反撃 [Raging Counter] and its ＋
    {"Ale", "Silver Maiden", {"SID_\xe7\x99\xbd\xe9\x8a\x80\xe3\x81\xae\xe4\xb9\x99\xe5\xa5\xb3"}, {{20, "SID_\xe9\xa3\x9b\xe7\xbf\x94"}, {35, "SID_\xe9\xa3\x9b\xe7\xbf\x94\xef\xbc\x8b"}}, {}},   // SID_白銀の乙女, then SID_飛翔 [Soar] and its ＋

    {"Nuz", "Har Hali Wisdom", {"SID_\xe9\x83\xa8\xe6\x97\x8f\xe3\x81\xae\xe7\xa7\x98\xe6\x8a\x80"}, {{20, "SID_\xe7\xa7\x98\xe5\xa5\xa5"}, {35, "SID_\xe7\xa7\x98\xe5\xa5\xa5\xef\xbc\x8b"}}, {{"SID_\xe6\x9c\x89\xe5\x8a\xb9"}, {"SID_\xe7\x89\xb9\xe5\x8a\xb9"}}},   // SID_部族の秘技, then SID_秘奥 [Precision Strike] and its ＋
    {"Cen", "Sturdy Corundum", {"SID_\xe9\x8b\xbc\xe7\x8e\x89\xe3\x81\xae\xe5\xae\x88\xe8\xad\xb7"}, {}, {}},   // SID_鋼玉の守護
    {"Asw", "Princess of Arrows", {"SID_\xe5\xbc\x93\xe5\xa7\xab"}, {}, {{"SID_\xe5\xbc\x93"}}},   // SID_弓姫
    {"Nat", "Headlong Rush", {"SID_\xe7\x8c\xaa\xe7\xaa\x81\xe7\x8c\x9b\xe9\x80\xb2"}, {}, {}},   // SID_猪突猛進
    {"Hri", "Steady Hands", {"SID_\xe5\x86\xb7\xe9\x9d\x99\xe6\xb2\x88\xe7\x9d\x80"}, {}, {}},   // SID_冷静沈着
    {"Kir", "Tyranny", {"SID_\xe6\x9a\xb4\xe8\x99\x90"}, {{20, "SID_\xe5\xa8\x81\xe8\xbf\xab"}, {35, "SID_\xe5\xa8\x81\xe8\xbf\xab\xef\xbc\x8b"}}, {}},   // SID_暴虐, then SID_威迫 [Menace] and its ＋

    {"Ann", "Elephant Rush", {"SID_\xe6\x88\xa6\xe8\xb1\xa1\xe3\x81\xae\xe9\x80\xb2\xe6\x92\x83"}, {}, {{"SID_\xe6\x88\xa6\xe8\xb1\xa1\xe5\x85\xb5\xe5\xb0\x82\xe7\x94\xa8"}}},   // SID_戦象の進撃
    {"Gra", "Duke's Ambition", {"SID_\xe8\xa6\x87\xe6\xb0\x97"}, {}, {}},   // SID_覇気
    {"Kra", "Spirit of Silver", {"SID_\xe9\x8a\x80\xe3\x81\xae\xe7\xb2\xbe\xe7\xa5\x9e"}, {}, {}},   // SID_銀の精神
    {"Tah", "Python Technique", {"SID_\xe3\x83\x94\xe3\x83\xa5\xe3\x83\x88\xe3\x83\xbc\xe3\x83\xb3\xe3\x81\xae\xe6\xb5\x81\xe5\x84\x80"}, {}, {{"SID_\xe6\xa0\xbc\xe9\x97\x98", "SID_\xe6\x88\xa6\xe6\x8a\x80[\xe6\x94\xbb]"}}},   // SID_ピュトーンの流儀
    {"Cas", "Windstorm", {"SID_\xe6\x9a\xb4\xe9\xa2\xa8"}, {}, {}},   // SID_暴風
    {"Lon", "Qi Mastery", {"SID_\xe6\xb0\x97\xe3\x81\xae\xe7\x86\x9f\xe7\x9f\xa5"}, {}, {}},   // SID_気の熟知

    {nullptr, "Countershot", {"SID_\xe5\x8f\x8d\xe6\x92\x83\xe5\xb0\x84\xe6\x92\x83"}, {}, {{"SID_\xe5\xbc\x93"}}},   // SID_反撃射撃
    {nullptr, "Makeshift", {"SID_\xe6\xa5\xad\xe5\xb8\xab"}, {}, {{"SID_\xe6\x88\xa6\xe6\x8a\x80[\xe6\x94\xbb]"}}},   // SID_業師
    {nullptr, "Aegis", {"SID_\xe8\x81\x96\xe7\x9b\xbe"}, {}, {}},   // SID_聖盾
    {nullptr, "Pavise", {"SID_\xe5\xa4\xa7\xe7\x9b\xbe"}, {}, {}},   // SID_大盾
    {nullptr, "Dark Moon", {"SID_\xe6\x9a\x97\xe6\x9c\x88"}, {}, {}},   // SID_暗月
    {nullptr, "Dominate Magic", {"SID_\xe9\xad\x94\xe5\x8a\x9b\xe6\x8e\x8c\xe6\x8f\xa1"}, {}, {}},   // SID_魔力掌握
    {nullptr, "Fierce Shield", {"SID_\xe7\x8c\x9b\xe7\x9b\xbe"}, {}, {}},   // SID_猛盾

    {nullptr, "Absorption", {"SID_\xe5\x90\xb8\xe5\x8f\x8e\xe3\x81\xae\xe5\x8a\xb9\xe8\x83\xbd"}, {}, {{"SID_\xe9\xad\x94\xe6\xb3\x95[\xe5\x85\xa8]"}}},   // SID_吸収の効能
    {nullptr, "Arts Durability", {"SID_\xe6\x88\xa6\xe6\x8a\x80\xe5\xb0\x96\xe9\x8b\xad\xe3\x81\xae\xe5\x8a\xb9\xe8\x83\xbd"}, {}, {{"SID_\xe6\x88\xa6\xe6\x8a\x80[\xe6\x94\xbb]"}}},   // SID_戦技尖鋭の効能
    {nullptr, "Revitalize", {"SID_\xe8\xb6\x85\xe6\xb4\xbb\xe6\x80\xa7\xe3\x81\xae\xe5\x8a\xb9\xe8\x83\xbd"}, {}, {}},   // SID_超活性の効能
    {nullptr, "Heal Effect", {"SID_\xe5\x82\xb7\xe7\x99\x92\xe3\x81\xae\xe5\x8a\xb9\xe8\x83\xbd"}, {}, {}},   // SID_傷癒の効能
    {nullptr, "Calm", {"SID_\xe9\x9d\x99\xe5\xbf\x83\xe3\x81\xae\xe5\x8a\xb9\xe8\x83\xbd"}, {}, {{"SID_\xe9\xad\x94\xe6\xb3\x95[\xe5\x85\xa8]"}}},   // SID_静心の効能
    {nullptr, "Max Healing", {"SID_\xe5\xa4\xa7\xe6\xb2\xbb\xe7\x99\x92\xe3\x81\xae\xe5\x8a\xb9\xe8\x83\xbd"}, {}, {}},   // SID_大治癒の効能
    {nullptr, "Absorption+", {"SID_\xe5\x90\xb8\xe5\x8f\x8e\xe3\x81\xae\xe5\x8a\xb9\xe8\x83\xbd\xef\xbc\x8b"}, {}, {{"SID_\xe9\xad\x94\xe6\xb3\x95[\xe5\x85\xa8]"}}},   // SID_吸収の効能＋
    {nullptr, "Revitalize+", {"SID_\xe8\xb6\x85\xe6\xb4\xbb\xe6\x80\xa7\xe3\x81\xae\xe5\x8a\xb9\xe8\x83\xbd\xef\xbc\x8b"}, {}, {}},   // SID_超活性の効能＋
    {nullptr, "Heal Effect+", {"SID_\xe5\x82\xb7\xe7\x99\x92\xe3\x81\xae\xe5\x8a\xb9\xe8\x83\xbd\xef\xbc\x8b"}, {}, {}},   // SID_傷癒の効能＋
    {nullptr, "Calm+", {"SID_\xe9\x9d\x99\xe5\xbf\x83\xe3\x81\xae\xe5\x8a\xb9\xe8\x83\xbd\xef\xbc\x8b"}, {}, {{"SID_\xe9\xad\x94\xe6\xb3\x95[\xe5\x85\xa8]"}}},   // SID_静心の効能＋
};

const char* const kPersonalLords[] = {"Kai", "Dit", "Seo", "Led"};   // their skill starts at level 0; their Blaze Art skills stay
const char* const kForcedPersonal[] = {"SID_\xe6\x9a\xb4\xe9\xa2\xa8", "SID_\xe6\xb0\x97\xe3\x81\xae\xe7\x86\x9f\xe7\x9f\xa5",
                                       "SID_\xe5\x85\x84\xe5\xa6\xb9\xe3\x81\xae\xe9\x80\xa3\xe6\x90\xba",
                                       "SID_\xe5\xa6\xb9\xe5\x85\x84\xe3\x81\xae\xe9\x80\xa3\xe6\x90\xba"};   // SID_暴風 [Windstorm], SID_気の熟知 [Qi Mastery], SID_兄妹の連携 and SID_妹兄の連携 [Siblings in Step]
constexpr const char* kHeavyweight = "SID_\xe9\x87\x8d\xe9\x87\x8f\xe7\xb4\x9a\xe3\x81\xae\xe6\x88\xa6\xe5\xa3\xab";   // SID_重量級の戦士 [Heavyweight Class]
constexpr const char* kPersonalEshmel = "Ism";
constexpr const char* kPersonalPrefix = "LID_\xe5\x80\x8b\xe6\x80\xa7_";   // LID_個性_ [personality]
const char* const kGenericLists[] = {"LID_\xe6\xb1\x8e\xe7\x94\xa8", "LID_\xe7\x84\xa1\xe3\x81\x97"};   // LID_汎用 [generic], LID_無し [none]

constexpr uint64_t kPersonalSalt = 0x504552534F4Eull;   // "PERSON"
const char* const kPersonalModes[] = {"off", "shuffle", "random"};
const char* const kPersonalFits[] = {"random", "class"};
constexpr int kPersonalShuffle = 1, kFitClass = 1;

// >> what a condition needs of the class line: a type, or a class; any line meets the others <<
const std::pair<const char*, std::vector<size_t>> kConditionTypes[] = {
    {"SID_\xe5\x89\xa3", {0}}, {"SID_\xe6\xa7\x8d", {1}}, {"SID_\xe6\x96\xa7", {2}}, {"SID_\xe5\xbc\x93", {3}},
    {"SID_\xe6\xa0\xbc\xe9\x97\x98", {4}}, {"SID_\xe9\xad\x94\xe6\xb3\x95[\xe5\x85\xa8]", {5, 6}},
    {"SID_\xe5\x9b\x9e\xe5\xbe\xa9\xe9\xad\x94\xe6\xb3\x95", {6}}, {"SID_\xe9\xa8\x8e\xe5\x85\xb5", {9}}};   // 剣 [Swords], 槍 [Spears], 斧 [Axes], 弓 [Bows], 格闘 [Fists], 魔法[全] [any magic], 回復魔法 [healing magic], 騎兵 [Riding]
const std::pair<const char*, const char*> kConditionClasses[] = {
    {"SID_\xe6\x88\xa6\xe8\xbb\x8a\xe5\x85\xb5\xe5\xb0\x82\xe7\x94\xa8", "JID_\xe6\x88\xa6\xe8\xbb\x8a\xe5\x85\xb5"},   // 戦車兵専用 [Charioteer only]
    {"SID_\xe6\x88\xa6\xe8\xb1\xa1\xe5\x85\xb5\xe5\xb0\x82\xe7\x94\xa8", "JID_\xe6\x88\xa6\xe8\xb1\xa1\xe5\x85\xb5"}};   // 戦象兵専用 [Elephant Rider only]

constexpr const char* kFieldLists = "\xe6\x8a\x80\xe8\x83\xbd\xe7\xbf\x92\xe5\xbe\x97";   // 技能習得 [skill learning]; Person.bin's lists, Growth.bin's table
constexpr uint8_t kPersonalFemale = 2, kPersonalDivine = 5;

// >> a single skill is learnt as a copy: in the personal slot, not exclusive, no equip priority <<
// >> Eshmel's extra, when a thermae skill, is a copy that is only not exclusive <<
constexpr const char* kPersonalSuffix = "[\xe5\x80\x8b\xe6\x80\xa7]";   // [個性] [personality]
constexpr const char* kLastingSuffix = "[\xe5\xb8\xb8\xe6\x99\x82]";   // [常時] [always]
constexpr const char* kThermaeMark = "\xe3\x81\xae\xe5\x8a\xb9\xe8\x83\xbd";   // の効能 [effect]; the thermae skills
constexpr uint8_t kPersonalKind = 10;

// >> a copy has no sprite of its own, so it names the original's <<
constexpr const char* kIconPrefix = "IconSkill_";
constexpr const char* kFieldSkillKind = "\xe7\xa8\xae\xe9\xa1\x9e";   // 種類 [kind]
constexpr const char* kFieldExclusive = "\xe6\x8e\x92\xe4\xbb\x96\xe7\xbf\x92\xe5\xbe\x97";   // 排他習得 [exclusive]
constexpr const char* kFieldEquipFirst = "\xe8\xa3\x85\xe5\x82\x99\xe5\x84\xaa\xe5\x85\x88";   // 装備優先 [equip priority]

template <class T, size_t N>
bool in_list(const T (&a)[N], const std::string& s) {
    for (const auto& x : a)
        if (s == x) return true;
    return false;
}

const char* personal_mode_name(int mode) { return kPersonalModes[mode >= 0 && mode < 3 ? mode : 0]; }

int personal_setting(const char* key, const char* const* names, int n, int fallback) {
    const std::string v = lower_nospace(config_get_str("rand", key, names[fallback]));
    for (int i = 0; i < n; ++i)
        if (v == names[i]) return i;
    if (!(v.empty() || v == "false" || v == "0" || v == "no"))
        NXLOG_W(kTag, "randomizer: %s = \"%s\" is not a value it takes: %s", key, v.c_str(), names[fallback]);
    return fallback;
}
int personal_mode() { return personal_setting("randomize_personal", kPersonalModes, 3, 0); }
int personal_fit() { return personal_setting("randomize_personal_fit", kPersonalFits, 2, 0); }

// >> the draw <<
struct PersonalLine {
    std::vector<std::string> keys;
    std::vector<size_t> used;   // the types it uses
    bool mounted = false;   // a class of the line rides
};

PersonalLine personal_line(const std::vector<std::string>& keys) {
    PersonalLine l;
    l.keys = keys;
    std::vector<size_t> needed;
    stats_line_types(keys, &needed, &l.used);
    l.mounted = line_mounted(keys);
    return l;
}

bool meets(const PersonalItem& it, const PersonalLine& line, int fit) {
    if (std::strcmp(it.personal[0], kHeavyweight) == 0 && line.mounted) return false;
    if (fit != kFitClass || it.conditions.empty()) return true;
    for (const auto& alt : it.conditions) {
        bool ok = true;
        for (const char* c : alt) {
            for (const auto& [name, types] : kConditionTypes)
                if (std::strcmp(c, name) == 0)
                    ok = ok && std::any_of(types.begin(), types.end(),
                                           [&](size_t t) { return std::find(line.used.begin(), line.used.end(), t) != line.used.end(); });
            for (const auto& [name, cls] : kConditionClasses)
                if (std::strcmp(c, name) == 0) ok = ok && std::find(line.keys.begin(), line.keys.end(), cls) != line.keys.end();
        }
        if (ok) return true;
    }
    return false;
}

// >> a single skill is learnt as its personal copy <<
std::vector<std::pair<int, std::string>> item_rows(const PersonalItem& it, int level) {
    std::vector<std::pair<int, std::string>> rows;
    for (const char* s : it.personal) rows.push_back({level, it.owner ? std::string(s) : std::string(s) + kPersonalSuffix});
    for (const auto& [lv, s] : it.follow) rows.push_back({lv, s});
    return rows;
}

// >> Eshmel's extra: a thermae skill as its lasting copy <<
std::vector<std::pair<int, std::string>> extra_rows(const PersonalItem& it, int level) {
    std::vector<std::pair<int, std::string>> rows;
    for (const char* s : it.personal) rows.push_back({level, std::strstr(s, kThermaeMark) ? std::string(s) + kLastingSuffix : std::string(s)});
    return rows;
}

// >> for Growth.bin: the lists to clear of kit skills, the new lists and their rows <<
std::vector<std::string> g_personal_clear;
std::vector<std::pair<std::string, std::vector<std::pair<int, std::string>>>> g_personal_new;
bool g_personal_known = false;

// >> Person.bin <<
std::vector<uint8_t> apply_person_personal(const std::vector<uint8_t>& d, uint64_t seed, bool* changed) {
    *changed = false;
    const int mode = g_set.personal, fit = g_set.personal_fit;

    Bin b;
    PersonTable t;
    std::string why;
    uint32_t f_class = 0, f_lists = 0, f_forced = 0;
    if (!b.open(d.data(), d.size()) || !find_person(b, &t, &why) || !find_field(b, t, kTableJob, 16, &f_class) ||
        !find_field(b, t, kFieldLists, 16, &f_lists) || !find_field(b, t, kFieldForced, 16, &f_forced)) {
        NXLOG_W(kTag, "randomizer: Person.bin: no skill fields: the personal skills are left as they are");
        return d;
    }

    std::vector<std::string> idents;
    for (const std::string& i : class_idents())
        if (i != kPersonalEshmel) idents.push_back(i);
    const std::vector<std::string> extras = placeIdents();
    idents.insert(idents.end(), extras.begin(), extras.end());
    auto drawing = [&](const std::string& i) { return std::find(idents.begin(), idents.end(), i) != idents.end(); };

    std::unordered_map<std::string, std::vector<uint64_t>> recs;
    std::unordered_map<std::string, uint64_t> base;
    std::vector<std::string> owned;   // the lists, in the order first seen
    std::unordered_map<std::string, std::vector<std::string>> owners;
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t rec = t.rec(i);
        const char* id = b.string(rec + t.f_ident);
        if (!id || (!drawing(id) && std::strcmp(id, kPersonalEshmel) != 0)) continue;
        recs[id].push_back(rec);
        if (!base.count(id) && b.is_ptr(rec + t.f_aid) && !b.is_ptr(rec + t.f_reuse)) base[id] = rec;
        if (std::strcmp(id, kPersonalEshmel) == 0) continue;
        for (const std::string& x : str_array(b, rec + f_lists)) {
            if (x.empty() || in_list(kGenericLists, x)) continue;
            auto& who = owners[x];
            if (who.empty()) owned.push_back(x);
            if (std::find(who.begin(), who.end(), id) == who.end()) who.push_back(id);
        }
    }

    auto line_of = [&](const std::string& ident) {
        const auto rs = recs.find(ident);
        std::vector<std::string> keys, boons_unused;
        std::vector<size_t> bo, ba;
        uint64_t first = 0;
        bool have = false;
        if (rs != recs.end() && !rs->second.empty()) {
            const auto bi = base.find(ident);
            first = bi != base.end() ? bi->second : rs->second.front();
            have = true;
        }
        const bool line = std::find(extras.begin(), extras.end(), ident) == extras.end();   // these have one class, not a line
        if (g_set.classes && have && line && stats_class_line(seed, ident, b.u8(first + t.f_gender) == kPersonalFemale, &keys, &bo, &ba))
            return personal_line(keys);
        keys.clear();
        if (rs != recs.end())
            for (const uint64_t rec : rs->second) {
                const char* k = b.string(rec + f_class);
                if (!k) continue;
                const int tier = job_tier(k);
                if (tier >= 1 && tier <= kPersonalDivine && std::find(keys.begin(), keys.end(), k) == keys.end()) keys.push_back(k);
            }
        return personal_line(keys);
    };

    // >> the deal; shuffle gives out everything once before it repeats <<
    uint64_t s = seed ^ kPersonalSalt;
    std::vector<bool> used(std::size(kPersonalItems), false);
    std::vector<std::pair<std::string, size_t>> draws;
    size_t repeats = 0;
    for (const std::string& ident : idents) {
        if (!recs.count(ident)) continue;
        const PersonalLine line = line_of(ident);

        std::vector<size_t> fits, others, cands;
        for (size_t i = 0; i < std::size(kPersonalItems); ++i)
            if (meets(kPersonalItems[i], line, fit)) fits.push_back(i);
        for (size_t i : fits)
            if (!kPersonalItems[i].owner || ident != kPersonalItems[i].owner) others.push_back(i);
        if (others.empty()) others = fits;

        if (mode == kPersonalShuffle)
            for (size_t i : others)
                if (!used[i]) cands.push_back(i);
        if (cands.empty()) {
            cands = others;
            repeats += mode == kPersonalShuffle;
        }

        const size_t k = cands[static_cast<size_t>(splitmix64(s) % cands.size())];
        used[k] = true;
        draws.push_back({ident, k});
    }

    const PersonalItem* extra = nullptr;
    if (recs.count(kPersonalEshmel)) {
        const PersonalLine line = line_of(kPersonalEshmel);
        uint64_t r = seed ^ kPersonalSalt ^ fnv1a64_str(std::string("personal|") + kPersonalEshmel);
        std::vector<size_t> cands, singles;
        for (size_t i = 0; i < std::size(kPersonalItems); ++i)
            if (!kPersonalItems[i].owner) {
                singles.push_back(i);
                if (meets(kPersonalItems[i], line, fit)) cands.push_back(i);
            }
        if (cands.empty()) cands = singles;
        extra = &kPersonalItems[cands[static_cast<size_t>(splitmix64(r) % cands.size())]];
    }

    // >> the plan for Growth.bin <<
    g_personal_clear = owned;
    g_personal_new.clear();
    std::unordered_map<std::string, std::string> drawn_list;
    for (const auto& [ident, k] : draws) {
        g_personal_new.push_back({kPersonalPrefix + ident, item_rows(kPersonalItems[k], in_list(kPersonalLords, ident) ? 0 : 1)});
        drawn_list[ident] = kPersonalPrefix + ident;
    }
    if (extra) {
        g_personal_new.push_back({std::string(kPersonalPrefix) + kPersonalEshmel, extra_rows(*extra, 1)});
        drawn_list[kPersonalEshmel] = std::string(kPersonalPrefix) + kPersonalEshmel;
    }
    g_personal_known = true;

    std::unordered_map<std::string, std::string> alone;
    for (const std::string& x : owned)
        if (owners[x].size() == 1) alone[x] = owners[x][0];
    std::vector<std::pair<uint64_t, std::vector<std::string>>> arrays;
    size_t named = 0, removed = 0;
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t rec = t.rec(i);
        const char* idp = b.string(rec + t.f_ident);
        const std::string ident = idp ? idp : "";
        std::vector<std::string> lists = str_array(b, rec + f_lists);
        bool null_elem = false;
        for (size_t j = 0; j < lists.size(); ++j) null_elem = null_elem || !b.is_ptr(b.u64(rec + f_lists + 8) + 16 * j);
        if (null_elem) continue;

        std::string mine = idp && drawn_list.count(ident) ? ident : "";
        if (mine.empty() && !(idp && drawing(ident)))
            for (const std::string& x : lists) {
                const auto a = alone.find(x);
                if (a != alone.end() && drawn_list.count(a->second) && a->second != kPersonalEshmel) {
                    mine = a->second;
                    break;
                }
            }

        if (!mine.empty() && std::find(lists.begin(), lists.end(), drawn_list[mine]) == lists.end()) {
            std::vector<std::string> now = lists;
            now.push_back(drawn_list[mine]);
            arrays.push_back({rec + f_lists, now});
            ++named;
        }

        if (idp && drawing(ident) && drawn_list.count(ident)) {
            const std::vector<std::string> forced = str_array(b, rec + f_forced);
            bool fnull = false;
            for (size_t j = 0; j < forced.size(); ++j) fnull = fnull || !b.is_ptr(b.u64(rec + f_forced + 8) + 16 * j);
            std::vector<std::string> kept;
            for (const std::string& x : forced)
                if (!in_list(kForcedPersonal, x)) kept.push_back(x);
            if (!fnull && kept.size() != forced.size()) {
                arrays.push_back({rec + f_forced, kept});
                removed += forced.size() - kept.size();
            }
        }
    }

    Grow e(d.data(), d.size());
    write_arrays(e, b.data_size(), arrays);
    const std::vector<uint8_t> out = arrays.empty() ? d : e.build();
    NXLOG_I(kTag, "randomizer: personal: seed %" PRIu64 ", %s, fit %s: %zu characters, %zu repeats", seed, personal_mode_name(mode),
            kPersonalFits[fit], draws.size(), repeats);

    std::vector<std::string> items;
    for (const auto& [ident, k] : draws) items.push_back(ident + " " + kPersonalItems[k].name);
    if (extra) items.push_back(std::string(kPersonalEshmel) + " +" + extra->name);
    for (size_t i = 0; i < items.size(); i += kPairsPerLine) {
        std::string l;
        for (size_t j = i; j < items.size() && j < i + kPairsPerLine; ++j) l += (j > i ? ", " : "") + items[j];
        NXLOG_I(kTag, "randomizer: personal:   %s", l.c_str());
    }

    NXLOG_I(kTag, "randomizer: Person.bin: personal skills: a new list on %zu records, %zu forced personal skills removed (fnv1a64 %016" PRIx64 ")",
            named, removed, fnv1a64(out));
    *changed = out != d;
    return out;
}

// >> Growth.bin; late: after Person.bin <<
void edit_growth_personal(const NxModFile* file, void*) {
    if (!g_personal_known) {
        NXLOG_W(kTag, "randomizer: %s: Person.bin was not edited first: the personal skills are left as they are", file->path);
        return;
    }
    std::set<std::string> kit_skills;
    for (const PersonalItem& it : kPersonalItems) {
        if (!it.owner) continue;
        for (const char* x : it.personal) kit_skills.insert(x);
        for (const auto& [lv, x] : it.follow) kit_skills.insert(x);
    }

    Bin b;
    GroupTable t;
    uint32_t f_level = 0, f_kind = 0, f_rank = 0, f_skill = 0;
    if (!b.open(file->data, file->size) || !find_any_table(b, kFieldLists, &t) || t.depth != 2 || !find_field(b, t, kFieldLearnLevel, 1, &f_level) ||
        !find_field(b, t, kFieldLearnKind, 1, &f_kind) || !find_field(b, t, kFieldLearnRank, 1, &f_rank) || !find_field(b, t, kTableSkill, 16, &f_skill)) {
        NXLOG_I(kTag, "randomizer: Growth.bin: no level-up skill table: the personal skills are left as they are");
        return;
    }

    Grow e(file->data, file->size);
    const std::set<std::string> clear(g_personal_clear.begin(), g_personal_clear.end());
    size_t removed = 0, lists = 0;
    for (uint32_t g = 0; g < t.count; ++g) {
        const uint64_t go = t.first + 0x30ull * g;
        const char* name = b.string(go + 8);
        if (!name || !clear.count(name) || !b.is_ptr(go + 0x20)) continue;

        const uint32_t n = b.u32(go + 0x10) >> 16;
        const uint64_t child = b.u64(go + 0x20);
        std::vector<uint64_t> keep;
        for (uint32_t i = 0; i < n; ++i) {
            const char* sk = b.string(child + uint64_t(t.rec_size) * i + f_skill);
            if (!sk || !kit_skills.count(sk)) keep.push_back(child + uint64_t(t.rec_size) * i);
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

        e.copy_ptrs(copies);
        for (uint64_t at : clears) e.clear_ptr(at);
        e.set_u32(go + 0x10, (e.u32(go + 0x10) & 0xFFFF) | uint32_t(keep.size()) << 16);
        removed += n - keep.size();
        ++lists;
    }

    // >> the new lists go after the last group <<
    std::vector<std::pair<std::string, std::vector<std::pair<int, std::string>>>> fresh;
    for (const auto& nl : g_personal_new)
        if (std::none_of(t.groups.begin(), t.groups.end(), [&](const GroupTable::Group& g) { return g.name == nl.first; })) fresh.push_back(nl);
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
            const auto& rows = fresh[j].second;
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
                e.data()[k + f_level] = static_cast<uint8_t>(rows[i].first);
                e.data()[k + f_kind] = 0;
                e.data()[k + f_rank] = 0;
                e.set_ptr(k + f_skill, rows[i].second);
                k += rec;
            }
        }
    }

    const std::vector<uint8_t> out = (removed || !fresh.empty()) ? e.build() : std::vector<uint8_t>(file->data, file->data + file->size);
    NXLOG_I(kTag, "randomizer: Growth.bin: personal skills: %zu rows removed from %zu lists, %zu new lists (fnv1a64 %016" PRIx64 ")", removed,
            lists, fresh.size(), fnv1a64(out));
    if (removed || !fresh.empty()) file->replace(file, out.data(), out.size());
}

// >> Skill.bin: the single skills' copies <<
void edit_skill_personal(const NxModFile* file, void*) {
    Bin b;
    Table t;
    uint32_t f_kind = 0, f_excl = 0, f_equip = 0, f_icon = 0;
    if (!b.open(file->data, file->size) || !find_table(b, kTableSkill, &t) || !t.count || !find_field(b, t, kFieldSkillKind, 1, &f_kind) ||
        !find_field(b, t, kFieldExclusive, 1, &f_excl) || !find_field(b, t, kFieldEquipFirst, 1, &f_equip) ||
        !find_field(b, t, kFieldIcon, 8, &f_icon)) {
        NXLOG_W(kTag, "randomizer: %s: not the skill table the randomizer knows: the single skills have no personal copies", file->path);
        return;
    }

    std::unordered_map<std::string, uint64_t> recs;
    uint32_t row = 0;
    for (uint32_t i = 0; i < t.count; ++i) {
        if (const char* k = b.string(t.rec(i) + 8)) recs[k] = t.rec(i);
        row = std::max(row, b.u32(t.rec(i) + 0x14) >> 16);
    }

    std::vector<std::pair<std::string, const char*>> want;
    for (int pass = 0; pass < 2; ++pass)
        for (const PersonalItem& it : kPersonalItems) {
            if (it.owner) continue;
            const std::string k = it.personal[0];
            if (pass == 1 && !std::strstr(k.c_str(), kThermaeMark)) continue;
            const char* x = pass == 0 ? kPersonalSuffix : kLastingSuffix;
            if (recs.count(k) && !recs.count(k + x)) want.push_back({k, x});
        }

    if (want.empty()) {
        NXLOG_I(kTag, "randomizer: Skill.bin: personal skills: 0 copies added (fnv1a64 %016" PRIx64 ")",
                fnv1a64(std::vector<uint8_t>(file->data, file->data + file->size)));
        return;
    }

    const uint64_t end = t.rec(t.count - 1) + t.rec_size;
    Grow e(file->data, file->size);
    e.set_u32(t.obj + 0x10, uint32_t(t.count + want.size()) << 16);
    std::vector<uint8_t> raw;
    for (const auto& [k, x] : want) raw.insert(raw.end(), file->data + kHeader + recs.at(k), file->data + kHeader + recs.at(k) + t.rec_size);
    e.insert(end, raw);

    for (size_t i = 0; i < want.size(); ++i) {
        const uint64_t rec = end + uint64_t(t.rec_size) * i, src = recs.at(want[i].first);
        std::vector<std::pair<uint64_t, uint64_t>> copies;
        for (uint32_t o = 0; o < t.rec_size; o += 8)
            if (b.is_ptr(src + o)) copies.push_back({rec + o, src + o});
        e.copy_ptrs(copies);
        e.set_u32(rec + 0x10, 0x10000u | uint32_t(t.count + i));
        e.set_u32(rec + 0x14, uint32_t(row + 1 + i) << 16 | (b.u32(src + 0x14) & 0xFFFF));

        const std::string key = want[i].first + want[i].second;
        e.set_ptr(rec + 8, key);
        e.data()[rec + f_excl] = 0;
        if (!b.string(src + f_icon)) e.set_ptr(rec + f_icon, kIconPrefix + want[i].first);
        if (want[i].second == kPersonalSuffix) {
            e.data()[rec + f_kind] = kPersonalKind;
            e.data()[rec + f_equip] = 0;
        }
        e.add_label(rec, key);
    }

    const std::vector<uint8_t> out = e.build();
    NXLOG_I(kTag, "randomizer: Skill.bin: personal skills: %zu copies added (fnv1a64 %016" PRIx64 ")", want.size(), fnv1a64(out));
    file->replace(file, out.data(), out.size());
}

}  // namespace nxrt::games::ObeliskChamber::randomizer
