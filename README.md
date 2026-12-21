# TFTD Godot 4.6 (C++ GDExtension)

A 3D, dynamically lit version of the *X-COM: Terror from the Deep* Battlescape, built on Godot 4.6 and C++20.
It reads the original game files from your own installation. No game assets are included here, and none may be committed.

## Build

1. Get `godot-cpp` (tested with commit `7d69bf214ce5f4bd2a75ce9047f606bdd536e679`):
   ```bash
   git clone https://github.com/godotengine/godot-cpp.git thirdparty/godot-cpp
   git -C thirdparty/godot-cpp checkout 7d69bf214ce5f4bd2a75ce9047f606bdd536e679
   ```
2. Build the extension. It is written straight to `project/bin/`, so close the game first:
   ```bash
   cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DGODOTCPP_API_VERSION=4.6
   cmake --build build -j
   ```
3. Open `project/project.godot` in Godot 4.6, open `scenes/main.tscn`, and set **Tftd Root** on `TftdMapNode`
   to the folder that contains `GEODATA/`, `MAPS/` and `TERRAIN/`.

## Geoscape

Started without arguments the game opens on a main menu: a new game or a saved one on the Geoscape, or a battle on
its own as before (started with battle arguments it goes straight into the battle). The Geoscape shows the globe
painted from the game's own world map and textures, day and night, the clock at the game's six speeds, a base, a
craft that can be sent to an alien crash site, and the battle that follows and the way back. It is a framework: much
is a stand-in for now. See `docs/geoscape.md`.

**Bases** on the Geoscape opens the base screens, with the game's pictures read from the player's own game files
in the game's layout and colours, our own frames, buttons and letters drawn crisp at full size and the game's pictures
(backgrounds, the base's pieces) kept sharp: the base itself in 3D on the sea bed (its rooms from our own Blender
models, or stand-ins until they are made; real-looking deep water; a click flies in to a room to see its staff at
work), Base Information, the aquanauts, equipping craft (crew and load, handed to the battle), building facilities by the
game's rules, purchase and sale, and research and manufacture as screens only. The main menu is drawn the same way.
See `docs/base_operations.md`.

## Battlefields

The game starts `scenes/battle.tscn`: 4 x 4 map blocks of 10 x 10 tiles, put together by `src/game/battlefield.cpp` from a
seed (**Battle Seed**, 0 = another one every time). The squad of eight starts aboard the Triton; half of the aliens are in and around
their sub (`UFO01` to `UFO04`), the others at route nodes elsewhere. An alien sub uses the tile sets
`BLANKS`, `UEXT2`, `UEXT3`, `UINT1`, `UINT2`, `UINT3`, in this order.
The Triton is one model (`src/mesh/triton_model.cpp`, shown by `tftd_map_craft.cpp`, painted by `shaders/triton.gdshader`) in place of
its tile pictures; the rules keep using its tiles. The player sees it in full from the start, as in the original.
**Craft** on the map node chooses how it is shown: `original` draws it from the player's game files, with the steps of its
tile solids drawn out into slopes and its colours blended when the map is loaded (`src/mesh/craft_smooth.cpp`; nothing is
stored); `triton` is the model built in code. `generated` builds any of the squad's craft from the rules alone (collision layers, standing heights, doors, windows) in the project's own colours. `squad_craft` on the map node picks which of the squad's craft the battle uses, by the name of its map file (`TRITON`, `HAMMER`, `LEVIATH`). Units stand on the craft at the height the game files give each part.
Or another hull for the same floor plan: `petrel` is a transport sub of our own design,
sculpted in Blender to what the rules block and carry on each tile (`tools/blender/petrel.py` writes `meshes/craft/petrel.bin`; painted by `shaders/craft.gdshader`).
`scenes/main.tscn` is the same with a single map block (**Map Name**); most tests use it.

