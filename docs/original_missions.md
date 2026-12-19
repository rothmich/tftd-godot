# How the original lays out each mission

Worked out from the player's own decompile (kept outside this project), for behaviour only; addresses are the
Windows build's. Port and island terror sites and the seabed's landing blocks are built this way in
src/game/battlefield.cpp; the other missions are still to do.

## How the pieces fit (all confirmed)

**Who builds the map.** The geoscape builds a block grid and writes it to `missdat/geodata.dat` (writer 004553f0, 0x5c bytes from global 004d9360). The tactical map setup (0041d150) reads it back. The layout of geodata.dat:
- +0: word, the number of block **rows**. A row runs along MAP-file Y, which is header byte 0.
- +2: word, the number of block **columns** (X).
- +4: number of map levels.
- +6: index of the X-COM craft in the craft table.
- +8: index of the alien sub in the craft table.
- +0xA: terrain index.
- +0xC: the block grid, 36 bytes, cell = row * columns + col.
- +0x30: a per-cell "routes on" flag, 36 bytes.
- +0x54: count of craft on the map, then 3 bytes per craft: (craft index, row*10, col*10). Slot 0 is the X-COM craft, slot 1 the alien sub.

**Grid cell values:**
- A block number below 100 means "load TERRAIN-NAME + 2 digits" at tile (row*10, col*10).
- 0xFF, 0xFC, 0xFE and 0xFD mean free, or covered by a large block already placed. Mapsetup skips them (it only loads values below 100). Large 2x2 blocks are one MAP file of 20x20 tiles.

**Terrain table** (00475bd8, index: name):

| Index | Name | Index | Name | Index | Name |
|---|---|---|---|---|---|
| 0 | seabed | 8 | coral | 16 | level |
| 1 | pipes | 9 | alart | 17 | crypt |
| 2 | plane | 10 | grunge | 18 | xbases |
| 3 | atlan | 11 | cargo | 19 | linert |
| 4 | mu | 12 | port | 20 | linerb |
| 5 | gal | 13 | island | 21 | entry |
| 6 | msunk | 14 | a_base | | |
| 7 | volc | 15 | Alship | | |

Each row also lists its MCD sets, e.g. port = sea, port01, port02.

**Craft table** (0047d750, 59-byte rows: block rows, block columns, levels, alien flag, MCD list, map name):

| Index | Craft | Blocks (rows x cols) |
|---|---|---|
| 0 | triton | 2x1 |
| 1 | hammer | 1x1 |
| 2 | leviath | 2x1 |
| 5–6 | ufo01–ufo02 | 1x1 |
| 7–9 | ufo03–ufo05 | 2x2 |
| 10 | ufo06 | 3x2 |
| 11 | ufo07 | 3x3 |
| 12 | ufo08 | 3x2 |

Rows 3 and 4 hold "interc" and "fires", which look like leftovers.

**What happens under a craft.** Each cell under a craft or sub gets a random block from the landing-pad table (0047d5b0, 26 bytes per terrain, picked with rand(9) so only the first 10 bytes count). Its routes flag is set to 0. The block loader 0041e7d0 skips a block's `.RMP` when that flag is 0, so the ground under the craft adds no route nodes; the craft's own RMP is loaded. The craft's MAP is laid over the ground afterwards: only non-empty craft tiles overwrite, and if a craft tile has a floor, an empty object slot clears the ground's object. The craft is aligned to the bottom of the map (z offset = map levels − craft levels).

The landing blocks per terrain:

| Terrain | Blocks under the craft |
|---|---|
| seabed | 00 or 01 |
| pipes, plane, mu, volc, coral, alart, cargo | 00 |
| atlan | 00 or 01 |
| gal | 13–16 |
| msunk | 00 or 01 |
| grunge | 01 |
| port | 00 or 01 |
| island | 00 or 01 |

**Random numbers.** rand(n) (FUN_00441720) returns 0..n **inclusive**.

