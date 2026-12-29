"""The randomizer's command line: prints the same lines as the game's log and writes the edited files."""
import argparse
import hashlib
import os
import sys

import gamedata_bin
import inspect_romfs

from . import (arts as ra, classes as rc, crates as rcr, drops as rdr, duels as rd, gifts as rg, items as ri, personal as rp,
               searches as rse, spells as rs, stats as rst, subquests as rq)
from .common import fnv1a64
from .units import (POOL, STAND_IDENT, Person, apply, asset_swaps, draw_kasumi, generals, kasumi_character, kasumi_line, kasumi_speaker,
                    make_mapping, mapping_lines, parse_force, show_placements, speaker_renames, summary_line)
from .diadems import (apply_diadems, apply_growth_diadems, apply_item_diadems, apply_skill_diadems, apply_skill_treasure, diadem_lines, diadem_name, draw_diadems, draw_treasure)
from .assets import (apply_assets, apply_outfits, assets_line, foot_line, generals_line, kasumi_eye_line, kasumi_eye_material,
                     kasumi_eye_paths, outfit_line, part3_line)
from .rigs import EYE_RIGS, RIG_FILES, WHITE, kasumi_colours, kasumi_rig_file, rename_eye_slots
from .quotes import HUB_FILES, QUOTE_FILES, copy_lines, rewrite_speakers
from .martila import MARTILA_FILES, apply_assets as apply_martila_assets, apply_msbt as apply_martila_msbt, apply_profile
from .martila import assets_line as martila_assets_line, martila_look, msbt_line as martila_msbt_line, profile_line
from .martila import replacement as martila_replacement
from .blaze import addLooks, applyLooks, applySets, blazeSwaps, fitMotions, looksLine, motionsLine, setsLine
from .titles import applyTitles, titlesLine, titleSwaps
from .texts import TEXT_FILES, addTexts, newTexts
from .place import (LANCE_LOOK, PLACE_MAP, add_person, add_profile, add_unit, addAll, addLance, classLine, drawClass, lanceLine, place_line,
                    places)
from .Randomise_Bal.Randomise_Bal import BAL_SCRIPT, addPeople, addRows, applyScript, balLine, drawFighters, scriptLine
from .voices import VOICE_DATA, VOICE_FILES, add_events, add_voice, events_line, voices_line


def load(romfs, *path):
    """Decompresses a .zst."""
    with open(os.path.join(romfs, *path), "rb") as fh:
        data = fh.read()
    return inspect_romfs.unzstd(data) if path[-1].endswith(".zst") else data


def write(data, out, *name):
    """Does nothing when the option was not given."""
    if out:
        path = os.path.join(out, *name)
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)


class Files:
    """The GameData files that several parts edit, one after the other."""

    def __init__(self, a):
        self.romfs, self.edited = a.romfs, {}
        self.out = {"Growth.bin": a.o_growth, "Item.bin": a.o_item, "Skill.bin": a.o_skill}
        self.placed = {}   # with my eshmel's slot; every part starts from these

    def vanilla(self, name):
        return self.placed[name] if name in self.placed else load(self.romfs, "GameData", *name.split("/"))

    def get(self, name):
        return self.edited[name] if name in self.edited else self.vanilla(name)

    def put(self, name, data):
        self.edited[name] = data
        write(data, self.out[name])


def item_parts(a):
    """The first part that is on prints the item pool's line, as the game logs it once."""
    return a.chests or a.shops or a.boxdrops or a.townitems or a.subquests or a.crates


def gift_parts(a):
    return a.gifts or a.mapchests


def diadems_main(a, files, person_data, extra):
    treasure = draw_treasure(a.seed)
    draws = draw_diadems(a.seed, POOL, treasure, extra)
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