Doors (`src/game/doors.cpp`) open when somebody walks through, for the TU in their record, and let sight and shots through.
Sliding doors close when a side ends its turn, unless somebody stands in them; hinged ones stay open. The rules switch at once; for the eye the leaf moves (`src/bridge/tftd_map_door_anim.cpp`): the part of the shut record's model the open one lacks slides into the wall or jamb, drops into the deck, rolls up into its header, parts on its seam (the sub's inner door) or swings on the hinge the open model shows, cut where it goes into the wall, with a puff of bubbles under water. `set_door_motion_hold(f)` holds every moving door at `f` of its way, for pictures.

## Map textures

The 32 x 40 pixel tile pictures are enlarged eight times in memory when a map loads (`src/mesh/tile_art.cpp`): dithering
is smoothed, edges are followed. `shaders/terrain.gdshader` cuts the painted light and shade in as relief, adds fine grain
and lets natural ground run on across tile borders. How rough or shiny a surface is depends on its terrain set
(`surface_of`). **Enhanced textures** in the battle panel switches back to the original pixels (`tftd_fog.gdshader`).

The alien subs' parts modelled in Blender (`UEXT*`, `UINT*`) are worn as the game's pictures of them are
(`shaders/terrain_worn.gdshader`, set up in `src/bridge/tftd_map_terrain_models.cpp`): not one spotless colour per
material, but mottled a palette step darker or lighter in voxel-sized checks (the pictures' pixel), each tile's plate a
little off in tone, brown runs down the hull, grime at the foot, in seams and at plate ends, rims and rivets lit
unevenly, the deck polished where it is walked and dark at its edges, the roof's pale plates dithered khaki-grey, and
silt on the hull's foot under water. Every change is a step along the colour's own hue (gold to brown, teal to navy,
grey to khaki): no rust, no photographs. Far off the checks blend to their average, so nothing shimmers. Glowing paint,
glass, screens and lamps are left as they are. One strength for all: **Wear** on `TftdMapNode` (0 plain .. 1, default
0.65), or `-- --wear=A` (subtle, 0.35), `B` (medium, 0.65), `C` (strong, 1.0), `0` or a number on the command line
(`scripts/map_loader.gd`). With **Enhanced textures** off the models are plain too.

## Battle controls

A bar along the bottom (`scripts/battle_controller.gd`): the selected aquanaut with time units and health, the action for the next click (Move, Snap, Aimed or Launch; keys 1 2 3), previous and next aquanaut (Shift+Tab, Tab), Centre (C), the view level (Q, E) and End Turn. Over it one button per aquanaut with a health strip. The view scrolls when the mouse reaches an edge of the screen (Shift: faster), as do W A S D; it eases in and out, and the pointer is kept inside the window while it has focus so the edge is always there. The tile under the mouse is marked with a wire box and the selected unit with the game's bobbing arrow over its head (`scripts/selection_marker.gd`); the cursor box turns red while a click shoots. Sound, music and the enhanced sound and textures are under Options in the top right corner. When the game files are found, the battle screen shows the game's own panel instead, small and in the middle: the same layout as the game's (`UFOGRAPH/ICONS.BDY`), every plate, button, window, counter and glyph in the same place and of the same size, in its colours (the olive metal, lavender buttons with engraved navy glyphs, the windows dark red-brown on land and near black under water), but redrawn as the project's own smooth art at the size of the screen (`scripts/hud_art.gd`: shaded rounded shapes, bevels and glyphs drawn from numbers measured in the game's 320 x 56 panel units, so it is sharp at any size; nothing of the game's picture is used). **Original panel art** under Options shows the game's own picture instead (read from the game files as the screen is built, never stored, enlarged four times with the edges kept by Scale2x). The buttons are where the game has them: aquanaut and view up and down a level, map (M), the aquanaut's sheet (I), kneel (K; 4 TUs down, 8 up, 15 % steadier aim, a lower target), centre, next and next-and-done, all levels, options, end turn, abort (those aboard the craft return), and the time units kept back for a shot or for kneeling. The panel follows the game's own click areas and rules (worked out from a decompile of the game, which is kept outside the project): whole button cells; the chosen time-unit reserve and the kneel reserve (tall button right of the reserves) light up; the tall button on the left gives away the rest of the time units on a right-click only; standing up by the button costs 6 TUs (8 when it comes before a walk); view up and down go round past the top and bottom; Next picks the nearest aquanaut not yet visited in the round; Centre also shows the aquanaut's level; a click on the name or bars opens the sheet; the time-unit and health bars show the most as an outline and what is left filled in, in the game's colours (shaded and smooth over the new art). Energy and morale are not kept, so their bars stay empty. There is no auto shot and nobody carries anything but a weapon, so that button is dark and the sheet is no inventory. Options has a switch back to the bar.

## Units and weapons

25 unit types: the aquanauts (men and women on CC0 bodies), the aliens and the two SWS tanks are made by Blender scripts (`tools/blender/creatures`, see `project/meshes/README.md`; the older sculptures in code, `src/mesh/unit_sculpt*.cpp`, only step in if a mesh file is missing), the people and the zombie are made from CC0 bodies. They are listed in `src/game/unit_types.h`.
**Alien Race** and **Xcom Armour** on `TftdMapNode` choose who fights:
`AQUA`, `GILLMAN`, `LOBSTER`, `TASOTHS`, `CALCIN`, `DEEPONE`, `TENTAC`, `BIODRON`, `ZOMBIE`, `HALLUCIN`, `TRISCEN`,
`XARQUID` and `TDXCOM_0`, `TDXCOM_1`, `TDXCOM_2`, `TANK01` (Coelacanth with gas cannon),
`TANK01S` and `TANK01P` (Displacer with sonic oscillator or pulse wave torpedoes; it swims).
A squad alternates men and women (`TDXCOM_0F`, `_1F`, `_2F`) with four skin and hair colours each (`LOOKS` in `unit_types.h`).
Above water (map depth 0, the port and island terror sites) the squad fights without helmets: the same units drawn from
`tdxcom_0l`, `_0fl`, `_1l`, `_1fl`, `_2l`, `_2fl` (`create_unit("TDXCOM_0L")` and so on), after the inventory pictures,
which show the head bare; the original's battle sprites keep the helmet on everywhere.
Hallucinoid, Triscene, Xarquid and the tanks stand on 2 x 2 tiles. A soldier wounded by a Tentaculat rises as a zombie,
and a killed zombie releases a Tentaculat. Civilians (`CIVIL_1`, `CIVIL_1T`, `CIVIL_2`, `CIVIL_2F`) exist but are not placed in battles yet.
Weapon strength, accuracy and TU costs are in `src/game/weapon_types.h`. The Calcinite only fights hand to hand; the Deep One has a built-in arcing shot (drawn curved, but still tested as a straight line).
Every blow by hand has its own animation, keyed in `src/bridge/tftd_unit_strike.cpp`, and its effect lands when the blade does (`shot_effects.gd`, the hurt and the wince timed to it): the vibro blade is a drill, its point driven in and held there juddering while it bores (sparks and a churn of bubbles and silt, or sparks and smoke in air; a miss skids off), the thermic lance is driven in and held while its point burns (the water boils off it; sparks in air), the heavy lance is rammed in with both hands; the tazer is jabbed on and held while arcs crackle from its electrode over the victim, who shudders; the Calcinite snaps both claws down, the zombie lurches and grabs, the Tentaculat rears and lashes, the Hallucinoid slams down with its weight. The drill's motor (whining up, grinding under load, whining out), the tazer's crackle and the burning are made in code (`strike_sound.gd`).
The Displacer's torpedo is steered over up to nine waypoints and explodes (`src/game/blast.h`): the blast gets weaker with
every tile and in every wall, hurts friend and foe, and breaks terrain. Terrain is as hard as in the original
(`src/game/terrain_damage.h`, [docs/original_terrain_damage.md](docs/original_terrain_damage.md)): a part breaks at twice its
armour, a shot does 50 to 150 % of its power to it, high explosive shells, bolts and grenades burst with radius power / 20
and the blast stays on its level; an exploding part goes off when a shot breaks it, not a blast. Ammunition is not counted, and weapons that only
work underwater also work on land so far.
The other weapons and items get their models from your own game files at load time.

Sound effects are read from `SOUND/SAMPLE.CAT` in your own game folder when the game runs. Which number belongs to which
weapon and unit is in `weapon_types.h` and `unit_types.h`. In the inventory a clip loaded plays the game's sound 45 and
any other item put down 44; unloading is silent, as are the aliens loading their own weapons (`docs/original_sounds.md`).
The 8-bit, 11 kHz originals are cleaned up in memory (`tftd_sound_enhance.cpp`: clicks, clipping, hiss, missing highs);
**Enhanced sound** in the battle panel switches back to the untouched originals.

Buttons click as the game's do (`docs/original_button_sounds.md`, worked out from a decompile of the game): on the
strategy screens a text button plays the game's sound 120 when the left button goes down on it (the right button
does nothing) and a window opening with the zoom plays 98; the Geoscape's side menu, time and globe buttons, list rows
and arrows, the base map and the whole battle (panel, its windows, the inventory) stay silent, as in the game.
`scripts/ui_click.gd` does it for any screen: `UiClick.hook(button)`, `UiClick.hook_all(screen)`, or
`UiClick.click(self)` / `UiClick.window_open(self)` for buttons drawn by hand.

