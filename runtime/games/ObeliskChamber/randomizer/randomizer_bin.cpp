// SPDX-License-Identifier: GPL-3.0-or-later
// The randomizer's GameData container reader and grower (randomizer_internal.h: Bin, Grow) and the helpers every part uses.
#include "randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

std::string g_damage;

std::vector<uint8_t> damaged(const std::string& why) {
    g_damage = why;
    return {};
}

bool schema_fits(const Bin& b, const Table& t) {
    if (!b.has(t.schema, 0x20ull * t.nfields)) return false;
    for (uint32_t i = 0; i < t.nfields; ++i)
        if (uint64_t(b.u32(t.schema + 0x20ull * i + 24)) + b.u32(t.schema + 0x20ull * i + 28) > t.rec_size) return false;
    return true;
}

bool find_table(const Bin& b, const char* name, Table* t) {
    for (const Bin::Label& l : b.labels()) {
        if (std::strcmp(l.name, name) != 0 || l.at < 0x20) continue;
        const uint64_t desc = l.at - 0x20;
        if (b.u32(desc) != kTableVersion || b.u32(desc + 4) != 1) continue;   // a flat table's descriptor sits just before it
        if (!b.is_ptr(l.at + 0x20) || b.u64(l.at + 0x20) != desc || !b.is_ptr(l.at + 0x28)) continue;
        t->rec_size = b.u32(desc + 16);
        t->nfields = b.u32(desc + 20);
        t->schema = b.u64(desc + 24);
        t->count = b.u32(l.at + 0x10) >> 16;
        t->first = b.u64(l.at + 0x28);
        t->obj = l.at;
        if (t->rec_size >= 0x20 && b.has(t->first, uint64_t(t->rec_size) * t->count) && schema_fits(b, *t)) return true;
        g_damage = std::string("its table ") + name + " does not fit it";
        return false;
    }
    return false;
}

// A field's offset in the record, when the schema has it with this size
bool find_field(const Bin& b, const Table& t, const char* name, uint32_t size, uint32_t* off) {
    for (uint32_t i = 0; i < t.nfields; ++i) {
        const uint64_t f = t.schema + 0x20ull * i;
        const char* n = b.string(f);
        if (!n || std::strcmp(n, name) != 0) continue;
        const uint32_t fsize = b.u32(f + 24), foff = b.u32(f + 28);
        if (fsize != size || foff + fsize > t.rec_size) return false;
        *off = foff;
        return true;
    }
    return false;
}

bool find_typed_field(const Bin& b, const Table& t, const char* name, const char* type, uint32_t* off) {
    for (uint32_t i = 0; i < t.nfields; ++i) {
        const uint64_t f = t.schema + 0x20ull * i;
        const char *n = b.string(f), *ty = b.string(f + 8);
        if (!n || !ty || std::strcmp(n, name) != 0 || std::strcmp(ty, type) != 0) continue;
        const uint32_t fsize = b.u32(f + 24), foff = b.u32(f + 28);
        if (foff + fsize > t.rec_size) return false;
        *off = foff;
        return true;
    }
    return false;
}

bool find_person(const Bin& b, PersonTable* t, std::string* why) {
    if (!find_table(b, kTablePerson, t)) {
        *why = "no person table";
        return false;
    }
    if (find_field(b, *t, kFieldName, 8, &t->f_name) && find_field(b, *t, kFieldIdent, 8, &t->f_ident) &&
        find_field(b, *t, kFieldGender, 1, &t->f_gender) && find_field(b, *t, kFieldReuse, 16, &t->f_reuse) &&
        find_field(b, *t, kFieldAid, 8, &t->f_aid) && find_field(b, *t, kFieldOriginal, 16, &t->f_orig))
        return true;
    *why = "its schema lacks a field the randomizer needs";
    return false;
}

std::string lower_nospace(const std::string& s) {
    std::string o;
    for (char ch : s) {
        if (ch == ' ' || ch == '\t') continue;
        o += static_cast<char>(ch >= 'A' && ch <= 'Z' ? ch + 32 : ch);
    }
    return o;
}

uint64_t splitmix64(uint64_t& s) {
    s += 0x9E3779B97F4A7C15ull;
    uint64_t z = s;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return z ^ (z >> 31);
}

uint64_t fnv1a64(const std::vector<uint8_t>& d) {
    uint64_t h = 0xCBF29CE484222325ull;
    for (uint8_t b : d) h = (h ^ b) * 0x100000001B3ull;
    return h;
}

std::string lower(std::string s) {
    for (char& c : s) c = static_cast<char>(c >= 'A' && c <= 'Z' ? c + 32 : c);
    return s;
}

std::string file_path(const NxModFile* file) {
    std::string path = file->path ? file->path : "";
    if (!path.empty() && path[0] == '/') path.erase(0, 1);
    return path;
}

std::string rel_path(const NxModFile* file) {
    const std::string path = file_path(file);
    const size_t gd = path.find("GameData/");
    return gd == std::string::npos ? path : path.substr(gd + 9);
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

std::pair<std::string, int> split_level(const std::string& key) {
    const std::string mark = kUpgradeMark;
    const size_t at = key.rfind(mark);
    if (at == std::string::npos) return {key, 0};
    const std::string d = key.substr(at + mark.size());
    if (d.size() != 3 || uint8_t(d[0]) != 0xEF || uint8_t(d[1]) != 0xBC || uint8_t(d[2]) < 0x90 || uint8_t(d[2]) > 0x99) return {key, 0};
    return {key.substr(0, at), uint8_t(d[2]) - 0x90};
}

std::string trim(const std::string& s) {
    const size_t a = s.find_first_not_of(" \t"), z = s.find_last_not_of(" \t");
    return a == std::string::npos ? "" : s.substr(a, z - a + 1);
}

std::vector<uint8_t> with_strings(const std::vector<uint8_t>& d, const std::vector<std::pair<uint64_t, std::string>>& fields) {
    Grow e(d.data(), d.size());
    for (const auto& [at, text] : fields) e.set_ptr(at, text);
    return e.build();
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
