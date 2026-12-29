"""The characters' looks, AssetTable.bin: living and Underworld looks, cutscene portraits, standing motions, class outfits.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_assets.cpp.

A look entry holds while its condition does, and later entries win, so the new ones go after the last.
"""
import struct

import gamedata_bin
import gamedata_edit

from .common import fnv1a64
from .units import ESHMEL_HOOD, KASUMI_AID, kasumi_alternatives

# >> a unit of the Underworld Army has the keyword SID_冥界兵 [Underworld Soldier], which gives it its Underworld look <<
# >> these characters only have that look, so they get a living one too <<
LIVING_LOOKS = ["ブレザ冥闘士", "アラゴ大王冥闘士", "ハンノ冥闘士", "ヴァンダル冥闘士", "ドレイク冥闘士", "コーエン冥闘士", "マハマドゥ冥闘士"]   # [Breza], [King Arago], [Hanno], [Vandahl], [Drake], [Cohen], [Mahadu]
UNDERWORLD = "SID_冥界兵"   # [Underworld Soldier]

# >> the pool characters with no Underworld look: each gets one, a tinted copy of the plain one <<
# >> [Peter], [Ultand], [Maxim], [Goliath], [Dante], [Esmeralda], [Mikaela], [Orchel], [Diego], [Loretta], [Seteth], [Ninae] <<
# >> [Lilian], [Lysander], [Ludia], [Simon], [Fianna], [Sirocco], [Olympia], [Mu], [Nezha], [Dadao], [Halvin], [Hong Hua] <<
# >> [Troy], [Sothis], [Fortuna], [Yu Phas], [Lyrah], [Eishet], [Solel], [Jurah], [Mars], [Smyrnos], [Credna], [Kalla] <<
# >> [Aurora], [Guzran], [Yang Jie], [Io], [Peppe], [Noctula], [Sofia], [Catania], [Nydine], [Zarcone], [Majide], [Benditz] <<
# >> [Inyoni], [Jasmine], [Alexandra], [Nuzzuo], [Centurio], [Aswan], [Cleobulus], [Myson], [Nathan], [Creek], [Kiroc], [Anna] <<
# >> [Gladius], [Klapka], [Tahonia], [Castor], [Nomved], [Long], [Yanjin], [Zenon], [Karle], [Bjor], [Poloni], [Gabriel] <<
# >> [Orpheus], [Katarina], [Hannibal], [Kumos] <<
UNDERWORLD_FORMS = """
    ピーテル ウルタンド マクシム ゴライアス ダンテ エスメラルダ ミカエラ オルヘル ディエゴ ロレッタ セテス ニネ リリアン ライサンダー ルルディヤー シモン フィアナ シロッコ オリンピア ムウ ナジャ ダイトウ ハルヴィン コウカ
    トロイア ソティス フォトナ ユ・ファス ライラー イシエト ソレル ジュラ マーズ スミルノス クレール カーラ アウロラ グザラン ヨーカイ イオ ペペ ノクチュラ ソフィア カターニャ ヌディーヌ ザーコネ マジーデ ベンディッツ
    イニオニ ジャスミン アレキサンドラ ヌッツォ セントリオン アスワン クレオブロス ミュソン ネイサン キリーク キロイカ アンナ グラディウス クラプカ タホウニア カストール ノムヴェデ ロン ガンシン ゼノン カール ビジョウ
    ベラフィ ガブリエル オルフェウス カタリナ ハンニバル コン・ムー
""".split()

# >> the flamelords' Underworld looks: Prologue Ch. 2's cutscene and death quotes ask for them by name <<
CUTSCENE_FACES = ["カイ冥闘士", "ディートリヒ冥闘士", "セオドラ冥闘士", "レダ冥闘士"]   # [Cai], [Dietrich], [Theodora], [Leda]
OWN_COPY = "本人"   # [in person]; ends the name of a flamelord's own copy

# >> a chapter flag, like AID_リンド冥将 [Lind], makes a slot Underworld everywhere, also in cutscenes <<
FLAG_SUFFIX = "冥将"   # [Underworld general]

