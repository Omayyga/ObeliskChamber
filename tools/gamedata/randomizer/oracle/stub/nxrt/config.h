// >> stand-in for nxrt/config.h: the settings come from main.cpp's arguments <<
#pragma once
#include <map>
#include <string>
namespace nxrt {
inline std::map<std::string, std::string>& cfg() {
    static std::map<std::string, std::string> m;
    return m;
}
inline std::string config_get_str(const char* section, const char* key, const char* def = "") {
    if (std::string(section) != "rand") return def;
    auto it = cfg().find(key);
    return it == cfg().end() ? def : it->second;
}
inline bool config_get_bool(const char* s, const char* key, bool def = false) {
    const std::string v = config_get_str(s, key, def ? "on" : "off");
    return v == "on" || v == "1" || v == "true" || v == "yes";
}
inline bool config_write(const char* section, const char* key, const std::string& value, std::string* = nullptr) {
    if (std::string(section) != "rand") return false;
    cfg()[key] = value;
    return true;
}
}  // namespace nxrt
