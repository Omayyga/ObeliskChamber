// >> what the randomizer's parts share: names, settings, state, the file reader and grower, calls between parts <<
#pragma once

#include <algorithm>
#include <array>
#include <chrono>
#include <cinttypes>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <map>
#include <mutex>
#include <optional>
#include <random>
#include <set>
#include <string>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <vector>

#include "ObeliskChamber_game.h"
#include "nxrt/config.h"
#include "nxrt/log.h"
#include "nxrt/mod_api.h"
#include "nxrt/services_api.h"

namespace nxrt::games::ObeliskChamber::randomizer {

constexpr const char* kTag = "fefw";

// >> the pool, by 識別子 [identifier]: these characters are shuffled among themselves; each has a model and portrait of its own <<
// >> the one ending in bytes is Maｄ [Mandalan]: for some reason it ends with a full-width ｄ <<
const char* const kPool[] = {
    "Kai", "Tia", "Pet", "Hur", "Bel", "Gat", "Max", "Gol", "Dan", "Dit", "Fab", "Esm", "Mic", "Orh", "Die", "Lor", "Set", "Nin", "Seo",
    "Bon", "Tob", "Lil", "Lys", "Tal", "Urs", "Lou", "Sim", "Fia", "Led", "Buc", "Sci", "Oly", "Moo", "Anh", "Naz", "Sar", "Dai", "Hal",
    "Kou", "Tro", "Sot", "Fot", "Juf", "Dag", "Lyr", "Ish", "Mna", "Sol", "Jun", "Mar", "Smi", "Cla", "Car", "Aur", "Guj", "Yan", "Iio",
    "Pep", "Noc", "Sop", "Cat", "Ned", "Zac", "Maj", "Ven", "Ini", "Jas", "Ale", "Nuz", "Cen", "Asw", "Cle", "Mys", "Nat", "Hri", "Kir",
    "Ann", "Gra", "Kra", "Tah", "Cas", "Nom", "Lon", "Cir", "Che", "Shi", "Hyo", "Gan", "Gil", "Zen", "Znz", "Kar", "Bou", "Day", "Baa",
    "Bjo", "Bol", "Lec", "Ma\xef\xbd\x84", "Ara", "Hno", "Lin", "Ban", "Bre", "Qui", "Dra", "Coh", "Mhm", "Ver", "Gab", "Orp", "Kat",
    "Han", "Kon"};

// >> pairs per log line; lines are cut at 4096 bytes <<
constexpr size_t kPairsPerLine = 10;

// >> Person.bin's table and field names <<
constexpr const char* kTablePerson = "\xe5\x80\x8b\xe4\xba\xba";   // 個人 [person]
constexpr const char* kFieldName = "\xe5\x90\x8d\xe5\x89\x8d";   // 名前 [name]
constexpr const char* kFieldIdent = "\xe8\xad\x98\xe5\x88\xa5\xe5\xad\x90";   // 識別子 [identifier]
constexpr const char* kFieldGender = "\xe6\x80\xa7\xe5\x88\xa5";   // 性別 [sex]
constexpr const char* kFieldReuse = "\xe3\x82\xa2\xe3\x82\xbb\xe3\x83\x83\xe3\x83\x88\xe6\xb5\x81\xe7\x94\xa8";   // アセット流用 [borrowed asset]
constexpr const char* kFieldOriginal = "\xe3\x82\xaa\xe3\x83\xaa\xe3\x82\xb8\xe3\x83\x8a\xe3\x83\xab";   // オリジナル [original]
constexpr const char* kFieldAid = "\xe3\x82\xa2\xe3\x82\xbb\xe3\x83\x83\xe3\x83\x88\xe3\x83\x95\xe3\x83\xa9\xe3\x82\xb0";   // アセットフラグ [asset flag]

constexpr const char* kTableSkill = "\xe3\x82\xb9\xe3\x82\xad\xe3\x83\xab";   // スキル [ability]; the table and the field
constexpr const char* kTableLearn = "\xe6\x8a\x80\xe8\x83\xbd\xe7\xbf\x92\xe5\xbe\x97";   // 技能習得 [skill learning]

// >> the second Eshmel ([rand] randomize_eshmel): joins the pool with a slot of her own, her parts drawn from the seed <<
// >> Eshmel's own slot is never replaced: the game gives the avatar settings only to Eshmel's own record <<
constexpr const char* kKasumiIdent = "Ksm";
constexpr const char* kKasumiMpid = "MPID_Kasumi";   // >> second eshmel <<
constexpr const char* kEshmelMpid = "MPID_Eshmel";   // >> a random draw's; ObeliskChamber_msg.cpp copies each language's text <<
constexpr const char* kKasumiAid = "AID_\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x9f";   // AID_カスミ [Kasumi]
constexpr const char* kSecondAid = "AID_\xe3\x82\xa4\xe3\x82\xb7\xe3\x83\xa5\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\xab" "2";   // AID_イシュマール2 [Eshmel 2]; a random draw's, as Kasumi can be in the same game
constexpr const char* kStandIdent = "Kas";   // Kasumi outside the pool
constexpr const char* kGeneralPrefix = "PID_\xe5\x86\xa5\xe5\xb0\x86_";   // PID_冥将_ [Underworld general]; their speaker records

constexpr const char* kEshmelAid = "AID_\xe3\x82\xa4\xe3\x82\xb7\xe3\x83\xa5\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\xab";   // AID_イシュマール [Eshmel]
// >> AssetTable.bin's names the asset, Martila and Blaze Arts parts share <<
constexpr const char* kTableAssets = "\xe3\x82\xa2\xe3\x82\xbb\xe3\x83\x83\xe3\x83\x88\xe3\x83\x86\xe3\x83\xbc\xe3\x83\x96\xe3\x83\xab";   // アセットテーブル [asset table]
constexpr const char* kFieldCond = "\xe6\x9d\xa1\xe4\xbb\xb6";   // 条件 [condition]
constexpr const char* kFieldLook = "\xe5\xae\xb9\xe5\xa7\xbf";   // 容姿 [look]
constexpr const char* kFieldAnim = "\xe3\x82\xa2\xe3\x83\x8b\xe3\x83\xa1";   // アニメ [animations]
constexpr const char* kPart3 = "3\xe9\x83\xa8";   // 3部 [Part 3]
constexpr const char* kUnderworld = "SID_\xe5\x86\xa5\xe7\x95\x8c\xe5\x85\xb5";   // SID_冥界兵 [Underworld Soldier]

inline const char* const kFootGuard[] = {"SID_\xe6\xad\xa9\xe5\x85\xb5", "!\xe9\x87\x8d\xe8\xa3\x85\xe7\xa7\xbb\xe5\x8b\x95"};   // SID_歩兵 [Infantry], not 重装移動 [armored movement]
// >> when the personal outfit shows: JID_無職 [no class], デフォルト衣装 [default outfit], デモ [cutscene], 拠点 [base] <<
inline const char* const kOutfitGate[] = {"JID_\xe7\x84\xa1\xe8\x81\xb7", "\xe3\x83\x87\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xab\xe3\x83\x88\xe8\xa1\xa3\xe8\xa3\x85",
                                   "\xe3\x83\x87\xe3\x83\xa2", "\xe6\x8b\xa0\xe7\x82\xb9"};
// >> the outfit fields that move: 体モデル [body model], 足音 [footsteps], 鎧(服)材質 [armor material], 足跡エフェクト [footprints] <<
inline const char* const kOutfitFields[] = {"\xe4\xbd\x93\xe3\x83\xa2\xe3\x83\x87\xe3\x83\xab", "\xe8\xb6\xb3\xe9\x9f\xb3",
                                     "\xe9\x8e\xa7(\xe6\x9c\x8d)\xe6\x9d\x90\xe8\xb3\xaa",
                                     "\xe8\xb6\xb3\xe8\xb7\xa1\xe3\x82\xa8\xe3\x83\x95\xe3\x82\xa7\xe3\x82\xaf\xe3\x83\x88"};
constexpr uint32_t kOutfitFieldSizes[] = {8, 8, 8, 16};

// >> Martila, Maria's disguise: her look is Mahna's Part 3 look; step 7 of edit_assets counts it <<
constexpr const char* kMahnaAid = "AID_\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\x8a";   // AID_マーナ [Mahna]; Maria's asset key
constexpr const char* kMartilaLook = "\xe3\x83\x9e\xe3\x83\xab\xe3\x83\x86\xe3\x82\xa3\xe3\x83\xa9";   // マルティラ [Martila]
constexpr const char* kMartilaFlag = "AID_\xe3\x83\x9e\xe3\x83\xab\xe3\x83\x86\xe3\x82\xa3\xe3\x83\xa9";   // AID_マルティラ [Martila]; her chapter flag

constexpr const char* kEshmel = "\xe3\x82\xa4\xe3\x82\xb7\xe3\x83\xa5\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\xab";   // イシュマール [Eshmel]
constexpr const char* kEshmelHood =
    "AID_\xe3\x82\xa4\xe3\x82\xb7\xe3\x83\xa5\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\xab\xe3\x83\x95\xe3\x83\xbc\xe3\x83\x89";   // AID_イシュマールフード [Eshmel's hood]
const char* const kEshmelStory[] = {
    "AID_\xe3\x82\xa4\xe3\x82\xb7\xe3\x83\xa5\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\xab\xe6\xb5\xae\xe9\x81\x8a",   // AID_イシュマール浮遊 [Eshmel floating]
    "!\xe3\x82\xa4\xe3\x82\xb7\xe3\x83\xa5\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\xab\xe6\x94\xaf\xe6\x8f\xb4",   // !イシュマール支援 [Eshmel's support]; no shadow
};

constexpr const char* kMale = "\xe7\x94\xb7";   // 男 [male]
constexpr const char* kFemale = "\xe5\xa5\xb3";   // 女 [female]
constexpr const char* kHead = "\xe9\xa0\xad\xe9\x83\xa8";   // 頭部 [head] A-D; the hairstyle
constexpr const char* kBody = "\xe8\xba\xab\xe4\xbd\x93";   // 身体 [body] A-E; the outfit
constexpr const char* kSkin = "\xe8\x82\x8c\xe8\x89\xb2";   // 肌色 [skin colour] 1-12
constexpr const char* kHair = "\xe9\xab\xaa\xe8\x89\xb2";   // 髪色 [hair colour] 1-16

constexpr const char* kHeads = "ABCD";
constexpr const char* kBodies = "ABCDE";
constexpr int kSkins = 12, kHairs = 16;
constexpr const char* kHoodWord = "\xe3\x83\x95\xe3\x83\xbc\xe3\x83\x89";   // フード [hood]
// >> 1 in 50 is hooded, look modeled after my playthroughs eshmel <<
constexpr uint64_t kKasumiEggOdds = 50;
constexpr uint64_t kKasumiSalt = 0x4B4153554D49ull;   // "KASUMI"

// >> her portrait rig, UI/Face/900: a copy of Eshmel's; the game tints only 015 and 016, so her colours are written into it <<
constexpr const char* kKasumiLook = "\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x9f";   // カスミ [Kasumi]
constexpr const char* kKasumiFace = "900";
// >> the Underworld one, UI/Face/901: colours baked into its texture; the game never draws a rig that clips with an effect <<
constexpr const char* kKasumiFaceUw = "901";
// >> a random second Eshmel's <<
constexpr const char* kSecondLook = "\xe3\x82\xa4\xe3\x82\xb7\xe3\x83\xa5\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\xab" "2";   // イシュマール2 [Eshmel 2]
constexpr const char* kSecondFace = "902";
constexpr const char* kSecondFaceUw = "903";

const char* const kRigFiles[] = {"atlas.zst", "bntx.zst", "skel.zst", "spdb"};
// >> voice codes, + M / F; hers are copies of Eshmel's lines and clips <<
constexpr const char* kEshmelVoice = "Ism0";
constexpr const char* kKasumiVoice = "Ksm0";

struct KasumiLook {
    std::string sex;   // 男 [male] or 女 [female]
    char head = 'A', body = 'A';
    int skin = 1, hair = 1;
    bool hood = false;
    std::string colours[3];   // skin, lip, hair (rGBA; empty -> none)
    bool coloured = false;

