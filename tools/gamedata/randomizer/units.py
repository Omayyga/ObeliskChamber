"""The unit swap ([rand] randomize_units) and the second Eshmel's draw (randomize_eshmel).
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer.cpp.

In Person.bin a character is an 識別子 [identifier] such as Kai: a base record with its own model (PID_カイ [Cai]) and one record per
story appearance that borrows it (アセット流用 [borrowed asset]). A replaced character's records take the replacement's 名前 [name],
性別 [sex] and, where they have their own, アセットフラグ [asset flag], the model. The rest is the slot's own.
Records with no model at all are dragon forms; they stay as they are.
"""
import os
import struct

import gamedata_bin
import gamedata_edit

from .common import F_AID, F_GENDER, F_IDENT, F_NAME, F_REUSE, PAIRS_PER_LINE, SplitMix64, fnv1a64

# >> the pool, in Person.bin's order: each has a model and a portrait of its own (numbered under 300; 3xx are generic) <<
# >> left out: Eshmel, Balor and Oktar (no model), the generic-looking; Maｄ [Mandalan] really ends in a full-width ｄ <<
POOL = """
    Kai Tia Pet Hur Bel Gat Max Gol Dan Dit Fab Esm Mic Orh Die Lor Set Nin Seo Bon Tob Lil Lys Tal Urs Lou Sim Fia Led Buc
    Sci Oly Moo Anh Naz Sar Dai Hal Kou Tro Sot Fot Juf Dag Lyr Ish Mna Sol Jun Mar Smi Cla Car Aur Guj Yan Iio Pep Noc Sop
    Cat Ned Zac Maj Ven Ini Jas Ale Nuz Cen Asw Cle Mys Nat Hri Kir Ann Gra Kra Tah Cas Nom Lon Cir Che Shi Hyo Gan Gil Zen
    Znz Kar Bou Day Baa Bjo Bol Lec Maｄ Ara Hno Lin Ban Bre Qui Dra Coh Mhm Ver Gab Orp Kat Han Kon
""".split()

# >> the second Eshmel: joins the pool with a slot of her own (place.py), her parts drawn from the seed <<
# >> Eshmel's own slot is never replaced: the game gives the avatar settings only to Eshmel's own record <<
KASUMI_IDENT = "Ksm"   # >> id for debugging and logging <<
KASUMI_MPID = "MPID_Kasumi"   # >> second eshmel <<
ESHMEL_MPID = "MPID_Eshmel"   # a random draw's; MPID_Ishmal would show the player's custom name
KASUMI_AID = "AID_カスミ"   # [Kasumi]
SECOND_AID = "AID_イシュマール2"   # [Eshmel 2]; a random draw's, as Kasumi can be in the same game
STAND_IDENT = "Kas"   # Kasumi outside the pool

ESHMEL_AID = "AID_イシュマール"   # [Eshmel]
ESHMEL_VOICE = "Ism0"   # + M / F; Eshmel's voice code
KASUMI_VOICE = "Ksm0"   # + M / F; hers, copies of Eshmel's lines and clips
ESHMEL_HOOD = "AID_イシュマールフード"   # [Eshmel's hood]; a story variable in vanilla
ESHMEL_STORY = ("AID_イシュマール浮遊", "!イシュマール支援")   # [Eshmel floating], [Eshmel's support]; story-only, left out
SEXES, HEADS, BODIES, SKINS, HAIRS = ("男", "女"), "ABCD", "ABCDE", 12, 16   # [male], [female]; all in data order

# >> 1 in 50 is hooded, look modeled after my playthroughs eshmel <<
KASUMI_EGG_ODDS = 50
KASUMI_EGG = ("女", "B", "B", 2, 3)   # [female], hairstyle, outfit, skin, hair
KASUMI_RIGS = {"男": "015", "女": "016"}   # [male], [female]
KASUMI_SALT = 0x4B4153554D49   # "KASUMI"