## Music

The battle tunes are the original ones, note for note: they are read from `SOUND/GM.CAT` in your own game folder
(`tftd_music.cpp`; as in OpenXcom's reading of the file, controller 0 changes the tempo of all tracks to twice its value in
beats a minute, which puts the land tune's brass calls at 154 a minute, and program 7E ends a track) and played by recorded orchestral instruments while the battle starts (about 5 seconds in the background;
tune 18 under water, 19 on land). `tftd_music_synth.cpp` mixes them into a hall and also synthesizes the instruments without
recordings: the choir voice, the glass pad and the piano. The recordings are in `project/sounds/orchestra.bin` (27 MB), made by
`tools/make_orchestra.py`; without that file everything is synthesized. **Music** in the battle panel switches it off.

## Items and the inventory

The items are the game's, read from `GEODATA/OBDATA.DAT` and named from `GEODATA/ENGLISH2.DAT` as the battle starts
(`src/game/items.cpp`): sizes, weights, clips and which weapon takes them, the time units and accuracy of each shot.
Aquanauts start with a loaded Gauss Rifle, two spare clips and a Magna Blast Grenade on the belt; the aliens that carry
a weapon have a loaded Sonic-Blasta and a spare clip, and load it again when it runs dry. A shot needs a weapon in hand
with rounds in it and uses one; an empty clip is thrown away. The dead drop what they carry where they fall, and their
body lies there as an item.

