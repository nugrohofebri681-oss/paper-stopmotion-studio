"""Collision terrain + a tiny deterministic rope/body simulator.

Terrain = the solid parts of the miniature set (cliff body). The paper sea is NOT solid (things float in it).
Every moving body in the set must stay out of the terrain: the motion audit checks it, and
`RopeSim` produces swinging/dragging motion that respects it by construction.
"""
import math
import numpy as np

GROUND = 700


def cliff_polygon():
    """Same outline as setpieces.build_cliff (without the paper-edge roughness)."""
    top = [[1572, 705]] + [[x, GROUND + 4] for x in range(1600, 2950, 50)]
    face = [[2950, 1600], [1470, 1600], [1490, 1420], [1512, 1300], [1500, 1180], [1530, 1060], [1522, 960],
            [1545, 860], [1540, 790], [1560, 740]]
    return np.array(top + face, np.float64)


CLIFF = cliff_polygon()


def _inside(p, poly):
    x, y = p
    c = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            c = not c
        j = i
    return c


def _closest_on_poly(p, poly):
    best, bq = 1e18, None
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        ab = b - a
        t = np.clip(np.dot(p - a, ab) / (np.dot(ab, ab) + 1e-12), 0, 1)
        q = a + ab * t
        d = np.sum((p - q) ** 2)
        if d < best:
            best, bq = d, q
    return bq, math.sqrt(best)


def circle_penetration(c, r, poly=CLIFF):
    """How deep (world units) a disc of radius r centred at c is inside the terrain (0 = clear)."""
    c = np.asarray(c, np.float64)
    q, d = _closest_on_poly(c, poly)
    if _inside(c, poly):
        return r + d
    return max(0.0, r - d)


def push_out(c, r, poly=CLIFF):
    """Move a disc out of the terrain along the shortest direction. Returns (new_centre, normal or None)."""
    c = np.asarray(c, np.float64)
    q, d = _closest_on_poly(c, poly)
    ins = _inside(c, poly)
    if not ins and d >= r:
        return c, None
    n = (c - q) / (d + 1e-9)
    if ins:
        n = -n
    return q + n * r, n


class RopeSim:
    """A disc hanging on a rope from an anchor; rope length follows a schedule; terrain collisions with friction.
    Position-based dynamics, fixed substeps -> fully deterministic and cacheable."""

    def __init__(self, anchor, start, radius, length_fn, g=3200.0, damping=1.6, friction=0.6, fps=12, substeps=24, poly=CLIFF,
                 pulley=None, water_y=None):
        self.anchor = np.array(anchor, np.float64)
        self.pulley = None if pulley is None else np.array(pulley, np.float64)   # rope may bend over this corner
        self.water_y = water_y                                                    # floating level (paper sea)
        self.p = np.array(start, np.float64)
        self.v = np.zeros(2)
        self.r = radius
        self.length_fn = length_fn
        self.g, self.damp, self.mu = g, damping, friction
        self.dt = 1.0 / fps / substeps
        self.sub = substeps
        self.poly = poly
        self.k = 0

    def _anchor(self, p, L):
        """effective anchor: the rope bends over the pulley corner while the straight line is blocked by terrain."""
        if self.pulley is not None:
            blocked = False
            for t in np.linspace(0.05, 0.95, 12):
                if _inside(p + (self.anchor - p) * t, self.poly):
                    blocked = True
                    break
            if blocked:
                return self.pulley, L - np.linalg.norm(self.anchor - self.pulley)
        return self.anchor, L

    def step(self):
        """advance one drawing; returns (pos, touching_ground)"""
        touching = False
        for s in range(self.sub):
            tt = self.k + (s + 1) / self.sub
            L = self.length_fn(tt)
            self.v[1] += self.g * self.dt
            if self.water_y is not None and self.p[1] > self.water_y:      # buoyancy + water drag
                self.v[1] -= 2.2 * self.g * self.dt * min(1.0, (self.p[1] - self.water_y) / 40.0)
                self.v *= math.exp(-6.0 * self.dt)
            self.v *= math.exp(-self.damp * self.dt)
            prev = self.p.copy()
            p = self.p + self.v * self.dt
            A, La = self._anchor(p, L)
            d = np.linalg.norm(p - A)
            if d > La:
                p = A + (p - A) / d * La
            p2, nrm = push_out(p, self.r, self.poly)
            if nrm is not None:
                touching = True
                p = p2
                # friction: kill part of the tangential motion along the surface
                tvec = np.array([-nrm[1], nrm[0]])
                disp = p - prev
                p = prev + disp - tvec * np.dot(disp, tvec) * self.mu * 0.15
                p, _ = push_out(p, self.r, self.poly)
                A, La = self._anchor(p, L)
                d = np.linalg.norm(p - A)
                if d > La:
                    p = A + (p - A) / d * La
            self.v = (p - prev) / self.dt
            self.p = p
        self.k += 1
        return self.p.copy(), touching


def _blocked(a, b, poly=CLIFF, margin=1.0):
    for t in np.linspace(0.03, 0.97, 24):
        q = a + (b - a) * t
        if _inside(q, poly) and _closest_on_poly(q, poly)[1] > margin:
            return True
    return False


def rope_points(anchor, pulley, p, poly=CLIFF):
    """Polyline of a rope from anchor to p. It bends over the pulley corner if the straight line is blocked,
    then wraps around any rock that sticks out into its path (it lies ON the surface, never through it)."""
    anchor, p = np.asarray(anchor, float), np.asarray(p, float)
    if pulley is None or not _blocked(p, anchor, poly):
        return [anchor, p]
    pts = [anchor, np.asarray(pulley, float)]
    cur = pts[-1]
    for _ in range(8):
        if not _blocked(cur, p, poly):
            break
        d = p - cur
        best, bv = -1e9, None
        for v in poly:
            if not (min(cur[1], p[1]) < v[1] < max(cur[1], p[1])) or np.allclose(v, cur):
                continue
            side = d[0] * (v[1] - cur[1]) - d[1] * (v[0] - cur[0])     # how far the vertex sticks into the rope's path
            if side > best:
                best, bv = side, v
        if bv is None:
            break
        out_ = np.array(bv, float) + np.array([-1.5, 0.0])
        pts.append(out_)
        cur = out_
    pts.append(p)
    return pts


def point_depth(p, poly=CLIFF):
    """>0: how deep a point is inside the terrain."""
    p = np.asarray(p, float)
    if not _inside(p, poly):
        return 0.0
    return _closest_on_poly(p, poly)[1]


def ground_top(x):
    """height of the walkable cliff top at x (None over the sea)."""
    return GROUND + 4 if x >= 1572 else None
