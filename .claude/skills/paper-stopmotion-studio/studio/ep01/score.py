"""EP01 sound design + score. All audio is synthesized by lib.sound (original, no third-party material).
Cues are placed by (shot, drawing) so they stay locked to the picture if a shot's length changes."""
import os as _os
ROOT = _os.environ.get('STUDIO_ROOT') or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys, os, math, json
sys.path.insert(0, ROOT)
import numpy as np
from lib.sound import *
from ep01 import episode as E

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

# ================================================================== ambience
tt = np.arange(N) / SR
for c in range(2):
    amb[:, c] += lp(R.standard_normal(N).astype(np.float32), 2500) * 0.004 + lp(R.standard_normal(N).astype(np.float32), 180) * 0.012
SEA = {'sh01': 0.15, 'sh02': 1.0, 'sh03': 0.45, 'sh04': 0.5, 'sh05': 0.15, 'sh06': 0.9, 'sh07a': 0.45, 'sh07b': 0.3, 'sh07c': 0.45,
       'sh08': 1.0, 'sh09': 0.85, 'sh10': 0.9, 'sh11': 0.6, 'sh12': 0.5, 'sh12b': 1.0, 'sh13': 0.85, 'sh14': 0.4, 'sh15': 0.35,
       'sh16': 0.75, 'sh17': 0.6, 'sh18': 0.9, 'sh19': 0.65, 'sh20': 0.35, 'sh21': 0.0}
lv = np.zeros(N, np.float32)
for name, nd, fn, d in E.SHOTS:
    a, b = int(E.START_T[name] * SR), int((E.START_T[name] + nd / E.D) * SR)
    lv[a:b] = SEA[name]
lv = lp(lp(lv, 3), 3)
for c, ph in ((0, 0.0), (1, 1.7)):
    swell = 0.55 + 0.45 * np.sin(2 * np.pi * tt / 3.6 + ph) * np.sin(2 * np.pi * tt / 5.1 + ph * 2)
    s = bp(R.standard_normal(N).astype(np.float32), 250, 1600) * 0.020 + bp(R.standard_normal(N).astype(np.float32), 2000, 6000) * 0.006
    amb[:, c] += s * swell * lv
t0 = 0.6
while t0 < DUR - 1:
    k = int(t0 * SR)
    put(amb, t0, rustle(0.6 + R.random() * 0.5, 0.35 * float(lv[min(k, N - 1)]), 700, 4000), 1.0, R.uniform(-0.7, 0.3))
    t0 += 1.1 + R.random() * 1.6
for t0 in (4.5, 33.0, 61.0, 98.0, 131.0, 166.0):
    put(amb, t0, creak(0.35, 0.16, 30, 38, (700, 2400)), 1.0, R.uniform(-0.5, 0.5))

# ================================================================== footsteps: generated from the gait solver
# every foot strike of every walk/run in the episode -> a step on card (+ cloth rustle), panned by screen position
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
        v = 0.55 if mode == 'run' else 0.42
        put(sfx, T(shot, nn), tap(540 + R.random() * 180, v, 0.07, 0.9), 1, pan)
        put(sfx, T(shot, nn), rustle(0.09, 0.18 if mode == 'walk' else 0.26, 2000, 7000), 1, pan)
        FOOTSTEPS += 1
CUES.append((0.0, 'all', 0, f'footsteps auto-synced to gait contacts'))

# ================================================================== SH01 cold open
for n in range(0, 78, 3):
    S_('sh01', n, creak(0.22, 0.2 + 0.004 * n, 50 + n * 0.5, 62 + n * 0.5, (1800, 5000)))
PAD(T('sh01', 0), [86, 93], 6.5, 0.45, 2.0, 1.0)
PAD(T('sh01', 0), [38], 6.5, 0.9, 2.0, 1.0)
PAD(T('sh05', 0), [38, 81], 4.0, 0.6, 1.0, 0.3)
S_('sh01', 50, ks(2400, 0.45, 0.985) * 0.08, label='first strand pops')
S_('sh01', 50, click(0.7, 3000, 9000))
S_('sh01', 50, crumple(0.12, 0.3, 900))

