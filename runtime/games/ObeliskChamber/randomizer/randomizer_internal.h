// SPDX-License-Identifier: GPL-3.0-or-later
// The randomizer's parts (randomizer/randomizer*.cpp) share these: the constants more than one part uses, the second Eshmel's look,
// the settings and the state one file's edit leaves for another's, the GameData container reader (Bin) and grower (Grow), and the
// functions one part calls in another. randomizer.cpp says what the randomizer does and in which order the files are edited.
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

// The pool, by 識別子: the characters shuffled among themselves (randomizer/units.py POOL, which says how it was chosen). Every one has a
// model and a portrait of its own (numbered under 300; 3xx are the generic class portraits). Of the 140 with a human model: the 82 placed
// on some map, then 31 never placed (14 that look playable, the 8 gods, 8 NPCs with a unique look, Katarina). Left out: Eshmel (Ism),
// Balor and Oktar (no model), and the generic-looking. "Ma\xef\xbd\x84" is Maｄ (Mandalan): the identifier really ends in a full-width ｄ.
const char* const kPool[] = {
    "Kai", "Tia", "Pet", "Hur", "Bel", "Gat", "Max", "Gol", "Dan", "Dit", "Fab", "Esm", "Mic", "Orh", "Die", "Lor", "Set", "Nin", "Seo",
    "Bon", "Tob", "Lil", "Lys", "Tal", "Urs", "Lou", "Sim", "Fia", "Led", "Buc", "Sci", "Oly", "Moo", "Anh", "Naz", "Sar", "Dai", "Hal",
    "Kou", "Tro", "Sot", "Fot", "Juf", "Dag", "Lyr", "Ish", "Mna", "Sol", "Jun", "Mar", "Smi", "Cla", "Car", "Aur", "Guj", "Yan", "Iio",
    "Pep", "Noc", "Sop", "Cat", "Ned", "Zac", "Maj", "Ven", "Ini", "Jas", "Ale", "Nuz", "Cen", "Asw", "Cle", "Mys", "Nat", "Hri", "Kir",
    "Ann", "Gra", "Kra", "Tah", "Cas", "Nom", "Lon", "Cir", "Che", "Shi", "Hyo", "Gan", "Gil", "Zen", "Znz", "Kar", "Bou", "Day", "Baa",
    "Bjo", "Bol", "Lec", "Ma\xef\xbd\x84", "Ara", "Hno", "Lin", "Ban", "Bre", "Qui", "Dra", "Coh", "Mhm", "Ver", "Gab", "Orp", "Kat",
    "Han"};

// How many pairs each log line names: a log line is cut at 4096 bytes.
constexpr size_t kPairsPerLine = 10;

// Table and field names (UTF-8), as Person.bin's schema spells them
constexpr const char* kTablePerson = "\xe5\x80\x8b\xe4\xba\xba";                                          // 個人
constexpr const char* kFieldName = "\xe5\x90\x8d\xe5\x89\x8d";                                            // 名前
constexpr const char* kFieldIdent = "\xe8\xad\x98\xe5\x88\xa5\xe5\xad\x90";                                // 識別子
constexpr const char* kFieldGender = "\xe6\x80\xa7\xe5\x88\xa5";                                          // 性別
constexpr const char* kFieldReuse = "\xe3\x82\xa2\xe3\x82\xbb\xe3\x83\x83\xe3\x83\x88\xe6\xb5\x81\xe7\x94\xa8";   // アセット流用
constexpr const char* kFieldOriginal = "\xe3\x82\xaa\xe3\x83\xaa\xe3\x82\xb8\xe3\x83\x8a\xe3\x83\xab";   // オリジナル
constexpr const char* kFieldAid = "\xe3\x82\xa2\xe3\x82\xbb\xe3\x83\x83\xe3\x83\x88\xe3\x83\x95\xe3\x83\xa9\xe3\x82\xb0";   // アセットフラグ

constexpr const char* kTableSkill = "\xe3\x82\xb9\xe3\x82\xad\xe3\x83\xab";                                     // スキル (and the field)
constexpr const char* kTableLearn = "\xe6\x8a\x80\xe8\x83\xbd\xe7\xbf\x92\xe5\xbe\x97";                         // 技能習得

// The second Eshmel ([fefw] randomize_eshmel, experimental; randomizer/units.py KASUMI_*). Eshmel's own slot is never replaced (the game
// hands the player's avatar settings to a look only through Eshmel's own record): a second Eshmel joins the pool as a look only, its
// parts drawn from the seed, under a look key of its own; every look entry with an AID_イシュマール alternative gets one for it beside
// it, the drawn parts already satisfied. Kumos (never placed on a map) joins as a slot only, so the pool stays one-to-one.
constexpr const char* kKasumiIdent = "Ksm";
constexpr const char* kKasumiMpid = "MPID_Kasumi";   // the hooded easter egg's name ID (Kasumi)
constexpr const char* kEshmelMpid = "MPID_Eshmel";   // a random draw's: each language's vanilla MPID_Ishmal text (ObeliskChamber_msg.cpp)
constexpr const char* kKasumiAid = "AID_\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x9f";                              // AID_カスミ
constexpr const char* kKasumiSlot = "Kon";
constexpr const char* kGeneralPrefix = "PID_\xe5\x86\xa5\xe5\xb0\x86_";   // PID_冥将_: the Underworld generals' speaker records
// Kumos's asset key (コン・ムー): he has no Underworld form, and gets one (as kUnderworldForms) while he is in. His own look is never
// handed out, but randomize_force may put it on someone (Lin=Kon).
constexpr const char* kKasumiSlotForm = "\xe3\x82\xb3\xe3\x83\xb3\xe3\x83\xbb\xe3\x83\xa0\xe3\x83\xbc";
constexpr const char* kEshmelAid = "AID_\xe3\x82\xa4\xe3\x82\xb7\xe3\x83\xa5\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\xab";   // AID_イシュマール
// AssetTable.bin names the asset and Martila parts share (randomizer_assets.cpp, randomizer_martila.cpp)
constexpr const char* kTableAssets = "\xe3\x82\xa2\xe3\x82\xbb\xe3\x83\x83\xe3\x83\x88\xe3\x83\x86\xe3\x83\xbc\xe3\x83\x96\xe3\x83\xab";   // アセットテーブル
constexpr const char* kFieldCond = "\xe6\x9d\xa1\xe4\xbb\xb6";                                       // 条件
constexpr const char* kFieldLook = "\xe5\xae\xb9\xe5\xa7\xbf";                                       // 容姿
constexpr const char* kPart3 = "3\xe9\x83\xa8";                     // 3部
// JID_無職 (no class), デフォルト衣装 (the personal outfit option; the game adds it in cutscenes, the hub and the theatre), デモ, 拠点
inline const char* const kOutfitGate[] = {"JID_\xe7\x84\xa1\xe8\x81\xb7", "\xe3\x83\x87\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xab\xe3\x83\x88\xe8\xa1\xa3\xe8\xa3\x85",
                                   "\xe3\x83\x87\xe3\x83\xa2", "\xe6\x8b\xa0\xe7\x82\xb9"};
