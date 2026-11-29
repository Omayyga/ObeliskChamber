# SPDX-License-Identifier: GPL-3.0-or-later
"""The unit randomizer, in Python: the test oracle for runtime/games/ObeliskChamber/ObeliskChamber_randomizer.cpp ([fefw] randomize_units).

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

Every edit replaces a pointer with another that is already in the file, so the file keeps its size and layout. The PID, class, stats,
items, skills, affiliation and 識別子 (which the game uses to tell the routes apart) stay the slot's own. Records with no model of their
own and none borrowed are dragon forms (JID_ダグザ竜: the class is the model) and are never touched, so a replaced Dagda keeps his dragon.
"""
import argparse
import hashlib
import math
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamedata_bin  # noqa: E402
import gamedata_edit  # noqa: E402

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
# Diadems ([fefw] randomize_diadems, its own switch). A Diadem is a skill SID_<x>の天冠 in a character's forced skills (Person.bin
# 強制スキル), base and story records alike; the game also has variants (Cai's, Theodora's, Beltran's, Orhel's, a "fixed" one on story
# bosses, Eshmel's, Balor's), and a few levels-up rows that teach one (Growth.bin 技能習得: LID_セオドラ, LID_オルヘル_敵). Every Diadem
# of a pool character or Eshmel (any skill whose key has DIADEM_MARK; not the lords' artifact Duality, DIADEM_ARTIFACTS) is
# randomised away, the Growth.bin rows too, and each character (one draw
# per identifier, the same on every record of it) gets 0-3 of DIADEMS (DIADEM_ODDS, in percent; no repeats), at the place of its first
# vanilla one. A character may draw the one it had. The draw leaves out TREASURE_DIADEM, the one the Drake's treasures give: the 96
# relic weapons (装備スキル SID_遺骸) all grant Duality (the weapons step will make that one random). Dagda's slot always gets 3 (his
# boss had 3). Balor (not in the pool) gets TREASURE_DIADEM and 2 drawn, as display-only variants like his vanilla three (key +
# DISPLAY_SUFFIX: no trigger, no effect, an IconBlood_ icon); Skill.bin gains one for each Diadem that has none, made from
# DISPLAY_TEMPLATE. The draws have a generator of their own (seed ^ DIADEM_SALT), so the unit swaps never change.
DIADEMS = ["SID_魂魄の天冠", "SID_使徒の天冠", "SID_大地の天冠", "SID_勝者の天冠", "SID_勇気の天冠", "SID_天秤の天冠", "SID_永遠の天冠",
           "SID_再生の天冠", "SID_束縛の天冠", "SID_孤高の天冠", "SID_献身の天冠", "SID_預言者の天冠", "SID_無明の天冠", "SID_賢者の天冠"]
DIADEM_NAMES = ["Duality", "Apostle", "Earth", "Victor", "Valor", "Balance", "Endless", "Revival", "Fetters", "Reflection",
                "Constancy", "Augur", "Fanatic", "Sagacity"]       # the English names (Skill.msbt MSID_*Crown), for the log
DIADEM_MARK = "の天冠"
TREASURE_DIADEM = "SID_魂魄の天冠"
DIADEM_ODDS = (35, 35, 20, 10)          # 0, 1, 2, 3 Diadems
DIADEM_FULL = {"Dag": 3}
# The lords' Duality comes from their artifacts, Drake's treasures in the story (owner): it stays (the weapons step will make it the
# treasures' random Diadem). Their 同時習得 [固定] stays with it; Theodora's level-up row for hers too.
DIADEM_ARTIFACTS = {"Kai": ["SID_魂魄の天冠[カイ]", "SID_魂魄の天冠[固定]"], "Seo": ["SID_魂魄の天冠[セオドラ]", "SID_魂魄の天冠[固定]"],
                    "Bel": ["SID_魂魄の天冠[ベルトラン]", "SID_魂魄の天冠[固定]"], "Orh": ["SID_魂魄の天冠[オルヘル]", "SID_魂魄の天冠[固定]"]}
# Eshmel (the protagonist, not in the unit pool): his Diadem (Augur, in three story-flag variants) is randomised too, to the Diadems
# of Solel's slot (owner: he inherits Solel's in the story); a copy, no draw of its own
DIADEM_COPY = {"Ism": "Sol"}
DIADEM_BOSS = "Bal"
DISPLAY_SUFFIX = "[バロール]"
DISPLAY_TEMPLATE = "SID_使徒の天冠[バロール]"
DISPLAY_ICON = "IconBlood_"
# what a display-only variant takes from its Diadem (the game's three have their Diadem's): the text and the presentation
DISPLAY_FROM_BASE = ("名前", "ヘルプ", "引数0", "コンバット導入音", "発動エフェクト", "血印エフェクト", "命中エフェクト",
                     "発射(移動)エフェクト", "着弾エフェクト", "状態エフェクト", "演出識別子", "演出ボイス", "発動サウンド")
DIADEM_SALT = 0x44494144454D            # "DIADEM"
F_FORCED = "強制スキル"
# Red eyes. The Underworld portrait effect (UI/Face/Hell.sprop) recolours the eyes it finds by slot name, from a list in the executable:
# 00_eye, 00_eye_w, 00_eye_hi, each also with _l / _r (any case). These pool characters' portrait rigs (UI/Face/<n>/<n>.skel.zst, Spine
# 4.1 binary) name their eye slots without the 00_ (Eye, Eye_W, Eye_Hi; Eye_Highlight in two), so their Underworld portraits keep their
# own eye colour: Cara, Hurtando, Maxim, Fianna, Scirocco, Halvin, Alexandra, Cleobulus, Isheth, Hong Hua, Centlion; and Gladius's (119)
# has the iris right but names the whites 00_EyeWhite. None of them is Underworld in the game. rename_eye_slots() gives those slots the
# names the list has; slots are found by position everywhere else in the file (animations, skins, draw order), so nothing else changes.
# (A rig without a highlight slot is fine: so are several the game shows Underworld, Dagda's and Hyoushi's.)
EYE_RIGS = ["007", "027", "028", "037", "047", "054", "099", "100", "103", "107", "112", "119"]
EYE_SLOTS = {"eye": "00_", "eye_w": "00_", "eye_hi": "00_", "eye_l": "00_", "eye_r": "00_", "eye_w_l": "00_", "eye_w_r": "00_",
             "eye_hi_l": "00_", "eye_hi_r": "00_", "eye_highlight": "00_Eye_Hi",
             "00_eyewhite": "00_Eye_W"}    # a prefix (ends in _), or the new name
