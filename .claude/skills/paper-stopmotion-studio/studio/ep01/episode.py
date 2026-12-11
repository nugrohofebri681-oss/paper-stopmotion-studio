"""THE LITTLE MENDER — EP01 "The Moon Mender" (Extended Edition).
Each shot function maps a drawing index n (12 drawings per second) to (state, camera, finish, shake).
"""
import math
import numpy as np
from lib.world import *
from lib.puppet import gait, gait_contacts
from lib.physics import RopeSim, circle_penetration, rope_points, point_depth

TITLE = 'The Little Mender EP01 The Moon Mender'
D = 12
AMB_BRIGHT = (0.97, 0.97, 1.0)
AMB_DARK = (0.33, 0.37, 0.56)
AMB_LANTERN = (0.47, 0.50, 0.67)
MOONLIT_DARK = (0.50, 0.52, 0.68)

LAND = (1785.0, 564.0, 7.0)      # resting ON the cliff top (disc bottom = ground line 704)
WINCH = (1944.0, 676.0)           # spool bottom-centre when mounted on the last fence post
WINCH_C = (1944.0, 660.0)         # spool centre (line attaches here)
KXW = 1980.0                      # mender's spot at the winch
LANT = (1657.0, 656.0)            # lantern hanging on the first post
MOON_W = (1335.0, 978.0)
TEAR_LADDER = ((1969.0, 703.0), (1921.0, 600.0))
KS15 = np.array([1931.0, 627.0])


# ------------------------------------------------------------------ small helpers
def M(x, f=-1, **kw):
    d = dict(x=x, y=GROUND, f=f, order=50, key='m')
    d.update(kw)
    return d


GAITS = set()   # (shot, n0, n1, x0, x1, mode) — registered automatically for footstep sync
CUR_SHOT = [None]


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


ROOF = np.array([2150.0, 505.0])     # roof ridge: a perch that the moon never covers


def post_top(i):
    a = assets()
    stick, head, x, tilt, hgt = a.fence[i]
    return np.array([x + math.sin(math.radians(tilt)) * hgt, GROUND - hgt - 5.0])


def moon_floating(t):
    return dict(x=MOON_W[0] + 4 * math.sin(t * 0.7), y=MOON_W[1] + 6 * math.sin(t * 1.6), rot=30 + 4 * math.sin(t * 1.1))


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


def night(t, moon='water'):
    st = default_state(t)
    st['hang_thread'] = False
    m = st['moon']
    if moon == 'water':
        m.update(order=16.5, z=1.6, wet=1.0, bright=0.55, glow=0.12, **moon_floating(t))
    st['amb'] = AMB_LANTERN
    st['stars_lit'] = [0.1] * len(STARS)
    st['mist'] = 0.9
    stub_thread(st)
    return st


def winch_items(st, n, crank_ang=0.0, mounted=True):
    """spool on the post + matchstick crank."""
    st['spool_pos'] = (WINCH[0], WINCH[1], 0, 31.5) if mounted else st.get('spool_pos')
    c = np.array(WINCH_C)
    k = c + 9 * np.array([math.cos(crank_ang), math.sin(crank_ang)])
    st['extra'].append(L([c, k], 1.8, (222, 196, 150), order=33, z=0.05, shadow=2))
    st['extra'].append(L([k, k + [0.01, 0]], 3.4, (172, 52, 38), order=33.1, z=0.05, shadow=2))
    return k


def thimble_item(x, y, order=58):
    a = assets()
    return Item(a.br, x, y, scale=0.45, rot=0, order=order, shadow=2, z=0)


def lantern_hand(info, lit=1.0, side='front', sway=0.0, order=55):
    hp = info['hands'][side]
    return dict(x=hp[0], y=hp[1] + 1, rot=sway, lit=lit, order=order, attach=side)


def macro_thread(st, n, broken=(), breaks=(), snap=None, fall_from=None):
    """Macro view of the moon's thread at the brass hook: strands fray, curl and snap."""
    tremble = 0.0
    nb = len(broken) + sum(1 for _, b in breaks if n >= b)
    hook_rot = 0.0
    if snap is None or n < snap:
        tremble = (0.04 + 0.11 * nb) * (1 if n % 2 else -1)
        hook_rot = tremble * 3
    else:
        k = n - snap
        hook_rot = 9 * math.sin(k * 0.95 + 0.6) * math.exp(-k / 7)
    st['hook_rot'] = hook_rot
    anc = hook_anchor(hook_rot)
    ex = st['extra']
    fz = dict(z=2.2, shadow=4, shk=0.3)
    fr0, fr1 = anc[1] + 26, anc[1] + 33
    reds = [(176, 48, 44), (150, 36, 34), (196, 64, 54)]
    drop = 9 * (n - snap) ** 2 if (snap is not None and n >= snap) else 0.0
    bt = {}
    for i, s in enumerate(broken):
        bt[s] = -100
    for s, b in breaks:
        bt[s] = b
    for s in range(3):
        is_broken = s in bt and n >= bt[s]
        ph = s * 2.1

        def sx(y, off=0.0):
            return anc[0] + 0.85 * math.sin(y * 0.36 + ph) + off
        snapped = snap is not None and n >= snap
        ys_up = np.linspace(anc[1] - 4, fr0 if (is_broken or snapped) else fr1, 14)
        up = [[sx(y), y] for y in ys_up]
        if is_broken or snapped:
            kb = n - (bt[s] if is_broken else snap)
            recoil = 3.5 * math.exp(-kb / 3) * math.sin(kb * 1.4)
            c = np.array(up[-1])
            for j in range(1, 7):
                ang = j * 0.9 + s
                c = c + [math.cos(ang) * (1.6 - j * 0.15), -abs(math.sin(ang)) * 0.9 + 0.4]
                up.append(list(c + [0, -recoil]))
        ex.append(L(up, 0.85, reds[s], order=9.5 + s * 0.01, **fz))
        if snap is None or n < snap + 9:
            off = tremble * 1.2
            if is_broken:
                y0 = fr1
                lo = [[sx(y0) + 0.8 * math.cos(s * 2), y0 - 2]]
                c = np.array(lo[0])
                for j in range(5):
                    c = c + [math.cos(j * 1.1 + s * 2) * 1.2, -0.5]
                    lo.insert(0, list(c))
                lo = lo + [[sx(y, off), y] for y in np.linspace(y0, 330, 24)]
            else:
                lo = [[sx(y, off), y] for y in np.linspace(fr1, 330, 26)]
            lo = [[p[0], p[1] + drop] for p in lo]
            ex.append(L(lo, 0.85, reds[s], order=9.5 + s * 0.01, **fz))
    ex.append(L([[anc[0] - 1.6, anc[1] + 2], [anc[0] + 1.6, anc[1] + 3]], 2.0, (140, 34, 32), order=9.6, **fz))
    # loose fibres (fuzz) at the weak point
    r = rng(5)
    fuzz = 4 + 3 * nb
    for q in range(fuzz):
        a0 = r.random() * 6.28
        p = np.array([anc[0] + r.normal(0, 0.8), fr0 + 3 + r.normal(0, 2)])
        L_ = 1.5 + r.random() * 2.5
        wig = 0.4 * math.sin(n * 0.7 + q)
        ex.append(L([p, p + [math.cos(a0 + wig) * L_, math.sin(a0 + wig) * L_]], 0.16, (230, 130, 120), order=9.7, z=2.2, op=0.9))
    for b in [bb for _, bb in breaks] + ([snap] if snap is not None else []):
        k = n - b
        if 0 <= k < 6:
            r2 = rng(b + 3)
            for q in range(7):
                ang = r2.random() * 2 * math.pi
                d = 2 + k * (2 + r2.random() * 2)
                p = np.array([anc[0], fr0 + 3]) + [math.cos(ang) * d, math.sin(ang) * d + k * 0.8]
                ex.append(L([p, p + [r2.normal(0, 1), r2.normal(0, 1)]], 0.18, (230, 120, 110), order=9.7, z=2.2, op=1 - k / 6))
    st['_dowel_hi'] = True
    for (bx, by, br) in [(880, 150, 16), (1110, 190, 22), (930, 210, 12), (1060, 40, 14), (850, 60, 10), (1135, 110, 9)]:
        st['glows'].append((bx, by, br, (255, 210, 140), 0.28, 1.0))
    return tremble


_SIM17 = None
LIFT0 = 126          # SH17 drawing where the winch starts lifting the moon to the sky
LIFT_LEN = 74        # drawings of reeling


def sim_lift():
    """rope over the brass hook, reeled in by the winch: the moon slides along the cliff top, tips over the
    edge and swings out over the sea while it climbs. Cached per drawing from SH17 drawing LIFT0 on."""
    global _SIM17
    if _SIM17 is not None:
        return _SIM17
    hc = hook_anchor(0)
    start = np.array([LAND[0], LAND[1]])
    L0 = float(np.linalg.norm(start - hc))

    def Lf(k):
        return lerp(L0, 291.0, eio(seg(k, 0, LIFT_LEN)))
    sim = RopeSim(hc, start, MOON_R, Lf, damping=0.9, friction=0.6)
    out = []
    rot = LAND[2]
    for k in range(30 + 120):
        p, touch = sim.step()
        th = math.degrees(math.atan2(p[0] - hc[0], p[1] - hc[1]))
        tgt = LAND[2] if touch else -th
        rot += clamp(tgt - rot, -9, 9)
        out.append((float(p[0]), float(p[1]), rot, eio(seg(k + 1, 0, LIFT_LEN))))
    _SIM17 = out
    return out


def lift_state(k):
    """k = drawings since LIFT0 (SH17 n=126 -> k=0 ; SH18 n=0 -> k=30). Returns pos, rot, progress."""
    s_ = sim_lift()
    x, y, r, u = s_[max(0, min(k, len(s_) - 1))]
    return np.array([x, y]), r, u


def pendulum_pos(n, n0, n1, start, end_len=291.0, decay=20.0, w=0.17, hold_amp=None):
    hc = hook_anchor(0)
    d0 = math.hypot(start[0] - hc[0], start[1] - hc[1])
    th0 = math.degrees(math.atan2(start[0] - hc[0], start[1] - hc[1]))
    u = eio(seg(n, n0, n1))
    dist = lerp(d0, end_len, u)
    k = max(0, n - n0)
    th = th0 * math.cos(w * k) * math.exp(-k / decay) if n >= n0 else th0
    pos = hc + dist * np.array([math.sin(math.radians(th)), math.cos(math.radians(th))])
    return pos, th, u


# ================================================================== SH01 cold open — something is fraying
def sh01(n):
    t = n / D
    st = default_state(t)
    st['hang_thread'] = False
    st['moon']['glow'] = 0.34
    macro_thread(st, n, broken=(), breaks=[(1, 50)])
    cam = Cam(996, 138 - n * 0.06, lerp(6.6, 7.2, n / 77), focus=2.2, dofk=0.75)
    return st, cam, dict(vig=0.55, exposure=1.0), (1.8 if n in (50, 51) else 0.0)


# ================================================================== SH02 the world, the title, a falling bird
def gull_wobble_path(u):
    p0 = np.array([-120.0, 430.0])
    tp = post_top(3)
    p1 = tp + [0, 0]
    x = lerp(p0[0], p1[0], u)
    y = lerp(p0[1], p1[1], u ** 1.4) - 120 * math.sin(math.pi * u) + 18 * math.sin(u * 23)
    return np.array([x, y])