# ================================================================== SH02 the world + title + falling gull
MB(T('sh02', 2), THEME, 0.9)
for (dt, ch, d) in [(0.0, [50, 57, 62, 66], 2.6), (2.4, [47, 54, 59, 62], 2.4), (4.8, [43, 50, 55, 59], 2.4), (7.2, [45, 52, 57, 61], 2.6)]:
    PAD(T('sh02', 0) + dt, ch, d + 1.2, 0.85)
S_('sh02', 10, rustle(0.5, 0.5, 2000, 8000), pan=-0.55, label='title tag lowered')
S_('sh02', 10, ks(1700, 0.5, 0.99) * 0.03, pan=-0.5)
S_('sh02', 22, tap(1800, 0.25), pan=-0.55)
S_('sh02', 70, rustle(0.6, 0.45, 2000, 8000), pan=-0.55)
for n in range(44, 104, 3):
    S_('sh02', n, rustle(0.1, 0.14, 1500, 7000), pan=-0.6 + 1.2 * (n - 44) / 60)
gull_call(T('sh02', 60), 0.5, -0.2, up=False)
gull_call(T('sh02', 88), 0.6, 0.4, up=False)
S_('sh02', 104, tap(1400, 0.35), pan=0.6, label='gull lands on the fence')

# ================================================================== SH03 mending the gull
S_('sh03', 4, creak(0.6, 0.45, 40, 75, (400, 1600)), pan=0.4, label='door opens')
PZ(T('sh03', 12), [62, 66, 69, 66, 62, 66, 69, 71, 69, 66], 0.24, 0.55)
gull_call(T('sh03', 20), 0.35, -0.1, up=False)
PAD(T('sh03', 40), [50, 57, 62, 66], 4.0, 0.55)
for k, n in enumerate(range(58, 90, 4)):
    S_('sh03', n, rustle(0.15, 0.25, 2500, 8000), pan=0.0)
    if k % 2:
        S_('sh03', n, ks(1500 + k * 60, 0.25, 0.98) * 0.02)
for k, m in enumerate([74, 76, 78, 81]):
    put(mus, T('sh03', 64 + k * 4), music_box(m, 0.55), 1, 0.1)
S_('sh03', 78, bell(2600, 0.25, 0.6), label='wing knotted with red thread')
S_('sh03', 78, rustle(0.3, 0.4, 1500, 7000))
flap(T('sh03', 100), 6, 0.13, 0.3)
gull_call(T('sh03', 108), 0.8, 0.0)
flap(T('sh03', 112), 14, 0.14, 0.32, -0.3)
for k, m in enumerate([74, 78, 81, 86, 90]):
    put(mus, T('sh03', 112) + k * 0.12, bell(mtof(m), 0.35, 1.4), 1, -0.3)
MB(T('sh03', 118), [D_ + 12, Fs + 12, A_ + 12, None, Fs + 12, (D_ + 12, 3.5)], 0.7, 0.5)
gull_call(T('sh03', 140), 0.4, -0.6)

# ================================================================== SH04 bedtime
S_('sh04', 0, lp(hp(noise(1.1), 200), 1800) * np.sin(np.linspace(0, np.pi, int(1.1 * SR))) ** 2 * 0.03, label='yawn & stretch')
S_('sh04', 2, rustle(0.6, 0.3))
MB(T('sh04', 8), [A_ + 12, Fs + 12, None, E_ + 12, D_ + 12, None, (A_, 3.0)], 0.6, 0.62)
PAD(T('sh04', 6), [50, 57, 62, 66], 6.0, 0.5, 2.0, 2.0)
S_('sh04', 60, creak(0.5, 0.35, 40, 70, (400, 1600)), pan=0.5)
S_('sh04', 67, thud(0.35), pan=0.5, label='door closes')
S_('sh04', 74, click(0.5, 1500, 6000), pan=0.6, label='window goes dark')

# ================================================================== SH05 the snap
for n in range(0, 46, 3):
    S_('sh05', n, creak(0.22, 0.25 + 0.006 * n, 50 + n, 60 + n, (1800, 5000)))
for b in (14, 30):
    S_('sh05', b, ks(2300 + b * 30, 0.35, 0.985) * 0.07)
    S_('sh05', b, click(0.6, 3000, 9000))
S_('sh05', 46, ks(1500, 0.9, 0.99) * 0.13, label='SNAP')
S_('sh05', 46, ks(3100, 0.6, 0.98) * 0.07)
S_('sh05', 46, click(1.2, 1500, 8000))
S_('sh05', 47, whoosh(0.5, 0.25, 2000, 300))
S_('sh05', 47, tap(2400, 0.35))

