# SPDX-License-Identifier: GPL-3.0-or-later
"""The second Eshmel's voice ([fefw] randomize_eshmel): Sound/V_EN.bin and V_JP.bin (add_voice), and her voice events in
Sound/Data/Voice/data_sound_V_System_*.elf (add_events). The runtime: runtime/games/ObeliskChamber/randomizer/randomizer_voices.cpp.

Her portrait entries have a voice code of her own (units.KasumiLook.voice(): Ksm0M, Ksm0F), so that her quotes name her slot (quotes.py
copy_lines) and not the player's Eshmel. The game finds a voice clip by name in its language's voice list: V_<language>.bin, a byte
(1), then records (each text byte inverted, ~b: the name, 0, the clip's path, 0, a kind byte, 0) in the order of their names upper-cased,
then 4 zero bytes. add_voice() adds, for each record whose name has Eshmel's code of her sex as one of its _-separated parts
(V_EN_AV_Ism0F_Attack_H_00, 148 a language and sex), one with her code in its place and the same clip and kind, at its place in that
order: she speaks with Eshmel's voice, as before. The lip sync file (Sound/lipsync/V/<language>/..., the clip's path with lipsync/ and
.lips) is left as it is: its path is the clip's, which stays Eshmel's (to confirm in game: her mouth moves).
"""
import bisect
import struct
import zlib

VOICE_FILES = ["V_EN", "V_JP"]      # Sound/<name>.bin
HEAD, TAIL = 1, b"\0\0\0\0"


def _records(data):
    """[(name, path, kind)] (texts decoded) of a voice list, or None when it is not laid out as one."""
    if len(data) < 5 or data[0] != HEAD or data[-4:] != TAIL:
        return None
    body, out, i = data[1:-4], [], 0
    while i < len(body):
        a = body.find(b"\0", i)
        b = body.find(b"\0", a + 1) if a >= 0 else -1
        if a < 0 or b < 0 or b + 2 >= len(body) or body[b + 2] != 0:
            return None
        out.append((bytes(~c & 0xFF for c in body[i:a]), bytes(~c & 0xFF for c in body[a + 1:b]), body[b + 1]))
        i = b + 3
    return out


def add_voice(data, src_voice, dst_voice):
    """A voice list with a record for `dst_voice` beside each of `src_voice` (same clip and kind), and how many were added; the data as
    it is and 0 when there is none, one is already there, or the file is not laid out as a voice list."""
    recs = _records(data)
    if recs is None:
        return data, 0
    src, dst = src_voice.encode(), dst_voice.encode()
    names = set(r[0] for r in recs)
    new = [(b"_".join(dst if p == src else p for p in name.split(b"_")), path, kind)
           for name, path, kind in recs if src in name.split(b"_")]
    if not new or any(n[0] in names for n in new):
        return data, 0
    keys = [r[0].upper() for r in recs]
    for rec in new:
        at = bisect.bisect_right(keys, rec[0].upper())
        keys.insert(at, rec[0].upper())
        recs.insert(at, rec)
    out = bytearray([HEAD])
    for name, path, kind in recs:
        out += bytes(~c & 0xFF for c in name) + b"\0" + bytes(~c & 0xFF for c in path) + b"\0" + bytes([kind]) + b"\0"
    return bytes(out + TAIL), len(new)


def voices_line(name, src_voice, dst_voice, n):
    return "randomizer: Sound/%s.bin: %d clips of %s added as %s" % (name, n, src_voice, dst_voice)


