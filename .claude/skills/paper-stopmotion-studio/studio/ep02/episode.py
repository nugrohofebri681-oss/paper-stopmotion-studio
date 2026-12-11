"""THE LITTLE MENDER — EP02 "The Cracked Sun".
At dawn the paper sun cracks in the frost and cannot rise. The Mender folds a paper boat, rows out, fails three times
(tape peels, glue freezes, a match splint is too short), and finally mends it with gold thread warmed by the
star-lantern from EP01. Shot functions: n (12 drawings/s) -> (state, camera, finish, shake)."""
import math
import numpy as np
from lib.world import *
from lib.direction import *
from lib.puppet import gait, gait_contacts, mender_items, gull_items, arm_for
from lib.physics import point_depth, circle_penetration
from lib.sets_dawn import dawn_assets, crack_items, crack_path, sun_local_to_world, scarf_items, SUN_R, BOAT_PTS
from lib.sequencer import Episode
from lib.fx import sparkles, motes

TITLE = 'The Little Mender EP02 The Cracked Sun'
D = 12
SUN_STUCK = np.array([760.0, 905.0])
SUN_HIGH = np.array([640.0, 300.0])
SUN_ROT = -8.0
MOOR_X = 934.0
LADDER_SUN = ((914.0, 952.0), (874.0, 860.0))
KLAD = np.array([892.0, 888.0])       # mender's feet on the ladder rung
STAR_COL = (200, 224, 255)
SEA_Z = 1.3          # depth of the boat lane (between wave rows 2 and 3): boat, mender, ladder, gull share it

# colour script: (night, dawn, day) sky weights + ambient, frost
COLD = dict(sky=(1.0, 0.18, 0.0), amb=(0.62, 0.68, 0.92), frost=1.0, mist=0.85, stars=1.0, exp=1.06)
NIGHT = dict(sky=(1.0, 0.0, 0.0), amb=(0.50, 0.53, 0.70), frost=1.0, mist=0.7, stars=1.0, exp=1.08)
DAY = dict(sky=(1.0, 0.0, 1.0), amb=(1.02, 0.97, 0.88), frost=0.0, mist=0.25, stars=0.0, exp=1.0)
ROSE = dict(sky=(1.0, 1.0, 0.0), amb=(1.0, 0.84, 0.82), frost=0.4, mist=0.5, stars=0.3, exp=1.02)


def mix_light(a, b, u):
    u = clamp(u)
    out = {}
    for k in a:
        if isinstance(a[k], tuple):
            out[k] = tuple(x + (y - x) * u for x, y in zip(a[k], b[k]))
        else:
            out[k] = a[k] + (b[k] - a[k]) * u
    return out


def da():
    return dawn_assets()


# ------------------------------------------------------------------ the dawn world
def dawn_world(t, n, light, sun=None, boat=None, moon_glow=None):
    st = default_state(t)
    x, y, r = moon_sway(t, 1.2, 4.6)
    st['moon'].update(x=x, y=y, rot=r, state='stitched', glow=0.34 * (1 - light['sky'][2]) * (1 - 0.6 * light['sky'][1]) if moon_glow is None else moon_glow,
                      bright=1.0 - 0.25 * light['sky'][2])
    st['hang_thread'] = True
    st['amb'] = light['amb']
    st['mist'] = light['mist']
    st['stars_op'] = light['stars']
    st['stars_lit'] = [light['stars']] * len(STARS)
    st['window'] = 0.0
    st['door'] = 0.0
    winch_items(st, n, 0.0)
    st['extra'].append(L(sag_line(hook_anchor(0), WINCH_C, 6, 18), 1.0, THREAD_RED, z=1.0, order=9.4, shadow=5, shk=0.3))   # tied off in EP01
    a = da()
    w_n, w_d, w_day = light['sky']
    if w_d > 0.01:
        st['extra'].append(P(a['sky']['dawn'], z=9, par=0.9, order=0.1, op=w_d))
    if w_day > 0.01:
        st['extra'].append(P(a['sky']['day'], z=9, par=0.9, order=0.2, op=w_day))
    fr = light['frost']
    if fr > 0.01:
        fz = a['frost']
        st['extra'].append(P(fz['grass0'], z=0.1, order=19.5, op=fr, shadow=1.5, shk=0.2))
        st['extra'].append(P(fz['grass1'], z=-0.05, order=70.5, op=fr, shadow=1.0, shk=0.2))
        st['extra'].append(P(fz['roof'], z=0.25, order=20.42, op=fr, shadow=1.0, shk=0.2))
        fence = assets().fence
        for i in range(len(fence) - 1):
            x0 = fence[i][2]
            x1 = fence[i + 1][2]
            yy = GROUND - fence[i][4] + 15
            q = Item(fz['icicles'], x0 + 3, yy, scale=0.5, order=30.3, op=fr, shadow=1.0, shk=0.2, z=0.05)
            q.sx = (x1 - x0 - 6) / 60.0
            st['extra'].append(q)
        for ex0 in (2048, 2200):
            q = Item(fz['icicles'], ex0, 598, scale=0.55, order=20.45, op=fr, shadow=1.0, shk=0.2, z=0.25)
            q.sx = 52 / 66.0
            st['extra'].append(q)
    if sun is not None:
        sun_items(st, n, sun)
    if boat is not None:
        boat_items(st, n, boat)
    st['bodies'] = st.get('bodies', [])
    # paper clouds: indigo card at night, white paper by day (same pieces, re-lit)
    dw = light['sky'][2] + 0.45 * light['sky'][1]
    st['cloud_tint'] = tuple(1 + (c - 1) * clamp(dw) for c in (3.3, 2.75, 1.85))
    return st


def light_at(name, n):
    return COLD


# ------------------------------------------------------------------ the sun
def sun_items(st, n, s):
    """s: dict(x, y, rot, warm 0..1, crack 0..1, gold 0..5 stitches, order, props{...}, glow)"""
    a = da()
    warm = s.get('warm', 0.0)
    cold_t = np.array([0.60, 0.60, 0.68])
    warm_t = np.array([1.0, 1.0, 1.0])
    tint = cold_t + (warm_t - cold_t) * warm
    order = s.get('order', 15.5)
    z = s.get('z', 1.6)
    st['extra'].append(Item(a['sun'], s['x'], s['y'], rot=s['rot'], z=z, order=order, emis=True, tint=tuple(tint), shadow=5, shk=0.35,
                            boil=s.get('boil', 0.0), key='sun'))
    gl = s.get('glow', 0.06 + 0.4 * warm)
    st['glows'].append((s['x'], s['y'], 420, (255, 196, 110), gl, 1.0))
    if s.get('crack', 0) > 0:
        gold_seam = s.get('gold', 0) >= 5
        st['extra'] += crack_items(s['x'], s['y'], s['rot'], s['crack'], order + 0.05, z=z, gold=gold_seam)
    # gold kintsugi stitches
    for i in range(int(s.get('gold', 0))):
        for p0, p1 in gold_stitch(i):
            q0 = sun_local_to_world(s['x'], s['y'], s['rot'], p0)
            q1 = sun_local_to_world(s['x'], s['y'], s['rot'], p1)
            st['extra'].append(L([q0, q1], 1.7, (246, 208, 96), order=order + 0.08, z=z, emis=True, shadow=0.5, shk=0.3))
    pr = s.get('props', {})
    P_ = a['props']
    if 'tape' in pr:
        tx, ty, trot, tsx, top = pr['tape']
        q = Item(P_['tape'], tx, ty, rot=trot, z=z, order=order + 0.1, shadow=1.2, shk=0.3, op=top, tint=(0.9, 0.9, 0.95))
        q.sx = tsx
        st['extra'].append(q)
    if 'glue' in pr:
        gx, gy, gsc, ice = pr['glue']
        if ice < 1:
            st['extra'].append(Item(P_['glue'], gx, gy, rot=s['rot'] - 40, scale=gsc, z=z, order=order + 0.1, shadow=1.0, shk=0.3, op=1 - ice))
        if ice > 0:
            st['extra'].append(Item(P_['ice'], gx, gy, rot=s['rot'] - 40, scale=gsc, z=z, order=order + 0.11, shadow=1.0, shk=0.3, op=ice,
                                    tint=(0.95, 0.98, 1.05)))
            q = Item(a['frost']['icicles'], gx - 10, gy + 8, scale=0.3, z=z, order=order + 0.12, shadow=0.8, op=ice)
            q.sx = 0.6
            st['extra'].append(q)
    if 'match' in pr:
        mx, my, mrot = pr['match']
        st['extra'].append(Item(P_['match'], mx, my, rot=mrot, z=z, order=order + 0.13, shadow=1.4, shk=0.35))
        for e in (-12, 12):
            c = np.array([mx, my]) + rot2([e, 0], mrot)
            st['extra'].append(L([c + [0, -3], c + [2, 3]], 1.2, THREAD_RED, order=order + 0.14, z=z, shadow=0.5))
    st['bodies'] = st.get('bodies', []) + [('sun', s['x'], s['y'], SUN_R)]


