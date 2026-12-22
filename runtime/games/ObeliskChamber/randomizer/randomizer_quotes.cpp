// SPDX-License-Identifier: GPL-3.0-or-later
// Level-up, death, retreat and hub speakers, the second Eshmel's lines: Msg/<language>/Levelup.msbt, Die.msbt and the hub files (late
// edits, after Person.bin's mapping). randomizer/quotes.py rewrite_speakers() and copy_lines() in Python.
#include <zstd.h>

#include <cctype>
#include <unordered_set>

#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

// ---- quote speakers: Msg/<language>/Levelup.msbt and Die.msbt ---------------------------------------------------------------------------
// randomizer/quotes.py rewrite_speakers(), step for step. A level-up, death or retreat quote (MID_LevelUp_[Min_|Max_]<voice>_NN,
// MID_Skill_LevelUp_[Max_]<voice>_NN, MID_DIE_<voice>_NN, MID_RETREAT_<voice>_NN) is picked by the unit's voice code, which follows its
// look, but names its speaker in attribute field 3 (クラプカ), and the game shows that speaker's slot, which wears someone else. Each such
// line (by its LBL1 label: the story's own deaths, MID_EV_DIE_* and MID_DIE_SCXX_*, name a role and stay) naming a speaker of g_speakers
// names the slot that wears its look instead: a string the ATR1 string area already has (its first), else one appended to it; ATR1 grows
// and the sections after it move. Empty when nothing changes or the file is not laid out so.
constexpr size_t kSpeakerField = 12;   // the speaker's string offset in an ATR1 record
const char* const kQuotePrefixes[] = {"MID_LevelUp_",       "MID_LevelUp_Min_", "MID_LevelUp_Max_", "MID_Skill_LevelUp_",
                                      "MID_Skill_LevelUp_Max_", "MID_DIE_",      "MID_RETREAT_"};

