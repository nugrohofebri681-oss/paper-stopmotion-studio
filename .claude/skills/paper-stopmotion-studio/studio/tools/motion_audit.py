"""Motion audit: evaluates every drawing's STATE (no rendering) and flags motion bugs.
Checks: pops (sudden jumps), foot skating during walk/run, feet sinking/floating, joint limits,
facing vs travel direction, pop-in/out of props, camera jumps inside a shot.
usage: python3 tools/motion_audit.py [shot ...]  -> out/motion_audit.json + summary"""
import os as _os
ROOT = _os.environ.get('STUDIO_ROOT') or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys, math, json
sys.path.insert(0, ROOT)
import numpy as np
import importlib, os
EPN = os.environ.get('EP', 'ep01')
E = importlib.import_module(EPN + '.episode')
from lib.puppet import mender_items
from lib.setpieces import GROUND
from lib.physics import circle_penetration, point_depth

INTENTIONAL_CUTS = set(E.POSE_RESET)
OUTJ = f'{ROOT}/out/{EPN}/motion_audit.json'
ACCENTS = set(getattr(E, 'ACCENTS', ()))      # deliberate whips/snaps, declared by the episode
IMPACTS = set(getattr(E, 'IMPACTS', ()))      # deliberate collisions, declared by the episode
DOOR_X = (2160, 2215)
W, H = 1920, 1080


def track(shot):
    nd = dict((s[0], s[1]) for s in E.SHOTS)[shot]
    rows = []
    for n in range(nd):
        st, cam, fin, shake = E.state(shot, n)
        r = dict(n=n, cam=(cam.cx, cam.cy, cam.zoom))
        kw = st.get('keeper')
        if kw:
            _, info = mender_items(E.assets().mender, n, **kw)
            r['k'] = dict(hip=info['hip'], hf=info['hands']['front'], hb=info['hands']['back'], head=info['head'],
                          footF=info['footF'], footB=info['footB'], f=kw.get('f', 1), ang=info['angles'],
                          walk=kw.get('walk', 0) or kw.get('run', 0), sit=kw.get('sit', 0), y=kw.get('y', GROUND),
                          hop=kw.get('hop', 0), cap=kw.get('cap', 'on'), phase=kw.get('phase', 0.0), run=kw.get('run', 0), skid=kw.get('skid', False))
        if st.get('moon') is not None:
            m = st['moon']
            r['moon'] = (m['x'], m['y'], m['rot'])
            r['moon_pen'] = circle_penetration((m['x'], m['y']), 140 * m.get('scale', 1.0))
        # ropes/props on the set plane must not pass through the ground
        lines = []
        for q in st.get('extra', []):
            if q.kind == 'line' and q.z < 1.0 and q.pts is not None and len(q.pts) >= 2:
                lines.append(q.pts)
        r['lines'] = lines
        if st.get('spool_pos') is not None:
            r['spool'] = st['spool_pos'][:2]
        r['bodies'] = [(nm, bx, by, br, circle_penetration((bx, by), br)) for (nm, bx, by, br) in st.get('bodies', [])]
        r['body_pts'] = [(nm, max(point_depth(p) for p in pts)) for (nm, pts) in st.get('body_pts', [])]
        if st.get('gull') is not None:
            g = st['gull']
            r['gull'] = (g['x'], g['y'], g.get('f', 1), g.get('perched', True))
            r['gull_pen'] = point_depth((g['x'], g['y'] - (10 if g.get('perched', True) else 0)))
        if st.get('lantern') is not None:
            r['lant'] = (st['lantern']['x'], st['lantern']['y'])
        rows.append(r)
    return rows


