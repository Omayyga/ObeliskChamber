// >> items ([fefw] randomize_chests, randomize_shops, randomize_boxdrops, randomize_townitems): the item pool and what draws from it <<
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

// >> the pools, from Item.bin: weapons (base forms), other items, materials <<
// >> left out: the kinds, uses and flags below, a map's or story's own variant, the mount charms <<
constexpr const char* kTableObject = "\xe3\x82\xaa\xe3\x83\x96\xe3\x82\xb8\xe3\x82\xa7\xe3\x82\xaf\xe3\x83\x88";   // オブジェクト [object]
constexpr const char* kFieldPrice = "\xe5\x80\xa4\xe6\xae\xb5";   // 値段 [price]
constexpr const char* kFieldValue = "\xe4\xbe\xa1\xe5\x80\xa4";   // 価値 [value]
constexpr const char* kFieldMight = "\xe5\xa8\x81\xe5\x8a\x9b";   // 威力 [might]

// >> an item's rank need: 剣 [Swords] 槍 [Spears] 斧 [Axes] 弓 [Bows] 格闘 [Fists] 黒魔 [Black Magic] 白魔 [White Magic] 特殊 [Special] <<
const char* const kRankFields[] = {"\xe5\x89\xa3", "\xe6\xa7\x8d", "\xe6\x96\xa7", "\xe5\xbc\x93", "\xe6\xa0\xbc\xe9\x97\x98",
                                   "\xe9\xbb\x92\xe9\xad\x94", "\xe7\x99\xbd\xe9\xad\x94", "\xe7\x89\xb9\xe6\xae\x8a"};
constexpr const char* kFieldType = "\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\x97";   // タイプ [type]
constexpr const char* kFieldArgs = "\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\x97\xe5\xbc\x95\xe6\x95\xb0";   // タイプ引数 [type arguments]

constexpr uint8_t kNotPoolKinds[] = {5, 6, 7, 15};   // black and white spells, monster and skill attacks, none
constexpr uint8_t kOtherKinds[] = {13, 14};   // equipment, consumables
constexpr uint8_t kConsumableKind = 14;
constexpr uint8_t kNotPoolUses[] = {12, 13, 17, 18, 19, 20, 21, 22, 23, 24, 25};
constexpr uint8_t kMaterialUses[] = {13, 19, 20};   // ores, cooked food and gifts, ingredients
constexpr uint8_t kLicenceUse = 14;

constexpr uint32_t kNotPoolFlags = 0x1 | 0x4 | 0x10 | 0x100 | 0x2000;   // internal (0x1, 0x10), cutscene prop, story copy, subquest item
constexpr uint32_t kKeyFlags = 0x31;   // a key item; a chest or shop row with one stays
const char* const kVariantMarks[] = {"_", "\xef\xbc\x88", "["};   // _ （ [
constexpr const char* kMountDrawMark = "_\xe5\x8f\x8b\xe5\xa5\xbdLV_";   // _友好LV_ [friendship level]
constexpr uint8_t kChestType = 1;
constexpr uint64_t kChestSalt = 0x434845535453ull;   // "CHESTS"

// >> the shops <<
constexpr const char* kTableShop = "\xe5\xba\x97";   // 店 [shop]
constexpr const char* kFieldConditions = "\xe8\xb2\xa9\xe5\xa3\xb2\xe6\x9d\xa1\xe4\xbb\xb6";   // 販売条件 [sale conditions]
constexpr const char* kFieldTrade = "\xe4\xba\xa4\xe6\x8f\x9b\xe5\xaf\xbe\xe8\xb1\xa1";   // 交換対象 [trade items]
constexpr const char* kFieldStock = "\xe5\x9c\xa8\xe5\xba\xab\xe6\x95\xb0";   // 在庫数 [stock]
constexpr const char* kWeaponShop = "_\xe6\xad\xa6\xe5\x99\xa8\xe5\xb1\x8b";   // _武器屋 [Armory]
constexpr const char* kItemShop = "_\xe9\x81\x93\xe5\x85\xb7\xe5\xb1\x8b";   // _道具屋 [Item Shop]
constexpr const char* kMarket = "_\xe5\xb8\x82\xe5\xa0\xb4";   // _市場 [Market]

const char* const kAnyShops[] = {
    "\xe5\xb8\x9d\xe9\x83\xbd\xe3\x83\x80\xe3\x82\xb0\xe3\x82\xb7\xe3\x82\xaa\xe3\x83\xb3_\xe3\x82\xa2\xe3\x83\xb3\xe3\x83\x8a\xe3\x81\xae"
    "\xe5\xba\x97"};   // 帝都ダグシオン_アンナの店 [Dagsion, Anna's shop]
constexpr const char* kTradeShop = "\xe3\x83\xb4\xe3\x82\xa1\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xab\xe5\x95\x86\xe4\xbc\x9a";   // ヴァンダル商会 [Vandahl Trading Company]

// >> "<town>商人": each row draws by its own vanilla item <<
constexpr const char* kMerchant = "\xe5\x95\x86\xe4\xba\xba";   // 商人 [Merchant]
constexpr const char* kPartMark = "\xe9\x83\xa8";   // 部 [part]
constexpr const char* kChapterMark = "\xe7\xab\xa0";   // 章 [chapter]
constexpr const char* kFromMark = "\xe4\xbb\xa5\xe9\x99\x8d";   // 以降 [onwards]

constexpr uint32_t kUnpriced = 100;   // this or less -> no real price
constexpr std::pair<uint8_t, uint32_t> kWeaponPrice[] = {{9, 15000}, {7, 10000}, {5, 6000}, {3, 4000}, {0, 2000}};   // rank need from, base price
constexpr uint32_t kMightPrice = 500, kPriceCap = 30000;
constexpr uint32_t kValuePrice[] = {1000, 1000, 3000, 6000, 10000, 20000};   // by 価値 [value] 0-5
constexpr uint8_t kStrongRank = 7;
constexpr uint32_t kStrongFlags = 0x2 | 0x400 | 0x4000;   // legendary, relic, a lord's own

