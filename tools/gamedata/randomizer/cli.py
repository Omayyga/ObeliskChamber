# SPDX-License-Identifier: GPL-3.0-or-later
"""The randomizer's command line (tools/gamedata/randomize_units.py runs it): given the seed and settings the game logged, it prints
the same randomizer lines and checksums as the runtime's log and writes the edited files.

    python -I tools/gamedata/randomize_units.py <romfs> --seed 1234 [--force Anh=Tro,Lin=Kou] [-o Person.bin] [--show SC00_04 SC00_05]
"""
import argparse
import hashlib
import os
import sys

from .common import fnv1a64
from .units import (POOL, Person, apply, asset_swaps, draw_kasumi, generals, kasumi_character, kasumi_line, kasumi_speaker,
                    make_mapping, mapping_lines, parse_force, show_placements, speaker_renames, summary_line)
from .diadems import (apply_diadems, apply_growth_diadems, apply_item_diadems, apply_skill_diadems, apply_skill_treasure, diadem_idents,
                      diadem_lines, diadem_name, draw_diadems, draw_treasure)
from .assets import (apply_assets, apply_outfits, assets_line, foot_line, generals_line, kasumi_eye_line, kasumi_eye_material,
                     kasumi_eye_paths, outfit_line, part3_line)
from .rigs import EYE_RIGS, KASUMI_FACE, KASUMI_FACE_UW, RIG_FILES, WHITE, kasumi_colours, kasumi_rig_file, rename_eye_slots
from .quotes import HUB_FILES, QUOTE_FILES, copy_lines, rewrite_speakers
from .martila import MARTILA_FILES, apply_assets as apply_martila_assets, apply_msbt as apply_martila_msbt, apply_profile
from .martila import assets_line as martila_assets_line, martila_look, msbt_line as martila_msbt_line, profile_line
from .martila import replacement as martila_replacement
from .voices import VOICE_DATA, VOICE_FILES, add_events, add_voice, events_line, voices_line


def diadems_main(a, person_data, look):
    """--diadems: print the draw and what the four files get; write -o (Person.bin) when there is no unit swap, --o-growth,
    --o-skill and --o-item. Returns the edited Person.bin."""
    treasure = draw_treasure(a.seed)
    draws = draw_diadems(a.seed, diadem_idents(look), treasure)
    print("\n".join(diadem_lines(a.seed, draws, treasure)))
    edited, n = apply_diadems(person_data, draws, treasure)
    print("randomizer: Person.bin: Diadems on %d records (fnv1a64 %016x)" % (n, fnv1a64(edited)))
    for name, fn, out in (("Growth", apply_growth_diadems, a.o_growth), ("Skill", apply_skill_diadems, a.o_skill)):
        with open(os.path.join(a.romfs, "GameData", name + ".bin"), "rb") as fh:
            d, what = fn(fh.read())
        print("randomizer: %s.bin: %s (fnv1a64 %016x)" % (
            name, "%d Diadem rows removed" % what if name == "Growth" else "%d display-only Diadems added" % len(what), fnv1a64(d)))
        if name == "Growth":
            a.growth_data = d           # the spells edit it further (spells_main writes --o-growth then)
        else:
            d, added, triggers = apply_skill_treasure(d, treasure)
            print("randomizer: Skill.bin: the treasures' %s: %d records added, %d lords' variants teach it (fnv1a64 %016x)" % (
                diadem_name(treasure), added, triggers, fnv1a64(d)))
            a.skill_data = d            # the personal skills add their copies
        if out and not (name == "Growth" and a.spells):
            with open(out, "wb") as fh:
                fh.write(d)
    with open(os.path.join(a.romfs, "GameData", "Item.bin"), "rb") as fh:
        item, n = apply_item_diadems(fh.read(), treasure)
    print("randomizer: Item.bin: the Drake's treasures give %s: %d relics changed (fnv1a64 %016x)" % (
        diadem_name(treasure), n, fnv1a64(item)))
    a.item_data = item                  # the spells and the shops edit it further
    if a.o_item:
        with open(a.o_item, "wb") as fh:
            fh.write(item)
    return edited


def spells_main(a, person_data, look):
    """--spells / --spell-uses: print what Growth.bin, Person.bin, Item.bin and the maps get (as the runtime logs it); write
    --o-growth, --o-item and --o-dispos. Returns the edited Person.bin."""
    from . import spells as rs
    kasumi = look is not None
    edited = person_data
    if a.spells:
        growth = getattr(a, "growth_data", None)
        if growth is None:
            with open(os.path.join(a.romfs, "GameData", "Growth.bin"), "rb") as fh:
                growth = fh.read()
        growth, lines = rs.apply_growth(growth, a.seed, a.spells, kasumi)
        print("\n".join(lines))
        a.growth_data = growth          # the classes remap its class plans
        if a.o_growth and not a.classes:
            with open(a.o_growth, "wb") as fh:
                fh.write(growth)
        edited, lines = rs.apply_person(person_data, a.seed, kasumi)
        print("\n".join(lines))
        a.spell_bosses = rs.boss_pids(person_data, kasumi)
        if not a.classes:           # with the classes, classes_main edits the maps (the spells first, then the classes)
            maps_main(a, a.spell_bosses, None)
    item = getattr(a, "item_data", None)
    if item is None:
        with open(os.path.join(a.romfs, "GameData", "Item.bin"), "rb") as fh:
            item = fh.read()
    item, lines = rs.apply_item(item, a.seed, a.spells, a.spell_uses)
    print("\n".join(lines))
    a.item_data = item                  # the shops edit it further
    if a.o_item and not a.shops:
        with open(a.o_item, "wb") as fh:
            fh.write(item)
    return edited


