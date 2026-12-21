# How a step works in the original, and where we depart from it

Worked out from the player's own decompile (kept outside this project), for behaviour only. The rules are in
`src/game/pathfinder.cpp` (`tile_step`); `tests/climbing.gd` walks them on the Triton.

1. A unit takes one of ten ways on: the eight directions on its level, or straight up or down (a grav lift, or
   swimming). It stands on the object of its tile if there is one, else the floor.
2. A step costs the next tile's floor (4 without one) plus its object; 255 is no way. A step on the slant costs half
   as much again.
3. Up at most 8 voxels from the part one stands on to the next, if that has a floor of its own; down any way. One
   walking off something with no floor falls, at no extra cost, to the first part below with a floor.
4. Walls on the level one sets off on are in the way. On the slant the two corner tiles the step cuts are tested too:
   a big wall on either takes 255 (in the way) or adds its time. A step to the north-west reads its western corner
   tile on the level of the walking unit, not that of the step.
5. From high on a part (16 voxels or more) a step the walls refuse may still be taken if the same test, corners
   included, passes one level up. Arriving 16 voxels up or more under a tile with a floor, or on top of a part as tall
   as the level, puts the unit on the level above.

## Stair costs

[OpenXcom Pathfinding::getTUCost](https://github.com/OpenXcom/OpenXcom/blob/master/src/Battlescape/Pathfinding.cpp) adds one TU before the diagonal multiplier on a stair ascent. Ordinary stairs keep this rule. The Triton’s marked hull step uses the DOS destination cost when climbing diagonally onto the roof. The connection between parts 31 and 34 clears only the specified corner 29, in either direction, for a single-tile unit.

## Our departures

- **Following a diagonal wall.** Rule 4 treats a blocking corner as solid. For a one-tile unit moving on the
  same level, a wall running parallel to the step leaves that corner clear. This applies only when every layer
  uses the matching TFTD shape (LOFTEMPS 35 for equal x and y steps, 36 for opposite signs). The other corner,
  wall edges, doors and destination still have to pass their usual checks. See `tests/diagonal_walls.gd`.

- **Up the Triton's east wing onto its roof.** In the game a unit on the roof may step down onto the east chamfer's
  rear end (TRITON 31, 18 voxels up), and from there down onto the wing's root (34) or back up onto the roof; but the
  step from the wing's root onto 31 is refused, because the hull's corner beside that slanting step (29) is a big wall
  of 255, and from 10 voxels up rule 5 does not apply. So in the game the roof cannot be reached from the seabed. We
  allow that one step (6 TU on the slant, as the step back down), so one climbs from the seabed up the east wing, onto
  the chamfer's end and the roof: 4 + 4 + 6 + 6 TU from the seabed beside the wing. It is data, not a place on the map:
  `EXTRA_CLIMBS` in `src/game/pathfinder.cpp` names the MCD set, the part stepped from, the part stepped onto and the
  corner big wall that is then not in the way, and wherever the craft stands only that step changes. Every other step
  on and around the Triton, the Hammerhead and the Leviathan is as before (all eight directions from every tile onto
  every level, compared before and after, for an aquanaut, a Tentaculat, a Triscene, a Xarquid and both kinds of
  Coelacanth). Units of 2 x 2 tiles do not fit on the chamfer's end: the climb is for units of one tile. The west wing still leads no higher. The model's chamfer end slopes down to the wing's
  root where the step comes up (`tools/blender/terrain/models/TRITON/_hull.py`, `CHAMFER_PAD`).

## The cursor: which tile the mouse means

From the decompile (TACTICAL), for behaviour only.

1. **Screen to tile is arithmetic alone.** Each frame the mouse position (x, y on the 320x200 screen) becomes a tile
   on the level on show, only while the mouse is over the map window (x 16 to 303, y 8 to 143; elsewhere there is no
   tile, and a click there means nothing on the map). Two sums of the screen point, `(320 - x + 2(y + 12)) / 32` and
   `(x + 2(y + 12) - 320) / 32`, give the column and the row counted from the view's scroll; the level is the one on
   show. No map data is read: not walls, not doors, not objects, not units, not fog. The `+ 12` puts the plane on the
   floor of the level on show, so the tile is the one whose floor diamond is under the mouse.
2. **The cursor is drawn on that tile**, on the level on show (and dotted on the levels under it); a unit there, or a
   2 x 2 unit over it, is drawn with it. A wall or a door between the eye and the floor does not move it: pointing at
   the face of a wall puts the cursor on the floor plane beyond it, so on the far wall of a room the cursor goes past
   the door to the tile behind it, and pointing at a unit's head picks the tile behind the unit.
3. **A left click on the map** selects the player's unit on that tile if there is one, else orders the selected unit
   there: the path is planned at once (a different planner for 2 x 2 units) from what the map holds, seen or not. A
   closed door is no obstacle to the planner (its time units, see `original_doors.md`, rule 3), so a click on an unseen
   tile behind a closed door walks to the door and opens it with the straight step through it; what the open door
   shows is seen on arriving, and that stops the walk there (rule 2 there). Aiming uses the same tile: its middle,
   `tile * 16 + 8` in voxels, and `level * 24 + 8` up.

### Where we depart

- A unit under the pointer catches the cursor first (`pick_unit`), so a head is that unit's tile. Its catch is a box
  about its drawn body (0.9 x 2.1 x 0.9 units for one tile) plus a thin rod along the gun it holds out past the box
  (grip to muzzle), and only where nothing drawn on the levels on show (by
  the part's shape or the game's collision layers) is in front of it: with the Triton's roof shown, the squad in the
  cabin under it does not steal the roof tiles from the cursor, and a unit behind a wall is not picked through it.
- In the game's own view the plane is taken twice: the level's floor, then the height one stands at on the tile found
  there (ramps, the craft's wings).
- **Closed doors in front.** Unlike rule 2, in the game's view a closed door of the level on show, when it is the
  first wall between the eye and the floor, catches the cursor on the eye's side of it: the tile before the door, not
  the unseen one behind it (`TftdMapNode::pick_wall_front`). Plain walls and big walls keep rule 2: the floor right
  behind a wall that faces the eye is hidden whole by it, and pointing at the wall is the only way to put the cursor
  there (a corridor along a room's wall would otherwise be out of reach). So the tile behind a closed door is reached
  over the wall beside the door, or through the doorway once it is open. In the free view `pick_tile` catches the
  cursor on the eye's side of any wall or door, from whichever side it is seen (the view turns, so every tile can be
  reached). As in the game, a click on a tile behind a closed door walks there through the door.
  **Double doors in movement mode** have one exception in both views. Pointing within 30% of a tile width
  of the floor centre immediately beyond either panel selects that walkable tile. This lets a unit walk through
  even when the adjacent panel covers the floor. Aiming and Ctrl retain the original face selection.
  A door drawn by its Blender model is taken where it is drawn, not only by its voxels: the alien subs' hull doors
  (the entrance, `UEXT2` 07 and 01) stand some 0.6 to 0.75 of a unit before their voxels on the eye's side and reach
  over the level's top, so a ray through their face used to miss the door's voxels and fall on the floor behind. The
  ray is met with the shown door's own mesh; a wall then hides it only where that wall is drawn in front of it.
