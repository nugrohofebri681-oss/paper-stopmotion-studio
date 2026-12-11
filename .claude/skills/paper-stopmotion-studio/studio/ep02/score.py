"""EP02 "The Cracked Sun" sound design + score. All audio is synthesized by lib.sound (original, no third-party material).
Cues are placed by (shot, drawing) so they stay locked to the picture if a shot's length changes."""
import os as _os
ROOT = _os.environ.get('STUDIO_ROOT') or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys, math, json
sys.path.insert(0, ROOT)
import numpy as np
from lib.sound import *
from ep02 import episode as E

DUR = E.TOTAL_T + 0.5
N = int(DUR * SR)
sfx = np.zeros((N, 2), np.float32)
mus = np.zeros((N, 2), np.float32)
amb = np.zeros((N, 2), np.float32)
CUES = []


def T(shot, n):
    return E.START_T[shot] + n / E.D


def S_(shot, n, x, gain=1.0, pan=0.0, label=None, buf=None):
    t = T(shot, n)
    put(sfx if buf is None else buf, t, x, gain, pan)
    if label:
        CUES.append((round(t, 2), shot, n, label))


def MB(t, notes, vel=1.0, step=0.79, pan=0.15):
    for k, m in enumerate(notes):
        if m is None:
            continue
        d = 2.6
        if isinstance(m, tuple):
            m, d = m
        put(mus, t + k * step + R.normal(0, 0.006), music_box(m, vel * (0.85 + 0.3 * R.random()), d), 1, pan)


def PZ(t, notes, step=0.2, vel=0.7, pan=-0.1, dur=0.8):
    for k, m in enumerate(notes):
        if m is not None:
            put(mus, t + k * step, pizz(m, vel, dur), 1, pan)


def PAD(t, ch, d, vel=0.8, att=1.2, rel=1.5):
    put(mus, t, pad(ch, d, vel, att, rel), 1, 0)


def flap(t, count, rate=0.16, vel=0.25, pan=0.0):
    for k in range(count):
        put(sfx, t + k * rate, rustle(0.11, vel, 1500, 7000), 1, pan)


def gull_call(t, vel=0.5, pan=0.0, up=True):
    dur = 0.22
    n = int(dur * SR)
    tt = np.arange(n) / SR
    f = (1500 + 900 * (tt / dur) if up else 2300 - 700 * (tt / dur))
    ph = np.cumsum(f / SR) * 2 * np.pi
    x = np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3.1 * ph)
    x = bp(x.astype(np.float32), 900, 6000) * np.sin(np.pi * tt / dur) ** 0.6
    put(sfx, t, x * 0.06 * vel, 1, pan)


D_, E_, Fs, G_, A_, B_ = 62, 64, 66, 67, 69, 71
THEME = [A_, D_ + 12, Fs + 12, E_ + 12, None, D_ + 12, B_, D_ + 12, G_ + 12, Fs + 12, None, E_ + 12]


MINOR = [A_, D_ + 12, F_ := 65 + 12 - 12, E_ + 12, None, D_ + 12, 70 - 12 + 12, D_ + 12, G_ + 12, 65 + 12, None, E_ + 12]

# ================================================================== ambience: cold wind, paper sea, frost ticks
tt = np.arange(N) / SR
for c in range(2):
    amb[:, c] += lp(R.standard_normal(N).astype(np.float32), 2500) * 0.004 + lp(R.standard_normal(N).astype(np.float32), 180) * 0.012
SEA = {'sh01': 0.15, 'sh02': 0.8, 'sh03': 0.9, 'sh04': 0.4, 'sh05': 0.8, 'sh06': 0.35, 'sh07': 0.7, 'sh08': 1.0, 'sh09': 0.8,
       'sh10': 0.8, 'sh11': 0.8, 'sh12': 0.9, 'sh13': 0.6, 'sh14': 0.7, 'sh15': 0.7, 'sh16': 1.0, 'sh17': 0.5, 'sh18': 0.3, 'sh19': 0.0}
