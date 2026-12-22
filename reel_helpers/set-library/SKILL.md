---
name: Set library
description: Real scanned objects, photographed surfaces, skies, building fronts and vegetation, so every place in every style looks rich and never like plain boxes. Used by every Reel.
scope: all
---

# Set library: build places out of real things

184 scanned objects, 83 photographed surfaces and 19 photographed skies live in this folder. Every style uses them **in its own colours**: `setlib` reads the style and treats them to match (full colour and worn in Cinematic Real, dulled to grey for Coin Noir so only gold keeps its colour, neon-lit in Coin City, loud in Retro TV, simplified into paint in Inked Cutout, bright in the web 3D world). So use them freely; you don't need to make them fit.

**The rule: a flat plain-coloured box, wall or floor is never final.** Every surface the camera sees gets a real surface, every place is furnished with real objects, and only things the library lacks are modelled by hand (with library surfaces on them, bevelled edges and real thickness). Make visuals look better: when a shot looks empty, flat or artificial, fix the set before you render.

## Blender: `import setlib as L`
Already on the path in every Blender style. Units are metres, z up; the camera looks along +y, so things face -y at `rz=0`.

**Whole places in one call** (then add the story's own hero props):
- `L.lane(width, y0, y1, walls=, tints=, floors=(3, 5), lit=.35, ground="shops"|"doors"|"windows", paving=, wet=, kind="lane"|"market"|"homes", end=, seed=, lamps=, leaves=)`: a street running away from the camera, real house fronts on both sides, a kerb full of life, a clear middle for the buddy.
- `L.building(x, y, bays=, floors=, rz=, tint=, wall=, lit=, ground=, seed=)`: one real house front, 3 m a bay and a floor, with deep windows, lit rooms, shutters, air conditioners and pipes.
- `L.shell(width, depth, height, wall=(id, tint), floor=(id, tint), wainscot=, window=(x, z, w, h), view_=sky id, blinds=, beams=)`: an empty finished room (window reveal, sill, skirting, cornice, ceiling, the world outside) to furnish.
- `L.sky(id, strength, light=, rot=)`: a photographed sky or place that lights the set, shows in reflections and is the view. `L.view(id, loc, size)`: the real view beyond a window or door.

**Things**
- `L.prop(id, loc, rz=0, s=1, h=None, w=None, tint=None)`: a scanned object standing on `loc`. `L.on(furniture, dx, dy)` finds the point on top of it for the next one; `L.size(id)`.
- `L.shelf(loc, kind, rz)`: a shelf full of real things. `L.row(ids, a, b)`: things along a counter or wall. `L.scatter(ids, (x0, x1, y0, y1), n, keep=[(x, y, r)])`: on the floor, clear of the subject.
- `L.car(loc, rz, col, kind="hatch"|"sedan"|"van"|"taxi", lights=None|"on")`: returns a pivot to keyframe.
- `L.tree(loc, h, col)`, `L.bush(loc, r)`, `L.grass(area, density, h)`, `L.dry_leaves(area, n)`: real separate leaves and blades.
- `L.surface(id, size=2.0, tint=None, wet=0, dirt=0, relief=1, coat=0, sheen=0, coords="world"|"object")`: a photographed material for any object or batch, always at true scale. Use `coords="object"` on anything that moves.

**Cost.** Copies of a prop share one mesh, so repeats are nearly free. A place with 60 to 150 props renders as fast as a plain one; what costs time is many real lamps, rain, haze and glass. Put trees with 7,000 leaves near and `leaves=1500` far away.

**Compose, don't pile.** Three layers in every shot: something near the lens, the subject with clean space round its face, and a deep background. Group props the way people leave them (a chair pulled out, a bag against a wall), one hero prop per place, big calm shapes behind the text. Vary `seed`, walls, tints, paving, time of day and furniture between places and between Reels; never reuse the examples as they are.

## Web 3D: `const L = await import('/reel3d/setlib.js')`
The same library for Three.js, in the style's bright colours: see `reel3d/DIRECTOR.md`, "Cinematography and places".

## What is in it (ids, with width x depth x height in metres)
- **home**: `Sofa_01` 1.6x0.7x0.8, `sofa_02` 1.8x0.8x0.7, `sofa_03` 2.7x0.9x1.1, `ArmChair_01` 0.8x0.8x1.1, `modern_arm_chair_01` 0.8x1.0x1.0, `mid_century_lounge_chair` 1.0x1.2x1.2, `CoffeeTable_01` 1.5x1.0x0.5, `modern_coffee_table_01` 0.6x1.2x0.4, `WoodenTable_01` 1.8x0.7x0.5, `dining_table` 2.3x1.4x0.9, `dining_chair_02` 0.4x0.6x1.0, `painted_wooden_chair_01` 0.4x0.5x1.0, `painted_wooden_cabinet` 1.2x0.6x1.2, `ClassicConsole_01` 1.5x0.6x0.9, `drawer_cabinet` 1.1x0.5x1.9, `old_bed_frame` 0.9x2.0x1.2, `vintage_day_bed` 2.0x0.9x1.1, `potted_plant_01` 0.6x0.6x1.4, `potted_plant_02` 0.7x0.7x0.8, `potted_plant_04` 0.2x0.2x0.3, `pachira_aquatica_01` 1.1x1.0x1.9, `anthurium_botany_01` 0.9x1.1x0.5, `Television_01` 0.6x0.5x0.5, `television_02` 0.4x0.3x0.4, `ceiling_fan` 1.5x1.5x0.5, `hanging_picture_frame_01` 0.6x0.0x0.8, `hanging_picture_frame_02` 0.8x0.0x0.5, `hanging_picture_frame_03` 0.4x0.0x0.5, `fancy_picture_frame_01` 0.6x0.0x0.5, `fancy_picture_frame_02` 0.7x0.1x0.8, `standing_picture_frame_01` 0.1x0.2x0.2, `ornate_mirror_01` 0.5x0.0x0.7, `wall_clock` 0.3x0.0x0.3, `mantel_clock_01` 0.3x0.1x0.2, `alarm_clock_01` 0.1x0.1x0.2, `desk_lamp_arm_01` 0.2x0.6x0.9, `modern_ceiling_lamp_01` 0.4x0.4x1.0, `wicker_basket_01` 0.4x0.3x0.1, `throw_pillows_01` 0.9x0.5x0.5, `book_encyclopedia_set_01` 0.6x0.2x0.2, `side_table_01` 0.6x0.5x0.6, `wooden_bookshelf_worn` 1.4x0.6x2.1, `painted_wooden_shelves` 0.5x0.4x1.1, `tea_set_01` 0.9x0.5x0.2, `brass_diya_lantern` 0.1x0.1x0.4, `brass_pot_01` 0.3x0.3x0.3, `brass_vase_01` 0.2x0.2x0.7, `brass_vase_02` 0.2x0.2x0.5, `brass_goblets` 0.5x0.3x0.3, `ceramic_vase_01` 0.2x0.2x0.4, `ceramic_vase_03` 0.1x0.1x0.4, `carved_wooden_elephant` 0.1x0.1x0.1, `vintage_suitcase` 0.7x0.2x0.6, `vintage_telephone_wall_clock` 0.3x0.2x0.5, `vintage_grandfather_clock_01` 0.6x0.4x2.2, `Chandelier_01` 0.7x0.8x0.8, `Ottoman_01` 0.9x0.6x0.6, `Rockingchair_01` 0.7x0.8x1.0, `wooden_stool_01` 0.4x0.4x0.4, `marble_bust_01` 0.3x0.3x0.5, `treasure_chest` 1.0x0.5x0.6, `round_wooden_table_01` 1.4x1.4x1.0, `Shelf_01` 1.0x0.3x2.1, `lantern_chandelier_01` 0.6x0.6x0.9, `rubber_duck_toy` 0.2x0.3x0.3, `Ukulele_01` 0.2x0.1x0.5
- **kitchen**: `electric_stove` 0.5x0.6x0.9, `pot_enamel_01` 0.3x0.2x0.2, `brass_pan_01` 0.2x0.5x0.1, `jug_01` 0.3x0.2x0.2, `metal_jug` 0.2x0.2x0.3, `wooden_bowl_01` 0.3x0.3x0.1, `wooden_cutting_board` 0.5x0.2x0.0, `vintage_electric_kettle` 0.3x0.2x0.3, `plastic_thermos` 0.1x0.1x0.3, `vintage_microwave` 1.1x0.7x0.5, `small_lpg_tank` 0.4x0.4x0.6, `plastic_bottle_gallon` 0.2x0.1x0.3, `food_apple_01` 0.1x0.1x0.1, `food_lime_01` 0.1x0.1x0.1, `yellow_onion` 0.1x0.1x0.1, `bananas` 0.6x0.2x0.2, `food_pomegranate_01` 0.1x0.1x0.1, `plastic_broom` 0.4x0.6x1.2, `wooden_bucket_01` 0.4x0.3x0.6, `plastic_container` 0.9x0.6x0.4
- **office**: `metal_office_desk` 2.0x0.9x0.8, `SchoolDesk_01` 0.7x0.5x0.9, `SchoolChair_01` 0.6x0.7x1.0, `classic_laptop` 0.7x0.5x0.5, `binder_notebook` 0.6x0.2x0.0, `clipboard` 0.2x0.3x0.0, `office_notepads` 1.1x0.7x0.0, `stationery_supplies` 0.3x0.1x0.2, `steel_frame_shelves_01` 1.1x0.5x2.1, `steel_frame_shelves_02` 0.6x0.5x2.1, `modern_wooden_cabinet` 2.4x0.5x0.7, `mounted_fluorescent_lights` 0.9x0.0x0.0, `metal_trash_can` 0.8x0.5x0.9, `hanging_industrial_lamp` 0.6x0.6x1.4, `magnifying_glass_01` 0.1x0.0x0.3, `round_spectacles` 0.2x0.1x0.0, `vintage_pocket_watch` 0.1x0.0x0.1, `standing_chalkboard_01` 0.9x0.8x1.5, `GothicCabinet_01` 1.7x1.1x2.4
- **shop**: `CashRegister_01` 0.6x0.6x0.6, `wooden_crate_01` 0.8x0.4x0.3, `wooden_crate_02` 0.5x1.2x0.5, `plastic_crate_02` 0.5x0.4x0.3, `cardboard_box_01` 0.4x0.5x0.3, `wooden_display_shelves_01` 0.4x1.1x1.6, `worn_metal_rack` 0.9x0.6x1.9, `CoffeeCart_01` 2.2x1.1x1.7, `can_rusted` 0.1x0.1x0.2, `oil_tin` 0.1x0.2x0.2, `wicker_basket_02` 0.3x0.3x0.2, `hand_truck` 0.6x0.7x1.4, `bar_chair_round_01` 0.5x0.5x0.8, `croissant` 0.2x0.1x0.1, `football` 0.5x0.2x0.2
- **street**: `exterior_aircon_unit` 0.8x0.4x0.9, `fire_hydrant` 0.3x0.3x0.8, `street_lamp_01` 0.7x0.4x3.9, `street_lamp_02` 0.4x0.8x1.7, `power_box_01` 0.5x0.4x0.5, `utility_box_01` 0.5x0.4x1.1, `utility_box_02` 0.9x0.4x1.1, `security_camera_01` 0.2x0.6x0.3, `plastic_monobloc_chair_01` 0.6x0.6x0.9, `trashbag` 0.5x0.5x0.6, `Barrel_01` 0.6x0.6x0.9, `barrel_03` 0.6x0.6x0.9, `concrete_road_barrier` 1.5x0.6x0.8, `covered_car` 1.8x4.4x1.4, `rollershutter_door` 1.1x0.3x2.4, `rollershutter_window_01` 2.1x0.3x1.9, `painted_wooden_bench` 1.2x0.5x0.9, `old_tyre` 0.6x0.2x0.6, `water_manhole_cover` 0.7x0.7x0.1, `planter_box_01` 0.9x0.4x0.4, `planter_box_02` 1.3x0.5x0.5, `planter_pot_clay` 0.3x0.3x0.2, `industrial_wall_lamp` 0.3x0.1x0.4, `industrial_wall_sconce` 0.1x0.3x0.3, `caged_hanging_light` 1.2x0.3x0.8, `outdoor_table_chair_set_01` 0.7x1.7x0.9, `wooden_ladder` 1.0x0.5x1.3, `metal_stool_01` 0.4x0.4x0.9, `garden_hose_wall_mounted_01` 0.5x0.2x0.6, `watering_can_metal_01` 0.2x0.5x0.2, `Lantern_01` 0.1x0.1x0.3, `wooden_barrels_01` 0.7x0.7x0.9, `large_iron_gate` 3.0x0.1x2.9, `electric_pole` 1.2x0.9x6.1
- **garage**: `metal_tool_chest` 0.7x0.4x0.7, `metal_toolbox` 0.4x0.3x0.3, `tool_cart` 1.3x0.8x1.0, `metal_jerrycan` 0.3x0.2x0.5, `ladder_sectioned_01` 0.7x0.2x2.1, `bench_vice_01` 0.2x0.4x0.3
- **studio**: `boombox` 0.7x0.2x0.5, `cassette_player` 0.1x0.0x0.2, `portable_cassette_player` 0.2x0.0x0.1, `vintage_video_camera` 0.1x0.1x0.1, `Camera_01` 0.2x0.3x0.1, `Megaphone_01` 0.4x0.2x0.3, `filmstrip_projector_8mm` 0.3x0.6x0.3, `flood_lights` 0.8x1.3x1.8, `projector_screen` 1.1x0.9x1.8, `BarberShopChair_01` 0.8x1.3x1.5
- **nature**: `shrub_03` 0.2x0.2x0.4, `shrub_04` 0.6x0.1x0.2, `fern_02` 0.6x0.6x0.3, `rock_moss_set_01` 8.0x6.9x1.8, `stone_01` 0.1x0.1x0.1, `namaqualand_boulder_02` 2.5x1.2x0.9, `dry_branches_medium_01` 1.1x1.3x0.3
- **facade**: `bay_window_large` 3.0x0.4x3.0, `bay_window_double` 3.0x0.4x3.0, `bay_window_small` 3.0x0.3x3.0, `bay_wall` 3.0x0.0x3.0, `bay_door` 3.0x0.4x3.0, `bay_crown` 3.0x0.4x0.8, `bay_band` 3.0x0.0x0.5

`bay_*` are the house-front parts `L.building` uses. Pictures and signs in the library carry no brand or readable text; check any object you frame close anyway.

**Surfaces**
- **brick**: `red_brick_03`, `brick_wall_10`, `worn_brick_wall`, `painted_brick`, `whitewashed_brick`, `rough_plaster_brick_02`
- **plaster**: `white_plaster_02`, `beige_wall_001`, `worn_plaster_wall`, `painted_plaster_wall`, `yellow_plaster`, `damaged_plaster`, `peeling_painted_wall`, `worn_cracked_plaster`
- **concrete**: `concrete_floor_worn_001`, `concrete_wall_008`, `brushed_concrete`, `rough_concrete`, `concrete_tiles_02`, `concrete_slab_wall`
- **asphalt**: `asphalt_02`, `asphalt_04`, `worn_asphalt`
- **paving**: `cobblestone_floor_08`, `concrete_pavement`, `pavement_02`, `herringbone_pavement`, `patterned_cobblestone`, `brick_pavement_02`, `red_brick_pavers`
- **tile**: `floor_tiles_06`, `large_floor_tiles_02`, `terrazzo_tiles`, `marble_01`, `square_tiled_wall`, `long_white_tiles`, `marble_tiles`, `interior_tiles`, `checkered_pavement_tiles`, `terracotta_floor_tiles`
- **wood**: `wood_table_001`, `wood_floor_worn`, `dark_wood`, `wood_table_worn`, `oak_veneer_01`, `herringbone_parquet`, `weathered_brown_planks`, `wooden_garage_door`, `plywood`, `black_painted_planks`, `wood_peeling_paint_weathered`
- **metal**: `rusty_painted_metal`, `metal_plate`, `worn_corrugated_iron`, `painted_metal_shutter`, `blue_metal_plate`, `green_metal_rust`, `rusty_metal_02`
- **fabric**: `velour_velvet`, `fabric_pattern_05`, `fabric_pattern_07`, `rough_linen`, `denim_fabric`, `dirty_carpet`, `poly_wool_herringbone`, `brown_leather`, `waffle_pique_cotton`
- **ground**: `dirt`, `gravel_floor`, `forest_ground_04`, `brown_mud_leaves_01`, `grass_path_2`, `leafy_grass`, `coast_sand_01`, `red_laterite_soil_stones`, `rocky_terrain_02`
- **roof**: `clay_roof_tiles_02`, `grey_roof_tiles_02`, `corrugated_iron_02`
- **stone**: `rock_wall_08`, `stone_block_wall`, `castle_brick_07`, `large_sandstone_blocks`

**Skies**
- **day**: `kloofendal_48d_partly_cloudy_puresky`, `wide_street_01`
- **overcast**: `kloofendal_overcast_puresky`
- **sunset**: `belfast_sunset_puresky`, `the_sky_is_on_fire`, `urban_street_04`
- **dawn**: `kiara_1_dawn`
- **night**: `cobblestone_street_night`, `dikhololo_night`, `shanghai_bund`, `potsdamer_platz`, `modern_buildings_night`
- **interior**: `lebombo`, `brown_photostudio_02`, `comfy_cafe`, `hotel_room`, `machine_shop_02`
- **studio**: `studio_small_09`, `cinema_hall`

Everything comes from Poly Haven (polyhaven.com) and is CC0: free to use, no credit needed. `scripts/build_library.py` is how it was made (not needed for a Reel; never download anything while making one).
