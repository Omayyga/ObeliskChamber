#!/bin/bash
# run_set.sh <oracle> <out root> < settings.txt: for each setting (seed|force|eshmel|units|diadems|spells|uses[|classes[|stats|growths[|personal|fit[|chests[|shops|boxdrops[|gifts|mapchests[|townitems[|arts[|duels[|subquests[|drops[|crates]]]]]]]]]]]]),
# in <out root>/<n>:
#   py/, py.log   every output of the Python command line (tools/gamedata/randomize_units.py) and what it prints
#   cc/files/, cc.log   every file the runtime's edits replaced (the oracle) and its log
# FEFW_ROMFS is the RomFS dump.
HERE=$(cd "$(dirname "$0")" && pwd)
PY="$HERE/../../randomize_units.py"
CC="${1:?usage: run_set.sh <oracle> <out root> < settings.txt}"; ROOT="${2:?usage: run_set.sh <oracle> <out root> < settings.txt}"
R="${FEFW_ROMFS:?set FEFW_ROMFS to the RomFS dump}"
n=0
while IFS='|' read -r seed force eshmel units diadems spells uses classes stats growths personal fit chests shops boxdrops gifts mapchests townitems arts duels subquests drops crates; do
  classes="${classes:-off}"; stats="${stats:-off}"; growths="${growths:-off}"; personal="${personal:-off}"; fit="${fit:-random}"; chests="${chests:-off}"; shops="${shops:-off}"; boxdrops="${boxdrops:-off}"; gifts="${gifts:-off}"; mapchests="${mapchests:-off}"; townitems="${townitems:-off}"; arts="${arts:-off}"; duels="${duels:-off}"; subquests="${subquests:-off}"; drops="${drops:-off}"; crates="${crates:-off}"
  [ -z "$seed" ] || [ "${seed:0:1}" = "#" ] && continue
  n=$((n+1)); o="$ROOT/$n"; rm -rf "$o"; mkdir -p "$o/py" "$o/cc"
  echo "$seed|$force|$eshmel|$units|$diadems|$spells|$uses|$classes|$stats|$growths|$personal|$fit|$chests|$shops|$boxdrops|$gifts|$mapchests|$townitems|$arts|$duels|$subquests|$drops|$crates" > "$o/setting"
  args=(--seed "$seed" --eshmel "$eshmel" -o "$o/py/Person.bin" --o-growth "$o/py/Growth.bin" --o-item "$o/py/Item.bin" --o-dispos "$o/py/dispos" --o-skill "$o/py/Skill.bin")
  [ -n "$force" ] && args+=(--force "$force")
  [ "$units" = off ] && args+=(--no-units) || args+=(--o-assets "$o/py/AssetTable.bin" --o-profile "$o/py/Profile.bin" --o-msg "$o/py/msg" --o-rigs "$o/py/rigs" --o-kasumi "$o/py/kasumi" --o-voices "$o/py/voices" --o-models "$o/py/models" --show SC00_05 -v)
  [ "$diadems" = on ] && args+=(--diadems)
  [ "$spells" != off ] && args+=(--spells "$spells")
  [ "$uses" = on ] && args+=(--spell-uses)
  [ "$classes" = on ] && args+=(--classes --o-job "$o/py/Job.bin")
  [ "$stats" != off ] && args+=(--stats "$stats")
  [ "$growths" != off ] && args+=(--growths "$growths")
  [ "$personal" != off ] && args+=(--personal "$personal" --personal-fit "$fit")
  [ "$chests" = on ] && args+=(--chests)
  [ "$shops" = on ] && args+=(--shops)
  [ "$boxdrops" = on ] && args+=(--boxdrops --o-dungeon "$o/py/Dungeon.bin")
  { [ "$chests" = on ] || [ "$boxdrops" = on ]; } && args+=(--o-hubdispos "$o/py/hubdispos")
  [ "$gifts" = on ] && args+=(--gifts --o-gifts "$o/py/gifts")
  [ "$mapchests" = on ] && args+=(--mapchests)
  [ "$townitems" = on ] && args+=(--townitems --o-hub "$o/py/Hub.bin")
  [ "$arts" != off ] && args+=(--arts "$arts")
  [ "$duels" = on ] && args+=(--duels --o-msg "$o/py/msg")
  [ "$subquests" = on ] && args+=(--subquests --o-subquest "$o/py/Subquest.bin")
  [ "$drops" = on ] && args+=(--drops)
  [ "$crates" = on ] && args+=(--crates)
  { [ "$gifts" = on ] || [ "$mapchests" = on ] || [ "$arts" != off ]; } && args+=(--o-scripts "$o/py/scripts")
  python3 -I "$PY" "$R" "${args[@]}" 2>&1 | sed "s#$o#OUT#g" > "$o/py.log"
  "$CC" "$R" "$seed" "$force" "$eshmel" "$o/cc/files" "$units" "$diadems" "$spells" "$uses" "$classes" "$stats" "$growths" "$personal" "$fit" "$chests" "$shops" "$boxdrops" "$gifts" "$mapchests" "$townitems" "$arts" "$duels" "$subquests" "$drops" "$crates" > "$o/cc.log" 2>&1
  echo "$n: $seed $force $eshmel units=$units diadems=$diadems spells=$spells uses=$uses classes=$classes stats=$stats growths=$growths personal=$personal fit=$fit chests=$chests shops=$shops boxdrops=$boxdrops gifts=$gifts mapchests=$mapchests townitems=$townitems arts=$arts duels=$duels subquests=$subquests drops=$drops crates=$crates: $(find "$o/cc/files" -type f 2>/dev/null | wc -l) files edited"
done
