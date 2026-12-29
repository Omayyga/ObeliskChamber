// >> the unit randomizer: the pool's characters swap looks, seeded and one-to-one <<
// >> Person.bin: a replaced character's records take the replacement's name, model and sex; the rest is the slot's own <<
// >> AssetTable.bin grows: living and Underworld forms for everyone; it needs the mapping, so it is edited late <<
// >> this file: settings, install, the swap, the second Eshmel's draw; every other part has its own file <<
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

// >> tries for a shuffle where nobody keeps their own look <<
constexpr int kShuffleTries = 1000;

KasumiLook kasumi_egg() {
    KasumiLook l;
    l.sex = kFemale, l.head = 'B', l.body = 'B', l.skin = 2, l.hair = 3, l.hood = true;
    return l;
}

// >> randomizer_internal.h says what each is <<
Settings g_set;
KasumiLook g_kasumi;
std::vector<KasumiLook> eshmelLooks;

std::unordered_map<std::string, std::string> g_swaps;
std::unordered_map<std::string, std::string> g_speakers;
std::string g_kasumi_speaker;
std::unordered_map<std::string, std::string> g_generals;

std::string g_martila_aid, g_martila_mpid, g_martila_look;
bool g_martila_ready = false;
std::vector<BlazeSwap> blazeSwaps;
bool g_mapped = false;
std::vector<uint8_t> g_person_final;

// >> base records only: a model of their own, nothing borrowed <<
std::vector<Character> characters(const Bin& b, const PersonTable& t) {
    std::vector<Character> out;
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t rec = t.first + uint64_t(t.rec_size) * i;
        const char* ident = b.string(rec + t.f_ident);
        if (!ident || !*ident || std::strcmp(ident, kStandIdent) == 0) continue;
        if (!b.is_ptr(rec + t.f_aid) || b.is_ptr(rec + t.f_reuse) || !b.is_ptr(rec + 8)) continue;
        if (std::any_of(out.begin(), out.end(), [&](const Character& c) { return c.ident == ident; })) continue;

        Character c;
        c.ident = ident;
        c.rec = rec;
        c.key = b.string(rec + 8) ? b.string(rec + 8) : "";
        c.mpid = b.string(rec + t.f_name) ? b.string(rec + t.f_name) : "";
        c.name_ptr = b.is_ptr(rec + t.f_name) ? b.u64(rec + t.f_name) : 0;
        c.aid_ptr = b.u64(rec + t.f_aid);
        c.aid = b.string(rec + t.f_aid) ? b.string(rec + t.f_aid) : "";
        c.key_ptr = b.u64(rec + 8);
        c.gender = b.u8(rec + t.f_gender);
        out.push_back(std::move(c));
    }
    return out;
}


// >> by identifier (Kai), name ID (Troja) or PID; any case <<
const Character* find_character(const std::vector<Character>& cs, const std::string& name) {
    const std::string n = lower_nospace(name);
    for (const Character& c : cs) {
        const std::string id = lower_nospace(c.ident), mp = lower_nospace(c.mpid), key = lower_nospace(c.key);
        const std::string mp2 = mp.rfind("mpid_", 0) == 0 ? mp.substr(5) : mp, key2 = key.rfind("pid_", 0) == 0 ? key.substr(4) : key;
        if (n == id || n == mp || n == mp2 || n == key || n == key2) return &c;
    }
    return nullptr;
}

// >> the order of the draws is part of every seed <<
KasumiLook draw_kasumi(uint64_t seed, bool hood) {
    uint64_t rng = seed ^ kKasumiSalt;
    if (splitmix64(rng) % kKasumiEggOdds == 0 || hood) return kasumi_egg();
    KasumiLook l;
    l.sex = splitmix64(rng) % 2 == 0 ? kMale : kFemale;
    l.head = kHeads[splitmix64(rng) % 4];
    l.body = kBodies[splitmix64(rng) % 5];
    l.skin = 1 + static_cast<int>(splitmix64(rng) % kSkins);
    l.hair = 1 + static_cast<int>(splitmix64(rng) % kHairs);
    return l;
}

// >> a condition the player's avatar settings decide <<
bool is_avatar_term(const std::string& t) {
    if (t == kMale || t == kFemale || t == kEshmelHood) return true;
    auto rest = [&](const char* pre, std::string* r) {
        const size_t n = std::strlen(pre);
        if (t.compare(0, n, pre) != 0 || t.size() < n) return false;
        *r = t.substr(n);
        return true;
    };
    std::string r;
    if (rest(kHead, &r)) return r.size() == 1 && std::strchr(kHeads, r[0]);
    if (rest(kBody, &r)) return r.size() == 1 && std::strchr(kBodies, r[0]);
    if (rest(kSkin, &r) || rest(kHair, &r))
        return !r.empty() && std::all_of(r.begin(), r.end(), [](char c) { return c >= '0' && c <= '9'; });
    return false;
}

