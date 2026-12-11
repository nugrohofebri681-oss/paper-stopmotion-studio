"""The miniature set of 'The Moon Mender' — every piece built from paper, card, cloth, wood, thread, brass."""
import math, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from lib.engine import *

GROUND = 700
HOOK = (992.0, 129.0)
MOON_HANG = (992.0, 420.0)
MOON_R = 140.0
K = 0.72          # puppet scale
FENCE_X = [1650, 1702, 1758, 1815, 1872, 1930]
LANTERN_POST = (1650.0, 655.0)
SPOOL = (1985.0, 702.0)
THREAD_RED = (168, 44, 40)

STARS = [(200, 150, 22), (430, 330, 17), (560, 115, 25), (770, 250, 18), (1290, 240, 21), (1430, 105, 18),
         (1560, 370, 16), (1820, 180, 24), (2050, 300, 18), (2260, 125, 21), (330, 590, 15), (690, 560, 14)]
FALL_STAR = 4   # index of the star that falls in the last shot

WAVES = [  # top y, colour, res, amp_x, amp_y, period, phase, z
    (812, (88, 112, 158), 0.6, 10, 3, 5.0, 0.0, 3.4),
    (848, (70, 96, 146), 0.6, 14, 4, 4.4, 1.3, 2.8),
    (898, (54, 80, 132), 0.7, 18, 5, 3.9, 2.1, 2.0),
    (962, (40, 64, 114), 0.8, 22, 6, 3.5, 0.7, 1.2),
    (1048, (29, 50, 96), 1.0, 26, 7, 3.2, 2.9, 0.3),
    (1160, (20, 37, 76), 1.0, 30, 8, 2.9, 1.7, -0.6),
]

FONT_PATHS = ["/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
              "/usr/share/fonts/truetype/freefont/FreeSerifItalic.ttf"]


def font(size):
    for p in FONT_PATHS:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def post_specks(n, seed, color=(235, 232, 220), alpha=0.5, rmax=1.6):
    def f(c, mask, mn, res):
        r = rng(seed)
        m = np.zeros(mask.shape, np.float32)
        hh, ww = mask.shape
        for _ in range(n):
            x, y = r.random() * ww, r.random() * hh
            rad = max(0.6, r.random() ** 3 * rmax * res)
            cv2.circle(m, (int(x), int(y)), int(math.ceil(rad)), float(0.3 + 0.7 * r.random()), -1, cv2.LINE_AA)
        m = cv2.GaussianBlur(m, (0, 0), 0.7) * alpha
        return c * (1 - m[..., None]) + col(color) * m[..., None]
    return f


def post_vgrad(y0, y1, c0, c1, strength=1.0):
    """multiply by a vertical colour gradient (world y)."""
    def f(c, mask, mn, res):
        hh = mask.shape[0]
        yy = (np.arange(hh, dtype=np.float32) + mn[1]) / res
        t = np.clip((yy - y0) / (y1 - y0), 0, 1)[:, None, None]
        g = col(c0) * (1 - t) + col(c1) * t
        return c * (1 - strength) + c * g * strength
    return f


def post_shingles(x0, x1, y0, y1, row=11, color=(70, 30, 22), alpha=0.35):
    def f(c, mask, mn, res):
        m = np.zeros(mask.shape, np.float32)
        y = y0
        k = 0
        while y < y1:
            off = (k % 2) * 7
            x = x0 - off
            while x < x1:
                cx, cy = (x + 7) * res - mn[0], y * res - mn[1]
                cv2.ellipse(m, (int(cx), int(cy)), (int(7 * res), int(5 * res)), 0, 0, 180, 1.0, max(1, int(res * 0.8)), cv2.LINE_AA)
                x += 14
            y += row
            k += 1
        m = cv2.GaussianBlur(m, (0, 0), 0.6) * mask
        return c * (1 - alpha * m[..., None]) + col(color) * alpha * m[..., None]
    return f


# ------------------------------------------------------------------ backdrop & sky
def build_sky():
    tex = tex_painted((40, 50, 92), (30, 38, 74), streak=0.06, angle=0.12, mottle=0.09, scale=1.4, mix=0.5)
    post = chain_post(post_vgrad(-300, 840, (150, 160, 200), (255, 250, 235)),
                      post_specks(260, 11, alpha=0.35, rmax=1.4),
                      post_pencil([((-200, 805), (2800, 805))], alpha=0.10))
    sky = piece([rect(-700, -500, 3100, 1700)], tex, res=0.5, edge='none', seed=101, post=post, pad=2)
    tape = piece([rect(0, 0, 150, 46)], tex_paper((214, 196, 150), mottle=0.04, fib=0.03), res=0.8, edge='torn', seed=105, bevel=0.4)
    return sky, tape


