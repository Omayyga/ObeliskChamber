# SPDX-License-Identifier: GPL-3.0-or-later
"""The unit randomizer, in Python: the test oracle for runtime/games/ObeliskChamber/randomizer/randomizer.cpp ([fefw] randomize_units),
and the second Eshmel's draw ([fefw] randomize_eshmel).

    python -I tools/gamedata/randomize_units.py <romfs> --seed 1234 [--force Anh=Tro,Lin=Kou] [-o Person.bin] [--show SC00_04 SC00_05]

It prints the same mapping lines and checksum as the runtime's log, so a run of the game can be checked against it.

How a swap works. A character is a 識別子 (identifier, e.g. Kai) in GameData/Person.bin. Each identifier has a base record (PID_カイ: the
one with its own model, AID_カイ) and a record for each story appearance (PID_SC00_05_カイ, which borrows the base's model through
アセット流用). Placements (GameData/Dispos/*.bin), event scripts and AI arguments all name those PIDs, so nothing outside Person.bin has
to change: for every record of an identifier being replaced, the record is made to look like the replacement's base record:

    名前            the name (MPID_*)                       <- the replacement's
    アセットフラグ   the model (AID_*), base records          <- the replacement's AID
    アセット流用     the model, borrowed, story records       <- the character's own base PID (which now has the replacement's AID)
    性別            gender (the body's animations)           <- the replacement's

A story record never borrows the replacement's base: when the replacement is itself replaced, that base looks like someone else.
One story record has no 識別子 but borrows a pool character's base (Hannibal's Trial, PID_SC12_08_ハンニバル): it takes the
replacement's 名前 and 性別 too, and nothing else (owner, 2026-12-05). Two hub records have no 識別子 and a model of their own, but
name a pool character's base as their オリジナル (original_records): they take the replacement's 名前, アセットフラグ and 性別.

Every edit replaces a pointer with another that is already in the file, so the file keeps its size and layout. The PID, class, stats,
items, skills, affiliation and 識別子 (which the game uses to tell the routes apart) stay the slot's own. Records with no model of their
own and none borrowed are dragon forms (JID_ダグザ竜: the class is the model) and are never touched, so a replaced Dagda keeps his dragon.
"""
import os
import struct

import gamedata_bin
import gamedata_edit

from .common import PAIRS_PER_LINE, SplitMix64, fnv1a64

