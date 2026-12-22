// SPDX-License-Identifier: GPL-3.0-or-later
// The second Eshmel's voice ([fefw] randomize_eshmel): her clips in Sound/V_EN.bin and V_JP.bin, her voice events in
// Sound/Data/Voice/data_sound_V_System_*.elf. randomizer/voices.py add_voice() and add_events() in Python.
#include <zstd.h>

#include <map>
#include <unordered_set>

#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

// ---- voice lists: Sound/V_<language>.bin --------------------------------------------------------------------------------------------
// randomizer/voices.py add_voice(), step for step. Her portrait entries have a voice code of her own (KasumiLook::voice(): Ksm0M, Ksm0F),
// so that her quotes name her slot (randomizer_quotes.cpp copy_lines) and not the player's Eshmel. The game finds a clip by name in its
// language's voice list: a byte (1), then records (each text byte inverted, ~b: the name, 0, the clip's path, 0, a kind byte, 0) in the
// order of their names upper-cased, then 4 zero bytes. Each record whose name has Eshmel's code of her sex as one of its _-separated
// parts (V_EN_AV_Ism0F_Attack_H_00, 148 a language and sex) gets one with her code in its place and the same clip and kind, at its place
// in that order: she speaks with Eshmel's voice, as before. The lip sync file's path is the clip's, which stays Eshmel's. Empty when there
// is none, one is already there, or the file is not laid out as a voice list.
constexpr uint8_t kVoiceHead = 1;

struct VoiceRecord {
    std::string name, path;
    uint8_t kind = 0;
};

std::string upper(const std::string& s) {
    std::string out = s;
    for (char& c : out)
        if (c >= 'a' && c <= 'z') c = static_cast<char>(c - 'a' + 'A');
    return out;
}

std::vector<uint8_t> add_voice(const std::vector<uint8_t>& d, const std::string& src_voice, const std::string& dst_voice, int* added) {
    *added = 0;
    if (d.size() < 5 || d[0] != kVoiceHead || d[d.size() - 4] || d[d.size() - 3] || d[d.size() - 2] || d[d.size() - 1]) return damaged("not laid out as a voice list");
    auto text = [&](size_t from, size_t to) {
        std::string s(to - from, '\0');
        for (size_t i = from; i < to; ++i) s[i - from] = static_cast<char>(~d[i] & 0xFF);
        return s;
    };
    std::vector<VoiceRecord> recs;
    const size_t end = d.size() - 4;
    for (size_t i = 1; i < end;) {
        const size_t a = static_cast<size_t>(std::find(d.begin() + static_cast<std::ptrdiff_t>(i), d.begin() + static_cast<std::ptrdiff_t>(end),
                                                       uint8_t(0)) - d.begin());
        if (a >= end) return damaged("not laid out as a voice list");
        const size_t b = static_cast<size_t>(std::find(d.begin() + static_cast<std::ptrdiff_t>(a + 1), d.begin() + static_cast<std::ptrdiff_t>(end),
                                                       uint8_t(0)) - d.begin());
        if (b >= end || b + 2 >= end || d[b + 2] != 0) return damaged("not laid out as a voice list");
        recs.push_back({text(i, a), text(a + 1, b), d[b + 1]});
        i = b + 3;
    }
    std::unordered_map<std::string, int> names;
    for (const VoiceRecord& r : recs) names[r.name] = 1;
    std::vector<VoiceRecord> fresh;
    for (const VoiceRecord& r : recs) {
        std::vector<std::string> parts;
        size_t at = 0;
        for (;;) {
            const size_t u = r.name.find('_', at);
            parts.push_back(r.name.substr(at, u == std::string::npos ? std::string::npos : u - at));
            if (u == std::string::npos) break;
            at = u + 1;
        }
        if (std::find(parts.begin(), parts.end(), src_voice) == parts.end()) continue;
        std::string name;
        for (size_t j = 0; j < parts.size(); ++j) name += (j ? "_" : "") + (parts[j] == src_voice ? dst_voice : parts[j]);
        fresh.push_back({name, r.path, r.kind});
    }
    if (fresh.empty()) return {};
    for (const VoiceRecord& r : fresh)
        if (names.count(r.name)) return {};
    std::vector<std::string> keys;
    for (const VoiceRecord& r : recs) keys.push_back(upper(r.name));
    for (const VoiceRecord& r : fresh) {
        const std::string key = upper(r.name);
        const size_t at = static_cast<size_t>(std::upper_bound(keys.begin(), keys.end(), key) - keys.begin());
        keys.insert(keys.begin() + static_cast<std::ptrdiff_t>(at), key);
        recs.insert(recs.begin() + static_cast<std::ptrdiff_t>(at), r);
    }
    std::vector<uint8_t> out{kVoiceHead};
    auto put = [&](const std::string& s) {
        for (const char c : s) out.push_back(static_cast<uint8_t>(~static_cast<uint8_t>(c) & 0xFF));
        out.push_back(0);
    };
    for (const VoiceRecord& r : recs) {
        put(r.name);
        put(r.path);
        out.push_back(r.kind);
        out.push_back(0);
    }
    out.insert(out.end(), 4, 0);
    *added = static_cast<int>(fresh.size());
    return out;
}