# Level-up, death and retreat quotes (Msg/<language>/Levelup.msbt MID_LevelUp_[Min_|Max_]<voice>_NN and MID_Skill_LevelUp_[Max_]<voice>_NN,
# Die.msbt MID_DIE_<voice>_NN and MID_RETREAT_<voice>_NN) are picked by the unit's voice code, which follows its look; but each line names its speaker (attribute field 3,
# e.g. クラプカ), and the game shows the speaker's slot (PID_クラプカ), which wears someone else. speaker_renames() / rewrite_speakers() name
# the slot that now wears that look instead, so the speaker is the unit on screen. Only those lines: Die.msbt also has the story's own
# deaths (MID_DIE_SCXX_00_Kai_001, MID_EV_DIE_SC00_05_Kai), whose speaker is a role, as in cutscenes.
SPEAKER_FIELD = 12          # byte offset of the speaker's string offset in an ATR1 record
QUOTE_FILES = ["Levelup", "Die"]
QUOTE_PREFIXES = ("MID_LevelUp_", "MID_LevelUp_Min_", "MID_LevelUp_Max_", "MID_Skill_LevelUp_", "MID_Skill_LevelUp_Max_", "MID_DIE_",
                  "MID_RETREAT_")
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
ESHMEL_HOOD = "AID_イシュマールフード"     # a story variable (Variable.bin) in vanilla: the hooded look
ESHMEL_STORY = ("AID_イシュマール浮遊", "!イシュマール支援")   # story-only alternatives left out: the floating form, no shadow in Parts 1-2
SEXES, HEADS, BODIES, SKINS, HAIRS = ("男", "女"), "ABCD", "ABCDE", 12, 16      # the creator's lists, in data order
# The easter egg: 1 draw in KASUMI_EGG_ODDS is hooded, with the owner's own Eshmel (female, hairstyle B, outfit B, skin 2, hair 3).
KASUMI_EGG_ODDS = 50
KASUMI_EGG = ("女", "B", "B", 2, 3)
# Its portraits. The game tints a portrait's slots named ..._Skin, ..._Lip, ..._Hair (0x194f770 in main) only for faces in Eshmel's rigs
# (a face name containing 015 or 016), with the colours of the save's avatar: Kasumi's came out white. So she has a rig of her own, a copy
# of 015 (male) or 016 (female) in UI/Face/<KASUMI_FACE> (a name the game never tints), with her colours written into those slots (the
# colours the look entries "AID_イシュマール & <sex> & 肌色N & Spine" and "AID_イシュマール & 髪色N & Spine" give: 肌カラー, 口紅色, 髪カラー),
# and portrait entries of her own: FID_カスミ (and FID_カスミ冥闘士, tinted), copies of the Eshmel portrait entry her draw names with the
# face in her folder and her sex's voice (the hooded entries' Ism4M/F has no sound or quotes). Eshmel's rigs and entries stay as they are.
KASUMI_LOOK = "カスミ"
KASUMI_FACE = "900"                     # no 9xx folder exists in UI/Face
# Its Underworld portrait (FID_カスミ冥闘士) has a rig of its own, UI/Face/<KASUMI_FACE_UW>. Only Eshmel's rigs clip (slot Hood_Clipping
# clips the head to the hood up to Hood_Clipping_End; AHood_ and DHood_Clipping too), and the game never draws them with an effect.
KASUMI_FACE_UW = "901"
CLIP_SLOT_SUFFIX = "_Clipping"
# Each clip ends at a slot named ..._Clipping_End that shows a 1600 x 1600 quad (attachment Clipping_End) with alpha 0. The Underworld
# effect draws every slot opaque but Render (the one alpha-0 slot other rigs have), so that quad becomes an opaque lavender sheet over
# everything drawn before it: the head. In the Underworld rig its vertices all sit at one point, so it draws nothing; the clipping stays
# (without it the hair shows through the hood) and still ends at the same slot.
CLIP_END_SUFFIX = "_Clipping_End"
# Its colours there. The Underworld effect sets every slot's colour to one lavender grey (the per-slot handler in the executable; the eyes
# and army colours apart), so a slot colour cannot carry hers. Eshmel's hair, skin and lip art is greyish and takes its colour from the
# slot (texture x slot colour); other characters' colours are in their texture, which the grey only tints. So the Underworld rig's
# texture has her colours baked in (bake_texture): the 4x4 BC7 blocks that the meshes of the _Skin, _Lip, _Hair slots (TINT_SLOTS, every
# skin) draw get their endpoint colours times hers, and those slots are white. The atlas packs by polygon (regions' rectangles overlap),
# so the pixels are the ones the mesh triangles cover, mapped through the atlas as Spine 4.1 maps them.
KASUMI_RIGS = {"男": "015", "女": "016"}
RIG_FILES = ("atlas.zst", "bntx.zst", "skel.zst", "spdb")
ATLAS_KEY = bytes.fromhex("2d7a777e3f502160393a515c7d373b2c2435497a645a705e76346969315c2724")   # an atlas is XOR-scrambled, this repeating
BC7_UNORM = 0x2001                      # nn::gfx ImageFormat of the portrait textures
WHITE = bytes([255, 255, 255, 255])
TINT_SLOTS = ("_Skin", "_Lip", "_Hair")          # the game's order: skin, lip, hair colour
KASUMI_SALT = 0x4B4153554D49            # "KASUMI": the look's generator is the seed's, apart from the shuffle's
# The most shuffles make_mapping() tries for a draw where nobody keeps their own look.
SHUFFLE_TRIES = 1000
# How many pairs each log line names: the runtime's log cuts a line at 4096 bytes.
PAIRS_PER_LINE = 10

F_NAME, F_IDENT, F_GENDER, F_REUSE, F_AID = "名前", "識別子", "性別", "アセット流用", "アセットフラグ"
MASK64 = (1 << 64) - 1


class SplitMix64:
    def __init__(self, seed):
        self.s = seed & MASK64

    def next(self):
        self.s = (self.s + 0x9E3779B97F4A7C15) & MASK64
        z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
        return z ^ (z >> 31)


def fnv1a64(data):
    h = 0xCBF29CE484222325
    for b in data:
        h = ((h ^ b) * 0x100000001B3) & MASK64
    return h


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
        self.f = {n: self.t.field(n).off for n in (F_NAME, F_IDENT, F_GENDER, F_REUSE, F_AID)}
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
        return "Ism0" + ("M" if self.sex == "男" else "F")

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
    if new_strings:
        e = gamedata_edit.Editor(bytes(out))
        for off, text in new_strings:
            e.set_ptr(off, text)
        return e.build(), changed, skipped
    return bytes(out), changed, skipped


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


def _voice_and_number(rest):
    """A voice code (letters, a digit, at most one letter: Kra0, Ism0F), _, digits."""
    i = 0
    while i < len(rest) and rest[i].isascii() and rest[i].isalpha():
        i += 1
    if i == 0 or i >= len(rest) or not rest[i].isdigit():
        return False
    i += 1
    if i < len(rest) and rest[i].isascii() and rest[i].isalpha():
        i += 1
    if i >= len(rest) or rest[i] != "_" or i + 1 >= len(rest):
        return False
    return all(c.isascii() and c.isdigit() for c in rest[i + 1:])


def is_quote_label(label):
    """One of QUOTE_PREFIXES, then a voice code and a line number (MID_DIE_Tah0_01, MID_LevelUp_Max_Kai0_00)."""
    return any(label.startswith(pre) and _voice_and_number(label[len(pre):]) for pre in QUOTE_PREFIXES)


def rewrite_speakers(data, renames):
    """An MSBT file (uncompressed) whose lines naming a speaker of `renames` name the new one, and how many lines changed; the data as it
    is and 0 when nothing changes or the file is not laid out as Levelup.msbt is (UTF-8, ATR1 with a string area that every speaker
    field points into). Only lines whose label is_quote_label() (LBL1). A new speaker's string is one the string area already has (its
    first), else one appended to it; ATR1 grows, the sections after it move. The runtime does the same (edit_quotes)."""
    if len(data) < 0x20 or data[:8] != b"MsgStdBn" or data[8:10] != b"\xff\xfe" or data[0xC] != 0:
        return data, 0
    nsec = struct.unpack_from("<H", data, 0xE)[0]
    p, atr, lbl = 0x20, None, None
    for _ in range(nsec):
        if p + 16 > len(data):
            return data, 0
        size = struct.unpack_from("<I", data, p + 4)[0]
        if data[p:p + 4] == b"ATR1":
            atr = (p, size)
        elif data[p:p + 4] == b"LBL1":
            lbl = (p, size)
        p = (p + 16 + size + 15) & ~15
    if atr is None or lbl is None or atr[0] + 16 + atr[1] > len(data) or lbl[0] + 16 + lbl[1] > len(data):
        return data, 0
    quotes = set()                              # the indices of the lines whose label is a quote's
    lb = data[lbl[0] + 16:lbl[0] + 16 + lbl[1]]
    if len(lb) < 4:
        return data, 0
    slots = struct.unpack_from("<I", lb, 0)[0]
    if 4 + 8 * slots > len(lb):
        return data, 0
    for i in range(slots):
        n, q = struct.unpack_from("<II", lb, 4 + 8 * i)
        for _ in range(n):
            if q >= len(lb) or q + 1 + lb[q] + 4 > len(lb):
                return data, 0
            name = lb[q + 1:q + 1 + lb[q]].decode("utf-8", "surrogateescape")
            if is_quote_label(name):
                quotes.add(struct.unpack_from("<I", lb, q + 1 + lb[q])[0])
            q += 1 + lb[q] + 4
    at, size = atr
    area = bytearray(data[at + 16:at + 16 + size])
    if len(area) < 8:
        return data, 0
    count, rec = struct.unpack_from("<II", area, 0)
    recs_end = 8 + count * rec
    if rec < SPEAKER_FIELD + 4 or recs_end > len(area):
        return data, 0
    starts, i = {}, recs_end                    # text -> its first offset in the string area
    while i < len(area):
        end = area.find(b"\0", i)
        if end < 0:
            return data, 0
        starts.setdefault(bytes(area[i:end]), i)
        i = end + 1
    changed = 0
    for k in range(count):
        f = 8 + k * rec + SPEAKER_FIELD
        v = struct.unpack_from("<I", area, f)[0]
        if v == 0 or v == 0xFFFFFFFF or k not in quotes:
            continue
        if not recs_end <= v < len(area) or (v > recs_end and area[v - 1] != 0):
            return data, 0
        old = bytes(area[v:area.index(b"\0", v)]).decode("utf-8", "surrogateescape")
        new = renames.get(old)
        if new is None or new == old:
            continue
        raw = new.encode("utf-8")
        if raw not in starts:
            starts[raw] = len(area)
            area += raw + b"\0"
        struct.pack_into("<I", area, f, starts[raw])
        changed += 1
    if not changed:
        return data, 0
    out = bytearray(data[:at])
    out += data[at:at + 4] + struct.pack("<I", len(area)) + data[at + 8:at + 16] + area
    out += b"\xab" * (-len(out) % 16)
    out += data[(at + 16 + size + 15) & ~15:]
    struct.pack_into("<I", out, 0x12, len(out))
    return bytes(out), changed