    std::vector<std::string> terms() const {   // the avatar conditions it satisfies
        std::vector<std::string> t = {sex, std::string(kHead) + head, std::string(kBody) + body, kSkin + std::to_string(skin),
                                      kHair + std::to_string(hair)};
        if (hood) t.push_back(kEshmelHood);
        return t;
    }

    uint8_t gender() const { return sex == kMale ? 1 : 2; }
    std::string portrait() const { return std::string(kEshmel) + sex + head + (hood ? kHoodWord : ""); }   // the entry hers is a copy of
    const char* mpid() const { return hood ? kKasumiMpid : kEshmelMpid; }  
    std::string voice() const { return std::string(kKasumiVoice) + (sex == kMale ? "M" : "F"); }
    std::string eshmel_voice() const { return std::string(kEshmelVoice) + (sex == kMale ? "M" : "F"); }
    const char* aid() const { return hood ? kKasumiAid : kSecondAid; }
    const char* name() const { return hood ? kKasumiLook : kSecondLook; }
    const char* face() const { return hood ? kKasumiFace : kSecondFace; }
    const char* faceUw() const { return hood ? kKasumiFaceUw : kSecondFaceUw; }
    std::string rig() const { return sex == kMale ? "015" : "016"; }
    // >> the skin its portrait shows <<
    std::string face_skin() const { return std::string(1, head) + (hood ? "HoodOn" : "HoodOff"); }

    std::string describe() const {
        return sex + " " + kHead + head + " " + kBody + body + " " + kSkin + std::to_string(skin) + " " + kHair + std::to_string(hair) +
               (hood ? std::string(" ") + kHoodWord : std::string());
    }
};

constexpr size_t kHeader = 0x20;
constexpr uint32_t kTableVersion = 0x20251201;

// >> one per randomize_* ini key <<
struct Settings {
    bool on = false;   // randomize_units
    uint64_t seed = 0;
    std::string force;
    int eshmel = 0;   // 0 off, 1 on, 2 hood: my eshmel