// "/sound/v_en.bin" and "/sound/v_jp.bin"
bool match_voices(const std::string& key) { return key == "/sound/v_en.bin" || key == "/sound/v_jp.bin"; }

void edit_voices(const NxModFile* file, void*) {
    std::string path = file->path ? file->path : "";
    if (!path.empty() && path[0] == '/') path.erase(0, 1);
    const std::vector<uint8_t> d(file->data, file->data + file->size);
    int added = 0;
    const std::vector<uint8_t> out = add_voice(d, g_kasumi.eshmel_voice(), g_kasumi.voice(), &added);
    NXLOG_I(kTag, "randomizer: %s: %d clips of %s added as %s", path.c_str(), added, g_kasumi.eshmel_voice().c_str(), g_kasumi.voice().c_str());
    if (!out.empty()) file->replace(file, out.data(), out.size());
}

// ---- voice events: Sound/Data/Voice/data_sound_V_System_*.elf ---------------------------------------------------------------------------
// randomizer/voices.py add_events(), step for step. Battle and other unit voices are events: the game builds V_AV_<VoiceID>_<Arg> and looks
// the event up by its key, (crc32(name), crc32(name reversed)) as two u32 (sound_key). The events are in relocatable AArch64 ELF files the
// game links itself; each file's two lists are found by symbol name and every entry is indexed by the key it stores. In .data:
//   s_voiceDataList {pointer, count}: voice entries, kVoiceSize bytes: +0x00 the event's key, +0x18 the clip's name, +0x20 the clip's
//       key. The event is the clip's name or the clip's name without its last _part; an entry whose event key is neither is the clip
//       under another code's event (V_AV_Ism4F_Response plays V_AV_Ism0F_Response_02) and is left out.
//   s_seqVoiceDataList {pointer, count}: events with several clips, kSeqSize bytes: the event's key at +0x00, +0x10 and +0x30, its name at
//       +0x28, a pointer to its clips at +0x220 and their count at +0x228; a clip is laid out as a voice entry, its own key at +0x00 and
//       +0x20.
// Every pointer is an R_AARCH64_ABS64 relocation against the section symbol of .data or .rodata.str1.1. For each event of Eshmel's code of
// her sex, one with her code: the same bytes, her names and keys, its clips copied the same way. Nothing moves: each list is copied whole
// to the end of .data with her entries after the others (then the new events' clips), its pointer and count changed; the names go at the
// end of .rodata.str1.1, the relocations at the end of .rela.data, and the sections are laid out again in their order, each at its
// alignment, then the section headers. Empty when there is none, one is already there, or the file is not laid out as expected.
constexpr const char* kVoiceData = "data_sound_v_system_";   // lower case, as the image's keys
constexpr const char* kSeqList = "_ZN3snd4data18s_seqVoiceDataListE";
constexpr const char* kVoiceList = "_ZN3snd4data15s_voiceDataListE";
constexpr uint64_t kSeqSize = 0x230, kVoiceSize = 0x210;
constexpr uint64_t kSeqKeys[] = {0x00, 0x10, 0x30};
constexpr uint64_t kSeqName = 0x28, kSeqClips = 0x220, kSeqCount = 0x228;
constexpr uint64_t kVoiceEvent = 0x00, kVoiceName = 0x18, kVoiceClip = 0x20;
constexpr uint64_t kRAbs64 = 257;
constexpr uint64_t kMaxAlign = 0x1000;   // a section's largest believable alignment (the game's have 8 at most)
constexpr size_t kElfHead = 0x40, kShdr = 64, kSym = 24, kRela = 24;

