# SPDX-License-Identifier: GPL-3.0-or-later
"""The randomizer's command line (tools/gamedata/randomize_units.py runs it): given the seed and settings the game logged, it prints
the same randomizer lines and checksums as the runtime's log and writes the edited files.

    python -I tools/gamedata/randomize_units.py <romfs> --seed 1234 [--force Anh=Tro,Lin=Kou] [-o Person.bin] [--show SC00_04 SC00_05]
"""
import argparse
import hashlib
import os
import sys

import gamedata_bin
import inspect_romfs

from . import (arts as ra, classes as rc, crates as rcr, drops as rdr, duels as rd, gifts as rg, items as ri, personal as rp,
               spells as rs, stats as rst, subquests as rq)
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


def load(romfs, *path):
    """A file of the dump, decompressed when it is a .zst."""
    with open(os.path.join(romfs, *path), "rb") as fh:
        data = fh.read()
    return inspect_romfs.unzstd(data) if path[-1].endswith(".zst") else data


def write(data, out, *name):
    """Writes an edited file to `out` (an --o-... option; nothing when it was not given), or to the file `name` in that folder."""
    if out:
        path = os.path.join(out, *name)
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)


class Files:
    """The GameData files several parts edit, as the parts so far have left them: each part gets a file, edits it and puts it back
    (which writes it to its --o-... option too), as the runtime's edits of one file follow each other."""

    def __init__(self, a):
        self.romfs, self.edited = a.romfs, {}
        self.out = {"Growth.bin": a.o_growth, "Item.bin": a.o_item, "Skill.bin": a.o_skill}

    def vanilla(self, name):
        return load(self.romfs, "GameData", name)

    def get(self, name):
        return self.edited[name] if name in self.edited else self.vanilla(name)

    def put(self, name, data):
        self.edited[name] = data
        write(data, self.out[name])


def item_parts(a):
    """A part of items_main is on. With gift_parts: who prints the item pool's line, which the runtime logs once for every part that
    draws from it (the first of items_main, gifts_main, classes_main and drops_context that is on)."""
    return a.chests or a.shops or a.boxdrops or a.townitems or a.subquests or a.crates


def gift_parts(a):
    return a.gifts or a.mapchests


def diadems_main(a, files, person_data, look):
    """--diadems: print the draw and what the four files get. Returns the edited Person.bin."""
    treasure = draw_treasure(a.seed)
    draws = draw_diadems(a.seed, diadem_idents(look), treasure)
    print("\n".join(diadem_lines(a.seed, draws, treasure)))
    edited, n = apply_diadems(person_data, draws, treasure)
    print("randomizer: Person.bin: Diadems on %d records (fnv1a64 %016x)" % (n, fnv1a64(edited)))
    growth, n = apply_growth_diadems(files.get("Growth.bin"))
    print("randomizer: Growth.bin: %d Diadem rows removed (fnv1a64 %016x)" % (n, fnv1a64(growth)))
    files.put("Growth.bin", growth)
    skill, added = apply_skill_diadems(files.get("Skill.bin"))
    print("randomizer: Skill.bin: %d display-only Diadems added (fnv1a64 %016x)" % (len(added), fnv1a64(skill)))
    skill, n, triggers = apply_skill_treasure(skill, treasure)
    print("randomizer: Skill.bin: the treasures' %s: %d records added, %d lords' variants teach it (fnv1a64 %016x)" % (
        diadem_name(treasure), n, triggers, fnv1a64(skill)))
    files.put("Skill.bin", skill)
    item, n = apply_item_diadems(files.get("Item.bin"), treasure)
    print("randomizer: Item.bin: the Drake's treasures give %s: %d relics changed (fnv1a64 %016x)" % (
        diadem_name(treasure), n, fnv1a64(item)))
    files.put("Item.bin", item)
    return edited


