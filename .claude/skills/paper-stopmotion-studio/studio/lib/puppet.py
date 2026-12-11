"""Puppet rig v2 — the Little Mender (and the paper gull).

Replacement-animation paper puppet: split-pin joints (hip, knee, shoulder, neck), replacement eyes / lids /
brows / mouths, detachable knitted cap. All parts are real paper/fabric pieces from lib.engine.
Local coordinates: facing right, y down, feet on y=0, unscaled units (world units at scale 1).
"""
import math
import numpy as np
from lib.engine import *

SKIN = (238, 208, 174)
COAT = (166, 70, 48)
CAPC = (58, 92, 136)
TROUSER = (62, 54, 50)
BOOT = (46, 33, 26)
INK = (30, 22, 20)
THREADC = (232, 200, 150)

DEFAULT_SCALE = 0.72


def rot2(v, deg):
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])


def build_mender(res=3.6):
    P = {}
    P['thigh'] = piece([np.array([[-3.9, -1], [3.9, -1], [3.5, 16], [-3.5, 16]], np.float32)], tex_fabric(TROUSER, 2.2), res=res, edge='cut', seed=2001, pivot=(0, 0))
    P['shin'] = bake([Item(piece([rect(-3.5, -1, 3.5, 12)], tex_fabric(TROUSER, 2.2), res=res, edge='cut', seed=2002), 0, 5.5, order=0),
                      Item(piece([np.array([[-4.6, 9], [6.5, 9], [10, 12.5], [10, 15.5], [-4.6, 15.5]], np.float32)], tex_paper(BOOT, mottle=0.1),
                                 res=res, edge='cut', seed=2003, bevel=1.5), 2.7, 12.25, order=1, shadow=0.7)],
                     -8, -3, 13, 18, res, (0, 0))
    coat_p = piece([np.array([[-12, -44], [12, -44], [21, 6], [-21, 6]], np.float32)], tex_fabric(COAT, 2.4), res=res, edge='cut', seed=2010,
                   post=post_stitch([[3.5, -40], [5.5, 4]], THREADC, step=5, length=3, width=0.9), bevel=1.2)
    collar = piece([np.array([[-12.5, -45], [12.5, -45], [9, -38], [-9, -38]], np.float32)], tex_fabric((118, 46, 34), 2), res=res, edge='cut', seed=2011)
    pocket = piece([rect(-13, -12, -4, -4)], tex_fabric((140, 56, 40), 2), res=res, edge='cut', seed=2012,
                   post=post_stitch([[-13, -11.5], [-4, -11.5]], THREADC, step=3, length=2, width=0.6, holes=False))
    patch = piece([rect(-16, -2, -9, 4)], tex_fabric((92, 120, 150), 1.6), res=res, edge='cut', seed=2013,
                  post=post_stitch([[-16, -2], [-9, -2], [-9, 4], [-16, 4], [-16, -2]], THREADC, 3, 1.8, 0.5, holes=False))
    btns = [piece([circle(0, 0, 1.8, 14)], tex_brass(), res=res, edge='cut', seed=2014 + k, bevel=1.6) for k in range(2)]
    # a tiny brass thimble hanging from the belt — his tool of the trade
    thimble = piece([np.array([[-2, 0], [2, 0], [1.6, 4], [-1.6, 4]], np.float32)], tex_brass(), res=res, edge='cut', seed=2016, bevel=1.4)
    P['coat'] = bake([Item(coat_p, 0, -19, order=0), Item(collar, 0, -41.5, order=1, shadow=0.8),
                      Item(pocket, -8.5, -8, order=1, shadow=0.6), Item(patch, -12.5, 1, order=1, shadow=0.5),
                      Item(btns[0], 8.5, -30, order=2, shadow=0.5), Item(btns[1], 10, -16, order=2, shadow=0.5),
                      Item(thimble, 14, -6, order=2, shadow=0.6)],
                     -26, -50, 26, 10, res, (0, 0))
    face = piece([circle(0, -15, 15, 70)], tex_paper(SKIN, mottle=0.06), res=res, edge='cut', seed=2020, bevel=1.2)
    cheek = piece([circle(0, 0, 3.6, 24)], tex_paper((226, 140, 122)), res=res, edge='torn', seed=2021, rough=0.6)
    nose = piece([circle(0, 0, 3.6, 24)], tex_paper((228, 184, 150)), res=res, edge='cut', seed=2022, bevel=1.5)
    ear = piece([ellipse(0, 0, 2.6, 3.4, 24)], tex_paper((226, 170, 140)), res=res, edge='cut', seed=2023, bevel=1.2)
    hair = piece([np.array([[-15, -12], [-11, -20], [-6, -16], [-13, -6]], np.float32)], tex_paper((92, 64, 44), mottle=0.12), res=res, edge='torn', seed=2024, rough=0.6)
    P['head'] = bake([Item(face, 0, -15, order=0), Item(hair, -11.5, -13, order=0.5, shadow=0.6), Item(ear, -4, -7, order=0.6, shadow=0.6),
                      Item(cheek, 7.5, -5.0, order=1, op=0.8), Item(nose, 14.6, -9.0, order=2, shadow=0.7)],
                     -20, -34, 22, 4, res, (0, 0))
    capp = np.array([[-16.5, -16], [-14, -26], [-6, -33], [4, -34], [12, -30], [16.5, -20], [15, -16]], np.float32)
    cap = piece([capp], tex_fabric(CAPC, 1.8, 0.3), res=res, edge='cut', seed=2030, bevel=1.2)
    tail = piece([np.array([[-8, -31], [-24, -40], [-22, -35], [-14, -28]], np.float32)], tex_fabric(CAPC, 1.8, 0.3), res=res, edge='cut', seed=2031)
    band = piece([np.array([[-17, -19], [16.5, -21], [17, -15.5], [-17, -14]], np.float32)], tex_fabric((44, 70, 108), 1.4, 0.35), res=res, edge='cut', seed=2032)
    pom = piece([circle(0, 0, 4.6, 30)], tex_fabric((236, 226, 206), 1.2, 0.4), res=res, edge='torn', seed=2033, rough=0.9)
    P['cap'] = bake([Item(tail, -16, -36, order=-1), Item(cap, 0, -27, order=3, shadow=1.0), Item(band, 0, -19.0, order=4, shadow=0.8),
                     Item(pom, -24, -41, order=-0.5, shadow=0.8)], -32, -50, 20, -12, res, (0, 0))
    r2 = res * 2
    P['eye'] = bake([Item(piece([ellipse(0, 0, 1.9, 2.3, 20)], tex_flat(INK), res=r2, edge='cut', seed=2040, bevel=0.6), 0, 0, order=0),
                     Item(piece([circle(0, 0, 0.6, 10)], tex_flat((250, 250, 245)), res=r2, edge='none', seed=2041), -0.6, -0.8, order=1)],
                    -3, -3, 3, 3, r2, (0, 0))
    P['eye_wide'] = bake([Item(piece([circle(0, 0, 2.9, 24)], tex_flat((250, 246, 236)), res=r2, edge='cut', seed=2042, bevel=0.6), 0, 0, order=0),
                          Item(piece([circle(0, 0, 1.6, 18)], tex_flat(INK), res=r2, edge='cut', seed=2043), 0.6, 0.2, order=1),
                          Item(piece([circle(0, 0, 0.5, 10)], tex_flat((255, 255, 255)), res=r2, edge='none', seed=2044), 0.1, -0.4, order=2)],
                         -4, -4, 4, 4, r2, (0, 0))
    P['eye_closed'] = piece([], tex_flat(INK), res=r2, edge='none', seed=2045,
                            strokes=[(np.array([[-2.3, -0.2], [-1, 0.9], [1, 0.9], [2.3, -0.2]], np.float32), 0.8)], pivot=(0, 0))
    P['eye_happy'] = piece([], tex_flat(INK), res=r2, edge='none', seed=2046,
                           strokes=[(np.array([[-2.3, 0.6], [-1, -0.8], [1, -0.8], [2.3, 0.6]], np.float32), 0.8)], pivot=(0, 0))
    P['lid'] = piece([np.array([[-3.2, 0.3], [-3.2, -1.2], [-2, -3.0], [2, -3.0], [3.2, -1.2], [3.2, 0.3]], np.float32)], tex_paper((222, 188, 156)),
                     res=r2, edge='cut', seed=2047, pivot=(0, 0))
    P['brow'] = piece([np.array([[-3.2, -0.6], [3.2, -0.9], [3.2, 0.5], [-3.2, 0.7]], np.float32)], tex_paper((70, 48, 34), mottle=0.1),
                      res=r2, edge='cut', seed=2048, pivot=(0, 0))
    mouths = {
        'line': [[-2.2, 0], [2.2, 0.2]],
        'smile': [[-2.8, -0.8], [-1.2, 0.8], [1.2, 0.9], [2.8, -0.9]],
        'frown': [[-2.6, 0.9], [-1, -0.5], [1, -0.5], [2.6, 0.9]],
        'wobble': [[-2.6, 0.4], [-1.3, -0.3], [0, 0.4], [1.3, -0.3], [2.6, 0.4]],
    }
    for k, pts in mouths.items():
        P['m_' + k] = piece([], tex_flat((110, 40, 36)), res=r2, edge='none', seed=2050,
                            strokes=[(np.array(pts, np.float32), 0.9)], pivot=(0, 0))
    P['m_o'] = piece([ellipse(0, 0, 1.6, 2.1, 20)], tex_flat((90, 28, 28)), res=r2, edge='cut', seed=2055, pivot=(0, 0))
    P['m_grin'] = piece([np.array([[-3, -0.6], [3, -0.6], [2, 1.6], [0, 2.4], [-2, 1.6]], np.float32)], tex_flat((96, 30, 30)), res=r2, edge='cut', seed=2056, pivot=(0, 0))
    P['m_yawn'] = piece([ellipse(0, 0.5, 2.4, 3.4, 24)], tex_flat((90, 28, 28)), res=r2, edge='cut', seed=2057, pivot=(0, 0))
    P['arm'] = bake([Item(piece([np.array([[-3.6, -1], [3.6, -1], [3.2, 22], [-3.2, 22]], np.float32)], tex_fabric((150, 62, 42), 2.2), res=res, edge='cut', seed=2060), 0, 10.5, order=0),
                     Item(piece([rect(-3.6, 18, 3.6, 21)], tex_fabric((118, 46, 34), 2), res=res, edge='cut', seed=2061), 0, 19.5, order=0.5, shadow=0.4),
                     Item(piece([circle(0, 0, 4.4, 30)], tex_paper(SKIN), res=res, edge='cut', seed=2062, bevel=1.3), 0, 24.5, order=1, shadow=0.6),
                     Item(piece([circle(0, 0, 1.7, 14)], tex_brass(), res=res * 1.5, edge='cut', seed=2063, bevel=1.8), 0, 0, order=2, shadow=0.4)],
                    -7, -5, 7, 31, res, (0, 0))
    return P