# The pool, by 識別子, in Person.bin's order: the characters shuffled among themselves. Every one has a model and a portrait of its own: a
# portrait (フェイス in AssetTable.bin 容姿情報, UI/Face/<n>) numbered under 300; 3xx are the generic class portraits. Of the 140 with a human
# model: the 82 placed on some map (Arago, Vandahl and Drake have theirs on their Underworld entries, FID_*冥闘士), then 31 never placed:
# 14 that look playable (Mic Nin Yan Noc Sop Cat Ned Zac Maj Cle Kir Iio Mys Guj), the 8 gods (Sot Fot Juf Ish Jun Smi Cla Car), 8 NPCs
# with a unique look (Gra Nom Gan Kar Ver Gab Orp Han) and Katarina (Kat, no English name). Left out: Eshmel (Ism, the Prologue / Part 3
# protagonist); Balor (Bal, only ever a dragon, no face) and Oktar (Oct), whose models are not in AssetTable.bin; the generic-looking:
# placed on maps, Har Ger Hoo Jan Win Yas; never placed, Lan Tul Sua Lle Miw Has Kon Nas Hed Get Zon Kyo Tsi Sam Cou Ten Crn, and Rox
# (Troy's portrait). Randa (Lan) and Kumos (Kon) have portraits but stock models: left out by choice. "Maｄ" (Mandalan) really ends in a
# full-width ｄ.
POOL = """
    Kai Tia Pet Hur Bel Gat Max Gol Dan Dit Fab Esm Mic Orh Die Lor Set Nin Seo Bon Tob Lil Lys Tal Urs Lou Sim Fia Led Buc
    Sci Oly Moo Anh Naz Sar Dai Hal Kou Tro Sot Fot Juf Dag Lyr Ish Mna Sol Jun Mar Smi Cla Car Aur Guj Yan Iio Pep Noc Sop
    Cat Ned Zac Maj Ven Ini Jas Ale Nuz Cen Asw Cle Mys Nat Hri Kir Ann Gra Kra Tah Cas Nom Lon Cir Che Shi Hyo Gan Gil Zen
    Znz Kar Bou Day Baa Bjo Bol Lec Maｄ Ara Hno Lin Ban Bre Qui Dra Coh Mhm Ver Gab Orp Kat Han
""".split()
# The second Eshmel ([fefw] randomize_eshmel, experimental). Eshmel's own slot is never replaced: the game hands the player's avatar
# settings (sex, hairstyle, outfit, skin and hair colours, all look conditions on AID_イシュマール) to a look only through Eshmel's own
# record, so with that record wearing someone else both the creator and every copy of the look break. Instead a second Eshmel joins the
# pool as a look of its own: KASUMI_AID, a look key no vanilla entry has, with the parts drawn from the seed (draw_kasumi). Every vanilla
# look entry with an AID_イシュマール alternative gets an alternative for KASUMI_AID beside it, the drawn parts already satisfied
# (kasumi_alternatives), so the entries keep their order. It has no slot of its own, so Kumos (KASUMI_SLOT, never placed on a map) joins
# as a slot only. In Person.bin its slot takes its name ID (KasumiLook.mpid: ESHMEL_MPID, or KASUMI_MPID for the hooded easter egg)
# and KASUMI_AID (strings the file grows by) and the drawn sex as 性別.
KASUMI_IDENT = "Ksm"                    # how randomize_force and the log name it
KASUMI_MPID = "MPID_Kasumi"             # the easter egg's name ID: Kasumi (ObeliskChamber_msg.cpp adds the text)
ESHMEL_MPID = "MPID_Eshmel"             # a random draw's: ObeliskChamber_msg.cpp copies each language's vanilla MPID_Ishmal text ("Eshmel")
                                        # into it (MPID_Ishmal itself shows the player's custom name)
KASUMI_AID = "AID_カスミ"
KASUMI_SLOT = "Kon"                     # Kumos: a slot only while the second Eshmel is in
KASUMI_SLOT_FORM = "コン・ムー"            # his asset key: he has no Underworld form, and gets one (as UNDERWORLD_FORMS) while he is in.
                                        # His own look is never handed out, but randomize_force may put it on someone (Lin=Kon).
ESHMEL_AID = "AID_イシュマール"
ESHMEL_VOICE = "Ism0"                   # + M / F: Eshmel's voice code (AssetTable.bin ボイス), its lines and clips (Levelup.msbt, V_EN.bin...)
KASUMI_VOICE = "Ksm0"                   # + M / F: the second Eshmel's own, copies of Eshmel's of her sex (quotes.copy_lines, voices.py)
ESHMEL_HOOD = "AID_イシュマールフード"     # a story variable (Variable.bin) in vanilla: the hooded look
ESHMEL_STORY = ("AID_イシュマール浮遊", "!イシュマール支援")   # story-only alternatives left out: the floating form, no shadow in Parts 1-2
SEXES, HEADS, BODIES, SKINS, HAIRS = ("男", "女"), "ABCD", "ABCDE", 12, 16      # the creator's lists, in data order
# The easter egg: 1 draw in KASUMI_EGG_ODDS is hooded, with the owner's own Eshmel (female, hairstyle B, outfit B, skin 2, hair 3).
KASUMI_EGG_ODDS = 50
KASUMI_EGG = ("女", "B", "B", 2, 3)
KASUMI_RIGS = {"男": "015", "女": "016"}
KASUMI_SALT = 0x4B4153554D49            # "KASUMI": the look's generator is the seed's, apart from the shuffle's
# The most shuffles make_mapping() tries for a draw where nobody keeps their own look.
SHUFFLE_TRIES = 1000
F_NAME, F_IDENT, F_GENDER, F_REUSE, F_AID, F_ORIG = "名前", "識別子", "性別", "アセット流用", "アセットフラグ", "オリジナル"
# The Underworld generals' speaker records (PID_冥将_カイ, ...): placed on no map, but named as the speaker of the Underworld generals'
# map talk and death quotes (Msg 3_ISM_Battle, Die, 1_KAI_Battle: "冥将_カイ"). They have no identifier; their model (AID_カイ) says whose
# they are, so they follow that character's replacement (name, model, sex) as its own records do. The dragon ones (PID_竜化_ダグザ冥将,
# PID_ダグザ竜_冥将) are not these. Their portraits: assets.py apply_assets step 8.
GENERAL_PREFIX = "PID_冥将_"
# Hub copies of a character (original_records): no identifier, nothing borrowed, a model of their own, and オリジナル = the character's
# base PID. In the vanilla files: the perch Fortuna of Part 3 Dagsion (PID_拠点_止まり木フォトナ, AID_止まり木フォトナ: Fortuna without
# her head accessory; HubDispos/Hub_000 キャラISM_A1_3部) and Alexandra before her match (PID_拠点_対戦前アレキサンドラ, AID_アレキサンドラ;
# Hub_000, Part 1 Ch. 6/7). Placed by those PIDs, so they kept the vanilla model (owner, 2026-12-14): they follow the character's
# replacement (name, model, sex) as its own records do.


