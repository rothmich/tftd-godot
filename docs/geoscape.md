# The Geoscape (framework)

The strategy layer: the globe, the clock, the bases, craft and alien subs on it, and the way into a battle and back.
This is the frame the rest of it will be built on. What works and what is only a stand-in is listed at the end.

## How to run it

```
godot --path project
```

Without arguments the game opens on its main menu (`project/geoscape/main_menu.tscn`): **New Game**, **Load Saved
Game**, **Battle Only** (the test battle, as before) and **Quit**. Started with battle arguments (`-- --seed=4 --hour=12`
and the like) it goes straight into that battle, as it always has. The test:

```
godot --path project --headless --script ../tests/geoscape.gd
```

## The pieces

| File | What it does |
|---|---|
| `src/loaders/tftd_geo.*` | Reads the game's world map (`GEODATA/WORLD.DAT`), the globe textures (`GEOGRAPH/TEXTURE.DAT`) and the Geoscape palette (`GEODATA/PALETTES.DAT`) |
| `src/bridge/tftd_geo_world.*` | `TftdGeoWorld`: paints the seas into a map of the whole globe for its material, and says which sea lies at a point |
| `project/geoscape/geo_math.gd` | Points on the globe, distances in nautical miles, movement along great circles, the sun's place, local time |
| `project/geoscape/geo_clock.gd` | The clock and calendar from noon, 1 January 2040, and the game's six speeds |
| `project/geoscape/geo_state.gd` | Everything a saved game holds, as plain data; JSON saves in `user://saves`; moving craft and subs; the battle's settings for a craft at a site, and what comes back |
| `project/geoscape/geoscape.gd`, `globe.gdshader` | The scene: the globe with day and night, the camera, the markers, the panel |
| `project/geoscape/main_menu.gd` | The first screen |

### The world map

`WORLD.DAT` is 20 bytes to a polygon: four corners as longitude and latitude in eighths of a degree (longitude 0 to
2880 east from Greenwich, latitude counted from -720 at the north pole), a fourth longitude of -1 for a triangle, then
the polygon's texture number. In Terror from the Deep the polygons are the seas only (733 of them); where none lies
there is land. `TEXTURE.DAT` holds 39 pictures of 32 x 32: three sets of thirteen, for three distances of the camera.
Nothing read from the game is stored: the map is painted in memory each time the Geoscape opens.

The map is laid on the globe by direction, so its points line up with `geo_math.gd`: longitude 0 faces +Z, east turns
toward +X, north is +Y. A texture picture repeats every eight degrees.

### Time

A tick every 0.08 s moves the clock by the chosen speed's step: 5 seconds, 1 minute, 5 minutes, 30 minutes, 1 hour
or 1 day, as the game's buttons. The calendar knows leap years (2040 is one). The sun's place (for the terminator)
follows the time of day and the season.

### Into the battle and back

When a craft reaches a site the clock stops and the player is asked whether to begin. The state stays in Engine's
metadata (`tftd_geo_state`) and the battle's settings go in `tftd_mission`: terrain (`CORAL` for a crashed sub, `PORT`
for a terror site), the craft (`TRITON`, `HAMMER`, `LEVIATH`), a seed, the local hour at the site, the depth and the
number of aquanauts aboard. `scripts/map_loader.gd` takes them in place of its command-line arguments. When the battle
is over its result panel offers **Back to the Geoscape** instead of Restart: the outcome (won, lost, aborted) and the
number of the squad who came home go back in `tftd_mission_result`; the site is cleared, the dead are marked, and the
craft flies home.

## What is only a stand-in

- **Land** is painted a flat dark olive: the game's land art has not been worked out yet. The game's three texture
  sets are there, but only the finest is used, whatever the camera's distance.
- **Alien activity**: one crash site and one sub wandering between made-up points. No missions are generated, subs do
  not land or crash, nothing is detected by radar, there is no interception.
- **Research, manufacture, purchases, transfers, monthly funding**: kept in the save, worked by nothing.
- **Bases**: one, with four facilities on its 6 x 6 grid; no base screen.
- **Soldiers**: made up; the battle does not yet use their stats, names or armour, and the result does not say who
  died, only how many (the first ones on the list are marked dead), nor what was recovered.
- **Fuel** is kept but not used up.
- **Craft and USO speeds** are taken from OpenXcom's rules for this game as a reference; nothing else of the game's
  numbers is.