COLDNESS = {'sh01': 0.6, 'sh02': 0.8, 'sh03': 0.6, 'sh04': 1.0, 'sh05': 1.0, 'sh06': 1.0, 'sh07': 1.0, 'sh08': 1.0, 'sh09': 1.0,
            'sh10': 1.0, 'sh11': 1.0, 'sh12': 1.0, 'sh13': 0.9, 'sh14': 0.6, 'sh15': 0.3, 'sh16': 0.15, 'sh17': 0.0, 'sh18': 0.0, 'sh19': 0.0}
lv = np.zeros(N, np.float32)
cv = np.zeros(N, np.float32)
for name, nd, fn, d in E.SHOTS:
    a, b = int(E.START_T[name] * SR), int((E.START_T[name] + nd / E.D) * SR)
    lv[a:b] = SEA[name]
    cv[a:b] = COLDNESS[name]
lv = lp(lp(lv, 3), 3)
cv = lp(lp(cv, 2), 2)
for c, ph in ((0, 0.0), (1, 1.7)):
    swell = 0.55 + 0.45 * np.sin(2 * np.pi * tt / 3.6 + ph) * np.sin(2 * np.pi * tt / 5.1 + ph * 2)
    s = bp(R.standard_normal(N).astype(np.float32), 250, 1600) * 0.020 + bp(R.standard_normal(N).astype(np.float32), 2000, 6000) * 0.006
    amb[:, c] += s * swell * lv
    gust = 0.5 + 0.5 * np.sin(2 * np.pi * tt / 7.3 + ph) * np.sin(2 * np.pi * tt / 2.9 + ph)
    wind = bp(R.standard_normal(N).astype(np.float32), 400, 1400) * 0.022 + bp(R.standard_normal(N).astype(np.float32), 1800, 3200) * 0.006
    amb[:, c] += wind * gust * cv
t0 = 0.5
while t0 < DUR - 1:
    k = int(t0 * SR)
    if cv[min(k, N - 1)] > 0.3:
        put(amb, t0, click(0.12 * float(cv[min(k, N - 1)]), 4000, 11000), 1, R.uniform(-0.7, 0.7))     # frost ticking
    t0 += 0.25 + R.random() * 0.6
t0 = 0.6
while t0 < DUR - 1:
    k = int(t0 * SR)
    put(amb, t0, rustle(0.6 + R.random() * 0.5, 0.3 * float(lv[min(k, N - 1)]), 700, 4000), 1.0, R.uniform(-0.7, 0.3))
    t0 += 1.2 + R.random() * 1.6

# ================================================================== footsteps from the gait solver
from lib.puppet import gait_contacts
for _name, _nd, _fn, _d in E.SHOTS:
    if _fn is not None:
        E.smoothed_poses(_name)
FOOTSTEPS = 0
for (shot, n0, n1, x0, x1, mode) in sorted(E.GAITS):
    cam = E.FN[shot](n0)[1]
    for nn in gait_contacts(n0, n1, x0, x1, mode):
        x = x0 + (x1 - x0) * (nn - n0) / max(1, n1 - n0)
        pan = float(np.clip((x - cam.cx) * cam.zoom / 960, -0.8, 0.8))
        put(sfx, T(shot, nn), tap(560 + R.random() * 160, 0.42, 0.07, 0.9), 1, pan)
        put(sfx, T(shot, nn), crumple(0.08, 0.25, 900), 1, pan)       # frosted grass crunch
        FOOTSTEPS += 1
CUES.append((0.0, 'all', 0, 'footsteps auto-synced to gait contacts (frost crunch)'))

# ================================================================== SH01 hook
PAD(T('sh01', 0), [38, 45], 7.0, 0.7, 2.0, 1.0)
PAD(T('sh01', 0), [86, 93], 7.0, 0.3, 2.5, 1.0)
for n in range(10, 70, 4):
    S_('sh01', n, click(0.35, 3000, 9000), pan=0.1)
    S_('sh01', n, ks(2400 + n * 10, 0.2, 0.98) * 0.03, pan=0.1)