# ================================================================== SH06 the fall
S_('sh06', 0, whoosh(0.7, 0.55, 300, 1400), pan=-0.2)
S_('sh06', 8, crumple(0.9, 1.2, 420), pan=-0.15, label='splash')
S_('sh06', 8, thud(0.6), pan=-0.15)
S_('sh06', 8, lp(noise(1.2), 900) * env_exp(int(1.2 * SR), 0.25) * 0.12, pan=-0.15)
for q in range(8):
    put(sfx, T('sh06', 11) + q * 0.09 + R.random() * 0.05, tap(1800 + R.random() * 1600, 0.2, 0.05), 1, R.uniform(-0.4, 0.1))
PAD(T('sh06', 10), [38, 45], 12.0, 0.9, 2.0, 3.0)
put(mus, T('sh06', 28), music_box(59, 0.5), 1, 0.2)
put(mus, T('sh06', 48), music_box(62, 0.45), 1, 0.2)

# ================================================================== SH07 the mender wakes
for n, v in ((10, 1.0), (11, 0.6), (12, 0.8), (13, 0.6), (14, 0.9)):
    S_('sh07a', n, click(0.5 * v, 1500, 6000), pan=0.3)
CUES.append((round(T('sh07a', 10), 2), 'sh07a', 10, 'window flickers on'))
S_('sh07a', 18, creak(0.6, 0.45, 40, 75, (400, 1600)), pan=0.3)
S_('sh07a', 30, rustle(0.6, 0.3, 1500, 6000), pan=0.2)
S_('sh07a', 40, lp(hp(noise(0.9), 200), 1800) * np.sin(np.linspace(0, np.pi, int(0.9 * SR))) ** 2 * 0.03)
put(mus, T('sh07a', 52), music_box(74, 0.4), 1, 0)
put(mus, T('sh07b', 2), pizz(38, 0.9, 1.6), 1, 0)
put(mus, T('sh07b', 2), bell(mtof(85), 0.35, 1.6), 1, 0)
CUES.append((round(T('sh07b', 0), 2), 'sh07b', 0, 'the empty hook'))
S_('sh07b', 0, creak(0.4, 0.15, 30, 34, (1500, 4000)))
PZ(T('sh07c', 6), [74, 62], 0.12, 0.9, 0)
S_('sh07c', 6, bell(3200, 0.35, 0.6), label='double take')
S_('sh07c', 8, tap(520, 0.5, 0.1))
S_('sh07c', 11, tap(480, 0.4, 0.1))
for n in range(12, 24, 3):
    S_('sh07c', n, rustle(0.12, 0.3))
PZ(T('sh07c', 32), [59, 62, 66, 59, 62, 66, 59, 62, 66, 71], 0.17, 0.6)
S_('sh08', 14, rustle(0.4, 0.5, 600, 4000), pan=0.4, label='skids to the edge')
PAD(T('sh08', 12), [47, 54, 59, 62], 5.0, 0.8, 0.8, 2.0)

# ================================================================== SH09 attempt one
S_('sh09', 4, bell(2400, 0.35, 0.6), pan=0.2, label='lantern hung on the post')
S_('sh09', 8, tap(900, 0.5), pan=0.2)
S_('sh09', 18, whoosh(0.32, 0.8, 600, 3200), label='cast')
for q in range(24):
    put(sfx, T('sh09', 19) + q * 0.024 * (1 + q / 25), click(0.35 * (1 - q / 30), 3000, 8000), 1, -0.1)
S_('sh09', 27, tap(1300, 0.3), pan=-0.1, label='lands short')
S_('sh09', 27, lp(noise(0.3), 1500) * env_exp(int(0.3 * SR), 0.05) * 0.08)
PZ(T('sh09', 29), [66, 65, 64, (None)], 0.22, 0.7)
put(mus, T('sh09', 29) + 0.66, pizz(63, 0.7, 1.6), 1, 0)
for n in range(30, 40):
    S_('sh09', n, click(0.4, 2500, 7000))
