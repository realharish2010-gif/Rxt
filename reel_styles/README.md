# Reel visual styles

How a Reel **looks**. Each folder is one style, written as a Claude skill: `SKILL.md` plus any
scripts, fonts or other files it needs. Claude still makes every Reel from scratch; the style
only decides the look. Harish's rule: **a style holds visuals only**, nothing about the story,
the content or what the Reel says. That lives in the helper skills (`reel_helpers/`).

`SKILL.md` front matter:

```
---
name: Tiny Money World        # the name on the dashboard
description: one line on the look
engine: blender               # blender (default) or web3d (the old Three.js Reels)
look: Realistic               # optional: the name of this look, when a style has two
look_of: coin-noir            # optional, on the second look only: the folder of the style it belongs to
---
```

- **Adaptive Cinematic** (`adaptive-cinematic`; Harish, 2026-12-23) has no look of its own: it chooses one per Reel from the trend (block game,
  drawn, photo-real, doodle, ...) and is the style of the Viral Trend genre. Its look engine is `scripts/adapt.py`.
- **Photorealism** (`photorealism`; Harish, 2026-12-25) is the only style that films in **ready-made places**, built once in extreme
  detail: Times Square and a mountain valley so far. Every other style builds new places for each Reel. How a place is stored,
  fetched and added: `photorealism/places/README.md` and `ready_places.py`.
- A heavy style can say so in its front matter: `machines` (up to 18, normally 16), `part_minutes` (how long one machine may take),
  `render_minutes` (the whole render) and `stills: together` (all previews in one start, when loading takes longer than drawing).
- `styles.json` holds the default style and **Rotate** (`"rotate": true, "rotation": [ids]`). The dashboard's **Styles** page sets both.
- **Two looks of one style.** Cinematic Real, Coin Noir, 3D Coin City, Retro 90s TV and Inked Cutout Diorama each come as
  **Realistic** (`cinematic-real`, `coin-noir`, `coin-city`, `retro-tv`, `inked-cutout`) and **Cartoonised** (the same id with
  `-cartoon`, `look_of:` the first). They are one card on the Styles page, with a switch. `styles.json`
  `"looks": {"coin-city": "coin-city-cartoon"}` says which one is in use (none named: the style's own folder). The default,
  Rotate and the styles per genre follow the switch; New post, Slots and a remake can name either look.
- A `sample.mp4` in a style's folder is shown on its card on the dashboard. A `poster.jpg` (one frame, about 540x960) is shown on the card as a still until the clip is played.
- A Reel's style: the one picked on **New post**, else the slot's style on **Slots**, else the next style in the rotation when Rotate is on, else the default.
- Blender styles are made by `reels_blender.py`. How a Blender scene has to work so the pipeline
  can preview and render it on many machines is in `PIPELINE.md` (every Blender style gets it).
- Add a style here in the repo, or with **+ Add style** on the dashboard (a SKILL.md, a skill
  folder or a .zip / .skill file).