CUES.append((round(T('sh01', 10), 2), 'sh01', 10, 'crack creeps (ice ticks)'))
S_('sh01', 40, ks(1800, 0.5, 0.985) * 0.08, label='crack lurches')
S_('sh01', 40, crumple(0.15, 0.4, 900))

# ================================================================== SH02 title, sleeping world
MB(T('sh02', 2), MINOR, 0.75, 0.82)
for (dt, ch, d) in [(0.0, [50, 57, 62, 65], 2.6), (2.4, [46, 53, 58, 62], 2.4), (4.8, [43, 50, 55, 58], 2.4), (7.2, [45, 52, 57, 61], 2.6)]:
    PAD(T('sh02', 0) + dt, ch, d + 1.2, 0.75)
S_('sh02', 10, rustle(0.5, 0.5, 2000, 8000), pan=-0.55, label='title tag lowered')
S_('sh02', 22, tap(1800, 0.25), pan=-0.55)
S_('sh02', 76, rustle(0.6, 0.45, 2000, 8000), pan=-0.55)

# ================================================================== SH03 the failed dawn
PAD(T('sh03', 0), [50, 57, 62, 66], 5.2, 0.6, 3.0, 1.0)
for k, m in enumerate([62, 66, 69, 74, 78]):
    put(mus, T('sh03', 10 + k * 10), music_box(m, 0.45 + 0.06 * k), 1, -0.2)
S_('sh03', 0, whoosh(4.5, 0.12, 200, 700), pan=-0.3)
c = E.CRACK_N
S_('sh03', c, ks(900, 0.9, 0.99) * 0.16, pan=-0.3, label='the sun CRACKS')
S_('sh03', c, crumple(0.3, 1.0, 1200), pan=-0.3)
S_('sh03', c, thud(0.5), pan=-0.3)
S_('sh03', c + 1, click(1.0, 2000, 9000), pan=-0.3)
PAD(T('sh03', c + 2), [38, 44, 50], 8.0, 0.9, 1.0, 3.0)
put(mus, T('sh03', c + 6), music_box(77, 0.5, 3.0), 1, 0)
put(mus, T('sh03', c + 18), music_box(74, 0.45, 3.0), 1, 0)
put(mus, T('sh03', c + 30), music_box(69, 0.4, 3.5), 1, 0)
S_('sh03', c + 8, whoosh(2.0, 0.25, 900, 250), pan=-0.3, label='the sun sinks back')

# ================================================================== SH04-05 a cold morning
S_('sh04', 8, click(0.5, 1500, 6000), pan=0.3)
S_('sh04', 16, creak(0.6, 0.45, 40, 75, (400, 1600)), pan=0.3, label='door creaks open into the cold')
for n in range(22, 108, 10):
    S_('sh04', n, lp(hp(noise(0.4), 300), 2500) * np.sin(np.linspace(0, np.pi, int(0.4 * SR))) ** 2 * 0.02, pan=0.2)   # breath
for n in range(30, 108, 2):
    if n % 4 == 0:
        S_('sh04', n, tap(2600, 0.04, 0.02), pan=0.2)          # teeth chattering
PZ(T('sh04', 64), [69, None, 70, None], 0.25, 0.5)
put(mus, T('sh04', 80), music_box(62, 0.5, 3.0), 1, 0)
flap(T('sh04', 60), 8, 0.14, 0.25, 0.1)
gull_call(T('sh04', 74), 0.3, 0.1, up=False)
PAD(T('sh05', 0), [50, 53, 57, 62], 7.0, 0.6, 2.0, 2.0)
MB(T('sh05', 30), [A_ + 12, None, 65 + 12, None, (D_ + 12, 3.0)], 0.5, 0.7)

