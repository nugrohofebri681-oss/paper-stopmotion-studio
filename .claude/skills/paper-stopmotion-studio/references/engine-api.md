# Engine API (studio/lib)

World units: the set is about 2400 × 1300 units, ground line `GROUND = 700`. Screen = 1920 × 1080. Camera `Cam(cx, cy, zoom, focus=z, dofk=k)` maps a world point to `W/2 + (x - cx)·zoom`. Depth blur on a piece = `dofk · |z − focus| · zoom` px.

## A shot
```python
def shNN(n):                       # n = drawing index (12 per second, each held 2 frames)
    t = START_T['shNN'] + n / D    # episode time, drives waves, sway, flicker
    st = default_state(t)          # or your own world builder (EP02: dawn_world)
    st['keeper'] = kw              # the Mender, kwargs of mender_items (below)
    st['gull'] = dict(...)         # the gull, kwargs of gull_items
    st['extra'].append(Item(...))  # anything else
    return st, Cam(...), dict(vig=0.5, exposure=1.04), shake_px
```
Register it in `SHOTS = [(name, drawings, fn, description), ...]`; `fn=None` + `special={name: frame_fn}` for a fully custom frame (studio pull-back, end card). `EP = Episode(SHOTS, special, pose_reset, accents, impacts)`, then export `START_T, TOTAL_T, FN, POSE_RESET, ACCENTS, IMPACTS, state, frame, smoothed_poses`, plus `TITLE` and `VIS_EXEMPT`.

## State dict (default_state)
| Key | Meaning |
|---|---|
| `t` | time in seconds |
| `amb` | ambient RGB multiplier (night ≈ 0.33,0.37,0.56; bright ≈ 0.97) |
| `moon` | dict x, y, rot, state ('whole'/'torn'/'stitched'), stitches, glow, bright, z=2.2, order=10, wet, scale |
| `hang_thread`, `hook_rot` | the moon's red thread to the brass hook |
| `keeper` | Mender kwargs, or None |
| `gull` | gull kwargs, or None |
| `lantern` | dict x, y, lit, order, rot, col, attach |
| `door`, `window` | cottage door open 0..1, window light 0..1 |
| `ladder` | ('house',) or a custom tuple (name, foot, top, order, z) |
| `mist`, `wave_boost`, `stars_lit`, `stars_op`, `star_over`, `cloud_tint`, `spool_pos` | atmosphere and set state |
| `extra` | list of extra `Item`s |
| `glows` | list of (x, y, radius, rgb, strength, parallax) additive lights |
| `bodies`, `body_pts` | collision discs / outlines the motion audit checks |
| `focus_lock` | set True to stop autofocus for a deliberate rack |

## Item fields
`Item(sprite, x, y, rot, scale, flip, z, order, shadow, shk, tint, op, emis, par, boil, key, sx)`; lines via `L(pts, width, color, **same)`.
- `order` = layering (higher is in front). A puppet's parts stay within `order ± 0.03`.
- `z` = depth for DOF and parallax. Give every lane a real depth.
- `key` = identity: 'm' Mender, 'g' gull, 'boat', … The audits find subjects by key.
- `boil` = hand-placed jitter per drawing (0.15–0.3 for puppets, 0 for locked set pieces).
- `attach` = 'front'/'back'/'neck'/'mouth' for props carried by the Mender.
- `emis=True` for self-lit things (moon, sun, lantern, gold thread).

## The Mender — `mender_items` kwargs
`x, y (feet), f (facing ±1), scale (0.72 canonical), order, key='m', z, lean, tilt, look=(dx,dy), sit, crouch, hop, bob, walk, run, phase, stride, armF, armB, thighF, kneeF, thighB, kneeB, eyes ('auto','open','half','closed','wide','happy'), brow ('neutral','up','worried','angry','sad','focus'), mouth ('line','smile','frown','wobble','o','grin','yawn'), cap ('on' or off), cap_tilt, tint`.
- `M(x, f, **kw)`: a standing pose on the ground.
- `walking(n, n0, n1, x0, x1, 'walk'|'run', **face)`: planted-foot gait, registers footsteps.
- `info_of(st, n)` → `hands['front'/'back']`, `head`, `neck`, `mouth`, `shoulder`, `footF/footB`, `angles`.
- `arm_for(vector, f, lean)` → arm angle that points the hand along a vector; `reach(kw, n, target, 'armF')` pattern in EP02.

## The gull — `gull_items` kwargs
`x, y, f, scale (0.75–0.8), flap (phase, e.g. n·1.8), perched, mended=True (red knot), broken, order, key='g', z, head_bob, wing_angle, beak_open`. `ginfo_of(st, n)['beak']` gives the beak point for carrying things.

## Motion helpers
- `path(n, [(n0, x, y), (n1, x, y), ...])` → (pos, vel): smooth timed path.
- `seg(n, a, b)` → 0..1 clamp; `ease`, `eio` (ease in-out); `lerp(a, b, u)`.
- `flight(tip, target, u, arc)`: thrown object arc.
- `wave_surface(i, x, t)`, `float_on_wave(i, x, t)`: sit on the torn sea edge.
- `physics.RopeSim(...)`: rope + body with terrain, pulley and buoyancy; `rope_points()` wraps a rope around rock; `circle_penetration(c, r)` / `point_depth(p)` for contact checks.

## Building new assets
`engine.piece(polys, texture, edge='cut'|'torn', seed, bevel, post=...)` makes a paper sprite with edges, bevel and texture. Textures: `tex_paper`, `tex_painted`, `tex_fabric`, `tex_wood`, `tex_brass`, `tex_flat`. Post-processes: `post_pencil`, `post_glue`, `post_stitch` (red running stitch). Seed every builder so assets are deterministic, and cache them (`lib/world.load_assets`, `lib/sets_dawn.dawn_assets` pattern: pickle under `assets_cache/`, rebuilt automatically when missing).

## Effects and finish
`fx.mist_items`, `fx.motes`, `fx.sparkles`; glows through `st['glows']`; film finish via the shot's finish dict: `vig`, `exposure`, plus grain and flicker applied by `engine.finish`.

## Sound (lib/sound.py)
Everything is synthesized: `music_box(midi)`, `pizz`, `pad(chord, dur)`, `bell(f)`, `ks`, `tap`, `click`, `thud`, `crumple`, `rustle`, `whoosh`, `creak`, `reverb`. Place with `put(buffer, t, sound, gain, pan)`; in a score use `S_(shot, n, sound, label=...)` so cues follow the picture. 48 kHz stereo.