def mapping_lines(seed, mapping):
    """The log's mapping: a line with the seed and the number of pairs, then the pairs, PAIRS_PER_LINE to a line."""
    pairs = ["%s -> %s" % (o.label(), r.label()) for o, r in mapping]
    return ["randomizer: seed %d: %d pairs" % (seed, len(pairs))] + [
        "randomizer:   " + ", ".join(pairs[i:i + PAIRS_PER_LINE]) for i in range(0, len(pairs), PAIRS_PER_LINE)]


def draw_diadems(seed, idents):
    """{identifier: [Diadem keys]} for the characters `idents` (in this order), DIADEM_COPY's (copies) and Balor (last; his are
    display-only variants)."""
    rng = SplitMix64(seed ^ DIADEM_SALT)
    pool = [d for d in DIADEMS if d != TREASURE_DIADEM]

    def pick(n):
        p = list(pool)
        for i in range(n):
            j = i + rng.next() % (len(p) - i)
            p[i], p[j] = p[j], p[i]
        return p[:n]

    out = {}
    for ident in idents:
        if ident in DIADEM_FULL:
            n = DIADEM_FULL[ident]
        else:
            r, n = rng.next() % 100, 0
            while r >= DIADEM_ODDS[n]:
                r -= DIADEM_ODDS[n]
                n += 1
        out[ident] = pick(n)
    for ident, src in DIADEM_COPY.items():
        if src in out:
            out[ident] = list(out[src])
    out[DIADEM_BOSS] = [d + DISPLAY_SUFFIX for d in [TREASURE_DIADEM] + pick(2)]
    return out


def diadem_idents(kasumi):
    """The characters whose Diadems are drawn, in order: the pool, then Kumos's slot while the second Eshmel is in."""
    return list(POOL) + ([KASUMI_SLOT] if kasumi else [])


def diadem_name(key):
    base = key[:-len(DISPLAY_SUFFIX)] if key.endswith(DISPLAY_SUFFIX) else key
    return DIADEM_NAMES[DIADEMS.index(base)] if base in DIADEMS else key


def diadem_lines(seed, draws):
    """The log lines of the draw: a summary, then the characters ten to a line."""
    counts = [0, 0, 0, 0]
    for ident, ds in draws.items():
        if ident != DIADEM_BOSS:
            counts[min(len(ds), 3)] += 1
    lines = ["randomizer: diadems: seed %d: %d characters (0: %d, 1: %d, 2: %d, 3: %d), the treasures' %s left out of the draw" % (
        seed, sum(counts), counts[0], counts[1], counts[2], counts[3], diadem_name(TREASURE_DIADEM))]
    items = ["%s %s" % (ident, "+".join(diadem_name(d) for d in ds) or "-") for ident, ds in draws.items()]
    for i in range(0, len(items), PAIRS_PER_LINE):
        lines.append("randomizer: diadems:   " + ", ".join(items[i:i + PAIRS_PER_LINE]))
    return lines