The inventory (the panel's inventory button, or I) is laid out as the game's: its cells, its buttons
(`UFOGRAPH/TAC01.BDY`) and the aquanaut's figure (`UFOGRAPH/MAN_*.BDY`), and the game's time units for moving an item
from one place to another, 15 for loading a clip (put it on the weapon in a hand) and 8 for unloading (hold the weapon,
both hands free, click the button under OK). As in OpenXcom, alike items on the ground are stacked with a count. The
panel's hand boxes show what each hand holds, with the rounds left. A click on a hand box offers what can be done
with what it holds: the weapon's shots, priming a grenade (half the full time units; a timed grenade is given a number
of turns and goes off at the end of the turn it runs out, a proximity grenade is armed and goes off when somebody comes
onto or next to it where it lies) and throwing (a quarter of the time units; the reach falls with the weight, a throw
may go astray, and the item sinks to the floor where it comes down). Under water nothing can be thrown by arm, so the aquanauts wear a pulse glove: the
free hand is held out toward the target and a palm-mounted hydro-jet fires a slug of water behind the item, which
shoots off in a trail of bubbles, is slowed by the water and sinks the last bit (`scripts/pulse_sound.gd` makes its
sound). Above water the hand comes up and the item arcs over. Items on the ground are drawn lying there, the one
with the game's highest drawing priority on each tile, where the squad has seen.