def gold_stitch(i, total=5):
    cp = crack_path()
    seglen = np.linalg.norm(np.diff(cp, axis=0), axis=1)
    tot = seglen.sum()
    want = tot * (i + 0.5) / total
    acc = 0.0
    for j, sl in enumerate(seglen):
        if acc + sl >= want:
            u = (want - acc) / sl
            p = cp[j] + (cp[j + 1] - cp[j]) * u
            d = (cp[j + 1] - cp[j]) / sl
            break
        acc += sl
    nrm = np.array([-d[1], d[0]])
    s = 7.0
    return [(p + (nrm + d * 0.5) * s, p - (nrm + d * 0.5) * s), (p + (nrm - d * 0.5) * s, p - (nrm - d * 0.5) * s)]


def crack_point(u):
    """sun-local point at fraction u along the crack."""
    cp = crack_path()
    seglen = np.linalg.norm(np.diff(cp, axis=0), axis=1)
    want = seglen.sum() * u
    acc = 0.0
    for j, sl in enumerate(seglen):
        if acc + sl >= want:
            return cp[j] + (cp[j + 1] - cp[j]) * (want - acc) / sl
        acc += sl
    return cp[-1]


def crack_dir_deg():
    cp = crack_path()
    d = cp[-1] - cp[0]
    return math.degrees(math.atan2(d[1], d[0]))


def stuck_sun(t, crack, warm=0.0, gold=0, props=None, bob=True):
    return dict(x=SUN_STUCK[0] + (1.5 * math.sin(t * 0.6) if bob else 0), y=SUN_STUCK[1] + (3 * math.sin(t * 1.1) if bob else 0),
                rot=SUN_ROT, warm=warm, crack=crack, gold=gold, props=props or {}, order=15.5)


# ------------------------------------------------------------------ the paper boat
def wave3_y(t):
    return wave_pos(3, t)[1]


def moored(t):
    wy, wr = float_on_wave(3, MOOR_X, t)
    return dict(x=MOOR_X, y=wy, rot=wr, order=16.9)


def ladder_from(b):
    """the ladder stands on the moored boat's deck and leans on the sun's rim."""
    d_ = deck(b)
    return ('moon', (d_[0] - 18, d_[1] - 2), LADDER_SUN[1], 16.88, SEA_Z)


def boat_items(st, n, b):
    """b: dict(x, y (waterline), rot, stage, order, carry=False). Stage 'boat' splits sail/hull so the mender sits between."""
    a = da()['boat']
    order = b.get('order', 16.9)
    if b.get('stage', 'boat') == 'boat':
        st['extra'].append(Item(a['sail'], *(np.array([b['x'], b['y']]) + rot2([0, -33], b['rot'])), rot=b['rot'], z=b.get('z', SEA_Z),
                                order=order - 0.1, shadow=2, shk=0.3, boil=0.15, key='boat'))
        st['extra'].append(Item(a['hull'], *(np.array([b['x'], b['y']]) + rot2([0, -4], b['rot'])), rot=b['rot'], z=b.get('z', SEA_Z),
                                order=order, shadow=2.5, shk=0.32, boil=0.15, key='boat'))
    else:
        st['extra'].append(Item(a[b['stage']], b['x'], b['y'], rot=b['rot'], z=b.get('z', 0.0), order=order, shadow=2, shk=0.3, boil=0.15, key='boat'))
    pts = np.array([np.array([b['x'], b['y']]) + rot2(p, b['rot']) for p in BOAT_PTS])
    st['body_pts'] = st.get('body_pts', []) + [('boat', pts)]
    return pts


def deck(b):
    """world point of the boat deck centre (where the mender sits)."""
    return np.array([b['x'], b['y']]) + rot2([0, -14], b['rot'])


# ------------------------------------------------------------------ the mender in the cold
def cold_mender(st, n, kw, cold=1.0, shiver=True, scarf=True, breath=True):
    if shiver and cold > 0.3:
        kw['x'] = kw['x'] + 0.6 * cold * (1 if n % 2 else -1)
    st['keeper'] = kw
    info = info_of(st, n)
    if scarf:
        st['extra'] += scarf_items(da()['scarf'], info, kw.get('f', 1), n, order=kw.get('order', 50))
    if breath and cold > 0.2:
        k = n % 20
        if k < 6:
            mp = info['mouth'] + np.array([kw.get('f', 1) * (4 + k * 3), -k * 1.5])
            q = Item(assets().puff, mp[0], mp[1], scale=0.35 + k * 0.08, z=0, order=kw.get('order', 50) + 3, op=(0.7 - k * 0.11) * cold,
                     tint=(1, 1, 1), boil=0.3, key='breath')
            q.attach = 'mouth'
            st['extra'].append(q)
    return info


def boat_sit(b, f=-1, **extra):
    d_ = deck(b)
    kw = M(d_[0] + 4 * f, f, y=d_[1] + 3, sit=1.0, thighF=82, kneeF=78, thighB=78, kneeB=74, order=b.get('order', 16.9) - 0.05, key='m',
           z=b.get('z', SEA_Z))
    kw.update(extra)
    return kw


def held_item(st, sprite, info, side='front', off=(0, 0), rot=0.0, scale=1.0, order=None, z=0.0):
    hp = info['hands'][side] + np.array(off)
    q = Item(sprite, hp[0], hp[1], rot=rot, scale=scale, z=z, order=order if order is not None else st['keeper'].get('order', 50) + 2.5,
             shadow=1.5, shk=0.3)
    q.attach = side
    st['extra'].append(q)
    return q


def gull_sleep(st, n, cold=1.0):
    st['gull'] = dict(x=ROOF[0], y=ROOF[1], f=1, perched=True, mended=True, order=52, key='g', head_bob=-38 + 4 * math.sin(n * 0.2),
                      wing_angle=2 + (2 if (cold > 0.5 and n % 2) else 0))


# ================================================================== SH01 hook — frost and a spreading crack
def sh01(n):
    t = START_T['sh01'] + n / D
    L_ = NIGHT
    cr = 0.08 + 0.5 * ease(seg(n, 10, 70))
    s = stuck_sun(t, cr, warm=0.35, bob=False)
    st = dawn_world(t, n, L_, sun=s)
    # frost crystals creeping over the paper
    for i in range(14):
        r = rng(600 + i)
        p = sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(r.random() * 0.9) + r.normal(0, 14, 2))
        grow = clamp((n - i * 4) / 20)
        if grow > 0:
            ln = (1.4 + 1.6 * r.random()) * grow
            for k in range(3):
                ang = r.random() * 0.5 + k * 1.047
                d = np.array([math.cos(ang), math.sin(ang)]) * ln
                st['extra'].append(L([p - d, p + d], 0.22, (236, 244, 255), order=15.9, z=1.6, op=0.9, emis=True))
    tip = sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(cr))
    if 10 <= n < 70 and n % 6 < 2:
        st['glows'].append((tip[0], tip[1], 7, (255, 240, 200), 0.5, 1.0))
    mid = sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(0.3))
    cam = Cam(mid[0] + lerp(10, -4, n / 83), mid[1] + 4, lerp(6.4, 7.0, n / 83), focus=1.6, dofk=0.8)
    return st, cam, dict(vig=0.55, exposure=1.15), (1.5 if n in (40, 41) else 0.0)


# ================================================================== SH02 pre-dawn: the world asleep, frosted
def sh02(n):
    a = assets()
    t = START_T['sh02'] + n / D
    st = dawn_world(t, n, NIGHT)
    gull_sleep(st, n)
    u = eio(n / 107)
    cam = Cam(lerp(1185, 1170, u), lerp(645, 630, u), lerp(0.84, 0.9, u), focus=1.6, dofk=0.7)
    down = ease(seg(n, 10, 22))
    up = ease(seg(n, 76, 88))
    sy = lerp(-140, 205, down) - 380 * up
    sw = 7 * math.sin((n - 10) * 0.75) * math.exp(-max(0, n - 20) / 9) if n >= 10 else 0
    if sy > -100:
        sc = 1.0 / cam.zoom
        wx = cam.cx + (360 - W / 2) / cam.zoom
        wy = cam.cy + (sy - H / 2) / cam.zoom
        h = rot2([(330 / 2 - 18) * sc, (-86 / 2 + 18) * sc], sw)
        st['extra'].append(Item(a.series_tag, wx, wy, rot=sw, scale=sc, z=cam.focus, order=100, shadow=10, shk=0.45, tint=(1.0, 0.98, 0.95), emis=True))
        st['extra'].append(L([[wx + h[0], wy + h[1]], [wx + h[0] + 30 * sc, cam.cy - H / 2 / cam.zoom - 50]], 1.8 * sc, THREAD_RED, z=cam.focus,
                             order=100.5, shadow=8, shk=0.3, emis=True))
    return st, cam, dict(vig=0.45, exposure=1.08), 0.0


# ================================================================== SH03 the dawn that fails
CRACK_N = 62


