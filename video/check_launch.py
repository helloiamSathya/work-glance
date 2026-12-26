"""Finds jumps the cut list does not explain: single odd frames, blank stretches, frozen stretches. Run: python check_launch.py film.mp4"""
import json
import os
import sys

import cv2
import numpy as np

Q = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "src", "launch.json")))
cuts = Q["cuts"] + Q["three"] + [Q[k] for k in ("six", "check", "calm", "burst", "popup", "needs", "red", "phone", "wall")]
v = cv2.VideoCapture(sys.argv[1])
fps, small = v.get(cv2.CAP_PROP_FPS), []
while True:
    ok, f = v.read()
    if not ok:
        break
    small.append(cv2.resize(f, (96, 96), interpolation=cv2.INTER_AREA).astype(np.float32))
x = np.stack(small)
step = np.abs(np.diff(x, axis=0)).mean(axis=(1, 2, 3))
skip = np.abs(x[2:] - x[:-2]).mean(axis=(1, 2, 3))
print(len(x), "frames,", round(len(x) / fps, 2), "s at", fps)
print("single odd frames:", [round((i + 1) / fps, 3) for i in range(len(skip)) if min(step[i], step[i + 1]) > 6 and skip[i] < 0.35 * min(step[i], step[i + 1])])
print("jumps that are not cuts:", [(round((i + 1) / fps, 3), round(float(step[i]))) for i in range(len(step)) if step[i] > 25 and min(abs((i + 1) / fps - c) for c in cuts) > 0.03])
spread = x.reshape(len(x), -1).std(axis=1)


def runs(flags, least):
    out, start = [], None
    for i, on in enumerate(list(flags) + [False]):
        if on and start is None:
            start = i
        if not on and start is not None:
            if (i - start) / fps >= least:
                out.append((round(start / fps, 2), round(i / fps, 2)))
            start = None
    return out


print("blank for over 0.12 s:", runs(spread < 3, 0.12))
print("still for over 0.6 s:", runs(step < 0.05, 0.6))
