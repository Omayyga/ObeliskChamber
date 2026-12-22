// SPDX-License-Identifier: GPL-3.0-or-later
// Story gifts and battle-map chests ([fefw] randomize_gifts, randomize_mapchests): the compiled scripts' listed constants
// (Script/<dir>/<name>.bin.zst, "ASF") and the gifts in Facility.bin, Growth.bin, Reward.bin and SideStory.bin. randomizer/gifts.py and
// randomizer/asf.py in Python, which say what changes, how and why.
#include <zstd.h>

#include <functional>

#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

namespace {
enum Mode { kChest, kPickup, kGift, kAny };
struct ScriptGift {
    const char* path;      // in the RomFS, without .zst
    const char* text;      // the constant as the script writes it (some leave IID_ out)
    Mode mode;
    const char* receiver;  // its identifier (kGift), else nullptr
};
// randomizer/gifts.py SCRIPTS, in its order
const ScriptGift kScripts[] = {
    {"Script/bmap/SC11_06.bin", "IID_\xe9\x89\x84\xe3\x81\xae\xe7\x9b\xbe", kChest, nullptr},   // IID_鉄の盾
    {"Script/bmap/SC11_06.bin", "IID_\xe6\x96\xac\xe9\xa6\xac\xe5\x88\x80", kChest, nullptr},   // IID_斬馬刀
    {"Script/bmap/SC11_07.bin", "IID_\xe9\x87\x91\xe5\xa1\x8a", kChest, nullptr},   // IID_金塊
    {"Script/bmap/SC14_01.bin", "IID_\xe3\x82\xb7\xe3\x83\xa7\xe3\x83\xbc\xe3\x83\x88\xe3\x83\x9c\xe3\x82\xa6", kChest, nullptr},   // IID_ショートボウ
    {"Script/bmap/SC14_15.bin", "IID_\xe9\xab\x98\xe7\xb4\x9a\xe3\x81\xaa\xe6\xad\xa6\xe5\x85\xb7\xe7\xae\xb1", kChest, nullptr},   // IID_高級な武具箱
    {"Script/bmap/SCXX_06.bin", "IID_\xe8\x81\x96\xe6\xb0\xb4", kChest, nullptr},   // IID_聖水
    {"Script/bmap/SC11_06.bin", "IID_\xe9\x87\x91\xe5\xa1\x8a", kPickup, nullptr},   // IID_金塊
    {"Script/bmap/SC11_09.bin", "IID_\xe6\xb8\x85\xe3\x82\x81\xe3\x81\xae\xe5\x89\xa3", kPickup, nullptr},   // IID_清めの剣
    {"Script/bmap/SC11_12.bin", "IID_\xe3\x83\x8f\xe3\x83\xb3\xe3\x83\x9e\xe3\x83\xbc", kPickup, nullptr},   // IID_ハンマー
    {"Script/bmap/SC11_12.bin", "IID_\xe3\x82\xb5\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xbc\xe3\x82\xbd\xe3\x83\xbc\xe3\x83\x89", kPickup, nullptr},   // IID_サンダーソード
    {"Script/bmap/SC12_10.bin", "IID_\xe8\x89\xaf\xe8\xb3\xaa\xe3\x81\xaa\xe6\xad\xa6\xe5\x85\xb7\xe7\xae\xb1", kPickup, nullptr},   // IID_良質な武具箱
    {"Script/bmap/SC14_06.bin", "IID_\xe8\x89\xaf\xe8\xb3\xaa\xe3\x81\xaa\xe6\xad\xa6\xe5\x85\xb7\xe7\xae\xb1", kPickup, nullptr},   // IID_良質な武具箱
    {"Script/bmap/SC12_01.bin", "IID_\xe3\x82\xb7\xe3\x83\xb3\xe3\x82\xb6\xe3\x81\xae\xe3\x83\xa2\xe3\x83\xaa", kGift, "Dit"},   // IID_シンザのモリ
    {"Script/bmap/SC12_12.bin", "IID_\xe9\xad\x94\xe6\xa7\x8d\xe3\x82\xb0\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\xb7\xe3\x83\xbc\xe3\x83\x80", kGift, "Esm"},   // IID_魔槍グランシーダ
    {"Script/bmap/SC13_00.bin", "IID_\xe3\x83\x9e\xe3\x83\x8f\xe3\x83\x9e\xe3\x83\x89\xe3\x82\xa5\xe3\x81\xae\xe6\xa7\x8d", kGift, "Seo"},   // IID_マハマドゥの槍
    {"Script/bmap/SC14_06.bin", "IID_\xe3\x83\x8f\xe3\x83\xb3\xe3\x83\x9e\xe3\x83\xbc", kGift, "Led"},   // IID_ハンマー
    {"Script/hub/Hub_Btl_250.bin", "\xe3\x82\xb5\xe3\x83\xa9\xe3\x83\x9e\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xbc\xef\xbc\x8b\xef\xbc\x93", kGift, "Kou"},   // サラマンダー＋３
    {"Script/bmap/SC00_06.bin", "\xe3\x82\xb5\xe3\x83\xa9\xe3\x83\x9e\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xbc\xef\xbc\x8b\xef\xbc\x93", kGift, "Kou"},   // サラマンダー＋３
    {"Script/bmap/SC30_06.bin", "IID_\xe3\x83\x80\xe3\x82\xb0\xe3\x82\xb6\xe3\x81\xae\xe6\xa3\x8d\xe6\xa3\x92", kAny, nullptr},   // IID_ダグザの棍棒
    {"Script/bmap/SCXX_07.bin", "IID_\xe3\x83\x9e\xe3\x82\xb8\xe3\x83\x83\xe3\x82\xaf\xe3\x82\xa2\xe3\x83\xac\xe3\x82\xa4", kAny, nullptr},   // IID_マジックアレイ
    {"Script/bmap/SCXX_07.bin", "IID_\xe5\xae\x89\xe5\xaf\xa7\xe3\x81\xae\xe9\x9c\xb2", kAny, nullptr},   // IID_安寧の露
    {"Script/bmap/SC12_08.bin", "\xe7\x8e\x89\xe9\x8b\xbc", kAny, nullptr},   // 玉鋼
    {"Script/bmap/SCXX_08.bin", "\xe7\x8e\x89\xe9\x8b\xbc", kAny, nullptr},   // 玉鋼
    {"Script/hub/Hub_Btl_250.bin", "\xe7\xa0\x82\xe8\x99\xab\xe8\x82\x89", kAny, nullptr},   // 砂虫肉
    {"Script/hub/Dng_040.bin", "\xe7\xa0\x82\xe8\x99\xab\xe8\x82\x89", kAny, nullptr},   // 砂虫肉
    {"Script/hub/Hub_000_KAI.bin", "\xe7\x86\x9f\xe6\x88\x90\xe3\x82\xb4\xe3\x83\xbc\xe3\x82\xb7\xe3\x83\xa5", kAny, nullptr},   // 熟成ゴーシュ
    {"Script/hub/Hub_000_KAI.bin", "\xe4\xb8\x8b\xe7\xb4\x9a\xe8\xb3\x87\xe6\xa0\xbc\xe6\x89\x8b\xe5\xbd\xa2", kAny, nullptr},   // 下級資格手形
    {"Script/hub/Hub_000_LED.bin", "\xe7\x9c\x9f\xe7\xb4\x85\xe3\x81\xae\xe8\x96\x94\xe8\x96\x87\xe3\x81\xae\xe8\x8a\xb1\xe6\x9d\x9f", kAny, nullptr},   // 真紅の薔薇の花束
    {"Script/hub/Hub_000_LED.bin", "\xe4\xb8\x8b\xe7\xb4\x9a\xe8\xb3\x87\xe6\xa0\xbc\xe6\x89\x8b\xe5\xbd\xa2", kAny, nullptr},   // 下級資格手形
    {"Script/hub/Hub_000_SEO.bin", "\xe3\x82\xb5\xe3\x83\xa9\xe3\x83\x9f\xe3\x82\xb9\xe3\x81\xae\xe8\x8f\x93\xe5\xad\x90", kAny, nullptr},   // サラミスの菓子
    {"Script/hub/Hub_000_SEO.bin", "\xe4\xb8\x8b\xe7\xb4\x9a\xe8\xb3\x87\xe6\xa0\xbc\xe6\x89\x8b\xe5\xbd\xa2", kAny, nullptr},   // 下級資格手形
};
constexpr uint64_t kGiftSalt = 0x4749465453ull;   // "GIFTS"
constexpr const char* kIid = "IID_";
constexpr const char* kUpgradeMark = "\xef\xbc\x8b";   // ＋
constexpr uint8_t kWeaponKinds = 5;
// The GameData tables (randomizer/gifts.py TABLE_FILES and their tables and fields)
constexpr const char* kTableSideStory = "\xe5\xa4\x96\xe4\xbc\x9d";                                            // 外伝
constexpr const char* kFieldSideItems = "\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0";                    // アイテム
constexpr const char* kTableNotice = "\xe9\x80\x9a\xe7\x9f\xa5";                                               // 通知
constexpr const char* kTableRenown = "\xe5\x90\x8d\xe5\xa3\xb0";                                               // 名声
constexpr const char* kFieldTargets = "\xe5\xa0\xb1\xe9\x85\xac\xe5\xaf\xbe\xe8\xb1\xa1";                       // 報酬対象
constexpr const char* kFieldRewardItems = "\xe5\xa0\xb1\xe9\x85\xac\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0";   // 報酬アイテム
constexpr const char* kTableLesson = "\xe7\xa8\xbd\xe5\x8f\xa4";                                               // 稽古
constexpr const char* kTableTemple = "\xe7\xa5\x9e\xe6\xae\xbf";                                               // 神殿
constexpr const char* kFieldTempleItems = "\xe7\x8d\xb2\xe5\xbe\x97\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0";   // 獲得アイテム
constexpr const char* kTableSupply = "2\xe9\x83\xa8\xe6\x94\xaf\xe7\xb5\xa6\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0";   // 2部支給アイテム
constexpr const char* kFieldSupplyKind = "\xe7\xa8\xae\xe9\xa1\x9e";                                           // 種類
constexpr const char* kFieldSupplyItems = kFieldSideItems;                                                    // アイテム
constexpr const char* kFieldRange = "\xe5\xa4\x96\xe5\xb0\x84\xe7\xa8\x8b";                                     // 外射程
constexpr uint8_t kSupplyThrow[] = {5, 6};   // javelins, hand axes
constexpr uint8_t kThrowRange = 2;

// ---- the compiled scripts (randomizer/asf.py) ------------------------------------------------------------------------------------------
constexpr uint8_t kAsfMagic[4] = {'A', 'S', 'F', 0};
constexpr size_t kAsfHeader = 0x2010;
constexpr uint32_t kMaxConstants = 20000;
constexpr uint8_t kTailMark = 0x6F, kTailSep = 0x00;

// asf.py varint(): false past the end
bool varint(const std::vector<uint8_t>& d, size_t& i, uint32_t* v) {
    if (i >= d.size()) return false;
    const uint8_t b = d[i];
    const size_t n = b < 0x40 ? 1 : b < 0x80 ? 2 : b < 0xC0 ? 3 : 4;
    if (i + n > d.size()) return false;
    uint32_t x = b & (n == 1 ? 0xFFu : 0x3Fu);
    for (size_t k = 1; k < n; ++k) x = x << 8 | d[i + k];
    *v = x, i += n;
    return true;
}
void put_varint(std::vector<uint8_t>& out, uint32_t v) {
    if (v < 0x40) out.push_back(uint8_t(v));
    else if (v < 0x4000) out.push_back(uint8_t(0x40 | v >> 8)), out.push_back(uint8_t(v));
    else if (v < 0x400000) out.push_back(uint8_t(0x80 | v >> 16)), out.push_back(uint8_t(v >> 8)), out.push_back(uint8_t(v));
    else out.push_back(uint8_t(0xC0 | v >> 24)), out.push_back(uint8_t(v >> 16)), out.push_back(uint8_t(v >> 8)), out.push_back(uint8_t(v));
}
// Python's strict UTF-8 decoding: no overlong forms, no surrogates, nothing past U+10FFFF
bool valid_utf8(const uint8_t* p, size_t n) {
    for (size_t i = 0; i < n;) {
        const uint8_t c = p[i];
        size_t len = 0;
        uint8_t lo = 0x80, hi = 0xBF;
        if (c < 0x80) len = 1;
        else if (c >= 0xC2 && c <= 0xDF) len = 2;
        else if (c == 0xE0) len = 3, lo = 0xA0;
        else if (c >= 0xE1 && c <= 0xEC) len = 3;
        else if (c == 0xED) len = 3, hi = 0x9F;
        else if (c >= 0xEE && c <= 0xEF) len = 3;
        else if (c == 0xF0) len = 4, lo = 0x90;
        else if (c >= 0xF1 && c <= 0xF3) len = 4;
        else if (c == 0xF4) len = 4, hi = 0x8F;
        else return false;
        if (i + len > n) return false;
        for (size_t k = 1; k < len; ++k) {
            const uint8_t x = p[i + k];
            if (x < (k == 1 ? lo : 0x80) || x > (k == 1 ? hi : 0xBF)) return false;
        }
        i += len;
    }
    return true;
}
struct Constant {
    size_t at = 0;      // its varint's offset
    bool text = false;  // a string written here (else a back-reference)
    std::string s;
};
struct Constants {
    size_t start = 0, end = 0;   // the count's offset, the tail's
    std::vector<Constant> entries;
    int index(const std::string& text) const {
        for (size_t n = 0; n < entries.size(); ++n)
            if (entries[n].text && entries[n].s == text) return static_cast<int>(n);
        return -1;
    }
};
// asf.py _tail_end() / _tail_end_strings(): the end of a tail starting at i (strings: entries 0x6f <varint> <string> <string>); false when
// it does not parse
bool tail_end(const std::vector<uint8_t>& d, size_t& i, bool strings) {
    uint32_t t = 0, x = 0;
    if (!varint(d, i, &t)) return false;
    for (uint32_t k = 0; k < t; ++k) {
        if (i >= d.size() || d[i] != kTailMark || !(++i, varint(d, i, &x))) return false;
        if (!strings) {
            if (i >= d.size() || d[i] != kTailSep || !(++i, varint(d, i, &x))) return false;
            continue;
        }
        for (int j = 0; j < 2; ++j) {
            if (!varint(d, i, &x)) return false;
            if (x % 2 == 0) i += x / 2;
            if (i > d.size()) return false;
        }
    }
    return true;
}

// asf.py constants(): the first offset from the body on where a count, that many constants and a tail parse to the end of the file
// (the usual tail; else a tail of string entries)
bool find_constants(const std::vector<uint8_t>& d, Constants* out) {
    if (d.size() < kAsfHeader || std::memcmp(d.data(), kAsfMagic, 4) != 0) return false;
    uint32_t body = 0;
    std::memcpy(&body, d.data() + 8, 4);
    if (body != d.size() - kAsfHeader) return false;
    for (const bool strings : {false, true}) {
        for (size_t s = kAsfHeader; s + 1 < d.size(); ++s) {
            size_t i = s;
            uint32_t n = 0;
            if (!varint(d, i, &n) || n == 0 || n > kMaxConstants) continue;
            Constants c;
            c.start = s;
            bool ok = true;
            for (uint32_t k = 0; ok && k < n; ++k) {
                Constant e;
                e.at = i;
                uint32_t v = 0;
                if (!varint(d, i, &v)) {
                    ok = false;
                    break;
                }
                if (v % 2 == 0) {
                    const size_t len = v / 2;
                    if (i + len > d.size() || !valid_utf8(d.data() + i, len)) {
                        ok = false;
                        break;
                    }
                    e.text = true, e.s.assign(reinterpret_cast<const char*>(d.data() + i), len);
                    i += len;
                }
                c.entries.push_back(std::move(e));
            }
            if (!ok || i >= d.size()) continue;
            c.end = i;
            if (tail_end(d, i, strings) && i == d.size()) {
                *out = std::move(c);
                return true;
            }
        }
    }
    return false;
}
// asf.py counts(): the offsets of the counts pushed right before constant n is loaded (02 <c> 04 <r> 62 <varint 2n>, c a one-byte
// varint of 2 or more): Dng_040's rest point passes 5 (owner, 2026-12-11: 1 unless the new item is a material)
constexpr uint8_t kLoadConstant = 0x62, kPushInt = 0x02, kPushMark = 0x04;
std::vector<size_t> counts(const std::vector<uint8_t>& d, const Constants& c, int n) {
    std::vector<uint8_t> load{kLoadConstant};
    put_varint(load, static_cast<uint32_t>(2 * n));
    std::vector<size_t> out;
    for (size_t i = kAsfHeader; i < c.start && i + load.size() <= d.size(); ++i) {
        if (std::memcmp(d.data() + i, load.data(), load.size()) != 0) continue;
        if (i >= kAsfHeader + 4 && d[i - 4] == kPushInt && d[i - 2] == kPushMark && d[i - 3] >= 2 && d[i - 3] < 0x40) out.push_back(i - 3);
    }
    return out;
}
// asf.py set_constants()
std::vector<uint8_t> set_constants(const std::vector<uint8_t>& d, const Constants& c, const std::map<int, std::string>& changes) {
    std::vector<uint8_t> out(d.begin(), d.begin() + static_cast<std::ptrdiff_t>(c.entries.empty() ? c.end : c.entries[0].at));
    for (size_t n = 0; n < c.entries.size(); ++n) {
        const size_t next = n + 1 < c.entries.size() ? c.entries[n + 1].at : c.end;
        const auto it = changes.find(static_cast<int>(n));
        if (it != changes.end()) {
            put_varint(out, static_cast<uint32_t>(2 * it->second.size()));
            out.insert(out.end(), it->second.begin(), it->second.end());
        } else {
            out.insert(out.end(), d.begin() + static_cast<std::ptrdiff_t>(c.entries[n].at), d.begin() + static_cast<std::ptrdiff_t>(next));
        }
    }
    out.insert(out.end(), d.begin() + static_cast<std::ptrdiff_t>(c.end), d.end());
    const uint32_t body = static_cast<uint32_t>(out.size() - kAsfHeader);
    std::memcpy(out.data() + 8, &body, 4);
    return out;
}

// ---- the draws (randomizer/gifts.py) ---------------------------------------------------------------------------------------------------
std::unordered_map<std::string, uint8_t> g_range;   // each item's outer range (Item.bin 外射程), read as Item.bin loads
std::unordered_map<std::string, GiftReceiver> g_receivers;
std::unordered_map<std::string, std::string> g_idents;   // PID -> identifier
bool g_receivers_known = false;

void know_receivers() {
    if (g_receivers_known) return;
    gift_receivers(g_person_final, &g_receivers, &g_idents);
    g_receivers_known = true;
}
// gifts.py full_key() / as_written()
std::string full_key(const std::string& text, bool* bare) {
    *bare = text.rfind(kIid, 0) != 0;
    return *bare ? kIid + text : text;
}
std::string as_written(const std::string& key, bool bare) { return bare && key.rfind(kIid, 0) == 0 ? key.substr(4) : key; }
// gifts.py split_level(): (the key without its upgrade, the level); a plain key: (key, 0)
std::pair<std::string, int> split_level(const std::string& key) {
    const std::string mark = kUpgradeMark;
    const size_t at = key.rfind(mark);
    if (at == std::string::npos) return {key, 0};
    const std::string d = key.substr(at + mark.size());
    if (d.size() != 3 || uint8_t(d[0]) != 0xEF || uint8_t(d[1]) != 0xBC || uint8_t(d[2]) < 0x90 || uint8_t(d[2]) > 0x99) return {key, 0};
    return {key.substr(0, at), uint8_t(d[2]) - 0x90};
}
uint64_t gift_seed(const std::string& key) { return g_set.seed ^ kGiftSalt ^ fnv1a64_str(key); }
// gifts.py Gifts.draw()
std::string draw_gift(const std::string& key, const std::string& old, const char* receiver) {
    uint64_t s = gift_seed(key);
    if (pool_kind(old) >= kWeaponKinds) return pool_anything(s);
    const int level = split_level(old).second;
    if (receiver) {
        const auto it = g_receivers.find(receiver);
        if (it != g_receivers.end()) {
            const std::string w = gift_weapon(s, it->second, level);
            if (!w.empty()) return w;
        }
    }
    return pool_weapon_at(s, level);
}
// gifts.py Gifts.supply(): "" when it stays
std::string draw_supply(const std::string& key, const std::string& old, uint8_t row_kind) {
    uint64_t s = gift_seed(key);
    if (pool_kind(old) < kWeaponKinds) {
        const auto [base, level] = split_level(old);
        const bool thrown = std::find(std::begin(kSupplyThrow), std::end(kSupplyThrow), row_kind) != std::end(kSupplyThrow);
        return supply_weapon(s, base, level, thrown ? kThrowRange : 0, g_range);
    }
    return pool_same_group(s, old);
}

std::string lower(std::string s) {
    for (char& ch : s) ch = static_cast<char>(ch >= 'A' && ch <= 'Z' ? ch + 32 : ch);
    return s;
}
bool active(const ScriptGift& g) { return (g.mode == kChest || g.mode == kPickup) ? g_set.mapchests : g_set.gifts; }
const char* mode_name(Mode m) { return m == kChest ? "chest" : m == kPickup ? "pickup" : m == kGift ? "gift" : "any"; }
std::string path_of(const NxModFile* file) {
    std::string path = file->path ? file->path : "";
    if (!path.empty() && path[0] == '/') path.erase(0, 1);
    return path;
}
}  // namespace