BROWS = {'neutral': (0.0, 0.0), 'up': (-1.6, -6.0), 'worried': (-0.8, 16.0), 'angry': (0.8, -18.0), 'sad': (0.3, 14.0), 'focus': (0.6, -8.0)}


def mender_items(P, n=0, x=0.0, y=0.0, f=1, scale=DEFAULT_SCALE, lean=0.0, tilt=0.0, look=(0, 0), sit=0.0,
                 hop=0.0, bob=0.0, walk=0.0, phase=0.0, run=0.0, armF=0.0, armB=0.0,
                 thighF=None, kneeF=None, thighB=None, kneeB=None,
                 eyes='auto', brow='neutral', mouth='line', cap='on', order=50, key='m', z=0.0, tint=None, skid=False,
                 boil=0.22, crouch=0.0, cap_tilt=0.0, stride=None, kneeA=None):
    """Returns (items, info). info: hands (front/back world), head (world), cap transform, neck."""
    items = []
    # ---- legs
    if stride is None:
        stride = 26 * walk + 34 * run
    if kneeA is None:
        kneeA = 34 * walk + 55 * run
    if thighF is None:
        thighF = stride * math.sin(phase)
        kneeF = kneeA * max(0.0, math.cos(phase)) ** 1.3 + 4 * walk
    if thighB is None:
        thighB = stride * math.sin(phase + math.pi)
        kneeB = kneeA * max(0.0, math.cos(phase + math.pi)) ** 1.3 + 4 * walk
    kneeF = kneeF or 0.0
    kneeB = kneeB or 0.0
    gait_bob = (1.6 * walk + 2.6 * run) * abs(math.sin(phase)) if (walk or run) else 0.0
    # crouch bends both legs
    if crouch:
        thighF, thighB = thighF + 78 * crouch, thighB + 70 * crouch      # knees forward...
        kneeF, kneeB = kneeF + 132 * crouch, kneeB + 124 * crouch      # ...shins fold back: a real squat
    leg_len = 15.5 + 15.0
    drop = 0.0
    if not sit:
        # how much the hip drops because legs are bent / apart
        def vert(th, kn):
            a = rot2([0, 15.5], -th)
            b = rot2([0, 15.0], -th + kn)
            return a[1] + b[1]
        drop = leg_len - max(vert(thighF, kneeF), vert(thighB, kneeB))
    hip = np.array([0.0, -30.0 + sit * 26 + drop + gait_bob - hop - bob])
    sc = scale

    def W_(p):
        return (x + f * p[0] * sc, y + p[1] * sc)

    def add(sp, p, rot, od, tint_=None, sh=2.5, k='', b=boil):
        wx, wy = W_(p)
        tt = tint_
        if tint is not None:
            tt = tuple(np.array(tint) * (np.array(tt) if tt is not None else 1))
        items.append(Item(sp, wx, wy, rot=f * rot, flip=f < 0, scale=sc, order=order + od * 0.01, shadow=sh, shk=0.4,
                          tint=tt, boil=boil, key=key, z=z))   # one shared jitter: the puppet moves as one rigid piece
    dark = (0.78, 0.78, 0.8)
    feet_local = {}
    for side, th, kn, od, tt in (('B', thighB, kneeB, -3.2, dark), ('F', thighF, kneeF, -2.6, None)):
        hp = hip + [(-1.5 if side == 'B' else 1.5), 0]
        add(P['thigh'], hp, -th, od, tt, k='t' + side)
        kp = hp + rot2([0, 15.5], -th)
        add(P['shin'], kp, -th + kn, od - 0.1, tt, k='s' + side)
        feet_local[side] = kp + rot2([0, 15.0], -th + kn)
    # ---- body
    add(P['arm'], hip + rot2([-1, -37], lean), -armB + lean, -2, dark, k='ab')
    add(P['coat'], hip, lean, 0, k='c')
    neck = hip + rot2([0, -44], lean)
    hr = lean - tilt
    add(P['head'], neck, hr, 1, k='h')
    # ---- face
    ex, ey = 7.4 + look[0], -10.4 + look[1]
    ep = neck + rot2([ex, ey], hr)
    e = eyes
    if e == 'auto':
        e = 'closed' if ((n + (hash(key) % 17)) % 46) in (0, 1) else 'open'
    if e in ('open', 'half'):
        add(P['eye'], ep, hr, 1.1, sh=0.35, k='e', b=0)
        if e == 'half':
            add(P['lid'], neck + rot2([7.4, -10.4], hr), hr, 1.15, sh=0.3, k='l', b=0)
    elif e == 'wide':
        add(P['eye_wide'], ep, hr, 1.1, sh=0.4, k='e', b=0)
    elif e == 'happy':
        add(P['eye_happy'], neck + rot2([7.4, -10.6], hr), hr, 1.1, sh=0.2, k='e', b=0)
    else:
        add(P['eye_closed'], neck + rot2([7.4, -10.0], hr), hr, 1.1, sh=0.2, k='e', b=0)
    bdy, brot = BROWS.get(brow, (0, 0)) if isinstance(brow, str) else brow
    add(P['brow'], neck + rot2([7.6, -14.6 + bdy * 0.8], hr), hr + brot, 1.2, sh=0.4, k='b', b=0)
    mk = 'm_' + mouth
    if mk in P:
        add(P[mk], neck + rot2([10.2, -3.6], hr), hr, 1.15, sh=0.2, k='mo', b=0)
    info = {}
    # ---- cap
    cap_tf = None
    if cap == 'on':
        add(P['cap'], neck, hr + cap_tilt, 1.3, k='cap')
        cap_tf = (W_(neck), f * (hr + cap_tilt))
    elif isinstance(cap, dict):
        items.append(Item(P['cap'], cap['x'], cap['y'], rot=cap.get('rot', 0), flip=cap.get('f', f) < 0, scale=sc,
                          order=cap.get('order', order + 0.013), shadow=cap.get('shadow', 3), shk=0.4, key=key + 'cap', z=z, boil=boil))
    # ---- front arm
    sh_ = hip + rot2([1, -37], lean)
    add(P['arm'], sh_, -armF + lean, 2, k='af')
    handF = sh_ + rot2([0, 24.5], -armF + lean)
    handB = hip + rot2([-1, -37], lean) + rot2([0, 24.5], -armB + lean)
    info['hands'] = dict(front=np.array(W_(handF)), back=np.array(W_(handB)))
    info['shoulder'] = np.array(W_(sh_))
    info['neck'] = np.array(W_(neck))
    info['head'] = np.array(W_(neck + rot2([0, -15], hr)))
    info['cap'] = cap_tf
    info['mouth'] = np.array(W_(neck + rot2([10.2, -3.6], hr)))
    info['hip'] = np.array(W_(hip))
    info['footF'] = np.array(W_(feet_local['F']))
    info['footB'] = np.array(W_(feet_local['B']))
    info['angles'] = dict(thighF=thighF, kneeF=kneeF, thighB=thighB, kneeB=kneeB, armF=armF, armB=armB, lean=lean, tilt=tilt)
    return items, info


