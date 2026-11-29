#!/bin/bash
# same_as.sh <old root> <new root> [py|cc|both]: two run_set.sh outputs (e.g. before and after a change that must not change
# anything) give the same files and the same logs, run by run.
B="$1"; N="$2"; what="${3:-both}"; bad=0
for d in "$B"/*/; do
  n=$(basename "$d")
  for side in py cc; do
    [ "$what" = both ] || [ "$what" = "$side" ] || continue
    if ! diff -rq "$B/$n/$side" "$N/$n/$side" > /dev/null; then echo "$n $side: files differ"; diff -rq "$B/$n/$side" "$N/$n/$side" | head -3; bad=1; fi
    if ! cmp -s "$B/$n/$side.log" "$N/$n/$side.log"; then echo "$n $side: log differs"; diff "$B/$n/$side.log" "$N/$n/$side.log" | head -4; bad=1; fi
  done
done
[ $bad = 0 ] && echo "identical: $(ls -d "$B"/*/ | wc -l) runs ($what)"
exit $bad