def spells_main(a, files, person_data, extra):
    """Returns the edited Person.bin and the bosses whose spells are drawn again."""
    edited, bosses = person_data, None
    if a.spells:
        growth, lines = rs.apply_growth(files.get("Growth.bin"), a.seed, a.spells, extra)
        print("\n".join(lines))
        files.put("Growth.bin", growth)
        edited, lines = rs.apply_person(person_data, a.seed, extra)
        print("\n".join(lines))
        bosses = rs.boss_pids(person_data, extra)
        if not a.classes:
            maps_main(a, files, bosses, None)

    item, lines = rs.apply_item(files.get("Item.bin"), a.seed, a.spells, a.spell_uses)
    print("\n".join(lines))
    files.put("Item.bin", item)
    return edited, bosses


def drops_context(a, files, records=None):
    """The enemy drops are drawn from the vanilla files."""
    item = files.vanilla("Item.bin")
    pool = ri.ItemPool(item)
    if not (item_parts(a) or gift_parts(a) or a.classes):
        print(ri.pool_line(pool))
    return rdr.People(files.vanilla("Person.bin")), rc.Jobs(files.vanilla("Job.bin")), rc.Weapons(item), pool, records


def maps_main(a, files, bosses, classes, want=None, pool=None):
    """Each map: the bosses' spells, then their weapons, then the enemies' drops."""
    drops = drops_context(a, files, classes[0] if classes else None) if a.drops else None
    for name in sorted(os.listdir(os.path.join(a.romfs, "GameData", "Dispos"))):
        d = vanilla = files.vanilla("Dispos/" + name)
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
            files.edited["Dispos/" + name] = d
            write(d, a.o_dispos, name)


def classes_main(a, files, person_data, extra, bosses):
    if not a.spells:
        # >> a magic class needs spells, so characters without any get a list <<
        growth, lines = rs.apply_growth(files.get("Growth.bin"), a.seed, "shuffle", extra, new_only=True)
        print("\n".join(lines))
        files.put("Growth.bin", growth)
        person_data, lines = rs.apply_person(person_data, a.seed, extra, new_only=True)
        print("\n".join(lines))

    vanilla_job, vanilla_item = files.vanilla("Job.bin"), files.vanilla("Item.bin")
    job, lines = rc.apply_job(vanilla_job)
    print("\n".join(lines))
    write(job, a.o_job)
    jobs, weapons = rc.Jobs(vanilla_job), rc.Weapons(vanilla_item)
    pool = ri.ItemPool(vanilla_item)
    if not (item_parts(a) or gift_parts(a)):
        print(ri.pool_line(pool))

    edited, lines, records = rc.apply_person(person_data, a.seed, jobs, weapons, pool)
    print("\n".join(lines))
    # >> the bosses' forced arts need a weapon of their type <<
    want = ra.forced_kinds(edited, a.seed, vanilla_job, vanilla_item) if a.arts else None
    maps_main(a, files, bosses, (records, jobs, weapons), want, pool)
    # >> the class plans; after Person.bin, as its looks decide them <<
    draws, shared = rc.plan_draws(person_data, a.seed, jobs)
    growth, line = rc.apply_growth_plans(files.get("Growth.bin"), draws, shared, jobs)
    print(line)
    files.put("Growth.bin", growth)
    return edited


def stats_main(a, files, person_data):
    edited, lines = rst.apply_person(person_data, a.seed, rst.mode_of(a.stats), rst.mode_of(a.growths), files.vanilla("Job.bin"),
                                     a.classes)
    print("\n".join(lines))
    return edited


def personal_main(a, files, person_data, extra):
    edited, lines, plan = rp.apply_person(person_data, a.seed, rp.mode_of(a.personal), rp.fit_of(a.personal_fit),
                                          files.vanilla("Job.bin"), a.classes, extra)
    print("\n".join(lines))
    growth, line = rp.apply_growth(files.get("Growth.bin"), plan)
    print(line)
    files.put("Growth.bin", growth)

    skill, line = rp.apply_skill(files.get("Skill.bin"))
    print(line)
    files.put("Skill.bin", skill)
    return edited