def build_clouds():
    out = []
    specs = [(420, 300, 330, 7), (1630, 215, 290, 8), (2150, 400, 240, 9), (980, 640, 260, 10)]
    for (x, y, w, sd) in specs:
        r = rng(sd)
        blobs = []
        n = 5
        for i in range(n):
            bx = -w / 2 + w * (i + 0.5) / n + r.normal(0, 8)
            by = r.normal(0, 6) - (18 if 0 < i < n - 1 else 0)
            br = w / n * (0.75 + 0.5 * r.random())
            blobs.append(circle(bx, by, br, 40))
        base = rect(-w / 2, 0, w / 2, 26)
        p1 = piece(blobs + [base], tex_paper((62, 78, 124), mottle=0.07, fib=0.08), res=0.7, edge='torn', seed=sd * 3)
        p2 = piece([circle(-w * 0.12, -10, w * 0.17, 40), circle(w * 0.12, -4, w * 0.13, 40), rect(-w * 0.3, -4, w * 0.28, 14)],
                   tex_paper((86, 102, 146), mottle=0.06), res=0.7, edge='torn', seed=sd * 5)
        spr = bake([S(p1, 0, 0, shadow=5, shk=0.3), S(p2, 0, -6, shadow=3, shk=0.3, order=1)], -w / 2 - 40, -w / 2 - 20, w / 2 + 40, 70, 0.7, (0, 0))
        out.append((spr, x, y))
    return out


def build_island():
    r = rng(44)
    pts = [[-40, 120], [-40, 40]]
    for x in range(0, 560, 20):
        pts.append([x, 40 - 38 * math.exp(-((x - 200) / 140) ** 2) - 18 * math.exp(-((x - 430) / 80) ** 2) + r.normal(0, 2)])
    pts += [[560, 40], [560, 120]]
    land = piece([np.array(pts)], tex_paper((31, 42, 72), mottle=0.08), res=0.6, edge='torn', seed=45)
    trees = []
    for (tx, th) in [(170, 46), (205, 60), (240, 40), (420, 34)]:
        tri = []
        for k in range(3):
            yb = -k * th * 0.28
            tri.append(np.array([[tx - th * 0.32 + k * 3, yb], [tx + th * 0.32 - k * 3, yb], [tx, yb - th * 0.5]]))
        trees.append(piece(tri, tex_paper((24, 34, 58)), res=0.6, edge='cut', seed=tx))
    # simpler: bake land + trees at absolute coords
    items = [S(land, 260, 80, shadow=3, shk=0.3, order=0)]
    for (tx, th), t in zip([(170, 46), (205, 60), (240, 40), (420, 34)], trees):
        base_y = 40 - 38 * math.exp(-((tx - 200) / 140) ** 2) - 18 * math.exp(-((tx - 430) / 80) ** 2)
        wx, wy = t._world_pivot
        items.append(Item(t, wx, wy + base_y + 4, order=-1, shadow=2, shk=0.25))
    return bake(items, -60, -80, 580, 130, 0.6, (0, 0))


def build_star(r, seed):
    st = piece([star_pts(0, 0, r, 0.46)], tex_paper((236, 192, 98), mottle=0.1, fib=0.05, color2=(250, 214, 130), mix=0.5),
               res=2.2, edge='cut', seed=seed, bevel=1.4)
    return st


def build_dowel():
    d = piece([rect(240, 50, 1760, 80)], tex_wood((150, 108, 66), period=9), res=1.6, edge='cut', seed=201,
              post=post_glue([(260, 64, 9), (1740, 66, 8)]))
    br = piece([rect(-6, -18, 6, 18)], tex_brass(), res=2.5, edge='cut', seed=202)
    hook = piece([], tex_brass(), res=4.0, edge='none', seed=203, bevel=1.6,
                 strokes=[(np.array([[0, -46], [0, -16]] + [[ -8 + 8 * math.cos(a), -6 + 8 * math.sin(a) + 0] for a in np.linspace(0, math.pi * 1.25, 14)]
                                    ), 3.2)], pivot=(0, -46))
    return d, br, hook


# ------------------------------------------------------------------ moon
def tear_path():
    r = rng(77)
    pts = []
    for i in range(16):
        u = i / 15
        x = 22 + 95 * u + r.normal(0, 2.0)
        y = -24 + 98 * u + (r.normal(0, 4.5) if 0 < i < 15 else 0)
        pts.append([x, y])
    return np.array(pts, np.float32)