def spells_main(a, files, person_data, look):
    """--spells / --spell-uses: print what Growth.bin, Person.bin, Item.bin and (without the classes, which edit the maps after the
    spells) the maps get, as the runtime logs it. Returns the edited Person.bin and the bosses whose spells the maps draw again (None
    without --spells)."""
    kasumi = look is not None
    edited, bosses = person_data, None
    if a.spells:
        growth, lines = rs.apply_growth(files.get("Growth.bin"), a.seed, a.spells, kasumi)
        print("\n".join(lines))
        files.put("Growth.bin", growth)
        edited, lines = rs.apply_person(person_data, a.seed, kasumi)
        print("\n".join(lines))
        bosses = rs.boss_pids(person_data, kasumi)
        if not a.classes:
            maps_main(a, files, bosses, None)
    item, lines = rs.apply_item(files.get("Item.bin"), a.seed, a.spells, a.spell_uses)
    print("\n".join(lines))
    files.put("Item.bin", item)
    return edited, bosses


def drops_context(a, files, records=None):
    """--drops: what the enemy drops read (the vanilla Person.bin, Job.bin and Item.bin, the item pool); records: the classes'."""
    item = files.vanilla("Item.bin")
    pool = ri.ItemPool(item)
    if not (item_parts(a) or gift_parts(a) or a.classes):
        print(ri.pool_line(pool))
    return rdr.People(files.vanilla("Person.bin")), rc.Jobs(files.vanilla("Job.bin")), rc.Weapons(item), pool, records


def maps_main(a, files, bosses, classes, want=None, pool=None):
    """Every map (Dispos/*.bin): the bosses' spells (bosses: spells.boss_pids, or None) then their weapons (classes: (records, Jobs,
    Weapons) from classes_main, or None; want: arts.forced_kinds, the weapon types their forced arts need; pool: the item pool, for a
    magic-only unit's unusable weapon), then (--drops) the enemies' drops; print each part's line and write --o-dispos."""
    drops = drops_context(a, files, classes[0] if classes else None) if a.drops else None
    for name in sorted(os.listdir(os.path.join(a.romfs, "GameData", "Dispos"))):
        d = vanilla = load(a.romfs, "GameData", "Dispos", name)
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
        if changed:
            write(d, a.o_dispos, name)


def classes_main(a, files, person_data, look, bosses):
    """--classes: print what Job.bin, Person.bin (and, with no --spells, Growth.bin's new spell lists) and the maps get; write --o-job
    and --o-dispos. bosses: spells_main's. Returns the edited Person.bin."""
    kasumi = look is not None
    if not a.spells:
        # a magic class must have spells to attack with: the characters with no spell list get one (randomize_spells' new lists)
        growth, lines = rs.apply_growth(files.get("Growth.bin"), a.seed, "shuffle", kasumi, new_only=True)
        print("\n".join(lines))
        files.put("Growth.bin", growth)
        person_data, lines = rs.apply_person(person_data, a.seed, kasumi, new_only=True)
        print("\n".join(lines))
    vanilla_job, vanilla_item = files.vanilla("Job.bin"), files.vanilla("Item.bin")
    job, lines = rc.apply_job(vanilla_job)
    print("\n".join(lines))
    write(job, a.o_job)
    jobs, weapons = rc.Jobs(vanilla_job), rc.Weapons(vanilla_item)
    pool = ri.ItemPool(vanilla_item)       # a magic-only unit's unusable weapon becomes a random usable item
    if not (item_parts(a) or gift_parts(a)):
        print(ri.pool_line(pool))
    edited, lines, records = rc.apply_person(person_data, a.seed, jobs, weapons, kasumi, pool)
    print("\n".join(lines))
    # the weapon types the bosses' forced arts are drawn in (the arts edit Person.bin after the classes)
    want = ra.forced_kinds(edited, a.seed, vanilla_job, vanilla_item, kasumi) if a.arts else None
    maps_main(a, files, bosses, (records, jobs, weapons), want, pool)
    # the class plans (Growth.bin, a late edit in the runtime: after Person.bin, whose looks decide the draws)
    draws, shared = rc.plan_draws(person_data, a.seed, jobs, kasumi)
    growth, line = rc.apply_growth_plans(files.get("Growth.bin"), draws, shared, jobs)
    print(line)
    files.put("Growth.bin", growth)
    return edited


