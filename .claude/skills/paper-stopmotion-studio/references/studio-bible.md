# The Little Mender — Studio Bible

## The series
**The Little Mender** is a silent paper-craft stop-motion series. A tiny craftsman in a red felt coat and a blue knitted cap lives on a cardboard cliff above a torn-paper sea. When something impossible breaks, he mends it.

- **Genre:** fantasy, adventure, silent storytelling, emotional comedy.
- **Format:** episodes of 3–5 minutes. 1920×1080, 16:9, 24 fps output, with drawings held for two frames (12 fps stop-motion cadence).
- **Rules:** no dialogue, no narration, and no on-screen text apart from the hanging title tags.
- **Audience:** international. Stories must read through action, cause and effect, and music.

## What every episode has
1. **A hook in the first 10 seconds.** This is usually a macro shot of something small going wrong.
2. **A breakage that is "impossible"**, such as the moon, a star, the tide, a shadow or the sun.
3. **At least two failed attempts.** Each failure teaches the mender something, and the solution is built from what failed.
4. **A clever practical solution** made from craft materials such as thread, thimbles, spools, matchsticks, needles, glue and tape.
5. **A cost or touch of vulnerability.** In EP01 this is the pricked finger and his body being too light to lift the moon.
6. **A gift or kindness returned.** In EP01 the gull he mended comes back to help.
7. **A pull-back reveal** of the miniature set on a craft table. This is the series signature, and the sketches on the studio wall tease the next episode.
8. **A hanging-tag end card.**

## Recurring world
- **The cliff and cottage**, a fence of red-headed matchsticks, the spool of red thread, the lantern, the ladder, and a brass hook on a wooden rail where the sky hangs.
- **The gull** is a white paper gull with a red-thread knot on its wing. It was the mender's first patient and is now his friend and helper.
- **Red thread** is the visual signature: everything the mender fixes keeps a visible red stitch.

## Production approach
We build the production tools while making real films, not before. Every episode should leave the library a little richer: new rigs, materials, sets and sound instruments. See `NEXT_TASKS.md`.

## Folder map
```
lib/engine.py      materials, cut/torn paper pieces, compositor, DOF, shadows, glows, film finish
lib/setpieces.py   sky, sea, cliff, cottage, fence, moon, stars, lantern, title tags
lib/puppet.py      Mender rig v2 (knees, face replacements, detachable cap), paper gull rig
lib/fx.py          tissue-paper mist, dust motes, sparkles
lib/world.py       asset library + world assembly (state -> items) + rendering helpers
lib/sound.py       synthesized instruments and foley
lib/sequencer.py   Episode class: shot table, pose continuity, prop re-attachment, autofocus
lib/direction.py   walking(), path(), info_of(), lantern/winch helpers, set landmarks
lib/physics.py     cliff terrain, RopeSim, rope wrapping, penetration tests
lib/sets_dawn.py   EP02 dawn set: sun, crack, frost, boat, scarf, repair props
epNN/episode.py    shot functions + SHOTS table (+ VIS_EXEMPT, ACCENTS, IMPACTS)
epNN/score.py      sound design, score and cue sheet
tools/             build.py, render.py, motion_audit.py, visibility_audit.py, qa.py, frames.py, strip.py, thumbnail.py
docs/              per-project bibles, logs, reports
out/epNN/          shots, soundtrack, cue sheet, audits, QA, storyboards, final mp4
```

## Motion, staging and visibility rules (enforced in code by the audits)
1. **No foot skating.** Every walk or run must use `walking()` / `gait()`, never a plain lerp of x. Feet in contact with the ground stay planted.
2. **No snaps.** All keeper poses pass through `episode.state()`. If a pose changes faster than the joint limits allow, it is spread across in-between drawings.
3. **Props follow hands.** Anything held must carry `attach='front'` or `'back'`, or `lantern['attach']`, or `st['spool_attach']`.
4. **Things move along smooth paths.** Use `path(n, [(n, x, y), ...])` for flying and travelling objects. Facing must match the direction of travel.
5. **No pop-ins.** Characters and objects enter and exit through the frame edges or the door.
6. **Accents and impacts are explicit.** Deliberate whips, snaps and collisions must be listed in `tools/motion_audit.py` (`ACCENTS` and `IMPACTS`), so every exception is on the record.
7. **The render gate.** `tools/render.py` runs the motion audit first and stops if a shot fails. `--force` is allowed only with a written reason in `QUALITY_REPORT.md`.
8. **The set is solid.** Bodies that touch the set (the moon, the gull, props, ropes) must not pass through the cliff or the ground. Anything that is dragged, lifted, swung or dropped is driven by `lib/physics.py` (`RopeSim`, or a kinematic path checked with `circle_penetration`), never by a free-hand curve. The audit's `collision` check enforces this.
9. **Supports stay visible.** A character resting on something (a perch, a post, a ledge) must rest on something that isn't covered by another object in that shot. The audit's `occlusion` check enforces this.
10. **Sound comes from events.** Impacts, scrapes and footsteps are triggered from simulation or gait events, not typed-in times.
11. **The character is always seen.** In every drawing where the Mender or the gull is in the shot, at least 60% (Mender) / 45% (gull) of the silhouette must be visible. Puppet parts layer inside a narrow band (`order ± 0.03`), so a leg can never slip behind a wave row or a fence. `tools/visibility_audit.py` flags `hidden`.
12. **The character is always sharp.** Depth-of-field blur on the subject must stay under 1.2 px (Mender) / 2.0 px (gull). Every character, prop and set piece carries a real depth `z` (sea lane `SEA_Z = 1.3`), and the sequencer's autofocus racks focus to the Mender in medium and close shots. A carried prop takes the depth of whoever holds it. The audit flags `out-of-focus`.
13. **Nobody leaves the frame by accident.** `offscreen` / `cut-off` are errors unless the episode declares the moment in `VIS_EXEMPT` as `(shot, first, last, who, reason)`: a scripted entrance, exit or a close-up that frames someone out. An exemption without a reason stops the audit. `hidden` and `out-of-focus` can never be exempted. A character who is not in the framing is simply not placed.
14. **Nobody vanishes between cuts.** If a character (or the boat) is at a place at the end of one shot and at the same place at the start of the next, every shot in between that frames that place must draw him. A character is staged in every shot whose framing covers where he is, even if the shot is "about" someone else. `visibility_audit.py` flags `missing` (cannot be exempted for convenience; a declared reason is required).
15. **Render gate.** `tools/render.py` refuses to render a shot while either the motion audit or the visibility audit reports anything in it.