def stitch_segments(n):
    """X-stitches across the tear, in moon-local coords."""
    tp = tear_path()
    segs = []
    tot = 7
    for i in range(min(n, tot)):
        u = (i + 0.5) / tot
        k = u * (len(tp) - 1)
        j = int(k)
        f = k - j
        p = tp[j] * (1 - f) + tp[min(j + 1, len(tp) - 1)] * f
        d = tp[min(j + 1, len(tp) - 1)] - tp[j]
        d = d / (np.linalg.norm(d) + 1e-6)
        nrm = np.array([-d[1], d[0]])
        s = 7.5
        a1, b1 = p + (nrm + d * 0.6) * s, p - (nrm + d * 0.6) * s
        a2, b2 = p + (nrm - d * 0.6) * s, p - (nrm - d * 0.6) * s
        segs.append((a1, b1))
        segs.append((a2, b2))
    return segs


def moon_items(state='whole', stitches=0, res=2.5):
    cream = (242, 229, 196)
    base = piece([circle(0, 0, MOON_R, 220)], tex_paper(cream, mottle=0.06, fib=0.06, color2=(234, 216, 176), mix=0.45),
                 res=res, edge='cut', seed=300, bevel=1.3,
                 post=chain_post(post_pencil([((-3, 0), (3, 0)), ((0, -3), (0, 3))], alpha=0.35),
                                 post_glue([(-50, -40, 40), (38, 34, 26)], 3)),
                 holes=[circle(0, -126, 3.2, 16)])
    shade = piece([circle(0, 0, MOON_R - 2, 200)], tex_paper((226, 206, 164), mottle=0.07), res=res, edge='torn', seed=301,
                  holes=[circle(-26, -18, MOON_R - 4, 200)], bevel=0.8)
    craters = []
    for i, (x, y, r) in enumerate([(-52, -38, 33), (42, 30, 21), (-18, 62, 16), (62, -62, 12), (-86, 26, 10), (14, -84, 8)]):
        c1 = piece([circle(0, 0, r, 60)], tex_paper((222, 204, 162), mottle=0.08), res=res, edge='torn', seed=310 + i, bevel=1.1)
        c2 = piece([circle(0, 0, r * 0.62, 40)], tex_paper((210, 190, 148), mottle=0.08), res=res, edge='torn', seed=330 + i, bevel=1.0)
        craters.append((c1, c2, x, y, r))
    items = [S(base, 0, 0, order=0), S(shade, 0, 0, order=0.5, shadow=1.2, shk=0.25)]
    for c1, c2, x, y, r in craters:
        items.append(S(c1, x, y, order=1, shadow=1.6, shk=0.3))
        items.append(S(c2, x + r * 0.12, y + r * 0.1, order=2, shadow=1.0, shk=0.3))
    # thread tie loop at the punched hole
    items.append(L([[-3, -126], [-5, -133], [0, -139], [5, -133], [3, -126]], 1.0, THREAD_RED, order=5))
    if state in ('torn', 'stitched'):
        tp = tear_path()
        items.append(L(tp + [1.6, -1.6], 1.8, (252, 247, 236), order=6))
        items.append(L(tp, 2.0, (88, 66, 46), order=7))
        items.append(L(tp + [-0.8, 1.2], 1.0, (150, 128, 100), order=6.5))
    if state == 'stitched' or stitches:
        n = 7 if state == 'stitched' else stitches
        for a, b in stitch_segments(n):
            items.append(L([a, b], 1.6, THREAD_RED, order=8, shadow=0.5, shk=0.4))
            for p in (a, b):
                items.append(L([p, p + 0.01], 1.6, (70, 40, 30), order=7.5))
    return items


def build_moon(state='whole', res=2.5):
    it = moon_items(state, 0, res)
    return bake(it, -MOON_R - 8, -MOON_R - 8, MOON_R + 8, MOON_R + 8, res, (0, 0))


# ------------------------------------------------------------------ sea
def build_wave(i):
    top, c, res, ax, ay, per, ph, z = WAVES[i]
    r = rng(500 + i)
    pts = []
    x0, x1 = -700, 3100
    ph2 = r.random() * 6
    for x in range(x0, x1 + 1, 8):
        y = (14 + i * 2.5) * math.sin(x / (55 + i * 9) + ph2) + 6 * math.sin(x / 23 + ph2 * 2) + 3 * math.sin(x / 9.0 + ph2)
        pts.append([x, y])
    pts += [[x1, 520], [x0, 520]]
    tex = tex_paper(c, mottle=0.08, fib=0.08, color2=tuple(int(v * 0.86) for v in c), mix=0.4)
    return piece([np.array(pts, np.float32)], tex, res=res, edge='torn', seed=510 + i, bevel=1.4, rim_k=0.36,
                 post=post_vgrad(0, 140, (255, 255, 255), (175, 185, 205), 1.0), pivot=(0, 0))


