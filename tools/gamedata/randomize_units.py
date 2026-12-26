"""The randomizer's command line (randomizer/cli.py).

    python -I tools/gamedata/randomize_units.py <romfs> --seed 1234 [--force Anh=Tro,Lin=Kou] [-o Person.bin] [--show SC00_04 SC00_05]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from randomizer.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
