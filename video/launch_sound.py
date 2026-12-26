"""Makes public/launch.wav: the launch film's music and effects, synthesised here from src/launch.json. Run: python launch_sound.py

120 beats a minute: a beat is 0.5 s, a bar is 2 s. F major, and D minor for the doubts.
"""
import json
import os
import subprocess
import wave

import numpy as np

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
Q = json.load(open(os.path.join(HERE, "src", "launch.json")))
N, BEAT = int(Q["seconds"] * SR), Q["beat"]
rng = np.random.default_rng(11)


def bus():
    return np.zeros((N + 5 * SR, 2))


chords, low, drums, fx, wet = bus(), bus(), bus(), bus(), bus()


def put(target, sound, at, gain=1.0, pan=0.0, send=0.0):
    """pan -1 left to 1 right; send is how much also goes to the reverb."""
    if at < 0:
        sound, at = sound[int(-at * SR):], 0
    i = int(at * SR)
    if sound.ndim == 1:
        a = (pan + 1) * np.pi / 4
        sound = sound[:, None] * np.array([np.cos(a), np.sin(a)]) * 1.414
    n = min(len(sound), len(target) - i)
    target[i:i + n] += sound[:n] * gain
    if send:
        wet[i:i + n] += sound[:n] * gain * send


def time(seconds):
    return np.arange(int(seconds * SR)) / SR


def hz(note):
    return 440 * 2 ** ((note - 69) / 12)


def fade(t, seconds, a=0.004, b=0.03):
    return np.clip(t / a, 0, 1) * np.clip((seconds - t) / b, 0, 1)


def band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    shape = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    return np.fft.irfft(np.fft.rfft(x, axis=0) * (shape if x.ndim == 1 else shape[:, None]), len(x), axis=0)


def noise(seconds):
    return rng.standard_normal(int(seconds * SR))


# ---- instruments
def saw(note, seconds, cut, voices=5, spread=0.007, top=48):
    """Detuned saws in stereo, summed harmonic by harmonic; `cut` is the filter's frequency over time."""
    t, out = time(seconds), np.zeros((int(seconds * SR), 2))
    cut = np.broadcast_to(cut, t.shape)
    for v in range(voices):
        d = (v / (voices - 1) * 2 - 1) if voices > 1 else 0
        f, phase, a = hz(note) * (1 + spread * d), rng.uniform(0, 6.28), (0.75 * d + 1) * np.pi / 4
        x = np.zeros(len(t))
        for k in range(1, top + 1):
            if k * f > 15000:
                break
            x += np.sin(2 * np.pi * f * k * t + phase * k) / k / (1 + (k * f / cut) ** 4)
        out += x[:, None] * np.array([np.cos(a), np.sin(a)])
    return out / np.sqrt(voices)


def stab(notes, seconds=0.42, bright=5200):
    t = time(seconds)
    cut = 500 + bright * np.exp(-t / 0.10)
    return sum(saw(n, seconds, cut, top=36) for n in notes) * (np.exp(-t / 0.24) * fade(t, seconds))[:, None]


def pad(notes, seconds, cut0, cut1, attack=0.5, release=0.6):
    t = time(seconds)
    cut = cut0 * (cut1 / cut0) ** (t / seconds)
    return sum(saw(n, seconds, cut, top=24, spread=0.005) for n in notes) * (np.clip(t / attack, 0, 1) * np.clip((seconds - t) / release, 0, 1))[:, None]


def pluck(note, seconds=0.5, bright=1.0):
    t, f = time(seconds), hz(note)
    return sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (6 + 7 * k / bright)) / k ** 1.1 for k in range(1, 9)) * fade(t, seconds, 0.002)


def keys(note, seconds=2.6):
    t, f = time(seconds), hz(note)
    x = np.sin(2 * np.pi * f * t + 0.9 * np.exp(-t / 0.4) * np.sin(2 * np.pi * f * t)) + 0.3 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.5)
    return (x + np.sin(2 * np.pi * f * 14 * t) * np.exp(-t / 0.04) * 0.04) * np.exp(-t / 1.1) * fade(t, seconds, 0.005, 0.2)