def wave_pos(i, t):
    top, c, res, ax, ay, per, ph, z = WAVES[i]
    x = ax * math.sin(2 * math.pi * t / per + ph) + 8 * t * (1 if i % 2 else -1) * 0.5
    y = top + ay * math.sin(2 * math.pi * t / (per * 0.83) + ph * 1.7)
    return x, y


def build_splash(seed, r=10):
    pts = np.array([[0, -r * 1.6], [r * 0.7, -r * 0.2], [r * 0.6, r * 0.5], [0, r * 0.8], [-r * 0.6, r * 0.5], [-r * 0.7, -r * 0.2]], np.float32)
    return piece([pts], tex_paper((222, 232, 242), mottle=0.04), res=2, edge='cut', seed=seed, bevel=1.2)


def build_crown():
    pts = [[-70, 30]]
    r = rng(91)
    for k in range(9):
        x = -70 + 140 * (k + 0.5) / 9
        pts.append([x - 6, 8 + r.normal(0, 3)])
        pts.append([x, -26 - r.random() * 26 * math.sin(math.pi * (k + 0.5) / 9)])
        pts.append([x + 6, 8 + r.normal(0, 3)])
    pts.append([70, 30])
    return piece([np.array(pts, np.float32)], tex_paper((214, 226, 240)), res=1.5, edge='torn', seed=92, pivot=(0, 30))


# ------------------------------------------------------------------ cliff, grass, house, fence, props
def build_cliff():
    top = [[1572, 705]]
    r = rng(601)
    for x in range(1600, 2950, 50):
        top.append([x, GROUND + 4 + r.normal(0, 1.5)])
    face = [[2950, 1600], [1470, 1600], [1490, 1420], [1512, 1300], [1500, 1180], [1530, 1060], [1522, 960],
            [1545, 860], [1540, 790], [1560, 740]]
    poly = np.array(top + face, np.float32)
    tex = tex_painted((112, 84, 58), (136, 104, 70), streak=0.09, angle=1.45, mottle=0.1, scale=1.2, mix=0.5)
    post = chain_post(post_pencil([((1600, 760), (2200, 758)), ((1560, 905), (1900, 912)), ((1700, 690 + 120), (1700, 1100))], alpha=0.13),
                      post_glue([(1640, 980, 24), (2050, 860, 30)], 9))
    cliff = piece([poly], tex, res=1.4, edge='cut', seed=602, post=post, bevel=1.4)
    strata = []
    for k, (y, x0, x1, c) in enumerate([(820, 1535, 2950, (92, 68, 48)), (960, 1515, 2950, (100, 76, 52)), (1120, 1500, 2950, (84, 62, 44))]):
        pts = [[x0, y]]
        for x in range(int(x0) + 30, 2951, 40):
            pts.append([x, y + 10 * math.sin(x / 70 + k) + r.normal(0, 2)])
        for x in range(2950, int(x0), -40):
            pts.append([x, y + 40 + 12 * math.sin(x / 60 + k * 2) + r.normal(0, 2)])
        strata.append(piece([np.array(pts, np.float32)], tex_paper(c, mottle=0.1), res=1.4, edge='torn', seed=610 + k))
    items = [Item(cliff, *(_center(cliff)), order=0)]
    for k, s in enumerate(strata):
        items.append(Item(s, *_center(s), order=1 + k, shadow=2.5, shk=0.35))
    return bake(items, 1440, 680, 2960, 1610, 1.4, (1440, 680))


def _center(sp):
    """world coords of a sprite's pivot when its pivot was default (bbox centre)."""
    return sp._world_pivot


# monkey-patch: remember world pivot for default-centred pieces
_orig_piece = piece


def piece(polys, tex, res=1.0, **kw):  # noqa: F811
    sp = _orig_piece(polys, tex, res=res, **kw)
    allp = np.concatenate([np.asarray(p, np.float32) for p in polys] + [np.asarray(p, np.float32) for p, _ in kw.get('strokes', ())]) if (polys or kw.get('strokes')) else np.zeros((1, 2))
    if kw.get('pivot') is None:
        sp._world_pivot = tuple((allp.min(0) + allp.max(0)) / 2)
    else:
        sp._world_pivot = tuple(kw['pivot'])
    return sp


def P(sp, **kw):
    """Place a piece at its own world coordinates."""
    x, y = sp._world_pivot
    return Item(sp, x, y, **kw)


