# SPDX-License-Identifier: GPL-3.0-or-later
"""Living and Underworld forms, cutscene portraits and the foot idle: AssetTable.bin. The runtime:
runtime/games/ObeliskChamber/randomizer/randomizer_assets.cpp."""
import struct

import gamedata_bin
import gamedata_edit

from .common import fnv1a64
from .units import ESHMEL_HOOD, KASUMI_AID, KASUMI_SLOT_FORM, kasumi_alternatives
from .rigs import KASUMI_FACE, KASUMI_FACE_UW, KASUMI_LOOK

# AssetTable.bin: Underworld forms. The engine gives units of the Underworld Army the keyword SID_冥界兵; a look entry whose condition is
# "AID_x & SID_冥界兵" then gives them their Underworld look (the 冥闘士 portrait entry: tinted portrait, Underworld voice) and model.
# The pool characters whose plain look is Underworld only: they get a living portrait entry for their plain look, and keep the
# Underworld one for Underworld slots (as Breza already had). Breza, King Arago, Hanno, Vandahl, Drake, Cohen, Mahadu:
LIVING_LOOKS = ["ブレザ冥闘士", "アラゴ大王冥闘士", "ハンノ冥闘士", "ヴァンダル冥闘士", "ドレイク冥闘士", "コーエン冥闘士", "マハマドゥ冥闘士"]
UNDERWORLD = "SID_冥界兵"
# The pool characters with no Underworld form at all, by asset key (AID_<x>), in Person.bin's order: each gets one, a tinted copy of
# its plain look's portrait entry and an "AID_x & SID_冥界兵" look entry, so that in an Underworld slot it looks the part.
UNDERWORLD_FORMS = """
    ピーテル ウルタンド マクシム ゴライアス ダンテ エスメラルダ ミカエラ オルヘル ディエゴ ロレッタ セテス ニネ リリアン ライサンダー ルルディヤー シモン フィアナ シロッコ オリンピア ムウ ナジャ ダイトウ ハルヴィン コウカ
    トロイア ソティス フォトナ ユ・ファス ライラー イシエト ソレル ジュラ マーズ スミルノス クレール カーラ アウロラ グザラン ヨーカイ イオ ペペ ノクチュラ ソフィア カターニャ ヌディーヌ ザーコネ マジーデ ベンディッツ
    イニオニ ジャスミン アレキサンドラ ヌッツォ セントリオン アスワン クレオブロス ミュソン ネイサン キリーク キロイカ アンナ グラディウス クラプカ タホウニア カストール ノムヴェデ ロン ガンシン ゼノン カール ビジョウ
    ベラフィ ガブリエル オルフェウス カタリナ ハンニバル
""".split()
# Underworld looks the cutscenes name. Prologue Ch. 2's cutscene and death quotes (Msg/<language>/0_ISM_Battle.msbt, Die.msbt) give
# the four lords' lines an explicit portrait: one of these 容姿 names, in each line's attributes (ATR1, the same in every language). No
# other line names an Underworld portrait. The portrait entry FID_<name> is made to show the Underworld portrait of the character who
# now plays that lord, and the look entries that named it, the lord's own Underworld look in battle, take a copy of it, FID_<name>本人.
CUTSCENE_FACES = ["カイ冥闘士", "ディートリヒ冥闘士", "セオドラ冥闘士", "レダ冥闘士"]
OWN_COPY = "本人"
# Chapter flags. A vanilla Underworld look entry may also match "AID_x & AID_x冥将": a flag the story timeline sets while x's slot is
# Underworld (GameData/Timeline_Part0_Ism.bin sets AID_リンド冥将 and the four lords' for Prologue Ch. 2 and clears them after), so that x
# is Underworld everywhere then, cutscenes included, where no unit carries SID_冥界兵. The flag is named after the slot, the look after
# whoever plays it: each such condition is made to need SID_冥界兵 instead, and a new look entry "AID_<replacement> & AID_x冥将" gives
# the replacement's Underworld look.
FLAG_SUFFIX = "冥将"
# Part 3. The game adds the keyword 3部 to every condition while the story is in Part 3 (Timeline_Part3_Ism.bin sets the part; the
# Prologue is part 0), and 47 characters have a look entry "AID_x & 3部" with a 容姿 of its own (x３部: their Part 3 portrait, most in
# UI/Face/<n>Later5y) and their Part 3 model. The Underworld look entries come after it, so in an Underworld slot in Part 3 the portrait
# was the Part 1 one (the vanilla lords' Underworld entries set their whole Part 1 look). Each gets a tinted copy of its Part 3 portrait
# and a look entry "AID_x & SID_冥界兵 & 3部" -> it after the Underworld one: Underworld Army units (enemies) in Part 3 only. Characters
# whose Underworld portrait already is their Part 3 face (Fabio, Hong Hua: the same face; Gilkirus: his Underworld look is his
# confused Part 2/3 one) are left as they are. The characters Underworld in vanilla (Cai, Dietrich, Theodora, Leda and ten more) have an
# Underworld look entry that sets their whole Part 1 look (personal outfit, head, hair, sizes...): it gets "!3部" in every alternative,
# so in Part 3 they wear their Part 3 model and class outfit as every other Part 3 Underworld unit does; the body animation sets it
# adds (Leda's and Talimun's Underworld Blaze Arts motions) go to the new Part 3 entry instead. The copy speaks with the Underworld voice
# set (xxx9: FID_カイ冥闘士's Kai9) where the character has one, else with its Part 3 voice.
# Maria has no Part 3 look in the game: Martila's is hers (martila.py adds the entry "AID_マーナ & 3部", after apply_outfits), so step 7
# counts it as her Part 3 look whenever the Martila entry is there (PART3_EXTRA: asset key -> look). Her Underworld entry sets no model
# (only its look, the keyword and her on-foot Underworld motions, which step 6 guards): it stays as it is, the new entry after it wins
# the portrait in Part 3.
PART3 = "3部"
MAHNA_AID = "AID_マーナ"
MARTILA_LOOK = "マルティラ"
PART3_EXTRA = {MAHNA_AID: MARTILA_LOOK}
# The Underworld generals' speaker records (units.GENERAL_PREFIX: PID_冥将_カイ) wear their character's replacement r (Person.bin), and
# their portrait came from an alternative "PID_冥将_x" in x's look entries (its Underworld entry; Inioni's rampage face): that alternative
# also needs AID_x (it holds only while the record still wears x), and new look entries "PID_冥将_x" -> r's Underworld look and
# "PID_冥将_x & 3部" -> r's Part 3 one (step 7's), with the keyword (step 8). Their lines keep their speaker.
# On foot only. A unit's animations are layered: every look entry whose condition holds adds its アニメ sets, later entries over earlier
# ones, motion by motion (GameData/AnimSet.bin says which motions a set defines: AB_104FA_W0 "マリア女素手" its own IdleStart/Loop and
# IdleD); the class and mount entries come first, the characters' after. These pool characters' own sets hold standing (on-foot) motions
# with no condition on the class: in the game they only ever have foot classes, and the lords' sets, which need it, have "SID_歩兵 &
# !重装移動" (infantry, not armoured: every mounted and flying class lacks SID_歩兵, a dismounted one has it). On a horse their idle
# would beat the rider's, so the unit stood through the horse between attacks. Each alternative of an entry adding one of these sets
# that names the character and has no class term (SID_歩兵, a JID_, デモ cutscenes, 拠点 the hub) gets FOOT_GUARD:
#   - an entry with nothing but a condition and animations: in place (its condition list rebuilt at the end of the data);
#   - an entry with more (a model, a portrait): the sets leave its アニメ and a new entry with only them and its alternatives, guarded,
#     goes after the last of アセットテーブル. Every later vanilla entry with body animations (AB_) that may hold for that look follows
#     it again, with only those sets and the character added to each alternative, so that for this look the sets keep their order
#     (a later entry may override them: Dagda runs with the hand axe's (短斧) or the long skirt's (ロンスカ) run, in a dungeon with its
#     own). An alternative needing another look (a key some entry has alone, AID_x) cannot hold and is left out.
# The characters' vanilla classes are all on foot, so nothing changes in them; only these pool characters' entries change (an
# alternative naming the character). TestFootSetsInGame checks the motions against the game's files.
FOOT_SETS = {
    "AID_ダグザ": ["AB_001MA_W#"], "AID_ソレル": ["AB_003MA_W2"], "AID_ライラー": ["AB_012FA_W#", "AB_102FA_W#"], "AID_イシエト": ["AB_103FA_W#"],
    "AID_マーナ": ["AB_104FA_W0", "AB_104FA_W#", "AB_104bFA_W#"], "AID_カストール": ["AB_110MA_W2"], "AID_グラディウス": ["AB_119MA_W1"],
    "AID_ゼンゼル": ["AB_126MA_W#"], "AID_ゼノン": ["AB_126MA_W6"], "AID_ヴァンダル": ["AB_171MA_W#"],
}
FOOT_GUARD = ["SID_歩兵", "!重装移動"]
FOOT_CLASS_TERMS = ("SID_歩兵", "デモ", "拠点")      # and any JID_ term
# Class outfits (apply_outfits, after apply_assets; owner, 2026-12-15). A playable character's own look entry ("AID_x" alone) sets its
# head, hair, colours and build (体格) but no body: the class entries (~#13-#700) give the body, the class outfit "CD_3nn#" (# = the
# build's letter, tinted by the look's own masks), and a personal outfit entry right after it, "AID_x & JID_無職 | AID_x & デフォルト衣装
# | AID_x & デモ | AID_x & 拠点" (OUTFIT_GATE: no class, the personal outfit option, cutscenes, the hub), sets its own body. These looks,
# never playable, set the body in their own entry, so they wore it in every class: their own entry's outfit fields (OUTFIT_FIELDS, the
# outfit's accessories, its body animation sets AB_) move to a new entry like a playable character's, right after it; the accessories
# leave "null(<point>)" behind (nothing on that point in a class, as a playable character's own entry has). Their own on-foot sets
# (FOOT_SETS, which step 6 guarded) also need デフォルト衣装, as the vanilla lords' do: in a class they use the class's motions. Goliath
# stays as he is (his build, 7, is a giant's: no class outfit is made for it); Katarina too (owner, 2026-12-15, after the test: her
# BD_222 body's class outfit showed her as a bare mannequin). The 20 pool looks, then the 8 named bosses outside the pool that
# randomize_classes gives a class. Underworld, Part 3 and special story forms (AID_x & another key) keep their own entries.
# The second Eshmel (KASUMI_AID) wears Eshmel's outfit entries, which are gated already; but the hooded easter egg also matches
# Eshmel's hood entries (an alternative with ESHMEL_HOOD: the hood with its head, the hooded body), which have no gate (in the game the
# hood is a story variable): her alternatives there get OUTFIT_GATE, so in a class the hood goes and the class outfit shows (owner).
OUTFIT_LOOKS = """
    ソティス ダグザ ソレル フォトナ ユ・ファス ライラー イシエト マンダラン ベラフィ ガブリエル ゼノン オルフェウス ドレイク ブレザ アラゴ
    ヴァンダル マハマドゥ コーエン ハンノ ハンニバル
    ハリソン ヤヌアリウス ウイニキウス ヤシン ネロ ウィリー タレク イディ
""".split()
# Four playable-looking pool characters wear class outfits already, but their own on-foot animation sets (FOOT_SETS) held in every
# class, replacing the class's motions: Maria's undead sword idle over the Trickster's (owner's video, 2026-12-19), Castor's lance
# attacks, Gladius's sword idle, Zenzel's magic attacks. Their sets get デフォルト衣装 too, as those of OUTFIT_LOOKS do (their outfits
# stay where they are): in a class they use the class's motions, their own with no class, in cutscenes, the hub, the personal outfit.
FOOT_DEFAULT_LOOKS = ["マーナ", "カストール", "グラディウス", "ゼンゼル"]
OUTFIT_GATE = ("JID_無職", "デフォルト衣装", "デモ", "拠点")
OUTFIT_FIELDS = ("体モデル", "足音", "鎧(服)材質", "足跡エフェクト")
OUTFIT_DEFAULT = "デフォルト衣装"
OUTFIT_NULL = "null"
# In a class she keeps the hood's glowing eyes (owner, 2026-12-15: the hooded draw only), without the hooded head's darker face (painted
# into its textures; owner: "Im only focussed on just the eyes"): a new entry right after Eshmel's hood entry for her hairstyle (the
# hooded head HD_<KASUMI_EYE_SOURCE>f) gives her, in a class (none of OUTFIT_GATE), the head HD_<KASUMI_EYE_COPY> and the hood entry's
# expressions. That head is a copy of her plain one, Character/HD/<KASUMI_EYE_SOURCE>/HD_<KASUMI_EYE_SOURCE>.bfres and .matb, made
# by the runtime as the game loads (the owner's own Eshmel wears the plain one: it stays as it is): the model an exact copy and the eye
# material with KASUMI_EYE_VALUES, the hooded head's (Character/HD/IsmF01f/HD_IsmF01f.matb): the emission that makes the glow and the
# iris gradient. The model keeps its own name inside (HD_<KASUMI_EYE_SOURCE>): with it renamed (adba3db, a3e018e) her face showed flat
# dark red, its textures (which the .matb binds) not found. Not the hooded head's BaseColorMultiplier0 either (0.491, 0.171, 0.060:
# the plain head's eye shader, EyeEx, applies it around the eyes too). Her hairstyle is the easter egg's (units.KASUMI_EGG: female, B),
# whose head is IsmF01.
OUTFIT_EYES = ("頭モデル", "表情アニメ")
KASUMI_EYE_SOURCE = "IsmF01"
KASUMI_EYE_COPY = "KsmF01"
KASUMI_EYE_MATERIAL = "Mat_Eye"
KASUMI_EYE_VALUES = (("EyeGradationBottomColor", (0x3f42a993, 0x3f3bc6a8, 0x3ee50481, 0x3f800000)),     # 0.760, 0.734, 0.447, 1
                     ("BlackEyeEmissionIntensity", (0x40c00000,)))                                       # 6.0 (the plain head: 1.0)