def bass(note, seconds):
    t, f = time(seconds), hz(note)
    x = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.25) + 0.3 * np.sin(6 * np.pi * f * t) * np.exp(-t / 0.12) + 0.16 * np.sin(10 * np.pi * f * t) * np.exp(-t / 0.07)
    return np.tanh(1.5 * x) * fade(t, seconds, 0.006, 0.05)


def kick(length=0.4):
    t = time(length)
    return np.tanh(1.7 * np.sin(2 * np.pi * (49 * t + 6.5 * (1 - np.exp(-t / 0.028))))) * np.exp(-t / 0.13) * fade(t, length, 0.0008) + band(noise(length), 1800, 9000) * np.exp(-t / 0.003) * 0.22


def clap():
    t, x = time(0.32), band(noise(0.32), 900, 7500)
    return x * (sum(np.exp(-np.clip(t - d, 0, 1) / 0.006) * (t >= d) for d in (0, 0.011, 0.023)) * 0.5 + np.exp(-np.clip(t - 0.03, 0, 1) / 0.075) * (t >= 0.03) * 0.75)


def hat(length=0.03):
    t = time(0.25)
    return band(noise(0.25), 7000, 15000) * np.exp(-t / length) * fade(t, 0.25, 0.001)


# ---- effects
def whoosh(seconds, lo, hi, peak=0.6):
    """Noise whose band moves from lo to hi; loudest at `peak` of its length."""
    t = time(seconds) / seconds
    raw, out, size = noise(seconds + 0.1), np.zeros(int(seconds * SR) + 4096), 2048
    win = np.hanning(size)
    for i in range(0, int(seconds * SR), size // 2):
        c = lo * (hi / lo) ** (i / (seconds * SR))
        chunk = raw[i:i + size]
        out[i:i + len(chunk)] += band(chunk * win[:len(chunk)], c * 0.55, c * 1.6)
    return out[:len(t)] * np.where(t < peak, (t / peak) ** 2.2, np.clip((1 - t) / (1 - peak), 0, 1) ** 1.6)


def riser(seconds, note=50):
    t = time(seconds)
    k = t / seconds
    f = hz(note) * 2 ** (1.6 * k ** 1.5)
    tone = sum(np.sin(2 * np.pi * np.cumsum(f * m) / SR) / m for m in (1, 2.01, 3, 4.02)) * 0.16
    return (whoosh(seconds, 350, 7000, 0.985) + tone * k ** 2.4) * np.clip((seconds - t) / 0.012, 0, 1)


def boom(seconds=2.2, f=41):
    """A sub drop with a cracking front: for the big arrivals."""
    t = time(seconds)
    return np.tanh(1.5 * np.sin(2 * np.pi * (f * t + 9 * (1 - np.exp(-t / 0.05))))) * np.exp(-t / (seconds / 4)) * fade(t, seconds, 0.001, 0.3) + band(noise(seconds), 250, 5000) * np.exp(-t / 0.05) * 0.5 + band(noise(seconds), 5000, 14000) * np.exp(-t / 0.5) * 0.10


def click():
    t = time(0.16)
    one = band(noise(0.16), 1500, 8000)
    return one * np.exp(-t / 0.003) + 0.5 * np.roll(one * np.exp(-t / 0.0025), int(0.085 * SR)) + 0.35 * np.sin(2 * np.pi * 260 * t) * np.exp(-t / 0.012)


def pop(note):
    """A small round pop, for a word that lands."""
    t = time(0.12)
    return np.sin(2 * np.pi * (hz(note) * t - 1.1 * np.exp(-t / 0.012))) * np.exp(-t / 0.026) * fade(t, 0.12, 0.001) + band(noise(0.12), 2500, 9000) * np.exp(-t / 0.003) * 0.12


def bell(note, seconds=2.6):
    t, f = time(seconds), hz(note)
    return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) for r, a, d in ((1, 1, 0.9), (2.01, 0.5, 0.5), (3.02, 0.22, 0.3), (5.4, 0.12, 0.10))) * fade(t, seconds, 0.002, 0.2)