def stats_main(a, files, person_data, look):
    """--stats / --growths: print what Person.bin gets. Returns the edited Person.bin."""
    edited, lines = rst.apply_person(person_data, a.seed, rst.mode_of(a.stats), rst.mode_of(a.growths), files.vanilla("Job.bin"),
                                     a.classes, look is not None)
    print("\n".join(lines))
    return edited


def personal_main(a, files, person_data, look):
    """--personal: print what Person.bin, Growth.bin (after Person.bin, as the runtime's late edit) and Skill.bin get. Returns the
    edited Person.bin."""
    edited, lines, plan = rp.apply_person(person_data, a.seed, rp.mode_of(a.personal), rp.fit_of(a.personal_fit),
                                          files.vanilla("Job.bin"), a.classes, look is not None)
    print("\n".join(lines))
    growth, line = rp.apply_growth(files.get("Growth.bin"), plan)
    print(line)
    files.put("Growth.bin", growth)
    skill, line = rp.apply_skill(files.get("Skill.bin"))
    print(line)
    files.put("Skill.bin", skill)
    return edited


def arts_main(a, files, person_data, look):
    """--arts: print what Person.bin and Growth.bin get (Growth.bin after Person.bin, as the runtime's late edit) and the boost
    tutorial's script; write --o-scripts (hub/Hub_000_DIT.bin, decompressed). Returns the edited Person.bin."""
    avoid = frozenset(rd.avoid_arts(a.seed, True)) if a.duels else frozenset()      # the duels' arts are taught only there
    edited, lines, plan = ra.apply_person(person_data, a.seed, a.arts, files.vanilla("Job.bin"), files.vanilla("Item.bin"), a.classes,
                                          look is not None, avoid)
    print("\n".join(lines))
    growth, lines = ra.apply_growth(files.get("Growth.bin"), a.seed, a.arts, plan, avoid)
    print("\n".join(lines))
    files.put("Growth.bin", growth)
    script = load(a.romfs, ra.TUTORIAL_SCRIPT + ".zst")
    out, line = ra.apply_tutorial(script)
    print(line)
    if out != script:
        write(out, a.o_scripts, *ra.TUTORIAL_SCRIPT.split("/")[-2:])
    return edited


def duels_main(a, files, person_data, look, mapping):
    """--duels: print the draws and what Person.bin, Skill.bin (after the other parts' edits), the duel maps and each language's
    SubQuest.msbt get; write --o-dispos and --o-msg (<language>_SubQuest.msbt, uncompressed). mapping: the unit swap's pairs (None with
    --no-units). Returns the edited Person.bin."""
    vanilla = files.vanilla("Person.bin")
    cands = rd.look_candidates(Person(vanilla), kasumi_character(look) if look else None, rd.dietrich_slot(mapping), mapping is not None)
    duels = rd.plan(a.seed, vanilla, files.vanilla("Job.bin"), files.vanilla("Item.bin"), rd.draw_looks(a.seed, cands),
                    rd.draw_arts(a.seed, bool(a.arts)))
    print("\n".join(rd.duel_lines(a.seed, bool(a.arts), duels)))
    edited, line = rd.apply_person(person_data, duels)
    print(line)
    skill, line = rd.apply_skill(files.get("Skill.bin"), duels)
    print(line)
    files.put("Skill.bin", skill)
    for d in duels:
        name = d.map + ".bin"
        out, n = rd.apply_dispos(load(a.romfs, "GameData", "Dispos", name), duels, name)
        if n:
            print(rd.dispos_line("Dispos/" + name, out))
            write(out, a.o_dispos, name)
    for lang in languages(a.romfs):
        if not os.path.exists(os.path.join(a.romfs, "Msg", lang, rd.MSG_FILE + ".msbt.zst")):
            continue
        out, n = rd.apply_msbt(load(a.romfs, "Msg", lang, rd.MSG_FILE + ".msbt.zst"), duels)
        print("randomizer: Msg/%s/%s.msbt.zst: duels: %d lines name the drawn duelist" % (lang, rd.MSG_FILE, n))
        if n:
            write(out, a.o_msg, "%s_%s.msbt" % (lang, rd.MSG_FILE))
    return edited


