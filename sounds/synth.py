# Sound synthesis helpers shared by generate.py: oscillators, envelopes, simple drums and
# effects. Everything is made from math (no samples, no recordings).
import math, os, random, subprocess, wave, array

SR = 44100


def silence(sec):
    return [0.0] * int(SR * sec)


def env(n, a=0.005, r=0.08, curve=4.0):
    """Attack then exponential-ish release over n samples."""
    na, out = max(1, int(SR * a)), []
    for i in range(n):
        if i < na:
            out.append(i / na)
        else:
            t = (i - na) / max(1, n - na)
            out.append(math.exp(-curve * t) * (1 - t) ** 0.5)
    return out


def tone(freq, sec, kind="sine", a=0.005, curve=4.0, vol=1.0):
    n, e, out = int(SR * sec), None, []
    e = env(n, a=a, curve=curve)
    for i in range(n):
        t = i / SR
        if kind == "sine":
            s = math.sin(2 * math.pi * freq * t)
        elif kind == "square":            # band-limited: odd harmonics up to ~8 kHz
            s, k = 0.0, 1
            while freq * k < 8000:
                s += math.sin(2 * math.pi * freq * k * t) / k
                k += 2
            s *= 0.8
        elif kind == "bell":              # simple FM bell
            s = math.sin(2 * math.pi * freq * t + 2.2 * e[i] * math.sin(2 * math.pi * freq * 3.5 * t))
        out.append(s * e[i] * vol)
    return out


def pluck(freq, sec, vol=1.0, bright=0.5, seed=1):
    """Karplus-Strong string: a glassy drop."""
    rng = random.Random(seed)
    n, p = int(SR * sec), max(2, int(SR / freq))
    buf = [rng.uniform(-1, 1) for _ in range(p)]
    out, idx = [], 0
    for i in range(n):
        s = buf[idx]
        nxt = buf[(idx + 1) % p]
        buf[idx] = (bright * s + (1 - bright) * nxt) * 0.996
        out.append(s * vol)
        idx = (idx + 1) % p
    return out


def mix(*tracks):
    n = max(len(t) for t in tracks)
    return [sum(t[i] for t in tracks if i < len(t)) for i in range(n)]


def at(track, start, length=None):
    """Place track at start seconds inside a silent buffer."""
    pad = [0.0] * int(SR * start)
    out = pad + track
    if length:
        out += [0.0] * max(0, int(SR * length) - len(out))
    return out


def seq(notes):
    """notes: list of (start_sec, samples)."""
    return mix(*[at(s, t) for t, s in notes])


def echo(x, delay=0.18, fb=0.35, taps=3):
    out = x + [0.0] * int(SR * delay * taps)
    d = int(SR * delay)
    for k in range(1, taps + 1):
        g = fb ** k
        for i in range(len(x)):
            out[i + d * k] += x[i] * g
    return out


def fit(x, sec):
    """Exact length, so a looping ringtone or alarm keeps its beat."""
    n = int(SR * sec)
    return (x + [0.0] * n)[:n]


def normalize(x, peak_db):
    m = max(1e-9, max(abs(v) for v in x))
    g = 10 ** (peak_db / 20) / m
    # short fade out so nothing clicks at the end
    f = min(len(x), int(SR * 0.01))
    y = [v * g for v in x]
    for i in range(f):
        y[-1 - i] *= i / f
    return y


def write(x, path, title, loop=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    wav = path[:-4] + ".wav"
    data = array.array("h", [int(max(-1, min(1, v)) * 32767) for v in x])
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "6", "-metadata", "TITLE=" + title]
    if loop:
        cmd += ["-metadata", "ANDROID_LOOP=true"]
    subprocess.run(cmd + [path], check=True)
    os.remove(wav)


def hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


PENTA = [0, 3, 5, 7, 10]        # minor pentatonic steps


