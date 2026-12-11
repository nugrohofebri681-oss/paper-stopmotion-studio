"""Visibility & focus audit — is the main character actually SEEN, and SHARP?
For every drawing (EP=epXX):
  * render the mender's parts alone -> his silhouette on screen
  * render everything drawn above him -> how much of that silhouette is covered (occlusion)
  * how much of his silhouette falls outside the frame
  * depth-of-field blur on him (dofk * |z - focus| * zoom) — must be ~sharp
  * same for the gull (looser thresholds)
usage: EP=ep02 python3 tools/visibility_audit.py [shot ...]  -> out/<ep>/visibility_audit.json"""
import os as _os
ROOT = _os.environ.get('STUDIO_ROOT') or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys, os, json, math, importlib
sys.path.insert(0, ROOT)
import numpy as np
from lib.engine import render, Cam
from lib.world import world, W, H

EPN = os.environ.get('EP', 'ep01')
E = importlib.import_module(EPN + '.episode')
OUTJ = f'{ROOT}/out/{EPN}/visibility_audit.json'
SC = 0.25                      # audit at quarter resolution
SIZE = (int(W * SC), int(H * SC))
# VIS_EXEMPT: list of (shot, first_n, last_n, who, reason) declared by the episode.
# An exemption ONLY excuses 'offscreen' / 'cut-off' for that subject (a scripted entry or exit, a close-up
# that frames him out). 'hidden' and 'out-of-focus' can never be exempted: they are always real defects.
EXEMPT = list(getattr(E, 'VIS_EXEMPT', ()))


def exempt(shot, n, who):
    for e in EXEMPT:
        if e[0] == shot and e[1] <= n <= e[2] and e[3] == who:
            if len(e) < 5 or not str(e[4]).strip():
                raise SystemExit(f'VIS_EXEMPT {e} has no reason: every exemption must say why')
            return True
    return False


def group(items, key):
    return [q for q in items if q.key == key]


def mask_of(items, cam):
    if not items:
        return np.zeros((SIZE[1], SIZE[0]), np.float32)
    c2 = Cam(cam.cx, cam.cy, cam.zoom * SC, 0, 0)
    f = render(items, c2, size=SIZE)
    return f[..., 3]


def coverage(subject, others, cam, big=False):
    """visible fraction of the subject's silhouette, and the fraction inside the frame."""
    c2 = Cam(cam.cx, cam.cy, cam.zoom * SC, 0, 0)
    # silhouette on an enlarged canvas, to know how much lies outside the frame
    pad = 3
    cbig = Cam(cam.cx, cam.cy, cam.zoom * SC / pad, 0, 0)
    sil_big = render(subject, cbig, size=SIZE)[..., 3]
    total = float(sil_big.sum()) * pad * pad
    sil = render(subject, c2, size=SIZE)[..., 3]
    inside = float(sil.sum())
    if total < 1e-6:
        return 0.0, 0.0, 0.0
    lo = min(q.order for q in subject)
    above = [q for q in others if q.order > lo and q.op > 0.05]
    occ = render(above, c2, size=SIZE)[..., 3] if above else np.zeros_like(sil)
    vis = float((sil * (1 - np.clip(occ, 0, 1))).sum())
    return vis / max(inside, 1e-6), inside / total, inside


# ---------------------------------------------------------------- continuity: a character must not vanish between cuts
# If a character (or the boat) is somewhere at the end of the previous shot and at the same place at the start of the
# next shot, but the shot in between frames that place and does not draw him, he has "vanished" for the length of the
# shot and pops back at the cut. That is a 'missing' error (the exact bug of EP02 sh13 v2).
CAST = (('mender', 'm'), ('gull', 'g'), ('boat', 'boat'))
_where_cache = {}
ORDER = [s[0] for s in E.SHOTS if s[2] is not None]


def _nd(shot):
    return E.EP.nd(shot) if hasattr(E, 'EP') else dict((s[0], s[1]) for s in E.SHOTS)[shot]


def where(shot, n, key):
    k = (shot, n, key)
    if k not in _where_cache:
        st, cam, fin, shake = E.state(shot, n)
        items, gl = world(st, n)
        sub = [q for q in items if q.key == key and q.op > 0.05]
        _where_cache[k] = (np.mean([[q.x, q.y] for q in sub], axis=0) if sub else None)
    return _where_cache[k]