// >> a lord's own weapon is bound to its lord, so the pool holds an unbound copy <<
constexpr uint32_t kLordFlag = 0x4000;
constexpr const char* kUnboundMark = "[\xe8\xa4\x87\xe8\xa3\xbd]";   // [複製] [copy]
constexpr const char* kFieldForge = "\xe9\x8c\xac\xe6\x88\x90\xe5\x85\x88";   // 錬成先 [forges into]
constexpr uint32_t kStrongPrice = 10000;
constexpr uint64_t kShopSalt = 0x53484F5053ull;   // "SHOPS"
constexpr size_t kShopsPerLine = 20;

// >> the breakable boxes <<
constexpr const char* kTableDungeon = "\xe5\x90\x84\xe3\x83\x80\xe3\x83\xb3\xe3\x82\xb8\xe3\x83\xa7\xe3\x83\xb3";   // 各ダンジョン [each dungeon]
constexpr const char* kFieldDropItems = kTableItem;   // アイテム [item]
constexpr const char* kFieldDropCounts = "\xe5\x87\xba\xe7\x8f\xbe\xe6\x95\xb0";   // 出現数 [count]
constexpr const char* kFieldDropChances = "\xe7\xa2\xba\xe7\x8e\x87";   // 確率 [chance]
constexpr size_t kBoxSets = 2;   // the first two sets; the others are the crystals'

constexpr const char* kNoDrop = "Null";
constexpr const char* kTestDungeon = "Dng_Test";
constexpr int kBoxExtras[] = {1, 2};
constexpr int kBoxExtraChance = 1;   // per cent
constexpr uint64_t kBoxSalt = 0x424F584553ull;   // "BOXES"
constexpr uint8_t kBoxType = 2;   // a breakable; its fixed contents are in タイプ引数

// >> Dagsion's armory keeps its bronze weapons <<
constexpr const char* kBasicShop =
    "\xe5\xb8\x9d\xe9\x83\xbd\xe3\x83\x80\xe3\x82\xb0\xe3\x82\xb7\xe3\x82\xaa\xe3\x83\xb3_\xe6\xad\xa6\xe5\x99\xa8\xe5\xb1\x8b";   // 帝都ダグシオン_武器屋 [Dagsion, Armory]
constexpr const char* kBasicMark = "\xe9\x9d\x92\xe9\x8a\x85";   // 青銅 [bronze]

// >> the weighted draw, per mille: weapons, equipment, consumables, materials, valuables, class items <<
constexpr uint32_t kWeights[] = {300, 200, 200, 185, 85, 30};
constexpr uint32_t kChestWeights[] = {415, 277, 278, 0, 0, 30};   // no materials, no valuables
constexpr size_t kCategories = std::size(kWeights);
constexpr uint8_t kEquipmentKind = 13;
constexpr uint8_t kValuableUses[] = {12, 17, 22};   // the Chest Key, crates, sell-for-gold items
constexpr const char* kUselessMark = "\xe3\x81\xae\xe3\x83\x95\xe3\x83\xb3";   // のフン [manure]
constexpr uint32_t kClassOutFlags = 0x4 | 0x100 | 0x2000;   // cutscene prop, story copy, subquest item
constexpr uint64_t kAnnaClass = 30;   // per mille of Anna's rows; class items are in no other shop

namespace {
struct ItemInfo {
    uint8_t kind = 255, use = 0, value = 0, might = 0, rank = 0;
    uint32_t flags = 0, price = 0;
};

struct ItemPool {
    std::vector<std::string> weapons, others, materials, valuables, classes;
    std::vector<std::vector<std::string>> material_groups;   // by 用途 [use], in kMaterialUses order
    // >> the weighted draw's six, each in non-empty sub-groups <<
    std::vector<std::vector<std::string>> categories[kCategories];
    std::unordered_set<std::string> material_set, other_set;
    std::unordered_map<std::string, ItemInfo> info;
    std::unordered_map<std::string, std::map<int, std::string>> copies;   // level -> forged copy
    bool known = false;

    const ItemInfo* get(const std::string& key) const {
        const auto it = info.find(key);
        return it == info.end() ? nullptr : &it->second;
    }
    bool is_key(const std::string& key) const {
        const ItemInfo* i = get(key);
        return i && (i->flags & kKeyFlags) == kKeyFlags;
    }
    bool is_weapon(const std::string& key) const {
        const ItemInfo* i = get(key);
        return i && i->kind < kWeaponKinds;
    }

    // >> half weapons, half others <<
    const std::string& draw(uint64_t& s) const {
        const std::vector<std::string>& group = splitmix64(s) % 2 == 0 ? weapons : others;
        return group[splitmix64(s) % group.size()];
    }

    // >> a category by its weight, one of its sub-groups, one of its items <<
    const std::string& weighted(uint64_t& s, const uint32_t (&weights)[kCategories] = kWeights) const {
        uint64_t total = 0;
        for (size_t i = 0; i < kCategories; ++i)
            if (weights[i] && !categories[i].empty()) total += weights[i];
        uint64_t n = splitmix64(s) % total;
        size_t c = 0;
        for (size_t i = 0; i < kCategories; ++i) {
            if (!weights[i] || categories[i].empty()) continue;
            c = i;
            if (n < weights[i]) break;
            n -= weights[i];
        }
        const std::vector<std::string>& group = categories[c][splitmix64(s) % categories[c].size()];
        return group[splitmix64(s) % group.size()];
    }

    const std::string& chest_draw(uint64_t& s) const { return weighted(s, kChestWeights); }
    const std::string& pick(uint64_t& s, const std::vector<std::string>& group) const { return group[splitmix64(s) % group.size()]; }
    // >> a material group first; even draws were mostly gifts <<
    const std::string& box_material(uint64_t& s) const {
        const std::vector<std::string>& g = material_groups[splitmix64(s) % material_groups.size()];
        return pick(s, g);
    }

    // >> a pool weapon's copy for the story stage; anything else as it is <<
    std::string upgraded(uint64_t& s, const std::string& key, uint8_t stage) const {
        const auto c = copies.find(key);
        if (c == copies.end()) return key;
        const int level = upgrade_level(s, stage);
        if (level >= 4) {
            std::vector<std::string> high;
            for (const auto& [n, k] : c->second)
                if (n >= 4) high.push_back(k);
            if (!high.empty()) return high[static_cast<size_t>(splitmix64(s) % high.size())];
        }
        std::string best = key;
        for (const auto& [n, k] : c->second)
            if (n <= level) best = k;
        return best;
    }