# >> Part 3: the game adds this keyword to every condition, and 47 characters have a look for it <<
# >> Underworld units still showed their Part 1 portrait there, so each gets a tinted copy of the Part 3 one <<
# >> Mahna has no Part 3 look of her own: Martila's is hers <<
PART3 = "3部"   # [Part 3]
MAHNA_AID = "AID_マーナ"   # [Mahna]
MARTILA_LOOK = "マルティラ"   # [Martila]
PART3_EXTRA = {MAHNA_AID: MARTILA_LOOK}

# >> these have standing motions of their own, which held in any class; on a horse they replaced the rider's <<
# >> now they need the unit to be on foot; nothing changes in their vanilla classes, which all are <<
FOOT_SETS = {
    "AID_ダグザ": ["AB_001MA_W#"], "AID_ソレル": ["AB_003MA_W2"], "AID_ライラー": ["AB_012FA_W#", "AB_102FA_W#"], "AID_イシエト": ["AB_103FA_W#"],   # [Dagda], [Solel], [Lyrah], [Eishet]
    "AID_マーナ": ["AB_104FA_W0", "AB_104FA_W#", "AB_104bFA_W#"], "AID_カストール": ["AB_110MA_W2"], "AID_グラディウス": ["AB_119MA_W1"],   # [Mahna], [Castor], [Gladius]
    "AID_ゼンゼル": ["AB_126MA_W#"], "AID_ゼノン": ["AB_126MA_W6"], "AID_ヴァンダル": ["AB_171MA_W#"],   # [Zenzele], [Zenon], [Vandahl]
}

FOOT_GUARD = ["SID_歩兵", "!重装移動"]   # [Infantry], not [armored movement]
FOOT_CLASS_TERMS = ("SID_歩兵", "デモ", "拠点")   # [Infantry], [cutscene], [base]; a condition with one of these, or a class (JID_), stays

# >> these looks wore their own outfit in every class; now only with no class, the default outfit, in cutscenes and the base <<
# >> Goliath stays, no class outfit fits a giant; Katarina too, hers showed a bare mannequin <<
# >> my eshmel's hood follows the same rule; the last line is the named bosses <<
# >> [Sothis], [Dagda], [Solel], [Fortuna], [Yu Phas], [Lyrah], [Eishet], [Mandalan], [Poloni], [Gabriel], [Zenon], [Orpheus] <<
# >> [Drake], [Breza], [King Arago], [Vandahl], [Mahadu], [Cohen], [Hanno], [Hannibal], [Kumos], [Harrison], [Ianuarius], [Vinicius] <<
# >> [Jarcham], [Nero], [Whill], [Tarek], [Idi] <<
OUTFIT_LOOKS = """
    ソティス ダグザ ソレル フォトナ ユ・ファス ライラー イシエト マンダラン ベラフィ ガブリエル ゼノン オルフェウス ドレイク ブレザ アラゴ
    ヴァンダル マハマドゥ コーエン ハンノ ハンニバル コン・ムー
    ハリソン ヤヌアリウス ウイニキウス ヤシン ネロ ウィリー タレク イディ
""".split()

# >> these wear class outfits already, but their own motions replaced the class's; now only with the default outfit <<
FOOT_DEFAULT_LOOKS = ["マーナ", "カストール", "グラディウス", "ゼンゼル"]   # [Mahna], [Castor], [Gladius], [Zenzele]

OUTFIT_GATE = ("JID_無職", "デフォルト衣装", "デモ", "拠点")   # [no class], [default outfit], [cutscene], [base]
OUTFIT_FIELDS = ("体モデル", "足音", "鎧(服)材質", "足跡エフェクト")   # [body model], [footsteps], [armor material], [footprints]
OUTFIT_DEFAULT = "デフォルト衣装"   # [default outfit]
OUTFIT_NULL = "null"

# >> my eshmel keeps the hood's glowing eyes in a class, but not the hooded head's darker face <<
# >> so she gets a copy of her plain head with the hooded head's eye values <<
# >> the copy keeps its old name inside: renamed, its textures were not found and her face turned dark red <<
OUTFIT_EYES = ("頭モデル", "表情アニメ")   # [head model], [expressions]
KASUMI_EYE_SOURCE = "IsmF01"
KASUMI_EYE_COPY = "KsmF01"
KASUMI_EYE_MATERIAL = "Mat_Eye"
KASUMI_EYE_VALUES = (("EyeGradationBottomColor", (0x3f42a993, 0x3f3bc6a8, 0x3ee50481, 0x3f800000)),   # 0.760, 0.734, 0.447, 1
                     ("BlackEyeEmissionIntensity", (0x40c00000,)))   # 6.0; the plain head has 1.0