    bool diadems = false;
    int spells = 0;   // 0 off, 1 shuffle, 2 full
    bool spell_uses = false;
    bool classes = false;
    int stats = 0, growths = 0;   // kStatsOff .. kStatsClass
    int personal = 0;   // 0 off, 1 shuffle, 2 random
    int personal_fit = 0;   // 0 random, 1 class

    bool chests = false;
    bool shops = false;
    bool boxdrops = false;
    bool gifts = false;
    bool mapchests = false;
    bool townitems = false;

    int arts = 0;   // 0 off, 1 shuffle, 2 full
    bool duels = false;
    bool subquests = false;
    bool drops = false;   // randomize_enemydrops
    bool crates = false;
    bool searches = false;
    bool bal = false;
};

// >> modes of randomize_stats and randomize_growths <<
constexpr int kStatsOff = 0, kStatsShuffle = 1, kStatsRedistribute = 2, kStatsRandom = 3, kStatsClass = 4;

// >> state one file's edit leaves for the next: files run in path order, late edits last; defined in randomizer.cpp <<
extern Settings g_set;
// >> the second Eshmel's look, drawn at install <<
extern KasumiLook g_kasumi;
// >> every new look in this game: the second Eshmel's and Kasumi's <<
extern std::vector<KasumiLook> eshmelLooks;

// >> asset key -> its replacement's: AID_リンド [Lind] -> AID_ソレル [Solel] <<
extern std::unordered_map<std::string, std::string> g_swaps;
// >> speaker -> the slot that wears its look: クラプカ [Klapka] -> ライラー [Lyrah] <<
extern std::unordered_map<std::string, std::string> g_speakers;
// >> who speaks her lines: the slot that wears her; empty -> none <<
extern std::string g_kasumi_speaker;

// >> Underworld general -> its own asset key: PID_冥将_カイ -> AID_カイ [Cai] <<
extern std::unordered_map<std::string, std::string> g_generals;
extern bool g_mapped;
// >> Martila: Maria's replacement (asset key, name) and the look it plays her in; ready once AssetTable.bin is done <<
extern std::string g_martila_aid, g_martila_mpid, g_martila_look;
extern bool g_martila_ready;

// >> the swaps into a slot with Blaze Arts; crossed: between a man and a woman <<
struct BlazeSwap {
    std::string slot, rep, names;
    bool crossed = false;
};
extern std::vector<BlazeSwap> blazeSwaps;

// >> Person.bin after every edit, for the gifts' receivers; empty -> not read <<
extern std::vector<uint8_t> g_person_final;

// >> reads a GameData file: offsets count from 0x20, every read is checked, a damaged file is refused <<
class Bin {
public:
    // >> why: what is wrong with a file it refuses <<
    bool open(const uint8_t* d, size_t n, const char** why = nullptr) {
        const char* none = nullptr;
        const char*& bad = why ? *why : none;
        d_ = d, n_ = n;
        bad = "its header does not match its size";
        if (n < kHeader) return false;
        const uint32_t size = rd32(0), dsz = rd32(4), nptr = rd32(8), nlab = rd32(12);
        const uint64_t rel = kHeader + uint64_t(dsz), strings = rel + 8ull * nptr + 8ull * nlab;
        if (size != n || strings > n) return false;

        dsz_ = dsz;
        strings_ = static_cast<size_t>(strings);
        ptrs_.resize(nptr);
        bad = "a pointer lies outside its data";
        for (uint32_t i = 0; i < nptr; ++i) {
            std::memcpy(&ptrs_[i], d + rel + 8ull * i, 8);
            if (!has(ptrs_[i], 8)) return false;   // Grow writes at every pointer
        }

        std::sort(ptrs_.begin(), ptrs_.end());
        labels_.clear();
        for (uint32_t i = 0; i < nlab; ++i) {
            const size_t at = static_cast<size_t>(rel + 8ull * nptr + 8ull * i);
            labels_.push_back({rd32(at), cstr(strings_ + rd32(at + 4))});
        }
        return true;
    }

    bool has(uint64_t off, size_t len) const { return off <= dsz_ && len <= dsz_ - off; }   // inside the data
    uint32_t u32(uint64_t off) const { return has(off, 4) ? rd32(kHeader + static_cast<size_t>(off)) : 0; }
    uint64_t u64(uint64_t off) const {
        uint64_t v = 0;
        if (has(off, 8)) std::memcpy(&v, d_ + kHeader + off, 8);
        return v;
    }
    uint8_t u8(uint64_t off) const { return has(off, 1) ? d_[kHeader + off] : 0; }
    bool is_ptr(uint64_t off) const { return std::binary_search(ptrs_.begin(), ptrs_.end(), off); }

    // >> the string a pointer names; nullptr for none <<
    const char* string(uint64_t off) const {
        if (!is_ptr(off)) return nullptr;
        const uint64_t t = u64(off) + kHeader;
        return t >= strings_ && t < n_ ? cstr(static_cast<size_t>(t)) : nullptr;
    }

    struct Label {
        uint32_t at;
        const char* name;
    };
    const std::vector<Label>& labels() const { return labels_; }
    uint32_t data_size() const { return dsz_; }

private:
    uint32_t rd32(size_t at) const {
        uint32_t v = 0;
        if (at + 4 <= n_) std::memcpy(&v, d_ + at, 4);
        return v;
    }

    // >> a string that ends inside the file, else "" <<
    const char* cstr(size_t at) const {
        if (at >= n_ || !std::memchr(d_ + at, 0, n_ - at)) return "";
        return reinterpret_cast<const char*>(d_ + at);
    }

    const uint8_t* d_ = nullptr;
    size_t n_ = 0, strings_ = 0;
    uint32_t dsz_ = 0;
    std::vector<uint64_t> ptrs_;
    std::vector<Label> labels_;
};

// >> a flat table (depth 1), found by its label <<
struct Table {
    uint64_t obj = 0, first = 0, schema = 0;   // the object, its first record, its schema
    uint32_t rec_size = 0, count = 0, nfields = 0;
    uint64_t rec(uint32_t i) const { return first + uint64_t(rec_size) * i; }
};

// >> the schema and every field fit the file <<
bool schema_fits(const Bin& b, const Table& t);
// >> why an edit cannot use its file; empty -> nothing wrong. "nothing to do here" must not set it <<
extern std::string g_damage;
std::vector<uint8_t> damaged(const std::string& why);   // sets it, returns empty
bool find_table(const Bin& b, const char* name, Table* t);

// >> a field's offset, if it has this size <<
bool find_field(const Bin& b, const Table& t, const char* name, uint32_t size, uint32_t* off);
// >> by type too: a rank and an aptitude can share a name <<
bool find_typed_field(const Bin& b, const Table& t, const char* name, const char* type, uint32_t* off);

// >> a table of groups (depth 2) <<
struct GroupTable : Table {
    struct Group {
        std::string name;
        uint64_t child = 0;
        uint32_t n = 0;
        bool has_child = false;
    };