// the outfit fields that move: 体モデル, 足音, 鎧(服)材質 (strings), 足跡エフェクト (a list)
inline const char* const kOutfitFields[] = {"\xe4\xbd\x93\xe3\x83\xa2\xe3\x83\x87\xe3\x83\xab", "\xe8\xb6\xb3\xe9\x9f\xb3",
                                     "\xe9\x8e\xa7(\xe6\x9c\x8d)\xe6\x9d\x90\xe8\xb3\xaa",
                                     "\xe8\xb6\xb3\xe8\xb7\xa1\xe3\x82\xa8\xe3\x83\x95\xe3\x82\xa7\xe3\x82\xaf\xe3\x83\x88"};
constexpr uint32_t kOutfitFieldSizes[] = {8, 8, 8, 16};
// Martila (randomizer/martila.py): Maria's asset key, her disguise's look and its chapter flag. Martila's look is Mahna's Part 3
// look (step 7 of edit_assets counts it: randomizer/assets.py PART3_EXTRA)
constexpr const char* kMahnaAid = "AID_\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\x8a";                         // AID_マーナ
constexpr const char* kMartilaLook = "\xe3\x83\x9e\xe3\x83\xab\xe3\x83\x86\xe3\x82\xa3\xe3\x83\xa9";         // マルティラ
constexpr const char* kMartilaFlag = "AID_\xe3\x83\x9e\xe3\x83\xab\xe3\x83\x86\xe3\x82\xa3\xe3\x83\xa9";     // AID_マルティラ
constexpr const char* kEshmel = "\xe3\x82\xa4\xe3\x82\xb7\xe3\x83\xa5\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\xab";         // イシュマール
constexpr const char* kEshmelHood =
    "AID_\xe3\x82\xa4\xe3\x82\xb7\xe3\x83\xa5\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\xab\xe3\x83\x95\xe3\x83\xbc\xe3\x83\x89";   // AID_イシュマールフード
const char* const kEshmelStory[] = {
    "AID_\xe3\x82\xa4\xe3\x82\xb7\xe3\x83\xa5\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\xab\xe6\xb5\xae\xe9\x81\x8a",   // AID_イシュマール浮遊 (floating)
    "!\xe3\x82\xa4\xe3\x82\xb7\xe3\x83\xa5\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\xab\xe6\x94\xaf\xe6\x8f\xb4",       // !イシュマール支援 (no shadow)
};
constexpr const char* kMale = "\xe7\x94\xb7";                // 男
constexpr const char* kFemale = "\xe5\xa5\xb3";              // 女
constexpr const char* kHead = "\xe9\xa0\xad\xe9\x83\xa8";    // 頭部 A-D (the creator's hairstyle)
constexpr const char* kBody = "\xe8\xba\xab\xe4\xbd\x93";    // 身体 A-E (outfit)
constexpr const char* kSkin = "\xe8\x82\x8c\xe8\x89\xb2";    // 肌色 1-12
constexpr const char* kHair = "\xe9\xab\xaa\xe8\x89\xb2";    // 髪色 1-16
constexpr const char* kHeads = "ABCD";
constexpr const char* kBodies = "ABCDE";
constexpr int kSkins = 12, kHairs = 16;
constexpr const char* kHoodWord = "\xe3\x83\x95\xe3\x83\xbc\xe3\x83\x89";                                   // フード
// The easter egg: 1 draw in kKasumiEggOdds is hooded, with the owner's own Eshmel (female, hairstyle B, outfit B, skin 2, hair 3)
constexpr uint64_t kKasumiEggOdds = 50;
constexpr uint64_t kKasumiSalt = 0x4B4153554D49ull;                                                         // "KASUMI"
// Its portraits (randomizer/rigs.py KASUMI_LOOK...). The game tints a portrait's ..._Skin, ..._Lip, ..._Hair slots only in Eshmel's rigs
// (a face name containing 015 or 016) and with the save's avatar colours, so Kasumi has a rig of her own: a copy of 015 or 016 in
// UI/Face/900 (add_runtime_copy) with her colours written into those slots, and portrait entries FID_カスミ, FID_カスミ冥闘士 using it.
constexpr const char* kKasumiLook = "\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x9f";                                 // カスミ
constexpr const char* kKasumiFace = "900";
// The Underworld portrait (FID_カスミ冥闘士) has a rig of its own, UI/Face/901: her colours baked into its texture, the tinted slots white.
// Only Eshmel's rigs clip (Hood_Clipping clips the head to the hood), and the game never draws them with an effect.
constexpr const char* kKasumiFaceUw = "901";