The items are modelled in Blender, each by a script of its own (`tools/blender/items/models/NN_name.py`, NN the
number of its picture in `UNITS/BIGOBS.PCK`, built from the small kit in `kit.py`), in the coordinates of the game's
32x48 picture so that a render lies where the picture lies. The first time the game runs with Blender installed it
starts `tools/blender/items/render_items.py` in the background, which renders each item's inventory picture and writes
its model into `cache/items`; a new `RENDER_STAMP` in `scripts/item_pictures.gd` renders them again. The same models are
held in the soldiers' and aliens' hands, fired from (the muzzle and grip where the picture has them) and lie on the
ground. Until they are rendered, or without Blender, the game's own pictures and models made from them are used. The
corpses' pictures are the units' own models lying where they fell, rendered by the game as a battle starts.

## Terrain modelled in Blender

Terrain parts can be modelled in Blender, one script for each of the game's MCD records
(`tools/blender/terrain/models/SET/NN_name.py`, built from `tools/blender/terrain/kit.py` in tile coordinates), and
built into `cache/terrain/models` by `tools/blender/terrain/render_terrain.py`, which also draws each one from the
game's own view and scale to set beside the game's picture. The map draws a part's model on every tile that has the
part, shown once the tile has been seen; its shape from the picture stays for picking, and
damage swaps it for its broken record as before. Parts without a model are drawn from their pictures; a door's open record is drawn from its model though nothing of it is solid (the jamb or leaf end a sliding
door leaves, the sill it ran on), as the game draws its open picture. Modelled so
far: the alien subs (UEXT2, UEXT3, UINT1, UINT2, UINT3; their three invisible pieces have no model) and the Triton
(TRITON: its hull is modelled whole in `models/TRITON/_hull.py` and each hull piece is that model cut to its tile, so
the slices join; the deck, doors, seats and consoles are pieces of their own), and the other two craft that carry a
squad, the Hammerhead (HAMMER) and the Leviathan (LEVIATH), built the same way. The craft is drawn this way by default
(`craft = "blender"` on the map, or `-- --craft=triton` for the Triton built in code). **Ship** on the map node, or
`-- --ship=hammerhead` / `--ship=leviathan` / `--ship=triton`, chooses which craft brought the squad.

