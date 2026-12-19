# How the original decides what of the map is seen

Worked out from the player's own decompile of `TACTICAL.EXE` (kept outside this project), for behaviour only; the
addresses are those of the DOS program. Ours: `src/game/line_of_sight.cpp` (`look_round`, `look_vertically`), drawn by
`shaders/terrain_seen.gdshaderinc`; `tests/sight_probe.gd` compares it with the rays used before.

## What is kept

One byte a tile (`SEEMAP.DAT` in a saved battle; set at 0x95590), three bits:

| Bit | Seen |
|---|---|
| 1 | the tile's west wall |
| 2 | the tile's north wall |
| 4 | the floor, the object, and all that lies on the tile |

A bit once set is never cleared: what has been seen stays known. There is no difference between what is in view now and
what was seen before; the screen does not dim the latter. At the start the craft's map blocks and one tile round them,
on the craft's levels, are seen in full (Mapsetup 0041d150 in the Windows program); in base defence the whole map.

## Drawing (00044210)

Every part of a tile (floor, west wall, north wall, object) is drawn at the tile's light if bit 4 is set, and black
(shade 16) if not: an unseen part is a black shape, not a hole, and hides what lies behind it. The one exception: a
door (MCD door or UFO-door flag) in the west or north wall whose own bit (1 or 2) is set is drawn at shade 3 at the
darkest, though its tile is not seen. So a wall seen only from the far side, other than a door, stays black until its
tile's floor is seen: the walls of a room that belong to the tiles outside it (its east and south walls) show black
from inside until somebody sees those tiles. The byte read is the tile's own (00044210 takes it through 0009ccd4, set to 0x95590 + the
tile's index in the routine before it), read once for all four parts. Ours draws the parts modelled in Blender
(the subs' hulls, doors and fittings) black by the same rule, not left out (`tftd_map_terrain_models.cpp`).

## The look round (0004c940 → 0004c9c0)

Taken for the unit that has just moved, turned or acted, on X-COM's side only (aliens mark nothing). The light plays no
part: tiles are seen in the dark as by day (the dark only hides units, 0004da40).

1. The unit's own tile: all bits.
2. Two eighths of the round (0004d190 with the facing and the facing + 1, table 0004c8c0): eighth 0 lies between
   north and north-west, 1 between north and north-east, 2 between east and north-east, and so on clockwise. Facing
   north the view runs from north-west to north-east: 90 degrees, centred on the facing.
3. Each eighth is 21 lines from the unit's tile: from straight along the side to the diagonal, in even steps of slope
   (0, 2, ... 40 out of 40). A line steps straight or on the slant like Bresenham's (00030000) and counts a straight
   step as 2, a slanting one as 3, and goes on while the count is under 41 (range 20): 21 tiles straight, 14 on the
   slant, between them on the other lines. It stops at the map's edge.
4. Each step from one tile to the next (0004d2e0), on the same level:
   - Straight: north or west it crosses the north or west wall of the tile it leaves; east or south the west or
     north wall of the tile it enters. A wall with the MCD flag Stop LOS ends the line. A wall crossed going east or
     south is marked seen (bit 1 or 2 of the tile entered) whether or not it stops the line: the near face of a wall
     ahead is seen, the tile behind it is not.
   - On the slant: two ways round the corner, each through one of the two tiles beside the step. A way is shut by a
     Stop LOS wall it crosses, or by an object with both Big Wall and Stop LOS on the tile it goes through. The line
     goes on if either way is open. Going north-east, south-east or south-west, the wall of the tile entered that a
     way crosses last is marked seen if that way got that far.
   - If the line gets into the tile, all three bits are set; then, if the tile's object has Stop LOS, the line ends
     there (the object and its tile are seen, nothing behind them).
   - Objects without Stop LOS (crates, machines, coral, rubble) and walls without it (chain-link fences, windows)
     hide nothing. Floors never stop a line on its level.
5. Levels above and below (still 0004c9c0): from the unit's tile, one tile on in the facing for each level. Going up,
   each such step is tested on the level reached so far (if it is stopped, no more going up), the level counts one up,
   and if the floor of that tile has No Floor (an empty tile, open water) the tile is seen and the two eighths are
   looked along from there. Going down the same, except that the floor tested is that of the tile on the level above,
   and the level only goes down where that floor has a gap. So other levels are seen only through holes and open
   water, out ahead of the unit.

## Levels

The game counts its levels from the top (Mapsetup marks the craft on levels `levels - craft height` and below), so
in 0004c9c0 the loop whose level index falls goes up and tests the floor of the tile it has just entered above, and
the loop whose index rises goes down and tests the floor of the tile on the level it is on. 0004e200 (the step of
the look up or down) tests in both directions the floor of the upper of the two tiles (`z - 1` going up, `z` going
down, in its numbering); its table 0004c900 holds the same eighths as 0004c8c0. Ours counts from the bottom and
tests the same floors.

## Checked

A second writing of 0004c9c0 / 0004d190 / 0004d2e0 / 00030000 from the assembly alone (kept outside the project)
gave the same three bits on every tile as `look_round` for some 1300 places and facings on each of CORAL seed 3, PORT
seeds 2 and 7 and the subs of seeds 2, 3, 4 and 6 (UFO04, UFO01, UFO03, UFO02).

## Looking up and down (00029bb0 → 0002bab0 / 0002bb30 → 0004e3e0)

When the player moves the view a level up or down with an aquanaut selected in X-COM's turn, the game has that aquanaut
look that way (once each way, until another unit is selected or one acts; since what is seen stays seen, looking again
from the same place changes nothing). Wrapping round past the top to the bottom looks down. The look covers one eighth (the facing's, as in 2)
and lines in it of every slope across (as in 3), each in two families:

- steep: a level every step and a step across on every 10 / r of them, r = 0, 2, ... 10 (r = 0: straight up or down);
- shallow: a step across every time and a level every n / 10 of them, n = 12, 14, ... 60.

A level is changed only through a floor with No Floor (the upper tile's); a line ends at a solid floor, at the top or
bottom of the map, or as in 4 on its way across. Every tile a steep line passes straight up or down through is seen.

## Units, for comparison (0004da40)

Units are not seen by the tile bits. A unit is seen if it is within range 20 (000310b0), inside the facing's 90 degrees
(0004e0c0: two half-planes through the viewer), the line between them is clear (0004e2f0, 0004a770, through the 3D
voxels), and, farther than 9 tiles, its tile is lit (shade 9 or less). That is `can_see` and `hidden_by_dark`, which
this work leaves as they were.

## Where we depart

- A door seen only from the other side shows in its own light, not at the game's shade 3 at most: our light is not
  drawn by shades.
- The game marks seen only for the unit that has just acted; we take the look round for every aquanaut each time.
  Since what is seen stays seen, that only matters when terrain changed under an aquanaut who has not moved since.
