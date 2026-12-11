"""EP02 'The Cracked Sun' set pieces: dawn/day skies, the paper sun, frost & icicles, repair props,
the paper boat (four fold stages), the knitted scarf. Cached in assets_cache/dawn.pkl."""
import os as _os
ROOT = _os.environ.get('STUDIO_ROOT') or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import math, os, pickle
import numpy as np, cv2
from lib.engine import *
from lib.setpieces import piece, P, post_vgrad, post_specks, post_pencil, post_glue, rot2, GROUND, THREAD_RED

SUN_R = 120.0
GOLD = (226, 178, 72)


def build_skies():
    out = {}
    for name, top, hor, c1, c2 in [('dawn', (78, 76, 128), (240, 172, 150), (150, 120, 160), (120, 100, 150)),
                                   ('day', (118, 168, 212), (250, 226, 182), (150, 190, 220), (170, 200, 225))]:
        tex = tex_painted(c1, c2, streak=0.05, angle=0.12, mottle=0.08, scale=1.4, mix=0.5)

        def post(c, mask, mn, res, top=top, hor=hor):
            hh = mask.shape[0]
            yy = (np.arange(hh, dtype=np.float32) + mn[1]) / res
            t = np.clip((yy + 300) / 1140.0, 0, 1)[:, None, None] ** 1.3
            g = col(top) * (1 - t) + col(hor) * t
            lum = c.mean(axis=2, keepdims=True) / (c.mean() + 1e-6)
            return np.clip(g * (0.82 + 0.18 * lum), 0, 1)
        out[name] = piece([rect(-700, -500, 3100, 1700)], tex, res=0.5, edge='none', seed=5101 if name == 'dawn' else 5102,
                          post=chain_post(post, post_specks(120, 5103, (255, 250, 240), 0.12, 1.2)), pad=2)
    return out


def build_sun():
    res = 2.4
    R = SUN_R
    rays = []
    for k, (rr, nray, c, rot0) in enumerate([(R + 44, 18, (232, 128, 48), 0), (R + 30, 18, (244, 162, 60), 10)]):
        pts = []
        for i in range(nray * 2):
            a = math.radians(rot0 + i * 180 / nray)
            rad = rr if i % 2 == 0 else R - 6
            pts.append([rad * math.cos(a), rad * math.sin(a)])
        rays.append(piece([np.array(pts, np.float32)], tex_paper(c, mottle=0.09, fib=0.07), res=res, edge='cut', seed=5200 + k, bevel=1.2))
    disc = piece([circle(0, 0, R, 200)], tex_paper((240, 186, 76), mottle=0.07, color2=(248, 204, 108), mix=0.5), res=res, edge='cut',
                 seed=5210, bevel=1.4, post=chain_post(post_pencil([((-3, 0), (3, 0)), ((0, -3), (0, 3))], 0.35),
                                                      post_glue([(-40, 30, 30), (50, -40, 22)], 7)))
    inner = piece([circle(0, 0, R * 0.62, 140)], tex_paper((250, 212, 120), mottle=0.06), res=res, edge='torn', seed=5211, bevel=0.9)
    swirl = piece([circle(0, 0, R * 0.3, 80)], tex_paper((252, 226, 150), mottle=0.05), res=res, edge='torn', seed=5212, bevel=0.8)
    items = [Item(rays[0], 0, 0, order=0), Item(rays[1], 0, 0, order=1, shadow=2, shk=0.3), Item(disc, 0, 0, order=2, shadow=3, shk=0.35),
             Item(inner, -6, 4, order=3, shadow=1.5, shk=0.3), Item(swirl, -10, 8, order=4, shadow=1.0, shk=0.3)]
    return bake(items, -R - 52, -R - 52, R + 52, R + 52, res, (0, 0))


def crack_path():
    """the crack, from the rim (index 0) inward. Sun-local coordinates."""
    r = rng(5301)
    a = np.array([116.0, -31.0])
    b = np.array([62.0, -74.0])
    pts = []
    for i in range(12):
        u = i / 11
        p = a + (b - a) * u
        if 0 < i < 11:
            p = p + rng(5301 + i).normal(0, 3.2, 2)
        pts.append(p)
    return np.array(pts, np.float32)


def crack_items(sx, sy, srot, frac, order, z=1.6, emis=True, gold=False):
    """visible crack up to fraction frac (0..1) of its length, transformed to world."""
    cp = crack_path()
    seglen = np.linalg.norm(np.diff(cp, axis=0), axis=1)
    tot = seglen.sum()
    want = tot * clamp01(frac)
    pts = [cp[0]]
    acc = 0.0
    for i, s in enumerate(seglen):
        if acc + s >= want:
            u = (want - acc) / (s + 1e-9)
            pts.append(cp[i] + (cp[i + 1] - cp[i]) * u)
            break
        acc += s
        pts.append(cp[i + 1])
    if len(pts) < 2 or want < 1:
        return []
    c, s_ = math.cos(math.radians(srot)), math.sin(math.radians(srot))
    W_ = np.array([[sx + c * p[0] - s_ * p[1], sy + s_ * p[0] + c * p[1]] for p in pts])
    if gold:
        return [L(W_, 2.6, (246, 206, 92), order=order + 0.02, z=z, emis=True, shadow=0.6, shk=0.3),
                L(W_ + [0.4, -0.6], 0.8, (255, 244, 196), order=order + 0.03, z=z, emis=True)]
    return [L(W_ + [1.0, -1.0], 1.6, (255, 236, 190), order=order + 0.01, z=z, emis=emis),
            L(W_, 2.2, (110, 62, 30), order=order + 0.02, z=z, emis=emis)]


