// >> character titles: each slot shows its replacement's title, at the same part of the story <<
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

namespace {
constexpr const char* kFieldProfile = "\xe3\x83\x97\xe3\x83\xad\xe3\x83\x95\xe3\x82\xa3\xe3\x83\xbc\xe3\x83\xab";   // プロフィール [profile]; the table has the same name
constexpr const char* kFieldTerms = "\xe6\x9d\xa1\xe4\xbb\xb6";   // 条件 [conditions]; the field's name goes on with a note
constexpr const char* kFieldGroup = "\xe3\x82\xb0\xe3\x83\xab\xe3\x83\xbc\xe3\x83\x97\xe8\xad\x98\xe5\x88\xa5\xe5\xad\x90";   // グループ識別子 [group identifier]
constexpr const char* kFieldTitle = "\xe8\x82\xa9\xe6\x9b\xb8";   // 肩書 [title]

constexpr const char* kFromPart1 = "1\xe9\x83\xa8\xe4\xbb\xa5\xe9\x99\x8d";   // 1部以降 [from Part 1 on]
constexpr const char* kFromPart2 = "2\xe9\x83\xa8\xe4\xbb\xa5\xe9\x99\x8d";   // 2部以降 [from Part 2 on]
constexpr const char* kInPart2 = "2\xe9\x83\xa8";   // 2部 [Part 2]
constexpr const char* kInPart3 = "3\xe9\x83\xa8";   // 3部 [Part 3]
constexpr const char* kRouteCleared = "2\xe9\x83\xa8\xe3\x82\xaf\xe3\x83\xaa\xe3\x82\xa2";   // 2部クリア [Part 2 cleared]; the lord's own route
constexpr const char* kKeyNote = "\xef\xbc\x88";   // （; starts the part of the story in a profile's key

constexpr const char* kNoTitle = "MID_Roster_Position_Ann_003";   // the game's own blank one

enum StoryPart { kPrologue, kPart1, kPart2, kPart3, kCleared };

// >> one title for the whole game: whoever has none in the game, the second Eshmel, Mahna and Castor <<
struct SetTitle {
    const char *ident, *label, *text;
};
const SetTitle kSetTitles[] = {
    {"Sot", "MID_RandTitle_Sot", "The Beginning"},
    {"Fot", "MID_RandTitle_Fot", "Voice upon the Peak"},
    {"Juf", "MID_RandTitle_Juf", "Keeper of Death and Night"},
    {"Dag", "MID_RandTitle_Dag", "The Great"},
    {"Lyr", "MID_RandTitle_Lyr", "The Beckoner"},
    {"Ish", "MID_RandTitle_Ish", "Lady of Lilies"},
    {"Jun", "MID_RandTitle_Jun", "Giver of Fertility"},
    {"Smi", "MID_RandTitle_Smi", "Spell-Scholar"},

    {"Cla", "MID_RandTitle_Cla", "Spark of the Forge"},
    {"Car", "MID_RandTitle_Car", "Patron-Huntress"},
    {"Cle", "MID_RandTitle_Cle", "Agarthan Schemer"},
    {"Mys", "MID_RandTitle_Mys", "Envoy of Agartha"},
    {"Gra", "MID_RandTitle_Gra", "Former King of Brezarant"},
    {"Nom", "MID_RandTitle_Nom", "High Priest of Credna's Temple"},
    {"Cir", "MID_RandTitle_Cir", "Chiara's Brother"},
    {"Che", "MID_RandTitle_Che", "Churness's Sister"},

    {"Shi", "MID_RandTitle_Shi", "The Reaper"},
    {"Hyo", "MID_RandTitle_Hyo", "Guardian of the Compass"},
    {"Gan", "MID_RandTitle_Gan", "Agarthan Deserter"},
    {"Gil", "MID_RandTitle_Gil", "King of Arago"},
    {"Zen", "MID_RandTitle_Zen", "Captain of Nuwa"},
    {"Znz", "MID_RandTitle_Znz", "Miracle Painter"},
    {"Kar", "MID_RandTitle_Kar", "Gloomy Temple Attendant"},
    {"Bou", "MID_RandTitle_Bou", "Loretta's Strict Mentor"},

    {"Day", "MID_RandTitle_Day", "Prince of Saramis"},
    {"Baa", "MID_RandTitle_Baa", "Chief of the Har Hali"},
    {"Bjo", "MID_RandTitle_Bjo", "The Magnificent"},
    {"Bol", "MID_RandTitle_Bol", "Invader of Cydonia"},
    {"Lec", "MID_RandTitle_Lec", "Captain of the King's Guard"},
    {"Ma\xef\xbd\x84", "MID_RandTitle_Mad", "Merchant of Two Faces"},   // Maｄ [Mandalan]
    {"Ara", "MID_RandTitle_Ara", "The Upright"},
    {"Hno", "MID_RandTitle_Hno", "Red-Ray"},

    {"Lin", "MID_RandTitle_Lin", "The Baneful Knight"},
    {"Ban", "MID_RandTitle_Ban", "The Swashbuckler King"},
    {"Bre", "MID_RandTitle_Bre", "Dust-Rage"},
    {"Qui", "MID_RandTitle_Qui", "Viceroy of Cydonia"},
    {"Dra", "MID_RandTitle_Dra", "The Pirate King"},
    {"Coh", "MID_RandTitle_Coh", "The Peerless Bard"},
    {"Mhm", "MID_RandTitle_Mhm", "Founder of Saramis"},
    {"Ver", "MID_RandTitle_Ver", "Arena Commissioner"},

    {"Gab", "MID_RandTitle_Gab", "Prison Guard"},
    {"Orp", "MID_RandTitle_Orp", "Steward of Solomon"},
    {"Kat", "MID_RandTitle_Kat", "The Grand Oracle"},
    {"Han", "MID_RandTitle_Han", "The Grand Oracle"},
    {"Mna", "MID_RandTitle_Mna", "Virtuosa of Heaven and Earth"},
    {"Ksm", "MID_RandTitle_Ksm", "The \"Promised\" One"},
    {"KsmHood", "MID_RandTitle_KsmHood", "Developer of Fortuna"},
    {"Cas", "MID_Roster_Position_Cas_005", nullptr},   // Windstorm; in the game, unused
};

struct TitleSwap {
    std::string slot, rep;   // their profiles
    const char* fixed = nullptr;
};
std::vector<TitleSwap> titleSwaps;

struct ProfileTable : Table {
    uint32_t f_terms = 0, f_group = 0, f_title = 0;
};

struct ProfileRow {
    uint64_t at = 0;
    bool own = false;   // not another guise, such as Martila
    std::vector<std::string> terms;
    std::string title;
    StoryPart part = kPrologue;
};

using Steps = std::map<StoryPart, std::vector<std::string>>;

bool findProfiles(const Bin& b, ProfileTable* t) {
    if (!find_table(b, kFieldProfile, t) || !find_field(b, *t, kFieldGroup, 16, &t->f_group) ||
        !find_typed_field(b, *t, kFieldTitle, "string", &t->f_title))
        return false;
    for (uint32_t i = 0; i < t->nfields; ++i) {
        const uint64_t f = t->schema + 0x20ull * i;
        const char* name = b.string(f);
        if (!name || std::string(name).rfind(kFieldTerms, 0) != 0 || b.u32(f + 24) != 16) continue;
        t->f_terms = b.u32(f + 28);
        return true;
    }
    return false;
}

std::string text(const Bin& b, uint64_t at) {
    const char* s = b.string(at);
    return s ? s : "";
}

StoryPart storyPart(const std::vector<std::string>& terms, bool prologue) {
    auto has = [&](const char* t) { return std::find(terms.begin(), terms.end(), t) != terms.end(); };
    if (std::any_of(terms.begin(), terms.end(), [](const std::string& t) { return t.rfind(kRouteCleared, 0) == 0; })) return kCleared;
    if (has(kInPart3)) return kPart3;
    if (has(kFromPart2) || has(kInPart2)) return kPart2;
    return prologue && terms.empty() ? kPrologue : kPart1;
}

std::vector<ProfileRow> profileRows(const Bin& b, const ProfileTable& t, const std::string& profile) {
    std::vector<ProfileRow> rows;
    bool prologue = false;
    for (uint32_t i = 0; i < t.count; ++i) {
        ProfileRow r;
        r.at = t.rec(i);
        const std::string key = text(b, r.at + 8);
        r.own = key == profile || key.rfind(profile + kKeyNote, 0) == 0;
        if (!r.own && text(b, r.at + t.f_group) != profile) continue;

        const uint64_t list = r.at + t.f_terms;
        for (uint32_t k = 0; b.is_ptr(list + 8) && k < (b.u32(list) & 0xFFFF); ++k)
            r.terms.push_back(text(b, b.u64(list + 8) + uint64_t(b.u32(list) >> 16) * k));
        for (const std::string& term : r.terms) {
            if (term.rfind("AID_", 0) == 0) r.own = false;
            if (term == kFromPart1) prologue = true;
        }
        r.title = text(b, r.at + t.f_title);
        rows.push_back(std::move(r));
    }

    for (ProfileRow& r : rows) r.part = storyPart(r.terms, prologue);
    return rows;
}

Steps titleSteps(const std::vector<ProfileRow>& rows) {
    Steps steps;
    for (const ProfileRow& r : rows) {
        if (r.title.empty() || r.title == kNoTitle) continue;
        std::vector<std::string>& titles = steps[r.part];
        if (std::find(titles.begin(), titles.end(), r.title) == titles.end()) titles.push_back(r.title);
    }
    return steps;
}

// >> the n-th title of this part; else the last one before it, else the first one after it <<
std::string titleAt(const Steps& steps, StoryPart part, size_t n) {
    if (steps.empty()) return kNoTitle;
    const auto next = steps.lower_bound(part);
    if (next != steps.end() && next->first == part) return next->second[std::min(n, next->second.size() - 1)];
    return next == steps.begin() ? next->second.front() : std::prev(next)->second.back();
}
}  // namespace