// >> Eshmel's alternatives, for the second Eshmel; story-only ones and other parts are left out <<
std::vector<std::vector<std::string>> kasumi_alternatives(const std::vector<std::vector<std::string>>& alts, const KasumiLook& look) {
    std::vector<std::vector<std::string>> out;
    const std::vector<std::string> terms = look.terms();
    for (const auto& alt : alts) {
        if (std::find(alt.begin(), alt.end(), kEshmelAid) == alt.end()) continue;
        if (std::any_of(alt.begin(), alt.end(), [](const std::string& t) {
                return std::any_of(std::begin(kEshmelStory), std::end(kEshmelStory), [&](const char* s) { return t == s; });
            }))
            continue;

        std::vector<std::string> nw;
        bool ok = true;
        for (const std::string& t : alt) {
            if (t == kEshmelAid) nw.push_back(look.aid());
            else if (!is_avatar_term(t)) nw.push_back(t);
            else if (std::find(terms.begin(), terms.end(), t) == terms.end()) {
                ok = false;
                break;
            }
        }
        if (ok && std::find(out.begin(), out.end(), nw) == out.end() && std::find(alts.begin(), alts.end(), nw) == alts.end())
            out.push_back(std::move(nw));
    }
    return out;
}

using Mapping = std::vector<std::pair<const Character*, const Character*>>;

// >> Ksm, Kasumi or MPID_Kasumi; any case <<
bool is_kasumi_name(const std::string& name) {
    const std::string n = lower_nospace(name);
    return n == "ksm" || n == "kasumi" || n == "mpid_kasumi";
}

// >> forced pairs first; the rest of the pool is shuffled until nobody drew themselves <<
// >> kasumi: the last candidate; her place is the last slot <<
Mapping make_mapping(const std::vector<Character>& cs, uint64_t seed, const std::string& force, const Character* kasumi) {
    Mapping out;
    std::vector<std::string> used, done;
    auto in = [](const std::vector<std::string>& v, const std::string& s) { return std::find(v.begin(), v.end(), s) != v.end(); };
    size_t at = 0;

    while (at <= force.size()) {
        const size_t comma = std::min(force.find(',', at), force.size());
        const std::string part = trim(force.substr(at, comma - at));
        at = comma + 1;
        if (part.empty()) continue;
        const size_t eq = part.find('=');
        if (eq == std::string::npos) {
            NXLOG_W(kTag, "randomizer: randomize_force: \"%s\" is not original=replacement", part.c_str());
            continue;
        }

        const std::string a = trim(part.substr(0, eq)), b = trim(part.substr(eq + 1));
        const Character *ca = find_character(cs, a), *cb = kasumi && is_kasumi_name(b) ? kasumi : find_character(cs, b);
        if (!ca || !cb) {
            NXLOG_W(kTag, "randomizer: randomize_force: %s=%s: no character named %s", a.c_str(), b.c_str(), (!ca ? a : b).c_str());
            continue;
        }

        if (in(done, ca->ident) || in(used, cb->ident)) {
            NXLOG_W(kTag, "randomizer: randomize_force: %s=%s: %s already has a replacement or %s is already one", a.c_str(), b.c_str(),
                    a.c_str(), b.c_str());
            continue;
        }

        out.push_back({ca, cb});
        done.push_back(ca->ident);
        used.push_back(cb->ident);
    }

    // >> originals and candidates, in Person.bin's order <<
    auto in_pool = [](const std::string& ident) {
        return std::any_of(std::begin(kPool), std::end(kPool), [&](const char* x) { return ident == x; });
    };
    for (const char* ident : kPool)
        if (std::none_of(cs.begin(), cs.end(), [&](const Character& c) { return c.ident == ident; }))
            NXLOG_W(kTag, "randomizer: pool: no character %s in Person.bin", ident);

    std::vector<const Character*> origs, cands;
    for (const Character& c : cs) {
        const bool place = kasumi && c.ident == kKasumiIdent;
        if ((place || in_pool(c.ident)) && !in(done, c.ident)) origs.push_back(&c);
        if (in_pool(c.ident) && !in(used, c.ident)) cands.push_back(&c);
    }
    if (kasumi && !in(used, kasumi->ident)) cands.push_back(kasumi);

    // >> shuffle again while someone drew themselves; about 2.7 times for the full pool <<
    uint64_t rng = seed;
    const size_t n = std::min(origs.size(), cands.size());
    for (int t = 0; t < kShuffleTries; ++t) {
        for (size_t i = cands.size(); i-- > 1;) std::swap(cands[i], cands[splitmix64(rng) % (i + 1)]);
        bool self = false;
        for (size_t i = 0; i < n; ++i) self = self || origs[i]->ident == cands[i]->ident;
        if (cands.size() < 2 || !self) break;
    }

    for (size_t i = 0; i < n; ++i) out.push_back({origs[i], cands[i]});
    for (size_t i = n; i < origs.size(); ++i) NXLOG_W(kTag, "randomizer: pool: no replacement left for %s", origs[i]->ident.c_str());
    return out;
}

