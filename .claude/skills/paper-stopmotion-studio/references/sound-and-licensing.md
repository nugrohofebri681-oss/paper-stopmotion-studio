# Sound Assets and Licensing — EP01

## Licensing
**All audio in EP01 is original and synthesized in code by this studio** (`lib/sound.py`, `ep01/score.py`). No samples, loops, sound libraries, or third-party music are used, so no third-party licences apply. The fonts used for the title tags (Liberation Serif Italic, or DejaVu Serif as a fallback) are SIL OFL / free-licence fonts. The score is an original composition: a music-box theme in D major.

## Instruments and foley (`lib/sound.py`)
| Function | What it is | Used for |
|---|---|---|
| `music_box(midi)` | Inharmonic comb partials with a pluck click | Main theme, one note per stitch, idea stings |
| `pizz(midi)` | Karplus-Strong plucked string | Footsteps, comic beats, cranking rhythm |
| `pad(chord)` | Detuned sines with a low-pass and gentle tremolo | Harmony, swells |
| `bell(f)` | Inharmonic brass/glass partials | Clinks, star chimes, the hook |
| `ks(f)` | Raw Karplus-Strong string | Thread tension, twangs, snaps |
| `creak()` | Pulse train through a band-pass | Card and wood creaks, thread tension, doors |
| `tap()` | Short damped sine plus a noise click | Footsteps on card, wood knocks |
| `click()` | Band-passed impulse | Ratchet, gear clicks, light switch |
| `rustle()` | Modulated band-passed noise | Paper and cloth movement, wing flaps |
| `crumple()` | Clustered paper crackles | Splash, the moon grinding on the cliff |
| `whoosh()` | Swept band-pass noise | Casts, falls, throws |
| `thud()` | Low pitch-drop sine plus noise | Cardboard impacts |
| `reverb()` | Synthetic exponential-noise impulse response | Room (sound effects) and hall (music) |

The gull's call (`gull_call` in `score.py`) is a short FM chirp. It is a non-verbal animal sound, not dialogue.

## Mix
Three stems are summed: ambience (room tone plus paper-sea swells driven by per-shot levels), sound effects (small-room reverb) and music (hall reverb). A soft tanh limiter is applied at the end.

QA measured shot-level RMS between -14 dB and -32 dB. That spread is a deliberate dynamic range: the macro tension shots are quiet and the climaxes are loud.

## Files
- `out/ep01/ep01_soundtrack.wav`: 48 kHz stereo, 16-bit, 198.67 s.
- `out/ep01/ep01_cues.json`: labelled sync cues as (time, shot, drawing, label). The same list is reproduced in `docs/STORYBOARD.md`.
- Every cue is placed by `(shot, drawing)`, so changing a shot's length in `episode.SHOTS` re-syncs the audio automatically when you run `ep01/score.py` again.

## EP02 — The Cracked Sun
All audio is again original and synthesized (`ep02/score.py`, `lib/sound.py`). No samples or third-party music were used.

**New sound design**
- Cold wind gusts and frost ticking. Both scale with a per-shot "coldness" curve.
- Frost crunch on every footstep (generated from gait contacts).
- Teeth chattering and breath.
- Tape tearing and peeling.
- Sticky glue dabs, ice freezing, and tapping the ice.
- Paper folding (rustle, crease and press).
- Oar strokes synced to the rowing phase.
- Drips as the ice thaws and the frost melts.
- A bell glissando when the thread turns gold.

**Score:** the theme in D minor for the cold morning. Every gold stitch rings a rising music-box note, and the full D-major theme plays at sunrise.

**Files:** `out/ep02/ep02_soundtrack.wav` (185.0 s) and `out/ep02/ep02_cues.json`.