def arts_main(a, files, person_data, extra):
    avoid = frozenset(rd.avoid_arts(a.seed, True)) if a.duels else frozenset()   # the duels' arts are taught only there
    edited, lines, plan = ra.apply_person(person_data, a.seed, a.arts, files.vanilla("Job.bin"), files.vanilla("Item.bin"), a.classes,
                                          extra, avoid)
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
    vanilla = files.vanilla("Person.bin")
    pooled = kasumi_character(look) if look else None
    cands = rd.look_candidates(Person(vanilla), pooled, rd.dietrich_slot(mapping), mapping is not None)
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
    pool = ri.ItemPool(files.vanilla("Item.bin"))
    print(ri.pool_line(pool))
    if a.chests or a.boxdrops:
        hub_main(a, pool)

    if a.shops:
        out, shops, counts = ri.apply_shops(files.get("Item.bin"), a.seed, pool)
        print("\n".join(ri.shop_lines(shops, counts, out)))
        files.put("Item.bin", out)
    if a.crates:   # after the shops, which edit Item.bin too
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


def searchesMain(a, files):
    out, spots, changed = rse.applySearches(files.vanilla("Gmap.bin"), a.seed)
    print("\n".join(rse.searchLines(spots, changed, out)))
    write(out, a.o_gmap)


def hub_main(a, pool):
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
    """person_data: as the other parts left it, since a gift weapon must fit its receiver."""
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


def parts_main(a, files, edited, look, mapping, extra):
    """Every part that is on, in the runtime's order."""
    bosses = None
    if a.diadems:
        edited = diadems_main(a, files, edited, extra)

    if a.spells or a.spell_uses:
        edited, bosses = spells_main(a, files, edited, extra)
    if a.classes:
        edited = classes_main(a, files, edited, extra, bosses)
    if a.stats != "off" or a.growths != "off":
        edited = stats_main(a, files, edited)
    if a.personal != "off":
        edited = personal_main(a, files, edited, extra)
    if a.arts:
        edited = arts_main(a, files, edited, extra)

    if a.duels:
        edited = duels_main(a, files, edited, look, mapping)
    if a.drops and not a.spells and not a.classes:   # otherwise the spells or the classes already did the maps
        maps_main(a, files, None, None)

    if item_parts(a):
        items_main(a, files)
    if a.searches:
        searchesMain(a, files)
    if gift_parts(a):
        gifts_main(a, files, edited)
    if item_parts(a) or gift_parts(a) or a.drops:
        # >> unbound copies of the lords' own weapons <<
        item, line = ri.apply_unbound(files.get("Item.bin"))
        print(line)
        files.put("Item.bin", item)
    return edited


def place_main(a, files, crowd):
    """Before every part; the map follows once the weapons are known."""
    for name, edit in (("Person.bin", add_person), ("Profile.bin", add_profile)):
        files.placed[name] = addAll(edit, files.vanilla(name), crowd)
        print(place_line(name, crowd, files.placed[name]))
    write(files.placed["Profile.bin"], a.o_profile)
    if stands(crowd):
        files.placed["AnimSet.bin"] = addLance(files.vanilla("AnimSet.bin"))
        print(lanceLine("AnimSet.bin", files.placed["AnimSet.bin"]))
        write(files.placed["AnimSet.bin"], a.o_animset)


def stands(crowd):
    return crowd[-1].ident == STAND_IDENT


def lance_main(files, assets):
    if "AnimSet.bin" not in files.placed:
        return assets
    assets, _ = addLooks(assets, [LANCE_LOOK])
    print(lanceLine("AssetTable.bin", assets))
    return assets


def place_classes_main(a, files, edited, look, crowd):
    ranks = a.classes or bool(a.spells) or bool(a.arts)
    if ranks or (look and not look.hood):
        jobs, weapons = rc.Jobs(files.vanilla("Job.bin")), rc.Weapons(files.vanilla("Item.bin"))
        for place in crowd:
            edited, job = drawClass(edited, a.seed, jobs, weapons, place, a.classes, ranks)
            if job:
                print(classLine(place, job, edited))
    return edited