def sh03_sun(n, t):
    if n < CRACK_N:
        u = eio(seg(n, 0, CRACK_N))
        y = lerp(1160, 780, u)
        return dict(x=760, y=y, rot=0, warm=lerp(0.3, 0.9, u), crack=0.36, order=15.5)
    k = n - CRACK_N
    shake = 3 * math.sin(k * 2.5) * math.exp(-k / 4)
    y = lerp(780, SUN_STUCK[1], eio(seg(n, CRACK_N + 8, CRACK_N + 50)))
    return dict(x=760 + shake, y=y, rot=lerp(0, SUN_ROT, ease(seg(n, CRACK_N + 8, CRACK_N + 40))),
                warm=lerp(0.9, 0.0, ease(seg(n, CRACK_N, CRACK_N + 36))), crack=lerp(0.36, 0.6, ease(seg(n, CRACK_N, CRACK_N + 3))), order=15.5)


def sh03(n):
    t = START_T['sh03'] + n / D
    if n < CRACK_N:
        L_ = mix_light(NIGHT, ROSE, ease(seg(n, 10, CRACK_N)) * 0.7)
    else:
        L_ = mix_light(mix_light(NIGHT, ROSE, 0.7), COLD, ease(seg(n, CRACK_N, CRACK_N + 40)))
    s = sh03_sun(n, t)
    st = dawn_world(t, n, L_, sun=s)          # gull sleeps on the roof, outside this framing: not placed (vis audit)
    if CRACK_N <= n < CRACK_N + 6:
        tip = sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(s['crack']))
        st['glows'].append((tip[0], tip[1], 30, (255, 240, 200), 0.6 * (1 - (n - CRACK_N) / 6), 1.0))
    u = eio(n / 131)
    cam = Cam(lerp(1080, 1040, u), lerp(700, 720, u), lerp(1.05, 1.12, u), focus=1.5, dofk=0.6)
    return st, cam, dict(vig=0.45, exposure=L_['exp']), (2.0 if n in (CRACK_N, CRACK_N + 1) else 0.0)


# ================================================================== SH04 the mender wakes into the cold
def sh04(n):
    t = START_T['sh04'] + n / D
    st = dawn_world(t, n, COLD, sun=stuck_sun(t, 0.6))
    st['window'] = 0.0 if n < 8 else 1.0
    st['door'] = ease(seg(n, 16, 23))
    g = None
    if n < 60:
        gull_sleep(st, n)
    if n >= 22:
        kw = walking(n, 30, 56, 2190, 1960, 'walk', brow='worried', mouth='wobble', eyes='half', look=(1, 0))
        if n < 30:
            kw = M(2190, -1, brow='worried', mouth='wobble', eyes='half')
        kw['armF'] = 60 + (6 if n % 2 else 0)
        kw['armB'] = 55
        if n >= 56:
            kw.update(armF=60, armB=55, tilt=lerp(0, -4, seg(n, 56, 60)), eyes='open', look=(1.5, 0.5))
        if n >= 64:
            kw.update(tilt=lerp(-4, 22, seg(n, 64, 70)), look=(1, -2), brow='up', mouth='o', eyes='wide')     # looks up: where is the sun?
        if n >= 80:
            kw.update(tilt=lerp(22, -10, seg(n, 80, 86)), look=(1.5, 1.5), brow='worried', mouth='o', eyes='wide')   # ...down to the sea
        info = cold_mender(st, n, kw)
    if n >= 60:
        # the gull, shivering, flutters down onto his shoulder
        u = ease(seg(n, 60, 76))
        info = info_of(st, n)
        sh_ = info['shoulder'] + np.array([4, -10])
        p = ROOF + (sh_ - ROOF) * u + np.array([0, -30 * math.sin(math.pi * u)])
        st['gull'] = dict(x=p[0], y=p[1], f=-1, flap=None if u >= 1 else n * 1.9, perched=u >= 1, mended=True, order=53, key='g',
                          scale=0.8, head_bob=-10, wing_angle=None if u < 1 else 4 + (2 if n % 2 else 0))
    cam = Cam(lerp(2080, 2010, eio(seg(n, 28, 60))), 636, 2.7, focus=0.0, dofk=0.7)
    return st, cam, dict(vig=0.5, exposure=COLD['exp']), 0.0


# ================================================================== SH05 the stuck sun, seen from the edge
def sh05(n):
    t = START_T['sh05'] + n / D
    st = dawn_world(t, n, COLD, sun=stuck_sun(t, 0.6))
    kw = walking(n, 0, 30, 1960, 1640, 'walk', brow='worried', mouth='o', eyes='wide', look=(1.5, 0.5))
    kw['armF'] = 60 + (6 if n % 2 else 0)
    kw['armB'] = 55
    if n >= 30:
        kw.update(tilt=-12, look=(1.5, 1.5))
    info = cold_mender(st, n, kw)
    sh_ = info['shoulder'] + np.array([4, -10])
    st['gull'] = dict(x=sh_[0], y=sh_[1], f=-1, perched=True, mended=True, order=53, key='g', scale=0.8, head_bob=-10, wing_angle=4)
    cam = Cam(lerp(1500, 1440, eio(n / 83)), 790, lerp(1.25, 1.32, n / 83), focus=0.6, dofk=0.6)
    return st, cam, dict(vig=0.48, exposure=COLD['exp']), 0.0


# ================================================================== SH06 folding a paper boat
FOLD_AT = [20, 46, 72]


def sh06(n):
    t = START_T['sh06'] + n / D
    st = dawn_world(t, n, COLD, sun=stuck_sun(t, 0.6))
    a = da()['boat']
    stages = ['sheet', 'fold1', 'fold2', 'boat']
    stage = sum(1 for f_ in FOLD_AT if n >= f_)
    kx = 1700.0
    kw = M(kx, -1, crouch=0.75, lean=16, tilt=-14, look=(1.5, 2.0), brow='focus', mouth='line')
    sheet_x = 1660.0
    press = any(0 <= n - f_ < 6 for f_ in FOLD_AT)
    work = any(-8 <= n - f_ < 0 for f_ in FOLD_AT)
    if n < 8:
        kw.update(crouch=lerp(0, 0.75, ease(seg(n, 0, 8))), lean=lerp(0, 16, ease(seg(n, 0, 8))))
    _, info = mender_items(assets().mender, n, **kw)
    tgt = np.array([sheet_x + 8 + (6 if n % 4 < 2 else -4), GROUND - 8 - (10 if work else 0) + (5 if press else 0)])
    v = tgt - info['shoulder']
    kw['armF'] = arm_for(v, -1, kw.get('lean', 0))
    kw['armB'] = arm_for(v + [10, 2], -1, kw.get('lean', 0))
    if n >= 96:
        # stands up and holds the boat up, proud
        kw.update(crouch=lerp(0.75, 0, ease(seg(n, 96, 104))), lean=lerp(16, 0, ease(seg(n, 96, 104))), tilt=lerp(-14, 14, ease(seg(n, 98, 106))), look=(1, -1.5), mouth='grin',
                  eyes='happy' if n > 112 else 'open', brow='up')
        kw['armF'] = lerp(kw['armF'], 150, ease(seg(n, 100, 108)))
        kw['armB'] = lerp(kw['armB'], 145, ease(seg(n, 100, 108)))
    info = cold_mender(st, n, kw)
    stg = stages[min(stage, 3)]
    if n < 100:
        st['extra'].append(Item(a[stg] if stg != 'boat' else a['boat'], sheet_x, GROUND + 1, rot=0, z=0.0, order=49.5, shadow=2, shk=0.3,
                                scale=0.7 if stg == 'boat' else 0.62))
    else:
        hp = (info['hands']['front'] + info['hands']['back']) / 2
        u = ease(seg(n, 100, 108))
        pos = np.array([sheet_x, GROUND + 1]) + (hp + [0, 6] - [sheet_x, GROUND + 1]) * u
        q = Item(a['boat'], pos[0], pos[1], rot=0, z=0.0, order=52.5, shadow=3, shk=0.35, scale=0.7)
        q.attach = 'front' if u >= 1 else None
        st['extra'].append(q)
    if press and stage > 0:
        st['glows'].append((sheet_x, GROUND - 16, 22, (255, 250, 235), 0.15, 1.0))
    # the gull hops beside him, watching
    st['gull'] = dict(x=1612, y=GROUND, f=1, perched=True, mended=True, order=49, key='g', scale=0.8, head_bob=-14 + 10 * math.sin(n * 0.35),
                      wing_angle=4 + (2 if n % 2 else 0))
    cam = Cam(lerp(1672, 1678, n / 131), 652, lerp(3.2, 3.35, n / 131), focus=0.0, dofk=0.7)
    return st, cam, dict(vig=0.5, exposure=COLD['exp']), 0.0


# ================================================================== SH07 down the cliff face on the winch line
def face_x(y):
    pts = [(705, 1572), (740, 1560), (790, 1540), (860, 1545), (960, 1522), (1060, 1530)]
    for (y0, x0), (y1, x1) in zip(pts[:-1], pts[1:]):
        if y0 <= y <= y1:
            return x0 + (x1 - x0) * (y - y0) / (y1 - y0)
    return pts[-1][1] if y > pts[-1][0] else pts[0][1]


def boat_on_face(y_wl):
    """boat centre x hugging the cliff face at waterline height y_wl (clear of the rock by 4 units)."""
    xs = []
    for p in BOAT_PTS:
        yy = y_wl + p[1]
        xs.append(face_x(yy) - p[0] - 4)
    return min(xs)


LOWER0, LOWER1 = 30, 92


