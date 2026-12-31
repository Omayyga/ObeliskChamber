// >> second records of the recruitable characters and five more ([rand] randomize_bal), made from the finished files after every other part <<
#include <zstd.h>

#include <sstream>
#include <stdexcept>

#include "../randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

namespace {
// >> the recruitable characters of the pool, by the Master class their level-up plan ends in <<
constexpr const char* kMasters[][2] = {
    {"JID_\xe3\x82\xbd\xe3\x83\xbc\xe3\x83\x89\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", "Max Dit Lou Naz Guj Gra"},   // JID_ソードマスター [Swordmaster]
    {"JID_\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc\xe3\x82\xa2\xe3\x83\xbc\xe3\x83\x81", "Pet Lil Ini Asw"},   // JID_マスターアーチ [Bow Adept]
    {"JID_\xe3\x83\x9b\xe3\x83\xbc\xe3\x83\xaa\xe3\x83\xbc\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xb5\xe3\x83\xbc", "Hur Esm Seo Kra"},   // JID_ホーリーランサー [Sentinel]
    {"JID_\xe3\x83\x8f\xe3\x82\xa4\xe3\x82\xa8\xe3\x83\x94\xe3\x82\xbf\xe3\x83\x95", "Bon Sci Cle"},   // JID_ハイエピタフ [High Savant]
    {"JID_\xe3\x83\x9c\xe3\x82\xa6\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x88", "Hal"},   // JID_ボウナイト [Bow Knight]
    {"JID_\xe3\x82\xb7\xe3\x83\xa3\xe3\x83\x89\xe3\x83\xbc\xe3\x82\xb7\xe3\x83\xbc\xe3\x82\xab\xe3\x83\xbc", "Die Urs Led Pep Nuz Kir"},   // JID_シャドーシーカー [Shadow Seeker]
    {"JID_\xe3\x83\x88\xe3\x83\xaa\xe3\x83\x83\xe3\x82\xaf\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", "Tal"},   // JID_トリックスター [Trickster]
    {"JID_\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", "Bel Mic Sim Dai Zac Maj Tah"},   // JID_バトルマスター [Battlemaster]
    {"JID_\xe3\x83\x95\xe3\x82\xa9\xe3\x83\xbc\xe3\x83\x88\xe3\x83\xac\xe3\x82\xb9", "Gol Jas"},   // JID_フォートレス [Castle Knight]
    {"JID_\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe3\x83\xa2\xe3\x83\xb3\xe3\x82\xaf", "Moo Tro Noc"},   // JID_バトルモンク [War Monk]
    {"JID_\xe3\x83\x89\xe3\x83\xab\xe3\x82\xa4\xe3\x83\x89", "Dan Fab Anh Kou Mys"},   // JID_ドルイド [Druid]
    {"JID_\xe3\x83\xaf\xe3\x82\xa4\xe3\x82\xba\xe3\x83\x9e\xe3\x83\xb3", "Tia Orh Oly Sar Sop"},   // JID_ワイズマン [Wiseman]
    {"JID_\xe8\xa6\x9a\xe8\x80\x85", "Yan"},   // JID_覚者 [Awakened]
    {"JID_\xe3\x82\xaa\xe3\x83\xaa\xe3\x83\x8f\xe3\x83\xab\xe3\x83\x87\xe3\x82\xa3\xe3\x82\xa2", "Kai Gat Iio Hri"},   // JID_オリハルディア [Orichaldia]
    {"JID_\xe3\x82\xb0\xe3\x83\xac\xe3\x83\xbc\xe3\x83\x88\xe3\x83\x8a\xe3\x82\xa4\xe3\x83\x88", "Tob Buc Nat"},   // JID_グレートナイト [Great Knight]
    {"JID_\xe3\x82\xbb\xe3\x83\xbc\xe3\x83\xac", "Nin"},   // JID_セーレ [Seere]
    {"JID_\xe3\x83\xb4\xe3\x82\xa1\xe3\x83\xab\xe3\x82\xad\xe3\x83\xa5\xe3\x83\xaa\xe3\x82\xa6\xe3\x83\xa0", "Fia"},   // JID_ヴァルキュリウム [Valkyrium]
    {"JID_\xe3\x83\x90\xe3\x82\xa4\xe3\x83\xb4\xe3\x83\xbb\xe3\x82\xab\xe3\x83\x8f", "Ned"},   // JID_バイヴ・カハ [Badhbh Cath]
    {"JID_\xe8\x81\x96\xe5\xa4\xa9\xe7\xbf\xbc\xe5\x85\xb5", "Lor Cat Ale"},   // JID_聖天翼兵 [Celestial Trooper]
    {"JID_\xe3\x83\x89\xe3\x83\xa9\xe3\x82\xb4\xe3\x83\xb3\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc", "Set Lys"},   // JID_ドラゴンマスター [Bau Lord]
    {"", "Ven"},   // his plan ends below it

    // >> five who can't be recruited; they come after the others, the last two together <<
    {"JID_\xe3\x83\x8f\xe3\x82\xa4\xe3\x82\xa8\xe3\x83\x94\xe3\x82\xbf\xe3\x83\x95", "Lin"},   // JID_ハイエピタフ [High Savant]
    {"", "Bjo Lyr Ish Gan"},
};
constexpr size_t kIdents = 69, kRecruits = 64, kPair = 67;
constexpr size_t kClasses = 20;   // the first lines of kMasters
constexpr const char* kStrong = "SID_\xe5\xbc\xb7\xe6\x95\xb5";   // SID_強敵 [formidable foe]; the icon by the portrait and more experience, no stats
constexpr uint8_t kNamedDeath = 3;   // as the named ones there; a soldier has 0
constexpr const char* kPidPrefix = "PID_SC00_15_Bal_";
constexpr const char* kGroup = "Bal";
constexpr const char* kMark = "Bal_";
constexpr int kDead = 5;   // game::force::Dead

// >> who can have a row of their own in the script, and its number <<
struct Lord {
    const char *ident, *name;
    int gate;
};
constexpr Lord kLords[] = {
    {"Dit", "\xe3\x83\x87\xe3\x82\xa3\xe3\x83\xbc\xe3\x83\x88\xe3\x83\xaa\xe3\x83\x92", 2},   // ディートリヒ [Dietrich]
    {"Bel", "\xe3\x83\x99\xe3\x83\xab\xe3\x83\x88\xe3\x83\xa9\xe3\x83\xb3", 3},   // ベルトラン [Bertrand]
    {"Tal", "\xe3\x82\xbf\xe3\x83\xaa\xe3\x83\xa0\xe3\x83\xbc\xe3\x83\xb3", 4},   // タリムーン [Tal]
    {"Seo", "\xe3\x82\xbb\xe3\x82\xaa\xe3\x83\x89\xe3\x83\xa9", 5},   // セオドラ [Theodora]
    {"Kai", "\xe3\x82\xab\xe3\x82\xa4", 6},   // カイ [Cai]
    {"Led", "\xe3\x83\xac\xe3\x83\x80", 7},   // レダ [Leda]
    {"Anh", "\xe3\x82\xa2\xe3\x83\x8a\xe3\x83\x88\xe3\x83\xaa\xe3\x82\xa2", 8},   // アナトリア [Anatolia]
    {"Sar", "\xe3\x82\xb5\xe3\x83\xa9\xe3\x83\xb3", 8},   // サラン [Sha Lan]
};
constexpr const char* kHostile = "\xe6\x95\xb5\xe5\xaf\xbe_";   // 敵対_ [hostile]
constexpr const char* kCleared[] = {"\xe7\xac\xac", "\xe9\x96\x80\xe3\x82\xaf\xe3\x83\xaa\xe3\x82\xa2"};   // 第N門クリア [gate N cleared]
constexpr const char* kEffect = "Bmap_Summon_Hades_Hit";
constexpr const char* kFlags[] = {"DisposFlag_Focus", "DisposFlag_Warp", "DisposFlag_Summon", "DisposFlag_Covered"};

constexpr const char* kFieldMove = "\xe7\xa7\xbb\xe5\x8b\x95";   // 移動 [movement]
constexpr const char* kPlainWhen = "AI_AC_Everytime";
constexpr const char* kPlainAttack = "AI_AT_Attack";
constexpr const char* kPlainMove = "AI_MV_Hero";
constexpr const char* kHeals[] = {"AI_AT_HealToAttack", "1"};

struct Fighter {
    std::string ident, key, pid, job;   // key: their own record's
    uint64_t rec = 0;
    std::vector<std::string> items;
};
std::vector<Fighter> fighters;
bool rowsKnown = false;

bool drawFighters(const Bin& b, const PersonTable& t) {
    fighters.clear();
    for (const auto& [own, idents] : kMasters) {
        std::istringstream names(idents);
        for (std::string ident; names >> ident;) {
            Fighter x{ident, "", kPidPrefix + std::to_string(fighters.size()), g_set.classes ? "" : own, 0, {}};
            for (uint32_t i = 0; i < t.count && !x.rec; ++i) {
                const uint64_t rec = t.rec(i);
                const char* name = b.string(rec + t.f_ident);
                if (name && ident == name && b.is_ptr(rec + t.f_aid) && !b.is_ptr(rec + t.f_reuse)) x.rec = rec;
            }
            const char* key = x.rec ? b.string(x.rec + 8) : nullptr;
            if (!key) return false;
            x.key = key;
            if (!balKit(g_set.seed, ident, b.u8(x.rec + t.f_gender) == 2, &x.job, &x.items)) return false;
            fighters.push_back(std::move(x));
        }
    }
    if (fighters.size() != kIdents) return false;

    // >> behind them, each recruitable one again in every Master class, for the class the player gave them <<
    for (size_t who = 0; who < kRecruits; ++who)
        for (size_t k = 0; k < kClasses; ++k) {
            Fighter x = fighters[who];
            x.pid = kPidPrefix + std::to_string(fighters.size()), x.job = kMasters[k][0], x.items.clear();
            if (!balKit(g_set.seed, x.ident, false, &x.job, &x.items)) return false;
            fighters.push_back(std::move(x));
        }
    return true;
}

void report(const NxModFile* file, const char* name, const std::vector<uint8_t>& out) {
    NXLOG_I(kTag, "randomizer: %s: bal: %zu rows added (fnv1a64 %016" PRIx64 ")", name, fighters.size(), fnv1a64(out));
    file->replace(file, out.data(), out.size());
}

void addPeople(const NxModFile* file, void*) {
    Bin b;
    PersonTable t;
    std::string why;
    uint32_t f_class = 0, f_profile = 0, f_variant = 0, f_skills = 0, f_death = 0;
    uint64_t src = 0;
    fighters.clear();
    if (!placeTables() || !b.open(file->data, file->size) || !find_person(b, &t, &why) || !find_field(b, t, kTableJob, 16, &f_class) ||
        !find_field(b, t, kFieldProfile, 16, &f_profile) || !find_field(b, t, kFieldVariant, 16, &f_variant) ||
        !find_field(b, t, kFieldForced, 16, &f_skills) || !find_field(b, t, kFieldDeath, 1, &f_death) ||
        !findRecord(b, t, kBaseRecord, &src) || !drawFighters(b, t)) {
        fighters.clear();
        damaged("what the second records are made from is missing");
        return;
    }

    std::vector<uint8_t> raw;
    for (size_t i = 0; i < fighters.size(); ++i)
        for (uint32_t o = 0; o < t.rec_size; ++o) raw.push_back(b.u8(src + o));
    const uint64_t at = t.rec(t.count), last = t.rec(t.count - 1);
    Grow e(file->data, file->size);
    e.set_u32(t.obj + 0x10, b.u32(t.obj + 0x10) + 0x10000u * static_cast<uint32_t>(fighters.size()));
    e.insert(at, raw);

    for (uint32_t i = 0; i < fighters.size(); ++i) {
        const Fighter& x = fighters[i];
        const uint64_t rec = at + uint64_t(t.rec_size) * i;
        std::vector<std::pair<uint64_t, uint64_t>> copies;
        for (uint32_t o = 0x18; o < t.rec_size; o += 8)
            if (b.is_ptr(src + o)) copies.push_back({rec + o, src + o});
        e.copy_ptrs(copies);
        e.set_u32(rec + 0x10, b.u32(last + 0x10) + 1 + i);
        e.set_u32(rec + 0x14, b.u32(last + 0x14) + 0x10000u * (1 + i));
        e.set_ptr(rec + 8, x.pid);
        e.add_label(rec, x.pid);

        for (const uint32_t off : {t.f_name, t.f_ident, t.f_aid, f_profile})
            if (b.is_ptr(x.rec + off)) e.copy_ptr(rec + off, x.rec + off);
        e.data()[rec + t.f_gender] = b.u8(x.rec + t.f_gender);
        e.data()[rec + f_death] = kNamedDeath;
        e.set_ptr(rec + f_class, x.job);
        e.clear_ptr(rec + f_variant);
        std::memset(e.data().data() + rec + f_variant, 0, 8);
    }

    std::vector<std::string> skills = str_array(b, src + f_skills);
    skills.push_back(kStrong);
    std::vector<std::pair<uint64_t, std::vector<std::string>>> arrays;
    for (size_t i = 0; i < fighters.size(); ++i) arrays.push_back({at + uint64_t(t.rec_size) * i + f_skills, skills});
    write_arrays(e, b.data_size() + uint64_t(t.rec_size) * fighters.size(), arrays);
    report(file, "Person.bin", e.build());
}

bool matchMap(const std::string& key) { return key == "/gamedata/dispos/sc00_15.bin"; }

bool isWave(const std::string& name) { return name.size() > 2 && name[name.size() - 2] == 'S' && name.back() >= '0' && name.back() <= '3'; }

// >> groups of one row, the pair's of two: the script's command places a whole group <<
void addRows(const NxModFile* file, void*) {
    rowsKnown = false;
    if (fighters.empty()) return;
    Bin b;
    GroupTable t;
    uint32_t f_person = 0, f_when = 0, f_attack = 0, f_arg = 0, f_move = 0, f_x = 0, f_z = 0, f_turned = 0, f_items[2] = {};
    if (!b.open(file->data, file->size) || !find_any_table(b, kTablePlace, &t) || t.depth != 2 || !find_field(b, t, kTablePerson, 16, &f_person) ||
        !find_field(b, t, kFieldCond, 8, &f_when) || !find_field(b, t, kFieldAttack, 8, &f_attack) ||
        !find_field(b, t, kFieldAttackArg, 8, &f_arg) || !find_field(b, t, kFieldMove, 8, &f_move) ||
        !find_field(b, t, kFieldPlaceX, 1, &f_x) || !find_field(b, t, kFieldPlaceZ, 1, &f_z) || !find_field(b, t, kFieldTurned, 1, &f_turned) ||
        !find_field(b, t, kFieldCarry[0], 16, &f_items[0]) || !find_field(b, t, kFieldCarry[1], 16, &f_items[1])) {
        damaged("not the placement table the randomizer knows");
        return;
    }

    const auto is = [&](uint64_t at, const char* text) {
        const char* s = b.string(at);
        return s && std::strcmp(s, text) == 0;
    };
    uint64_t plain = 0;
    uint32_t row = 0;
    for (const uint64_t rec : t.records()) {
        row = std::max(row, b.u32(rec + 0x14) >> 16);
        const char* second = b.string(rec + f_items[1]);
        if (!plain && is(rec + f_when, kPlainWhen) && is(rec + f_attack, kPlainAttack) && is(rec + f_move, kPlainMove) && (!second || !*second))
            plain = rec;
    }
    const uint32_t groups = static_cast<uint32_t>(t.groups.size());
    for (uint32_t g = 0; g < groups; ++g) row = std::max(row, b.u32(t.first + 0x30ull * g + 0x14) >> 16);

    using Spot = std::array<uint8_t, 3>;   // x, z, facing
    struct Row {
        uint64_t src;
        const Fighter* who;
        Spot place;
    };
    struct Group {
        std::string name;
        std::vector<Row> rows;
    };
    std::vector<Group> added;
    struct Gate {
        Spot first;
        std::optional<Spot> second;
    };
    std::vector<Gate> gates;
    for (const GroupTable::Group& g : t.groups) {
        size_t gate = 0;
        for (uint32_t i = 0; isWave(g.name) && g.has_child && i < g.n; ++i) {
            const uint64_t rec = g.child + uint64_t(t.rec_size) * i;
            const Spot spot = {b.u8(rec + f_x), b.u8(rec + f_z), b.u8(rec + f_turned)};
            if (i == 0) {
                while (gate < gates.size() && (gates[gate].first[0] != spot[0] || gates[gate].first[1] != spot[1])) ++gate;
                if (gate == gates.size()) gates.push_back({spot, {}});
            } else if (i == 1 && !gates[gate].second) {
                gates[gate].second = spot;
            }
            added.push_back({g.name + std::to_string(i), {{rec, nullptr, {}}}});
        }
    }
    if (!plain || gates.empty() || std::any_of(gates.begin(), gates.end(), [](const Gate& g) { return !g.second; })) {
        damaged("it has no rows to copy");
        return;
    }
    for (size_t who = 0; who < fighters.size(); ++who) {
        if (who == kPair + 1) continue;
        for (const Gate& g : gates) {
            added.push_back({kGroup + std::to_string(who * 1024 + g.first[0] * 32 + g.first[1]), {{plain, &fighters[who], g.first}}});
            if (who == kPair) added.back().rows.push_back({plain, &fighters[who + 1], *g.second});
        }
    }

    const uint64_t head = t.first + 0x30ull * groups, grown = 0x30ull * added.size();
    std::vector<uint8_t> raw;
    for (const Group& g : added)
        for (const Row& r : g.rows)
            for (uint32_t o = 0; o < t.rec_size; ++o) raw.push_back(b.u8(r.src + o));
    Grow e(file->data, file->size);
    e.set_u32(t.obj + 0x10, b.u32(t.obj + 0x10) + 0x10000u * static_cast<uint32_t>(added.size()));
    e.insert(b.data_size(), raw);
    e.insert(head, std::vector<uint8_t>(grown, 0));

    uint64_t rec = b.data_size() + grown;
    for (uint32_t i = 0; i < added.size(); ++i) {
        const auto& [name, rows] = added[i];
        const uint64_t at = head + 0x30ull * i;
        e.set_ptr(at + 8, name);
        e.set_u32(at + 0x10, (groups + i) | static_cast<uint32_t>(rows.size()) << 16);
        e.set_u32(at + 0x14, ++row << 16);
        e.set_ptr(at + 0x20, rec);
        e.add_label(at, name);

        for (uint32_t k = 0; k < rows.size(); ++k, rec += t.rec_size) {
            const auto& [src, who, place] = rows[k];
            const uint64_t now = src >= head ? src + grown : src;
            std::vector<std::pair<uint64_t, uint64_t>> copies;
            for (uint32_t o = 0x18; o < t.rec_size; o += 8)
                if (b.is_ptr(src + o)) copies.push_back({rec + o, now + o});
            e.copy_ptrs(copies);
            e.set_ptr(rec + 8, name);
            e.set_u32(rec + 0x10, (b.u32(src + 0x10) & 0xFFFF0000u) | k);
            e.set_u32(rec + 0x14, ++row << 16 | (b.u32(src + 0x14) & 0xFFFFu));
            if (!who) continue;

            e.data()[rec + f_x] = place[0], e.data()[rec + f_z] = place[1], e.data()[rec + f_turned] = place[2];
            e.set_ptr(rec + f_person, who->pid);
            for (size_t n = 0; n < who->items.size(); ++n) e.set_ptr(rec + f_items[n], who->items[n]);
            if (who->items.back() == kHealSpell) {
                e.set_ptr(rec + f_attack, std::string(kHeals[0]));
                e.set_ptr(rec + f_arg, std::string(kHeals[1]));
            }
        }
    }
    report(file, "Dispos/SC00_15.bin", e.build());
    rowsKnown = true;
}

enum Op : uint8_t {
    kPshC4 = 2, kPshV4 = 3, kPsf = 4, kCall = 9, kRet = 10, kJmp = 11, kJz = 12, kJnz = 13, kPshVPtr = 48, kCmpI = 53, kCmpIi = 54, kCallSys = 61, kCallBnd = 62,
    kSuspend = 63, kAlloc = 64, kFree = 65, kGetObj = 68, kSetV4 = 77, kCpyVtoV4 = 80, kCpyRtoV4 = 85, kCpyGtoV4 = 87, kPga = 98, kVar = 100, kAddI = 115,
    kAddIi = 130, kSubIi = 131, kMulIi = 132, kItoI64 = 147, kPshV8 = 179, kJLowNz = 188
};
// >> the new function's variables and arguments <<
constexpr int kHandle = 4, kOther = 8, kSpare = 12, kName = 16, kNext = 20, kFound = 24, kWide = 28, kFlagSum = 32, kFlag = 36, kAnswer = 40, kLost = 44, kJob = 48;
constexpr int kRowArg = -1, kXArg = -2, kZArg = -3;
constexpr int kNobody = 9999;
// >> the script function's own variables <<
constexpr int kWaveX = 12, kWaveZ = 28, kWaveRow = 52;

const ScriptTokens kString = {{'b', 'o', ""}, {'s', 0, "string"}, {'s', 0, ""}};

// >> instructions for a new function; the numbers in the calls are the script's own <<
struct Code {
    Script& script;
    std::vector<ScriptOp> ops;
    std::vector<std::array<int64_t, 3>> blocks;
    ScriptToken text_, number_;
    int64_t make = 0, destroy = 0, join = 0, equal = 0;