def inside(p, cam, margin=0.04):
    sx = W / 2 + (p[0] - cam.cx) * cam.zoom
    sy = H / 2 + (p[1] - cam.cy) * cam.zoom
    return margin * W < sx < (1 - margin) * W and margin * H < sy < (1 - margin) * H


def missing_cast(shot):
    out = []
    if shot not in ORDER:
        return out
    i = ORDER.index(shot)
    nd = _nd(shot)
    for who, key in CAST:
        # only when the shot never draws him
        if any(where(shot, n, key) is not None for n in range(0, nd, max(1, nd // 12))):
            continue
        prev = next((where(ORDER[j], _nd(ORDER[j]) - 1, key) for j in range(i - 1, -1, -1)
                     if where(ORDER[j], _nd(ORDER[j]) - 1, key) is not None), None) if i > 0 else None
        nxt = where(ORDER[i + 1], 0, key) if i + 1 < len(ORDER) else None
        if prev is None or nxt is None or np.hypot(*(prev - nxt)) > 220:
            continue          # he really went somewhere else between the cuts
        bad = [n for n in range(nd) if inside(prev, E.state(shot, n)[1])]
        bad = [n for n in bad if not exempt(shot, n, who)]
        if bad:
            out.append(dict(shot=shot, n=bad[0], kind='missing', sev='high',
                            msg=f'{who} is at ({prev[0]:.0f},{prev[1]:.0f}) before and after this shot and that spot is in frame '
                                f'for {len(bad)} drawings, but he is not drawn -> he vanishes and pops back at the cut'))
    return out


def audit(shot):
    issues = missing_cast(shot)
    rows = []
    nd = E.EP.nd(shot) if hasattr(E, 'EP') else dict((s[0], s[1]) for s in E.SHOTS)[shot]
    for n in range(nd):
        st, cam, fin, shake = E.state(shot, n)
        items, gl = world(st, n)
        rec = dict(n=n)
        for who, key, thr_vis, thr_blur in (('mender', 'm', 0.6, 1.2), ('gull', 'g', 0.45, 2.0)):
            subj = group(items, key)
            if not subj:
                continue
            others = [q for q in items if q.key != key and (q.kind == 'sprite' or (q.kind == 'line' and q.width * cam.zoom > 3))]
            vis, infr, px = coverage(subj, others, cam)
            z = float(np.mean([q.z for q in subj]))
            blur = cam.dofk * abs(z - cam.focus) * cam.zoom
            rec[who] = dict(vis=round(vis, 2), inframe=round(infr, 2), blur=round(blur, 2), px=int(px))
            framed_out = exempt(shot, n, who)
            if infr < 0.02 and framed_out:
                continue
            if infr < 0.02:
                issues.append(dict(shot=shot, n=n, kind='offscreen', sev='med', msg=f'{who} is outside the frame'))
                continue
            if infr < 0.5 and not framed_out:
                issues.append(dict(shot=shot, n=n, kind='cut-off', sev='med', msg=f'{who} only {infr:.0%} inside the frame'))
            if vis < thr_vis:
                issues.append(dict(shot=shot, n=n, kind='hidden', sev='high', msg=f'{who} {1 - vis:.0%} hidden behind other set pieces'))
            if blur > thr_blur:
                issues.append(dict(shot=shot, n=n, kind='out-of-focus', sev='high', msg=f'{who} blurred {blur:.1f}px (focus {cam.focus:.2f}, z {z:.2f})'))
        rows.append(rec)
    return issues, rows


if __name__ == '__main__':
    shots = [a for a in sys.argv[1:]] or [s[0] for s in E.SHOTS if s[2] is not None]
    allx, allrows = [], {}
    for s in shots:
        iss, rows = audit(s)
        allx += iss
        allrows[s] = rows
        kinds = {}
        for x in iss:
            kinds[x['kind']] = kinds.get(x['kind'], 0) + 1
        print(f'{s:6s} {len(iss):4d} {kinds}', flush=True)
    os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
    json.dump(dict(issues=allx, rows=allrows), open(OUTJ, 'w'), indent=0, default=str)
    hi = [x for x in allx if x['sev'] == 'high']
    print('TOTAL', len(allx), 'high', len(hi))
    sys.exit(1 if allx else 0)