# ---- voice events: Sound/Data/Voice/data_sound_V_System_*.elf -----------------------------------------------------------------------
# Battle and other unit voices are events: the game builds V_AV_<VoiceID>_<Arg> (V_AV_Ksm0F_Attack_L) and looks the event up by its key,
# (crc32(name), crc32(name reversed)) as two u32 (sound_key). The events are in relocatable AArch64 ELF files the game links itself
# (Sound/Data/data_sndSystem.elf lists the nine V_System ones; every one is loaded, and each file's two lists are found by symbol name
# and every entry is indexed by the key it stores). In .data:
#   s_voiceDataList {pointer, count}: voice entries, VOICE_SIZE bytes: +0x00 the event's key, +0x18 the clip's name (a pointer),
#       +0x20 the clip's key. The event is the clip's name (V_PTV_Ism0F_01) or the clip's name without its last _part
#       (V_AV_Ism0F_Select_A for V_AV_Ism0F_Select_A_00); an entry whose event key is neither is the clip under another code's event
#       (V_AV_Ism4F_Response plays V_AV_Ism0F_Response_02) and is left out.
#   s_seqVoiceDataList {pointer, count}: events with several clips, SEQ_SIZE bytes: the event's key at +0x00, +0x10 and +0x30, its name
#       at +0x28, a pointer to its clips at +0x220 and their count at +0x228; a clip is laid out as a voice entry, its own key at +0x00
#       and +0x20.
# Every pointer is an R_AARCH64_ABS64 relocation (.rela.data) against the section symbol of .data or .rodata.str1.1. The clips are found by
# name in the voice lists (V_<language>.bin, as V_<language>_<rest>), where add_voice() gives her code's names Eshmel's clips.
# add_events() adds, for each event of Eshmel's code of her sex (22 events of several clips and 65 voices in 000-025, for either sex),
# one with her code: the same bytes, her names and keys, its clips copied the same way. Nothing in the file moves: each list is copied
# whole to the end of .data with her entries after the others (and then the new events' clips), and its pointer and count changed; the
# names go at the end of .rodata.str1.1, the relocations at the end of .rela.data, and the sections after .data are laid out again, in
# their order, each at its alignment.
VOICE_DATA = "data_sound_V_System_"     # Sound/Data/Voice/<VOICE_DATA>NNN-NNN.elf.zst
SEQ_LIST, VOICE_LIST = "_ZN3snd4data18s_seqVoiceDataListE", "_ZN3snd4data15s_voiceDataListE"
SEQ_SIZE, VOICE_SIZE = 0x230, 0x210
SEQ_KEYS, SEQ_NAME, SEQ_CLIPS, SEQ_COUNT = (0x00, 0x10, 0x30), 0x28, 0x220, 0x228
VOICE_EVENT, VOICE_NAME, VOICE_CLIP = 0x00, 0x18, 0x20
R_ABS64 = 257
MAX_ALIGN = 0x1000        # a section's largest believable alignment (the game's have 8 at most)
ELF_HEAD, SHDR, SYM, RELA = 0x40, 64, 24, 24


def sound_key(name):
    """An event's or a clip's key, as the u64 the files store: crc32 of the name, then crc32 of the name read backwards."""
    return zlib.crc32(name) | zlib.crc32(name[::-1]) << 32


def _swap(name, src, dst):
    parts = name.split(b"_")
    return b"_".join(dst if p == src else p for p in parts) if src in parts else None


def _elf(data):
    """The sections {name: [index, header fields...]} of a little-endian ELF64 relocatable file with what add_events() needs, or None."""
    if len(data) < ELF_HEAD or data[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<H", data, 0x10)[0] != 1:
        return None
    shoff = struct.unpack_from("<Q", data, 0x28)[0]
    entsize, num, strndx = struct.unpack_from("<HHH", data, 0x3A)
    if entsize != SHDR or num == 0 or strndx >= num or shoff + num * SHDR > len(data):
        return None
    hdrs = [list(struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * SHDR)) for i in range(num)]
    for h in hdrs:
        if h[1] != 8 and h[4] + h[5] > len(data) or h[8] > MAX_ALIGN:         # NOBITS has no bytes
            return None
    names = hdrs[strndx]
    secs = {}
    for i, h in enumerate(hdrs):
        o = names[4] + h[0]
        end = data.find(b"\0", o)
        if o >= len(data) or end < 0:
            return None
        secs.setdefault(data[o:end], i)
    need = (b".data", b".rela.data", b".rodata.str1.1", b".symtab")
    if any(n not in secs for n in need):
        return None
    di, ri, si, yi = (secs[n] for n in need)
    rela, sym = hdrs[ri], hdrs[yi]
    if rela[1] != 4 or rela[7] != di or rela[6] != yi or rela[9] != RELA or rela[5] % RELA or sym[9] != SYM or sym[5] % SYM \
            or sym[6] >= num or any(hdrs[i][1] == 8 for i in (di, si, yi, sym[6])):
        return None
    return {"hdrs": hdrs, "shoff": shoff, "data": di, "rela": ri, "ro": si, "sym": yi, "str": sym[6]}