def tick(note):
    t = time(0.4)
    return np.sin(2 * np.pi * hz(note) * t) * np.exp(-t / 0.08) * fade(t, 0.4, 0.001) + 0.5 * np.sin(2 * np.pi * hz(note) * 2.76 * t) * np.exp(-t / 0.02) + band(noise(0.4), 2500, 10000) * np.exp(-t / 0.004) * 0.4


# ---- the score, in MIDI notes
F, G, A, C, D = (41, [57, 60, 64, 67]), (43, [59, 62, 67, 69]), (45, [60, 64, 67, 72]), (36, [55, 60, 64, 67]), (38, [57, 62, 65, 69])
LOOP = [F, G, A, C]
kicks = []


def beat_at(at, gain=0.62):
    put(drums, kick(), at, gain)
    kicks.append(at)


def groove(start, end, seq, level=1.0, claps=True, chord=True, arp=True, line=True, hats=True):
    """Four on the floor from start to end, one chord a bar."""
    for i in range(int(round((end - start) / BEAT))):
        at, (root, notes) = start + i * BEAT, seq[(i // 4) % len(seq)]
        beat_at(at, 0.60 * level)
        if claps and i % 2:
            put(drums, clap(), at, 0.30 * level, send=0.16)
        if hats:
            for j in range(4):
                put(drums, hat(0.07 if j == 2 else 0.022), at + j * BEAT / 4, (0.17 if j == 2 else 0.075) * level, pan=0.25 * (-1) ** j)
        if line:
            for j, up in ((1, 0), (2, 0), (3, 12 if i % 4 == 3 else 0)):
                put(low, bass(root + up, BEAT / 4 * 0.95), at + j * BEAT / 4, 0.17 * level)
        if chord:  # a pushed pattern over two beats: on the one, and just before the two
            for j in ((0, 3) if i % 2 == 0 else (2,)):
                put(chords, stab(notes), at + j * BEAT / 4, (0.085 if j == 0 else 0.065) * level, send=0.22)
        if arp:
            for j in range(4):
                n = notes[[0, 2, 1, 3, 2, 3, 1, 2][(i * 4 + j) % 8]] + 12
                put(chords, pluck(n), at + j * BEAT / 4, 0.055 * level, pan=0.5 * (-1) ** j, send=0.35)


# 0-6 s, busy: dry and tight, then three hits with holes between them
for i in range(8):
    at = i * BEAT
    beat_at(at, 0.6)
    if i % 2:
        put(drums, clap(), at, 0.24, send=0.1)
    for j in range(4):
        n = [57, 64, 60, 67][j] if i < 4 else [60, 67, 64, 72][j]
        put(chords, pluck(n, 0.25), at + j * BEAT / 4, 0.13, pan=0.35 * (-1) ** j, send=0.08)
        put(drums, hat(0.018), at + j * BEAT / 4, 0.09 if i < 4 else 0.12, pan=-0.2)
    root = 41 if i < 4 else 45
    for j in ((0, 3) if i % 2 == 0 else (2,)):
        put(low, bass(root, BEAT / 4), at + j * BEAT / 4, 0.20)
        if i >= 4:
            put(chords, stab([60, 64, 69, 72], 0.3), at + j * BEAT / 4, 0.055, send=0.1)
for at, notes, root in zip(Q["cuts"], ([57, 60, 65, 69], [59, 62, 65, 71], [62, 65, 69, 74]), (41, 43, 38)):
    beat_at(at, 0.78)
    put(drums, clap(), at, 0.34, send=0.2)
    put(chords, stab(notes, 0.34, 8000), at, 0.17, send=0.15)
    put(low, bass(root, 0.32), at, 0.3)
put(fx, riser(0.5, 55), 5.5, 0.16)

# 6-10 s, the doubts: a heartbeat under a drone that opens
put(chords, pad([50, 57, 62], 4.05, 260, 2600, 0.15, 0.03), Q["check"], 0.075, send=0.3)
put(low, bass(26, 3.95) * np.linspace(1, 0.7, int(3.95 * SR)), Q["check"], 0.17)
for i in range(8):
    beat_at(Q["check"] + i * BEAT, 0.5 + 0.03 * i)
    if i % 2 == 0:
        put(drums, kick(0.25), Q["check"] + i * BEAT + 0.16, 0.25)
for i in range(32):  # sixteenths that climb through the last two seconds
    k = i / 31
    put(drums, clap() * np.exp(-time(0.32) / 0.05), 8 + i * BEAT / 8, 0.03 + 0.17 * k ** 2, pan=0.3 * (-1) ** i, send=0.1)
    put(chords, pluck([62, 65, 69, 74][i % 4] + (12 if i > 15 else 0), 0.2), 8 + i * BEAT / 8, 0.03 + 0.05 * k, pan=0.5 * (-1) ** i, send=0.2)
put(fx, riser(2.4, 50), Q["calm"] - 2.4, 0.34, send=0.15)

# 10-12 s, calmer: only keys and air
for k, n in enumerate((41, 53, 57, 60, 64, 67)):
    put(chords, keys(n), Q["calm"] + 0.012 * k, 0.12 if k else 0.18, pan=(k - 3) * 0.14, send=0.6)
for k, n in enumerate((72, 76, 79, 84)):
    put(chords, keys(n, 1.6), Q["calm"] + 0.5 + 0.25 * k, 0.05, pan=0.3 * (-1) ** k, send=0.7)
put(chords, pad([53, 57, 60, 64], 2.0, 500, 3800, 0.6, 0.02), Q["calm"], 0.05, send=0.4)
put(fx, riser(1.25, 53), Q["burst"] - 1.25, 0.36, send=0.2)

# 12-20 s, the wheel and the name
groove(12, 15, [F, G], claps=True)
for i in range(16):  # the last beat before the disc rolls up
    k = i / 15
    put(drums, clap() * np.exp(-time(0.32) / 0.04), 15 + i / 16, 0.05 + 0.18 * k ** 2, send=0.1)
put(chords, stab(A[1], 0.9, 7000), 15, 0.09, send=0.3)
put(fx, riser(1.0, 57), 15, 0.34, send=0.1)
beat_at(16, 0.7)
put(chords, pad([53, 57, 60, 64, 67], 2.0, 2600, 700, 0.01, 0.4), 16, 0.075, send=0.5)
put(low, bass(29, 1.4), 16, 0.2)
groove(17.5, 20, [C, C], level=0.95)

# 20-24 s, one small icon: the band steps back
for i in range(8):
    at, (root, notes) = 20 + i * BEAT, (F if i < 4 else G)
    if at < Q["press"]:
        beat_at(at, 0.5)
        for j in (0, 3) if i % 2 == 0 else (2,):
            put(low, bass(root, BEAT / 4), at + j * BEAT / 4, 0.17)
        for j in range(4):
            put(drums, hat(0.02), at + j * BEAT / 4, 0.08, pan=0.25)
            put(chords, pluck(notes[(i + j) % 4] + 12, 0.4), at + j * BEAT / 4, 0.055, pan=0.45 * (-1) ** j, send=0.35)
put(chords, pad(F[1], 1.9, 500, 1800, 0.2, 0.2), 20, 0.035, send=0.3)
put(chords, pad(G[1], 1.5, 900, 3800, 0.2, 0.05), 22, 0.04, send=0.3)
put(fx, riser(0.5, 60), Q["popup"] - 0.5, 0.26)

# 24-32 s, the popup: everything plays
groove(24, 31.5, LOOP)
put(chords, stab(C[1], 0.45), 31.5, 0.08, send=0.4)
beat_at(31.5, 0.5)

# 32-34.5 s, it needs you: hold the breath, then red
put(chords, pad([57, 62, 65], 1.0, 500, 2400, 0.05, 0.02), 32, 0.06, send=0.3)
for i in range(2):
    beat_at(32 + i * BEAT, 0.42)
put(chords, stab([50, 57, 62, 65, 69], 0.7, 7000), Q["red"], 0.15, send=0.35)
put(low, bass(26, 1.4) * np.exp(-time(1.4) / 0.6), Q["red"], 0.3)
beat_at(Q["red"], 0.75)
put(chords, pad([58, 62, 65, 69], 1.0, 600, 4200, 0.3, 0.02), 33.5, 0.05, send=0.3)
put(fx, riser(0.9, 57), Q["phone"] - 0.9, 0.28)

# 34.5-40 s, the phone, then three lines on three hits
groove(34.5, 38, [F, A])
for at, notes, root in zip(Q["three"], ([57, 60, 65, 69], [59, 62, 67, 71], [60, 64, 69, 72, 76]), (41, 43, 45)):
    beat_at(at, 0.78)
    put(drums, clap(), at, 0.34, send=0.3)
    put(chords, stab(notes, 0.4 if at < 39 else 1.0, 8000), at, 0.16, send=0.25)
    put(low, bass(root, 0.42 if at < 39 else 0.95), at, 0.26)
put(fx, riser(0.95, 57), Q["wall"] - 0.95, 0.30)

# 40-47 s, the wall and the logo
groove(40, 42, [F], level=1.05)
put(fx, riser(1.0, 60), Q["logo"] - 1.0, 0.30)
beat_at(Q["logo"], 0.8)
for k, n in enumerate((29, 41, 53, 57, 60, 64, 67, 72)):
    put(chords, keys(n, 4.4), Q["logo"] + 0.01 * k, 0.12, pan=(k - 4) * 0.12, send=0.55)
put(chords, pad([53, 57, 60, 64, 67], 4.4, 3600, 420, 0.01, 2.2), Q["logo"], 0.075, send=0.5)
put(low, bass(29, 3.6) * np.exp(-time(3.6) / 1.2), Q["logo"], 0.24)
for i in range(12):
    put(chords, pluck([72, 76, 79, 84, 81, 79][i % 6], 0.7), Q["logo"] + 0.25 + i * BEAT / 2, 0.055 * 0.86 ** i, pan=0.5 * (-1) ** i, send=0.7)

# ---- effects on the film's own cues
def words(at, count, step, notes, gain=0.16):
    for i in range(count):
        put(fx, pop(notes[i % len(notes)]), at + step * i + 0.03, gain, pan=(i - count / 2) * 0.16, send=0.08)


words(0.0, 2, 0.07, (72, 77), 0.22)
for i in range(13):  # the letters that scramble
    put(fx, click()[:1500], 0.32 + 0.046 * i, 0.10, pan=0.4)
put(fx, whoosh(0.4, 1800, 400, 0.5), Q["six"] - 0.24, 0.34)
words(Q["six"] + 0.04, 5, 0.06, (65, 69, 72, 74, 77), 0.18)
for i in range(6):
    put(fx, tick(77 + [0, 2, 4, 7, 9, 12][i]), Q["six"] + 0.3 + 0.0625 * i, 0.09, pan=(-1) ** i * 0.3, send=0.15)
for at in Q["cuts"] + Q["three"]:
    put(fx, boom(0.7), at, 0.34, send=0.15)
put(fx, boom(2.4, 36), Q["check"], 0.55, send=0.35)
for i, (d, pan) in enumerate(((0.45, -0.8), (0.75, 0.7), (1.0, -0.6), (1.2, 0.8), (1.45, -0.5), (1.65, 0.6), (1.9, -0.8), (2.1, 0.8))):
    put(fx, whoosh(0.5, 500, 1900, 0.62), Q["fly"] + d - 0.2, 0.20, pan=pan, send=0.1)
put(fx, boom(1.8, 44), Q["calm"], 0.40, send=0.5)
put(fx, boom(2.4, 41), Q["burst"], 0.60, send=0.35)
for i in range(9):  # the cards pass by, then race
    put(fx, whoosh(0.34, 700, 1500, 0.5), 12.35 + 0.31 * i, 0.10, pan=0.5 * (-1) ** i)
put(fx, whoosh(1.1, 300, 3800, 0.9), Q["spokes"] - 0.05, 0.42, send=0.15)
put(fx, boom(2.6, 38), Q["disc"], 0.62, send=0.45)
put(fx, whoosh(0.55, 2400, 600, 0.75), Q["glass"] - 0.42, 0.24, pan=0.6, send=0.3)
for k, n in enumerate((84, 88, 91)):
    put(fx, bell(n), Q["glass"] + 0.02 + 0.06 * k, 0.075, pan=0.25, send=0.7)
put(fx, whoosh(0.6, 600, 3000, 0.4), Q["name"] + 0.05, 0.16, send=0.3)
put(fx, whoosh(0.55, 400, 2600, 0.72), Q["wipe"] - 0.4, 0.44, pan=0.2, send=0.1)
words(Q["wipe"] + 0.1, 3, 0.075, (65, 69, 72), 0.18)
put(fx, whoosh(0.7, 350, 1500, 0.5), Q["pan"], 0.42, pan=-0.2)
for at, n in zip(Q["counts"], (74, 79, 83)):
    put(fx, tick(n), at, 0.34, send=0.25)
put(fx, click(), Q["press"], 1.1)
put(fx, boom(0.8, 52), Q["press"] + 0.01, 0.26, send=0.3)
put(fx, bell(84, 1.6), Q["press"] + 0.03, 0.07, send=0.6)
put(fx, whoosh(0.75, 350, 2400, 0.35), Q["popup"] - 0.03, 0.46, pan=0.25, send=0.15)
put(fx, boom(1.6, 41), Q["popup"], 0.42, send=0.2)
for i, at in enumerate(Q["land"]):
    put(fx, boom(0.4, 70), at + 0.02, 0.15, pan=0.3)
    put(fx, tick((69, 72, 77)[i]), at + 0.02, 0.13, pan=0.3, send=0.2)
words(Q["popup"] + 0.2, 2, 0.12, (65, 72), 0.16)
put(fx, whoosh(0.65, 500, 1700, 0.45), Q["steps"] - 0.1, 0.36, pan=0.3)
words(Q["steps"] + 0.1, 2, 0.12, (65, 74), 0.16)
for at, n in zip(Q["ticks"], (79, 83, 86, 88, 91)):
    put(fx, tick(n), at, 0.36, pan=0.3, send=0.35)
put(fx, whoosh(0.7, 1800, 450, 0.4), Q["usage"] - 0.2, 0.40)
words(Q["usage"] + 0.12, 5, 0.075, (65, 67, 69, 72, 77), 0.15)
for at, base in zip(Q["bars"], (72, 76)):
    for i in range(9):
        put(fx, pluck(base + [0, 2, 4, 5, 7, 9, 12, 14, 16][i], 0.2), at + 0.045 * i * (1 + 0.06 * i), 0.075, pan=-0.35 if base == 72 else 0.35, send=0.2)
put(fx, whoosh(0.4, 500, 2000, 0.6), Q["needs"] - 0.25, 0.3)
words(Q["needs"] + 0.06, 4, 0.075, (62, 65, 69, 74), 0.18)
for k, n in enumerate((81, 77, 81)):
    put(fx, bell(n, 1.4), Q["red"] + 0.13 * k, 0.20, pan=0.15, send=0.35)
put(fx, whoosh(0.5, 300, 1800, 0.7), Q["red"] + 0.05, 0.5)
put(fx, boom(1.4, 41), Q["red"] + 0.36, 0.40, send=0.3)
put(fx, whoosh(0.75, 300, 1800, 0.45), Q["phone"] - 0.02, 0.46, pan=0.3, send=0.1)
put(fx, boom(1.4, 44), Q["phone"], 0.36, send=0.2)
words(Q["phone"] + 0.3, 4, 0.1, (65, 69, 72, 77), 0.16)
put(fx, whoosh(0.7, 700, 1300, 0.5), Q["phone"] + 1.35, 0.17, pan=0.35)
put(fx, tick(84), Q["phone"] + 2.5, 0.34, pan=0.35, send=0.3)
put(fx, whoosh(1.6, 2800, 380, 0.12), Q["wall"] - 0.05, 0.46, send=0.15)
put(fx, boom(1.8, 41), Q["wall"], 0.46, send=0.25)
put(fx, whoosh(0.5, 400, 2400, 0.75), Q["flood"], 0.40)
put(fx, boom(3.2, 36), Q["logo"], 0.60, send=0.5)
for k, n in enumerate((84, 88, 91, 96)):
    put(fx, bell(n, 3), Q["logo"] + 0.3 + 0.07 * k, 0.06, pan=0.2, send=0.8)

# ---- reverb: two seconds of dying noise
tail = np.stack([band(noise(2.4), 280, 7000) * np.exp(-time(2.4) / 0.5) for _ in range(2)], axis=1)
tail /= np.sqrt((tail ** 2).sum(axis=0))
size = 1 << int(np.ceil(np.log2(len(wet) + len(tail))))
room = np.stack([np.fft.irfft(np.fft.rfft(wet[:, c], size) * np.fft.rfft(tail[:, c], size), size)[:len(wet)] for c in range(2)], axis=1)

# Chords, bass and room breathe with the kick: the pump of the genre.
duck = np.ones(len(chords))
for at in kicks:
    i, t = int(at * SR), time(0.34)
    duck[i:i + len(t)] = np.minimum(duck[i:i + len(t)], 1 - 0.72 * np.clip(1 - t / 0.30, 0, 1) ** 1.3)
music = (1.55 * chords + 0.45 * room) * duck[:, None] + low * (0.25 + 0.75 * duck[:, None])
mix = (music + drums + fx)[:N]


def balance(x):
    p = np.abs(np.fft.rfft(x.mean(axis=1))) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return [round(float(10 * np.log10(p[(f >= a) & (f < b)].sum() / p.sum())), 1) for a, b in ((20, 120), (120, 400), (400, 1500), (1500, 4000), (4000, 11000))]


f = np.fft.rfftfreq(N, 1 / SR)
shape = 1 / (1 + (30 / np.maximum(f, 1)) ** 4) * 10 ** ((-3.5 * np.exp(-(np.log2(np.maximum(f, 1) / 62) / 0.9) ** 2) + 2.0 / (1 + (1500 / np.maximum(f, 1)) ** 2)) / 20)
mix = np.stack([np.fft.irfft(np.fft.rfft(mix[:, c]) * shape, N) for c in range(2)], axis=1)
mix[-int(1.4 * SR):] *= np.linspace(1, 0, int(1.4 * SR))[:, None] ** 1.5
mix = np.tanh(mix / np.percentile(np.abs(mix), 99.95) * 1.15) * 0.85
print("balance dB (low, low-mid, mid, high-mid, high):", balance(mix))
half = [balance(mix[int(a * SR):int(b * SR)]) for a, b in ((0, 6), (6, 12), (12, 20), (20, 24), (24, 32), (34.5, 38), (42.5, 47))]
print("by part:", *half, sep="\n  ")
rms = lambda a, b: round(float(20 * np.log10(np.sqrt((mix[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-9)), 1)
print("level by second:", [rms(s, s + 1) for s in range(int(Q["seconds"]))])

raw = os.path.join(HERE, "public", "launch-raw.wav")
with wave.open(raw, "wb") as w:
    w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())

# Loudness: measure, then one steady gain to -14 LUFS with a limiter on the peaks.
seen = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
m = json.loads(seen[seen.rindex("{"):seen.rindex("}") + 1])
print({k: m[k] for k in ("input_i", "input_tp", "input_lra")})
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={-14 - float(m['input_i'])}dB,alimiter=limit=0.7:attack=2:release=70:level=false", "-ar", str(SR), os.path.join(HERE, "public", "launch.wav")], check=True)
os.remove(raw)
