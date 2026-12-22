// SPDX-License-Identifier: GPL-3.0-or-later
// Stand-in for nxrt/services_api.h: the runtime edits and copies are recorded for main.cpp to run
#pragma once
#include <string>
#include <utility>
#include <vector>
struct NxModFile;
namespace nxrt::services::modapi {
struct Edit {
    bool (*match)(const std::string&);
    void (*fn)(const NxModFile*, void*);
    void* user;
    bool late;
};
inline std::vector<Edit>& edits() {
    static std::vector<Edit> v;
    return v;
}
inline std::vector<std::pair<std::string, std::string>>& copies() {
    static std::vector<std::pair<std::string, std::string>> v;
    return v;
}
inline bool add_runtime_edit(const char*, bool (*match)(const std::string& key), void (*fn)(const NxModFile* file, void* user), void* user,
                             bool late = false) {
    edits().push_back({match, fn, user, late});
    return true;
}
inline bool add_runtime_copy(const char*, const std::string& src, const std::string& dst) {
    copies().push_back({src, dst});
    return true;
}
}  // namespace nxrt::services::modapi
