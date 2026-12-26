// >> stand-in for nxrt/mod_api.h: only the file edits <<
#pragma once
#include <cstdint>
typedef struct NxModFile {
    const char* path;
    const uint8_t* data;
    uint64_t size;
    void (*replace)(const struct NxModFile* file, const void* data, uint64_t size);
} NxModFile;