def build_grass(back=True):
    r = rng(700 + back)
    pts = [[1566, 716]]
    x = 1566
    while x < 2950:
        w = 5 + r.random() * 4
        hgt = (14 + r.random() * 12) if back else (5 + r.random() * 7)
        pts.append([x + w * 0.5 + r.normal(0, 1), GROUND + 6 - hgt])
        pts.append([x + w, GROUND + 4 + r.random() * 2])
        x += w
    pts += [[2950, 716]]
    c = (78, 104, 52) if back else (98, 126, 62)
    return piece([np.array(pts, np.float32)], tex_paper(c, mottle=0.1, color2=(112, 138, 66), mix=0.4), res=2.0, edge='cut', seed=710 + back, bevel=1.0)


def build_house():
    res = 2.2
    wall = piece([rect(2066, 584, 2234, 704)], tex_painted((203, 178, 136), (190, 160, 118), streak=0.05, angle=1.5, scale=0.6),
                 res=res, edge='cut', seed=801,
                 post=chain_post(post_pencil([((2070, 600), (2230, 600)), ((2070, 640), (2160, 640)), ((2150, 584), (2150, 704))], alpha=0.12),
                                 post_glue([(2200, 600, 10)], 4)))
    roof = piece([np.array([[2046, 596], [2150, 504], [2254, 596]], np.float32)], tex_painted((150, 64, 46), (128, 52, 38), streak=0.06),
                 res=res, edge='cut', seed=802, post=post_shingles(2050, 2250, 520, 596))
    chim = piece([rect(2196, 520, 2216, 572)], tex_painted((120, 70, 56)), res=res, edge='cut', seed=803,
                 post=post_pencil([((2196, 530), (2216, 530)), ((2196, 542), (2216, 542)), ((2196, 554), (2216, 554))], 0.3, (60, 30, 20)))
    glass = piece([rect(2088, 612, 2128, 650)], tex_paper((250, 204, 112), mottle=0.12, fib=0.1), res=res, edge='cut', seed=804, bevel=0.4)
    frame = piece([rect(2084, 608, 2132, 612), rect(2084, 650, 2132, 654), rect(2084, 608, 2088, 654), rect(2128, 608, 2132, 654),
                   rect(2106.5, 612, 2109.5, 650), rect(2088, 629.5, 2128, 632.5)], tex_wood((236, 222, 196), period=4), res=res, edge='cut', seed=805)
    inside = piece([rect(2172, 638, 2206, 704)], tex_paper((214, 140, 74), mottle=0.14), res=res, edge='cut', seed=806, bevel=0.3,
                   post=post_vgrad(638, 704, (255, 230, 170), (150, 90, 60)))
    door = piece([rect(2172, 638, 2206, 704)], tex_wood((112, 74, 44), period=5, vertical=True), res=res, edge='cut', seed=807,
                 pivot=(2172, 671), post=post_pencil([((2183, 640), (2183, 702)), ((2195, 640), (2195, 702))], 0.25, (50, 30, 20)))
    knob = piece([circle(2200, 672, 2.6, 16)], tex_brass(), res=res * 1.5, edge='cut', seed=808, pivot=(2172, 671))
    sill = piece([rect(2080, 652, 2136, 658)], tex_wood((150, 110, 72), period=4), res=res, edge='cut', seed=809)
    return dict(wall=wall, roof=roof, chim=chim, glass=glass, frame=frame, inside=inside, door=door, knob=knob, sill=sill)


def house_items(h, door_open=0.0, window_on=1.0, order=20):
    it = [P(h['chim'], order=order - 1, shadow=3), P(h['inside'], order=order, emis=window_on > 0.5, tint=None),
          P(h['wall'], order=order + 0.1, shadow=4),
          P(h['glass'], order=order + 0.2, emis=window_on > 0.01, tint=tuple(0.18 + 0.82 * window_on * np.array([1, 1, 1])),
            ),
          P(h['frame'], order=order + 0.3, shadow=1.5), P(h['sill'], order=order + 0.35, shadow=2),
          P(h['roof'], order=order + 0.4, shadow=5)]
    sxv = math.cos(door_open * math.radians(118))
    it.append(Item(h['door'], 2172, 671, sx=sxv, order=order + 0.5 if sxv > 0 else order + 0.05, shadow=2 + 4 * door_open,
                   tint=(1 - 0.4 * door_open,) * 3))
    it.append(Item(h['knob'], 2172, 671, sx=sxv, order=order + 0.55 if sxv > 0 else order + 0.06, shadow=1))
    # the inside panel hides behind the wall except where the door is: draw inside above wall when door open
    it[1].order = order + 0.15 if door_open > 0 else order - 0.5
    return it