// asf.py set_count(): script `d` (decompressed) with every count `old` pushed right before constant `text` is loaded (02 <old> 04
// <varint> 62 <varint 2n>) pushed as `now` (its varint may be longer: the body size follows); *n how many changed
std::vector<uint8_t> asf_set_count(const std::vector<uint8_t>& d, const std::string& text, uint32_t old, uint32_t now, size_t* n) {
    *n = 0;
    Constants c;
    if (!find_constants(d, &c)) {
        g_damage = "its constants do not read";
        return d;
    }
    const int k = c.index(text);
    if (k < 0) return d;
    std::vector<uint8_t> load{kLoadConstant};
    put_varint(load, static_cast<uint32_t>(2 * k));
    std::vector<std::pair<size_t, size_t>> found;
    for (size_t i = kAsfHeader; i < c.start && i + load.size() <= d.size(); ++i) {
        if (std::memcmp(d.data() + i, load.data(), load.size()) != 0) continue;
        for (size_t p = std::max(kAsfHeader, i >= 10 ? i - 10 : 0); p + 3 < i; ++p) {
            size_t q = p + 1, r = 0;
            uint32_t v = 0, x = 0;
            if (d[p] != kPushInt || !varint(d, q, &v) || q >= d.size() || d[q] != kPushMark) continue;
            r = q + 1;
            if (!varint(d, r, &x) || r != i || v != old) continue;
            found.push_back({p + 1, q});
            break;
        }
    }
    if (found.empty()) return d;
    std::vector<uint8_t> out = d;
    for (auto f = found.rbegin(); f != found.rend(); ++f) {
        std::vector<uint8_t> enc;
        put_varint(enc, now);
        out.erase(out.begin() + static_cast<std::ptrdiff_t>(f->first), out.begin() + static_cast<std::ptrdiff_t>(f->second));
        out.insert(out.begin() + static_cast<std::ptrdiff_t>(f->first), enc.begin(), enc.end());
    }
    const uint32_t body = static_cast<uint32_t>(out.size() - kAsfHeader);
    std::memcpy(out.data() + 8, &body, 4);
    *n = found.size();
    return out;
}