**Soldiers in a craft** (unit builder 00456bd0). This applies only when the mission type is 0, 1, 3, 7 or 9:
- Each unit's position = the craft's tile origin + an entry from the slot table at 0048a58c. Each entry is 3 bytes: (col offset, row offset, z). Tactical z = table z (2) + map levels − 3, which is the bottom level of the map, i.e. the craft's lower deck.
- Order: tanks first, then soldiers in soldier-list order. A large unit (2x2) reserves 4 slots (it uses slots n+3 down to n, then the next unit starts at n+5).
- All equipment on the craft is dropped on the tile of slot 0.
- Facing is set to 4 (uniref +10) and never randomised for units placed in a craft.

The slots, as (row, col) offsets from the craft origin:
- **Triton (14 slots):** (7,5) (7,4) (6,5) (6,4) (5,5) (5,4) (4,5) (4,4) (3,5) (3,4) (2,5) (2,4) (7,3) (6,3)
- **Hammerhead (12):** (7,5) (7,4) (7,3) (6,5) (6,4) (6,3) (5,5) (5,4) (5,3) (4,5) (4,4) (4,3)
- **Leviathan (26):** (10,5) (10,4) (9,5) (9,4) (8,5) (8,4) (7,5) (7,4) (6,5) (6,4) (5,5) (5,4) (4,5) (4,4) (3,5) (3,4) (9,6) (9,3) (8,6) (8,3) (7,6) (7,3) (6,6) (6,3) (5,6) (5,3)

**Units placed on route nodes** (tactical 0041f050). This covers aliens, civilians, and X-COM in missions without a craft:
- It handles every live unit whose x is 0xFF.
- It tries up to 7 node ranks in order. X-COM (side 0) uses the order at 004760e0: rank 1, then 0, 2, 0, 0, 0, 0.
- Other units use the 7-entry row at 004760a8 for their rank:
  - row 0 (civilian): all 0
  - commander and leader: 4 3 5 8 7 2 0
  - next rank: 5 4 3 2 7 8 0
  - next: 7 6 2 8 3 4 0
  - next: 3 4 5 2 7 8 0
  - last two (soldier and terrorist ranks): 2 5 3 4 6 8 0
- A node qualifies if it is not taken, its rank byte (+0x14) matches, and its spawn byte (+0x17) is not 0. The type byte (+0x13) adds two limits: bit 1 means flying units only, bit 2 means small units only.
- Up to 30 candidates are collected and one is picked **uniformly at random**. The spawn byte is not used as a weight. The node is then marked taken.
- A large unit takes (x,y), (x,y+1), (x+1,y) and (x+1,y+1).
- Facing is rand(0..7).
- If no rank works, the unit is switched off and leaves the battle.
- RMP node layout (24 bytes): [0] row, [1] col, [2] z, [3] block (overwritten at load), [4..18] five links, [0x13] type, [0x14] rank, [0x17] spawn priority.

**Aliens and civilians.**
- Aliens (00457830) are always written with x = 0xFF, so they all go to nodes. The sub's own RMP supplies the nodes inside it. Some alien entries get extra items placed in the sub.
- Civilians (004582c0): 8 to 16 of them, from one of two templates chosen at random, x = 0xFF, side 2. They are created only by the port, island and both ship builders.

**Day/night and visibility (0041d150).** The craft footprint plus a 1-tile margin starts revealed. Base defence starts with the whole map revealed. Crashed versus landed sub is flag mission +0x4f: if it is set, tiles of the sub's MCD type 2 take random explosion damage at 75% (crash damage).

## Rules per mission

