"""Generic episode sequencer: shot table -> continuity-checked state -> rendered frame.
Every episode module provides SHOTS [(name, drawings, fn, description)] where fn(n) -> (state, cam, finish, shake),
or fn=None plus an entry in SPECIAL {name: frame_fn(n) -> uint8 image}."""
import math
import numpy as np
from lib.world import assets, world, draw
from lib.puppet import mender_items
from lib import direction

POSE_LIMITS = dict(armF=34, armB=34, thighF=38, thighB=38, kneeF=44, kneeB=44, lean=11, tilt=13, sit=0.34)
LEGS = ('thighF', 'thighB', 'kneeF', 'kneeB')


def _wrap(d):
    return (d + 180.0) % 360.0 - 180.0


def _shift(item, d):
    if item.kind == 'line':
        item.pts = item.pts + np.array(d, np.float32)
    else:
        item.x += d[0]
        item.y += d[1]


class Episode:
    def __init__(self, shots, special=None, pose_reset=(), accents=(), impacts=(), D=12):
        self.SHOTS = shots
        self.D = D
        self.FN = {s[0]: s[2] for s in shots}
        self.SPECIAL = special or {}
        self.POSE_RESET = set(pose_reset)
        self.ACCENTS = set(accents)
        self.IMPACTS = set(impacts)
        self.START_T = {}
        acc = 0.0
        for name, nd, fn, desc in shots:
            self.START_T[name] = acc
            acc += nd / D
        self.TOTAL_T = acc
        self._smooth = {}

    def nd(self, shot):
        return dict((s[0], s[1]) for s in self.SHOTS)[shot]

    def smoothed_poses(self, shot):
        if shot in self._smooth:
            return self._smooth[shot]
        out, prev = [], None
        direction.CUR_SHOT[0] = shot
        for i in range(self.nd(shot)):
            kw = self.FN[shot](i)[0].get('keeper')
            if kw is None:
                out.append(None)
                prev = None
                continue
            _, info = mender_items(assets().mender, i, **kw)
            ang = dict(info['angles'])
            cur = {k: float(ang[k] or 0.0) for k in POSE_LIMITS if k != 'sit'}
            cur['sit'] = float(kw.get('sit', 0.0))
            moving = bool(kw.get('walk') or kw.get('run'))
            if prev is not None and (shot, i) not in self.POSE_RESET:
                for k, lim in POSE_LIMITS.items():
                    if moving and k in LEGS:
                        continue
                    d = _wrap(cur[k] - prev[k]) if k in ('armF', 'armB') else cur[k] - prev[k]
                    if abs(d) > lim:
                        cur[k] = prev[k] + math.copysign(lim, d)
            cur['_moving'] = moving
            out.append(cur)
            prev = cur
        self._smooth[shot] = out
        return out

    def state(self, shot, n):
        direction.CUR_SHOT[0] = shot
        st, cam, fin, shake = self.FN[shot](n)
        kw = st.get('keeper')
        if kw is None:
            self._autofocus(st, cam)
        if kw is not None:
            sm = self.smoothed_poses(shot)[n]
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
            dl['neck'] = new['neck'] - raw['neck']
            dl['mouth'] = new['mouth'] - raw['mouth']
            for q in st['extra']:
                if getattr(q, 'attach', None) in dl:
                    _shift(q, dl[q.attach])
            for key in ('lantern',):
                lt = st.get(key)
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
            kz = kw2.get('z', 0.0)
            for q in st['extra']:
                if getattr(q, 'attach', None) is not None:
                    q.z = kz
        self._autofocus(st, cam)
        return st, cam, fin, shake

    @staticmethod
    def _onscreen(x, y, cam, margin=0.08):
        from lib.world import W, H
        sx = W / 2 + (x - cam.cx) * cam.zoom
        sy = H / 2 + (y - cam.cy) * cam.zoom
        return -margin * W < sx < (1 + margin) * W and -margin * H < sy < (1 + margin) * H

    def _autofocus(self, st, cam):
        """Rule: the character the shot is about is always in focus.
        If the mender is on screen and big enough to matter, focus on him; otherwise on a close gull."""
        if st.get('focus_lock'):
            return
        kw = st.get('keeper')
        if kw is not None and cam.zoom >= 1.2 and self._onscreen(kw['x'], kw.get('y', 700) - 40, cam):
            cam.focus = kw.get('z', 0.0)
            return
        g = st.get('gull')
        if g is not None and cam.zoom >= 1.8 and self._onscreen(g['x'], g['y'], cam):
            cam.focus = g.get('z', 0.0)

    def frame(self, shot, n):
        if shot in self.SPECIAL:
            return self.SPECIAL[shot](n)
        st, cam, fin, shake = self.state(shot, n)
        if st.get('_dowel_hi'):
            st['_items'] = world(st, n)
            a = assets()
            for q in st['_items'][0]:
                if q.sprite is a.dow:
                    q.sprite = a.dow_hi
                    q.x, q.y = a.dow_hi._world_pivot
        return draw(st, cam, n, fin=fin, shake=shake)