def place_map_main(a, files, crowd):
    files.placed[PLACE_MAP] = addAll(add_unit, files.vanilla(PLACE_MAP), crowd)
    print(place_line(PLACE_MAP, crowd, files.placed[PLACE_MAP]))
    write(files.placed[PLACE_MAP], a.o_dispos, PLACE_MAP.split("/")[1])


def balMain(a, files, edited):
    jobs, weapons = rc.Jobs(files.vanilla("Job.bin")), rc.Weapons(files.vanilla("Item.bin"))
    fighters = drawFighters(edited, a.seed, jobs, weapons, a.classes)
    b = gamedata_bin.GameDataBin(edited)
    pids = {x.ident: b.key(x.rec) for x in fighters}
    edited = addPeople(edited, fighters)
    print(balLine("Person.bin", fighters, edited))
    rows = addRows(files.get(PLACE_MAP), fighters)
    print(balLine(PLACE_MAP, fighters, rows))
    write(rows, a.o_dispos, PLACE_MAP.split("/")[1])
    script = applyScript(load(a.romfs, BAL_SCRIPT + rg.SCRIPT_ZST), a.seed, pids)
    print(scriptLine(script))
    write(script, a.o_scripts, *BAL_SCRIPT.split("/")[-2:])
    return edited


def units_main(a, data, person, look):
    force, warn = parse_force(a.force)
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
    return edited, mapping


def assets_main(a, files, person, mapping, looks):
    """Returns the look Martila is shown in, or None."""
    face = None
    blazeSets = 0
    if os.path.exists(os.path.join(a.romfs, "GameData", "AnimSet.bin")):
        sets, blazeSets = applySets(files.vanilla("AnimSet.bin"))
        print(setsLine(blazeSets, sets))
        write(sets, a.o_animset)

    if os.path.exists(os.path.join(a.romfs, "GameData", "AssetTable.bin")):
        assets, changes = apply_assets(files.vanilla("AssetTable.bin"), swaps=asset_swaps(mapping), kasumi=looks,
                                       generals=generals(person.b.d, mapping))
        print(part3_line(changes))
        print(generals_line(changes))
        print(foot_line(changes))
        print(assets_line(changes, assets))

        assets, outfits = apply_outfits(assets)
        print(outfit_line(outfits, assets))

        martila = martila_replacement(mapping)
        assets, martila_changes = apply_martila_assets(assets, martila.aid if martila else None)
        print(martila_assets_line(martila_changes, assets))
        face = martila_look(assets, martila.aid) if martila else None

        if blazeSets:
            motions = fitMotions(lambda path: load(a.romfs, path))
            print(motionsLine(motions))
            for name, motion in motions.items():
                write(motion, a.o_motions, name + ".bfres")

            swaps = [s for s in blazeSwaps(mapping) if motions or not s[3]]
            assets, n = applyLooks(assets, swaps)
            print(looksLine(swaps, n, assets))
        assets = lance_main(files, assets)
        write(assets, a.o_assets)

    if os.path.exists(os.path.join(a.romfs, "GameData", "Profile.bin")):
        profile, rows = applyTitles(files.vanilla("Profile.bin"), titleSwaps(person, mapping))
        print(titlesLine(rows, profile))
        changed = False
        if face is not None:
            profile, changed = apply_profile(profile, martila.mpid)
            print(profile_line(changed, martila.mpid, profile))
        if rows or changed:
            write(profile, a.o_profile)
    return face


def kasumi_assets_main(a, files, looks):
    """Units off: only Kasumi's look, and with --bal the Underworld looks."""
    assets, changes = apply_assets(files.vanilla("AssetTable.bin"), kasumi=looks, others=False, undead=a.bal)
    if a.bal:
        print(part3_line(changes))
    print(assets_line(changes, assets))
    assets, outfits = apply_outfits(assets, [], [])
    print(outfit_line(outfits, assets))
    write(lance_main(files, assets), a.o_assets)


