"""Thumbnail: one drawing of the episode + the hanging series tag (red thread to the top edge).
usage: EP=ep02 python3 tools/thumbnail.py sh16:120 [--tag-x 520 --tag-y 860]  -> out/<EP>/thumbnail.jpg
Pick the payoff drawing (the mended thing + the Mender + the gull), never a spoiler-free establishing shot."""
import os as _os
ROOT = _os.environ.get('STUDIO_ROOT') or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys, os, argparse, importlib, cv2
sys.path.insert(0, ROOT)
ap = argparse.ArgumentParser()
ap.add_argument('pick')
ap.add_argument('--tag-x', type=float, default=520)
ap.add_argument('--tag-y', type=float, default=860)
a_ = ap.parse_args()
EPN = os.environ.get('EP', 'ep01')
E = importlib.import_module(EPN + '.episode')
from lib.world import *
shot, n = a_.pick.split(':'); n = int(n)
a = assets()
st, cam, fin, _ = E.state(shot, n)
sc = 1.25 / cam.zoom
wx, wy = cam.cx + (a_.tag_x - W / 2) / cam.zoom, cam.cy + (a_.tag_y - H / 2) / cam.zoom
st['extra'].append(Item(a.series_tag, wx, wy, rot=-4, scale=sc, z=cam.focus, order=100, shadow=8, shk=0.5))
st['extra'].append(L([[wx + 147 * sc, wy - 25 * sc], [wx + 180 * sc, cam.cy - H / 2 / cam.zoom - 20]], 1.6 * sc, THREAD_RED, order=100.5, shadow=6, z=cam.focus))
img = draw(st, cam, n, fin=fin)
os.makedirs(f'{ROOT}/out/{EPN}', exist_ok=True)
cv2.imwrite(f'{ROOT}/out/{EPN}/thumbnail.jpg', img[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
print('wrote', f'{ROOT}/out/{EPN}/thumbnail.jpg')