# >> look, portrait rig, Underworld portrait rig <<
KASUMI_LOOK, KASUMI_FACE, KASUMI_FACE_UW = "カスミ", "900", "901"   # [Kasumi]
SECOND_LOOK, SECOND_FACE, SECOND_FACE_UW = "イシュマール2", "902", "903"   # [Eshmel 2]

# >> tries for a shuffle where nobody keeps their own look <<
SHUFFLE_TRIES = 1000
F_ORIG = "オリジナル"   # [original]
# >> the Underworld generals' speaker records: on no map; their model says whose they are <<
GENERAL_PREFIX = "PID_冥将_"   # [Underworld general]


class Character:
    """What a replacement hands over, from its base record."""

    def __init__(self, ident, rec, key, name_ptr, aid_ptr, key_ptr, gender, mpid, aid=None):
        self.ident, self.rec, self.key = ident, rec, key
        self.name_ptr, self.aid_ptr, self.key_ptr, self.gender, self.mpid = name_ptr, aid_ptr, key_ptr, gender, mpid
        self.aid = aid   # AID_カイ [Cai]
        self.look = None   # the second Eshmel's KasumiLook; it has no record

    def label(self):
        """As the log names it: Tro(Troja)."""
        return "%s(%s)" % (self.ident, (self.mpid or "").replace("MPID_", ""))


class Person:
    def __init__(self, data):
        self.b = gamedata_bin.GameDataBin(bytes(data))
        self.t = self.b.table("個人")   # [person]
        self.f = {n: self.t.field(n).off for n in (F_NAME, F_IDENT, F_GENDER, F_REUSE, F_AID, F_ORIG)}
        self.chars = []   # in file order
        self.by_ident = {}

        for rec in self.t.records():
            ident = self.b.string(rec + self.f[F_IDENT])
            if not ident or ident in self.by_ident or ident == STAND_IDENT:
                continue
            if self.b.ptr(rec + self.f[F_AID]) is None or self.b.ptr(rec + self.f[F_REUSE]) is not None:
                continue
            c = Character(ident, rec, self.b.key(rec), self.b.ptr(rec + self.f[F_NAME]), self.b.ptr(rec + self.f[F_AID]),
                          self.b.ptr(rec + 8), self.b.d[gamedata_bin.HEADER + rec + self.f[F_GENDER]], self.b.string(rec + self.f[F_NAME]),
                          self.b.string(rec + self.f[F_AID]))
            self.chars.append(c)
            self.by_ident[ident] = c

    def find(self, name):
        """By identifier (Kai), name ID (Troja) or PID; any case."""
        n = name.strip().lower().replace(" ", "")
        for c in self.chars:
            keys = {c.ident.lower(), (c.mpid or "").lower(), (c.mpid or "").lower().replace("mpid_", ""), c.key.lower(),
                    c.key.lower().replace("pid_", "")}
            if n in keys:
                return c
        return None


class KasumiLook:
    """The second Eshmel's parts: sex, hairstyle, outfit, skin, hair colour, hood."""

    def __init__(self, sex, head, body, skin, hair, hood=False):
        self.sex, self.head, self.body, self.skin, self.hair, self.hood = sex, head, body, skin, hair, hood

    def terms(self):
        """The avatar conditions it satisfies."""
        t = {self.sex, "頭部" + self.head, "身体" + self.body, "肌色%d" % self.skin, "髪色%d" % self.hair}   # [head], [body], [skin colour], [hair colour]
        return t | {ESHMEL_HOOD} if self.hood else t

    def gender(self):
        return 1 if self.sex == "男" else 2

    def portrait(self):
        """The Eshmel portrait hers is a copy of."""
        return "イシュマール" + self.sex + self.head + ("フード" if self.hood else "")   # [Eshmel], [hood]

    def voice(self):
        return KASUMI_VOICE + ("M" if self.sex == "男" else "F")

    def eshmel_voice(self):
        return ESHMEL_VOICE + ("M" if self.sex == "男" else "F")

    def mpid(self):
        """My eshmel is Kasumi, the rest Eshmel."""
        return KASUMI_MPID if self.hood else ESHMEL_MPID

    def aid(self):
        return KASUMI_AID if self.hood else SECOND_AID

    def name(self):
        return KASUMI_LOOK if self.hood else SECOND_LOOK

    def faces(self):
        return (KASUMI_FACE, KASUMI_FACE_UW) if self.hood else (SECOND_FACE, SECOND_FACE_UW)

    def rig(self):
        return KASUMI_RIGS[self.sex]

    def face_skin(self):
        return self.head + ("HoodOn" if self.hood else "HoodOff")

    def describe(self):
        return "%s 頭部%s 身体%s 肌色%d 髪色%d%s" % (self.sex, self.head, self.body, self.skin, self.hair, " フード" if self.hood else "")


