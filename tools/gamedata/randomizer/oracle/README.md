# The randomizer's oracle

The runtime's randomizer (`runtime/games/ObeliskChamber/randomizer/`) and its Python version (`tools/gamedata/randomizer/`) must give
the same bytes. This folder builds the runtime's edits on Linux, runs them on a RomFS dump the way the game's RomFS build does (copies
first, then every matching file in path order, the late edits' files last), and compares them with the Python command line.

```bash
export FEFW_ROMFS=/path/to/romfs                                                # your own RomFS dump
tools/gamedata/randomizer/oracle/build.sh /tmp/oracle                                          # -> /tmp/oracle/oracle
tools/gamedata/randomizer/oracle/run_set.sh /tmp/oracle/oracle /tmp/runs < tools/gamedata/randomizer/oracle/settings.txt
python3 -I tools/gamedata/randomizer/oracle/compare_py_cc.py /tmp/runs/*                       # C++ == Python, file by file
tools/gamedata/randomizer/oracle/same_as.sh /tmp/runs-before /tmp/runs                          # nothing changed since /tmp/runs-before
```

- `settings.txt`: one setting a line, as `<name>=<value>` pairs (`seed=42 units=on spells=full`). The names and values are the
  `[fefw] randomize_*` keys' own, without `randomize_`; one left out is off (`personal_fit`: random). `main.cpp` (`kSettings`) lists
  them and stops at one it does not know, so a misspelt setting fails instead of testing something else.
- `build.sh` compiles, and `run_set.sh` runs, as many at once as three quarters of the CPU's threads (`JOBS=4 run_set.sh ...`: 4).
  `run_set.sh` names a setting whose Python or C++ run fails, and exits 1. The 106 settings' outputs take about 6 GB.
- `run_set.sh` first runs `oracle --check $FEFW_ROMFS`: damaged files are refused and named, and an error in one edit is caught. In a
  normal run any `ERROR` line fails the setting, so a caught error cannot pass unseen.
- `stub/`: stand-ins for the runtime headers the randomizer includes (the ini keys come from `main.cpp`'s arguments, the log goes to
  stdout, the edits and copies are recorded for `main.cpp` to run).
- `compare_py_cc.py` compares the runtime's files with the Python outputs (decompressed where the runtime keeps zstd) and checks every
  runtime log line is one Python prints too (a few lines only the runtime prints are left out). A file the runtime edited and
  Python did not write is an error, unless it is the game's own file again (an edit that drew what was there already).