def drops_context(a, records=None):
    """--drops: what the enemy drops read (the vanilla Person.bin, Job.bin and Item.bin, the item pool); records: the classes'. Prints
    the pool line when no other part does (the runtime reads the pool once, for every part that uses it)."""
    from . import drops as rdr, classes as rc, items as ri

    def read(name):
        with open(os.path.join(a.romfs, "GameData", name), "rb") as fh:
            return fh.read()
    pool = ri.ItemPool(read("Item.bin"))
    if not (a.chests or a.shops or a.boxdrops or a.townitems or a.subquests or a.crates or a.gifts or a.mapchests or a.classes):
        print(ri.pool_line(pool))
    return rdr.People(read("Person.bin")), rc.Jobs(read("Job.bin")), rc.Weapons(read("Item.bin")), pool, records


def maps_main(a, bosses, classes, want=None, pool=None):
    """Every map (Dispos/*.bin): the bosses' spells (bosses: spells.boss_pids, or None) then their weapons (classes: (records, Jobs,
    Weapons) from classes_main, or None; want: arts.forced_kinds, the weapon types their forced arts need; pool: the item pool, for a
    magic-only unit's unusable weapon), then (--drops) the enemies' drops; print each part's line and write --o-dispos."""
    from . import spells as rs, classes as rc, drops as rdr
    drops = drops_context(a, classes[0] if classes else None) if a.drops else None
    root = os.path.join(a.romfs, "GameData", "Dispos")
    for name in sorted(os.listdir(root)):
        with open(os.path.join(root, name), "rb") as fh:
            d = fh.read()
        vanilla = d
        changed = False
        if bosses is not None:
            out, n = rs.apply_dispos(d, a.seed, bosses)
            if n:
                print(rs.dispos_line("Dispos/" + name, n, out))
                d, changed = out, True
        if classes is not None:
            out, counts = rc.apply_dispos(d, a.seed, *classes, name, want, pool)
            if any(counts):
                print(rc.dispos_line("Dispos/" + name, counts, out))
                d, changed = out, True
        if drops is not None:
            out, counts = rdr.apply_dispos(d, vanilla, a.seed, name, *drops)
            if any(counts):
                print(rdr.dispos_line("Dispos/" + name, counts, out))
                d, changed = out, True
        if changed and a.o_dispos:
            os.makedirs(a.o_dispos, exist_ok=True)
            with open(os.path.join(a.o_dispos, name), "wb") as fh:
                fh.write(d)


def classes_main(a, person_data, look):
    """--classes: print what Job.bin, Person.bin (and, with no --spells, Growth.bin's new spell lists) and the maps get; write --o-job,
    --o-growth and --o-dispos. Returns the edited Person.bin."""
    from . import spells as rs, classes as rc
    kasumi = look is not None

    def read(name):
        with open(os.path.join(a.romfs, "GameData", name), "rb") as fh:
            return fh.read()
    if not a.spells:
        # a magic class must have spells to attack with: the characters with no spell list get one (randomize_spells' new lists)
        growth = getattr(a, "growth_data", None) or read("Growth.bin")
        growth, lines = rs.apply_growth(growth, a.seed, "shuffle", kasumi, new_only=True)
        print("\n".join(lines))
        a.growth_data = growth
        person_data, lines = rs.apply_person(person_data, a.seed, kasumi, new_only=True)
        print("\n".join(lines))
    job, lines = rc.apply_job(read("Job.bin"))
    print("\n".join(lines))
    if a.o_job:
        with open(a.o_job, "wb") as fh:
            fh.write(job)
    jobs, weapons = rc.Jobs(read("Job.bin")), rc.Weapons(read("Item.bin"))
    from . import items as ri
    pool = ri.ItemPool(read("Item.bin"))   # a magic-only unit's unusable weapon becomes a random usable item
    if not (a.chests or a.shops or a.boxdrops or a.townitems or a.subquests or a.crates or a.gifts or a.mapchests):
        print(ri.pool_line(pool))          # the runtime reads the pool once, for every part that uses it
    edited, lines, records = rc.apply_person(person_data, a.seed, jobs, weapons, kasumi, pool)
    print("\n".join(lines))
    want = None
    if a.arts:          # the weapon types the bosses' forced arts are drawn in (the arts edit Person.bin after the classes)
        from . import arts as ra
        want = ra.forced_kinds(edited, a.seed, read("Job.bin"), read("Item.bin"), kasumi)
    maps_main(a, getattr(a, "spell_bosses", None) if a.spells else None, (records, jobs, weapons), want, pool)
    # the class plans (Growth.bin, a late edit in the runtime: after Person.bin, whose looks decide the draws)
    draws, shared = rc.plan_draws(person_data, a.seed, jobs, kasumi)
    growth, line = rc.apply_growth_plans(getattr(a, "growth_data", None) or read("Growth.bin"), draws, shared, jobs)
    print(line)
    a.growth_data = growth              # the personal skills edit it further
    if a.o_growth:
        with open(a.o_growth, "wb") as fh:
            fh.write(growth)
    return edited


