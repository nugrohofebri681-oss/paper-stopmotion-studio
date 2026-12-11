"""TEMPLATE — copy to epNN/episode.py (with an empty epNN/__init__.py) and replace the shots.
A shot is fn(n) -> (state, camera, finish, shake), n = drawing index at 12 drawings/s (each held 2 frames -> 24 fps).
The Episode sequencer adds pose smoothing, prop re-attachment and autofocus; the audits read the same state()."""
import math
import numpy as np
from lib.world import *                       # default_state, world, Cam, Item, L, assets, lerp, seg, ease, eio, GROUND ...
from lib.direction import *                   # M, walking, path, info_of, ginfo_of, lantern_hand, EDGE, LANT, ROOF ...
from lib.sequencer import Episode

TITLE = 'The Little Mender EPNN Working Title'
D = 12

# Scripted entrances/exits ONLY (shot, first, last, who, reason). Never for hidden / out-of-focus / missing.
VIS_EXEMPT = [
    # ('sh05', 80, 96, 'mender', 'he walks out of frame left at the end of the shot'),
]


# ------------------------------------------------------------------ SH01 establishing: the mender walks to the cliff edge
def sh01(n):
    t = START_T['sh01'] + n / D
    st = default_state(t)                                   # night cliff world: sky, moon, sea, cottage, fence, stars
    # he steps out of the cottage door (rule 5: enter through a frame edge or the door)
    st['door'] = 1.0 - seg(n, 46, 56)
    # planted-foot walk (rule 1): never lerp x by hand; keep walks near 10 world units per drawing
    kw = walking(n, 4, 44, 2190, 1790, 'walk', look=(1.0, -0.5))
    if n >= 44:
        kw.update(tilt=-8, look=(1.5, -1.5), brow='up', mouth='o')   # stops, looks up at the moon
    st['keeper'] = kw
    cam = Cam(lerp(2040, 1840, eio(seg(n, 0, 60))), 560, 1.55, focus=0.0, dofk=0.6)   # frame the subject, not the whole set
    return st, cam, dict(vig=0.5, exposure=1.04), 0.0


# ------------------------------------------------------------------ SH02 the gull lands on his shoulder
def sh02(n):
    t = START_T['sh02'] + n / D
    st = default_state(t)
    kw = M(1790, -1, tilt=-8, look=(1.5, -1.5), brow='up', mouth='o')
    if n >= 30:
        kw.update(mouth='smile', eyes='happy', look=(1.0, -1.0))
    st['keeper'] = kw
    info = info_of(st, n)
    perch = info['shoulder'] + np.array([4, -10])
    # flying things follow smooth timed paths (rule 4); facing follows travel
    GK = [(0, 1350.0, 420.0), (16, 1520.0, 470.0), (28, perch[0], perch[1])]
    p, v = path(n, GK)
    landed = n >= 28
    st['gull'] = dict(x=p[0], y=p[1], f=1 if not landed else -1, flap=n * 1.9, perched=landed, mended=True,
                      order=53, key='g', scale=0.8, head_bob=-10 if landed else 0)
    cam = Cam(1730, 610, lerp(1.6, 1.75, n / 60), focus=0.0, dofk=0.6)
    return st, cam, dict(vig=0.52, exposure=1.04), 0.0


SHOTS = [
    ('sh01', 72, sh01, 'The mender walks to the cliff edge and looks up'),
    ('sh02', 60, sh02, 'The gull lands on his shoulder'),
]
EP = Episode(SHOTS, special={}, pose_reset=(), accents=(), impacts=())
START_T, TOTAL_T, FN = EP.START_T, EP.TOTAL_T, EP.FN
POSE_RESET, ACCENTS, IMPACTS = EP.POSE_RESET, EP.ACCENTS, EP.IMPACTS
state, frame, smoothed_poses = EP.state, EP.frame, EP.smoothed_poses
