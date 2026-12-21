# Bio-Drone combat

The installed TFTD GEODATA/OBDATA.DAT record 56 describes the downed Bio-Drone (inventory sprite 51 and floor sprite 47). Its power byte is zero. Use OpenXcom standard/xcom2 items.rul STR_BIODRONE_CORPSE for the death explosion, with power 120 and radius six. The downed shell is recoverable and cannot detonate again.

OpenXcom units.rul assigns special ability 3, strength 120 and death sound 57. [TileEngine::hit](https://github.com/OpenXcom/OpenXcom/blob/master/src/Battlescape/TileEngine.cpp) excludes stun weapons, HE, incendiary and melee. A direct AP, gauss or sonic round that drops the drone below its accumulated stun or kills it triggers the blast at its impact level. [ExplosionBState](https://github.com/OpenXcom/OpenXcom/blob/master/src/Battlescape/ExplosionBState.cpp) supplies the HE damage type. This project additionally allows a lethal Bio-Drone blast to trigger another live Bio-Drone. Ordinary HE remains excluded. Each link uses the tactical blast and terrain damage system.

On completed surface steps, [UnitWalkBState](https://github.com/OpenXcom/OpenXcom/blob/master/src/Battlescape/UnitWalkBState.cpp) calls [Tile::ignite](https://github.com/OpenXcom/OpenXcom/blob/master/src/Savegame/Tile.cpp) with power one and applies a strength-based floor hit. The remake also draws a persistent scorch on surviving floors. The marks are saved independently of active fires.

Run `godot --headless --fixed-fps 60 --path project --script ../tests/biodrone.gd` and `godot --headless --fixed-fps 60 --path project --script ../tests/tactical_fire.gd`.