    uint32_t depth = 0;
    std::vector<Group> groups;
    std::vector<uint64_t> records() const {
        std::vector<uint64_t> out;
        for (const Group& g : groups)
            for (uint32_t i = 0; g.has_child && i < g.n; ++i) out.push_back(g.child + uint64_t(rec_size) * i);
        return out;
    }
};

// >> depth 1 or 2 <<
bool find_any_table(const Bin& b, const char* name, GroupTable* t);

// >> names more than one part reads <<
constexpr const char* kFieldForceMagic = "\xe5\xbc\xb7\xe5\x88\xb6\xe9\xad\x94\xe6\xb3\x95";   // 強制魔法 [forced magic]
constexpr const char* kTableItem = "\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0";   // アイテム [item]
constexpr const char* kTablePlace = "\xe9\x85\x8d\xe7\xbd\xae";   // 配置 [placement]
const char* const kFieldCarry[] = {"\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0\xef\xbc\x91", "\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0\xef\xbc\x92", "\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0\xef\xbc\x93", "\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0\xef\xbc\x94", "\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0\xef\xbc\x95"};   // アイテム１ .. アイテム５ [item 1-5]

constexpr const char* kTableJob = "\xe5\x85\xb5\xe7\xa8\xae";   // 兵種 [class]
constexpr const char* kFieldTier = "\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xaf";   // ランク [tier]
constexpr const char* kFieldStartItems = "\xe5\x88\x9d\xe6\x9c\x9f\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0";   // 初期アイテム [starting items]
constexpr const char* kFieldForced = "\xe5\xbc\xb7\xe5\x88\xb6\xe3\x82\xb9\xe3\x82\xad\xe3\x83\xab";   // 強制スキル [forced abilities]
constexpr const char* kFieldLearnLevel = "\xe3\x83\xac\xe3\x83\x99\xe3\x83\xab";   // レベル [level]
constexpr const char* kFieldLearnKind = "\xe6\x8a\x80\xe8\x83\xbd\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\x97";   // 技能タイプ [skill type]
constexpr const char* kFieldLearnRank = "\xe6\x8a\x80\xe8\x83\xbd\xe3\x83\xac\xe3\x83\x99\xe3\x83\xab";   // 技能レベル [skill level]

constexpr const char* kListGeneric = "LID_\xe6\xb1\x8e\xe7\x94\xa8";   // LID_汎用 [generic]
constexpr const char* kListNone = "LID_\xe7\x84\xa1\xe3\x81\x97";   // LID_無し [none]
constexpr const char* kEnemySuffix = "_\xe6\x95\xb5";   // _敵 [enemy]
constexpr const char* kFieldArmy = "\xe8\xbb\x8d";   // 軍 [army]
constexpr const char* kFieldPlaceX = "\xe9\x85\x8d\xe7\xbd\xae" "X";   // 配置X [placement X]
constexpr const char* kFieldTurned = "\xe5\x90\x91\xe3\x81\x8d";   // 向き [facing]
constexpr const char* kFieldPlaceZ = "\xe9\x85\x8d\xe7\xbd\xae" "Z";   // 配置Z [placement Z]
constexpr const char* kFieldProfile = "\xe3\x83\x97\xe3\x83\xad\xe3\x83\x95\xe3\x82\xa3\xe3\x83\xbc\xe3\x83\xab";   // プロフィール [profile]; the table has the same name
constexpr const char* kBaseRecord = "PID_SC00_15_\xe3\x83\x9b\xe3\x83\xbc\xe3\x83\xaa\xe3\x83\xbc\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xb5\xe3\x83\xbc";   // PID_SC00_15_ホーリーランサー [Sentinel]
constexpr const char* kFieldVariant = "\xe3\x83\x90\xe3\x83\xaa\xe3\x82\xa8\xe3\x83\xbc\xe3\x82\xb7\xe3\x83\xa7\xe3\x83\xb3";   // バリエーション [variation]
constexpr const char* kFieldDeath = "\xe6\xad\xbb\xe4\xba\xa1\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\x97";   // 死亡タイプ [death type]
constexpr const char* kDismountSuffix = "\xe4\xb8\x8b\xe9\xa6\xac";   // 下馬 [dismounted]
constexpr const char* kFieldAttack = "\xe6\x94\xbb\xe6\x92\x83";   // 攻撃 [attack]
constexpr const char* kFieldAttackArg = "\xe6\x94\xbb\xe6\x92\x83\xe5\xbc\x95\xe6\x95\xb0";   // 攻撃引数 [attack argument]
constexpr const char* kHealSpell = "IID_\xe3\x83\xaa\xe3\x82\xab\xe3\x83\x90\xe3\x83\xbc";   // IID_リカバー [Recover]
constexpr const char* kFieldTitle = "\xe8\x82\xa9\xe6\x9b\xb8";   // 肩書 [title]

constexpr const char* kFieldItemKind = "\xe7\xa8\xae\xe9\xa1\x9e";   // 種類 [kind]
constexpr const char* kFieldUse = "\xe7\x94\xa8\xe9\x80\x94";   // 用途 [use]
constexpr const char* kFieldFlags = "\xe3\x83\x95\xe3\x83\xa9\xe3\x82\xb0";   // フラグ [flags]
constexpr const char* kUpgradeMark = "\xef\xbc\x8b";   // ＋; a forged copy: IID_鉄の剣＋１ [Iron Sword +1]
constexpr uint8_t kWeaponKinds = 5;   // swords, spears, axes, bows, fists
constexpr const char* kTableDraw = "\xe6\x8a\xbd\xe9\x81\xb8";   // 抽選 [draw]
constexpr const char* kFieldIcon = "\xe8\xa1\xa8\xe7\xa4\xba\xe3\x82\xa2\xe3\x82\xa4\xe3\x82\xb3\xe3\x83\xb3";   // 表示アイコン [icon]
const char* const kFieldDrop[] = {"\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x91", "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x92", "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x93", "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x94", "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x95"};   // 落下１ .. 落下５ [drop 1-5]

// >> Person.bin's rank fields, in the order of the types <<
constexpr const char* kFieldFocus = "\xe8\x87\xaa\xe5\x8b\x95\xe6\x88\x90\xe9\x95\xb7\xe9\x81\xa9\xe7\x94\xa8\xe6\x8a\x80\xe8\x83\xbd";   // 自動成長適用技能 [skills auto-levelling trains]
const char* const kClassPersonRanks[] = {"\xe5\x89\xa3", "\xe6\xa7\x8d", "\xe6\x96\xa7", "\xe5\xbc\x93", "\xe6\xa0\xbc\xe9\x97\x98", "\xe9\xbb\x92\xe9\xad\x94", "\xe7\x99\xbd\xe9\xad\x94", "\xe7\x89\xb9\xe6\xae\x8a", "\xe6\xad\xa9\xe5\x85\xb5", "\xe9\xa8\x8e\xe9\xa6\xac", "\xe9\x87\x8d\xe8\xa3\x85", "\xe9\xa3\x9b\xe8\xa1\x8c", "\xe6\x8c\x87\xe6\x8f\xae"};   // 剣 [Swords] 槍 [Spears] 斧 [Axes] 弓 [Bows] 格闘 [Fists] 黒魔 [Black Magic] 白魔 [White Magic] 特殊 [Special] 歩兵 [Infantry] 騎馬 [Riding] 重装 [Armored] 飛行 [Flying] 指揮 [command]

struct PersonTable : Table {
    uint32_t f_name = 0, f_ident = 0, f_gender = 0, f_reuse = 0, f_aid = 0, f_orig = 0;
};

bool find_person(const Bin& b, PersonTable* t, std::string* why);

// >> grows a GameData file, step for step as gamedata_edit.py: both must give the same bytes <<
// >> insert() moves every pointer and label after it; new strings and pointers go last, in the order first used <<
class Grow {
public:
    // >> d: a file Bin::open accepted <<
    Grow(const uint8_t* d, size_t n) {
        uint32_t dsz = 0, nptr = 0, nlab = 0;
        std::memcpy(&dsz, d + 4, 4), std::memcpy(&nptr, d + 8, 4), std::memcpy(&nlab, d + 12, 4);
        head_.assign(d, d + kHeader);
        data_.assign(d + kHeader, d + kHeader + dsz);
        const size_t rel = kHeader + dsz, strings = rel + 8ull * nptr + 8ull * nlab;
        pool_.assign(d + strings, d + n);

        for (uint32_t i = 0; i < nptr; ++i) {
            uint64_t p = 0, v = 0;
            std::memcpy(&p, d + rel + 8ull * i, 8);
            std::memcpy(&v, data_.data() + p, 8);
            Val val;
            if (v < dsz) val.kind = Val::Data, val.v = v;
            else val.kind = Val::Pool, val.v = v + kHeader - strings;
            put(p, val);
        }

        for (uint32_t i = 0; i < nlab; ++i) {
            uint32_t at = 0, name = 0;
            std::memcpy(&at, d + rel + 8ull * nptr + 8ull * i, 4), std::memcpy(&name, d + rel + 8ull * nptr + 8ull * i + 4, 4);
            labels_.push_back({at, name});
        }

        for (size_t i = 0; i < pool_.size();) {
            const size_t end = static_cast<size_t>(std::find(pool_.begin() + static_cast<std::ptrdiff_t>(i), pool_.end(), uint8_t(0)) -
                                                   pool_.begin());
            index_.emplace(std::string(reinterpret_cast<const char*>(pool_.data() + i), end - i), i);
            i = end + 1;
        }
    }

