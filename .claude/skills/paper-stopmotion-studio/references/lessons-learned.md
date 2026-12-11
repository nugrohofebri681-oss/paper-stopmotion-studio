# Lessons learned: every bug the creator found, and the check that now catches it

Each row was a real defect in a delivered cut. The fix is systemic, never a one-off nudge, and each fix comes with an audit check so the bug cannot come back. When you add a new kind of shot, ask which of these it could reintroduce.

## Motion (tools/motion_audit.py)
| Symptom seen on screen | Root cause | Permanent fix | Check |
|---|---|---|---|
| Feet slide on the ground during walks and runs | The body moved at constant speed whatever the legs did | `gait()` planted-foot solver: the hip follows the stance foot, and the cycle rate is capped (walk ≤ 1.45 rad per drawing, run ≤ 2.25). Keep walks near 10 world units per drawing | `skate`, `pop` (hip accel) |
| Limbs snap 100–150° in one drawing | Shots switched straight from one pose to the next | Pose continuity layer in `Episode.state()`: per-joint rate limits (`POSE_LIMITS`). An intentional cut is declared in `pose_reset` | `snap` |
| Held prop lags or jumps off the hand | The prop was placed from the raw pose, but the hand was smoothed | Every held prop carries `attach='front'/'back'/'neck'/'mouth'` and the sequencer re-attaches it after smoothing | `pop` on props |
| Gull flies backwards or turns on corners | Facing hard-coded; paths with corners | `path()` Catmull-Rom through timed keys; `f` from the sign of dx | `moonwalk` |
| Things appear mid-frame | Spawned inside the frame | Enter through a frame edge or the door | `pop-in` |
| Character teleports at a segment boundary | Segment end ≠ next segment start | Derive the next segment's start from the previous end | `pop` |
| Face features slide against the head | Each part had its own jitter | One boil key per puppet | visual |
| Footsteps don't match the feet | Fixed rhythm in the score | Footsteps from `gait_contacts()` | — |

## Contact with the set (motion_audit `collision`, `occlusion`)
| Symptom | Root cause | Fix | Check |
|---|---|---|---|
| The moon passes through the ground while being lifted | Hand-drawn curve that did not know the cliff is solid | Anything dragged, lifted, swung or dropped is simulated with `physics.RopeSim` (terrain, pulley corner, buoyancy) or a kinematic path checked with `circle_penetration` | `collision` |
| A rope goes through the cliff face | Straight line between anchors | `physics.rope_points()` wraps around protruding rock | `collision` on lines |
| A perched gull seems to sit on the moon | Its post was covered by another body | Perch only on supports that stay visible | `occlusion` |
| The boat hidden by the waves | Placed on the wave row baseline, not the torn edge | `float_on_wave()` / `wave_surface()` | visual + `hidden` |

## Visibility and focus (tools/visibility_audit.py)
| Symptom | Root cause | Fix | Check |
|---|---|---|---|
| Character "disappears" behind the sea or a fence | Puppet part order offsets spanned ±3 layers, so a leg slipped between set layers | Parts layer inside `order ± 0.03` (offsets ×0.01) | `hidden` (Mender < 60 % visible, gull < 45 %) |
| Character out of focus | The camera focused at the set's depth while the character stood at z = 0 | Every lane has a real depth (e.g. `SEA_Z = 1.3` for the boat, ladder, oar and gull at sea); autofocus racks to the Mender for zoom ≥ 1.2; carried props take the holder's z | `out-of-focus` (> 1.2 px Mender, > 2.0 px gull). Cannot be exempted |
| Gull crosses the Mender's face | Take-off path drawn straight across him | Paths go away from the subject, never across | `hidden` |
| Character placed outside the framing | Leftover staging from a wider shot | A character not in the framing is not placed | `offscreen` |
| **The Mender vanishes while the gull brings him the lantern, then pops back at the cut** (EP02 sh13) | The shot staged only the gull. When the camera followed it back over the sea, the boat and the Mender should have been in frame but were never drawn. The old audits only checked characters that *were* drawn | Stage every character in every shot whose framing covers where he is, even when the shot is "about" someone else. Make the end of a shot match the start of the next | `missing` (compares positions before and after the shot with the framing) |

## Look and grade (visual review with tools/frames.py)
- Night-blue clouds in daylight → clouds are re-lit by the colour state (`cloud_tint`).
- The crouch did not read → real squat angles (thigh +78/70, knee +132/124) with forward lean.
- Unreadable macro crack, coarse frost → render the macro at full size and look before the full render.
- Wide shots make the character tiny → frame the subject (medium 1.5–3.3×); wides only for establishing.

## Process lessons
1. **Never claim done without running the gates.** `tools/build.py` exits non-zero if any audit or QA check fails. Deliver only files it finished.
2. **Look at frames before every full render**: the busiest moments, the cuts (last drawing of one shot next to the first of the next), and every hand-off of a prop between characters.
3. **When the creator reports a flaw, ask "why didn't the audit catch it?"** and extend the audit before fixing the shot. The new check must reproduce the bug (it should flag the old version), then pass after the fix.
4. **Exemptions need reasons.** `VIS_EXEMPT`, `ACCENTS`, `IMPACTS` and `pose_reset` are records of deliberate choices, not escape hatches.
5. **Re-render only what changed**, but rebuild the score when timing or events change, then re-concat, re-mux and re-run QA.