def items_main(a, files):
    """--chests / --shops / --boxdrops / --townitems / --subquests / --crates: print the item pool, then each part's lines (as the runtime
    logs them)."""
    pool = ri.ItemPool(files.vanilla("Item.bin"))
    print(ri.pool_line(pool))
    if a.chests or a.boxdrops:
        hub_main(a, pool)
    if a.shops:
        out, shops, counts = ri.apply_shops(files.get("Item.bin"), a.seed, pool)
        print("\n".join(ri.shop_lines(shops, counts, out)))
        files.put("Item.bin", out)
    if a.crates:                         # Item.bin again, after the shops' edit (the runtime's edit_crates)
        out, crates = rcr.apply_crates(files.get("Item.bin"), a.seed, pool)
        print("\n".join(rcr.crate_lines(crates, out)))
        files.put("Item.bin", out)
    if a.boxdrops:
        out, dungeons = ri.apply_boxes(files.vanilla("Dungeon.bin"), a.seed, pool)
        print("\n".join(ri.box_lines(dungeons, out)))
        write(out, a.o_dungeon)
    if a.townitems:
        out, lists = ri.apply_town_items(files.vanilla("Hub.bin"), a.seed, pool)
        print("\n".join(ri.town_lines(lists, out)))
        write(out, a.o_hub)
    if a.subquests:
        out, quests = rq.apply_subquests(files.vanilla("Subquest.bin"), a.seed, pool)
        print("\n".join(rq.subquest_lines(quests, out)))
        write(out, a.o_subquest)


def hub_main(a, pool):
    """--chests / --boxdrops: each HubDispos file's chests, then its fixed boxes (as the runtime logs them); write --o-hubdispos."""
    for name in sorted(os.listdir(os.path.join(a.romfs, "GameData", ri.HUB_DISPOS))):
        d = load(a.romfs, "GameData", ri.HUB_DISPOS, name)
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
        if changed:
            write(d, a.o_hubdispos, name)


def gifts_main(a, files, person_data):
    """--gifts / --mapchests: the scripts' listed constants (written to --o-scripts as <dir>/<name>.bin, decompressed), then the
    GameData tables' gifts (Growth.bin, and the others to --o-gifts), as the runtime logs them. person_data: Person.bin as every other
    part left it (the receivers' classes)."""
    item = files.vanilla("Item.bin")
    g = rg.Gifts(ri.ItemPool(item), rc.Weapons(item), rc.Jobs(files.vanilla("Job.bin")), person_data, item, a.classes)
    if not item_parts(a):
        print(ri.pool_line(g.pool))
    for path, entries in rg.script_paths(a.mapchests, a.gifts):
        if not os.path.exists(os.path.join(a.romfs, path + rg.SCRIPT_ZST)):
            continue
        d = load(a.romfs, path + rg.SCRIPT_ZST)
        out, done = rg.apply_script(d, a.seed, g, path, entries)
        print(rg.script_line(path, done, out))
        if out != d:
            write(out, a.o_scripts, *path.split("/")[-2:])
    for name in rg.TABLE_FILES if a.gifts else []:
        d = files.get(name)
        out, done = rg.apply_table_file(d, a.seed, g, name)
        print(rg.table_line(name, done, out))
        if name == rg.GROWTH:
            files.put(name, out)
        elif out != d:
            write(out, a.o_gifts, name)


def parts_main(a, files, edited, look, mapping):
    """Every part that is on, in the runtime's order, with the unit swap or without it (look: the second Eshmel, mapping: the swap's
    pairs; both None without). edited: Person.bin as the swap left it. Returns Person.bin as the parts leave it."""
    bosses = None
    if a.diadems:
        edited = diadems_main(a, files, edited, look)
    if a.spells or a.spell_uses:
        edited, bosses = spells_main(a, files, edited, look)
    if a.classes:
        edited = classes_main(a, files, edited, look, bosses)
    if a.stats != "off" or a.growths != "off":
        edited = stats_main(a, files, edited, look)
    if a.personal != "off":
        edited = personal_main(a, files, edited, look)
    if a.arts:
        edited = arts_main(a, files, edited, look)
    if a.duels:
        edited = duels_main(a, files, edited, look, mapping)
    if a.drops and not a.spells and not a.classes:      # else the spells or the classes went through the maps, with the drops
        maps_main(a, files, None, None)
    if item_parts(a):
        items_main(a, files)
    if gift_parts(a):
        gifts_main(a, files, edited)
    if item_parts(a) or gift_parts(a) or a.drops:
        # the unbound copies of the lords' own weapons the pool hands out (after the spells' and the shops' edits, as the runtime)
        item, line = ri.apply_unbound(files.get("Item.bin"))
        print(line)
        files.put("Item.bin", item)
    return edited


