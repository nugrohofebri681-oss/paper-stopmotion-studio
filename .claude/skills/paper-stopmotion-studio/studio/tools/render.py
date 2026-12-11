"""Render shots to individual mp4s (each drawing held 2 frames -> 24 fps, 12 fps cadence).
usage: python3 tools/render.py [shot ...]   (default: all shots), run several processes for parallelism."""
import os as _os
ROOT = _os.environ.get('STUDIO_ROOT') or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys, os, subprocess
sys.path.insert(0, ROOT)
import importlib, os
EPN = os.environ.get('EP', 'ep01')
_E = importlib.import_module(EPN + '.episode')
SHOTS, frame, assets, W, H = _E.SHOTS, _E.frame, _E.assets, _E.W, _E.H
assets()
force = '--force' in sys.argv
names = [a for a in sys.argv[1:] if not a.startswith('--')] or [s[0] for s in SHOTS]
nd = {s[0]: s[1] for s in SHOTS}
# ---- QA gate: no shot is rendered while the motion audit reports a problem in it
sys.path.insert(0, (ROOT + '/tools'))
from motion_audit import audit
from visibility_audit import audit as vis_audit      # subject hidden / offscreen / out of focus
FN = _E.FN
AUDITED = os.environ.get('STUDIO_AUDITED') == '1'     # set only by tools/build.py, after it ran both audits itself
for shot in ([] if AUDITED else names):
    if FN.get(shot) is None:
        continue
    iss = audit(shot)
    if iss and not force:
        for x in iss[:10]:
            print('  ', x)
        sys.exit(f'MOTION AUDIT FAILED for {shot}: {len(iss)} issue(s). Fix them (or pass --force with a written reason in QUALITY_REPORT.md).')
    viss, _ = vis_audit(shot)
    if viss and not force:
        for x in viss[:10]:
            print('  ', x)
        sys.exit(f'VISIBILITY AUDIT FAILED for {shot}: {len(viss)} issue(s) (character hidden / out of frame / out of focus). '
                 'Fix the staging, or declare a scripted entry/exit in VIS_EXEMPT with a reason.')
for shot in names:
    final = f'{ROOT}/out/{EPN}/shots/{shot}.mp4'
    os.makedirs(os.path.dirname(final), exist_ok=True)
    tmp = final.replace('.mp4', '.tmp.mp4')
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', '-r', '24', tmp], stdin=subprocess.PIPE)
    for n in range(nd[shot]):
        b = frame(shot, n).tobytes()
        p.stdin.write(b); p.stdin.write(b)
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, final)
        print('done', shot, flush=True)
    else:
        print('FAILED', shot, flush=True)
