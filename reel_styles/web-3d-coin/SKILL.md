---
name: 3D Coin (web)
description: The current Reels: a gold coin buddy in a bright Three.js 3D world, rendered in a browser. Retired once the Blender styles are ready.
engine: web3d
---

# 3D Coin (web)

The Reels the bot has made since 2026-11-30. This style does not use Blender: Claude writes a
Three.js `scene.js` and the browser renderer (`reels3d.py`) films it.

Its whole playbook, look and story together, is `reel3d/DIRECTOR.md`, with the toolbox in
`reel3d/kit.js`, `reel3d/world.js`, `reel3d/toons.js` and `reel3d/blocks.js`. It stays as it is
until the Blender styles replace it.

It is filmed like every other style (`reel_helpers/cinematography/SKILL.md`): several places and a
real shot list, with the Three.js tools `reel3d/cine.js` and `reel3d/places.js` (see DIRECTOR.md). Places are built from the set library
(`reel3d/setlib.js`: scanned props, photographed surfaces, house fronts, trees and real skies in this
style's bright colours), never from plain coloured boxes.