class Character:
    """An identifier and its base record: the values a replacement hands over."""

    def __init__(self, ident, rec, key, name_ptr, aid_ptr, key_ptr, gender, mpid, aid=None):
        self.ident, self.rec, self.key = ident, rec, key
        self.name_ptr, self.aid_ptr, self.key_ptr, self.gender, self.mpid = name_ptr, aid_ptr, key_ptr, gender, mpid
        self.aid = aid          # the model's asset key, AID_カイ
        self.look = None        # the second Eshmel: its KasumiLook (it has no record: rec, the pointers and key are None / "")

    def label(self):
        """How the log names a character: identifier and name ID, e.g. Kai(Kai), Tro(Troja)."""
        return "%s(%s)" % (self.ident, (self.mpid or "").replace("MPID_", ""))


class Person:
    def __init__(self, data):
        self.b = gamedata_bin.GameDataBin(bytes(data))
        self.t = self.b.table("個人")
        self.f = {n: self.t.field(n).off for n in (F_NAME, F_IDENT, F_GENDER, F_REUSE, F_AID, F_ORIG)}
        self.chars = []          # file order of the base records
        self.by_ident = {}
        for rec in self.t.records():
            ident = self.b.string(rec + self.f[F_IDENT])
            if not ident or ident in self.by_ident:
                continue
            if self.b.ptr(rec + self.f[F_AID]) is None or self.b.ptr(rec + self.f[F_REUSE]) is not None:
                continue
            c = Character(ident, rec, self.b.key(rec), self.b.ptr(rec + self.f[F_NAME]), self.b.ptr(rec + self.f[F_AID]),
                          self.b.ptr(rec + 8), self.b.d[gamedata_bin.HEADER + rec + self.f[F_GENDER]], self.b.string(rec + self.f[F_NAME]),
                          self.b.string(rec + self.f[F_AID]))
            self.chars.append(c)
            self.by_ident[ident] = c

    def find(self, name):
        """A character by identifier (Kai), name ID with or without MPID_ (Troja), or PID with or without PID_; any case."""
        n = name.strip().lower().replace(" ", "")
        for c in self.chars:
            keys = {c.ident.lower(), (c.mpid or "").lower(), (c.mpid or "").lower().replace("mpid_", ""), c.key.lower(),
                    c.key.lower().replace("pid_", "")}
            if n in keys:
                return c
        return None