def lower_path(n, t):
    """waterline position of the boat: on the cliff top -> slides to the edge -> lowered along the face -> floats."""
    wl_sea = float_on_wave(3, boat_on_face(wave3_y(t) + 8), t)[0]
    top_y = GROUND + 4 - 6
    x_off = boat_on_face(top_y)                   # fully clear of the edge, hanging on the line
    if n < LOWER0:
        x = lerp(1640, x_off, eio(seg(n, 14, LOWER0)))
        return np.array([x, top_y]), 0.0
    u = eio(seg(n, LOWER0, LOWER1))
    y = lerp(top_y, wl_sea, u)
    x = boat_on_face(y)
    rot = -5 * math.sin(math.pi * u) + (2 * math.sin(n * 0.7) if n >= LOWER1 else 0)
    return np.array([x, y]), rot


def sh07(n):
    t = START_T['sh07'] + n / D
    st = dawn_world(t, n, COLD, sun=stuck_sun(t, 0.6))
    pos, rot = lower_path(n, t)
    b = dict(x=pos[0], y=pos[1], rot=rot, order=40, z=0.0)
    if pos[1] > 900:
        b['order'] = 16.9
    boat_items(st, n, b)
    kw = boat_sit(b, -1, brow='worried', mouth='line', eyes='open', look=(1, 1.5), tilt=-14, armF=70, armB=60)
    if n < 12:
        # steps from the grass into the boat, then sits down
        d_ = deck(b)
        u = ease(seg(n, 2, 10))
        kw = M(lerp(1700, d_[0] - 4, u), -1, y=lerp(GROUND, d_[1] + 3, u), brow='focus', mouth='line', sit=ease(seg(n, 6, 12)),
               thighF=82 * ease(seg(n, 6, 12)), kneeF=78 * ease(seg(n, 6, 12)), thighB=78 * ease(seg(n, 6, 12)), kneeB=74 * ease(seg(n, 6, 12)),
               order=39.95)
    cold_mender(st, n, kw)
    # the line: winch -> over the edge -> the boat's bow
    bow = np.array([b['x'], b['y']]) + rot2([30, -14], rot)
    from lib.physics import rope_points
    st['extra'].append(L(rope_points(WINCH_C, EDGE, bow), 0.8, (232, 230, 220), order=39.5, z=0.0, op=0.9, shadow=3))
    # the gull works the crank — letting the line out
    crank = -max(0, n - LOWER0) * 0.5 if n < LOWER1 else -(LOWER1 - LOWER0) * 0.5
    k = winch_items(st, n, crank)
    st['gull'] = dict(x=k[0] + 10, y=k[1] - 6, f=-1, perched=False, flap=n * 1.6, mended=True, order=34, key='g', scale=0.8, head_bob=-8)
    cam = Cam(lerp(1700, 1640, eio(seg(n, 20, 92))), lerp(700, 790, eio(seg(n, 30, 92))), 1.5, focus=0.3, dofk=0.6)
    return st, cam, dict(vig=0.5, exposure=COLD['exp']), 0.0


# ================================================================== SH08 rowing out through the mist
ROW0, ROW1 = 0, 126


def row_x(n):
    u = seg(n, ROW0 + 6, ROW1)
    return lerp(boat_on_face(1000) - 6, MOOR_X, 0.12 * u + 0.88 * ease(u))


def rowing_pose(n, b, f=-1, stroke=True, **extra):
    ph = n * 0.8
    kw = boat_sit(b, f, armF=(75 + 30 * math.sin(ph)) if stroke else 60, armB=(70 + 30 * math.sin(ph)) if stroke else 55,
                  lean=(6 * math.sin(ph)) if stroke else 0, **extra)
    return kw, ph


def oar(st, info, ph, b, order):
    hp = (info['hands']['front'] + info['hands']['back']) / 2
    tip = np.array([b['x'] + 54 + 18 * math.cos(ph), b['y'] + 10 + 6 * math.sin(ph)])
    q = L([hp, tip], 2.2, (210, 180, 130), order=order, z=SEA_Z, shadow=2, shk=0.3)
    q.attach = 'front'
    st['extra'].append(q)
    if math.sin(ph) > 0.85:
        st['glows'].append((tip[0], tip[1] - 2, 10, (230, 240, 255), 0.25, 1.0))


def sh08(n):
    t = START_T['sh08'] + n / D
    st = dawn_world(t, n, COLD, sun=stuck_sun(t, 0.6))
    st['mist'] = 1.0
    x = row_x(n)
    wy, wr = float_on_wave(3, x, t)
    b = dict(x=x, y=wy, rot=wr, order=16.9)
    boat_items(st, n, b)
    kw, ph = rowing_pose(n, b, -1, stroke=n >= 6, brow='focus', mouth='line', look=(1, 0))
    info = cold_mender(st, n, kw)
    oar(st, info, ph, b, 16.95)
    st['gull'] = dict(x=b['x'] + 30, y=b['y'] - 50 + 3 * math.sin(n * 0.5), f=-1, perched=False, flap=n * 1.7, mended=True, order=16.97, key='g', z=SEA_Z,
                      scale=0.75)
    cam = Cam(lerp(1260, 980, eio(seg(n, 0, 131))), 860, 1.35, focus=0.9, dofk=0.6)
    return st, cam, dict(vig=0.5, exposure=COLD['exp']), 0.0


# ================================================================== at the sun: shared setup for the repair shots
def at_sun(name, n, crack, warm=0.0, gold=0, props=None, light=None):
    t = START_T[name] + n / D
    L_ = light or COLD
    s = stuck_sun(t, crack, warm=warm, gold=gold, props=props)
    st = dawn_world(t, n, L_, sun=s)
    b = moored(t)
    boat_items(st, n, b)
    st['ladder'] = ladder_from(b)
    st['_ladder_order'] = 16.88
    return st, s, b, t


def on_ladder(**extra):
    kw = M(KLAD[0], -1, y=KLAD[1], thighF=-6, kneeF=10, thighB=10, kneeB=6, order=16.89, key='m', tilt=8, look=(1.0, -0.5), lean=4, z=SEA_Z)
    kw.update(extra)
    return kw


def reach(kw, n, target, side='armF', lean=4):
    _, info = mender_items(assets().mender, n, **kw)
    kw[side] = arm_for(np.array(target) - info['shoulder'], -1, lean)


def gull_on_ladder_top(st, n):
    top = np.array(LADDER_SUN[1])
    st['gull'] = dict(x=top[0] + 2, y=top[1] - 2, f=-1, perched=True, mended=True, order=16.95, key='g', z=SEA_Z, scale=0.75,
                      head_bob=-10 + 6 * math.sin(n * 0.3), wing_angle=4 + (2 if n % 2 else 0))


SUNCAM = (858.0, 862.0, 3.0)


def sun_cam(n, total, zoom0=None):
    z0 = zoom0 or SUNCAM[2]
    return Cam(SUNCAM[0] + 6 * math.sin(n / total * 1.5), SUNCAM[1], lerp(z0, z0 + 0.15, n / total), focus=1.6, dofk=0.7)


# ================================================================== SH09 attempt one: tape
TAPE_ON, TAPE_PEEL = 40, 70


def sh09(n):
    a = da()['props']
    cr = 0.6 + 0.1 * ease(seg(n, TAPE_PEEL + 20, TAPE_PEEL + 30))
    st, s, b, t = at_sun('sh09', n, cr)
    gull_on_ladder_top(st, n)
    kw = on_ladder(brow='focus', mouth='line')
    mid = sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(0.45))
    tape_rot = crack_dir_deg() + SUN_ROT + 90
    props = {}
    if n < 14:     # climbs up the ladder
        kw.update(y=lerp(940, KLAD[1], ease(seg(n, 0, 12))), x=lerp(910, KLAD[0], ease(seg(n, 0, 12))))
    if 14 <= n < TAPE_ON:
        # pulls a strip off the roll
        kw.update(armB=60, eyes='open')
        reach(kw, n, mid + [26 - 10 * seg(n, 18, 34), 8], 'armF')
    elif TAPE_ON <= n < TAPE_PEEL:
        reach(kw, n, mid + [2 * math.sin(n * 1.5), 0], 'armF')
        kw.update(armB=40, mouth='smile' if n > TAPE_ON + 8 else 'line', brow='up' if n > TAPE_ON + 8 else 'focus')
        props['tape'] = (mid[0], mid[1], tape_rot, 1.0, 1.0)
    else:
        k = n - TAPE_PEEL
        kw.update(armF=lerp(kw.get('armF', 40), 30, seg(n, TAPE_PEEL, TAPE_PEEL + 4)), armB=30, eyes='wide', brow='up', mouth='o', tilt=4)
        # the cold curls the tape off: it lifts, curls (shrinks), then flutters down into the sea
        curl = ease(seg(n, TAPE_PEEL, TAPE_PEEL + 10))
        if k < 10:
            props['tape'] = (mid[0] + 4 * curl, mid[1] - 2 * curl, tape_rot + 30 * curl, 1.0 - 0.45 * curl, 1.0)
        else:
            kk = k - 10
            px = mid[0] + 4 + 6 * math.sin(kk * 0.6) - kk * 1.5
            py = mid[1] - 2 + kk * kk * 0.6 + kk * 2
            if py < 950:
                props['tape'] = (px, py, tape_rot + 30 + kk * 18, 0.55, 1.0)
        if n >= TAPE_PEEL + 24:
            kw.update(brow='angry', mouth='frown', eyes='open', tilt=-4)
    s['props'] = props
    st2 = dawn_world(t, n, COLD, sun=s)
    st2['extra'] += [q for q in st['extra'] if q.key == 'boat']
    st2['body_pts'] = st.get('body_pts', [])
    st2['ladder'] = st['ladder']
    gull_on_ladder_top(st2, n)
    info = cold_mender(st2, n, kw)
    if 14 <= n < TAPE_ON:
        held_item(st2, a['tape_roll'], info, 'back', (0, 4), order=17.0)
    return st2, sun_cam(n, 131), dict(vig=0.52, exposure=COLD['exp']), 0.0


