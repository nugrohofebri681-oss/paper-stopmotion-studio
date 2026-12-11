"""Atmosphere & particles made of practical materials: tissue-paper mist, dust motes, cut-paper sparks."""
import math
import numpy as np
from lib.engine import *


def build_mist():
    out = []
    r = rng(3001)
    for k in range(3):
        pts = []
        for x in range(0, 1801, 30):
            pts.append([x, 18 * math.sin(x / 140 + k) + r.normal(0, 3)])
        for x in range(1800, -1, -30):
            pts.append([x, 46 + 14 * math.sin(x / 110 + k * 2) + r.normal(0, 3)])
        out.append(piece([np.array(pts, np.float32)], tex_paper((200, 212, 236), mottle=0.12, fib=0.12), res=0.6, edge='torn',
                         seed=3010 + k, bevel=0.3, rim_k=0.2))
    return out


def mist_items(mist, t, amount=1.0, y0=790):
    it = []
    if amount <= 0.01:
        return it
    for k, m in enumerate(mist):
        x = -300 + ((t * (9 + 4 * k) + k * 700) % 1900) - 400
        y = y0 + k * 46
        it.append(Item(m, x + 900, y, z=2.6 - k * 0.6, order=14.5 + k * 1.0, op=0.15 * amount, emis=False, par=1.0))
    return it


def motes(n, cx, cy, radius, count, seed, color=(255, 214, 150), strength=0.5):
    gl = []
    r = rng(seed)
    for i in range(count):
        ph = r.random() * 6.28
        sp = 0.02 + r.random() * 0.03
        a = ph + n * sp
        rr = radius * (0.3 + 0.7 * r.random())
        x = cx + rr * math.cos(a) + 6 * math.sin(n * 0.13 + i)
        y = cy + rr * 0.6 * math.sin(a * 1.3) - (n * 0.4 + i * 9) % (radius * 0.8) + radius * 0.4
        tw = 0.5 + 0.5 * math.sin(n * 0.5 + i * 2.1)
        gl.append((x, y, 2.2 + r.random() * 1.5, color, strength * tw, 1.0))
    return gl


def sparkles(n, x, y, count, seed, spread=30, color=(255, 236, 190), strength=0.6):
    gl = []
    r = rng(seed)
    for i in range(count):
        a = r.random() * 6.28
        d = spread * r.random()
        tw = max(0, math.sin(n * 0.9 + i * 1.7))
        gl.append((x + math.cos(a) * d, y + math.sin(a) * d, 3 + r.random() * 3, color, strength * tw, 1.0))
    return gl
