# How the original breaks terrain

Notes on the behaviour of the original game's tactical engine (DOS `TACTICAL.EXE`), worked out from the player's own
decompile (kept outside this project) and used as the rules to follow. No code is taken from it. Addresses are those of
the decompile's `TACTICAL.elf`. "Confirmed" means read from the code (the assembly where the C was unclear).

## The parts of a tile (confirmed)
A tile has four parts: floor, west wall, north wall, object. Each is an MCD record. The fields that matter here:
armour (byte 42), HE block (43), die part (44), flammable (45), material (50, called `u51` in the usual MCD layouts),
tile type (53: which of the four places the part belongs in), HE type (54) and HE strength (55).

## Breaking a part
- A part breaks when what reaches it is **at least twice its armour**. Armour is never compared on its own.
- It is taken away, and its die part is put in the place that the die part's own tile type names (usually the same
  place). A die part of 0 leaves nothing. On the lowest level a floor that is left empty becomes floor 1 (scorched sea
  bed), and that ends it.
- What is left over (the damage less twice the armour) goes on into the die part, which can break in turn: a strong
  enough hit can go through several stages at once.
- A part that explodes (HE strength, byte 55, of HE type byte 54) does so differently by what breaks it:
  - **a shot** (00024110 at 0x24209 tests the strength): it goes off at once on its tile, power = strength, radius
    strength / 10, as its HE type says (0 high explosive, 1 smoke; 00021150), and leaves no die part;
  - **a blast** (00021890 at 0x21948 tests the HE *type*, not the strength): only a part whose HE type is not 0 is
    queued (at most 50), and the queue goes off after the blast with the HE type as the kind (0x213b0), so always as
    smoke. A high explosive part (HE type 0: barrels, cars, the plane's tanks) broken by a blast leaves its die part and
    does not explode. There are no chains of high explosive in the original.

## A direct hit: shots, beams, sonic (FUN_00024110, confirmed)
Used for the part a shot strikes when the damage type is not one that explodes (AP, gauss, sonic and the like):
- damage = (power / 2 + random 0..power) x modifier / 100, so 50 to 150 % of the weapon's power (the same roll as for
  units), then a percentage for the damage type and the part's **material** (byte 50) from a table of 7 damage types x
  14 materials that the game keeps in `TACTICAL.EXE` (it is also used for units' armour classes). A modifier of 255:
  nothing happens. We read the table from the player's own file (`game/terrain_damage.cpp`); without it everything is
  100 %.
- Breaks at damage >= 2 x armour. Its test for armour 255 compares twice the armour with -2 and is never true, so a
  first part of armour 255 only needs 510 (no weapon of the game gets there); a die part of armour 255 does stop it.
- If the broken part explodes (HE strength), it leaves no die part; its explosion goes off and that is all.
- Otherwise the leftover is scaled by the same modifier again for each further stage: (damage - 2 x armour) x modifier
  / 100.
- One hit, one chance: damage is not added up over shots.

## Which shots explode (00022fe0, confirmed)
A projectile of damage type 2 (high explosive) explodes where it strikes, also when it strikes a unit: radius power /
20. Type 1 (phosphor) gives fire and type 5 (stun) gas, radius power / 30 and power / 20; neither does anything to
terrain. Grenades and charges the same, from their power (00025500). Nothing else of the explosion depends on the
weapon.

## How a blast spreads (FUN_000214b0, FUN_00030080, FUN_000222a0, FUN_00022c80, confirmed)
- The power (kept in a byte) is put on the blast's own tile, then eight sweeps go out, one per eighth of the compass:
  each of lines that go straight one way (north, east, south, west) and step aside diagonally now and then, with every
  slope from straight to fully diagonal in steps of 1 / radius.
- Along a line, distance counts 2 for a step straight on and 3 for a diagonal step; for every 2 the power drops by 10
  (not below 0). A line ends at a distance of 2 x radius + 1 (so radius + 1 tiles straight on), at the map's edge, or
  when the power is 0.
- Stepping from one tile to the next it loses twice the HE block of the wall between (straight on: one wall; round a
  corner: half the power goes each way, each half past two walls and the big-wall object on that corner). That is the
  power of the new tile (the strongest line counts). Then it loses twice the HE block of whatever object stands in
  the new tile before it goes on: an object shields what lies beyond it, not itself.
- **The blast stays on its level.** The code that should carry it to the levels above and below (00022c80) writes what
  it works out back into the blast's own tile, so it changes nothing.

## What a blast breaks (FUN_000215a0, FUN_00021890, confirmed)
For every tile with power p, in rows from north to south and west to east:
1. the floor of the tile above it (its ceiling),
2. the west wall of the tile to the east,
3. the north wall of the tile to the south,
4. its own floor, west wall, north wall and object,

each with the full p, no random part: breaks at p >= 2 x armour, armour 255 never; the leftover p - 2 x armour goes on
into the die part. A wall between two tiles of the blast is struck twice, once with each tile's power, so what is left
of it after the first can go at the second. A part that is left with more than twice its flammability catches fire.
Only high explosive does this; units are struck at the power of their own tile.

## What we do (game/terrain_damage.cpp, game/blast.cpp, bridge/tftd_map_combat.cpp)
All of the above, but no fire, no smoke and no phosphor flames yet (so a part queued by a blast does nothing). Not
made either: the explosion of power 120, radius 6 when a unit of race byte 10 is killed by a shot (0x235ed, 0x2578d)
and the power 180 + 0..70, radius 10 blast at 0x35520. Before (December 2026) we broke a part when a
direct hit's roll of 0 to 200 % reached the armour itself (about twice as easy, more for strong parts: a gauss rifle
took a port wall down in 1.6 shots on average, the original needs 61), high explosive shells did their damage as a
direct hit, blasts spread to other levels, grenades had radius power / 12 and the Displacer's torpedo 11.
