// SPDX-License-Identifier: GPL-3.0-or-later
// The randomizer's runtime edits, run on a RomFS dump the way the RomFS image build runs them (services/fs_romfs.cpp): the copies
// first, then every matching file in path order, the late edits' files last. Usage:
//   oracle <romfs> <seed> <force> <eshmel> <outdir> <units> <diadems> <spells> <uses> [<classes> [<stats> <growths> [<personal> <fit> [<chests> [<shops> <boxdrops> [<gifts> <mapchests> [<townitems> [<arts> [<duels> [<subquests> [<drops> [<crates>]]]]]]]]]]]]
// Every file an edit replaced is written to <outdir>/<its path>; the log goes to stdout.
#include <algorithm>
#include <cctype>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <map>

#include "ObeliskChamber_game.h"
#include "nxrt/config.h"
#include "nxrt/mod_api.h"
#include "nxrt/services_api.h"

namespace nxrt::games::ObeliskChamber {
void msg_names_install() {}   // ObeliskChamber_msg.cpp: not part of the randomizer's files
}  // namespace nxrt::games::ObeliskChamber

namespace fs = std::filesystem;
namespace {
std::vector<uint8_t> g_out;
bool g_replaced = false;
void replace(const NxModFile*, const void* d, uint64_t n) {
    g_out.assign(static_cast<const uint8_t*>(d), static_cast<const uint8_t*>(d) + n);
    g_replaced = true;
}
std::string key_of(const std::string& rel) {
    std::string k = "/" + rel;
    for (char& ch : k) ch = static_cast<char>(std::tolower(static_cast<unsigned char>(ch)));
    return k;
}
std::vector<uint8_t> read(const fs::path& p) {
    std::ifstream in(p, std::ios::binary);
    return std::vector<uint8_t>((std::istreambuf_iterator<char>(in)), {});
}
}  // namespace

int main(int argc, char** argv) {
    if (argc < 10) {
        std::fprintf(stderr, "usage: oracle <romfs> <seed> <force> <eshmel> <outdir> <units> <diadems> <spells> <uses> [<classes> [<stats> <growths> [<personal> <fit> [<chests> [<shops> <boxdrops> [<gifts> <mapchests> [<townitems> [<arts> [<duels> [<subquests> [<drops> [<crates>]]]]]]]]]]]]\n");
        return 2;
    }
    const fs::path romfs = argv[1], outdir = argv[5];
    auto& c = nxrt::cfg();
    c["randomize_seed"] = argv[2], c["randomize_force"] = argv[3], c["randomize_eshmel"] = argv[4];
    c["randomize_units"] = argv[6], c["randomize_diadems"] = argv[7], c["randomize_spells"] = argv[8], c["randomize_spell_uses"] = argv[9];
    c["randomize_classes"] = argc > 10 ? argv[10] : "off";
    c["randomize_stats"] = argc > 11 ? argv[11] : "off", c["randomize_growths"] = argc > 12 ? argv[12] : "off";
    c["randomize_personal"] = argc > 13 ? argv[13] : "off", c["randomize_personal_fit"] = argc > 14 ? argv[14] : "random";
    c["randomize_chests"] = argc > 15 ? argv[15] : "off";
    c["randomize_shops"] = argc > 16 ? argv[16] : "off", c["randomize_boxdrops"] = argc > 17 ? argv[17] : "off";
    c["randomize_gifts"] = argc > 18 ? argv[18] : "off", c["randomize_mapchests"] = argc > 19 ? argv[19] : "off";
    c["randomize_townitems"] = argc > 20 ? argv[20] : "off";
    c["randomize_arts"] = argc > 21 ? argv[21] : "off";
    c["randomize_duels"] = argc > 22 ? argv[22] : "off";
    c["randomize_subquests"] = argc > 23 ? argv[23] : "off";
    c["randomize_enemydrops"] = argc > 24 ? argv[24] : "off";
    c["randomize_crates"] = argc > 25 ? argv[25] : "off";
    nxrt::games::ObeliskChamber::randomizer_install();
    const auto& edits = nxrt::services::modapi::edits();
    // the image's files (path -> source on disk): the folders the randomizer edits, then the copies
    std::map<std::string, fs::path> files;
    for (const char* dir : {"GameData", "UI/Face", "Msg", "Script", "Character/HD"})
        for (const auto& e : fs::recursive_directory_iterator(romfs / dir))
            if (e.is_regular_file()) files[fs::relative(e.path(), romfs).generic_string()] = e.path();
    for (const char* file : {"Sound/V_EN.bin", "Sound/V_JP.bin"})   // the voice lists (Sound/ has the clips too: only these two)
        if (fs::exists(romfs / file)) files[file] = romfs / file;
    if (fs::exists(romfs / "Sound/Data/Voice"))   // the voice events (the second Eshmel's)
        for (const auto& e : fs::directory_iterator(romfs / "Sound/Data/Voice"))
            if (e.is_regular_file() && e.path().filename().string().rfind("data_sound_V_System_", 0) == 0)
                files[fs::relative(e.path(), romfs).generic_string()] = e.path();
    for (const auto& [src, dst] : nxrt::services::modapi::copies()) {
        std::string s = src.substr(src[0] == '/'), d = dst.substr(dst[0] == '/');
        for (const auto& [rel, path] : files)
            if (key_of(rel) == key_of(s)) {
                files[d] = path;
                break;
            }
    }
    for (int pass = 0; pass < 2; ++pass) {
        std::vector<std::string> order;
        for (const auto& [rel, path] : files) {
            bool any = false, late = false;
            for (const auto& e : edits)
                if (e.match(key_of(rel))) any = true, late = late || e.late;
            if (any && late == (pass == 1)) order.push_back(rel);
        }
        std::sort(order.begin(), order.end(), [](const std::string& a, const std::string& b) { return key_of(a) < key_of(b); });
        for (const std::string& rel : order) {
            std::vector<uint8_t> data = read(files[rel]);
            bool changed = false;
            for (const auto& e : edits) {
                if (!e.match(key_of(rel))) continue;
                const std::string image_path = "/" + rel;   // as the runtime passes it (services/mods_dll.cpp)
                NxModFile mf{image_path.c_str(), data.data(), data.size(), &replace};
                g_replaced = false;
                e.fn(&mf, nullptr);
                if (g_replaced) data = g_out, changed = true;
            }
            if (!changed) continue;
            const fs::path o = outdir / rel;
            fs::create_directories(o.parent_path());
            std::ofstream(o, std::ios::binary).write(reinterpret_cast<const char*>(data.data()), static_cast<std::streamsize>(data.size()));
        }
    }
    return 0;
}