The two interceptors, the Barracuda and the Manta, never carry a squad, so the battle has no map for them; they are
modelled at their real size in metres for the base's sub pens by `tools/blender/craft` (one script each,
`Barracuda.py` and `Manta.py`, on `craft_kit.py`), built into the git-ignored `cache/base/models/Craft_<TYPE>.glb` by
`blender -b --factory-startup --python tools/blender/craft/build_craft.py -- cache/base/models` (add `BARRACUDA` or
`MANTA` for one of them, `render=DIR` for pictures of each to set beside the UFOpaedia's). The base shows them beside
the other three at one scale (`docs/base_operations.md`, "The craft in its pen").

## Wounds, winces and doors

Fatal wounds follow the original (`docs/original_damage.md`): only the squad's people get them, from damage that got
through and did not kill, 1 to 3 at once on the part of the body the shot struck (head, torso, an arm, a leg, from how
far down and on which side it hit). Each costs 1 health at the start of every turn, a leg wound a tenth of the time
units, a head or arm wound a tenth of the aim; the unit's sheet lists them. Under water a cloud of blood leaves the
wounded part (`scripts/blood_cloud.gd`). There is no medi-kit yet.
A unit winces when a shot passes close by (not at thrown things or blasts), and one that dies on one knee tips over
from there. A door opening plays the game's sound (46 sliding, 47 hinged). **Options** has two switches for trying
things out: unlimited time units and a squad that takes no damage.
A walk stops on the tile where an alien first comes into view, as in the game: it looks round after every step and,
while turning to set off, after every eighth of the turn; an alien the squad already has in view stops nobody. An
aquanaut who sees an alien for the first time shakes a raised fist at it about one time in four
(`src/bridge/tftd_unit_gesture.cpp`); it costs nothing, moves nothing and gives way to any order.

With the view on a level nothing above it is drawn, so, as in the game, nothing of the map covers a unit from above
(`src/bridge/tftd_map_unit_front.cpp`). A unit stands on a rock or weed, and on a part drawn by its Blender model, at the height the rules give it (the part's
terrain level), not on the seabed under a rock whose picture is drawn higher; the game draws a unit after its own
tile's object, so the parts of a bush, weed or rock on its own tile in front of it are set back behind it in depth
(`shaders/unit_front.gdshaderinc`; not yet for parts drawn by their Blender models); a model that reaches above its level's top (a wall stretched up to the roof of
the level above, the Triton's aerial) is cut there while its level is on show; and a unit one sees stepping up or
down a level takes the view with it, as in the game, so it is never hidden with its level.

## Sight

What the squad sees of the map follows the game's own rules (`src/game/line_of_sight.cpp`, `look_round`; the rules
and where they were found in `docs/original_sight.md`): each aquanaut looks along lines across the 90 degrees about
his facing, 21 tiles straight on and 14 on the slant, until a wall or an object marked to stop sight; fences, windows,
crates and coral that do not stop it hide nothing. Other levels are seen through gaps in the floors and open water,
out ahead; moving the view a level up or down has the selected aquanaut look that way, as in the game. The light plays
no part (the dark only hides units). Each tile keeps the game's three marks, its west wall, its north wall and its
floor with the rest, and once seen stays seen, drawn in full however long ago. A part not seen is drawn black
(`shaders/terrain_seen.gdshaderinc`; a part modelled in Blender too, not left out),
so a wall seen only from its far side stays black until its tile's floor is
seen, unless it is a door. The craft's blocks and a tile round them start seen. `tests/sight_probe.gd` sets these
rules against the rays to each tile's middle that were used before and takes pictures of where they differ most.

## Light

As in the game (`src/bridge/tftd_map_light.cpp`, worked out from a decompile of the game kept outside the project):
every tile has a shade, from 0 (full light) to 16 (dark). The overall light comes from the local time the craft
lands at, as the game's geoscape sets it: full day from about 6:45 am to 5:15 pm, full night from 7:15 pm to
4:45 am, and four half-hour steps of twilight between; under a floor it is 4 shades darker. At night every living
aquanaut lights the tiles around, one shade darker for each tile away out to 15, through every level; so do lit tiles
and chemical flares lying on the ground. Aliens carry no light. Darkness hides: an aquanaut does not see anybody more
than about 9 tiles away on a tile darker than shade 9; the aliens see in the dark. The battle's local time follows
its seed, or `battle_hour` and `battle_minute` on the map; the turn line shows it.
Alien gear shines (`src/bridge/tftd_map_glow.cpp`, a table of the sets' records and why; `scripts/terrain_glow.gd`):
consoles, screens, power sources and lamps in the alien subs, colonies and ship glow where their pictures are lit,
screens flickering and power sources slowly pulsing, and the brighter ones throw a soft, short coloured light on the
floor and walls of their own level, by day a little and at night strongly; at most 24 lights, nearby ones sharing one,
the rest glowing in the shader alone. A light shows once its tile has been seen and goes out when the part is
destroyed. This is for the eye only: what lights tiles for sight is the original's rule above (an MCD light source on
a floor or an object, whatever its strength).

