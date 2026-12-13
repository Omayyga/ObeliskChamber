// SPDX-License-Identifier: GPL-3.0-or-later
// The second Eshmel's voice clips ([fefw] randomize_eshmel): Sound/V_EN.bin and V_JP.bin. randomizer/voices.py add_voice() in Python.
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
    if (d.size() < 5 || d[0] != kVoiceHead || d[d.size() - 4] || d[d.size() - 3] || d[d.size() - 2] || d[d.size() - 1]) return {};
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
        if (a >= end) return {};
        const size_t b = static_cast<size_t>(std::find(d.begin() + static_cast<std::ptrdiff_t>(a + 1), d.begin() + static_cast<std::ptrdiff_t>(end),
                                                       uint8_t(0)) - d.begin());
        if (b >= end || b + 2 >= end || d[b + 2] != 0) return {};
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
}  // namespace nxrt::games::ObeliskChamber::randomizer