def apply_diadems(data, draws):
    """Person.bin with each drawn character's Diadems: on every record of it, the forced skills (強制スキル, data[]: 16-byte elements,
    a pointer to the key string and 8 bytes the game fills in) lose every Diadem but its artifact's (DIADEM_ARTIFACTS) and get the
    draw where the first one removed was (else at the end). Changed lists are written anew at the end of the data. Returns (bytes,
    records changed)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = next(iter(b.tables()))
    f_ident, f_forced = t.field(F_IDENT).off, t.field(F_FORCED).off
    lists = []      # (record, [skills])
    for rec in t.records():
        ds = draws.get(b.string(rec + f_ident))
        if ds is None:
            continue
        word, arr = b.u32(rec + f_forced), b.ptr(rec + f_forced + 8)
        skills = [] if arr is None else [b.string(arr + (word >> 16) * i) for i in range(word & 0xFFFF)]
        own = DIADEM_ARTIFACTS.get(b.string(rec + f_ident), ())
        gone = [DIADEM_MARK in (s or "") and s not in own for s in skills]
        kept = [s for s, g in zip(skills, gone) if not g]
        at = sum(1 for g in gone[:gone.index(True)] if not g) if True in gone else len(kept)
        new = kept[:at] + list(ds) + kept[at:]
        if new != skills:
            lists.append((rec, new))
    if not lists:
        return bytes(data), 0
    e = gamedata_edit.Editor(bytes(data))
    end = b.data_size
    e.insert(end, bytes(sum(16 * len(new) for _, new in lists)))
    for rec, new in lists:
        e.u32(rec + f_forced, len(new) | 16 << 16)
        if new:
            e.set_ptr(rec + f_forced + 8, end)
        else:
            e.clear_ptr(rec + f_forced + 8)
            e.data[rec + f_forced + 8:rec + f_forced + 16] = bytes(8)
        for i, s in enumerate(new):
            e.set_ptr(end + 16 * i, s)
        end += 16 * len(new)
    return e.build(), len(lists)


def apply_growth_diadems(data):
    """Growth.bin without the level-up rows (技能習得) that teach a Diadem (but a lord's artifact one, DIADEM_ARTIFACTS): the rows
    after one move up and the list's count drops. Returns (bytes, rows removed)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = next((t for t in b.tables() if t.name == "技能習得"), None)
    if t is None or t.depth != 2:
        return bytes(data), 0
    f_skill = t.field("スキル").off
    artifacts = {k for ks in DIADEM_ARTIFACTS.values() for k in ks}
    first = b.ptr(next(at for at, name in b.labels if name == "技能習得") + 0x28)
    e = gamedata_edit.Editor(bytes(data))
    removed = 0
    for g, (_, recs) in enumerate(t.groups):
        keep = [r for r in recs if DIADEM_MARK not in (b.string(r + f_skill) or "") or b.string(r + f_skill) in artifacts]
        if len(keep) == len(recs):
            continue
        copies, clears = [], []
        for j, src in enumerate(keep):
            dst = recs[j]
            if dst == src:
                continue
            e.data[dst + 0x20:dst + t.rec_size] = b.d[gamedata_bin.HEADER + src + 0x20:gamedata_bin.HEADER + src + t.rec_size]
            for o in range(0x20, t.rec_size, 8):
                if src + o in b.ptrs:
                    copies.append((dst + o, src + o))
                elif dst + o in b.ptrs:
                    clears.append(dst + o)
        e.copy_ptrs(copies)         # every source read before any is written (a row is the source of the one before it)
        for at in clears:
            e.clear_ptr(at)
        go = first + 0x30 * g
        e.u32(go + 0x10, (e.u32(go + 0x10) & 0xFFFF) | len(keep) << 16)
        removed += len(recs) - len(keep)
    return (e.build(), removed) if removed else (bytes(data), 0)


def apply_skill_diadems(data, suffix=DISPLAY_SUFFIX):
    """Skill.bin with a display-only variant (key + `suffix`) of every Diadem that has none: a copy of DISPLAY_TEMPLATE with the
    Diadem's own DISPLAY_FROM_BASE fields and its IconBlood_ icon, after the last record of スキル (labelled, as every record is).
    Returns (bytes, keys added)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table("スキル")
    recs = {b.key(r): r for r in t.records()}
    tpl = recs.get(DISPLAY_TEMPLATE)
    want = [d for d in DIADEMS if d in recs and d + suffix not in recs]
    if tpl is None or not want:
        return bytes(data), []
    from_base = [f for f in t.fields if f.name in DISPLAY_FROM_BASE]
    f_icon = t.field("表示アイコン").off
    H = gamedata_bin.HEADER
    end = list(t.records())[-1] + t.rec_size
    row = max(b.u32(r + 0x14) >> 16 for r in t.records())
    count = len(list(t.records()))
    e = gamedata_edit.Editor(bytes(data))
    e.u32(next(at for at, name in b.labels if name == "スキル") + 0x10, (count + len(want)) << 16)
    e.insert(end, bytes(b.d[H + tpl:H + tpl + t.rec_size]) * len(want))
    for i, d in enumerate(want):
        rec, base = end + t.rec_size * i, recs[d]
        copies = [(rec + o, tpl + o) for o in range(0, t.rec_size, 8) if tpl + o in b.ptrs]
        e.copy_ptrs(copies)
        e.u32(rec + 0x10, 0x10000 | (count + i))
        e.u32(rec + 0x14, (row + 1 + i) << 16 | (b.u32(tpl + 0x14) & 0xFFFF))
        e.set_ptr(rec + 8, d + suffix)
        for f in from_base:
            e.data[rec + f.off:rec + f.off + f.size] = b.d[H + base + f.off:H + base + f.off + f.size]
            for o in range(f.off - f.off % 8, f.off + f.size, 8):
                if base + o in b.ptrs:
                    e.copy_ptr(rec + o, base + o)
                elif rec + o in e.vals:
                    e.clear_ptr(rec + o)
        e.set_ptr(rec + f_icon, DISPLAY_ICON + d)
        e.add_label(rec, d + suffix)
    return e.build(), [d + suffix for d in want]


def diadems_main(a, person_data, look):
    """--diadems: print the draw and what the three files get; write -o (Person.bin) when there is no unit swap, --o-growth and
    --o-skill. Returns the edited Person.bin."""
    draws = draw_diadems(a.seed, diadem_idents(look))
    print("\n".join(diadem_lines(a.seed, draws)))
    edited, n = apply_diadems(person_data, draws)
    print("randomizer: Person.bin: Diadems on %d records (fnv1a64 %016x)" % (n, fnv1a64(edited)))
    for name, fn, out in (("Growth", apply_growth_diadems, a.o_growth), ("Skill", apply_skill_diadems, a.o_skill)):
        with open(os.path.join(a.romfs, "GameData", name + ".bin"), "rb") as fh:
            d, what = fn(fh.read())
        print("randomizer: %s.bin: %s (fnv1a64 %016x)" % (
            name, "%d Diadem rows removed" % what if name == "Growth" else "%d display-only Diadems added" % len(what), fnv1a64(d)))
        if name == "Growth":
            a.growth_data = d           # the spells edit it further (spells_main writes --o-growth then)
        if out and not (name == "Growth" and a.spells):
            with open(out, "wb") as fh:
                fh.write(d)
    return edited


def spells_main(a, person_data, look):
    """--spells / --spell-uses: print what Growth.bin, Person.bin, Item.bin and the maps get (as the runtime logs it); write
    --o-growth, --o-item and --o-dispos. Returns the edited Person.bin."""
    import randomize_spells as rs
    kasumi = look is not None
    edited = person_data
    if a.spells:
        growth = getattr(a, "growth_data", None)
        if growth is None:
            with open(os.path.join(a.romfs, "GameData", "Growth.bin"), "rb") as fh:
                growth = fh.read()
        growth, lines = rs.apply_growth(growth, a.seed, a.spells, kasumi)
        print("\n".join(lines))
        if a.o_growth:
            with open(a.o_growth, "wb") as fh:
                fh.write(growth)
        edited, lines = rs.apply_person(person_data, a.seed, kasumi)
        print("\n".join(lines))
        bosses = rs.boss_pids(person_data, kasumi)
        root = os.path.join(a.romfs, "GameData", "Dispos")
        for name in sorted(os.listdir(root)):
            with open(os.path.join(root, name), "rb") as fh:
                d = fh.read()
            out, n = rs.apply_dispos(d, a.seed, bosses)
            if not n:
                continue
            print(rs.dispos_line("Dispos/" + name, n, out))
            if a.o_dispos:
                os.makedirs(a.o_dispos, exist_ok=True)
                with open(os.path.join(a.o_dispos, name), "wb") as fh:
                    fh.write(out)
    with open(os.path.join(a.romfs, "GameData", "Item.bin"), "rb") as fh:
        item, lines = rs.apply_item(fh.read(), a.seed, a.spells, a.spell_uses)
    print("\n".join(lines))
    if a.o_item:
        with open(a.o_item, "wb") as fh:
            fh.write(item)
    return edited


def summary_line(changed, skipped, edited):
    return "randomizer: Person.bin: %d records changed, %d dragon forms left as they are (fnv1a64 %016x)" % (
        len(changed), len(skipped), fnv1a64(edited))


def apply_assets(data, looks=LIVING_LOOKS, forms=UNDERWORLD_FORMS, swaps=None, cutscene_faces=CUTSCENE_FACES, kasumi=None):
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
    if new_looks and template is None:
        changes.append("no template look entry: no Underworld forms added")
        new_looks = []
    # 6. on foot only (FOOT_SETS)
    f_anim = next((f.off for f in assets.fields if f.name == "アニメ" and f.size == 16), None)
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
    aux_size = sum(16 + 8 * len(terms) for terms, _, _ in new_looks)
    aux_size += sum(16 * ((b.u32(r + f_cond) & 0xFFFF) + len(alts)) + 8 * sum(len(a) for a in alts) for _, r, alts in kasumi_alts)
    aux_size += sum(16 * len(alts) + 8 * sum(len(a) for a in alts) for _, alts in guard_alts)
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

    for r, alts in guard_alts:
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


def assets_line(changes, edited):
    return "randomizer: AssetTable.bin: %d changes (fnv1a64 %016x)" % (len(changes), fnv1a64(edited))


class _SkelReader:
    """Spine binary (4.1): big-endian, with variable-length integers and length-prefixed strings."""

    def __init__(self, d):
        self.d, self.p = d, 0

    def take(self, n):
        if self.p + n > len(self.d):
            raise ValueError("past the end")
        v = self.d[self.p:self.p + n]
        self.p += n
        return v

    def varint(self):
        v, shift = 0, 0
        while True:
            b = self.take(1)[0]
            v |= (b & 0x7F) << shift
            shift += 7
            if not b & 0x80 or shift > 28:
                return v

    def string(self):
        n = self.varint()
        return None if n == 0 else self.take(n - 1).decode("utf-8", "surrogateescape") if n > 1 else ""


def _skel_string(text):
    raw = text.encode("utf-8")
    n, out = len(raw) + 1, bytearray()
    while True:
        out.append((n & 0x7F) | (0x80 if n > 0x7F else 0))
        n >>= 7
        if not n:
            return bytes(out) + raw


def rename_eye_slots(data):
    """A Spine 4.1 skeleton with its eye slots named as the Underworld effect looks for them (EYE_SLOTS), and [(old, new)]; the data
    as it is and [] when it is not a 4.1 skeleton or a new name is taken. The runtime does the same."""
    r = _SkelReader(data)
    try:
        r.take(8)                                   # hash
        if not (r.string() or "").startswith("4.1."):
            return data, []
        r.take(16)                                  # x, y, width, height
        nonessential = r.take(1)[0] != 0
        if nonessential:
            r.take(4)
            r.string()
            r.string()
        for _ in range(r.varint()):                 # the string table
            r.string()
        for i in range(r.varint()):                 # bones
            r.string()
            if i:
                r.varint()
            r.take(32)                              # rotation, x, y, scale x, y, shear x, y, length
            r.varint()                              # transform mode
            r.take(1)                               # skin required
            if nonessential:
                r.take(4)
        slots = []                                  # (name, start, end of its string)
        for _ in range(r.varint()):
            at = r.p
            name = r.string()
            slots.append((name, at, r.p))
            r.varint()                              # bone
            r.take(8)                               # colour, dark colour
            r.varint()                              # attachment
            r.varint()                              # blend mode
    except (ValueError, IndexError, UnicodeDecodeError):
        return data, []
    names = {(n or "").lower() for n, _, _ in slots}
    renames = []
    for name, at, end in slots:
        new = EYE_SLOTS.get((name or "").lower())
        if new is None:
            continue
        new = new + name if new.endswith("_") else new
        if new.lower() in names:
            return data, []
        renames.append((at, end, name, new))
    out = bytearray(data)
    for at, end, _, new in reversed(renames):
        out[at:end] = _skel_string(new)
    return bytes(out), [(old, new) for _, _, old, new in renames]


def kasumi_colours(data, look):
    """The second Eshmel's portrait colours [skin, lip, hair], 4 bytes each (RGBA, as the file stores them; None when no entry gives
    one), from the vanilla AssetTable.bin: the last look entry with the alternative "AID_イシュマール & <sex> & 肌色N & Spine" gives 肌カラー
    and 口紅色, the last with "AID_イシュマール & 髪色N & Spine" gives 髪カラー (later entries win). The runtime does the same."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table("アセットテーブル")
    f_cond = t.field("条件").off
    f_skin, f_lip, f_hair = (t.field(n).off for n in ("肌カラー", "口紅色", "髪カラー"))
    want_skin = sorted([ESHMEL_AID, look.sex, "肌色%d" % look.skin, "Spine"])
    want_hair = sorted([ESHMEL_AID, "髪色%d" % look.hair, "Spine"])
    H = gamedata_bin.HEADER
    out = [None, None, None]
    for rec in t.records():
        word, arr = b.u32(rec + f_cond), b.ptr(rec + f_cond + 8)
        for k in range(word & 0xFFFF if arr is not None else 0):
            at = arr + (word >> 16) * k
            n, sarr = b.u32(at) & 0xFFFF, b.ptr(at + 8)
            alt = sorted(b.string(sarr + 8 * i) or "" for i in range(n)) if sarr is not None else []
            if alt == want_skin:
                out[0], out[1] = bytes(b.d[H + rec + f_skin:H + rec + f_skin + 4]), bytes(b.d[H + rec + f_lip:H + rec + f_lip + 4])
            elif alt == want_hair:
                out[2] = bytes(b.d[H + rec + f_hair:H + rec + f_hair + 4])
    return [c if c and any(c) else None for c in out]