def arm_for(world_vec, f, lean=0.0):
    """armF/armB angle that points the arm along world_vec."""
    lx, ly = world_vec[0] * f, world_vec[1]
    phi = math.degrees(math.atan2(-lx, ly))
    return lean - phi


# --------------------------------------------------------------------------- the paper gull
def build_gull(res=3.4):
    G = {}
    white = (240, 236, 226)
    body = piece([np.array([[-22, 0], [-30, -6], [-24, -3], [-12, -9], [6, -10], [14, -6], [12, 4], [-2, 8], [-16, 5]], np.float32)],
                 tex_paper(white, mottle=0.05, fib=0.09), res=res, edge='cut', seed=2101, bevel=1.3)
    head = piece([circle(0, 0, 7, 40)], tex_paper(white, mottle=0.05), res=res, edge='cut', seed=2102, bevel=1.3)
    beak = piece([np.array([[0, -1.8], [9, 0.3], [0, 2.2]], np.float32)], tex_paper((234, 160, 60)), res=res, edge='cut', seed=2103, bevel=1.2)
    spot = piece([circle(0, 0, 0.8, 10)], tex_paper((200, 60, 40)), res=res, edge='none', seed=2104)
    eye = piece([circle(0, 0, 1.1, 12)], tex_flat(INK), res=res * 1.5, edge='cut', seed=2105)
    tail = piece([np.array([[-20, -4], [-31, -9], [-30, -2], [-20, 2]], np.float32)], tex_paper((70, 74, 82)), res=res, edge='cut', seed=2106)
    G['body'] = bake([Item(tail, -25, -3, order=-1, shadow=0.6), Item(body, -8, -1, order=0),
                      Item(head, 13, -12, order=1, shadow=0.8), Item(beak, 19, -11.5, order=2, shadow=0.5),
                      Item(spot, 25, -10.6, order=3), Item(eye, 15, -14, order=3)],
                     -34, -22, 32, 12, res, (0, 0))
    wing = np.array([[0, 0], [-6, -4], [-22, -6], [-34, -2], [-26, 2], [-12, 4]], np.float32)
    G['wing'] = bake([Item(piece([wing], tex_paper((226, 224, 218), mottle=0.06), res=res, edge='cut', seed=2110, bevel=1.2,
                                 post=post_pencil([((-8, 0), (-28, -2)), ((-10, 2), (-26, 1))], 0.18)), -17, -1, order=0),
                      Item(piece([np.array([[-26, -4.5], [-34, -2], [-27, 1.5]], np.float32)], tex_paper((60, 62, 70)), res=res, edge='cut', seed=2111),
                           -29, -1.5, order=1)], -38, -10, 4, 8, res, (0, 0))
    G['wing_bent'] = bake([Item(piece([np.array([[0, 0], [-6, -4], [-16, -5], [-17, 3], [-12, 4]], np.float32)], tex_paper((226, 224, 218)),
                                      res=res, edge='cut', seed=2112), -8, -0.5, order=0),
                           Item(piece([np.array([[-16, -5], [-24, 6], [-30, 12], [-26, 4], [-17, 3]], np.float32)], tex_paper((214, 212, 204)),
                                      res=res, edge='torn', seed=2113, rough=0.7), -22, 3, order=0.5, shadow=1.0)],
                          -38, -10, 4, 16, res, (0, 0))
    G['leg'] = piece([rect(-0.8, 0, 0.8, 9), np.array([[-0.8, 8.2], [4, 9], [-0.8, 9.6]], np.float32)], tex_paper((234, 160, 60)), res=res, edge='cut', seed=2120, pivot=(0, 0))
    G['knot'] = piece([circle(0, 0, 1.6, 12)], tex_fabric((168, 44, 40), 1.0, 0.3), res=res, edge='torn', seed=2121, rough=0.4)
    return G


