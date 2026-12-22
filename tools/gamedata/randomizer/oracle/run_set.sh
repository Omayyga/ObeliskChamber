#!/bin/bash
# run_set.sh <oracle> <out root> < settings.txt: for each setting (a line of <name>=<value>, the [fefw] randomize_* keys without
# "randomize_"; one left out is off, personal_fit random), in <out root>/<n>:
#   py/, py.log   every output of the Python command line (tools/gamedata/randomize_units.py) and what it prints
#   cc/files/, cc.log   every file the runtime's edits replaced (the oracle) and its log
# First the oracle's own check (damaged files, errors: main.cpp self_check). Exit 1 when it or a run of either fails (it is named, and its log says why).
# FEFW_ROMFS is the RomFS dump. JOBS: how many settings run at once (three quarters of the CPU's threads when not set).
HERE=$(cd "$(dirname "$0")" && pwd)
USAGE="usage: run_set.sh <oracle> <out root> < settings.txt"
R="${FEFW_ROMFS:?set FEFW_ROMFS to the RomFS dump}"

if [ "$1" != --one ]; then      # every setting, numbered, each in its own run of this script
  CC="${1:?$USAGE}"; ROOT="${2:?$USAGE}"
  "$CC" --check "$R" > /dev/null || { echo "run_set.sh: the oracle's own check FAILED"; exit 1; }
  JOBS="${JOBS:-$(( ($(nproc) * 3 + 3) / 4 ))}"
  awk 'NF && !/^#/ { print ++n " " $0 }' | xargs -r -d '\n' -P "$JOBS" -n 1 bash "$HERE/run_set.sh" --one "$CC" "$ROOT" ||
    { echo "run_set.sh: some settings FAILED"; exit 1; }
  exit 0
fi

CC="$2"; ROOT="$3"; read -r n line <<< "$4"; read -ra setting <<< "$line"
declare -A s=([personal_fit]=random)
for x in "${setting[@]}"; do s[${x%%=*}]="${x#*=}"; done      # a name or value that is not there: the oracle stops at it
on() { [ "${s[$1]:-off}" != off ]; }
o="$ROOT/$n"; rm -rf "$o"; mkdir -p "$o/py" "$o/cc"
echo "$line" > "$o/setting"
args=(--seed "${s[seed]}" --eshmel "${s[eshmel]:-off}" -o "$o/py/Person.bin" --o-growth "$o/py/Growth.bin" --o-item "$o/py/Item.bin" --o-dispos "$o/py/dispos" --o-skill "$o/py/Skill.bin")
[ -n "${s[force]}" ] && args+=(--force "${s[force]}")
if on units; then
  args+=(--o-assets "$o/py/AssetTable.bin" --o-profile "$o/py/Profile.bin" --o-msg "$o/py/msg" --o-rigs "$o/py/rigs" --o-kasumi "$o/py/kasumi" --o-voices "$o/py/voices" --o-models "$o/py/models" --show SC00_05 -v)
else
  args+=(--no-units)
fi
on diadems && args+=(--diadems)
on spells && args+=(--spells "${s[spells]}")
on spell_uses && args+=(--spell-uses)
on classes && args+=(--classes --o-job "$o/py/Job.bin")
on stats && args+=(--stats "${s[stats]}")
on growths && args+=(--growths "${s[growths]}")
on personal && args+=(--personal "${s[personal]}" --personal-fit "${s[personal_fit]}")
on chests && args+=(--chests)
on shops && args+=(--shops)
on boxdrops && args+=(--boxdrops --o-dungeon "$o/py/Dungeon.bin")
{ on chests || on boxdrops; } && args+=(--o-hubdispos "$o/py/hubdispos")
on gifts && args+=(--gifts --o-gifts "$o/py/gifts")
on mapchests && args+=(--mapchests)
on townitems && args+=(--townitems --o-hub "$o/py/Hub.bin")
on arts && args+=(--arts "${s[arts]}")
on duels && args+=(--duels --o-msg "$o/py/msg")
on subquests && args+=(--subquests --o-subquest "$o/py/Subquest.bin")
on enemydrops && args+=(--drops)
on crates && args+=(--crates)
{ on gifts || on mapchests || on arts; } && args+=(--o-scripts "$o/py/scripts")
python3 -I "$HERE/../../randomize_units.py" "$R" "${args[@]}" 2>&1 | sed "s#$o#OUT#g" > "$o/py.log"
py=${PIPESTATUS[0]}
"$CC" "$R" "$o/cc/files" "${setting[@]}" > "$o/cc.log" 2>&1
cc=$?
if [ "$py" != 0 ] || [ "$cc" != 0 ]; then
  echo "$n: $line: FAILED (Python exit $py: $o/py.log; C++ exit $cc: $o/cc.log)"
  exit 1
fi
echo "$n: $line: $(find "$o/cc/files" -type f 2>/dev/null | wc -l) files edited"