# ================================================================== SH06 folding the paper boat
PZ(T('sh06', 8), [62, None, 66, None, 69, None, 66, None, 64, None, 62, None, 69, None, 74, None], 0.33, 0.45)
for f_ in E.FOLD_AT:
    S_('sh06', f_ - 6, rustle(0.4, 0.45, 1500, 8000), pan=-0.1)
    S_('sh06', f_, crumple(0.18, 0.55, 700), pan=-0.1)
    S_('sh06', f_ + 2, tap(1500, 0.25, 0.04), pan=-0.1)
CUES.append((round(T('sh06', E.FOLD_AT[0]), 2), 'sh06', E.FOLD_AT[0], 'paper folds (x3)'))
for k, m in enumerate([74, 78, 81, 86]):
    put(mus, T('sh06', 104) + k * 0.12, bell(mtof(m), 0.3, 1.2), 1, 0)
S_('sh06', 104, rustle(0.4, 0.3), label='holds the boat up')

# ================================================================== SH07 lowering on the winch
for n in range(E.LOWER0, E.LOWER1):
    if n % 3 == 0:
        S_('sh07', n, click(0.35, 2500, 7000), pan=0.5)
    if n % 9 == 0:
        S_('sh07', n, creak(0.3, 0.2, 40, 50, (700, 2400)), pan=-0.2)
CUES.append((round(T('sh07', E.LOWER0), 2), 'sh07', E.LOWER0, 'boat lowered on the winch'))
for n in range(E.LOWER0 + 4, E.LOWER1, 6):
    S_('sh07', n, crumple(0.2, 0.25, 400), pan=-0.3)       # paper hull brushing the cliff face
S_('sh07', E.LOWER1, lp(noise(0.5), 1200) * env_exp(int(0.5 * SR), 0.12) * 0.1, pan=-0.3, label='boat touches the water')
PAD(T('sh07', 30), [45, 52, 57, 60], 5.0, 0.5, 1.5, 1.5)

# ================================================================== SH08 rowing
for n in range(6, 126):
    ph = n * 0.8
    if math.sin(ph) > 0.85 and math.sin((n - 1) * 0.8) <= 0.85:
        S_('sh08', n, lp(noise(0.35), 1600) * env_exp(int(0.35 * SR), 0.08) * 0.07, pan=-0.1)
        S_('sh08', n, creak(0.15, 0.1, 60, 70, (900, 2500)), pan=-0.1)
CUES.append((round(T('sh08', 6), 2), 'sh08', 6, 'oar strokes'))
PZ(T('sh08', 6), [50, None, 57, None, 62, None, 57, None] * 5, 0.33, 0.35)
MB(T('sh08', 30), [D_ + 12, None, E_ + 12, 65 + 12, None, A_ + 12, None, (G_ + 12, 2.8), None, 65 + 12, E_ + 12, (D_ + 12, 3.0)], 0.5, 0.62)

# ================================================================== SH09-11 three failures
S_('sh09', 2, creak(0.3, 0.2, 40, 55, (800, 2500)), pan=0.2)
S_('sh09', 18, whoosh(0.45, 0.25, 2500, 7000), pan=0.2, label='tape pulled off the roll')
S_('sh09', 18, crumple(0.45, 0.35, 1600), pan=0.2)
S_('sh09', E.TAPE_ON, tap(1200, 0.3, 0.05), pan=0.1, label='tape pressed on')
put(mus, T('sh09', E.TAPE_ON + 8), music_box(78, 0.5), 1, 0)
S_('sh09', E.TAPE_PEEL, crumple(0.5, 0.45, 900), pan=0.1, label='frost curls the tape off')
S_('sh09', E.TAPE_PEEL + 10, whoosh(1.2, 0.15, 1500, 400), pan=0.0)
PZ(T('sh09', E.TAPE_PEEL + 4), [69, 68, 67, 66], 0.22, 0.5)
S_('sh09', E.TAPE_PEEL + 20, click(0.6, 3000, 9000), pan=0.1)
S_('sh09', E.TAPE_PEEL + 20, ks(2000, 0.3, 0.98) * 0.05, pan=0.1, label='crack grows')
S_('sh10', 10, tap(900, 0.25, 0.06), pan=0.1)
for n in range(18, E.GLUE_ON, 5):
    S_('sh10', n, lp(noise(0.15), 900) * env_exp(int(0.15 * SR), 0.05) * 0.06, pan=0.1)          # sticky dabs