def gull_items(G, n, x, y, f=1, scale=1.0, flap=None, broken=False, mended=False, perched=True, order=52, key='g', z=0.0,
               head_bob=0.0, wing_angle=None, beak_open=False, tint=None):
    items = []

    def W_(p):
        return (x + f * p[0] * scale, y + p[1] * scale)

    def add(sp, p, rot, od, sh=2.2, k=''):
        wx, wy = W_(p)
        items.append(Item(sp, wx, wy, rot=f * rot, flip=f < 0, scale=scale, order=order + od * 0.01, shadow=sh, shk=0.38,
                          boil=0.2, key=key, z=z, tint=tint))
    if flap is None:
        wa = 8 if perched else 0
    else:
        wa = 55 * math.sin(flap)
    if wing_angle is not None:
        wa = wing_angle
    body_y = -10 if perched else 0
    if perched:
        add(G['leg'], [-2, -1 + body_y + 10], 0, -1, k='l1')
        add(G['leg'], [3, -1 + body_y + 10], 0, -1.1, k='l2')
    add(G['wing'], [-4, body_y - 4], -wa * 0.8 - 6, -0.5, k='wb')
    add(G['body'], [0, body_y], head_bob, 0, k='b')
    wf = G['wing_bent'] if broken else G['wing']
    add(wf, [-2, body_y - 3], (-wa if not broken else 18), 0.6, sh=2.6, k='wf')
    if mended:
        add(G['knot'], [-14, body_y - 5 - 0.25 * wa], 0, 0.7, sh=0.6, k='kn')
    beak = np.array(W_([28, body_y - 11.5]))
    return items, dict(beak=beak)