def personal_main(a, person_data, look):
    """--personal: print what Person.bin and Growth.bin get (Growth.bin after Person.bin, as the runtime's late edit); write
    --o-growth. Returns the edited Person.bin."""
    from . import personal as rp

    def read(name):
        with open(os.path.join(a.romfs, "GameData", name), "rb") as fh:
            return fh.read()
    edited, lines, plan = rp.apply_person(person_data, a.seed, rp.mode_of(a.personal), rp.fit_of(a.personal_fit),
                                          read("Job.bin"), a.classes, look is not None)
    print("\n".join(lines))
    growth, line = rp.apply_growth(getattr(a, "growth_data", None) or read("Growth.bin"), plan)
    print(line)
    a.growth_data = growth
    if a.o_growth:
        with open(a.o_growth, "wb") as fh:
            fh.write(growth)
    skill, line = rp.apply_skill(getattr(a, "skill_data", None) or read("Skill.bin"))
    print(line)
    a.skill_data = skill                # the duels edit it further
    if a.o_skill:
        with open(a.o_skill, "wb") as fh:
            fh.write(skill)
    return edited


def arts_main(a, person_data, look):
    """--arts: print what Person.bin and Growth.bin get (Growth.bin after Person.bin, as the runtime's late edit) and the boost
    tutorial's script; write --o-growth and --o-scripts (hub/Hub_000_DIT.bin, decompressed). Returns the edited Person.bin."""
    from . import arts as ra

    def read(name):
        with open(os.path.join(a.romfs, "GameData", name), "rb") as fh:
            return fh.read()
    avoid = frozenset()
    if a.duels:         # the duels' arts are taught only there
        from . import duels as rd
        avoid = frozenset(rd.avoid_arts(a.seed, True))
    edited, lines, plan = ra.apply_person(person_data, a.seed, a.arts, read("Job.bin"), read("Item.bin"), a.classes, look is not None,
                                          avoid)
    print("\n".join(lines))
    growth, lines = ra.apply_growth(getattr(a, "growth_data", None) or read("Growth.bin"), a.seed, a.arts, plan, avoid)
    print("\n".join(lines))
    a.growth_data = growth
    if a.o_growth:
        with open(a.o_growth, "wb") as fh:
            fh.write(growth)
    import inspect_romfs
    with open(os.path.join(a.romfs, ra.TUTORIAL_SCRIPT + ".zst"), "rb") as fh:
        script = inspect_romfs.unzstd(fh.read())
    out, line = ra.apply_tutorial(script)
    print(line)
    if a.o_scripts and out != script:
        sub, name = ra.TUTORIAL_SCRIPT.split("/")[-2:]
        os.makedirs(os.path.join(a.o_scripts, sub), exist_ok=True)
        with open(os.path.join(a.o_scripts, sub, name), "wb") as fh:
            fh.write(out)
    return edited


def duels_main(a, person_data, look, mapping):
    """--duels: print the draws and what Person.bin, Skill.bin (after the other parts' edits), the duel maps and each language's
    SubQuest.msbt get; write --o-skill, --o-dispos and --o-msg (<language>_SubQuest.msbt, uncompressed). mapping: the unit swap's pairs
    (None with --no-units). Returns the edited Person.bin."""
    from . import duels as rd
    import inspect_romfs

    def read(name):
        with open(os.path.join(a.romfs, "GameData", name), "rb") as fh:
            return fh.read()
    vanilla = read("Person.bin")
    cands = rd.look_candidates(Person(vanilla), kasumi_character(look) if look else None, rd.dietrich_slot(mapping), mapping is not None)
    duels = rd.plan(a.seed, vanilla, read("Job.bin"), read("Item.bin"), rd.draw_looks(a.seed, cands), rd.draw_arts(a.seed, bool(a.arts)))
    print("\n".join(rd.duel_lines(a.seed, bool(a.arts), duels)))
    edited, line = rd.apply_person(person_data, duels)
    print(line)
    skill, line = rd.apply_skill(getattr(a, "skill_data", None) or read("Skill.bin"), duels)
    print(line)
    a.skill_data = skill
    if a.o_skill:
        with open(a.o_skill, "wb") as fh:
            fh.write(skill)
    for d in duels:
        name = d.map + ".bin"
        out, n = rd.apply_dispos(read(os.path.join("Dispos", name)), duels, name)
        if n:
            print(rd.dispos_line("Dispos/" + name, out))
            if a.o_dispos:
                os.makedirs(a.o_dispos, exist_ok=True)
                with open(os.path.join(a.o_dispos, name), "wb") as fh:
                    fh.write(out)
    msg_dir = os.path.join(a.romfs, "Msg")
    for lang in sorted(os.listdir(msg_dir)) if os.path.isdir(msg_dir) else []:
        path = os.path.join(msg_dir, lang, rd.MSG_FILE + ".msbt.zst")
        if not os.path.exists(path):
            continue
        with open(path, "rb") as fh:
            out, n = rd.apply_msbt(inspect_romfs.unzstd(fh.read()), duels)
        print("randomizer: Msg/%s/%s.msbt.zst: duels: %d lines name the drawn duelist" % (lang, rd.MSG_FILE, n))
        if a.o_msg and n:
            os.makedirs(a.o_msg, exist_ok=True)
            with open(os.path.join(a.o_msg, "%s_%s.msbt" % (lang, rd.MSG_FILE)), "wb") as fh:
                fh.write(out)
    return edited


