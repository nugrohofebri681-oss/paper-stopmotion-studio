"""Render selected drawings to JPGs and a contact sheet:  python3 tools/frames.py sh03:60 sh09:55 ..."""
import os as _os
ROOT = _os.environ.get('STUDIO_ROOT') or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys, time, cv2, numpy as np
sys.path.insert(0, ROOT)
import importlib, os
EPN = os.environ.get('EP', 'ep01')
_E = importlib.import_module(EPN + '.episode')
globals().update({k: getattr(_E, k) for k in dir(_E) if not k.startswith('__')})
assets()
ims = []
for arg in sys.argv[1:]:
    sh, n = arg.split(':'); n = int(n)
    t = time.time()
    img = frame(sh, n)
    print(sh, n, round(time.time() - t, 2), flush=True)
    cv2.imwrite(f'/tmp/f_{sh}_{n}.jpg', img[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
    im = cv2.resize(img[..., ::-1], (960, 540)); cv2.putText(im, arg, (10, 30), 0, 1, (0, 255, 255), 2); ims.append(im)
while len(ims) % 2: ims.append(np.zeros_like(ims[0]))
rows = [np.hstack(ims[i:i + 2]) for i in range(0, len(ims), 2)]
cv2.imwrite('/tmp/sheet.jpg', np.vstack(rows))