    // >> 0 -> it has a price of its own <<
    uint32_t shop_price(const std::string& key) const {
        const ItemInfo* i = get(key);
        if (i && i->price > kUnpriced) return 0;
        if (i && i->kind < kWeaponKinds) {
            uint32_t base = 0;
            for (const auto& [r, p] : kWeaponPrice)
                if (i->rank >= r) {
                    base = p;
                    break;
                }
            return std::min(kPriceCap, base + kMightPrice * i->might);
        }
        const uint8_t v = i ? i->value : 0;
        return v < std::size(kValuePrice) ? kValuePrice[v] : kValuePrice[0];
    }

    bool strong(const std::string& key) const {
        const ItemInfo* i = get(key);
        if (!i) return false;
        const uint32_t own = shop_price(key);
        const uint32_t price = own ? own : i->price;
        if (i->kind < kWeaponKinds && (i->rank >= kStrongRank || (i->flags & kStrongFlags) || i->price <= kUnpriced)) return true;
        return price >= kStrongPrice;
    }
};

// >> read as Item.bin loads, before the files that draw from it <<
ItemPool g_pool;

// >> IID_アウロラの星槍＋３ [Star Spear +3] -> IID_アウロラの星槍[複製]＋３ <<
std::string unbound_key(const std::string& key) {
    const std::string plain = split_level(key).first;
    return plain + kUnboundMark + key.substr(plain.size());
}

template <typename T, size_t N>
bool in(const T (&list)[N], T v) {
    return std::find(std::begin(list), std::end(list), v) != std::end(list);
}

// >> ASCII digits, or -1 <<
int number(const std::string& t) {
    if (t.empty() || t.size() > 6 || !std::all_of(t.begin(), t.end(), [](char c) { return c >= '0' && c <= '9'; })) return -1;
    return std::atoi(t.c_str());
}
}  // namespace

// >> fills the pool; edits nothing <<
void edit_item_pool(const NxModFile* file, void*) {
    Bin b;
    Table t;
    uint32_t f_kind = 0, f_use = 0, f_flags = 0, f_price = 0, f_value = 0, f_might = 0, f_rank[std::size(kRankFields)] = {};
    bool ok = b.open(file->data, file->size) && find_table(b, kTableItem, &t) && find_field(b, t, kFieldItemKind, 1, &f_kind) &&
              find_field(b, t, kFieldUse, 1, &f_use) && find_field(b, t, kFieldFlags, 4, &f_flags) &&
              find_field(b, t, kFieldPrice, 4, &f_price) && find_field(b, t, kFieldValue, 1, &f_value) &&
              find_field(b, t, kFieldMight, 1, &f_might);
    for (size_t i = 0; ok && i < std::size(kRankFields); ++i) ok = find_field(b, t, kRankFields[i], 1, &f_rank[i]);
    if (!ok) {
        NXLOG_W(kTag, "randomizer: %s: not the item table the randomizer knows: chests, shops and box drops are left as they are", file->path);
        return;
    }

    // >> the mount charms stay out <<
    std::set<std::string> mounts;
    GroupTable d;
    uint32_t f_item = 0;
    if (find_any_table(b, kTableDraw, &d) && find_field(b, d, kTableItem, 16, &f_item))
        for (const GroupTable::Group& g : d.groups)
            if (g.has_child && g.name.find(kMountDrawMark) != std::string::npos)
                for (uint32_t i = 0; i < g.n; ++i)
                    if (const char* k = b.string(g.child + uint64_t(d.rec_size) * i + f_item)) mounts.insert(k);

    ItemPool p;
    std::vector<std::string> forged;
    for (uint32_t i = 0; i < t.count; ++i) {
        const uint64_t r = t.rec(i);
        const char* k = b.string(r + 8);
        if (!k) continue;
        const std::string key = k;
        ItemInfo x;
        x.kind = b.u8(r + f_kind), x.use = b.u8(r + f_use), x.flags = b.u32(r + f_flags), x.price = b.u32(r + f_price);
        x.value = b.u8(r + f_value), x.might = b.u8(r + f_might);
        for (const uint32_t o : f_rank) x.rank = std::max(x.rank, b.u8(r + o));
        p.info[key] = x;

        const std::string tail = key.size() > 4 ? key.substr(4) : std::string();
        const bool variant =
            std::any_of(std::begin(kVariantMarks), std::end(kVariantMarks), [&](const char* m) { return tail.find(m) != std::string::npos; });

        // >> class items; the licences, with no flag, go to the others <<
        if (x.kind == kConsumableKind && x.use == kLicenceUse && (x.flags & kNotPoolFlags) && !(x.flags & kClassOutFlags) && !variant &&
            !mounts.count(key))
            p.classes.push_back(key);

        if (in(kNotPoolKinds, x.kind) || (x.flags & kNotPoolFlags) || mounts.count(key) || variant) continue;
        if (x.kind < kWeaponKinds) {
            (key.find(kUpgradeMark) == std::string::npos ? p.weapons : forged).push_back(key);
        } else if (x.kind == kConsumableKind && in(kMaterialUses, x.use)) {
            p.materials.push_back(key);
        } else if (x.kind == kConsumableKind && in(kValuableUses, x.use)) {
            if (key.find(kUselessMark) == std::string::npos) p.valuables.push_back(key);
        } else if (in(kOtherKinds, x.kind) && !(x.kind == kConsumableKind && in(kNotPoolUses, x.use))) {
            p.others.push_back(key);
        }
    }

    for (const uint8_t u : kMaterialUses) {
        std::vector<std::string> g;
        for (const std::string& k : p.materials)
            if (p.info[k].use == u) g.push_back(k);
        if (!g.empty()) p.material_groups.push_back(std::move(g));
    }

    // >> each pool weapon's forged copies <<
    for (const std::string& w : p.weapons) p.copies[w];
    for (const std::string& c : forged) {
        const auto [plain, level] = split_level(c);
        const auto base = p.copies.find(plain);
        if (plain != c && base != p.copies.end()) base->second[level] = c;
    }

    // >> the unbound copies take the lords' own weapons' places <<
    std::unordered_map<std::string, std::string> unbound;
    for (const auto& [k, x] : p.info)
        if (x.flags & kLordFlag) unbound[k] = unbound_key(k);
    for (const auto& [k, c] : unbound) {
        ItemInfo x = p.info.at(k);
        x.flags &= ~kLordFlag;
        p.info[c] = x;
    }

    auto swap_key = [&](const std::string& k) {
        const auto it = unbound.find(k);
        return it == unbound.end() ? k : it->second;
    };
    for (std::string& w : p.weapons) w = swap_key(w);
    std::unordered_map<std::string, std::map<int, std::string>> copies;
    for (const auto& [k, m] : p.copies) {
        std::map<int, std::string>& to = copies[swap_key(k)];
        for (const auto& [n, x] : m) to[n] = swap_key(x);
    }
    p.copies = std::move(copies);

    // >> the weighted draw's categories, in file order <<
    auto by_values = [&](const std::vector<std::string>& keys, bool by_kind, const std::vector<uint8_t>& values) {
        std::vector<std::vector<std::string>> out;
        for (const uint8_t v : values) {
            std::vector<std::string> g;
            for (const std::string& k : keys)
                if ((by_kind ? p.info.at(k).kind : p.info.at(k).use) == v) g.push_back(k);
            if (!g.empty()) out.push_back(std::move(g));
        }
        return out;
    };
    auto uses_of = [&](const std::vector<std::string>& keys) {
        std::set<uint8_t> u;
        for (const std::string& k : keys) u.insert(p.info.at(k).use);
        return std::vector<uint8_t>(u.begin(), u.end());
    };

    std::vector<std::string> equipment, consumables;
    for (const std::string& k : p.others) (p.info.at(k).kind == kEquipmentKind ? equipment : consumables).push_back(k);
    std::vector<uint8_t> kinds;
    for (uint8_t k = 0; k < kWeaponKinds; ++k) kinds.push_back(k);

    p.categories[0] = by_values(p.weapons, true, kinds);
    p.categories[1] = by_values(equipment, false, uses_of(equipment));
    p.categories[2] = by_values(consumables, false, uses_of(consumables));
    p.categories[3] = p.material_groups;
    p.categories[4] = by_values(p.valuables, false, std::vector<uint8_t>(std::begin(kValuableUses), std::end(kValuableUses)));
    if (!p.classes.empty()) p.categories[5] = {p.classes};

    p.material_set.insert(p.materials.begin(), p.materials.end());
    p.other_set.insert(p.others.begin(), p.others.end());
    p.known = !p.weapons.empty() && !p.others.empty() && !p.materials.empty();
    g_pool = std::move(p);
    NXLOG_I(kTag, "randomizer: items: pool of %zu weapons, %zu other items, %zu materials, %zu valuables and %zu class items",
            g_pool.weapons.size(), g_pool.others.size(), g_pool.materials.size(), g_pool.valuables.size(), g_pool.classes.size());
}