def stats_main(a, person_data, look):
    """--stats / --growths: print what Person.bin gets. Returns the edited Person.bin."""
    from . import stats as rst
    with open(os.path.join(a.romfs, "GameData", "Job.bin"), "rb") as fh:
        job = fh.read()
    edited, lines = rst.apply_person(person_data, a.seed, rst.mode_of(a.stats), rst.mode_of(a.growths), job, a.classes,
                                     look is not None)
    print("\n".join(lines))
    return edited


def items_main(a):
    """--chests / --shops / --boxdrops / --townitems / --subquests / --crates: print the item pool, then each part's lines (as the runtime
    logs them)."""
    from . import items as ri
    with open(os.path.join(a.romfs, "GameData", "Item.bin"), "rb") as fh:
        pool = ri.ItemPool(fh.read())
    print(ri.pool_line(pool))
    if a.chests or a.boxdrops:
        hub_main(a, pool)
    if a.shops:
        item = getattr(a, "item_data", None)
        if item is None:
            with open(os.path.join(a.romfs, "GameData", "Item.bin"), "rb") as fh:
                item = fh.read()
        out, shops, counts = ri.apply_shops(item, a.seed, pool)
        print("\n".join(ri.shop_lines(shops, counts, out)))
        a.item_data = out                # the lords' own weapons' unbound copies are added to it (unbound_main)
        if a.o_item:
            with open(a.o_item, "wb") as fh:
                fh.write(out)
    if a.crates:                         # Item.bin again, after the shops' edit (the runtime's edit_crates)
        from . import crates as rcr
        item = getattr(a, "item_data", None)
        if item is None:
            with open(os.path.join(a.romfs, "GameData", "Item.bin"), "rb") as fh:
                item = fh.read()
        out, crates = rcr.apply_crates(item, a.seed, pool)
        print("\n".join(rcr.crate_lines(crates, out)))
        a.item_data = out
        if a.o_item:
            with open(a.o_item, "wb") as fh:
                fh.write(out)
    if a.boxdrops:
        with open(os.path.join(a.romfs, "GameData", "Dungeon.bin"), "rb") as fh:
            out, dungeons = ri.apply_boxes(fh.read(), a.seed, pool)
        print("\n".join(ri.box_lines(dungeons, out)))
        if a.o_dungeon:
            with open(a.o_dungeon, "wb") as fh:
                fh.write(out)
    if a.townitems:
        with open(os.path.join(a.romfs, "GameData", "Hub.bin"), "rb") as fh:
            out, lists = ri.apply_town_items(fh.read(), a.seed, pool)
        print("\n".join(ri.town_lines(lists, out)))
        if a.o_hub:
            with open(a.o_hub, "wb") as fh:
                fh.write(out)
    if a.subquests:
        from . import subquests as rq
        with open(os.path.join(a.romfs, "GameData", "Subquest.bin"), "rb") as fh:
            out, quests = rq.apply_subquests(fh.read(), a.seed, pool)
        print("\n".join(rq.subquest_lines(quests, out)))
        if a.o_subquest:
            with open(a.o_subquest, "wb") as fh:
                fh.write(out)


def unbound_main(a):
    """Every part that hands out items: Item.bin gets the unbound copies of the lords' own weapons the pool hands out (after the
    spells' and the shops' edits, as the runtime); write --o-item."""
    from . import items as ri
    item = getattr(a, "item_data", None)
    if item is None:
        with open(os.path.join(a.romfs, "GameData", "Item.bin"), "rb") as fh:
            item = fh.read()
    item, line = ri.apply_unbound(item)
    print(line)
    a.item_data = item
    if a.o_item:
        with open(a.o_item, "wb") as fh:
            fh.write(item)


def hub_main(a, pool):
    """--chests / --boxdrops: each HubDispos file's chests, then its fixed boxes (as the runtime logs them); write --o-hubdispos."""
    from . import items as ri
    root = os.path.join(a.romfs, "GameData", ri.HUB_DISPOS)
    for name in sorted(os.listdir(root)):
        with open(os.path.join(root, name), "rb") as fh:
            d = fh.read()
        rel, changed = "%s/%s" % (ri.HUB_DISPOS, name), False
        if a.chests:
            out, drawn, kept = ri.apply_chests(d, a.seed, pool, name)
            if drawn or kept:
                print(ri.chests_line(rel, drawn, kept, out))
            if drawn:
                d, changed = out, True
        if a.boxdrops:
            out, boxes = ri.apply_fixed_boxes(d, a.seed, pool, name)
            if boxes:
                print(ri.fixed_boxes_line(rel, boxes, out))
                d, changed = out, True
        if changed and a.o_hubdispos:
            os.makedirs(a.o_hubdispos, exist_ok=True)
            with open(os.path.join(a.o_hubdispos, name), "wb") as fh:
                fh.write(d)