CUES.append((round(T('sh10', 18), 2), 'sh10', 18, 'glue dabbed'))
S_('sh10', E.GLUE_FREEZE, click(0.6, 5000, 11000), pan=0.1, label='the glue freezes')
for k in range(6):
    S_('sh10', E.GLUE_FREEZE + k, click(0.3, 6000, 12000), pan=0.1)
put(mus, T('sh10', E.GLUE_FREEZE + 1), bell(mtof(96), 0.35, 1.5), 1, 0)
for n in range(E.GLUE_FREEZE + 34, E.GLUE_FREEZE + 46, 3):
    S_('sh10', n, bell(5200, 0.15, 0.3), pan=0.1)       # tapping the ice
S_('sh10', E.GLUE_FREEZE + 22, ks(1900, 0.3, 0.98) * 0.05, pan=0.1, label='crack grows')
PZ(T('sh10', E.GLUE_FREEZE + 26), [67, 66, 65, 64], 0.24, 0.5)
S_('sh11', 14, rustle(0.3, 0.3), pan=0.2)
S_('sh11', E.MATCH_ON, tap(1600, 0.3, 0.05), pan=0.1, label='matchstick splint placed')
for n in range(E.MATCH_ON + 2, E.MATCH_ON + 20, 4):
    S_('sh11', n, ks(1300, 0.15, 0.98) * 0.03, pan=0.1)
put(mus, T('sh11', E.MATCH_ON + 20), music_box(81, 0.5), 1, 0)
for k in range(5):
    S_('sh11', E.RUN_PAST + k * 4, click(0.5, 2500, 8000), pan=0.1)
    S_('sh11', E.RUN_PAST + k * 4, ks(1700 - k * 120, 0.2, 0.98) * 0.04, pan=0.1)
CUES.append((round(T('sh11', E.RUN_PAST), 2), 'sh11', E.RUN_PAST, 'crack runs past both ends of the splint'))
PZ(T('sh11', E.RUN_PAST + 24), [62, 61, 60, 59], 0.3, 0.5)

# ================================================================== SH12 low point
PAD(T('sh12', 0), [38, 45, 50, 53], 8.0, 0.8, 2.0, 2.0)
MB(T('sh12', 8), [A_ + 12, None, 65 + 12, None, E_ + 12, None, (D_ + 12, 3.5)], 0.45, 0.85)
S_('sh12', 30, lp(hp(noise(0.9), 200), 1500) * np.sin(np.linspace(0, np.pi, int(0.9 * SR))) ** 2 * 0.03, label='a shivering sigh')
put(mus, T('sh12', 58), bell(mtof(86), 0.3, 1.5), 1, 0.3)
CUES.append((round(T('sh12', 58), 2), 'sh12', 58, 'the gull has an idea'))

# ================================================================== SH13 the gull fetches the star-lantern
flap(T('sh13', 0), 70, 0.15, 0.25, 0.2)
gull_call(T('sh13', 20), 0.5, 0.3)
S_('sh13', 50, bell(2400, 0.4, 0.8), pan=0.3, label='the gull lifts the star-lantern')
for k in range(10):
    put(sfx, T('sh13', 52 + k * 8), bell(mtof(98 + (k % 3) * 2), 0.06, 0.5), 1, 0.2 - k * 0.04)
for k, m in enumerate([74, 78, 81, 86, 90, 93]):
    put(mus, T('sh13', 54) + k * 0.12, bell(mtof(m), 0.3, 1.4), 1, 0)