def apply_assets(data, looks=LIVING_LOOKS, forms=UNDERWORLD_FORMS, swaps=None, cutscene_faces=CUTSCENE_FACES, kasumi=None, generals=None):
    """AssetTable.bin with living and Underworld forms, and a list of what changed. The file grows (gamedata_edit.Editor); the runtime
    does the same in edit_assets(), step for step, so the bytes must match. `swaps` is asset_swaps(mapping): steps 3 and 4 need it.

    1. Each look U in `looks` (e.g. ドレイク冥闘士), L = U without 冥闘士 (ドレイク), x its character's asset key (AID_ドレイク):
         a new portrait entry FID_L, a copy of FID_U with 特殊 0 (no Underworld tint; a voice code ending in 9, the Underworld set,
         becomes 0: King Arago's generic Mme9 -> Mme0); the plain look entry ("AID_x" alone) gets 容姿 L, and a キーワード list of just
         SID_冥界兵 (the undead model) becomes empty; and, unless one exists, a new look entry "AID_x & SID_冥界兵" -> U with the
         keyword, so that an Underworld slot still shows him as the vanilla game does.
    2. Each AID_x of `forms`: L = the 容姿 of its plain look entry, U = L + 冥闘士: a new portrait entry FID_U, a copy of FID_L with
       特殊 1 (the tint), and a new look entry "AID_x & SID_冥界兵" -> U with the keyword.
    3. Each look U of `cutscene_faces` (カイ冥闘士), x the character whose "AID_x & SID_冥界兵" entry shows it, when x's slot is replaced
       by r: V = r's Underworld look (after 1 and 2). A new portrait entry FID_U本人, a copy of FID_U; every look entry showing U
       shows U本人 instead; and FID_U takes the content of FID_V (all but its key: voice, portrait, tint, eye and face centres; no
       voice when V has none), so the cutscene line that names U shows r.
    4. Each condition "AID_x & F" (F = AID_…冥将, a chapter flag) of an entry that also has "AID_x & SID_冥界兵", when x's slot is
       replaced by r: F in the condition becomes SID_冥界兵 (the condition now repeats the other), and, once per F, a new look entry
       "AID_r & F" -> r's Underworld look (as in 3, U本人 for a U of step 3) with the keyword.

    5. With `kasumi` (a KasumiLook: the second Eshmel is in), after step 2: FID_カスミ and FID_カスミ冥闘士 (特殊 1), copies of the
       Eshmel portrait entry the draw names (kasumi.portrait()) with the face in UI/Face/<KASUMI_FACE> (its own rig: kasumi_rig_file;
       the Underworld one in <KASUMI_FACE_UW>, without clipping) and its sex's voice; look entries "AID_カスミ" -> カスミ and "AID_カスミ & SID_冥界兵" -> カスミ冥闘士 (steps 3 and 4 then treat it as
       anyone's; an overwrite takes the face too); and in every look entry, beside Eshmel's alternatives, kasumi_alternatives(): the
       entry's condition list is rebuilt at the end of the data, its own alternatives first.

    7. After 4, Part 3 (PART3, which says why): for each AID_x with a look entry "AID_x & 3部" naming a look L3 (the last such; then
       those of PART3_EXTRA that have none, when an entry naming L3 has an alternative "AID_x & <another term>": Martila's; their
       vanilla Underworld entries are left as they are) and an
       Underworld look U (after 1 and 2) whose portrait's face differs from FID_L3's: a new portrait entry FID_L3冥闘士, a copy of
       FID_L3 with 特殊 1, and a new look entry "AID_x & SID_冥界兵 & 3部" -> L3冥闘士 with the keyword; each vanilla look entry with an
       alternative "AID_x & SID_冥界兵" gets "!3部" in every alternative (its condition list rebuilt at the end of the data) and the new
       entry takes the body animation sets (AB_) it adds; the copy's voice is U's portrait's when that ends in 9 (an Underworld set).
       And each vanilla look entry
       "AID_x & SID_冥界兵" with a look but no keyword (Sarang's) gets the keyword SID_冥界兵 (the template's list), as every other has.

    8. After 7, with `generals` (units.generals(): {PID_冥将_x: AID_x} of the replaced characters' speaker records): each alternative
       exactly "PID_冥将_x" also needs AID_x, and new look entries "PID_冥将_x" -> r's Underworld look (as step 4: U本人 for a U of step
       3) and, when step 7 gave r one, "PID_冥将_x & 3部" -> r's Part 3 Underworld look, with the keyword (r = swaps[AID_x]).

    6. After 4, on foot only (FOOT_SETS, which says why): each look entry adding one of a character's own on-foot animation sets gets
       FOOT_GUARD in each alternative that names the character and has no class term; in place when the entry has nothing but a
       condition and animations, else the sets move to a new animation-only entry (a copy of the first vanilla one), followed by
       copies of the later entries with body animations that may hold for that look (only those sets; the character added).

    New portrait entries go after the last of 容姿情報 (with a label each, as every entry has), new look entries after the last of
    アセットテーブル: later entries win, so an Underworld entry overrides the plain one, as Cai's does. A new look entry is a copy of
    the vanilla "AID_ブレザ & SID_冥界兵" entry (only its condition, look and keyword set). Its condition lists go at the end of the data."""
    b = gamedata_bin.GameDataBin(bytes(data))
    e = gamedata_edit.Editor(data)
    assets, faces = b.table("アセットテーブル"), b.table("容姿情報")
    f_cond, f_look, f_kw = (assets.field(n).off for n in ("条件", "容姿", "キーワード"))
    f_voice, f_special, f_face = faces.field("ボイス").off, faces.field("特殊").off, faces.field("フェイス").off
    swaps = swaps or {}
    changes = []
    if kasumi is not None:
        forms = list(forms) + [KASUMI_SLOT_FORM]

    def strings(at):
        n, arr = b.u32(at) & 0xFFFF, b.ptr(at + 8)
        return [] if arr is None else [b.string(arr + 8 * i) for i in range(n)]

    def alts(rec):
        word, arr = b.u32(rec + f_cond), b.ptr(rec + f_cond + 8)
        return [] if arr is None else [strings(arr + (word >> 16) * i) for i in range(word & 0xFFFF)]

    entries = list(assets.records())
    conds = {rec: alts(rec) for rec in entries}
    fids = {}
    for rec in faces.records():
        fids.setdefault(b.key(rec), rec)
    template = next((r for r in entries if b.string(r + f_look) == "ブレザ冥闘士" and ["AID_ブレザ", UNDERWORLD] in conds[r]), None)

    def plain_of(aid):
        return next((r for r in entries if [aid] in conds[r]), None)

    def has_underworld(aid):
        return any([aid, UNDERWORLD] in conds[r] for r in entries)

    new_faces = []      # (source portrait entry, new key, 特殊 or None to keep, voice or None to keep, face or None to keep)
    new_looks = []      # ([condition terms], look, with the keyword SID_冥界兵)
    for look in looks:
        living = look[:-len("冥闘士")]
        src = fids.get("FID_" + look)
        aid = next((alt[0] for r in entries if b.string(r + f_look) == look for alt in conds[r] if alt and alt[0].startswith("AID_")),
                   None)
        plain = plain_of(aid) if aid else None
        if src is None or plain is None or "FID_" + living in fids:
            changes.append("%s: skipped" % look)
            continue
        voice = b.string(src + f_voice) or ""
        new_faces.append((src, "FID_" + living, 0, voice[:-1] + "0" if voice.endswith("9") else None, None))
        e.set_ptr(plain + f_look, living)
        changes.append("%s: living look %s" % (aid, living))
        if strings(plain + f_kw) == [UNDERWORLD]:
            e.u32(plain + f_kw, e.u32(plain + f_kw) & 0xFFFF0000)
            changes.append("%s: living model" % aid)
        if not has_underworld(aid):
            new_looks.append(([aid, UNDERWORLD], look, True))
    for stem in forms:
        aid = "AID_" + stem
        plain = next((r for r in entries if [aid] in conds[r] and b.string(r + f_look)), None)
        living = plain is not None and b.string(plain + f_look)
        if not living or "FID_" + living not in fids or "FID_" + living + "冥闘士" in fids or has_underworld(aid):
            changes.append("%s: skipped" % aid)
            continue
        new_faces.append((fids["FID_" + living], "FID_" + living + "冥闘士", 1, None, None))
        new_looks.append(([aid, UNDERWORLD], living + "冥闘士", True))
    # The second Eshmel: its portrait entries FID_カスミ and FID_カスミ冥闘士 (tinted), copies of the Eshmel portrait entry its draw
    # names, with the face in its own rig (UI/Face/<KASUMI_FACE>, made by kasumi_rig_file) and its sex's voice; the look entries
    # "AID_カスミ" -> カスミ (after Eshmel's, which name Eshmel's portraits) and "AID_カスミ & SID_冥界兵" -> カスミ冥闘士 (steps 3 and 4 then
    # treat it as anyone's); then (kasumi_alts) an alternative for KASUMI_AID beside each of Eshmel's in every look entry.
    kasumi_alts = []    # (its index, look entry, [new alternatives])
    if kasumi is not None:
        src = fids.get("FID_" + kasumi.portrait())
        face = b.string(src + f_face) if src is not None else None
        if not face or "_" not in face or "FID_" + KASUMI_LOOK in fids or "FID_" + KASUMI_LOOK + "冥闘士" in fids:
            changes.append("FID_%s: skipped" % KASUMI_LOOK)
        else:
            skin = face[face.index("_"):]
            new_faces.append((src, "FID_" + KASUMI_LOOK, 0, kasumi.voice(), KASUMI_FACE + skin))
            new_faces.append((src, "FID_" + KASUMI_LOOK + "冥闘士", 1, kasumi.voice(), KASUMI_FACE_UW + skin))
            new_looks.append(([KASUMI_AID], KASUMI_LOOK, False))
            new_looks.append(([KASUMI_AID, UNDERWORLD], KASUMI_LOOK + "冥闘士", True))
        for i, r in enumerate(entries):
            alts = kasumi_alternatives(conds[r], kasumi)
            if alts and b.u32(r + f_cond) >> 16 == 16:
                kasumi_alts.append((i, r, alts))

    def underworld_look(aid):
        """aid's Underworld look after steps 1 and 2: its new look entry's, else that of the last "aid & SID_冥界兵" entry with one."""
        for terms, look, _ in new_looks:
            if terms == [aid, UNDERWORLD]:
                return look
        found = None
        for r in entries:
            if [aid, UNDERWORLD] in conds[r] and b.string(r + f_look):
                found = b.string(r + f_look)
        return found

    def face_source(look):
        """(portrait entry, 特殊, voice, face) that FID_<look> is or is made from (None: keep the entry's), or None when there is none."""
        if "FID_" + look in fids:
            return fids["FID_" + look], None, None, None
        return next(((src, special, voice, face) for src, key, special, voice, face in new_faces if key == "FID_" + look), None)

    # 3. the portraits the cutscenes name
    renamed = {}        # look -> the name of its copy
    overwrite = []      # (portrait entry to overwrite, its look, the look it now shows, (source, 特殊, voice))
    for u in cutscene_faces:
        aid = next((alt[0] for r in entries if b.string(r + f_look) == u for alt in conds[r] if len(alt) == 2 and alt[1] == UNDERWORLD),
                   None)
        if aid not in swaps:
            continue
        v = underworld_look(swaps[aid])
        src = face_source(v) if v else None
        dst = fids.get("FID_" + u)
        if src is None or dst is None or "FID_" + u + OWN_COPY in fids:
            changes.append("%s: skipped" % u)
            continue
        new_faces.append((dst, "FID_" + u + OWN_COPY, None, None, None))
        renamed[u] = u + OWN_COPY
        overwrite.append((dst, u, v, src))
    for r in entries:
        look = b.string(r + f_look)
        if look in renamed:
            e.set_ptr(r + f_look, renamed[look])
            changes.append("%s -> %s" % (look, renamed[look]))
    # 4. the chapter flags
    flags = set()
    conds_now = {r: [list(alt) for alt in conds[r]] for r in entries}     # the conditions as this step leaves them (for step 6)
    for r in entries:
        word, arr = b.u32(r + f_cond), b.ptr(r + f_cond + 8)
        for k, alt in enumerate(conds[r]):
            if not (len(alt) == 2 and alt[0].startswith("AID_") and not alt[0].endswith(FLAG_SUFFIX) and alt[0] in swaps
                    and alt[1].startswith("AID_") and alt[1].endswith(FLAG_SUFFIX) and [alt[0], UNDERWORLD] in conds[r]):
                continue
            e.set_ptr(b.ptr(arr + (word >> 16) * k + 8) + 8, UNDERWORLD)
            conds_now[r][k][1] = UNDERWORLD
            changes.append("%s & %s: needs %s" % (alt[0], alt[1], UNDERWORLD))
            if alt[1] in flags:
                continue
            flags.add(alt[1])
            v = underworld_look(swaps[alt[0]])
            if v is None:
                changes.append("%s: skipped" % alt[1])
                continue
            new_looks.append(([swaps[alt[0]], alt[1]], renamed.get(v, v), True))
    # 7. Part 3
    f_anim = next((f.off for f in assets.fields if f.name == "アニメ" and f.size == 16), None)
    rebuild = []        # look entries whose condition list (conds_now) is rebuilt at the end of the data (steps 7 and 8)
    part3_anims = {}    # index of a new look entry -> the body animation sets of the entries it guards
    part3 = {}          # AID_x -> the look of its last "AID_x & 3部" entry, in the order of their first
    for r in entries:
        look = b.string(r + f_look)
        for alt in conds[r]:
            if look and len(alt) == 2 and alt[0].startswith("AID_") and alt[1] == PART3:
                part3[alt[0]] = look
    for aid, l3 in PART3_EXTRA.items():
        if aid not in part3 and any(b.string(r + f_look) == l3 and len(alt) == 2 and alt[0] == aid for r in entries for alt in conds[r]):
            part3[aid] = l3
    for aid, l3 in part3.items():
        u = underworld_look(aid)
        src = fids.get("FID_" + l3)
        uw = face_source(u) if u else None
        if src is None or uw is None:
            continue
        if b.string(src + f_face) == (uw[3] or b.string(uw[0] + f_face)):
            changes.append("%s: Part 3 face already Underworld" % aid)
            continue
        if "FID_" + l3 + "冥闘士" in fids:
            changes.append("%s: skipped" % l3)
            continue
        uw_voice = uw[2] or b.string(uw[0] + f_voice) or ""
        new_faces.append((src, "FID_" + l3 + "冥闘士", 1, uw_voice if uw_voice.endswith("9") else None, None))
        new_looks.append(([aid, UNDERWORLD, PART3], l3 + "冥闘士", True))
        for i, r in enumerate(entries if aid not in PART3_EXTRA else ()):
            if [aid, UNDERWORLD] not in conds[r]:
                continue
            conds_now[r] = [alt + ["!" + PART3] for alt in conds_now[r]]
            if r not in rebuild:
                rebuild.append(r)
            if f_anim is not None:
                part3_anims.setdefault(len(new_looks) - 1, []).extend(a for a in strings(r + f_anim) if a.startswith("AB_"))
            changes.append("look entry %d: not in Part 3" % i)
    for r in entries if template is not None else ():
        if b.string(r + f_look) and not strings(r + f_kw) and any(
                len(alt) == 2 and alt[0].startswith("AID_") and alt[1] == UNDERWORLD for alt in conds[r]):
            e.u32(r + f_kw, (e.u32(r + f_kw) & 0xFFFF0000) | 1)
            e.copy_ptr(r + f_kw + 8, template + f_kw + 8)
            changes.append("%s: undead model" % b.string(r + f_look))
    # 8. the Underworld generals' speaker records
    generals = generals or {}
    general_done = set()
    for r in entries:
        for k, alt in enumerate(conds[r]):
            if len(alt) != 1 or alt[0] not in generals or generals[alt[0]] not in swaps:
                continue
            pid, aid = alt[0], generals[alt[0]]
            conds_now[r][k] = conds_now[r][k] + [aid]
            if r not in rebuild:
                rebuild.append(r)
            changes.append("%s: needs %s" % (pid, aid))
            if pid in general_done:
                continue
            general_done.add(pid)
            rep = swaps[aid]
            u = underworld_look(rep)
            if u is None:
                changes.append("%s: skipped" % pid)
                continue
            new_looks.append(([pid], renamed.get(u, u), True))
            p3 = next((look for terms, look, _ in new_looks if terms == [rep, UNDERWORLD, PART3]), None)
            if p3 is not None:
                new_looks.append(([pid, PART3], p3, True))
    if new_looks and template is None:
        changes.append("no template look entry: no Underworld forms added")
        new_looks, rebuild, part3_anims = [], [], {}
    # 6. on foot only (FOOT_SETS)
    only_cond_anim = {f_cond + 8, None if f_anim is None else f_anim + 8}

    def pointers(rec):
        return {o for o in range(0, assets.rec_size, 8) if rec + o in b.ptrs}

    anim_tpl = next((r for r in entries if pointers(r) == only_cond_anim), None)
    kasumi_recs = {r for _, r, _ in kasumi_alts}
    guard_alts = []     # (look entry, [alternatives]): its condition list, rebuilt in place
    anim_cuts = []      # (look entry, [indices of the sets it keeps])
    anim_looks = []     # ([alternatives], [sets]): new look entries with only a condition and animations
    look_keys = {alt[0] for r in entries for alt in conds[r] if len(alt) == 1 and alt[0].startswith("AID_")}
    for aid, sets in FOOT_SETS.items() if f_anim is not None else ():
        moved = {}      # index -> (alternatives, sets)
        for i, r in enumerate(entries):
            anims = strings(r + f_anim)
            foot = [s for s in anims if s in sets]
            if not foot or r in kasumi_recs or not any(aid in alt for alt in conds[r]):
                continue
            alts, n = [], 0
            for alt in conds_now[r]:
                if aid in alt and not any(t in FOOT_CLASS_TERMS or t.startswith("JID_") for t in alt):
                    alts.append(alt + FOOT_GUARD)
                    n += 1
                else:
                    alts.append(list(alt))
            if not n:
                continue
            if pointers(r) == only_cond_anim and foot == anims:
                guard_alts.append((r, alts))
                changes.append("look entry %d: %s on foot only" % (i, ", ".join(foot)))
            elif anim_tpl is None:
                changes.append("look entry %d: %s: skipped (no template)" % (i, ", ".join(foot)))
            else:
                anim_cuts.append((r, [k for k, s in enumerate(anims) if s not in foot]))
                moved[i] = (alts, foot)
                changes.append("look entry %d: %s on foot only, in a new look entry" % (i, ", ".join(foot)))
        if not moved:
            continue
        # from the first moved entry on, in order: the moved sets, and each later entry with body animations (AB_) that may hold for
        # this look (no alternative needing another look), again with only those, for this look only
        again = 0
        for j in range(min(moved), len(entries)):
            if j in moved:
                anim_looks.append(moved[j])
                continue
            body = [s for s in strings(entries[j] + f_anim) if s.startswith("AB_")]
            alts = [alt + ([] if aid in alt else [aid]) for alt in conds_now[entries[j]]
                    if not any(t != aid and t in look_keys for t in alt)]
            if body and alts:
                anim_looks.append((alts, body))
                again += 1
        changes.append("%s: %d later look entries again after its own" % (aid, again))
    # the moved sets leave their entries: the kept ones close up, the freed pointers go (in place, before the inserts)
    for r, keep in anim_cuts:
        word, arr = b.u32(r + f_anim), b.ptr(r + f_anim + 8)
        e.copy_ptrs([(arr + 8 * j, arr + 8 * k) for j, k in enumerate(keep) if j != k])
        for j in range(len(keep), word & 0xFFFF):
            e.clear_ptr(arr + 8 * j)
            e.data[arr + 8 * j:arr + 8 * j + 8] = bytes(8)
        e.u32(r + f_anim, (word & 0xFFFF0000) | len(keep))
        if not keep:
            e.clear_ptr(r + f_anim + 8)
            e.data[r + f_anim + 8:r + f_anim + 16] = bytes(8)

    labels = {name: at for at, name in b.labels}
    H = gamedata_bin.HEADER
    face_recs = list(faces.records())
    face_end, look_end, data_end = face_recs[-1] + faces.rec_size, entries[-1] + assets.rec_size, b.data_size
    face_raw = b"".join(bytes(b.d[H + src:H + src + faces.rec_size]) for src, *_ in new_faces)
    look_raw = bytes(b.d[H + template:H + template + assets.rec_size]) * len(new_looks) if new_looks else b""
    if anim_looks:
        look_raw += bytes(b.d[H + anim_tpl:H + anim_tpl + assets.rec_size]) * len(anim_looks)
    # the end of the data: each new look entry's condition (one alternative: its header, then its strings), then each condition list
    # the second Eshmel's alternatives make: all the alternatives' headers (the entry's own copied, then the new), then the new strings;
    # then step 6's: each rebuilt condition list (the headers, then the strings), then each new animation entry's condition list and its
    # animation list
    aux_size = sum(16 + 8 * len(terms) for terms, _, _ in new_looks) + 8 * sum(len(v) for v in part3_anims.values())
    aux_size += sum(16 * ((b.u32(r + f_cond) & 0xFFFF) + len(alts)) + 8 * sum(len(a) for a in alts) for _, r, alts in kasumi_alts)
    aux_size += sum(16 * len(alts) + 8 * sum(len(a) for a in alts) for alts in [conds_now[r] for r in rebuild] + [a for _, a in guard_alts])
    aux_size += sum(16 * len(alts) + 8 * sum(len(a) for a in alts) + 8 * len(sets) for alts, sets in anim_looks)
    aux_raw = bytes(aux_size)
    # in place, at the offsets of the file as it is: the record counts of the two tables
    e.u32(labels["容姿情報"] + 0x10, (len(face_recs) + len(new_faces)) << 16)
    e.u32(labels["アセットテーブル"] + 0x10, (len(entries) + len(new_looks) + len(anim_looks)) << 16)
    # the inserts, from the end of the file down, so that each lands where the file as it is says
    e.insert(data_end, aux_raw)
    e.insert(face_end, face_raw)
    e.insert(look_end, look_raw)

    def now(at):
        """Where an offset of the file as it was is now."""
        return at + (len(look_raw) if at >= look_end else 0) + (len(face_raw) if at >= face_end else 0) + (
            len(aux_raw) if at >= data_end else 0)

    face_row = max(b.u32(r + 0x14) >> 16 for r in face_recs)
    for i, (src, key, special, voice, face) in enumerate(new_faces):
        rec = now(face_end) - len(face_raw) + faces.rec_size * i   # the inserted block starts where face_end was, moved by look_raw
        e.u32(rec + 0x10, 0x10000 | (len(face_recs) + i))
        e.u32(rec + 0x14, (face_row + 1 + i) << 16)
        for o in range(0, faces.rec_size, 8):
            if src + o in b.ptrs:
                e.copy_ptr(rec + o, now(src + o))
        e.set_ptr(rec + 8, key)
        if voice is not None:
            e.set_ptr(rec + f_voice, voice)
        if face is not None:
            e.set_ptr(rec + f_face, face)
        if special is not None:
            e.data[rec + f_special] = special
        e.add_label(rec, key)
        changes.append("%s (%s)" % (key, "copy" if special is None else "tint" if special else "no tint"))
    # 3, the overwrites: every source is read before any is written (a lord may play another lord). A field the source has no
    # pointer in (Katarina has no voice) stops being one.
    copies, clears = [], []
    for dst, u, v, (src, special, voice, face) in overwrite:
        e.data[now(dst) + 0x20:now(dst) + faces.rec_size] = b.d[H + src + 0x20:H + src + faces.rec_size]
        for o in range(0x20, faces.rec_size, 8):
            if src + o in b.ptrs:
                copies.append((now(dst) + o, now(src + o)))
            elif dst + o in b.ptrs:
                clears.append(now(dst) + o)
    e.copy_ptrs(copies)
    for at in clears:
        e.clear_ptr(at)
    for dst, u, v, (src, special, voice, face) in overwrite:
        if voice is not None:
            e.set_ptr(now(dst) + f_voice, voice)
        if face is not None:
            e.set_ptr(now(dst) + f_face, face)
        if special is not None:
            e.data[now(dst) + f_special] = special
        changes.append("FID_%s shows %s" % (u, v))
    look_row = max(b.u32(r + 0x14) >> 16 for r in entries)
    lists = now(data_end) - len(aux_raw)
    for i, (terms, look, keyword) in enumerate(new_looks):
        rec = look_end + assets.rec_size * i
        e.u32(rec + 0x10, 0x10000 | (len(entries) + i))
        e.u32(rec + 0x14, (look_row + 1 + i) << 16)
        e.u32(rec + f_cond, 1 | 16 << 16)
        e.set_ptr(rec + f_cond + 8, lists)
        e.set_ptr(rec + f_look, look)
        if keyword:
            e.u32(rec + f_kw, 1 | 8 << 16)
            e.copy_ptr(rec + f_kw + 8, now(template + f_kw + 8))
        else:                                       # an empty list, as the game's are
            e.u32(rec + f_kw, 8 << 16)
            e.data[rec + f_kw + 8:rec + f_kw + 16] = bytes(8)
        e.u32(lists, len(terms) | 8 << 16)
        e.set_ptr(lists + 8, lists + 16)
        for k, t in enumerate(terms):
            e.set_ptr(lists + 16 + 8 * k, t)
        changes.append("%s -> %s" % (" & ".join(terms), look))
        lists += 16 + 8 * len(terms)
        sets = part3_anims.get(i, [])
        if sets:
            e.u32(rec + f_anim, len(sets) | 8 << 16)
            e.set_ptr(rec + f_anim + 8, lists)
            for m, a in enumerate(sets):
                e.set_ptr(lists + 8 * m, a)
            lists += 8 * len(sets)
    # the second Eshmel's alternatives: the entry's condition list moves to the end of the data, its own alternatives first (their
    # headers copied: their strings stay where they are), then the new ones
    for i, r, alts in kasumi_alts:
        word, arr = b.u32(r + f_cond), b.ptr(r + f_cond + 8)
        n = word & 0xFFFF
        strs = lists + 16 * (n + len(alts))
        e.u32(now(r) + f_cond, (n + len(alts)) | 16 << 16)
        e.set_ptr(now(r) + f_cond + 8, lists)
        for k in range(n):
            src = arr + 16 * k
            e.data[lists + 16 * k:lists + 16 * k + 16] = b.d[H + src:H + src + 16]
            if src + 8 in b.ptrs:
                e.copy_ptr(lists + 16 * k + 8, now(src + 8))
        for j, alt in enumerate(alts):
            at = lists + 16 * (n + j)
            e.u32(at, len(alt) | 8 << 16)
            e.set_ptr(at + 8, strs)
            for m, t in enumerate(alt):
                e.set_ptr(strs + 8 * m, t)
            strs += 8 * len(alt)
        lists = strs
        changes.append("look entry %d: + %s" % (i, " | ".join(" & ".join(a) for a in alts)))

    # step 6: a condition list of alternatives (lists of terms) at `lists`: the headers, then the strings; returns where it ends
    def cond_list(at, alts):
        strs = at + 16 * len(alts)
        for k, alt in enumerate(alts):
            e.u32(at + 16 * k, len(alt) | 8 << 16)
            e.set_ptr(at + 16 * k + 8, strs)
            for m, t in enumerate(alt):
                e.set_ptr(strs + 8 * m, t)
            strs += 8 * len(alt)
        return strs

    for r, alts in [(r, conds_now[r]) for r in rebuild] + guard_alts:
        e.u32(now(r) + f_cond, len(alts) | 16 << 16)
        e.set_ptr(now(r) + f_cond + 8, lists)
        lists = cond_list(lists, alts)
    for i, (alts, sets) in enumerate(anim_looks):
        rec = look_end + assets.rec_size * (len(new_looks) + i)
        e.u32(rec + 0x10, 0x10000 | (len(entries) + len(new_looks) + i))
        e.u32(rec + 0x14, (look_row + 1 + len(new_looks) + i) << 16)
        e.u32(rec + f_cond, len(alts) | 16 << 16)
        e.set_ptr(rec + f_cond + 8, lists)
        lists = cond_list(lists, alts)
        e.u32(rec + f_anim, len(sets) | 8 << 16)
        e.set_ptr(rec + f_anim + 8, lists)
        for m, s in enumerate(sets):
            e.set_ptr(lists + 8 * m, s)
        lists += 8 * len(sets)
    return e.build(), changes