    explicit Code(Script& s) : script(s), text_(textType(s)), number_(s.typeOf(Script::kInt)) {
        const ScriptToken wide = s.typeOf(Script::kLong);
        make = used("$beh0"), destroy = used("$beh2"), join = used("opAdd", &wide), equal = used("opEquals");
    }
    static ScriptToken textType(Script& s) {
        ScriptTokens t = {{'v', 5, ""}};
        t.insert(t.end(), kString.begin(), kString.end());
        t.push_back({'b', 0, ""});
        return s.typeOf(t);
    }

    int64_t used(const char* name, const ScriptToken* param = nullptr) const { return number(Script::kUsed, name, param); }
    int64_t number(Script::Section section, const char* name, const ScriptToken* param) const {
        const std::vector<ScriptTokens>& all = script.items[section];
        for (size_t i = 0; i < all.size(); ++i)
            if (all[i][1].text == name && (!param || (all[i].size() > 4 && all[i][4] == *param))) return static_cast<int64_t>(i);
        throw std::runtime_error(std::string("the script has no ") + name);
    }

    void op(Op code, std::vector<int64_t> args = {}) { ops.push_back({code, std::move(args)}); }
    // >> first: of commands with the same name, the one whose first argument is of this type <<
    void call(const char* name, const ScriptToken* first = nullptr) { op(kCallBnd, {number(Script::kImports, name, first)}); }
    void answer(const char* name, const ScriptToken* first = nullptr) { call(name, first), op(kCpyRtoV4, {kAnswer}); }
    void mark(int at, int what) { blocks.push_back({static_cast<int64_t>(ops.size()), at, what}); }

