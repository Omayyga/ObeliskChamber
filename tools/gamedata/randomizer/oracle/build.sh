#!/bin/bash
# build.sh <out dir>: the runtime's randomizer (runtime/games/ObeliskChamber/randomizer/*.cpp) built for Linux against the stand-in
# headers in stub/ and main.cpp, as <out dir>/oracle (warnings are errors; address and UB sanitizers on). Needs g++ and libzstd.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../../../.." && pwd)
OUT="${1:?usage: build.sh <out dir>}"
mkdir -p "$OUT"
# the sources are copied next to the stubs: they include "ObeliskChamber_game.h", which must be the stand-in, not the game module's
rm -rf "$OUT/src" && mkdir -p "$OUT/src" && cp "$ROOT"/runtime/games/ObeliskChamber/randomizer/* "$OUT/src/" && cp -r "$HERE"/stub/* "$OUT/src/"
g++ -std=c++20 -O1 -g -Wall -Wextra -Werror -fsanitize=address,undefined -I"$OUT/src" "$OUT"/src/*.cpp "$HERE/main.cpp" -lzstd -o "$OUT/oracle"
echo "built $OUT/oracle"