def units_main(a, data, person):
    """The unit swap: print the pairs and what Person.bin gets. Returns the edited Person.bin, the pairs and the second Eshmel's look
    (None without --eshmel)."""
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
    return edited, mapping, look


def assets_main(a, files, data, mapping, look):
    """The unit swap's AssetTable.bin, the hooded second Eshmel's glowing head and Martila's profile; write --o-assets, --o-models and
    --o-profile. data: the vanilla Person.bin. Returns the look Martila's replacement plays her in, or None."""
    face = None
    if os.path.exists(os.path.join(a.romfs, "GameData", "AssetTable.bin")):
        assets, changes = apply_assets(files.vanilla("AssetTable.bin"), swaps=asset_swaps(mapping), kasumi=look,
                                       generals=generals(data, mapping))
        print(part3_line(changes))
        print(generals_line(changes))
        print(foot_line(changes))
        print(assets_line(changes, assets))
        assets, outfits = apply_outfits(assets)                 # class outfits, on what the steps above left
        print(outfit_line(outfits, assets))
        martila = martila_replacement(mapping)                  # Martila: Mahna's Part 3 look, her replacement's as Martila
        assets, martila_changes = apply_martila_assets(assets, martila.aid if martila else None)
        print(martila_assets_line(martila_changes, assets))
        face = martila_look(assets, martila.aid) if martila else None
        write(assets, a.o_assets)
    if look is not None and look.hood:     # her glowing head in a class (assets.py OUTFIT_EYES): copies the runtime makes
        for dst, src in kasumi_eye_paths().items():
            if dst.endswith(".bfres.zst") or not os.path.exists(os.path.join(a.romfs, src)):     # the model: copied as it is
                continue
            out, n = kasumi_eye_material(load(a.romfs, src))
            print(kasumi_eye_line(dst, n, out))
            write(out, a.o_models, os.path.basename(dst)[:-len(".zst")])
    if face is not None and os.path.exists(os.path.join(a.romfs, "GameData", "Profile.bin")):
        profile, changed = apply_profile(files.vanilla("Profile.bin"), martila.mpid)
        print(profile_line(changed, martila.mpid, profile))
        if changed:
            write(profile, a.o_profile)
    return face


def languages(romfs):
    folder = os.path.join(romfs, "Msg")
    return sorted(os.listdir(folder)) if os.path.isdir(folder) else []


def lines_main(a, mapping, look, martila_face):
    """The message files: the quotes' speakers, Martila's lines and the second Eshmel's; write --o-msg."""
    renames = speaker_renames(mapping)
    speaker = kasumi_speaker(mapping) if look else None     # the second Eshmel's lines (her voice code's) name the slot that wears her
    for lang in languages(a.romfs):
        for name in QUOTE_FILES + HUB_FILES + [n for n in MARTILA_FILES if n not in QUOTE_FILES + HUB_FILES]:
            file = name + ".msbt.zst"
            quotes = name in QUOTE_FILES + HUB_FILES
            if not os.path.exists(os.path.join(a.romfs, "Msg", lang, file)) or not (quotes or martila_face is not None):
                continue
            msbt = load(a.romfs, "Msg", lang, file)
            if quotes:
                msbt, n = rewrite_speakers(msbt, renames, name in HUB_FILES)
                print("randomizer: Msg/%s/%s: %d quote lines name the unit that wears their look" % (lang, file, n))
            if martila_face is not None and name in MARTILA_FILES:
                msbt, n, faces = apply_martila_msbt(msbt, martila_face)
                print(martila_msbt_line("Msg/%s/%s" % (lang, file), n, faces, martila_face))
                if not quotes and not n:
                    continue
            if speaker is not None and quotes:
                msbt, n = copy_lines(msbt, look.eshmel_voice(), look.voice(), speaker)
                if n:
                    print("randomizer: Msg/%s/%s: %d lines of %s copied as %s, said by %s"
                          % (lang, file, n, look.eshmel_voice(), look.voice(), speaker))
            write(msbt, a.o_msg, "%s_%s.msbt" % (lang, name))