## Controls

| Control | Action |
|---|---|
| Left-click | Select a soldier or walk to a tile, as in the game (no path is drawn; Options can show it). A tile out of reach is walked toward until the time units (less those reserved) run out; with no way there at all the soldier goes to the reachable tile nearest to it. Choosing another soldier puts the weapon down. An aquanaut stops on the tile where an alien comes into view, also when it is turning to the next tile |
| Click on the weapon hand | Choose a shot (with its accuracy and TUs); a left-click on somebody seen fires it, and it stays chosen for the next one until a right-click |
| Ctrl + left-click while aiming | Fire at a tile with nobody seen on it (the ground, a wall) |
| Red numbered boxes, right edge | One for each alien the selected aquanaut sees; a click looks at it |
| Left-click after choosing Launch (Displacer with torpedoes) | Set the next waypoint, with Shift one level higher; the Launch button at the top right (or a second click on the last waypoint) sends it |
| Right-click | Turn the selected soldier; while aiming put the weapon down; in Launch mode take back the last waypoint |
| Cursor | The game's own: a red box on the level on show (as in the game, a raised view puts it in mid-water, where fliers can go), flashing yellow over somebody (a unit catches it by its body only where nothing drawn is in front of it, so not through the Triton's roof; a closed door of that level in front catches it on the near side, not on the tile behind; walls keep the game's floor plane: `docs/original_movement.md`), with the game's purple dotted box on every level under it down to the bottom, so the stack tells how high up it is; while aiming its crosshair (from `UFOGRAPH/CURSOR.PCK`, read at run time), red over nobody, a turning yellow one over somebody |
| Climbing | Show the level above (E or the panel) and click the top of the ledge; a click on the top of anything as tall as a level means the tile above it, as in OpenXcom. Unlike the original, the Triton's roof can be climbed from the seabed up its east wing (`docs/original_movement.md`) |
| V (or Options) | Switch between the game's own view and the free view. The game's own view (the default) is fixed as in the game: from the south-east, 30 degrees down, flat (orthographic), with a tile 32 pixels across and 16 deep and a level 24 high on the game's 320x200 screen, which is fitted to the window (all of it shows, a little more on the longer side). It stays on the level on show, as the game does. The free view turns and zooms |
| Right-drag, mouse wheel | Orbit, zoom (free view only) |
| W A S D (Shift: faster) | Pan |
| Q / E or Page Down / Page Up | Hide / show upper levels |

## Tests

Each script runs the real game and prints its findings:
```bash
godot --path project --script ../tests/autoplay.gd -- <screenshot-prefix> <random-seed>
```
`autoplay.gd` plays a battle on all 13 coral maps and ends with `FAILS=0` when no rule was broken.