def build_fence():
    posts = []
    r = rng(901)
    for i, x in enumerate(FENCE_X):
        hgt = 46 + r.normal(0, 2)
        stick = piece([rect(x - 2.6, GROUND - hgt, x + 2.6, GROUND + 6)], tex_wood((222, 196, 150), period=3, vertical=True),
                      res=3, edge='cut', seed=910 + i, pivot=(x, GROUND))
        head = piece([ellipse(x, GROUND - hgt - 2, 4.0, 5.2, 30)], tex_paper((172, 52, 38), mottle=0.12), res=3, edge='cut', seed=930 + i, bevel=1.5,
                     pivot=(x, GROUND))
        posts.append((stick, head, x, r.normal(0, 2.0), hgt))
    return posts


def fence_items(posts, order=30):
    it = []
    tops = []
    for k, (stick, head, x, tilt, hgt) in enumerate(posts):
        it.append(Item(stick, x, GROUND, rot=tilt, order=order, shadow=3, key=f'post{k}'))
        it.append(Item(head, x, GROUND, rot=tilt, order=order + 0.1, shadow=3))
        tops.append((x + math.sin(math.radians(tilt)) * (hgt - 14), GROUND - hgt + 14))
    for yo in (0, 18):
        pts = []
        for k in range(len(tops) - 1):
            a, b = np.array(tops[k]) + [0, yo], np.array(tops[k + 1]) + [0, yo]
            for u in np.linspace(0, 1, 8):
                pts.append(a + (b - a) * u + [0, 3.5 * math.sin(math.pi * u)])
        it.append(L(pts, 1.3, (176, 150, 104), order=order + 0.2, shadow=2.5, shk=0.35))
    return it


def build_spool():
    res = 3
    fl1 = piece([rect(-15, -32, 15, -27)], tex_wood((190, 150, 100), period=3), res=res, edge='cut', seed=951)
    fl2 = piece([rect(-15, -5, 15, 0)], tex_wood((190, 150, 100), period=3), res=res, edge='cut', seed=952)
    core = piece([rect(-11.5, -27, 11.5, -5)], tex_fabric(THREAD_RED, period=1.6, contrast=0.35), res=res, edge='cut', seed=953,
                 post=post_pencil([((-11, -27 + k * 1.6), (11, -26 + k * 1.6)) for k in range(14)], 0.18, (90, 20, 20)))
    items = [Item(core, 0, -16, order=0), Item(fl1, 0, -29.5, order=1, shadow=1.2), Item(fl2, 0, -2.5, order=1, shadow=1.2)]
    return bake(items, -20, -38, 20, 6, res, (0, 0))


def build_lantern():
    res = 4
    frame = piece([rect(-8.5, -4, 8.5, 0), rect(-9, 16, 9, 19.5), rect(-7.5, 0, -6, 16), rect(6, 0, 7.5, 16), rect(-0.7, 0, 0.7, 16),
                   np.array([[-6, -4], [0, -8], [6, -4]], np.float32)],
                  tex_brass(), res=res, edge='cut', seed=961, bevel=1.5, pivot=(0, -13),
                  strokes=[(np.array([[-5.5, -5], [-5, -10], [-2.5, -13], [0, -13.6], [2.5, -13], [5, -10], [5.5, -5]], np.float32), 1.1)])
    glass = piece([rect(-6.4, 0, 6.4, 16)], tex_paper((255, 214, 120), mottle=0.14, fib=0.12), res=res, edge='cut', seed=962, bevel=0.3,
                  pivot=(0, -13))
    return frame, glass


def build_rod():
    res = 3
    reel = piece([circle(0, 0, 4.2, 30)], tex_brass(), res=res, edge='cut', seed=971, bevel=1.4)
    return reel