# --------------------------------------------------------------------------- gait solver (no foot skating)
_GT = {}


def _footrel(phi, A, kneeA, kconst, leg):
    if leg == 'F':
        th = A * math.sin(phi)
        kn = kneeA * max(0.0, math.cos(phi)) ** 1.3 + kconst
        off = 1.5
    else:
        th = A * math.sin(phi + math.pi)
        kn = kneeA * max(0.0, math.cos(phi + math.pi)) ** 1.3 + kconst
        off = -1.5
    return off + 15.5 * math.sin(math.radians(th)) + 15.0 * math.sin(math.radians(th - kn))


def _hip_table(A, kneeA, kconst, phi_max, step=0.004):
    key = (round(A, 4), kneeA, kconst, round(phi_max, 3))
    if key in _GT:
        return _GT[key]
    phis = np.arange(0.0, phi_max + step, step)
    stance = 'B'
    plant = _footrel(0.0, A, kneeA, kconst, stance)
    out = np.empty(len(phis))
    for i, ph in enumerate(phis):
        h = plant - _footrel(ph, A, kneeA, kconst, stance)
        s_ = 'F' if math.cos(ph) < 0 else 'B'
        if s_ != stance:                       # heel strike: the other foot plants where it is
            stance = s_
            plant = h + _footrel(ph, A, kneeA, kconst, stance)
        out[i] = h
    _GT[key] = (phis, out)
    return phis, out


