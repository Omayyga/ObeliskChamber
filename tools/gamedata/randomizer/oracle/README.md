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

- `settings.txt`: one setting a line, `seed|force|eshmel|units|diadems|spells|uses|classes|stats|growths|personal|fit|chests|shops|boxdrops|gifts|mapchests|townitems|arts|duels|subquests|drops|crates`
  (the last sixteen may be left out: off, and fit random), as the `[fefw]` keys take them.
- `stub/`: stand-ins for the runtime headers the randomizer includes (the ini keys come from `main.cpp`'s arguments, the log goes to
  stdout, the edits and copies are recorded for `main.cpp` to run).
- `compare_py_cc.py` compares the runtime's files with the Python outputs (decompressed where the runtime keeps zstd) and checks every
  runtime log line is one Python prints too (a few lines only the runtime prints are left out).