# ================================================================== SH10 attempt two: glue
GLUE_ON, GLUE_FREEZE = 40, 64


def sh10(n):
    a = da()['props']
    cr = 0.7 + 0.12 * ease(seg(n, GLUE_FREEZE + 22, GLUE_FREEZE + 32))
    t = START_T['sh10'] + n / D
    s = stuck_sun(t, cr)
    mid = sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(0.4))
    props = {}
    kw = on_ladder(brow='focus', mouth='line')
    if n < GLUE_ON:
        # dips the brush, dabs glue along the crack
        reach(kw, n, mid + [10 * math.sin(n * 0.6), 4 * math.cos(n * 0.9)] if n > 14 else mid + [30, 30], 'armF')
        kw['armB'] = 70
        if n > 18:
            props['glue'] = (mid[0], mid[1], 0.6 * seg(n, 18, GLUE_ON) + 0.2, 0.0)
    else:
        props['glue'] = (mid[0], mid[1], 0.8, ease(seg(n, GLUE_FREEZE, GLUE_FREEZE + 10)))
        kw.update(armF=40, armB=70, mouth='smile' if n < GLUE_FREEZE else 'o', brow='up', eyes='open' if n < GLUE_FREEZE else 'wide')
        if n < GLUE_FREEZE:
            reach(kw, n, mid + [18, -6], 'armF')     # presses gently: waits for it to set
        if n >= GLUE_FREEZE + 34:
            kw.update(brow='angry', mouth='wobble', eyes='open', tilt=-6)
            kw['armF'] = 40 + 10 * math.sin(n * 1.2) if n < GLUE_FREEZE + 46 else 40       # taps the ice: tink
    s['props'] = props
    st = dawn_world(t, n, COLD, sun=s)
    b = moored(t)
    boat_items(st, n, b)
    st['ladder'] = ladder_from(b)
    gull_on_ladder_top(st, n)
    info = cold_mender(st, n, kw)
    held_item(st, a['glue_pot'], info, 'back', (0, 6), order=17.0, scale=0.8)
    if n < GLUE_ON + 4:
        held_item(st, a['brush'], info, 'front', (0, 0), rot=-60, order=17.01, scale=0.9)
    if GLUE_FREEZE <= n < GLUE_FREEZE + 12:
        st['glows'] += sparkles(n, mid[0], mid[1], 5, 31, 14, (230, 240, 255), 0.6)
    return st, sun_cam(n, 119), dict(vig=0.52, exposure=COLD['exp']), 0.0


# ================================================================== SH11 attempt three: a matchstick splint — too short
MATCH_ON, RUN_PAST = 34, 70


def sh11(n):
    a = da()['props']
    t = START_T['sh11'] + n / D
    cr = 0.82 + 0.18 * ease(seg(n, RUN_PAST, RUN_PAST + 20))
    s = stuck_sun(t, cr, props={})
    mid = sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(0.42))
    mrot = crack_dir_deg() + SUN_ROT
    props = {'glue': (sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(0.4))[0],
                      sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(0.4))[1], 0.8, 1.0)}
    kw = on_ladder(brow='focus', mouth='line')
    if n < MATCH_ON:
        kw.update(armB=lerp(20, 80, seg(n, 2, 10)))
        reach(kw, n, mid + [28 - 22 * ease(seg(n, 14, MATCH_ON)), -4], 'armF')
    else:
        props['match'] = (mid[0], mid[1], mrot)
        if n < MATCH_ON + 20:
            reach(kw, n, mid + [6 * math.sin(n * 1.4), 6 * math.cos(n * 1.4)], 'armF')     # ties it on with thread
            kw['armB'] = 70
        else:
            kw.update(armF=30, armB=20, mouth='smile', brow='up')
        if n >= RUN_PAST:
            kw.update(eyes='wide', brow='up', mouth='o', tilt=6)
        if n >= RUN_PAST + 24:
            kw.update(brow='sad', mouth='frown', eyes='half', tilt=-8)
    s['props'] = props
    s['warm'] = -0.1 * ease(seg(n, RUN_PAST, RUN_PAST + 20))
    st = dawn_world(t, n, COLD, sun=s)
    b = moored(t)
    boat_items(st, n, b)
    st['ladder'] = ladder_from(b)
    gull_on_ladder_top(st, n)
    info = cold_mender(st, n, kw)
    if n < MATCH_ON:
        held_item(st, a['match'], info, 'front', (0, 0), rot=mrot, order=17.01)
    for e_u in (0.0, 1.0):
        if RUN_PAST <= n < RUN_PAST + 24 and abs(cr - 0.82) > 0.01:
            tip = sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(cr if e_u else 0.0))
            st['glows'].append((tip[0], tip[1], 8, (255, 240, 210), 0.5 * (n % 3 == 0), 1.0))
    return st, sun_cam(n, 119), dict(vig=0.52, exposure=COLD['exp']), 0.0


# ================================================================== SH12 the low point
def sh12(n):
    a = da()['props']
    t = START_T['sh12'] + n / D
    s = stuck_sun(t, 1.0, warm=-0.15)
    mid = sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(0.42))
    s['props'] = {'glue': (sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(0.4))[0], sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(0.4))[1], 0.8, 1.0),
                  'match': (mid[0], mid[1], crack_dir_deg() + SUN_ROT)}
    L_ = mix_light(COLD, dict(COLD, amb=(0.52, 0.57, 0.82)), ease(n / 60))
    st = dawn_world(t, n, L_, sun=s)
    b = moored(t)
    boat_items(st, n, b)
    kw = boat_sit(b, -1, armF=62, armB=58, lean=14, tilt=-20, eyes='half', brow='sad', mouth='frown', look=(0.5, 1.5))   # hugging himself
    if 30 <= n < 40:
        kw.update(eyes='closed', bob=-2)
    cold_mender(st, n, kw, cold=1.0)
    st['gull'] = dict(x=b['x'] + 26, y=b['y'] - 14, f=-1, perched=True, mended=True, order=16.93, key='g', z=SEA_Z, scale=0.75, head_bob=-30,
                      wing_angle=4 + (2 if n % 2 else 0))
    st['ladder'] = ladder_from(b)
    if n >= 56:
        st['gull'].update(head_bob=lerp(-30, 10, seg(n, 56, 62)), f=1)   # the gull looks back toward the cliff... an idea
    cam = Cam(lerp(905, 915, n / 95), 905, lerp(2.7, 2.95, n / 95), focus=0.9, dofk=0.7)
    return st, cam, dict(vig=0.58, exposure=COLD['exp'] * 0.97), 0.0


# ================================================================== SH13 the gull fetches the star-lantern
VIS_EXEMPT = [   # (shot, first, last, who, reason) — only excuses offscreen/cut-off, never hidden/out-of-focus/missing
    ('sh13', 0, 82, 'mender', 'camera is with the gull at the cliff; the mender waits in his boat just out of frame and is revealed as the camera follows the gull back'),
]

SH13_STAND, SH13_CLIMB, SH13_HAND = 96, 104, 122      # he stands, climbs, takes the lantern


def sh13_mender(st, n, t):
    """v3: the mender stays in his boat for the whole shot (he used to vanish here and pop back at the cut).
    Sits hugging himself -> sees the light coming -> stands -> climbs the ladder -> reaches up for the lantern."""
    b = moored(t)
    boat_items(st, n, b)
    st['ladder'] = ladder_from(b)
    if n < SH13_STAND:
        kw = boat_sit(b, -1, armF=62, armB=58, lean=14, tilt=-20, eyes='half', brow='sad', mouth='frown', look=(0.5, 1.5))
        if n >= 80:     # the starlight reaches him: he lifts his head
            kw.update(tilt=lerp(-20, 10, ease(seg(n, 80, 92))), eyes='open', brow='up', mouth='o', look=(1.5, -1.5))
    elif n < SH13_CLIMB:
        u = ease(seg(n, SH13_STAND, SH13_CLIMB))
        d_ = deck(b)
        kw = M(lerp(d_[0] - 4, 910, u), -1, y=lerp(d_[1] + 3, 940, u), sit=1 - u, thighF=lerp(82, 0, u), kneeF=lerp(78, 0, u),
               thighB=lerp(78, 0, u), kneeB=lerp(74, 0, u), order=16.85, key='m', z=SEA_Z, armF=lerp(62, 30, u), armB=lerp(58, 30, u),
               tilt=10, eyes='wide', brow='up', mouth='o', look=(1.5, -1.5))
    else:
        kw = on_ladder(brow='up', mouth='o', eyes='wide', look=(1.5, -1.5))
        if n < SH13_CLIMB + 12:
            u = ease(seg(n, SH13_CLIMB, SH13_CLIMB + 12))
            kw.update(y=lerp(940, KLAD[1], u), x=lerp(910, KLAD[0], u))
        reach(kw, n, np.array([kw['x'] + 30, kw['y'] - 70]), 'armB')       # reaches up for the lantern
        if n >= SH13_HAND:
            kw.update(mouth='smile', eyes='open')
    info = cold_mender(st, n, kw, cold=1.0, shiver=n < SH13_STAND)
    return b, kw, info


