"""Makes project/sounds/orchestra.bin from VSCO 2 Community Edition (Versilian Studios, CC0 1.0).

python tools/make_orchestra.py <folder of the library, branch SFZ> project/sounds/orchestra.bin

The recordings are cut to what the game's music needs: two loudnesses, long notes with a loop, 32 kHz, 4 bit ADPCM.
Read by src/loaders/tftd_orchestra.cpp. Needs numpy.
"""
import os, re, struct, sys, wave
import numpy as np

RATE = 32000
PIANO, HARP, TIMPANI, STRINGS, HORN, TROMBONE, BASS, CELLO, VOICE, PIZZ, CLARINET, TRUMPET, GLASS, OBOE, VIOLIN, DRUMS = range(16)  # InstrumentId
LONG, SHORT = 0, 1

# instrument, long or short, SFZ file, lowest and highest recorded pitch to take, channels
PLAN = [
    (STRINGS, LONG, "ContrabassSusVB", 0, 38, 2), (STRINGS, LONG, "CelloEnsSusVib", 39, 53, 2),
    (STRINGS, LONG, "ViolaEnsSusVib", 54, 63, 2), (STRINGS, LONG, "ViolinEnsSusVib", 64, 127, 2),
    (STRINGS, SHORT, "ContrabassSpic", 0, 38, 1), (STRINGS, SHORT, "CelloEnsSpic", 39, 53, 1),
    (STRINGS, SHORT, "ViolaEnsSpic", 54, 63, 1), (STRINGS, SHORT, "ViolinEnsSpic", 64, 127, 1),
    (PIZZ, SHORT, "ContrabassPizz", 0, 38, 1), (PIZZ, SHORT, "CelloEnsPizz", 39, 53, 1),
    (PIZZ, SHORT, "ViolaEnsPizz", 54, 63, 1), (PIZZ, SHORT, "ViolinEnsPizz", 64, 127, 1),
    (CELLO, LONG, "ContrabassSusVB", 0, 35, 1), (CELLO, LONG, "CelloEnsSusVib", 36, 60, 1),
    (CELLO, SHORT, "ContrabassSpic", 0, 35, 1), (CELLO, SHORT, "CelloEnsSpic", 36, 60, 1),
    (BASS, LONG, "ContrabassSusVB", 0, 52, 1), (BASS, SHORT, "ContrabassSpic", 0, 52, 1),
    (VIOLIN, LONG, "SViolinVib", 58, 80, 1), (VIOLIN, SHORT, "SViolinSpic", 58, 80, 1),
    (HORN, LONG, "TubaSus", 0, 35, 1), (HORN, LONG, "FHornSus", 36, 127, 1),
    (HORN, SHORT, "TubaStac", 0, 35, 1), (HORN, SHORT, "FHornStac", 36, 127, 1),
    (TROMBONE, LONG, "TromboneSus", 0, 66, 1), (TROMBONE, LONG, "TrumpetSusVib", 67, 127, 1),
    (TROMBONE, SHORT, "TromboneStac", 0, 66, 1), (TROMBONE, SHORT, "TrumpetStac", 67, 127, 1),
    (TRUMPET, LONG, "TrumpetSusVib", 0, 127, 1), (TRUMPET, SHORT, "TrumpetStac", 0, 127, 1),
    (OBOE, LONG, "OboeSusVib", 0, 72, 1), (OBOE, SHORT, "OboeStac", 0, 72, 1),
    (CLARINET, LONG, "ClarinetSus", 0, 80, 1), (CLARINET, SHORT, "ClarinetStac", 0, 80, 1),
    (HARP, SHORT, "Harp", 0, 127, 1), (TIMPANI, SHORT, "Timpani", 0, 127, 1),
]
P = "VSCO 1 Percussion/"
DRUM_FILES = {  # GM note: loudness layers of takes
    40: [[f"Percussion/Snare2-HitNS_v{v}_rr{r}_Sum.wav" for r in (1, 2)] for v in (3, 6)],
    49: [[f"Percussion/cymbal-crash1_{v}_rr{r}.wav" for r in (1, 2)] for v in ("mp", "ff")],
    51: [[f"Percussion/susCymb1-hit_{v}_rr{r}.wav" for r in (1, 2)] for v in ("mp", "f")],
    69: [["SHAKER"]],
}
TIMPANI_OFF = {42: -0.2, 46: 0.2, 49: 0.5, 52: 0.5, 54: 0.3}  # measured; the drums were not quite in tune
SECONDS = {HARP: 4.5, TIMPANI: 3.0, PIZZ: 1.6, DRUMS: 4.0}


def read_wav(path):
    with wave.open(path) as w:
        n, width, raw = w.getnchannels(), w.getsampwidth(), w.readframes(w.getnframes())
        rate = w.getframerate()
    if width == 2:
        x = np.frombuffer(raw, "<i2").astype(np.float64) / 32768
    else:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
        x = (((b[:, 0] << 8) | (b[:, 1] << 16) | (b[:, 2] << 24)) >> 8) / 8388608.0
    return x.reshape(-1, n), rate