uint32_t crc32_bytes(const std::string& s) {
    static const std::vector<uint32_t> table = [] {
        std::vector<uint32_t> t(256);
        for (uint32_t i = 0; i < 256; ++i) {
            uint32_t c = i;
            for (int k = 0; k < 8; ++k) c = (c & 1) ? 0xEDB88320u ^ (c >> 1) : c >> 1;
            t[i] = c;
        }
        return t;
    }();
    uint32_t c = 0xFFFFFFFFu;
    for (const char ch : s) c = table[(c ^ static_cast<uint8_t>(ch)) & 0xFF] ^ (c >> 8);
    return c ^ 0xFFFFFFFFu;
}
uint64_t sound_key(const std::string& name) {
    const std::string rev(name.rbegin(), name.rend());
    return uint64_t(crc32_bytes(name)) | uint64_t(crc32_bytes(rev)) << 32;
}

namespace {
struct Shdr {
    uint32_t name, type;
    uint64_t flags, addr, off, size;
    uint32_t link, info;
    uint64_t align, entsize;
};
struct Rela {
    uint64_t off, info;
    int64_t add;
};
template <typename T>
T rd(const uint8_t* p) {
    T v;
    std::memcpy(&v, p, sizeof v);
    return v;
}
template <typename T>
void wr(uint8_t* p, T v) {
    std::memcpy(p, &v, sizeof v);
}
Shdr read_shdr(const uint8_t* p) {
    Shdr h;
    h.name = rd<uint32_t>(p), h.type = rd<uint32_t>(p + 4), h.flags = rd<uint64_t>(p + 8), h.addr = rd<uint64_t>(p + 16);
    h.off = rd<uint64_t>(p + 24), h.size = rd<uint64_t>(p + 32), h.link = rd<uint32_t>(p + 40), h.info = rd<uint32_t>(p + 44);
    h.align = rd<uint64_t>(p + 48), h.entsize = rd<uint64_t>(p + 56);
    return h;
}
void write_shdr(std::vector<uint8_t>& out, const Shdr& h) {
    uint8_t p[kShdr];
    wr(p, h.name), wr(p + 4, h.type), wr(p + 8, h.flags), wr(p + 16, h.addr), wr(p + 24, h.off), wr(p + 32, h.size);
    wr(p + 40, h.link), wr(p + 44, h.info), wr(p + 48, h.align), wr(p + 56, h.entsize);
    out.insert(out.end(), p, p + kShdr);
}
std::string swap_part(const std::string& name, const std::string& src, const std::string& dst, bool* has) {
    std::string out;
    *has = false;
    size_t at = 0;
    for (bool first = true;; first = false) {
        const size_t u = name.find('_', at);
        const std::string part = name.substr(at, u == std::string::npos ? std::string::npos : u - at);
        if (part == src) *has = true;
        out += (first ? "" : "_") + (part == src ? dst : part);
        if (u == std::string::npos) break;
        at = u + 1;
    }
    return out;
}
uint64_t align_up(uint64_t x, uint64_t a) { return (x + a - 1) / a * a; }
}  // namespace

