// >> Blaze Arts and Overblaze animations: whoever takes a slot that has them gets that slot's <<
// >> those with an Overblaze animation of their own keep it <<
// >> men and women have different skeletons, so a swap between them plays a copy of the motions, fitted to the other one <<
#include "randomizer_internal.h"

#include <stdexcept>
#include <string_view>

#include <zstd.h>

namespace nxrt::games::ObeliskChamber::randomizer {

namespace {
constexpr const char* kTableSets = "AnimSet(\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe7\x94\xa8)";   // AnimSet(バトル用) [for battle]
constexpr const char* kCohenAid = "AID_\xe3\x82\xb3\xe3\x83\xbc\xe3\x82\xa8\xe3\x83\xb3";   // AID_コーエン [Cohen]
constexpr const char* kMotions[] = {"BlazeArts1", "BlazeArts2", "BlazeArts3", "OverBlaze1"};
constexpr size_t kBlazeOnly = 3;

// >> each slot's animation set, then the ones it has on a condition <<
struct Slot {
    const char* aid;
    const char* own;
    std::vector<std::pair<const char*, const char*>> others;
};

const Slot kSlots[] = {
    {"AID_\xe3\x82\xab\xe3\x82\xa4", "AB_017MA_W0", {{"AID_\xe3\x82\xab\xe3\x82\xa4" "1\xe7\xab\xa0", "AB_717MA_W0"}}},   // AID_カイ [Cai], AID_カイ1章 [Cai, chapter 1]
    {"AID_\xe3\x83\x99\xe3\x83\xab\xe3\x83\x88\xe3\x83\xa9\xe3\x83\xb3", "AB_018MA_W0", {}},   // AID_ベルトラン [Bertrand]
    {"AID_\xe3\x83\x87\xe3\x82\xa3\xe3\x83\xbc\xe3\x83\x88\xe3\x83\xaa\xe3\x83\x92", "AB_019MA_W0", {}},   // AID_ディートリヒ [Dietrich]
    {"AID_\xe3\x82\xbf\xe3\x83\xaa\xe3\x83\xa0\xe3\x83\xbc\xe3\x83\xb3", "AB_020MA_W0",   // AID_タリムーン [Talimun], AID_タリムーン冥将 [Talimun, Underworld general]
     {{kUnderworld, "AB_020bMA_W0"}, {"AID_\xe3\x82\xbf\xe3\x83\xaa\xe3\x83\xa0\xe3\x83\xbc\xe3\x83\xb3\xe5\x86\xa5\xe5\xb0\x86", "AB_020bMA_W0"}}},
    {"AID_\xe3\x82\xaa\xe3\x83\xab\xe3\x83\x98\xe3\x83\xab", "AB_021FA_W0", {}},   // AID_オルヘル [Orchel]
    {"AID_\xe3\x82\xbb\xe3\x82\xaa\xe3\x83\x89\xe3\x83\xa9", "AB_022FA_W0", {}},   // AID_セオドラ [Theodora]
    {"AID_\xe3\x83\xac\xe3\x83\x80", "AB_023FA_W0",   // AID_レダ [Leda], AID_レダ冥将 [Leda, Underworld general]
     {{kUnderworld, "AB_023bFA_W0"}, {"AID_\xe3\x83\xac\xe3\x83\x80\xe5\x86\xa5\xe5\xb0\x86", "AB_023bFA_W0"}}},
    {"AID_\xe3\x82\xa2\xe3\x83\x8a\xe3\x83\x88\xe3\x83\xaa\xe3\x82\xa2", "AB_024FA_W0", {}},   // AID_アナトリア [Anatolia]

    {kMahnaAid, "AB_104kFA_W0",   // AID_マリア冥将 [Maria, Underworld general]
     {{kUnderworld, "AB_104mFA_W0"}, {"AID_\xe3\x83\x9e\xe3\x83\xaa\xe3\x82\xa2\xe5\x86\xa5\xe5\xb0\x86", "AB_104mFA_W0"}}},
    {kCohenAid, "AB_175MA_W0", {}},
};

// >> new sets with only the Blaze Arts, for those who keep their own Overblaze; Mahna's sets hold her idle and dance too <<
constexpr const char* kNewSets[][2] = {
    {"AB_017MA_W0", "AB_017kMA_W0"}, {"AB_717MA_W0", "AB_717kMA_W0"}, {"AB_018MA_W0", "AB_018kMA_W0"}, {"AB_019MA_W0", "AB_019kMA_W0"},
    {"AB_020MA_W0", "AB_020kMA_W0"}, {"AB_021FA_W0", "AB_021kFA_W0"}, {"AB_022FA_W0", "AB_022kFA_W0"}, {"AB_023FA_W0", "AB_023kFA_W0"},
    {"AB_024FA_W0", "AB_024kFA_W0"}, {"AB_104FA_W0", "AB_104kFA_W0"}, {"AB_104bFA_W0", "AB_104mFA_W0"},
};

// >> the sets' motion files; each gets a copy for the other sex <<
struct SetFiles {
    const char* set;
    std::vector<const char*> motions;
};

const SetFiles kFiles[] = {
    {"AB_017MA_W0", {"BlazeArts1", "BlazeArts2", "OverBlaze1"}}, {"AB_717MA_W0", {"BlazeArts1"}}, {"AB_018MA_W0", {"BlazeArts1", "OverBlaze1"}},
    {"AB_019MA_W0", {"BlazeArts1", "BlazeArts2", "OverBlaze1"}}, {"AB_020MA_W0", {"BlazeArts1", "OverBlaze1"}}, {"AB_020bMA_W0", {"BlazeArts1"}},
    {"AB_021FA_W0", {"BlazeArts1", "BlazeArts2", "OverBlaze1"}}, {"AB_022FA_W0", {"BlazeArts1", "BlazeArts2", "OverBlaze1"}},
    {"AB_023FA_W0", {"BlazeArts1", "BlazeArts2", "OverBlaze1"}}, {"AB_023bFA_W0", {"BlazeArts1", "BlazeArts2"}},
    {"AB_024FA_W0", {"BlazeArts1", "BlazeArts2", "BlazeArts3", "OverBlaze1"}}, {"AB_104FA_W0", {"BlazeArts1"}},
    {"AB_104bFA_W0", {"BlazeArts1"}}, {"AB_175MA_W0", {"BlazeArts1"}},
};
constexpr const char* kStanding[] = {"AB_999MA_W0_IdleLoop", "AB_999FA_W0_IdleLoop"};   // the bone positions are read from these

// >> what sits on the ground, not on another bone: the hip is scaled by the leg length, the others only in height <<
constexpr const char* kHip = "Jnt_C_Hip";
constexpr const char* kGroundBones[] = {"Loc_C_Center", "Loc_L_Camera", "Loc_R_Camera", "Loc_Reserve"};
constexpr const char* kRootBones[] = {"Grp_Jnt", "Loc_C_Trans"};   // the unit's own place on the map stays
constexpr const char* kLegBones[] = {"Jnt_L_Leg2", "Jnt_L_Foot"};
constexpr size_t kBoneSize = 56, kCurveSize = 48;
constexpr uint32_t kPosition = 0x10;

bool setsAdded = false;
std::map<std::string, std::array<float, 3>> bodies[std::size(kStanding)];
std::map<std::string, uint64_t> fitted;

const Slot* findSlot(const std::string& aid) {
    for (const Slot& s : kSlots)
        if (aid == s.aid) return &s;
    return nullptr;
}

std::string blazeOnly(const std::string& name) {
    for (const auto& [src, fresh] : kNewSets)
        if (name == src) return fresh;
    return name;
}

// >> AB_017MA_W0 -> AB_017FA_W0; also for a motion of the set <<
size_t sexAt(const std::string& name) { return name.find("A_W") - 1; }

std::string otherSex(std::string name) {
    char& sex = name[sexAt(name)];
    sex = sex == 'M' ? 'F' : 'M';
    return name;
}

std::string motionPath(const std::string& name) {
    const size_t body = name.find('_') + 1, weapon = name.find('_', body) + 1, motion = name.find('_', weapon);
    return "/Animation/AB/" + name.substr(body, weapon - body - 1) + "/" + name.substr(weapon, motion - weapon) + "/" + name + ".bfres.zst";
}

const std::map<std::string, std::string>& motionCopies() {
    static const std::map<std::string, std::string> copies = [] {
        std::map<std::string, std::string> out;
        for (const SetFiles& f : kFiles)
            for (const char* motion : f.motions) {
                const std::string name = std::string(f.set) + "_" + motion;
                out[lower(motionPath(otherSex(name)))] = name;
            }
        return out;
    }();
    return copies;
}

struct Bone {
    size_t base = 0;
    std::vector<size_t> curves;
};

template <typename T>
T readAt(const std::vector<uint8_t>& d, size_t at) {
    if (at > d.size() || d.size() - at < sizeof(T)) throw std::out_of_range("a motion file is cut short");
    T v;
    std::memcpy(&v, d.data() + at, sizeof(T));
    return v;
}

void writeAt(std::vector<uint8_t>& d, size_t at, double value) {
    const float v = static_cast<float>(value);
    std::memcpy(d.data() + at, &v, 4);
}

std::vector<std::pair<std::string, Bone>> motionBones(const std::vector<uint8_t>& d) {
    const std::string_view all(reinterpret_cast<const char*>(d.data()), d.size());
    const size_t head = all.find("FSKA");
    if (head == std::string_view::npos) return {};
    const size_t first = readAt<uint64_t>(d, head + 0x28);
    std::vector<std::pair<std::string, Bone>> out;

    for (size_t i = 0; i < readAt<uint16_t>(d, head + 0x4C); ++i) {
        const size_t rec = first + kBoneSize * i, name = readAt<uint64_t>(d, rec), curves = readAt<uint64_t>(d, rec + 8);
        Bone bone;
        bone.base = readAt<uint64_t>(d, rec + 16);
        for (size_t k = 0; k < readAt<uint8_t>(d, rec + 46); ++k) bone.curves.push_back(curves + kCurveSize * k);
        const size_t size = readAt<uint16_t>(d, name);
        if (name + 2 > d.size() || size > d.size() - name - 2) throw std::out_of_range("a motion file is cut short");
        out.push_back({std::string(all.substr(name + 2, size)), bone});
    }
    return out;
}

bool unpack(const NxModFile* file, std::vector<uint8_t>* out) {
    const unsigned long long size = ZSTD_getFrameContentSize(file->data, static_cast<size_t>(file->size));
    if (size == ZSTD_CONTENTSIZE_ERROR || size == ZSTD_CONTENTSIZE_UNKNOWN || size > (64ull << 20)) {
        g_damage = "not a zstd frame with its size";
        return false;
    }
    out->resize(static_cast<size_t>(size));
    const size_t got = ZSTD_decompress(out->data(), out->size(), file->data, static_cast<size_t>(file->size));
    if (!ZSTD_isError(got) && got == size) return true;
    g_damage = "does not decompress";
    return false;
}

std::vector<uint8_t> fitMotion(const std::vector<uint8_t>& d, const std::string& name) {
    const bool male = name[sexAt(name)] == 'M';
    const auto &own = bodies[male ? 0 : 1], &other = bodies[male ? 1 : 0];
    std::vector<uint8_t> out = d;
    const std::string_view all(reinterpret_cast<const char*>(d.data()), d.size());
    for (size_t at = all.find(name); at != std::string_view::npos; at = all.find(name, at + 1)) out[at + sexAt(name)] = male ? 'F' : 'M';

    double ownLeg = 0, otherLeg = 0;
    for (const char* bone : kLegBones) ownLeg += std::fabs(double(own.at(bone)[0])), otherLeg += std::fabs(double(other.at(bone)[0]));
    const double ratio = otherLeg / ownLeg;

    for (const auto& [bone, where] : motionBones(d)) {
        const bool hip = bone == kHip;
        bool ground = hip, root = false;
        for (const char* prefix : kGroundBones) ground = ground || bone.rfind(prefix, 0) == 0;
        for (const char* r : kRootBones) root = root || bone == r;
        if (!ground && (root || !own.count(bone) || !other.count(bone))) continue;

        for (uint32_t axis = 0; axis < 3; ++axis) {
            const double factor = hip || (ground && axis == 1) ? ratio : 1.0;
            const double shift = ground ? 0.0 : double(other.at(bone)[axis]) - double(own.at(bone)[axis]);
            const size_t at = where.base + 28 + 4 * axis;
            writeAt(out, at, readAt<float>(d, at) * factor + shift);

            for (size_t curve : where.curves)
                if (readAt<uint32_t>(d, curve + 20) == kPosition + 4 * axis) {
                    writeAt(out, curve + 32, readAt<float>(d, curve + 32) * factor);
                    writeAt(out, curve + 36, readAt<float>(d, curve + 36) * factor + shift);
                    writeAt(out, curve + 40, readAt<float>(d, curve + 40) * factor);
                }
        }
    }
    return out;
}

struct LookEntry {
    std::vector<std::string> terms;
    std::string name;
};

std::vector<LookEntry> lookEntries(const std::vector<BlazeSwap>& swaps) {
    std::vector<LookEntry> out;
    for (const BlazeSwap& swap : swaps) {
        const Slot& slot = *findSlot(swap.slot);
        const bool keeps = swap.rep == kKasumiAid || swap.rep == kSecondAid || (findSlot(swap.rep) && swap.rep != kMahnaAid && swap.rep != kCohenAid);
        const auto pick = [&](const std::string& set) {
            const std::string name = keeps ? blazeOnly(set) : set;
            return swap.crossed ? otherSex(name) : name;
        };
        out.push_back({{swap.rep}, pick(slot.own)});
        for (const auto& [term, name] : slot.others) out.push_back({{swap.rep, term}, pick(name)});
    }
    return out;
}

struct NewSet {
    std::string src, name;
    size_t motions;
};

std::vector<NewSet> newSets() {
    std::vector<NewSet> out;
    for (const auto& [src, fresh] : kNewSets) out.push_back({src, fresh, kBlazeOnly});
    for (const SetFiles& f : kFiles)
        if (std::string(f.set).rfind("AB_104", 0) != 0) out.push_back({f.set, otherSex(f.set), std::size(kMotions)});
    for (const auto& [src, fresh] : kNewSets) out.push_back({src, otherSex(fresh), kBlazeOnly});
    return out;
}
}  // namespace

bool blazeSlot(const std::string& aid) { return findSlot(aid) != nullptr; }

bool addMotions() {
    bool ok = true;
    for (const auto& [path, name] : motionCopies())
        ok = services::modapi::add_runtime_copy("randomizer", motionPath(name), motionPath(otherSex(name))) && ok;
    return add_edit(&matchBody, &readBody, {"units"}) && add_edit(&matchMotion, &editMotion, {"units"}, true) && ok;
}

bool matchBody(const std::string& key) { return key == lower(motionPath(kStanding[0])) || key == lower(motionPath(kStanding[1])); }

void readBody(const NxModFile* file, void*) {
    std::vector<uint8_t> d;
    if (!unpack(file, &d)) return;
    auto& body = bodies["/" + lower(file_path(file)) == lower(motionPath(kStanding[0])) ? 0 : 1];
    body.clear();
    fitted.clear();
    for (const auto& [bone, where] : motionBones(d))
        body[bone] = {readAt<float>(d, where.base + 28), readAt<float>(d, where.base + 32), readAt<float>(d, where.base + 36)};
}

bool matchMotion(const std::string& key) { return motionCopies().count(key) != 0; }

void editMotion(const NxModFile* file, void*) {
    std::vector<uint8_t> d;
    if (bodies[0].empty() || bodies[1].empty() || !unpack(file, &d)) return;
    const std::string name = motionCopies().at("/" + lower(file_path(file)));
    const std::vector<uint8_t> out = fitMotion(d, name);

    std::vector<uint8_t> packed(ZSTD_compressBound(out.size()));
    const size_t size = ZSTD_compress(packed.data(), packed.size(), out.data(), out.size(), 3);
    if (ZSTD_isError(size)) return;
    file->replace(file, packed.data(), size);
    fitted[otherSex(name)] = fnv1a64(out);
}

bool matchAnimset(const std::string& key) { return key == "/gamedata/animset.bin"; }

void editAnimset(const NxModFile* file, void*) {
    setsAdded = false;
    Bin b;
    Table t;
    uint32_t fields[std::size(kMotions)] = {};
    bool ok = b.open(file->data, file->size) && find_table(b, kTableSets, &t) && t.count;
    for (size_t i = 0; ok && i < std::size(kMotions); ++i) ok = find_field(b, t, kMotions[i], 8, &fields[i]);
    if (!ok) {
        NXLOG_W(kTag, "randomizer: AnimSet.bin: not the animation table the randomizer knows: no Blaze Arts animations");
        return;
    }

    std::map<std::string, uint64_t> rows;
    for (uint32_t i = 0; i < t.count; ++i)
        if (const char* key = b.string(t.rec(i) + 8)) rows[key] = t.rec(i);
    const std::vector<NewSet> sets = newSets();
    for (const NewSet& s : sets) ok = ok && rows.count(s.src) && !rows.count(s.name);

    std::vector<uint8_t> out(file->data, file->data + file->size);
    const size_t added = ok ? sets.size() : 0;
    if (ok) {
        const uint64_t end = t.rec(t.count);
        const uint32_t lastRow = b.u32(t.rec(t.count - 1) + 0x14) >> 16;
        Grow e(file->data, file->size);
        e.set_u32(t.obj + 0x10, uint32_t(t.count + added) << 16);
        e.insert(end, std::vector<uint8_t>(t.rec_size * added, 0));

        for (uint32_t i = 0; i < added; ++i) {
            const std::string &src = sets[i].src, &name = sets[i].name;
            const uint64_t rec = end + uint64_t(t.rec_size) * i, old = rows[src];
            e.set_ptr(rec + 8, name);
            e.set_u32(rec + 0x10, 0x10000u | (t.count + i));
            e.set_u32(rec + 0x14, (lastRow + 1 + i) << 16 | (b.u32(old + 0x14) & 0xFFFFu));

            for (size_t m = 0; m < sets[i].motions; ++m) {
                const char* text = b.string(old + fields[m]);
                std::string motion = text ? text : "";
                if (motion.empty()) continue;
                if (motion[0] == '&')   // "&" stands for the set's own name -> write the source's
                    motion = motion == "&" ? src + "&" : src + "_" + motion.substr(1);
                e.set_ptr(rec + fields[m], name[sexAt(name)] == src[sexAt(src)] ? motion : otherSex(motion));
            }
            e.add_label(rec, name);
        }
        out = e.build();
        setsAdded = true;
    }

    NXLOG_I(kTag, "randomizer: AnimSet.bin: %zu Blaze Arts sets added (fnv1a64 %016" PRIx64 ")", added, fnv1a64(out));
    if (ok) file->replace(file, out.data(), out.size());
}

// >> the entries go to the end of the table, where they win <<
std::vector<uint8_t> blazeLooks(const std::vector<uint8_t>& d) {
    if (!setsAdded) return d;
    Bin b;
    Table t;
    uint32_t cond = 0, anim = 0;
    const bool ready = fitted.size() == motionCopies().size();
    std::vector<BlazeSwap> swaps;
    for (const BlazeSwap& s : blazeSwaps)
        if (ready || !s.crossed) swaps.push_back(s);
    const std::vector<LookEntry> entries = lookEntries(swaps);
    uint64_t pattern = 0;
    bool found = false;

    if (b.open(d.data(), d.size()) && find_table(b, kTableAssets, &t) && find_field(b, t, kFieldCond, 16, &cond) &&
        find_field(b, t, kFieldAnim, 16, &anim))
        for (uint32_t i = 0; i < t.count && !found; ++i) {   // an entry with nothing but animations
            pattern = t.rec(i);
            found = true;
            for (uint32_t o = 0; o < t.rec_size && found; o += 8) found = b.is_ptr(pattern + o) == (o == cond + 8 || o == anim + 8);
        }

    std::vector<uint8_t> out = d;
    const size_t added = found ? entries.size() : 0;
    if (added) {
        const uint64_t end = t.rec(t.count);
        const uint32_t lastRow = b.u32(t.rec(t.count - 1) + 0x14) >> 16;
        uint64_t room = 0;
        for (const LookEntry& l : entries) room += 24 + 8 * l.terms.size();
        std::vector<uint8_t> raw;
        const auto from = d.begin() + static_cast<std::ptrdiff_t>(kHeader + pattern);
        for (size_t i = 0; i < added; ++i) raw.insert(raw.end(), from, from + t.rec_size);

        Grow e(d.data(), d.size());
        e.set_u32(t.obj + 0x10, uint32_t(t.count + added) << 16);
        e.insert(b.data_size(), std::vector<uint8_t>(room, 0));
        e.insert(end, raw);

        uint64_t lists = b.data_size() + raw.size();
        for (uint32_t i = 0; i < added; ++i) {
            const LookEntry& l = entries[i];
            const uint64_t rec = end + uint64_t(t.rec_size) * i;
            e.set_u32(rec + 0x10, 0x10000u | (t.count + i));
            e.set_u32(rec + 0x14, (lastRow + 1 + i) << 16);

            e.set_u32(rec + cond, 1u | 16u << 16);
            e.set_ptr(rec + cond + 8, lists);
            e.set_u32(lists, uint32_t(l.terms.size()) | 8u << 16);
            e.set_ptr(lists + 8, lists + 16);
            for (size_t k = 0; k < l.terms.size(); ++k) e.set_ptr(lists + 16 + 8 * k, l.terms[k]);
            lists += 16 + 8 * l.terms.size();

            e.set_u32(rec + anim, 1u | 8u << 16);
            e.set_ptr(rec + anim + 8, lists);
            e.set_ptr(lists, l.name);
            lists += 8;
        }
        out = e.build();
    }

    uint64_t total = 0;
    for (const auto& [name, sum] : fitted) total ^= sum;
    NXLOG_I(kTag, "randomizer: Animation: %zu Blaze Arts motions fitted to the other sex (fnv1a64 %016" PRIx64 ")", fitted.size(), total);
    std::string names;
    for (const BlazeSwap& swap : swaps) names += (names.empty() ? "" : ", ") + swap.names + (swap.crossed ? " (fitted)" : "");
    NXLOG_I(kTag, "randomizer: AssetTable.bin: Blaze Arts: %s; %zu look entries (fnv1a64 %016" PRIx64 ")",
            names.empty() ? "none" : names.c_str(), added, fnv1a64(out));
    return out;
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
