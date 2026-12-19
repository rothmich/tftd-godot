# How doors work in the original

Worked out from the player's own decompile (kept outside this project), for behaviour only.

1. Only a straight step (north, east, south, west) opens a door: the one in the wall it crosses. A sliding door
   (a craft's, a sub's) plays sound 46, a hinged one 47.
2. The door opens as the step through it begins, after the step's time units are paid; the step is then taken. What
   the open door shows is seen on arriving, and stops the walk there.
3. To the planner a closed door is passable at the wall's time units (4 for nearly all). 255 is locked.
4. A step on the slant is blocked by a sliding door in any of the four walls round the corner. A hinged door there
   only adds its time and stays shut.
5. A sliding door opens with the next leaf along the wall (or else the one before) and a third beyond: three at most.
   A hinged door moves alone.
6. A right-click on the tile in front, already faced: the door opens, no step, no time units. Not faced: the unit
   turns, and a second click opens.
7. Open sliding doors close at every change of side unless a large (2 x 2) unit stands across them. Hinged doors
   never close by themselves.