void edit_person_units(const Bin& b, const PersonTable& t, std::vector<uint8_t>* out, int* changed);
void edit_person(const NxModFile* file, void*) {
    Bin b;
    PersonTable t;
    std::string why;
    if (!b.open(file->data, file->size)) why = "not a GameData table file";
    else find_person(b, &t, &why);
    if (!why.empty()) {
        NXLOG_W(kTag, "randomizer: %s: %s: left as it is, units are not randomized", file->path, why.c_str());
        return;
    }

    std::vector<uint8_t> out(file->data, file->data + file->size);
    int changed = 0;
    if (g_set.on) edit_person_units(b, t, &out, &changed);
    if (placeDraws()) {
        const std::vector<uint8_t> drawn = drawPlace(out);
        if (!drawn.empty()) out = drawn, ++changed;
    }

    if (g_set.diadems) {
        log_diadems(g_set.seed, g_diadems, g_treasure);
        size_t n = 0;
        out = apply_diadems(out, g_diadems, g_treasure, &n);
        NXLOG_I(kTag, "randomizer: Person.bin: Diadems on %zu records (fnv1a64 %016" PRIx64 ")", n, fnv1a64(out));
        changed += static_cast<int>(n);
    }

    if (g_set.spells) {
        bool spells = false;
        out = apply_person_spells(out, g_set.seed, &spells);
        changed += spells;
    }

    if (g_set.classes) {
        bool c = false;
        // >> a magic class needs spells; with randomize_spells off, those with no list get one <<
        if (!g_set.spells) out = apply_person_spells(out, g_set.seed, &c, true);
        changed += c;
        out = apply_person_classes(out, g_set.seed, &c);
        changed += c;
    }

    if (g_set.stats || g_set.growths) {
        bool c = false;
        out = apply_person_stats(out, g_set.seed, &c);
        changed += c;
    }

    if (g_set.personal) {
        bool c = false;
        out = apply_person_personal(out, g_set.seed, &c);
        changed += c;
    }

    if (g_set.arts) {
        bool c = false;
        out = apply_person_arts(out, g_set.seed, g_set.arts, &c);
        changed += c;
    }

    if (g_set.duels) {
        bool c = false;
        out = apply_person_duels(out, b, t, &c);   // b, t: the file as it loaded
        changed += c;
    }

    if (g_set.gifts) g_person_final = out;   // the story gifts' receivers
    if (changed) file->replace(file, out.data(), out.size());
}