def voices_main(a, look):
    """The second Eshmel's voice clips and voice events; write --o-voices."""
    for name in VOICE_FILES:
        if not os.path.exists(os.path.join(a.romfs, "Sound", name + ".bin")):
            continue
        out, n = add_voice(load(a.romfs, "Sound", name + ".bin"), look.eshmel_voice(), look.voice())
        print(voices_line(name, look.eshmel_voice(), look.voice(), n))
        write(out, a.o_voices, name + ".bin")
    folder = os.path.join(a.romfs, "Sound", "Data", "Voice")
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not (name.startswith(VOICE_DATA) and name.endswith(".elf.zst")):
            continue
        out, n = add_events(load(folder, name), look.eshmel_voice(), look.voice())
        if n != (0, 0):
            print(events_line(name, look.eshmel_voice(), look.voice(), n))
            write(out, a.o_voices, name[:-len(".zst")])


def kasumi_rigs_main(a, files, look):
    """The second Eshmel's portrait rigs (UI/Face/900 and 901, copies of Eshmel's); write --o-kasumi."""
    colours = kasumi_colours(files.vanilla("AssetTable.bin"), look)
    src = look.rig()
    rig = {kind: load(a.romfs, "UI", "Face", src, src + "." + kind) for kind in RIG_FILES}
    for dst, uw in ((KASUMI_FACE, False), (KASUMI_FACE_UW, True)):
        for kind in RIG_FILES:
            # the Underworld rig: her colours in the texture, the tinted slots white, the clip end markers collapsed
            if uw and kind == "skel.zst":
                out, note = kasumi_rig_file(kind, rig[kind], src, [WHITE] * 3, dst, True)
            else:
                out, note = kasumi_rig_file(kind, rig[kind], src, colours, dst, False,
                                            (rig["atlas.zst"], rig["skel.zst"], ("default", look.face_skin()))
                                            if uw and kind == "bntx.zst" else None)
            print("randomizer: UI/Face/%s/%s.%s: from %s: %s" % (dst, dst, kind, src, note))
            if out is not None:
                write(out, a.o_kasumi, dst + "." + kind.replace(".zst", ""))


def eye_rigs_main(a):
    """The portrait rigs whose eye slots are renamed (rigs.py EYE_RIGS); write --o-rigs."""
    for n in EYE_RIGS:
        if not os.path.exists(os.path.join(a.romfs, "UI", "Face", n, n + ".skel.zst")):
            continue
        out, renames = rename_eye_slots(load(a.romfs, "UI", "Face", n, n + ".skel.zst"))
        print("randomizer: UI/Face/%s/%s.skel.zst: %s" % (n, n, ", ".join("%s -> %s" % x for x in renames) or "left as it is"))
        write(out, a.o_rigs, n + ".skel")


def damaged_files(romfs):
    """["<path>: <what is wrong>"] of the dump's files this command may read that cannot be read: the GameData tables, and the
    compressed scripts, messages, portraits and voice events that do not decompress."""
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
    files = Files(a)
    data = files.vanilla("Person.bin")
    person = Person(data)       # a damaged one stops here, with the unit swap or without
    edited, mapping, look = (data, None, None) if a.no_units else units_main(a, data, person)
    edited = parts_main(a, files, edited, look, mapping)
    if not a.no_units:
        face = assets_main(a, files, data, mapping, look)
        lines_main(a, mapping, look, face)
        if look:
            voices_main(a, look)
            if os.path.exists(os.path.join(a.romfs, "GameData", "AssetTable.bin")):
                kasumi_rigs_main(a, files, look)
        eye_rigs_main(a)
    write(edited, a.o)
    if a.o and not a.no_units:
        print("wrote %s (sha256 %s)" % (a.o, hashlib.sha256(edited).hexdigest()))


if __name__ == "__main__":
    main()
