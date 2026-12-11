"""The Moon Mender — shot list. Every function maps a drawing index n (12 drawings/s) to a set state + camera."""
import os as _os
ROOT = _os.environ.get('STUDIO_ROOT') or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import math, os, pickle
import numpy as np, cv2
from lib.setpieces import *
from lib.puppet import build_mender, mender_items, build_gull, gull_items, arm_for as arm_for2
from lib.fx import build_mist, mist_items, motes, sparkles

D = 12  # drawings per second
SHOTS = [('s1', 84), ('s2', 54), ('s3', 54), ('s4', 66), ('s5', 90), ('s6', 78), ('s7', 90), ('s8', 84), ('s9', 90)]
START = {}
_t = 0.0
for _k, _n in SHOTS:
    START[_k] = _t
    _t += _n / D
TOTAL = _t

AMB_BRIGHT = (0.97, 0.97, 1.0)
AMB_DARK = (0.33, 0.37, 0.56)
AMB_LANTERN = (0.40, 0.43, 0.60)


def clamp(u, a=0.0, b=1.0):
    return max(a, min(b, u))


def ease(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


def eio(u):
    u = clamp(u)
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def seg(n, a, b):
    return clamp((n - a) / float(b - a))


def lerp(a, b, u):
    if isinstance(a, (tuple, list, np.ndarray)):
        return tuple(float(x) + (float(y) - float(x)) * u for x, y in zip(a, b))
    return a + (b - a) * u


# ------------------------------------------------------------------ assets
class NS(dict):
    __getattr__ = dict.__getitem__


def build_ladder():
    res = 3
    polys = [rect(-10, -104, -6.5, 0), rect(6.5, -104, 10, 0)]
    for k in range(7):
        y = -10 - k * 14
        polys.append(rect(-8, y - 1.6, 8, y + 1.6))
    return piece(polys, tex_wood((214, 186, 140), period=3, vertical=True), res=res, edge='cut', seed=1301, pivot=(0, 0))


def build_needle():
    return None


def build_puff():
    return piece([circle(0, 0, 7, 30), circle(6, -2, 5, 24), circle(-5, 1, 4.5, 24)], tex_fabric((236, 236, 232), 1.2, 0.3),
                 res=3, edge='torn', seed=1401, rough=1.4)


def build_dowel_hi():
    return piece([rect(840, 50, 1160, 80)], tex_wood((150, 108, 66), period=9), res=6, edge='cut', seed=2011)


def build_table_props():
    out = {}
    out['wall'] = piece([rect(-600, -400, 2600, 900)], tex_painted((70, 60, 54), (58, 50, 46), streak=0.05, angle=0.1, scale=2),
                        res=0.4, edge='none', seed=1501, pad=2)
    out['table'] = piece([rect(-700, 860, 2700, 1700)], tex_wood((150, 108, 70), period=22, scale=2.2), res=0.7, edge='cut', seed=1502,
                         post=post_glue([(300, 1000, 30), (1500, 1060, 22)], 5))
    frame_outer = rect(326, 116, 1594, 866)
    frame_hole = rect(360, 150, 1560, 825)
    out['frame'] = piece([frame_outer], tex_painted((176, 146, 108), (160, 130, 94), streak=0.05, angle=0.0, scale=1.5),
                         res=1.0, edge='cut', seed=1503, holes=[frame_hole],
                         post=chain_post(post_pencil([((340, 135), (1580, 135)), ((340, 845), (1580, 845))], 0.12),
                                         post_glue([(345, 840, 12), (1575, 140, 10)], 6)))
    out['frametop'] = piece([np.array([[326, 117], [1594, 117], [1572, 96], [348, 96]], np.float32)],
                            tex_paper((198, 170, 130), mottle=0.06), res=1.0, edge='cut', seed=1504)
    out['flute'] = piece([rect(326, 862, 1594, 872)], tex_paper((150, 120, 86)), res=1.0, edge='cut', seed=1505,
                         post=post_pencil([((326 + k * 7, 863), (329 + k * 7, 871)) for k in range(180)], 0.3, (90, 66, 44)))
    # spool (big, real-size) of the same red thread
    sp = []
    sp.append(Item(piece([rect(-46, -12, 46, 0)], tex_wood((196, 156, 104), period=4), res=1.4, edge='cut', seed=1510), 0, -6, order=1, shadow=2))
    sp.append(Item(piece([rect(-46, -112, 46, -100)], tex_wood((196, 156, 104), period=4), res=1.4, edge='cut', seed=1511), 0, -106, order=1, shadow=2))
    sp.append(Item(piece([rect(-36, -100, 36, -12)], tex_fabric(THREAD_RED, period=2.4, contrast=0.35), res=1.4, edge='cut', seed=1512,
                         post=post_pencil([((-36, -100 + k * 2.6), (36, -98 + k * 2.6)) for k in range(34)], 0.2, (90, 20, 20))), 0, -56, order=0))
    out['spool'] = bake(sp, -52, -118, 52, 4, 1.4, (0, 0))
    # pincushion (tomato) with pins
    pc = [Item(piece([ellipse(0, -36, 58, 38, 80)], tex_fabric((176, 44, 40), 2.2, 0.3), res=1.4, edge='cut', seed=1520,
                     post=post_stitch([[0, -74], [0, 2]], (110, 26, 26), 5, 3, 1.0)), 0, -36, order=0),
          Item(piece([np.array([[-14, -74], [0, -84], [14, -74], [0, -70]], np.float32)], tex_fabric((70, 110, 52), 1.6), res=1.4, edge='cut', seed=1521),
               0, -76, order=1, shadow=1.5)]
    for k, (px, py, a) in enumerate([(-30, -60, -30), (-8, -70, -8), (20, -64, 22), (38, -44, 50)]):
        tip = np.array([px, py])
        d = rot2([0, -1], a)
        pc.append(L([tip, tip + d * 34], 1.4, (205, 208, 212), order=2 + k, shadow=2, shk=0.3))
        hd = tip + d * 36
        pc.append(Item(piece([circle(0, 0, 4.5, 20)], tex_paper([(230, 196, 70), (60, 110, 170), (230, 230, 220), (60, 140, 90)][k]),
                             res=2, edge='cut', seed=1530 + k, bevel=1.6), hd[0], hd[1], order=2.5 + k, shadow=2))
    out['pin'] = bake(pc, -75, -130, 75, 6, 1.4, (0, 0))
    ruler = piece([rect(0, 0, 820, 34)], tex_wood((222, 196, 146), period=5), res=1.0, edge='cut', seed=1540,
                  post=post_pencil([((10 + k * 10, 0), (10 + k * 10, 8 if k % 5 else 15)) for k in range(80)], 0.55, (40, 30, 20)), pivot=(0, 0))
    out['ruler'] = ruler
    scraps = []
    r = rng(1550)
    for k in range(6):
        c = [(46, 74, 124), (242, 229, 196), (110, 84, 58), (88, 112, 158), (242, 229, 196), (166, 70, 48)][k]
        pts = ellipse(0, 0, 12 + r.random() * 14, 7 + r.random() * 8, 18, r.random() * 3)
        scraps.append(piece([pts], tex_paper(c), res=1.6, edge='torn' if k % 2 else 'cut', seed=1560 + k))
    out['scraps'] = scraps
    # the leftover sheet the moon was cut from (a circle-shaped hole)
    out['offcut'] = piece([rect(0, 0, 150, 70)], tex_paper((242, 229, 196), mottle=0.06), res=1.4, edge='cut', seed=1570,
                          holes=[circle(75, 82, 46, 80)], pivot=(75, 35))
    return out


def build_sketches():
    out = []
    for k in range(3):
        def post(c, mask, mn, res, k=k):
            m = np.zeros(mask.shape, np.float32)
            hh, ww = mask.shape
            r = rng(4100 + k)
            if k == 0:   # a cracked paper sun
                cv2.circle(m, (ww // 2, hh // 2), int(hh * 0.28), 1.0, max(1, int(res)), cv2.LINE_AA)
                for a in range(12):
                    ang = a * math.pi / 6
                    p0 = (int(ww / 2 + math.cos(ang) * hh * 0.33), int(hh / 2 + math.sin(ang) * hh * 0.33))
                    p1 = (int(ww / 2 + math.cos(ang) * hh * 0.43), int(hh / 2 + math.sin(ang) * hh * 0.43))
                    cv2.line(m, p0, p1, 1.0, max(1, int(res)), cv2.LINE_AA)
                pts = [(int(ww / 2 - hh * 0.05), int(hh / 2 - hh * 0.28)), (int(ww / 2 + hh * 0.04), int(hh / 2 - hh * 0.1)),
                       (int(ww / 2 - hh * 0.03), int(hh / 2 + hh * 0.05)), (int(ww / 2 + hh * 0.06), int(hh / 2 + hh * 0.28))]
                for i in range(3):
                    cv2.line(m, pts[i], pts[i + 1], 1.0, max(1, int(res * 1.6)), cv2.LINE_AA)
            elif k == 1:  # the little mender, sketched
                cv2.circle(m, (ww // 2, int(hh * 0.35)), int(hh * 0.12), 1.0, max(1, int(res)), cv2.LINE_AA)
                cv2.line(m, (int(ww * 0.4), int(hh * 0.5)), (int(ww * 0.6), int(hh * 0.5)), 1.0, max(1, int(res)), cv2.LINE_AA)
                cv2.line(m, (int(ww * 0.4), int(hh * 0.5)), (int(ww * 0.32), int(hh * 0.8)), 1.0, max(1, int(res)), cv2.LINE_AA)
                cv2.line(m, (int(ww * 0.6), int(hh * 0.5)), (int(ww * 0.68), int(hh * 0.8)), 1.0, max(1, int(res)), cv2.LINE_AA)
                cv2.line(m, (int(ww * 0.32), int(hh * 0.8)), (int(ww * 0.68), int(hh * 0.8)), 1.0, max(1, int(res)), cv2.LINE_AA)
                cv2.line(m, (int(ww * 0.42), int(hh * 0.24)), (int(ww * 0.3), int(hh * 0.12)), 1.0, max(1, int(res)), cv2.LINE_AA)
            else:         # a lighthouse with a broken lamp
                cv2.line(m, (int(ww * 0.42), int(hh * 0.85)), (int(ww * 0.46), int(hh * 0.3)), 1.0, max(1, int(res)), cv2.LINE_AA)
                cv2.line(m, (int(ww * 0.58), int(hh * 0.85)), (int(ww * 0.54), int(hh * 0.3)), 1.0, max(1, int(res)), cv2.LINE_AA)
                cv2.rectangle(m, (int(ww * 0.43), int(hh * 0.18)), (int(ww * 0.57), int(hh * 0.3)), 1.0, max(1, int(res)), cv2.LINE_AA)
                for yy in (0.45, 0.6, 0.75):
                    cv2.line(m, (int(ww * 0.44), int(hh * yy)), (int(ww * 0.56), int(hh * yy)), 1.0, max(1, int(res)), cv2.LINE_AA)
                cv2.line(m, (int(ww * 0.45), int(hh * 0.2)), (int(ww * 0.55), int(hh * 0.28)), 1.0, max(1, int(res * 1.5)), cv2.LINE_AA)
            m = cv2.GaussianBlur(m, (0, 0), 0.7) * (0.6 + 0.4 * vnoise(hh, ww, 6, 9, 2))
            return c * (1 - 0.6 * m[..., None]) + np.array([0.22, 0.22, 0.26]) * 0.6 * m[..., None]
        out.append(piece([rect(0, 0, 150, 120)], tex_paper((232, 224, 204), mottle=0.06), res=1.2, edge='torn' if k == 1 else 'cut',
                         seed=4000 + k, post=post, pivot=(75, 60)))
    return out


def load_assets():
    path = (ROOT + '/assets_cache/library.pkl')
    if os.path.exists(path):
        return NS(pickle.load(open(path, 'rb')))
    t = {}
    t['sky'], t['tape'] = build_sky()
    t['clouds'] = build_clouds()
    t['isl'] = build_island()
    t['stars'] = [build_star(r, 1100 + i) for i, (x, y, r) in enumerate(STARS)]
    t['dow'], t['br'], t['hook'] = build_dowel()
    t['dow_hi'] = build_dowel_hi()
    t['moon'] = {s: build_moon(s) for s in ('whole', 'torn', 'stitched')}
    t['waves'] = [build_wave(i) for i in range(6)]
    t['cliff'] = build_cliff()
    t['gb'] = build_grass(True)
    t['gf'] = build_grass(False)
    t['house'] = build_house()
    t['fence'] = build_fence()
    t['spool'] = build_spool()
    t['lt'] = build_lantern()
    t['kp'] = build_keeper()
    t['title'] = build_title()
    t['ladder'] = build_ladder()
    t['puff'] = build_puff()
    t['splash'] = [build_splash(1600 + k, 6 + (k % 4) * 2.5) for k in range(12)]
    t['crown'] = build_crown()
    t['reel'] = build_rod()
    t['table'] = build_table_props()
    t['mender'] = build_mender()
    t['gull'] = build_gull()
    t['mist'] = build_mist()
    t['sketches'] = build_sketches()
    t['ep_tag'] = build_title('Episode 1  ·  The Moon Mender', res=2.4, w=380, h=58, size=24)
    t['series_tag'] = build_title('The Little Mender', res=2.4)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pickle.dump(t, open(path, 'wb'))
    return NS(t)


A = None


def assets():
    global A
    if A is None:
        A = load_assets()
    return A


# ------------------------------------------------------------------ world
def moon_top(m):
    return np.array([m['x'], m['y']]) + rot2([0, -136], m['rot'])


def default_state(t):
    return dict(t=t, amb=AMB_BRIGHT,
                moon=dict(x=MOON_HANG[0], y=MOON_HANG[1], rot=0.0, state='whole', order=10, z=2.2, bright=1.0, glow=0.30,
                          stitches=None, shadow=7, wet=0.0, scale=1.0),
                hang_thread=True, hook_rot=0.0, door=0.0, window=1.0, keeper=None, lantern=None, gull=None, mist=0.6,
                stars_lit=[1.0] * len(STARS), star_over={}, extra=[], glows=[], ladder=('house',), wave_boost=1.0)


def star_item_list(st, t, n):
    a = assets()
    out, gl = [], []
    for i, (x, y, r) in enumerate(STARS):
        lit = st['stars_lit'][i]
        ov = st['star_over'].get(i)
        tw = 3.0 * math.sin(n * 0.7 + i * 1.7)
        if ov is None:
            sx, sy, rot, sc, op = x, y, tw, 1.0, 1.0
        else:
            sx, sy, rot, sc, op = ov[:5]
        wx = x + (ov[5] if ov is not None and len(ov) > 5 else 0)
        wire_end = (wx, y - r * 0.9) if ov is not None else (x, y - r * 0.9)
        sop = st.get('stars_op', 1.0)
        op = op * sop
        out.append(L([[x, -420], list(wire_end)], 0.9, (34, 32, 36), z=4.5, order=4.9, par=0.95, shadow=3, shk=0.18, op=sop))
        if op > 0.01:
            out.append(Item(a.stars[i], sx, sy, rot=rot, scale=sc, z=4.5, order=5, par=0.95, shadow=4, shk=0.3,
                            tint=(0.78 + 0.4 * lit,) * 3, op=op, boil=0.3 if ov is not None else 0, key=f'star{i}'))
            if lit > 0.02:
                gl.append((sx, sy, r * 2.4, (255, 214, 140), 0.20 * lit * (0.85 + 0.15 * math.sin(n * 1.3 + i)), 0.95))
    return out, gl


def world(st, n):
    a = assets()
    t = st['t']
    it, gl = [], []
    sky = a.sky
    it.append(P(sky, z=9, par=0.9, order=0))
    it.append(Item(a.tape, 140, -40, rot=-7, z=9, par=0.9, order=1, shadow=3, shk=0.3))
    it.append(Item(a.tape, 2280, -55, rot=6, z=9, par=0.9, order=1, shadow=3, shk=0.3))
    for k, (spr, x, y) in enumerate(a.clouds):
        it.append(Item(spr, x + 2.5 * t * (1 if k % 2 else -1), y, z=6, par=0.94, order=3, shadow=8, shk=0.22, tint=st.get('cloud_tint')))
    s_it, s_gl = star_item_list(st, t, n)
    it += s_it
    gl += s_gl
    it.append(P(a.dow, z=2.2, order=8, shadow=5, shk=0.4))
    it.append(Item(a.br, 262, 64, z=2.2, order=8.1, shadow=2))
    it.append(Item(a.br, 1738, 64, z=2.2, order=8.1, shadow=2))
    it.append(Item(a.hook, 1000, 80, rot=st['hook_rot'], z=2.2, order=9, shadow=4))
    m = st['moon']
    if m is not None:
        spr = a.moon[m['state']]
        wet = m.get('wet', 0)
        tint = np.array([1.0, 1.0, 1.0]) * m['bright'] * (1 - wet * np.array([0.22, 0.18, 0.08]))
        it.append(Item(spr, m['x'], m['y'], rot=m['rot'], scale=m.get('scale', 1), z=m['z'], order=m['order'], shadow=m['shadow'], shk=0.42,
                       emis=True, tint=tuple(tint), boil=m.get('boil', 0), key='moon'))
        if m.get('stitches') is not None:
            for p0, p1 in stitch_segments(m['stitches']):
                q0 = np.array([m['x'], m['y']]) + rot2(p0, m['rot'])
                q1 = np.array([m['x'], m['y']]) + rot2(p1, m['rot'])
                it.append(L([q0, q1], 1.6, THREAD_RED, z=m['z'], order=m['order'] + 0.01, shadow=0.6, shk=0.4, emis=True))
        if m['glow'] > 0:
            gl.append((m['x'], m['y'], 470 * m.get('scale', 1), (255, 230, 182), m['glow'], 1.0))
        if st['hang_thread']:
            tp = moon_top(m)
            ha = np.array([1000, 80]) + rot2([-8, 49], st['hook_rot'])
            it.append(L([ha, tp], 1.15, THREAD_RED, z=2.2, order=9.5, shadow=5, shk=0.35))
    for i in range(6):
        x, y = wave_pos(i, t)
        it.append(Item(a.waves[i], x, y, z=WAVES[i][7], order=(14 + i) if i < 4 else (80 + i), shadow=7, shk=0.32,
                       tint=(st['wave_boost'],) * 3))
    it.append(Item(a.isl, 20, 760, z=4, par=0.96, order=12, shadow=3, shk=0.25))
    it.append(Item(a.cliff, 1440, 680, z=0.1, order=18))
    it.append(P(a.gb, z=0.1, order=19, shadow=2.5, shk=0.35))
    it.append(P(a.gf, z=-0.05, order=70, shadow=2, shk=0.35))
    for h in house_items(a.house, st['door'], st['window'], order=20):
        h.z = 0.25
        it.append(h)
    if st['window'] > 0:
        gl.append((2108, 631, 95, (255, 184, 92), 0.45 * st['window'], 1.0))
        if st['door'] > 0:
            gl.append((2189, 672, 110, (255, 168, 86), 0.42 * st['door'], 1.0))
    for f in fence_items(a.fence, 30):
        f.z = 0.05
        it.append(f)
    sp_ = st.get('spool_pos', SPOOL)
    if sp_ is not None:
        it.append(Item(a.spool, sp_[0], sp_[1], rot=sp_[2] if len(sp_) > 2 else 0, z=0.05, order=sp_[3] if len(sp_) > 3 else 32, shadow=3))
    lad = st['ladder']
    if lad:
        if lad[0] == 'house':
            b, tp = np.array([2040.0, 703.0]), np.array([2072.0, 606.0])
        else:
            b, tp = np.array(lad[1]), np.array(lad[2])
        ang = math.degrees(math.atan2(tp[0] - b[0], -(tp[1] - b[1])))
        sc = np.linalg.norm(tp - b) / 104
        it.append(Item(a.ladder, b[0], b[1], rot=ang, scale=sc, z=(lad[4] if len(lad) > 4 else 0.15), order=(lad[3] if len(lad) > 3 else (33 if lad[0] == 'house' else 45)), shadow=4))
    if st['keeper'] is not None:
        kw = dict(st['keeper'])
        ki, info = mender_items(a.mender, n, **kw)
        it += ki
        st['_info'] = info
    if st.get('gull') is not None:
        gw = dict(st['gull'])
        gi, ginfo = gull_items(a.gull, n, **gw)
        it += gi
        st['_ginfo'] = ginfo
    if st.get('mist', 0) > 0:
        it += mist_items(a.mist, t, st['mist'])
    if st.get('lantern') is not None and st['lantern'].get('lit', 1) > 0.3 and st.get('motes', True):
        lt_ = st['lantern']
        gl += motes(n, lt_['x'], lt_['y'] + 10, 46, 7, 77, strength=0.35 * lt_.get('lit', 1))
    if st['lantern'] is not None:
        lt = st['lantern']
        li, gc = lantern_items(a.lt, lt['x'], lt['y'], lt.get('lit', 1.0), lt.get('rot', 0.0), lt.get('order', 60))
        for q in li:
            q.z = 0.0
        it += li
        if lt.get('lit', 1) > 0.01:
            c = lt.get('col', (255, 196, 110))
            gl.append((gc[0], gc[1] - 8, 130, c, 0.55 * lt.get('lit', 1), 1.0))
            gl.append((gc[0], gc[1] - 8, 28, c, 0.6 * lt.get('lit', 1), 1.0))
    it += st['extra']
    gl += st['glows']
    return it, gl


def draw(st, cam, n, size=(W, H), fin=None, raw=False, shake=0.0):
    it, gl = world(st, n) if st.get('_items') is None else st['_items']
    c2 = cam
    if shake:
        r = rng(n * 31 + 7)
        c2 = Cam(cam.cx + r.normal(0, shake) / cam.zoom, cam.cy + r.normal(0, shake) / cam.zoom, cam.zoom, cam.focus, cam.dofk)
    f = render(it, c2, size=size, ambient=st['amb'], frame_seed=n)
    for (x, y, rad, c, s, par) in gl:
        add_glow(f, c2, x, y, rad, c, s, par)
    if raw:
        return f
    return finish(f, n, **(fin or {}))


# ------------------------------------------------------------------ helpers for props
def rod_items(base, ang, length=66, bend=0.0, line_to=None, order=58, reel=True, line_op=0.85):
    """ang: degrees screen-space. bend: bends tip toward +y."""
    a = assets()
    d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
    nrm = np.array([-d[1], d[0]])
    pts = []
    for u in np.linspace(0, 1, 9):
        p = np.array(base) + d * length * u + np.array([0, 1]) * bend * u * u * length * 0.3
        pts.append(p)
    pts = np.array(pts)
    it = [L(pts[:5], 2.6, (112, 78, 48), order=order, shadow=3, shk=0.35, z=0),
          L(pts[4:], 1.6, (126, 88, 54), order=order, shadow=3, shk=0.35, z=0)]
    if reel:
        rp = np.array(base) + d * 9
        it.append(Item(a.reel, rp[0], rp[1], order=order + 0.1, shadow=2, z=0))
    tip = pts[-1]
    if line_to is not None:
        lt = np.array(line_to, np.float32)
        if lt.ndim == 1:
            lt = np.array([tip, lt])
        else:
            lt = np.vstack([tip, lt])
        it.append(L(lt, 0.7, (232, 230, 220), order=order - 0.2, op=line_op, shadow=3, shk=0.2, z=0))
    return it, tip


def sag_line(a, b, sag=6.0, n=14):
    a, b = np.array(a, float), np.array(b, float)
    return np.array([a + (b - a) * u + np.array([0, sag * math.sin(math.pi * u)]) for u in np.linspace(0, 1, n)])


def arm_for(world_vec, f, lean=0.0):
    lx, ly = world_vec[0] * f, world_vec[1]
    phi = math.degrees(math.atan2(-lx, ly))
    return lean - phi
