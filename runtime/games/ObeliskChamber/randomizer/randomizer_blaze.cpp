// >> Blaze Arts and Overblaze animations: whoever takes a slot that has them gets that slot's <<
// >> those with an Overblaze animation of their own keep it; swaps between a man and a woman are left out: their skeletons differ <<
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

namespace {
constexpr const char* kTableSets = "AnimSet(\xe3\x83\x90\xe3\x83\x88\xe3\x83\xab\xe7\x94\xa8)";   // AnimSet(バトル用) [for battle]
constexpr const char* kCohenAid = "AID_\xe3\x82\xb3\xe3\x83\xbc\xe3\x82\xa8\xe3\x83\xb3";   // AID_コーエン [Cohen]
constexpr const char* kMotions[] = {"BlazeArts1", "BlazeArts2", "BlazeArts3"};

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

bool setsAdded = false;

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

struct LookEntry {
    std::vector<std::string> terms;
    std::string name;
};

std::vector<LookEntry> lookEntries() {
    std::vector<LookEntry> out;
    for (const BlazeSwap& swap : blazeSwaps) {
        const Slot& slot = *findSlot(swap.slot);
        const bool keeps = swap.rep == kKasumiAid || (findSlot(swap.rep) && swap.rep != kMahnaAid && swap.rep != kCohenAid);
        out.push_back({{swap.rep}, keeps ? blazeOnly(slot.own) : slot.own});
        for (const auto& [term, name] : slot.others) out.push_back({{swap.rep, term}, keeps ? blazeOnly(name) : name});
    }
    return out;
}
}  // namespace

bool blazeSlot(const std::string& aid) { return findSlot(aid) != nullptr; }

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
    for (const auto& [src, fresh] : kNewSets) ok = ok && rows.count(src) && !rows.count(fresh);

    std::vector<uint8_t> out(file->data, file->data + file->size);
    const size_t added = ok ? std::size(kNewSets) : 0;
    if (ok) {
        const uint64_t end = t.rec(t.count);
        const uint32_t lastRow = b.u32(t.rec(t.count - 1) + 0x14) >> 16;
        Grow e(file->data, file->size);
        e.set_u32(t.obj + 0x10, uint32_t(t.count + added) << 16);
        e.insert(end, std::vector<uint8_t>(t.rec_size * added, 0));

        for (uint32_t i = 0; i < added; ++i) {
            const std::string src = kNewSets[i][0], fresh = kNewSets[i][1];
            const uint64_t rec = end + uint64_t(t.rec_size) * i, old = rows[src];
            e.set_ptr(rec + 8, fresh);
            e.set_u32(rec + 0x10, 0x10000u | (t.count + i));
            e.set_u32(rec + 0x14, (lastRow + 1 + i) << 16 | (b.u32(old + 0x14) & 0xFFFFu));

            for (uint32_t off : fields) {
                const char* text = b.string(old + off);
                const std::string motion = text ? text : "";
                if (!motion.empty())   // "&" stands for the set's own name -> write the source's
                    e.set_ptr(rec + off, motion == "&" ? src + "&" : src + "_" + motion.substr(1));
            }
            e.add_label(rec, fresh);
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
    const std::vector<LookEntry> entries = lookEntries();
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

    std::string names;
    for (const BlazeSwap& swap : blazeSwaps) names += (names.empty() ? "" : ", ") + swap.names;
    NXLOG_I(kTag, "randomizer: AssetTable.bin: Blaze Arts: %s; %zu look entries (fnv1a64 %016" PRIx64 ")",
            names.empty() ? "no swap within one sex" : names.c_str(), added, fnv1a64(out));
    return out;
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
