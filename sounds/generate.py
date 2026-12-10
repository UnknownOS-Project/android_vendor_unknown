# UnknownOS system sounds: "Terminal" style blips (notification, alarm, lock, battery) and
# "Terminal + EDM" ringtones (edm/). Every sound is synthesized from scratch (no samples, no
# recordings), so the project owns all of it. Shared helpers are in synth.py.
# Regenerate the .ogg files in this folder with:  python3 generate.py   (needs ffmpeg with libvorbis)
import os, random
from synth import *

HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------- Terminal ----------------
def A():
    sq = lambda m, d, v=1.0: tone(hz(m), d, "square", curve=6, vol=v)
    s = {}
    s["notification"] = seq([(0, tone(hz(81), 0.14, "square", curve=5)),     # "Blip long"
                             (0.16, tone(hz(88), 0.4, "square", curve=4))])
    s["lock"] = sq(69, 0.05, 0.8)
    s["unlock"] = seq([(0, sq(76, 0.04)), (0.05, sq(83, 0.05))])
    s["charging"] = seq([(i * 0.07, sq(72 + 4 * i, 0.08)) for i in range(4)])
    s["low_battery"] = seq([(i * 0.12, sq(79 - 5 * i, 0.1)) for i in range(3)])
    alarm = seq([(i * 0.1, sq(88 if i % 2 == 0 else 84, 0.08)) for i in range(6)])
    s["alarm"] = mix(*[at(alarm, k * 1.0) for k in range(6)])               # 6 s
    return s


# ---------------- EDM ----------------
def EDM():
    random.seed(11)      # fixed, so the files are always rebuilt the same
    R = {}
    # 5. Uplink: four-on-the-floor, pumping chords, 16th terminal arpeggio  (A minor: Am F C G)
    prog = [[57, 60, 64], [53, 57, 60], [55, 60, 64], [55, 59, 62]]
    d = buf(); drums(d, kicks=range(16), claps=[1, 3, 5, 7, 9, 11, 13, 15])
    arp = buf()
    for k, ch in enumerate(prog):
        pat = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[1] + 12]
        for j in range(16):
            add(arp, sqn(pat[j % 4] + (12 if j % 8 == 7 else 0), S16 * 0.9, 0.5, 7), k * 4 * BEAT + j * S16)
    R["5-Uplink"] = mixdown(d, chords_pad(prog, 0.5), bass_offbeat([45, 41, 43, 43], 0.55), arp)

    # 6. Overclock: half-time breakbeat, bit-crushed stuttering terminal lead  (D minor: Dm Bb F C)
    prog = [[62, 65, 69], [58, 62, 65], [57, 60, 65], [55, 60, 64]]
    d = buf(); drums(d, kicks=[0, 2.5, 4, 6.5, 8, 10.5, 12, 14.5, 15.25], claps=[2, 6, 10, 14], hats16=True)
    lead = buf()
    riff = [(0, 74), (0.5, 74), (0.75, 77), (1.5, 81), (2, 79), (2.5, 77), (3, 76), (3.5, 74)]
    for k in range(4):
        for t, m in riff:
            reps = 3 if t in (1.5, 3.5) else 1                       # stutter
            for r in range(reps):
                add(lead, sqn(m + (3 if k == 3 and t >= 3 else 0), S16 * 0.8 if reps > 1 else BEAT * 0.45, 0.6, 6),
                    k * 4 * BEAT + t * BEAT + r * S16 / 1.5)
    lead = crush(lead, 5, 3)
    R["6-Overclock"] = mixdown(d, chords_pad(prog, 0.38, 1600, 0.6), bass_offbeat([38, 34, 41, 36], 0.5),
                               [v * 0.8 for v in lead])

    # 7. Rainfall: melodic future-bass feel, plucked chords + falling rain arpeggio  (C major: C G Am F)
    prog = [[60, 64, 67], [59, 62, 67], [57, 60, 64], [57, 60, 65]]
    d = buf(); drums(d, kicks=[0, 3, 4, 7, 8, 11, 12, 15], claps=[2, 6, 10, 14])
    pl = buf()
    for k, ch in enumerate(prog):
        for hit in (0, 1.5, 3):
            for m in ch:
                add(pl, pluck(hz(m + 12), 0.5, 0.35, 0.6, seed=m + int(hit * 3)), k * 4 * BEAT + hit * BEAT)
        for j, m in enumerate([ch[2] + 24, ch[1] + 24, ch[0] + 24, ch[2] + 12]):
            add(pl, pluck(hz(m), 0.4, 0.3, 0.5, seed=j + 40), k * 4 * BEAT + (2 + j * 0.5) * BEAT)
    pl = echo(pl, BEAT * 0.75, 0.3, 2)[:N]
    R["7-Rainfall"] = mixdown(d, chords_pad(prog, 0.4, 1800, 0.85), bass_offbeat([48, 43, 45, 41], 0.45), pl)
    return R


PEAK = {"alarm": -1, "notification": -2, "charging": -6, "low_battery": -4,
        "lock": -10, "unlock": -10}
LOOP = {"alarm": 6.0}
# sound -> (file in this folder, title shown in the sound pickers)
FILES = {
    "notification": ("notifications/UnknownBlip.ogg",   "Unknown Blip"),
    "alarm":        ("alarms/UnknownWake.ogg",          "Unknown Wake"),
    "lock":         ("ui/UnknownLock.ogg",              "Unknown Lock"),
    "unlock":       ("ui/UnknownUnlock.ogg",            "Unknown Unlock"),
    "charging":     ("ui/UnknownCharging.ogg",          "Unknown Charging"),
    "low_battery":  ("ui/UnknownLowBattery.ogg",        "Unknown Low Battery"),
}

# EDM ringtones (8 s loops): Uplink is the default ringtone
EDM_FILES = {
    "5-Uplink":    ("edm/UnknownUplink.ogg",    "Unknown Uplink"),
    "6-Overclock": ("edm/UnknownOverclock.ogg", "Unknown Overclock"),
    "7-Rainfall":  ("edm/UnknownRainfall.ogg",  "Unknown Rainfall"),
}

sounds = A()
for key, (rel, title) in FILES.items():
    x = sounds[key]
    if key in LOOP:
        x = fit(x, LOOP[key])
    write(normalize(x, PEAK[key]), os.path.join(HERE, rel), title, loop=key in LOOP)
    print(rel)

ringtones = EDM()
for key, (rel, title) in EDM_FILES.items():
    write(normalize(ringtones[key], -1), os.path.join(HERE, rel), title, loop=True)
    print(rel)
