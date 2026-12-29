// >> reads a whole compiled script, so that commands and functions can be added to it; Randomise_Bal/script.py has the format <<
#include <functional>

#include "../randomizer_internal.h"

namespace nxrt::games::ObeliskChamber::randomizer {

namespace {
constexpr uint8_t kScriptMagic[4] = {'A', 'S', 'F', 0};
constexpr size_t kScriptHeader = 0x2010;

// >> how many arguments each instruction has <<
constexpr char kArgs[] =
    "0111101121111111110000001110000000000111333333211022222221001110221111011011122222112112111111111112"
    "11111111122222233333333333333333333321111122122221212211100133333333333221011121333333211232333333331";
constexpr uint8_t kJump = 11, kTableJump = 57;
bool isJump(uint8_t code) { return (code >= 11 && code <= 17) || code == 187 || code == 188; }

constexpr uint8_t kLocals = 8;   // the function has objects of its own
constexpr int64_t kScriptKind = 1, kImportKind = 5, kObjectType = 5;
constexpr int kMaxDepth = 16;

void putNumber(std::vector<uint8_t>& out, int64_t value) {
    const uint8_t sign = value < 0 ? 0x80 : 0;
    const uint64_t v = value < 0 ? 0 - static_cast<uint64_t>(value) : static_cast<uint64_t>(value);
    int n = 1;
    while (n < 8 && v >= 1ull << (7 * n - 1)) ++n;

    if (n == 8) {
        out.push_back(0x7F | sign);
        for (int k = 7; k >= 0; --k) out.push_back(static_cast<uint8_t>(v >> 8 * k));
        return;
    }
    out.push_back(static_cast<uint8_t>(v >> 8 * (n - 1) | (0x7F & ~(0xFF >> n)) | sign));
    for (int k = n - 2; k >= 0; --k) out.push_back(static_cast<uint8_t>(v >> 8 * k));
}

struct Reader {
    const std::vector<uint8_t>& d;
    std::vector<ScriptTokens>& types;
    size_t i = kScriptHeader;
    bool ok = true;
    std::vector<std::string> strings;
    std::vector<bool> typeDone;
    ScriptTokens out;

    Reader(const std::vector<uint8_t>& file, std::vector<ScriptTokens>& found) : d(file), types(found) {}
    bool fail() { return ok = false; }

    uint8_t byte() {
        if (!ok || i >= d.size()) return fail(), uint8_t(0);
        out.push_back({'b', d[i], ""});
        return d[i++];
    }

    int64_t number() {
        if (!ok || i >= d.size()) return fail(), 0;
        const uint8_t lead = d[i];
        size_t n = 0;
        while (n < 7 && lead & 0x40 >> n) ++n;
        if (n == 7) n = 8;
        if (i + 1 + n > d.size()) return fail(), 0;

        uint64_t v = lead & 0x3F >> n;
        for (size_t k = 1; k <= n; ++k) v = v << 8 | d[i + k];
        i += 1 + n;
        if (v > INT64_MAX) return fail(), 0;
        return lead & 0x80 ? -static_cast<int64_t>(v) : static_cast<int64_t>(v);
    }

    int64_t value() {
        const int64_t v = number();
        out.push_back({'v', v, ""});
        return v;
    }

    uint64_t index() {
        const int64_t v = number();
        if (v < 0) return fail(), 0;
        return static_cast<uint64_t>(v);
    }

    uint64_t count() {
        const uint64_t v = index();
        out.push_back({'v', static_cast<int64_t>(v), ""});
        return v;
    }

    void string() {
        const uint64_t v = index();
        std::string s;
        if (v % 2) {
            if (v / 2 >= strings.size()) return void(fail());
            s = strings[v / 2];
        } else {
            if (!ok || v / 2 > d.size() - i) return void(fail());
            s.assign(reinterpret_cast<const char*>(d.data() + i), v / 2);
            i += v / 2;
            if (!s.empty()) strings.push_back(s);
        }
        out.push_back({'s', 0, s});
    }

    void type(int depth = 0) {
        const uint64_t v = index();
        if (!ok) return;
        size_t at = v - 1;
        if (v) {
            if (at >= types.size() || !typeDone[at]) return void(fail());
        } else {
            at = types.size();
            types.push_back({}), typeDone.push_back(false);
            ScriptTokens outer;
            outer.swap(out);
            if (value() == kObjectType) object(depth + 1);
            byte();
            if (!ok || std::find(types.begin(), types.end(), out) != types.end()) return void(fail());
            types[at] = out, typeDone[at] = true;
            out.swap(outer);
        }
        out.push_back({'t', static_cast<int64_t>(at), ""});
    }