def gifts_main(a, person_data):
    """--gifts / --mapchests: the scripts' listed constants (written to --o-scripts as <dir>/<name>.bin, decompressed), then the
    GameData tables' gifts (Growth.bin to --o-growth, the others to --o-gifts), as the runtime logs them. person_data: Person.bin as
    every other part left it (the receivers' classes)."""
    from . import gifts as rg, items as ri, classes as rc
    import inspect_romfs

    def read(name):
        with open(os.path.join(a.romfs, "GameData", name), "rb") as fh:
            return fh.read()
    item = read("Item.bin")
    g = rg.Gifts(ri.ItemPool(item), rc.Weapons(item), rc.Jobs(read("Job.bin")), person_data, item, a.classes)
    if not (a.chests or a.shops or a.boxdrops or a.townitems or a.subquests or a.crates):
        print(ri.pool_line(g.pool))     # the runtime reads the pool once, for every part that uses it
    for path, entries in rg.script_paths(a.mapchests, a.gifts):
        src = os.path.join(a.romfs, path + rg.SCRIPT_ZST)
        if not os.path.exists(src):
            continue
        with open(src, "rb") as fh:
            d = inspect_romfs.unzstd(fh.read())
        out, done = rg.apply_script(d, a.seed, g, path, entries)
        print(rg.script_line(path, done, out))
        if a.o_scripts and out != d:
            sub, name = path.split("/")[-2:]
            os.makedirs(os.path.join(a.o_scripts, sub), exist_ok=True)
            with open(os.path.join(a.o_scripts, sub, name), "wb") as fh:
                fh.write(out)
    if not a.gifts:
        return
    for name in rg.TABLE_FILES:
        d = getattr(a, "growth_data", None) if name == rg.GROWTH else None
        d = d or read(name)
        out, done = rg.apply_table_file(d, a.seed, g, name)
        print(rg.table_line(name, done, out))
        if name == rg.GROWTH:
            a.growth_data = out
            if a.o_growth:
                with open(a.o_growth, "wb") as fh:
                    fh.write(out)
        elif a.o_gifts and out != d:
            os.makedirs(a.o_gifts, exist_ok=True)
            with open(os.path.join(a.o_gifts, name), "wb") as fh:
                fh.write(out)