**1. Alien sub, crashed or landed (00451d20, type 0)** — all confirmed
- Map: square 5x5 blocks, or 6x6 if the sub is ufo03 or larger (sub index above 6). 4 levels.
- Terrain: rand(3) gives 0/1 = the globe region's terrain, 2 = seabed, 3 = coral. Remaps: 9→volc, 10→msunk, 11→pipes, 12→mu. Plane terrain forces 5 rows.
- The sub goes first (00455530) at a random free spot, with landing blocks under it.
- Then the X-COM craft (00455730). It tries up to 30 random free spots and takes the first one more than 1 block from the sub in rows or in columns. The gap test uses fixed widths of 2 rows and 1 column for the craft. After 30 tries it takes any free spot. Landing blocks go under it.
- Then the terrain fill (00455aa0; rand bounds inclusive):
  - seabed (00455bc0): three tries at a 2x2 of blocks 10–12; the rest 2–9
  - pipes (00455cf0): three 2x2 of 8–11; the rest 1–7
  - atlan (00455e20): two 2x2 of 10–11; the rest 1–9
  - mu and volc (00456200): two 2x2 of 9–11; the rest 1–8
  - gal (00456330): two 2x2 of 1–3; the rest 4–12
  - msunk (00456460): three 2x2 of 2–6; the rest 7–13
  - coral (00456590): three 2x2 of 9–11; the rest 1–8
  - plane (00455f50): fixed set pieces (2x2 13/14 at row 0, col 2; 2x2 15/16 at row 3, col 2; one random row each gets col 0 = 12, cols 1–2 = 8–11, col 3 = 6/7, col 4 = 4/5); the rest 1–3
- Soldiers start in the craft (slot table). Aliens go to nodes.

**2. Port terror (00454710, type 1, terrain 12 port)** — confirmed
- Map 5x5 blocks, 4 levels.
- The craft is placed with landing block PORT00 or PORT01, never in column 4. If the craft lands on any cell of column 4 the grid is reset and the craft placed again.
- Fill (00456890):
  - column 4, rows 0–4: PORT02–09 each
  - PORT20 (2x2) at row 0, column rand(0..2), only if that spot is free
  - two placements of a 2x2 PORT17–19, each tried up to 20 times, rows 0–3, columns 0–2
  - the rest PORT10–16
- Soldiers in the craft. 8–16 civilians plus aliens on nodes.

**3. Island terror (00453a50, type 1, terrain 13 island)** — confirmed
- Map 5x5, 4 levels.
- The craft is placed while the row count is temporarily set to 3, so it sits in rows 0–2. Landing block ISLAND00 or 01.
- Fill (00456a60):
  - row 3, columns 0–1: a 2x2 of ISLAND04 or 05; row 3, columns 3–4: the other one
  - (3,2) = ISLAND08–14; (4,2) = ISLAND07
  - one 2x2 of ISLAND02/03 in rows 0–1 (up to 20 tries)
  - the rest ISLAND08–14
- Soldiers in the craft. Civilians and aliens on nodes.

**4. Cargo ship or cruise liner, 2 stages**
- Stage 1 (00453dc0, type 9) — confirmed:
  - Map 7x3 blocks (70 rows by 30 columns), 4 levels.
  - It is 50/50 random whether you get cargo (terrain 11) or liner (terrain 19 linert).
  - Cargo: one CARGO00 (70x30) at cell 0.
  - Liner: LINERT01 (50 rows) at cell 0 and LINERT00 (20 rows) at cell 15 (row 5). LINERT02 is never used in this build.
  - The X-COM craft is fixed at row 0, column 1 (tile (0,10)). It is laid over the ship map and no landing blocks are used.
  - Soldiers in the craft; civilians and aliens on nodes.
  - To go on, survivors must stand on MCD special type 13 at the end. Others are marked side 3 (end check near 0040fd10 line 4380).
- Stage 2 (00454240, type 10) — confirmed:
  - Same 7x3 map. Cargo: CARGO01 at cell 0 + CARGO02 at cell 15. Liner: terrain 20, LINERB02 + LINERB03.
  - No craft. Survivors are carried over.

**5. Alien colony, 2 stages**
- Stage 1 (00452520, type 3, terrain 21 entry) — confirmed:
  - Map 6x6, 4 levels.
  - The grid is a fixed 3x3 of 2x2 blocks ENTRY00–08 in order, left to right then top to bottom.
  - The craft goes on one of 4 spots at random: (0,1), (0,4), (4,1), (4,4) in (row, col). Routes are switched off under it; there are no landing blocks because the grid is fixed.
  - Soldiers in the craft. Aliens via 00457830(13,4).