const char* const kRigFiles[] = {"atlas.zst", "bntx.zst", "skel.zst", "spdb"};
// Eshmel's voice code (+ M / F: AssetTable.bin ボイス, its lines in Levelup.msbt..., its clips in Sound/V_EN.bin...) and the second
// Eshmel's own, copies of Eshmel's of her sex (randomizer_quotes.cpp copy_lines, randomizer_voices.cpp)
constexpr const char* kEshmelVoice = "Ism0";
constexpr const char* kKasumiVoice = "Ksm0";

struct KasumiLook {
    std::string sex;         // 男 or 女
    char head = 'A', body = 'A';
    int skin = 1, hair = 1;
    bool hood = false;
    std::vector<std::string> terms() const {   // the avatar conditions it satisfies
        std::vector<std::string> t = {sex, std::string(kHead) + head, std::string(kBody) + body, kSkin + std::to_string(skin),
                                      kHair + std::to_string(hair)};
        if (hood) t.push_back(kEshmelHood);
        return t;
    }
    uint8_t gender() const { return sex == kMale ? 1 : 2; }
    std::string portrait() const { return std::string(kEshmel) + sex + head + (hood ? kHoodWord : ""); }   // the entry its own copies
    const char* mpid() const { return hood ? kKasumiMpid : kEshmelMpid; }   // Kasumi for the easter egg, Eshmel otherwise
    // her own voice code (Ksm0M / Ksm0F): Eshmel's lines and clips of her sex (eshmel_voice) copied, naming her slot as the speaker
    std::string voice() const { return std::string(kKasumiVoice) + (sex == kMale ? "M" : "F"); }
    std::string eshmel_voice() const { return std::string(kEshmelVoice) + (sex == kMale ? "M" : "F"); }
    std::string rig() const { return sex == kMale ? "015" : "016"; }
    // the skin of the rig its portrait shows: the Eshmel entry's face is <rig>_<head>HoodOff, or HoodOn with the hood
    std::string face_skin() const { return std::string(1, head) + (hood ? "HoodOn" : "HoodOff"); }
    std::string describe() const {
        return sex + " " + kHead + head + " " + kBody + body + " " + kSkin + std::to_string(skin) + " " + kHair + std::to_string(hair) +
               (hood ? std::string(" ") + kHoodWord : std::string());
    }
};

constexpr size_t kHeader = 0x20;
constexpr uint32_t kTableVersion = 0x20251201;

struct Settings {
    bool on = false;
    uint64_t seed = 0;
    std::string force;
    int eshmel = 0;   // randomize_eshmel: 0 off, 1 on, 2 hood (always the easter egg)
    bool diadems = false;   // randomize_diadems
    int spells = 0;         // randomize_spells: 0 off, 1 shuffle, 2 full (Full Rand.)
    bool spell_uses = false;   // randomize_spell_uses
    bool classes = false;      // randomize_classes
    int stats = 0, growths = 0;   // randomize_stats, randomize_growths: kStatsOff .. kStatsClass
    int personal = 0;             // randomize_personal: 0 off, 1 shuffle, 2 random
    int personal_fit = 0;         // randomize_personal_fit: 0 random, 1 class
    bool chests = false;          // randomize_chests
    bool shops = false;           // randomize_shops
    bool boxdrops = false;        // randomize_boxdrops
    bool gifts = false;           // randomize_gifts
    bool mapchests = false;       // randomize_mapchests
    bool townitems = false;       // randomize_townitems
    int arts = 0;                 // randomize_arts: 0 off, 1 shuffle, 2 full
    bool duels = false;           // randomize_duels
    bool subquests = false;       // randomize_subquests
    bool drops = false;           // randomize_enemydrops
    bool crates = false;          // randomize_crates
};
// randomize_stats / randomize_growths modes (randomizer/stats.py MODES)
constexpr int kStatsOff = 0, kStatsShuffle = 1, kStatsRedistribute = 2, kStatsRandom = 3, kStatsClass = 4;

// ---- the state one file's edit leaves for another's (defined in randomizer.cpp) ------------------------------------------------------
// The files are edited one at a time on the thread that builds the RomFS image, in path order, the late edits' files last
// (services/mods_dll.cpp add_runtime_edit): Person.bin (edit_person) makes the mapping and the bosses before AssetTable.bin, the quotes
// and the maps (late edits) read them; AssetTable.bin (edit_assets) works out the second Eshmel's colours before its rig's late files.
extern Settings g_set;
// The second Eshmel's look, drawn from the seed at install when randomize_eshmel is on (edit_person and edit_assets both use it)
extern KasumiLook g_kasumi;
// Its portrait colours [skin, lip, hair] (RGBA, 4 bytes; empty: none), read by edit_assets for its rig's skeleton (a later late edit)
extern std::string g_kasumi_colours[3];
extern bool g_kasumi_coloured;
// The mapping by asset key (AID_リンド -> AID_ソレル), made by edit_person for edit_assets (randomizer/units.py asset_swaps). Both run on
// the thread that builds the RomFS image, Person.bin first (edit_assets is a late edit).
extern std::unordered_map<std::string, std::string> g_swaps;
// Level-up speakers (randomizer/units.py speaker_renames): a replacement's lines name the slot that wears its look (クラプカ -> ライラー)
extern std::unordered_map<std::string, std::string> g_speakers;
// The speaker of the second Eshmel's lines (randomizer/units.py kasumi_speaker): the base PID of the slot that wears her; empty: none
extern std::string g_kasumi_speaker;
// The Underworld generals' speaker records that follow a replacement (randomizer/units.py generals): PID_冥将_カイ -> AID_カイ, the
// original character's asset key, for edit_assets step 8
extern std::unordered_map<std::string, std::string> g_generals;
extern bool g_mapped;
// Martila (randomizer/martila.py): the replacement of Maria's slot, its asset key and name ID (empty: none), made by edit_person; the
// look it plays Martila in (empty: none) and g_martila_ready, set by edit_assets for the late edits of the lines and Profile.bin, which
// follow AssetTable.bin in path order
extern std::string g_martila_aid, g_martila_mpid, g_martila_look;
extern bool g_martila_ready;
// Person.bin as edit_person left it (every part's edit), for the story gifts' receivers (randomizer_gifts.cpp); empty when not read
extern std::vector<uint8_t> g_person_final;

