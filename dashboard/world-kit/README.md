# World kit

Makes the pictures in `../public/world/`: the hills in four lights, the pill airship, the islands, the desk, the clouds, sun, moon and coins, the brass scale and the coin buddy.

- Needs Python with `bpy` 5.3 (Blender), `numpy`, `contourpy` and `Pillow`. Everything renders on the processor.
- The coin buddy comes from the `rxt-tiny-money-world` style: set `BUDDY_KIT` to its `scripts` folder.
- `bash all.sh` renders everything (hours). For one picture, run its line in `all.sh`, then `python3 export.py <group>`.
- Big renders go to `/tmp/rxt-world` (or `WORLD_OUT`). `export.py` writes the small `.webp` and `.avif` files the site loads, only for pictures that are newer than the ones there.
- Browsers keep the pictures for a week: after changing one, raise `V` in `../public/world.js` and `../public/isles.js`.

`studio.py` holds materials, lights and the camera, `topo.py` and `bits.py` the paper hills, trees, coins and clinic.