def damaged_files(romfs):
    """["<path>: <what is wrong>"] of the dump's files this command may read that cannot be read: the GameData tables, and the
    compressed scripts, messages, portraits and voice events that do not decompress."""
    import gamedata_bin
    import inspect_romfs
    out = []
    for sub in ("GameData", "Script", "Msg", os.path.join("UI", "Face"), os.path.join("Sound", "Data", "Voice")):
        for folder, _, names in os.walk(os.path.join(romfs, sub)):
            for name in sorted(names):
                if not name.endswith(".bin" if sub == "GameData" else ".zst"):
                    continue
                if sub == "GameData" and os.path.relpath(folder, os.path.join(romfs, sub)) not in (".", "Dispos", "HubDispos"):
                    continue            # GameData/Gmap/Data.bin is no table file, and is not read
                path = os.path.join(folder, name)
                with open(path, "rb") as fh:
                    data = fh.read()
                why = None
                try:
                    if sub == "GameData":
                        b = gamedata_bin.GameDataBin(data)
                        b.tables()
                        if b.bad_tables:
                            why = "table %s does not fit the file" % ", ".join(b.bad_tables)
                    elif data[:4] != inspect_romfs.ZSTD_MAGIC:
                        why = "not a zstd frame"
                    else:
                        inspect_romfs.unzstd(data)
                except Exception as e:      # whatever the reader or the decompressor raises
                    why = str(e) or type(e).__name__
                if why:
                    out.append("%s: %s" % (os.path.relpath(path, romfs).replace(os.sep, "/"), why))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("romfs", help="the RomFS folder (with GameData/Person.bin)")
    ap.add_argument("--seed", type=int, required=True, help="the [fefw] randomize_seed the game logged")
    ap.add_argument("--force", default="", help="as [fefw] randomize_force, e.g. Anh=Tro,Lin=Kou")
    ap.add_argument("--eshmel", choices=["off", "on", "hood"], default="off",
                    help="as [fefw] randomize_eshmel: the second Eshmel in the pool (hood: always the easter egg)")
    ap.add_argument("-o", help="write the edited Person.bin here")
    ap.add_argument("--o-assets", help="write the edited AssetTable.bin here")
    ap.add_argument("--o-profile", help="write the edited Profile.bin here (Martila's profile, when Maria's slot is replaced)")
    ap.add_argument("--show", nargs="*", default=[], help="Dispos files (SC00_05) whose placements to list with their new look")
    ap.add_argument("--o-msg", help="write each language's Levelup.msbt, Die.msbt and hub files (HUB_FILES) with the speakers rewritten "
                                    "and the second Eshmel's lines, the Martila files (MARTILA_FILES) that changed (and with --duels its "
                                    "SubQuest.msbt) here, as <language>_<name>.msbt, uncompressed")
    ap.add_argument("--o-voices", help="with the second Eshmel: write the voice lists (Sound/V_EN.bin, V_JP.bin) with her clips and the "
                                       "voice events (Sound/Data/Voice/data_sound_V_System_*.elf, uncompressed) with hers here")
    ap.add_argument("--o-models", help="with the hooded second Eshmel: write her glowing head's edited file (Character/HD/KsmF01) here, "
                                       "as HD_KsmF01.matb, uncompressed (its model is an exact copy)")
    ap.add_argument("--o-rigs", help="write the portrait rigs with their eye slots renamed (EYE_RIGS) here, as <n>.skel, uncompressed")
    ap.add_argument("--o-kasumi", help="write the second Eshmel's portrait rigs (UI/Face/900, 901) here, as 900.atlas, 900.bntx, "
                                       "900.skel, 900.spdb and the same for 901, uncompressed")
    ap.add_argument("--diadems", action="store_true", help="as [fefw] randomize_diadems = on")
    ap.add_argument("--no-units", action="store_true", help="as [fefw] randomize_units = off (with --diadems: the Diadems only)")
    ap.add_argument("--o-skill", help="with --diadems, --personal or --duels: write the edited Skill.bin here")
    ap.add_argument("--o-growth", help="with --diadems, --spells, --classes, --personal, --arts or --gifts: write the edited "
                                       "Growth.bin here")
    ap.add_argument("--spells", choices=["shuffle", "full"], help="as [fefw] randomize_spells (shuffle: within each tier; full: "
                                                                   "Full Rand.)")
    ap.add_argument("--spell-uses", action="store_true", help="as [fefw] randomize_spell_uses = on")
    ap.add_argument("--o-item", help="with --diadems, --spells, --spell-uses, --shops or --crates: write the edited Item.bin here")
    ap.add_argument("--o-dispos", help="with --spells, --classes, --duels or --drops: write each edited Dispos/*.bin here")
    ap.add_argument("--classes", action="store_true", help="as [fefw] randomize_classes = on")
    ap.add_argument("--o-job", help="with --classes: write the edited Job.bin here")
    modes = ["off", "shuffle", "redistribute", "random", "class"]
    ap.add_argument("--stats", choices=modes, default="off", help="as [fefw] randomize_stats (the bases)")
    ap.add_argument("--growths", choices=modes, default="off", help="as [fefw] randomize_growths")
    ap.add_argument("--personal", choices=["off", "shuffle", "random"], default="off", help="as [fefw] randomize_personal")
    ap.add_argument("--personal-fit", choices=["random", "class"], default="random", help="as [fefw] randomize_personal_fit")
    ap.add_argument("--arts", choices=["shuffle", "full"], help="as [fefw] randomize_arts (shuffle: within each tier; full: any art "
                                                                 "of the row's weapon)")
    ap.add_argument("--duels", action="store_true", help="as [fefw] randomize_duels = on")
    ap.add_argument("--chests", action="store_true", help="as [fefw] randomize_chests = on")
    ap.add_argument("--o-hubdispos", help="with --chests or --boxdrops: write each edited HubDispos/*.bin here")
    ap.add_argument("--shops", action="store_true", help="as [fefw] randomize_shops = on (writes --o-item)")
    ap.add_argument("--boxdrops", action="store_true", help="as [fefw] randomize_boxdrops = on")
    ap.add_argument("--o-dungeon", help="with --boxdrops: write the edited Dungeon.bin here")
    ap.add_argument("--townitems", action="store_true", help="as [fefw] randomize_townitems = on")
    ap.add_argument("--o-hub", help="with --townitems: write the edited Hub.bin here")
    ap.add_argument("--subquests", action="store_true", help="as [fefw] randomize_subquests = on")
    ap.add_argument("--drops", action="store_true", help="as [fefw] randomize_enemydrops = on")
    ap.add_argument("--crates", action="store_true", help="as [fefw] randomize_crates = on (writes --o-item)")
    ap.add_argument("--o-subquest", help="with --subquests: write the edited Subquest.bin here")
    ap.add_argument("--gifts", action="store_true", help="as [fefw] randomize_gifts = on")
    ap.add_argument("--mapchests", action="store_true", help="as [fefw] randomize_mapchests = on")
    ap.add_argument("--o-scripts", help="with --gifts, --mapchests or --arts: write each edited script here, as "
                                        "<bmap|hub>/<name>.bin, decompressed")
    ap.add_argument("--o-gifts", help="with --gifts: write the edited Facility.bin, Reward.bin and SideStory.bin here")
    ap.add_argument("-v", action="store_true", help="list every record changed")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        return run(a)
    except Exception as e:
        bad = damaged_files(a.romfs)     # only now: it reads the whole of those folders
        if not bad:
            raise
        sys.exit("randomizer: stopped (%s: %s), damaged files in the dump:\n%s" % (type(e).__name__, e, "\n".join("  " + x for x in bad)))


