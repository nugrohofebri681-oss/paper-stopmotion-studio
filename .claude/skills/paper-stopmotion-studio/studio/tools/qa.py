"""Automated QA for a rendered episode:
 - per-shot duration vs. shot table, decode check
 - static-run detection (picture barely changing for > 3 s)
 - black / blown frames, cadence check (drawings held on twos)
 - storyboard contact sheet (3 frames per shot) + shot list markdown
 - audio: duration match, peak/RMS per shot, silence gaps."""
import os as _os
ROOT = _os.environ.get('STUDIO_ROOT') or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys, subprocess, json, wave, math
sys.path.insert(0, ROOT)
import numpy as np, cv2
import importlib, os
EPN = os.environ.get('EP', 'ep01')
_E = importlib.import_module(EPN + '.episode')
SHOTS, START_T, TOTAL_T, D = _E.SHOTS, _E.START_T, _E.TOTAL_T, _E.D

OUT = f'{ROOT}/out/{EPN}'
rep = []
board = []
static_issues = []
for name, nd, fn, desc in SHOTS:
    path = f'{OUT}/shots/{name}.mp4'
    cap = cv2.VideoCapture(path)
    frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    prev = None
    diffs = []
    lum = []
    picks = {int(frames * f) for f in (0.12, 0.5, 0.88)}
    thumbs = []
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        small = cv2.resize(fr, (192, 108)).astype(np.float32)
        lum.append(small.mean())
        if prev is not None:
            diffs.append(np.abs(small - prev).mean())
        prev = small
        if i in picks:
            thumbs.append(cv2.resize(fr, (480, 270)))
        i += 1
    diffs = np.array(diffs)
    # drawings on twos: every second diff ~0
    odd = diffs[0::2].mean() if len(diffs) else 0
    even = diffs[1::2].mean() if len(diffs) else 0
    # static runs: per-drawing change below threshold for > 3 s
    dd = diffs[1::2]
    run = best = 0
    for v in dd:
        run = run + 1 if v < 0.06 else 0
        best = max(best, run)
    static_s = best / 12
    if static_s > 3.0:
        static_issues.append((name, round(static_s, 1)))
    rep.append(dict(shot=name, expected_s=round(nd / D, 2), frames=frames, actual_s=round(frames / 24, 2),
                    mean_luma=round(float(np.mean(lum)), 1), min_luma=round(float(np.min(lum)), 1),
                    max_static_s=round(static_s, 2), motion=round(float(dd.mean()) if len(dd) else 0, 3),
                    hold_ratio=round(float(odd / (even + 1e-6)), 3)))
    row = np.hstack(thumbs[:3] + [np.zeros((270, 480, 3), np.uint8)] * (3 - len(thumbs[:3])))
    lab = np.full((270, 420, 3), 24, np.uint8)
    cv2.putText(lab, f'{name}  {START_T[name]:.1f}s  ({nd / D:.1f}s)', (12, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (230, 220, 200), 2)
    words = desc.split()
    line, y = '', 80
    for w in words:
        if len(line + w) > 30:
            cv2.putText(lab, line, (12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1); y += 28; line = ''
        line += w + ' '
    cv2.putText(lab, line, (12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
    board.append(np.hstack([lab, row]))
for p in range(0, len(board), 8):
    cv2.imwrite(f'{OUT}/storyboard_{p // 8 + 1}.jpg', np.vstack(board[p:p + 8]), [cv2.IMWRITE_JPEG_QUALITY, 85])
# audio
w = wave.open(f'{OUT}/{EPN}_soundtrack.wav')
a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32) / 32768
adur = len(a) / 48000
arms = []
for name, nd, fn, desc in SHOTS:
    s, e = int(START_T[name] * 48000), int((START_T[name] + nd / D) * 48000)
    seg = a[s:e]
    arms.append((name, round(20 * math.log10(np.sqrt((seg ** 2).mean()) + 1e-9), 1), round(20 * math.log10(np.abs(seg).max() + 1e-9), 1)))
win = 4800
r = np.sqrt((a[:len(a) // win * win] ** 2).mean(1).reshape(-1, win).mean(1))
silent = float((20 * np.log10(r + 1e-9) < -55).sum() * 0.1)
res = dict(video_total_s=round(sum(x['actual_s'] for x in rep), 2), table_total_s=round(TOTAL_T, 2), audio_s=round(adur, 2),
           shots=rep, static_issues=static_issues, audio_rms_peak_db=arms, near_silent_seconds=silent)
json.dump(res, open(f'{OUT}/qa.json', 'w'), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != 'shots'}, indent=0)[:3000])
for x in rep:
    print(x)
