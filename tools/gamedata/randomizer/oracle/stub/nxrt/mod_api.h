// SPDX-License-Identifier: GPL-3.0-or-later
// Stand-in for nxrt/mod_api.h: the file edit interface only
#pragma once
#include <cstdint>
typedef struct NxModFile {
    const char* path;
    const uint8_t* data;
    uint64_t size;
    void (*replace)(const struct NxModFile* file, const void* data, uint64_t size);
} NxModFile;
