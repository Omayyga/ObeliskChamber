// SPDX-License-Identifier: GPL-3.0-or-later
// Martila: Maria's disguise on Leda's route, played by whoever replaces Maria, and her Part 3 look. AssetTable.bin (edit_assets, after
// the class outfits), Msg/<language>/1_LED_Battle.msbt and the other files that name her (edit_quotes), Profile.bin (edit_profile).
// randomizer/martila.py in Python (its docstring says what and why).
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

namespace {
using Strings = std::vector<std::string>;
// the lines: ATR1 fields (byte offsets in a record), Maria's slot's speaker, the name Martila's lines show, the files that have them
constexpr size_t kSpeakerField = 12, kDisplayField = 16, kPortraitField = 20;
constexpr const char* kMahnaSpeaker = "\xe3\x83\x9e\xe3\x83\xbc\xe3\x83\x8a";   // マーナ
constexpr const char* kMartilaDisplay = "Martira";
const char* const kMartilaFiles[] = {"1_led_battle", "1_led_c04", "1_led_c09", "1_led_c11", "mv14_05", "die"};   // lower case
constexpr const char* kProfileTable = "\xe3\x83\x97\xe3\x83\xad\xe3\x83\x95\xe3\x82\xa3\xe3\x83\xbc\xe3\x83\xab";   // プロフィール
constexpr const char* kProfileKey = "PRF_\xe3\x83\x9e\xe3\x83\xab\xe3\x83\x86\xe3\x82\xa3\xe3\x83\xa9";              // PRF_マルティラ
constexpr const char* kAliasField = "\xe5\x81\xbd\xe5\x90\x8d";                                                     // 偽名

// The asset table's look entries and their conditions (empty when the table is not the one this knows)
struct Looks {
    Bin b;
    Table assets;
    uint32_t f_cond = 0, f_look = 0, f_out[std::size(kOutfitFields)] = {};
    std::vector<uint64_t> entries;
    std::vector<std::vector<Strings>> conds;
    std::string str(uint64_t at) const {
        const char* s = b.string(at);
        return s ? s : "";
    }
};

bool read_looks(const std::vector<uint8_t>& d, Looks* l) {
    Bin& b = l->b;
    bool ok = b.open(d.data(), d.size()) && find_table(b, kTableAssets, &l->assets) && l->assets.count &&
              find_field(b, l->assets, kFieldCond, 16, &l->f_cond) && find_field(b, l->assets, kFieldLook, 16, &l->f_look);
    for (size_t i = 0; ok && i < std::size(kOutfitFields); ++i)
        ok = find_field(b, l->assets, kOutfitFields[i], kOutfitFieldSizes[i], &l->f_out[i]);
    if (!ok) return false;
    auto strings = [&](uint64_t at) {
        Strings out;
        if (b.is_ptr(at + 8))
            for (uint32_t i = 0; i < (b.u32(at) & 0xFFFF); ++i) {
                const char* s = b.string(b.u64(at + 8) + 8ull * i);
                out.push_back(s ? s : "");
            }
        return out;
    };
    for (uint32_t i = 0; i < l->assets.count; ++i) {
        const uint64_t rec = l->assets.rec(i);
        std::vector<Strings> alts;
        const uint32_t word = b.u32(rec + l->f_cond);
        if (b.is_ptr(rec + l->f_cond + 8))
            for (uint32_t k = 0; k < (word & 0xFFFF); ++k) alts.push_back(strings(b.u64(rec + l->f_cond + 8) + uint64_t(word >> 16) * k));
        l->entries.push_back(rec), l->conds.push_back(std::move(alts));
    }
    return true;
}

bool has(const std::vector<Strings>& alts, const Strings& alt) { return std::find(alts.begin(), alts.end(), alt) != alts.end(); }
bool has(const Strings& alt, const std::string& t) { return std::find(alt.begin(), alt.end(), t) != alt.end(); }
}  // namespace