def is_avatar_term(term):
    """A condition the player's avatar settings decide."""
    if term in SEXES or term == ESHMEL_HOOD:
        return True
    for pre, values in (("頭部", HEADS), ("身体", BODIES)):
        if term.startswith(pre) and term[len(pre):] in values and len(term) == len(pre) + 1:
            return True
    for pre in ("肌色", "髪色"):
        if term.startswith(pre) and term[len(pre):].isascii() and term[len(pre):].isdigit():
            return True
    return False


def myEshmel():
    return KasumiLook(*KASUMI_EGG, hood=True)


def draw_kasumi(seed, hood=False):
    """The order of the draws is part of every seed."""
    rng = SplitMix64(seed ^ KASUMI_SALT)
    if rng.next() % KASUMI_EGG_ODDS == 0 or hood:
        return myEshmel()
    sex = SEXES[rng.next() % len(SEXES)]
    head = HEADS[rng.next() % len(HEADS)]
    body = BODIES[rng.next() % len(BODIES)]
    skin = 1 + rng.next() % SKINS
    hair = 1 + rng.next() % HAIRS
    return KasumiLook(sex, head, body, skin, hair)


def kasumi_character(look):
    """A replacement with no record; its name and model are new strings."""
    c = Character(KASUMI_IDENT, None, "", None, None, None, look.gender(), look.mpid(), look.aid())
    c.look = look
    return c


def kasumi_line(look):
    return "randomizer: second Eshmel %s(%s): %s" % (KASUMI_IDENT, look.mpid()[5:], look.describe())


def kasumi_alternatives(alts, look):
    """Eshmel's alternatives, for the second Eshmel; story-only ones and other parts are left out."""
    out = []
    terms = look.terms()
    for alt in alts:
        if ESHMEL_AID not in alt or any(t in ESHMEL_STORY for t in alt):
            continue
        new = []
        for t in alt:
            if t == ESHMEL_AID:
                new.append(look.aid())
            elif not is_avatar_term(t):
                new.append(t)
            elif t not in terms:
                new = None
                break
        if new is not None and new not in out and new not in alts:
            out.append(new)
    return out


def parse_force(text):
    """The (original, replacement) pairs, and warnings."""
    pairs, warn = [], []
    for part in (text or "").split(","):
        if not part.strip():
            continue
        if "=" not in part:
            warn.append('randomize_force: "%s" is not original=replacement' % part.strip())
            continue
        a, b = part.split("=", 1)
        pairs.append((a.strip(), b.strip()))
    return pairs, warn


def is_kasumi_name(name):
    """Ksm, Kasumi or MPID_Kasumi; any case."""
    return name.strip().lower().replace(" ", "") in (KASUMI_IDENT.lower(), KASUMI_MPID.lower(), KASUMI_MPID[5:].lower())


