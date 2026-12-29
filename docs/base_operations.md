# Base operations

The base screens of the strategy game, as the original has them: the same screens, layout, buttons and flow, drawn
the way the game draws them. Reached from the Geoscape's **Bases** button; **Geoscape** (or Escape) goes back.

## How it looks like the game

Nothing of the game is stored in the project. Each time the screens are shown, `project/basescape/ui_kit.gd` reads
from the player's own game folder:

- the palettes (`GEODATA/PALETTES.DAT`: 0 Geoscape, 1 Basescape, ...; each screen's background colours are one of the
  eight blocks of `GEODATA/BACKPALS.DAT`, laid over colours 224 to 239),
- the two fonts (`GEODATA/SMALLSET.DAT` 8 x 9 and `BIGLETS.DAT` 16 x 16, from "!" on; a letter's pixels 1 to 5 are
  added to the text's colour),
- the screens' pictures (`GEOGRAPH/BACKnn.SCR`, 320 x 200),
- the base's pieces (`GEOGRAPH/BASEBITS.PCK`: cell floor, facility outlines, their outlines while being built,
  joins, the facilities' pictures, the craft, the small-base square, the rank badges).

Every screen is laid out on the game's 320 x 200 screen, in the game's places and colours (shades found, as the game
finds them, by adding to a base colour), and drawn by us at the window's full resolution: the frames, buttons, bars
and letters are our own crisp drawing (the letters in a squarish technical face, Bahnschrift, lit and edged in the
text's shades); the game's pictures are shown with their pixels kept square and sharp (enlarged four times as
squares, then drawn on whole screen pixels so neighbouring pieces meet without a seam), not smoothed.

The words are the game's own, read each run from the player's `GEODATA/ENGLISH.DAT` by `game_text.gd` (the string's
number in the file, with the English to show if the file is not there): titles, labels, buttons, column headings,
the progress words; names of facilities, items, research topics, regions, craft, ranks by the `NAMES` table (the
research lists' own spellings by `TOPICS`; a live alien or an autopsy built as the game builds it, the race and then
its rank or " autopsy"); the rules' messages by `MESSAGES`, shown as the game shows them, a big title over a small
text. So the game says "EQUIP SUBMARINE", "Technicians", "Air-Lock", "HJ-AP Ammo". Nothing of the file is kept in
the project. A few of our words have no string in the game (a message the game does not give, "IN BASE") and stay
English.

The places of every window, button, list and column, the colours of each screen and its background block follow the
original game (as OpenXcom gives them for Terror from the Deep: its `interfaces.rul` and its screens' layouts).

A press is answered as the game answers it (`basescape.gd` `_press`/`_hold`, `page.gd`, read from the game's own
handlers in the decompile):

- **A button** clicks (`SOUND/SAMPLE.CAT` entry 120 at full loudness, through the shared `scripts/ui_click.gd`; see `docs/original_button_sounds.md`) and turns its colours
  over about its face's while it is held: the light rims dark and the dark light, the label in the dark shades, nothing
  moved. It works when let go, after at least 50 ms, wherever the mouse is then (the game does not ask). The error
  box's OK is pressed the same way.
- **A small arrow** (a list's scroll arrows, the arrows in the rows of Purchase, Sell and Equip Craft) is pressed in and
  works at once, then again after 125 ms and every 30 ms while held; it makes no sound. A scroll arrow moves a row.
- **A list's row** works at once, with no sound. The row under the mouse of a list that can be chosen from (and of the
  stores, transfers, purchase, sell and equipment lists) is lit as the game lights it: the window's picture behind the
  row ten shades brighter (its colours 224 to 239 run bright to dark; less 10, no brighter than 224), the text as it is.
- **A window opening** over the screen (a page that is not full-screen) plays the zoom-open sound, entry 98 (`UiClick.window_open`); the error box opens silently, as the game's plain message box does.

## The screens

| Button | Screen | What works |
|---|---|---|
| (the base) | the base in 3D (below), name, area, funds, the other bases | hover names a facility; click flies in to it (its panel: what it does, BACK, DISMANTLE if allowed); right click goes to what it is for; right drag turns the view, the wheel zooms, R puts the tops of the modules on or off; the small bases switch base |
| Build New Base | the site chosen on the Geoscape's globe (`geoscape.gd`); back here, the base's name asked, then its air lock placed | priced by region (`Ops.base_cost`), founded by `Ops.found_base`, the air lock free and ready at once |
| Base Information | people, room, defence, sonar, as numbers and bars | Transfers, Stores and Monthly Costs open their screens |
| Aquanauts | the list; each one's sheet (stats as bars, rank badge, armour, sack); memorial; M.C. training (with an M.C. Lab) | armour from the stores, sack, in or out of training |
| Equip Craft | the craft; a craft's screen; its crew; its equipment | crew on and off, items loaded and unloaded |
| Build Facilities | what can be built; placing it on the 3D base (a ghost on its cells, green or red) with its cost, time and upkeep | building |
| Research | Current Research; New Research Projects; a project's scientists | the game's tree (`tech_rules.gd`), projects begun, staffed, finished at midnight (`base_research.gd`) |
| Manufacture | Current Production; Production Items; what a unit takes; a project's engineers and units | begun, staffed, made by the hour, stopped (`base_production.gd`) |
| Transfer | choosing the base to send to; what may go, how many, how many there; the cost | sent and arriving (`base_transfer.gd`) |
| Purchase/Recruit | aquanauts, scientists, engineers, the Triton, craft weapons and equipment | buying, with the game's checks |
| Sell/Sack | scientists, engineers, everything in the stores | selling |
| Geoscape | back | |

The main menu is drawn the same way (`geoscape/main_menu.gd`).

## The base in 3D

Where the game draws its 6 x 6 grid (x 0..192, y 8..200 of the 320 x 200 screen) the base is shown in 3D:
`project/basescape/base3d.gd` (a Node3D in a SubViewport that `basescape.gd` puts under the crisp UI, sized to the
same screen pixels; shown while the base view or the placing screen is the page under the others, its rendering
stopped otherwise).

- **Layout**: one cell is 10 x 10 m; cell (x, y) covers X 10x..10x+10, Z 10y..10y+10 (+Y up, north is -Z). Each
  facility of `base.fac` stands on its cells; one still being built is a scaffold (slab, hazard-painted posts and
  beams, a few hull plates, work lamps, a small crane) with its days left over it; finished neighbours are joined by
  a tunnel for every pair of touching cells (the 2D joins); a craft at home lies in its pen's moon pool; empty
  cells are sea floor. `plan()` gives all this as data; `build()` makes the nodes (no rendering needed: the test
  counts them); `sync()` builds again when the base, its facilities or its craft change, or another base is shown.
- **Room models**: `cache/base/models/<Name>.glb` (spaces to `_`; for "M.C. Lab" also `M.C._Lab` or `MC_Lab`), made by
  our own Blender scripts in `tools/blender/base/` and read at run time with GLTFDocument (again when the file
  changes). Until one exists the room is a stand-in drawn in `base3d.gd`: an octagonal pressure module (a 2 x 2
  hangar for the sub pen) with the facility's furniture and colours. In a model (or stand-in) the node `Shell_Roof`
  is all that hides the inside from above (faded out when the camera flies in; it still casts its shadow, so the
  room is lit by its own lamps); empties `Spot_<n>` are where staff stand, the figure facing the empty's +Z in Godot
  (its -Y in Blender); `Light_<n>` get a warm light; `Vent_<n>` let out bubbles now and then; `Spin_<n>` turn slowly
  about their up axis; `Blink_<n>` blink. A model without spots or vents gets a ring of spots and a vent on top.
  `Water_<n>` sheets (the Air Lock's shaft, the Sub Pen's moon pool) get the moving pool water (`pool.gdshader`) and
  the sand is cut away under them; `Door_<side>` leaves are hidden where a tunnel joins (the 2 x 2 Sub Pen has a
  doorway at each cell's edge, ±5 m along each side, its leaves `Door_<side>_1` and `_2`, so every one-cell
  neighbour's tunnel meets one; `shell(doors_at=...)` in `kit_base.py`); `Craft_Dock` is where a craft floats (its
  extras: the pool's length and width; without a dock, a pool of 12.9 x 5.9 m);
  `Captive_<n>` show while n aliens are held (`base.aliens`), `Trainee_<n>` by the number in M.C. training
  (`base.in_training`); both are 0 until those rules exist. Staff walk on a 0.2 m grid made from each room's own
  triangles, round the furniture.
- **Defence rooms** can load local Gauss, Sonic, PWT and Torpedo assemblies with independently
  rotating turrets. See the [model preparation and checks](defence-models.md) for the expected node layout.
- **The craft in its pen**: a Triton, Hammerhead or Leviathan at home is shown by its own model, the one the battle
  draws (its Blender pieces from `tools/blender/terrain/models/<type>`, placed on the tiles of the game's
  `MAPS/<type>.MAP`): `TftdMapNode.build_craft_model(tftd_root, type)` sets the craft down alone as a battlefield
  would, takes its placed pieces and joins them into one mesh, a surface for each paint (some 150 000 triangles a
  craft; about a second to build, so each type is built once and kept). The Barracuda and the Manta, which the
  battle never draws, are shown by models of their own, made at their real size in metres (a metre is one of the
  battle's units, so they compare honestly): `tools/blender/craft/Barracuda.py` and `Manta.py` (on `craft_kit.py`),
  built into `cache/base/models/Craft_BARRACUDA.glb` and `Craft_MANTA.glb` by
  `blender -b --factory-startup --python tools/blender/craft/build_craft.py -- cache/base/models [BARRACUDA|MANTA]`
  (`render=DIR` also draws each from the side, above, three quarters and below). Each file's top node,
  `Craft_<TYPE>`, carries its size and notes in its extras; its bow is Blender's +Y (Godot's -Z), its origin on the
  centreline at the water line. `base3d.gd` reads a file once, joins its meshes into one and keeps only that mesh
  (`craft_model()`), as for the battle's three. In the pen every craft is shrunk alike on every axis and by one
  scale for all five, so they keep their sizes to each other: the widest and the longest of them (the battle's
  three by the tiles their maps fill, the interceptors by their models; the Manta, 20 m from wing tip to wing tip,
  is the widest, the Triton and the Leviathan, 22 m, the longest) fit the pool, 0.25 m clear of its sides; with the
  pen model's pool of 11 x 7 m that is 0.32 (the Triton 5.8 m across its wings and 7.1 m long, the Manta 6.5 m by
  6.2 m, the Barracuda 3.6 m by 4.5 m). It lies along the pool, its bow forward (the Triton's and the Leviathan's
  are their maps' south end, the Hammerhead's the north, the interceptors' their models' -Z), its middle over the
  pool's. The battle's craft float with their lower deck a third under water (the Leviathan's a little over half,
  so its broad wings pass under the pen's mooring pads); the interceptors at their models' own water line, about a
  quarter of the Barracuda and two fifths of the Manta out of the water (the Manta 0.25 m of its own lower, so the
  docking clamps rest clear over its flat wing tips). Each rides 2 cm up and down in the pads without rolling (the
  unmoored stand-in bobs 6 cm and rolls); the pen model's own `Craft_Triton` is hidden. The battle's craft keep a
  copy of the battle's paint with `own_checks` on (`shaders/terrain_model.gdshader`): the checks lie on the model's
  own coordinates, so they shrink with it and stay put as it rides, and each vertex keeps its height in its own
  piece (UV2.x) for the darker foot of upright faces, as the battle shades them; the interceptors keep their files'
  own paint. Only the joined meshes are kept between builds, no nodes, so nothing is left at exit. A craft is drawn
  while its pen is seen into: with the roofs open (as from the start), or its own roof faded when flown in to with
  them on; under the pen's closed roof it is hidden (it cannot be seen there, and it would cost a few milliseconds
  a frame). A craft with no model (the game's files or `cache/terrain/models` missing for the battle's three, a
  `Craft_<TYPE>.glb` missing for an interceptor) gets a stand-in sub drawn in `base3d.gd`, smaller for the
  interceptors. The Hammerhead, the Leviathan and the interceptors cannot be had in play yet (only the Triton can be
  bought; manufacture is not worked); `tests/base3d_subs.gd` puts them in a base, and points `craft_files()`
  elsewhere to see the stand-in step in.
- **The water** (`project/basescape/shaders/`): the sea bed is sand in long ripples, dunes and hollows, silt and
  pebbles, levelled under the base (`seafloor.gdshader`); rocks, kelp and sea grass round it (never on the cells);
  caustics move on the sea bed and rocks where the light from above falls (gone in shadow) and on the rooms' and
  tunnels' upper surfaces (`caustic_overlay.gdshader`, the roofs' material overlay); shafts of light slant down from
  the surface (`shaft.gdshader`); marine snow drifts everywhere and closer round the camera; bubbles rise from the
  vents. Over everything opaque `water_post.gdshader` lets the water take each colour by distance at its own rate
  (red first, then green, then blue), the water's own colour (darker below, lighter toward the surface and the
  sun) coming in; the water up to the base is taken lightly so the base reads from above, and beyond what the
  camera looks at it closes in to the dark of the deep. Lamp masts at the base's corners and Godot's volumetric fog
  give the lit water round the base.
- **Camera**: as the game's base view: straight down, north up, the 6 x 6 cells filling the square where the game
  draws its grid, through a long lens (24 degrees) so that it looks nearly flat; the tops of all the modules are off
  (`roofs_open`, R puts them back on and takes them off again), the lamps under them dimmed, so every room is seen
  into from above. A right drag turns and tilts it (the lens widening as it tilts away from straight down), the
  wheel zooms (40 to 240 m out). A click on a room flies in to it (its roof fades, a frame lights round it, its staff come out as
  figures at its spots: one for every three of its people, idling, looking round, now and then walking to another
  spot); the page shows its panel (name, what it does: scientists or engineers at work, people living there, the
  stores' use, the craft in the pen, the sonar's range, the defence's strength, days left if building; its upkeep)
  with BACK (also Escape or a right click) and DISMANTLE (by the same rules as before). The staff figure is
  `Worker.glb` if made, else a stand-in in the coveralls of its trade. A laboratory whose model has its
  `Laboratory_spots.json` is peopled instead by the game's own scientists (`TftdUnitNode` SCIENTIST / SCIENTISTF,
  men and women, the same for the same room) posed at the work of each spot by `basescape/room3d/lab_people.gd`
  (shared with the lab preview): one for every scientist there up to 20, then one for every three more (30 for a
  full lab; they cast no shadow, a blob under each instead). While the base researches an autopsy (a topic with
  "Corpse" or "Autopsy" and scientists on it) the first laboratory's table has the dead alien on it (Aquatoid,
  Gillman, Lobster Man or Tasoth by the topic), opened at the chest under a sheet, the autopsy team at the table
  first; otherwise the model's `Autopsy_Body` and `Autopsy_Sheet` are hidden. A room model with `Wall_<side>`
  nodes (the laboratory's) has those and its `Door_<side>` fade out with the roof on the camera's side while it is
  flown in to, and come back with it; a kit_base room has no walls to cut (its `Door_<side>` is only the door
  leaves). A door joined by a tunnel is open (all of its `Door_<side>` parts hidden) and stays open. A lab with no
  research has nobody in it, a workshop with no production likewise: the idle are in the quarters. When only who
  is at work changes (staff moved on or off a project, an autopsy started or stopped) the base is not built again:
  the figures of the room flown in to and the laboratory's table are put right in place.
- **Placing**: a ghost of the facility follows the mouse over the cells (centred on it; green where `can_place`,
  red where not) and the cells show as lines on the sea bed; a click builds by `Ops.build`'s rules; a right click
  cancels.

## The rules (`project/basescape/base_ops.gd`, numbers in `base_rules.gd`)

- **Placing**: on empty cells inside the base, next (one side) to a facility that is finished; one still being built
  does not count. A sub pen is 2 x 2. It is paid for at once and takes its days.
- **Building**: a day at a time on the Geoscape clock; while being built only its outline shows, with the days left,
  and it gives nothing.
- **Taking down**: not if a facility would be cut off from the air lock (found by spreading from the air lock through
  finished facilities), nor if what it holds is in use (people, stores, craft); the air lock only as the last one.
- **Room**: quarters for every aquanaut, scientist and engineer (and those on their way); stores by each item's size,
  on craft too; one craft to a sub pen; laboratories and workshops by the people working in them.
- **Buying**: checked one at a time as the game does: the money, then room (quarters, a free sub pen, the stores).
  Paid at once; it arrives later: things in a day or two, people in three days, a craft in three.
- **Selling**: at the selling price; scientists and engineers bring nothing.
- **Crew**: no more than the craft takes (Triton 14, Hammerhead 12, Leviathan 26); not while the craft is out.
- **Equipment**: up to 80 items on a craft, from the stores and back.
- **A new base**: at most eight; under the sea only. Its price is its region's (`base_rules.gd REGIONS`, from
  OpenXcom's `regions.rul`: North Atlantic $800,000, Mediterranean $1,000,000, ...; the land regions refuse it),
  paid when founded. It starts empty, with no one in it; its air lock goes first, anywhere on the grid, free and built
  at once, and everything else is built from it.
- **Research** (`base_research.gd`, the tree in `tech_rules.gd`, made from OpenXcom's TFTD rules, which agree with
  the game's own table): a topic is offered when what it needs is known (or a known topic unlocks it), what it
  requires is known, it is not under way at the base, and its item (a corpse, an artefact, a live alien) is in the
  stores. Begun, its real cost is drawn, 50% to 150% of the listed one, and a live alien is taken from the stores.
  Every midnight each scientist on it takes a day off; the day they reach it, it is done and they are free. Done: the
  topic is known, its UFOpaedia topic too, one unknown topic of its free list at random (an interrogation's), what it
  unlocks is offered, and topics of no cost follow at once. The progress word is the game's own test on whole
  numbers (None, Unknown, Poor, Average, Good, Excellent). No more scientists than the base has free and its
  laboratories hold (50 each). As in the game, a project cannot be cancelled.
- **Manufacture** (`base_production.gd`): a project may be made once its research is known. The first unit is paid
  for when it is begun (money and special materials); the project holds its workshop space from then on. Each hour
  every engineer takes an hour off the unit under way; a unit done goes to the stores (a craft to the base), at most
  one an hour, and the next is paid for: materials checked first, money last; short of either, or all made, it ends.
  Workshop space: 50 a workshop, less each project's engineers and space. Stopped, the unit under way is lost.
- **Transfers** (`base_transfer.gd`, the game's own formulas from the decompile): the distance is the straight line
  between the bases through a globe of radius 1024; all arrive together after 6 hours and one more for every 200 of
  it; the cost is distance x weight / 20 (5 an aquanaut, scientist, engineer or live alien, 25 a craft, 20 an alien
  corpse, 1 any other item). The receiving base must have room (counting what is on its way there): quarters, a sub
  pen, store space, alien containment. A craft goes with its crew and load; no more than 100 deliveries at once.
- **Live aliens** are items of the stores (each race and rank), held in Alien Containment; the 3D base shows them.
- **M.C. training**: up to 10 aquanauts an M.C. Lab; at the end of each month each one in training gains M.C. skill
  (16 to 24 the first time, which shows the M.C. strength; then 5 to 12 up to 50; then 1 to 3). An M.C. Lab in use,
  or a containment holding aliens, may not be taken down.
- **Monthly costs**: upkeep of the finished facilities, pay (aquanaut $20,000, engineer $25,000, scientist $30,000),
  and the Triton's rent.

The numbers (costs, days, sizes, room) are OpenXcom's rules for Terror from the Deep, which follow the original.

## Into battle

`geo_state.gd mission_for` now also hands the battle the crew (name, rank, armour, stats) and the craft's load, as
chosen on these screens. The battle itself still uses only how many go (see below).

## The data

Kept in the saved game (`geo_state.gd`), added by `base_ops.gd ensure` to a base from an older save:

- `base.fac`: `[{type, x, y, days}]`, the facilities; the old 6 x 6 grid of names is kept in step for what reads it.
- `base.scientists`, `base.engineers`; `base.transfers`: `[{what, kind, count, hours}]`.
- `craft.items`: `{name: count}`. The first saves' store names (`GAUSS_RIFLE`, ...) become the game's.

## Still to do

- The Geoscape's popups for research and production finished (the news `Ops.advance` returns), and the month's
  score from research points.
- Live aliens brought back from a battle into the stores (the battle's side); an alien dying without containment.
- The 3D base: all 17 rooms are modelled (`tools/blender/base`, built into the git-ignored `cache/base`).
- The battle placing the crew by name, armour and stats, and with the loaded equipment.
- Craft weapons, fuel and repair; HWPs on a craft.
- The Geoscape's own panel is not yet drawn like the game.

## Life in the base

Not in the original: the base is peopled by its real numbers. `project/basescape/base_life.gd`'s `people()` says who
is where, and the 3D base view (`base3d.gd`) puts figures at a room's spots from it - one for every three of a
trade, no more than the room has spots (see **Camera** above):

| Room | Who is in it |
|---|---|
| Laboratory | the scientists on research projects, 50 to a lab, filled in turn |
| Workshop | the engineers on production, likewise |
| Living Quarters | everyone at work on nothing: scientists and engineers not on a project, aquanauts on no craft |
| Sub Pen | the crew of the craft in it, while the craft is at home |
| Alien Containment | the live aliens held |

On the Research and Manufacture screens **New Project** / **New Production** start one (a short list for now), a click
on a project gives it one more scientist or engineer and a right click takes one away - and the rooms follow.

The new game's base is now the game's own starting base (OpenXcom's `xcom2/startingBase.rul`): an air lock, living
quarters, general stores, a laboratory, a workshop, a standard sonar and three sub pens, with ten scientists and ten
engineers. Only the Triton is there; the two Barracudas are not yet.