def apply_assets(data, looks=LIVING_LOOKS, forms=UNDERWORLD_FORMS, swaps=None, cutscene_faces=CUTSCENE_FACES, kasumi=(), generals=None, others=True, undead=None):
    """The looks and portraits. Returns (bytes, what changed); steps 3, 4 and 8 need swaps (units.asset_swaps).
    others: off with the units, when only my eshmel is new: step 5 alone; undead: steps 2 and 7 too.

    1. Those with only an Underworld look get a living one: an untinted portrait, no keyword on the plain look.
    2. Those in forms get an Underworld look: a tinted copy of their portrait.
    3. A portrait the cutscenes name shows whoever plays that flamelord now; the flamelord's own look takes a copy.
    4. A chapter flag makes a slot Underworld; whoever is in it now gets their Underworld look.
    5. My eshmel: portraits, looks, and an alternative beside each of Eshmel's.
    7. Part 3 portraits for Underworld units; a vanilla Underworld look no longer holds in Part 3, and its motions move along.
    8. The Underworld generals' speaker records (generals): whoever replaces the character shows up there too.
    6. Motions for on foot only; comes last, because it works on what the others leave."""
    b = gamedata_bin.GameDataBin(bytes(data))
    e = gamedata_edit.Editor(data)
    assets, faces = b.table("アセットテーブル"), b.table("容姿情報")   # [asset table], [look info]
    f_cond, f_look, f_kw = (assets.field(n).off for n in ("条件", "容姿", "キーワード"))   # [condition], [look], [keywords]
    f_voice, f_special, f_face = faces.field("ボイス").off, faces.field("特殊").off, faces.field("フェイス").off   # [voice], [special], [face]
    swaps = swaps or {}
    changes = []

    def strings(at):
        n, arr = b.u32(at) & 0xFFFF, b.ptr(at + 8)
        return [] if arr is None else [b.string(arr + 8 * i) for i in range(n)]

    def alts(rec):
        word, arr = b.u32(rec + f_cond), b.ptr(rec + f_cond + 8)
        return [] if arr is None else [strings(arr + (word >> 16) * i) for i in range(word & 0xFFFF)]

    undead = others if undead is None else undead
    if not others:
        looks, cutscene_faces = [], []
    if not undead:
        forms = []
    entries = list(assets.records())
    conds = {rec: alts(rec) for rec in entries}
    fids = {}
    for rec in faces.records():
        fids.setdefault(b.key(rec), rec)

    template = next((r for r in entries if b.string(r + f_look) == "ブレザ冥闘士" and ["AID_ブレザ", UNDERWORLD] in conds[r]), None)   # [Breza]; the new look entries are copies of this one

    def plain_of(aid):
        return next((r for r in entries if [aid] in conds[r]), None)

    def has_underworld(aid):
        return any([aid, UNDERWORLD] in conds[r] for r in entries)

    new_faces = []
    new_looks = []

    # >> 1. living looks <<
    for look in looks:
        living = look[:-len("冥闘士")]   # [Underworld warrior]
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

    # >> 2. Underworld looks <<
    for stem in forms:
        aid = "AID_" + stem
        plain = next((r for r in entries if [aid] in conds[r] and b.string(r + f_look)), None)
        living = plain is not None and b.string(plain + f_look)
        if not living or "FID_" + living not in fids or "FID_" + living + "冥闘士" in fids or has_underworld(aid):
            changes.append("%s: skipped" % aid)
            continue

        new_faces.append((fids["FID_" + living], "FID_" + living + "冥闘士", 1, None, None))
        new_looks.append(([aid, UNDERWORLD], living + "冥闘士", True))

    # >> 5. my eshmel: copies of the Eshmel portrait her draw names, with the face of her own rig <<
    kasumi_alts = []   # its place, the look entry, the new alternatives
    for k in kasumi:
        src = fids.get("FID_" + k.portrait())
        face = b.string(src + f_face) if src is not None else None
        name = k.name()
        if not face or "_" not in face or "FID_" + name in fids or "FID_" + name + "冥闘士" in fids:
            changes.append("FID_%s: skipped" % name)
            continue

        skin = face[face.index("_"):]
        new_faces.append((src, "FID_" + name, 0, k.voice(), k.faces()[0] + skin))
        new_faces.append((src, "FID_" + name + "冥闘士", 1, k.voice(), k.faces()[1] + skin))
        new_looks.append(([k.aid()], name, False))
        new_looks.append(([k.aid(), UNDERWORLD], name + "冥闘士", True))

    for i, r in enumerate(entries):
        alts = [alt for k in kasumi for alt in kasumi_alternatives(conds[r], k)]
        if alts and b.u32(r + f_cond) >> 16 == 16:
            kasumi_alts.append((i, r, alts))

    def underworld_look(aid):
        """A character's Underworld look after steps 1 and 2: the new one, else the last entry's."""
        for terms, look, _ in new_looks:
            if terms == [aid, UNDERWORLD]:
                return look

        found = None
        for r in entries:
            if [aid, UNDERWORLD] in conds[r] and b.string(r + f_look):
                found = b.string(r + f_look)
        return found

    def face_source(look):
        """The portrait a look has or gets: (entry to copy, tint, voice, face); None: the entry's own."""
        if "FID_" + look in fids:
            return fids["FID_" + look], None, None, None
        return next(((src, special, voice, face) for src, key, special, voice, face in new_faces if key == "FID_" + look), None)

    # >> 3. the portraits the cutscenes name <<
    renamed = {}   # look -> its copy's name
    overwrite = []   # the portrait to overwrite, its look, the look it shows now, the source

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

    # >> 4. the chapter flags <<
    flags = set()
    conds_now = {r: [list(alt) for alt in conds[r]] for r in entries}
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

    # >> 7. Part 3 <<
    # >> a vanilla Underworld look sets the whole Part 1 body, so it no longer holds in Part 3; its motions move along <<
    f_anim = next((f.off for f in assets.fields if f.name == "アニメ" and f.size == 16), None)   # [animations]
    rebuild = []
    part3_anims = {}
    part3 = {}

    for r in entries:
        look = b.string(r + f_look)
        for alt in conds[r]:
            if look and len(alt) == 2 and alt[0].startswith("AID_") and alt[1] == PART3:
                part3[alt[0]] = look

    for aid, l3 in PART3_EXTRA.items():
        if aid not in part3 and any(b.string(r + f_look) == l3 and len(alt) == 2 and alt[0] == aid for r in entries for alt in conds[r]):
            part3[aid] = l3

    for aid, l3 in part3.items() if undead else ():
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

    # >> an Underworld look without the keyword gets it: Sha Lan's <<
    for r in entries if undead and template is not None else ():
        if b.string(r + f_look) and not strings(r + f_kw) and any(
                len(alt) == 2 and alt[0].startswith("AID_") and alt[1] == UNDERWORLD for alt in conds[r]):
            e.u32(r + f_kw, (e.u32(r + f_kw) & 0xFFFF0000) | 1)
            e.copy_ptr(r + f_kw + 8, template + f_kw + 8)
            changes.append("%s: undead model" % b.string(r + f_look))

    # >> 8. the Underworld generals' speaker records <<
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

    # >> 6. on foot only: an entry with nothing but motions gets the condition in place, else the motions move to a new entry <<
    only_cond_anim = {f_cond + 8, None if f_anim is None else f_anim + 8}

    def pointers(rec):
        return {o for o in range(0, assets.rec_size, 8) if rec + o in b.ptrs}

    anim_tpl = next((r for r in entries if pointers(r) == only_cond_anim), None)
    kasumi_recs = {r for _, r, _ in kasumi_alts}
    guard_alts = []
    anim_cuts = []
    anim_looks = []
    look_keys = {alt[0] for r in entries for alt in conds[r] if len(alt) == 1 and alt[0].startswith("AID_")}

    for aid, sets in FOOT_SETS.items() if others and f_anim is not None else ():
        moved = {}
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

        # >> later entries that can hold for this look follow again, to keep the order <<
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

    # >> the moved motions leave their entries; done in place, before the inserts <<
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

    # >> how much the end of the data grows: the new conditions, my eshmel's, then the changed ones and step 6's <<
    aux_size = sum(16 + 8 * len(terms) for terms, _, _ in new_looks) + 8 * sum(len(v) for v in part3_anims.values())
    aux_size += sum(16 * ((b.u32(r + f_cond) & 0xFFFF) + len(alts)) + 8 * sum(len(a) for a in alts) for _, r, alts in kasumi_alts)
    aux_size += sum(16 * len(alts) + 8 * sum(len(a) for a in alts) for alts in [conds_now[r] for r in rebuild] + [a for _, a in guard_alts])
    aux_size += sum(16 * len(alts) + 8 * sum(len(a) for a in alts) + 8 * len(sets) for alts, sets in anim_looks)
    aux_raw = bytes(aux_size)

    # >> the two tables' counts first, while every place in the file still holds <<
    e.u32(labels["容姿情報"] + 0x10, (len(face_recs) + len(new_faces)) << 16)   # [look info]
    e.u32(labels["アセットテーブル"] + 0x10, (len(entries) + len(new_looks) + len(anim_looks)) << 16)   # [asset table]

    # >> from the end of the file down, so that each insert lands in its old place <<
    e.insert(data_end, aux_raw)
    e.insert(face_end, face_raw)
    e.insert(look_end, look_raw)

    def now(at):
        """Where an old place in the file is now."""
        return at + (len(look_raw) if at >= look_end else 0) + (len(face_raw) if at >= face_end else 0) + (
            len(aux_raw) if at >= data_end else 0)

    face_row = max(b.u32(r + 0x14) >> 16 for r in face_recs)
    for i, (src, key, special, voice, face) in enumerate(new_faces):
        rec = now(face_end) - len(face_raw) + faces.rec_size * i   # the block starts at the old face_end, moved by look_raw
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

    # >> 3. reads every portrait before writing any: the flamelords can play each other <<
    # >> what the source does not have is cleared: Katarina has no voice <<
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
        else:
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

    # >> 5. my eshmel's alternatives go after the entry's own, in a new list <<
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
    """Step 6, as the runtime logs it."""
    guarded = sum(1 for c in changes if c.endswith(" on foot only"))
    moved = sum(1 for c in changes if c.endswith(" on foot only, in a new look entry"))
    again = sum(int(c.split(": ")[1].split()[0]) for c in changes if c.endswith(" later look entries again after its own"))
    return "randomizer: AssetTable.bin: on foot only: %d look entries guarded, %d moved to new ones, %d re-added after them" % (
        guarded, moved, again)


