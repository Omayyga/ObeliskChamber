# SPDX-License-Identifier: GPL-3.0-or-later
"""Runs the randomizer's tests (randomizer/tests/test_*.py).

    python -I tools/gamedata/test_randomize_units.py [TestSpells TestDiadems ...]    (FEFW_ROMFS=<romfs> for the in-game checks)

Names, when given, pick the test classes (or test_ methods) to run.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def tests(suite):
    for t in suite:
        if isinstance(t, unittest.TestSuite):
            yield from tests(t)
        else:
            yield t


def main(names):
    found = unittest.defaultTestLoader.discover(os.path.join(HERE, "randomizer", "tests"), top_level_dir=HERE)
    picked = [t for t in tests(found) if not names or type(t).__name__ in names or t._testMethodName in names]
    result = unittest.TextTestRunner().run(unittest.TestSuite(picked))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
