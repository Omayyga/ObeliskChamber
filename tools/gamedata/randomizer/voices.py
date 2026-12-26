"""My eshmel's voice: Eshmel's clips and battle voices, under her own voice code.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_voices.cpp.
"""
import bisect
import struct
import zlib

VOICE_FILES = ["V_EN", "V_JP"]
HEAD, TAIL = 1, b"\0\0\0\0"


def _records(data):
    """[(name, path, kind)] of a voice list, or None."""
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
    """Each clip of src_voice gets a second entry for dst_voice. Returns (bytes, clips added)."""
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


# >> battle voices: each event of Eshmel's gets a copy with her code <<
VOICE_DATA = "data_sound_V_System_"
SEQ_LIST, VOICE_LIST = "_ZN3snd4data18s_seqVoiceDataListE", "_ZN3snd4data15s_voiceDataListE"
SEQ_SIZE, VOICE_SIZE = 0x230, 0x210
SEQ_KEYS, SEQ_NAME, SEQ_CLIPS, SEQ_COUNT = (0x00, 0x10, 0x30), 0x28, 0x220, 0x228
VOICE_EVENT, VOICE_NAME, VOICE_CLIP = 0x00, 0x18, 0x20

R_ABS64 = 257
MAX_ALIGN = 0x1000   # the game's have 8 at most
ELF_HEAD, SHDR, SYM, RELA = 0x40, 64, 24, 24


def sound_key(name):
    """What the game finds an event or a clip by."""
    return zlib.crc32(name) | zlib.crc32(name[::-1]) << 32


def _swap(name, src, dst):
    parts = name.split(b"_")
    return b"_".join(dst if p == src else p for p in parts) if src in parts else None


def _elf(data):
    """The parts of the file add_events needs, or None."""
    if len(data) < ELF_HEAD or data[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<H", data, 0x10)[0] != 1:
        return None

    shoff = struct.unpack_from("<Q", data, 0x28)[0]
    entsize, num, strndx = struct.unpack_from("<HHH", data, 0x3A)
    if entsize != SHDR or num == 0 or strndx >= num or shoff + num * SHDR > len(data):
        return None
    hdrs = [list(struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * SHDR)) for i in range(num)]

    for h in hdrs:
        if h[1] != 8 and h[4] + h[5] > len(data) or h[8] > MAX_ALIGN:   # 8: no bytes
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
    """Each event of src_voice gets a copy for dst_voice. Returns (bytes, (events, voices) added)."""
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

    events = []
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

    voices = []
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
        """Copies an entry to the end; ptrs and keys replace its own."""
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
    """Puts the file together again, with these new parts."""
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