PZ(T('sh13', 60), [62, 66, 69, 74, 69, 66, 62, 66, 69, 74, 78, 81], 0.3, 0.45)
# v3: the mender stays in shot — he stands, climbs the ladder and takes the lantern
S_('sh13', E.SH13_STAND, rustle(0.45, 0.25, 900, 5000), pan=-0.3, label='the mender stands up in the boat')
S_('sh13', E.SH13_STAND + 2, creak(0.35, 0.15, 50, 60, (700, 2200)), pan=-0.3)
for k in range(4):
    S_('sh13', E.SH13_CLIMB + 1 + k * 3, tap(900 + 80 * k, 0.22, 0.06), pan=-0.3, label='ladder rungs' if k == 0 else None)
S_('sh13', E.SH13_CLIMB + 4, creak(0.4, 0.12, 40, 55, (800, 2500)), pan=-0.3)
S_('sh13', E.SH13_HAND, bell(mtof(93), 0.35, 1.6), pan=-0.25, label='the lantern passes into his hand')
S_('sh13', E.SH13_HAND, tap(1500, 0.25, 0.05), pan=-0.25)
S_('sh13', E.SH13_HAND + 9, rustle(0.25, 0.2, 1500, 6000), pan=-0.2, label='the gull lands on the boat')

# ================================================================== SH14 thaw and gold
PAD(T('sh14', 0), [50, 57, 62, 66], 9.0, 0.7, 2.5, 2.0)
for n in range(10, 48, 3):
    S_('sh14', n, tap(2600 + R.random() * 1200, 0.15, 0.03), pan=-0.1)      # drips
CUES.append((round(T('sh14', 10), 2), 'sh14', 10, 'ice thaws: drips'))
S_('sh14', 62, bell(3000, 0.35, 2.0), pan=0.1, label='red thread turns gold')
for k in range(8):
    put(mus, T('sh14', 62) + k * 0.1, bell(mtof(86 + [0, 4, 7, 12, 16, 19, 24, 28][k]), 0.18, 1.2), 1, 0.1)
MB(T('sh14', 70), THEME[:6], 0.6, 0.6)

# ================================================================== SH15 kintsugi
PAD(T('sh15', 0), [50, 57, 62, 66, 69], 13.0, 0.7, 2.0, 2.0)
for i, g_ in enumerate(E.GOLD_AT):
    S_('sh15', g_ + 1, rustle(0.18, 0.18, 2500, 8000), pan=0.25)
    S_('sh15', g_ + 9, click(0.6, 2000, 7000), pan=0.15)
    S_('sh15', g_ + 13, whoosh(0.32, 0.2, 2500, 6000), pan=0.3)
    m = [74, 78, 81, 86, 90][i]
    put(mus, T('sh15', g_ + 13), music_box(m, 0.85), 1, 0.2)
    put(mus, T('sh15', g_ + 13), bell(mtof(m + 12), 0.18, 1.5), 1, -0.1)
CUES.append((round(T('sh15', E.GOLD_AT[0] + 13), 2), 'sh15', E.GOLD_AT[0] + 13, 'gold stitches (x5), each rings a note'))

# ================================================================== SH16 sunrise
t16 = T('sh16', 0)
for (dt, ch, d) in [(0.0, [50, 57, 62, 66], 2.6), (2.4, [43, 50, 59, 62, 67], 2.6), (4.8, [45, 52, 61, 64, 69], 2.4), (7.0, [50, 57, 62, 66, 69, 74], 5.0)]:
    PAD(t16 + dt, ch, d + 1.0, 1.1 + dt * 0.05, 0.9, 1.5)
MB(t16 + 0.6, THEME, 0.95, 0.6)
for k in range(14):
    put(mus, t16 + 0.6 + k * 0.6, pizz([50, 57, 62][k % 3], 0.35, 0.6), 1, -0.25)
