# Ready-made places

Only the Photorealism style has these (Harish, 2026-12-25). Every other style builds new places for each Reel.

| Place | Spots | Data |
|---|---|---|
| `times_square` | crossing, west, shops, corner, island, above | about 480 MB |
| `mountains` | trail, meadow, firs, each also `_morning` | about 470 MB |

Every night the machine adds one made from a real 360-degree photo. 24 types of places take turns (malls, streets, cinemas, beaches,
places of finance...: `TYPES` in `photo_places.py`), and about every fourth place is there at night. `MENU.md` lists them, `nights.json` says which photos were tried and
why most of them are no place to film in. How that works: `photo_places.py` (picks, films, judges, saves), `photo_measure.py` (how far
away everything is) and `../scripts/photoplace.py` (filming there). It is the workflow "New place"; run it by hand with photos' ids from
polyhaven.com/hdris (commas between them) to get those very places, and `python photo_places.py remove <place>` takes one out again.
As long as a type of place has none yet, it adds three a night. Rooms full of furniture get tight spots (free radius .4 in `MENU.md`),
where the camera hardly moves.

A place is a folder here:

- `place.json`: what it is (`title`, `about`, `type`, `indoors`, `dark`), its `spots`, its light and look, and `data`, the locked file
  with the 3D models and pictures.
- `spots.jpg` (places from photos): the buddy at every spot, small, for the Reel's director.
- `<spot>.webp`: the same in full size, one picture a spot, for the Places page of the dashboard. `gallery.json` lists them all
  (`python photo_places.py menu` writes it, together with `MENU.md`). After changing a place by hand:
  `python photo_places.py pictures <place>` films its spots again and renews all of these.
- `world.py` (optional): a `World(places.World)` with what this place needs beyond the basics: people, steam, a far view.
- small files it needs for planning (`mountains/ground.json`: the height of the trail).

The data file is not on main: it is large, and some of the models in it may be used in our videos but not handed out. It is one
archive, locked with the `MUSIC_KEY` secret (the same one that locks the music) and cut into parts, in a commit of its own on the
branch `places-data`. `place.json` names that commit. `ready_places.py` in the repo root fetches and unlocks it on the machines that
need it, and only for a Reel that uses the place. Every other run of the bot never loads that branch. Never merge it into main.

## Building a place by hand

1. Build it in Blender, in metres, z up, looking along +Y. One collection per part, named with a prefix (`ts_city`, `ts_cars`,
   ...), the sky as a World, at most 2048-pixel pictures, everything packed into `place.blend` (compressed). Aim for under
   10 GB of memory while rendering and under 60 s a frame on 4 cores.
2. `curve.npy`: the film curve as a table (161 x 161 x 161 x 3, scene light from 2^-11 to 2^6.5 in log steps -> picture). Copy
   the one of an existing place to start with.
3. Write `place.json`. A spot is `mark` (x, y on the ground), `az` (the bearing the lens looks along: 0 = +Y, positive to the
   right), `view` (the bearings the lens axis may take) or `edge` (the bearings the picture's edges may show), `cam` (the box
   the lens may move in) and `room` (how far a character may walk from the mark). `behind` lists soft lights behind the lens
   that only the Reel's own characters see: `[x, y, z, width, height, red, green, blue, brightness]`. Gold needs something to
   reflect. In a sunny place `own_glare` (about 0.3) holds the sun back on the Reel's own things, or it washes out the coin's face.
   Try every spot with the buddy before you list it, with a wide and a longer lens and at the ends of its range.
4. `python ready_places.py publish photorealism/<place> <data folder> <place>-1.bin` with `MUSIC_KEY` set. It locks the folder, puts it
   on the data branch in a commit of its own and writes the `data` line of `place.json`. A new version is `<place>-2.bin`: a Reel that
   is being made keeps the one it started with.
5. Add its spots to the table in `../SKILL.md` and to `../example/spots.jpg`, and run `python photo_places.py pictures <place>`.

## Where the places come from

- Places from photos: the photos are Poly Haven's (CC0, free for any use); `source` in `place.json` names the photo and who took it. Two small
  networks measure distances in them (Depth Anything V2 small, Apache-2.0; Metric3D ViT-small, BSD-2-Clause). No AI paints anything.
- Times Square: the shapes, heights and positions of the buildings are New York City's open 3D building model (NYC DoITT);
  street furniture, cars and people are free models (Poly Haven, BlenderKit, MakeHuman). All adverts, shops and number plates
  are invented.
- Mountains: Val Calanca, Switzerland. Terrain, trees (every one of the 790,000 stands where a laser scan found it) and ground
  colours: © swisstopo (swissALTI3D, swissSURFACE3D, SWISSIMAGE). Plants, rocks and skies: Poly Haven, BlenderKit. swisstopo asks
  for its name to be shown, so the pipeline adds the `credit` line of `place.json` to the caption of a Reel that films there.
