"""Paper stop-motion compositing engine.
Everything is built from procedural paper / cardboard / fabric / wood / brass textures,
with cut or torn edges, edge bevels, cast shadows, depth-of-field and practical-light post.
"""
import math, itertools
import numpy as np, cv2

W, H = 1920, 1080
TO_LIGHT = np.array([-0.55, -0.83], np.float32)   # direction toward the key lamp (screen)
SHADOW_DIR = np.array([0.50, 0.86], np.float32)   # shadows fall down-right

_ids = itertools.count()


def rng(seed):
    return np.random.default_rng(int(seed) & 0xFFFFFFFF)


# ----------------------------------------------------------------- noise / textures
def vnoise(h, w, scale, seed, octaves=4, persist=0.5):
    r = rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot, s = 1.0, 0.0, float(max(scale, 2))
    for _ in range(octaves):
        gh, gw = int(h / s) + 3, int(w / s) + 3
        g = r.random((gh, gw), dtype=np.float32)
        up = cv2.resize(g, (int(gw * s), int(gh * s)), interpolation=cv2.INTER_CUBIC)
        oy = int(r.integers(0, max(1, up.shape[0] - h)))
        ox = int(r.integers(0, max(1, up.shape[1] - w)))
        out += amp * up[oy:oy + h, ox:ox + w]
        tot += amp
        amp *= persist
        s /= 2
        if s < 1.5:
            break
    return out / tot


def fibers(h, w, seed, density=1.0, length=10.0):
    r = rng(seed)
    img = np.zeros((h, w), np.float32)
    n = int(h * w / 260 * density)
    xs = r.random(n) * w
    ys = r.random(n) * h
    ang = r.random(n) * math.pi
    L = r.random(n) * length + 2
    v = (r.random(n) * 2 - 1)
    for i in range(n):
        dx, dy = math.cos(ang[i]) * L[i], math.sin(ang[i]) * L[i]
        cv2.line(img, (int(xs[i]), int(ys[i])), (int(xs[i] + dx), int(ys[i] + dy)), float(v[i]), 1)
    return cv2.GaussianBlur(img, (0, 0), 0.6)


def streaks(h, w, seed, angle=0.0, length=41):
    n = rng(seed).standard_normal((h, w)).astype(np.float32)
    k = np.zeros((length, length), np.float32)
    c = length // 2
    dx, dy = math.cos(angle), math.sin(angle)
    cv2.line(k, (int(c - dx * c), int(c - dy * c)), (int(c + dx * c), int(c + dy * c)), 1.0, 1)
    k /= k.sum()
    s = cv2.filter2D(n, -1, k)
    return s / (s.std() + 1e-6)


def _grain(h, w, seed, s=0.7):
    return cv2.GaussianBlur(rng(seed).standard_normal((h, w)).astype(np.float32), (0, 0), s)


def col(c):
    return np.array(c, np.float32) / 255.0


def tex_paper(color, mottle=0.06, fib=0.07, grain=0.03, scale=1.0, color2=None, mix=0.0):
    def f(h, w, seed):
        c = col(color)
        m = vnoise(h, w, 160 * scale, seed, 5) - 0.5
        fb = fibers(h, w, seed + 7, 1.0, 9 * scale)
        g = _grain(h, w, seed + 3)
        lum = 1 + 2 * mottle * m + fib * fb + grain * g
        out = c[None, None, :] * lum[..., None]
        if color2 is not None and mix > 0:
            mm = np.clip((vnoise(h, w, 220 * scale, seed + 11, 3) - 0.5) * 3 + 0.5, 0, 1) * mix
            out = out * (1 - mm[..., None]) + col(color2)[None, None, :] * lum[..., None] * mm[..., None]
        return np.clip(out, 0, 1)
    return f


def tex_painted(color, color2=None, streak=0.07, angle=0.0, mottle=0.08, scale=1.0, mix=0.35):
    base = tex_paper(color, mottle=mottle, fib=0.04, grain=0.025, scale=scale, color2=color2, mix=mix)

    def f(h, w, seed):
        t = base(h, w, seed)
        s = streaks(h, w, seed + 21, angle, int(31 * scale) | 1)
        s2 = streaks(h, w, seed + 22, angle + 0.25, int(61 * scale) | 1)
        t = t * (1 + streak * s[..., None] + streak * 0.6 * s2[..., None])
        return np.clip(t, 0, 1)
    return f


