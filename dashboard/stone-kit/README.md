# stone-kit

How the pictures in `dashboard/public/stone/` were made. Nothing here runs on the site; it is only needed to change a picture.
Everything is our own render (Blender 4 with Cycles, through the `bpy` Python package) or our own drawing, so there is no outside picture to license.

| Script | What it draws |
| --- | --- |
| `stone.py` | the slabs of malachite, jade and ivory: grown bands of colour with a silk sheen |
| `lux.py` | the shared studio: lights, metals, glass, the camera |
| `caps.py` | the capsule: closed, 30 pictures of it opening, 40 of its engraved ring turning |
| `plate.py`, `parts.py` | the dial, its bezel and knob, the magnifier, the small capsule for the slider, the coin (30 pictures) |
| `export.py` | turns the renders into the small `.avif` files the site loads: `slabs cap dial bits coin frame` |
| `font.py` | cuts Playfair 2.0 (SIL Open Font License, npm `@fontsource-variable/playfair`) down to `playfair-rxt.woff2` |

Run them from this folder. They write to `work/out/` and read their fonts from `work/` (static cuts of Playfair named `play-*.ttf`).
The site keeps `.avif` files for a week: when a picture changes, raise the number after `?` where it is used in `stone.css`, `stone-desk.css`, `stone.js` and `index.html`.
