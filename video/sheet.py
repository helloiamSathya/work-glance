"""sheet.py video out_prefix start end step cols width -> time-stamped contact sheets, 20 frames each."""
import sys, cv2, numpy as np
src, out, a, b, step, cols, w = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:6]), int(sys.argv[6]), int(sys.argv[7])
cap = cv2.VideoCapture(src); fps = cap.get(5); n = int(cap.get(7))
want = [int(round(t * fps)) for t in np.arange(a, min(b, n / fps), step)]
cells, i, k = [], 0, 0
cap.set(1, want[0]); i = want[0]
while k < len(want):
    ok, f = cap.read()
    if not ok: break
    if i == want[k]:
        h = int(f.shape[0] * w / f.shape[1]); c = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
        cv2.rectangle(c, (0, 0), (62, 20), (0, 0, 0), -1)
        cv2.putText(c, f"{i/fps:.2f}", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 255, 255), 1, cv2.LINE_AA)
        cells.append(c); k += 1
    i += 1
per = cols * 5
for s in range(0, len(cells), per):
    part = cells[s:s + per]; part += [np.zeros_like(cells[0])] * (-len(part) % cols)
    cv2.imwrite(f"{out}-{s//per+1}.jpg", np.vstack([np.hstack(part[r:r + cols]) for r in range(0, len(part), cols)]), [1, 82])
print(len(cells))