- Stage 2 (00452900, type 11, terrain 14 a_base) — confirmed:
  - Map 6x6, 4 levels.
  - A_BASE15 (2x2) at random (rows 0–4, columns 0–4); two random free cells = A_BASE00; three 2x2 tries (up to 10 each) of A_BASE11–13.
  - The rest: 61% A_BASE01–08, otherwise A_BASE07.
  - Wall parts at block seams are cleared on levels 0–2, which opens passages.
  - No craft. Survivors are carried over.

**6. Artefact site, 2 stages**
- Stage 1 (00454ad0, type 7, terrain 9 alart) — confirmed:
  - Map 5x5, 4 levels.
  - The craft goes at a random free spot on landing block ALART00.
  - Fill (004566c0): ALART09 (2x2 pyramid) at random, retried until it fits; up to two 2x2 of ALART10/11; the rest ALART01–08.
  - Soldiers in the craft.
  - Exit to stage 2 needs MCD special type 13 at the end.
- Stage 2 (00454e70, type 8, terrain 10 grunge) — confirmed:
  - Map 4x4, 4 levels.
  - GRUNGE15 (2x2) at random (rows 0–2, columns 0–2); two random cells = GRUNGE04; two 2x2 tries of GRUNGE11–14; the rest GRUNGE05–10.
  - Seam walls are cleared on levels 2–3.
  - No craft.

**7. X-COM base defence (00452230, type 2, terrain 18 xbases)** — confirmed
- Map 6x6, 4 levels. No craft.
- The grid is copied from the base's 6x6 facility grid: block = facility id, or XBASES20 for an empty or unfinished cell.
- Mapsetup removes walls between parts of large facilities.
- Soldiers have x = 0xFF, so they go to nodes, X-COM rank 1 first.
- Equipment goes in up to 5 General Stores (facility 7): at the stores block's origin + one of 16 random offsets (table 0048a678), z = 1.

**8. T'leth, 3 stages** (all 6x6 blocks, 2 levels, no craft)
- Stage 1 (00452e20, called from 0045a210 with the "rise" animation; type 4, terrain 15 Alship) — confirmed:
  - The 4 corners = ALSHIP00. ALSHIP01 at row 0, columns 1–4. ALSHIP03 at row 5, columns 1–4. ALSHIP02 at a random free cell in row 0.
  - Three 2x2 tries of ALSHIP11–17; the rest ALSHIP04–10.
  - Seam walls are cleared on level 1.
  - Soldiers go to nodes. Items are dropped at the ALSHIP01 block origin + a random offset, z = 0.
- Stage 2 (00453270, type 5, terrain 16 level): a fixed 3x3 of 2x2 blocks LEVEL01–09 — confirmed.
- Stage 3 (00453660, type 6, terrain 17 crypt): CRYPT01–09 laid out the same way — confirmed.
- Survivors of stages 1 and 2 must end on MCD special type 13.

**Stage order (004509b0):** after stage 1, colony goes to 00452900, T'leth to 00453270, then 00453660, artefact to 00454e70, and ship to 00454240.

## What I could not determine

1. **Where survivors start in stages 2 and 3.** The next-stage builders reload the previous stage's unit file. They keep the X-COM entries, drop the aliens and set byte 8 of each unit record to 0xFF, but I found no code that sets x back to 0xFF. Tactical node placement only handles units with x = 0xFF. So I can't say whether survivors keep their old tile or are placed on rank-1 nodes. My best guess is nodes, but it is not proven.
2. **How the map axes match the game's own x and y.** Row = MAP header byte 0 (Y) and column = byte 1 (X), as the loader shows. What facing 4 means on screen is an assumption (taking the usual X-COM convention, 4 = +Y).
3. **The other 16 bytes of each landing-table row, alien counts per race and mission, and the rank meaning of each node in each RMP** — I did not decode these. Reading the actual `.RMP` files would show which blocks carry rank-1 nodes for base defence and T'leth.
4. **DOS versions.** TACTICAL.elf and GEOSCAPE.elf were not checked against these Windows routines.