void readTitles(const Bin& b, const PersonTable& t, const std::vector<std::pair<const Character*, const Character*>>& mapping) {
    titleSwaps.clear();
    uint32_t f_profile = 0;
    if (!find_field(b, t, kFieldProfile, 16, &f_profile)) {
        NXLOG_W(kTag, "randomizer: Person.bin: no profiles: the titles are left as they are");
        return;
    }

    for (const auto& [o, rep] : mapping) {
        TitleSwap s;
        s.slot = text(b, o->rec + f_profile);
        if (o->ident == rep->ident || s.slot.empty()) continue;
        if (!rep->kasumi) s.rep = text(b, rep->rec + f_profile);

        const std::string ident = rep->ident + (rep->kasumi && g_kasumi.hood ? "Hood" : "");
        for (const SetTitle& title : kSetTitles)
            if (ident == title.ident) s.fixed = title.label;
        titleSwaps.push_back(std::move(s));
    }
}

void editTitles(const NxModFile* file, void*) {
    Bin b;
    ProfileTable t;
    if (!b.open(file->data, file->size) || !findProfiles(b, &t)) {
        damaged("it has no profiles with titles");
        return;
    }

    Grow e(file->data, file->size);
    int changed = 0;
    for (const TitleSwap& s : titleSwaps) {
        Steps steps;
        if (s.fixed) steps[kPrologue] = {s.fixed};
        else if (!s.rep.empty()) steps = titleSteps(profileRows(b, t, s.rep));

        std::map<StoryPart, size_t> seen;
        for (const ProfileRow& r : profileRows(b, t, s.slot)) {
            const std::string title = titleAt(steps, r.part, r.own ? seen[r.part]++ : 0);
            if (title == r.title || (title == kNoTitle && r.title.empty())) continue;
            e.set_ptr(r.at + t.f_title, title);
            ++changed;
        }
    }

    const std::vector<uint8_t> out = changed ? e.build() : std::vector<uint8_t>(file->data, file->data + file->size);
    NXLOG_I(kTag, "randomizer: Profile.bin: titles on %d rows (fnv1a64 %016" PRIx64 ")", changed, fnv1a64(out));
    if (changed) file->replace(file, out.data(), out.size());
}

void addTitles() {
    std::vector<TitleText> texts;
    for (const SetTitle& title : kSetTitles)
        if (title.text) texts.push_back({title.label, title.text});
    installTitles(texts);
    // >> late: Person.bin says who is where <<
    if (!add_edit(&match_profile, &editTitles, {"units"}, true)) NXLOG_W(kTag, "randomizer: too late to edit the titles");
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