S_('sh09', 40, creak(0.4, 0.3, 30, 45, (600, 2000)))
S_('sh09', 48, whoosh(0.3, 0.9, 700, 3500), label='hook flicks back')
S_('sh09', 50, rustle(0.2, 0.6, 1500, 7000))
S_('sh09', 50, ks(600, 0.6, 0.995) * 0.08, label='cap snagged')
put(mus, T('sh09', 51), bell(mtof(80), 0.4, 1.0), 1, 0)
PZ(T('sh09', 56), [69, None, 69, None, 68, None, 67], 0.25, 0.5)
S_('sh09', 96, rustle(0.3, 0.4))
for n in (100, 103, 106):
    S_('sh09', n, rustle(0.1, 0.25))
S_('sh09', 112, bell(2700, 0.3, 1.0), label='an idea')
put(mus, T('sh09', 112), music_box(86, 0.6), 1, 0)

# ================================================================== SH10 attempt two
PZ(T('sh10', 0), [62, 66, 69, 74], 0.18, 0.6)
for n in (14, 17, 20):
    S_('sh10', n, rustle(0.2, 0.3))
    S_('sh10', n, ks(1100, 0.2, 0.98) * 0.02)
S_('sh10', 30, whoosh(0.35, 0.9, 600, 3400), label='long cast')
for q in range(40):
    put(sfx, T('sh10', 31) + q * 0.02 * (1 + q / 30), click(0.33 * (1 - q / 44), 3000, 8000), 1, -0.15)
