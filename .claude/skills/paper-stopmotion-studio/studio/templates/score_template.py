"""TEMPLATE — copy to epNN/score.py. All sound is synthesized (lib/sound.py): no third-party audio, nothing to license.
Cues are placed by (shot, drawing) so they stay locked to picture; footsteps come from the registered gaits (rule 10)."""
import os as _os
ROOT = _os.environ.get('STUDIO_ROOT') or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys, os, json, importlib
sys.path.insert(0, ROOT)
import numpy as np
from lib.sound import *
from lib.puppet import gait_contacts
from lib import direction

EPN = os.path.basename(os.path.dirname(os.path.abspath(__file__)))
E = importlib.import_module(EPN + '.episode')
N = int((E.TOTAL_T + 0.5) * SR)
sfx, mus, amb = (np.zeros((N, 2), np.float32) for _ in range(3))
CUES = []


def T(shot, n):
    return E.START_T[shot] + n / E.D


def S_(shot, n, x, gain=1.0, pan=0.0, label=None, buf=None):
    put(sfx if buf is None else buf, T(shot, n), x, gain, pan)
    if label:
        CUES.append((round(T(shot, n), 2), shot, n, label))


# footsteps from the actual gait contacts (registered by walking() while the shots are evaluated)
for s in E.SHOTS:
    if s[2] is not None:
        direction.CUR_SHOT[0] = s[0]
        for n in range(s[1]):
            s[2](n)
for (shot, n0, n1, x0, x1, mode) in sorted(direction.GAITS, key=str):
    for n in gait_contacts(n0, n1, x0, x1, mode):
        S_(shot, n, tap(700, 0.25 if mode == 'walk' else 0.35, 0.05), pan=0.1)

# ---- sound design per shot (replace) ----
S_('sh02', 28, rustle(0.3, 0.3, 1500, 6000), pan=0.1, label='the gull lands')
put(mus, T('sh02', 30), music_box(76, 0.5, 2.6), 1, 0.15)

mix = sfx + 0.7 * mus + 0.5 * amb
mix /= max(1e-6, np.abs(mix).max() / 0.89)
os.makedirs(f'{ROOT}/out/{EPN}', exist_ok=True)
write_wav(f'{ROOT}/out/{EPN}/{EPN}_soundtrack.wav', mix)
json.dump(CUES, open(f'{ROOT}/out/{EPN}/{EPN}_cues.json', 'w'), indent=0)
print('soundtrack', round(N / SR, 1), 's,', len(CUES), 'cues')