// randomizer/martila.py apply_assets(): a new look entry "AID_マーナ & 3部" right after the Martila entry (a copy of it: its pointers
// but its condition, a list of its own, and kOutfitFields: none, a list's element size kept), which also gets "AID_マーナ & 3部 & <g>"
// for each g of kOutfitGate; and with `rep` (the replacement's asset key, when it has an "rep & 3部" entry with a look): in every look
// entry with no kEshmelAid alternative, each alternative with rep and 3部 gets a twin with kMartilaFlag in its place, those of rep's
// personal outfit entry (it has "rep & 3部 & JID_無職"; rep & 3部 & <g>) one alternative "rep & kMartilaFlag" instead, and each with rep
// and !3部 also !kMartilaFlag. The new condition list, then the rebuilt ones (the Martila entry's first, then file order), at the end of
// the data; every look entry's header then follows its position (as assets_outfits). `d` unchanged when there is nothing to do.
std::vector<uint8_t> assets_martila(const std::vector<uint8_t>& d, const std::string& rep, size_t* added, std::string* rep_change) {
    *added = 0;
    rep_change->clear();
    Looks l;
    if (!read_looks(d, &l)) {
        NXLOG_W(kTag, "randomizer: AssetTable.bin: not the asset table the randomizer knows: no Martila");
        return d;
    }
    const Bin& b = l.b;
    const std::vector<uint64_t>& entries = l.entries;
    const std::string part3 = kPart3, flag = kMartilaFlag, mahna = kMahnaAid;
    const uint32_t size = l.assets.rec_size;
    size_t martila = entries.size();
    bool mahna_part3 = false;
    for (size_t i = 0; i < entries.size(); ++i) {
        if (martila == entries.size() && l.conds[i] == std::vector<Strings>{{mahna, flag}} && l.str(entries[i] + l.f_look) == kMartilaLook)
            martila = i;
        mahna_part3 = mahna_part3 || has(l.conds[i], {mahna, part3});
    }
    std::map<size_t, std::vector<Strings>> rebuilt;   // entry index -> its new alternatives
    const bool insert = martila < entries.size() && !mahna_part3;
    if (insert) {
        std::vector<Strings> a = l.conds[martila];
        for (const char* g : kOutfitGate) a.push_back({mahna, part3, g});
        rebuilt[martila] = a;
        *added = 1;
    }
    if (!rep.empty() && rep != mahna) {
        bool look3 = false;
        for (size_t i = 0; i < entries.size() && !look3; ++i) look3 = has(l.conds[i], {rep, part3}) && !l.str(entries[i] + l.f_look).empty();
        if (!look3) {
            *rep_change = rep + ": no Part 3 look, its own as Martila";
        } else {
            size_t n = 0;
            for (size_t i = 0; i < entries.size(); ++i) {
                if (rebuilt.count(i)) continue;
                bool eshmel = false;
                for (const Strings& alt : l.conds[i]) eshmel = eshmel || has(alt, kEshmelAid);
                if (eshmel) continue;
                const bool outfit_entry = has(l.conds[i], {rep, part3, kOutfitGate[0]});
                std::vector<Strings> now_alts;
                bool worn = false;
                for (const Strings& alt : l.conds[i]) {
                    now_alts.push_back(alt);
                    if (has(alt, rep) && has(alt, part3)) {
                        bool gate = false;
                        for (const char* g : kOutfitGate) gate = gate || (alt.size() == 3 && alt[2] == g);
                        if (outfit_entry && gate && alt[0] == rep && alt[1] == part3) {
                            worn = true;
                        } else {
                            Strings twin = alt;
                            for (std::string& t : twin)
                                if (t == part3) t = flag;
                            now_alts.push_back(twin);
                        }
                    } else if (has(alt, rep) && has(alt, "!" + part3)) {
                        now_alts.back().push_back("!" + flag);
                    }
                }
                if (worn) now_alts.push_back({rep, flag});
                if (now_alts != l.conds[i]) rebuilt[i] = now_alts, ++n;
            }
            *rep_change = rep + ": Part 3 look as Martila (" + std::to_string(n) + " look entries)";
        }
    }
    if (!insert && rebuilt.empty()) return d;
    auto cond_size = [](const std::vector<Strings>& a) {
        uint64_t n = 16 * a.size();
        for (const Strings& alt : a) n += 8 * alt.size();
        return n;
    };
    std::vector<size_t> order;   // the Martila entry first, then file order
    if (rebuilt.count(martila)) order.push_back(martila);
    for (const auto& [i, a] : rebuilt)
        if (i != martila) order.push_back(i);
    const std::vector<Strings> new_alts = insert ? std::vector<Strings>{{mahna, part3}} : std::vector<Strings>{};
    uint64_t aux_size = cond_size(new_alts);
    for (size_t i : order) aux_size += cond_size(rebuilt[i]);
    const uint64_t data_end = b.data_size(), pos = insert ? entries[martila] : 0;
    Grow e(d.data(), d.size());
    e.set_u32(l.assets.obj + 0x10, uint32_t(l.assets.count + (insert ? 1 : 0)) << 16);
    e.insert(data_end, std::vector<uint8_t>(aux_size, 0));
    if (insert) e.insert(pos + size, std::vector<uint8_t>(d.data() + kHeader + pos, d.data() + kHeader + pos + size));
    auto now = [&](uint64_t at) { return at + (insert && pos + size <= at ? size : 0) + (at >= data_end ? aux_size : 0); };
    auto cond_list = [&](uint64_t at, const std::vector<Strings>& a) {
        uint64_t strs = at + 16 * a.size();
        for (size_t k = 0; k < a.size(); ++k) {
            e.set_u32(at + 16 * k, uint32_t(a[k].size()) | 8u << 16);
            e.set_ptr(at + 16 * k + 8, strs);
            for (size_t m = 0; m < a[k].size(); ++m) e.set_ptr(strs + 8 * m, a[k][m]);
            strs += 8 * a[k].size();
        }
        return strs;
    };
    uint64_t lists = now(data_end) - aux_size;
    if (insert) {
        const uint64_t rec = pos + size;   // the new entry: the bytes copied, its pointers not yet
        auto skipped = [&](uint32_t o) {
            if (o == l.f_cond + 8) return true;
            for (size_t f = 0; f < std::size(kOutfitFields); ++f)
                if (o >= l.f_out[f] && o < l.f_out[f] + kOutfitFieldSizes[f]) return true;
            return false;
        };
        for (uint32_t o = 0; o < size; o += 8)
            if (b.is_ptr(pos + o) && !skipped(o)) e.copy_ptr(rec + o, pos + o);
        for (size_t f = 0; f < std::size(kOutfitFields); ++f) {
            std::memset(e.data().data() + rec + l.f_out[f], 0, kOutfitFieldSizes[f]);
            if (kOutfitFieldSizes[f] == 16) e.set_u32(rec + l.f_out[f], b.u32(pos + l.f_out[f]) & 0xFFFF0000u);   // a list: empty
        }
        e.set_u32(rec + l.f_cond, uint32_t(new_alts.size()) | 16u << 16);
        e.set_ptr(rec + l.f_cond + 8, lists);
        lists = cond_list(lists, new_alts);
    }
    for (size_t i : order) {
        e.set_u32(now(entries[i]) + l.f_cond, uint32_t(rebuilt[i].size()) | 16u << 16);
        e.set_ptr(now(entries[i]) + l.f_cond + 8, lists);
        lists = cond_list(lists, rebuilt[i]);
    }
    const uint32_t last_row = b.u32(entries.back() + 0x14) >> 16;
    for (uint64_t i = 0; i < entries.size() + (insert ? 1 : 0); ++i) {
        const uint64_t at = entries[0] + uint64_t(size) * i;
        e.set_u32(at + 0x10, (e.u32(at + 0x10) & 0xFFFF0000u) | uint32_t(i));
        const uint32_t row = i < entries.size() ? b.u32(entries[i] + 0x14) >> 16 : last_row + 1 + uint32_t(i - entries.size());
        e.set_u32(at + 0x14, row << 16);
    }
    return e.build();
}