def _step_len(A, kneeA, kconst):
    phis, h = _hip_table(A, kneeA, kconst, math.pi)
    return h[-1] - h[0]


GAIT_MAX_RATE = {'walk': 1.45, 'run': 2.25}   # radians of gait cycle per drawing (12 fps)


def gait(n, n0, n1, x0, x1, mode='walk', scale=DEFAULT_SCALE):
    """Travel from x0 to x1 between drawings n0..n1 with planted feet.
    The hip position is derived from the stance foot, so feet never slide. Ends with legs together."""
    f = 1 if x1 >= x0 else -1
    walk, run = (1.0, 0.0) if mode == 'walk' else (0.0, 1.0)
    kneeA = 34.0 if mode == 'walk' else 55.0
    kconst = 4.0 * walk
    if n <= n0 or n1 <= n0:
        return dict(x=x0, f=f, phase=0.0, walk=0.0, run=0.0, stride=0.0, kneeA=kneeA, moving=False)
    if n >= n1:
        return dict(x=x1, f=f, phase=0.0, walk=0.0, run=0.0, stride=0.0, kneeA=kneeA, moving=False)
    Dw = abs(x1 - x0) / scale
    A_nom = 26.0 if mode == 'walk' else 36.0
    k = max(1, int(round(Dw / _step_len(A_nom, kneeA, kconst))))
    kmax = max(1, int(GAIT_MAX_RATE[mode] * (n1 - n0) / math.pi))
    k = min(k, kmax)
    lo, hi = 3.0, 55.0
    target = Dw / k
    for _ in range(40):
        mid = (lo + hi) / 2
        if _step_len(mid, kneeA, kconst) < target:
            lo = mid
        else:
            hi = mid
    A = (lo + hi) / 2
    u = (n - n0) / float(n1 - n0)
    u2 = 0.3 * u + 0.7 * (u * u * (3 - 2 * u))      # accelerate out of the start, decelerate into the stop
    phi = k * math.pi * u2
    phis, h = _hip_table(A, kneeA, kconst, k * math.pi)
    hx = float(np.interp(phi, phis, h))
    return dict(x=x0 + f * scale * hx, f=f, phase=phi, walk=walk, run=run, stride=A, kneeA=kneeA, moving=True)


def gait_contacts(n0, n1, x0, x1, mode='walk', scale=DEFAULT_SCALE):
    """Drawing indices (float) where a foot strikes the ground — for footstep sound sync."""
    out = []
    prev = None
    for i in range(int(n0), int(n1) + 1):
        for sub in range(4):
            nn = i + sub / 4
            g = gait(nn, n0, n1, x0, x1, mode, scale)
            st = 'F' if math.cos(g['phase']) < 0 else 'B'
            if g['moving'] and prev is not None and st != prev:
                out.append(nn)
            prev = st if g['moving'] else prev
    return out