class KasumiLook:
    """The second Eshmel's parts: sex (男 / 女), hairstyle (A-D), outfit (A-E), skin (1-12), hair colour (1-16), and the hood."""

    def __init__(self, sex, head, body, skin, hair, hood=False):
        self.sex, self.head, self.body, self.skin, self.hair, self.hood = sex, head, body, skin, hair, hood

    def terms(self):
        """The avatar conditions this look satisfies."""
        t = {self.sex, "頭部" + self.head, "身体" + self.body, "肌色%d" % self.skin, "髪色%d" % self.hair}
        return t | {ESHMEL_HOOD} if self.hood else t

    def gender(self):
        return 1 if self.sex == "男" else 2

    def portrait(self):
        """The Eshmel portrait entry (容姿) its own is a copy of."""
        return "イシュマール" + self.sex + self.head + ("フード" if self.hood else "")

    def voice(self):
        """Her own voice code: Eshmel's lines and clips copied (quotes.copy_lines, voices.add_voice), naming her slot as the speaker."""
        return KASUMI_VOICE + ("M" if self.sex == "男" else "F")

    def eshmel_voice(self):
        """Eshmel's voice code of her sex, the one her lines and clips are copies of."""
        return ESHMEL_VOICE + ("M" if self.sex == "男" else "F")

    def mpid(self):
        """Its name ID: Kasumi for the hooded easter egg, Eshmel otherwise."""
        return KASUMI_MPID if self.hood else ESHMEL_MPID

    def rig(self):
        return KASUMI_RIGS[self.sex]

    def face_skin(self):
        """The skin of the rig its portrait shows: the Eshmel entry's face is <rig>_<head>HoodOff, or HoodOn with the hood."""
        return self.head + ("HoodOn" if self.hood else "HoodOff")

    def describe(self):
        return "%s 頭部%s 身体%s 肌色%d 髪色%d%s" % (self.sex, self.head, self.body, self.skin, self.hair, " フード" if self.hood else "")


def is_avatar_term(term):
    """A condition the player's avatar settings decide: 男, 女, 頭部A-D, 身体A-E, 肌色N, 髪色N, the hood."""
    if term in SEXES or term == ESHMEL_HOOD:
        return True
    for pre, values in (("頭部", HEADS), ("身体", BODIES)):
        if term.startswith(pre) and term[len(pre):] in values and len(term) == len(pre) + 1:
            return True
    for pre in ("肌色", "髪色"):
        if term.startswith(pre) and term[len(pre):].isascii() and term[len(pre):].isdigit():
            return True
    return False


def draw_kasumi(seed, hood=False):
    """The second Eshmel's look for a seed: 1 in KASUMI_EGG_ODDS (or always, with hood) the easter egg, else every part at random."""
    rng = SplitMix64(seed ^ KASUMI_SALT)
    if rng.next() % KASUMI_EGG_ODDS == 0 or hood:
        return KasumiLook(*KASUMI_EGG, hood=True)
    sex = SEXES[rng.next() % len(SEXES)]
    head = HEADS[rng.next() % len(HEADS)]
    body = BODIES[rng.next() % len(BODIES)]
    skin = 1 + rng.next() % SKINS
    hair = 1 + rng.next() % HAIRS
    return KasumiLook(sex, head, body, skin, hair)


def kasumi_character(look):
    """The second Eshmel as a replacement: no record, a name and model the file does not have yet."""
    c = Character(KASUMI_IDENT, None, "", None, None, None, look.gender(), look.mpid(), KASUMI_AID)
    c.look = look
    return c


def kasumi_line(look):
    return "randomizer: second Eshmel %s(%s): %s" % (KASUMI_IDENT, look.mpid()[5:], look.describe())


def kasumi_alternatives(alts, look):
    """The alternatives of a look entry's condition (lists of terms) that the second Eshmel gets beside Eshmel's: each with
    AID_イシュマール becomes KASUMI_AID, the avatar terms the look satisfies dropped; one needing another part, or a story-only one, is left
    out; and one the entry already has, or twice, only once."""
    out = []
    terms = look.terms()
    for alt in alts:
        if ESHMEL_AID not in alt or any(t in ESHMEL_STORY for t in alt):
            continue
        new = []
        for t in alt:
            if t == ESHMEL_AID:
                new.append(KASUMI_AID)
            elif not is_avatar_term(t):
                new.append(t)
            elif t not in terms:
                new = None
                break
        if new is not None and new not in out and new not in alts:
            out.append(new)
    return out


def parse_force(text):
    """[(original, replacement)] and warnings; an entry that is not original=replacement is skipped, as the runtime does."""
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
    """The second Eshmel, as randomize_force names it, whatever its draw is named: Ksm, Kasumi or MPID_Kasumi, any case."""
    return name.strip().lower().replace(" ", "") in (KASUMI_IDENT.lower(), KASUMI_MPID.lower(), KASUMI_MPID[5:].lower())


