"""Consecutive-drawing strip around the mender, for eyeballing motion: python3 tools/strip.py sh10 70 76"""
import os as _os
ROOT = _os.environ.get('STUDIO_ROOT') or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys, cv2, numpy as np
sys.path.insert(0, ROOT)
import importlib, os
EPN = os.environ.get('EP', 'ep01')
_E = importlib.import_module(EPN + '.episode')
globals().update({k: getattr(_E, k) for k in dir(_E) if not k.startswith('__')})
from lib.puppet import mender_items
shot, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
tiles = []
for n in range(a, b):
    img = frame(shot, n)[..., ::-1]
    st, cam, _, _ = state(shot, n)
    if st.get('keeper'):
        _, info = mender_items(assets().mender, n, **st['keeper'])
        cx = W / 2 + (info['hip'][0] - cam.cx) * cam.zoom; cy = H / 2 + (info['hip'][1] - cam.cy) * cam.zoom
    else:
        cx, cy = W / 2, H / 2
    r = int(max(110, 70 * cam.zoom))
    x0, y0 = int(np.clip(cx - r, 0, W - 2 * r)), int(np.clip(cy - r * 1.1, 0, H - 2 * r))
    t = cv2.resize(img[y0:y0 + 2 * r, x0:x0 + 2 * r], (300, 300))
    cv2.putText(t, str(n), (8, 24), 0, 0.7, (0, 255, 255), 2)
    tiles.append(t)
rows = [np.hstack(tiles[i:i + 6] + [np.zeros_like(tiles[0])] * (6 - len(tiles[i:i + 6]))) for i in range(0, len(tiles), 6)]
cv2.imwrite(f'/tmp/strip_{shot}_{a}.jpg', np.vstack(rows))