    std::vector<uint8_t>& data() { return data_; }
    uint32_t u32(uint64_t at) const {
        uint32_t v = 0;
        std::memcpy(&v, data_.data() + at, 4);
        return v;
    }
    void set_u32(uint64_t at, uint32_t v) { std::memcpy(data_.data() + at, &v, 4); }

    void insert(uint64_t at, const std::vector<uint8_t>& raw) {
        const uint64_t n = raw.size();
        data_.insert(data_.begin() + static_cast<std::ptrdiff_t>(at), raw.begin(), raw.end());
        auto mv = [&](uint64_t o) { return o >= at ? o + n : o; };
        std::unordered_map<uint64_t, Val> vals;
        for (uint64_t& p : order_) {
            Val v = vals_.at(p);
            if (v.kind == Val::Data) v.v = mv(v.v);
            p = mv(p);
            vals.emplace(p, std::move(v));
        }

        vals_ = std::move(vals);
        for (auto& l : labels_) l.first = static_cast<uint32_t>(mv(l.first));
        for (auto& l : new_labels_) l.first = mv(l.first);
    }

    void set_ptr(uint64_t at, uint64_t target) {
        Val v;
        v.kind = Val::Data, v.v = target;
        put(at, v);
    }
    void set_ptr(uint64_t at, const std::string& text) { put(at, string_ref(text)); }
    void copy_ptr(uint64_t at, uint64_t from) { put(at, vals_.at(from)); }

    // >> several at once: all read before any is written <<
    void copy_ptrs(const std::vector<std::pair<uint64_t, uint64_t>>& pairs) {
        std::vector<Val> vals;
        for (const auto& p : pairs) vals.push_back(vals_.at(p.second));
        for (size_t i = 0; i < pairs.size(); ++i) put(pairs[i].first, vals[i]);
    }

    // >> leaves the pointer list; its bytes stay <<
    void clear_ptr(uint64_t at) {
        if (vals_.erase(at)) order_.erase(std::find(order_.begin(), order_.end(), at));
    }

    bool is_ptr(uint64_t at) const { return vals_.count(at) != 0; }
    void add_label(uint64_t at, const std::string& text) {
        string_ref(text);
        new_labels_.push_back({at, text});
    }

    std::vector<uint8_t> build() {
        std::vector<uint8_t> pool = pool_;
        std::unordered_map<std::string, size_t> new_at;
        for (const std::string& t : new_strings_) {
            new_at.emplace(t, pool.size());
            pool.insert(pool.end(), t.begin(), t.end());
            pool.push_back(0);
        }

        std::vector<std::pair<uint64_t, uint32_t>> labels;
        for (const auto& l : labels_) labels.push_back({l.first, l.second});
        for (const auto& l : new_labels_) {
            const Val v = string_ref(l.second);
            labels.push_back({l.first, static_cast<uint32_t>(v.kind == Val::Pool ? v.v : new_at.at(v.text))});
        }

        std::stable_sort(labels.begin(), labels.end(), [](const auto& x, const auto& y) { return x.first < y.first; });
        const uint64_t dsz = data_.size(), strings = kHeader + dsz + 8ull * order_.size() + 8ull * labels.size();
        std::vector<uint8_t> out(head_);
        out.insert(out.end(), data_.begin(), data_.end());

        for (uint64_t p : order_) {
            const Val& v = vals_.at(p);
            const uint64_t value = v.kind == Val::Data ? v.v : v.kind == Val::Pool ? strings - kHeader + v.v : strings - kHeader + new_at.at(v.text);
            std::memcpy(out.data() + kHeader + p, &value, 8);
        }

        for (uint64_t p : order_) out.insert(out.end(), reinterpret_cast<const uint8_t*>(&p), reinterpret_cast<const uint8_t*>(&p) + 8);
        for (const auto& l : labels) {
            const uint32_t at = static_cast<uint32_t>(l.first);
            out.insert(out.end(), reinterpret_cast<const uint8_t*>(&at), reinterpret_cast<const uint8_t*>(&at) + 4);
            out.insert(out.end(), reinterpret_cast<const uint8_t*>(&l.second), reinterpret_cast<const uint8_t*>(&l.second) + 4);
        }

        out.insert(out.end(), pool.begin(), pool.end());
        const uint32_t hdr[4] = {static_cast<uint32_t>(out.size()), static_cast<uint32_t>(dsz), static_cast<uint32_t>(order_.size()),
                                 static_cast<uint32_t>(labels.size())};
        std::memcpy(out.data(), hdr, sizeof hdr);
        return out;
    }

private:
    struct Val {
        enum Kind { Data, Pool, New } kind = Data;
        uint64_t v = 0;   // offset in the data, or in the pool
        std::string text;   // New: added to the pool
    };

