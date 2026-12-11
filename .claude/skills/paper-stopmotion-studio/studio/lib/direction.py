"""Direction helpers shared by every episode: blocking (walks), paths, puppet info, common props.
Extracted from EP01 so later episodes reuse the same, audited behaviour."""
import math
import numpy as np
from lib.world import *
from lib.puppet import gait, gait_contacts, mender_items, gull_items

D = 12
WINCH = (1944.0, 676.0)           # spool bottom-centre when mounted on the last fence post
WINCH_C = (1944.0, 660.0)         # spool centre (line attaches here)
KXW = 1980.0                      # mender's spot at the winch
LANT = (1657.0, 656.0)            # lantern hanging on the first post
EDGE = (1572.0, 705.0)            # cliff edge corner
ROOF = np.array([2150.0, 505.0])  # roof ridge perch
GAITS = set()                     # (shot, n0, n1, x0, x1, mode) registered for footstep sync
CUR_SHOT = [None]


def M(x, f=-1, **kw):
    d = dict(x=x, y=GROUND, f=f, order=50, key='m')
    d.update(kw)
    return d


def walking(n, n0, n1, x0, x1, mode='walk', swing=18, **extra):
    """keeper kwargs for a planted-foot walk/run from x0 to x1 over drawings n0..n1."""
    GAITS.add((CUR_SHOT[0], n0, n1, x0, x1, mode))
    g = gait(n, n0, n1, x0, x1, mode)
    kw = M(g['x'], g['f'], walk=g['walk'], run=g['run'], phase=g['phase'], stride=g['stride'], kneeA=g['kneeA'])
    if g['moving']:
        amp = min(swing, 14) * (1.5 if mode == 'run' else 0.8)
        kw.update(armF=amp * math.sin(g['phase']), armB=-amp * math.sin(g['phase']), lean=10 if mode == 'run' else 2)
    kw.update(extra)
    return kw


def path(n, keys):
    """Smooth Catmull-Rom motion through timed waypoints [(n, x, y), ...]. Returns (pos, velocity)."""
    ks = sorted(keys)
    if n <= ks[0][0]:
        return np.array(ks[0][1:], float), np.zeros(2)
    if n >= ks[-1][0]:
        return np.array(ks[-1][1:], float), np.zeros(2)
    for i in range(len(ks) - 1):
        if ks[i][0] <= n <= ks[i + 1][0]:
            break
    p = [np.array(k[1:], float) for k in ks]
    p0, p1, p2, p3 = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
    t = (n - ks[i][0]) / float(ks[i + 1][0] - ks[i][0])
    def cr(t):
        return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
    pos = cr(t)
    vel = (cr(min(1, t + 0.05)) - cr(max(0, t - 0.05)))
    return pos, vel


def hook_anchor(rot=0.0):
    return np.array([1000.0, 80.0]) + rot2([-8, 49], rot)


def post_top(i):
    a = assets()
    stick, head, x, tilt, hgt = a.fence[i]
    return np.array([x + math.sin(math.radians(tilt)) * hgt, GROUND - hgt - 5.0])


def moon_sway(t, amp=1.3, per=4.2):
    th = amp * math.sin(2 * math.pi * t / per)
    p = hook_anchor(0) + rot2([0, 291], -th)
    return p[0], p[1], -th


def info_of(st, n):
    """compute the mender's joint info without drawing."""
    _, info = mender_items(assets().mender, n, **st['keeper'])
    return info


def ginfo_of(st, n):
    _, gi = gull_items(assets().gull, n, **st['gull'])
    return gi


def stub_thread(st, rot=0.0):
    anc = hook_anchor(rot)
    st['extra'].append(L([anc, anc + rot2([0, 9], rot * 2), anc + rot2([2, 14], rot * 3)], 1.1, THREAD_RED, z=2.2, order=9.5, shadow=4))


def winch_items(st, n, crank_ang=0.0, mounted=True):
    """spool on the post + matchstick crank."""
    st['spool_pos'] = (WINCH[0], WINCH[1], 0, 31.5) if mounted else st.get('spool_pos')
    c = np.array(WINCH_C)
    k = c + 9 * np.array([math.cos(crank_ang), math.sin(crank_ang)])
    st['extra'].append(L([c, k], 1.8, (222, 196, 150), order=33, z=0.05, shadow=2))
    st['extra'].append(L([k, k + [0.01, 0]], 3.4, (172, 52, 38), order=33.1, z=0.05, shadow=2))
    return k


def lantern_hand(info, lit=1.0, side='front', sway=0.0, order=55):
    hp = info['hands'][side]
    return dict(x=hp[0], y=hp[1] + 1, rot=sway, lit=lit, order=order, attach=side)


def rod_hold(st, n, ang, bend=0.0, line_to=None, line_op=0.85, order=58):
    info = info_of(st, n)
    hp = info['hands']['front']
    ri, tip = rod_items(hp, ang, 66, bend, line_to, order=order, line_op=line_op)
    for q in ri:
        q.attach = 'front'
    st['extra'] += ri
    return tip, info


def flight(tip, tgt, u, arc=150.0):
    return tip + (np.array(tgt) - tip) * u + np.array([0, -arc * math.sin(math.pi * u)])



def wave_surface(i, x, t):
    """exact y of the torn top edge of wave row i at world x (time t) — boats float ON this, never on the row baseline."""
    from lib.setpieces import WAVES, wave_pos, rng as _rng
    xo, top = wave_pos(i, t)
    ph2 = _rng(500 + i).random() * 6
    lx = x - xo
    return top + (14 + i * 2.5) * math.sin(lx / (55 + i * 9) + ph2) + 6 * math.sin(lx / 23 + ph2 * 2) + 3 * math.sin(lx / 9.0 + ph2)


def float_on_wave(i, x, t, sink=3.0, half=34.0):
    """waterline y and tilt (deg) for a floating hull centred at x."""
    yl, yc, yr = wave_surface(i, x - half, t), wave_surface(i, x, t), wave_surface(i, x + half, t)
    y = min(yc, (yl + yr) / 2) + sink
    rot = math.degrees(math.atan2(yr - yl, 2 * half)) * 0.7
    return y, rot