def sh13(n):
    t = START_T['sh13'] + n / D
    st = dawn_world(t, n, COLD, sun=stuck_sun(t, 1.0, warm=-0.15))
    b, kw, info = sh13_mender(st, n, t)
    hand = info['hands']['back']
    lant_lit = 1.0
    perch = np.array([b['x'] + 26, b['y'] - 14])
    if n < 50:
        # the gull arrives at the lantern post, grips the handle
        GK = [(0, 1300.0, 560.0), (24, 1560.0, 560.0), (40, LANT[0] + 10, LANT[1] - 30), (50, LANT[0] + 4, LANT[1] - 16)]
        p, v = path(n, GK)
        st['gull'] = dict(x=p[0], y=p[1], f=1 if n < 40 else -1, flap=n * 1.8, perched=False, mended=True, order=40, key='g', scale=0.8)
        st['lantern'] = dict(x=LANT[0], y=LANT[1], lit=lant_lit, order=34, rot=1.5 * math.sin(n * 0.4), col=STAR_COL)
    else:
        # beak offset for a flying gull, so the hanging lantern lands exactly in his raised hand at SH13_HAND
        probe = dict(x=0.0, y=0.0, f=-1, flap=SH13_HAND * 2.1, perched=False, mended=True, order=40, key='g', scale=0.8)
        _, gi0 = gull_items(assets().gull, SH13_HAND, **probe)
        boff = np.array(gi0['beak']) + [-2, 2]
        hand_end = sh13_hand_at(SH13_HAND)
        GK = [(50, LANT[0] + 4, LANT[1] - 16), (60, LANT[0] + 6, LANT[1] - 50), (72, 1600.0, 560.0), (86, 1460.0, 540.0),
              (104, 1150.0, 700.0), (SH13_HAND, *(hand_end - boff)), (SH13_HAND + 9, perch[0], perch[1])]
        p, v = path(n, GK)
        dx = path(n + 1, GK)[0][0] - path(n - 1, GK)[0][0]
        landed = n >= SH13_HAND + 9
        g = dict(x=p[0], y=p[1], f=1 if dx >= 0 else -1, flap=n * 2.1, perched=landed, mended=True, order=40 if n < SH13_HAND else 16.93,
                 key='g', scale=0.8 if n < SH13_HAND else lerp(0.8, 0.75, seg(n, SH13_HAND, SH13_HAND + 9)))
        if n >= SH13_HAND:
            g['z'] = SEA_Z
        if landed:
            g.update(f=-1, head_bob=-6)
        st['gull'] = g
        if n < SH13_HAND:
            gi = ginfo_of(st, n)
            hang = np.array([gi['beak'][0] - 2, gi['beak'][1] + 2])
            u = seg(n, 50, 66) ** 2 * (3 - 2 * seg(n, 50, 66))
            u = u * u * (3 - 2 * u)
            pos = np.array(LANT) + (hang - np.array(LANT)) * u
            st['lantern'] = dict(x=pos[0], y=pos[1], lit=lant_lit, order=39.9, rot=6 * math.sin(n * 0.5) * u, col=STAR_COL)
        else:     # in his hand now, exactly as SH14 opens
            st['lantern'] = dict(x=hand[0], y=hand[1] + 1, lit=lant_lit, order=17.02, rot=2 * math.sin(n * 0.4), col=STAR_COL, attach='back')
    lt = st['lantern']
    st['glows'].append((lt['x'], lt['y'] + 20, 60, (220, 236, 255), 0.35, 1.0))
    u = eio(seg(n, 40, 131))
    cam = Cam(lerp(1500, 1120, u), lerp(640, 780, u), lerp(2.2, 1.7, u), focus=0.4, dofk=0.6)
    return st, cam, dict(vig=0.5, exposure=COLD['exp']), 0.0


_hand_cache = {}


def sh13_hand_at(n):
    if n not in _hand_cache:
        st = dawn_world(START_T['sh13'] + n / D, n, COLD, sun=stuck_sun(START_T['sh13'] + n / D, 1.0, warm=-0.15))
        _, _, info = sh13_mender(st, n, START_T['sh13'] + n / D)
        _hand_cache[n] = np.array(info['hands']['back'])
    return _hand_cache[n]


# ================================================================== SH14 starlight: thaw, and the thread turns gold
def sh14(n):
    a = da()['props']
    t = START_T['sh14'] + n / D
    thaw = ease(seg(n, 10, 48))
    s = stuck_sun(t, 1.0, warm=-0.15 + 0.3 * thaw)
    mid = sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(0.42))
    gpos = sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(0.4))
    props = {'match': (mid[0], mid[1], crack_dir_deg() + SUN_ROT)}
    if thaw < 1:
        props['glue'] = (gpos[0], gpos[1], 0.8, 1 - thaw)
    if n >= 50:
        props.pop('match')     # takes the useless splint off
    s['props'] = props
    L_ = mix_light(COLD, ROSE, 0.15 * thaw)
    st = dawn_world(t, n, L_, sun=s)
    b = moored(t)
    boat_items(st, n, b)
    st['ladder'] = ladder_from(b)
    kw = on_ladder(brow='up', mouth='o', eyes='wide', look=(1, -0.5))
    reach(kw, n, mid + [24, -8], 'armB')     # holds the lantern up to the crack
    if n >= 56:
        kw.update(mouth='grin', eyes='happy' if 76 <= n < 90 else 'open', brow='up')
        reach(kw, n, mid + [30, 18], 'armF')   # the needle, in the starlight
    info = cold_mender(st, n, kw, cold=1 - thaw * 0.8, breath=thaw < 0.6)
    hp = info['hands']['back']
    st['lantern'] = dict(x=hp[0], y=hp[1] + 1, lit=1.0, order=17.02, rot=2 * math.sin(n * 0.4), col=STAR_COL, attach='back')
    st['glows'].append((hp[0], hp[1] + 20, 90, (255, 226, 170), 0.25 + 0.3 * thaw, 1.0))
    if 0.05 < thaw < 1:
        r = rng(n)
        for q in range(3):
            k = (n + q * 4) % 10
            st['extra'].append(Item(assets().splash[q + 3], gpos[0] + r.normal(0, 6), gpos[1] + 8 + k * k * 1.2, scale=0.35, z=1.6, order=15.95,
                                    op=0.8, tint=(0.9, 0.95, 1.05), key=f'thaw{q}', boil=0.2))
    if n >= 56:
        # needle + thread: red becomes gold in the starlight
        fp = info['hands']['front']
        gold = ease(seg(n, 62, 80))
        ndir = np.array([-0.8, -0.6])
        tip = fp + ndir * 46
        q1 = L([fp, tip], 1.3, (196, 200, 206), order=17.03, z=0, shadow=2, emis=True)
        q1.attach = 'front'
        thc = tuple(int(a_ + (b_ - a_) * gold) for a_, b_ in zip(THREAD_RED, (246, 206, 92)))
        q2 = L(sag_line(fp + ndir * 2, fp + [10, 30], 6, 10), 1.0, thc, order=17.02, z=0, emis=True)
        q2.attach = 'front'
        st['extra'] += [q1, q2]
        if 62 <= n < 86:
            st['glows'] += sparkles(n, fp[0] + 5, fp[1] + 14, 6, 41, 16, (255, 230, 150), 0.6)
    st['gull'] = dict(x=b['x'] + 26, y=b['y'] - 14, f=-1, perched=True, mended=True, order=16.93, key='g', z=SEA_Z, scale=0.75, head_bob=-6)
    cam = Cam(lerp(870, 862, n / 107), 860, lerp(2.9, 3.1, n / 107), focus=1.6, dofk=0.7)
    return st, cam, dict(vig=0.5, exposure=lerp(COLD['exp'], 1.02, thaw)), 0.0


# ================================================================== SH15 kintsugi: gold stitches, the sun warms
GOLD_AT = [6, 30, 54, 78, 102]
GSTEP = 22