// ---- Item.bin's outer ranges (Part 2's supply) -----------------------------------------------------------------------------------------
void edit_gift_items(const NxModFile* file, void*) {
    Bin b;
    Table t;
    uint32_t f_range = 0;
    if (!b.open(file->data, file->size) || !find_table(b, kTableItem, &t) || !find_field(b, t, kFieldRange, 1, &f_range)) {
        NXLOG_W(kTag, "randomizer: %s: no outer ranges: Part 2's supply keeps its javelins and hand axes as they are", file->path);
        return;
    }
    g_range.clear();
    for (uint32_t i = 0; i < t.count; ++i)
        if (const char* k = b.string(t.rec(i) + 8)) g_range[k] = b.u8(t.rec(i) + f_range);
}

// ---- the scripts (randomizer/gifts.py apply_script) -------------------------------------------------------------------------------------
bool match_gift_script(const std::string& key) {
    for (const ScriptGift& g : kScripts)
        if (active(g) && key == "/" + lower(g.path) + ".zst") return true;
    return false;
}

void edit_gift_script(const NxModFile* file, void*) {
    const std::string path = path_of(file);
    if (!pool_known()) {
        NXLOG_W(kTag, "randomizer: %s: no item pool (Item.bin not read): left as it is", path.c_str());
        return;
    }
    know_receivers();
    const unsigned long long size = ZSTD_getFrameContentSize(file->data, static_cast<size_t>(file->size));
    if (size == ZSTD_CONTENTSIZE_ERROR || size == ZSTD_CONTENTSIZE_UNKNOWN || size > (64ull << 20)) {
        g_damage = "not a zstd frame with its size";
        return;
    }
    std::vector<uint8_t> d(static_cast<size_t>(size));
    const size_t got = ZSTD_decompress(d.data(), d.size(), file->data, static_cast<size_t>(file->size));
    if (ZSTD_isError(got) || got != size) {
        g_damage = "does not decompress";
        return;
    }
    const std::string bare_path = path.size() > 4 ? path.substr(0, path.size() - 4) : path;   // without .zst
    const std::string name = bare_path.substr(bare_path.rfind('/') + 1);
    Constants c;
    const bool found = find_constants(d, &c);
    if (!found) g_damage = "its constants do not read";
    std::map<int, std::string> changes;
    std::string line;
    for (const ScriptGift& g : kScripts) {
        if (!active(g) || lower(g.path) != lower(bare_path)) continue;
        const int n = found ? c.index(g.text) : -1;
        std::string shown = "not found, left as it is";
        int count = 0;
        if (n >= 0) {
            bool bare = false;
            const std::string old = full_key(g.text, &bare);
            std::string now;
            if (g.mode == kChest || g.mode == kPickup) {
                uint64_t s = gift_seed("mapchest|" + name + "|" + old);
                now = pool_chest(s);
            } else if (g.mode == kGift) {
                now = draw_gift("gift|" + std::string(g.receiver) + "|" + old, old, g.receiver);
            } else {
                now = draw_gift("gift|" + name + "|" + old, old, nullptr);
            }
            changes[n] = as_written(now, bare);
            shown = changes[n];
            if (!pool_material(now))
                for (const size_t at : counts(d, c, n)) count = d[at], d[at] = 1;
        }
        line += (line.empty() ? "" : ", ") + std::string(g.text) + " -> " + shown + " (" + mode_name(g.mode) +
                (g.receiver ? std::string(" ") + g.receiver : "") + (count ? ", x" + std::to_string(count) + " -> x1" : "") + ")";
    }
    const std::vector<uint8_t> out = changes.empty() ? d : set_constants(d, c, changes);
    NXLOG_I(kTag, "randomizer: %s: %s (fnv1a64 %016" PRIx64 ")", path.c_str(), line.c_str(), fnv1a64(out));
    if (changes.empty()) return;
    std::vector<uint8_t> comp(ZSTD_compressBound(out.size()));
    const size_t csize = ZSTD_compress(comp.data(), comp.size(), out.data(), out.size(), 3);
    if (ZSTD_isError(csize)) {
        NXLOG_W(kTag, "randomizer: %s: does not compress again: left as it is", path.c_str());
        return;
    }
    file->replace(file, comp.data(), csize);
}