def make_mapping(person, seed, pool=POOL, force=(), kasumi=None):
    """[(original Character, replacement Character)] and warnings. Forced pairs first, in the order given. Then the pool characters not
    forced (originals) and those not yet used as a replacement (candidates), each in Person.bin's order: the candidates are shuffled
    (Fisher-Yates, from the last), and original i takes candidate i. Nobody keeps their own look: while an original drew itself, the
    candidates are shuffled again, from where they are, with the same generator (about 2.7 shuffles for the full pool). Only a lone
    candidate, or SHUFFLE_TRIES shuffles that all failed (which a real pool cannot do), can leave someone as themselves.
    With `kasumi` (kasumi_character()), the second Eshmel is the last candidate and KASUMI_SLOT an original only; a forced pair may name
    it as a replacement."""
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
    slots = set(pool) | ({KASUMI_SLOT} if kasumi is not None else set())
    pool = set(pool)
    origs = [c for c in person.chars if c.ident in slots and c.ident not in done]
    cands = [c for c in person.chars if c.ident in pool and c.ident not in used]
    if kasumi is not None and kasumi.ident not in used:
        cands.append(kasumi)
    rng = SplitMix64(seed)
    n = min(len(origs), len(cands))
    for _ in range(SHUFFLE_TRIES):
        for i in range(len(cands) - 1, 0, -1):
            j = rng.next() % (i + 1)
            cands[i], cands[j] = cands[j], cands[i]
        if len(cands) < 2 or all(origs[i] is not cands[i] for i in range(n)):
            break
    out += zip(origs[:n], cands[:n])
    for c in origs[n:]:
        warn.append("pool: no replacement left for %s" % c.ident)
    return out, warn


def apply(data, mapping):
    """The edited Person.bin and a report: [(record key, what changed)], [(record key) skipped: no model of its own (dragon forms)]."""
    p = Person(data)
    b, f = p.b, p.f
    out = bytearray(data)
    swap = {o.ident: (o, r) for o, r in mapping if o.ident != r.ident}
    changed, skipped = [], []
    new_strings = []    # (pointer field, string): the second Eshmel's name and model, which the file does not have yet

    def put_ptr(off, value):
        assert off in b.ptrs, "0x%x is not a pointer field" % off
        if isinstance(value, str):
            new_strings.append((off, value))
        else:
            struct.pack_into("<Q", out, gamedata_bin.HEADER + off, value)

    for rec in p.t.records():
        pair = swap.get(b.string(rec + f[F_IDENT]))
        if pair is None:
            continue
        o, r = pair
        aid, reuse = b.ptr(rec + f[F_AID]), b.ptr(rec + f[F_REUSE])
        if aid is None and reuse is None:
            skipped.append(b.key(rec))
            continue
        what = []
        kasumi = r.look is not None
        if b.ptr(rec + f[F_NAME]) is not None and (r.name_ptr is not None or kasumi):
            put_ptr(rec + f[F_NAME], r.mpid if kasumi else r.name_ptr)
            what.append("name")
        if aid is not None:
            put_ptr(rec + f[F_AID], r.aid if kasumi else r.aid_ptr)
            what.append("model")
        # A borrowed model points at the character's own base record, which now carries the replacement's model. Never at the
        # replacement's base: that one is edited too when the replacement is itself replaced (Lin -> Tro, Tro -> Mhm made Lind's
        # slot look like Mahadu). Only a record that borrowed another character's base changes here.
        if reuse is not None and reuse != o.key_ptr:
            put_ptr(rec + f[F_REUSE], o.key_ptr)
            what.append("borrowed model")
        out[gamedata_bin.HEADER + rec + f[F_GENDER]] = r.gender
        changed.append((b.key(rec), what))
    # A record with no identifier that borrows a replaced character's base (Hannibal's Trial, PID_SC12_08_ハンニバル: the only one)
    # already wears the replacement through that base; its name and gender follow too (owner, 2026-12-05). Its class and stats stay.
    borrowed = {o.key_ptr: r for o, r in swap.values()}
    for rec in p.t.records():
        reuse = b.ptr(rec + f[F_REUSE])
        r = borrowed.get(reuse) if reuse is not None else None
        if r is None or b.string(rec + f[F_IDENT]):
            continue
        what = []
        kasumi = r.look is not None
        if b.ptr(rec + f[F_NAME]) is not None and (r.name_ptr is not None or kasumi):
            put_ptr(rec + f[F_NAME], r.mpid if kasumi else r.name_ptr)
            what.append("name")
        out[gamedata_bin.HEADER + rec + f[F_GENDER]] = r.gender
        changed.append((b.key(rec), what))
    # The Underworld generals' speaker records (GENERAL_PREFIX) follow the replacement of the character whose model they wear.
    for rec, o, r in general_records(p, swap):
        what = []
        kasumi = r.look is not None
        if b.ptr(rec + f[F_NAME]) is not None and (r.name_ptr is not None or kasumi):
            put_ptr(rec + f[F_NAME], r.mpid if kasumi else r.name_ptr)
            what.append("name")
        put_ptr(rec + f[F_AID], r.aid if kasumi else r.aid_ptr)
        what.append("model")
        out[gamedata_bin.HEADER + rec + f[F_GENDER]] = r.gender
        changed.append((b.key(rec), what))
    # The hub copies (original_records) follow the replacement of the character they copy.
    for rec, o, r in original_records(p, swap):
        what = []
        kasumi = r.look is not None
        if b.ptr(rec + f[F_NAME]) is not None and (r.name_ptr is not None or kasumi):
            put_ptr(rec + f[F_NAME], r.mpid if kasumi else r.name_ptr)
            what.append("name")
        put_ptr(rec + f[F_AID], r.aid if kasumi else r.aid_ptr)
        what.append("model")
        out[gamedata_bin.HEADER + rec + f[F_GENDER]] = r.gender
        changed.append((b.key(rec), what))
    if new_strings:
        e = gamedata_edit.Editor(bytes(out))
        for off, text in new_strings:
            e.set_ptr(off, text)
        return e.build(), changed, skipped
    return bytes(out), changed, skipped


