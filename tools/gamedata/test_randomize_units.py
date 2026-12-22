# SPDX-License-Identifier: GPL-3.0-or-later
"""Runs the randomizer's tests (randomizer/tests/test_*.py), several at a time.

    python -I tools/gamedata/test_randomize_units.py [--serial | --jobs N] [TestSpells TestDiadems ...]
                                                                               (FEFW_ROMFS=<romfs> for the in-game checks)

Names, when given, pick the test classes (or test_ methods) to run. Each in-game test and each other test class runs on its own
(--jobs at once: three quarters of the CPU's threads when not given); the failures are listed together at the end.
--serial runs them one after another in this process, as unittest does.
"""
import argparse
import concurrent.futures
import io
import os
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PACKAGE = "randomizer.tests."


def tests(suite):
    for t in suite:
        if isinstance(t, unittest.TestSuite):
            yield from tests(t)
        else:
            yield t


def tasks(picked):
    """The tests' ids in the groups that run together: an in-game test alone (they are the slow ones: first), else its class."""
    groups = {}
    for t in picked:
        name = t.id()
        groups.setdefault(name if "InGame." in name else name.rpartition(".")[0], []).append(name)
    return sorted(groups.values(), key=lambda g: "InGame." not in g[0])


def run(ids):
    """One group, in a worker process: (tests run, skipped, [(kind, test, traceback)])."""
    result = unittest.TextTestRunner(stream=io.StringIO()).run(unittest.defaultTestLoader.loadTestsFromNames(ids))
    bad = [("ERROR", str(t), text) for t, text in result.errors] + [("FAIL", str(t), text) for t, text in result.failures]
    bad += [("UNEXPECTED SUCCESS", str(t), "") for t in result.unexpectedSuccesses]
    return result.testsRun, len(result.skipped), bad


def run_all(picked, jobs):
    start = time.perf_counter()
    ran = skipped = 0
    bad = []
    with concurrent.futures.ProcessPoolExecutor(jobs) as pool:
        for n, s, b in pool.map(run, tasks(picked)):
            ran, skipped, bad = ran + n, skipped + s, bad + b
    for kind, test, text in bad:
        print("=" * 70 + "\n%s: %s\n" % (kind, test) + "-" * 70 + "\n" + text, file=sys.stderr)
    if ran != len(picked):
        bad.append(None)
        print("only %d of the %d tests ran" % (ran, len(picked)), file=sys.stderr)
    print("Ran %d tests in %.1fs, %d at a time\n\n%s%s" % (ran, time.perf_counter() - start, jobs, "FAILED (%d)" % len(bad) if bad else "OK",
                                                           " (skipped=%d)" % skipped if skipped else ""), file=sys.stderr)
    return not bad


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("names", nargs="*", help="test classes or test_ methods (all when none)")
    ap.add_argument("--serial", action="store_true", help="one after another, in this process")
    ap.add_argument("--jobs", type=int, default=((os.cpu_count() or 1) * 3 + 3) // 4, help="how many at once")
    a = ap.parse_args(argv)
    found = list(tests(unittest.defaultTestLoader.discover(os.path.join(HERE, "randomizer", "tests"), top_level_dir=HERE)))
    unknown = [n for n in a.names if not any(n in (type(t).__name__, t._testMethodName) for t in found)]
    if unknown:
        ap.error("no test class or method named " + ", ".join(unknown))
    picked = [t for t in found if not a.names or type(t).__name__ in a.names or t._testMethodName in a.names]
    # a test file that does not even load is a stand-in test only this process has
    if a.serial or a.jobs < 2 or not all(t.id().startswith(PACKAGE) for t in picked):
        return 0 if unittest.TextTestRunner().run(unittest.TestSuite(picked)).wasSuccessful() else 1
    return 0 if run_all(picked, a.jobs) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
