// >> the second Eshmel's own slot ([rand] randomize_eshmel): new rows, added before any other edit <<
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

namespace {
constexpr const char* kPlacePid = "PID_SC00_15_\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x9f";   // PID_SC00_15_カスミ [Kasumi]
constexpr const char* kPlaceProfile = "PRF_\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x9f";   // PRF_カスミ [Kasumi]
constexpr const char* kStandPid = "PID_SC00_15_\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x9f" "2";   // PID_SC00_15_カスミ2 [Kasumi 2]
constexpr const char* kStandProfile = "PRF_\xe3\x82\xab\xe3\x82\xb9\xe3\x83\x9f" "2";   // PRF_カスミ2 [Kasumi 2]
constexpr uint8_t kLeft = 14, kMiddle = 15, kRight = 16, kPlaceZ = 14;
constexpr const char* kPlaceClass = "JID_\xe3\x82\xb6\xe3\x83\xbb\xe3\x83\x88\xe3\x83\xa9\xe3\x82\xa4\xe3\x83\x87\xe3\x83\xb3\xe3\x83\x88";   // JID_ザ・トライデント [The Trident]
constexpr const char* kPlaceWeapon = "IID_\xe9\x97\x87\xe6\xa7\x8d\xe3\x83\xb4\xe3\x82\xa7\xe3\x83\xb3\xe3\x83\x87\xe3\x83\x83\xe3\x82\xbf";   // IID_闇槍ヴェンデッタ [Dark Vendetta]

constexpr const char* kBaseRecord = "PID_SC00_15_\xe3\x83\x9b\xe3\x83\xbc\xe3\x83\xaa\xe3\x83\xbc\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xb5\xe3\x83\xbc";   // PID_SC00_15_ホーリーランサー [Sentinel]
constexpr const char* kSkillRecord = "PID_SC00_15_\xe3\x82\xbb\xe3\x82\xaa\xe3\x83\x89\xe3\x83\xa9";   // PID_SC00_15_セオドラ [Theodora]
constexpr const char* kBaseRow = "PID_SC00_15_\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe3\x83\x9e\xe3\x82\xb9\xe3\x82\xbf\xe3\x83\xbc";   // PID_SC00_15_バトルマスター [Battlemaster]
constexpr const char* kBlankProfile = "PRF_\xe3\x82\xb3\xe3\x83\xb3\xe3\x83\xbb\xe3\x83\xa0\xe3\x83\xbc";   // PRF_コン・ムー [Kumos]; no birthday, career or gifts

constexpr const char* kGroup = "Enemy";
constexpr const char* kHolds = "AI_AC_AttackRange";
constexpr const char* kUsesArts[] = {"AI_AT_ArtsAttack", "1"};

constexpr const char* kFieldDeath = "\xe6\xad\xbb\xe4\xba\xa1\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\x97";   // 死亡タイプ [death type]
constexpr const char* kFieldRelative = "\xe7\x9b\xb8\xe5\xaf\xbe\xe6\x88\x90\xe9\x95\xb7";   // 相対成長 [relative level]
constexpr const char* kFieldVariant = "\xe3\x83\x90\xe3\x83\xaa\xe3\x82\xa8\xe3\x83\xbc\xe3\x82\xb7\xe3\x83\xa7\xe3\x83\xb3";   // バリエーション [variation]
constexpr const char* kFieldAttack = "\xe6\x94\xbb\xe6\x92\x83";   // 攻撃 [attack]
constexpr const char* kFieldAttackArg = "\xe6\x94\xbb\xe6\x92\x83\xe5\xbc\x95\xe6\x95\xb0";   // 攻撃引数 [attack argument]

struct Place {
    const char *ident, *pid, *profile;
    KasumiLook look;
    uint8_t x;
    std::string weapon = kPlaceWeapon;
};
std::vector<Place> places;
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

// >> edits the file once for each place; edit returns empty when it cannot <<
bool addAll(const NxModFile* file, const char* name, std::vector<uint8_t> (*edit)(const std::vector<uint8_t>& d, const Place& place)) {
    std::vector<uint8_t> d(file->data, file->data + file->size);
    for (const Place& place : places) {
        d = edit(d, place);
        if (d.empty()) return false;
    }
    NXLOG_I(kTag, "randomizer: %s: %zu rows added (fnv1a64 %016" PRIx64 ")", name, places.size(), fnv1a64(d));
    file->replace(file, d.data(), d.size());
    return true;
}

std::vector<uint8_t> personRow(const std::vector<uint8_t>& d, const Place& place) {
    Bin b;
    PersonTable t;
    std::string why;
    uint32_t f_class = 0, f_profile = 0, f_death = 0, f_level = 0, f_skills = 0, f_variant = 0;
    uint64_t base = 0, skilled = 0;
    if (!b.open(d.data(), d.size()) || !find_person(b, &t, &why) || !find_field(b, t, kTableJob, 16, &f_class) ||
        !find_field(b, t, kFieldProfile, 16, &f_profile) || !find_field(b, t, kFieldDeath, 1, &f_death) ||
        !find_field(b, t, kFieldRelative, 1, &f_level) || !find_field(b, t, kFieldForced, 16, &f_skills) ||
        !find_field(b, t, kFieldVariant, 16, &f_variant) || !findRecord(b, t, kBaseRecord, &base) || !findRecord(b, t, kSkillRecord, &skilled)) {
        return damaged("a record the second Eshmel's slot is made from is missing");
    }

    Grow e(d.data(), d.size());
    const uint64_t rec = addRecord(b, t, e, base, place.pid);
    e.set_ptr(rec + t.f_name, place.look.mpid());
    e.set_ptr(rec + t.f_ident, std::string(place.ident));
    e.set_ptr(rec + t.f_aid, std::string(place.look.aid()));
    e.set_ptr(rec + f_class, std::string(kPlaceClass));
    e.set_ptr(rec + f_profile, std::string(place.profile));

    for (const uint32_t off : {f_death, f_level}) e.data()[rec + off] = b.u8(skilled + off);
    e.data()[rec + t.f_gender] = place.look.gender();
    e.set_u32(rec + f_skills, b.u32(skilled + f_skills));
    e.copy_ptr(rec + f_skills + 8, skilled + f_skills + 8);
    e.clear_ptr(rec + f_variant);
    std::memset(e.data().data() + rec + f_variant, 0, 8);
    return e.build();
}

void addPerson(const NxModFile* file, void*) { placeKnown = addAll(file, "Person.bin", &personRow); }

bool matchPlaceMap(const std::string& key) { return key == "/gamedata/dispos/sc00_15.bin"; }

std::vector<uint8_t> unitRow(const std::vector<uint8_t>& d, const Place& place) {
    Bin b;
    GroupTable t;
    uint32_t f_person = 0, f_x = 0, f_z = 0, f_item = 0, f_when = 0, f_attack = 0, f_arg = 0;
    if (!b.open(d.data(), d.size()) || !find_any_table(b, kTablePlace, &t) || !find_field(b, t, kTablePerson, 16, &f_person) ||
        !find_field(b, t, kFieldPlaceX, 1, &f_x) || !find_field(b, t, kFieldPlaceZ, 1, &f_z) || !find_field(b, t, kFieldCarry[0], 16, &f_item) ||
        !find_field(b, t, kFieldCond, 8, &f_when) || !find_field(b, t, kFieldAttack, 8, &f_attack) ||
        !find_field(b, t, kFieldAttackArg, 8, &f_arg)) {
        return damaged("not the placement table the randomizer knows");
    }

    for (size_t g = 0; g < t.groups.size(); ++g) {
        const GroupTable::Group& group = t.groups[g];
        if (group.name != kGroup || !group.has_child) continue;
        for (uint32_t i = 0; i < group.n; ++i) {
            const uint64_t source = group.child + uint64_t(t.rec_size) * i, rec = group.child + uint64_t(t.rec_size) * group.n;
            const char* pid = b.string(source + f_person);
            if (!pid || std::strcmp(pid, kBaseRow) != 0) continue;

            Grow e(d.data(), d.size());
            addRow(b, t, e, source, rec, kGroup, t.first + 0x30 * g + 0x10);
            e.set_ptr(rec + f_person, std::string(place.pid));
            e.set_ptr(rec + f_item, place.weapon);
            e.set_ptr(rec + f_when, std::string(kHolds));
            e.set_ptr(rec + f_attack, std::string(kUsesArts[0]));
            e.set_ptr(rec + f_arg, std::string(kUsesArts[1]));
            e.data()[rec + f_x] = place.x, e.data()[rec + f_z] = kPlaceZ;
            return e.build();
        }
    }
    return damaged("a row the second Eshmel's slot is made from is missing");
}

void addUnit(const NxModFile* file, void*) {
    if (placeKnown) addAll(file, "Dispos/SC00_15.bin", &unitRow);   // a unit without its character could stop the game
}

std::vector<uint8_t> profileRow(const std::vector<uint8_t>& d, const Place& place) {
    Bin b;
    Table t;
    uint32_t f_title = 0;
    uint64_t blank = 0;
    if (!b.open(d.data(), d.size()) || !find_table(b, kFieldProfile, &t) || !find_typed_field(b, t, kFieldTitle, "string", &f_title) ||
        !findRecord(b, t, kBlankProfile, &blank)) {
        return damaged("it has no blank profile");
    }

    Grow e(d.data(), d.size());
    const uint64_t rec = addRecord(b, t, e, blank, place.profile);
    e.set_ptr(rec + f_title, std::string(place.look.hood ? "MID_RandTitle_KsmHood" : "MID_RandTitle_Ksm"));
    return e.build();
}

void addProfile(const NxModFile* file, void*) { addAll(file, "Profile.bin", &profileRow); }
}  // namespace

