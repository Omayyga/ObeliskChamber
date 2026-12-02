// SPDX-License-Identifier: GPL-3.0-or-later
// Items ([fefw] randomize_chests): the item pool (Item.bin read) and the dungeon chests (HubDispos/*.bin). randomizer/items.py ItemPool,
// apply_chests() etc. in Python, which says what the pool holds and why.
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

// The pool (randomizer/items.py): Item.bin's weapons (種類 0-4, base forms: no ＋N copy) and other items (種類 13, and 14 but for the
// 用途 kNotPoolUses), leaving out the kNotPoolKinds, every item with a kNotPoolFlags bit, a map's or story's own variant (an ID with one
// of kVariantMarks after its IID_) and the mount charms (the items of an Item.bin 抽選 group named <mount>_友好LV_<n>).
constexpr const char* kTableDraw = "\xe6\x8a\xbd\xe9\x81\xb8";                                                  // 抽選
constexpr const char* kTableObject = "\xe3\x82\xaa\xe3\x83\x96\xe3\x82\xb8\xe3\x82\xa7\xe3\x82\xaf\xe3\x83\x88";   // オブジェクト
constexpr const char* kFieldKind = "\xe7\xa8\xae\xe9\xa1\x9e";                                                  // 種類
constexpr const char* kFieldUse = "\xe7\x94\xa8\xe9\x80\x94";                                                   // 用途
constexpr const char* kFieldFlags = "\xe3\x83\x95\xe3\x83\xa9\xe3\x82\xb0";                                     // フラグ
constexpr const char* kFieldType = "\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\x97";                                      // タイプ
constexpr const char* kFieldArgs = "\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\x97\xe5\xbc\x95\xe6\x95\xb0";              // タイプ引数
constexpr uint8_t kWeaponKinds = 5;
constexpr uint8_t kNotPoolKinds[] = {5, 6, 7, 15};
constexpr uint8_t kOtherKinds[] = {13, 14};
constexpr uint8_t kConsumableKind = 14;
constexpr uint8_t kNotPoolUses[] = {12, 13, 17, 18, 19, 20, 21, 22, 23, 24, 25};
constexpr uint32_t kNotPoolFlags = 0x1 | 0x4 | 0x10 | 0x100 | 0x2000;
constexpr uint32_t kKeyFlags = 0x31;   // a key item: a chest holding one stays as it is
const char* const kVariantMarks[] = {"_", "\xef\xbc\x88", "["};                                              // _ （ [
constexpr const char* kUpgradeMark = "\xef\xbc\x8b";                                                         // ＋
constexpr const char* kMountDrawMark = "_\xe5\x8f\x8b\xe5\xa5\xbdLV_";                                       // _友好LV_
constexpr uint8_t kChestType = 1;
constexpr uint64_t kChestSalt = 0x434845535453ull;                                                           // "CHESTS"

namespace {
struct ItemPool {
    std::vector<std::string> weapons, others;
    std::unordered_map<std::string, uint32_t> flags;
    bool known = false;
    bool is_key(const std::string& key) const {
        const auto it = flags.find(key);
        return it != flags.end() && (it->second & kKeyFlags) == kKeyFlags;
    }
    // A weapon or another item, half and half, then one of them
    const std::string& draw(uint64_t& s) const {
        const std::vector<std::string>& group = splitmix64(s) % 2 == 0 ? weapons : others;
        return group[splitmix64(s) % group.size()];
    }
};
// Read from Item.bin as it loads (edit_item_pool), before the HubDispos files (a late edit) are edited
ItemPool g_pool;

template <typename T, size_t N>
bool in(const T (&list)[N], T v) {
    return std::find(std::begin(list), std::end(list), v) != std::end(list);
}
}  // namespace

// randomizer/items.py ItemPool
void edit_item_pool(const NxModFile* file, void*) {
    Bin b;
    Table t;
    uint32_t f_kind = 0, f_use = 0, f_flags = 0;
    if (!b.open(file->data, file->size) || !find_table(b, kTableItem, &t) || !find_field(b, t, kFieldKind, 1, &f_kind) ||
        !find_field(b, t, kFieldUse, 1, &f_use) || !find_field(b, t, kFieldFlags, 4, &f_flags)) {
        NXLOG_W(kTag, "randomizer: %s: not the item table the randomizer knows: the chests are left as they are", file->path);
        return;
    }
    std::set<std::string> mounts;
    GroupTable d;
    uint32_t f_item = 0;
    if (find_any_table(b, kTableDraw, &d) && find_field(b, d, kTableItem, 16, &f_item))
        for (const GroupTable::Group& g : d.groups)
            if (g.has_child && g.name.find(kMountDrawMark) != std::string::npos)
                for (uint32_t i = 0; i < g.n; ++i)
                    if (const char* k = b.string(g.child + uint64_t(d.rec_size) * i + f_item)) mounts.insert(k);
    ItemPool p;
    for (uint32_t i = 0; i < t.count; ++i) {
        const char* k = b.string(t.rec(i) + 8);
        if (!k) continue;
        const std::string key = k;
        const uint8_t kind = b.u8(t.rec(i) + f_kind), use = b.u8(t.rec(i) + f_use);
        const uint32_t flags = b.u32(t.rec(i) + f_flags);
        p.flags[key] = flags;
        if (in(kNotPoolKinds, kind) || (flags & kNotPoolFlags) || mounts.count(key)) continue;
        const std::string tail = key.size() > 4 ? key.substr(4) : std::string();
        if (std::any_of(std::begin(kVariantMarks), std::end(kVariantMarks), [&](const char* m) { return tail.find(m) != std::string::npos; }))
            continue;
        if (kind < kWeaponKinds) {
            if (key.find(kUpgradeMark) == std::string::npos) p.weapons.push_back(key);
        } else if (in(kOtherKinds, kind) && !(kind == kConsumableKind && in(kNotPoolUses, use))) {
            p.others.push_back(key);
        }
    }
    p.known = !p.weapons.empty() && !p.others.empty();
    g_pool = std::move(p);
    NXLOG_I(kTag, "randomizer: chests: pool of %zu weapons and %zu other items", g_pool.weapons.size(), g_pool.others.size());
}