    bool object(int depth = 0) {
        if (depth > kMaxDepth) return fail();
        const uint8_t kind = byte();
        switch (kind) {
            case 0: break;
            case 'l': object(depth + 1); break;
            case 'o': string(), string(); break;
            case 'a': {
                string(), string();
                const uint64_t parts = count();
                for (uint64_t k = 0; ok && k < parts; ++k) {
                    const uint8_t part = byte();
                    if (part == 's') type(depth + 1);
                    else if (part == 't') value();
                    else fail();
                }
                break;
            }
            default: fail();
        }
        return ok && kind;
    }

    void times(uint64_t n, const std::function<void()>& read) {
        for (uint64_t k = 0; ok && k < n; ++k) read();
    }

    int64_t signature() {
        string(), type();
        const uint64_t params = count();
        times(params, [&] { type(); });
        if (params) times(count(), [&] { value(); });
        const int64_t kind = value();
        if (params) times(count(), [&] { string(); });   // default values
        if (object()) byte();
        else string();
        return kind;
    }

    ScriptTokens taken() {
        ScriptTokens t;
        t.swap(out);
        return t;
    }

    ScriptFunction function() {
        ScriptFunction f;
        if (byte() != 'f' || signature() != kScriptKind) return fail(), f;
        f.head = taken();
        const uint8_t bits = byte();
        if (bits != 0 && bits != kLocals) return fail(), f;

        times(count(), [&] {
            ScriptOp op{byte(), {}};
            if (op.code >= sizeof(kArgs) - 1) return void(fail());
            for (int k = kArgs[op.code] - '0'; k > 0; --k) op.args.push_back(value());
            f.ops.push_back(std::move(op));
        });
        f.space = value();
        out.clear();
        f.locals = bits != 0;
        if (!f.locals) return f;

        const uint64_t n = count();
        times(n, [&] { object(), value(); });
        if (n) value();
        f.objects = taken();
        times(count(), [&] {
            const int64_t at = value(), offset = value(), what = value();
            f.blocks.push_back({at, offset, what});
        });
        return f;
    }

