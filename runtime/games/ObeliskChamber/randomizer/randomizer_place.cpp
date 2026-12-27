// >> the second Eshmel's own place ([rand] randomize_eshmel): a miniboss in front of Balor in Balor's Last Stand <<
// >> three new rows, added before any other edit: a character, a unit on the map and a profile, which holds the title <<
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

namespace {
constexpr const char* kPlacePid = "PID_SC00_15_\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x9f";   // PID_SC00_15_カスミ [Kasumi]
constexpr const char* kPlaceProfile = "PRF_\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x9f";   // PRF_カスミ [Kasumi]
constexpr uint8_t kPlaceX = 15, kPlaceZ = 14;   // between Balor and his guards
constexpr const char* kPlaceClass = "JID_\xe3\x82\xb6\xe3\x83\xbb\xe3\x83\x88\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\x87\xe3\x83\xb3\xe3\x83\x88";   // JID_ザ・トライデント [The Trident]
constexpr const char* kPlaceWeapon = "IID_\xe9\x97\x87\xe6\xa7\x8d\xe3\x83\xb4\xe3\x82\xa7\xe3\x83\xb3\xe3\x83\x87\xe3\x83\x83\xe3\x82\xbf";   // IID_闇槍ヴェンデッタ [Dark Vendetta]

// >> a soldier of this fight has no stats of its own, only its class's; the boss skills and level are the lords' <<
constexpr const char* kSoldier = "PID_SC00_15_\xe3\x83\x9b\xe3\x83\xbc\xe3\x83\xaa\xe3\x83\xbc\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xb5\xe3\x83\xbc";   // PID_SC00_15_ホーリーランサー [Sentinel]
constexpr const char* kLord = "PID_SC00_15_\xe3\x82\xbb\xe3\x82\xaa\xe3\x83\x89\xe3\x83\xa9";   // PID_SC00_15_セオドラ [Theodora]
constexpr const char* kGuard = "PID_SC00_15_\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc";   // PID_SC00_15_バトルマスター [Battlemaster]
constexpr const char* kBlankProfile = "PRF_\xe3\x82\xb3\xe3\x83\xb3\xe3\x83\xbb\xe3\x83\xa0\xe3\x83\xbc";   // PRF_コン・ムー [Kumos]; no birthday, career or gifts

constexpr const char* kEnemies = "Enemy";
constexpr const char* kHolds = "AI_AC_AttackRange";   // stands still until someone is in reach
constexpr const char* kUsesArts[] = {"AI_AT_ArtsAttack", "1"};

constexpr const char* kFieldDeath = "\xe6\xad\xbb\xe4\xba\xa1\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\x97";   // 死亡タイプ [death type]
constexpr const char* kFieldRelative = "\xe7\x9b\xb8\xe5\xaf\xbe\xe6\x88\x90\xe9\x95\xb7";   // 相対成長 [relative level]
constexpr const char* kFieldVariant = "\xe3\x83\x90\xe3\x83\xaa\xe3\x82\xa8\xe3\x83\xbc\xe3\x82\xb7\xe3\x83\xa7\xe3\x83\xb3";   // バリエーション [variation]
constexpr const char* kFieldAttack = "\xe6\x94\xbb\xe6\x92\x83";   // 攻撃 [attack]
constexpr const char* kFieldAttackArg = "\xe6\x94\xbb\xe6\x92\x83\xe5\xbc\x95\xe6\x95\xb0";   // 攻撃引数 [attack argument]

bool placeKnown = false;

// >> a copy of record src at `at`, right behind its table's or group's last one <<
void addRow(const Bin& b, const Table& t, Grow& e, uint64_t src, uint64_t at, const std::string& key, uint64_t count) {
    const uint64_t last = at - t.rec_size;
    std::vector<uint8_t> raw(t.rec_size);
    for (uint32_t o = 0; o < t.rec_size; ++o) raw[o] = b.u8(src + o);
    e.set_u32(count, b.u32(count) + 0x10000u);
    e.insert(at, raw);

    std::vector<std::pair<uint64_t, uint64_t>> copies;
    for (uint32_t o = 0; o < t.rec_size; o += 8)
        if (b.is_ptr(src + o)) copies.push_back({at + o, src + o});
    e.copy_ptrs(copies);
    e.set_u32(at + 0x10, b.u32(last + 0x10) + 1);
    e.set_u32(at + 0x14, b.u32(last + 0x14) + 0x10000u);
    e.set_ptr(at + 8, key);
}

uint64_t addRecord(const Bin& b, const Table& t, Grow& e, uint64_t src, const std::string& key) {
    const uint64_t at = t.rec(t.count);
    addRow(b, t, e, src, at, key, t.obj + 0x10);
    e.add_label(at, key);
    return at;
}

bool findRecord(const Bin& b, const Table& t, const char* key, uint64_t* rec) {
    for (uint32_t i = 0; i < t.count; ++i) {
        const char* k = b.string(t.rec(i) + 8);
        if (!k || std::strcmp(k, key) != 0) continue;
        *rec = t.rec(i);
        return true;
    }
    return false;
}

void placeDone(const NxModFile* file, const char* name, Grow& e) {
    const std::vector<uint8_t> out = e.build();
    NXLOG_I(kTag, "randomizer: %s: the second Eshmel's place added (fnv1a64 %016" PRIx64 ")", name, fnv1a64(out));
    file->replace(file, out.data(), out.size());
}

void addPerson(const NxModFile* file, void*) {
    placeKnown = false;
    Bin b;
    PersonTable t;
    std::string why;
    uint32_t f_class = 0, f_profile = 0, f_death = 0, f_level = 0, f_skills = 0, f_variant = 0;
    uint64_t soldier = 0, lord = 0;
    if (!b.open(file->data, file->size) || !find_person(b, &t, &why) || !find_field(b, t, kTableJob, 16, &f_class) ||
        !find_field(b, t, kFieldProfile, 16, &f_profile) || !find_field(b, t, kFieldDeath, 1, &f_death) ||
        !find_field(b, t, kFieldRelative, 1, &f_level) || !find_field(b, t, kFieldForced, 16, &f_skills) ||
        !find_field(b, t, kFieldVariant, 16, &f_variant) || !findRecord(b, t, kSoldier, &soldier) || !findRecord(b, t, kLord, &lord)) {
        damaged("it has no soldier or lord of the last battle: the second Eshmel gets no place there");
        return;
    }

    Grow e(file->data, file->size);
    const uint64_t rec = addRecord(b, t, e, soldier, kPlacePid);
    e.set_ptr(rec + t.f_name, g_kasumi.mpid());
    e.set_ptr(rec + t.f_ident, std::string(kKasumiIdent));
    e.set_ptr(rec + t.f_aid, std::string(kKasumiAid));
    e.set_ptr(rec + f_class, std::string(kPlaceClass));
    e.set_ptr(rec + f_profile, std::string(kPlaceProfile));

    for (const uint32_t off : {f_death, f_level}) e.data()[rec + off] = b.u8(lord + off);
    e.data()[rec + t.f_gender] = g_kasumi.gender();
    e.set_u32(rec + f_skills, b.u32(lord + f_skills));
    e.copy_ptr(rec + f_skills + 8, lord + f_skills + 8);
    e.clear_ptr(rec + f_variant);
    std::memset(e.data().data() + rec + f_variant, 0, 8);
    placeKnown = true;
    placeDone(file, "Person.bin", e);
}

bool matchPlaceMap(const std::string& key) { return key == "/gamedata/dispos/sc00_15.bin"; }

void addUnit(const NxModFile* file, void*) {
    if (!placeKnown) return;   // a unit without its character could stop the game
    Bin b;
    GroupTable t;
    uint32_t f_person = 0, f_x = 0, f_z = 0, f_item = 0, f_when = 0, f_attack = 0, f_arg = 0;
    if (!b.open(file->data, file->size) || !find_any_table(b, kTablePlace, &t) || !find_field(b, t, kTablePerson, 16, &f_person) ||
        !find_field(b, t, kFieldPlaceX, 1, &f_x) || !find_field(b, t, kFieldPlaceZ, 1, &f_z) || !find_field(b, t, kFieldCarry[0], 16, &f_item) ||
        !find_field(b, t, kFieldCond, 8, &f_when) || !find_field(b, t, kFieldAttack, 8, &f_attack) ||
        !find_field(b, t, kFieldAttackArg, 8, &f_arg)) {
        damaged("not the placement table the randomizer knows: the second Eshmel gets no place there");
        return;
    }

    for (size_t g = 0; g < t.groups.size(); ++g) {
        const GroupTable::Group& enemies = t.groups[g];
        if (enemies.name != kEnemies || !enemies.has_child) continue;
        for (uint32_t i = 0; i < enemies.n; ++i) {
            const uint64_t guard = enemies.child + uint64_t(t.rec_size) * i, rec = enemies.child + uint64_t(t.rec_size) * enemies.n;
            const char* pid = b.string(guard + f_person);
            if (!pid || std::strcmp(pid, kGuard) != 0) continue;

            Grow e(file->data, file->size);
            addRow(b, t, e, guard, rec, kEnemies, t.first + 0x30 * g + 0x10);
            e.set_ptr(rec + f_person, std::string(kPlacePid));
            e.set_ptr(rec + f_item, std::string(kPlaceWeapon));
            e.set_ptr(rec + f_when, std::string(kHolds));
            e.set_ptr(rec + f_attack, std::string(kUsesArts[0]));
            e.set_ptr(rec + f_arg, std::string(kUsesArts[1]));
            e.data()[rec + f_x] = kPlaceX, e.data()[rec + f_z] = kPlaceZ;
            placeDone(file, "Dispos/SC00_15.bin", e);
            return;
        }
    }
    damaged("it has no guard of Balor: the second Eshmel gets no place there");
}

void addProfile(const NxModFile* file, void*) {
    Bin b;
    Table t;
    uint32_t f_title = 0;
    uint64_t blank = 0;
    if (!b.open(file->data, file->size) || !find_table(b, kFieldProfile, &t) || !find_typed_field(b, t, kFieldTitle, "string", &f_title) ||
        !findRecord(b, t, kBlankProfile, &blank)) {
        damaged("it has no blank profile: the second Eshmel's place shows no title");
        return;
    }

    Grow e(file->data, file->size);
    const uint64_t rec = addRecord(b, t, e, blank, kPlaceProfile);
    e.set_ptr(rec + f_title, std::string(g_kasumi.hood ? "MID_RandTitle_KsmHood" : "MID_RandTitle_Ksm"));
    placeDone(file, "Profile.bin", e);
}
}  // namespace

bool addPlace() {
    // >> the map late: only with its character in Person.bin <<
    return add_edit(&match_person, &addPerson, {"the second Eshmel"}) && add_edit(&matchPlaceMap, &addUnit, {"the second Eshmel"}, true) &&
           add_edit(&match_profile, &addProfile, {"the second Eshmel"});
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
