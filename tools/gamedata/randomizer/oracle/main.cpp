// SPDX-License-Identifier: GPL-3.0-or-later
// The randomizer's runtime edits, run on a RomFS dump the way the RomFS image build runs them (services/fs_romfs.cpp): the copies
// first, then every matching file in path order, the late edits' files last. Usage:
//   oracle <romfs> <outdir> seed=<n> [<name>=<value> ...]     (kSettings has the names and values; one left out has its default)
//   oracle --check <romfs>                                         (damaged files and errors: self_check)
// Every file an edit replaced is written to <outdir>/<its path>; the log goes to stdout. Exit 1 when an edit stopped with an error.
#include <algorithm>
#include <cctype>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <map>
#include <set>
#include <stdexcept>

#include "ObeliskChamber_game.h"
#include "nxrt/config.h"
#include "nxrt/log.h"
#include "nxrt/mod_api.h"
#include "nxrt/services_api.h"
#include "randomizer_internal.h"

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

// The settings, by their [fefw] keys without "randomize_": the default first, then the other values ("" first: any value)
const std::map<std::string, std::vector<std::string>> kSettings = {
    {"seed", {""}}, {"force", {""}},
    {"eshmel", {"off", "on", "hood"}}, {"units", {"off", "on"}}, {"diadems", {"off", "on"}},
    {"spells", {"off", "shuffle", "full"}}, {"spell_uses", {"off", "on"}}, {"classes", {"off", "on"}},
    {"stats", {"off", "shuffle", "redistribute", "random", "class"}}, {"growths", {"off", "shuffle", "redistribute", "random", "class"}},
    {"personal", {"off", "shuffle", "random"}}, {"personal_fit", {"random", "class"}},
    {"chests", {"off", "on"}}, {"shops", {"off", "on"}}, {"boxdrops", {"off", "on"}}, {"gifts", {"off", "on"}}, {"mapchests", {"off", "on"}},
    {"townitems", {"off", "on"}}, {"arts", {"off", "shuffle", "full"}}, {"duels", {"off", "on"}}, {"subquests", {"off", "on"}},
    {"enemydrops", {"off", "on"}}, {"crates", {"off", "on"}},
};
// The ini keys from the arguments; false (and why, on stderr) on a name or value that is not there, or a name given twice: a misspelt
// setting must not run as something else
bool read_settings(int argc, char** argv, std::map<std::string, std::string>* out) {
    for (const auto& [name, values] : kSettings) (*out)[name] = values[0];
    std::set<std::string> given;
    for (int i = 0; i < argc; ++i) {
        const std::string arg = argv[i], name = arg.substr(0, arg.find('='));
        const auto known = kSettings.find(name);
        if (known == kSettings.end() || arg.size() == name.size()) {
            std::fprintf(stderr, "oracle: \"%s\" is not a <name>=<value> setting\n", arg.c_str());
            return false;
        }
        const std::string value = arg.substr(name.size() + 1);
        const std::vector<std::string>& values = known->second;
        if (!values[0].empty() && std::find(values.begin(), values.end(), value) == values.end()) {
            std::fprintf(stderr, "oracle: %s has no value \"%s\"\n", name.c_str(), value.c_str());
            return false;
        }
        if (!given.insert(name).second) {
            std::fprintf(stderr, "oracle: %s is given twice\n", name.c_str());
            return false;
        }
        (*out)[name] = value;
    }
    const std::string& seed = (*out)["seed"];
    if (seed.empty() || seed.find_first_not_of("0123456789") != std::string::npos) {
        std::fprintf(stderr, "oracle: no seed=<n>\n");
        return false;
    }
    return true;
}
// oracle --check <romfs>: what a normal run cannot show, as nothing is damaged in it: damage is refused and named, an error is caught
int self_check(const fs::path& romfs) {
    using namespace nxrt::games::ObeliskChamber::randomizer;
    int failed = 0;
    auto expect = [&](bool ok, const char* what) {
        if (!ok) ++failed, std::fprintf(stderr, "oracle --check: FAILED: %s\n", what);
    };
    const char* person = "\xe5\x80\x8b\xe4\xba\xba";   // 個人
    const std::vector<uint8_t> good = read(romfs / "GameData/Person.bin");
    Bin b;
    Table t;
    GroupTable g;
    expect(b.open(good.data(), good.size()) && find_table(b, person, &t) && find_any_table(b, person, &g) && g_damage.empty(),
           "the game's own Person.bin is read");
    if (failed) return 1;
    const auto with = [&](uint64_t at, uint64_t value, size_t size) {   // Person.bin with one value changed, at a data offset
        std::vector<uint8_t> d = good;
        std::memcpy(d.data() + 0x20 + at, &value, size);
        return d;
    };
    const uint64_t dsz = b.data_size();
    std::vector<uint8_t> d = with(dsz, dsz - 7, 8);   // the first of the pointer list
    expect(!Bin().open(d.data(), d.size()), "a pointer outside the data is refused");
    d = good, d.pop_back();
    expect(!Bin().open(d.data(), d.size()), "a file cut short is refused");
    const std::pair<uint64_t, const char*> tables[] = {{t.schema + 28, "a field outside its record is refused"},
                                                       {t.obj - 0x20 + 20, "a schema outside the data is refused"},
                                                       {t.obj + 0x10, "records outside the data are refused"}};
    for (const auto& [at, what] : tables) {
        d = with(at, 0xFFFFFFF0u, 4);
        Bin x;
        expect(x.open(d.data(), d.size()), "one bad table does not refuse the file");
        g_damage.clear();
        expect(!find_table(x, person, &t) && !g_damage.empty(), what);
        g_damage.clear();
        expect(!find_any_table(x, person, &g) && !g_damage.empty(), what);
    }
    int n = 0, m = 0;
    const std::vector<uint8_t> junk(200, 1);
    g_damage.clear();
    expect(martila_lines(junk, "x", &n, &m).empty() && !g_damage.empty(), "a file that is no message file is named");
    g_damage.clear();
    expect(add_events(junk, "Ism0F", "Ksm0F", &n, &m).empty() && !g_damage.empty(), "a file that is no voice event file is named");
    // an edit that throws: caught, logged, and the next edit still runs
    static int ran = 0;
    add_edit([](const std::string&) { return true; }, [](const NxModFile*, void*) { throw std::out_of_range("made up"); }, {"a test"});
    add_edit([](const std::string&) { return true; }, [](const NxModFile*, void*) { ++ran; }, {"a test"});
    const NxModFile file{"/GameData/Person.bin", good.data(), good.size(), &replace};
    for (const auto& e : nxrt::services::modapi::edits()) e.fn(&file, e.user);
    expect(nxrt::g_errors == 1 && ran == 1, "an error in one edit is caught and the next one runs");
    return failed ? 1 : 0;
}
}  // namespace

int main(int argc, char** argv) {
    if (argc == 3 && std::string(argv[1]) == "--check") return self_check(argv[2]);
    std::map<std::string, std::string> settings;
    if (argc < 4 || !read_settings(argc - 3, argv + 3, &settings)) {
        std::fprintf(stderr, "usage: oracle <romfs> <outdir> seed=<n> [<name>=<value> ...]\n");
        return 2;
    }
    const fs::path romfs = argv[1], outdir = argv[2];
    for (const auto& [name, value] : settings) nxrt::cfg()["randomize_" + name] = value;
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
                e.fn(&mf, e.user);
                if (g_replaced) data = g_out, changed = true;
            }
            if (!changed) continue;
            const fs::path o = outdir / rel;
            fs::create_directories(o.parent_path());
            std::ofstream(o, std::ios::binary).write(reinterpret_cast<const char*>(data.data()), static_cast<std::streamsize>(data.size()));
        }
    }
    if (nxrt::g_errors) std::fprintf(stderr, "oracle: %d edits stopped by an error (the ERROR lines)\n", nxrt::g_errors);
    return nxrt::g_errors ? 1 : 0;
}
