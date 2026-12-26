"""Measures public/mix.wav scene by scene. Run: python check_sound.py"""
import wave
import numpy as np
f = wave.open('public/mix.wav')
x = np.frombuffer(f.readframes(f.getnframes()), '<i2').reshape(-1, 2) / 32768
db = lambda v: 20 * np.log10(np.sqrt((v ** 2).mean()) + 1e-9)
print('length', len(x) / 48000, 'clipped samples', int((abs(x) >= .999).sum()), 'mono sum loss %.1f dB' % (db(x.mean(axis=1)) - db(x)))
for a, b, n in ((0, 5, 'hunt'), (5.05, 5.22, 'freeze'), (6.25, 7.4, 'glance'), (8.2, 11.8, 'tray'), (12.5, 20, 'popup'), (20, 21.8, 'kitchen'), (21.9, 24.4, 'red'), (25, 30, 'usage'), (31.25, 34, 'logo'), (34.8, 35, 'end')):
    s = x[int(a * 48000):int(b * 48000)]
    F = np.abs(np.fft.rfft(s.mean(axis=1))) ** 2; q = np.fft.rfftfreq(len(s), 1 / 48000)
    parts = [10 * np.log10(F[(q >= lo) & (q < hi)].sum() / F.sum() + 1e-9) for lo, hi in ((20, 120), (120, 500), (500, 2000), (2000, 6000), (6000, 16000))]
    print(f'{n:8} {db(s):6.1f} dB  L-R {db(s[:, 0]) - db(s[:, 1]):+.1f}  low/lowmid/mid/high/air', ' '.join(f'{v:5.0f}' for v in parts))