def run(a):
    """What main() does with its arguments."""
    with open(os.path.join(a.romfs, "GameData", "Person.bin"), "rb") as fh:
        data = fh.read()
    person = Person(data)
    if a.no_units:
        edited = data
        if a.diadems:
            edited = diadems_main(a, edited, None)
        if a.spells or a.spell_uses:
            edited = spells_main(a, edited, None)
        if a.classes:
            edited = classes_main(a, edited, None)
        if a.stats != "off" or a.growths != "off":
            edited = stats_main(a, edited, None)
        if a.personal != "off":
            edited = personal_main(a, edited, None)
        if a.arts:
            edited = arts_main(a, edited, None)
        if a.duels:
            edited = duels_main(a, edited, None, None)
        if a.drops and not a.spells and not a.classes:
            maps_main(a, None, None)
        if a.chests or a.shops or a.boxdrops or a.townitems or a.subquests or a.crates:
            items_main(a)
        if a.gifts or a.mapchests:
            gifts_main(a, edited)
        if a.chests or a.shops or a.boxdrops or a.townitems or a.subquests or a.crates or a.gifts or a.mapchests or a.drops:
            unbound_main(a)
        if a.o:
            with open(a.o, "wb") as fh:
                fh.write(edited)
        return 0
    force, warn = parse_force(a.force)
    look = draw_kasumi(a.seed, a.eshmel == "hood") if a.eshmel != "off" else None
    mapping, warn2 = make_mapping(person, a.seed, POOL, force, kasumi_character(look) if look else None)
    for w in warn + warn2:
        print("warning: " + w, file=sys.stderr)
    edited, changed, skipped = apply(data, mapping)
    print("\n".join(mapping_lines(a.seed, mapping)))
    if look:
        print(kasumi_line(look))
    print(summary_line(changed, skipped, edited))
    if a.v:
        for key, what in changed:
            print("  %s: %s" % (key, ", ".join(what)))
        for key in skipped:
            print("  %s: left as it is (no model of its own)" % key)
    if a.show:
        show_placements(a.romfs, a.show, person, edited)
    if a.diadems:
        edited = diadems_main(a, edited, look)
    if a.spells or a.spell_uses:
        edited = spells_main(a, edited, look)
    if a.classes:
        edited = classes_main(a, edited, look)
    if a.stats != "off" or a.growths != "off":
        edited = stats_main(a, edited, look)
    if a.personal != "off":
        edited = personal_main(a, edited, look)
    if a.arts:
        edited = arts_main(a, edited, look)
    if a.duels:
        edited = duels_main(a, edited, look, mapping)
    if a.drops and not a.spells and not a.classes:
        maps_main(a, None, None)
    if a.chests or a.shops or a.boxdrops or a.townitems or a.subquests or a.crates:
        items_main(a)
    if a.gifts or a.mapchests:
        gifts_main(a, edited)
    if a.chests or a.shops or a.boxdrops or a.townitems or a.subquests or a.crates or a.gifts or a.mapchests or a.drops:
        unbound_main(a)
    assets = os.path.join(a.romfs, "GameData", "AssetTable.bin")
    martila, martila_face = None, None
    if os.path.exists(assets):
        with open(assets, "rb") as fh:
            vanilla_assets = fh.read()
        edited_assets, changes = apply_assets(vanilla_assets, swaps=asset_swaps(mapping), kasumi=look, generals=generals(data, mapping))
        print(part3_line(changes))
        print(generals_line(changes))
        print(foot_line(changes))
        print(assets_line(changes, edited_assets))
        edited_assets, outfits = apply_outfits(edited_assets)       # class outfits, on what the steps above left
        print(outfit_line(outfits, edited_assets))
        martila = martila_replacement(mapping)                        # Martila: Mahna's Part 3 look, her replacement's as Martila
        edited_assets, martila_changes = apply_martila_assets(edited_assets, martila.aid if martila else None)
        print(martila_assets_line(martila_changes, edited_assets))
        martila_face = martila_look(edited_assets, martila.aid) if martila else None
        if a.o_assets:
            with open(a.o_assets, "wb") as fh:
                fh.write(edited_assets)
    if look is not None and look.hood:     # her glowing head in a class (assets.py OUTFIT_EYES): copies the runtime makes
        import inspect_romfs
        for dst, src in kasumi_eye_paths().items():
            if dst.endswith(".bfres.zst") or not os.path.exists(os.path.join(a.romfs, src)):     # the model: copied as it is
                continue
            with open(os.path.join(a.romfs, src), "rb") as fh:
                d = inspect_romfs.unzstd(fh.read())
            out, n = kasumi_eye_material(d)
            print(kasumi_eye_line(dst, n, out))
            if a.o_models:
                os.makedirs(a.o_models, exist_ok=True)
                with open(os.path.join(a.o_models, os.path.basename(dst)[:-len(".zst")]), "wb") as fh:
                    fh.write(out)
    if martila_face is not None:
        profile = os.path.join(a.romfs, "GameData", "Profile.bin")
        if os.path.exists(profile):
            with open(profile, "rb") as fh:
                edited_profile, changed_profile = apply_profile(fh.read(), martila.mpid)
            print(profile_line(changed_profile, martila.mpid, edited_profile))
            if a.o_profile and changed_profile:
                with open(a.o_profile, "wb") as fh:
                    fh.write(edited_profile)
    renames = speaker_renames(mapping)
    speaker = kasumi_speaker(mapping) if look else None     # the second Eshmel's lines (her voice code's) name the slot that wears her
    msg_dir = os.path.join(a.romfs, "Msg")
    for lang in sorted(os.listdir(msg_dir)) if os.path.isdir(msg_dir) else []:
        for name in QUOTE_FILES + HUB_FILES + [n for n in MARTILA_FILES if n not in QUOTE_FILES + HUB_FILES]:
            path = os.path.join(msg_dir, lang, name + ".msbt.zst")
            quotes = name in QUOTE_FILES + HUB_FILES
            if not os.path.exists(path) or not (quotes or martila_face is not None):
                continue
            import inspect_romfs
            with open(path, "rb") as fh:
                msbt = inspect_romfs.unzstd(fh.read())
            edited_msbt = msbt
            if quotes:
                edited_msbt, n_lines = rewrite_speakers(msbt, renames, name in HUB_FILES)
                print("randomizer: Msg/%s/%s.msbt.zst: %d quote lines name the unit that wears their look" % (lang, name, n_lines))
            if martila_face is not None and name in MARTILA_FILES:
                edited_msbt, n_lines, n_faces = apply_martila_msbt(edited_msbt, martila_face)
                print(martila_msbt_line("Msg/%s/%s.msbt.zst" % (lang, name), n_lines, n_faces, martila_face))
                if not quotes and not n_lines:
                    continue
            if speaker is not None and quotes:
                edited_msbt, n_lines = copy_lines(edited_msbt, look.eshmel_voice(), look.voice(), speaker)
                if n_lines:
                    print("randomizer: Msg/%s/%s.msbt.zst: %d lines of %s copied as %s, said by %s"
                          % (lang, name, n_lines, look.eshmel_voice(), look.voice(), speaker))
            if a.o_msg:
                os.makedirs(a.o_msg, exist_ok=True)
                with open(os.path.join(a.o_msg, "%s_%s.msbt" % (lang, name)), "wb") as fh:
                    fh.write(edited_msbt)
    for name in VOICE_FILES if look else []:
        path = os.path.join(a.romfs, "Sound", name + ".bin")
        if not os.path.exists(path):
            continue
        with open(path, "rb") as fh:
            edited_voices, n_clips = add_voice(fh.read(), look.eshmel_voice(), look.voice())
        print(voices_line(name, look.eshmel_voice(), look.voice(), n_clips))
        if a.o_voices:
            os.makedirs(a.o_voices, exist_ok=True)
            with open(os.path.join(a.o_voices, name + ".bin"), "wb") as fh:
                fh.write(edited_voices)
    voice_dir = os.path.join(a.romfs, "Sound", "Data", "Voice")
    for name in sorted(os.listdir(voice_dir)) if look and os.path.isdir(voice_dir) else []:
        if not (name.startswith(VOICE_DATA) and name.endswith(".elf.zst")):
            continue
        import inspect_romfs
        with open(os.path.join(voice_dir, name), "rb") as fh:
            edited_events, n_events = add_events(inspect_romfs.unzstd(fh.read()), look.eshmel_voice(), look.voice())
        if n_events == (0, 0):
            continue
        print(events_line(name, look.eshmel_voice(), look.voice(), n_events))
        if a.o_voices:
            os.makedirs(a.o_voices, exist_ok=True)
            with open(os.path.join(a.o_voices, name[:-4]), "wb") as fh:
                fh.write(edited_events)
    if look and os.path.exists(assets):
        import inspect_romfs
        colours = kasumi_colours(vanilla_assets, look)
        src = look.rig()
        rig = {}
        for kind in RIG_FILES:
            with open(os.path.join(a.romfs, "UI", "Face", src, src + "." + kind), "rb") as fh:
                rig[kind] = inspect_romfs.unzstd(fh.read()) if kind.endswith(".zst") else fh.read()
        for dst, uw in ((KASUMI_FACE, False), (KASUMI_FACE_UW, True)):
            for kind in RIG_FILES:
                # the Underworld rig: her colours in the texture, the tinted slots white, the clip end markers collapsed
                if uw and kind == "skel.zst":
                    edited_file, note = kasumi_rig_file(kind, rig[kind], src, [WHITE] * 3, dst, True)
                else:
                    edited_file, note = kasumi_rig_file(kind, rig[kind], src, colours, dst, False,
                                                        (rig["atlas.zst"], rig["skel.zst"], ("default", look.face_skin()))
                                                        if uw and kind == "bntx.zst" else None)
                print("randomizer: UI/Face/%s/%s.%s: from %s: %s" % (dst, dst, kind, src, note))
                if a.o_kasumi and edited_file is not None:
                    os.makedirs(a.o_kasumi, exist_ok=True)
                    with open(os.path.join(a.o_kasumi, dst + "." + kind.replace(".zst", "")), "wb") as fh:
                        fh.write(edited_file)
    for n in EYE_RIGS:
        path = os.path.join(a.romfs, "UI", "Face", n, n + ".skel.zst")
        if not os.path.exists(path):
            continue
        import inspect_romfs
        with open(path, "rb") as fh:
            skel = inspect_romfs.unzstd(fh.read())
        edited_skel, renames = rename_eye_slots(skel)
        print("randomizer: UI/Face/%s/%s.skel.zst: %s" % (n, n, ", ".join("%s -> %s" % x for x in renames) or "left as it is"))
        if a.o_rigs:
            os.makedirs(a.o_rigs, exist_ok=True)
            with open(os.path.join(a.o_rigs, n + ".skel"), "wb") as fh:
                fh.write(edited_skel)
    if a.o:
        with open(a.o, "wb") as fh:
            fh.write(edited)
        print("wrote %s (sha256 %s)" % (a.o, hashlib.sha256(edited).hexdigest()))


if __name__ == "__main__":
    main()
