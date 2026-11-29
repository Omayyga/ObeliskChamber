// SPDX-License-Identifier: GPL-3.0-or-later
// Stand-in for nxrt/config.h: the [fefw] keys come from main.cpp's arguments
#pragma once
#include <map>
#include <string>
namespace nxrt {
inline std::map<std::string, std::string>& cfg() {
    static std::map<std::string, std::string> m;
    return m;
}
inline std::string config_get_str(const char*, const char* key, const char* def = "") {
    auto it = cfg().find(key);
    return it == cfg().end() ? def : it->second;
}
inline bool config_get_bool(const char* s, const char* key, bool def = false) {
    const std::string v = config_get_str(s, key, def ? "on" : "off");
    return v == "on" || v == "1" || v == "true" || v == "yes";
}
inline bool config_write(const char*, const char* key, const std::string& value, std::string* = nullptr) {
    cfg()[key] = value;
    return true;
}
}  // namespace nxrt