def part3_line(changes):
    """Step 7, as the runtime logs it."""
    added = sum(1 for c in changes if " & %s & %s -> " % (UNDERWORLD, PART3) in c)
    same = sum(1 for c in changes if c.endswith(": Part 3 face already Underworld"))
    models = sum(1 for c in changes if c.endswith(": undead model"))
    guarded = sum(1 for c in changes if c.endswith(": not in Part 3"))
    return ("randomizer: AssetTable.bin: Part 3: %d Underworld portraits added, %d already their Part 3 face, %d undead models, "
            "%d Part 1 Underworld looks not in Part 3" % (added, same, models, guarded))


def generals_line(changes):
    """Step 8, as the runtime logs it."""
    needs = sum(1 for c in changes if c.startswith("PID_冥将_") and ": needs AID_" in c)   # [Underworld general]
    added = sum(1 for c in changes if c.startswith("PID_冥将_") and " -> " in c)
    return "randomizer: AssetTable.bin: Underworld generals: %d speaker alternatives need their own look, %d look entries added" % (
        needs, added)


def assets_line(changes, edited):
    return "randomizer: AssetTable.bin: %d changes (fnv1a64 %016x)" % (len(changes), fnv1a64(edited))


def apply_outfits(data, looks=OUTFIT_LOOKS, foot=FOOT_DEFAULT_LOOKS):
    """Class outfits, on what apply_assets left. Returns (bytes, what changed).

    A look's own outfit, with its accessories and motions, moves to a new entry right after it.
    That entry only holds with no class, the default outfit, in cutscenes and the base (OUTFIT_GATE).
    The looks in foot keep their outfit; their own motions now need the default outfit.
    My eshmel's hood follows the outfit's rule; in a class a new entry gives her the head with the glowing eyes.
    Entries share their lists, so a changed list is written anew at the end of the data."""
    b = gamedata_bin.GameDataBin(bytes(data))
    assets = b.table("アセットテーブル")   # [asset table]
    if not {"条件", "アニメ", "アクセサリ", *OUTFIT_FIELDS} <= {f.name for f in assets.fields}:   # [condition], [animations], [accessories]
        return bytes(data), []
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
    outfits = []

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
    gated = []
    eyes = []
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

    for i, r in enumerate(entries):   # my eshmel's hood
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
    inserts = sorted([(o[0], o) for o in outfits] + [(h, (h, a)) for h, a in eyes], key=lambda x: x[0])

    labels = {name: at for at, name in b.labels}
    data_end, n = b.data_size, len(inserts)
    e = gamedata_edit.Editor(data)
    e.u32(labels["アセットテーブル"] + 0x10, (len(entries) + n) << 16)   # [asset table]

    # >> the lists go in first, then the new entries, from the last one up <<
    e.insert(data_end, bytes(aux_size))
    tpl_raw = bytes(b.d[H + tpl:H + tpl + size])
    for pos, _ in reversed(inserts):
        e.insert(pos + size, tpl_raw)

    def now(at):
        """Where an old place in the file is now."""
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
        """Writes a string list at `at` and points the field to it; no items: an empty list. Returns where it ends."""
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
        rec = pos + size * (k + 1)
        mine = pos + size * k
        if len(item) == 2:   # my eshmel's glowing eyes in a class
            e_alts = item[1]
            e.u32(rec + f_cond, len(e_alts) | 16 << 16)
            e.set_ptr(rec + f_cond + 8, lists)
            lists = cond_list(lists, e_alts)

            e.set_ptr(rec + eye_fields[0].off, "HD_" + KASUMI_EYE_COPY)   # the copy of her plain head
            f = eye_fields[1]   # the hood entry's expressions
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

        for f in moved:   # the outfit moves from the own entry to the new one
            e.data[rec + f.off:rec + f.off + f.size] = b.d[H + own + f.off:H + own + f.off + f.size]
            for o in range(f.off, f.off + f.size, 8):
                if own + o in b.ptrs:
                    e.copy_ptr(rec + o, mine + o)
                    e.clear_ptr(mine + o)
            e.data[mine + f.off:mine + f.off + f.size] = bytes(f.size)
            if f.size == 16:   # an empty list keeps its element size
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

    # >> an entry's header holds its place, so all are numbered again <<
    rows = [b.u32(r + 0x14) >> 16 for r in entries]
    for i in range(len(entries) + n):
        at = entries[0] + size * i
        e.u32(at + 0x10, (e.u32(at + 0x10) & 0xFFFF0000) | i)
        e.u32(at + 0x14, (rows[i] if i < len(rows) else rows[-1] + 1 + i - len(rows)) << 16)
    return e.build(), changes