def sh15(n):
    t = START_T['sh15'] + n / D
    done = sum(1 for g_ in GOLD_AT if n >= g_ + 13)
    warm = lerp(0.15, 1.0, done / 5)
    s = stuck_sun(t, 1.0, warm=warm, gold=done)
    L_ = mix_light(mix_light(COLD, ROSE, 0.15), ROSE, done / 5 * 0.6)
    st = dawn_world(t, n, L_, sun=s)
    b = moored(t)
    boat_items(st, n, b)
    st['ladder'] = ladder_from(b)
    kw = on_ladder(brow='focus', mouth='line')
    cur = None
    for i, g_ in enumerate(GOLD_AT):
        if g_ <= n < g_ + GSTEP:
            cur = (i, (n - g_) / GSTEP)
    if cur is not None:
        i, u = cur
        (p0, p1), _ = gold_stitch(i)
        ctr = sun_local_to_world(s['x'], s['y'], s['rot'], (p0 + p1) / 2)
        out_pt, pull_pt = ctr + [24, -16], ctr + [34, 10]
        if u < 0.4:
            tip = out_pt + (ctr - out_pt) * ease(u / 0.4)
        elif u < 0.6:
            tip = ctr + [-2, 1]
        else:
            tip = ctr + (pull_pt - ctr) * ease((u - 0.6) / 0.4)
    else:
        j = min(done, 4)
        (p0, p1), _ = gold_stitch(j)
        tip = sun_local_to_world(s['x'], s['y'], s['rot'], (p0 + p1) / 2) + [26, -12]
    _, inf0 = mender_items(assets().mender, n, **kw)
    sh_ = inf0['shoulder']
    dvec = tip - sh_
    kw['armF'] = arm_for(dvec / (np.linalg.norm(dvec) + 1e-6), -1, 4)
    if n >= 126:
        kw.update(brow='up', mouth='grin', eyes='happy', tilt=-6)
    info = cold_mender(st, n, kw, cold=max(0, 0.6 - done * 0.15), breath=done < 3)
    hp = info['hands']['front']
    nd = tip - hp
    nd = nd / (np.linalg.norm(nd) + 1e-6)
    base = hp - nd * 4
    q1 = L([base, base + nd * 48], 1.3, (196, 200, 206), order=17.03, z=0, shadow=2.5, emis=True)
    last = done - 1
    if last >= 0:
        lp_ = sun_local_to_world(s['x'], s['y'], s['rot'], gold_stitch(last)[0][1])
    else:
        lp_ = sun_local_to_world(s['x'], s['y'], s['rot'], crack_point(0.0))
    q2 = L(sag_line(base + nd * 2, lp_, 5 + 3 * math.sin(n * 0.7), 12), 1.0, (246, 206, 92), order=17.02, z=0, emis=True)
    q1.attach = q2.attach = 'front'
    st['extra'] += [q1, q2]
    # the star-lantern hangs on the ladder top, warming the work
    top = np.array(LADDER_SUN[1])
    st['lantern'] = dict(x=top[0] + 6, y=top[1] - 4, lit=1.0, order=17.04, rot=1.5 * math.sin(n * 0.4), col=STAR_COL)
    st['glows'].append((top[0] + 6, top[1] + 16, 110, (255, 220, 160), 0.45, 1.0))
    for i, g_ in enumerate(GOLD_AT):
        if 0 <= n - (g_ + 13) < 8:
            c = sun_local_to_world(s['x'], s['y'], s['rot'], np.mean(gold_stitch(i)[0], axis=0))
            st['glows'].append((c[0], c[1], 30, (255, 220, 120), 0.5 * (1 - (n - g_ - 13) / 8), 1.0))
    st['gull'] = dict(x=b['x'] + 26, y=b['y'] - 14, f=-1, perched=True, mended=True, order=16.93, key='g', z=SEA_Z, scale=0.75,
                      head_bob=-6 + 4 * math.sin(n * 0.3))
    cam = sun_cam(n, 155, 2.85)
    return st, cam, dict(vig=0.5, exposure=lerp(1.02, 1.0, done / 5)), 0.0


# ================================================================== SH16 sunrise
RISE0, RISE1 = 12, 120


def sun_rise_pos(n):
    u = eio(seg(n, RISE0, RISE1))
    p = SUN_STUCK + (SUN_HIGH - SUN_STUCK) * u + np.array([-40 * math.sin(math.pi * u), 0])
    return p, lerp(SUN_ROT, 0, u), u


def sh16(n):
    t = START_T['sh16'] + n / D
    p, rot, u = sun_rise_pos(n)
    if u < 0.5:
        L_ = mix_light(mix_light(mix_light(COLD, ROSE, 0.15), ROSE, 0.6), ROSE, u * 2)
    else:
        L_ = mix_light(ROSE, DAY, (u - 0.5) * 2)
    s = dict(x=p[0], y=p[1], rot=rot, warm=1.0, crack=1.0, gold=5, order=15.5 if u < 0.35 else 10.5, glow=0.4 + 0.3 * u)
    st = dawn_world(t, n, L_, sun=s)
    # the boat rides the swell the rising sun leaves behind
    swell = 10 * math.sin(n * 0.5) * math.exp(-max(0, n - RISE0) / 40) * (n >= RISE0)
    bx = MOOR_X + 40 * ease(seg(n, RISE0, RISE1))
    wy, wr = float_on_wave(3, bx, t)
    b = dict(x=bx, y=wy + swell, rot=wr + 3 * math.sin(n * 0.5) * (n >= RISE0), order=16.9)
    boat_items(st, n, b)
    kw = boat_sit(b, -1, tilt=lerp(10, 34, ease(seg(n, RISE0, RISE1))), look=(1, -3), eyes='wide', brow='up', mouth='o', armF=40, armB=30)
    if n >= 70:
        kw.update(mouth='grin', armF=lerp(40, 160, ease(seg(n, 70, 78))), armB=lerp(30, 150, ease(seg(n, 70, 78))))
    if n >= 100:
        kw.update(eyes='happy')
    info = cold_mender(st, n, kw, cold=L_['frost'], breath=L_['frost'] > 0.5, shiver=L_['frost'] > 0.6)
    if n < 40:
        st['lantern'] = dict(x=LADDER_SUN[1][0] + 6, y=LADDER_SUN[1][1] - 4, lit=1.0, order=17.04, col=STAR_COL)
        st['ladder'] = ladder_from(b) if n < 12 else None
        if n >= 12:
            st['lantern'] = None
    gp = np.array([b['x'] + 26, b['y'] - 14])
    if n >= 60:
        GK = [(60, gp[0], gp[1]), (80, gp[0] + 50, gp[1] - 120),     # takes off up-right, away from the mender (never across him)
               (110, p[0] + 90, p[1] - 140), (143, p[0] + 160, p[1] - 200)]
        q, v = path(n, GK)
        dx = path(n + 1, GK)[0][0] - path(n - 1, GK)[0][0]
        st['gull'] = dict(x=q[0], y=q[1], f=1 if dx >= 0 else -1, flap=n * 1.6, perched=False, mended=True, order=16.97, key='g', z=SEA_Z, scale=0.8)
    else:
        st['gull'] = dict(x=gp[0], y=gp[1], f=-1, perched=True, mended=True, order=16.93, key='g', z=SEA_Z, scale=0.75, head_bob=lerp(-6, 20, seg(n, 20, 40)))
    # frost melts: drips from icicles and fence rails
    fr = L_['frost']
    if 0.05 < fr < 0.95:
        r = rng(n)
        for q_ in range(6):
            x = 1660 + r.random() * 300
            k = (n + q_ * 3) % 8
            st['glows'].append((x, 680 + k * 3, 3, (230, 240, 255), 0.4, 1.0))
    cam = Cam(lerp(980, 1010, eio(n / 143)), lerp(760, 560, eio(seg(n, RISE0, RISE1 + 10))), lerp(1.4, 1.0, eio(seg(n, RISE0, RISE1 + 10))),
              focus=1.2, dofk=0.6)
    return st, cam, dict(vig=0.42, exposure=L_['exp']), 0.0


# ================================================================== SH17 the mended sky
def sh17(n):
    t = START_T['sh17'] + n / D
    L_ = DAY
    s = dict(x=SUN_HIGH[0], y=SUN_HIGH[1] + 4 * math.sin(t * 0.8), rot=0.0, warm=1.0, crack=1.0, gold=5, order=10.5, glow=0.7)
    st = dawn_world(t, n, L_, sun=s, moon_glow=0.0)
    st['window'] = 0.0
    st['door'] = 1.0
    # back on the cliff: warm, scarf off, basking; the gull spreads its wings in the sun
    sitp = dict(sit=1.0, thighF=78, kneeF=74, thighB=72, kneeB=70)
    kw = M(1760, -1, armF=-38, armB=-48, lean=-14, tilt=24, look=(1, -2.5), eyes='happy', mouth='smile', **sitp)
    if n >= 60:
        kw.update(eyes='closed', mouth='smile')
    if n >= 96:
        kw.update(eyes='open', tilt=lerp(24, 8, seg(n, 96, 104)), look=(1.5, 0), mouth='grin')
    info = cold_mender(st, n, kw, cold=0.0, shiver=False, breath=False, scarf=False)
    st['gull'] = dict(x=1700, y=GROUND, f=-1, perched=True, mended=True, order=49, key='g', scale=0.8, wing_angle=lerp(8, 60, ease(seg(n, 20, 40))),
                      head_bob=-6)
    b = dict(x=1840, y=GROUND + 4 - 6, rot=-4, order=49.5, z=0.0)
    boat_items(st, n, b)
    st['extra'] += [Item(da()['scarf']['wrap'], 1810, 702, rot=10, scale=0.72, order=49.6, shadow=1.5, z=0.0)]
    if n < 48:
        cam = Cam(lerp(900, 980, eio(n / 47)), lerp(470, 520, eio(n / 47)), 0.95, focus=1.6, dofk=0.6)
    else:
        u = eio((n - 48) / 119)
        cam = Cam(lerp(1730, 1740, u), lerp(640, 645, u), lerp(2.8, 3.0, u), focus=0.0, dofk=0.7)
    return st, cam, dict(vig=0.4, exposure=1.0, grade=(1.0, 0.99, 0.95)), 0.0


