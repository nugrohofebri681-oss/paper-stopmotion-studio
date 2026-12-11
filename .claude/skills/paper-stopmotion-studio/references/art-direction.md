# Art Direction

## Look
- **Paper craft first:** every surface is a real-looking material.
  - Cream mould-made paper for the moon.
  - Painted cardboard with vertical brush streaks for the cliff.
  - Torn blue papers with white fibrous edges for the sea.
  - Felt and knitted fabric for costume.
  - Matchsticks for the fence.
  - Wood grain for the rail, ladder and spool.
  - Brass for the hook, buttons and lantern.
- **Visible making:** cut edges carry a slight dark rim, and torn edges show white paper fibres. Small details sell the handmade feel: glue blotches, pencil construction lines, a compass point on the moon, masking tape on the sky backdrop, stitched seams.
- **Layered depth:** every piece casts a soft shadow onto what sits behind it. The light comes from the top left, so shadows fall to the bottom right. Distance shows through depth of field, not haze.
- **Avoid:** glossy or plastic surfaces, smooth CGI gradients, lens flares, particle storms, and symmetric "perfect" compositions.

## Palette
| Role | Colour |
|---|---|
| Night sky | Indigo card (40,50,92), lighter toward the horizon |
| Sea | Six blues, from far (88,112,158) to near (20,37,76) |
| Moon | Cream (242,229,196) with tan craters |
| Mender | Coat rust (166,70,48), cap denim (58,92,136), skin (238,208,174) |
| Accent | Thread red (168,44,40). Use it sparingly, because it is the series signature |
| Practical lights | Lantern and window warm amber (255,196,110); starlight cool (196,222,255) |

## Lighting
- **Moonlit scenes** use near-neutral ambient light.
- **Moon lost:** the ambient drops to blue-dark (0.33, 0.37, 0.56). The lantern, the window and the glowing moon become the key lights.
- **Light as story:** the moon is self-luminous. It dims when wet or torn and brightens with each stitch. Stars relight one by one as it climbs.
- **Film finish:** light vignette, gentle filmic shoulder, about 1.2% exposure flicker per drawing, and fine grain.

## Camera
- Miniature cinematography: macro inserts at 5–7× zoom with shallow depth of field and bokeh stars, medium shots at 2.5–3.3×, and wides at 0.9–1.0×.
- Camera moves are slow, eased, and stepped at 12 fps, as if the camera were on a motion-control rig.
- Small camera shakes (1.5–2 px for two drawings) mark impacts: a snap, the moon landing, the rod cracking.
- Each sequence mixes framings: macro, POV, high wide, medium, insert close-up and reveal.

## Motion
- Animate on twos: 12 drawings per second, each held for two frames.
- Moving puppet pieces get a "boil" of about ±0.2 px per drawing, as if each part were placed by hand. Set pieces stay locked.
- Use replacement faces for expression rather than smooth blends.

## Colour script (since EP02)
Every scene's light is a blend of named states: `NIGHT`, `COLD` (blue morning with frost), `ROSE` (dawn) and `DAY`. Each state sets:
- Sky backdrop weights (night card, dawn card, day card).
- Ambient tint.
- Frost amount.
- Mist.
- Star visibility.
- Exposure.

Story beats move between states. In EP02: night → rose (rising) → back to cold (the sun cracks) → slowly to rose (each gold stitch) → day (sunrise).

Practical lights stay self-luminous: the moon, the sun, the lantern, the window.

Clouds are the same paper pieces re-lit: indigo by night, white paper by day.