S_('sh10', 46, bell(3100, 0.5, 0.6), pan=-0.35, label='hooked the moon!')
S_('sh10', 46, click(0.8))
put(mus, T('sh10', 46), music_box(81, 0.6), 1, 0)
for k in range(22):
    tt_ = T('sh10', 50) + k * (1.75 / 22) * (1 - k / 60)
    put(mus, tt_, pizz(62 + (k // 4), 0.45, 0.5), 1, 0.1)
    put(sfx, tt_, click(0.4, 2500, 7000), 1, 0)
for n in range(50, 72, 4):
    S_('sh10', n, creak(0.3, 0.3 + (n - 50) * 0.01, 70, 90, (900, 3000)))
    S_('sh10', n, rustle(0.2, 0.3, 600, 3000), pan=-0.1)
S_('sh10', 72, ks(300, 0.4, 0.97) * 0.3, label='CRACK — rod snaps')
S_('sh10', 72, click(1.5, 800, 6000))
S_('sh10', 72, crumple(0.2, 0.9, 1500))
S_('sh10', 73, thud(0.6))
S_('sh10', 76, crumple(0.6, 0.9, 400), pan=-0.3)
S_('sh10', 76, lp(noise(0.8), 900) * env_exp(int(0.8 * SR), 0.2) * 0.1, pan=-0.3)
put(mus, T('sh10', 86), music_box(71, 0.5, 3.0), 1, 0)
put(mus, T('sh10', 96), music_box(66, 0.45, 3.0), 1, 0)

# ================================================================== SH11 the gull returns
PAD(T('sh11', 0), [47, 54, 59, 62], 4.5, 0.6, 1.5, 1.5)
S_('sh11', 14, lp(hp(noise(0.8), 200), 1500) * np.sin(np.linspace(0, np.pi, int(0.8 * SR))) ** 2 * 0.025, label='a sigh')
flap(T('sh11', 24), 12, 0.15, 0.3, -0.4)
gull_call(T('sh11', 30), 0.5, -0.3, up=False)
S_('sh11', 43, tap(1400, 0.3), label='the mended gull lands beside him')
PAD(T('sh11', 44), [50, 57, 62, 66], 5.0, 0.7, 1.0, 2.0)
MB(T('sh11', 46), [D_ + 12, (Fs + 12, 3.0)], 0.5, 0.6)
S_('sh11', 58, rustle(0.15, 0.3))
flap(T('sh11', 62), 12, 0.13, 0.32, -0.3)
for k, m in enumerate([74, 78, 81, 86, 90, 93]):
    put(mus, T('sh11', 80) + k * 0.09, bell(mtof(m), 0.32, 1.4), 1, 0.1)
CUES.append((round(T('sh11', 80), 2), 'sh11', 80, 'idea: the gull can carry the line'))
S_('sh11', 98, rustle(0.4, 0.45))

# ================================================================== SH12 building a winch
PZ(T('sh12', 0), [62, None, 66, None, 69, 67, 66, 64, 62, None, 69, None, 74, 73, 71, 69], 0.27, 0.55)
S_('sh12', 32, tap(700, 0.8, 0.09), pan=0.3, label='spool fixed to the post')
S_('sh12', 32, thud(0.3), pan=0.3)
S_('sh12', 36, rustle(0.15, 0.3))
S_('sh12', 40, tap(1500, 0.6), pan=0.3, label='matchstick crank in')
for n in (46, 49, 52, 55):
    S_('sh12', n, ks(1000 + n * 10, 0.2, 0.98) * 0.02)
    S_('sh12', n, rustle(0.12, 0.25))
flap(T('sh12', 56), 18, 0.14, 0.3, -0.4)
gull_call(T('sh12', 60), 0.6, -0.5)
S_('sh12', 104, ks(900, 0.4, 0.99) * 0.05, label='the line goes taut')
S_('sh12', 104, click(0.5))
put(mus, T('sh12', 104), bell(mtof(86), 0.4, 1.2), 1, 0.2)
flap(T('sh12b', 0), 18, 0.13, 0.3, 0.2)
S_('sh12b', 24, bell(3300, 0.45, 0.6), label='gull hooks the moon loop')
S_('sh12b', 24, click(0.6))
gull_call(T('sh12b', 32), 0.7, 0.3)
put(mus, T('sh12b', 24), music_box(81, 0.6), 1, 0)

# ================================================================== SH13 cranking the moon up
for n in range(6, 100):
    if n % 2 == 0:
        S_('sh13', n, click(0.42, 2500, 7000), pan=0.35)
    if n % 8 == 0:
        S_('sh13', n, creak(0.3, 0.22, 50, 65, (900, 3000)), pan=0.1)
scale_ = [62, 64, 66, 67, 69, 71, 73, 74, 76, 78, 79, 81]
for k, m in enumerate(scale_):
    put(mus, T('sh13', 6 + k * 8), pizz(m - 12, 0.6, 0.9), 1, -0.1)
    put(mus, T('sh13', 6 + k * 8), music_box(m + 12, 0.35, 1.6), 1, 0.15)
flap(T('sh13', 6), 40, 0.15, 0.2, -0.1)
# moon physics events -> sound (taken from the simulation, so picture and sound cannot drift apart)
_s13 = E.sim13()
_face = [k for k in range(1, 100) if _s13[k][1] < E.MOON_W[1] - 60 and _s13[k][0] < 1572 - 100]
_tip = next(k for k in range(1, 132) if _s13[k][1] <= E.LAND[1] + 3 and _s13[k][0] >= 1560)
_stop = next(k for k in range(_tip, 132) if abs(_s13[k][0] - _s13[k - 1][0]) < 0.6 and _s13[k][0] > E.LAND[0] - 8)
for k in _face[::3]:
    S_('sh13', k, crumple(0.3, 0.32, 260), pan=-0.3)                          # paper moon scraping up the cliff face
CUES.append((round(T('sh13', _face[0]), 2), 'sh13', _face[0], 'moon scrapes up the cliff face (physics)'))
S_('sh13', _tip, thud(1.0), pan=-0.05, label='moon tips over the edge onto the cliff top (physics)')
S_('sh13', _tip, crumple(0.25, 0.5, 500), pan=-0.05)
for k in range(_tip + 2, _stop, 3):
    S_('sh13', k, rustle(0.3, 0.3, 500, 3000), pan=0.1)                      # dragged along the grass
S_('sh13', _stop, tap(420, 0.5, 0.1), pan=0.15, label='moon stops against the fence (physics)')
PAD(T('sh13', _tip), [50, 57, 62, 66, 69], 3.0, 1.0, 0.1, 2.0)
put(mus, T('sh13', _tip), pizz(38, 1.0, 1.4), 1, 0)
for k, m in enumerate([86, 90, 93]):
    put(mus, T('sh13', 106) + k * 0.15, bell(mtof(m), 0.3, 1.0), 1, 0.3)

# ================================================================== SH14 the wounded moon
PAD(T('sh14', 0), [47, 54, 62], 7.0, 0.6, 2.0, 2.0)
MB(T('sh14', 14), [B_ + 12, None, A_ + 12, Fs + 12, None, (E_ + 12, 3.0)], 0.5, 0.55)
S_('sh14', 44, bell(1800, 0.25, 2.0), label='a touch — the moon flickers')
put(mus, T('sh14', 44), pad([74, 81], 2.5, 0.4, 0.2, 1.5), 1, 0)
S_('sh14', 74, rustle(0.3, 0.3))

# ================================================================== SH15 the mending
PAD(T('sh15', 0), [50, 57, 62], 14.0, 0.55, 2.0, 2.0)
S_('sh15', 0, creak(0.3, 0.15, 40, 50, (800, 2500)), pan=0.4)
for i, s0 in enumerate(E.STITCH_AT):
    S_('sh15', s0 + 1, rustle(0.18, 0.18, 2500, 8000), pan=0.25)
    S_('sh15', s0 + 4, click(0.7, 2000, 7000), pan=0.15)
    S_('sh15', s0 + 4, tap(3400, 0.18, 0.03), pan=0.15)
    S_('sh15', s0 + 6, whoosh(0.32, 0.22, 2500, 6000), pan=0.3)
    put(mus, T('sh15', s0 + 6), music_box([74, 76, 78, 79, 81, 83, 86][i], 0.8), 1, 0.2)
    put(mus, T('sh15', s0 + 6), music_box([74, 76, 78, 79, 81, 83, 86][i] - 12, 0.35), 1, -0.1)
CUES.append((round(T('sh15', E.PRICK[0]), 2), 'sh15', E.PRICK[0], 'needle pricks his finger'))
S_('sh15', E.PRICK[0], click(0.5, 4000, 9000))
put(mus, T('sh15', E.PRICK[0]), bell(mtof(89), 0.4, 0.7), 1, 0)
put(mus, T('sh15', E.PRICK[0]) + 0.05, bell(mtof(90), 0.3, 0.7), 1, 0)
S_('sh15', E.PRICK[0] + 12, lp(hp(noise(0.5), 400), 3000) * np.sin(np.linspace(0, np.pi, int(0.5 * SR))) ** 2 * 0.04)
S_('sh15', 120, bell(2900, 0.3, 1.8), label='the moon glows whole again')
PAD(T('sh15', 118), [50, 57, 62, 66, 69, 74], 4.0, 0.8, 0.5, 2.0)

# ================================================================== SH16 reaching the hook
for n in range(0, 20, 2):
    S_('sh16', n, whoosh(0.15, 0.15, 1500, 3000), pan=0.3)
S_('sh16', 20, whoosh(0.35, 0.7, 700, 3500), pan=0.2, label='thimble thrown')
S_('sh16', 32, bell(4100, 0.5, 0.5), pan=-0.3, label='clink — misses')
S_('sh16', 32, tap(2600, 0.3), pan=-0.3)
PZ(T('sh16', 33), [69, 68, 67, 66], 0.18, 0.55)
S_('sh16', 44, tap(2200, 0.4), pan=0.25)
S_('sh16', 40, tap(520, 0.4, 0.1), pan=0.25)
for n in range(46, 60, 2):
    S_('sh16', n, whoosh(0.15, 0.15, 1500, 3000), pan=0.3)
S_('sh16', 60, whoosh(0.35, 0.7, 700, 3500), pan=0.2)
flap(T('sh16', 56), 30, 0.15, 0.28, -0.1)
gull_call(T('sh16', 66), 0.7, 0.0, up=True)
S_('sh16', 78, ks(800, 0.5, 0.99) * 0.05, label='gull loops the thread over the hook')
for k, m in enumerate([74, 78, 81, 86]):
    put(mus, T('sh16', 78) + k * 0.12, bell(mtof(m), 0.35, 1.2), 1, -0.3)
S_('sh16', 104, tap(1800, 0.3), pan=0.2)

# ================================================================== SH17 lift-off
for n in range(0, 40, 6):
    S_('sh17', n, creak(0.3, 0.22, 55, 75, (900, 3000)), pan=0.2)
    S_('sh17', n, rustle(0.25, 0.25, 1500, 6000), pan=0.2)
S_('sh17', 40, ks(500, 0.8, 0.995) * 0.08, label='he is lifted off his feet')
put(mus, T('sh17', 40), pad([62, 69], 1.8, 0.6, 0.1, 0.6), 1, 0)
for k in range(10):
    put(mus, T('sh17', 40) + k * 0.12, pizz(62 + k, 0.4, 0.4), 1, 0)
for n in range(50, 90, 4):
    S_('sh17', n, rustle(0.12, 0.3, 1500, 6000), pan=0.2)
PZ(T('sh17', 52), [74, None, 73, None, 74, None, 73, None, 74, 76, 78, None], 0.22, 0.5)
flap(T('sh17', 62), 20, 0.14, 0.32, 0.1)
gull_call(T('sh17', 70), 0.5, 0.0, up=False)
S_('sh17', 90, whoosh(1.4, 0.4, 300, 1200), pan=0.3)
S_('sh17', 110, tap(800, 0.5), pan=0.5, label='grabs the winch')
for n in (112, 115, 118):
    S_('sh17', n, ks(900, 0.25, 0.98) * 0.03, pan=0.5)
S_('sh17', 124, tap(480, 0.5, 0.1), pan=0.5)
for n in range(126, 156):
    if n % 2 == 0:
        S_('sh17', n, click(0.42, 2500, 7000), pan=0.45)
PZ(T('sh17', 126), [50, 57, 62, 57, 50, 57, 62, 57, 50, 57, 62, 57], 0.21, 0.5)
_lf = E.sim_lift()
_off = next(k for k in range(1, 60) if _lf[k][0] < 1572 - 20)
for k in range(2, _off, 3):
    if k < 30:
        S_('sh17', E.LIFT0 + k, rustle(0.3, 0.35, 500, 3000), pan=0.2)       # dragged along the cliff top
    else:
        put(sfx, T('sh18', k - 30), rustle(0.3, 0.35, 500, 3000), 1, 0.0)
_t_off = T('sh17', E.LIFT0 + _off) if _off < 30 else T('sh18', _off - 30)
put(sfx, _t_off, crumple(0.2, 0.45, 600), 1, -0.1)
put(sfx, _t_off + 0.05, whoosh(0.9, 0.5, 300, 1300), 1, -0.3)
CUES.append((round(_t_off, 2), 'sh17/18', _off, 'moon slides off the edge and swings out (physics)'))

# ================================================================== SH18 the light returns
for n in range(0, 80):
    if n % 2 == 0:
        S_('sh18', n, click(0.3, 2500, 7000), pan=0.45)
t18 = T('sh18', 0)
for (dt, ch, d) in [(0.0, [50, 57, 62, 66], 2.4), (2.2, [43, 50, 59, 62, 67], 2.4), (4.4, [45, 52, 61, 64, 69], 2.0), (6.2, [50, 57, 62, 66, 69, 74], 3.5)]:
    PAD(t18 + dt, ch, d + 1.0, 1.1 + dt * 0.06, 0.9, 1.2)
MB(t18 + 0.3, [A_, D_ + 12, Fs + 12, E_ + 12, None, D_ + 12, B_, D_ + 12, G_ + 12, A_ + 12, None, B_ + 12], 0.95, 0.57)
for k in range(12):
    put(mus, t18 + 0.3 + k * 0.57, pizz([50, 57, 62][k % 3], 0.35, 0.6), 1, -0.25)
seen = set()
pent = [86, 88, 90, 93, 95, 98, 100, 102, 105, 107, 98, 93]
for n in range(0, 108):
    _, _, u = E.lift_state(n + 30)
    for rank, i in enumerate(E.STAR_ORDER):
        thr = 0.15 + rank * 0.065
        if i not in seen and u >= thr + 0.02:
            seen.add(i)
            put(sfx, T('sh18', n), bell(mtof(pent[rank]), 0.35, 1.4), 1, float(np.clip((E.STARS[i][0] - 1300) / 1100, -0.8, 0.8)))
CUES.append((round(T('sh18', 10), 2), 'sh18', 10, 'stars relight one by one'))

# ================================================================== SH19 rest, the star's gift
t19 = T('sh19', 0)
PAD(t19, [50, 57, 62, 66], 5.0, 0.6, 1.8, 1.5)
MB(t19 + 0.3, [Fs + 12, None, E_ + 12, D_ + 12, None, None, B_, None, A_, (D_ + 12, 3.0)], 0.6, 0.8)
for n in range(0, 48, 9):
    S_('sh19', n, rustle(0.35, 0.12, 900, 4000), pan=0.35)
S_('sh19', 26, rustle(0.3, 0.3), pan=0.4)
S_('sh19', 33, lp(hp(noise(0.5), 300), 2500) * np.sin(np.linspace(0, np.pi, int(0.5 * SR))) ** 2 * 0.05, pan=0.45, label='blows out the lantern')
S_('sh19', 36, click(0.3, 1500, 5000), pan=0.45)
S_('sh19', 48, bell(4200, 0.2, 0.4), pan=-0.2)
S_('sh19', 52, bell(4400, 0.15, 0.4), pan=-0.2)
S_('sh19', 56, bell(3700, 0.35, 0.7), pan=-0.2, label='a star comes loose')
for q, n in enumerate(range(56, 80, 2)):
    put(sfx, T('sh19', n), bell(mtof(98 - q * 1.5), 0.12, 0.6), 1, -0.3 + q * 0.05)
S_('sh19', 80, bell(2900, 0.5, 1.8), pan=0.3, label='the star lands in the lantern')
S_('sh19', 80, bell(4350, 0.25, 1.4), pan=0.3)
PAD(T('sh19', 80), [50, 57, 62, 64, 69, 76], 5.0, 0.85, 0.5, 2.0)
MB(T('sh19', 84), [D_ + 12, Fs + 12, A_ + 12, (D_ + 24, 3.0)], 0.7, 0.6)
flap(T('sh19', 108), 6, 0.13, 0.25, 0.2)
gull_call(T('sh19', 118), 0.4, 0.1)
S_('sh19', 118, tap(1300, 0.25), label='gull settles on his cap')
for k, m in enumerate([81, 86, 90]):
    put(mus, T('sh19', 120) + k * 0.2, bell(mtof(m), 0.25, 1.4), 1, 0)
MB(T('sh19', 134), [A_ + 12, None, Fs + 12, None, (D_ + 12, 3.5)], 0.55, 0.6)

# ================================================================== SH20 the studio, SH21 end card
t20 = T('sh20', 0)
PAD(t20 + 0.3, [50, 57, 62, 66, 69], 8.0, 0.7, 2.0, 2.5)
MB(t20 + 0.8, [A_, D_ + 12, Fs + 12, E_ + 12, None, D_ + 12, (D_ + 12, 3.5)], 0.6, 0.9)
for k in range(9):
    tk = T('sh20', 8) + k * 1.0
    if tk < T('sh20', 96):
        put(sfx, tk, click(0.18 + 0.03 * k, 2000, 6000), 1, 0.55)
        put(sfx, tk, tap(2900 if k % 2 else 2600, 0.06, 0.03), 1, 0.55)
CUES.append((round(t20, 2), 'sh20', 0, 'pull back — studio room tone, clock ticking'))
nn = int(9 * SR)
room = lp(noise(9.0), 600) * 0.02 * np.minimum(1, np.arange(nn) / (3 * SR)) * np.clip((T('sh20', 96) - t20 - np.arange(nn) / SR) / 0.8, 0, 1)
put(amb, t20, room, 1, 0)
S_('sh21', 0, rustle(0.4, 0.3, 2000, 8000), pan=0.05)
S_('sh21', 0, ks(1300, 0.5, 0.99) * 0.03)
S_('sh21', 8, rustle(0.3, 0.25, 2000, 8000))
put(mus, T('sh21', 2), music_box(D_ + 24, 0.7, 3.5), 1, 0)
put(mus, T('sh21', 2), music_box(D_ + 12, 0.4, 3.5), 1, 0)
put(mus, T('sh21', 10), music_box(A_ + 12, 0.4, 3.5), 1, 0)

# ================================================================== mix
musr = reverb(mus, 2.2, 0.36, 3500)
sfxr = reverb(sfx, 0.5, 0.18, 6000)
mix = amb + sfxr + musr * 0.95
tt = np.arange(N) / SR
fade = np.clip(tt / 0.3, 0, 1) * np.clip((E.TOTAL_T - tt) / 1.2, 0, 1)
mix *= fade[:, None]
mix = mix[:int(E.TOTAL_T * SR)]
os.makedirs(ROOT + '/out/ep01', exist_ok=True)
write_wav(ROOT + '/out/ep01/ep01_soundtrack.wav', mix)
CUES.sort()
json.dump(CUES, open(ROOT + '/out/ep01/ep01_cues.json', 'w'), indent=0)
peak = np.abs(mix).max()
print('soundtrack', round(len(mix) / SR, 2), 's,', len(CUES), 'labelled cues,', FOOTSTEPS, 'synced footsteps')