// A voice code (letters, a digit, at most one letter: Kra0, Ism0F), _, digits
bool voice_and_number(const std::string& rest) {
    auto alpha = [](char c) { return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z'); };
    auto digit = [](char c) { return c >= '0' && c <= '9'; };
    size_t i = 0;
    while (i < rest.size() && alpha(rest[i])) ++i;
    if (i == 0 || i >= rest.size() || !digit(rest[i])) return false;
    ++i;
    if (i < rest.size() && alpha(rest[i])) ++i;
    if (i >= rest.size() || rest[i] != '_' || i + 1 >= rest.size()) return false;
    for (size_t k = i + 1; k < rest.size(); ++k)
        if (!digit(rest[k])) return false;
    return true;
}
// The hub's lines picked by the look (randomizer/quotes.py HUB_FILES), with the same speaker field: Classchange by the voice code
// (MID_SV_ClassChange_Nuz0_00); GiftReaction, Gmap_Explore and LikesDislikes by the facility key (Profile.bin 施設会話用識別子) that the game
// reaches through the unit's look (builder 0x98b150). Every line of these files naming a speaker is such a line, so every one is
// rewritten, whatever its label. The facilities (Arena_Train, Meal, Serve, Thermae, Bird, Stage_Act, Stage_Watch) build their labels
// from the unit's own profile (0x14c5c80), which the swap leaves the slot's: their lines already name the slot and stay as they are
// (owner's test, 2026-12-13); Gmap_Wait is not traced and stays too. Left out (owner, 2026-12-13: no problem seen there): Scout, the
// LG_* monthly hub talk, Audience, SubQuest, Gmap_CaptureAnimal.
const char* const kHubFiles[] = {"classchange", "giftreaction", "gmap_explore", "likesdislikes"};

bool is_quote_label(const std::string& label) {
    for (const char* pre : kQuotePrefixes)
        if (label.rfind(pre, 0) == 0 && voice_and_number(label.substr(std::strlen(pre)))) return true;
    return false;
}

std::vector<uint8_t> rewrite_speakers(const std::vector<uint8_t>& d, const std::unordered_map<std::string, std::string>& renames, bool every,
                                      int* changed) {
    *changed = 0;
    auto u32 = [&](const std::vector<uint8_t>& b, size_t at) {
        uint32_t v = 0;
        std::memcpy(&v, b.data() + at, 4);
        return v;
    };
    if (d.size() < 0x20 || std::memcmp(d.data(), "MsgStdBn\xff\xfe", 10) != 0 || d[0xC] != 0) return damaged("not laid out as a message file");
    uint16_t nsec = 0;
    std::memcpy(&nsec, d.data() + 0xE, 2);
    size_t p = 0x20, at = 0, size = 0, lat = 0, lsize = 0;
    bool found = false, lfound = false;
    for (uint16_t i = 0; i < nsec; ++i) {
        if (p + 16 > d.size()) return damaged("not laid out as a message file");
        const uint32_t n = u32(d, p + 4);
        if (std::memcmp(d.data() + p, "ATR1", 4) == 0) at = p, size = n, found = true;
        else if (std::memcmp(d.data() + p, "LBL1", 4) == 0) lat = p, lsize = n, lfound = true;
        p = (p + 16 + n + 15) & ~size_t(15);
    }
    if (!found || !lfound || at + 16 + size > d.size() || lat + 16 + lsize > d.size()) return damaged("not laid out as a message file");
    std::vector<uint32_t> quotes;   // the indices of the lines whose label is a quote's
    {
        const std::vector<uint8_t> lb(d.begin() + static_cast<std::ptrdiff_t>(lat + 16), d.begin() + static_cast<std::ptrdiff_t>(lat + 16 + lsize));
        if (lb.size() < 4) return damaged("not laid out as a message file");
        const uint64_t slots = u32(lb, 0);
        if (4 + 8 * slots > lb.size()) return damaged("not laid out as a message file");
        for (uint64_t i = 0; i < slots; ++i) {
            const uint32_t n = u32(lb, static_cast<size_t>(4 + 8 * i));
            size_t q = u32(lb, static_cast<size_t>(8 + 8 * i));
            for (uint32_t k = 0; k < n; ++k) {
                if (q >= lb.size() || q + 1 + lb[q] + 4 > lb.size()) return damaged("not laid out as a message file");
                const std::string name(reinterpret_cast<const char*>(lb.data() + q + 1), lb[q]);
                if (is_quote_label(name)) quotes.push_back(u32(lb, q + 1 + lb[q]));
                q += 1 + lb[q] + 4;
            }
        }
        std::sort(quotes.begin(), quotes.end());
    }
    std::vector<uint8_t> area(d.begin() + static_cast<std::ptrdiff_t>(at + 16), d.begin() + static_cast<std::ptrdiff_t>(at + 16 + size));
    if (area.size() < 8) return damaged("not laid out as a message file");
    const uint64_t count = u32(area, 0), rec = u32(area, 4), recs_end = 8 + count * rec;
    if (rec < kSpeakerField + 4 || recs_end > area.size()) return damaged("not laid out as a message file");
    std::unordered_map<std::string, size_t> starts;   // text -> its first offset in the string area
    for (size_t i = recs_end; i < area.size();) {
        const auto z = std::find(area.begin() + static_cast<std::ptrdiff_t>(i), area.end(), uint8_t(0));
        if (z == area.end()) return damaged("not laid out as a message file");
        const size_t end = static_cast<size_t>(z - area.begin());
        starts.emplace(std::string(reinterpret_cast<const char*>(area.data() + i), end - i), i);
        i = end + 1;
    }
    for (uint64_t k = 0; k < count; ++k) {
        const size_t f = static_cast<size_t>(8 + k * rec + kSpeakerField);
        const uint32_t v = u32(area, f);
        if (v == 0 || v == 0xFFFFFFFFu || (!every && !std::binary_search(quotes.begin(), quotes.end(), static_cast<uint32_t>(k)))) continue;
        if (v < recs_end || v >= area.size() || (v > recs_end && area[v - 1] != 0)) {
            *changed = 0;
            return damaged("not laid out as a message file");
        }
        const auto z = std::find(area.begin() + v, area.end(), uint8_t(0));
        const std::string old(reinterpret_cast<const char*>(area.data() + v), static_cast<size_t>(z - area.begin()) - v);
        const auto it = renames.find(old);
        if (it == renames.end() || it->second == old) continue;
        auto s = starts.find(it->second);
        if (s == starts.end()) {
            s = starts.emplace(it->second, area.size()).first;
            area.insert(area.end(), it->second.begin(), it->second.end());
            area.push_back(0);
        }
        const uint32_t nv = static_cast<uint32_t>(s->second);
        std::memcpy(area.data() + f, &nv, 4);
        ++*changed;
    }
    if (!*changed) return {};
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

// ---- the second Eshmel's lines: randomizer/quotes.py copy_lines(), step for step --------------------------------------------------
// Her portrait entries have a voice code of her own (KasumiLook::voice(): Ksm0M, Ksm0F; randomizer_voices.cpp gives it Eshmel's clips),
// so the game looks for lines labelled with it: each line whose label has Eshmel's code of her sex as one of its _-separated parts is
// copied (MID_LevelUp_Ism0F_00 -> MID_LevelUp_Ksm0F_00; Levelup.msbt, Die.msbt and Classchange.msbt have such labels), naming as its
// speaker the slot that wears her (a line without a speaker keeps none). The sections: LBL1, ATO1 (the record's fields: byte offsets,
// sizes from the next), ATR1 (records, then the strings every 4-byte field points to), TSY1 (4 bytes a line), TXT2 (count, offsets
// from the section's start, texts), AOCM (count, 1 byte a line). The new lines go after the others, in the order of their sources;
// ATR1's records grow, so every string offset moves by the records added; LBL1 is laid out again (each slot's labels in order, the new
// ones last in theirs). Empty when there is none, a copy's label is already there, or the file is not laid out so.
constexpr uint32_t kLabelHash = 0x492;   // an LBL1 label's slot: h = h * kLabelHash + byte (32 bits), modulo the slot count

uint32_t label_slot(const std::string& label, uint32_t slots) {
    uint32_t h = 0;
    for (const char c : label) h = h * kLabelHash + static_cast<uint8_t>(c);
    return h % slots;
}

std::vector<std::string> split_parts(const std::string& s) {
    std::vector<std::string> out;
    size_t at = 0;
    for (;;) {
        const size_t u = s.find('_', at);
        out.push_back(s.substr(at, u == std::string::npos ? std::string::npos : u - at));
        if (u == std::string::npos) return out;
        at = u + 1;
    }
}

std::vector<uint8_t> copy_lines(const std::vector<uint8_t>& d, const std::string& src_voice, const std::string& dst_voice,
                                const std::string& speaker, int* added) {
    *added = 0;
    auto u32 = [](const std::vector<uint8_t>& b, size_t at) {
        uint32_t v = 0;
        std::memcpy(&v, b.data() + at, 4);
        return v;
    };
    auto put32 = [](std::vector<uint8_t>& b, size_t at, uint32_t v) { std::memcpy(b.data() + at, &v, 4); };
    if (d.size() < 0x20 || std::memcmp(d.data(), "MsgStdBn\xff\xfe", 10) != 0 || d[0xC] != 0) return damaged("not laid out as a message file");
    struct Section {
        std::string magic;
        std::vector<uint8_t> body, rest;
    };
    std::vector<Section> secs;
    uint16_t nsec = 0;
    std::memcpy(&nsec, d.data() + 0xE, 2);
    size_t p = 0x20;
    for (uint16_t i = 0; i < nsec; ++i) {
        if (p + 16 > d.size()) return damaged("not laid out as a message file");
        const size_t n = u32(d, p + 4);
        if (p + 16 + n > d.size()) return damaged("not laid out as a message file");
        Section s;
        s.magic.assign(reinterpret_cast<const char*>(d.data() + p), 4);
        s.rest.assign(d.begin() + static_cast<std::ptrdiff_t>(p + 8), d.begin() + static_cast<std::ptrdiff_t>(p + 16));
        s.body.assign(d.begin() + static_cast<std::ptrdiff_t>(p + 16), d.begin() + static_cast<std::ptrdiff_t>(p + 16 + n));
        secs.push_back(std::move(s));
        p = (p + 16 + n + 15) & ~size_t(15);
    }
    if (p != d.size()) return damaged("not laid out as a message file");
    auto find = [&](const char* magic) -> Section* {
        for (Section& s : secs)
            if (s.magic == magic) return &s;
        return nullptr;
    };
    Section *lbs = find("LBL1"), *atos = find("ATO1"), *atrs = find("ATR1"), *tsys = find("TSY1"), *txts = find("TXT2"), *aocms = find("AOCM");
    if (!lbs || !atos || !atrs || !tsys || !txts || !aocms) return damaged("not laid out as a message file");
    const std::vector<uint8_t> &lb = lbs->body, &ato = atos->body, &atr = atrs->body, &tsy = tsys->body, &txt = txts->body, &aocm = aocms->body;
    if (lb.size() < 4 || atr.size() < 8 || txt.size() < 4 || aocm.size() < 2) return damaged("not laid out as a message file");
    const uint64_t count = u32(atr, 0), rec = u32(atr, 4), recs_end = 8 + count * rec;
    uint16_t acount = 0;
    std::memcpy(&acount, aocm.data(), 2);
    if (recs_end > atr.size() || tsy.size() != 4 * count || u32(txt, 0) != count || 4 + 4 * count > txt.size() || acount != count ||
        aocm.size() != 2 + count || ato.size() % 4)
        return damaged("not laid out as a message file");
    std::vector<uint32_t> offs;
    for (size_t i = 0; i < ato.size(); i += 4)
        if (u32(ato, i) != 0xFFFFFFFFu) offs.push_back(u32(ato, i));
    std::sort(offs.begin(), offs.end());
    offs.erase(std::unique(offs.begin(), offs.end()), offs.end());
    if (offs.empty() || offs.back() >= rec || rec < kSpeakerField + 4) return damaged("not laid out as a message file");
    std::vector<uint32_t> fields;   // the string offsets
    for (size_t i = 0; i < offs.size(); ++i)
        if ((i + 1 < offs.size() ? offs[i + 1] : rec) - offs[i] == 4) fields.push_back(offs[i]);
    if (std::find(fields.begin(), fields.end(), kSpeakerField) == fields.end()) return damaged("not laid out as a message file");
    const uint64_t slots = u32(lb, 0);
    if (slots == 0 || 4 + 8 * slots > lb.size()) return damaged("not laid out as a message file");
    std::vector<std::vector<std::pair<std::string, uint32_t>>> buckets(static_cast<size_t>(slots));
    std::unordered_set<std::string> names;
    std::vector<std::pair<uint32_t, std::string>> copies;   // (source line, new label)
    for (uint64_t i = 0; i < slots; ++i) {
        const uint32_t n = u32(lb, static_cast<size_t>(4 + 8 * i));
        size_t q = u32(lb, static_cast<size_t>(8 + 8 * i));
        for (uint32_t k = 0; k < n; ++k) {
            if (q >= lb.size() || q + 1 + lb[q] + 4 > lb.size()) return damaged("not laid out as a message file");
            const std::string name(reinterpret_cast<const char*>(lb.data() + q + 1), lb[q]);
            const uint32_t index = u32(lb, q + 1 + lb[q]);
            buckets[static_cast<size_t>(i)].push_back({name, index});
            names.insert(name);
            std::vector<std::string> parts = split_parts(name);
            if (std::find(parts.begin(), parts.end(), src_voice) != parts.end()) {
                std::string label;
                for (size_t j = 0; j < parts.size(); ++j) label += (j ? "_" : "") + (parts[j] == src_voice ? dst_voice : parts[j]);
                copies.push_back({index, label});
            }
            q += 1 + lb[q] + 4;
        }
    }
    std::sort(copies.begin(), copies.end());
    if (copies.empty()) return {};
    for (const auto& [index, label] : copies) {
        if (index >= count) return damaged("not laid out as a message file");
        if (names.count(label) || label.size() > 255) return {};
    }
    std::vector<uint32_t> toff(static_cast<size_t>(count));
    for (size_t i = 0; i < toff.size(); ++i) {
        toff[i] = u32(txt, 4 + 4 * i);
        if (toff[i] < 4 + 4 * count || toff[i] >= txt.size()) return damaged("not laid out as a message file");
    }
    const size_t k = copies.size();
    // ATR1: every record's strings move by the k records added; the copies' speaker
    const size_t shift = static_cast<size_t>(rec) * k;
    std::vector<uint8_t> area(8);
    put32(area, 0, static_cast<uint32_t>(count + k));
    put32(area, 4, static_cast<uint32_t>(rec));
    area.insert(area.end(), atr.begin() + 8, atr.begin() + static_cast<std::ptrdiff_t>(recs_end));
    area.insert(area.end(), shift, 0);
    area.insert(area.end(), atr.begin() + static_cast<std::ptrdiff_t>(recs_end), atr.end());
    std::unordered_map<std::string, size_t> starts;   // text -> its first offset in the string area
    for (size_t i = static_cast<size_t>(recs_end) + shift; i < area.size();) {
        const auto z = std::find(area.begin() + static_cast<std::ptrdiff_t>(i), area.end(), uint8_t(0));
        if (z == area.end()) return damaged("not laid out as a message file");
        const size_t end = static_cast<size_t>(z - area.begin());
        starts.emplace(std::string(reinterpret_cast<const char*>(area.data() + i), end - i), i);
        i = end + 1;
    }
    for (size_t j = 0; j < k; ++j)
        std::memcpy(area.data() + 8 + (count + j) * rec, atr.data() + 8 + copies[j].first * rec, static_cast<size_t>(rec));
    for (uint64_t r = 0; r < count + k; ++r)
        for (const uint32_t f : fields) {
            const size_t at = static_cast<size_t>(8 + r * rec + f);
            const uint32_t v = u32(area, at);
            if (v >= recs_end && v < atr.size()) put32(area, at, static_cast<uint32_t>(v + shift));
        }
    for (size_t j = 0; j < k; ++j) {
        const size_t f = static_cast<size_t>(8 + (count + j) * rec + kSpeakerField);
        const uint32_t v = u32(area, f);
        if (v == 0 || v == 0xFFFFFFFFu) continue;
        if (v >= area.size()) return damaged("not laid out as a message file");
        if (area[v] == 0) continue;
        auto s = starts.find(speaker);
        if (s == starts.end()) {
            s = starts.emplace(speaker, area.size()).first;
            area.insert(area.end(), speaker.begin(), speaker.end());
            area.push_back(0);
        }
        put32(area, f, static_cast<uint32_t>(s->second));
    }
    // TSY1 and AOCM: the source's entry; TXT2: the source's text, the offsets after a table k entries longer
    std::vector<uint8_t> new_tsy = tsy, new_aocm = aocm;
    for (const auto& c : copies) {
        new_tsy.insert(new_tsy.end(), tsy.begin() + 4 * c.first, tsy.begin() + 4 * c.first + 4);
        new_aocm.push_back(aocm[2 + c.first]);
    }
    const uint16_t ncount = static_cast<uint16_t>(count + k);
    std::memcpy(new_aocm.data(), &ncount, 2);
    std::vector<uint32_t> ends(toff);
    ends.push_back(static_cast<uint32_t>(txt.size()));
    std::sort(ends.begin(), ends.end());
    ends.erase(std::unique(ends.begin(), ends.end()), ends.end());
    std::vector<uint8_t> texts(txt.begin() + static_cast<std::ptrdiff_t>(4 + 4 * count), txt.end());
    std::vector<uint32_t> new_off;
    for (const uint32_t o : toff) new_off.push_back(static_cast<uint32_t>(o + 4 * k));
    for (const auto& c : copies) {
        const uint32_t o = toff[c.first];
        const uint32_t e = *std::upper_bound(ends.begin(), ends.end(), o);
        new_off.push_back(static_cast<uint32_t>(4 + 4 * (count + k) + texts.size()));
        texts.insert(texts.end(), txt.begin() + o, txt.begin() + e);
    }
    std::vector<uint8_t> new_txt(4 + 4 * new_off.size());
    put32(new_txt, 0, static_cast<uint32_t>(new_off.size()));
    for (size_t i = 0; i < new_off.size(); ++i) put32(new_txt, 4 + 4 * i, new_off[i]);
    new_txt.insert(new_txt.end(), texts.begin(), texts.end());
    // LBL1: laid out again, the new labels last in their slots
    for (size_t j = 0; j < k; ++j)
        buckets[label_slot(copies[j].second, static_cast<uint32_t>(slots))].push_back({copies[j].second, static_cast<uint32_t>(count + j)});
    std::vector<uint8_t> table(4 + 8 * slots), entries;
    put32(table, 0, static_cast<uint32_t>(slots));
    for (size_t i = 0; i < buckets.size(); ++i) {
        put32(table, 4 + 8 * i, static_cast<uint32_t>(buckets[i].size()));
        put32(table, 8 + 8 * i, static_cast<uint32_t>(4 + 8 * slots + entries.size()));
        for (const auto& [name, index] : buckets[i]) {
            entries.push_back(static_cast<uint8_t>(name.size()));
            entries.insert(entries.end(), name.begin(), name.end());
            const size_t at = entries.size();
            entries.resize(at + 4);
            put32(entries, at, index);
        }
    }
    table.insert(table.end(), entries.begin(), entries.end());
    lbs->body = std::move(table);
    atrs->body = std::move(area);
    tsys->body = std::move(new_tsy);
    txts->body = std::move(new_txt);
    aocms->body = std::move(new_aocm);
    std::vector<uint8_t> out(d.begin(), d.begin() + 0x20);
    for (const Section& s : secs) {
        out.insert(out.end(), s.magic.begin(), s.magic.end());
        const size_t at = out.size();
        out.resize(at + 4);
        put32(out, at, static_cast<uint32_t>(s.body.size()));
        out.insert(out.end(), s.rest.begin(), s.rest.end());
        out.insert(out.end(), s.body.begin(), s.body.end());
        while (out.size() % 16) out.push_back(0xAB);
    }
    put32(out, 0x12, static_cast<uint32_t>(out.size()));
    *added = static_cast<int>(k);
    return out;
}

// "/msg/<language>/levelup.msbt.zst", "/msg/<language>/die.msbt.zst" and the hub files'
bool is_hub_file(const std::string& key) {
    for (const char* name : kHubFiles) {
        const std::string tail = std::string("/") + name + ".msbt.zst";
        if (key.size() > tail.size() && key.compare(key.size() - tail.size(), tail.size(), tail) == 0) return true;
    }
    return false;
}

namespace {
// "/msg/<language>/levelup.msbt.zst", die.msbt.zst or one of kHubFiles (key: lower case, with the leading slash)
bool is_quote_file(const std::string& key) {
    std::vector<std::string> tails = {"/levelup.msbt.zst", "/die.msbt.zst"};
    for (const char* name : kHubFiles) tails.push_back(std::string("/") + name + ".msbt.zst");
    for (const std::string& tail : tails)
        if (key.rfind("/msg/", 0) == 0 && key.size() > tail.size() + 5 && key.compare(key.size() - tail.size(), tail.size(), tail) == 0 &&
            key.find('/', 5) == key.size() - tail.size())
            return true;
    return false;
}
}  // namespace

// the quote files, and the files with Martila's lines (randomizer_martila.cpp)
bool match_quotes(const std::string& key) { return is_quote_file(key) || (key.size() > 1 && is_martila_file(key.substr(1))); }

void edit_quotes(const NxModFile* file, void*) {
    std::string path = file->path ? file->path : "";
    if (!path.empty() && path[0] == '/') path.erase(0, 1);
    if (!g_mapped) {
        NXLOG_W(kTag, "randomizer: %s: edited before Person.bin, so without the mapping: quote speakers left as they are", path.c_str());
        return;
    }
    const unsigned long long size = ZSTD_getFrameContentSize(file->data, static_cast<size_t>(file->size));
    if (size == ZSTD_CONTENTSIZE_ERROR || size == ZSTD_CONTENTSIZE_UNKNOWN || size > (64ull << 20)) {
        g_damage = "not a zstd frame with its size";
        return;
    }
    std::vector<uint8_t> msbt(static_cast<size_t>(size));
    const size_t got = ZSTD_decompress(msbt.data(), msbt.size(), file->data, static_cast<size_t>(file->size));
    if (ZSTD_isError(got) || got != size) {
        g_damage = "does not decompress";
        return;
    }
    int changed = 0;
    std::string lower = path;
    std::transform(lower.begin(), lower.end(), lower.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    const bool quotes = is_quote_file("/" + lower);
    std::vector<uint8_t> out;
    if (quotes) {
        out = rewrite_speakers(msbt, g_speakers, is_hub_file(lower), &changed);
        NXLOG_I(kTag, "randomizer: %s: %d quote lines name the unit that wears their look", path.c_str(), changed);
    }
    if (is_martila_file(lower) && !g_martila_ready && !g_martila_aid.empty())
        NXLOG_W(kTag, "randomizer: %s: edited before AssetTable.bin: Martila's lines left as they are", path.c_str());
    if (is_martila_file(lower) && !g_martila_look.empty()) {   // Martila's lines (randomizer/martila.py apply_msbt)
        int lines = 0, faces = 0;
        std::vector<uint8_t> more = martila_lines(out.empty() ? msbt : out, g_martila_look, &lines, &faces);
        NXLOG_I(kTag, "randomizer: %s: Martila: %d lines with the speaker's name, %d portraits %s", path.c_str(), lines, faces,
                g_martila_look.c_str());
        if (!more.empty()) out = std::move(more);
    }
    if (quotes && g_set.eshmel && !g_kasumi_speaker.empty()) {
        int added = 0;
        std::vector<uint8_t> more =
            copy_lines(out.empty() ? msbt : out, g_kasumi.eshmel_voice(), g_kasumi.voice(), g_kasumi_speaker, &added);
        if (added) {
            NXLOG_I(kTag, "randomizer: %s: %d lines of %s copied as %s, said by %s", path.c_str(), added, g_kasumi.eshmel_voice().c_str(),
                    g_kasumi.voice().c_str(), g_kasumi_speaker.c_str());
            out = std::move(more);
        }
    }
    if (out.empty()) return;
    std::vector<uint8_t> comp(ZSTD_compressBound(out.size()));
    const size_t csize = ZSTD_compress(comp.data(), comp.size(), out.data(), out.size(), 3);
    if (ZSTD_isError(csize)) {
        NXLOG_W(kTag, "randomizer: %s: does not compress again: left as it is", path.c_str());
        return;
    }
    file->replace(file, comp.data(), csize);
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