def add_events(data, src_voice, dst_voice):
    """A V_System voice-event file with an event of `dst_voice` beside each of `src_voice` (see above), and how many (events of several
    clips, voices); the data as it is and (0, 0) when there is none, one is already there, or the file is not laid out as expected."""
    e = _elf(data)
    if e is None:
        return data, (0, 0)
    hdrs = e["hdrs"]
    dh, rh, oh, yh, th = (hdrs[e[k]] for k in ("data", "rela", "ro", "sym", "str"))
    D = bytearray(data[dh[4]:dh[4] + dh[5]])
    RO = bytearray(data[oh[4]:oh[4] + oh[5]])
    rel = [list(struct.unpack_from("<QQq", data, rh[4] + i * RELA)) for i in range(rh[5] // RELA)]
    at = {r[0]: i for i, r in enumerate(rel)}
    syms = [struct.unpack_from("<IBBHQQ", data, yh[4] + i * SYM) for i in range(yh[5] // SYM)]

    def sym_name(s):
        o = th[4] + s[0]
        return data[o:data.find(b"\0", o)] if o < th[4] + th[5] else b""
    sec_sym = {s[3]: i for i, s in reversed(list(enumerate(syms))) if s[1] & 0xF == 3}
    if e["data"] not in sec_sym or e["ro"] not in sec_sym:
        return data, (0, 0)
    dsym, rsym = sec_sym[e["data"]], sec_sym[e["ro"]]

    def target(off, sym):
        i = at.get(off)
        if i is None or rel[i][1] != (sym << 32 | R_ABS64):
            return None
        return rel[i][2]

    def string(off):
        a = target(off, rsym)
        if a is None or not 0 <= a < len(RO) or RO.find(b"\0", a) < 0:
            return None
        return bytes(RO[a:RO.index(b"\0", a)])

    def u64(off):
        return struct.unpack_from("<Q", D, off)[0]

    lists = {}
    for name, size in ((SEQ_LIST, SEQ_SIZE), (VOICE_LIST, VOICE_SIZE)):
        hits = [s for s in syms if s[3] == e["data"] and sym_name(s) == name.encode()]
        if len(hits) != 1 or hits[0][4] + 16 > len(D):
            return data, (0, 0)
        head = hits[0][4]
        base, count = target(head, dsym), u64(head + 8)
        if base is None or base < 0 or base + count * size > len(D):
            return data, (0, 0)
        lists[name] = (head, base, count)
    src, dst = src_voice.encode(), dst_voice.encode()
    _, sbase, scount = lists[SEQ_LIST]
    _, vbase, vcount = lists[VOICE_LIST]
    events = []                                   # (entry, new name, [(clip, new clip name)])
    for i in range(scount):
        o = sbase + i * SEQ_SIZE
        nm = string(o + SEQ_NAME)
        nn = _swap(nm, src, dst) if nm is not None else None
        if nn is None or any(u64(o + f) != sound_key(nm) for f in SEQ_KEYS):
            continue
        arr, cnt = target(o + SEQ_CLIPS, dsym), u64(o + SEQ_COUNT)
        if arr is None or arr < 0 or arr + cnt * VOICE_SIZE > len(D):
            continue
        clips = []
        for j in range(cnt):
            q = arr + j * VOICE_SIZE
            cn = string(q + VOICE_NAME)
            cnn = _swap(cn, src, dst) if cn is not None else None
            if cnn is None or u64(q + VOICE_EVENT) != sound_key(cn) or u64(q + VOICE_CLIP) != sound_key(cn):
                break
            clips.append((q, cnn))
        if len(clips) == cnt:
            events.append((o, nn, clips))
    voices = []                                   # (entry, new clip name, new event key)
    for i in range(vcount):
        o = vbase + i * VOICE_SIZE
        cn = string(o + VOICE_NAME)
        cnn = _swap(cn, src, dst) if cn is not None else None
        if cnn is None or u64(o + VOICE_CLIP) != sound_key(cn):
            continue
        ev, parts = u64(o + VOICE_EVENT), cn.split(b"_")
        if ev == sound_key(cn):
            evn = cnn
        elif len(parts) > 1 and ev == sound_key(b"_".join(parts[:-1])):
            evn = _swap(b"_".join(parts[:-1]), src, dst)
        else:
            continue
        if evn is not None:
            voices.append((o, cnn, sound_key(evn)))
    if not events and not voices:
        return data, (0, 0)
    have = {u64(sbase + i * SEQ_SIZE) for i in range(scount)} | {u64(vbase + i * VOICE_SIZE) for i in range(vcount)}
    if any(sound_key(n) in have for _, n, _ in events) or any(k in have for _, _, k in voices):
        return data, (0, 0)

    def align(x, a):
        return (x + a - 1) // a * a
    seq_at = align(len(D), 16)
    voice_at = align(seq_at + (scount + len(events)) * SEQ_SIZE, 16)
    clips_at = align(voice_at + (vcount + len(voices)) * VOICE_SIZE, 16)
    offs = sorted(at)
    new_rel, new_str = [], {}

    def str_ref(text):
        if text not in new_str:
            new_str[text] = len(RO)
            RO.extend(text + b"\0")
        return new_str[text]

    def copy(src_off, size, ptrs=None, keys=None):
        """The entry at `src_off` copied to the end of D, with its relocations (`ptrs`: field -> (symbol, addend) instead) and `keys`."""
        dst_off = len(D)
        D.extend(D[src_off:src_off + size])
        k = bisect.bisect_left(offs, src_off)
        while k < len(offs) and offs[k] < src_off + size:
            r = rel[at[offs[k]]]
            f = offs[k] - src_off
            sym, add = ptrs[f] if ptrs and f in ptrs else (r[1] >> 32, r[2])
            new_rel.append([dst_off + f, sym << 32 | (r[1] & 0xFFFFFFFF), add])
            k += 1
        for f, v in (keys or {}).items():
            struct.pack_into("<Q", D, dst_off + f, v)

    D.extend(bytes(seq_at - len(D)))
    for i in range(scount):
        copy(sbase + i * SEQ_SIZE, SEQ_SIZE)
    clip_at = clips_at
    for o, nn, clips in events:
        k = sound_key(nn)
        copy(o, SEQ_SIZE, {SEQ_NAME: (rsym, str_ref(nn)), SEQ_CLIPS: (dsym, clip_at)}, {f: k for f in SEQ_KEYS})
        clip_at += len(clips) * VOICE_SIZE
    D.extend(bytes(voice_at - len(D)))
    for i in range(vcount):
        copy(vbase + i * VOICE_SIZE, VOICE_SIZE)
    for o, cnn, k in voices:
        copy(o, VOICE_SIZE, {VOICE_NAME: (rsym, str_ref(cnn))}, {VOICE_EVENT: k, VOICE_CLIP: sound_key(cnn)})
    D.extend(bytes(clips_at - len(D)))
    for _, _, clips in events:
        for q, cnn in clips:
            k = sound_key(cnn)
            copy(q, VOICE_SIZE, {VOICE_NAME: (rsym, str_ref(cnn))}, {VOICE_EVENT: k, VOICE_CLIP: k})
    for name, new_base, added in ((SEQ_LIST, seq_at, len(events)), (VOICE_LIST, voice_at, len(voices))):
        head, _, count = lists[name]
        rel[at[head]][2] = new_base
        struct.pack_into("<Q", D, head + 8, count + added)
    body = {e["data"]: bytes(D), e["ro"]: bytes(RO),
            e["rela"]: b"".join(struct.pack("<QQq", *r) for r in rel + new_rel)}
    return _layout(data, e, body), (len(events), len(voices))


def _layout(data, e, body):
    """The ELF file with the sections of `body` (index -> bytes) replaced: every section in its file order, each at its alignment
    (zero padding), then the section headers (8-aligned)."""
    hdrs = [list(h) for h in e["hdrs"]]
    order = sorted((i for i in range(1, len(hdrs)) if hdrs[i][1] != 8), key=lambda i: (hdrs[i][4], i))
    out = bytearray(data[:ELF_HEAD])
    for i in order:
        h = hdrs[i]
        a = max(h[8], 1)
        out.extend(bytes((len(out) + a - 1) // a * a - len(out)))
        content = body.get(i, data[h[4]:h[4] + h[5]])
        h[4], h[5] = len(out), len(content)
        out.extend(content)
    out.extend(bytes((len(out) + 7) // 8 * 8 - len(out)))
    struct.pack_into("<Q", out, 0x28, len(out))
    for h in hdrs:
        out.extend(struct.pack("<IIQQQQIIQQ", *h))
    return bytes(out)


def events_line(name, src_voice, dst_voice, n):
    return "randomizer: Sound/Data/Voice/%s: %d events and %d voices of %s added as %s" % (name, n[0], n[1], src_voice, dst_voice)