bool masterPlace() { return g_set.eshmel && !g_kasumi.hood; }

std::vector<uint8_t> drawPlace(const std::vector<uint8_t>& d) {
    Bin b;
    PersonTable t;
    std::string why, job, weapon;
    uint32_t f_class = 0;
    uint64_t rec = 0;
    if (!placeKnown || !b.open(d.data(), d.size()) || !find_person(b, &t, &why) || !find_field(b, t, kTableJob, 16, &f_class) ||
        !findRecord(b, t, kPlacePid, &rec) || !masterDraw(g_set.seed, b.u8(rec + t.f_gender) == 2, kPlacePid, &job, &weapon)) {
        NXLOG_W(kTag, "randomizer: Person.bin: the second Eshmel's slot gets no Master class");
        return {};
    }

    Grow e(d.data(), d.size());
    e.set_ptr(rec + f_class, job);
    const std::vector<uint8_t> out = e.build();
    places[0].weapon = weapon;
    NXLOG_I(kTag, "randomizer: Person.bin: the second Eshmel's slot: %s, %s (fnv1a64 %016" PRIx64 ")", class_name(job).c_str(),
            weapon.c_str(), fnv1a64(out));
    return out;
}

bool addPlace() {
    const bool alone = !g_set.eshmel || g_kasumi.hood;
    if (g_set.eshmel) places.push_back({kKasumiIdent, kPlacePid, kPlaceProfile, g_kasumi, alone ? kMiddle : kLeft});
    if (!g_set.eshmel || !g_kasumi.hood) places.push_back({kStandIdent, kStandPid, kStandProfile, kasumi_egg(), alone ? kMiddle : kRight});
    for (const Place& place : places) eshmelLooks.push_back(place.look);

    return add_edit(&match_person, &addPerson, {"the second Eshmel"}) && add_edit(&matchPlaceMap, &addUnit, {"the second Eshmel"}, true) &&
           add_edit(&match_profile, &addProfile, {"the second Eshmel"});
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