def clamp01(v):
    return max(0.0, min(1.0, v))


def sun_local_to_world(sx, sy, srot, p):
    c, s_ = math.cos(math.radians(srot)), math.sin(math.radians(srot))
    return np.array([sx + c * p[0] - s_ * p[1], sy + s_ * p[0] + c * p[1]])


def build_frost():
    out = {}
    # frost fringe along the cliff-top grass (white torn paper tips)
    for k, (hmin, hmax) in enumerate([(6, 14), (3, 8)]):
        r = rng(5400 + k)
        pts = [[1566, 706]]
        x = 1566
        while x < 2950:
            w = 5 + r.random() * 5
            pts.append([x + w * 0.5, GROUND + 2 - (hmin + r.random() * (hmax - hmin))])
            pts.append([x + w, GROUND + 3])
            x += w
        pts += [[2950, 708]]
        out['grass%d' % k] = piece([np.array(pts, np.float32)], tex_paper((236, 242, 250), mottle=0.05, fib=0.1), res=2.0, edge='torn', seed=5410 + k,
                                   rough=0.6, rim_k=0.2)
    # icicles: a row of thin paper triangles, reusable under rails, eaves, the sun's rim
    r = rng(5420)
    tris = []
    x = 0
    while x < 120:
        w = 3 + r.random() * 3
        h = 6 + r.random() * 14
        tris.append(np.array([[x, 0], [x + w, 0], [x + w * 0.5, h]], np.float32))
        x += w + r.random() * 3
    out['icicles'] = piece(tris + [rect(0, -2, 120, 1)], tex_paper((226, 236, 250), mottle=0.04), res=3.0, edge='cut', seed=5421, bevel=1.4, pivot=(0, 0))
    # roof frost: a white strip along both roof edges
    out['roof'] = piece([np.array([[2046, 596], [2150, 504], [2254, 596], [2244, 600], [2150, 514], [2056, 600]], np.float32)],
                        tex_paper((238, 244, 252), mottle=0.05), res=2.2, edge='torn', seed=5430, rough=0.8)
    return out


def build_repair_props():
    out = {}
    out['tape'] = piece([rect(-18, -5, 18, 5)], tex_paper((222, 206, 160), mottle=0.04, fib=0.03), res=3.2, edge='torn', seed=5501, bevel=0.5,
                        rough=0.7)
    out['tape_roll'] = bake([Item(piece([circle(0, 0, 9, 40)], tex_paper((214, 196, 150)), res=3.2, edge='cut', seed=5502, bevel=1.2), 0, 0, order=0),
                             Item(piece([circle(0, 0, 4.5, 30)], tex_paper((160, 130, 96)), res=3.2, edge='cut', seed=5503), 0, 0, order=1)],
                            -11, -11, 11, 11, 3.2, (0, 0))
    out['glue_pot'] = bake([Item(piece([np.array([[-8, -10], [8, -10], [7, 6], [-7, 6]], np.float32)], tex_paper((210, 214, 220), mottle=0.06),
                                       res=3.2, edge='cut', seed=5510, bevel=1.4), 0, -2, order=0),
                            Item(piece([rect(-9, -12, 9, -9)], tex_paper((180, 70, 50)), res=3.2, edge='cut', seed=5511), 0, -10.5, order=1, shadow=0.8),
                            Item(piece([rect(-6, -5, 6, 1)], tex_paper((238, 232, 214)), res=3.2, edge='cut', seed=5512, bevel=0.5), 0, -2, order=1)],
                           -11, -14, 11, 8, 3.2, (0, 6))
    blob = np.array([[0, -4], [8, -6], [16, -3], [22, 0], [18, 5], [8, 6], [0, 4], [-4, 0]], np.float32)
    out['glue'] = piece([blob], tex_paper((246, 244, 236), mottle=0.04), res=3.2, edge='torn', seed=5520, bevel=1.6, rough=0.5, pivot=(9, 0))
    out['ice'] = piece([blob * 1.15], tex_paper((206, 226, 248), mottle=0.06, fib=0.12), res=3.2, edge='cut', seed=5521, bevel=1.8, pivot=(10, 0),
                       post=post_pencil([((2, -3), (12, 3)), ((10, -4), (18, 2))], 0.4, (255, 255, 255)))
    out['match'] = bake([Item(piece([rect(-16, -1.3, 16, 1.3)], tex_wood((224, 198, 150), period=3), res=3.2, edge='cut', seed=5530), 0, 0, order=0),
                         Item(piece([ellipse(17.5, 0, 3.0, 2.2, 20)], tex_paper((172, 52, 38)), res=3.2, edge='cut', seed=5531, bevel=1.5), 17.5, 0, order=1)],
                        -18, -4, 22, 4, 3.2, (0, 0))
    out['brush'] = bake([Item(piece([rect(-1, -16, 1, 4)], tex_wood((150, 100, 60), period=3), res=3.2, edge='cut', seed=5540), 0, -6, order=0),
                         Item(piece([np.array([[-2.2, 4], [2.2, 4], [1.5, 10], [-1.5, 10]], np.float32)], tex_paper((230, 220, 190)), res=3.2,
                                    edge='torn', seed=5541, rough=0.4), 0, 7, order=1)], -4, -17, 4, 11, 3.2, (0, 0))
    return out


