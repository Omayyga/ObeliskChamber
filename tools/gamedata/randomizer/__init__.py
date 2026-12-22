# SPDX-License-Identifier: GPL-3.0-or-later
"""The randomizer in Python: the test oracle for runtime/games/ObeliskChamber/randomizer/ (each module names its runtime file), and the
starting point for Fortuna. tools/gamedata/randomize_units.py runs its command line (cli.py).

    common.py    the seeded generator, the checksum and the game's names several parts read
    units.py     the unit swap (Person.bin) and the second Eshmel's draw
    diadems.py   Diadems: Person.bin, Growth.bin, Skill.bin
    spells.py    spells: Growth.bin, Person.bin, Item.bin, the maps
    classes.py   classes, boons and banes, starting and boss weapons: Job.bin, Person.bin, the maps
    stats.py     bases and growth rates: Person.bin
    personal.py  personal skills: Person.bin, Growth.bin
    arts.py      combat arts: Person.bin, Growth.bin, the boost tutorial's script
    duels.py     the Dietrich-route duels: Person.bin, Skill.bin, the duel maps, Msg/<language>/SubQuest.msbt
    items.py     the item pool and its weighted draw, the dungeon chests, the shops, the box drops, the town pickups: HubDispos/*.bin,
                 Item.bin, Dungeon.bin, Hub.bin
    subquests.py subquest rewards: Subquest.bin
    crates.py    what each crate opens into: Item.bin
    gifts.py     story gifts and battle-map chests: the scripts (asf.py), Facility, Growth, Reward, SideStory.bin
    asf.py       the compiled scripts: their constants table
    assets.py    living and Underworld forms, cutscene portraits, the foot idle: AssetTable.bin
    martila.py   Martila (Maria's disguise) played by her replacement, and her Part 3 look: AssetTable.bin, Msg/<language>/1_LED_*.msbt and
                 the other files that name her, Profile.bin
    rigs.py      the portrait rigs: red eyes, the second Eshmel's rigs and their texture
    quotes.py    level-up, death, retreat and hub speakers, the second Eshmel's lines: Msg/<language>/Levelup.msbt, Die.msbt, the hub files
    voices.py    the second Eshmel's voice clips and events: Sound/V_EN.bin, V_JP.bin, Data/Voice/data_sound_V_System_*.elf
    cli.py       the command line
    tests/       the tests (python -I tools/gamedata/test_randomize_units.py runs them all)
    oracle/      the runtime's edits built on Linux and compared with this, byte for byte
"""
import os
import sys

# gamedata_bin, gamedata_edit and inspect_romfs live one folder up (tools/gamedata), as plain modules
_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
