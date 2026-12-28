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
constexpr const char* kExtraBar = "SID_\xe3\x82\xb9\xe3\x83\x88\xe3\x83\x83\xe3\x82\xaf\xef\xbc\x91";   // SID_ストック１ [Stock 1]; a second HP bar
constexpr const char* kBlankProfile = "PRF_\xe3\x82\xb3\xe3\x83\xb3\xe3\x83\xbb\xe3\x83\xa0\xe3\x83\xbc";   // PRF_コン・ムー [Kumos]; no birthday, career or gifts

constexpr const char* kGroup = "Enemy";
constexpr const char* kHolds = "AI_AC_AttackRange";
constexpr const char* kUsesArts[] = {"AI_AT_ArtsAttack", "1"};

constexpr const char* kFieldDeath = "\xe6\xad\xbb\xe4\xba\xa1\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\x97";   // 死亡タイプ [death type]
constexpr const char* kFieldRelative = "\xe7\x9b\xb8\xe5\xaf\xbe\xe6\x88\x90\xe9\x95\xb7";   // 相対成長 [relative level]
constexpr const char* kFieldVariant = "\xe3\x83\x90\xe3\x83\xaa\xe3\x82\xa8\xe3\x83\xbc\xe3\x82\xb7\xe3\x83\xa7\xe3\x83\xb3";   // バリエーション [variation]
constexpr const char* kFieldAttack = "\xe6\x94\xbb\xe6\x92\x83";   // 攻撃 [attack]
constexpr const char* kFieldAttackArg = "\xe6\x94\xbb\xe6\x92\x83\xe5\xbc\x95\xe6\x95\xb0";   // 攻撃引数 [attack argument]

constexpr const char* kSolelSet = "AB_003MA_W2";
constexpr const char* kLanceSet = "AB_003FA_W2";
constexpr const char* kFemaleSets[][2] = {{"AB_015MA", "AB_016FA"}, {"AB_999MA", "AB_999FA"}};   // Eshmel's, the common ones
constexpr const char* kCritical[] = {"AttackC", "AB_422FA_W2&"};
constexpr const char* kLance = "\xe6\xa7\x8d";   // 槍 [lance]
bool lanceKnown = false;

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

void addLance(const NxModFile* file, void*) {
    lanceKnown = false;
    Bin b;
    Table t;
    uint32_t critical = 0;
    uint64_t src = 0;
    if (!b.open(file->data, file->size) || !find_table(b, kTableSets, &t) || !find_field(b, t, kCritical[0], 8, &critical) ||
        !findRecord(b, t, kSolelSet, &src)) {
        damaged("it has no lance animations of Solel's");
        return;
    }

    Grow e(file->data, file->size);
    const uint64_t rec = addRecord(b, t, e, src, kLanceSet);
    for (uint32_t o = 0x18; o < t.rec_size; o += 8) {
        const char* text = b.string(src + o);
        const std::string motion = text ? text : "";
        for (const auto& [male, female] : kFemaleSets)
            if (motion.rfind(male, 0) == 0) e.set_ptr(rec + o, female + motion.substr(std::strlen(male)));
    }
    e.set_ptr(rec + critical, std::string(kCritical[1]));

    const std::vector<uint8_t> out = e.build();
    NXLOG_I(kTag, "randomizer: AnimSet.bin: %s added (fnv1a64 %016" PRIx64 ")", kLanceSet, fnv1a64(out));
    file->replace(file, out.data(), out.size());
    lanceKnown = true;
}
}  // namespace

std::vector<uint8_t> lanceLook(const std::vector<uint8_t>& d) {
    if (!lanceKnown) return d;
    size_t added = 0;
    std::vector<uint8_t> out = addLooks(d, {{{kKasumiAid, kLance, kFootGuard[0], kFootGuard[1]}, kLanceSet}}, &added);
    NXLOG_I(kTag, "randomizer: AssetTable.bin: %s added (fnv1a64 %016" PRIx64 ")", kLanceSet, fnv1a64(out));
    return out;
}

std::vector<std::string> placeIdents() {
    std::vector<std::string> out;
    for (const Place& place : places) out.push_back(place.ident);
    return out;
}

// >> the spell and art lists teach nothing without the ranks the class needs <<
bool needRanks() { return g_set.classes || g_set.spells || g_set.arts; }
bool placeDraws() { return needRanks() || (g_set.eshmel && !g_kasumi.hood); }

// >> a Master class on the left, a Divine one elsewhere with classes on, and a weapon for it <<
std::vector<uint8_t> drawPlace(const std::vector<uint8_t>& d) {
    if (!placeKnown || !placeTables()) {
        NXLOG_W(kTag, "randomizer: Person.bin: the second Eshmel's slot draws no class");
        return {};
    }

    std::vector<uint8_t> out = d;
    for (Place& place : places) {
        Bin b;
        PersonTable t;
        std::string why, job = kPlaceClass;
        uint32_t f_class = 0, f_focus = 0, f_skills = 0;
        uint64_t rec = 0;
        if (!b.open(out.data(), out.size()) || !find_person(b, &t, &why) || !find_field(b, t, kTableJob, 16, &f_class) ||
            !find_field(b, t, kFieldFocus, 2, &f_focus) || !find_field(b, t, kFieldForced, 16, &f_skills) ||
            !findRecord(b, t, place.pid, &rec))
            return {};

        const bool master = place.x == kLeft, drawn = master || g_set.classes;
        Grow e(out.data(), out.size());
        if (drawn) {
            if (!placeClass(g_set.seed, place.ident, place.pid, master, b.u8(rec + t.f_gender) == 2, &job, &place.weapon)) return {};
            e.set_ptr(rec + f_class, job);
        }

        if (needRanks()) {
            const std::vector<uint8_t> least = class_least(job);
            uint16_t focus = 0;
            for (size_t i = 0; i < least.size(); ++i) {
                uint32_t rank = 0;
                if (!find_typed_field(b, t, kClassPersonRanks[i], "u8", &rank)) return {};
                e.data()[rec + rank] = least[i];
                if (least[i]) focus = static_cast<uint16_t>(focus | 1u << i);
            }
            std::memcpy(e.data().data() + rec + f_focus, &focus, 2);
        }

        if (master) {
            std::vector<std::string> skills = str_array(b, rec + f_skills);
            std::erase(skills, kExtraBar);
            write_arrays(e, b.data_size(), {{rec + f_skills, skills}});
        }

        out = e.build();
        if (drawn)
            NXLOG_I(kTag, "randomizer: Person.bin: %s: %s, %s (fnv1a64 %016" PRIx64 ")", place.ident, class_name(job).c_str(), place.weapon.c_str(),
                    fnv1a64(out));
    }
    return out;
}

bool addPlace() {
    const bool alone = !g_set.eshmel || g_kasumi.hood;
    if (g_set.eshmel) places.push_back({kKasumiIdent, kPlacePid, kPlaceProfile, g_kasumi, alone ? kMiddle : kLeft});
    if (!g_set.eshmel || !g_kasumi.hood) places.push_back({kStandIdent, kStandPid, kStandProfile, kasumi_egg(), alone ? kMiddle : kRight});
    for (const Place& place : places) eshmelLooks.push_back(place.look);

    if ((!g_set.eshmel || !g_kasumi.hood) && !add_edit(&matchAnimset, &addLance, {"the second Eshmel"})) return false;
    return add_edit(&match_person, &addPerson, {"the second Eshmel"}) && add_edit(&matchPlaceMap, &addUnit, {"the second Eshmel"}, true) &&
           add_edit(&match_profile, &addProfile, {"the second Eshmel"});
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