def outfit_line(changes, edited):
    """As the runtime logs it."""
    looks = sum(1 for c in changes if ": class outfits (look entry " in c)
    gated = sum(1 for c in changes if c.endswith(" with the personal outfit only"))
    hood = sum(1 for c in changes if c.endswith(": the second Eshmel's hood, personal outfit only"))
    eyes = sum(1 for c in changes if c.endswith(": the second Eshmel's hooded head in a class"))
    skipped = sum(1 for c in changes if c.endswith(": skipped"))
    return ("randomizer: AssetTable.bin: class outfits: %d looks, %d animation entries with the personal outfit only, %d second Eshmel "
            "hood entries, %d hooded heads in a class, %d skipped (fnv1a64 %016x)" % (looks, gated, hood, eyes, skipped, fnv1a64(edited)))


def kasumi_eye_paths():
    """{the copy's path: its source's} for the two files of her glowing head; only the material is edited."""
    return {"Character/HD/%s/HD_%s.%s.zst" % (KASUMI_EYE_COPY, KASUMI_EYE_COPY, kind):
            "Character/HD/%s/HD_%s.%s.zst" % (KASUMI_EYE_SOURCE, KASUMI_EYE_SOURCE, kind) for kind in ("bfres", "matb")}


def kasumi_eye_material(data):
    """Writes the eye values into the eye material; one with another length than ours is left alone. Returns (bytes, values written)."""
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
    """As the runtime logs it; path: the copy's."""
    return "randomizer: %s: a copy of HD_%s, %d eye values (fnv1a64 %016x)" % (path, KASUMI_EYE_SOURCE, n, fnv1a64(edited))