def scale(root, i):
    return hz(root + 12 * (i // 5) + PENTA[i % 5])


# ---------------- EDM helpers (8 s loops at 120 BPM: 16 beats = 4 bars) ----------------
L = 8.0; N = int(SR * L)
BEAT = 0.5          # 120 BPM: 16 beats = 4 bars = 8 s, loops cleanly
S16 = BEAT / 4

def buf(): return [0.0] * N
def add(dst, src, start, gain=1.0):
    o = int(SR * start)
    for i, v in enumerate(src):
        j = o + i
        if j >= N: break
        dst[j] += v * gain

def lowpass(x, fc):
    a = 1 - math.exp(-2 * math.pi * fc / SR); y = 0.0; out = []
    for v in x:
        y += a * (v - y); out.append(y)
    return out

def highpass(x, fc):
    lp = lowpass(x, fc); return [v - l for v, l in zip(x, lp)]

def blep(t, dt):
    if t < dt: t /= dt; return t + t - t * t - 1
    if t > 1 - dt: t = (t - 1) / dt; return t * t + t + t + 1
    return 0.0

def saw(f, sec, a=0.01, r=None, curve=2.0, vol=1.0, detune=(0.0,)):
    n = int(SR * sec); out = [0.0] * n
    for d in detune:
        ph = random.random(); dt = f * (1 + d) / SR
        for i in range(n):
            out[i] += (2 * ph - 1 - blep(ph, dt)) / len(detune)
            ph += dt
            if ph >= 1: ph -= 1
    e = env(n, a=a, curve=curve)
    return [v * g * vol for v, g in zip(out, e)]

def kick(vol=1.0):
    n = int(SR * 0.35); out = []; ph = 0.0
    for i in range(n):
        t = i / SR; f = 48 + 120 * math.exp(-t * 28)
        ph += 2 * math.pi * f / SR
        s = math.sin(ph) * math.exp(-t * 9)
        s += 0.6 * math.sin(2 * ph) * math.exp(-t * 14)    # harmonic, so phone speakers hear it
        out.append(s * vol)
    rng = random.Random(7)
    for i in range(int(SR * 0.004)): out[i] += rng.uniform(-1, 1) * 0.5 * vol   # click
    return out

def noise(sec, seed):
    rng = random.Random(seed); return [rng.uniform(-1, 1) for _ in range(int(SR * sec))]

def hat(vol=0.3, sec=0.05, seed=1):
    x = highpass(noise(sec, seed), 7000); e = env(len(x), a=0.001, curve=7)
    return [v * g * vol for v, g in zip(x, e)]

def clap(vol=0.6, seed=2):
    x = lowpass(highpass(noise(0.22, seed), 900), 5000); out = []
    for i, v in enumerate(x):
        t = i / SR
        g = max(math.exp(-((t - k * 0.011) * 60)) if t >= k * 0.011 else 0 for k in range(3))
        out.append(v * g * math.exp(-t * 14) * vol)
    return out

def sqn(m, d, v=1.0, c=6): return tone(hz(m), d, "square", curve=c, vol=v)

def crush(x, bits=5, hold=3):
    q = 2 ** (bits - 1); out = []; last = 0.0
    for i, v in enumerate(x):
        if i % hold == 0: last = round(v * q) / q
        out.append(last)
    return out

def sidechain(x, depth=0.75, beat=BEAT, rel=0.16):
    out = []
    for i, v in enumerate(x):
        t = (i / SR) % beat
        out.append(v * (1 - depth * math.exp(-t / rel)))
    return out

def drums(d, kicks, claps, hats_off=True, hats16=False):
    for b in kicks: add(d, kick(), b * BEAT, 0.9)
    for b in claps: add(d, clap(seed=int(b * 10)), b * BEAT, 0.55)
    for i in range(32 if not hats16 else 64):
        step = BEAT / 2 if not hats16 else S16
        t = i * step
        if hats_off and not hats16 and i % 2 == 0: continue
        add(d, hat(0.22 if i % 2 else 0.14, seed=i), t)

def chords_pad(prog, gain, fc=2200, depth=0.75):
    pad = buf()
    for k, ch in enumerate(prog):
        for m in ch:
            add(pad, saw(hz(m), 4 * BEAT, a=0.02, curve=1.2, vol=0.33,
                         detune=(-0.008, 0.0, 0.009)), k * 4 * BEAT)
    return [v * gain for v in sidechain(lowpass(pad, fc), depth)]

def bass_offbeat(roots, gain):
    b = buf()
    for k, r in enumerate(roots):
        for j in range(4):
            add(b, saw(hz(r), BEAT / 2 * 0.9, a=0.003, curve=5, vol=1.0), (k * 4 + j) * BEAT + BEAT / 2)
    return [v * gain for v in lowpass(b, 700)]

def mixdown(*tracks):
    return [sum(t[i] for t in tracks) for i in range(N)]