// >> the mapping, its log lines and every replaced character's records <<
void edit_person_units(const Bin& b, const PersonTable& t, std::vector<uint8_t>* out_p, int* changed_p) {
    std::vector<uint8_t>& out = *out_p;
    const std::vector<Character> cs = characters(b, t);
    Character kasumi;
    kasumi.ident = kKasumiIdent, kasumi.mpid = g_kasumi.mpid(), kasumi.aid = g_kasumi.aid(), kasumi.gender = g_kasumi.gender(), kasumi.kasumi = true;
    const Mapping mapping = make_mapping(cs, g_set.seed, g_set.force, g_set.eshmel ? &kasumi : nullptr);

    g_swaps.clear();
    g_speakers.clear();
    g_kasumi_speaker.clear();
    g_generals.clear();
    g_martila_aid.clear(), g_martila_mpid.clear();
    blazeSwaps.clear();

    for (const auto& [o, rep] : mapping) {
        if (o->aid == kMahnaAid && o->ident != rep->ident && !rep->aid.empty() && g_martila_aid.empty())   // Maria's replacement plays Martila
            g_martila_aid = rep->aid, g_martila_mpid = rep->mpid;
        if (o->ident != rep->ident && !o->aid.empty() && !rep->aid.empty()) g_swaps[o->aid] = rep->aid;
        if (o->ident != rep->ident && blazeSlot(o->aid) && !rep->aid.empty())
            blazeSwaps.push_back({o->aid, rep->aid, o->ident + " -> " + rep->ident, o->gender != rep->gender});
        if (o->ident != rep->ident && o->key.rfind("PID_", 0) == 0 && rep->key.rfind("PID_", 0) == 0)
            g_speakers[rep->key.substr(4)] = o->key.substr(4);
        if (rep->kasumi && g_kasumi_speaker.empty() && o->key.rfind("PID_", 0) == 0) g_kasumi_speaker = o->key.substr(4);
    }

    readTitles(b, t, mapping);

    g_mapped = true;
    NXLOG_I(kTag, "randomizer: seed %" PRIu64 ": %zu pairs", g_set.seed, mapping.size());
    for (size_t i = 0; i < mapping.size(); i += kPairsPerLine) {
        std::string line;
        for (size_t j = i; j < std::min(i + kPairsPerLine, mapping.size()); ++j)
            line += (j == i ? "" : ", ") + mapping[j].first->label() + " -> " + mapping[j].second->label();
        NXLOG_I(kTag, "randomizer:   %s", line.c_str());
    }
    if (g_set.eshmel) NXLOG_I(kTag, "randomizer: second Eshmel %s: %s", kasumi.label().c_str(), g_kasumi.describe().c_str());

    auto put = [&](uint64_t off, uint64_t v) { std::memcpy(out.data() + kHeader + off, &v, 8); };   // only where is_ptr()
    std::vector<std::pair<uint64_t, std::string>> new_strings;   // the second Eshmel's name and model
    int changed = 0, dragons = 0;

    // >> takes the replacement's name, sex and, when asked, model <<
    auto wear = [&](uint64_t rec, const Character& r, bool model) {
        if (b.is_ptr(rec + t.f_name) && (r.name_ptr || r.kasumi)) {
            if (r.kasumi) new_strings.push_back({rec + t.f_name, r.mpid});
            else put(rec + t.f_name, r.name_ptr);
        }
        if (model) {
            if (r.kasumi) new_strings.push_back({rec + t.f_aid, r.aid});
            else put(rec + t.f_aid, r.aid_ptr);
        }
        out[kHeader + rec + t.f_gender] = r.gender;
        ++changed;
    };

    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t rec = t.first + uint64_t(t.rec_size) * i;
        const char* ident = b.string(rec + t.f_ident);
        if (!ident) continue;
        const Character *own = nullptr, *r = nullptr;
        for (const auto& [o, rep] : mapping)
            if (o->ident == ident && o->ident != rep->ident) own = o, r = rep;
        if (!r) continue;

        const bool aid = b.is_ptr(rec + t.f_aid), reuse = b.is_ptr(rec + t.f_reuse);
        if (!aid && !reuse) {
            ++dragons;   // no model, none borrowed -> a dragon form
            continue;
        }
        wear(rec, *r, aid);
        // >> borrow from the slot's own base, never the replacement's; that one may be replaced too <<
        if (reuse && b.u64(rec + t.f_reuse) != own->key_ptr) put(rec + t.f_reuse, own->key_ptr);
    }

    // >> Hannibal's Trial: no identifier, borrows a base; only name and sex follow <<
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t rec = t.first + uint64_t(t.rec_size) * i;
        const char* ident = b.string(rec + t.f_ident);
        if ((ident && *ident) || !b.is_ptr(rec + t.f_reuse)) continue;
        const Character* r = nullptr;
        for (const auto& [o, rep] : mapping)
            if (o->ident != rep->ident && o->key_ptr == b.u64(rec + t.f_reuse)) r = rep;
        if (!r) continue;
        wear(rec, *r, false);
    }

    // >> the Underworld generals' speaker records: on no map; they follow the character whose model they have <<
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t rec = t.first + uint64_t(t.rec_size) * i;
        const char* key = b.string(rec + 8);
        const char* ident = b.string(rec + t.f_ident);
        const char* aid = b.string(rec + t.f_aid);
        if (!key || std::string(key).rfind(kGeneralPrefix, 0) != 0 || (ident && *ident) || b.is_ptr(rec + t.f_reuse) || !aid) continue;
        const Character *own = nullptr, *r = nullptr;
        for (const auto& [o, rep] : mapping)
            if (o->ident != rep->ident && !o->aid.empty() && o->aid == aid) own = o, r = rep;
        if (!r) continue;
        wear(rec, *r, true);
        g_generals[key] = own->aid;
    }

    // >> hub copies (perch Fortuna, pre-match Alexandra): オリジナル [original] names the character they follow <<
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t rec = t.first + uint64_t(t.rec_size) * i;
        const char* ident = b.string(rec + t.f_ident);
        const char* orig = b.string(rec + t.f_orig);
        if ((ident && *ident) || b.is_ptr(rec + t.f_reuse) || !b.is_ptr(rec + t.f_aid) || !orig) continue;
        const Character* r = nullptr;
        for (const auto& [o, rep] : mapping)
            if (o->ident != rep->ident && o->key == orig) r = rep;
        if (!r) continue;
        wear(rec, *r, true);
    }

    if (!new_strings.empty()) out = with_strings(out, new_strings);
    NXLOG_I(kTag, "randomizer: Person.bin: %d records changed, %d dragon forms left as they are (fnv1a64 %016" PRIx64 ")", changed, dragons,
            fnv1a64(out));
    *changed_p += changed;
}

bool match_person(const std::string& key) { return key == "/gamedata/person.bin"; }


uint64_t new_seed() {
    std::random_device rd;
    uint64_t s = (uint64_t(rd()) << 32) ^ rd() ^ uint64_t(std::chrono::steady_clock::now().time_since_epoch().count());
    return s ? s : 1;
}

struct Part {
    bool (*match)(const std::string& key);
    void (*fn)(const NxModFile* file, void*);
    std::set<std::string> what;
};
std::deque<Part> g_parts;   // a deque: the runtime keeps pointers to them