    // >> a text in a variable of its own; drop it after use <<
    void local(const std::string& text, int at) {
        op(kPga, {2 * script.addItem(Script::kConstants, {{'s', 0, text}})}), op(kPsf, {at}), op(kCallSys, {make});
        mark(at, 1);
    }
    void drop(int at) {
        op(kPsf, {at}), op(kCallSys, {destroy});
        mark(at, 0);
    }
    // >> pushes a text as an argument; now: nothing else is pushed after it <<
    void text(const std::string& text, int at, int spare, bool now = true) {
        op(kPsf, {at});
        local(text, spare);
        op(kPsf, {spare}), op(kAlloc, {0, 1});
        drop(spare);
        op(kVar, {at});
        if (now) op(kGetObj, {0});
    }
    void copy(int at, int handle) { op(kPsf, {handle}), op(kPsf, {at}), op(kAlloc, {0, 1}), op(kVar, {handle}), op(kGetObj, {0}); }

    // >> text and number in kName; drop it after use <<
    void joined(const std::string& text, int from) {
        local(text, kSpare);
        op(kItoI64, {kWide, from}), op(kPshV8, {kWide}), op(kPsf, {kName}), op(kPsf, {kSpare}), op(kCallSys, {join});
        mark(kName, 1);
        drop(kSpare);
    }
    void variable(const std::string& name, int at) {
        text(name, kHandle, kSpare);
        call("VariableGet");
        op(kCpyRtoV4, {at});
    }