std::vector<uint8_t> add_events(const std::vector<uint8_t>& d, const std::string& src, const std::string& dst, int* events_n,
                                int* voices_n) {
    *events_n = *voices_n = 0;
    // the ELF: little-endian ELF64, relocatable, with .data, .rela.data (on .data, with .symtab), .rodata.str1.1 and .symtab
    if (d.size() < kElfHead || std::memcmp(d.data(), "\x7f" "ELF\x02\x01", 6) != 0 || rd<uint16_t>(d.data() + 0x10) != 1) return damaged("not laid out as a voice event file");
    const uint64_t shoff = rd<uint64_t>(d.data() + 0x28);
    const uint16_t entsize = rd<uint16_t>(d.data() + 0x3A), num = rd<uint16_t>(d.data() + 0x3C), strndx = rd<uint16_t>(d.data() + 0x3E);
    if (entsize != kShdr || num == 0 || strndx >= num || shoff > d.size() || uint64_t(num) * kShdr > d.size() - shoff) return damaged("not laid out as a voice event file");
    std::vector<Shdr> hdrs;
    for (uint16_t i = 0; i < num; ++i) hdrs.push_back(read_shdr(d.data() + shoff + uint64_t(i) * kShdr));
    for (const Shdr& h : hdrs)
        if ((h.type != 8 && (h.off > d.size() || h.size > d.size() - h.off)) || h.align > kMaxAlign) return damaged("not laid out as a voice event file");
    std::map<std::string, size_t> secs;
    for (size_t i = 0; i < hdrs.size(); ++i) {
        const uint64_t o = hdrs[strndx].off + hdrs[i].name;
        if (o >= d.size()) return damaged("not laid out as a voice event file");
        const auto end = std::find(d.begin() + static_cast<std::ptrdiff_t>(o), d.end(), uint8_t(0));
        if (end == d.end()) return damaged("not laid out as a voice event file");
        secs.emplace(std::string(d.begin() + static_cast<std::ptrdiff_t>(o), end), i);
    }
    for (const char* n : {".data", ".rela.data", ".rodata.str1.1", ".symtab"})
        if (!secs.count(n)) return damaged("not laid out as a voice event file");
    const size_t di = secs[".data"], ri = secs[".rela.data"], si = secs[".rodata.str1.1"], yi = secs[".symtab"];
    const Shdr &dh = hdrs[di], &rh = hdrs[ri], &oh = hdrs[si], &yh = hdrs[yi];
    if (rh.type != 4 || rh.info != di || rh.link != yi || rh.entsize != kRela || rh.size % kRela || yh.entsize != kSym || yh.size % kSym ||
        yh.link >= num || dh.type == 8 || oh.type == 8 || yh.type == 8 || hdrs[yh.link].type == 8)   // 8: a section with no bytes
        return damaged("not laid out as a voice event file");
    const Shdr& th = hdrs[yh.link];
    std::vector<uint8_t> D(d.begin() + static_cast<std::ptrdiff_t>(dh.off), d.begin() + static_cast<std::ptrdiff_t>(dh.off + dh.size));
    std::vector<uint8_t> RO(d.begin() + static_cast<std::ptrdiff_t>(oh.off), d.begin() + static_cast<std::ptrdiff_t>(oh.off + oh.size));
    std::vector<Rela> rel(rh.size / kRela);
    std::unordered_map<uint64_t, size_t> at;
    std::vector<uint64_t> offs;
    for (size_t i = 0; i < rel.size(); ++i) {
        const uint8_t* p = d.data() + rh.off + i * kRela;
        rel[i] = {rd<uint64_t>(p), rd<uint64_t>(p + 8), rd<int64_t>(p + 16)};
        if (!at.count(rel[i].off)) offs.push_back(rel[i].off);
        at[rel[i].off] = i;   // the last one at an offset, as Python's dict
    }
    std::sort(offs.begin(), offs.end());
    struct Sym {
        uint32_t name;
        uint8_t info;
        uint16_t shndx;
        uint64_t value;
    };
    std::vector<Sym> syms(yh.size / kSym);
    for (size_t i = 0; i < syms.size(); ++i) {
        const uint8_t* p = d.data() + yh.off + i * kSym;
        syms[i] = {rd<uint32_t>(p), p[4], rd<uint16_t>(p + 6), rd<uint64_t>(p + 8)};
    }
    auto sym_name = [&](const Sym& s) -> std::string {
        const uint64_t o = th.off + s.name;
        if (o >= th.off + th.size) return "";
        const auto end = std::find(d.begin() + static_cast<std::ptrdiff_t>(o), d.end(), uint8_t(0));
        return std::string(d.begin() + static_cast<std::ptrdiff_t>(o), end);
    };
    std::unordered_map<size_t, uint64_t> sec_sym;   // section -> its first section symbol
    for (size_t i = syms.size(); i-- > 0;)
        if ((syms[i].info & 0xF) == 3) sec_sym[syms[i].shndx] = i;
    if (!sec_sym.count(di) || !sec_sym.count(si)) return damaged("not laid out as a voice event file");
    const uint64_t dsym = sec_sym[di], rsym = sec_sym[si];
    auto target = [&](uint64_t off, uint64_t sym, int64_t* add) {
        const auto it = at.find(off);
        if (it == at.end() || rel[it->second].info != (sym << 32 | kRAbs64)) return false;
        *add = rel[it->second].add;
        return true;
    };
    auto string = [&](uint64_t off, std::string* s) {
        int64_t a = 0;
        if (!target(off, rsym, &a) || a < 0 || uint64_t(a) >= RO.size()) return false;
        const auto end = std::find(RO.begin() + a, RO.end(), uint8_t(0));
        if (end == RO.end()) return false;
        *s = std::string(RO.begin() + a, end);
        return true;
    };
    auto u64 = [&](uint64_t off) { return rd<uint64_t>(D.data() + off); };
    struct List {
        uint64_t head, base, count;
    };
    List lists[2];
    const char* names[2] = {kSeqList, kVoiceList};
    const uint64_t sizes[2] = {kSeqSize, kVoiceSize};
    for (int l = 0; l < 2; ++l) {
        int hits = 0;
        uint64_t head = 0;
        for (const Sym& s : syms)
            if (s.shndx == di && sym_name(s) == names[l]) ++hits, head = s.value;
        int64_t base = 0;
        if (hits != 1 || head > D.size() || D.size() - head < 16 || !target(head, dsym, &base) || base < 0) return damaged("not laid out as a voice event file");
        const uint64_t count = u64(head + 8);
        if (count > D.size() || uint64_t(base) + count * sizes[l] > D.size()) return damaged("not laid out as a voice event file");
        lists[l] = {head, uint64_t(base), count};
    }
    const uint64_t sbase = lists[0].base, scount = lists[0].count, vbase = lists[1].base, vcount = lists[1].count;
    struct Clip {
        uint64_t at;
        std::string name;
    };
    struct Event {
        uint64_t at;
        std::string name;
        std::vector<Clip> clips;
    };
    std::vector<Event> events;
    for (uint64_t i = 0; i < scount; ++i) {
        const uint64_t o = sbase + i * kSeqSize;
        std::string nm;
        bool has = false;
        if (!string(o + kSeqName, &nm)) continue;
        const std::string nn = swap_part(nm, src, dst, &has);
        if (!has) continue;
        bool keys = true;
        for (const uint64_t f : kSeqKeys) keys = keys && u64(o + f) == sound_key(nm);
        if (!keys) continue;
        int64_t arr = 0;
        const uint64_t cnt = u64(o + kSeqCount);
        if (!target(o + kSeqClips, dsym, &arr) || arr < 0 || cnt > D.size() || uint64_t(arr) + cnt * kVoiceSize > D.size()) continue;
        std::vector<Clip> clips;
        for (uint64_t j = 0; j < cnt; ++j) {
            const uint64_t q = uint64_t(arr) + j * kVoiceSize;
            std::string cn;
            bool ch = false;
            if (!string(q + kVoiceName, &cn)) break;
            const std::string cnn = swap_part(cn, src, dst, &ch);
            if (!ch || u64(q + kVoiceEvent) != sound_key(cn) || u64(q + kVoiceClip) != sound_key(cn)) break;
            clips.push_back({q, cnn});
        }
        if (clips.size() == cnt) events.push_back({o, nn, clips});
    }
    struct Voice {
        uint64_t at;
        std::string name;
        uint64_t key;
    };
    std::vector<Voice> voices;
    for (uint64_t i = 0; i < vcount; ++i) {
        const uint64_t o = vbase + i * kVoiceSize;
        std::string cn;
        bool has = false;
        if (!string(o + kVoiceName, &cn)) continue;
        const std::string cnn = swap_part(cn, src, dst, &has);
        if (!has || u64(o + kVoiceClip) != sound_key(cn)) continue;
        const uint64_t ev = u64(o + kVoiceEvent);
        const size_t u = cn.rfind('_');
        std::string evn;
        bool ok = true;
        if (ev == sound_key(cn)) {
            evn = cnn;
        } else if (u != std::string::npos && ev == sound_key(cn.substr(0, u))) {
            evn = swap_part(cn.substr(0, u), src, dst, &ok);
        } else {
            continue;
        }
        if (ok) voices.push_back({o, cnn, sound_key(evn)});
    }
    if (events.empty() && voices.empty()) return {};
    std::unordered_set<uint64_t> have;
    for (uint64_t i = 0; i < scount; ++i) have.insert(u64(sbase + i * kSeqSize));
    for (uint64_t i = 0; i < vcount; ++i) have.insert(u64(vbase + i * kVoiceSize));
    for (const Event& e : events)
        if (have.count(sound_key(e.name))) return {};
    for (const Voice& v : voices)
        if (have.count(v.key)) return {};

    const uint64_t seq_at = align_up(D.size(), 16);
    const uint64_t voice_at = align_up(seq_at + (scount + events.size()) * kSeqSize, 16);
    const uint64_t clips_at = align_up(voice_at + (vcount + voices.size()) * kVoiceSize, 16);
    std::vector<Rela> fresh;
    std::vector<std::pair<std::string, uint64_t>> new_str;
    auto str_ref = [&](const std::string& text) -> int64_t {
        for (const auto& [t, o] : new_str)
            if (t == text) return static_cast<int64_t>(o);
        const uint64_t o = RO.size();
        new_str.push_back({text, o});
        RO.insert(RO.end(), text.begin(), text.end());
        RO.push_back(0);
        return static_cast<int64_t>(o);
    };
    struct Ptr {
        uint64_t field, sym;
        int64_t add;
    };
    auto copy = [&](uint64_t from, uint64_t size, const std::vector<Ptr>& ptrs, const std::vector<std::pair<uint64_t, uint64_t>>& keys) {
        const uint64_t to = D.size();
        D.insert(D.end(), D.begin() + static_cast<std::ptrdiff_t>(from), D.begin() + static_cast<std::ptrdiff_t>(from + size));
        for (auto k = std::lower_bound(offs.begin(), offs.end(), from); k != offs.end() && *k < from + size; ++k) {
            const Rela& r = rel[at[*k]];
            const uint64_t f = *k - from;
            uint64_t sym = r.info >> 32;
            int64_t add = r.add;
            for (const Ptr& p : ptrs)
                if (p.field == f) sym = p.sym, add = p.add;
            fresh.push_back({to + f, sym << 32 | (r.info & 0xFFFFFFFFu), add});
        }
        for (const auto& [f, v] : keys) wr(D.data() + to + f, v);
    };
    D.resize(seq_at, 0);
    for (uint64_t i = 0; i < scount; ++i) copy(sbase + i * kSeqSize, kSeqSize, {}, {});
    uint64_t clip_at = clips_at;
    for (const Event& e : events) {
        const uint64_t k = sound_key(e.name);
        const int64_t s = str_ref(e.name);
        copy(e.at, kSeqSize, {{kSeqName, rsym, s}, {kSeqClips, dsym, static_cast<int64_t>(clip_at)}},
             {{kSeqKeys[0], k}, {kSeqKeys[1], k}, {kSeqKeys[2], k}});
        clip_at += e.clips.size() * kVoiceSize;
    }
    D.resize(voice_at, 0);
    for (uint64_t i = 0; i < vcount; ++i) copy(vbase + i * kVoiceSize, kVoiceSize, {}, {});
    for (const Voice& v : voices) {
        const int64_t s = str_ref(v.name);
        copy(v.at, kVoiceSize, {{kVoiceName, rsym, s}}, {{kVoiceEvent, v.key}, {kVoiceClip, sound_key(v.name)}});
    }
    D.resize(clips_at, 0);
    for (const Event& e : events)
        for (const Clip& c : e.clips) {
            const uint64_t k = sound_key(c.name);
            const int64_t s = str_ref(c.name);
            copy(c.at, kVoiceSize, {{kVoiceName, rsym, s}}, {{kVoiceEvent, k}, {kVoiceClip, k}});
        }
    const uint64_t new_base[2] = {seq_at, voice_at}, added[2] = {events.size(), voices.size()};
    for (int l = 0; l < 2; ++l) {
        rel[at[lists[l].head]].add = static_cast<int64_t>(new_base[l]);
        wr(D.data() + lists[l].head + 8, lists[l].count + added[l]);
    }
    std::vector<uint8_t> R;
    for (const std::vector<Rela>* v : {&rel, &fresh})
        for (const Rela& r : *v) {
            uint8_t p[kRela];
            wr(p, r.off), wr(p + 8, r.info), wr(p + 16, r.add);
            R.insert(R.end(), p, p + kRela);
        }
    // the file again: every section in its file order at its alignment, then the section headers
    std::vector<size_t> order;
    for (size_t i = 1; i < hdrs.size(); ++i)
        if (hdrs[i].type != 8) order.push_back(i);
    std::stable_sort(order.begin(), order.end(), [&](size_t a, size_t b) { return hdrs[a].off < hdrs[b].off; });
    std::vector<uint8_t> out(d.begin(), d.begin() + kElfHead);
    std::vector<Shdr> nh = hdrs;
    for (const size_t i : order) {
        out.resize(align_up(out.size(), std::max<uint64_t>(hdrs[i].align, 1)), 0);
        const std::vector<uint8_t>* body = i == di ? &D : i == si ? &RO : i == ri ? &R : nullptr;
        nh[i].off = out.size();
        if (body) {
            nh[i].size = body->size();
            out.insert(out.end(), body->begin(), body->end());
        } else {
            out.insert(out.end(), d.begin() + static_cast<std::ptrdiff_t>(hdrs[i].off),
                       d.begin() + static_cast<std::ptrdiff_t>(hdrs[i].off + hdrs[i].size));
        }
    }
    out.resize(align_up(out.size(), 8), 0);
    wr<uint64_t>(out.data() + 0x28, out.size());
    for (const Shdr& h : nh) write_shdr(out, h);
    *events_n = static_cast<int>(events.size());
    *voices_n = static_cast<int>(voices.size());
    return out;
}