// ---- the container ----------------------------------------------------------------------------------------------------------------------
// Offsets are data offsets (from 0x20), as the file's pointers are. Every read is bounds-checked: a file that does not look right is left alone.
class Bin {
public:
    // why, when given: what is wrong with a file it refuses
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
            if (!has(ptrs_[i], 8)) return false;   // Grow writes at every pointer: none may be outside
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
    // The string a pointer field points to; nullptr when the field is null or points elsewhere.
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
    // NUL-terminated inside the file, or ""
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

// A flat table (depth 1) found by its label: its records and its schema
struct Table {
    uint64_t obj = 0, first = 0, schema = 0;   // the table object (its label's offset), its first record, its schema
    uint32_t rec_size = 0, count = 0, nfields = 0;
    uint64_t rec(uint32_t i) const { return first + uint64_t(rec_size) * i; }
};

// The schema is in the data and every field in its record
bool schema_fits(const Bin& b, const Table& t);
// Why the file an edit is on cannot be used (not laid out as its kind, or a table that does not fit it); empty: nothing wrong. run_part
// clears it before the edit and logs it after: "nothing to do in this file" is not damage and must not set it.
extern std::string g_damage;
std::vector<uint8_t> damaged(const std::string& why);   // sets it; empty, as the edits return a file they leave
bool find_table(const Bin& b, const char* name, Table* t);
// A field's offset in the record, when the schema has it with this size
bool find_field(const Bin& b, const Table& t, const char* name, uint32_t size, uint32_t* off);
// A field's offset by name and type ("u8", "s8": Job.bin and Person.bin name a rank and an aptitude the same)
bool find_typed_field(const Bin& b, const Table& t, const char* name, const char* type, uint32_t* off);

// A table of groups (depth 2) found by its label: its object, its schema and its groups (name, first row, rows)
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
// gamedata_bin.py tables(): a table of depth 1 or 2 by its label (randomizer_spells.cpp)
bool find_any_table(const Bin& b, const char* name, GroupTable* t);

// Tables and fields more than one part reads (UTF-8)
constexpr const char* kFieldForceMagic = "\xe5\xbc\xb7\xe5\x88\xb6\xe9\xad\x94\xe6\xb3\x95";   // 強制魔法 (forced magic)
constexpr const char* kTableItem = "\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0";   // アイテム
constexpr const char* kTablePlace = "\xe9\x85\x8d\xe7\xbd\xae";                          // 配置 (a map's placements)
const char* const kFieldCarry[] = {"\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0\xef\xbc\x91", "\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0\xef\xbc\x92", "\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0\xef\xbc\x93", "\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0\xef\xbc\x94", "\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0\xef\xbc\x95"};   // アイテム１ アイテム２ アイテム３ アイテム４ アイテム５
constexpr const char* kTableJob = "\xe5\x85\xb5\xe7\xa8\xae";   // 兵種 (Job.bin's classes; also Person.bin's class field)
constexpr const char* kFieldTier = "\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xaf";   // ランク
constexpr const char* kFieldStartItems = "\xe5\x88\x9d\xe6\x9c\x9f\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0";   // 初期アイテム
constexpr const char* kFieldForced = "\xe5\xbc\xb7\xe5\x88\xb6\xe3\x82\xb9\xe3\x82\xad\xe3\x83\xab";   // 強制スキル
constexpr const char* kFieldLearnLevel = "\xe3\x83\xac\xe3\x83\x99\xe3\x83\xab";   // レベル
constexpr const char* kFieldLearnKind = "\xe6\x8a\x80\xe8\x83\xbd\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\x97";   // 技能タイプ
constexpr const char* kFieldLearnRank = "\xe6\x8a\x80\xe8\x83\xbd\xe3\x83\xac\xe3\x83\x99\xe3\x83\xab";   // 技能レベル
constexpr const char* kListGeneric = "LID_\xe6\xb1\x8e\xe7\x94\xa8";   // LID_汎用
constexpr const char* kListNone = "LID_\xe7\x84\xa1\xe3\x81\x97";   // LID_無し
constexpr const char* kEnemySuffix = "_\xe6\x95\xb5";   // _敵
constexpr const char* kFieldArmy = "\xe8\xbb\x8d";   // 軍
constexpr const char* kFieldPlaceX = "\xe9\x85\x8d\xe7\xbd\xae" "X";   // 配置X
constexpr const char* kFieldPlaceZ = "\xe9\x85\x8d\xe7\xbd\xae" "Z";   // 配置Z
constexpr const char* kFieldItemKind = "\xe7\xa8\xae\xe9\xa1\x9e";   // 種類
constexpr const char* kFieldUse = "\xe7\x94\xa8\xe9\x80\x94";   // 用途
constexpr const char* kFieldFlags = "\xe3\x83\x95\xe3\x83\xa9\xe3\x82\xb0";   // フラグ
constexpr const char* kUpgradeMark = "\xef\xbc\x8b";   // ＋ (a forged copy: IID_鉄の剣＋１)
constexpr uint8_t kWeaponKinds = 5;   // Item.bin 種類 0-4: sword, lance, axe, bow, gauntlets (= the first five types)
constexpr const char* kTableDraw = "\xe6\x8a\xbd\xe9\x81\xb8";   // 抽選
constexpr const char* kFieldIcon = "\xe8\xa1\xa8\xe7\xa4\xba\xe3\x82\xa2\xe3\x82\xa4\xe3\x82\xb3\xe3\x83\xb3";   // 表示アイコン
const char* const kFieldDrop[] = {"\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x91", "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x92", "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x93", "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x94", "\xe8\x90\xbd\xe4\xb8\x8b\xef\xbc\x95"};   // 落下１ 落下２ 落下３ 落下４ 落下５
// Person.bin's rank fields, in the order of the types (randomizer/classes.py PERSON_RANKS)
const char* const kClassPersonRanks[] = {"\xe5\x89\xa3", "\xe6\xa7\x8d", "\xe6\x96\xa7", "\xe5\xbc\x93", "\xe6\xa0\xbc\xe9\x97\x98", "\xe9\xbb\x92\xe9\xad\x94", "\xe7\x99\xbd\xe9\xad\x94", "\xe7\x89\xb9\xe6\xae\x8a", "\xe6\xad\xa9\xe5\x85\xb5", "\xe9\xa8\x8e\xe9\xa6\xac", "\xe9\x87\x8d\xe8\xa3\x85", "\xe9\xa3\x9b\xe8\xa1\x8c", "\xe6\x8c\x87\xe6\x8f\xae"};   // 剣 槍 斧 弓 格闘 黒魔 白魔 特殊 歩兵 騎馬 重装 飛行 指揮

struct PersonTable : Table {
    uint32_t f_name = 0, f_ident = 0, f_gender = 0, f_reuse = 0, f_aid = 0, f_orig = 0;
};

bool find_person(const Bin& b, PersonTable* t, std::string* why);

// ---- growing a container: tools/gamedata/gamedata_edit.py Editor, step for step (both must give the same bytes) -------------------------
// insert() puts raw bytes into the data at a data offset; every pointer-list entry, pointer value and label at or after it moves.
// set_ptr() makes a u64 a pointer, to a data offset or to a string (reused from the pool when there, else appended in first-use order);
// new pointers go after the file's own in the pointer list (which the files keep unsorted). build() lays it all out again: pointers
// into the strings move with the pool.
class Grow {
public:
    // `d` is a file Bin::open accepted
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
    // copy_ptr for each (at, from), every source read before any is written
    void copy_ptrs(const std::vector<std::pair<uint64_t, uint64_t>>& pairs) {
        std::vector<Val> vals;
        for (const auto& p : pairs) vals.push_back(vals_.at(p.second));
        for (size_t i = 0; i < pairs.size(); ++i) put(pairs[i].first, vals[i]);
    }
    // the u64 at `at` is no longer a pointer (it leaves the pointer list; its bytes stay)
    void clear_ptr(uint64_t at) {
        if (vals_.erase(at)) order_.erase(std::find(order_.begin(), order_.end(), at));
    }
    bool is_ptr(uint64_t at) const { return vals_.count(at) != 0; }   // the u64 at `at` is a pointer now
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
        uint64_t v = 0;      // a data offset (Data) or an offset into the pool (Pool)
        std::string text;    // New: a string appended to the pool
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
    std::vector<uint64_t> order_;                          // pointer offsets, in pointer-list order
    std::unordered_map<uint64_t, Val> vals_;
    std::vector<std::pair<uint32_t, uint32_t>> labels_;    // the file's: (data offset, name offset in the pool)
    std::vector<std::pair<uint64_t, std::string>> new_labels_;
    std::unordered_map<std::string, size_t> index_;        // text -> its first occurrence in the pool
    std::vector<std::string> new_strings_;
};

// ---- shared helpers (randomizer_bin.cpp) -----------------------------------------------------------------------------------------------
std::string lower_nospace(const std::string& s);
std::string lower(std::string s);                 // ASCII letters only
std::string file_path(const NxModFile* file);     // "GameData/x/y.bin", without the leading slash
std::string rel_path(const NxModFile* file);      // the same without "GameData/"
// a name with each of its _-separated parts that is src replaced by dst; *has: there is one
std::string swap_part(const std::string& name, const std::string& src, const std::string& dst, bool* has);
// a forged copy's plain key and its level (randomizer/gifts.py split_level(): IID_鉄の剣＋３ -> IID_鉄の剣, 3); any other key: itself, 0
std::pair<std::string, int> split_level(const std::string& key);
template <typename T>
T floor_div(T a, T b) {   // rounded down, as Python's //
    return a / b - (a % b != 0 && (a < 0) != (b < 0) ? 1 : 0);
}
std::string trim(const std::string& s);
uint64_t splitmix64(uint64_t& s);
uint64_t fnv1a64(const std::vector<uint8_t>& d);
// The file with these pointer fields pointing at strings, appended to its pool when new (Grow)
std::vector<uint8_t> with_strings(const std::vector<uint8_t>& d, const std::vector<std::pair<uint64_t, std::string>>& fields);

// Every edit is registered with this (add_runtime_edit's match, fn and late): a damaged GameData file is logged once with the features
// that wanted it, and an error in fn is logged and leaves the file without that edit. what: the features fn is for.
bool add_edit(bool (*match)(const std::string& key), void (*fn)(const NxModFile* file, void*), std::set<std::string> what, bool late = false);

// ---- what one part calls in another --------------------------------------------------------------------------------------------------
// randomizer.cpp: the unit swap and the second Eshmel
KasumiLook draw_kasumi(uint64_t seed, bool hood);
std::vector<std::vector<std::string>> kasumi_alternatives(const std::vector<std::vector<std::string>>& alts, const KasumiLook& look);
bool match_person(const std::string& key);
void edit_person(const NxModFile* file, void*);
// randomizer_martila.cpp: Martila played by Maria's replacement, and Mahna's Part 3 look (randomizer/martila.py)
std::vector<uint8_t> assets_martila(const std::vector<uint8_t>& d, const std::string& rep, size_t* added, std::string* rep_change);
std::string martila_look(const std::vector<uint8_t>& d, const std::string& aid);
std::vector<uint8_t> martila_lines(const std::vector<uint8_t>& d, const std::string& look, int* lines, int* faces);
bool is_martila_file(const std::string& lower);
bool match_profile(const std::string& key);
void edit_profile(const NxModFile* file, void*);
// A pool character as its base record (vanilla Person.bin) has it: what a replacement hands over (randomizer/units.py Character)
struct Character {
    std::string ident, key, mpid, aid;   // aid: the model's asset key, AID_カイ
    uint64_t name_ptr = 0, aid_ptr = 0, key_ptr = 0;
    uint8_t gender = 0;
    bool kasumi = false;   // the second Eshmel: no record; its name and model are strings the file does not have yet (mpid, aid)
    std::string label() const {
        std::string m = mpid;
        if (m.rfind("MPID_", 0) == 0) m.erase(0, 5);
        return ident + "(" + m + ")";
    }
};
std::vector<Character> characters(const Bin& b, const PersonTable& t);
// randomizer_diadems.cpp
using Draws = std::vector<std::pair<std::string, std::vector<std::string>>>;   // identifier -> its Diadems, in the order drawn
extern Draws g_diadems;          // drawn at install when randomize_diadems is on
extern std::string g_treasure;   // the Drake's treasures' Diadem, drawn with them
std::string draw_treasure(uint64_t seed);
Draws draw_diadems(uint64_t seed, const std::vector<std::string>& idents, const std::string& treasure);
void log_diadems(uint64_t seed, const Draws& draws, const std::string& treasure);
std::vector<uint8_t> apply_diadems(const std::vector<uint8_t>& d, const Draws& draws, const std::string& treasure, size_t* changed);
void edit_item_diadems(const NxModFile* file, void*);
bool match_growth(const std::string& key);
void edit_growth(const NxModFile* file, void*);
bool match_skill(const std::string& key);
void edit_skill(const NxModFile* file, void*);
// randomizer_spells.cpp
std::string spell_mode_name(int mode);
// new_only (the classes, with randomize_spells off): only the new lists, drawn as shuffle, on their characters' records
std::vector<uint8_t> apply_growth_spells(const std::vector<uint8_t>& d, uint64_t seed, int mode, bool kasumi, bool* changed,
                                         bool new_only = false);
std::vector<uint8_t> apply_person_spells(const std::vector<uint8_t>& d, uint64_t seed, bool kasumi, bool* changed, bool new_only = false);
bool match_item(const std::string& key);
void edit_item(const NxModFile* file, void*);
bool match_dispos(const std::string& key);
void edit_dispos(const NxModFile* file, void*);
uint64_t fnv1a64_str(const std::string& s);
std::vector<std::string> forced_attack_spells();                 // the low-tier black spells, as items (every one attacks)
std::vector<std::string> spell_new_idents(bool kasumi);          // the pool characters with no spell list (and Kumos's slot)
std::string spell_rank_name(unsigned rank);                      // "E" .. "S+" (技能レベル 1-12)
bool has_attack_spell(const std::vector<std::string>& items);    // a black spell that attacks is among these items
// A data[] field's strings ("" for a null element)
std::vector<std::string> str_array(const Bin& b, uint64_t at);
// randomizer/spells.py write_arrays(): each (field, strings) points at a new data[] array at the end of the data, `end`
void write_arrays(Grow& e, uint64_t end, const std::vector<std::pair<uint64_t, std::vector<std::string>>>& arrays);
// randomizer_classes.cpp
bool match_job(const std::string& key);
void edit_job(const NxModFile* file, void*);
void read_class_weapons(const uint8_t* d, size_t n);   // edit_item hands it Item.bin as it loads
std::vector<uint8_t> apply_person_classes(const std::vector<uint8_t>& d, uint64_t seed, bool kasumi, bool* changed);
extern bool g_class_records_known;
// name: the map's file name (SC11_05.bin), for its story stage
// counts: weapons drawn, drops added, mounts removed, slots changed for a 2x2 class, weapons swapped for items, those items dropping
std::vector<uint8_t> apply_dispos_classes(const std::vector<uint8_t>& d, uint64_t seed, size_t counts[6], const std::string& name);
std::vector<std::string> class_idents(bool kasumi);   // the pool, Eshmel, Kumos's slot while the second Eshmel is in
std::vector<std::string> boss_idents();               // the named bosses outside the pool with an identifier (classes.py BOSS_IDENTS)
std::vector<std::string> boss_keys();                 // boss_idents, then the one-off boss records by PID (classes.py boss_keys)
bool class_mounted(const std::string& key);           // a class with a mount, or a dismounted twin
// the weapon types a record's class on it can wield (classes.py wield_kinds); empty when its class is none or Job.bin and Item.bin
// were not read
std::vector<size_t> record_wield_kinds(const Bin& b, const Table& t, uint64_t rec);
bool stats_class_line(uint64_t seed, const std::string& ident, bool female, std::vector<std::string>* line, std::vector<size_t>* boons,
                      std::vector<size_t>* banes);
bool stats_person_traits(const Bin& b, const Table& t, uint64_t rec, std::vector<size_t>* boons, std::vector<size_t>* banes);
bool stats_line_types(const std::vector<std::string>& line, std::vector<size_t>* needed, std::vector<size_t>* used);
void edit_growth_plans(const NxModFile* file, void*);   // the class plans: a late edit of Growth.bin, after Person.bin
// the story gifts (randomizer/gifts.py): a receiver's base record as the other parts left Person.bin
struct GiftReceiver {
    std::string job;
    uint8_t ranks[13] = {};          // randomizer/classes.py PERSON_RANKS
    std::vector<size_t> boons;
    std::set<std::string> owned;     // the plain forms of the items it joins with (starting items): a gift is never one of them
};
bool gift_classes_known();          // Job.bin and Item.bin were read
void gift_receivers(const std::vector<uint8_t>& person, std::unordered_map<std::string, GiftReceiver>* out,
                    std::unordered_map<std::string, std::string>* idents);
std::string gift_weapon(uint64_t& s, const GiftReceiver& r, int level);   // "" when its class is unknown or no weapon fits
std::string supply_weapon(uint64_t& s, const std::string& base, int level, uint8_t min_range,
                          const std::unordered_map<std::string, uint8_t>& range);   // "" when it stays
// randomizer/asf.py set_count(): a script (decompressed) with every count `old` pushed before constant `text` pushed as `now`
std::vector<uint8_t> asf_set_count(const std::vector<uint8_t>& d, const std::string& text, uint32_t old, uint32_t now, size_t* n);
int job_tier(const std::string& key);
std::string class_name(const std::string& key);   // a class's English name (randomizer/classes.py class_name)
// the duels (randomizer/duels.py): what they draw from Job.bin and Item.bin
bool duel_classes_known();   // Job.bin and Item.bin were read
std::vector<std::string> duel_classes(int tier, size_t kind, bool female);   // duels.py duel_classes()
std::vector<uint8_t> class_least(const std::string& job);   // its least ranks (classes.py PERSON_RANKS order); empty when unknown
std::string first_class_weapon(const std::vector<std::string>& items);   // the first that is a weapon (classes.py is_weapon), or ""
int weapon_band(const std::string& key);   // its rank need in its own type; -1 when unknown
std::string duel_weapon(uint64_t& s, size_t kind, const std::unordered_map<std::string, size_t>& thrown, bool throw_only, int band,
                        int level, const std::vector<uint8_t>& ranks);   // duels.py duel_weapon(); "" when none fits
uint8_t stage_of(int part, int chapter);         // randomizer/classes.py stage_of(): a part's and chapter's story stage
int upgrade_level(uint64_t& s, uint8_t stage);   // an upgrade level drawn by the stage's odds (4: "4 and up")
bool line_mounted(const std::vector<std::string>& line);
// randomizer_personal.cpp
const char* personal_mode_name(int mode);
int personal_mode();   // the ini keys randomize_personal, randomize_personal_fit
int personal_fit();
std::vector<uint8_t> apply_person_personal(const std::vector<uint8_t>& d, uint64_t seed, bool kasumi, bool* changed);
void edit_growth_personal(const NxModFile* file, void*);   // a late edit of Growth.bin, after Person.bin
void edit_skill_personal(const NxModFile* file, void*);    // the single skills' personal copies (Skill.bin)
// randomizer_stats.cpp
const char* stats_mode_name(int mode);
int stats_mode(const std::string& key);   // an ini key's mode (randomize_stats, randomize_growths)
void read_stat_jobs(const uint8_t* d, size_t n);   // edit_job hands it Job.bin as it loads (the class-based mode)
std::vector<uint8_t> apply_person_stats(const std::vector<uint8_t>& d, uint64_t seed, bool kasumi, bool* changed);
// randomizer_arts.cpp
int art_mode();                       // the ini key randomize_arts
std::string art_mode_name(int mode);
std::vector<uint8_t> apply_person_arts(const std::vector<uint8_t>& d, uint64_t seed, int mode, bool kasumi, bool* changed);
void edit_growth_arts(const NxModFile* file, void*);   // a late edit of Growth.bin, after Person.bin (the plan)
bool match_tutorial_script(const std::string& key);
void edit_tutorial_script(const NxModFile* file, void*);   // Smyrnos's boost tutorial: its shard gift (Script/hub/Hub_000_DIT.bin.zst)
size_t art_catalogue_size();   // randomizer/arts.py CATALOGUE: its i-th art's name after SID_, weapon and English name
void art_catalogue(size_t i, std::string* name, int* kind, std::string* english);
// randomizer_duels.cpp
// the catalogue arts the duels teach with randomize_arts on (randomizer/duels.py avoid_arts): taught nowhere else
std::vector<std::string> duel_avoid_arts(uint64_t seed);
void read_duel_items(const uint8_t* d, size_t n);   // edit_item hands it Item.bin as it loads (the throwing weapons)
// the duelists' draws and records; vanilla: Person.bin as it loads (the characters' own looks, the duelists' own classes and weapons)
std::vector<uint8_t> apply_person_duels(const std::vector<uint8_t>& d, const Bin& vanilla, const PersonTable& vt, bool* changed);
void edit_skill_duels(const NxModFile* file, void*);   // the hidden arts (Skill.bin, after Person.bin)
bool match_duel_map(const std::string& key);
void edit_duel_map(const NxModFile* file, void*);      // a late edit of Dispos/DB_0N.bin, after Person.bin
bool match_duel_msg(const std::string& key);
void edit_duel_msg(const NxModFile* file, void*);      // a late edit of Msg/<language>/SubQuest.msbt.zst
// PID -> the weapon type its forced combat arts were drawn in (apply_person_arts -> apply_dispos_classes: that boss carries one)
extern std::unordered_map<std::string, int> g_art_kinds;
// randomizer_items.cpp
void edit_item_pool(const NxModFile* file, void*);   // reads the item pool from Item.bin as it loads (no edit)
bool match_hub_dispos(const std::string& key);
void edit_chests(const NxModFile* file, void*);      // a late edit of a HubDispos file, after Item.bin
void edit_fixed_boxes(const NxModFile* file, void*); // a late edit of a HubDispos file, after the chests' edit
void edit_shops(const NxModFile* file, void*);       // Item.bin's shops, after the spells' Item.bin edit
void edit_item_unbound(const NxModFile* file, void*);   // Item.bin: the lords' own weapons' unbound copies, after the shops' edit
bool match_dungeon(const std::string& key);
void edit_boxes(const NxModFile* file, void*);       // a late edit of Dungeon.bin (before Item.bin in path order)
bool match_hub(const std::string& key);
void edit_town_items(const NxModFile* file, void*);  // a late edit of Hub.bin (before Item.bin in path order)
bool pool_known();
std::string pool_draw(uint64_t& s);                   // a weapon or another item, half and half (ItemPool.draw)
std::string pool_chest(uint64_t& s);                  // a chest's item (ItemPool.chest_draw: no materials, no valuables)
std::string pool_weighted(uint64_t& s);               // the weighted draw (ItemPool.weighted)
// the weighted draw by these per mille (kWeights' order: weapons, equipment, consumables, materials, valuables, class items)
std::string pool_weighted_by(uint64_t& s, const uint32_t (&weights)[6]);
bool pool_class_item(const std::string& key);          // one of the pool's class items (ItemPool.classes)
bool pool_is_key(const std::string& key);             // a key item (ItemPool.is_key)
bool pool_material(const std::string& key);           // in the materials pool (ItemPool.materials)
std::string pool_anything(uint64_t& s);               // anything at all: the weighted draw (gifts.py draw_anything)
std::string pool_weapon_at(uint64_t& s, int level);   // a pool weapon at an upgrade level
int pool_kind(const std::string& key);                // Item.bin 種類, 255 for no item
std::string pool_same_group(uint64_t& s, const std::string& key);   // "" when the item is in no pool group
const std::vector<std::string>& pool_weapons();       // the pool's lists, in file order (ItemPool.weapons, others, materials)
const std::vector<std::string>& pool_others();
const std::vector<std::string>& pool_materials();
int pool_use(const std::string& key);                 // Item.bin 用途, 255 for no item
int pool_rank(const std::string& key);                // its highest rank need, 0 for no item
bool pool_special(const std::string& key);            // a legendary, relic, lord's own or unpriced (Dark) weapon
std::string pool_copy(const std::string& key, int level);   // a pool weapon's forged copy, "" for none
// ---- crates (randomizer_crates.cpp) ----------------------------------------------------------------------------------------------------
void edit_crates(const NxModFile* file, void*);       // Item.bin's crate groups (抽選), after the shops' edit
// randomizer_classes.cpp, for the enemy drops
bool drop_tables_known();                              // Job.bin and Item.bin's weapons were read
int drop_fighting_slot(const std::string& job, const std::vector<std::string>& items);   // drops.py fighting_slot(), -1 for none
bool drop_never(const std::string& key);              // drops.py never_drops(): a lord's own weapon or a story variant
std::string class_record_job(const std::string& pid);   // the class randomize_classes drew for a record, "" for none
const std::vector<std::string>& boss_records();       // the one-off named boss records (classes.py BOSS_RECORDS)
// randomizer_drops.cpp
void read_person_drops(const NxModFile* file, void*);   // Person.bin as it loads: the named characters, each record's class
bool drops_known();                                    // read_person_drops() ran
// a map after the spells' and the classes' edits (`d`; `vanilla`: as the game has it; `name`: its file name); counts: weapons now
// dropping, items given
std::vector<uint8_t> apply_dispos_drops(const std::vector<uint8_t>& vanilla, const std::vector<uint8_t>& d, uint64_t seed,
                                        const std::string& name, size_t counts[2]);
// randomizer_subquests.cpp
bool match_subquest(const std::string& key);
void edit_subquests(const NxModFile* file, void*);     // a late edit of Subquest.bin, after Item.bin (the pool)
// randomizer_gifts.cpp
bool match_gift_script(const std::string& key);
void edit_gift_script(const NxModFile* file, void*);   // the scripts' listed constants
void edit_gift_items(const NxModFile* file, void*);    // reads Item.bin's outer ranges as it loads (no edit)
bool match_gift_table(const std::string& key);
void edit_gift_table(const NxModFile* file, void*);    // a late edit of Facility, Growth, Reward, SideStory.bin
// randomizer_assets.cpp
bool match_assets(const std::string& key);
void edit_assets(const NxModFile* file, void*);
// the hooded second Eshmel's glowing head (a copy of her plain one, Character/HD/KsmF01): registers the copies and the edit
void add_kasumi_eyes();
bool match_kasumi_eyes(const std::string& key);
void edit_kasumi_eyes(const NxModFile* file, void*);
// randomizer_rigs.cpp
bool match_eye_rig(const std::string& key);
void edit_eye_rig(const NxModFile* file, void*);
bool match_kasumi_rig(const std::string& key);
bool match_kasumi_late(const std::string& key);
void edit_kasumi_rig(const NxModFile* file, void*);
// randomizer_quotes.cpp
bool match_quotes(const std::string& key);
void edit_quotes(const NxModFile* file, void*);
// randomizer_voices.cpp
bool match_voices(const std::string& key);
void edit_voices(const NxModFile* file, void*);
// her voice events (Sound/Data/Voice/data_sound_V_System_*.elf.zst): randomizer/voices.py add_events()
uint64_t sound_key(const std::string& name);
std::vector<uint8_t> add_events(const std::vector<uint8_t>& d, const std::string& src, const std::string& dst, int* events_n,
                                int* voices_n);
bool match_voice_events(const std::string& key);
void edit_voice_events(const NxModFile* file, void*);

}  // namespace nxrt::games::ObeliskChamber::randomizer