def general_records(p, swap):
    """(record, original, replacement) for each Underworld general's speaker record (GENERAL_PREFIX: no identifier, nothing borrowed)
    whose model is a replaced character's, in file order. `swap`: {identifier: (original, replacement)} of the replaced ones."""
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
    """(record, original, replacement) for each hub copy (no identifier, nothing borrowed, a model of its own; the comment after
    GENERAL_PREFIX names them) whose オリジナル is a replaced character's base record, in file order."""
    b, f = p.b, p.f
    by_key = {o.key: (o, r) for o, r in swap.values()}
    for rec in p.t.records():
        if b.string(rec + f[F_IDENT]) or b.ptr(rec + f[F_REUSE]) is not None or b.ptr(rec + f[F_AID]) is None:
            continue
        pair = by_key.get(b.string(rec + f[F_ORIG]))
        if pair is not None:
            yield rec, pair[0], pair[1]


def generals(data, mapping):
    """{speaker record key: the original character's asset key} for apply_assets() step 8: PID_冥将_カイ -> AID_カイ when Cai's slot is
    replaced."""
    p = Person(data)
    swap = {o.ident: (o, r) for o, r in mapping if o.ident != r.ident}
    return {p.b.key(rec): o.aid for rec, o, _ in general_records(p, swap)}


def asset_swaps(mapping):
    """{original's asset key: replacement's}, for apply_assets(): AID_リンド -> AID_ソレル when Lind's slot wears Solel."""
    return {o.aid: r.aid for o, r in mapping if o.ident != r.ident and o.aid and r.aid}


def speaker_renames(mapping):
    """{speaker: new speaker} for level-up lines: a replacement's lines name the slot that wears its look (クラプカ -> ライラー when Lyrah's
    slot wears Krapka). Speakers are base PIDs without PID_."""
    out = {}
    for o, r in mapping:
        if o.ident != r.ident and o.key.startswith("PID_") and r.key.startswith("PID_"):
            out[r.key[4:]] = o.key[4:]
    return out


def kasumi_speaker(mapping):
    """The speaker of the second Eshmel's lines: the base PID (without PID_) of the slot that wears her, or None."""
    return next((o.key[4:] for o, r in mapping if r.look is not None and o.key.startswith("PID_")), None)


def mapping_lines(seed, mapping):
    """The log's mapping: a line with the seed and the number of pairs, then the pairs, PAIRS_PER_LINE to a line."""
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
        t = d.table("配置")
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
