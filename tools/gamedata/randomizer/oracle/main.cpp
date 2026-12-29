// >> runs the C++ randomizer on a RomFS dump, as the game does, and writes every changed file <<
// >> oracle <romfs> <outdir> seed=<n> [<name>=<value> ...] <<
// >> oracle --check <romfs>: damaged files and errors <<
#include <algorithm>
#include <cctype>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <map>
#include <set>
#include <stdexcept>
#include <zstd.h>

#include "ObeliskChamber_game.h"
#include "nxrt/config.h"
#include "nxrt/log.h"
#include "nxrt/mod_api.h"
#include "nxrt/services_api.h"
#include "randomizer_internal.h"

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

// >> the first value is the default; "" means any value <<
const std::map<std::string, std::vector<std::string>> kSettings = {
    {"seed", {""}}, {"force", {""}},
    {"eshmel", {"off", "on", "hood"}}, {"units", {"off", "on"}}, {"diadems", {"off", "on"}},
    {"spells", {"off", "shuffle", "full"}}, {"spell_uses", {"off", "on"}}, {"classes", {"off", "on"}},
    {"stats", {"off", "shuffle", "redistribute", "random", "class"}}, {"growths", {"off", "shuffle", "redistribute", "random", "class"}},
    {"personal", {"off", "shuffle", "random"}}, {"personal_fit", {"random", "class"}},
    {"chests", {"off", "on"}}, {"shops", {"off", "on"}}, {"boxdrops", {"off", "on"}}, {"gifts", {"off", "on"}}, {"mapchests", {"off", "on"}},
    {"townitems", {"off", "on"}}, {"arts", {"off", "shuffle", "full"}}, {"duels", {"off", "on"}}, {"subquests", {"off", "on"}},
    {"enemydrops", {"off", "on"}}, {"crates", {"off", "on"}}, {"searches", {"off", "on"}}, {"bal", {"off", "on"}},
};

// >> a misspelt setting must fail, not run as something else <<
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

// >> the same addition as test_script.py's test_proven, to the same bytes <<
template <class Expect> void checkScript(const fs::path& romfs, const Expect& expect) {
    using namespace nxrt::games::ObeliskChamber::randomizer;
    const std::vector<uint8_t> packed = read(romfs / "Script/bmap/SC00_15.bin.zst");
    std::vector<uint8_t> d(static_cast<size_t>(ZSTD_getFrameContentSize(packed.data(), packed.size())));
    ZSTD_decompress(d.data(), d.size(), packed.data(), packed.size());

    Script s;
    g_damage.clear();
    expect(s.read(d) && g_damage.empty(), "a script is read");
    if (!g_damage.empty()) return;
    const ScriptToken plainInt = s.typeOf(Script::kInt), constInt = s.typeOf(Script::kInt, Script::kReadOnly);
    const int64_t mode = s.addItem(Script::kImports, {{'b', 'f', ""}, {'s', 0, "GameModeGet"}, plainInt, {'v', 0, ""}, {'v', 5, ""},
                                                      {'b', 0, ""}, {'s', 0, ""}, {'s', 0, "BmapCommon"}});
    const int64_t classic = s.addItem(Script::kEngineGlobals, {{'s', 0, "Classic"}, {'s', 0, "game::gamemode"}, constInt, {'b', 0, ""}});

    ScriptFunction f;
    f.ops = {{63, {}}, {62, {mode}}, {85, {12}}, {87, {16, 2 * classic + 1}}, {53, {12, 16}}, {13, {12}}, {63, {}}};
    const std::vector<ScriptOp>& turn = s.function("Turn1P")->ops;
    f.ops.insert(f.ops.end(), turn.begin() + 38, turn.begin() + 49);
    f.ops.push_back({63, {}}), f.ops.push_back({10, {0}});
    const ScriptToken text[] = {{'b', 'o', ""}, {'s', 0, "string"}, {'s', 0, ""}};
    f.space = 16, f.locals = true;
    f.objects = {{'v', 2, ""}, text[0], text[1], text[2], {'v', 8, ""}, text[0], text[1], text[2], {'v', 4, ""}, {'v', 1, ""}};
    f.blocks = {{6, 0, 2}, {11, 4, 1}, {15, 4, 0}, {18, 0, 3}};

    const int64_t call = s.addFunction("Turn1PClassic", f);
    expect(s.insertOps("Turn1P", 49, {{63, {}}, {9, {call}}}), "instructions are added to a script");
    expect(fnv1a64(s.write()) == 0x2eea7d9a95418adaull, "the changed script is Python's");

    d.pop_back();
    expect(!s.read(d) && !g_damage.empty(), "a script cut short is refused");
}

// >> what a normal run cannot show: damage is refused and named, an error is caught <<
int self_check(const fs::path& romfs) {
    using namespace nxrt::games::ObeliskChamber::randomizer;
    int failed = 0;
    auto expect = [&](bool ok, const char* what) {
        if (!ok) ++failed, std::fprintf(stderr, "oracle --check: FAILED: %s\n", what);
    };
    const char* person = "\xe5\x80\x8b\xe4\xba\xba";   // 個人 [person]

    const std::vector<uint8_t> good = read(romfs / "GameData/Person.bin");
    Bin b;
    Table t;
    GroupTable g;
    expect(b.open(good.data(), good.size()) && find_table(b, person, &t) && find_any_table(b, person, &g) && g_damage.empty(),
           "the game's own Person.bin is read");
    if (failed) return 1;

    const auto with = [&](uint64_t at, uint64_t value, size_t size) {   // Person.bin with one value changed
        std::vector<uint8_t> d = good;
        std::memcpy(d.data() + 0x20 + at, &value, size);
        return d;
    };

    const uint64_t dsz = b.data_size();
    std::vector<uint8_t> d = with(dsz, dsz - 7, 8);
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

    checkScript(romfs, expect);

    // >> an edit that throws is caught, and the next one still runs <<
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

    // >> the game's files, then the copies <<
    std::map<std::string, fs::path> files;
    for (const char* dir : {"GameData", "UI/Face", "Msg", "Script", "Character/HD", "Animation/AB"})
        for (const auto& e : fs::recursive_directory_iterator(romfs / dir))
            if (e.is_regular_file()) files[fs::relative(e.path(), romfs).generic_string()] = e.path();
    for (const char* file : {"Sound/V_EN.bin", "Sound/V_JP.bin"})   // not all of Sound/, as it has the clips too
        if (fs::exists(romfs / file)) files[file] = romfs / file;
    if (fs::exists(romfs / "Sound/Data/Voice"))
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
                const std::string image_path = "/" + rel;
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