    void put(uint64_t at, const Val& v) {
        if (vals_.find(at) == vals_.end()) order_.push_back(at);
        vals_[at] = v;
    }

    Val string_ref(const std::string& text) {
        Val v;
        const auto it = index_.find(text);
        if (it != index_.end()) {
            v.kind = Val::Pool, v.v = it->second;
            return v;
        }
        if (std::find(new_strings_.begin(), new_strings_.end(), text) == new_strings_.end()) new_strings_.push_back(text);
        v.kind = Val::New, v.text = text;
        return v;
    }

    std::vector<uint8_t> head_, data_, pool_;
    std::vector<uint64_t> order_;   // in the pointer list's order
    std::unordered_map<uint64_t, Val> vals_;
    std::vector<std::pair<uint32_t, uint32_t>> labels_;   // the file's: data offset, name's offset in the pool
    std::vector<std::pair<uint64_t, std::string>> new_labels_;
    std::unordered_map<std::string, size_t> index_;   // text -> where the pool has it first
    std::vector<std::string> new_strings_;
};

// >> helpers: randomizer_bin.cpp <<
std::string lower_nospace(const std::string& s);
std::string lower(std::string s);   // ASCII only
std::string file_path(const NxModFile* file);   // "GameData/x/y.bin"
std::string rel_path(const NxModFile* file);   // without "GameData/"

// >> swaps each _-separated part that is src for dst; *has -> one was <<
std::string swap_part(const std::string& name, const std::string& src, const std::string& dst, bool* has);
// >> a forged copy's plain key and level: IID_鉄の剣＋３ [Iron Sword +3] -> IID_鉄の剣, 3 <<
std::pair<std::string, int> split_level(const std::string& key);

template <typename T>
T floor_div(T a, T b) {   // rounds down, as Python's //
    return a / b - (a % b != 0 && (a < 0) != (b < 0) ? 1 : 0);
}

std::string trim(const std::string& s);
uint64_t splitmix64(uint64_t& s);
uint64_t fnv1a64(const std::vector<uint8_t>& d);
// >> points these fields at strings; added when new <<
std::vector<uint8_t> with_strings(const std::vector<uint8_t>& d, const std::vector<std::pair<uint64_t, std::string>>& fields);

// >> registers an edit for the features in what: a damaged file is logged once, an error leaves the file as it is <<
bool add_edit(bool (*match)(const std::string& key), void (*fn)(const NxModFile* file, void*), std::set<std::string> what, bool late = false);

// >> what one part calls in another <<
// >> randomizer.cpp <<
KasumiLook kasumi_egg();
KasumiLook draw_kasumi(uint64_t seed, bool hood);
std::vector<std::vector<std::string>> kasumi_alternatives(const std::vector<std::vector<std::string>>& alts, const KasumiLook& look);
bool match_person(const std::string& key);
void edit_person(const NxModFile* file, void*);

// >> randomizer_martila.cpp <<
std::vector<uint8_t> assets_martila(const std::vector<uint8_t>& d, const std::string& rep, size_t* added, std::string* rep_change);
std::string martila_look(const std::vector<uint8_t>& d, const std::string& aid);
std::vector<uint8_t> martila_lines(const std::vector<uint8_t>& d, const std::string& look, int* lines, int* faces);
bool is_martila_file(const std::string& lower);
bool match_profile(const std::string& key);
void edit_profile(const NxModFile* file, void*);

// >> randomizer_blaze.cpp <<
bool blazeSlot(const std::string& aid);
bool addMotions();
bool matchBody(const std::string& key);
void readBody(const NxModFile* file, void*);   // reads only
bool matchMotion(const std::string& key);
void editMotion(const NxModFile* file, void*);   // late: after both bodies
bool matchAnimset(const std::string& key);
void editAnimset(const NxModFile* file, void*);   // before AssetTable.bin, which names the new sets
std::vector<uint8_t> blazeLooks(const std::vector<uint8_t>& d);

constexpr const char* kTableSets = "AnimSet(\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe7\x94\xa8)";   // AnimSet(バトル用) [for battle]
// >> an AssetTable.bin entry: its conditions and the animation set it gives <<
struct LookEntry {
    std::vector<std::string> terms;
    std::string name;
};
std::vector<uint8_t> addLooks(const std::vector<uint8_t>& d, const std::vector<LookEntry>& entries, size_t* added);

// >> what a replacement hands over, from its base record <<
struct Character {
    std::string ident, key, mpid, aid;   // AID_カイ [Cai]
    uint64_t rec = 0, name_ptr = 0, aid_ptr = 0, key_ptr = 0;
    uint8_t gender = 0;
    bool kasumi = false;   // the second Eshmel: no record, its strings are new
    std::string label() const {
        std::string m = mpid;
        if (m.rfind("MPID_", 0) == 0) m.erase(0, 5);
        return ident + "(" + m + ")";
    }
};
std::vector<Character> characters(const Bin& b, const PersonTable& t);

// >> randomizer_titles.cpp <<
void readTitles(const Bin& b, const PersonTable& t, const std::vector<std::pair<const Character*, const Character*>>& mapping);
void editTitles(const NxModFile* file, void*);
void addTitles();

// >> randomizer_place.cpp <<
bool addPlace();   // before every other edit
bool findRecord(const Bin& b, const Table& t, const char* key, uint64_t* rec);
std::vector<std::string> placeIdents();
bool placeDraws();   // whether a class or its ranks go in
std::vector<uint8_t> drawPlace(const std::vector<uint8_t>& d);   // after the units; empty -> unchanged
std::vector<uint8_t> lanceLook(const std::vector<uint8_t>& d);   // the last step on AssetTable.bin

// >> randomizer_diadems.cpp <<
using Draws = std::vector<std::pair<std::string, std::vector<std::string>>>;   // identifier -> its Diadems, in the order drawn
extern Draws g_diadems;
extern std::string g_treasure;   // the Drake's treasures' Diadem
std::string draw_treasure(uint64_t seed);
Draws draw_diadems(uint64_t seed, const std::vector<std::string>& idents, const std::string& treasure, const std::vector<std::string>& extras);
void log_diadems(uint64_t seed, const Draws& draws, const std::string& treasure);
std::vector<uint8_t> apply_diadems(const std::vector<uint8_t>& d, const Draws& draws, const std::string& treasure, size_t* changed);

void edit_item_diadems(const NxModFile* file, void*);
bool match_growth(const std::string& key);
void edit_growth(const NxModFile* file, void*);
bool match_skill(const std::string& key);
void edit_skill(const NxModFile* file, void*);

// >> randomizer_spells.cpp <<
std::string spell_mode_name(int mode);
// >> new_only: classes without randomize_spells -> only characters with no spell list get one <<
std::vector<uint8_t> apply_growth_spells(const std::vector<uint8_t>& d, uint64_t seed, int mode, bool* changed,
                                         bool new_only = false);
std::vector<uint8_t> apply_person_spells(const std::vector<uint8_t>& d, uint64_t seed, bool* changed, bool new_only = false);

bool match_item(const std::string& key);
void edit_item(const NxModFile* file, void*);
bool match_dispos(const std::string& key);
void edit_dispos(const NxModFile* file, void*);
uint64_t fnv1a64_str(const std::string& s);

std::vector<std::string> forced_attack_spells();   // low-tier black spells; all attack
std::vector<std::string> spell_new_idents();   // pool characters with no spell list
std::string spell_rank_name(unsigned rank);   // "E" .. "S+"
bool has_attack_spell(const std::vector<std::string>& items);

// >> an array field's strings; "" for null <<
std::vector<std::string> str_array(const Bin& b, uint64_t at);
// >> each field gets a new array at the end of the data <<
void write_arrays(Grow& e, uint64_t end, const std::vector<std::pair<uint64_t, std::vector<std::string>>>& arrays);

// >> randomizer_classes.cpp <<
bool match_job(const std::string& key);
void edit_job(const NxModFile* file, void*);
void read_class_weapons(const uint8_t* d, size_t n);   // called by edit_item
std::vector<uint8_t> apply_person_classes(const std::vector<uint8_t>& d, uint64_t seed, bool* changed);
extern bool g_class_records_known;

// >> name: the map's file, for its story stage <<
// >> counts: weapons drawn, drops added, mounts removed, slots moved for a 2x2 class, weapons swapped for items, those dropping <<
std::vector<uint8_t> apply_dispos_classes(const std::vector<uint8_t>& d, uint64_t seed, size_t counts[6], const std::string& name);
std::vector<std::string> class_idents();   // the pool and Eshmel
std::vector<std::string> boss_idents();   // the named bosses outside the pool
std::vector<std::string> boss_keys();   // boss_idents, then the one-off records
bool class_mounted(const std::string& key);   // mounted, or a dismounted twin

// >> the weapon types a record's class can use; empty -> unknown <<
std::vector<size_t> record_wield_kinds(const Bin& b, const Table& t, uint64_t rec);
bool stats_class_line(uint64_t seed, const std::string& ident, bool female, std::vector<std::string>* line, std::vector<size_t>* boons,
                      std::vector<size_t>* banes);
bool stats_person_traits(const Bin& b, const Table& t, uint64_t rec, std::vector<size_t>* boons, std::vector<size_t>* banes);
bool stats_line_types(const std::vector<std::string>& line, std::vector<size_t>* needed, std::vector<size_t>* used);
void edit_growth_plans(const NxModFile* file, void*);   // late: after Person.bin

// >> a story gift's receiver, from the finished Person.bin <<
struct GiftReceiver {
    std::string job;
    uint8_t ranks[13] = {};   // in kClassPersonRanks order
    std::vector<size_t> boons;
    std::set<std::string> owned;   // what it joins with; never a gift
};

bool gift_classes_known();   // Job.bin and Item.bin were read
void gift_receivers(const std::vector<uint8_t>& person, std::unordered_map<std::string, GiftReceiver>* out,
                    std::unordered_map<std::string, std::string>* idents);
std::string gift_weapon(uint64_t& s, const GiftReceiver& r, int level);   // "" -> none fits
std::string supply_weapon(uint64_t& s, const std::string& base, int level, uint8_t min_range,
                          const std::unordered_map<std::string, uint8_t>& range);   // "" -> it stays

// >> a script with every count old before text changed to now <<
std::vector<uint8_t> asf_set_count(const std::vector<uint8_t>& d, const std::string& text, uint32_t old, uint32_t now, size_t* n);
int job_tier(const std::string& key);
std::string class_name(const std::string& key);   // in English

// >> for the second Eshmel's slot <<
bool placeTables();   // Job.bin and Item.bin were read
bool placeClass(uint64_t seed, const std::string& ident, const std::string& pid, bool master, bool female, std::string* job, std::string* weapon);
// >> a plain soldier's weapons for a Master class; empty job -> the seed's <<
uint64_t balSeed(uint64_t seed, const std::string& key);
bool balKit(uint64_t seed, const std::string& ident, bool female, std::string* job, std::vector<std::string>* items);
// >> for the duels <<
bool duel_classes_known();   // Job.bin and Item.bin were read
std::vector<std::string> duel_classes(int tier, size_t kind, bool female);
std::vector<uint8_t> class_least(const std::string& job);   // empty -> unknown
std::string first_class_weapon(const std::vector<std::string>& items);   // "" -> none
int weapon_band(const std::string& key);   // -1 -> unknown
std::string duel_weapon(uint64_t& s, size_t kind, const std::unordered_map<std::string, size_t>& thrown, bool throw_only, int band,
                        int level, const std::vector<uint8_t>& ranks);   // "" -> none fits

uint8_t stage_of(int part, int chapter);
int upgrade_level(uint64_t& s, uint8_t stage);   // 4 -> "4 and up"
bool line_mounted(const std::vector<std::string>& line);

// >> randomizer_personal.cpp <<
const char* personal_mode_name(int mode);
int personal_mode();
int personal_fit();
std::vector<uint8_t> apply_person_personal(const std::vector<uint8_t>& d, uint64_t seed, bool* changed);
void edit_growth_personal(const NxModFile* file, void*);   // late: after Person.bin
void edit_skill_personal(const NxModFile* file, void*);   // the single skills' personal copies

// >> randomizer_stats.cpp <<
const char* stats_mode_name(int mode);
int stats_mode(const std::string& key);   // of an ini key
void read_stat_jobs(const uint8_t* d, size_t n);   // called by edit_job
std::vector<uint8_t> apply_person_stats(const std::vector<uint8_t>& d, uint64_t seed, bool* changed);

// >> randomizer_arts.cpp <<
int art_mode();
std::string art_mode_name(int mode);
std::vector<uint8_t> apply_person_arts(const std::vector<uint8_t>& d, uint64_t seed, int mode, bool* changed);
void edit_growth_arts(const NxModFile* file, void*);   // late: after Person.bin

bool match_tutorial_script(const std::string& key);
void edit_tutorial_script(const NxModFile* file, void*);   // enough shards for any art
size_t art_catalogue_size();
void art_catalogue(size_t i, std::string* name, int* kind, std::string* english);   // its name after SID_, weapon and English name

// >> randomizer_duels.cpp <<
// >> the arts the duels teach; taught nowhere else <<
std::vector<std::string> duel_avoid_arts(uint64_t seed);
void read_duel_items(const uint8_t* d, size_t n);   // called by edit_item
// >> vanilla: Person.bin as it loaded <<
std::vector<uint8_t> apply_person_duels(const std::vector<uint8_t>& d, const Bin& vanilla, const PersonTable& vt, bool* changed);
void edit_skill_duels(const NxModFile* file, void*);   // after Person.bin

bool match_duel_map(const std::string& key);
void edit_duel_map(const NxModFile* file, void*);   // late: after Person.bin
bool match_duel_msg(const std::string& key);
void edit_duel_msg(const NxModFile* file, void*);   // late: after Person.bin

// >> PID -> the weapon type its forced arts use; that boss carries one <<
extern std::unordered_map<std::string, int> g_art_kinds;

// >> randomizer_items.cpp <<
void edit_item_pool(const NxModFile* file, void*);   // reads only
bool match_hub_dispos(const std::string& key);
void edit_chests(const NxModFile* file, void*);   // late: after Item.bin
void edit_fixed_boxes(const NxModFile* file, void*);   // late: after the chests
void edit_shops(const NxModFile* file, void*);   // after the spells
void edit_item_unbound(const NxModFile* file, void*);   // after the shops

bool match_dungeon(const std::string& key);
void edit_boxes(const NxModFile* file, void*);   // late: Dungeon.bin comes before Item.bin
bool match_hub(const std::string& key);
void edit_town_items(const NxModFile* file, void*);   // late: Hub.bin comes before Item.bin

bool pool_known();
std::string pool_draw(uint64_t& s);   // a weapon or another item, half and half
std::string pool_chest(uint64_t& s);   // no materials, no valuables
std::string pool_weighted(uint64_t& s);   // a category first, then an item of it
// >> by these weights, per mille: weapons, equipment, consumables, materials, valuables, class items <<
std::string pool_weighted_by(uint64_t& s, const uint32_t (&weights)[6]);

bool pool_class_item(const std::string& key);
bool pool_is_key(const std::string& key);
bool pool_material(const std::string& key);
std::string pool_anything(uint64_t& s);   // the weighted draw
std::string pool_weapon_at(uint64_t& s, int level);

int pool_kind(const std::string& key);   // 種類 [kind]; 255 -> no item
std::string pool_same_group(uint64_t& s, const std::string& key);   // "" -> in no group
const std::vector<std::string>& pool_weapons();   // these three in file order
const std::vector<std::string>& pool_others();
const std::vector<std::string>& pool_materials();

int pool_use(const std::string& key);   // 用途 [use]; 255 -> no item
int pool_rank(const std::string& key);   // its highest rank need; 0 -> no item
bool pool_special(const std::string& key);   // legendary, relic, a lord's own or unpriced
std::string pool_copy(const std::string& key, int level);   // "" -> none

// >> randomizer_crates.cpp <<
void edit_crates(const NxModFile* file, void*);   // after the shops

// >> randomizer_searches.cpp <<
bool matchGmap(const std::string& key);
void editSearches(const NxModFile* file, void*);

// >> randomizer_classes.cpp, for the enemy drops <<
bool drop_tables_known();   // Job.bin and Item.bin's weapons were read
int drop_fighting_slot(const std::string& job, const std::vector<std::string>& items);   // -1 -> none
bool drop_never(const std::string& key);   // a lord's own, or a story copy
std::string class_record_job(const std::string& pid);   // "" -> none
const std::vector<std::string>& boss_records();   // the one-off named bosses

// >> randomizer_drops.cpp <<
void read_person_drops(const NxModFile* file, void*);   // as it loads, before its edits
bool drops_known();
// >> d: the map after spells and classes; counts: weapons now dropping, items given <<
std::vector<uint8_t> apply_dispos_drops(const std::vector<uint8_t>& vanilla, const std::vector<uint8_t>& d, uint64_t seed,
                                        const std::string& name, size_t counts[2]);

// >> randomizer_subquests.cpp <<
bool match_subquest(const std::string& key);
void edit_subquests(const NxModFile* file, void*);   // late: after Item.bin

// >> randomizer_gifts.cpp <<
bool match_gift_script(const std::string& key);
void edit_gift_script(const NxModFile* file, void*);
void edit_gift_items(const NxModFile* file, void*);   // reads only
bool match_gift_table(const std::string& key);
void edit_gift_table(const NxModFile* file, void*);   // late: Facility, Growth, Reward and SideStory.bin

// >> randomizer_assets.cpp <<
bool match_assets(const std::string& key);
void edit_assets(const NxModFile* file, void*);

// >> the hooded Eshmel's glowing head: copies her plain one and edits it <<
void add_kasumi_eyes();
bool match_kasumi_eyes(const std::string& key);
void edit_kasumi_eyes(const NxModFile* file, void*);

// >> randomizer_rigs.cpp <<
bool match_eye_rig(const std::string& key);
void edit_eye_rig(const NxModFile* file, void*);
bool match_kasumi_rig(const std::string& key);
bool match_kasumi_late(const std::string& key);
void edit_kasumi_rig(const NxModFile* file, void*);

// >> randomizer_quotes.cpp <<
bool match_quotes(const std::string& key);
void edit_quotes(const NxModFile* file, void*);

// >> randomizer_voices.cpp <<
bool match_voices(const std::string& key);
void edit_voices(const NxModFile* file, void*);

// >> her voice events <<
uint64_t sound_key(const std::string& name);
std::vector<uint8_t> add_events(const std::vector<uint8_t>& d, const std::string& src, const std::string& dst, int* events_n,
                                int* voices_n);
bool match_voice_events(const std::string& key);
void edit_voice_events(const NxModFile* file, void*);

// >> Randomise_Bal/Randomise_Bal.cpp <<
bool addBal();   // after every other edit

// >> Randomise_Bal/script.cpp: a compiled script, to add commands and functions to <<
struct ScriptToken {
    char kind = 0;   // b: a byte, v: a number, s: a text, t: a type, by its place in Script::types
    int64_t value = 0;
    std::string text;
    bool operator==(const ScriptToken&) const = default;
};
using ScriptTokens = std::vector<ScriptToken>;

struct ScriptOp {
    uint8_t code = 0;
    std::vector<int64_t> args;
};
struct ScriptFunction {
    ScriptTokens head;
    std::vector<ScriptOp> ops;
    int64_t space = 0;
    bool locals = false;
    ScriptTokens objects;
    std::vector<std::array<int64_t, 3>> blocks;   // instruction, stack offset, what happens there
    ScriptTokens tokens() const;
};

struct Script {
    // >> in file order <<
    enum Section {
        kEnums, kClasses, kFuncdefs, kTypedefs, kGlobals, kFunctions, kPublished,
        kImports, kTypes, kTypeIds, kUsed, kEngineGlobals, kConstants, kProperties, kSections
    };
    static constexpr int64_t kVoid = 0x50, kInt = 0x44, kLong = 0x47, kReadOnly = 8;

    std::vector<uint8_t> header;
    std::vector<ScriptTokens> items[kSections], types;
    std::vector<ScriptFunction> functions;

    bool read(const std::vector<uint8_t>& d);
    std::vector<uint8_t> write() const;
    ScriptFunction* function(const std::string& name);
    ScriptToken typeOf(int64_t token, int64_t bits = 0);
    ScriptToken typeOf(const ScriptTokens& type);

    int64_t addItem(Section section, const ScriptTokens& item);
    int64_t addFunction(const std::string& name, ScriptFunction f, const ScriptTokens& params = {});   // returns its number for the CALL instruction
    // >> before number at; a jump to it runs the new ones too <<
    bool insertOps(const std::string& name, size_t at, const std::vector<ScriptOp>& ops);
};

}  // namespace nxrt::games::ObeliskChamber::randomizer