def _skel_slot_colours(data):
    """[(slot name, offset of its colour)] of a Spine 4.1 binary skeleton, or None when it is not one."""
    r = _SkelReader(data)
    try:
        r.take(8)
        if not (r.string() or "").startswith("4.1."):
            return None
        r.take(16)
        nonessential = r.take(1)[0] != 0
        if nonessential:
            r.take(4)
            r.string()
            r.string()
        for _ in range(r.varint()):
            r.string()
        for i in range(r.varint()):
            r.string()
            if i:
                r.varint()
            r.take(32)
            r.varint()
            r.take(1)
            if nonessential:
                r.take(4)
        out = []
        for _ in range(r.varint()):
            name = r.string() or ""
            r.varint()
            out.append((name, r.p))
            r.take(8)                               # colour, dark colour
            r.varint()
            r.varint()
        return out
    except (ValueError, IndexError, UnicodeDecodeError):
        return None


def _varint(v):
    out = bytearray()
    while True:
        out.append((v & 0x7F) | (0x80 if v > 0x7F else 0))
        v >>= 7
        if not v:
            return bytes(out)


def _read_varint(d, q):
    v, shift = 0, 0
    while True:
        b = d[q]
        q += 1
        v |= (b & 0x7F) << shift
        shift += 7
        if not b & 0x80 or shift > 28:
            return v, q


def _clipping_entries(data, slots):
    """The clipping attachments and their end markers in a Spine 4.1 skeleton's skins: [(offset of its slot group's count, entry start,
    entry end)], in file order. A skin lists, for each slot, "<slot index> <count>" then its attachments: "<key ref> <name ref> <type>
    <data>". Eshmel's rigs keep each alone in the group of its slot, so it is found by its bytes "<slot> 01 <key ref>" and then checked
    field by field, all inside the file:
      a slot named ..._Clipping: key ref any string ending _Clipping, name ref none or such a string, type 6 (clipping), end slot the
        slot "<name>_End", 3 to 4096 vertices (weighted: bone count, then index, x, y, weight per bone; or x, y), the colour
        (nonessential);
      a slot named ..._Clipping_End: key ref any string ending Clipping_End, name ref none or such a string, type 2 (mesh): path ref,
        colour, 3 to 4096 vertices, their uvs, the triangles (count, u16 each), the vertices, hull length, sequence (flag, then four
        varints), with nonessential data the edges (count, u16 each), width and height."""
    r = _SkelReader(data)
    r.take(8)
    r.string()
    r.take(16)
    nonessential = r.take(1)[0] != 0
    if nonessential:
        r.take(4)
        r.string()
        r.string()
    strings = [r.string() for _ in range(r.varint())]
    names = [n for n, _ in slots]
    clip_refs = [i + 1 for i, t in enumerate(strings) if (t or "").endswith(CLIP_SLOT_SUFFIX)]
    end_refs = [i + 1 for i, t in enumerate(strings) if (t or "").endswith("Clipping_End")]
    found = set()

    def vertices(q, vc):
        weighted = data[q]
        q += 1
        for _ in range(vc if weighted else 0):
            bones, q = _read_varint(data, q)
            for _ in range(bones):
                _, q = _read_varint(data, q)
                q += 12
        return q + (0 if weighted else 8 * vc)

    for k, name in enumerate(names):
        if name.endswith(CLIP_END_SUFFIX):
            refs, mesh = end_refs, True
        elif name.endswith(CLIP_SLOT_SUFFIX):
            refs, mesh = clip_refs, False
        else:
            continue
        for ref in refs:
            head = _varint(k) + b"\x01" + _varint(ref)
            i = data.find(head)
            while i >= 0:
                count_at = i + len(_varint(k))
                at = count_at + 1
                try:
                    q = at + len(_varint(ref))
                    nref, q = _read_varint(data, q)
                    ok = (nref == 0 or nref in refs) and data[q] == (2 if mesh else 6)
                    if ok and mesh:
                        _, q = _read_varint(data, q + 1)            # path
                        q += 4                                      # colour
                        vc, q = _read_varint(data, q)
                        ok = 3 <= vc <= 4096
                        if ok:
                            q += 8 * vc                             # uvs
                            tris, q = _read_varint(data, q)
                            q = vertices(q + 2 * tris, vc)
                            _, q = _read_varint(data, q)            # hull length
                            if data[q]:
                                q += 1
                                for _ in range(4):
                                    _, q = _read_varint(data, q)
                            else:
                                q += 1
                            if nonessential:
                                edges, q = _read_varint(data, q)
                                q += 2 * edges + 8
                            if q <= len(data):
                                found.add((count_at, at, q))
                    elif ok:
                        endslot, q = _read_varint(data, q + 1)
                        vc, q = _read_varint(data, q)
                        if endslot < len(names) and names[endslot] == name + "_End" and 3 <= vc <= 4096 and data[q] in (0, 1):
                            q = vertices(q, vc)
                            q += 4 if nonessential else 0
                            if q <= len(data):
                                found.add((count_at, at, q))
                except IndexError:
                    pass
                i = data.find(head, i + 1)
    return sorted(found)