def build_boat():
    """four fold stages of a paper boat (pencil fold lines visible). Pivot = waterline centre."""
    res = 2.8
    paper = tex_paper((244, 238, 222), mottle=0.05, fib=0.08)
    st = {}
    st['sheet'] = piece([rect(-38, -50, 38, 0)], paper, res=res, edge='cut', seed=5601, pivot=(0, 0),
                        post=post_pencil([((-38, -25), (38, -25)), ((0, -50), (0, 0))], 0.15))
    st['fold1'] = piece([np.array([[-38, 0], [38, 0], [0, -46]], np.float32)], paper, res=res, edge='cut', seed=5602, pivot=(0, 0),
                        post=post_pencil([((-28, -9), (28, -9)), ((0, -46), (0, 0))], 0.2))
    st['fold2'] = piece([np.array([[-38, 0], [38, 0], [30, -10], [0, -46], [-30, -10]], np.float32)], paper, res=res, edge='cut', seed=5603, pivot=(0, 0),
                        post=post_pencil([((-30, -10), (30, -10))], 0.3))
    hull = piece([np.array([[-46, -14], [46, -14], [32, 6], [-32, 6]], np.float32)], tex_paper((240, 234, 216), mottle=0.06, fib=0.08), res=res,
                 edge='cut', seed=5604, bevel=1.4, post=post_pencil([((-40, -10), (40, -10)), ((0, -14), (0, 6))], 0.22))
    sail = piece([np.array([[-20, -14], [20, -14], [0, -52]], np.float32)], tex_paper((236, 230, 212), mottle=0.06), res=res, edge='cut',
                 seed=5605, bevel=1.3, post=post_pencil([((0, -52), (0, -14))], 0.25))
    st['sail'] = sail
    st['hull'] = hull
    st['boat'] = bake([Item(sail, 0, -33, order=0, shadow=1.5, shk=0.3), Item(hull, 0, -4, order=1, shadow=2, shk=0.3)], -50, -56, 50, 10, res, (0, 0))
    return st


# collision outline of the boat (local coords, pivot = waterline centre)
BOAT_PTS = np.array([[-46, -14], [46, -14], [32, 6], [-32, 6], [0, -52]], np.float64)


def build_scarf():
    res = 3.4
    tex = tex_fabric((214, 196, 70), 1.8, 0.32)
    wrap = piece([np.array([[-12, -6], [12, -8], [13, 1], [-13, 2]], np.float32)], tex, res=res, edge='cut', seed=5701, bevel=1.3,
                 post=post_pencil([((-12 + k * 4, -7), (-12 + k * 4, 1)) for k in range(7)], 0.25, (150, 120, 30)))
    tail = piece([np.array([[-2, 0], [3, 0], [4, 18], [-3, 18]], np.float32)], tex, res=res, edge='cut', seed=5702, bevel=1.2, pivot=(0, 0),
                 post=post_pencil([((-3, 16), (4, 16)), ((-2, 12), (4, 12))], 0.35, (150, 60, 40)))
    return dict(wrap=wrap, tail=tail)


def scarf_items(S, info, f, n, scale=0.72, order=50, cold=1.0, wind=0.0):
    """knitted scarf around the neck; its tail flutters behind."""
    nk = info['neck']
    it = [Item(S['wrap'], nk[0] + f * 0.5 * scale, nk[1] + 3 * scale, flip=f < 0, scale=scale, order=order + 0.0125, shadow=1.0, z=0, boil=0.22, key='m'),
          Item(S['tail'], nk[0] - f * 7 * scale, nk[1] + 2 * scale, rot=f * (25 + 10 * math.sin(n * 0.9) + 30 * wind), flip=f < 0, scale=scale,
               order=order - 0.015, shadow=1.0, z=0, boil=0.22, key='m')]
    for q in it:
        q.attach = 'neck'
    return it


_DAWN = None


def dawn_assets():
    global _DAWN
    if _DAWN is not None:
        return _DAWN
    path = (ROOT + '/assets_cache/dawn.pkl')
    if os.path.exists(path):
        _DAWN = pickle.load(open(path, 'rb'))
        return _DAWN
    d = {}
    d['sky'] = build_skies()
    d['sun'] = build_sun()
    d['frost'] = build_frost()
    d['props'] = build_repair_props()
    d['boat'] = build_boat()
    d['scarf'] = build_scarf()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pickle.dump(d, open(path, 'wb'))
    _DAWN = d
    return d