def kasumi_eyes_main(a):
    for dst, src in kasumi_eye_paths().items():
        if dst.endswith(".bfres.zst") or not os.path.exists(os.path.join(a.romfs, src)):
            continue
        out, n = kasumi_eye_material(load(a.romfs, src))
        print(kasumi_eye_line(dst, n, out))
        write(out, a.o_models, os.path.basename(dst)[:-len(".zst")])


def languages(romfs):
    folder = os.path.join(romfs, "Msg")
    return sorted(os.listdir(folder)) if os.path.isdir(folder) else []


def lines_main(a, mapping, look, martila_face):
    renames = speaker_renames(mapping)
    speaker = kasumi_speaker(mapping) if look else None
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


def texts_main(a):
    """Katarina's and my eshmel's names, and the titles."""
    for lang in languages(a.romfs):
        for name in TEXT_FILES:
            if not os.path.exists(os.path.join(a.romfs, "Msg", lang, name + ".msbt.zst")):
                continue
            msbt, n = addTexts(load(a.romfs, "Msg", lang, name + ".msbt.zst"), *newTexts(name, lang))
            print("randomizer: Msg/%s/%s.msbt.zst: %d texts added" % (lang, name, n))
            write(msbt, a.o_msg, "%s_%s.msbt" % (lang, name))


def voices_main(a, looks):
    codes = list(dict.fromkeys((k.eshmel_voice(), k.voice()) for k in looks))
    for name in VOICE_FILES:
        if not os.path.exists(os.path.join(a.romfs, "Sound", name + ".bin")):
            continue
        out = load(a.romfs, "Sound", name + ".bin")
        for src, dst in codes:
            out, n = add_voice(out, src, dst)
            print(voices_line(name, src, dst, n))
        write(out, a.o_voices, name + ".bin")

    folder = os.path.join(a.romfs, "Sound", "Data", "Voice")
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not (name.startswith(VOICE_DATA) and name.endswith(".elf.zst")):
            continue
        data = out = load(folder, name)
        for src, dst in codes:
            out, n = add_events(out, src, dst)
            if n != (0, 0):
                print(events_line(name, src, dst, n))
        if out != data:
            write(out, a.o_voices, name[:-len(".zst")])


def kasumi_rigs_main(a, files, look):
    colours = kasumi_colours(files.vanilla("AssetTable.bin"), look)
    src = look.rig()
    rig = {kind: load(a.romfs, "UI", "Face", src, src + "." + kind) for kind in RIG_FILES}

    for dst, uw in zip(look.faces(), (False, True)):
        for kind in RIG_FILES:
            # >> the Underworld rig: the colours go into the texture, the slots stay white <<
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
    for n in EYE_RIGS:
        if not os.path.exists(os.path.join(a.romfs, "UI", "Face", n, n + ".skel.zst")):
            continue
        out, renames = rename_eye_slots(load(a.romfs, "UI", "Face", n, n + ".skel.zst"))
        print("randomizer: UI/Face/%s/%s.skel.zst: %s" % (n, n, ", ".join("%s -> %s" % x for x in renames) or "left as it is"))
        write(out, a.o_rigs, n + ".skel")