| Script | Checks |
|---|---|
| `movement_and_turns.gd -- <map> <screenshot-prefix>` | Path rules on all maps, then walks and turns by mouse click |
| `visibility_and_combat.gd -- <screenshot-prefix>` | Fog, line of sight, shooting, destruction |
| `picking_and_chunks.gd` | Tile picking against real ray hits, stale chunks after destruction |
| `picking_sub.gd` | In an alien sub: pointing at a closed door picks the tile before it, never the one behind (both views; doors drawn by their model, the hull's entrance among them, checked against the drawn meshes on four subs and again once shut); tiles hidden behind a wall stay reachable; a move behind a closed door walks through it |
| `picking_roof.gd` | On the Triton's roof and from its wing: the roof tile under the mouse is picked around the aquanaut (both views, checked against the drawn meshes); the squad in the cabin below is not caught through the roof; a body still picks its unit |
| `mesh_performance.gd -- <screenshot-prefix>` | Vertex count, rebuild time, reference pictures |
| `unit_models.gd -- <screenshot-prefix>` | The aquanaut and aquatoid models from the original viewing angle |
| `battlefield.gd` | Twelve battlefields: same seed, same field; places, ways to the enemy, the doors of the Triton, a battle |
| `sight_probe.gd -- <picture-prefix> [tag]` | The squad's look round against the game's rules (90 degrees, reach, its own tile, seen stays seen, looking up) on the sea bed and two ports, how it differs from the earlier rays, and pictures of the worst places |
| `spotting.gd` | A walk stops where an alien comes into view: straight, diagonal, on turning to set off, through a door just opened, an alien seen again; the fist-shaking gesture |
| `nothing_overhead.gd` | With the view on a unit's level nothing is drawn over it that the game would not draw: on every tile one can stand on, every level, five maps and both craft models, no rock or weed hangs over the body, nothing above the level's top is in front of it, no model of the level reaches above its top; a unit walking up a level (a rock's top, the Triton's wing) takes the view with it |
| `craft_model.gd` | Each craft model against the rules, tile by tile: room where one can stand, a top under the feet, a hull where the way is blocked |
| `weapons_and_melee.gd` | Weapon values per race, melee reach and walls, strikes in battle |
| `terror_units.gd` | Large and swimming units, zombies, battles of every terror unit |
| `displacer.gd` | Both Displacers: values, swimming, steered torpedoes, explosions on every map, waypoint controls |
| `terrain_toughness.gd` | Shots and blasts against port walls, doors, the Triton and coral, and which breaks set an exploding part off, checked against the original's rules |
| `export_models.gd` | Not a test: saves all unit models to `project/models/` (not in git) for the Godot editor |
| `sounds.gd` | Sound archive and numbering, sounds of every unit, footsteps, loudness of a shot, the inventory's load and move sounds |
| `textures.gd` | Enlarged tile pictures: colours kept, seams after terrain breaks, the switch |
| `music.gd` | Both battle tunes: recorded in the background, length, level, loop, the switch |
| `button_clicks.gd` | The strategy screens' click and window sounds load from the game's files; a hooked button clicks on a left press only, its action on release; silenced buttons and the battle stay silent |
| `sounds_enhanced.gd` | Format, length and ends of the cleaned-up sounds |
| `model_viewer.gd` | Opens a window to look at every unit model by hand |
| `unit_gallery.gd -- <screenshot-prefix> [type ...]` | All unit types side by side, front and back |
| `geoscape.gd` | The Geoscape's clock and calendar, saves to JSON and back, great-circle movement, the world map from the game, a craft into a battle's settings and back |
| `music_screens.gd` | One tune across the screens: the Geoscape's music going on, begun once, into the base screens, a room and back (its position checked when run in a window, the sound muted); a battle silencing it |
| `base_operations.gd` | The base screens: facilities placed by the game's rule, taken down only when nothing is cut off, built a day at a time; buying with its limits and arriving; selling; crew and load of a craft into the battle's settings; a saved game keeping it all; every screen drawn and reached by its button; the base in 3D built without rendering (rooms, tunnels, scaffolds, craft), what is under the mouse, flying in to a room, placing by its ghost |

## Credits

Several game rules follow the source code and rulesets of [OpenXcom](https://github.com/OpenXcom/OpenXcom) (GPL-3.0).
This project is released under the same licence: see [License](#license).

The instruments in `orchestra.bin` come from [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE)
by Versilian Studios (CC0 1.0).

## License

The code, scripts, shaders, meshes and other files in this repository are released under the
[GNU General Public License v3.0](LICENSE). The third-party pieces named in Credits keep their own licences.

This is an unofficial fan project, not affiliated with or endorsed by the owners of *X-COM: Terror from the Deep*.
It includes none of the game's files: to play, you need your own installed copy of the game.
