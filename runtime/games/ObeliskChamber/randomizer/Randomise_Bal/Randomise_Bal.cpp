// >> second records of the recruitable characters ([rand] randomize_bal), made from the finished files after every other part <<
#include <sstream>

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
};
constexpr const char* kPidPrefix = "PID_SC00_15_Bal_";
constexpr const char* kGroup = "Bal";

constexpr const char* kFieldMove = "\xe7\xa7\xbb\xe5\x8b\x95";   // 移動 [movement]
constexpr const char* kPlainWhen = "AI_AC_Everytime";
constexpr const char* kPlainAttack = "AI_AT_Attack";
constexpr const char* kPlainMove = "AI_MV_Hero";
constexpr const char* kHeals[] = {"AI_AT_HealToAttack", "1"};

struct Fighter {
    std::string ident, pid, job;
    uint64_t rec = 0;
    std::vector<std::string> items;
};
std::vector<Fighter> fighters;

bool drawFighters(const Bin& b, const PersonTable& t) {
    fighters.clear();
    for (const auto& [own, idents] : kMasters) {
        std::istringstream names(idents);
        for (std::string ident; names >> ident;) {
            Fighter x{ident, kPidPrefix + ident, g_set.classes ? "" : own, 0, {}};
            for (uint32_t i = 0; i < t.count && !x.rec; ++i) {
                const uint64_t rec = t.rec(i);
                const char* name = b.string(rec + t.f_ident);
                if (name && ident == name && b.is_ptr(rec + t.f_aid) && !b.is_ptr(rec + t.f_reuse)) x.rec = rec;
            }
            if (!x.rec) continue;
            if (!balKit(g_set.seed, ident, b.u8(x.rec + t.f_gender) == 2, &x.job, &x.items)) return false;
            fighters.push_back(std::move(x));
        }
    }
    return !fighters.empty();
}

void report(const NxModFile* file, const char* name, const std::vector<uint8_t>& out) {
    NXLOG_I(kTag, "randomizer: %s: bal: %zu rows added (fnv1a64 %016" PRIx64 ")", name, fighters.size(), fnv1a64(out));
    file->replace(file, out.data(), out.size());
}

void addPeople(const NxModFile* file, void*) {
    Bin b;
    PersonTable t;
    std::string why;
    uint32_t f_class = 0, f_profile = 0, f_variant = 0;
    uint64_t src = 0;
    fighters.clear();
    if (!placeTables() || !b.open(file->data, file->size) || !find_person(b, &t, &why) || !find_field(b, t, kTableJob, 16, &f_class) ||
        !find_field(b, t, kFieldProfile, 16, &f_profile) || !find_field(b, t, kFieldVariant, 16, &f_variant) ||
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
        e.set_ptr(rec + f_class, x.job);
        e.clear_ptr(rec + f_variant);
        std::memset(e.data().data() + rec + f_variant, 0, 8);
    }
    report(file, "Person.bin", e.build());
}

bool matchMap(const std::string& key) { return key == "/gamedata/dispos/sc00_15.bin"; }

// >> a group of their own at the end, one row each <<
void addRows(const NxModFile* file, void*) {
    if (fighters.empty()) return;
    Bin b;
    GroupTable t;
    uint32_t f_person = 0, f_when = 0, f_attack = 0, f_arg = 0, f_move = 0, f_items[2] = {};
    if (!b.open(file->data, file->size) || !find_any_table(b, kTablePlace, &t) || t.depth != 2 || !find_field(b, t, kTablePerson, 16, &f_person) ||
        !find_field(b, t, kFieldCond, 8, &f_when) || !find_field(b, t, kFieldAttack, 8, &f_attack) ||
        !find_field(b, t, kFieldAttackArg, 8, &f_arg) || !find_field(b, t, kFieldMove, 8, &f_move) ||
        !find_field(b, t, kFieldCarry[0], 16, &f_items[0]) || !find_field(b, t, kFieldCarry[1], 16, &f_items[1])) {
        damaged("not the placement table the randomizer knows");
        return;
    }

    const auto is = [&](uint64_t at, const char* text) {
        const char* s = b.string(at);
        return s && std::strcmp(s, text) == 0;
    };
    uint64_t src = 0;
    uint32_t row = 0;
    for (const uint64_t rec : t.records()) {
        row = std::max(row, b.u32(rec + 0x14) >> 16);
        const char* second = b.string(rec + f_items[1]);
        if (!src && is(rec + f_when, kPlainWhen) && is(rec + f_attack, kPlainAttack) && is(rec + f_move, kPlainMove) && (!second || !*second)) src = rec;
    }
    if (!src) {
        damaged("it has no plain row to copy");
        return;
    }
    const uint32_t groups = static_cast<uint32_t>(t.groups.size()), n = static_cast<uint32_t>(fighters.size());
    for (uint32_t g = 0; g < groups; ++g) row = std::max(row, b.u32(t.first + 0x30ull * g + 0x14) >> 16);

    Grow e(file->data, file->size);
    const uint64_t head = t.first + 0x30ull * groups;
    e.set_u32(t.obj + 0x10, b.u32(t.obj + 0x10) + 0x10000u);
    e.insert(head, std::vector<uint8_t>(0x30, 0));
    if (src >= head) src += 0x30;
    const uint64_t child = e.data().size();
    std::vector<uint8_t> raw;
    for (uint32_t i = 0; i < n; ++i)
        for (uint32_t o = 0; o < t.rec_size; ++o) raw.push_back(e.data()[src + o]);
    e.insert(child, raw);

    e.set_ptr(head + 8, std::string(kGroup));
    e.set_u32(head + 0x10, groups | n << 16);
    e.set_u32(head + 0x14, (row + 1) << 16);
    e.set_ptr(head + 0x20, child);
    e.add_label(head, kGroup);

    for (uint32_t i = 0; i < n; ++i) {
        const Fighter& x = fighters[i];
        const uint64_t rec = child + uint64_t(t.rec_size) * i;
        std::vector<std::pair<uint64_t, uint64_t>> copies;
        for (uint32_t o = 0x18; o < t.rec_size; o += 8)
            if (e.is_ptr(src + o)) copies.push_back({rec + o, src + o});
        e.copy_ptrs(copies);
        e.set_ptr(rec + 8, std::string(kGroup));
        e.set_u32(rec + 0x10, (e.u32(src + 0x10) & 0xFFFF0000u) | i);
        e.set_u32(rec + 0x14, (row + 2 + i) << 16 | (e.u32(src + 0x14) & 0xFFFFu));

        e.set_ptr(rec + f_person, x.pid);
        for (size_t k = 0; k < x.items.size(); ++k) e.set_ptr(rec + f_items[k], x.items[k]);
        if (x.items.back() == kHealSpell) {
            e.set_ptr(rec + f_attack, std::string(kHeals[0]));
            e.set_ptr(rec + f_arg, std::string(kHeals[1]));
        }
    }
    report(file, "Dispos/SC00_15.bin", e.build());
}
}  // namespace

bool addBal() { return add_edit(&match_person, &addPeople, {"bal"}) && add_edit(&matchMap, &addRows, {"bal"}, true); }
}  // namespace nxrt::games::ObeliskChamber::randomizer
