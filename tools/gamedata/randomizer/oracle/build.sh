#!/bin/bash
# build.sh <out dir>: the runtime's randomizer (runtime/games/ObeliskChamber/randomizer/*.cpp) built for Linux against the stand-in
# headers in stub/ and main.cpp, as <out dir>/oracle (warnings are errors; address and UB sanitizers on). Needs g++ and libzstd.
# JOBS: how many sources are compiled at once (three quarters of the CPU's threads when not set).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../../../.." && pwd)
export OUT="${1:?usage: build.sh <out dir>}"
JOBS="${JOBS:-$(( ($(nproc) * 3 + 3) / 4 ))}"
mkdir -p "$OUT"
# the sources are copied next to the stubs: they include "ObeliskChamber_game.h", which must be the stand-in, not the game module's
rm -rf "$OUT/src" "$OUT/obj" "$OUT/oracle" && mkdir -p "$OUT/src" "$OUT/obj"
cp "$ROOT"/runtime/games/ObeliskChamber/randomizer/* "$HERE/main.cpp" "$OUT/src/" && cp -r "$HERE"/stub/* "$OUT/src/"
printf '%s\0' "$OUT"/src/*.cpp | xargs -0 -P "$JOBS" -n 1 bash -c \
  'exec g++ -std=c++20 -O1 -g -Wall -Wextra -Werror -fsanitize=address,undefined -I"$OUT/src" -c "$1" -o "$OUT/obj/$(basename "$1" .cpp).o"' _
g++ -fsanitize=address,undefined "$OUT"/obj/*.o -lzstd -o "$OUT/oracle"
echo "built $OUT/oracle"