// randomizer/martila.py martila_look(): the look of aid's last "aid & 3部" entry with one, else of its last "aid" entry with one
std::string martila_look(const std::vector<uint8_t>& d, const std::string& aid) {
    Looks l;
    if (aid.empty() || !read_looks(d, &l)) return "";
    for (const Strings& terms : {Strings{aid, kPart3}, Strings{aid}}) {
        std::string found;
        for (size_t i = 0; i < l.entries.size(); ++i) {
            const std::string look = l.str(l.entries[i] + l.f_look);
            if (!look.empty() && has(l.conds[i], terms)) found = look;
        }
        if (!found.empty()) return found;
    }
    return "";
}

// randomizer/martila.py apply_msbt(): the lines of Maria's slot (kSpeakerField kMahnaSpeaker) named kMartilaDisplay show no display
// name, and their kPortraitField naming kMartilaLook names `look`; a string is one the attribute area has (its first), else one
// appended; ATR1 grows. Empty when nothing changes or the file is not laid out as expected.
std::vector<uint8_t> martila_lines(const std::vector<uint8_t>& d, const std::string& look, int* lines, int* faces) {
    *lines = *faces = 0;
    auto rd32 = [&](size_t at) {
        uint32_t v = 0;
        if (at + 4 <= d.size()) std::memcpy(&v, d.data() + at, 4);
        return v;
    };
    if (d.size() < 0x20 || std::memcmp(d.data(), "MsgStdBn", 8) != 0 || d[8] != 0xFF || d[9] != 0xFE || d[0xC] != 0) return damaged("not laid out as a message file");
    const uint16_t nsec = static_cast<uint16_t>(d[0xE] | d[0xF] << 8);
    size_t p = 0x20, at = 0, size = 0;
    bool found = false;
    for (uint16_t i = 0; i < nsec; ++i) {
        if (p + 16 > d.size()) return damaged("not laid out as a message file");
        const uint32_t sz = rd32(p + 4);
        if (std::memcmp(d.data() + p, "ATR1", 4) == 0) at = p, size = sz, found = true;
        p = (p + 16 + sz + 15) & ~size_t(15);
    }
    if (!found || at + 16 + size > d.size()) return damaged("not laid out as a message file");
    std::vector<uint8_t> area(d.begin() + static_cast<std::ptrdiff_t>(at + 16), d.begin() + static_cast<std::ptrdiff_t>(at + 16 + size));
    if (area.size() < 8) return damaged("not laid out as a message file");
    uint32_t count = 0, rec = 0;
    std::memcpy(&count, area.data(), 4), std::memcpy(&rec, area.data() + 4, 4);
    const size_t recs_end = 8 + size_t(count) * rec;
    if (rec < kPortraitField + 4 || recs_end > area.size()) return damaged("not laid out as a message file");
    std::map<std::string, size_t> starts;
    for (size_t i = recs_end; i < area.size();) {
        const auto z = std::find(area.begin() + static_cast<std::ptrdiff_t>(i), area.end(), 0);
        if (z == area.end()) return damaged("not laid out as a message file");
        starts.emplace(std::string(reinterpret_cast<const char*>(area.data() + i), static_cast<size_t>(z - area.begin()) - i), i);
        i = static_cast<size_t>(z - area.begin()) + 1;
    }
    auto text = [&](size_t f, std::string* out) {
        uint32_t v = 0;
        std::memcpy(&v, area.data() + f, 4);
        if (!(recs_end <= v && v < area.size()) || (v > recs_end && area[v - 1] != 0)) return false;
        const auto z = std::find(area.begin() + v, area.end(), 0);
        out->assign(reinterpret_cast<const char*>(area.data() + v), static_cast<size_t>(z - area.begin()) - v);
        return true;
    };
    auto put = [&](size_t f, const std::string& now) {
        auto s = starts.find(now);
        if (s == starts.end()) {
            s = starts.emplace(now, area.size()).first;
            area.insert(area.end(), now.begin(), now.end());
            area.push_back(0);
        }
        const uint32_t nv = static_cast<uint32_t>(s->second);
        std::memcpy(area.data() + f, &nv, 4);
    };
    for (uint32_t k = 0; k < count; ++k) {
        const size_t base = 8 + size_t(k) * rec;
        std::string speaker, shown, portrait;
        if (!text(base + kSpeakerField, &speaker) || speaker != kMahnaSpeaker || !text(base + kDisplayField, &shown) ||
            shown != kMartilaDisplay)
            continue;
        put(base + kDisplayField, "");
        ++*lines;
        if (text(base + kPortraitField, &portrait) && portrait == kMartilaLook) put(base + kPortraitField, look), ++*faces;
    }
    if (!*lines) return {};
    std::vector<uint8_t> out(d.begin(), d.begin() + static_cast<std::ptrdiff_t>(at + 16));
    const uint32_t asz = static_cast<uint32_t>(area.size());
    std::memcpy(out.data() + at + 4, &asz, 4);
    out.insert(out.end(), area.begin(), area.end());
    while (out.size() % 16) out.push_back(0xAB);
    out.insert(out.end(), d.begin() + static_cast<std::ptrdiff_t>(std::min(d.size(), (at + 16 + size + 15) & ~size_t(15))), d.end());
    const uint32_t total = static_cast<uint32_t>(out.size());
    std::memcpy(out.data() + 0x12, &total, 4);
    return out;
}

