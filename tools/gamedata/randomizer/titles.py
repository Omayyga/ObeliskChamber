"""Character titles: each slot shows its replacement's title, at the same part of the story.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_titles.cpp.

    own titles   change with the story, as in the game; a slot with fewer steps shows fewer of them
    set titles   for whoever has none in the game, the second Eshmel, Mahna and Castor: one for the whole game
"""
import gamedata_bin
import gamedata_edit

from .common import fnv1a64
from .units import KASUMI_IDENT

F_PROFILE = "プロフィール"   # [profile]; the table has the same name
F_TERMS, F_GROUP, F_TITLE = "条件", "グループ識別子", "肩書"   # [conditions], [group identifier], [title]; the first goes on with a note
NO_TITLE = "MID_Roster_Position_Ann_003"   # the game's own blank one

PROLOGUE, PART1, PART2, PART3, CLEARED = range(5)

# >> Maｄ is Mandalan; KsmHood is the hooded second Eshmel <<
SET_TITLES = {
    "Sot": "The Beginning", "Fot": "Voice upon the Peak", "Juf": "Keeper of Death and Night", "Dag": "The Great", "Lyr": "The Beckoner",
    "Ish": "Lady of Lilies", "Jun": "Giver of Fertility", "Smi": "Spell-Scholar", "Cla": "Spark of the Forge", "Car": "Patron-Huntress",
    "Cle": "Agarthan Schemer", "Mys": "Envoy of Agartha", "Gra": "Former King of Brezarant", "Nom": "High Priest of Credna's Temple",
    "Cir": "Chiara's Brother", "Che": "Churness's Sister", "Shi": "The Reaper", "Hyo": "Guardian of the Compass",
    "Gan": "Agarthan Deserter", "Gil": "King of Arago", "Zen": "Captain of Nuwa", "Znz": "Miracle Painter",
    "Kar": "Gloomy Temple Attendant", "Bou": "Loretta's Strict Mentor", "Day": "Prince of Saramis", "Baa": "Chief of the Har Hali",
    "Bjo": "The Magnificent", "Bol": "Invader of Cydonia", "Lec": "Captain of the King's Guard", "Maｄ": "Merchant of Two Faces",
    "Ara": "The Upright", "Hno": "Red-Ray", "Lin": "The Baneful Knight", "Ban": "The Swashbuckler King", "Bre": "Dust-Rage",
    "Qui": "Viceroy of Cydonia", "Dra": "The Pirate King", "Coh": "The Peerless Bard", "Mhm": "Founder of Saramis",
    "Ver": "Arena Commissioner", "Gab": "Prison Guard", "Orp": "Steward of Solomon", "Kat": "The Grand Oracle", "Han": "The Grand Oracle",
    "Mna": "Virtuosa of Heaven and Earth", "Ksm": 'The "Promised" One', "KsmHood": "Developer of Fortuna",
}
TITLE_LABELS = {i: "MID_RandTitle_" + i.replace("ｄ", "d") for i in SET_TITLES}
TITLE_LABELS["Cas"] = "MID_Roster_Position_Cas_005"   # Windstorm; in the game, unused
TITLE_ANCHOR = "MID_Roster_Position_Mar_001"   # Mars's title; ours are texts like it


class Row:
    def __init__(self, at, own, terms, title):
        self.at, self.own, self.terms, self.title = at, own, terms, title
        self.part = PROLOGUE


def titleSwaps(person, mapping):
    """(the slot's profile, the replacement's, the replacement's set title) of every replaced slot."""
    f = person.t.field(F_PROFILE).off
    out = []
    for o, r in mapping:
        slot = person.b.string(o.rec + f)
        if o.ident == r.ident or not slot:
            continue
        ident = KASUMI_IDENT + "Hood" if r.look is not None and r.look.hood else r.ident
        out.append((slot, person.b.string(r.rec + f) if r.rec is not None else None, TITLE_LABELS.get(ident)))
    return out


def storyPart(terms, prologue):
    if any(t.startswith("2部クリア") for t in terms):   # [Part 2 cleared]; the lord's own route
        return CLEARED
    if "3部" in terms:   # [Part 3]
        return PART3
    if "2部以降" in terms or "2部" in terms:   # [from Part 2 on], [Part 2]
        return PART2
    return PROLOGUE if prologue and not terms else PART1


def profileRows(b, t, profile):
    """The rows of one character, in story order; not own: another guise, such as Martila."""
    terms = next(f for f in t.fields if f.name.startswith(F_TERMS))
    group, title = t.field(F_GROUP), t.field(F_TITLE)
    rows = []
    for rec in t.records():
        key = b.key(rec) or ""
        own = key == profile or key.startswith(profile + "（")
        if own or b.string(rec + group.off) == profile:
            when = b.value(rec, terms)
            rows.append(Row(rec, own and not any(w.startswith("AID_") for w in when), when, b.string(rec + title.off)))

    prologue = any("1部以降" in r.terms for r in rows)   # [from Part 1 on]
    for r in rows:
        r.part = storyPart(r.terms, prologue)
    return rows


def titleSteps(rows):
    """Part -> its titles in order."""
    steps = {}
    for r in rows:
        if r.title and r.title != NO_TITLE and r.title not in steps.get(r.part, []):
            steps.setdefault(r.part, []).append(r.title)
    return steps


def titleAt(steps, part, n):
    """The n-th title of this part; else the last one before it, else the first one after it."""
    if not steps:
        return NO_TITLE
    if part in steps:
        return steps[part][min(n, len(steps[part]) - 1)]
    before = [p for p in steps if p < part]
    return steps[max(before)][-1] if before else steps[min(steps)][0]


def applyTitles(data, swaps):
    """Returns (Profile.bin, rows changed)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(F_PROFILE)
    title = t.field(F_TITLE).off
    e = gamedata_edit.Editor(data)
    n = 0
    for slot, rep, fixed in swaps:
        steps = {PROLOGUE: [fixed]} if fixed else titleSteps(profileRows(b, t, rep)) if rep else {}
        seen = {}
        for r in profileRows(b, t, slot):
            new = titleAt(steps, r.part, seen.get(r.part, 0) if r.own else 0)
            if r.own:
                seen[r.part] = seen.get(r.part, 0) + 1
            if new == r.title or (new == NO_TITLE and not r.title):
                continue
            e.set_ptr(r.at + title, new)
            n += 1
    return (e.build(), n) if n else (bytes(data), 0)


def titleTexts():
    """What Msg/<language>/Roster.msbt gets, in English in every language."""
    return [(TITLE_LABELS[i], text) for i, text in SET_TITLES.items()]


def titlesLine(rows, edited):
    return "randomizer: Profile.bin: titles on %d rows (fnv1a64 %016x)" % (rows, fnv1a64(edited))