def build_keeper():
    res = 3.4
    coat_c = (166, 70, 48)
    leg = bake([Item(piece([rect(-3.8, 0, 3.8, 27)], tex_fabric((62, 54, 50), 2.2), res=res, edge='cut', seed=1001), 0, 13.5, order=0),
                Item(piece([np.array([[-4.6, 23], [7, 23], [9.5, 27], [9.5, 31], [-4.6, 31]], np.float32)], tex_paper((46, 33, 26), mottle=0.1),
                           res=res, edge='cut', seed=1002, bevel=1.4), 2.45, 27, order=1, shadow=0.8)],
               -8, -3, 13, 34, res, (0, 0))
    coat_p = piece([np.array([[-12, -44], [12, -44], [21, 6], [-21, 6]], np.float32)], tex_fabric(coat_c, 2.4), res=res, edge='cut', seed=1003,
                   post=post_stitch([[3.5, -40], [5.5, 4]], (232, 200, 150), step=5, length=3, width=0.9), bevel=1.2)
    collar = piece([np.array([[-12.5, -45], [12.5, -45], [9, -38], [-9, -38]], np.float32)], tex_fabric((118, 46, 34), 2), res=res, edge='cut', seed=1004)
    pocket = piece([rect(-13, -12, -4, -4)], tex_fabric((140, 56, 40), 2), res=res, edge='cut', seed=1005,
                   post=post_stitch([[-13, -11.5], [-4, -11.5]], (232, 200, 150), step=3, length=2, width=0.6, holes=False))
    btns = [piece([circle(0, 0, 1.8, 14)], tex_brass(), res=res, edge='cut', seed=1006 + k, bevel=1.6) for k in range(2)]
    coat = bake([Item(coat_p, 0, -19, order=0), Item(collar, 0, -41.5, order=1, shadow=0.8),
                 Item(pocket, -8.5, -8, order=1, shadow=0.6), Item(btns[0], 8.5, -30, order=2, shadow=0.5), Item(btns[1], 10, -16, order=2, shadow=0.5)],
                -26, -50, 26, 10, res, (0, 0))
    face = piece([circle(0, -15, 15, 70)], tex_paper((238, 208, 174), mottle=0.06), res=res, edge='cut', seed=1010, bevel=1.2)
    cheek = piece([circle(0, 0, 3.6, 24)], tex_paper((226, 140, 122)), res=res, edge='torn', seed=1011, rough=0.6)
    nose = piece([circle(0, 0, 3.4, 24)], tex_paper((226, 186, 152)), res=res, edge='cut', seed=1012, bevel=1.5)
    capp = np.array([[-16.5, -16], [-14, -26], [-6, -33], [4, -34], [12, -30], [16.5, -20], [15, -16]], np.float32)
    cap = piece([capp], tex_fabric((58, 92, 136), 1.8, 0.3), res=res, edge='cut', seed=1013, bevel=1.2)
    tail = piece([np.array([[-8, -31], [-24, -40], [-22, -35], [-14, -28]], np.float32)], tex_fabric((58, 92, 136), 1.8, 0.3), res=res, edge='cut', seed=1014)
    band = piece([np.array([[-17, -19], [16.5, -21], [17, -15.5], [-17, -14]], np.float32)], tex_fabric((44, 70, 108), 1.4, 0.35), res=res, edge='cut', seed=1015)
    pom = piece([circle(0, 0, 4.6, 30)], tex_fabric((236, 226, 206), 1.2, 0.4), res=res, edge='torn', seed=1016, rough=0.9)
    head = bake([Item(face, 0, -15, order=0), Item(cheek, 6, -9, order=1, op=0.85), Item(nose, 14.2, -14, order=2, shadow=0.7),
                 Item(tail, -16, -34, order=-1), Item(cap, 0, -25, order=3, shadow=1.0), Item(band, 0, -17.3, order=4, shadow=0.8),
                 Item(pom, -24, -39, order=-0.5, shadow=0.8)],
                -32, -48, 22, 4, res, (0, 0))
    eye = bake([Item(piece([circle(0, 0, 2.0, 18)], tex_flat((24, 20, 20)), res=res * 2, edge='cut', seed=1020, bevel=0.6), 0, 0, order=0),
                Item(piece([circle(0, 0, 0.6, 10)], tex_flat((250, 250, 245)), res=res * 2, edge='none', seed=1021), -0.6, -0.7, order=1)],
               -3, -3, 3, 3, res * 2, (0, 0))
    arm = bake([Item(piece([np.array([[-3.6, -1], [3.6, -1], [3.2, 22], [-3.2, 22]], np.float32)], tex_fabric((150, 62, 42), 2.2), res=res, edge='cut', seed=1030), 0, 10.5, order=0),
                Item(piece([circle(0, 0, 4.4, 30)], tex_paper((238, 208, 174)), res=res, edge='cut', seed=1031, bevel=1.3), 0, 24.5, order=1, shadow=0.6),
                Item(piece([circle(0, 0, 1.7, 14)], tex_brass(), res=res * 1.5, edge='cut', seed=1032, bevel=1.8), 0, 0, order=2, shadow=0.4)],
               -7, -5, 7, 31, res, (0, 0))
    return dict(leg=leg, coat=coat, head=head, eye=eye, arm=arm)


def rot2(v, deg):
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])


