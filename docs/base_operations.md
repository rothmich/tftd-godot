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

The places of every window, button, list and column, the colours of each screen and its background block follow the
original game (as OpenXcom gives them for Terror from the Deep: its `interfaces.rul` and its screens' layouts).

## The screens

| Button | Screen | What works |
|---|---|---|
| (the base) | 6 x 6 facilities, name, area, funds, the other bases | hover names a facility; click takes it down (if allowed); right click goes to what it is for; the small bases switch base |
| Build New Base | | a message: choosing the site on the Geoscape is still to come |
| Base Information | people, room, defence, sonar, as numbers and bars | Transfers, Stores and Monthly Costs open their screens |
| Aquanauts | the list; each one's sheet (stats as bars, rank badge, armour, sack); memorial | armour from the stores, sack |
| Equip Craft | the craft; a craft's screen; its crew; its equipment | crew on and off, items loaded and unloaded |
| Build Facilities | what can be built; placing it on the grid with its cost, time and upkeep | building |
| Research | scientists, room, projects | shown only (no projects yet) |
| Manufacture | engineers, room, funds, production | shown only |
| Transfer | choosing the base to send to | a message: moving things between bases is still to come |
| Purchase/Recruit | aquanauts, scientists, engineers, the Triton, craft weapons and equipment | buying, with the game's checks |
| Sell/Sack | scientists, engineers, everything in the stores | selling |
| Geoscape | back | |

The main menu is drawn the same way (`geoscape/main_menu.gd`).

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

- Research and manufacture (screens are there, nothing works them); transfers between bases; building a new base.
- The battle placing the crew by name, armour and stats, and with the loaded equipment.
- Craft weapons, fuel and repair; HWPs on a craft.
- Text in the game's own language files (`GEODATA/ENGLISH.DAT`); the words are written out here for now.
- The Geoscape's own panel is not yet drawn like the game.
