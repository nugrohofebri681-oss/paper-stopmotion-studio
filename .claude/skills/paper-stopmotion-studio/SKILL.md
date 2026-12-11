---
name: paper-stopmotion-studio
description: Make, extend or fix silent paper-craft stop-motion animated episodes (The Little Mender style) generated entirely in Python, with audited motion, visibility and synthesized sound. Use for a new episode, a new shot or set, or when the user reports glitches such as foot sliding, characters vanishing or blur.
---

# Paper Stop-Motion Studio

A complete code-only animation studio: torn/cut paper compositor, puppet rigs (the Mender and the paper gull), set pieces, physics, a shot sequencer, synthesized sound, and **audits that gate every render**. Two finished episodes ship as working examples (`studio/ep01`, `studio/ep02`).

Output: 1920×1080, 24 fps, drawings held on twos (12 fps stop-motion cadence), no dialogue, original synthesized audio.

## Setup (once per project)
```bash
cp -r <this-skill>/studio ./studio && cd studio
python3 -c "import numpy, scipy, cv2, PIL" && ffmpeg -version | head -1    # requirements.txt
EP=ep02 python3 tools/frames.py sh13:120      # first run builds the asset cache (seconds); writes /tmp/sheet.jpg
```
All tools take the episode from `EP=epNN` and write to `out/epNN/`. `STUDIO_ROOT` overrides the project root.

## Read before working
- `references/studio-bible.md`: series format, the 8 beats every episode has, and the **15 motion and staging rules**. Mandatory.
- `references/lessons-learned.md`: every bug the creator has caught, its root cause and the check that now prevents it. Read it before writing shots and again when the user reports a flaw.
- `references/engine-api.md`: state dict, Item fields, rig kwargs, helpers.
- As needed: `art-direction.md` (look, palette, camera, colour script), `character-bible.md`, `sound-and-licensing.md`, `storyboard-example-ep02.md` (storyboard format).

## Workflow: a new episode
1. **Story first.** Follow the bible's beats: hook in the first 10 s, an "impossible" breakage, at least two failed attempts that each teach something, a craft solution built from the failures, a cost, a kindness returned, the pull-back to the craft table, a hanging-tag end card. Write the storyboard table (shot, length, action) in `docs/STORYBOARD_EPNN.md` first. 3–5 minutes is about 18–25 shots.
2. **Scaffold.** `mkdir epNN && touch epNN/__init__.py`, copy `templates/episode_template.py` → `epNN/episode.py` and `templates/score_template.py` → `epNN/score.py`. Set `TITLE`.
3. **New sets or props** go in a new `lib/sets_<name>.py` module, modelled on `lib/sets_dawn.py`: seeded builders + pickle cache. Reuse library pieces first.
4. **Write shots** one at a time. For each:
   - walks only through `walking()`; flights only through `path()`; held props with `attach`;
   - anything dragged, lifted or dropped through `lib/physics`;
   - every lane at a real depth `z`; the camera frames the subject (medium 1.5–3.3×), not the whole set;
   - **stage every character whose position is inside the framing**, even when the shot is about someone else, and make each shot's last drawing match the next shot's first.
5. **Check while writing:**
   ```bash
   EP=epNN python3 tools/motion_audit.py shNN       # must say TOTAL 0
   EP=epNN python3 tools/visibility_audit.py shNN   # must say TOTAL 0
   EP=epNN python3 tools/frames.py shNN:0 shNN:40 shNN:80   # then Read /tmp/sheet.jpg
   EP=epNN python3 tools/strip.py shNN 30 42        # consecutive drawings, for motion
   ```
   Look at the busiest drawings, every cut (last of one shot beside first of the next) and every hand-off. Fix by changing staging, never by loosening thresholds.
6. **Sound.** In `epNN/score.py`, place cues with `S_(shot, n, sound, label=...)`; footsteps come from gait contacts, impacts from simulation events. No third-party audio.
7. **Build.** `EP=epNN python3 tools/build.py --jobs $(nproc)`. It audits every shot, renders in parallel, scores, concatenates, muxes, encodes a delivery copy and runs QA. It exits non-zero on any failure. **Never report the episode as done unless it exited 0.**
8. **Thumbnail:** `EP=epNN python3 tools/thumbnail.py shNN:n` on the payoff drawing.
9. **Docs.** Keep `docs/` current: production log (what changed and why), quality report (audit totals, QA numbers, known limits), next tasks (the next episode's recommendation, built from the sketch pinned up in the pull-back).

## Workflow: the user reports a flaw
1. Reproduce: find the shot and drawings, render them with `frames.py` / `strip.py` and look.
2. Ask **why the audits missed it**. If no check covers it, extend `motion_audit.py` or `visibility_audit.py` first. The new check must flag the current version.
3. Fix the root cause in the shared code (rig, sequencer, helper) when it is systemic, otherwise the staging of the shot.
4. Re-run both audits on **all** episodes (a shared fix can break another shot), re-render the affected shots with `tools/render.py shA shB`, rebuild the score if timing or events changed, then `build.py --no-render` to re-concat, mux and QA.
5. Add the bug to `references/lessons-learned.md` (and the project's production log): symptom, cause, fix, check.

## Exemptions (each needs a written reason)
- `VIS_EXEMPT = [(shot, first, last, 'mender'|'gull'|'boat', reason)]`: scripted entrances and exits, or a close-up that frames someone out. It never excuses `hidden` or `out-of-focus`.
- `Episode(..., pose_reset={(shot, n)})`: a deliberate pose cut. `accents=`: a deliberate whip. `impacts=`: a deliberate collision.

## Rendering cost
About 0.25–0.6 s per drawing per core; a 3-minute episode is roughly 2,200 drawings, about 10–20 minutes on 2 cores. Re-render single shots when only they changed (`tools/render.py sh07 sh08`).

## Files
```
studio/lib/       engine, setpieces, puppet, world, sequencer, direction, physics, fx, sound, sets_dawn
studio/tools/     build, render, motion_audit, visibility_audit, qa, frames, strip, thumbnail, rig_test
studio/templates/ episode_template.py, score_template.py
studio/ep01, ep02 complete episodes: shot code and scores to learn from and reuse
references/       bible, lessons learned, engine API, art direction, characters, sound, storyboard example
```
