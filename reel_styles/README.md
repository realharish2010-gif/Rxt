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
---
```

- `styles.json` holds the default style and **Rotate** (`"rotate": true, "rotation": [ids]`). The dashboard's **Styles** page sets both.
- A `sample.mp4` in a style's folder is shown on its card on the dashboard. A `poster.jpg` (one frame, about 540x960) is shown on the card as a still until the clip is played.
- A Reel's style: the one picked on **New post**, else the slot's style on **Slots**, else the next style in the rotation when Rotate is on, else the default.
- Blender styles are made by `reels_blender.py`. How a Blender scene has to work so the pipeline
  can preview and render it on many machines is in `PIPELINE.md` (every Blender style gets it).
- Add a style here in the repo, or with **+ Add style** on the dashboard (a SKILL.md, a skill
  folder or a .zip / .skill file).