def resample(x, rate):
    n = len(x)
    m = int(n * RATE / rate)
    s = np.fft.rfft(x, axis=0)
    k = m // 2 + 1
    s = s[:k] if k <= len(s) else np.pad(s, ((0, k - len(s)), (0, 0)))
    f = np.arange(k) * RATE / m
    s *= np.clip((15800 - f) / 800, 0, 1)[:, None]
    return np.fft.irfft(s, m, axis=0) * (m / n)


def loudness(x):
    """Level as heard, roughly: bass counts less."""
    m = x.mean(1) if x.ndim > 1 else x
    s = np.abs(np.fft.rfft(m)) ** 2
    f = np.fft.rfftfreq(len(m), 1 / RATE)
    w = f ** 2 / (f ** 2 + 110.0 ** 2)
    return np.sqrt(2 * (s * w).sum()) / len(m)


def pitch(x, expected, kind):
    """MIDI pitch near the one the mapping says, and how sure (0..1)."""
    m = x.mean(1)
    on = np.argmax(np.abs(m) > np.abs(m).max() * 0.2)
    m = m[on + int(0.25 * RATE):on + int(1.25 * RATE)] if kind == LONG else m[on + int(0.02 * RATE):on + int(0.4 * RATE)]
    n = 1 << 18
    s = np.abs(np.fft.rfft(m * np.hanning(len(m)), n))
    c = np.arange(expected - 1.0, expected + 1.0, 0.01)
    score = np.zeros(len(c))
    for h in range(1, 9):
        f = 440 * 2 ** ((c - 69) / 12) * h
        if f[-1] > 12000:
            break
        score += np.log(1e-9 + s[np.clip(np.round(f * n / RATE).astype(int), 0, len(s) - 1)] / s.max() + 1e-4)
    i = score.argmax()
    return c[i], score[i] - np.median(score)


def loop(x):
    """Cross-fades the end of a held note into an earlier place. Returns the note and its loop."""
    n = len(x)
    end = min(n - int(0.35 * RATE), int(5.2 * RATE))
    fade = int(0.45 * RATE)
    m = x.mean(1)
    tail = m[end - fade:end]
    best, at = -2, 0
    coarse = range(int(0.9 * RATE), end - fade - int(1.6 * RATE), 7)
    for start in coarse:  # the place whose wave lies most like the end
        head = m[start - fade:start]
        if start - fade < 0:
            continue
        c = (head[::3] * tail[::3]).sum() / np.sqrt((head[::3] ** 2).sum() * (tail[::3] ** 2).sum() + 1e-12)
        if c > best:
            best, at = c, start
    if not at:
        return x[:n], 0, 0, 0
    t = np.linspace(0, 1, fade)[:, None]
    a, b = (1 - t, t) if best > 0.7 else (np.cos(t * np.pi / 2), np.sin(t * np.pi / 2))
    y = x[:end].copy()
    y[end - fade:end] = x[end - fade:end] * a + x[at - fade:at] * b
    return y, at, end, best


def cut(x, inst, kind):
    peak = np.abs(x).max()
    on = np.argmax(np.abs(x).max(1) > peak * (0.04 if kind == LONG else 0.06))
    x = x[max(0, on - int(0.004 * RATE)):]
    f = int(0.002 * RATE)
    x[:f] *= np.linspace(0, 1, f)[:, None]
    if kind == LONG:
        return loop(x)
    n = min(len(x), int(SECONDS.get(inst, 1.0) * RATE))
    x = x[:n].copy()
    f = n // 3
    x[-f:] *= np.cos(np.linspace(0, np.pi / 2, f))[:, None] ** 2
    return x, 0, 0, 0


STEPS = np.array([7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143,
    157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707,
    1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899,
    15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767])
TURN = np.array([-1, -1, -1, -1, 2, 4, 6, 8])


