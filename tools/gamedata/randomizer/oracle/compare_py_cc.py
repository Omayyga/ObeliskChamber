# SPDX-License-Identifier: GPL-3.0-or-later
"""compare_py_cc.py <run dir>...: for each run of run_set.sh, the C++ edits' files against the Python CLI's outputs (decompressed where
the runtime keeps zstd) and the C++ log's randomizer lines against Python's. Exit 1 on any difference."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))   # tools/gamedata
import inspect_romfs  # noqa: E402

ROMFS = os.environ.get("FEFW_ROMFS", "")
# log lines only the runtime prints (the Python CLI has no counterpart)
RUNTIME_ONLY = ("randomizer: on, seed", "randomizer: units off, seed", "randomizer: AssetTable.bin: FID_", "randomizer: AssetTable.bin: AID_",
                "randomizer: AssetTable.bin: second Eshmel", "fs: ")


def load(path):
    with open(path, "rb") as fh:
        d = fh.read()
    return inspect_romfs.unzstd(d) if path.endswith(".zst") else d


def pairs(run):
    """(Python output, C++ file or the vanilla file when the C++ edit left it) for every file Python wrote."""
    py, cc = os.path.join(run, "py"), os.path.join(run, "cc", "files")
    out = []
    for name in ("Person", "Growth", "Item", "Skill", "AssetTable", "Job", "Dungeon", "Hub", "Subquest", "Profile"):
        out.append((os.path.join(py, name + ".bin"), "GameData/%s.bin" % name))
    for sub, fn in (("dispos", lambda n: "GameData/Dispos/" + n), ("hubdispos", lambda n: "GameData/HubDispos/" + n),
                    ("msg", lambda n: "Msg/%s/%s.msbt.zst" % tuple(n[:-5].split("_", 1))),
                    ("rigs", lambda n: "UI/Face/%s/%s.skel.zst" % (n[:-5], n[:-5])),
                    ("kasumi", lambda n: "UI/Face/%s/%s%s" % (n.split(".")[0], n, "" if n.endswith(".spdb") else ".zst")),
                    ("gifts", lambda n: "GameData/" + n), ("voices", lambda n: ("Sound/Data/Voice/%s.zst" % n) if n.endswith(".elf") else "Sound/" + n), ("scripts/bmap", lambda n: "Script/bmap/%s.zst" % n),
                    ("scripts/hub", lambda n: "Script/hub/%s.zst" % n),
                    ("models", lambda n: "Character/HD/%s/%s.zst" % (n.split(".")[0][3:], n))):
        d = os.path.join(py, sub)
        for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            out.append((os.path.join(d, n), fn(n)))
    return [(p, os.path.join(cc, rel), rel) for p, rel in out if os.path.exists(p)]


def main(runs):
    bad = 0
    for run in runs:
        n = 0
        for p, c, rel in pairs(run):
            src = c if os.path.exists(c) else None
            if src is None and rel.startswith("UI/Face/90"):
                print("%s: %s: the C++ edits made no %s" % (run, rel, rel))
                bad += 1
                continue
            a = load(p)
            b = load(src) if src else load(os.path.join(ROMFS, rel))
            n += 1
            if a != b:
                print("%s: %s differs" % (run, rel))
                bad += 1
        lines = {}
        for side in ("py", "cc"):
            with open(os.path.join(run, side + ".log"), encoding="utf-8") as fh:
                ls = [l.rstrip("\n") for l in fh if l.startswith("randomizer:") and not l.startswith(RUNTIME_ONLY)]
            lines[side] = sorted(ls)
        # the Python CLI also prints what the runtime leaves to other files (-v, --show); compare the runtime's lines
        missing = [l for l in lines["cc"] if l not in set(lines["py"])]
        if missing:
            print("%s: %d C++ log lines Python does not print, e.g. %s" % (run, len(missing), missing[0]))
            bad += 1
        print("%s: %d files and %d log lines compared" % (os.path.basename(run), n, len(lines["cc"])))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