std::string list(const std::set<std::string>& what) {
    std::string out;
    for (const std::string& w : what) out += (out.empty() ? "" : ", ") + w;
    return out;
}

void run_part(const NxModFile* file, void* user) {
    const Part& part = *static_cast<const Part*>(user);
    const std::string key = lower_nospace(file->path);
    static std::set<std::string> seen;
    const char* why = nullptr;

    if (key.rfind("/gamedata/", 0) == 0 && seen.insert(key).second && !Bin().open(file->data, file->size, &why)) {
        std::set<std::string> what;
        for (const Part& p : g_parts)
            if (p.match(key)) what.insert(p.what.begin(), p.what.end());
        NXLOG_W(kTag, "randomizer: %s: DAMAGED FILE (%s): not randomized from it: %s", file->path, why, list(what).c_str());
    }

    g_damage.clear();
    try {
        part.fn(file, nullptr);
    } catch (const std::exception& e) {
        NXLOG_E(kTag, "randomizer: %s: ERROR (%s): the file is left without this edit: %s", file->path, e.what(), list(part.what).c_str());
    }
    if (!g_damage.empty())
        NXLOG_W(kTag, "randomizer: %s: DAMAGED FILE (%s): not randomized from it: %s", file->path, g_damage.c_str(), list(part.what).c_str());
}

bool add_edit(bool (*match)(const std::string& key), void (*fn)(const NxModFile* file, void*), std::set<std::string> what, bool late) {
    g_parts.push_back({match, fn, std::move(what)});
    return services::modapi::add_runtime_edit("randomizer", match, &run_part, &g_parts.back(), late);
}

// >> the names of the features that are on <<
std::set<std::string> some(std::initializer_list<std::pair<bool, const char*>> features) {
    std::set<std::string> out;
    for (const auto& [on, name] : features)
        if (on) out.insert(name);
    return out;
}
}  // namespace nxrt::games::ObeliskChamber::randomizer

