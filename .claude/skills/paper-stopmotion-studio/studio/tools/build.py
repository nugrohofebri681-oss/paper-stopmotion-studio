"""One-command episode build:  audits -> parallel render -> score -> concat + mux -> QA.
usage:  EP=ep03 python3 tools/build.py [--jobs N] [--shots sh04 sh05] [--no-render] [--bitrate 3600k]
Stops at the first failing gate. Never deliver a file this script did not finish (exit code 0)."""
import os as _os
ROOT = _os.environ.get('STUDIO_ROOT') or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys, os, json, argparse, importlib, subprocess, time
sys.path.insert(0, ROOT)
sys.path.insert(0, ROOT + '/tools')
ap = argparse.ArgumentParser()
ap.add_argument('--jobs', type=int, default=os.cpu_count() or 2)
ap.add_argument('--shots', nargs='*')
ap.add_argument('--no-render', action='store_true')
ap.add_argument('--bitrate', default='3600k', help='delivery copy bitrate (master stays crf 17)')
a = ap.parse_args()
EPN = os.environ.get('EP', 'ep01')
E = importlib.import_module(EPN + '.episode')
OUT = f'{ROOT}/out/{EPN}'
os.makedirs(OUT + '/shots', exist_ok=True)
env = dict(os.environ, EP=EPN, STUDIO_ROOT=ROOT)
t0 = time.time()


def step(msg):
    print(f'\n== {msg}  [{time.time() - t0:.0f}s]', flush=True)


# 1. gates ---------------------------------------------------------------------------------------
from motion_audit import audit as motion
from visibility_audit import audit as visibility
shots = a.shots or [s[0] for s in E.SHOTS]
drawn = [s for s in shots if E.FN.get(s) is not None]
step(f'audits on {len(drawn)} shots')
bad = 0
for s in drawn:
    m = motion(s)
    v, _ = visibility(s)
    print(f'  {s:8s} motion {len(m):3d}  visibility {len(v):3d}', flush=True)
    for x in (m + v)[:6]:
        print('     ', x)
    bad += len(m) + len(v)
if bad:
    sys.exit(f'GATE FAILED: {bad} issue(s). Fix them (see references/lessons-learned.md) before rendering.')

# 2. render, balanced across jobs by drawing count ---------------------------------------------------
if not a.no_render:
    nd = {s[0]: s[1] for s in E.SHOTS}
    buckets = [[] for _ in range(max(1, a.jobs))]
    load = [0] * len(buckets)
    for s in sorted(shots, key=lambda s: -nd[s]):
        i = load.index(min(load))
        buckets[i].append(s)
        load[i] += nd[s]
    step(f'render {len(shots)} shots in {len([b for b in buckets if b])} processes')
    procs = [subprocess.Popen([sys.executable, ROOT + '/tools/render.py', *b], env=dict(env, STUDIO_AUDITED='1'))
             for b in buckets if b]
    if any(p.wait() for p in procs):
        sys.exit('RENDER FAILED')

# 3. score ------------------------------------------------------------------------------------------
step('score')
if subprocess.call([sys.executable, f'{ROOT}/{EPN}/score.py'], env=env):
    sys.exit('SCORE FAILED')

# 4. concat + mux -----------------------------------------------------------------------------------
step('concat + mux')
with open(OUT + '/concat.txt', 'w') as f:
    for s in E.SHOTS:
        f.write(f"file 'shots/{s[0]}.mp4'\n")
title = getattr(E, 'TITLE', EPN).replace(' ', '_')
master = f'{OUT}/{title}_master.mp4'
deliver = f'{OUT}/{title}.mp4'
run = lambda *c: subprocess.check_call(['ffmpeg', '-y', '-loglevel', 'error', *c])
run('-f', 'concat', '-safe', '0', '-i', OUT + '/concat.txt', '-c', 'copy', OUT + '/video.mp4')
run('-i', OUT + '/video.mp4', '-i', f'{OUT}/{EPN}_soundtrack.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac',
    '-b:a', '192k', '-shortest', '-movflags', '+faststart', master)
run('-i', master, '-c:v', 'libx264', '-preset', 'veryfast', '-b:v', a.bitrate, '-maxrate', '5000k', '-bufsize', '8000k',
    '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', deliver + '.tmp.mp4')
os.replace(deliver + '.tmp.mp4', deliver)

# 5. QA ---------------------------------------------------------------------------------------------
step('QA')
subprocess.check_call([sys.executable, ROOT + '/tools/qa.py'], env=env, stdout=subprocess.DEVNULL)
q = json.load(open(OUT + '/qa.json'))
summary = {k: v for k, v in q.items() if not isinstance(v, list) or len(v) < 4}
print(json.dumps(summary, indent=1))
dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', deliver]))
ok = abs(dur - E.TOTAL_T) < 0.1 and abs(q.get('audio_s', 0) - E.TOTAL_T) < 0.6 and not q.get('static_issues')
step(('OK  ' if ok else 'QA FAILED  ') + f'{deliver}  ({dur:.1f}s, table {E.TOTAL_T:.1f}s)')
sys.exit(0 if ok else 1)