// ---- the GameData tables (randomizer/gifts.py apply_table_file): a late edit, after Person.bin and the other Growth.bin edits ----------
bool match_gift_table(const std::string& key) {
    return key == "/gamedata/facility.bin" || key == "/gamedata/growth.bin" || key == "/gamedata/reward.bin" ||
           key == "/gamedata/sidestory.bin";
}

void edit_gift_table(const NxModFile* file, void*) {
    std::string name = path_of(file);
    name = name.substr(name.rfind('/') + 1);
    if (!pool_known()) {
        NXLOG_W(kTag, "randomizer: %s: no item pool (Item.bin not read): its gifts are left as they are", name.c_str());
        return;
    }
    know_receivers();
    const std::vector<uint8_t> d(file->data, file->data + file->size);
    Bin b;
    if (!b.open(d.data(), d.size())) return;
    std::vector<std::pair<uint64_t, std::vector<std::string>>> arrays;
    std::vector<std::pair<uint64_t, std::string>> singles;
    std::vector<std::string> done;   // "where: old -> new"
    auto fields = [&](const GroupTable& t, const char* field) {
        std::vector<uint32_t> out;
        for (uint32_t i = 0; i < t.nfields; ++i) {
            const uint64_t f = t.schema + 0x20ull * i;
            const char* n = b.string(f);
            if (n && std::strcmp(n, field) == 0) out.push_back(b.u32(f + 28));
        }
        return out;
    };
    auto key_of = [&](uint64_t r) {
        const char* k = b.string(r + 8);
        return std::string(k ? k : "None");
    };
    // gifts.py redraw(): receiver_of() and supply_kind < 0 for none
    auto redraw = [&](uint64_t at, const std::string& where, const std::function<std::string(size_t)>& key_for,
                      const std::function<std::string()>& receiver_of, int supply_kind) {
        const std::vector<std::string> old = str_array(b, at);
        if (old.empty() || std::find(old.begin(), old.end(), std::string()) != old.end()) return;
        std::vector<std::string> now = old;
        for (size_t i = 0; i < old.size(); ++i) {
            bool bare = false;
            const std::string k = full_key(old[i], &bare);
            std::string n;
            if (supply_kind >= 0) {
                n = draw_supply(key_for(i), k, static_cast<uint8_t>(supply_kind));
            } else {
                const std::string who = receiver_of ? receiver_of() : std::string();
                n = draw_gift(who.empty() ? key_for(i) : "gift|" + who + "|" + k, k, who.empty() ? nullptr : who.c_str());
            }
            if (n.empty()) continue;
            now[i] = as_written(n, bare);
            done.push_back(where + ": " + old[i] + " -> " + now[i]);
        }
        if (now != old) arrays.push_back({at, now});
    };
    GroupTable t;
    if (name == "SideStory.bin" && find_any_table(b, kTableSideStory, &t)) {
        for (const uint64_t r : t.records()) {
            const std::string key = key_of(r);
            for (const uint32_t o : fields(t, kFieldSideItems))
                redraw(r + o, key, [&](size_t i) { return "gift|side|" + key + "|" + std::to_string(i); }, nullptr, -1);
        }
    } else if (name == "Reward.bin") {
        if (find_any_table(b, kTableNotice, &t)) {
            const std::vector<uint32_t> ft = fields(t, kFieldTargets);
            for (const uint64_t r : t.records()) {
                const std::string key = key_of(r);
                const std::vector<std::string> targets = ft.empty() ? std::vector<std::string>() : str_array(b, r + ft[0]);
                auto who = [&]() -> std::string {
                    if (targets.size() != 1) return "";
                    const auto i = g_idents.find(targets[0]);
                    return i != g_idents.end() && g_receivers.count(i->second) ? i->second : "";
                };
                for (const uint32_t o : fields(t, kFieldRewardItems))
                    redraw(r + o, key, [&](size_t i) { return "gift|notice|" + key + "|" + std::to_string(i); }, who, -1);
            }
        }
        if (find_any_table(b, kTableRenown, &t)) {
            const std::vector<uint64_t> recs = t.records();
            for (size_t n = 0; n < recs.size(); ++n)
                for (const uint32_t o : fields(t, kFieldRewardItems))
                    redraw(recs[n] + o, "renown " + std::to_string(n + 1),
                           [&](size_t i) { return "gift|renown|" + std::to_string(n) + "|" + std::to_string(i); }, nullptr, -1);
        }
    } else if (name == "Facility.bin") {
        if (find_any_table(b, kTableLesson, &t)) {
            for (const uint64_t r : t.records()) {
                const std::string key = key_of(r);
                for (const uint32_t o : fields(t, kFieldRewardItems)) {
                    const char* text = b.string(r + o);
                    bool bare = false;
                    if (!text) continue;
                    const std::string k = full_key(text, &bare);
                    if (pool_kind(k) == 255) continue;
                    const std::string now = as_written(draw_gift("gift|lesson|" + key, k, nullptr), bare);
                    singles.push_back({r + o, now});
                    done.push_back(key + ": " + text + " -> " + now);
                }
            }
        }
        if (find_any_table(b, kTableTemple, &t)) {
            for (const uint64_t r : t.records()) {
                const std::string key = key_of(r);
                const std::vector<uint32_t> fs = fields(t, kFieldTempleItems);
                for (size_t k = 0; k < fs.size(); ++k)
                    redraw(r + fs[k], key,
                           [&](size_t i) { return "gift|temple|" + key + "|" + std::to_string(k) + "|" + std::to_string(i); }, nullptr, -1);
            }
        }
    } else if (name == "Growth.bin" && find_any_table(b, kTableSupply, &t)) {
        uint32_t fk = 0;
        if (find_field(b, t, kFieldSupplyKind, 1, &fk))
            for (const uint64_t r : t.records()) {
                const std::string key = key_of(r);
                for (const uint32_t o : fields(t, kFieldSupplyItems))
                    redraw(r + o, key, [&](size_t i) { return "gift|supply|" + key + "|" + std::to_string(i); }, nullptr, b.u8(r + fk));
            }
    }
    std::vector<uint8_t> out = d;
    if (!arrays.empty() || !singles.empty()) {
        Grow e(d.data(), d.size());
        for (const auto& [at, now] : singles) e.set_ptr(at, now);
        write_arrays(e, b.data_size(), arrays);
        out = e.build();
    }
    std::string list;
    for (size_t i = 0; i < done.size(); ++i) list += (i ? ", " : "") + done[i];
    NXLOG_I(kTag, "randomizer: %s: gifts: %zu drawn again%s (fnv1a64 %016" PRIx64 ")", name.c_str(), done.size(),
            done.empty() ? "" : (" (" + list + ")").c_str(), fnv1a64(out));
    if (out != d) file->replace(file, out.data(), out.size());
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
