#!/bin/bash
# >> build.sh <out dir>: builds the C++ randomizer on Linux as <out dir>/oracle; needs g++ and libzstd <<
# >> JOBS: how many files at once <<
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../../../.." && pwd)
export OUT="${1:?usage: build.sh <out dir>}"
JOBS="${JOBS:-$(( ($(nproc) * 3 + 3) / 4 ))}"
mkdir -p "$OUT"

# >> copied next to the stubs, so that ObeliskChamber_game.h is the stand-in <<
rm -rf "$OUT/src" "$OUT/obj" "$OUT/oracle" && mkdir -p "$OUT/src" "$OUT/obj"
cp -r "$ROOT"/runtime/games/ObeliskChamber/randomizer/* "$ROOT"/runtime/games/ObeliskChamber/ObeliskChamber_msg.cpp "$HERE/main.cpp" "$OUT/src/" && cp -r "$HERE"/stub/* "$OUT/src/"
printf '%s\0' "$OUT"/src/*.cpp "$OUT"/src/Randomise_Bal/*.cpp | xargs -0 -P "$JOBS" -n 1 bash -c \
  'exec g++ -std=c++20 -O1 -g -Wall -Wextra -Werror -fsanitize=address,undefined -I"$OUT/src" -c "$1" -o "$OUT/obj/$(basename "$1" .cpp).o"' _
g++ -fsanitize=address,undefined "$OUT"/obj/*.o -lzstd -o "$OUT/oracle"
echo "built $OUT/oracle"