def atlas_regions(data):
    """A portrait atlas (XOR-scrambled with ATLAS_KEY) read: (page width, page height, {region: (x, y, width, height, offset x, offset y,
    original width, original height, degrees)}), width and height unrotated as Spine 4.1 has them; None when it is not one page of
    text. A region named twice is left out."""
    try:
        text = bytes(b ^ ATLAS_KEY[i % len(ATLAS_KEY)] for i, b in enumerate(data)).decode("ascii")
    except UnicodeDecodeError:
        return None
    size, regions, cur, twice, gap = None, {}, None, set(), False
    for line in text.split("\n")[1:]:
        line = line.strip()
        if not line:
            gap = cur is not None
            continue
        if gap:
            return None                             # a second page
        key, sep, value = line.partition(":")
        try:
            values = [v.strip() for v in value.split(",")]
            if not sep:
                if line in regions:
                    twice.add(line)
                cur = regions[line] = [None, None, None, None, None, None, None, None, 0]
            elif cur is None:
                if key == "size":
                    size = tuple(int(v) for v in values)
                    if len(size) != 2:
                        return None
            elif key in ("bounds", "offsets"):
                if len(values) != 4:
                    return None
                at = 0 if key == "bounds" else 4
                cur[at:at + 4] = [int(v) for v in values]
            elif key == "rotate":
                cur[8] = {"true": 90, "false": 0}.get(value.strip(), None)
                cur[8] = int(value) if cur[8] is None else cur[8]
        except ValueError:
            return None
    if size is None:
        return None
    out = {}
    for name, r in regions.items():
        if name in twice or None in r[0:4] or r[8] not in (0, 90, 180, 270):
            continue
        if r[4] is None:
            r[4:8] = [0, 0, r[2], r[3]]
        out[name] = tuple(r)
    return size[0], size[1], out


