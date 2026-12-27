# The randomizer's oracle

The C++ randomizer (`runtime/games/ObeliskChamber/randomizer/`) and the Python one (`tools/gamedata/randomizer/`) must give the same bytes.
This folder builds the C++ one on Linux, runs both on a RomFS dump and compares them.

```bash
export FEFW_ROMFS=/path/to/romfs                                                # your own RomFS dump
tools/gamedata/randomizer/oracle/build.sh /tmp/oracle                                          # -> /tmp/oracle/oracle
tools/gamedata/randomizer/oracle/run_set.sh /tmp/oracle/oracle /tmp/runs < tools/gamedata/randomizer/oracle/settings.txt
python3 -I tools/gamedata/randomizer/oracle/compare_py_cc.py /tmp/runs/*                       # C++ == Python, file by file
tools/gamedata/randomizer/oracle/same_as.sh /tmp/runs-before /tmp/runs                          # nothing changed since /tmp/runs-before
```

- `settings.txt`: one setting a line (`seed=42 units=on spells=full`), named as the `[rand] randomize_*` keys. One left out is off; a misspelt one fails.
- `JOBS=4 run_set.sh ...`: how many run at once (three quarters of the CPU's threads when not set). All 114 settings take about 7.5 GB.
- `run_set.sh` checks first that damaged files are refused and errors are caught (`oracle --check`), and names every setting that fails.
- `compare_py_cc.py` also compares the log lines. A file only the C++ wrote is an error, unless it is the game's own file again.
- `stub/`: stand-ins for the runtime headers the randomizer includes.
