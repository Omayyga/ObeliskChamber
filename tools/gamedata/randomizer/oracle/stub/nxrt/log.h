// SPDX-License-Identifier: GPL-3.0-or-later
// Stand-in for nxrt/log.h: every line to stdout, warnings marked
#pragma once
#include <cstdarg>
#include <cstdio>
namespace nxrt {
enum class LogLevel : int { Error = 0, Warn = 1, Info = 2 };
inline void logf(LogLevel l, const char*, const char* fmt, ...) __attribute__((format(printf, 3, 4)));
inline void logf(LogLevel l, const char*, const char* fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    if (l != LogLevel::Info) std::printf(l == LogLevel::Warn ? "WARN " : "ERROR ");
    std::vprintf(fmt, ap);
    std::printf("\n");
    va_end(ap);
}
}  // namespace nxrt
#define NXLOG_E(tag, ...) ::nxrt::logf(::nxrt::LogLevel::Error, tag, __VA_ARGS__)
#define NXLOG_W(tag, ...) ::nxrt::logf(::nxrt::LogLevel::Warn, tag, __VA_ARGS__)
#define NXLOG_I(tag, ...) ::nxrt::logf(::nxrt::LogLevel::Info, tag, __VA_ARGS__)
