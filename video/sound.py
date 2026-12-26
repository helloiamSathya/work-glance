"""Makes public/mix.wav: music and sound effects, synthesised here from src/cues.json. Run: python sound.py

96 beats a minute, so one bar is 2.5 s and the 35 s film is 14 bars.
"""
import json
import os
import subprocess
import wave

import numpy as np

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.path.join(HERE, "src", "cues.json")))
N = int(T["seconds"] * SR)
BAR, BEAT = T["bar"], T["bar"] / 4
rng = np.random.default_rng(7)


def bus():
    return np.zeros((N + 4 * SR, 2))


music, drums, fx, wet = bus(), bus(), bus(), bus()


def put(target, sound, at, gain=1.0, pan=0.0, send=0.0):
    """pan -1 left to 1 right; send is how much also goes to the reverb."""
    i = int(at * SR)
    n = min(len(sound), len(target) - i)
    angle = (pan + 1) * np.pi / 4
    stereo = sound[:n, None] * np.array([np.cos(angle), np.sin(angle)]) * gain * 1.414
    target[i:i + n] += stereo
    if send:
        wet[i:i + n] += stereo * send


def time(seconds):
    return np.arange(int(seconds * SR)) / SR


def hz(note):
    return 440 * 2 ** ((note - 69) / 12)


def env(t, attack, decay):
    return np.minimum(1, t / attack) * np.exp(-np.maximum(0, t - attack) / decay)


def band(x, low, high):
    """Soft-edged band-pass in the frequency domain."""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    shape = 1 / (1 + (low / np.maximum(f, 1)) ** 4) / (1 + (f / high) ** 4)
    return np.fft.irfft(np.fft.rfft(x) * shape, len(x))


def noise(seconds):
    return rng.standard_normal(int(seconds * SR))


# ---- instruments
def keys(note, seconds=2.4, bright=1.0):
    """Electric piano: a sine bent by another, brightest at the strike."""
    t, f = time(seconds), hz(note)
    tine = np.sin(2 * np.pi * f * 14 * t) * np.exp(-t / 0.05) * 0.05 * bright
    body = np.sin(2 * np.pi * f * t + 1.1 * bright * np.exp(-t / 0.35) * np.sin(2 * np.pi * f * t))
    return (body + 0.25 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.4) + tine) * env(t, 0.004, 0.9) * np.minimum(1, (seconds - t) / 0.1)


def pluck(note, seconds=0.9):
    t, f = time(seconds), hz(note)
    return sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (5 + 5 * k)) / k ** 1.3 for k in (1, 2, 3, 4)) * np.minimum(1, t / 0.002)


def bass(note, seconds):
    t, f = time(seconds), hz(note)
    x = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)
    return np.tanh(1.3 * x) * np.minimum(1, t / 0.008) * np.minimum(1, (seconds - t) / 0.06) * np.exp(-t / 1.4)


def pad(note, seconds, side):
    t, f = time(seconds), hz(note)
    x = sum(np.sin(2 * np.pi * f * (1 + side * d) * k * t + k * side) / k ** 2 for d in (0.0025, -0.0018) for k in range(1, 6))
    return x * np.minimum(1, t / 0.7) * np.minimum(1, (seconds - t) / 0.7)


def kick():
    t = time(0.35)
    return np.sin(2 * np.pi * (48 * t + 5.2 * (1 - np.exp(-t / 0.03)))) * np.exp(-t / 0.11) + band(noise(0.35), 1500, 6000) * np.exp(-t / 0.004) * 0.15


def shaker(length=0.05):
    t = time(0.16)
    return band(noise(0.16), 6000, 13000) * env(t, 0.012, length)


def rim():
    t = time(0.12)
    return (np.sin(2 * np.pi * 820 * t) + 0.6 * np.sin(2 * np.pi * 1730 * t)) * np.exp(-t / 0.014) + band(noise(0.12), 2000, 8000) * np.exp(-t / 0.02) * 0.4


# ---- effects
def click():
    """A mouse button: down, then up."""
    t = time(0.14)
    one = band(noise(0.14), 1800, 7500)
    return one * np.exp(-t / 0.0035) + 0.55 * np.roll(one * np.exp(-t / 0.003), int(0.075 * SR)) + 0.3 * np.sin(2 * np.pi * 340 * t) * np.exp(-t / 0.008)


