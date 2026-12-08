# UnknownOS system sounds, "Terminal" style: crisp square-ish blips, like keys of an old terminal.
# Every sound is synthesized here from scratch (no samples, no recordings), so the project owns all of it.
# Regenerate the .ogg files in this folder with:  python3 generate.py   (needs ffmpeg with libvorbis)
import math, os, random, subprocess, wave, array

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))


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


# ---------------- Terminal ----------------
def A():
    sq = lambda m, d, v=1.0: tone(hz(m), d, "square", curve=6, vol=v)
    s = {}
    s["notification"] = seq([(0, sq(81, 0.07)), (0.09, sq(88, 0.12))])
    s["lock"] = sq(69, 0.05, 0.8)
    s["unlock"] = seq([(0, sq(76, 0.04)), (0.05, sq(83, 0.05))])
    s["charging"] = seq([(i * 0.07, sq(72 + 4 * i, 0.08)) for i in range(4)])
    s["low_battery"] = seq([(i * 0.12, sq(79 - 5 * i, 0.1)) for i in range(3)])
    bar = [(0, 76), (0.15, 83), (0.3, 81), (0.45, 88), (0.75, 76), (0.9, 83), (1.05, 86), (1.2, 84)]
    phrase = seq([(t, sq(m, 0.12)) for t, m in bar])
    s["ringtone"] = mix(*[at(phrase, k * 2.0) for k in range(4)])          # 8 s, loops cleanly
    alarm = seq([(i * 0.1, sq(88 if i % 2 == 0 else 84, 0.08)) for i in range(6)])
    s["alarm"] = mix(*[at(alarm, k * 1.0) for k in range(6)])               # 6 s
    return s



PEAK = {"ringtone": -1, "alarm": -1, "notification": -2, "charging": -6, "low_battery": -4,
        "lock": -10, "unlock": -10}
LOOP = {"ringtone": 8.0, "alarm": 6.0}
# sound -> (file in this folder, title shown in the sound pickers)
FILES = {
    "ringtone":     ("ringtones/UnknownTerminal.ogg",   "Unknown Terminal"),
    "notification": ("notifications/UnknownBlip.ogg",   "Unknown Blip"),
    "alarm":        ("alarms/UnknownWake.ogg",          "Unknown Wake"),
    "lock":         ("ui/UnknownLock.ogg",              "Unknown Lock"),
    "unlock":       ("ui/UnknownUnlock.ogg",            "Unknown Unlock"),
    "charging":     ("ui/UnknownCharging.ogg",          "Unknown Charging"),
    "low_battery":  ("ui/UnknownLowBattery.ogg",        "Unknown Low Battery"),
}

sounds = A()
for key, (rel, title) in FILES.items():
    x = sounds[key]
    if key in LOOP:
        x = fit(x, LOOP[key])
    write(normalize(x, PEAK[key]), os.path.join(HERE, rel), title, loop=key in LOOP)
    print(rel)