def _skel_meshes(data, skins=None):
    """The meshes and linked meshes in a Spine 4.1 binary skeleton's skins (all, or those named in `skins`; a linked mesh with its
    parent's, from the skin it names or the default one, any skin): [(kind, region, uvs, triangles)], kind the index of the slot's
    TINT_SLOTS suffix or 3, region the attachment's path (else its name, else its key); one with a sequence is left out (its regions are
    numbered). None when the file does not read."""
    r = _SkelReader(data)
    try:
        r.take(8)
        if not (r.string() or "").startswith("4.1."):
            return None
        r.take(16)
        nonessential = r.take(1)[0] != 0
        if nonessential:
            r.take(4)
            r.string()
            r.string()
        strings = [r.string() for _ in range(r.varint())]

        def ref():
            n = r.varint()
            return None if n == 0 else strings[n - 1]

        for i in range(r.varint()):                 # bones
            r.string()
            if i:
                r.varint()
            r.take(32)
            r.varint()
            r.take(1)
            if nonessential:
                r.take(4)
        slots = []
        for _ in range(r.varint()):
            slots.append(r.string() or "")
            r.varint()
            r.take(8)
            r.varint()
            r.varint()
        for varints, size in ((1, 12), (1, 50), (4, 24)):   # ik (target, mix, softness, 4 flags), transform (target, 2 flags, 12
            for _ in range(r.varint()):                     # floats), path constraints (target, 3 modes, 6 floats)
                r.string()
                r.varint()
                r.take(1)
                for _ in range(r.varint()):
                    r.varint()
                for _ in range(varints):
                    r.varint()
                r.take(size)

        def vertices(n):
            if r.take(1)[0]:
                for _ in range(n):
                    for _ in range(r.varint()):
                        r.varint()
                        r.take(12)
            else:
                r.take(8 * n)

        def sequence():
            if r.take(1)[0]:
                for _ in range(4):
                    r.varint()
                return True
            return False

        meshes, linked = {}, []                     # (skin, slot, key) -> (kind, region, uvs, triangles); (..., skin, slot, parent)

        def kind(slot):
            return next((k for k, s in enumerate(TINT_SLOTS) if slots[slot].endswith(s)), 3)

        def skin(name):
            for _ in range(r.varint()):
                k = r.varint()
                if k >= len(slots):
                    raise ValueError("no slot %d" % k)
                for _ in range(r.varint()):
                    key = ref()
                    region = ref() or key
                    t = r.take(1)[0]
                    if t == 0:                      # region
                        ref()
                        r.take(32)
                        sequence()
                    elif t == 1:                    # bounding box
                        vertices(r.varint())
                        r.take(4 if nonessential else 0)
                    elif t == 2:                    # mesh: path, colour, uvs, triangles, vertices, hull, sequence
                        region = ref() or region
                        r.take(4)
                        vc = r.varint()
                        uvs = struct.unpack(">%df" % (2 * vc), r.take(8 * vc))
                        n = r.varint()
                        tris = struct.unpack(">%dH" % n, r.take(2 * n))
                        vertices(vc)
                        r.varint()
                        if not sequence():
                            meshes[(name, k, key)] = (kind(k), region, uvs, tris, name)
                        if nonessential:
                            r.take(2 * r.varint())
                            r.take(8)
                    elif t == 3:                    # linked mesh: path, colour, skin, parent, timelines, sequence
                        region = ref() or region
                        r.take(4)
                        of, parent = ref(), ref()
                        r.take(1)
                        if not sequence():
                            linked.append((kind(k), region, of or "default", k, parent, name))
                        r.take(8 if nonessential else 0)
                    elif t == 4:                    # path
                        r.take(2)
                        vc = r.varint()
                        vertices(vc)
                        r.take(4 * (vc // 3))
                        r.take(4 if nonessential else 0)
                    elif t == 5:                    # point
                        r.take(12 + (4 if nonessential else 0))
                    elif t == 6:                    # clipping
                        r.varint()
                        vertices(r.varint())
                        r.take(4 if nonessential else 0)
                    else:
                        raise ValueError("attachment type %d" % t)

        skin("default")
        for _ in range(r.varint()):
            name = ref() or ""
            for _ in range(4):
                for _ in range(r.varint()):
                    r.varint()
            skin(name)
    except (ValueError, IndexError, UnicodeDecodeError, struct.error):
        return None
    out = [m[:4] for m in meshes.values() if skins is None or m[4] in skins]
    for k, region, of, slot, parent, name in linked:
        m = meshes.get((of, slot, parent))
        if m is not None and (skins is None or name in skins):
            out.append((k, region, m[2], m[3]))
    return out


def _cover(maps, touched, width, height, k, region, uvs, tris):
    """Mark in maps[k] (a byte per pixel, row by row) the pixels whose centres the mesh's triangles cover, inside the region's packed
    rectangle; for a tint kind, add the 4x4 blocks touched to `touched`. Positions are Spine 4.1's (MeshAttachment::updateRegion, the
    atlas page in pixels; exact in doubles: a float times an int below 2^16, plus ints), in 1/256 pixel rounded half up, the test exact
    in integers; a mesh with a vertex 2^20 pixels or more off the page is left out."""
    x, y, w, h, ox, oy, ow, oh, deg = region
    pw, ph = (h, w) if deg in (90, 270) else (w, h)
    rx0, ry0, rx1, ry1 = max(x, 0), max(y, 0), min(x + pw, width) - 1, min(y + ph, height) - 1
    pts = []
    for i in range(0, len(uvs) - 1, 2):
        u, v = uvs[i], uvs[i + 1]
        if deg == 90:
            px, py = x - (oh - oy - h) + v * oh, y - (ow - ox - w) + (1 - u) * ow
        elif deg == 180:
            px, py = x - (ow - ox - w) + (1 - u) * ow, y - oy + (1 - v) * oh
        elif deg == 270:
            px, py = x - oy + (1 - v) * oh, y - ox + u * ow
        else:
            px, py = x - ox + u * ow, y - (oh - oy - h) + v * oh
        if not (abs(px) < 1 << 20 and abs(py) < 1 << 20):
            return                                  # far off the page (or not a number): not this atlas's mesh
        pts.append((math.floor(px * 256 + 0.5), math.floor(py * 256 + 0.5)))
    m = maps[k]
    bw = (width + 3) // 4
    for t in range(0, len(tris) - 2, 3):
        a, b, c = tris[t], tris[t + 1], tris[t + 2]
        if max(a, b, c) >= len(pts):
            continue
        (x0, y0), (x1, y1), (x2, y2) = pts[a], pts[b], pts[c]
        area = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
        if area == 0:
            continue
        if area < 0:
            x1, y1, x2, y2 = x2, y2, x1, y1
        edges = ((x0, y0, x1, y1), (x1, y1, x2, y2), (x2, y2, x0, y0))
        lo_y = max(ry0, -((128 - min(y0, y1, y2)) // 256))
        hi_y = min(ry1, (max(y0, y1, y2) - 128) // 256)
        for row in range(lo_y, hi_y + 1):
            yc = row * 256 + 128
            lo, hi = rx0, rx1
            for xa, ya, xb, yb in edges:            # (xb - xa)(yc - ya) - (yb - ya)(px - xa) >= 0, px = 256 x + 128
                den = 256 * (ya - yb)
                num = -((xb - xa) * (yc - ya) + (yb - ya) * xa) - 128 * (ya - yb)
                if den > 0:
                    lo = max(lo, -((-num) // den))
                elif den < 0:
                    hi = min(hi, num // den)
                elif num > 0:
                    hi = lo - 1
            if lo <= hi:
                m[row * width + lo:row * width + hi + 1] = b"\1" * (hi - lo + 1)
                if k < 3:
                    touched.update(range((row // 4) * bw + lo // 4, (row // 4) * bw + hi // 4 + 1))


def bake_blocks(width, height, regions, meshes):
    """The 4x4 blocks to tint: {block index (row-major): kind}. Each mesh covers pixels (_cover; a mesh whose region the atlas lacks is
    skipped); a block touched by a tint kind gets the kind covering most of its pixels (ties: TINT_SLOTS order), unless the other
    attachments cover more of them."""
    maps = [bytearray(width * height) for _ in range(4)]
    touched = set()
    for k, region, uvs, tris in meshes:
        if region in regions:
            _cover(maps, touched, width, height, k, regions[region], uvs, tris)
    bw = (width + 3) // 4
    out = {}
    for blk in sorted(touched):
        by, bx = divmod(blk, bw)
        cnt = [0, 0, 0, 0]
        for k in range(4):
            for row in range(4 * by, min(4 * by + 4, height)):
                s = row * width + 4 * bx
                cnt[k] += maps[k][s:min(s + 4, (row + 1) * width)].count(1)
        best = max(range(3), key=lambda k: (cnt[k], -k))
        if cnt[best] and cnt[best] >= cnt[3]:
            out[blk] = best
    return out


def bntx_texture(data):
    """The one texture of a BNTX file: (format, width, height, GOBs per block, data offset, data size); None when it is not one
    block-linear 2D texture with its data in the file."""
    i = data.find(b"BRTI")
    if i < 0 or data.find(b"BRTI", i + 4) >= 0 or i + 0x78 > len(data):
        return None
    tile, mips = struct.unpack_from("<HxxH", data, i + 0x12)
    fmt, = struct.unpack_from("<I", data, i + 0x1C)
    width, height = struct.unpack_from("<II", data, i + 0x24)
    layout, = struct.unpack_from("<I", data, i + 0x34)
    size, = struct.unpack_from("<I", data, i + 0x50)
    table, = struct.unpack_from("<Q", data, i + 0x70)
    if tile != 0 or mips < 1 or table + 8 > len(data):
        return None
    at, = struct.unpack_from("<Q", data, table)
    if at + size > len(data):
        return None
    return fmt, width, height, 1 << (layout & 7), at, size


def block_linear(bx, by, bw, gob_y, bpb=16):
    """Where block (bx, by) of a block-linear surface bw blocks wide sits, in bytes (GOBs of 64 bytes x 8 rows, gob_y GOBs a block).
    Inside a GOB the Switch 2's order (tools/tiling tegra_tiling.h gob_switch2; the runtime untiles this game's textures so): offset
    bits 4..8 are row bit 0, row bit 1, byte column bit 4, row bit 2, byte column bit 5. (The Switch 1 order, y0 x4 y1 y2 x5, swaps
    neighbouring blocks: the first bake left dotted lines of white blocks along edges.)"""
    x = bx * bpb
    row_gobs = (bw * bpb + 63) // 64
    return ((by // (8 * gob_y)) * row_gobs * gob_y * 512 + (x // 64) * gob_y * 512 + ((by % (8 * gob_y)) // 8) * 512
            + ((x % 64) // 32) * 256 + ((by % 8) // 4) * 128 + ((x % 32) // 16) * 64 + ((by % 4) // 2) * 32 + (by % 2) * 16 + (x % 16))


# BC7 modes: subsets, partition bits, rotation bits, index selection bits, colour bits, alpha bits, p-bit per endpoint, p-bit per subset
BC7_MODES = ((3, 4, 0, 0, 4, 0, 1, 0), (2, 6, 0, 0, 6, 0, 0, 1), (3, 6, 0, 0, 5, 0, 0, 0), (2, 6, 0, 0, 7, 0, 1, 0),
             (1, 0, 2, 1, 5, 6, 0, 0), (1, 0, 2, 0, 7, 8, 0, 0), (1, 0, 0, 0, 7, 7, 1, 0), (2, 6, 0, 0, 5, 5, 1, 0))
_BC7_NEAREST = {}


def _bc7_value(q, n):
    q <<= 8 - n
    return q | (q >> n)


def _bc7_nearest(bits, p):
    """For each 8-bit target, the endpoint field (bits wide, then the p-bit p if not None) that decodes nearest (ties: the lower)."""
    if (bits, p) not in _BC7_NEAREST:
        n = bits + (p is not None)
        vals = [_bc7_value((q << 1 | p) if p is not None else q, n) for q in range(1 << bits)]
        _BC7_NEAREST[(bits, p)] = [min(range(1 << bits), key=lambda q: (abs(vals[q] - t), q)) for t in range(256)]
    return _BC7_NEAREST[(bits, p)]


def bc7_tint(block, rgb):
    """A BC7 block with each endpoint's red, green and blue times rgb / 255 (rounded, then the nearest the mode can hold with the same
    p-bit; modes 4 and 5 with a rotation keep that channel in the alpha field); alpha, p-bits and indices as they are. Every colour the
    block decodes to is then about the old one times rgb (texture x slot colour, as the game tints Eshmel's). Mode 8 (reserved) as is."""
    v = int.from_bytes(block, "little")
    if v & 0xFF == 0:
        return bytes(block)
    mode = (v & -v).bit_length() - 1
    ns, pb, rb, isb, cb, ab, epb, spb = BC7_MODES[mode]
    pos = mode + 1 + pb
    rot = (v >> pos) & ((1 << rb) - 1)
    pos += rb + isb
    colour = [[[pos + ((ch * ns + s) * 2 + e) * cb for e in range(2)] for s in range(ns)] for ch in range(3)]
    pos += 6 * ns * cb
    alpha = [[pos + (s * 2 + e) * ab for e in range(2)] for s in range(ns)]
    pos += 2 * ns * ab
    pbit = [[(v >> (pos + 2 * s + e)) & 1 if epb else (v >> (pos + s)) & 1 if spb else None for e in range(2)] for s in range(ns)]
    for ch in range(3):
        swapped = rot == ch + 1
        bits = ab if swapped else cb
        for s in range(ns):
            for e in range(2):
                at = alpha[s][e] if swapped else colour[ch][s][e]
                p = pbit[s][e]
                q = (v >> at) & ((1 << bits) - 1)
                value = _bc7_value((q << 1 | p) if p is not None else q, bits + (p is not None))
                q = _bc7_nearest(bits, p)[(value * rgb[ch] + 127) // 255]
                v = (v & ~(((1 << bits) - 1) << at)) | (q << at)
    return v.to_bytes(16, "little")


def bake_texture(data, atlas, skel, colours, skins=None):
    """A portrait texture (BNTX, decompressed) with colours [skin, lip, hair] (RGBA; None: that kind left) baked into the blocks
    bake_blocks() picks from the rig's atlas and skeleton (decompressed), the meshes of `skins` (None: all); (None, why) when one of
    them does not read as expected. Only the skins the portrait shows: one region can be drawn by a hair and a skin slot in two
    skins (015's B_Head_Hair: B_Head_Hair, and B_Shave_Skin in BHoodOn), and holds one colour."""
    tex = bntx_texture(data)
    if tex is None or tex[0] != BC7_UNORM:
        return None, "not one BC7 block-linear texture"
    _, width, height, gob_y, at, size = tex
    page = atlas_regions(atlas)
    if page is None or page[0:2] != (width, height):
        return None, "the atlas does not read as one page the texture's size"
    meshes = _skel_meshes(skel, skins)
    if meshes is None:
        return None, "the skeleton's skins do not read"
    bw, bh = (width + 3) // 4, (height + 3) // 4
    if block_linear(bw - 1, bh - 1, bw, gob_y) + 16 > size:
        return None, "the texture data is too short"
    out = bytearray(data)
    counts = [0, 0, 0]
    for blk, k in bake_blocks(width, height, page[2], meshes).items():
        if colours[k] is None:
            continue
        o = at + block_linear(blk % bw, blk // bw, bw, gob_y)
        out[o:o + 16] = bc7_tint(out[o:o + 16], colours[k])
        counts[k] += 1
    return bytes(out), "blocks tinted: skin %d, lip %d, hair %d (%d meshes)" % (counts[0], counts[1], counts[2], len(meshes))


def kasumi_rig_file(kind, data, src, colours=None, dst=KASUMI_FACE, collapse_ends=False, bake=None):
    """One file of the second Eshmel's portrait rig (kind: one of RIG_FILES; .zst ones handed over decompressed), made from rig `src`'s
    (015 or 016) and a one-line note; (None, why) when the file is not laid out as expected. The folder name sits in fixed-length places:
    the atlas's first line "<src>.png" (the atlas is XOR-scrambled: the bytes change by src ^ dst), the BNTX texture name (a 16-bit
    length 3, the name, NUL), the .spdb paths "<src>/<src>.atlas" and "<src>/<src>.skel". The skeleton has no name but takes the colours:
    every slot whose name ends _Skin, _Lip, _Hair (TINT_SLOTS) gets colours[0], [1], [2] (RGBA), as the game tints Eshmel's; with
    collapse_ends, each clip's end marker in the skins (_clipping_entries: the Clipping_End mesh, unweighted) has every vertex at 0, 0,
    so it draws nothing; the clipping attachments and the end slots stay, so each clip still ends where it did. With bake (the
    source rig's atlas and skeleton, decompressed, and the skins to take: default and the portrait's), the texture gets the colours
    baked in (bake_texture)."""
    out = bytearray(data)
    if kind == "atlas.zst":
        if bytes(x ^ y for x, y in zip(data[:8], ATLAS_KEY)) != (src + ".png\n").encode():
            return None, "the first line is not %s.png" % src
        for i in range(len(src)):
            out[i] ^= ord(src[i]) ^ ord(dst[i])
        return bytes(out), "page %s.png" % dst
    if kind == "bntx.zst":
        old, new = b"\x03\x00" + src.encode() + b"\x00", b"\x03\x00" + dst.encode() + b"\x00"
        if data.count(old) != 1:
            return None, "the texture name %s is not there once" % src
        out, note = data.replace(old, new), "texture %s" % dst
        if bake:
            baked, why = bake_texture(out, bake[0], bake[1], colours or [None, None, None], bake[2] if len(bake) > 2 else None)
            out, note = (baked, note + "; " + why) if baked else (out, note + "; not baked: " + why)
        return out, note
    if kind == "spdb":
        for ext in (".atlas", ".skel"):
            old, new = ("%s/%s%s" % (src, src, ext)).encode(), ("%s/%s%s" % (dst, dst, ext)).encode()
            if bytes(out).count(old) != 1:
                return None, "%s is not there once" % old.decode()
            out = bytearray(bytes(out).replace(old, new))
        return bytes(out), "%s/%s.atlas, %s/%s.skel" % (dst, dst, dst, dst)
    if kind == "skel.zst":
        slots = _skel_slot_colours(data)
        if slots is None:
            return None, "not a Spine 4.1 skeleton"
        counts = [0, 0, 0]
        for name, at in slots:
            for k, suffix in enumerate(TINT_SLOTS):
                if name.endswith(suffix) and colours and colours[k]:
                    out[at:at + 4] = colours[k]
                    counts[k] += 1
        note = "slots coloured: skin %d (%s), lip %d (%s), hair %d (%s)" % tuple(
            x for k in range(3) for x in (counts[k], colours[k].hex() if colours and colours[k] else "none"))
        if collapse_ends:
            collapsed = kept = 0
            for _, at, _ in _clipping_entries(bytes(out), slots):
                _, q = _read_varint(out, at)            # key
                _, q = _read_varint(out, q)             # name
                if out[q] != 2:                         # a clipping attachment: kept
                    kept += 1
                    continue
                _, q = _read_varint(out, q + 1)         # path
                vc, q = _read_varint(out, q + 4)        # past the colour
                tris, q = _read_varint(out, q + 8 * vc)  # past the uvs
                q += 2 * tris
                if out[q] == 0:                         # unweighted: x, y for each vertex
                    out[q + 1:q + 1 + 8 * vc] = bytes(8 * vc)
                    collapsed += 1
            note += "; clip end markers collapsed: %d (%d clipping attachments kept)" % (collapsed, kept)
        return bytes(out), note
    return None, "not a rig file"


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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("romfs", help="the RomFS folder (with GameData/Person.bin)")
    ap.add_argument("--seed", type=int, required=True, help="the [fefw] randomize_seed the game logged")
    ap.add_argument("--force", default="", help="as [fefw] randomize_force, e.g. Anh=Tro,Lin=Kou")
    ap.add_argument("--eshmel", choices=["off", "on", "hood"], default="off",
                    help="as [fefw] randomize_eshmel: the second Eshmel in the pool (hood: always the easter egg)")
    ap.add_argument("-o", help="write the edited Person.bin here")
    ap.add_argument("--o-assets", help="write the edited AssetTable.bin here")
    ap.add_argument("--show", nargs="*", default=[], help="Dispos files (SC00_05) whose placements to list with their new look")
    ap.add_argument("--o-msg", help="write each language's Levelup.msbt and Die.msbt with the speakers rewritten here, as "
                                    "<language>_<name>.msbt, uncompressed")
    ap.add_argument("--o-rigs", help="write the portrait rigs with their eye slots renamed (EYE_RIGS) here, as <n>.skel, uncompressed")
    ap.add_argument("--o-kasumi", help="write the second Eshmel's portrait rigs (UI/Face/900, 901) here, as 900.atlas, 900.bntx, "
                                       "900.skel, 900.spdb and the same for 901, uncompressed")
    ap.add_argument("--diadems", action="store_true", help="as [fefw] randomize_diadems = on")
    ap.add_argument("--no-units", action="store_true", help="as [fefw] randomize_units = off (with --diadems: the Diadems only)")
    ap.add_argument("--o-skill", help="with --diadems: write the edited Skill.bin here")
    ap.add_argument("--o-growth", help="with --diadems: write the edited Growth.bin here")
    ap.add_argument("--spells", choices=["shuffle", "full"], help="as [fefw] randomize_spells (shuffle: within each tier; full: "
                                                                   "Full Rand.)")
    ap.add_argument("--spell-uses", action="store_true", help="as [fefw] randomize_spell_uses = on")
    ap.add_argument("--o-item", help="with --spells or --spell-uses: write the edited Item.bin here")
    ap.add_argument("--o-dispos", help="with --spells: write each edited Dispos/*.bin here")
    ap.add_argument("-v", action="store_true", help="list every record changed")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    with open(os.path.join(a.romfs, "GameData", "Person.bin"), "rb") as fh:
        data = fh.read()
    person = Person(data)
    if a.no_units:
        edited = data
        if a.diadems:
            edited = diadems_main(a, edited, None)
        if a.spells or a.spell_uses:
            edited = spells_main(a, edited, None)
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
    assets = os.path.join(a.romfs, "GameData", "AssetTable.bin")
    if os.path.exists(assets):
        with open(assets, "rb") as fh:
            vanilla_assets = fh.read()
        edited_assets, changes = apply_assets(vanilla_assets, swaps=asset_swaps(mapping), kasumi=look)
        print(foot_line(changes))
        print(assets_line(changes, edited_assets))
        if a.o_assets:
            with open(a.o_assets, "wb") as fh:
                fh.write(edited_assets)
    renames = speaker_renames(mapping)
    msg_dir = os.path.join(a.romfs, "Msg")
    for lang in sorted(os.listdir(msg_dir)) if os.path.isdir(msg_dir) else []:
        for name in QUOTE_FILES:
            path = os.path.join(msg_dir, lang, name + ".msbt.zst")
            if not os.path.exists(path):
                continue
            import inspect_romfs
            with open(path, "rb") as fh:
                msbt = inspect_romfs.unzstd(fh.read())
            edited_msbt, n_lines = rewrite_speakers(msbt, renames)
            print("randomizer: Msg/%s/%s.msbt.zst: %d quote lines name the unit that wears their look" % (lang, name, n_lines))
            if a.o_msg:
                os.makedirs(a.o_msg, exist_ok=True)
                with open(os.path.join(a.o_msg, "%s_%s.msbt" % (lang, name)), "wb") as fh:
                    fh.write(edited_msbt)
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