def sh02(n):
    a = assets()
    t = START_T['sh02'] + n / D
    st = default_state(t)
    x, y, r = moon_sway(t)
    st['moon'].update(x=x, y=y, rot=r)
    st['mist'] = 0.6
    u = eio(n / 107)
    cam = Cam(lerp(1185, 1150, u), lerp(645, 610, u), lerp(0.84, 0.92, u), focus=1.6, dofk=0.7)
    # title tag on a red thread
    down = ease(seg(n, 10, 22))
    up = ease(seg(n, 70, 80))
    sy = lerp(-140, 205, down) - 380 * up
    sw = 7 * math.sin((n - 10) * 0.75) * math.exp(-max(0, n - 20) / 9) if n >= 10 else 0
    if sy > -100:
        sc = 1.0 / cam.zoom
        wx = cam.cx + (360 - W / 2) / cam.zoom
        wy = cam.cy + (sy - H / 2) / cam.zoom
        h = wy + rot2([(330 / 2 - 18) * sc, (-86 / 2 + 18) * sc], sw)
        hx = wx + rot2([(330 / 2 - 18) * sc, (-86 / 2 + 18) * sc], sw)[0]
        st['extra'].append(Item(a.series_tag, wx, wy, rot=sw, scale=sc, z=cam.focus, order=100, shadow=10, shk=0.45, tint=(1.0, 0.98, 0.95)))
        st['extra'].append(L([[hx, h[1]], [hx + 30 * sc, cam.cy - H / 2 / cam.zoom - 50]], 1.8 * sc, THREAD_RED, z=cam.focus, order=100.5, shadow=8, shk=0.3))
    # a hurt gull flutters across the sky and drops onto the fence
    if n >= 44:
        uu = seg(n, 44, 104)
        p = gull_wobble_path(uu)
        perched = n >= 104
        st['gull'] = dict(x=p[0], y=p[1], f=1, scale=1.0, flap=None if perched else n * 1.9, broken=True, perched=perched, order=52, key='g')
    return st, cam, dict(vig=0.42), 0.0


# ================================================================== SH03 the mender at work
def sh03(n):
    t = START_T['sh03'] + n / D
    st = default_state(t)
    x, y, r = moon_sway(t)
    st['moon'].update(x=x, y=y, rot=r)
    st['door'] = ease(seg(n, 4, 10)) * (1 - ease(seg(n, 150, 158)))
    st['amb'] = (0.92, 0.93, 0.98)
    tp = post_top(3)
    g = dict(x=tp[0] - 2, y=tp[1] + 1, f=1, scale=1.0, broken=True, perched=True, order=52, key='g',
             head_bob=-8 + 3 * math.sin(n * 0.3))
    kx = None
    kw = None
    if n >= 10:
        kw = walking(n, 12, 40, 2190, 1852, 'walk', brow='worried' if n >= 30 else 'neutral', mouth='line', look=(1, 0))
        kw['f'] = -1
        if 40 <= n < 56:
            kw.update(lean=lerp(0, 8, seg(n, 40, 46)), tilt=10, look=(1.5, -1.5), brow='worried', mouth='frown')
        if 56 <= n < 92:
            # the repair: hands busy at the wing
            wing = np.array([tp[0] - 10, tp[1] - 12])
            kw.update(lean=8, tilt=6, look=(1.5, -0.5), brow='focus', mouth='line')
            _, info = mender_items(assets().mender, n, **kw)
            v = wing - info['shoulder'] + [3 * math.sin(n * 1.7), 2 * math.cos(n * 1.3)]
            kw['armF'] = arm_for2(v, -1, 8)
            kw['armB'] = arm_for2(v + [6, 4], -1, 8)
            if n >= 78:
                g['broken'] = False
                g['mended'] = True
                g['wing_angle'] = 8 + 14 * math.sin((n - 78) * 1.4) * math.exp(-(n - 78) / 6)
        if n >= 92:
            g['broken'] = False
            g['mended'] = True
            kw.update(lean=0, tilt=12, look=(1, -1), brow='up', mouth='smile', eyes='auto')
            if n < 112:
                g['flap'] = None if n < 100 else (n - 100) * 1.6
                g['head_bob'] = 6 * math.sin(n * 0.8)
            else:
                ug = seg(n, 112, 150)
                p = tp + np.array([-420 * ug, -260 * ug - 60 * math.sin(math.pi * ug)])
                g.update(x=p[0], y=p[1], perched=False, flap=n * 1.5, f=-1, head_bob=-6)
                kw.update(armF=150 + 20 * math.sin(n * 1.4), tilt=26, look=(1, -2.5), eyes='happy', mouth='grin')
            if n >= 150:
                kw.update(armF=5, tilt=6, eyes='auto', mouth='smile')
    st['gull'] = g if n < 152 else None
    st['keeper'] = kw
    if n < 10:
        st['keeper'] = None
    u = eio(seg(n, 0, 60))
    cam = Cam(lerp(1890, 1845, u), 648, 3.15, focus=0.0, dofk=0.7)
    return st, cam, dict(vig=0.42), 0.0


# ================================================================== SH04 bedtime
def sh04(n):
    t = START_T['sh04'] + n / D
    st = default_state(t)
    x, y, r = moon_sway(t)
    st['moon'].update(x=x, y=y, rot=r)
    st['amb'] = (0.92, 0.93, 0.98)
    kw = M(1852, 1)
    if n < 16:
        kw.update(armF=lerp(0, 170, ease(seg(n, 0, 6))), armB=lerp(0, 165, ease(seg(n, 0, 6))), eyes='closed', mouth='yawn', tilt=14, lean=-4)
        if n >= 12:
            kw.update(armF=lerp(170, 0, seg(n, 12, 16)), armB=lerp(165, 0, seg(n, 12, 16)))
    elif n < 26:
        kw.update(f=-1, tilt=30, look=(1, -2.5), mouth='smile', eyes='half')
    else:
        kw = walking(n, 26, 58, 1852, 2192, 'walk', swing=12, eyes='half', mouth='line', order=20.2 if n >= 50 else 50)
    st['keeper'] = kw if n < 60 else None
    st['door'] = 1.0 - ease(seg(n, 60, 68))
    st['window'] = 0.0 if n >= 74 else 1.0
    cam = Cam(2010, 612, 1.95, focus=0.0, dofk=0.7)
    return st, cam, dict(vig=0.45), 0.0


# ================================================================== SH05 the fray
def sh05(n):
    t = START_T['sh05'] + n / D
    st = default_state(t)
    st['hang_thread'] = False
    st['moon']['glow'] = 0.32
    st['window'] = 0.0
    macro_thread(st, n, broken=(1,), breaks=[(0, 14), (2, 30)], snap=46)
    if n >= 46:
        st['moon']['y'] = MOON_HANG[1] + 7 * (n - 46) ** 2
    cam = Cam(996, 128, lerp(5.6, 6.1, n / 71), focus=2.2, dofk=0.75)
    return st, cam, dict(vig=0.5), (2.2 if n in (46, 47) else 0.0)


# ================================================================== SH06 the fall
def sh06(n):
    a = assets()
    t = START_T['sh06'] + n / D
    st = default_state(t)
    st['hang_thread'] = False
    st['window'] = 0.0
    m = st['moon']
    m.update(order=16.5)
    SPL = 8
    if n < SPL:
        m['y'] = 470 + (945 - 470) * (n / SPL) ** 2
        m['x'] = 992 + n * 1.5
        m['rot'] = 4.5 * n
        m['z'] = lerp(2.2, 1.6, n / SPL)
    else:
        k = n - SPL
        m['x'] = 1004 + k * 1.2
        m['y'] = 978 + 10 * math.sin(k * 0.55) * math.exp(-k / 14) - 6 * math.exp(-k / 2)
        m['rot'] = 36 + 6 * math.sin(k * 0.45) * math.exp(-k / 12)
        m['z'] = 1.6
        m['wet'] = clamp(k / 6)
    dark = ease(seg(n, SPL + 2, SPL + 24))
    m['bright'] = lerp(1.0, 0.55, dark)
    m['glow'] = lerp(0.30, 0.12, dark)
    st['amb'] = lerp(AMB_BRIGHT, AMB_DARK, dark)
    st['stars_lit'] = [lerp(1.0, 0.1, ease(seg(n, SPL + 2 + i, SPL + 14 + i))) for i in range(len(STARS))]
    st['mist'] = lerp(0.6, 0.9, dark)
    tp = moon_top(m)
    trail = [tp]
    for j in range(1, 8):
        trail.append(tp + [3 * math.sin(j * 0.9 + n * 0.8), -j * 7 * (1 if n < SPL else 0.3)])
    st['extra'].append(L(trail, 1.1, THREAD_RED, z=m['z'], order=16.49, shadow=3))
    hr = 6 * math.sin((n + 13) * 0.9) * math.exp(-(n + 13) / 9)
    st['hook_rot'] = hr
    stub_thread(st, hr)
    if SPL <= n < SPL + 7:
        k = n - SPL
        sy = [0.35, 0.9, 1.1, 0.95, 0.7, 0.45, 0.2][k]
        it = Item(a.crown, 1000, 958, scale=sy, z=1.6, order=16.8, shadow=4, shk=0.3, op=1.0 if k < 5 else 0.6)
        it.sx = (1.0 + k * 0.08) / sy
        st['extra'].append(it)
    if SPL <= n < SPL + 16:
        k = n - SPL
        r = rng(77)
        for q in range(12):
            vx = r.normal(0, 7)
            vy = -(18 + r.random() * 16)
            xx = 1000 + r.normal(0, 30) + vx * k
            yy = 948 + vy * k + 2.6 * k * k
            if yy < 990:
                st['extra'].append(Item(a.splash[q], xx, yy, rot=k * 25 * (1 if q % 2 else -1), z=1.4, order=85, shadow=5, shk=0.3, boil=0.3, key=f'dr{q}'))
    cam = Cam(1180, 640, 0.95, focus=1.4, dofk=0.65)
    return st, cam, dict(vig=0.45, exposure=lerp(1.0, 1.12, dark)), (1.6 if n in (SPL, SPL + 1) else 0.0)


# ================================================================== SH07 the mender wakes
def sh07a(n):
    t = START_T['sh07a'] + n / D
    st = night(t)
    st['window'] = 0.0 if n < 10 else (0.2 if n in (11, 13) else 1.0)
    st['door'] = ease(seg(n, 18, 25))
    if n >= 24:
        kw = walking(n, 24, 32, 2194, 2150, 'walk', eyes='half', mouth='line', look=(0.5, 0.5), tilt=-4)
        if 30 <= n < 40:
            kw.update(armB=150 + 10 * math.sin(n * 2.2), eyes='closed')    # rubs an eye
        if 40 <= n < 48:
            kw.update(mouth='yawn', eyes='closed', armF=40, tilt=12)
        if n >= 48:
            kw.update(tilt=lerp(0, 30, ease(seg(n, 48, 54))), look=(1, -2.5), eyes='half')
        st['keeper'] = kw
        info = info_of(st, n)
        st['lantern'] = lantern_hand(info, 1.0, 'front', 2 * math.sin(n * 0.5))
    cam = Cam(2130, 630, 2.6, focus=0.0, dofk=0.7)
    return st, cam, dict(vig=0.48, exposure=1.08), 0.0


def sh07b(n):
    t = START_T['sh07b'] + n / D
    st = night(t)
    st['extra'] = []
    hr = 3 * math.sin(n * 0.5)
    st['hook_rot'] = hr
    stub_thread(st, hr)
    cam = Cam(998, 170, 3.1, focus=2.2, dofk=0.6)
    return st, cam, dict(vig=0.55, exposure=1.15), 0.0