def damaged_files(romfs):
    """What is wrong with each damaged file in the dump."""
    out = []
    for sub in ("GameData", "Script", "Msg", os.path.join("UI", "Face"), os.path.join("Sound", "Data", "Voice")):
        for folder, _, names in os.walk(os.path.join(romfs, sub)):
            for name in sorted(names):
                if not name.endswith(".bin" if sub == "GameData" else ".zst"):
                    continue
                if sub == "GameData" and os.path.relpath(folder, os.path.join(romfs, sub)) not in (".", "Dispos", "HubDispos"):
                    continue   # GameData/Gmap/Data.bin is not a table file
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
                except Exception as e:
                    why = str(e) or type(e).__name__

                if why:
                    out.append("%s: %s" % (os.path.relpath(path, romfs).replace(os.sep, "/"), why))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("romfs", help="the RomFS folder (with GameData/Person.bin)")
    ap.add_argument("--seed", type=int, required=True, help="the [rand] randomize_seed the game logged")
    ap.add_argument("--force", default="", help="as [rand] randomize_force, e.g. Anh=Tro,Lin=Kou")
    ap.add_argument("--eshmel", choices=["off", "on", "hood"], default="off",
                    help="as [rand] randomize_eshmel: the second Eshmel in the pool (hood: always hooded)")

    ap.add_argument("-o", help="write the edited Person.bin here")
    ap.add_argument("--o-assets", help="write the edited AssetTable.bin here")
    ap.add_argument("--o-animset", help="write the edited AnimSet.bin here (the Blaze Arts and lance animations)")
    ap.add_argument("--o-motions", help="write the Blaze Arts motions fitted to the other sex here, uncompressed")
    ap.add_argument("--o-profile", help="write the edited Profile.bin here (the titles; Martila's profile, when Maria's slot is replaced)")
    ap.add_argument("--show", nargs="*", default=[], help="Dispos files (SC00_05) whose placements to list with their new look")
    ap.add_argument("--o-msg", help="write each language's Levelup.msbt, Die.msbt and hub files (HUB_FILES) with the speakers rewritten "
                                    "and the second Eshmel's lines, Person.msbt and Roster.msbt with the new names and titles, the "
                                    "Martila files (MARTILA_FILES) that changed (and with --duels its SubQuest.msbt) here, as "
                                    "<language>_<name>.msbt, uncompressed")
    ap.add_argument("--o-voices", help="write the voice lists (Sound/V_EN.bin, V_JP.bin) with Kasumi's and the second Eshmel's clips and the "
                                       "voice events (Sound/Data/Voice/data_sound_V_System_*.elf, uncompressed) with theirs here")
    ap.add_argument("--o-models", help="write Kasumi's glowing head's edited file (Character/HD/KsmF01) here, "
                                       "as HD_KsmF01.matb, uncompressed (its model is an exact copy)")
    ap.add_argument("--o-rigs", help="write the portrait rigs with their eye slots renamed (EYE_RIGS) here, as <n>.skel, uncompressed")
    ap.add_argument("--o-kasumi", help="write the portrait rigs (UI/Face/900, 901; a random second Eshmel: 902, 903) here, as 900.atlas, 900.bntx, "
                                       "900.skel, 900.spdb and so on, uncompressed")

    ap.add_argument("--diadems", action="store_true", help="as [rand] randomize_diadems = on")
    ap.add_argument("--no-units", action="store_true", help="as [rand] randomize_units = off (with --diadems: the Diadems only)")
    ap.add_argument("--o-skill", help="with --diadems, --personal or --duels: write the edited Skill.bin here")
    ap.add_argument("--o-growth", help="with --diadems, --spells, --classes, --personal, --arts or --gifts: write the edited "
                                       "Growth.bin here")
    ap.add_argument("--spells", choices=["shuffle", "full"], help="as [rand] randomize_spells (shuffle: within each tier; full: "
                                                                   "Full Rand.)")
    ap.add_argument("--spell-uses", action="store_true", help="as [rand] randomize_spell_uses = on")
    ap.add_argument("--o-item", help="with --diadems, --spells, --spell-uses, --shops or --crates: write the edited Item.bin here")
    ap.add_argument("--o-dispos", help="with --spells, --classes, --duels or --drops: write each edited Dispos/*.bin here")

    ap.add_argument("--classes", action="store_true", help="as [rand] randomize_classes = on")
    ap.add_argument("--o-job", help="with --classes: write the edited Job.bin here")
    modes = ["off", "shuffle", "redistribute", "random", "class"]
    ap.add_argument("--stats", choices=modes, default="off", help="as [rand] randomize_stats (the bases)")
    ap.add_argument("--growths", choices=modes, default="off", help="as [rand] randomize_growths")
    ap.add_argument("--personal", choices=["off", "shuffle", "random"], default="off", help="as [rand] randomize_personal")
    ap.add_argument("--personal-fit", choices=["random", "class"], default="random", help="as [rand] randomize_personal_fit")
    ap.add_argument("--arts", choices=["shuffle", "full"], help="as [rand] randomize_arts (shuffle: within each tier; full: any art "
                                                                 "of the row's weapon)")

    ap.add_argument("--duels", action="store_true", help="as [rand] randomize_duels = on")
    ap.add_argument("--chests", action="store_true", help="as [rand] randomize_chests = on")
    ap.add_argument("--o-hubdispos", help="with --chests or --boxdrops: write each edited HubDispos/*.bin here")
    ap.add_argument("--shops", action="store_true", help="as [rand] randomize_shops = on (writes --o-item)")
    ap.add_argument("--boxdrops", action="store_true", help="as [rand] randomize_boxdrops = on")
    ap.add_argument("--o-dungeon", help="with --boxdrops: write the edited Dungeon.bin here")
    ap.add_argument("--townitems", action="store_true", help="as [rand] randomize_townitems = on")
    ap.add_argument("--o-hub", help="with --townitems: write the edited Hub.bin here")
    ap.add_argument("--subquests", action="store_true", help="as [rand] randomize_subquests = on")
    ap.add_argument("--drops", action="store_true", help="as [rand] randomize_enemydrops = on")
    ap.add_argument("--crates", action="store_true", help="as [rand] randomize_crates = on (writes --o-item)")
    ap.add_argument("--searches", action="store_true", help="as [rand] randomize_searches = on")
    ap.add_argument("--bal", action="store_true", help="as [rand] randomize_bal = on")
    ap.add_argument("--o-gmap", help="with --searches: write the edited Gmap.bin here")
    ap.add_argument("--o-subquest", help="with --subquests: write the edited Subquest.bin here")

    ap.add_argument("--gifts", action="store_true", help="as [rand] randomize_gifts = on")
    ap.add_argument("--mapchests", action="store_true", help="as [rand] randomize_mapchests = on")
    ap.add_argument("--o-scripts", help="with --gifts, --mapchests, --arts or --bal: write each edited script here, as "
                                        "<bmap|hub>/<name>.bin, decompressed")
    ap.add_argument("--o-gifts", help="with --gifts: write the edited Facility.bin, Reward.bin and SideStory.bin here")
    ap.add_argument("-v", action="store_true", help="list every record changed")

    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        return run(a)
    except Exception as e:
        bad = damaged_files(a.romfs)   # only now, as it reads whole folders
        if not bad:
            raise
        sys.exit("randomizer: stopped (%s: %s), damaged files in the dump:\n%s" % (type(e).__name__, e, "\n".join("  " + x for x in bad)))


def run(a):
    files = Files(a)
    look = draw_kasumi(a.seed, a.eshmel == "hood") if a.eshmel != "off" and not a.no_units else None
    crowd = places(look)
    looks = [place.look for place in crowd]
    place_main(a, files, crowd)
    data = files.vanilla("Person.bin")
    person = Person(data)   # a damaged one stops here
    edited, mapping = (data, None) if a.no_units else units_main(a, data, person, look)
    edited = place_classes_main(a, files, edited, look, crowd)
    place_map_main(a, files, crowd)
    edited = parts_main(a, files, edited, look, mapping, [place.ident for place in crowd])

    if a.bal:
        edited = balMain(a, files, edited)

    if a.no_units:
        kasumi_assets_main(a, files, looks)
    else:
        face = assets_main(a, files, person, mapping, looks)
        lines_main(a, mapping, look, face)
        eye_rigs_main(a)
    texts_main(a)
    voices_main(a, looks)
    for k in looks:
        kasumi_rigs_main(a, files, k)
    kasumi_eyes_main(a)
    write(edited, a.o)
    if a.o and not a.no_units:
        print("wrote %s (sha256 %s)" % (a.o, hashlib.sha256(edited).hexdigest()))


if __name__ == "__main__":
    main()
