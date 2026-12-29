"""The randomizer in Python: checks the C++ one byte for byte, and is the starting point for Fortuna.

    common.py      what several parts share
    units.py       the unit swap; my eshmel
    diadems.py     Diadems
    spells.py      spells and their cast limits
    classes.py     classes, boons and banes, weapons
    stats.py       bases and growth rates
    personal.py    personal skills
    arts.py        combat arts
    duels.py       the duels on Dietrich's route
    items.py       the item pool, dungeon chests, shops, box drops, town pickups
    subquests.py   subquest rewards
    drops.py       enemy drops
    crates.py      what crates open into
    searches.py    what world-map searches find
    gifts.py       story gifts and battle-map chests
    asf.py         reads the compiled scripts
    assets.py      living and Underworld looks, outfits
    martila.py     Martila
    blaze.py       Blaze Arts and Overblaze animations
    titles.py      character titles
    place.py       my eshmel's own slot
    Randomise_Bal/Randomise_Bal.py   second records of the recruitable characters
    Randomise_Bal/script.py   adds commands and functions to a compiled script
    texts.py       new names and titles in the message files
    rigs.py        portrait rigs: red eyes, my eshmel's colours
    quotes.py      who speaks the quotes
    voices.py      my eshmel's voice
    cli.py         the command line
"""
import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