def ping(note):
    t = time(0.5)
    return (np.sin(2 * np.pi * hz(note) * t) + 0.5 * np.sin(2 * np.pi * hz(note + 6) * t)) * env(t, 0.003, 0.08)


def bell(note, seconds=2.5):
    t, f = time(seconds), hz(note)
    return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) for r, a, d in ((1, 1, 0.9), (2.01, 0.5, 0.5), (3.02, 0.25, 0.3), (5.4, 0.12, 0.12))) * np.minimum(1, t / 0.003)


def tick(note):
    """A small wooden tick with a clear pitch, for a finished step."""
    t = time(0.5)
    return (np.sin(2 * np.pi * hz(note) * t) * np.exp(-t / 0.09) + 0.5 * np.sin(2 * np.pi * hz(note) * 2.76 * t) * np.exp(-t / 0.02) + band(noise(0.5), 2500, 9000) * np.exp(-t / 0.004) * 0.35) * np.minimum(1, t / 0.001)


def whoosh(seconds, low, high, peak=0.6):
    """Noise whose band climbs from low to high; loudest at `peak` of its length."""
    t = time(seconds) / seconds
    raw, out, size = noise(seconds), np.zeros(int(seconds * SR)), 2048
    window = np.hanning(size)
    for i in range(0, len(raw) - size, size // 2):
        c = low * (high / low) ** (i / len(raw))
        out[i:i + size] += band(raw[i:i + size] * window, c * 0.6, c * 1.5)
    return out * np.where(t < peak, (t / peak) ** 2, ((1 - t) / (1 - peak)) ** 1.5)


def thud():
    t = time(0.5)
    return np.sin(2 * np.pi * (62 * t + 3 * (1 - np.exp(-t / 0.04)))) * np.exp(-t / 0.13) + band(noise(0.5), 200, 1400) * np.exp(-t / 0.02) * 0.25


def pour(seconds):
    t = time(seconds)
    drops = np.zeros(len(t))
    for at in np.arange(0.05, seconds - 0.1, 0.028):
        i, d = int((at + rng.uniform(0, 0.02)) * SR), time(0.05)
        f = rng.uniform(500, 1300) + 250 * at
        drops[i:i + len(d)] += np.sin(2 * np.pi * (f * d + 2500 * d * d)) * np.exp(-d / 0.012) * rng.uniform(0.2, 1)
    return (band(noise(seconds), 900, 4200) * 0.35 + drops * 0.7) * np.minimum(1, t / 0.15) * np.minimum(1, (seconds - t) / 0.15)


# ---- the score. MIDI notes; D major.
CHORDS = {
    "D": (38, [57, 61, 64, 66]), "Bm": (35, [57, 61, 62, 66]), "G": (31, [57, 59, 62, 66]), "A": (33, [57, 59, 62, 64]), "Em": (40, [55, 59, 62, 66]),
}
# bar -> chord, for the bars that have harmony
SCORE = {3: "D", 4: "Bm", 5: "G", 6: "A", 7: "D", 8: "Bm", 9: "G", 10: "D", 11: "A", 12: "G", 13: "D"}
ARP = [0, 2, 1, 3, 2, 1, 3, 2]

# Bars 1-2, the hunt: a dry clock, a low drone, and close notes that never settle.
drone = pad(38, 5.0, 1) + 0.7 * pad(39, 5.0, -1)
drone = band(drone, 90, 700) * np.linspace(0.4, 1, len(drone))
drone[-int(0.02 * SR):] *= np.linspace(1, 0, int(0.02 * SR))
put(music, drone, 0, 0.075)
for i in range(16):
    at = i * BEAT / 2
    put(drums, rim(), at, 0.14 + 0.06 * (i % 2 == 0), pan=0.3 if i % 2 else -0.3, send=0.1)
    put(music, pluck([50, 51, 57, 51, 50, 56, 51, 57][i % 8], 0.3), at, 0.12 + 0.006 * i, pan=0.2 * (-1) ** i, send=0.12)
    if i >= 8:
        put(music, pluck([62, 63][i % 2], 0.25), at + BEAT / 4, 0.07 + 0.006 * (i - 8), send=0.12)

# Bar 3, the glance: silence, then one warm chord.
for k, note in enumerate((50, 57, 62, 66, 69)):
    put(music, keys(note, 2.6, 0.5), T["glass"] + 0.012 * k, 0.085, pan=(k - 2) * 0.15, send=0.5)

for bar, name in SCORE.items():
    start, (root, notes) = bar * BAR, CHORDS[name]
    thin, last = bar in (8, 12), bar == 13
    # pad under everything
    for note in notes:
        for side in (-1, 1):
            put(music, band(pad(note, BAR + (2.4 if last else 0.7), side), 150, 1500), start - (0 if bar == 3 else 0.35), 0.018, pan=0.7 * side, send=0.3)
    # electric piano: on the one, and a push before the three
    for k, note in enumerate(notes):
        put(music, keys(note, 3.2 if last else 2.2, 0.8), start + 0.008 * k, 0.075, pan=(k - 1.5) * 0.2, send=0.3)
        if not thin and not last:
            put(music, keys(note, 1.0, 1.0), start + 1.5 * BEAT + 0.006 * k, 0.045, pan=(k - 1.5) * 0.2, send=0.25)
    # bass
    if last:
        put(music, bass(root, 2.4), start, 0.12)
    elif thin:
        put(music, bass(root, BAR), start, 0.075)
    else:
        for at, note, length in ((0, root, 1.3), (1.5, root, 0.45), (2, root + 12, 0.7), (3, root + 7, 0.7)):
            put(music, bass(note, length * BEAT), start + at * BEAT, 0.10)
    # picked notes run over the popup, the usage bars and into the logo
    if bar in (4, 5, 6, 7, 9, 10, 11):
        for i in range(8):
            put(music, pluck(notes[ARP[i]] + 12), start + i * BEAT / 2, 0.10 if i % 2 else 0.12, pan=0.45 * (-1) ** i, send=0.35)
    # drums
    if not thin and not last:
        for at in (0, 2) if bar == 3 else (0, 1.75, 2):
            put(drums, kick(), start + at * BEAT, 0.34)
        for i in range(8):
            put(drums, shaker(0.05 if i % 2 else 0.025), start + i * BEAT / 2, 0.15 if i % 2 else 0.10, pan=0.35)
        if bar != 3:
            for at in (1, 3):
                put(drums, rim(), start + at * BEAT, 0.26, pan=-0.2, send=0.3)
put(drums, kick(), 13 * BAR, 0.4)

# ---- effects, on the film's own cues
for i, at in enumerate([0.02] + T["pops"]):
    put(fx, ping(76 + (i * 5) % 7), at, 0.10, pan=(-0.4, 0.4, 0.5, -0.2, 0.3)[i], send=0.15)
for i, at in enumerate(T["clicks"]):
    put(fx, click(), at, 0.85, pan=(0.5, -0.1, 0.4, 0.15, 0.15, 0.15)[i])
put(fx, whoosh(0.8, 2200, 300, 0.35), T["collapse"] - 0.05, 0.5, send=0.2)
put(fx, thud(), T["collapse"] + 0.72, 0.22, send=0.2)
put(fx, whoosh(0.75, 500, 2600), T["glass"] - 0.45, 0.16, pan=0.4, send=0.4)
for k, note in enumerate((86, 90, 93)):
    put(fx, bell(note), T["glass"] + 0.03 + 0.07 * k, 0.045, pan=0.2, send=0.7)
put(fx, whoosh(0.6, 1800, 350), T["drop"] + 0.03, 0.28)
put(fx, thud(), T["land"], 0.5, send=0.15)
for note, at in zip((74, 78, 81), T["counts"]):
    put(fx, tick(note), at, 0.30, send=0.25)
put(fx, click(), T["open"], 1.0)
put(fx, whoosh(0.85, 280, 2400, 0.7), T["open"] + 0.02, 0.36, send=0.25)
for note, at in zip((81, 83, 86, 88, 90), T["ticks"]):
    put(fx, tick(note), at, 0.30, pan=0.25, send=0.35)
put(fx, whoosh(1.1, 500, 1100, 0.5), T["scroll"], 0.13, pan=0.3)
put(fx, whoosh(0.9, 1600, 320, 0.45), T["kitchen"], 0.26, send=0.2)
put(fx, pour(T["pour"][1] - T["pour"][0] + 0.15), T["pour"][0], 0.24, pan=-0.45, send=0.1)
for k, note in enumerate((78, 85)):
    put(fx, bell(note, 2.0), T["red"] + 0.16 * k, 0.15, pan=0.2, send=0.4)
put(fx, whoosh(0.85, 350, 2600, 0.75), T["dive"], 0.30, send=0.2)
for at, note in zip(T["bars"], (74, 78)):
    for i in range(9):
        put(fx, pluck(note + [0, 2, 4, 7, 9, 12, 14, 16, 19][i], 0.2), at + 0.055 * i * (1 + 0.05 * i), 0.035, pan=-0.3 if note == 74 else 0.3, send=0.2)
put(fx, whoosh(0.8, 2000, 400, 0.4), T["fold"], 0.24, send=0.2)
put(fx, whoosh(0.8, 500, 1500, 0.7), T["logo"] - 0.75, 0.14, pan=-0.4, send=0.3)
put(fx, thud(), T["logo"], 0.32, send=0.2)
for k, note in enumerate((86, 90, 93)):
    put(fx, bell(note), T["logo"] + 0.02 + 0.07 * k, 0.05, pan=0.15, send=0.7)
put(fx, bell(98, 2.5), T["tagline"] + 0.1, 0.02, send=0.8)

# ---- reverb: two seconds of dying noise
tail = np.stack([band(noise(2.2), 250, 6500) * np.exp(-time(2.2) / 0.45) for _ in range(2)], axis=1)
tail /= np.sqrt((tail ** 2).sum(axis=0))
size = 1 << int(np.ceil(np.log2(len(wet) + len(tail))))
room = np.stack([np.fft.irfft(np.fft.rfft(wet[:, c], size) * np.fft.rfft(tail[:, c], size), size)[:len(wet)] for c in range(2)], axis=1)

# The music leans back a little on each kick, and nothing but the room's tail survives the freeze.
duck = np.ones(len(music))
for bar in SCORE:
    if bar in (8, 12):
        continue
    for at in (0,) if bar == 13 else (0, 2):
        i, t = int((bar * BAR + at * BEAT) * SR), time(0.3)
        duck[i:i + len(t)] *= 1 - 0.3 * np.exp(-t / 0.09)
mix = (music * duck[:, None] + drums + fx + 0.55 * room)[:N]
i, n = int(T["freeze"] * SR), int(0.03 * SR)
gate = np.ones(N)
gate[i:i + n] = np.linspace(1, 0.12, n)
j = int((T["collapse"] - 0.05) * SR)
gate[i + n:j] = 0.12
mix *= gate[:, None]
# A gentle tilt: less rumble, more presence, so it also carries on a phone.
f = np.fft.rfftfreq(N, 1 / SR)
tilt = (1 / (1 + (38 / np.maximum(f, 1)) ** 4)) * (1 + 0.5 / (1 + (1800 / np.maximum(f, 1)) ** 2))
mix = np.stack([np.fft.irfft(np.fft.rfft(mix[:, c]) * tilt, N) for c in range(2)], axis=1)
mix[-int(0.9 * SR):] *= np.linspace(1, 0, int(0.9 * SR))[:, None] ** 1.5
mix = np.tanh(mix / np.abs(mix).max() * 1.5) / np.tanh(1.5) * 0.9

def heard(at, low=1000, high=8000, d=0.12):
    """How far an effect stands above the music around it, in dB, in the band small speakers carry."""
    i, n = int(at * SR), int(d * SR)
    power = lambda x: (band(x[i:i + n].mean(axis=1), low, high) ** 2).mean() + 1e-12
    return round(10 * np.log10(power(fx) / power(music + drums)))


print("effects over music, dB:", {k: [heard(at) for at in (T[k] if isinstance(T[k], list) else [T[k]])] for k in ("clicks", "land", "counts", "open", "ticks", "red", "logo")})
raw = os.path.join(HERE, "public", "raw.wav")
with wave.open(raw, "wb") as f:
    f.setnchannels(2), f.setsampwidth(2), f.setframerate(SR)
    f.writeframes((mix * 32767).astype("<i2").tobytes())

# Loudness: measure, then one steady gain to -14 LUFS with a limiter on the peaks.
goal = "loudnorm=I=-14:TP=-1.5:LRA=11"
seen = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", goal + ":print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
m = json.loads(seen[seen.rindex("{"):seen.rindex("}") + 1])
print({k: m[k] for k in ("input_i", "input_tp", "input_lra")})
gain = -14 - float(m["input_i"])
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain}dB,alimiter=limit=0.66:attack=1:release=60:level=false", "-ar", str(SR), os.path.join(HERE, "public", "mix.wav")], check=True)
os.remove(raw)