// >> the dungeon chests: each is drawn anew; one with a key item, or a list it shares, stays <<
std::vector<uint8_t> apply_chests(const std::vector<uint8_t>& d, uint64_t seed, const std::string& name,
                                  std::vector<std::vector<std::string>>* drawn, size_t* kept) {
    drawn->clear(), *kept = 0;
    Bin b;
    GroupTable t;
    uint32_t f_type = 0, f_args = 0;
    if (!b.open(d.data(), d.size()) || !find_any_table(b, kTableObject, &t)) return d;   // some have no objects
    if (!find_field(b, t, kFieldType, 1, &f_type) || !find_field(b, t, kFieldArgs, 16, &f_args)) {
        NXLOG_W(kTag, "randomizer: %s: not the object table the randomizer knows: its chests are left as they are", name.c_str());
        return d;
    }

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
        for (size_t i = 0; i < old.size(); ++i) now.push_back(g_pool.chest_draw(s));
        if (!e) e.emplace(d.data(), d.size());
        for (size_t i = 0; i < now.size(); ++i) e->set_ptr(arr + uint64_t(es) * i, now[i]);
        drawn->push_back(now);
    }
    return e ? e->build() : d;
}

// >> late: after Item.bin <<
void edit_chests(const NxModFile* file, void*) {
    const std::string rel = rel_path(file);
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

// >> fixed boxes: タイプ引数 holds an item and a count; the item becomes a material, in a list of its own (they are often shared) <<
void edit_fixed_boxes(const NxModFile* file, void*) {
    const std::string rel = rel_path(file);
    if (!g_pool.known) {
        NXLOG_W(kTag, "randomizer: %s: no item pool (Item.bin not read): its fixed boxes are left as they are", rel.c_str());
        return;
    }
    const std::string name = rel.substr(rel.rfind('/') + 1);
    const std::vector<uint8_t> d(file->data, file->data + file->size);
    Bin b;
    GroupTable t;
    uint32_t f_type = 0, f_args = 0;
    if (!b.open(d.data(), d.size()) || !find_any_table(b, kTableObject, &t)) return;   // some have no objects
    if (!find_field(b, t, kFieldType, 1, &f_type) || !find_field(b, t, kFieldArgs, 16, &f_args)) {
        NXLOG_W(kTag, "randomizer: %s: not the object table the randomizer knows: its fixed boxes are left as they are", rel.c_str());
        return;
    }

    std::vector<std::pair<uint64_t, std::vector<std::string>>> boxes;
    size_t n = 0;
    for (const uint64_t r : t.records()) {
        if (b.u8(r + f_type) != kBoxType || !b.is_ptr(r + f_args + 8)) continue;
        const uint32_t word = b.u32(r + f_args);
        if (!(word & 0xFFFF) || (word >> 16) != 8) continue;
        const uint64_t arr = b.u64(r + f_args + 8);
        std::vector<std::string> args;
        bool null_arg = false;
        for (uint32_t i = 0; i < (word & 0xFFFF); ++i) {
            const char* a = b.string(arr + 8ull * i);
            if (!a) null_arg = true;
            args.push_back(a ? a : "");
        }
        if (null_arg || !g_pool.get(args[0])) continue;

        uint64_t s = g_set.seed ^ kBoxSalt ^ fnv1a64_str("box|" + name + "|" + std::to_string(n));
        ++n;
        if (g_pool.is_key(args[0])) continue;
        args[0] = g_pool.box_material(s);
        boxes.push_back({r, args});
    }

    if (boxes.empty()) return;
    Grow e(d.data(), d.size());
    uint64_t end = b.data_size(), size = 0;
    for (const auto& [r, args] : boxes) size += 8ull * args.size();
    e.insert(end, std::vector<uint8_t>(static_cast<size_t>(size), 0));
    std::string items;
    for (const auto& [r, args] : boxes) {
        e.set_u32(r + f_args, static_cast<uint32_t>(args.size()) | 8u << 16);
        e.set_ptr(r + f_args + 8, end);
        for (size_t i = 0; i < args.size(); ++i) e.set_ptr(end + 8ull * i, args[i]);
        end += 8ull * args.size();
        items += (items.empty() ? "" : ", ") + args[0] + " x" + (args.size() > 1 ? args[1] : std::string("1"));
    }

    const std::vector<uint8_t> out = e.build();
    NXLOG_I(kTag, "randomizer: %s: %zu fixed boxes drawn again (%s) (fnv1a64 %016" PRIx64 ")", rel.c_str(), boxes.size(), items.c_str(),
            fnv1a64(out));
    file->replace(file, out.data(), out.size());
}

// >> /gamedata/hubdispos/<file>.bin <<
bool match_hub_dispos(const std::string& key) {
    const std::string head = "/gamedata/hubdispos/";
    return key.rfind(head, 0) == 0 && key.ends_with(".bin") && key.find('/', head.size()) == std::string::npos;
}

// >> the shops <<
namespace {
enum class ShopKind { None, Weapon, Other, Material, Any, Trade, Merchant };
// >> what a shop's rows draw, by its name <<
ShopKind shop_kind(const std::string& name) {
    if (name.rfind(kTradeShop, 0) == 0) return ShopKind::Trade;
    if (name.ends_with(kMerchant)) return ShopKind::Merchant;
    if (std::any_of(std::begin(kAnyShops), std::end(kAnyShops), [&](const char* s) { return name == s; })) return ShopKind::Any;
    if (name.ends_with(kWeaponShop)) return ShopKind::Weapon;
    if (name.ends_with(kItemShop)) return ShopKind::Other;
    if (name.ends_with(kMarket)) return ShopKind::Material;
    return ShopKind::None;
}

// >> a merchant's row draws by its vanilla item; None -> it stays (the crates) <<
ShopKind merchant_kind(const std::string& key) {
    if (g_pool.is_weapon(key)) return ShopKind::Weapon;
    if (g_pool.other_set.count(key)) return ShopKind::Other;
    if (g_pool.material_set.count(key)) return ShopKind::Material;
    return ShopKind::None;
}

// >> a row's story stage, from its N部 [part N] and N章 [chapter N] conditions; none -> Part 1 Ch. 1 <<
uint8_t row_stage(const std::vector<std::string>& conditions) {
    int part = -1, chapter = -1;
    for (const std::string& c : conditions) {
        if (!c.empty() && c[0] == '!') continue;
        if (c.ends_with(kPartMark) && number(c.substr(0, c.size() - std::strlen(kPartMark))) >= 0)
            part = number(c.substr(0, c.size() - std::strlen(kPartMark)));
        const std::string n = c.ends_with(kFromMark) ? c.substr(0, c.size() - std::strlen(kFromMark)) : c;
        if (n.ends_with(kChapterMark) && number(n.substr(0, n.size() - std::strlen(kChapterMark))) >= 0)
            chapter = number(n.substr(0, n.size() - std::strlen(kChapterMark)));
    }
    return stage_of(part < 0 ? 1 : part, chapter < 0 ? 1 : chapter);
}
}  // namespace

// >> after the spells' edit of Item.bin <<
void edit_shops(const NxModFile* file, void*) {
    if (!g_pool.known) {
        NXLOG_W(kTag, "randomizer: Item.bin: no item pool: the shops are left as they are");
        return;
    }
    const std::vector<uint8_t> d(file->data, file->data + file->size);
    Bin b;
    GroupTable t;
    uint32_t f_item = 0, f_cond = 0, f_trade = 0, f_price = 0, f_stock = 0;
    if (!b.open(d.data(), d.size()) || !find_any_table(b, kTableShop, &t) || t.depth != 2 || !find_field(b, t, kTableItem, 16, &f_item) ||
        !find_field(b, t, kFieldConditions, 16, &f_cond) || !find_field(b, t, kFieldTrade, 16, &f_trade) ||
        !find_field(b, t, kFieldPrice, 2, &f_price) || !find_field(b, t, kFieldStock, 1, &f_stock)) {
        NXLOG_W(kTag, "randomizer: Item.bin: no shop table the randomizer knows: the shops are left as they are");
        return;
    }

    const uint64_t seed = g_set.seed;
    Grow e(d.data(), d.size());
    size_t rows = 0, kept = 0, limited = 0, priced = 0, trades = 0;
    std::vector<std::pair<uint64_t, std::vector<std::string>>> arrays;
    std::vector<std::pair<std::string, std::vector<std::string>>> shops;

    for (const GroupTable::Group& g : t.groups) {
        const ShopKind kind = shop_kind(g.name);
        if (kind == ShopKind::None || !g.has_child) continue;
        std::vector<std::string> drawn;
        for (uint32_t n = 0; n < g.n; ++n) {
            const uint64_t r = g.child + uint64_t(t.rec_size) * n;
            const char* o = b.string(r + f_item);
            uint64_t s = seed ^ kShopSalt ^ fnv1a64_str("shop|" + g.name + "|" + std::to_string(n));
            const ItemInfo* oi = o ? g_pool.get(o) : nullptr;
            if (!oi || g_pool.is_key(o) || (oi->kind == kConsumableKind && oi->use == kLicenceUse) ||
                (g.name == kBasicShop && std::strstr(o, kBasicMark) && oi->kind < kWeaponKinds) ||
                (kind == ShopKind::Merchant && merchant_kind(o) == ShopKind::None)) {
                ++kept;
                continue;
            }

            const uint8_t stage = row_stage(str_array(b, r + f_cond));
            const ShopKind row_kind = kind == ShopKind::Merchant ? merchant_kind(o) : kind;
            std::string now;
            switch (row_kind) {
                case ShopKind::Weapon: now = g_pool.pick(s, g_pool.weapons); break;
                case ShopKind::Other: now = g_pool.pick(s, g_pool.others); break;
                case ShopKind::Material: now = g_pool.pick(s, g_pool.materials); break;
                case ShopKind::Any:   // Anna's: a class item now and then
                    if (!g_pool.classes.empty() && splitmix64(s) % 1000 < kAnnaClass) now = g_pool.pick(s, g_pool.classes);
                    else now = g_pool.draw(s);
                    break;
                default: now = g_pool.draw(s); break;
            }

            now = g_pool.upgraded(s, now, stage);
            e.set_ptr(r + f_item, now);
            const uint32_t price = g_pool.shop_price(now);
            e.data()[r + f_price] = uint8_t(price & 0xFF), e.data()[r + f_price + 1] = uint8_t(price >> 8);
            priced += price != 0;
            if (b.u8(r + f_stock) == 0 && g_pool.strong(now)) {
                e.data()[r + f_stock] = 1;
                ++limited;
            }

            if (kind == ShopKind::Trade && b.is_ptr(r + f_trade + 8) && (b.u32(r + f_trade) & 0xFFFF)) {
                std::vector<std::string> mats;
                for (uint32_t i = 0; i < (b.u32(r + f_trade) & 0xFFFF); ++i) mats.push_back(g_pool.pick(s, g_pool.materials));
                arrays.push_back({r + f_trade, mats});
                ++trades;
            }

            ++rows;
            drawn.push_back(now);
        }
        if (!drawn.empty()) shops.push_back({g.name, drawn});
    }

    write_arrays(e, b.data_size(), arrays);
    const std::vector<uint8_t> out = e.build();
    for (const auto& [name, items] : shops)
        for (size_t i = 0; i < items.size(); i += kShopsPerLine) {
            std::string line;
            for (size_t j = i; j < std::min(items.size(), i + kShopsPerLine); ++j) line += (j > i ? ", " : "") + items[j];
            NXLOG_I(kTag, "randomizer: shops: %s: %s", name.c_str(), line.c_str());
        }

    NXLOG_I(kTag,
            "randomizer: Item.bin: shops: %zu rows drawn again, %zu kept (licences, key items, Dagsion's bronze weapons, merchants' crates), "
            "%zu stock limits, %zu prices set, %zu trades (fnv1a64 %016" PRIx64 ")",
            rows, kept, limited, priced, trades, fnv1a64(out));
    file->replace(file, out.data(), out.size());
}

// >> the breakable boxes' drops; late: after Item.bin <<
void edit_boxes(const NxModFile* file, void*) {
    if (!g_pool.known) {
        NXLOG_W(kTag, "randomizer: Dungeon.bin: no item pool (Item.bin not read): the box drops are left as they are");
        return;
    }
    const std::vector<uint8_t> d(file->data, file->data + file->size);
    Bin b;
    Table t;
    if (!b.open(d.data(), d.size()) || !find_table(b, kTableDungeon, &t)) {
        NXLOG_W(kTag, "randomizer: Dungeon.bin: no dungeon table the randomizer knows: the box drops are left as they are");
        return;
    }

    std::vector<uint32_t> fi, fn, fc;   // the sets' fields, in schema order
    for (uint32_t i = 0; i < t.nfields; ++i) {
        const uint64_t f = t.schema + 0x20ull * i;
        const char* name = b.string(f);
        if (!name || b.u32(f + 24) != 16) continue;
        const uint32_t off = b.u32(f + 28);
        if (std::strcmp(name, kFieldDropItems) == 0) fi.push_back(off);
        else if (std::strcmp(name, kFieldDropCounts) == 0) fn.push_back(off);
        else if (std::strcmp(name, kFieldDropChances) == 0) fc.push_back(off);
    }
    if (fi.size() < kBoxSets || fn.size() < kBoxSets || fc.size() < kBoxSets) {
        NXLOG_W(kTag, "randomizer: Dungeon.bin: no box drop sets: the box drops are left as they are");
        return;
    }

    struct Set {
        uint64_t rec;
        size_t k;
        std::vector<std::string> items;
        std::vector<int> counts, chances;
    };
    std::vector<Set> sets;
    std::vector<std::string> lines;

    for (uint32_t ri = 0; ri < t.count; ++ri) {
        const uint64_t r = t.rec(ri);
        const std::string key = b.string(r + 8) ? b.string(r + 8) : "";
        if (key.rfind(kTestDungeon, 0) == 0) continue;
        uint64_t s = g_set.seed ^ kBoxSalt ^ fnv1a64_str("boxes|" + key);
        std::vector<Set> mine;
        bool ok = true;

        for (size_t k = 0; k < kBoxSets; ++k) {
            Set x;
            x.rec = r, x.k = k;
            const uint32_t ni = b.u32(r + fi[k]) & 0xFFFF, nn = b.u32(r + fn[k]) & 0xFFFF, nc = b.u32(r + fc[k]) & 0xFFFF;
            const bool pi = b.is_ptr(r + fi[k] + 8), pn = b.is_ptr(r + fn[k] + 8), pc = b.is_ptr(r + fc[k] + 8);
            for (uint32_t i = 0; pi && i < ni; ++i) {
                const char* it = b.string(b.u64(r + fi[k] + 8) + 8ull * i);
                if (!it) ok = false;
                x.items.push_back(it ? it : "");
            }
            for (uint32_t i = 0; pn && i < nn; ++i) {
                const uint64_t at = b.u64(r + fn[k] + 8) + 2ull * i;
                x.counts.push_back(int16_t(b.u8(at) | b.u8(at + 1) << 8));
            }
            for (uint32_t i = 0; pc && i < nc; ++i) x.chances.push_back(int8_t(b.u8(b.u64(r + fc[k] + 8) + i)));
            if (x.items.empty() || x.counts.size() != x.items.size() || x.chances.size() != x.items.size()) ok = false;
            mine.push_back(std::move(x));
        }
        if (!ok) continue;

        std::vector<std::string> mats;
        for (Set& x : mine)
            for (std::string& it : x.items)
                if (it != kNoDrop) {
                    it = g_pool.box_material(s);
                    mats.push_back(it);
                }

        std::vector<std::string> extras;
        const int n_extras = kBoxExtras[splitmix64(s) % std::size(kBoxExtras)];
        for (int i = 0; i < n_extras; ++i) extras.push_back(g_pool.draw(s));

        // >> their chance comes from Null's, else from the likeliest item's <<
        for (Set& x : mine)
            for (const std::string& add : extras) {
                const auto null_at = std::find(x.items.begin(), x.items.end(), kNoDrop);
                size_t src = 0;
                if (null_at != x.items.end() && x.chances[size_t(null_at - x.items.begin())] >= kBoxExtraChance) {
                    src = size_t(null_at - x.items.begin());
                } else {
                    for (size_t i = 1; i < x.chances.size(); ++i)
                        if (x.chances[i] > x.chances[src]) src = i;
                }
                x.chances[src] -= kBoxExtraChance;
                x.items.push_back(add), x.counts.push_back(1), x.chances.push_back(kBoxExtraChance);
            }

        for (Set& x : mine) sets.push_back(std::move(x));
        std::string m, xs;
        for (size_t i = 0; i < mats.size(); ++i) m += (i ? ", " : "") + mats[i];
        for (size_t i = 0; i < extras.size(); ++i) xs += (i ? " + " : "") + extras[i];
        lines.push_back(key + ": materials " + (m.empty() ? "-" : m) + "; at " + std::to_string(kBoxExtraChance) + "%: " + xs);
    }

    if (sets.empty()) return;
    auto pad8 = [](uint64_t n) { return (n + 7) & ~uint64_t(7); };
    Grow e(d.data(), d.size());
    uint64_t end = b.data_size(), size = 0;
    for (const Set& x : sets) size += pad8(8 * x.items.size()) + pad8(2 * x.items.size()) + pad8(x.items.size());
    e.insert(end, std::vector<uint8_t>(static_cast<size_t>(size), 0));
    for (const Set& x : sets) {
        const uint32_t n = static_cast<uint32_t>(x.items.size());
        e.set_u32(x.rec + fi[x.k], n | 8u << 16);
        e.set_ptr(x.rec + fi[x.k] + 8, end);
        for (uint32_t i = 0; i < n; ++i) e.set_ptr(end + 8ull * i, x.items[i]);
        end += pad8(8ull * n);

        e.set_u32(x.rec + fn[x.k], n | 2u << 16);
        e.set_ptr(x.rec + fn[x.k] + 8, end);
        for (uint32_t i = 0; i < n; ++i) {
            const uint16_t c = static_cast<uint16_t>(x.counts[i]);
            e.data()[end + 2ull * i] = uint8_t(c & 0xFF), e.data()[end + 2ull * i + 1] = uint8_t(c >> 8);
        }
        end += pad8(2ull * n);

        e.set_u32(x.rec + fc[x.k], n | 1u << 16);
        e.set_ptr(x.rec + fc[x.k] + 8, end);
        for (uint32_t i = 0; i < n; ++i) e.data()[end + i] = uint8_t(x.chances[i] & 0xFF);
        end += pad8(n);
    }

    const std::vector<uint8_t> out = e.build();
    for (const std::string& l : lines) NXLOG_I(kTag, "randomizer: boxes: %s", l.c_str());
    NXLOG_I(kTag, "randomizer: Dungeon.bin: box drops on %zu dungeons (fnv1a64 %016" PRIx64 ")", lines.size(), fnv1a64(out));
    file->replace(file, out.data(), out.size());
}

bool match_dungeon(const std::string& key) { return key == "/gamedata/dungeon.bin"; }

// >> the towns' pickups; late: after Item.bin <<
namespace {
constexpr const char* kTableTown = "\xe3\x83\xa9\xe3\x83\xb3\xe3\x83\x80\xe3\x83\xa0\xe9\x85\x8d\xe7\xbd\xae";   // ランダム配置 [random placement]
constexpr const char* kFieldTownTag = "\xe6\x8a\xbd\xe9\x81\xb8\xe3\x82\xbf\xe3\x82\xb0\xe5\x90\x8d";   // 抽選タグ名 [draw tag]
constexpr const char* kFieldTownItems = "\xe9\x85\x8d\xe7\xbd\xae\xe3\x82\xa2\xe3\x82\xa4\xe3\x83\x86\xe3\x83\xa0";   // 配置アイテム [placed items]
constexpr uint64_t kTownSalt = 0x544F574E53ull;   // "TOWNS"
}  // namespace

void edit_town_items(const NxModFile* file, void*) {
    if (!g_pool.known) {
        NXLOG_W(kTag, "randomizer: Hub.bin: no item pool (Item.bin not read): the town pickups are left as they are");
        return;
    }
    const std::vector<uint8_t> d(file->data, file->data + file->size);
    Bin b;
    GroupTable t;
    uint32_t f_tag = 0, f_items = 0;
    if (!b.open(d.data(), d.size()) || !find_any_table(b, kTableTown, &t) || t.depth != 2 || !find_field(b, t, kFieldTownTag, 8, &f_tag) ||
        !find_field(b, t, kFieldTownItems, 16, &f_items)) {
        NXLOG_W(kTag, "randomizer: Hub.bin: no town pickup table the randomizer knows: the town pickups are left as they are");
        return;
    }

    std::vector<std::pair<uint64_t, std::vector<std::string>>> arrays;
    std::vector<std::string> lines;
    size_t items = 0;
    for (const GroupTable::Group& g : t.groups) {
        if (!g.has_child) continue;
        for (uint32_t n = 0; n < g.n; ++n) {
            const uint64_t r = g.child + uint64_t(t.rec_size) * n;
            const std::vector<std::string> old = str_array(b, r + f_items);
            if (old.empty() || std::find(old.begin(), old.end(), std::string()) != old.end()) continue;
            uint64_t s = g_set.seed ^ kTownSalt ^ fnv1a64_str("town|" + g.name + "|" + std::to_string(n));

            std::vector<std::string> now;
            std::string list;
            for (size_t i = 0; i < old.size(); ++i) {
                now.push_back(pool_anything(s));
                list += (i ? ", " : "") + now.back();
            }

            items += now.size();
            const char* tag = b.string(r + f_tag);
            lines.push_back(g.name + " " + (tag ? tag : "None") + ": " + list);
            arrays.push_back({r + f_items, now});
        }
    }

    if (arrays.empty()) return;
    Grow e(d.data(), d.size());
    write_arrays(e, b.data_size(), arrays);
    const std::vector<uint8_t> out = e.build();
    for (const std::string& l : lines) NXLOG_I(kTag, "randomizer: towns: %s", l.c_str());
    NXLOG_I(kTag, "randomizer: Hub.bin: town pickups: %zu lists, %zu items drawn again (fnv1a64 %016" PRIx64 ")", lines.size(), items,
            fnv1a64(out));
    file->replace(file, out.data(), out.size());
}

bool match_hub(const std::string& key) { return key == "/gamedata/hub.bin"; }

// >> what the other parts draw from the pool <<
bool pool_known() { return g_pool.known; }
std::string pool_draw(uint64_t& s) { return g_pool.draw(s); }
std::string pool_chest(uint64_t& s) { return g_pool.chest_draw(s); }
std::string pool_weighted(uint64_t& s) { return g_pool.weighted(s); }
std::string pool_weighted_by(uint64_t& s, const uint32_t (&weights)[6]) { return g_pool.weighted(s, weights); }

bool pool_class_item(const std::string& key) { return std::find(g_pool.classes.begin(), g_pool.classes.end(), key) != g_pool.classes.end(); }
bool pool_is_key(const std::string& key) { return g_pool.is_key(key); }
bool pool_material(const std::string& key) { return g_pool.material_set.count(key) != 0; }
std::string pool_anything(uint64_t& s) { return g_pool.weighted(s); }

// >> a pool weapon at this level, or its highest below <<
std::string pool_weapon_at(uint64_t& s, int level) {
    const std::string& w = g_pool.pick(s, g_pool.weapons);
    std::string best = w;
    const auto c = g_pool.copies.find(w);
    if (c != g_pool.copies.end())
        for (const auto& [n, k] : c->second)
            if (level > 0 && n <= level) best = k;
    return best;
}

int pool_kind(const std::string& key) {   // 種類 [kind]; 255 -> no item
    const ItemInfo* i = g_pool.get(key);
    return i ? i->kind : 255;
}

// >> "" -> in no pool group <<
std::string pool_same_group(uint64_t& s, const std::string& key) {
    for (const std::vector<std::string>* g : {&g_pool.others, &g_pool.materials})
        if (std::find(g->begin(), g->end(), key) != g->end()) return g_pool.pick(s, *g);
    return "";
}

// >> for the crates <<
const std::vector<std::string>& pool_weapons() { return g_pool.weapons; }
const std::vector<std::string>& pool_others() { return g_pool.others; }
const std::vector<std::string>& pool_materials() { return g_pool.materials; }

int pool_use(const std::string& key) {   // 用途 [use]; 255 -> no item
    const ItemInfo* i = g_pool.get(key);
    return i ? i->use : 255;
}
int pool_rank(const std::string& key) {   // its highest rank need; 0 -> no item
    const ItemInfo* i = g_pool.get(key);
    return i ? i->rank : 0;
}

// >> legendary, relic, a lord's own, or with no real price <<
bool pool_special(const std::string& key) {
    const ItemInfo* i = g_pool.get(key);
    return i && ((i->flags & kStrongFlags) || i->price <= kUnpriced);
}

// >> "" -> no copy at this level <<
std::string pool_copy(const std::string& key, int level) {
    const auto c = g_pool.copies.find(key);
    if (c == g_pool.copies.end()) return "";
    const auto k = c->second.find(level);
    return k == c->second.end() ? "" : k->second;
}

// >> a copy of every lord's own weapon: the same record, not bound to its lord; after the shops' edit <<
void edit_item_unbound(const NxModFile* file, void*) {
    Bin b;
    Table t;
    uint32_t f_flags = 0, f_forge = 0;
    if (!b.open(file->data, file->size) || !find_table(b, kTableItem, &t) || !t.count || !find_field(b, t, kFieldFlags, 4, &f_flags) ||
        !find_field(b, t, kFieldForge, 16, &f_forge)) {
        NXLOG_W(kTag, "randomizer: %s: not the item table the randomizer knows: the lords' own weapons have no unbound copies", file->path);
        return;
    }

    std::set<std::string> keys, lords;
    uint32_t row = 0;
    for (uint32_t i = 0; i < t.count; ++i) {
        const char* k = b.string(t.rec(i) + 8);
        if (k) keys.insert(k);
        if (k && (b.u32(t.rec(i) + f_flags) & kLordFlag)) lords.insert(k);
        row = std::max(row, b.u32(t.rec(i) + 0x14) >> 16);
    }

    std::vector<uint64_t> want;
    for (uint32_t i = 0; i < t.count; ++i) {
        const char* k = b.string(t.rec(i) + 8);
        if (k && (b.u32(t.rec(i) + f_flags) & kLordFlag) && !keys.count(unbound_key(k))) want.push_back(t.rec(i));
    }
    if (want.empty()) {
        NXLOG_I(kTag, "randomizer: Item.bin: 0 unbound copies of the lords' own weapons added (fnv1a64 %016" PRIx64 ")",
                fnv1a64(std::vector<uint8_t>(file->data, file->data + file->size)));
        return;
    }

    const uint64_t end = t.rec(t.count - 1) + t.rec_size;
    Grow e(file->data, file->size);
    e.set_u32(t.obj + 0x10, uint32_t(t.count + want.size()) << 16);
    std::vector<uint8_t> raw;
    for (const uint64_t r : want) raw.insert(raw.end(), file->data + kHeader + r, file->data + kHeader + r + t.rec_size);
    e.insert(end, raw);

    for (size_t i = 0; i < want.size(); ++i) {
        const uint64_t rec = end + uint64_t(t.rec_size) * i, src = want[i];
        std::vector<std::pair<uint64_t, uint64_t>> copies;
        for (uint32_t o = 0; o < t.rec_size; o += 8)
            if (b.is_ptr(src + o)) copies.push_back({rec + o, src + o});
        e.copy_ptrs(copies);
        e.set_u32(rec + 0x10, 0x10000u | uint32_t(t.count + i));
        e.set_u32(rec + 0x14, uint32_t(row + 1 + i) << 16 | (b.u32(src + 0x14) & 0xFFFF));

        const std::string key = unbound_key(b.string(src + 8));
        e.set_ptr(rec + 8, key);
        e.set_u32(rec + f_flags, b.u32(src + f_flags) & ~kLordFlag);
        const char* forge = b.string(src + f_forge);
        if (forge && lords.count(forge)) e.set_ptr(rec + f_forge, unbound_key(forge));
        e.add_label(rec, key);
    }

    const std::vector<uint8_t> out = e.build();
    NXLOG_I(kTag, "randomizer: Item.bin: %zu unbound copies of the lords' own weapons added (fnv1a64 %016" PRIx64 ")", want.size(),
            fnv1a64(out));
    file->replace(file, out.data(), out.size());
}

}  // namespace nxrt::games::ObeliskChamber::randomizer