def keeper_items(kp, x, y, f=1, phase=0.0, walk=0.0, lean=0.0, armF=0.0, armB=0.0, tilt=0.0, look=(0, 0), sit=0.0,
                 hop=0.0, bob=0.0, order=50, legF=None, legB=None, key='k', blink=False):
    """Returns (items, hands) — hands: dict front/back world positions."""
    items = []
    hip = np.array([0.0, -30.0 + sit * 26 - hop - bob])
    swing = 24 * walk * math.sin(phase)
    lf = -swing if legF is None else legF
    lb = swing if legB is None else legB

    def W_(p):
        return (x + f * p[0] * K, y + p[1] * K)

    def add(sp, p, rot, od, tint=None, sh=2.5, k=''):
        wx, wy = W_(p)
        items.append(Item(sp, wx, wy, rot=f * rot, flip=f < 0, scale=K, order=order + od, shadow=sh, shk=0.4,
                          tint=tint, boil=0.22, key=key + k))
    add(kp['leg'], hip + [-1.5, 0], lb, -3, (0.8, 0.8, 0.8), k='lb')
    add(kp['leg'], hip + [1.5, 0], lf, -2.5, None, k='lf')
    add(kp['arm'], hip + rot2([-1, -37], lean), -armB + lean, -2, (0.78, 0.78, 0.78), k='ab')
    add(kp['coat'], hip, lean, 0, k='c')
    neck = hip + rot2([0, -44], lean)
    hr = lean - tilt
    add(kp['head'], neck, hr, 1, k='h')
    ep = neck + rot2(np.array([6.5, -16.5]) + np.array(look), hr)
    if not blink:
        add(kp['eye'], ep, hr, 1.1, sh=0.4, k='e')
    sh_ = hip + rot2([1, -37], lean)
    add(kp['arm'], sh_, -armF + lean, 2, k='af')
    handF = sh_ + rot2([0, 24.5], -armF + lean)
    handB = hip + rot2([-1, -37], lean) + rot2([0, 24.5], -armB + lean)
    return items, dict(front=np.array(W_(handF)), back=np.array(W_(handB)))


def lantern_items(lt, x, y, lit=1.0, rot=0.0, order=60, glow_col=(255, 196, 110)):
    frame, glass = lt
    gt = tuple(0.25 + 0.75 * lit * np.ones(3)) if lit < 0.999 else None
    it = [Item(glass, x, y, rot=rot, order=order, emis=lit > 0.02, tint=gt, shadow=2.5, boil=0.15, key='lg'),
          Item(frame, x, y, rot=rot, order=order + 0.1, shadow=2.5, boil=0.15, key='lf')]
    c = rot2([0, 21], rot)
    return it, (x + c[0], y + c[1])


def build_title(text="The Moon Mender", res=2.4, w=330, h=86, size=40):
    tag = piece([np.array([[0, 0], [w, 0], [w, h], [0, h], ], np.float32)],
                tex_paper((236, 222, 190), mottle=0.07, fib=0.08), res=res, edge='cut', seed=1201, bevel=1.1,
                holes=[circle(w - 18, 18, 5, 20)], pivot=(w / 2, h / 2))
    # ink
    pw, ph = int(w * res), int(h * res)
    im = Image.new('L', (pw, ph), 0)
    d = ImageDraw.Draw(im)
    fnt = font(int(size * res))
    bb = d.textbbox((0, 0), text, font=fnt)
    tx = (pw - (bb[2] - bb[0])) / 2 - bb[0] - 6 * res
    ty = (ph - (bb[3] - bb[1])) / 2 - bb[1] - 4 * res
    d.text((tx, ty), text, fill=255, font=fnt)
    ink = np.asarray(im, np.float32) / 255
    ink = cv2.GaussianBlur(ink, (0, 0), 0.7) * (0.82 + 0.18 * vnoise(ph, pw, 5, 3, 2))
    img = tag.img.copy()
    pad = (img.shape[0] - ph) // 2, (img.shape[1] - pw) // 2
    reg = img[pad[0]:pad[0] + ph, pad[1]:pad[1] + pw].copy()
    inkc = np.array([0.20, 0.13, 0.09], np.float32)
    a = ink[..., None] * 0.92 * reg[..., 3:4]
    reg[..., :3] = reg[..., :3] * (1 - a) + inkc * a
    # stitched underline
    y = int(ph * 0.80)
    for x in range(int(pw * 0.18), int(pw * 0.78), int(9 * res)):
        cv2.line(reg, (x, y), (x + int(5 * res), y), (0.62, 0.16, 0.14, 1.0), max(1, int(1.3 * res)), cv2.LINE_AA)
    img[pad[0]:pad[0] + ph, pad[1]:pad[1] + pw] = reg
    tag.img = img
    tag._cache = {}
    return tag