def foot_line(changes):
    """The log line for step 6 of apply_assets (on foot only)."""
    guarded = sum(1 for c in changes if c.endswith(" on foot only"))
    moved = sum(1 for c in changes if c.endswith(" on foot only, in a new look entry"))
    again = sum(int(c.split(": ")[1].split()[0]) for c in changes if c.endswith(" later look entries again after its own"))
    return "randomizer: AssetTable.bin: on foot only: %d look entries guarded, %d moved to new ones, %d re-added after them" % (
        guarded, moved, again)


def part3_line(changes):
    """The log line for step 7 of apply_assets (Part 3)."""
    added = sum(1 for c in changes if " & %s & %s -> " % (UNDERWORLD, PART3) in c)
    same = sum(1 for c in changes if c.endswith(": Part 3 face already Underworld"))
    models = sum(1 for c in changes if c.endswith(": undead model"))
    guarded = sum(1 for c in changes if c.endswith(": not in Part 3"))
    return ("randomizer: AssetTable.bin: Part 3: %d Underworld portraits added, %d already their Part 3 face, %d undead models, "
            "%d Part 1 Underworld looks not in Part 3" % (added, same, models, guarded))


def generals_line(changes):
    """The log line for step 8 of apply_assets (the Underworld generals' speaker records)."""
    needs = sum(1 for c in changes if c.startswith("PID_冥将_") and ": needs AID_" in c)
    added = sum(1 for c in changes if c.startswith("PID_冥将_") and " -> " in c)
    return "randomizer: AssetTable.bin: Underworld generals: %d speaker alternatives need their own look, %d look entries added" % (
        needs, added)