    ScriptTokens item(Script::Section section) {
        out.clear();
        switch (section) {
            case Script::kEnums:
                string(), times(4, [&] { byte(); }), value(), string();
                times(count(), [&] { string(), times(4, [&] { byte(); }); });
                break;
            case Script::kGlobals:
                string(), string(), type();
                if (ok && i < d.size() && d[i]) {
                    ScriptTokens head = taken();
                    const ScriptTokens start = function().tokens();
                    head.insert(head.end(), start.begin(), start.end());
                    return head;
                }
                byte();
                break;
            case Script::kPublished:
                if (byte() != 'r') fail();
                count();
                break;
            case Script::kImports:
                if (byte() != 'f' || signature() != kImportKind) fail();
                string();
                break;
            case Script::kTypes: object(); break;
            case Script::kTypeIds: type(); break;
            case Script::kUsed: {
                const uint8_t from = byte();
                if (from != 'a' && from != 'm') fail();
                signature();
                break;
            }
            case Script::kEngineGlobals: string(), string(), type(), byte(); break;
            case Script::kConstants: string(); break;
            case Script::kProperties: object(), string(); break;
            case Script::kClasses:
            case Script::kFuncdefs:
            case Script::kTypedefs:   // scripts with one of these are left alone
            case Script::kFunctions:
            case Script::kSections: fail();
        }
        return taken();
    }
};

// >> between the jumps of a switch, which must stay together <<
bool inTable(const std::vector<ScriptOp>& ops, size_t at) {
    if (at == ops.size() || ops[at].code != kJump) return false;
    while (at && ops[at - 1].code == kJump) --at;
    return at && ops[at - 1].code == kTableJump;
}
}  // namespace

ScriptTokens ScriptFunction::tokens() const {
    ScriptTokens t = head;
    t.push_back({'b', locals ? kLocals : 0, ""});
    t.push_back({'v', static_cast<int64_t>(ops.size()), ""});
    for (const ScriptOp& op : ops) {
        t.push_back({'b', op.code, ""});
        for (const int64_t a : op.args) t.push_back({'v', a, ""});
    }
    t.push_back({'v', space, ""});
    if (!locals) return t;

    t.insert(t.end(), objects.begin(), objects.end());
    t.push_back({'v', static_cast<int64_t>(blocks.size()), ""});
    for (const auto& b : blocks)
        for (const int64_t x : b) t.push_back({'v', x, ""});
    return t;
}

bool Script::read(const std::vector<uint8_t>& d) {
    *this = {};
    const auto refuse = [&] {
        g_damage = "not a script that can be written back as it was";
        return false;
    };
    if (d.size() <= kScriptHeader || std::memcmp(d.data(), kScriptMagic, 4) != 0 || d[kScriptHeader] != 1) return refuse();
    header.assign(d.begin(), d.begin() + kScriptHeader);

    Reader r(d, types);
    ++r.i;
    for (int n = 0; r.ok && n < kSections; ++n) {
        const Section section = static_cast<Section>(n);
        r.times(r.index(), [&] {
            r.out.clear();
            if (section == kFunctions) functions.push_back(r.function());
            else items[n].push_back(r.item(section));
        });
    }
    return r.ok && r.i == d.size() && write() == d ? true : refuse();
}

std::vector<uint8_t> Script::write() const {
    std::vector<uint8_t> out = header;
    out.push_back(1);
    std::unordered_map<std::string, int64_t> strings;
    std::unordered_map<int64_t, int64_t> known;

    std::function<void(const ScriptTokens&)> put = [&](const ScriptTokens& tokens) {
        for (const ScriptToken& t : tokens) {
            switch (t.kind) {
                case 'b': out.push_back(static_cast<uint8_t>(t.value)); break;
                case 'v': putNumber(out, t.value); break;
                case 't': {
                    const auto [it, first] = known.try_emplace(t.value, static_cast<int64_t>(known.size()));
                    putNumber(out, first ? 0 : it->second + 1);
                    if (first) put(types[static_cast<size_t>(t.value)]);
                    break;
                }
                case 's': {
                    const auto it = strings.find(t.text);
                    if (it != strings.end()) {
                        putNumber(out, 2 * it->second + 1);
                        break;
                    }
                    putNumber(out, 2 * static_cast<int64_t>(t.text.size()));
                    out.insert(out.end(), t.text.begin(), t.text.end());
                    if (!t.text.empty()) strings.emplace(t.text, static_cast<int64_t>(strings.size()));
                    break;
                }
            }
        }
    };

    for (int n = 0; n < kSections; ++n) {
        putNumber(out, static_cast<int64_t>(n == kFunctions ? functions.size() : items[n].size()));
        for (const ScriptTokens& t : items[n]) put(t);
        if (n == kFunctions)
            for (const ScriptFunction& f : functions) put(f.tokens());
    }
    const uint32_t body = static_cast<uint32_t>(out.size() - kScriptHeader);
    std::memcpy(out.data() + 8, &body, 4);
    return out;
}

ScriptFunction* Script::function(const std::string& name) {
    for (ScriptFunction& f : functions)
        if (f.head[1].text == name) return &f;
    return nullptr;
}

ScriptToken Script::typeOf(int64_t token, int64_t bits) { return typeOf({{'v', token, ""}, {'b', bits, ""}}); }

ScriptToken Script::typeOf(const ScriptTokens& t) {
    const auto it = std::find(types.begin(), types.end(), t);
    const int64_t at = it - types.begin();
    if (it == types.end()) types.push_back(t);
    return {'t', at, ""};
}

int64_t Script::addItem(Section section, const ScriptTokens& item) {
    std::vector<ScriptTokens>& all = items[section];
    const auto it = std::find(all.begin(), all.end(), item);
    const int64_t at = it - all.begin();
    if (it == all.end()) all.push_back(item);
    return at;
}

int64_t Script::addFunction(const std::string& name, ScriptFunction f, const ScriptTokens& params) {
    ScriptTokens head = {{'s', 0, name}, typeOf(kVoid), {'v', static_cast<int64_t>(params.size()), ""}};
    head.insert(head.end(), params.begin(), params.end());
    if (!params.empty()) head.push_back({'v', 0, ""});
    head.push_back({'v', kScriptKind, ""});
    if (!params.empty()) head.push_back({'v', 0, ""});
    head.push_back({'b', 0, ""}), head.push_back({'s', 0, ""});
    size_t saved = functions.size();
    for (const ScriptTokens& g : items[kGlobals]) saved += g[3] != ScriptToken{'b', 0, ""};

    f.head = {{'b', 'f', ""}};
    f.head.insert(f.head.end(), head.begin(), head.end());
    functions.push_back(std::move(f));
    items[kPublished].push_back({{'b', 'r', ""}, {'v', static_cast<int64_t>(saved), ""}});

    ScriptTokens used = {{'b', 'm', ""}};
    used.insert(used.end(), head.begin(), head.end());
    return addItem(kUsed, used);
}

bool Script::insertOps(const std::string& name, size_t at, const std::vector<ScriptOp>& ops) {
    ScriptFunction* f = function(name);
    if (!f || at > f->ops.size() || inTable(f->ops, at)) return false;
    const int64_t n = static_cast<int64_t>(ops.size()), to = static_cast<int64_t>(at);
    for (int64_t x = 0; x < static_cast<int64_t>(f->ops.size()); ++x) {
        ScriptOp& op = f->ops[static_cast<size_t>(x)];
        if (!isJump(op.code)) continue;
        const int64_t target = x + 1 + op.args[0];
        if (x < to && to < target) op.args[0] += n;
        else if (target <= to && to <= x) op.args[0] -= n;
    }

    f->ops.insert(f->ops.begin() + to, ops.begin(), ops.end());
    for (auto& b : f->blocks)
        if (b[0] >= to) b[0] += n;
    return true;
}
}  // namespace nxrt::games::ObeliskChamber::randomizer