S_('sh16', E.RISE0, whoosh(9.0, 0.18, 200, 900), pan=-0.3, label='the sun rises')
for n in range(40, 110, 4):
    S_('sh16', n, tap(2800 + R.random() * 1500, 0.1, 0.03), pan=0.6)          # frost melting off the fence
CUES.append((round(T('sh16', 40), 2), 'sh16', 40, 'frost melts (drips)'))
flap(T('sh16', 60), 30, 0.15, 0.25, -0.2)
gull_call(T('sh16', 70), 0.7, -0.2)

# ================================================================== SH17 the mended sky
PAD(T('sh17', 0), [50, 57, 62, 66, 69], 14.0, 0.6, 2.0, 3.0)
MB(T('sh17', 6), [Fs + 12, None, E_ + 12, D_ + 12, None, None, B_, None, A_, (D_ + 12, 3.0)], 0.55, 0.85)
gull_call(T('sh17', 24), 0.4, -0.1)
flap(T('sh17', 20), 6, 0.15, 0.2, -0.1)
MB(T('sh17', 96), [D_ + 12, Fs + 12, A_ + 12, (D_ + 24, 3.0)], 0.6, 0.6)
for k in range(6):
    put(sfx, T('sh17', 60) + k * 1.7, bell(mtof(100 + (k % 2) * 3), 0.05, 0.4), 1, R.uniform(-0.6, 0.6))   # a tiny paper bird somewhere

# ================================================================== SH18 studio morning, SH19 end card
t18 = T('sh18', 0)
PAD(t18 + 0.3, [50, 57, 62, 66, 69], 8.0, 0.7, 2.0, 2.5)
MB(t18 + 0.8, [A_, D_ + 12, Fs + 12, E_ + 12, None, D_ + 12, (D_ + 12, 3.5)], 0.6, 0.9)
for k in range(9):
    tk = T('sh18', 8) + k * 1.0
    if tk < T('sh18', 96):
        put(sfx, tk, click(0.18 + 0.03 * k, 2000, 6000), 1, 0.55)
        put(sfx, tk, tap(2900 if k % 2 else 2600, 0.06, 0.03), 1, 0.55)
CUES.append((round(t18, 2), 'sh18', 0, 'studio: morning room tone, clock'))
nn = int(9 * SR)
room = lp(noise(9.0), 600) * 0.02 * np.minimum(1, np.arange(nn) / (3 * SR)) * np.clip((T('sh18', 96) - t18 - np.arange(nn) / SR) / 0.8, 0, 1)
put(amb, t18, room, 1, 0)
S_('sh19', 0, rustle(0.4, 0.3, 2000, 8000), pan=0.05)
S_('sh19', 8, rustle(0.3, 0.25, 2000, 8000))
put(mus, T('sh19', 2), music_box(D_ + 24, 0.7, 3.5), 1, 0)
put(mus, T('sh19', 2), music_box(D_ + 12, 0.4, 3.5), 1, 0)
put(mus, T('sh19', 10), music_box(A_ + 12, 0.4, 3.5), 1, 0)

# ================================================================== mix
musr = reverb(mus, 2.2, 0.36, 3500)
sfxr = reverb(sfx, 0.5, 0.18, 6000)
mix = amb + sfxr + musr * 0.95
tt = np.arange(N) / SR
fade = np.clip(tt / 0.3, 0, 1) * np.clip((E.TOTAL_T - tt) / 1.2, 0, 1)
mix *= fade[:, None]
mix = mix[:int(E.TOTAL_T * SR)]
import os
os.makedirs((ROOT + '/out/ep02'), exist_ok=True)
write_wav((ROOT + '/out/ep02/ep02_soundtrack.wav'), mix)
CUES.sort()
json.dump(CUES, open((ROOT + '/out/ep02/ep02_cues.json'), 'w'), indent=0)
print('soundtrack', round(len(mix) / SR, 2), 's,', len(CUES), 'labelled cues,', FOOTSTEPS, 'synced footsteps')