def assets_line(changes, edited):
    return "randomizer: AssetTable.bin: %d changes (fnv1a64 %016x)" % (len(changes), fnv1a64(edited))


def apply_outfits(data, looks=OUTFIT_LOOKS, foot=FOOT_DEFAULT_LOOKS):
    """AssetTable.bin (as apply_assets left it) with class outfits for `looks` (OUTFIT_LOOKS, which says why), and a list of what
    changed. The runtime does the same in assets_outfits(), step for step, so the bytes must match.

    For each AID_x of `looks`, its own look entry R (the first with an alternative "AID_x" alone and a body model):
      - a new look entry O right after R: a copy of the first entry with only a condition and animations, with R's alternatives each
        times OUTFIT_GATE (R's first alternative and JID_無職, and デフォルト衣装, ...), R's OUTFIT_FIELDS (the same pointers), and lists
        of its own: R's accessories but the "null(...)" ones, R's body animation sets (AB_);
      - R loses its OUTFIT_FIELDS and gets lists of its own (lists are shared between entries: none is edited in place): its
        accessories with each "<name>(<point>)" as "null(<point>)", its animations without the AB_ sets;
      - each entry with only a condition and animations that adds one of FOOT_SETS[AID_x] gets OUTFIT_DEFAULT in each alternative that
        names AID_x and has none of OUTFIT_GATE (its condition list rebuilt at the end of the data).
    Then the same for each AID_x of `foot` (FOOT_DEFAULT_LOOKS, which says why), whose outfits stay as they are.
    And each entry with an alternative naming ESHMEL_HOOD: each alternative naming KASUMI_AID with none of OUTFIT_GATE becomes that
    alternative times OUTFIT_GATE, in its place (its condition list rebuilt at the end of the data, after the others); when the entry
    sets the head HD_<KASUMI_EYE_SOURCE>f (the hood entry of her hairstyle), a new look entry E right after it (a copy of the same
    template) has those alternatives each with all of OUTFIT_GATE negated (in a class), the head HD_<KASUMI_EYE_COPY>, the entry's
    expressions (the same pointer), and no animations.
    The new lists go at the end of the data (for each R or E in file order: O's condition list, O's accessories and animations, R's
    accessories and animations; E's condition list; then the rebuilt conditions), the new entries after theirs from the last up, and
    every look entry's
    header (u32 count << 16 | index, u32 row << 16) then follows its position: index = position, row = the vanilla row of that
    position (new positions past the old end: the last row + 1, + 2...)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    assets = b.table("アセットテーブル")
    if not {"条件", "アニメ", "アクセサリ", *OUTFIT_FIELDS} <= {f.name for f in assets.fields}:
        return bytes(data), []          # not the table this knows (the runtime logs it and leaves it)
    f_cond, f_anim, f_acc = (assets.field(n).off for n in ("条件", "アニメ", "アクセサリ"))
    moved = [assets.field(n) for n in OUTFIT_FIELDS]
    names = {f.name for f in assets.fields}
    eye_fields = [assets.field(n) for n in OUTFIT_EYES] if set(OUTFIT_EYES) <= names else None
    H, size = gamedata_bin.HEADER, assets.rec_size
    changes = []

    def strings(at):
        n, arr = b.u32(at) & 0xFFFF, b.ptr(at + 8)
        return [] if arr is None else [b.string(arr + 8 * i) for i in range(n)]

    def alts(rec):
        word, arr = b.u32(rec + f_cond), b.ptr(rec + f_cond + 8)
        return [] if arr is None else [strings(arr + (word >> 16) * i) for i in range(word & 0xFFFF)]

    def pointers(rec):
        return {o for o in range(0, size, 8) if rec + o in b.ptrs}

    def nulled(a):
        return a if a.startswith(OUTFIT_NULL + "(") or "(" not in a else OUTFIT_NULL + a[a.index("("):]

    entries = list(assets.records())
    conds = {rec: alts(rec) for rec in entries}
    only_anim = {f_cond + 8, f_anim + 8}
    tpl = next((r for r in entries if pointers(r) == only_anim), None)
    outfits = []        # (R, AID_x, [O's alternatives], [O's accessories], [O's sets], [R's accessories], [R's animations])
    for stem in looks:
        aid = "AID_" + stem
        own = next((r for r in entries if [aid] in conds[r] and b.ptr(r + moved[0].off) is not None), None)
        if own is None or tpl is None:
            changes.append("%s: skipped" % aid)
            continue
        acc, anims = strings(own + f_acc), strings(own + f_anim)
        outfits.append((own, aid, [alt + [g] for alt in conds[own] for g in OUTFIT_GATE],
                        [a for a in acc if nulled(a) != a], [a for a in anims if a.startswith("AB_")],
                        [nulled(a) for a in acc], [a for a in anims if not a.startswith("AB_")]))
    outfits.sort(key=lambda o: o[0])
    gated = []          # (entry, [alternatives]): its condition list, rebuilt at the end of the data
    eyes = []           # (the hood entry, [E's alternatives])
    foot_aids = [o[1] for o in outfits] + ["AID_" + stem for stem in foot if "AID_" + stem not in {o[1] for o in outfits}]
    for aid in foot_aids:
        sets = FOOT_SETS.get(aid, [])
        for i, r in enumerate(entries):
            foot = [s for s in strings(r + f_anim) if s in sets]
            if not foot or pointers(r) != only_anim:
                continue
            new = [alt + [OUTFIT_DEFAULT] if aid in alt and not any(t in OUTFIT_GATE for t in alt) else list(alt) for alt in conds[r]]
            if new != conds[r]:
                gated.append((r, new))
                changes.append("look entry %d: %s with the personal outfit only" % (i, ", ".join(foot)))
    for i, r in enumerate(entries):         # the second Eshmel's hood (the easter egg's)
        if not any(ESHMEL_HOOD in alt for alt in conds[r]):
            continue
        new = []
        for alt in conds[r]:
            if KASUMI_AID in alt and not any(t in OUTFIT_GATE for t in alt):
                new += [alt + [g] for g in OUTFIT_GATE]
            else:
                new.append(list(alt))
        if new != conds[r]:
            gated.append((r, new))
            changes.append("look entry %d: the second Eshmel's hood, personal outfit only" % i)
            if eye_fields is not None and b.string(r + eye_fields[0].off) == "HD_" + KASUMI_EYE_SOURCE + "f":
                eyes.append((r, [alt + ["!" + g for g in OUTFIT_GATE] for alt in conds[r]
                                 if KASUMI_AID in alt and not any(t in OUTFIT_GATE for t in alt)]))
                changes.append("look entry %d: the second Eshmel's hooded head in a class" % i)
    if not outfits and not gated:
        return bytes(data), changes

    def cond_size(alts):
        return 16 * len(alts) + 8 * sum(len(a) for a in alts)
    aux_size = sum(cond_size(o[2]) + 8 * (len(o[3]) + len(o[4]) + len(o[5]) + len(o[6])) for o in outfits)
    aux_size += sum(cond_size(a) for _, a in gated) + sum(cond_size(a) for _, a in eyes)
    inserts = sorted([(o[0], o) for o in outfits] + [(h, (h, a)) for h, a in eyes], key=lambda x: x[0])   # (after it, what)
    labels = {name: at for at, name in b.labels}
    data_end, n = b.data_size, len(inserts)
    e = gamedata_edit.Editor(data)
    e.u32(labels["アセットテーブル"] + 0x10, (len(entries) + n) << 16)
    # the inserts: the lists at the end of the data, then the new entries from the last up
    e.insert(data_end, bytes(aux_size))
    tpl_raw = bytes(b.d[H + tpl:H + tpl + size])
    for pos, _ in reversed(inserts):
        e.insert(pos + size, tpl_raw)

    def now(at):
        """Where an offset of the file as it was is now."""
        return at + size * sum(1 for pos, _ in inserts if pos + size <= at) + (aux_size if at >= data_end else 0)

    def cond_list(at, alts):
        strs = at + 16 * len(alts)
        for k, alt in enumerate(alts):
            e.u32(at + 16 * k, len(alt) | 8 << 16)
            e.set_ptr(at + 16 * k + 8, strs)
            for m, t in enumerate(alt):
                e.set_ptr(strs + 8 * m, t)
            strs += 8 * len(alt)
        return strs

    def string_list(field, at, items):
        """The string list field at `field` lists `items`, written at `at` (none: empty); returns where they end."""
        e.u32(field, len(items) | 8 << 16)
        if not items:
            e.clear_ptr(field + 8)
            e.data[field + 8:field + 16] = bytes(8)
            return at
        e.set_ptr(field + 8, at)
        for m, t in enumerate(items):
            e.set_ptr(at + 8 * m, t)
        return at + 8 * len(items)

    lists = data_end + size * n
    for k, (pos, item) in enumerate(inserts):
        rec = pos + size * (k + 1)          # right after R (or the hood entry), which the k new entries before it have moved
        mine = pos + size * k               # R (or the hood entry) itself
        if len(item) == 2:                  # E: the hooded head in a class
            e_alts = item[1]
            e.u32(rec + f_cond, len(e_alts) | 16 << 16)
            e.set_ptr(rec + f_cond + 8, lists)
            lists = cond_list(lists, e_alts)
            e.set_ptr(rec + eye_fields[0].off, "HD_" + KASUMI_EYE_COPY)     # her plain head's copy, glowing
            f = eye_fields[1]                                                # the hood entry's expressions
            e.data[rec + f.off:rec + f.off + f.size] = b.d[H + pos + f.off:H + pos + f.off + f.size]
            if pos + f.off in b.ptrs:
                e.copy_ptr(rec + f.off, mine + f.off)
            lists = string_list(rec + f_acc, lists, [])
            lists = string_list(rec + f_anim, lists, [])
            continue
        own, aid, o_alts, o_acc, o_sets, r_acc, r_anims = item
        e.u32(rec + f_cond, len(o_alts) | 16 << 16)
        e.set_ptr(rec + f_cond + 8, lists)
        lists = cond_list(lists, o_alts)
        for f in moved:                     # O takes R's outfit fields, R loses them
            e.data[rec + f.off:rec + f.off + f.size] = b.d[H + own + f.off:H + own + f.off + f.size]
            for o in range(f.off, f.off + f.size, 8):
                if own + o in b.ptrs:
                    e.copy_ptr(rec + o, mine + o)
                    e.clear_ptr(mine + o)
            e.data[mine + f.off:mine + f.off + f.size] = bytes(f.size)
            if f.size == 16:                # a list: empty, its element size kept
                e.u32(mine + f.off, b.u32(own + f.off) & 0xFFFF0000)
        lists = string_list(rec + f_acc, lists, o_acc)
        lists = string_list(rec + f_anim, lists, o_sets)
        lists = string_list(mine + f_acc, lists, r_acc)
        lists = string_list(mine + f_anim, lists, r_anims)
        changes.append("%s: class outfits (look entry %d)" % (aid, entries.index(own)))
    for r, alts in gated:
        e.u32(now(r) + f_cond, len(alts) | 16 << 16)
        e.set_ptr(now(r) + f_cond + 8, lists)
        lists = cond_list(lists, alts)
    # every look entry's header follows its position
    rows = [b.u32(r + 0x14) >> 16 for r in entries]
    for i in range(len(entries) + n):
        at = entries[0] + size * i
        e.u32(at + 0x10, (e.u32(at + 0x10) & 0xFFFF0000) | i)
        e.u32(at + 0x14, (rows[i] if i < len(rows) else rows[-1] + 1 + i - len(rows)) << 16)
    return e.build(), changes


def outfit_line(changes, edited):
    """The log line for apply_outfits."""
    looks = sum(1 for c in changes if ": class outfits (look entry " in c)
    gated = sum(1 for c in changes if c.endswith(" with the personal outfit only"))
    hood = sum(1 for c in changes if c.endswith(": the second Eshmel's hood, personal outfit only"))
    eyes = sum(1 for c in changes if c.endswith(": the second Eshmel's hooded head in a class"))
    skipped = sum(1 for c in changes if c.endswith(": skipped"))
    return ("randomizer: AssetTable.bin: class outfits: %d looks, %d animation entries with the personal outfit only, %d second Eshmel "
            "hood entries, %d hooded heads in a class, %d skipped (fnv1a64 %016x)" % (looks, gated, hood, eyes, skipped, fnv1a64(edited)))


def kasumi_eye_paths():
    """{the copy's path in the RomFS: the source's} of her glowing head's two files (OUTFIT_EYES, which says why), zstd as the game's.
    The model is copied as it is; the material is edited (kasumi_eye_material)."""
    return {"Character/HD/%s/HD_%s.%s.zst" % (KASUMI_EYE_COPY, KASUMI_EYE_COPY, kind):
            "Character/HD/%s/HD_%s.%s.zst" % (KASUMI_EYE_SOURCE, KASUMI_EYE_SOURCE, kind) for kind in ("bfres", "matb")}


def kasumi_eye_material(data):
    """HD_<KASUMI_EYE_SOURCE>.matb (decompressed) with KASUMI_EYE_VALUES in KASUMI_EYE_MATERIAL: each parameter (its name, NUL-padded
    to 32 bytes, then u32 count and the values) found in that material's block, before the next "Mat_", and written when its count
    is the values'. Returns (bytes, parameters written)."""
    out = bytearray(data)
    start = data.find(KASUMI_EYE_MATERIAL.encode() + b"\0")
    if start == -1:
        return bytes(data), 0
    end = data.find(b"Mat_", start + 1)
    end = len(data) if end == -1 else end
    n = 0
    for name, values in KASUMI_EYE_VALUES:
        at = data.find(name.encode() + b"\0", start, end)
        if at == -1 or at + 36 + 4 * len(values) > len(data) or struct.unpack_from("<I", data, at + 32)[0] != len(values):
            continue
        struct.pack_into("<%dI" % len(values), out, at + 36, *values)
        n += 1
    return bytes(out), n


def kasumi_eye_line(path, n, edited):
    """The log line for her glowing head's material (path: the copy's; the model is copied as it is)."""
    return "randomizer: %s: a copy of HD_%s, %d eye values (fnv1a64 %016x)" % (path, KASUMI_EYE_SOURCE, n, fnv1a64(edited))