// randomizer/items.py apply_chests(): a HubDispos file (name: its file name) with its chests drawn again; each drawn chest's new items
// in `drawn`, how many kept in `kept`
std::vector<uint8_t> apply_chests(const std::vector<uint8_t>& d, uint64_t seed, const std::string& name,
                                  std::vector<std::vector<std::string>>* drawn, size_t* kept) {
    drawn->clear(), *kept = 0;
    Bin b;
    GroupTable t;
    uint32_t f_type = 0, f_args = 0;
    if (!b.open(d.data(), d.size()) || !find_any_table(b, kTableObject, &t) || !find_field(b, t, kFieldType, 1, &f_type) ||
        !find_field(b, t, kFieldArgs, 16, &f_args))
        return d;
    const std::vector<uint64_t> recs = t.records();
    std::unordered_map<uint64_t, size_t> users;
    for (const uint64_t r : recs)
        if (b.is_ptr(r + f_args + 8)) ++users[b.u64(r + f_args + 8)];
    std::optional<Grow> e;
    size_t n = 0;
    for (const uint64_t r : recs) {
        if (b.u8(r + f_type) != kChestType) continue;
        const uint32_t word = b.u32(r + f_args), count = word & 0xFFFF, es = word >> 16;
        const bool has_arr = b.is_ptr(r + f_args + 8);
        const uint64_t arr = has_arr ? b.u64(r + f_args + 8) : 0;
        std::vector<std::string> old;
        bool null_item = false;
        for (uint32_t i = 0; has_arr && i < count; ++i) {
            const char* s = b.string(arr + uint64_t(es) * i);
            if (!s) null_item = true;
            old.push_back(s ? s : "");
        }
        uint64_t s = seed ^ kChestSalt ^ fnv1a64_str("chest|" + name + "|" + std::to_string(n));
        ++n;
        if (old.empty() || null_item || std::any_of(old.begin(), old.end(), [](const std::string& k) { return g_pool.is_key(k); }) ||
            (has_arr && users[arr] > 1)) {
            ++*kept;
            continue;
        }
        std::vector<std::string> now;
        for (size_t i = 0; i < old.size(); ++i) now.push_back(g_pool.draw(s));
        if (!e) e.emplace(d.data(), d.size());
        for (size_t i = 0; i < now.size(); ++i) e->set_ptr(arr + uint64_t(es) * i, now[i]);
        drawn->push_back(now);
    }
    return e ? e->build() : d;
}

// A HubDispos file's chests (a late edit: after Item.bin, read by edit_item_pool); the CLI's chests_main()
void edit_chests(const NxModFile* file, void*) {
    std::string path = file->path ? file->path : "";
    if (!path.empty() && path[0] == '/') path.erase(0, 1);
    const size_t gd = path.find("GameData/");
    const std::string rel = gd == std::string::npos ? path : path.substr(gd + 9);
    if (!g_pool.known) {
        NXLOG_W(kTag, "randomizer: %s: no item pool (Item.bin not read): its chests are left as they are", rel.c_str());
        return;
    }
    const std::vector<uint8_t> d(file->data, file->data + file->size);
    std::vector<std::vector<std::string>> drawn;
    size_t kept = 0;
    const std::vector<uint8_t> out = apply_chests(d, g_set.seed, rel.substr(rel.rfind('/') + 1), &drawn, &kept);
    if (drawn.empty() && !kept) return;
    std::string items;
    for (const auto& chest : drawn) {
        if (!items.empty()) items += ", ";
        for (size_t i = 0; i < chest.size(); ++i) items += (i ? " + " : "") + chest[i];
    }
    NXLOG_I(kTag, "randomizer: %s: %zu chests drawn again%s%s (fnv1a64 %016" PRIx64 ")", rel.c_str(), drawn.size(),
            drawn.empty() ? "" : (" (" + items + ")").c_str(), kept ? (", " + std::to_string(kept) + " with a key item kept").c_str() : "",
            fnv1a64(out));
    if (!drawn.empty()) file->replace(file, out.data(), out.size());
}
// "/gamedata/hubdispos/<file>.bin"
bool match_hub_dispos(const std::string& key) {
    const std::string head = "/gamedata/hubdispos/";
    return key.rfind(head, 0) == 0 && ends_with_str(key, ".bin") && key.find('/', head.size()) == std::string::npos;
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
