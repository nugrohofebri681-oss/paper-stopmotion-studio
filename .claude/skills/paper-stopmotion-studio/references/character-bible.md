# Character Bible

## The Mender (puppet rig v2, `lib/puppet.py`)
- **Proportions** (unscaled units, standing height about 100): legs 30 (thigh 15.5, shin 15 plus boot), coat 50, head radius 15, knitted cap with a long tail and a pompom.
- **Scale:** 0.72 is the canonical world scale. Use the same scale in every shot.
- **Costume:**
  - Rust felt coat with a cream running stitch down the front and a stitched pocket.
  - A blue patch on the hem (he mends himself too).
  - Two brass buttons and a brass thimble on his belt.
  - Brown boots, a blue knitted cap, a tuft of brown hair, and rosy cheeks.
- **Joints:** split pins at the hips, knees, shoulders and neck.
- **Replacement faces:**
  - Eyes: open, half, closed, wide, happy.
  - Brows: neutral, up, worried, angry, sad, focus.
  - Mouths: line, smile, frown, wobble, o, grin, yawn.
  - He blinks automatically about every 4 seconds.
- **Cap:** detachable. It can be placed anywhere in the world, as in the cap-snag gag in EP01.
- **Gaits:**
  - Walk: knee bends only during the swing phase, and the hip bobs.
  - Run: longer stride with more lean.
  - Crouch, sit and dangle, each with explicit thigh and knee angles.
- **Personality:** diligent, gentle, quick to frown and quicker to try again. He is proud of small repairs and never gives up on a broken thing. His tells are a determined brow when he decides, a happy squint when it works, and a sad droop when he fails.
- **Rules:** he never speaks, and his emotions must read from the brows, eyes and body. Every repair he makes leaves visible red thread.

## The Gull (`build_gull`, `gull_items`)
- White paper body, grey tail and wingtips, an orange beak with a red spot, and orange legs.
- Two wings: a back wing that is tinted darker, and a front wing that can be swapped for the broken-wing version.
- After EP01 there is a **red-thread knot on its front wing**. Keep this knot in every future appearance.
- **Role:** his first patient in EP01, then a loyal helper that carries the line, loops it over the hook, and settles on his cap.

## The Moon
- A cream paper disc, 140 units in radius, with torn-paper craters, a shaded crescent and a punched hole with a red thread loop.
- **States:** whole, torn (a zig-zag tear with lifted fibres), stitched (seven red X stitches). Its glow follows its health.
- **Continuity:** from EP01 on, the moon keeps its stitched scar.

## Additions in EP02
- **Winter costume:** a mustard knitted scarf with a red-stitched hem. The tail flutters behind him. It is drawn with `sets_dawn.scarf_items` and follows the neck.
- **Cold acting:**
  - A breath puff every 20 drawings.
  - A ±0.6 unit shiver.
  - Hugging himself (`armF≈62`, `armB≈58`, forward lean).
  - Chattering is carried in the sound.
- **Crouch** is a real squat: `crouch=0.75` plus a forward lean of about 16°.
- **The gull** can ride on his shoulder (scale 0.8), carry the lantern in its beak, and work the winch crank.
- **The sun** (EP02 on): a gold paper disc with two ray rings. From EP02 on it carries a **gold kintsugi seam**, and that seam is permanent continuity.