// "/sound/data/voice/data_sound_v_system_*.elf.zst"
bool match_voice_events(const std::string& key) {
    const std::string dir = std::string("/sound/data/voice/") + kVoiceData;
    return key.rfind(dir, 0) == 0 && key.size() > dir.size() + 8 && key.compare(key.size() - 8, 8, ".elf.zst") == 0;
}

void edit_voice_events(const NxModFile* file, void*) {
    std::string path = file->path ? file->path : "";
    const size_t slash = path.rfind('/');
    const std::string name = slash == std::string::npos ? path : path.substr(slash + 1);
    const unsigned long long size = ZSTD_getFrameContentSize(file->data, static_cast<size_t>(file->size));
    if (size == ZSTD_CONTENTSIZE_ERROR || size == ZSTD_CONTENTSIZE_UNKNOWN || size > (256ull << 20)) {
        g_damage = "not a zstd frame with its size";
        return;
    }
    std::vector<uint8_t> elf(static_cast<size_t>(size));
    const size_t got = ZSTD_decompress(elf.data(), elf.size(), file->data, static_cast<size_t>(file->size));
    if (ZSTD_isError(got) || got != size) {
        g_damage = "does not decompress";
        return;
    }
    int events_n = 0, voices_n = 0;
    const std::vector<uint8_t> out = add_events(elf, g_kasumi.eshmel_voice(), g_kasumi.voice(), &events_n, &voices_n);
    if (out.empty()) return;
    std::vector<uint8_t> comp(ZSTD_compressBound(out.size()));
    const size_t csize = ZSTD_compress(comp.data(), comp.size(), out.data(), out.size(), 3);
    if (ZSTD_isError(csize)) {
        NXLOG_W(kTag, "randomizer: %s: zstd failed: left as it is", path.c_str());
        return;
    }
    NXLOG_I(kTag, "randomizer: Sound/Data/Voice/%s: %d events and %d voices of %s added as %s", name.c_str(), events_n, voices_n,
            g_kasumi.eshmel_voice().c_str(), g_kasumi.voice().c_str());
    file->replace(file, comp.data(), csize);
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