def make_mapping(person, seed, pool=POOL, force=(), kasumi=None):
    """The (original, replacement) pairs, and warnings.
    Forced pairs first; the rest of the pool is shuffled until nobody drew themselves (about 2.7 times).
    kasumi: the last candidate; her place is the last slot."""
    warn = []
    used, done, out = set(), set(), []

    for a, b in force:
        ca, cb = person.find(a), person.find(b)
        if kasumi is not None and is_kasumi_name(b):
            cb = kasumi
        if ca is None or cb is None:
            warn.append("randomize_force: %s=%s: no character named %s" % (a, b, a if ca is None else b))
            continue
        if ca.ident in done or cb.ident in used:
            warn.append("randomize_force: %s=%s: %s already has a replacement or %s is already one" % (a, b, a, b))
            continue
        out.append((ca, cb))
        done.add(ca.ident)
        used.add(cb.ident)

    for ident in pool:
        if ident not in person.by_ident:
            warn.append("pool: no character %s in Person.bin" % ident)

    pool = set(pool) | ({KASUMI_IDENT} if kasumi is not None else set())
    origs = [c for c in person.chars if c.ident in pool and c.ident not in done]
    cands = [c for c in person.chars if c.ident in pool and c.ident not in used and c.ident != KASUMI_IDENT]
    if kasumi is not None and kasumi.ident not in used:
        cands.append(kasumi)

    rng = SplitMix64(seed)
    n = min(len(origs), len(cands))
    for _ in range(SHUFFLE_TRIES):
        for i in range(len(cands) - 1, 0, -1):
            j = rng.next() % (i + 1)
            cands[i], cands[j] = cands[j], cands[i]
        if len(cands) < 2 or all(origs[i].ident != cands[i].ident for i in range(n)):
            break

    out += zip(origs[:n], cands[:n])
    for c in origs[n:]:
        warn.append("pool: no replacement left for %s" % c.ident)
    return out, warn


def apply(data, mapping):
    """The edited file, what changed by record, and the dragon forms left alone."""
    p = Person(data)
    b, f = p.b, p.f
    out = bytearray(data)
    swap = {o.ident: (o, r) for o, r in mapping if o.ident != r.ident}
    changed, skipped = [], []
    new_strings = []   # the second Eshmel's name and model

    def put_ptr(off, value):
        assert off in b.ptrs, "0x%x is not a pointer field" % off
        if isinstance(value, str):
            new_strings.append((off, value))
        else:
            struct.pack_into("<Q", out, gamedata_bin.HEADER + off, value)

    def wear(rec, r, model):
        """Takes the replacement's name, sex and, when asked, model."""
        what = []
        kasumi = r.look is not None
        if b.ptr(rec + f[F_NAME]) is not None and (r.name_ptr is not None or kasumi):
            put_ptr(rec + f[F_NAME], r.mpid if kasumi else r.name_ptr)
            what.append("name")
        if model:
            put_ptr(rec + f[F_AID], r.aid if kasumi else r.aid_ptr)
            what.append("model")
        out[gamedata_bin.HEADER + rec + f[F_GENDER]] = r.gender
        return what

    for rec in p.t.records():
        pair = swap.get(b.string(rec + f[F_IDENT]))
        if pair is None:
            continue
        o, r = pair
        aid, reuse = b.ptr(rec + f[F_AID]), b.ptr(rec + f[F_REUSE])
        if aid is None and reuse is None:
            skipped.append(b.key(rec))
            continue
        what = wear(rec, r, aid is not None)
        # >> borrow from the slot's own base, never the replacement's; that one may be replaced too <<
        if reuse is not None and reuse != o.key_ptr:
            put_ptr(rec + f[F_REUSE], o.key_ptr)
            what.append("borrowed model")
        changed.append((b.key(rec), what))

    # >> Hannibal's Trial: no identifier, borrows a base; only name and sex follow <<
    borrowed = {o.key_ptr: r for o, r in swap.values()}
    for rec in p.t.records():
        reuse = b.ptr(rec + f[F_REUSE])
        r = borrowed.get(reuse) if reuse is not None else None
        if r is None or b.string(rec + f[F_IDENT]):
            continue
        changed.append((b.key(rec), wear(rec, r, False)))

    for rec, o, r in general_records(p, swap):
        changed.append((b.key(rec), wear(rec, r, True)))
    for rec, o, r in original_records(p, swap):
        changed.append((b.key(rec), wear(rec, r, True)))

    if new_strings:
        e = gamedata_edit.Editor(bytes(out))
        for off, text in new_strings:
            e.set_ptr(off, text)
        return e.build(), changed, skipped
    return bytes(out), changed, skipped


