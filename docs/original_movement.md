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

## Our departures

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