def tex_fabric(color, period=4.0, contrast=0.22):
    def f(h, w, seed):
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        nx = vnoise(h, w, 30, seed + 1, 2) * 2
        ht = 0.5 + 0.5 * np.cos(2 * np.pi * (y + nx) / period)
        vt = 0.5 + 0.5 * np.cos(2 * np.pi * (x + nx) / period)
        chk = ((np.floor(x / period) + np.floor(y / period)) % 2).astype(bool)
        weave = np.where(chk, ht, vt)
        slub = vnoise(h, w, 12, seed + 2, 2) - 0.5
        lum = 1 - contrast + contrast * 1.3 * weave + 0.12 * slub + 0.06 * (vnoise(h, w, 120, seed, 3) - .5)
        lum = cv2.GaussianBlur(lum, (0, 0), 0.5)
        fz = fibers(h, w, seed + 5, 0.4, 6) * 0.08
        return np.clip(col(color)[None, None, :] * (lum + fz)[..., None], 0, 1)
    return f


def tex_wood(color, period=13.0, scale=1.0, vertical=False):
    def f(h, w, seed):
        hh, ww = (w, h) if vertical else (h, w)
        y = np.mgrid[0:hh, 0:ww][0].astype(np.float32)
        n = cv2.resize(vnoise(hh, max(8, ww // 8), 18 * scale, seed, 4), (ww, hh))
        n2 = cv2.resize(vnoise(hh, max(8, ww // 6), 90 * scale, seed + 1, 3), (ww, hh))
        g = np.sin((y + n * 30 * scale + n2 * 90 * scale) / (period * scale) * 2 * np.pi)
        gr = (0.5 + 0.5 * g) ** 4
        lum = 0.95 + 0.16 * (n2 - 0.5) - 0.22 * gr + 0.05 * _grain(hh, ww, seed + 4, 0.6)
        if vertical:
            lum = lum.T
        lum = lum + fibers(h, w, seed + 9, 0.3, 14) * 0.05
        return np.clip(col(color)[None, None, :] * lum[..., None], 0, 1)
    return f


def tex_brass(color=(201, 160, 78)):
    def f(h, w, seed):
        y = np.mgrid[0:h, 0:w][0].astype(np.float32) / max(h, 1)
        lum = 0.72 + 0.55 * np.exp(-((y - 0.32) / 0.18) ** 2) - 0.2 * y
        lum = lum + fibers(h, w, seed, 0.6, 14) * 0.18 + (vnoise(h, w, 40, seed + 1, 3) - .5) * 0.2
        return np.clip(col(color)[None, None, :] * lum[..., None], 0, 1.2)
    return f


def tex_flat(color):
    def f(h, w, seed):
        return np.clip(col(color)[None, None, :] * (1 + 0.03 * _grain(h, w, seed))[..., None], 0, 1)
    return f


# ----------------------------------------------------------------- geometry
def circle(cx, cy, r, n=None):
    n = n or max(24, int(r * 1.2))
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([cx + r * np.cos(t), cy + r * np.sin(t)], 1)


def ellipse(cx, cy, rx, ry, n=64, rot=0.0):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    p = np.stack([rx * np.cos(t), ry * np.sin(t)], 1)
    c, s = math.cos(rot), math.sin(rot)
    p = p @ np.array([[c, s], [-s, c]])
    return p + [cx, cy]


def rect(x0, y0, x1, y1):
    return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], np.float32)


def star_pts(cx, cy, r, inner=0.45, n=5, rot=-90):
    pts = []
    for i in range(n * 2):
        a = math.radians(rot + i * 180 / n)
        rr = r if i % 2 == 0 else r * inner
        pts.append([cx + rr * math.cos(a), cy + rr * math.sin(a)])
    return np.array(pts, np.float32)


def densify(pts, step):
    pts = np.asarray(pts, np.float32)
    out = []
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        d = float(np.linalg.norm(b - a))
        k = max(1, int(d / step))
        for j in range(k):
            out.append(a + (b - a) * (j / k))
    return np.array(out, np.float32)


def circ_smooth(a, k):
    k = min(int(k), max(1, len(a) // 2 - 1))
    if k <= 1:
        return a
    pad = np.concatenate([a[-k:], a, a[:k]])
    c = np.convolve(pad, np.ones(k) / k, 'same')
    return c[k:-k]


def roughen(pts, amp, seed, smooth=6.0, hf=0.35):
    n = len(pts)
    r = rng(seed)
    d = np.zeros(n)
    for s, a in [(smooth * 5, 1.0), (smooth, 0.55), (1.5, hf)]:
        z = circ_smooth(r.standard_normal(n), max(1, int(s)))
        z /= (z.std() + 1e-9)
        d += a * z
    d = d / (d.std() + 1e-9) * amp
    t = np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
    nrm = np.stack([t[:, 1], -t[:, 0]], 1)
    nrm /= (np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9)
    return pts + nrm * d[:, None]


def fill_mask(polys, h, w, holes=()):
    m = np.zeros((h, w), np.uint8)
    for p in polys:
        cv2.fillPoly(m, [np.round(p * 16).astype(np.int32)], 255, cv2.LINE_AA, shift=4)
    for p in holes:
        cv2.fillPoly(m, [np.round(p * 16).astype(np.int32)], 0, cv2.LINE_AA, shift=4)
    return m.astype(np.float32) / 255.0


# ----------------------------------------------------------------- sprites
class Sprite:
    def __init__(self, prgba, pivot, res):
        self.img = prgba.astype(np.float32)   # premultiplied RGBA
        self.pivot = np.array(pivot, np.float32)
        self.res = float(res)
        self.id = next(_ids)
        self._cache = {}

    @property
    def h(self):
        return self.img.shape[0]

    @property
    def w(self):
        return self.img.shape[1]

    def variant(self, level, blur):
        key = (level, blur)
        v = self._cache.get(key)
        if v is None:
            img = self.img
            for _ in range(level):
                img = cv2.resize(img, (max(1, img.shape[1] // 2), max(1, img.shape[0] // 2)), interpolation=cv2.INTER_AREA)
            if blur > 0.3:
                pad = int(blur * 3) + 2
                img = cv2.copyMakeBorder(img, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
                img = cv2.GaussianBlur(img, (0, 0), blur)
                off = pad
            else:
                off = 0
            v = (img, off)
            if len(self._cache) > 40:
                self._cache.clear()
            self._cache[key] = v
        return v


def piece(polys, tex, res=1.0, edge='cut', seed=0, pivot=None, bevel=1.0, holes=(), rough=None,
          rim_px=None, post=None, pad=10, smooth=None, strokes=(), rim_k=0.7):
    """polys: list of Nx2 world-space polygons. Returns Sprite with pivot in world coords given."""
    P = [np.asarray(p, np.float32) * res for p in polys]
    Hh = [np.asarray(p, np.float32) * res for p in holes]
    St = [(np.asarray(p, np.float32) * res, wd * res) for p, wd in strokes]
    allp = np.concatenate(P + [p for p, _ in St]) if (P or St) else None
    if St:
        pad = max(pad, int(max(wd for _, wd in St)) + 6)
    mn = allp.min(0) - pad
    mx = allp.max(0) + pad
    w, h = int(math.ceil(mx[0] - mn[0])), int(math.ceil(mx[1] - mn[1]))
    P = [p - mn for p in P]
    Hh = [p - mn for p in Hh]
    St = [(p - mn, wd) for p, wd in St]
    if edge == 'torn':
        amp = rough if rough is not None else 1.7 * res ** 0.6
        sm = smooth or 4
        hf = 0.32
    elif edge == 'cut':
        amp = rough if rough is not None else 0.45 * res ** 0.5
        sm = smooth or 25
        hf = 0.05
    else:
        amp, sm, hf = 0, 1, 0
    if amp > 0:
        P = [roughen(densify(p, 1.5), amp, seed + i * 13, sm, hf) for i, p in enumerate(P)]
        Hh = [roughen(densify(p, 1.5), amp, seed + 99 + i, sm, hf) for i, p in enumerate(Hh)]
    mask = fill_mask(P, h, w, Hh)
    if St:
        sm_ = np.zeros((h, w), np.uint8)
        for p, wd in St:
            cv2.polylines(sm_, [np.round(p * 16).astype(np.int32)], False, 255, max(1, int(round(wd))), cv2.LINE_AA, shift=4)
        mask = np.maximum(mask, sm_.astype(np.float32) / 255)
    c = tex(h, w, seed + 5)
    # bevel / paper thickness shading
    sg = 1.4 * max(1.0, res ** 0.5)
    mb = cv2.GaussianBlur(mask, (0, 0), sg)
    gy, gx = np.gradient(mb)
    shade = (-gx * TO_LIGHT[0] - gy * TO_LIGHT[1]) * (2.5 * sg) * bevel
    c = c * (1 + 0.45 * np.clip(shade, -0.8, 0.8))[..., None]
    # rim
    rp = rim_px if rim_px is not None else max(1, int(round((2.2 if edge == 'torn' else 1.0) * res ** 0.6)))
    solid = (mask > 0.5).astype(np.uint8)
    er = cv2.erode(solid, np.ones((3, 3), np.uint8), iterations=rp)
    rim = cv2.GaussianBlur(((solid > 0) & (er == 0)).astype(np.float32), (0, 0), 0.6)
    if edge == 'torn':
        fn = np.clip(0.55 + 0.6 * (vnoise(h, w, 3, seed + 31, 2) - 0.5) * 2, 0, 1) * rim * rim_k
        c = c * (1 - fn[..., None]) + np.array([0.96, 0.94, 0.89], np.float32) * fn[..., None]
    elif edge == 'cut':
        c = c * (1 - 0.22 * rim)[..., None]
    if post is not None:
        c = post(c, mask, mn, res)
    c = np.clip(c, 0, 1.3)
    prgba = np.dstack([c * mask[..., None], mask])
    if pivot is None:
        pv = (allp.min(0) + allp.max(0)) / 2 - mn
    else:
        pv = np.array(pivot, np.float32) * res - mn
    return Sprite(prgba, pv, res)


# post helpers (operate in sprite px, mn offset, res)
def post_pencil(lines, alpha=0.18, color=(60, 60, 70)):
    def f(c, mask, mn, res):
        m = np.zeros(mask.shape, np.float32)
        for (a, b) in lines:
            p0 = (np.array(a) * res - mn)
            p1 = (np.array(b) * res - mn)
            cv2.line(m, tuple(int(v) for v in p0), tuple(int(v) for v in p1), 1.0, max(1, int(res)), cv2.LINE_8)
        m = cv2.GaussianBlur(m, (0, 0), 0.6) * (0.6 + 0.4 * vnoise(*mask.shape, 6, 7, 2))
        return c * (1 - alpha * m[..., None]) + col(color) * alpha * m[..., None]
    return f


def post_glue(spots, seed=1):
    def f(c, mask, mn, res):
        m = np.zeros(mask.shape, np.float32)
        r = rng(seed)
        for (x, y, rad) in spots:
            p = densify(ellipse(x * res - mn[0], y * res - mn[1], rad * res, rad * res * (0.6 + 0.5 * r.random()), 40, r.random() * 3), 2)
            p = roughen(p, rad * res * 0.12, int(r.integers(1e6)), 4)
            cv2.fillPoly(m, [np.round(p).astype(np.int32)], 1.0)
        m = cv2.GaussianBlur(m, (0, 0), 1.5 * res)
        edge = np.clip(m * (1 - m) * 4, 0, 1)
        return c * (1 - 0.06 * m - 0.10 * edge)[..., None] + 0.05 * m[..., None]
    return f


def post_stitch(path, color=(150, 40, 38), step=7, length=4.5, width=1.4, holes=True):
    def f(c, mask, mn, res):
        pts = densify_line(np.array(path, np.float32), step * 0.5)
        m = np.zeros(mask.shape, np.float32)
        hm = np.zeros(mask.shape, np.float32)
        dist = 0
        on = True
        acc = 0
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            seg = np.linalg.norm(b - a)
            acc += seg
            if acc > (length if on else step - length):
                acc = 0
                on = not on
                pp = b * res - mn
                cv2.circle(hm, (int(pp[0]), int(pp[1])), max(1, int(res * 0.9)), 1.0, -1)
            if on:
                p0, p1 = a * res - mn, b * res - mn
                cv2.line(m, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), 1.0, max(1, int(width * res)), cv2.LINE_AA)
        m = cv2.GaussianBlur(m, (0, 0), 0.5)
        hm = cv2.GaussianBlur(hm, (0, 0), 0.5)
        out = c * (1 - 0.5 * hm[..., None]) if holes else c
        thr = col(color) * (0.85 + 0.3 * vnoise(*mask.shape, 3, 5, 2))[..., None]
        return out * (1 - m[..., None]) + thr * m[..., None]
    return f


def chain_post(*fs):
    def f(c, mask, mn, res):
        for g in fs:
            c = g(c, mask, mn, res)
        return c
    return f


def densify_line(pts, step):
    out = [pts[0]]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        k = max(1, int(np.linalg.norm(b - a) / step))
        for j in range(1, k + 1):
            out.append(a + (b - a) * j / k)
    return np.array(out, np.float32)


# ----------------------------------------------------------------- items
class Item:
    __slots__ = ('sprite', 'x', 'y', 'rot', 'scale', 'flip', 'z', 'order', 'shadow', 'shk', 'tint',
                 'op', 'emis', 'par', 'kind', 'pts', 'width', 'color', 'boil', 'key', 'blur_extra', 'sx', 'attach')

    def __init__(self, sprite=None, x=0, y=0, rot=0, scale=1, flip=False, z=0, order=0, shadow=0, shk=0.42,
                 tint=None, op=1.0, emis=False, par=1.0, pts=None, width=1, color=(0, 0, 0), boil=0, key=None,
                 blur_extra=0, sx=1.0):
        self.sprite = sprite
        self.kind = 'line' if pts is not None else 'sprite'
        self.x, self.y, self.rot, self.scale, self.flip = x, y, rot, scale, flip
        self.z, self.order, self.shadow, self.shk = z, order, shadow, shk
        self.tint = tint
        self.op, self.emis, self.par = op, emis, par
        self.pts = None if pts is None else np.asarray(pts, np.float32)
        self.width, self.color = width, color
        self.boil = boil
        self.key = key
        self.blur_extra = blur_extra
        self.sx = sx
        self.attach = None


def S(sprite, x, y, **kw):
    return Item(sprite, x, y, **kw)


def L(pts, width=1.0, color=(0, 0, 0), **kw):
    return Item(None, pts=pts, width=width, color=color, **kw)


class Cam:
    def __init__(self, cx, cy, zoom, focus=0.0, dofk=0.8, rot=0.0):
        self.cx, self.cy, self.zoom, self.focus, self.dofk = cx, cy, zoom, focus, dofk
        self.rot = rot


def _comp(out, x0, y0, prgba):
    h, w = prgba.shape[:2]
    reg = out[y0:y0 + h, x0:x0 + w]
    a = prgba[..., 3:4]
    reg *= (1 - a)
    reg += prgba


def _shade(out, x0, y0, sh, k):
    h, w = sh.shape[:2]
    Hh, Ww = out.shape[:2]
    xa, ya = max(0, x0), max(0, y0)
    xb, yb = min(Ww, x0 + w), min(Hh, y0 + h)
    if xb <= xa or yb <= ya:
        return
    s = sh[ya - y0:yb - y0, xa - x0:xb - x0]
    reg = out[ya:yb, xa:xb]
    reg[..., :3] *= (1 - k * s)[..., None]


def render(items, cam, size=(W, H), ambient=(1, 1, 1), frame_seed=0, bg=None):
    """Return premultiplied RGBA canvas float32."""
    Ww, Hh = size
    out = np.zeros((Hh, Ww, 4), np.float32) if bg is None else bg.copy()
    amb = np.array(ambient, np.float32)
    for it in sorted(items, key=lambda i: i.order):
        if it.op <= 0.003:
            continue
        par = it.par
        jx = jy = jr = 0.0
        if it.boil:
            r = rng(hash((frame_seed, it.key or id(it.sprite))) & 0xFFFFFFF)
            jx, jy = r.normal(0, it.boil, 2)
            jr = r.normal(0, it.boil * 0.35)
        sx = Ww / 2 + (it.x + jx - cam.cx) * cam.zoom * par
        sy = Hh / 2 + (it.y + jy - cam.cy) * cam.zoom * par
        blur = cam.dofk * abs(it.z - cam.focus) * cam.zoom + it.blur_extra
        tint = amb if not it.emis else np.ones(3, np.float32)
        if it.tint is not None:
            tint = tint * np.array(it.tint, np.float32)
        if it.kind == 'line':
            _draw_line(out, it, cam, par, Ww, Hh, blur, tint)
            continue
        sp = it.sprite
        s = cam.zoom * par * it.scale / sp.res
        level = 0
        while s * (2 ** level) < 0.55 and level < 4:
            level += 1
        s_eff = s * (2 ** level)
        bs = blur / s_eff
        bs = round(bs * 2) / 2 if bs > 0.4 else 0
        img, off = sp.variant(level, bs)
        piv = sp.pivot / (2 ** level) + off
        th = math.radians(it.rot + jr)
        c, si = math.cos(th) * s_eff, math.sin(th) * s_eff
        fx = (-1.0 if it.flip else 1.0) * it.sx
        a, b, d, e = c * fx, -si, si * fx, c
        tx = sx - (a * piv[0] + b * piv[1])
        ty = sy - (d * piv[0] + e * piv[1])
        hh, ww = img.shape[:2]
        corners = np.array([[0, 0], [ww, 0], [0, hh], [ww, hh]], np.float32)
        X = a * corners[:, 0] + b * corners[:, 1] + tx
        Y = d * corners[:, 0] + e * corners[:, 1] + ty
        shoff = SHADOW_DIR * it.shadow * cam.zoom * par if it.shadow else np.zeros(2)
        shs = (0.55 * it.shadow * cam.zoom * par + 1.2) if it.shadow else 0
        padx = abs(shoff[0]) + 3 * shs + 2
        pady = abs(shoff[1]) + 3 * shs + 2
        x0 = int(max(0, math.floor(X.min() - padx)))
        y0 = int(max(0, math.floor(Y.min() - pady)))
        x1 = int(min(Ww, math.ceil(X.max() + padx)))
        y1 = int(min(Hh, math.ceil(Y.max() + pady)))
        if x1 <= x0 or y1 <= y0:
            continue
        M = np.array([[a, b, tx - x0], [d, e, ty - y0]], np.float32)
        warped = cv2.warpAffine(img, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR,
                                borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        if warped.ndim == 2:
            continue
        if it.shadow:
            M2 = M.copy()
            M2[0, 2] += shoff[0]
            M2[1, 2] += shoff[1]
            sh = cv2.warpAffine(np.ascontiguousarray(img[..., 3]), M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR,
                                borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            sh = cv2.GaussianBlur(sh, (0, 0), shs)
            _shade(out, x0, y0, sh, it.shk * it.op)
        warped[..., :3] *= tint
        if it.op < 1:
            warped *= it.op
        _comp(out, x0, y0, warped)
    return out


def _draw_line(out, it, cam, par, Ww, Hh, blur, tint):
    pts = it.pts
    sp = np.stack([Ww / 2 + (pts[:, 0] - cam.cx) * cam.zoom * par, Hh / 2 + (pts[:, 1] - cam.cy) * cam.zoom * par], 1)
    wpx = it.width * cam.zoom * par
    th = max(1, int(round(wpx)))
    aop = min(1.0, wpx) if wpx < 1 else 1.0
    shoff = SHADOW_DIR * it.shadow * cam.zoom * par if it.shadow else np.zeros(2)
    pad = th + 3 * blur + abs(shoff).max() + 3 * (0.55 * it.shadow * cam.zoom + 1.2) + 4
    x0 = int(max(0, sp[:, 0].min() - pad))
    y0 = int(max(0, sp[:, 1].min() - pad))
    x1 = int(min(Ww, sp[:, 0].max() + pad))
    y1 = int(min(Hh, sp[:, 1].max() + pad))
    if x1 <= x0 or y1 <= y0:
        return
    m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    q = np.round((sp - [x0, y0]) * 16).astype(np.int32)
    cv2.polylines(m, [q], False, 255, th, cv2.LINE_AA, shift=4)
    mf = m.astype(np.float32) / 255 * aop * it.op
    if it.shadow:
        Ms = np.array([[1, 0, shoff[0]], [0, 1, shoff[1]]], np.float32)
        sh = cv2.warpAffine(mf, Ms, (x1 - x0, y1 - y0))
        sh = cv2.GaussianBlur(sh, (0, 0), 0.55 * it.shadow * cam.zoom + 1.2)
        _shade(out, x0, y0, sh, it.shk)
    if blur > 0.4:
        mf = cv2.GaussianBlur(mf, (0, 0), blur)
    c = col(it.color) * tint
    # subtle thread texture variation
    pr = np.dstack([mf[..., None] * c[None, None, :], mf[..., None]]) if False else np.dstack([mf * c[0], mf * c[1], mf * c[2], mf])
    _comp(out, x0, y0, pr)


def bake(items, x0, y0, x1, y1, res, pivot=None, ambient=(1, 1, 1)):
    """Render a sub-assembly of items into a single sprite (world box x0..x1, y0..y1)."""
    w, h = int((x1 - x0) * res), int((y1 - y0) * res)
    cam = Cam((x0 + x1) / 2, (y0 + y1) / 2, res, 0, 0)
    img = render(items, cam, size=(w, h), ambient=ambient)
    pv = (np.array(pivot if pivot is not None else ((x0 + x1) / 2, (y0 + y1) / 2)) - [x0, y0]) * res
    return Sprite(img, pv, res)


# ----------------------------------------------------------------- post
_GLOW = None


def _glow_tex():
    global _GLOW
    if _GLOW is None:
        n = 512
        y, x = np.mgrid[0:n, 0:n].astype(np.float32)
        d = np.sqrt((x - n / 2 + .5) ** 2 + (y - n / 2 + .5) ** 2) / (n / 2)
        g = np.clip(1 - d, 0, 1) ** 2.2 * 0.75 + np.exp(-(d / 0.18) ** 2) * 0.35
        _GLOW = g.astype(np.float32)
    return _GLOW


def add_glow(frame, cam, x, y, radius, color, strength, par=1.0):
    Hh, Ww = frame.shape[:2]
    sx = Ww / 2 + (x - cam.cx) * cam.zoom * par
    sy = Hh / 2 + (y - cam.cy) * cam.zoom * par
    r = radius * cam.zoom * par
    if r < 2 or strength <= 0.002:
        return
    x0, y0 = int(sx - r), int(sy - r)
    size = int(2 * r)
    g = cv2.resize(_glow_tex(), (size, size), interpolation=cv2.INTER_LINEAR)
    xa, ya = max(0, x0), max(0, y0)
    xb, yb = min(Ww, x0 + size), min(Hh, y0 + size)
    if xb <= xa or yb <= ya:
        return
    gg = g[ya - y0:yb - y0, xa - x0:xb - x0][..., None] * (col(color) * strength)[None, None, :]
    reg = frame[ya:yb, xa:xb, :3]
    reg[:] = 1 - (1 - reg) * (1 - np.clip(gg, 0, 1))


_VIG = {}


def vignette(size, amount=0.38, cx=0.5, cy=0.45):
    key = (size, amount, cx, cy)
    if key not in _VIG:
        Ww, Hh = size
        y, x = np.mgrid[0:Hh, 0:Ww].astype(np.float32)
        d = ((x / Ww - cx) * 1.25) ** 2 + ((y / Hh - cy) * 1.0) ** 2
        _VIG[key] = np.clip(1 - amount * d * 1.6, 0, 1).astype(np.float32)
    return _VIG[key]


def finish(frame, seed, vig=0.38, grade=(1.0, 0.985, 0.95), exposure=1.0, lift=0.012, grain=0.016, flicker=0.012):
    r = rng(seed * 7919 + 13)
    f = frame[..., :3]
    ex = exposure * (1 + r.normal(0, flicker))
    f = f * ex * np.array(grade, np.float32)[None, None, :]
    f = f * vignette((f.shape[1], f.shape[0]), vig)[..., None]
    # gentle filmic shoulder
    f = f / (1 + 0.18 * f)
    f = f * 1.12
    f = lift + f * (1 - lift)
    g = r.standard_normal((f.shape[0] // 2, f.shape[1] // 2)).astype(np.float32)
    g = cv2.resize(g, (f.shape[1], f.shape[0]), interpolation=cv2.INTER_LINEAR)
    f = f + grain * g[..., None] * (0.6 + 0.4 * f)
    return (np.clip(f, 0, 1) * 255 + 0.5).astype(np.uint8)