def adpcm(tracks):
    """IMA ADPCM of many tracks at once. Returns (first step index, bytes) of each."""
    count, longest = len(tracks), max(map(len, tracks))
    x = np.zeros((longest, count), np.int32)
    for i, t in enumerate(tracks):
        x[:len(t), i] = np.clip(np.round(t * 32767), -32768, 32767)
    rise = np.abs(np.diff(x[:200], axis=0)).max(0)
    index = np.clip(np.searchsorted(STEPS, rise), 0, 88)
    first, value = index.copy(), np.zeros(count, np.int32)
    out = np.zeros((longest + longest % 2, count), np.uint8)
    for i in range(longest):
        step = STEPS[index]
        d = x[i] - value
        sign = d < 0
        code = np.minimum((np.abs(d) * 4) // step, 7)
        delta = (step >> 3) + np.where(code & 4, step, 0) + np.where(code & 2, step >> 1, 0) + np.where(code & 1, step >> 2, 0)
        value = np.clip(value + np.where(sign, -delta, delta), -32768, 32767)
        index = np.clip(index + TURN[code], 0, 88)
        out[i] = code | (sign << 3)
    return [(int(first[i]), (out[0:(len(t) + 1) // 2 * 2:2, i] | out[1:(len(t) + 1) // 2 * 2:2, i] << 4).tobytes()) for i, t in enumerate(tracks)]


def regions(root, name):
    text = open(os.path.join(root, name + ".sfz"), encoding="latin1").read()
    folder = re.search(r"default_path=([^\r\n]*)", text).group(1).strip().replace("\\", "/")
    for part in text.split("<region>")[1:]:
        d = dict(re.findall(r"(\w+)=(\S+)", part))
        f = re.search(r"sample=(.*?)(?=\s+\w+=|[\r\n]|$)", part).group(1).strip()
        yield folder + f, int(d.get("pitch_keycenter", d.get("key", 60))), int(d.get("lovel", 0))


def main(root, target):
    zones, cache = [], {}

    def add(inst, kind, layer, take, path, center, channels):
        if path not in cache:
            x, rate = read_wav(os.path.join(root, path))
            cache[path] = resample(x, rate)
        x = cache[path]
        tone, sure = (float(center), 0) if inst in (DRUMS, TIMPANI) else pitch(x, center, kind)
        if inst == TIMPANI:
            tone += TIMPANI_OFF[center]
        if sure < 4 and inst != TIMPANI or abs(tone - center) > (0.6 if kind == LONG else 0.3):
            tone = float(center)
        y, a, b, like = cut(x, inst, kind)
        if y.shape[1] > channels:
            y = y.mean(1, keepdims=True)
        elif y.shape[1] < channels:
            channels = y.shape[1]
        part = y[int(0.3 * RATE):int(2.5 * RATE)] if kind == LONG else max((y[i:i + 2400] for i in range(0, min(len(y) - 2400, 9600), 800)), key=loudness, default=y)
        level = loudness(part)
        peak = np.abs(y).max()
        zones.append(dict(inst=inst, kind=kind, layer=layer, take=take, tone=tone, gain=0.1 * peak / 0.95 / level, loop=(a, b), same=(path, kind, inst if inst in SECONDS else -1, channels), audio=y / peak * 0.95, like=like))
        return tone - center

    for inst, kind, name, low, high, channels in PLAN:
        by_tone, off = {}, []
        for path, center, soft in regions(root, name):
            if low <= center <= high:
                by_tone.setdefault(center, {}).setdefault(soft, []).append(path)
        for center, layers in sorted(by_tone.items()):
            order = sorted(layers)
            chosen = [order[-1]] if len(order) == 1 else [order[(len(order) - 1) // 2], order[-1]]
            for n, soft in enumerate(chosen):
                takes = list(dict.fromkeys(layers[soft]))[:2 if kind == SHORT and inst != HARP else 1]
                for t, path in enumerate(takes):
                    off.append(add(inst, kind, n + 2 - len(chosen), t, path, center, channels))
        mine = [z for z in zones if z["inst"] == inst and z["kind"] == kind]
        print(f"{name:16s} {len(off):3d} zones, tones {sorted(by_tone)}, retuned by {min(off):+.2f}..{max(off):+.2f}, worst loop match {min(z['like'] for z in mine):.2f}")
    for note, layers in DRUM_FILES.items():
        for n, takes in enumerate(layers):
            if takes == ["SHAKER"]:
                folder = P + "varWood/Camo's Shaker"
                takes = [f"{folder}/{f}" for f in sorted(os.listdir(os.path.join(root, folder)))][:2]
            for t, path in enumerate(takes):
                add(DRUMS, SHORT, n + 2 - len(layers), t, path, note, 1)

    single = {z["same"]: z for z in zones}  # one recording may serve several instruments
    tracks = [z["audio"][:, c] for z in single.values() for c in range(z["audio"].shape[1])]
    coded = iter(adpcm(tracks))
    head, body, stored = b"", b"", {}
    for same, z in single.items():
        mine = [next(coded) for _ in range(z["audio"].shape[1])]
        stored[same] = (len(body), mine)
        body += b"".join(m[1] for m in mine)
    for z in zones:
        n, channels = z["audio"].shape
        at, mine = stored[z["same"]]
        head += struct.pack("<8B2f4I", z["inst"], z["kind"], z["layer"], z["take"], channels, mine[0][0], mine[-1][0], 0, z["tone"], z["gain"], n, *z["loop"], at)
    os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
    with open(target, "wb") as f:
        f.write(b"ORC1" + struct.pack("<2I", RATE, len(zones)) + head + body)
    print(len(zones), "zones,", round(os.path.getsize(target) / 1e6, 1), "MB")


if __name__ == "__main__":
    main(*sys.argv[1:3])