namespace nxrt::games::ObeliskChamber {
using namespace randomizer;

// >> what the new looks need besides Person.bin and AssetTable.bin <<
void addKasumi() {
    // >> the portrait rigs, 900 to 903: copies of 015 or 016, edited as they load <<
    bool ok = true;
    for (const KasumiLook& k : eshmelLooks)
        for (const std::string dst : {k.face(), k.faceUw()})
            for (const char* kind : kRigFiles)
                ok = services::modapi::add_runtime_copy("randomizer", "/UI/Face/" + k.rig() + "/" + k.rig() + "." + kind,
                                                        "/UI/Face/" + dst + "/" + dst + "." + kind) && ok;
    ok = add_edit(&match_kasumi_rig, &edit_kasumi_rig, {"the second Eshmel"}) && ok;
    // >> late: AssetTable.bin gives the colours <<
    ok = add_edit(&match_kasumi_late, &edit_kasumi_rig, {"the second Eshmel"}, true) && ok;
    if (!ok) NXLOG_W(kTag, "randomizer: too late to add the second Eshmel's portrait rig");

    // >> the hood's glowing head <<
    add_kasumi_eyes();
    // >> the voices: Eshmel's clips and events of their sex, under a code of their own <<
    if (!add_edit(&match_voices, &edit_voices, {"the second Eshmel"}))
        NXLOG_W(kTag, "randomizer: too late to add the second Eshmel's voice clips");
    if (!add_edit(&match_voice_events, &edit_voice_events, {"the second Eshmel"}))
        NXLOG_W(kTag, "randomizer: too late to add the second Eshmel's voice events");
}

void randomizer_install() {
    g_set.on = config_get_bool("rand", "randomize_units", false);
    g_set.diadems = config_get_bool("rand", "randomize_diadems", false);

    const std::string spells = lower_nospace(config_get_str("rand", "randomize_spells", "off"));
    if (spells == "shuffle") g_set.spells = 1;
    else if (spells == "full" || spells == "fullrand" || spells == "fullrand.") g_set.spells = 2;
    else if (!(spells.empty() || spells == "off" || spells == "false" || spells == "0" || spells == "no"))
        NXLOG_W(kTag, "randomizer: randomize_spells = \"%s\" is not off, shuffle or full: off", spells.c_str());

    g_set.spell_uses = config_get_bool("rand", "randomize_spell_uses", false);
    g_set.classes = config_get_bool("rand", "randomize_classes", false);
    g_set.stats = stats_mode("randomize_stats");
    g_set.growths = stats_mode("randomize_growths");
    const bool stats = g_set.stats || g_set.growths;
    g_set.personal = personal_mode();
    g_set.personal_fit = personal_fit();

    g_set.chests = config_get_bool("rand", "randomize_chests", false);
    g_set.shops = config_get_bool("rand", "randomize_shops", false);
    g_set.boxdrops = config_get_bool("rand", "randomize_boxdrops", false);
    g_set.gifts = config_get_bool("rand", "randomize_gifts", false);
    g_set.mapchests = config_get_bool("rand", "randomize_mapchests", false);
    g_set.townitems = config_get_bool("rand", "randomize_townitems", false);

    g_set.arts = art_mode();
    g_set.duels = config_get_bool("rand", "randomize_duels", false);
    g_set.subquests = config_get_bool("rand", "randomize_subquests", false);
    g_set.drops = config_get_bool("rand", "randomize_enemydrops", false);
    g_set.crates = config_get_bool("rand", "randomize_crates", false);
    g_set.searches = config_get_bool("rand", "randomize_searches", false);
    g_set.bal = config_get_bool("rand", "randomize_bal", false);

    const bool items = g_set.chests || g_set.shops || g_set.boxdrops || g_set.townitems || g_set.subquests || g_set.crates;
    const bool gifts = g_set.gifts || g_set.mapchests;
    // >> hood: always my eshmel; for testing <<
    const std::string eshmel = lower_nospace(config_get_str("rand", "randomize_eshmel", "off"));
    if (eshmel == "on" || eshmel == "true" || eshmel == "1" || eshmel == "yes") g_set.eshmel = 1;
    else if (eshmel == "hood") g_set.eshmel = 2;
    else if (!(eshmel.empty() || eshmel == "off" || eshmel == "false" || eshmel == "0" || eshmel == "no"))
        NXLOG_W(kTag, "randomizer: randomize_eshmel = \"%s\" is not off, on or hood: off", eshmel.c_str());

    if (!g_set.on && !g_set.eshmel && !g_set.diadems && !g_set.spells && !g_set.spell_uses && !g_set.classes && !stats && !g_set.personal &&
        !items && !gifts && !g_set.arts && !g_set.duels && !g_set.drops && !g_set.searches && !g_set.bal)
        return;

    const std::string seed = trim(config_get_str("rand", "randomize_seed", "0"));
    char* end = nullptr;
    g_set.seed = std::strtoull(seed.c_str(), &end, 10);
    if (seed.empty() || (end && *end)) {
        NXLOG_W(kTag, "randomizer: randomize_seed = \"%s\" is not a number: a new seed is picked", seed.c_str());
        g_set.seed = 0;
    }

    if (g_set.seed == 0) {
        g_set.seed = new_seed();
        std::string err;
        if (config_write("rand", "randomize_seed", std::to_string(g_set.seed), &err))
            NXLOG_I(kTag, "randomizer: new seed %" PRIu64 " written to the ini (randomize_seed)", g_set.seed);
        else
            NXLOG_W(kTag, "randomizer: new seed %" PRIu64 " could not be written to the ini (%s): the next start picks another", g_set.seed,
                    err.c_str());
    }

    g_set.force = config_get_str("rand", "randomize_force", "");
    if (!g_set.on) g_set.eshmel = 0;   // no pool to join
    if (g_set.eshmel) g_kasumi = draw_kasumi(g_set.seed, g_set.eshmel == 2);
    if (!addPlace()) NXLOG_W(kTag, "randomizer: too late to add the second Eshmel's slot");

    if (g_set.diadems) {
        const std::vector<std::string> idents(std::begin(kPool), std::end(kPool));
        g_treasure = draw_treasure(g_set.seed);
        g_diadems = draw_diadems(g_set.seed, idents, g_treasure, placeIdents());
        if (!add_edit(&match_skill, &edit_skill, {"Diadems"}))
            NXLOG_W(kTag, "randomizer: too late to edit Skill.bin for the Diadems");
        // >> the first Item.bin edit; before the spells and the shops <<
        if (!add_edit(&match_item, &edit_item_diadems, {"Diadems"}))
            NXLOG_W(kTag, "randomizer: too late to edit Item.bin for the Drake's treasures");
    }

    if ((g_set.diadems || g_set.spells || g_set.classes) &&
        !add_edit(&match_growth, &edit_growth, some({{g_set.diadems, "Diadems"}, {g_set.spells != 0, "spells"}, {g_set.classes, "classes"}})))
        NXLOG_W(kTag, "randomizer: too late to edit Growth.bin");
    // >> late: Person.bin's looks decide the class plans <<
    if (g_set.classes && !add_edit(&match_growth, &edit_growth_plans, {"classes"}, true))
        NXLOG_W(kTag, "randomizer: too late to edit Growth.bin's class plans");

    // >> late: after the class plans <<
    if (g_set.personal && !add_edit(&match_growth, &edit_growth_personal, {"personal skills"}, true))
        NXLOG_W(kTag, "randomizer: too late to edit Growth.bin's personal skills");
    // >> late: after the personal skills <<
    if (g_set.arts && !add_edit(&match_growth, &edit_growth_arts, {"combat arts"}, true))
        NXLOG_W(kTag, "randomizer: too late to edit Growth.bin's combat arts");

    if (g_set.arts && !add_edit(&match_tutorial_script, &edit_tutorial_script, {"combat arts"}))
        NXLOG_W(kTag, "randomizer: too late to edit the boost tutorial");
    // >> after the Diadems' copies <<
    if (g_set.personal && !add_edit(&match_skill, &edit_skill_personal, {"personal skills"}))
        NXLOG_W(kTag, "randomizer: too late to edit Skill.bin's personal skills");

    // >> after the personal copies; the maps and texts late, after Person.bin <<
    if (g_set.duels && !(add_edit(&match_skill, &edit_skill_duels, {"duels"}) &&
                         add_edit(&match_duel_map, &edit_duel_map, {"duels"}, true) &&
                         add_edit(&match_duel_msg, &edit_duel_msg, {"duels"}, true)))
        NXLOG_W(kTag, "randomizer: too late to edit the duels");

    // >> the item pool is the vanilla Item.bin's: read before the spells edit it <<
    if ((items || gifts || g_set.classes || g_set.drops) &&
        !add_edit(&match_item, &edit_item_pool, {"item draws"}))
        NXLOG_W(kTag, "randomizer: too late to read the item pool: chests, shops, box drops and gifts are left as they are");

    // >> late: these files come before Item.bin <<
    if (g_set.chests && !add_edit(&match_hub_dispos, &edit_chests, {"chests"}, true))
        NXLOG_W(kTag, "randomizer: too late to edit the chests");
    if (g_set.boxdrops && !(add_edit(&match_dungeon, &edit_boxes, {"box drops"}, true) &&
                            add_edit(&match_hub_dispos, &edit_fixed_boxes, {"box drops"}, true)))
        NXLOG_W(kTag, "randomizer: too late to edit the box drops");

    if (g_set.townitems && !add_edit(&match_hub, &edit_town_items, {"town pickups"}, true))
        NXLOG_W(kTag, "randomizer: too late to edit the town pickups");
    if (g_set.subquests && !add_edit(&match_subquest, &edit_subquests, {"subquests"}, true))
        NXLOG_W(kTag, "randomizer: too late to edit the subquest rewards");

    // >> the spells, and the weapons other parts read; before Person.bin in path order <<
    if ((g_set.spells || g_set.spell_uses || g_set.classes || g_set.gifts || g_set.duels || g_set.drops || g_set.bal || placeDraws()) &&
        !add_edit(&match_item, &edit_item, some({{placeDraws(), "the second Eshmel"}, {g_set.bal, "bal"}, {g_set.spells != 0, "spells"}, {g_set.spell_uses, "spell cast limits"}, {g_set.classes, "classes"}, {g_set.gifts, "gifts"}, {g_set.duels, "duels"}, {g_set.drops, "enemy drops"}})))
        NXLOG_W(kTag, "randomizer: too late to edit Item.bin");

    // >> Item.bin goes on: shops, crates, then the unbound copies <<
    if (g_set.shops && !add_edit(&match_item, &edit_shops, {"shops"}))
        NXLOG_W(kTag, "randomizer: too late to edit the shops");
    if (g_set.crates && !add_edit(&match_item, &edit_crates, {"crates"}))
        NXLOG_W(kTag, "randomizer: too late to edit the crates");

    if (g_set.searches && !add_edit(&matchGmap, &editSearches, {"searches"}))
        NXLOG_W(kTag, "randomizer: too late to edit the world-map searches");

    // >> the lords' own weapons, as unbound copies; the item draws hand these out <<
    if ((items || gifts || g_set.drops) && !add_edit(&match_item, &edit_item_unbound, {"item draws"}))
        NXLOG_W(kTag, "randomizer: too late to add the lords' own weapons' unbound copies");

    // >> the classes, and what other parts read of Job.bin <<
    if ((g_set.classes || g_set.stats || g_set.growths || g_set.personal || g_set.gifts || g_set.arts || g_set.duels || g_set.drops || g_set.bal || placeDraws()) &&
        !add_edit(&match_job, &edit_job, some({{placeDraws(), "the second Eshmel"}, {g_set.bal, "bal"}, {g_set.classes, "classes"}, {stats, "stats"}, {g_set.personal != 0, "personal skills"}, {g_set.gifts, "gifts"}, {g_set.arts != 0, "combat arts"}, {g_set.duels, "duels"}, {g_set.drops, "enemy drops"}})))
        NXLOG_W(kTag, "randomizer: too late to edit Job.bin: classes are not randomized");

    // >> read before its edits <<
    if (g_set.drops && !add_edit(&match_person, &read_person_drops, {"enemy drops"}))
        NXLOG_W(kTag, "randomizer: too late to read Person.bin for the enemy drops");

    // >> late: Person.bin names the bosses <<
    if ((g_set.spells || g_set.classes || g_set.drops) &&
        !add_edit(&match_dispos, &edit_dispos, some({{g_set.spells != 0, "spells"}, {g_set.classes, "classes"}, {g_set.drops, "enemy drops"}}), true))
        NXLOG_W(kTag, "randomizer: too late to edit the maps' bosses");

    // >> Script/ comes after GameData/; the tables are late edits <<
    if (gifts && !add_edit(&match_gift_script, &edit_gift_script, some({{g_set.gifts, "gifts"}, {g_set.mapchests, "map chests"}})))
        NXLOG_W(kTag, "randomizer: too late to edit the scripts' gifts and battle-map chests");
    if (g_set.gifts && !(add_edit(&match_item, &edit_gift_items, {"gifts"}) &&
                         add_edit(&match_gift_table, &edit_gift_table, {"gifts"}, true)))
        NXLOG_W(kTag, "randomizer: too late to edit the story gifts' tables");

    const std::set<std::string> person =
        some({{g_set.on, "units"}, {g_set.diadems, "Diadems"}, {g_set.spells != 0, "spells"}, {g_set.classes, "classes"}, {stats, "stats"},
              {g_set.personal != 0, "personal skills"}, {g_set.gifts, "gifts"}, {g_set.arts != 0, "combat arts"}, {g_set.duels, "duels"}});

    const std::string extras = std::string(g_set.diadems ? ", Diadems" : "") +
                               (g_set.spells ? ", spells (" + spell_mode_name(g_set.spells) + ")" : "") +
                               (g_set.spell_uses ? ", spell cast limits" : "") + (g_set.classes ? ", classes" : "") +
                               (stats ? std::string(", stats (bases ") + stats_mode_name(g_set.stats) + ", growths " +
                                            stats_mode_name(g_set.growths) + ")"
                                      : "") +
                               (g_set.personal ? std::string(", personal skills (") + personal_mode_name(g_set.personal) + ", fit " +
                                                     (g_set.personal_fit ? "class" : "random") + ")"
                                               : "") +
                               (g_set.chests ? ", chests" : "") + (g_set.shops ? ", shops" : "") + (g_set.boxdrops ? ", box drops" : "") + (g_set.townitems ? ", town pickups" : "") + (g_set.subquests ? ", subquests" : "") + (g_set.crates ? ", crates" : "") + (g_set.searches ? ", searches" : "") +
                               (g_set.gifts ? ", gifts" : "") + (g_set.mapchests ? ", map chests" : "") +
                               (g_set.arts ? ", combat arts (" + art_mode_name(g_set.arts) + ")" : "") + (g_set.duels ? ", duels" : "") +
                               (g_set.drops ? ", enemy drops" : "") + (g_set.bal ? ", bal" : "");

    if (!g_set.on) {
        const bool ok = (!g_set.diadems && !g_set.spells && !g_set.classes && !stats && !g_set.personal && !g_set.gifts && !g_set.arts &&
                         !g_set.duels) ||
                        add_edit(&match_person, &edit_person, person);
        if (g_set.bal && !addBal()) NXLOG_W(kTag, "randomizer: too late to add bal");
        NXLOG_I(kTag, "randomizer: units off, seed %" PRIu64 "%s%s", g_set.seed, extras.c_str(),
                ok ? " (the GameData files are edited as they load)" : ": too late to edit the files, applies at the next start");
        msg_names_install();
        addTitles();
        addKasumi();
        if (!add_edit(&match_assets, &edit_assets, {"the second Eshmel"}, true))
            NXLOG_W(kTag, "randomizer: too late to add Kasumi's look");
        return;
    }

    msg_names_install();   // Katarina's and the second Eshmel's names
    if (!add_edit(&match_eye_rig, &edit_eye_rig, {"units"}))
        NXLOG_W(kTag, "randomizer: too late to rename the portrait rigs' eye slots");
    addKasumi();

    if (!add_edit(&match_quotes, &edit_quotes, {"units"}, true))
        NXLOG_W(kTag, "randomizer: too late to rewrite the level-up, death and retreat speakers");
    if (!add_edit(&matchAnimset, &editAnimset, {"units"}) || !addMotions())
        NXLOG_W(kTag, "randomizer: too late to add the Blaze Arts animations");
    addTitles();
    if (!add_edit(&match_profile, &edit_profile, {"units"}, true))
        NXLOG_W(kTag, "randomizer: too late to edit Martila's profile");

    const bool ok = add_edit(&match_person, &edit_person, person) &&
                    add_edit(&match_assets, &edit_assets, {"units"}, true);
    if (g_set.bal && !addBal()) NXLOG_W(kTag, "randomizer: too late to add bal");
    NXLOG_I(kTag, "randomizer: on, seed %" PRIu64 "%s%s%s%s%s", g_set.seed, g_set.force.empty() ? "" : ", forced ", g_set.force.c_str(),
            g_set.eshmel == 2 ? ", second Eshmel (hood)" : g_set.eshmel ? ", second Eshmel" : "", extras.c_str(),
            ok ? " (GameData/Person.bin and AssetTable.bin are edited as they load)" : ": too late to edit the files, applies at the next start");
}
}  // namespace nxrt::games::ObeliskChamber