// "msg/<language>/<one of kMartilaFiles>.msbt.zst" (lower case, no leading slash)
bool is_martila_file(const std::string& lower) {
    for (const char* name : kMartilaFiles) {
        const std::string tail = std::string("/") + name + ".msbt.zst";
        if (lower.rfind("msg/", 0) == 0 && lower.size() > tail.size() + 4 && lower.compare(lower.size() - tail.size(), tail.size(), tail) == 0 &&
            lower.find('/', 4) == lower.size() - tail.size())
            return true;
    }
    return false;
}

// ---- Profile.bin: Martila's profile names the replacement (randomizer/martila.py apply_profile) -------------------------------------
bool match_profile(const std::string& key) { return key == "/gamedata/profile.bin"; }

void edit_profile(const NxModFile* file, void*) {
    if (!g_martila_ready) {
        if (!g_martila_aid.empty()) NXLOG_W(kTag, "randomizer: Profile.bin: edited before AssetTable.bin: Martila's profile left as it is");
        return;
    }
    if (g_martila_look.empty()) return;
    const std::vector<uint8_t> d(file->data, file->data + file->size);
    Bin b;
    Table t;
    uint32_t f_alias = 0;
    uint64_t rec = 0;
    bool found = false;
    if (b.open(d.data(), d.size()) && find_table(b, kProfileTable, &t) && find_typed_field(b, t, kAliasField, "string", &f_alias))
        for (uint32_t i = 0; i < t.count && !found; ++i) {
            const char* key = b.string(t.rec(i) + 8);
            if (key && std::strcmp(key, kProfileKey) == 0) rec = t.rec(i), found = true;
        }
    const char* alias = found ? b.string(rec + f_alias) : nullptr;
    const bool changed = found && !g_martila_mpid.empty() && !(alias && g_martila_mpid == alias);
    std::vector<uint8_t> out = d;
    if (changed) {
        Grow e(d.data(), d.size());
        e.set_ptr(rec + f_alias, g_martila_mpid);
        out = e.build();
    }
    NXLOG_I(kTag, "randomizer: Profile.bin: Martila's profile names %s (fnv1a64 %016" PRIx64 ")",
            changed ? g_martila_mpid.c_str() : "nobody new", fnv1a64(out));
    if (changed) file->replace(file, out.data(), out.size());
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