    // >> the unit on a tile, -1 for none <<
    void unitAt(int x, int z, int at) {
        op(kPshV4, {z}), op(kPshV4, {x});
        call("UnitGetIndex", &number_);
        op(kCpyRtoV4, {at});
    }

    // >> a jump, and where it goes <<
    size_t skip(Op code) {
        op(code, {0});
        return ops.size() - 1;
    }
    // >> a jump if the variable's text is this one <<
    size_t equals(const std::string& text, int at) {
        op(kPga, {2 * script.addItem(Script::kConstants, {{'s', 0, text}})}), op(kPsf, {at}), op(kCallSys, {equal});
        return skip(kJLowNz);
    }
    void land(size_t jump) { ops[jump].args[0] = static_cast<int64_t>(ops.size() - jump - 1); }
};

// >> the recruitable ones, then the others; the pair counts as one <<
std::vector<size_t> order() {
    uint64_t s = balSeed(g_set.seed, "order");
    std::vector<size_t> out(kPair + 1);
    for (size_t i = 0; i < out.size(); ++i) out[i] = i;
    const auto mix = [&](size_t first, size_t n) {
        for (size_t i = n; i-- > 1;) std::swap(out[first + i], out[first + splitmix64(s) % (i + 1)]);
    };
    mix(0, kRecruits);
    mix(kRecruits, out.size() - kRecruits);
    return out;
}

// >> BalPlace(group, row, x, z): one row <<
int64_t placeCode(Script& script) {
    Code c(script);
    const std::vector<size_t> all = order();
    const auto landAll = [&](const std::vector<size_t>& jumps) {
        for (const size_t jump : jumps) c.land(jump);
    };
    c.op(kSuspend), c.op(kSetV4, {kFound, kNobody}), c.op(kSetV4, {kLost, kNobody}), c.op(kCmpIi, {kRowArg, 0});
    std::vector<size_t> done = {c.skip(kJnz)};
    c.variable(kGroup, kNext);

    // >> 1. on Classic: who is gone for good <<
    script.addItem(Script::kImports, {{'b', 'f', ""}, {'s', 0, "GameModeGet"}, c.number_, {'v', 0, ""}, {'v', 5, ""}, {'b', 0, ""}, {'s', 0, ""}, {'s', 0, "BmapCommon"}});
    const ScriptToken constant = script.typeOf(Script::kInt, Script::kReadOnly);
    c.answer("GameModeGet");
    c.op(kCpyGtoV4, {kFlag, 2 * script.addItem(Script::kEngineGlobals, {{'s', 0, "Classic"}, {'s', 0, "game::gamemode"}, constant, {'b', 0, ""}}) + 1});
    c.op(kCmpI, {kAnswer, kFlag});
    std::vector<size_t> nobody = {c.skip(kJnz)}, theirs, known;
    for (size_t i = 0; i < kRecruits; ++i) {
        const std::string& key = fighters[all[i]].key;
        c.op(kSuspend);
        c.variable(kMark + std::to_string(all[i]), kAnswer);
        c.op(kCmpIi, {kAnswer, 0});
        std::vector<size_t> away = {c.skip(kJnz)};
        c.text(key, kHandle, kSpare);
        c.answer("UnitGetForce", &c.text_);
        c.op(kCmpIi, {kAnswer, kDead});
        away.push_back(c.skip(kJnz));

        c.text(key, kHandle, kSpare, false);
        c.op(kPsf, {kJob}), c.op(kGetObj, {1});
        c.call("UnitGetJID", &c.text_);
        c.mark(kJob, 1);
        c.op(kSetV4, {kLost, static_cast<int64_t>(all[i])});
        theirs.push_back(c.skip(kJmp));
        landAll(away);
    }
    nobody.push_back(c.skip(kJmp));

    // >> 2. in the Master class they had, else in the seed's <<
    landAll(theirs);
    c.op(kCpyVtoV4, {kFound, kLost});
    for (size_t k = 0; k < kClasses; ++k) {
        const std::string job = kMasters[k][0];
        c.op(kSuspend);
        const size_t same = c.equals(job, kJob), twin = c.equals(job + kDismountSuffix, kJob), other = c.skip(kJmp);
        c.land(same), c.land(twin);
        c.op(kMulIi, {kFound, kLost, static_cast<int64_t>(kClasses)}), c.op(kAddIi, {kFound, kFound, static_cast<int64_t>(kIdents + k)});
        known.push_back(c.skip(kJmp));
        c.land(other);
    }
    landAll(known);
    c.drop(kJob);
    done.push_back(c.skip(kJmp));

    // >> 3. else the next one of the order <<
    landAll(nobody);
    int64_t step = 0;
    for (const size_t who : all) {
        const Fighter& x = fighters[who];
        c.op(kSuspend), c.op(kCmpIi, {kNext, step});
        std::vector<size_t> away = {c.skip(kJnz)};
        c.op(kSetV4, {kNext, ++step});
        c.text(x.key, kHandle, kSpare);
        c.call("UnitIsJoined", &c.text_);
        away.push_back(c.skip(kJLowNz));

        for (const Lord& lord : kLords) {
            if (x.ident != lord.ident) continue;
            c.variable(std::string(kHostile) + lord.name, kAnswer);
            c.op(kCmpIi, {kAnswer, 1});
            const size_t here = c.skip(kJnz);
            c.variable(kCleared[0] + std::to_string(lord.gate) + kCleared[1], kAnswer);
            c.op(kCmpIi, {kAnswer, 0});
            away.push_back(c.skip(kJz));
            c.land(here);
        }
        c.op(kSetV4, {kFound, static_cast<int64_t>(who)});
        done.push_back(c.skip(kJmp));
        landAll(away);
    }
    landAll(done);

    // >> 4. the group's name <<
    c.op(kSuspend), c.op(kCmpIi, {kFound, kNobody});
    const size_t none = c.skip(kJz);
    c.op(kMulIi, {kFlagSum, kFound, 1024}), c.op(kMulIi, {kFlag, kXArg, 32});   // as addRows names them
    c.op(kAddI, {kFlagSum, kFlagSum, kFlag}), c.op(kAddI, {kFlagSum, kFlagSum, kZArg});
    c.joined(kGroup, kFlagSum);

    // >> the pair needs both spots, else it waits for the next time <<
    c.op(kCmpIi, {kFound, static_cast<int64_t>(kPair)});
    std::vector<size_t> ready = {c.skip(kJnz)};
    c.unitAt(kXArg, kZArg, kAnswer);
    c.op(kCmpIi, {kAnswer, -1});
    const size_t taken = c.skip(kJnz);
    for (const auto& [command, at] : {std::pair{"DisposGetPosX", kAnswer}, std::pair{"DisposGetPosZ", kFlag}}) {
        c.op(kPshC4, {1});
        c.copy(kName, kHandle);
        c.call(command);
        c.op(kCpyRtoV4, {at});
    }
    c.unitAt(kAnswer, kFlag, kAnswer);
    c.op(kCmpIi, {kAnswer, -1});
    ready.push_back(c.skip(kJz));
    c.land(taken);
    c.op(kSetV4, {kFound, kNobody}), c.op(kSubIi, {kNext, kNext, 1});
    c.drop(kName);

    c.land(none);
    c.op(kItoI64, {kWide, kRowArg}), c.op(kPshV8, {kWide}), c.op(kPsf, {kName}), c.op(kPshVPtr, {0}), c.op(kCallSys, {c.join});
    c.mark(kName, 1);
    landAll(ready);

    // >> 5. onto the map <<
    c.op(kSuspend);
    c.text(kEffect, kHandle, kSpare, false);
    for (size_t i = 0; i < std::size(kFlags); ++i) {
        const std::vector<ScriptTokens>& all = script.items[Script::kEngineGlobals];
        const auto it = std::find_if(all.begin(), all.end(), [&](const ScriptTokens& g) { return g[0].text == kFlags[i]; });
        if (it == all.end()) throw std::runtime_error(std::string("the script has no ") + kFlags[i]);
        c.op(kCpyGtoV4, {i ? kFlag : kFlagSum, 2 * (it - all.begin()) + 1});
        if (i) c.op(kAddI, {kFlagSum, kFlagSum, kFlag});
    }
    c.op(kPshV4, {kFlagSum}), c.op(kPshV4, {kZArg}), c.op(kPshV4, {kXArg});
    c.copy(kName, kOther);
    c.op(kGetObj, {4});
    c.call("DisposSingle");
    c.op(kSuspend);
    c.call("CameraWait");
    c.op(kSuspend);
    c.drop(kName);

    // >> 6. if the spot was taken: again next time <<
    c.op(kCmpIi, {kRowArg, 0});
    const size_t end = c.skip(kJnz);
    c.op(kCmpIi, {kFound, kNobody});
    std::vector<size_t> kept = {c.skip(kJz)};
    c.joined(kPidPrefix, kFound);
    c.copy(kName, kHandle);
    c.answer("UnitExistOnMap", &c.text_);
    c.drop(kName);
    c.op(kCmpIi, {kAnswer, 0});
    const size_t came = c.skip(kJnz);
    c.op(kCmpIi, {kLost, kNobody});
    kept.push_back(c.skip(kJnz));
    c.op(kSubIi, {kNext, kNext, 1});
    c.land(came);
    c.op(kCmpIi, {kLost, kNobody});
    kept.push_back(c.skip(kJz));
    c.joined(kMark, kLost);
    c.op(kPshC4, {1});
    c.copy(kName, kHandle);
    c.call("VariableSet");
    c.drop(kName);
    landAll(kept);
    c.op(kSuspend), c.op(kPshV4, {kNext});
    c.text(kGroup, kHandle, kSpare);
    c.call("VariableSet");
    c.land(end);
    c.op(kFree, {0, 0}), c.op(kRet, {0});

    ScriptFunction f;
    f.ops = c.ops, f.blocks = c.blocks, f.space = 48, f.locals = true;
    f.objects = {{'v', 5, ""}};
    for (const int at : {kHandle, kOther, kSpare, kName, kJob}) {
        f.objects.insert(f.objects.end(), kString.begin(), kString.end());
        f.objects.push_back({'v', at, ""});
    }
    f.objects.push_back({'v', 2, ""});
    return script.addFunction("BalPlace", f, {c.text_, c.number_, c.number_, c.number_});
}

// >> the rows one by one, through BalPlace <<
std::vector<uint8_t> applyScript(const std::vector<uint8_t>& d) {
    Script script;
    if (!script.read(d)) return {};
    const char *kWaves = "SummonGateDisposNormalChk", *kEntries = "Startup_VariableEntry";
    if (!script.function(kWaves) || !script.function(kEntries)) return damaged("the script's functions are not the ones the randomizer knows");
    const Code names(script);
    const int64_t whole = names.number(Script::kImports, "Dispos", nullptr), column = names.number(Script::kImports, "DisposGetPosZ", nullptr);

    const std::vector<ScriptOp>& ops = script.function(kWaves)->ops;
    const auto calls = [&](size_t i, int64_t command) { return ops[i].code == kCallBnd && ops[i].args[0] == command; };
    size_t all = 0, last = 0, skip = 0;
    for (size_t i = 0; i < ops.size(); ++i) {
        if (calls(i, whole)) all = i;
        if (calls(i, column)) last = i;
    }
    for (size_t i = 0; i < all; ++i)
        if (ops[i].code == kJnz) skip = i;
    size_t place = last;
    while (place < ops.size() && ops[place].code != kJnz) ++place;
    if (!skip || !last || place == ops.size() || ops[skip].args[0] != static_cast<int64_t>(all + 2 - skip) || ops[place - 1].code != kCmpIi ||
        ops[place - 1].args != std::vector<int64_t>{-2, 0})
        return damaged("the script's groups are not placed as the randomizer knows");

    const int64_t call = placeCode(script);
    script.function(kWaves)->ops[skip].code = kJmp;   // no whole group at once
    Code c(script);
    c.op(kSuspend), c.op(kPshV4, {kWaveZ}), c.op(kPshV4, {kWaveX}), c.op(kPshV4, {kWaveRow});
    c.copy(4, 20);
    c.op(kCall, {call});
    script.insertOps(kWaves, place + 1, c.ops);

    Code entry(script);
    std::vector<std::string> variables = {kGroup};
    for (size_t who = 0; who < kRecruits; ++who) variables.push_back(kMark + std::to_string(who));
    for (const std::string& name : variables) {
        entry.op(kSuspend), entry.op(kPshC4, {0});
        entry.text(name, 12, 8);
        entry.call("VariableEntry");
    }
    ScriptFunction& f = *script.function(kEntries);
    const size_t end = f.ops.size() - 2;
    script.insertOps(kEntries, end, entry.ops);
    for (const auto& [at, offset, what] : entry.blocks) f.blocks.push_back({static_cast<int64_t>(end) + at, offset, what});
    return script.write();
}

bool matchScript(const std::string& key) { return key == "/script/bmap/sc00_15.bin.zst"; }

void editScript(const NxModFile* file, void*) {
    if (!rowsKnown) return;   // without its rows a group would be empty
    const unsigned long long size = ZSTD_getFrameContentSize(file->data, static_cast<size_t>(file->size));
    if (size == ZSTD_CONTENTSIZE_ERROR || size == ZSTD_CONTENTSIZE_UNKNOWN || size > (64ull << 20)) {
        g_damage = "not a zstd frame with its size";
        return;
    }
    std::vector<uint8_t> d(static_cast<size_t>(size));
    const size_t got = ZSTD_decompress(d.data(), d.size(), file->data, static_cast<size_t>(file->size));
    if (ZSTD_isError(got) || got != size) {
        g_damage = "does not decompress";
        return;
    }

    const std::vector<uint8_t> out = applyScript(d);
    if (out.empty()) return;
    std::vector<uint8_t> comp(ZSTD_compressBound(out.size()));
    const size_t csize = ZSTD_compress(comp.data(), comp.size(), out.data(), out.size(), 3);
    if (ZSTD_isError(csize)) {
        NXLOG_W(kTag, "randomizer: %s: does not compress again: left as it is", file->path);
        return;
    }
    NXLOG_I(kTag, "randomizer: Script/bmap/SC00_15.bin: bal (fnv1a64 %016" PRIx64 ")", fnv1a64(out));
    file->replace(file, comp.data(), csize);
}
}  // namespace

bool addBal() {
    return add_edit(&match_person, &addPeople, {"bal"}) && add_edit(&matchMap, &addRows, {"bal"}, true) &&
           add_edit(&matchScript, &editScript, {"bal"}, true);   // late: after the map
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