# ================================================================== SH18 pull back: the studio in morning light
SET_RECT = (360.0, 150.0, 1560.0, 825.0)


def sh18_frame(n):
    a = assets()
    tp = a.table
    t = START_T['sh18'] + n / D
    s = dict(x=SUN_HIGH[0], y=SUN_HIGH[1] + 4 * math.sin(t * 0.8), rot=0.0, warm=1.0, crack=1.0, gold=5, order=10.5, glow=0.7)
    st = dawn_world(t, n, DAY, sun=s, moon_glow=0.0)
    st['door'] = 1.0
    kw = M(1760, -1, armF=-38, armB=-48, lean=-14, tilt=24, look=(1, -2.5), eyes='happy', mouth='smile', sit=1.0, thighF=78, kneeF=74, thighB=72, kneeB=70)
    st['keeper'] = kw
    st['gull'] = dict(x=1700, y=GROUND, f=-1, perched=True, mended=True, order=49, key='g', scale=0.8, wing_angle=60, head_bob=-6)
    boat_items(st, n, dict(x=1840, y=GROUND - 2, rot=-4, order=49.5, z=0.0))
    setcam = Cam(1200, 640, 0.84, focus=1.4, dofk=0.5)
    set_img = draw(st, setcam, 1000 + n, raw=True)
    set_img[..., 3] = 1.0
    sp = Sprite(set_img, (W / 2, H / 2), 1.6)
    items = [P(tp['wall'], z=3, order=0),
             Item(sp, (SET_RECT[0] + SET_RECT[2]) / 2, (SET_RECT[1] + SET_RECT[3]) / 2, z=0.3, order=5),
             P(tp['frametop'], z=0.0, order=9, shadow=4, shk=0.3), P(tp['frame'], z=0.0, order=10, shadow=16, shk=0.55),
             P(tp['table'], z=-0.2, order=6), P(tp['flute'], z=0.0, order=11),
             Item(tp['spool'], 190, 905, z=-0.6, order=20, shadow=10, shk=0.5),
             Item(da()['props']['glue_pot'], 1500, 1030, scale=3.0, z=-0.9, order=21.6, shadow=8, shk=0.45),
             Item(da()['props']['tape_roll'], 1700, 1000, scale=3.2, z=-0.8, order=21.6, shadow=8, shk=0.45),
             Item(tp['ruler'], 520, 968, rot=-1.5, z=-0.9, order=21, shadow=6, shk=0.45)]
    # wall: the sun sketch is crossed off, the lighthouse is pinned front and centre
    for k, (sx, sy, rr, sc) in enumerate([(-120, 160, -4, 1.3), (2060, 420, -3, 1.3), (2040, 120, 5, 1.6)]):
        items.append(Item(a.sketches[k], sx, sy, rot=rr, scale=sc, z=2.4, order=1, shadow=8, shk=0.45))
        items.append(Item(a.br, sx, sy - 60 * sc, scale=0.5, z=2.4, order=1.1, shadow=3))
    items.append(L([(-190, 100), (-50, 220)], 3.0, THREAD_RED, z=2.4, order=1.2, shadow=3))
    items.append(L([(-50, 100), (-190, 220)], 3.0, THREAD_RED, z=2.4, order=1.2, shadow=3))
    thread = sag_line((215, 830), (420, 1030), -10, 12).tolist() + sag_line((420, 1030), (1100, 1050), 8, 20).tolist()
    items.append(L(thread, 2.4, (230, 186, 80), z=-1.0, order=23, shadow=4, shk=0.45))
    u = eio(seg(n, 10, 84))
    cam = Cam(960, lerp(487.5, 560, u), lerp(1.6, 0.72, u), focus=0.0, dofk=0.35)
    f = render(items, cam, ambient=(1.04, 1.0, 0.94), frame_seed=n)
    # morning daylight from a window, top right
    add_glow(f, cam, 2400, -300, 1700, (255, 236, 200), 0.38)
    fade = 1 - ease(seg(n, 96, 107))
    return finish(f, 9000 + n, vig=0.42, exposure=fade, grade=(1.0, 0.99, 0.95))


def sh19_frame(n):
    a = assets()
    k = n
    sw = 6 * math.sin(k * 0.8) * math.exp(-k / 6)
    sw2 = 5 * math.sin(k * 0.8 + 1.5) * math.exp(-(k - 8) / 6) if k >= 8 else 0
    cam = Cam(0, 0, 1.0, 0, 0)
    y = lerp(-500, -40, ease(k / 6))
    y2 = lerp(-560, 90, ease((k - 8) / 6)) if k >= 8 else -900
    tag = EP_TAG()
    items = [Item(a.series_tag, 0, y, rot=sw, scale=1.25, order=1, shadow=10, shk=0.6),
             L([[147 * 1.25 * math.cos(math.radians(sw)), y - 25 * 1.25], [40, -700]], 1.6, (230, 186, 80), order=2, shadow=8),
             Item(tag, 30, y2, rot=sw2, scale=1.0, order=1, shadow=8, shk=0.6),
             L([[30 + 172 * math.cos(math.radians(sw2)), y2 - 12], [30 + 150, y + 40]], 1.2, (230, 186, 80), order=2, shadow=6)]
    bg = np.zeros((H, W, 4), np.float32)
    bg[..., :3] = np.array([0.06, 0.05, 0.04])
    bg[..., 3] = 1
    f = render(items, cam, ambient=(1, 0.96, 0.9), frame_seed=n, bg=bg)
    add_glow(f, cam, 0, y, 600, (255, 200, 120), 0.14)
    ex = ease(k / 4) * (1 - ease(seg(k, 50, 59)))
    return finish(f, 9500 + n, vig=0.6, exposure=ex)


_EPTAG = None


def EP_TAG():
    global _EPTAG
    if _EPTAG is None:
        _EPTAG = build_title('Episode 2  ·  The Cracked Sun', res=2.4, w=380, h=58, size=24)
    return _EPTAG


# ================================================================== sequence
SHOTS = [
    ('sh01', 84, sh01, 'Hook: macro — frost creeps over golden paper; a crack runs across it'),
    ('sh02', 108, sh02, 'Pre-dawn wide, frost everywhere; series title; the gull sleeps on the roof'),
    ('sh03', 132, sh03, 'Dawn begins — the sun climbs, CRACKS, shudders and sinks back; the morning stays cold blue'),
    ('sh04', 108, sh04, 'The mender steps out in a scarf, shivering; no sun; the gull hops onto his shoulder'),
    ('sh05', 84, sh05, 'At the edge: the cracked sun is stuck low in the sea'),
    ('sh06', 132, sh06, 'He folds a paper boat — sheet, fold, fold, boat — and holds it up'),
    ('sh07', 96, sh07, 'The winch lowers the boat down the cliff face; the gull works the crank'),
    ('sh08', 132, sh08, 'Rowing out through the tissue-paper mist'),
    ('sh09', 132, sh09, 'Attempt 1: tape across the crack — the frost curls it off; the crack grows'),
    ('sh10', 120, sh10, 'Attempt 2: glue — it freezes to ice; the crack grows'),
    ('sh11', 120, sh11, 'Attempt 3: a matchstick splint — too short; the crack runs past both ends'),
    ('sh12', 96, sh12, 'Low point: hugging himself in the boat; the sun dims; the gull looks back at the cliff'),
    ('sh13', 132, sh13, 'The gull fetches the star-lantern from the fence post and flies it out'),
    ('sh14', 108, sh14, 'Starlight thaws the ice; in its light the red thread turns gold'),
    ('sh15', 156, sh15, 'Kintsugi: five gold stitches; the sun warms; the sky blushes'),
    ('sh16', 144, sh16, 'Sunrise — the gold-seamed sun climbs; colour turns rose, then gold; frost melts'),
    ('sh17', 168, sh17, 'The mended sky: sun and moon both repaired; back on the cliff, basking'),
    ('sh18', 108, None, 'Pull back: the studio in morning light; the sun sketch crossed off, the lighthouse pinned up'),
    ('sh19', 60, None, 'End card: The Little Mender — Episode 2 · The Cracked Sun'),
]
EP = Episode(SHOTS, special={'sh18': sh18_frame, 'sh19': sh19_frame},
             pose_reset={('sh17', 48)}, accents=(), impacts={('sh03', CRACK_N), ('sh03', CRACK_N + 1)})
START_T = EP.START_T
TOTAL_T = EP.TOTAL_T
FN = EP.FN
POSE_RESET = EP.POSE_RESET
ACCENTS = EP.ACCENTS
IMPACTS = EP.IMPACTS
state = EP.state
frame = EP.frame
smoothed_poses = EP.smoothed_poses
GAITS_REF = GAITS