def general_records(p, swap):
    """(record, original, replacement) of the Underworld generals with a replaced character's model."""
    b, f = p.b, p.f
    by_aid = {o.aid: (o, r) for o, r in swap.values() if o.aid}
    for rec in p.t.records():
        key = b.key(rec) or ""
        if not key.startswith(GENERAL_PREFIX) or b.string(rec + f[F_IDENT]) or b.ptr(rec + f[F_REUSE]) is not None:
            continue
        pair = by_aid.get(b.string(rec + f[F_AID]))
        if pair is not None:
            yield rec, pair[0], pair[1]


def original_records(p, swap):
    """The same for the hub copies (perch Fortuna, pre-match Alexandra): オリジナル [original] names their character."""
    b, f = p.b, p.f
    by_key = {o.key: (o, r) for o, r in swap.values()}
    for rec in p.t.records():
        if b.string(rec + f[F_IDENT]) or b.ptr(rec + f[F_REUSE]) is not None or b.ptr(rec + f[F_AID]) is None:
            continue
        pair = by_key.get(b.string(rec + f[F_ORIG]))
        if pair is not None:
            yield rec, pair[0], pair[1]


def generals(data, mapping):
    """Underworld general -> its own asset key: PID_冥将_カイ -> AID_カイ [Cai]."""
    p = Person(data)
    swap = {o.ident: (o, r) for o, r in mapping if o.ident != r.ident}
    return {p.b.key(rec): o.aid for rec, o, _ in general_records(p, swap)}


def asset_swaps(mapping):
    """Asset key -> its replacement's: AID_リンド [Lind] -> AID_ソレル [Solel]."""
    return {o.aid: r.aid for o, r in mapping if o.ident != r.ident and o.aid and r.aid}


def speaker_renames(mapping):
    """Speaker -> the slot that wears its look: クラプカ [Klapka] -> ライラー [Lyrah]."""
    out = {}
    for o, r in mapping:
        if o.ident != r.ident and o.key.startswith("PID_") and r.key.startswith("PID_"):
            out[r.key[4:]] = o.key[4:]
    return out


def kasumi_speaker(mapping):
    """The slot that wears the second Eshmel, or None."""
    return next((o.key[4:] for o, r in mapping if r.look is not None and o.key.startswith("PID_")), None)


def mapping_lines(seed, mapping):
    """As the runtime logs it."""
    pairs = ["%s -> %s" % (o.label(), r.label()) for o, r in mapping]
    return ["randomizer: seed %d: %d pairs" % (seed, len(pairs))] + [
        "randomizer:   " + ", ".join(pairs[i:i + PAIRS_PER_LINE]) for i in range(0, len(pairs), PAIRS_PER_LINE)]


def summary_line(changed, skipped, edited):
    return "randomizer: Person.bin: %d records changed, %d dragon forms left as they are (fnv1a64 %016x)" % (
        len(changed), len(skipped), fnv1a64(edited))


def show_placements(romfs, names, person_before, edited):
    after = Person(edited)
    for n in names:
        path = os.path.join(romfs, "GameData", "Dispos", n if n.endswith(".bin") else n + ".bin")
        with open(path, "rb") as fh:
            d = gamedata_bin.GameDataBin(fh.read())
        t = d.table("配置")   # [placement]
        off = t.field("個人").off
        recs = {after.b.key(r): r for r in after.t.records()}

        for group, rs in t.groups:
            for r in rs:
                pid = d.string(r + off)
                rec = recs.get(pid)
                if rec is None:
                    continue
                was = person_before.b.string(rec + person_before.f[F_NAME])
                now = after.b.string(rec + after.f[F_NAME])
                if was != now:
                    print("%s %s: %s: %s -> %s" % (n, group, pid, was, now))