def sh07c(n):
    t = START_T['sh07c'] + n / D
    st = night(t)
    st['window'] = 1.0
    st['door'] = 1.0
    kw = M(2150, -1, tilt=30, look=(1, -2.5), eyes='half')
    if n >= 6:
        kw.update(eyes='wide', brow='up', mouth='o')
    if 7 <= n < 12:
        kw.update(hop=[0, 6, 9, 6, 2][n - 7], armF=110, armB=100)
        kw['cap'] = 'on'
        kw['cap_tilt'] = -8 if n < 10 else 0
    if 12 <= n < 24:
        kw.update(f=-1 if (n // 3) % 2 == 0 else 1, tilt=8, look=(1.5, 0))
    if 24 <= n < 32:
        kw.update(f=-1, tilt=-22, look=(1.5, 2.5), brow='worried', mouth='o')
    if n >= 32:
        kw.update(walking(n, 32, 54, 2150, 1700, 'run', brow='worried', mouth='o', tilt=0, eyes='wide'))
    st['keeper'] = kw
    info = info_of(st, n)
    st['lantern'] = lantern_hand(info, 1.0, 'back', 6 * math.sin(n * 0.9))
    st['lantern']['order'] = 45
    cam = Cam(2120, 632, 3.3, focus=0.0, dofk=0.75)
    return st, cam, dict(vig=0.5, exposure=1.1), 0.0


# ================================================================== SH08 the moon below
def sh08(n):
    t = START_T['sh08'] + n / D
    st = night(t)
    st['window'] = 1.0
    st['door'] = 1.0
    kw = walking(n, 0, 14, 1760, 1612, 'run', brow='worried', mouth='o', look=(1.5, 2.5))
    if n >= 14:
        kw.update(lean=-12 if n < 17 else 0, tilt=-28 if n >= 16 else 0)
    st['keeper'] = kw
    info = info_of(st, n)
    st['lantern'] = lantern_hand(info, 1.0, 'front', 4 * math.sin(n * 0.7))
    cam = Cam(lerp(1360, 1345, n / 47), lerp(850, 862, n / 47), 1.62, focus=1.0, dofk=0.6)
    return st, cam, dict(vig=0.5, exposure=1.12), 0.0


# ================================================================== SH09 first attempt: too short — and the cap
KX9 = 1672.0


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


def sh09(n):
    t = START_T['sh09'] + n / D
    st = night(t)
    st['window'] = 1.0
    st['door'] = 1.0
    m = st['moon']
    kw = M(KX9, -1, tilt=-14, look=(1.5, 1.5), brow='worried', mouth='line')
    st['keeper'] = kw
    st['lantern'] = dict(x=LANT[0], y=LANT[1], lit=1.0, order=34, rot=2 * math.sin(n * 0.5))
    if n < 6:
        kw['armF'] = lerp(60, 120, n / 5)
        info = info_of(st, n)
        st['lantern'] = lantern_hand(info, 1.0) if n < 5 else st['lantern']
    rod = None
    line = None
    if n < 10:
        if n < 8:
            st['extra'] += rod_items((1706, 701), -76, 92, order=31)[0]
        else:
            kw['armF'] = 60
            rod = (lerp(250, 205, seg(n, 8, 10)), 0)
    elif n < 30:
        if n < 18:
            u = ease(seg(n, 10, 16))
            kw.update(armF=lerp(60, 165, u), lean=lerp(0, -10, u), brow='focus')
            rod = (lerp(205, 285, u), 0)
        elif n < 21:
            u = seg(n, 18, 20)
            kw.update(armF=lerp(165, 70, u), lean=lerp(-10, 10, u), brow='focus')
            rod = (lerp(285, 200, u), 0)
        else:
            kw.update(armF=70, lean=4, brow='focus')
            rod = (200, 0)
        if n >= 19:
            line = ('flight', seg(n, 19, 27), (1480, 960), 90)
    elif n < 40:
        # it lands short. frown. reel in fast
        kw.update(armF=64 + 14 * math.sin(n * 2.1), brow='angry', mouth='frown')
        rod = (205, 0)
        u = seg(n, 30, 40)
        line = ('pt', None, np.array([1480, 960]) + (np.array([1560, 700]) - [1480, 960]) * u)
    elif n < 56:
        # second cast, all the strength he has
        if n < 48:
            u = ease(seg(n, 40, 47))
            kw.update(armF=lerp(64, 178, u), lean=lerp(0, -16, u), brow='angry', mouth='grin', eyes='closed')
            rod = (lerp(205, 300, u), 0)
        else:
            u = seg(n, 48, 50)
            kw.update(armF=lerp(178, 150, u), lean=-12, brow='angry', mouth='grin')
            rod = (lerp(300, 320, u), 0)
    if n >= 48:
        # the hook flicks backward — and snags his own cap
        if n >= 50:
            kw['cap'] = None
        if n < 80:
            kw.update(armF=150, lean=-6, tilt=34, look=(0.5, -3), eyes='wide', brow='up', mouth='o')
            rod = (300 + 6 * math.sin(n * 0.6), 0)
        elif n < 96:
            kw.update(armF=lerp(150, 175, seg(n, 80, 86)), armB=lerp(0, 170, seg(n, 84, 90)), tilt=30, look=(0.5, -3), eyes='open', brow='angry', mouth='wobble')
            rod = (300, 0)
        else:
            kw['cap'] = 'on'
            kw.update(armF=lerp(150, 40, seg(n, 96, 100)), armB=lerp(170, 0, seg(n, 96, 100)), tilt=6 * math.sin(n * 1.3) if n < 108 else 0,
                      brow='angry', mouth='frown', eyes='auto')
            rod = (220, 0)
            if n >= 110:
                kw.update(brow='up', eyes='wide', mouth='o', tilt=-4, look=(-1, 0))
            if n >= 116:
                kw.update(walking(n, 115, 131, KX9, 2060, 'run', brow='focus', mouth='grin', eyes='open', tilt=0))
                rod = None
                st['extra'] += rod_items((1660, 702), -6, 66, order=58)[0]
    tip = None
    if rod is not None:
        ang, bend = rod
        tip, info = rod_hold(st, n, ang, bend, None)
    if tip is not None and line is not None:
        if line[0] == 'flight':
            p = flight(tip, line[2], line[1], line[3])
            st['extra'].append(L([tip, p], 0.7, (232, 230, 220), order=57.8, op=0.85, shadow=3, shk=0.2))
        else:
            st['extra'].append(L([tip, line[2]], 0.7, (232, 230, 220), order=57.8, op=0.85, shadow=3, shk=0.2))
    if n >= 50 and n < 96 and tip is not None:
        # cap dangling from the line
        k = n - 50
        if n < 84:
            sw = 26 * math.sin(k * 0.55) * math.exp(-k / 18)
            cp = tip + rot2([0, 30], sw)
            if n < 54:
                info = info_of(st, n)
                cp = info['head'] + (cp - info['head']) * seg(n, 50, 54)
        else:
            info = info_of(st, n)
            cp = info['hands']['front'] + [0, -6]
        st['extra'].append(L([tip, cp], 0.7, (232, 230, 220), order=57.8, op=0.85, shadow=3, shk=0.2))
        st['extra'][-1].attach = 'front'
        crot = 170 + 15 * math.sin(n * 0.5)
        off = rot2([4.0 * 0.72, 30.0 * 0.72], crot - 180)        # cap's visual centre sits ~30 units from its pivot
        cap_d = {'x': cp[0] - off[0], 'y': cp[1] - off[1] + 6, 'rot': crot, 'f': -1, 'order': 57.9}
        ci, _ = mender_items(assets().mender, n, **dict(kw, cap=cap_d))
        capi = [q for q in ci if q.sprite is assets().mender['cap']]
        for q in capi:
            q.attach = 'front'
        st['extra'] += capi
    if n >= 21 and n < 30:
        pass
    if n == 27 or n == 28:
        st['extra'].append(Item(assets().splash[2], 1480, 950 - (n - 27) * 6, scale=0.8, z=0.5, order=85, shadow=3))
    cam = Cam(1505, 835, 1.85, focus=0.3, dofk=0.6)
    return st, cam, dict(vig=0.45, exposure=1.1), 0.0


# ================================================================== SH10 second attempt: the catch — and the snap
def sh10(n):
    a = assets()
    t = START_T['sh10'] + n / D
    st = night(t)
    st['window'] = 1.0
    st['door'] = 1.0
    m = st['moon']
    st['lantern'] = dict(x=LANT[0], y=LANT[1], lit=1.0, order=34, rot=2 * math.sin(n * 0.5))
    st['spool_pos'] = None
    kw = M(KX9, -1, tilt=-14, look=(1.5, 1.5), brow='focus', mouth='line')
    st['keeper'] = kw
    rod = None
    line = None
    if n < 14:
        kw.update(walking(n, 0, 13, 1930, KX9, 'run', mouth='grin'))
        kw['armF'] = 70
        info = info_of(st, n)
        hp = info['hands']['front']
        st['spool_pos'] = (hp[0], hp[1] + 14, 0, 57)
        st['spool_attach'] = 'front'
    elif n < 24:
        kw.update(armF=60 + 10 * math.sin(n * 2.4), armB=50 - 10 * math.sin(n * 2.4), tilt=-20, look=(1.5, 2))
        st['spool_pos'] = (1692, 702, 0, 49)
        st['extra'] += rod_items((1660, 702), -6, 66, order=58)[0]
        st['extra'].append(L(sag_line((1686, 682), (1660, 698), 3, 6), 0.8, (232, 230, 220), order=58.5, op=0.85))
    else:
        st['spool_pos'] = (1692, 702, 12 * (n - 24) if n < 40 else 0, 49)
        if n < 30:
            u = ease(seg(n, 24, 28))
            kw.update(armF=lerp(60, 170, u), lean=lerp(0, -10, u))
            rod = (lerp(205, 290, u), 0)
        elif n < 33:
            u = seg(n, 30, 32)
            kw.update(armF=lerp(170, 70, u), lean=lerp(-10, 10, u))
            rod = (lerp(290, 200, u), 0)
            line = ('flight', 0.0)
        elif n < 46:
            kw.update(armF=70 + (5 if n % 3 == 0 and n >= 40 else 0), lean=4)
            rod = (200, 0)
            line = ('flight', seg(n, 31, 40))
        else:
            line = ('moon', None)
            rod = (210, 0)
            kw.update(brow='up', mouth='smile', eyes='wide') if n < 50 else None
    if n >= 50 and n < 72:
        # he reels; the moon is heavy; he is dragged toward the edge
        u = seg(n, 50, 70)
        kw.update(skid=True, x=lerp(KX9, 1618, ease(u)), lean=-18, thighF=24, kneeF=4, thighB=-18, kneeB=22, armF=70 + 10 * math.sin(n * 2.5),
                  brow='angry', mouth='grin', eyes='closed' if n % 6 < 3 else 'open', tilt=-8)
        m['y'] = MOON_W[1] - 40 * ease(u)
        m['x'] = MOON_W[0] + 30 * ease(u)
        rod = (210 + 25 * u, 2.5 + 3 * u)
    tip = None
    if n >= 72:
        # CRACK — the rod snaps; the moon falls back; he lands on his bottom
        k = n - 72
        kw.update(x=1626, sit=1.0, thighF=78, kneeF=74, thighB=72, kneeB=70, lean=-10 if k < 4 else 6, armF=60, armB=20,
                  eyes='wide' if k < 10 else 'open', brow='up' if k < 10 else 'sad', mouth='o' if k < 10 else 'frown', tilt=-10 if k < 10 else -20,
                  look=(0.5, 1.5) if k >= 10 else (1, 0))
        m['y'] = MOON_W[1] - 40 + min(1, k / 3) * 40 + (5 * math.sin(k * 0.6) * math.exp(-k / 8) if k > 3 else 0)
        m['x'] = MOON_W[0] + 30
        info = info_of(st, n)
        hp = info['hands']['front']
        base_dir = np.array([math.cos(math.radians(220)), math.sin(math.radians(220))])
        st['extra'].append(L([hp, hp + base_dir * 34], 2.6, (112, 78, 48), order=58, shadow=3))
        st['extra'].append(Item(a.reel, *(hp + base_dir * 9), order=58.1, shadow=2))
        # the snapped tip flies after the moon
        tp0 = hp + base_dir * 34
        tp = tp0 + np.array([-18 * k, -26 * k + 3.2 * k * k])
        if tp[1] < 1000:
            st['extra'].append(L([tp, tp + base_dir * 32 + [0, 3]], 1.6, (126, 88, 54), order=58, shadow=3))
            st['extra'].append(L([tp + base_dir * 32, moon_top(m)], 0.7, (232, 230, 220), order=57.8, op=0.8))
        st['extra'].append(L(sag_line(hp + base_dir * 34, tp0 + [-10, 30], 4, 6), 0.7, (232, 230, 220), order=57.8, op=0.7))
        if 0 <= k < 3:
            for q in range(5):
                r = rng(q)
                p = tp0 + [r.normal(0, 4) + k * r.normal(0, 6), -k * 5 + r.normal(0, 4)]
                st['extra'].append(L([p, p + [r.normal(0, 3), r.normal(0, 3)]], 0.9, (196, 150, 100), order=59))
        if 3 <= k < 10:
            sy = [0.4, 0.8, 0.9, 0.7, 0.5, 0.35, 0.2][k - 3]
            it = Item(a.crown, m['x'], 958, scale=sy, z=1.6, order=16.8, shadow=4, op=0.9)
            st['extra'].append(it)
        if k > 20:
            kw['lean'] = 10
            kw['tilt'] = -24
            kw['armF'] = 40
    elif rod is not None:
        ang, bend = rod
        tip, info = rod_hold(st, n, ang, bend, None)
        if line is not None:
            if line[0] == 'flight':
                cp = moon_top(m)
                p = flight(tip, cp, line[1], 220) if line[1] > 0 else tip + [-4, 6]
                st['extra'].append(L([tip, p], 0.7, (232, 230, 220), order=57.8, op=0.85, shadow=3))
            else:
                st['extra'].append(L([tip, moon_top(m)], 0.7, (232, 230, 220), order=57.8, op=0.85, shadow=3))
        if n >= 24:
            st['extra'].append(L(sag_line((1692, 686), info['hands']['front'], 5, 8), 0.7, (232, 230, 220), order=57.7, op=0.8))
    cam = Cam(1505, 835, 1.85, focus=0.3, dofk=0.6)
    return st, cam, dict(vig=0.45, exposure=1.1), (2.0 if n in (72, 73) else 0.0)


# ================================================================== SH11 the gull comes back
def sh11(n):
    a = assets()
    t = START_T['sh11'] + n / D
    st = night(t)
    st['window'] = 1.0
    st['door'] = 1.0
    st['lantern'] = dict(x=LANT[0], y=LANT[1], lit=1.0, order=34, rot=2 * math.sin(n * 0.5))
    st['spool_pos'] = (1692, 702, 0, 49)
    sitpose = dict(sit=1.0, thighF=78, kneeF=74, thighB=72, kneeB=70)
    kw = M(1626, -1, lean=10, tilt=-24, look=(0.5, 1.5), brow='sad', mouth='frown', armF=40, armB=10, bob=1.5 * math.sin(n * 0.35), **sitpose)
    st['keeper'] = kw
    if 14 <= n < 22:
        kw.update(bob=-2.5, eyes='closed')       # a sigh
    # broken rod pieces on the ground
    st['extra'].append(L([[1600, 702], [1634, 699]], 2.6, (112, 78, 48), order=60, shadow=2))
    st['extra'].append(Item(a.reel, 1607, 700, order=60.1, shadow=2))
    line_end = np.array([1582.0, 704.0])
    g = None
    if n >= 24:
        if n < 44:
            u = ease(seg(n, 24, 44))
            p = np.array([1180, 420]) + (np.array([1590, 700]) - [1180, 420]) * u + [0, -60 * math.sin(math.pi * u)]
            g = dict(x=p[0], y=p[1], f=1, flap=n * 1.6, perched=False, mended=True, order=56, key='g')
            if n >= 42:
                g.update(perched=True, flap=None, wing_angle=30 - (n - 42) * 10)
        else:
            g = dict(x=1590, y=700, f=1, perched=True, mended=True, order=56, key='g', head_bob=4 * math.sin(n * 0.7))
            kw.update(tilt=-6, look=(1.5, 1), brow='neutral', mouth='line')
            if n >= 50:
                kw.update(mouth='smile')
            if n >= 58:
                # the gull takes the loose line in its beak and lifts off with it
                g.update(f=-1, head_bob=-20 if n < 62 else 0)
                if n >= 62:
                    u = ease(seg(n, 62, 80))
                    p = np.array([1590, 700]) + np.array([-70, -90]) * u
                    g.update(x=p[0], y=p[1] + 4 * math.sin(n * 1.2), perched=False, flap=n * 1.7)
                gi = ginfo_of(dict(gull=g), n)
                line_end = gi['beak']
                kw.update(tilt=lerp(-6, 18, seg(n, 62, 76)), look=(1, -1.5))
            if n >= 80:
                kw.update(eyes='wide', brow='up', mouth='o')
            if n >= 86:
                kw.update(mouth='grin', eyes='happy' if n < 92 else 'open', f=1 if 92 <= n < 98 else -1, look=(1.5, 0.5), tilt=0)
            if n >= 98:
                u = seg(n, 98, 106)
                kw.update(sit=lerp(1, 0, u), thighF=lerp(78, 0, u), kneeF=lerp(74, 0, u), thighB=lerp(72, 0, u), kneeB=lerp(70, 0, u),
                          lean=0, brow='focus', mouth='grin', armF=90, f=1)
    st['gull'] = g
    lift_ = clamp((700 - line_end[1]) / 40.0)          # a line lying on the ground has no sag below the ground
    st['extra'].append(L(sag_line([1634, 699], line_end, 8 * lift_, 14), 0.7, (232, 230, 220), order=57.8, op=0.85, shadow=2))
    cam = Cam(lerp(1650, 1636, n / 107), 655, lerp(3.1, 3.35, n / 107), focus=0.0, dofk=0.7)
    return st, cam, dict(vig=0.5, exposure=1.1), 0.0


# ================================================================== SH12 building the winch
def sh12(n):
    a = assets()
    t = START_T['sh12'] + n / D
    st = night(t)
    st['window'] = 1.0
    st['door'] = 1.0
    st['lantern'] = dict(x=LANT[0], y=LANT[1], lit=1.0, order=34, rot=2 * math.sin(n * 0.5))
    kw = M(1700, 1, brow='focus', mouth='line')
    st['keeper'] = kw
    gbeak = None
    g = dict(x=1640 + 20 * math.sin(n * 0.2), y=560 + 6 * math.sin(n * 0.9), f=1, flap=n * 1.7, perched=False, mended=True, order=56, key='g')
    if n < 22:
        u = seg(n, 0, 20)
        kw.update(walking(n, 0, 20, 1760, KXW, 'walk', swing=10, brow='focus', mouth='line'))
        kw['armF'] = 70
        info = info_of(st, n)
        hp = info['hands']['front']
        st['spool_pos'] = (hp[0], hp[1] + 14, 0, 57)
        st['spool_attach'] = 'front'
        g.update(x=lerp(1640, 1880, u), y=560)
    elif n < 34:
        u = ease(seg(n, 22, 32))
        kw.update(x=KXW, f=-1, armF=lerp(60, 90, u), tilt=-8, look=(1.5, 1))
        info = info_of(st, n)
        hp = info['hands']['front']
        st['spool_pos'] = (lerp(hp[0], WINCH[0], u), lerp(hp[1] + 14, WINCH[1], u), 0, 57 if u < 1 else 31.5)
        g.update(x=1880, y=560)
    else:
        kw.update(x=KXW, f=-1, tilt=-6, look=(1.5, 1))
        ang = 0.0
        if n >= 34:
            info = info_of(st, n)
        if 34 <= n < 46:
            # a matchstick crank
            kw.update(armF=80 + 6 * math.sin(n * 2.0))
            if n >= 40:
                winch_items(st, n, 0.0)
            else:
                st['spool_pos'] = (WINCH[0], WINCH[1], 0, 31.5)
                hp = info_of(st, n)['hands']['front']
                st['extra'].append(L([hp, hp + [-10, -4]], 1.8, (222, 196, 150), order=58))
            g.update(x=1880, y=560)
        elif n < 58:
            winch_items(st, n, 0.0)
            kw.update(armF=70 + 8 * math.sin(n * 2.4), armB=60 - 8 * math.sin(n * 2.4), mouth='smile')
            g.update(x=lerp(1880, 1905, seg(n, 46, 50)), y=lerp(560, 640, seg(n, 46, 50)), flap=n * 1.9)
        else:
            winch_items(st, n, 0.0)
            u = ease(seg(n, 58, 74))
            g.update(x=lerp(1905, 1480, u), y=lerp(640, 520, u) - 40 * math.sin(math.pi * u), f=-1, flap=n * 1.8)
            kw.update(armF=lerp(60, 165, seg(n, 72, 80)), tilt=14, look=(1, -1), eyes='open', mouth='line')   # shading his eyes
            if n >= 80:
                kw.update(armF=165, thighF=6 * math.sin(n * 1.4) if 88 <= n < 104 else 0, kneeF=0, thighB=0, kneeB=0)
            if n >= 104:
                kw.update(armF=lerp(165, 80, seg(n, 104, 108)), eyes='wide', brow='up', mouth='grin', hop=4 if n in (106, 107) else 0)
        gi = ginfo_of(dict(gull=g), n)
        gbeak = gi['beak']
        if n >= 46:
            far = gbeak if n < 74 else np.array([1300.0, 520.0])
            taut = n >= 104
            st['extra'].append(L(sag_line(WINCH_C, far, 0 if taut else 10, 16), 0.7, (232, 230, 220), order=57.8, op=0.85, shadow=3))
    st['gull'] = g if n < 74 else None
    cam = Cam(lerp(1880, 1860, n / 119), 630, 2.6, focus=0.0, dofk=0.7)
    return st, cam, dict(vig=0.48, exposure=1.1), 0.0


VIS_EXEMPT = [   # (shot, first, last, who, reason) — only excuses offscreen/cut-off, never hidden/out-of-focus
    ('sh02', 0, 52, 'gull', 'gull flies in from the left edge of the wide establishing shot'),
    ('sh03', 120, 155, 'gull', 'gull loops up out of frame while the mender waves, then glides back'),
    ('sh07c', 44, 53, 'mender', 'mender walks in through the door; shot holds on the house'),
    ('sh09', 125, 131, 'mender', 'mender exits frame at the end of the shot'),
    ('sh11', 20, 36, 'gull', 'gull flies in from the left edge'),
    ('sh12', 68, 80, 'gull', 'gull exits top-left carrying the thread'),
    ('sh12b', 0, 47, 'gull', 'gull enters/exits the sea shot carrying the thread'),
    ('sh15', 14, 36, 'gull', 'quick close-up on the needle prick frames the gull out; it is back on the wide'),
]


def sh12b(n):
    t = START_T['sh12b'] + n / D
    st = night(t)
    m = st['moon']
    loop = moon_top(m)
    if n < 22:
        u = ease(seg(n, 0, 22))
        p = np.array([1520.0, 700.0]) + (loop + [6, -26] - [1520, 700]) * u
        g = dict(x=p[0], y=p[1], f=-1, flap=n * 1.8, perched=False, mended=True, order=40, key='g', z=1.6)
    elif n < 30:
        g = dict(x=loop[0] + 4, y=loop[1] - 22 + (n - 22), f=-1, flap=n * 2.2, perched=False, mended=True, order=40, key='g', head_bob=-25, z=1.6)
    else:
        u = ease(seg(n, 30, 47))
        p = loop + [4, -14] + np.array([260, -220]) * u
        g = dict(x=p[0], y=p[1], f=1, flap=n * 1.8, perched=False, mended=True, order=40, key='g', z=1.6)
    st['gull'] = g
    gi = ginfo_of(st, n)
    far = np.array([1700.0, 420.0])
    if n < 28:
        st['extra'].append(L(sag_line(gi['beak'], far, 14, 12), 0.7, (232, 230, 220), order=39, op=0.85))
    else:
        st['extra'].append(L([loop, far], 0.7, (232, 230, 220), order=39, op=0.9))
        st['extra'].append(Item(assets().reel, loop[0], loop[1] - 2, scale=0.45, order=39.5, shadow=1))
    cam = Cam(1360, 880, 2.4, focus=1.6, dofk=0.6)
    return st, cam, dict(vig=0.5, exposure=1.15), 0.0


# ================================================================== SH13 cranking the moon out of the sea
_SIM13 = None
EDGE = (1572.0, 705.0)


def sim13():
    """winch reels the line in; the line bends over the cliff edge; the moon floats, is dragged up the face,
    over the edge and along the top to the fence. Cached list per drawing: (x, y, rot)."""
    global _SIM13
    if _SIM13 is not None:
        return _SIM13
    start = np.array([MOON_W[0], MOON_W[1]])
    L0 = np.linalg.norm(np.array(WINCH_C) - EDGE) + np.linalg.norm(np.array(EDGE) - start)
    L1 = float(np.linalg.norm(np.array(WINCH_C) - [LAND[0], LAND[1] + 4]))

    def Lf(k):
        return lerp(L0, L1, eio(seg(k, 6, 100)))
    sim = RopeSim(WINCH_C, start, MOON_R, Lf, damping=2.4, friction=0.7, pulley=EDGE, water_y=MOON_W[1])
    out = []
    rot = 30.0
    for k in range(132):
        p, touch = sim.step()
        # tilt: level-ish while dragged, settles to the resting lean against the fence
        if p[0] < EDGE[0] - 60:
            tgt = lerp(30, 0, clamp((MOON_W[1] - p[1]) / 200))
        elif p[0] < LAND[0] - 60:
            tgt = -18
        else:
            tgt = LAND[2]
        rot += clamp(tgt - rot, -5, 5)
        out.append((float(p[0]), float(p[1]), rot))
    _SIM13 = out
    return out


def moon_path13(u):
    p0 = np.array([MOON_W[0], MOON_W[1]])
    p1 = np.array([1430.0, 790.0])
    p2 = np.array([1600.0, 566.0])
    p3 = np.array([LAND[0], LAND[1]])
    if u < 0.45:
        v = u / 0.45
        return p0 + (p1 - p0) * ease(v), lerp(30, 0, v)
    if u < 0.75:
        v = (u - 0.45) / 0.3
        c = np.array([1572.0, 705.0])
        a0 = math.atan2(p1[1] - c[1], p1[0] - c[0])
        a1 = math.atan2(p2[1] - c[1], p2[0] - c[0])
        rr = lerp(np.linalg.norm(p1 - c), np.linalg.norm(p2 - c), v)
        aa = lerp(a0, a1, ease(v))
        return c + rr * np.array([math.cos(aa), math.sin(aa)]), lerp(0, -40, v)
    v = (u - 0.75) / 0.25
    p = p2 + (p3 - p2) * ease(v)
    return p, lerp(-40, LAND[2], ease(v))


def sh13(n):
    t = START_T['sh13'] + n / D
    st = night(t)
    st['window'] = 1.0
    st['door'] = 1.0
    st['lantern'] = dict(x=LANT[0], y=LANT[1], lit=1.0, order=34, rot=2 * math.sin(n * 0.5))
    m = st['moon']
    u = seg(n, 6, 100)
    crank = n * 0.9 if 6 <= n < 100 else 0.0
    k = winch_items(st, n, crank)
    kw = M(KXW, -1, lean=-8, brow='angry', mouth='grin', tilt=-4, look=(1.5, 0.5))
    if 6 <= n < 100:
        info = info_of(dict(keeper=kw), n)
        v = np.array(k) - info['shoulder']
        kw['armF'] = arm_for2(v, -1, -8)
        kw['armB'] = kw['armF'] + 10
        kw['eyes'] = 'closed' if (n // 5) % 3 == 0 else 'open'
    mx, my, mrot = sim13()[n]
    out_of_water = my < MOON_W[1] - 60
    m.update(x=mx, y=my, rot=mrot, order=40 if out_of_water else 16.5, z=0.0 if out_of_water else 1.6, wet=1 - 0.7 * u,
             bright=lerp(0.55, 0.62, u), shadow=4)
    if n >= 100:
        kk = n - 100
        m.update(order=40, z=0.0, wet=0.3, bright=0.62)
        kw.update(sit=1.0 if kk >= 2 else 0, thighF=78, kneeF=74, thighB=72, kneeB=70, lean=-12, armF=40, armB=30,
                  eyes='happy' if kk > 6 else 'wide', mouth='grin', brow='up', x=KXW + 6)
    st['keeper'] = kw
    st['moon']['state'] = 'torn'
    tp = moon_top(m)
    rope = rope_points(WINCH_C, EDGE, tp)
    st['extra'].append(L(rope if n < 100 else sag_line(WINCH_C, tp, 18, 14), 0.7, (232, 230, 220), order=57.8, op=0.9, shadow=3))
    # the gull hauls on the line too — always above the rope, never inside the ground

    def gull_at(k):
        mx_, my_, mr_ = sim13()[min(k, 131)]
        tp_ = np.array([mx_, my_]) + rot2([0, -136], mr_)
        q = tp_ + np.array([70.0, -70.0])               # just above the moon's loop, on the winch side
        if q[0] >= 1560:
            q[1] = min(q[1], 704 - 60)
        return q
    gp = gull_at(n) + [0, 6 * math.sin(n * 0.9)]
    gdir = 1 if gull_at(n + 1)[0] >= gull_at(n)[0] else -1
    if n >= 100:
        kk = n - 100
        gdir = -1 if kk <= 8 else 1
        gp = tp + [0, -12] if kk > 8 else gp + (tp + [0, -12] - gp) * kk / 8
    st['gull'] = dict(x=gp[0], y=gp[1], f=gdir, flap=n * 1.9 if n < 108 else None, perched=n >= 108, mended=True, order=56, key='g')
    # drips
    if 8 <= n < 70:
        a = assets()
        r = rng(n)
        for q in range(3):
            kq = (n + q * 3) % 9
            st['extra'].append(Item(a.splash[q + 3], m['x'] + r.normal(0, 40), m['y'] + 120 + kq * kq * 2.5, scale=0.6, z=0.3, order=41, shadow=3, op=0.9, key=f'drip{q}', boil=0.3))
    cam = Cam(lerp(1640, 1680, n / 131), lerp(720, 690, n / 131), lerp(1.45, 1.55, n / 131), focus=0.3, dofk=0.6)
    return st, cam, dict(vig=0.45, exposure=1.1), (1.8 if n in (100, 101) else 0.0)


# ================================================================== SH14 the wounded moon
def sh14(n):
    t = START_T['sh14'] + n / D
    st = night(t)
    st['window'] = 1.0
    st['door'] = 1.0
    st['lantern'] = dict(x=LANT[0], y=LANT[1], lit=1.0, order=34, rot=2 * math.sin(n * 0.5))
    winch_items(st, n, 0.0)
    m = st['moon']
    flick = 0.08 + 0.04 * (math.sin(n * 1.7) > 0.6)
    touch = math.exp(-((n - 44) / 5.0) ** 2) if n >= 36 else 0
    m.update(x=LAND[0], y=LAND[1], rot=LAND[2], order=40, z=0.0, wet=0.3, bright=0.58 + 0.25 * touch, glow=flick + 0.22 * touch, state='torn', shadow=4)
    kw = M(1975, -1, brow='sad', mouth='frown', tilt=4, look=(1.5, 0))
    if n < 16:
        kw.update(walking(n, 0, 16, 2010, 1958, 'walk', swing=10, brow='sad', mouth='frown', tilt=4, look=(1.5, 0)))
    else:
        kw['x'] = 1958
        if 30 <= n < 60:
            info = info_of(dict(keeper=kw), n)
            target = np.array([1922.0, 610.0])
            v = target - info['shoulder']
            kw['armF'] = arm_for2(v, -1, 0) * ease(seg(n, 30, 38))
            kw.update(lean=6, eyes='half', brow='worried')
        if 60 <= n < 70:
            kw.update(eyes='closed', brow='sad', tilt=-10)
        if n >= 70:
            kw.update(eyes='open', brow='focus', mouth='line', tilt=lerp(-10, 6, seg(n, 70, 74)) + (5 * math.sin((n - 74) * 1.6) if 74 <= n < 80 else 0))
    st['keeper'] = kw
    st['gull'] = dict(x=moon_top(m)[0], y=moon_top(m)[1] - 12, f=1, perched=True, mended=True, order=56, key='g', head_bob=-14)
    cam = Cam(lerp(1850, 1870, n / 83), 590, lerp(2.4, 2.55, n / 83), focus=0.0, dofk=0.7)
    return st, cam, dict(vig=0.52, exposure=1.08), 0.0


# ================================================================== SH15 the mending
STITCH_AT = [4, 46, 58, 70, 82, 94, 106]
PRICK = (16, 40)


def sh15(n):
    t = START_T['sh15'] + n / D
    st = night(t)
    st['window'] = 1.0
    st['door'] = 1.0
    st['lantern'] = dict(x=LANT[0], y=LANT[1], lit=1.0, order=34, rot=1.5 * math.sin(n * 0.4))
    winch_items(st, n, 0.0)
    m = st['moon']
    lx, ly, lr = LAND
    st['ladder'] = ('moon', TEAR_LADDER[0], TEAR_LADDER[1])
    STEP = 10
    done = sum(1 for s in STITCH_AT if n >= s + 6)
    m.update(x=lx, y=ly, rot=lr, order=40, z=0.0, wet=0.1, state='torn', stitches=done, shadow=4)
    m['bright'] = lerp(0.62, 1.0, done / 7)
    m['glow'] = lerp(0.12, 0.34, done / 7) + (0.06 * math.exp(-((n - 124) / 4) ** 2))
    st['amb'] = lerp(AMB_LANTERN, MOONLIT_DARK, done / 7)
    segs = stitch_segments(7)
    cur = None
    for i, s in enumerate(STITCH_AT):
        if s <= n < s + STEP:
            cur = (i, (n - s) / STEP)
    shoulder = KS15 + np.array([-1 * 0.72, -(30 + 37) * 0.72])
    if cur is not None:
        i, u = cur
        p0, p1 = segs[2 * i]
        ctr = np.array([lx, ly]) + rot2((p0 + p1) / 2, lr)
        out_pt, pull_pt = ctr + [22, -18], ctr + [34, 10]
        if u < 0.4:
            tip = out_pt + (ctr - out_pt) * ease(u / 0.4)
        elif u < 0.6:
            tip = ctr + [-3, 2]
        else:
            tip = ctr + (pull_pt - ctr) * ease((u - 0.6) / 0.4)
    else:
        j = min(done, 6)
        p0, p1 = segs[2 * j]
        tip = np.array([lx, ly]) + rot2((p0 + p1) / 2, lr) + [24, -14]
    kw = M(KS15[0], -1, y=KS15[1], tilt=8, look=(1.0, -0.5), lean=4, brow='focus', mouth='line', thighF=-6, kneeF=10, thighB=10, kneeB=6)
    prick = PRICK[0] <= n < PRICK[1]
    if prick:
        k = n - PRICK[0]
        tip = np.array([lx, ly]) + rot2((segs[2][0] + segs[2][1]) / 2, lr) + [30, -6]
        kw.update(eyes='wide' if k < 4 else ('closed' if k < 10 else 'open'), brow='up' if k < 4 else 'angry', mouth='o', hop=3 if k in (1, 2) else 0)
        kw['armB'] = 120 + (14 * math.sin(k * 1.7) if k < 12 else 0)
        if 12 <= k < 20:
            kw.update(armB=150, tilt=-4, mouth='o', eyes='closed')     # blows on the pricked finger
        if k >= 20:
            kw.update(armB=20, mouth='smile', brow='neutral', eyes='auto')
    d = tip - shoulder
    dn = d / (np.linalg.norm(d) + 1e-6)
    kw['armF'] = arm_for2(dn, -1, 4)
    if not prick:
        kw['armB'] = 20
    if n >= 118:
        kw.update(brow='up', mouth='smile', eyes='happy' if n >= 130 else 'open', tilt=-6)
        if n >= 140:
            kw.update(armB=lerp(20, 160, seg(n, 140, 146)) if n < 156 else 20, tilt=4)    # wipes his brow
    st['keeper'] = kw
    info = info_of(st, n)
    hp = info['hands']['front']
    nd = tip - hp
    nd = nd / (np.linalg.norm(nd) + 1e-6)
    base = hp - nd * 4
    tipd = base + nd * 44
    ex = st['extra']
    ex.append(L([base, tipd], 1.25, (196, 200, 206), order=56, z=0, shadow=2.5, shk=0.3))
    ex.append(L([base + nd * 6, tipd - nd * 3], 0.45, (250, 252, 255), order=56.1, z=0, op=0.8))
    eye = base + nd * 2
    if done > 0:
        lp_ = np.array([lx, ly]) + rot2(segs[2 * done - 1][1], lr)
    else:
        lp_ = np.array([lx, ly]) + rot2(tear_path()[0], lr)
    ex.append(L(sag_line(eye, lp_, 5 + 3 * math.sin(n * 0.7), 12), 0.9, THREAD_RED, order=55, z=0, shadow=2, shk=0.3))
    for q in ex[-3:]:
        q.attach = 'front'
    if prick and n - PRICK[0] < 8:
        st['glows'].append((info['hands']['back'][0], info['hands']['back'][1], 6, (255, 120, 110), 0.5, 1.0))
    st['gull'] = dict(x=moon_top(m)[0], y=moon_top(m)[1] - 12, f=1, perched=True, mended=True, order=39.9, key='g',
                      head_bob=-14 + 6 * math.sin(n * 0.4))
    cam = Cam(lerp(1840, 1860, n / 167), lerp(586, 590, n / 167), lerp(2.45, 2.62, n / 167), focus=0.0, dofk=0.75)
    if PRICK[0] <= n < PRICK[0] + 18:
        cam = Cam(1925, 590, 3.6, focus=0.0, dofk=0.8)   # a quick close-up for the prick
    return st, cam, dict(vig=0.48, exposure=1.08), 0.0


# ================================================================== SH16 reaching the hook
KX16 = 1708.0


def sh16(n):
    t = START_T['sh16'] + n / D
    st = night(t, moon=None)
    st['window'] = 1.0
    st['door'] = 1.0
    st['lantern'] = dict(x=LANT[0], y=LANT[1], lit=1.0, order=34, rot=1.5 * math.sin(n * 0.4))
    winch_items(st, n, 0.0)
    m = st['moon']
    m.update(x=LAND[0], y=LAND[1], rot=LAND[2], order=40, z=0.0, wet=0.0, state='stitched', bright=1.0, glow=0.34, shadow=4)
    st['amb'] = MOONLIT_DARK
    kw = M(KX16, -1, tilt=24, look=(1, -2), brow='focus', mouth='line')
    st['keeper'] = kw
    hc = hook_anchor(0)
    th = None    # thimble position on the end of the thread
    g = dict(x=1880, y=500 + 5 * math.sin(n * 0.8), f=-1, flap=n * 1.8, perched=False, mended=True, order=56, key='g')
    if n < 20:
        kw['armF'] = 150 + 0
        info = info_of(st, n)
        hp = info['hands']['front']
        ang = n * 1.2
        th = hp + 16 * np.array([math.cos(ang), math.sin(ang) * 0.6])      # swinging the thimble lasso-style
    elif n < 46:
        if n < 24:
            kw.update(armF=lerp(150, 120, seg(n, 20, 23)), lean=6)
        info = info_of(st, n)
        hp = info['hands']['front']
        u = seg(n, 20, 32)
        miss = np.array([1060.0, 70.0])
        if n < 32:
            th = hp + (miss - hp) * u + np.array([0, -120 * math.sin(math.pi * u)])
        else:
            k = n - 32
            th = miss + np.array([16 * k, 9 * k * k * 0.55])
            th[1] = min(th[1], 700)
            if th[1] >= 700:
                th[0] = min(th[0], KX16 - 30)
            kw.update(tilt=lerp(24, -10, seg(n, 32, 44)), eyes='wide' if n > 38 else 'open', brow='up' if n > 38 else 'focus')
            if 40 <= n < 44:
                kw.update(hop=5, mouth='o')
        if n >= 44:
            kw.update(brow='angry', mouth='frown')
    elif n < 60:
        kw.update(armF=150, brow='focus', mouth='line', tilt=24)
        info = info_of(st, n)
        hp = info['hands']['front']
        ang = n * 1.3
        th = hp + 16 * np.array([math.cos(ang), math.sin(ang) * 0.6])
    else:
        info = info_of(st, n)
        hp = info['hands']['front']
        GK = [(60, 1880, 500 + 5 * math.sin(60 * 0.8)), (67, 1500, 380), (75, hc[0] + 44, hc[1] - 16), (79, hc[0] + 2, hc[1] - 28),
              (82, hc[0] - 32, hc[1] - 2), (85, hc[0] - 4, hc[1] + 24), (88, hc[0] + 38, hc[1] + 10), (94, hc[0] + 170, hc[1] + 70),
              (100, 1900, 470), (106, ROOF[0], ROOF[1])]
        p, v = path(n, GK)
        dxp = path(n + 1, GK)[0][0] - path(n - 1, GK)[0][0]
        g.update(x=p[0], y=p[1], f=1 if dxp >= 0 else -1)
        if n < 66:
            u = seg(n, 60, 66)
            kw.update(armF=120, lean=6)
            gi = ginfo_of(dict(gull=g), n)
            th = hp + (gi['beak'] - hp) * u + np.array([0, -60 * math.sin(math.pi * u)])
        elif n < 104:
            gi = ginfo_of(dict(gull=g), n)
            th = gi['beak']
            if n < 88:
                kw.update(tilt=34, look=(0.5, -3), eyes='wide', brow='up', mouth='o', armF=40)
            else:
                kw.update(tilt=lerp(34, 6, seg(n, 88, 100)), eyes='open', brow='up', mouth='grin', armF=lerp(40, 90, seg(n, 100, 106)))
        else:
            th = hp + [0, 4]
            g.update(perched=True, flap=None, f=1)
            kw.update(tilt=6, eyes='happy' if n > 106 else 'open', brow='up', mouth='grin', armF=lerp(40, 90, seg(n, 100, 106)))
    st['gull'] = g
    tp = moon_top(m)
    ex = st['extra']
    if th is not None and (n < 66 or n >= 104 or th is not None):
        if n >= 82:
            ex.append(L([tp, hc], 1.0, THREAD_RED, z=1.6, order=39.6, shadow=5, shk=0.3))
            ex.append(L(sag_line(hc, th, 6, 16), 1.0, THREAD_RED, z=1.6, order=57, shadow=5, shk=0.3))
        else:
            ex.append(L(sag_line(tp, th, 30 if n < 20 else 10, 18), 1.0, THREAD_RED, z=1.0, order=57, shadow=5, shk=0.3))
        ex.append(thimble_item(th[0], th[1]))
        if n < 20 or 46 <= n < 60:
            ex[-1].attach = 'front'
    if n == 32 or n == 33:
        st['glows'].append((1060, 72, 18, (255, 230, 160), 0.6, 1.0))    # the clink on the rail
    cam = Cam(lerp(1360, 1330, n / 119), lerp(500, 480, n / 119), lerp(0.98, 0.94, n / 119), focus=1.0, dofk=0.6)
    return st, cam, dict(vig=0.42, exposure=1.08), 0.0


# ================================================================== SH17 too light to lift the moon
def sh17(n):
    t = START_T['sh17'] + n / D
    st = night(t, moon=None)
    st['window'] = 1.0
    st['door'] = 1.0
    st['lantern'] = dict(x=LANT[0], y=LANT[1], lit=1.0, order=34, rot=1.5 * math.sin(n * 0.4))
    m = st['moon']
    m.update(x=LAND[0], y=LAND[1], rot=LAND[2], order=40, z=0.0, wet=0.0, state='stitched', bright=1.0, glow=0.34, shadow=4)
    st['amb'] = MOONLIT_DARK
    hc = hook_anchor(0)
    kw = M(KX16, -1, tilt=30, look=(0.5, -3), brow='focus', mouth='grin', lean=-10)
    crank = 0.0
    lift = 0.0
    kx, ky = KX16, GROUND
    if n < 40:
        ph = n * 0.55
        kw.update(armF=150 + 35 * math.sin(ph), armB=150 - 35 * math.sin(ph))
        lift = 14 * ease(seg(n, 10, 30))
    elif n < 90:
        # he's lighter than the moon: up he goes
        u = ease(seg(n, 40, 60))
        ky = GROUND - 110 * u + 3 * math.sin(n * 0.7)
        lift = 14 * (1 - ease(seg(n, 40, 46)))
        kw.update(armF=lerp(150, 138, u), armB=lerp(150, 146, u), eyes='wide', brow='up', mouth='o', tilt=4,
                  thighF=25 * math.sin(n * 1.3), kneeF=30 + 20 * math.sin(n * 1.3 + 1), thighB=-25 * math.sin(n * 1.3), kneeB=30 + 20 * math.sin(n * 1.3 + 2))
        if n >= 70:
            kw.update(brow='angry', mouth='grin', eyes='open', look=(1.5, 1))
    elif n < 112:
        u = seg(n, 90, 108)
        sw = math.sin(u * math.pi * 2)
        kx = lerp(KX16, 1960, ease(u)) + 20 * sw
        ky = GROUND - 110 + 30 * math.sin(math.pi * u)
        kw.update(armF=138, armB=146, f=-1, brow='focus', mouth='grin', thighF=30, kneeF=50, thighB=20, kneeB=40, tilt=0)
    elif n < 126:
        kx, ky = 1960, GROUND - 110 + 30 * math.sin(math.pi * seg(n, 108, 112)) if n < 112 else GROUND - lerp(110, 0, ease(seg(n, 112, 124)))
        kx = lerp(1960, KXW, ease(seg(n, 112, 126)))
        kw.update(armF=80 + 10 * math.sin(n * 2.2), armB=70, brow='focus', mouth='line')
        if n >= 124:
            kw['hop'] = -3
    else:
        kx = KXW
        crank = (n - 126) * 0.9
    kw.update(x=kx, y=ky)
    k = winch_items(st, n, crank)
    if n >= 126:
        info = info_of(dict(keeper=dict(kw)), n)
        v = np.array(k) - info['shoulder']
        kw.update(armF=arm_for2(v, -1, -8), lean=-8, tilt=-2, look=(1.5, 0), brow='angry', mouth='grin')
        kw['armB'] = kw['armF'] + 10
    st['keeper'] = kw
    m['y'] = LAND[1] - lift
    if n >= LIFT0:
        pos, rr, u = lift_state(n - LIFT0)
        m['x'], m['y'] = pos
        m['rot'] = rr
    info = info_of(st, n)
    hp = info['hands']['front']
    tp = moon_top(m)
    ex = st['extra']
    ex.append(L([tp, hc], 1.0, THREAD_RED, z=1.6, order=39.6, shadow=5, shk=0.3))
    end = hp if n < 116 else np.array(WINCH_C)
    ex.append(L([hc, end], 1.0, THREAD_RED, z=1.0, order=50.015 if n < 112 else 57, shadow=5, shk=0.3))   # behind head & hand = gripped
    # the gull tries to help — tugging his collar
    g = dict(x=1600, y=520, f=1, flap=n * 1.9, perched=False, mended=True, order=57, key='g')
    nk = info['neck']
    collar = np.array([nk[0] + 13, nk[1] - 2])      # behind his neck (he faces left)
    if 52 <= n < 62:
        u = ease(seg(n, 52, 62))
        p = np.array([1600.0, 520.0]) + (collar - [1600, 520]) * u
        g.update(x=p[0], y=p[1], f=1, order=49 if u > 0.8 else 57)
    elif 62 <= n < 92:
        g.update(x=collar[0], y=collar[1] + 3 * math.sin(n * 1.4), f=-1, head_bob=10, order=49)
    elif n >= 92:
        u = ease(seg(n, 92, 110))
        st91 = sh17(91)[0]
        i91 = info_of(st91, 91)
        c0 = np.array([i91['neck'][0] + 13, i91['neck'][1] - 2])
        g.update(x=lerp(c0[0], ROOF[0], u), y=lerp(c0[1], ROOF[1], u) - 50 * math.sin(math.pi * u), perched=n >= 110, flap=None if n >= 110 else n * 1.9, f=1)
    st['gull'] = g
    cam = Cam(lerp(1640, 1700, n / 125), lerp(560, 580, n / 125), 1.6, focus=0.0, dofk=0.6)
    if n >= 126:   # cut wide: keep the swinging moon in frame
        cam = Cam(1330, 540, 0.96, focus=0.8, dofk=0.6)
    return st, cam, dict(vig=0.45, exposure=1.06), 0.0


# ================================================================== SH18 the light comes back
STAR_ORDER = [4, 2, 7, 0, 9, 5, 1, 11, 3, 8, 6, 10]


def sh18_prog(n):
    _, _, u = pendulum_pos(n + 30, 126 - 96, 200 - 96 + 0, (LAND[0], LAND[1]))
    return u


def sh18(n):
    t = START_T['sh18'] + n / D
    st = night(t, moon=None)
    st['window'] = 1.0
    st['door'] = 1.0
    st['lantern'] = dict(x=LANT[0], y=LANT[1], lit=1.0, order=34, rot=1.5 * math.sin(n * 0.4))
    m = st['moon']
    pos, rr, u = lift_state(n + 30)      # continue SH17's lift timeline
    m.update(x=pos[0], y=pos[1], rot=rr, order=40, z=lerp(0.0, 2.2, u), wet=0, state='stitched', bright=1.0, glow=lerp(0.32, 0.36, u), shadow=lerp(4, 7, u))
    crank = (n + 30) * 0.9 if u < 0.999 else 0.0
    k = winch_items(st, n, crank)
    kw = M(KXW, -1, lean=-8, tilt=10, look=(1.5, -1.5), brow='up', mouth='grin')
    info = info_of(dict(keeper=dict(kw)), n)
    v = np.array(k) - info['shoulder']
    if u < 0.999:
        kw.update(armF=arm_for2(v, -1, -8))
        kw['armB'] = kw['armF'] + 10
    else:
        kw.update(armF=0, armB=0, lean=0, tilt=30, look=(1, -3), eyes='happy', mouth='smile')
    st['keeper'] = kw
    hc = hook_anchor(0)
    st['extra'].append(L([hc, moon_top(m)], 1.0, THREAD_RED, z=2.0, order=9.5, shadow=5, shk=0.35))
    st['extra'].append(L([hc, WINCH_C], 1.0, THREAD_RED, z=1.0, order=57, shadow=5, shk=0.3))
    st['amb'] = lerp(AMB_LANTERN, AMB_BRIGHT, ease(u))
    st['mist'] = lerp(0.9, 0.6, u)
    lit = []
    for i in range(len(STARS)):
        rank = STAR_ORDER.index(i)
        thr = 0.15 + rank * 0.065
        vv = ease(clamp((u - thr) / 0.05))
        pop = 0.5 if abs(u - thr - 0.05) < 0.03 else 0
        lit.append(lerp(0.1, 1.0, vv) + pop)
    st['stars_lit'] = lit
    def _gp(k):
        pk, _, _ = lift_state(k + 30)
        return np.array([pk[0], pk[1] - 175]) + [40 * math.cos(k * 0.15), 20 * math.sin(k * 0.3)]
    gp = _gp(n)
    st['gull'] = dict(x=gp[0], y=gp[1], f=1 if _gp(n + 1)[0] >= gp[0] else -1, flap=n * 1.6, perched=False, mended=True, order=41, key='g', z=lerp(0, 2, u))
    cam = Cam(lerp(1340, 1290, n / 107), lerp(540, 520, n / 107), lerp(0.95, 0.9, n / 107), focus=1.2, dofk=0.6)
    return st, cam, dict(vig=0.42, exposure=lerp(1.1, 1.0, u)), 0.0


# ================================================================== SH19 rest, and a star's gift
STAR_LANT = (1657.0, 677.0)
FALL_I = 4


def final_world(t, n):
    st = default_state(t)
    st['door'] = 1.0
    x, y, r = moon_sway(t, 2.0, 3.6)
    st['moon'].update(x=x, y=y, rot=r, state='stitched', glow=0.36)
    hc = hook_anchor(0)
    st['extra'].append(L([hc, WINCH_C], 1.0, THREAD_RED, z=1.0, order=57, shadow=5, shk=0.3))
    stub_thread(st)
    winch_items(st, n, 0.0)
    st['extra'].append(L([[1600, 702], [1634, 699]], 2.6, (112, 78, 48), order=60, shadow=2))
    st['extra'].append(Item(assets().reel, 1607, 700, order=60.1, shadow=2))
    return st


def sh19(n):
    a = assets()
    t = START_T['sh19'] + n / D
    st = final_world(t, n)
    sitp = dict(sit=1.0, thighF=74 + 6 * math.sin(n * 0.35), kneeF=62 + 14 * math.sin(n * 0.35 + 1),
                thighB=70 - 6 * math.sin(n * 0.35), kneeB=60 - 14 * math.sin(n * 0.35 + 1))
    kw = M(1580, -1, armF=-12, armB=-20, tilt=30, look=(1, -3), mouth='smile', eyes='auto', **sitp)
    g = dict(x=1610, y=GROUND, f=-1, perched=True, mended=True, order=49, key='g', head_bob=-10)
    lit = 1.0
    col_ = (255, 196, 110)
    if 26 <= n < 40:
        kw.update(f=1, x=1584, lean=14, tilt=-4, look=(1.5, 0.5), armF=30, thighF=70, kneeF=10, thighB=64, kneeB=14, mouth='o' if n >= 32 else 'line')
    if n >= 33:
        lit = 1 - clamp((n - 33) / 3)
    if 33 <= n < 38:
        k = n - 33
        st['extra'].append(Item(a.puff, 1622 + k * 6, 642 - k * 2, scale=0.6 + k * 0.15, z=0, order=59, op=0.85 - k * 0.15, boil=0.4, key='puff'))
    if 40 <= n < 52:
        kw.update(tilt=30, look=(1, -3), mouth='line', eyes='half')     # a sleepy, content look
    sx0, sy0, sr = STARS[FALL_I]
    if n >= 48:
        if n < 56:
            st['star_over'][FALL_I] = (sx0, sy0, 14 * math.sin((n - 48) * 2.2), 1.0, 1.0, 0)
        elif n < 80:
            u = seg(n, 56, 80)
            xx = lerp(sx0, STAR_LANT[0], ease(u)) + 46 * math.sin(u * 3 * math.pi) * (1 - u)
            yy = lerp(sy0, STAR_LANT[1], u ** 1.25)
            sw = 8 * math.sin((n - 56) * 0.8) * math.exp(-(n - 56) / 10)
            st['star_over'][FALL_I] = (xx, yy, 30 * math.sin(u * 4 * math.pi), lerp(1, 0.42, u), 1.0, sw)
            st['glows'] += sparkles(n, xx, yy, 6, 9, 22, strength=0.5)
        else:
            sw = 8 * math.sin((n - 56) * 0.8) * math.exp(-(n - 56) / 10)
            st['star_over'][FALL_I] = (0, 0, 0, 0, 0.0, sw)
            lit = clamp((n - 79) / 3)
            col_ = (196, 222, 255)
        if n >= 54:
            kw.update(tilt=30 - 40 * ease(seg(n, 64, 76)), look=(1, -3 + 5 * ease(seg(n, 64, 76))), eyes='wide', brow='up', mouth='o')
            g.update(head_bob=-30 + 30 * ease(seg(n, 64, 76)))
    if n >= 82:
        kw.update(tilt=lerp(-10, 0, seg(n, 82, 90)), look=(1.5, 1), eyes='wide', brow='up', mouth='o')
    if n >= 96:
        kw.update(mouth='grin', eyes='happy', brow='neutral')
    # the gull hops onto his cap
    if n >= 108:
        info = info_of(dict(keeper=dict(kw)), n)
        top = info['head'] + [-2, -22]
        u = ease(seg(n, 108, 118))
        p = np.array([1610.0, GROUND]) + (top - [1610, GROUND]) * u + [0, -40 * math.sin(math.pi * u)]
        g.update(x=p[0], y=p[1], perched=u >= 1, flap=None if u >= 1 else n * 2.0, order=52, f=-1)
        kw.update(eyes='happy', mouth='grin', bob=2 * math.sin(n * 0.9) if 118 <= n < 132 else 0)
    if n >= 132:
        kw.update(tilt=lerp(0, 34, ease(seg(n, 132, 140))), look=(1, -3), eyes='open', mouth='smile',
                  armF=lerp(-12, -150, ease(seg(n, 140, 148))), armB=lerp(-20, -150, ease(seg(n, 140, 148))), lean=lerp(0, -10, ease(seg(n, 140, 148))))
        info = info_of(dict(keeper=dict(kw)), n)
        top = info['head'] + [-2, -22]
        g.update(x=top[0], y=top[1], perched=True, flap=None, head_bob=-20)
    st['keeper'] = kw
    st['gull'] = g
    st['lantern'] = dict(x=STAR_LANT[0], y=656, lit=lit, order=34, rot=1.2 * math.sin(n * 0.4), col=col_)
    if n >= 80:
        st['glows'].append((STAR_LANT[0], STAR_LANT[1], 60, (220, 236, 255), 0.4 * clamp((n - 79) / 3), 1.0))
        st['glows'] += sparkles(n, STAR_LANT[0], STAR_LANT[1] - 6, 4, 13, 10, (220, 236, 255), 0.35)
    if n < 58:
        u = eio(n / 57)
        cam = Cam(lerp(1330, 1370, u), lerp(545, 555, u), lerp(1.22, 1.30, u), focus=0.6, dofk=0.6)
    else:
        u = eio((n - 58) / 110)
        cam = Cam(lerp(1590, 1605, u), lerp(605, 618, u), lerp(2.75, 3.05, u), focus=0.0, dofk=0.7)
    return st, cam, dict(vig=0.45), 0.0


# ================================================================== SH20 it was a miniature all along
SET_RECT = (360.0, 150.0, 1560.0, 825.0)


def sh20_frame(n):
    a = assets()
    tp = a.table
    t = START_T['sh20'] + n / D
    st, _, _, _ = state('sh19', 167)
    st['t'] = t
    x, y, r = moon_sway(t, 2.0, 3.6)
    st['moon'].update(x=x, y=y, rot=r)
    st['lantern']['rot'] = 1.2 * math.sin(n * 0.4)
    st['keeper']['tilt'] = 34
    setcam = Cam(1200, 640, 0.84, focus=1.4, dofk=0.5)
    set_img = draw(st, setcam, 1000 + n, raw=True)
    set_img[..., 3] = 1.0
    sp = Sprite(set_img, (W / 2, H / 2), 1.6)
    items = [P(tp['wall'], z=3, order=0),
             Item(sp, (SET_RECT[0] + SET_RECT[2]) / 2, (SET_RECT[1] + SET_RECT[3]) / 2, z=0.3, order=5),
             P(tp['frametop'], z=0.0, order=9, shadow=4, shk=0.3), P(tp['frame'], z=0.0, order=10, shadow=16, shk=0.55),
             P(tp['table'], z=-0.2, order=6), P(tp['flute'], z=0.0, order=11),
             Item(tp['spool'], 190, 905, z=-0.6, order=20, shadow=10, shk=0.5),
             Item(tp['pin'], 1745, 900, z=-0.6, order=20, shadow=10, shk=0.5),
             Item(tp['ruler'], 520, 968, rot=-1.5, z=-0.9, order=21, shadow=6, shk=0.45),
             Item(tp['offcut'], 1460, 960, rot=9, z=-0.9, order=21.5, shadow=6, shk=0.45)]
    for k, s in enumerate(tp['scraps']):
        r = rng(900 + k)
        items.append(Item(s, 240 + k * 270 + r.normal(0, 30), 1010 + r.normal(0, 14), rot=r.normal(0, 40), z=-1.0, order=22, shadow=4, shk=0.4))
    for k, (sx, sy, rr) in enumerate([(-120, 160, -4), (2040, 140, 5), (2060, 420, -3)]):
        items.append(Item(a.sketches[k], sx, sy, rot=rr, scale=1.3, z=2.4, order=1, shadow=8, shk=0.45))
        items.append(Item(a.br, sx, sy - 70, scale=0.5, z=2.4, order=1.1, shadow=3))
    thread = sag_line((215, 830), (420, 1030), -10, 12).tolist() + sag_line((420, 1030), (1100, 1050), 8, 20).tolist()
    items.append(L(thread, 2.4, THREAD_RED, z=-1.0, order=23, shadow=4, shk=0.45))
    items.append(L([(1080, 1046), (1260, 1032)], 3.0, (196, 200, 206), z=-1.0, order=23.5, shadow=4, shk=0.45))
    u = eio(seg(n, 10, 84))
    cam = Cam(960, lerp(487.5, 560, u), lerp(1.6, 0.72, u), focus=0.0, dofk=0.35)
    f = render(items, cam, ambient=(1.0, 0.96, 0.9), frame_seed=n)
    add_glow(f, cam, -120, -200, 1300, (255, 200, 140), 0.32)
    fade = 1 - ease(seg(n, 96, 107))
    return finish(f, 9000 + n, vig=0.5, exposure=fade, grade=(1.0, 0.97, 0.92))


# ================================================================== SH21 end card
def sh21_frame(n):
    a = assets()
    k = n
    sw = 6 * math.sin(k * 0.8) * math.exp(-k / 6)
    sw2 = 5 * math.sin(k * 0.8 + 1.5) * math.exp(-(k - 8) / 6) if k >= 8 else 0
    cam = Cam(0, 0, 1.0, 0, 0)
    y = lerp(-500, -40, ease(k / 6))
    y2 = lerp(-560, 90, ease((k - 8) / 6)) if k >= 8 else -900
    items = [Item(a.series_tag, 0, y, rot=sw, scale=1.25, order=1, shadow=10, shk=0.6),
             L([[147 * 1.25 * math.cos(math.radians(sw)), y - 25 * 1.25], [40, -700]], 1.6, THREAD_RED, order=2, shadow=8),
             Item(a.ep_tag, 30, y2, rot=sw2, scale=1.0, order=1, shadow=8, shk=0.6),
             L([[30 + 172 * math.cos(math.radians(sw2)), y2 - 12], [30 + 150, y + 40]], 1.2, THREAD_RED, order=2, shadow=6)]
    bg = np.zeros((H, W, 4), np.float32)
    bg[..., :3] = np.array([0.055, 0.045, 0.04])
    bg[..., 3] = 1
    f = render(items, cam, ambient=(1, 0.95, 0.88), frame_seed=n, bg=bg)
    add_glow(f, cam, 0, y, 600, (255, 190, 120), 0.12)
    ex = ease(k / 4) * (1 - ease(seg(k, 50, 59)))
    return finish(f, 9500 + n, vig=0.6, exposure=ex)


# ================================================================== sequence
SHOTS = [
    ('sh01', 78, sh01, 'Cold open: macro — the moon thread is fraying; one strand pops'),
    ('sh02', 108, sh02, 'Establishing wide + series title; a hurt gull flutters down onto the fence'),
    ('sh03', 168, sh03, 'The mender comes out and repairs the gull\'s wing with a red-thread knot; it flies off'),
    ('sh04', 84, sh04, 'Bedtime: yawn, a fond look at the moon, door closes, window goes dark'),
    ('sh05', 72, sh05, 'Macro: the last strands give way — snap'),
    ('sh06', 66, sh06, 'The moon falls into the paper sea; the world goes dark'),
    ('sh07a', 60, sh07a, 'Window flickers on; the mender steps out, sleepy, rubs his eye, yawns, looks up'),
    ('sh07b', 24, sh07b, 'POV: an empty hook, a frayed stub swinging'),
    ('sh07c', 54, sh07c, 'Double take — cap pops — frantic look around — he runs for the edge'),
    ('sh08', 48, sh08, 'High wide: the moon floating far below; he skids to the edge'),
    ('sh09', 132, sh09, 'Attempt 1: the cast lands short; the second cast snags his own cap; idea — he runs off'),
    ('sh10', 110, sh10, 'Attempt 2: longer line, a real catch, dragged to the edge — the rod snaps; the moon falls back'),
    ('sh11', 108, sh11, 'Low point. The mended gull returns and carries the loose line — an idea'),
    ('sh12', 120, sh12, 'He builds a winch: spool on the fence post, matchstick crank; the gull flies the line out'),
    ('sh12b', 48, sh12b, 'Close: the gull threads the hook through the moon\'s loop'),
    ('sh13', 132, sh13, 'Cranking: the moon rises from the sea, grinds over the cliff edge and lands'),
    ('sh14', 84, sh14, 'The wounded moon: torn, dim; a gentle touch; resolve'),
    ('sh15', 168, sh15, 'Mending on the ladder: a pricked finger; seven stitches; the moon brightens'),
    ('sh16', 120, sh16, 'Reaching the hook: a thimble throw misses; the gull loops the thread over the hook'),
    ('sh17', 156, sh17, 'Too light to lift the moon — he is hoisted off his feet; swings to the winch and cranks'),
    ('sh18', 108, sh18, 'The moon climbs home; the stars relight one by one'),
    ('sh19', 168, sh19, 'Rest: he blows out his lantern; a star drops into it; the gull settles on his cap'),
    ('sh20', 108, None, 'Pull back: a miniature set on a craft table; sketches of future episodes on the wall'),
    ('sh21', 60, None, 'End card: The Little Mender — Episode 1 · The Moon Mender'),
]
START_T = {}
_acc = 0.0
for _name, _nd, _fn, _d in SHOTS:
    START_T[_name] = _acc
    _acc += _nd / D
TOTAL_T = _acc
FN = {s[0]: s[2] for s in SHOTS}


# ================================================================== pose continuity layer
# Every keeper pose passes through a per-drawing rate limiter, so no limb can snap further than a
# physically plausible amount between two drawings. Props held in a hand are re-attached afterwards.
POSE_LIMITS = dict(armF=34, armB=34, thighF=38, thighB=38, kneeF=44, kneeB=44, lean=11, tilt=13, sit=0.34)
LEGS = ('thighF', 'thighB', 'kneeF', 'kneeB')
POSE_RESET = {('sh15', PRICK[0]), ('sh15', PRICK[0] + 18), ('sh17', 126), ('sh19', 58)}   # camera cuts inside a shot
_SMOOTH = {}
ACCENTS = {('sh09', 48), ('sh09', 49), ('sh10', 72), ('sh10', 73)}   # deliberate whips/snaps (pose accents)
IMPACTS = {('sh06', 8), ('sh06', 9), ('sh13', 100), ('sh13', 101), ('sh10', 72), ('sh10', 73), ('sh10', 75), ('sh10', 76)}   # deliberate collisions


def _wrap(d):
    return (d + 180.0) % 360.0 - 180.0


def smoothed_poses(shot):
    if shot in _SMOOTH:
        return _SMOOTH[shot]
    nd = dict((x[0], x[1]) for x in SHOTS)[shot]
    out, prev = [], None
    CUR_SHOT[0] = shot
    for i in range(nd):
        kw = FN[shot](i)[0].get('keeper')
        if kw is None:
            out.append(None)
            prev = None
            continue
        _, info = mender_items(assets().mender, i, **kw)
        ang = dict(info['angles'])
        cur = {k: float(ang[k] or 0.0) for k in POSE_LIMITS if k != 'sit'}
        cur['sit'] = float(kw.get('sit', 0.0))
        moving = bool(kw.get('walk') or kw.get('run'))
        if prev is not None and (shot, i) not in POSE_RESET:
            for k, lim in POSE_LIMITS.items():
                if moving and k in LEGS:
                    continue
                d = _wrap(cur[k] - prev[k]) if k in ('armF', 'armB') else cur[k] - prev[k]
                if abs(d) > lim:
                    cur[k] = prev[k] + math.copysign(lim, d)
        cur['_moving'] = moving
        out.append(cur)
        prev = cur
    _SMOOTH[shot] = out
    return out


def _shift(item, d):
    if item.kind == 'line':
        item.pts = item.pts + np.array(d, np.float32)
    else:
        item.x += d[0]
        item.y += d[1]


def state(shot, n):
    """Final, continuity-checked state for one drawing (used by the renderer and by the motion audit)."""
    st, cam, fin, shake = FN[shot](n)
    kw = st.get('keeper')
    if kw is not None:
        sm = smoothed_poses(shot)[n]
        _, raw = mender_items(assets().mender, n, **kw)
        kw2 = dict(kw)
        for k in POSE_LIMITS:
            if k == 'sit':
                kw2['sit'] = sm['sit']
            elif not (sm['_moving'] and k in LEGS):
                kw2[k] = sm[k]
        if not sm['_moving']:
            kw2['crouch'] = 0.0
        _, new = mender_items(assets().mender, n, **kw2)
        dl = {s_: new['hands'][s_] - raw['hands'][s_] for s_ in ('front', 'back')}
        for q in st['extra']:
            if getattr(q, 'attach', None) in dl:
                _shift(q, dl[q.attach])
        lt = st.get('lantern')
        if lt is not None and lt.get('attach') in dl:
            d = dl[lt['attach']]
            lt['x'] += d[0]
            lt['y'] += d[1]
        if st.get('spool_attach') in dl and st.get('spool_pos') is not None:
            d = dl[st['spool_attach']]
            sp = list(st['spool_pos'])
            sp[0] += d[0]
            sp[1] += d[1]
            st['spool_pos'] = tuple(sp)
        st['keeper'] = kw2
    return st, cam, fin, shake


def frame(shot, n):
    if shot == 'sh20':
        return sh20_frame(n)
    if shot == 'sh21':
        return sh21_frame(n)
    st, cam, fin, shake = state(shot, n)
    if st.get('_dowel_hi'):
        st['_items'] = world(st, n)
        a = assets()
        for q in st['_items'][0]:
            if q.sprite is a.dow:
                q.sprite = a.dow_hi
                q.x, q.y = a.dow_hi._world_pivot
    return draw(st, cam, n, fin=fin, shake=shake)