def audit(shot):
    rows = track(shot)
    issues = []

    def add(n, kind, msg, sev):
        if (shot, n) in INTENTIONAL_CUTS:
            return
        issues.append(dict(shot=shot, n=n, kind=kind, msg=msg, sev=sev))
    for i in range(1, len(rows)):
        a, b = rows[i - 1], rows[i]
        n = b['n']
        # camera jump
        ca, cb = a['cam'], b['cam']
        if abs(ca[2] - cb[2]) > 0.08 * ca[2] or math.hypot(ca[0] - cb[0], ca[1] - cb[1]) * cb[2] > 60:
            add(n, 'camera-jump', f'camera jumps {ca} -> {cb}', 'med')
        # keeper
        def onscreen(p, cam, margin=40):
            sx = W / 2 + (p[0] - cam[0]) * cam[2]
            sy = H / 2 + (p[1] - cam[1]) * cam[2]
            return margin < sx < W - margin and margin < sy < H - margin
        if ('k' in a) != ('k' in b):
            kk = (b if 'k' in b else a)['k']
            if onscreen(kk['hip'], b['cam']) and not (DOOR_X[0] < kk['hip'][0] < DOOR_X[1]):
                add(n, 'pop-in', 'mender appears/disappears in the middle of the frame', 'high')
        c = rows[i - 2] if i >= 2 else None
        after_cut = (shot, n - 1) in INTENTIONAL_CUTS or (shot, n) in INTENTIONAL_CUTS
        if after_cut:
            c = None
        turned = ('k' in a and 'k' in b and a['k']['f'] != b['k']['f']) or (c is not None and 'k' in c and 'k' in a and c['k']['f'] != a['k']['f'])
        if 'k' in a and 'k' in b:
            ka, kb = a['k'], b['k']
            gl_ = 1.0 + 1.0 * bool(kb['run'] or ka['run']) + 0.3 * bool(kb['walk'] or ka['walk'])
            for part, lim in (('hip', 14 * gl_), ('head', 16 * gl_), ('hf', 18 * gl_), ('hb', 18 * gl_)):
                if c is not None and 'k' in c and not turned and (shot, n) not in ACCENTS:
                    acc = float(np.linalg.norm(kb[part] - 2 * ka[part] + c['k'][part]))
                    if acc > lim:
                        add(n, 'pop', f'{part} jerks (accel {acc:.1f} units/drawing^2)', 'high' if acc > 2 * lim else 'med')
            running = kb['walk'] or ka['walk']      # gait-driven legs: smooth by construction (rate capped by solver)
            for j in ('thighF', 'thighB', 'kneeF', 'kneeB', 'lean', 'tilt'):
                if running and j in ('thighF', 'thighB', 'kneeF', 'kneeB'):
                    continue
                d = abs((kb['ang'][j] or 0) - (ka['ang'][j] or 0))
                if d > 46:
                    add(n, 'pop', f'{j} snaps {d:.0f} deg in one drawing', 'high')
            for j in ('armF', 'armB'):
                d = abs(((kb['ang'][j] - ka['ang'][j]) + 180) % 360 - 180)
                if d > 40 and not turned:
                    add(n, 'pop', f'{j} snaps {d:.0f} deg in one drawing', 'high')
            dx = kb['hip'][0] - ka['hip'][0]
            if kb['walk'] and abs(dx) > 2 and np.sign(dx) != kb['f']:
                add(n, 'moonwalk', f'walking backwards (dx {dx:.1f}, facing {kb["f"]})', 'high')
            if ka['walk'] and kb['walk']:
                sa = 'footF' if math.cos(ka['phase']) < 0 else 'footB'
                sb = 'footF' if math.cos(kb['phase']) < 0 else 'footB'
                if sa == sb:
                    slip = abs(kb[sb][0] - ka[sa][0])
                    if slip > 2.0:
                        add(n, 'foot-skate', f'planted foot slides {slip:.1f} units', 'high' if slip > 5 else 'med')
            elif not kb.get('skid') and not kb['walk'] and not ka['walk'] and not kb['sit'] and not ka['sit'] and abs(kb['y'] - ka['y']) < 0.5 and kb['hop'] <= 0 and ka['hop'] <= 0:
                for ft in ('footF', 'footB'):
                    if kb[ft][1] > GROUND - 2 and ka[ft][1] > GROUND - 2:
                        slip = abs(kb[ft][0] - ka[ft][0])
                        if slip > 6.0:
                            add(n, 'foot-skate', f'standing foot slides {slip:.1f} units', 'med')
        if 'k' in b:
            kb = b['k']
            ground = kb['y']
            low = max(kb['footF'][1], kb['footB'][1])
            if not kb['sit'] and kb['hop'] <= 0 and abs(ground - GROUND) < 1:
                if low > ground + 3.5:
                    add(n, 'sink', f'foot {low - ground:.1f} below ground', 'med')
                if low < ground - 4.5:
                    add(n, 'float', f'feet {ground - low:.1f} above ground while standing', 'med')
            for j in ('kneeF', 'kneeB'):
                v = kb['ang'][j] or 0
                if v < -8 or v > 150:
                    add(n, 'joint', f'{j}={v:.0f} outside natural range', 'high')
        for key, lim in (('moon', 60), ('gull', 45), ('lant', 30)):
            if (key in a) != (key in b):
                p = (b if key in b else a)[key]
                if onscreen(p, b['cam'], 60) and key != 'lant':
                    add(n, 'pop-in', f'{key} appears/disappears mid-frame', 'high')
            elif key in a and c is not None and key in c:
                acc = math.hypot(b[key][0] - 2 * a[key][0] + c[key][0], b[key][1] - 2 * a[key][1] + c[key][1])
                if acc > lim and (shot, n) not in IMPACTS:
                    add(n, 'pop', f'{key} jerks (accel {acc:.0f})', 'med' if acc < 2 * lim else 'high')
        # ---- collisions with the solid set (cliff/ground)
        if b.get('moon_pen', 0) > 3.0:
            add(n, 'collision', f"moon is {b['moon_pen']:.0f} units inside the cliff/ground", 'high')
        if 'gull' in b and 'moon' in b and b['gull'][3]:
            gx, gy = b['gull'][0], b['gull'][1] - 10
            mx_, my_ = b['moon'][0], b['moon'][1]
            on_top = gy < my_ - 120
            if math.hypot(gx - mx_, gy - my_) < 135 and not on_top:
                add(n, 'occlusion', 'perched gull sits on a support that the moon covers (reads as sitting on the moon face)', 'high')
        for (nm, bx, by, br, pen) in b.get('bodies', []):
            if pen > 3.0:
                add(n, 'collision', f'{nm} is {pen:.0f} units inside the cliff/ground', 'high')
            if 'gull' in b and b['gull'][3]:
                gx, gy = b['gull'][0], b['gull'][1] - 10
                if math.hypot(gx - bx, gy - by) < br - 5 and gy > by - br + 20:
                    add(n, 'occlusion', f'perched gull sits on a support covered by the {nm}', 'high')
        for (nm, dp) in b.get('body_pts', []):
            if dp > 3.0:
                add(n, 'collision', f'{nm} is {dp:.0f} units inside the cliff/ground', 'high')
        if b.get('gull_pen', 0) > 3.0:
            add(n, 'collision', f"gull is {b['gull_pen']:.0f} units inside the cliff/ground", 'high')
        if 'k' in b:
            for part in ('hip', 'head', 'hf', 'hb'):
                dp = point_depth(b['k'][part])
                if dp > 3.0:
                    add(n, 'collision', f'mender {part} is {dp:.0f} units inside the ground', 'high')
        if 'spool' in b and point_depth(b['spool']) > 4.0:
            add(n, 'collision', 'spool inside the ground', 'high')
        worst = 0.0
        for pts in b['lines']:
            for i2 in range(len(pts) - 1):
                for t in (0.25, 0.5, 0.75):
                    worst = max(worst, point_depth(pts[i2] + (pts[i2 + 1] - pts[i2]) * t))
        if worst > 4.0:
            add(n, 'collision', f'a rope/prop passes {worst:.0f} units through the ground', 'high')
        if 'moon' in a and 'moon' in b:
            dr = abs(((b['moon'][2] - a['moon'][2]) + 180) % 360 - 180)
            if dr > 25:
                add(n, 'pop', f'moon rotation jumps {dr:.0f} deg', 'med')
        if 'gull' in a and 'gull' in b and not b['gull'][3]:
            dx = b['gull'][0] - a['gull'][0]
            if abs(dx) > 10 and np.sign(dx) != b['gull'][2]:      # real flight only (not being carried by a sway)
                add(n, 'moonwalk', f'gull flies backwards (dx {dx:.1f})', 'med')
    return issues


if __name__ == '__main__':
    shots = sys.argv[1:] or [s[0] for s in E.SHOTS if s[2] is not None]
    allx = []
    for s in shots:
        iss = audit(s)
        allx += iss
        kinds = {}
        for x in iss:
            kinds[x['kind']] = kinds.get(x['kind'], 0) + 1
        print(f'{s:6s} {len(iss):4d} {kinds}')
    os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
    json.dump(allx, open(OUTJ, 'w'), indent=0, default=str)
    hi = [x for x in allx if x['sev'] == 'high']
    print('TOTAL', len(allx), 'high', len(hi))
    sys.exit(1 if hi else 0)
