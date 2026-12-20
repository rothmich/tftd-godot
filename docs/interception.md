# USO interception

How the original fights an alien sub (USO) with X-COM craft, and how our 3D version keeps those numbers at its core
while turning the radar-strip window into a rendered underwater battle.

Part 1 is the original's rules, with sources. Part 2 is our design. Part 3 is a GDScript-ready data block for the
vertical slice (Barracuda; Ajax and D.U.P. Head; Survey Ship and Escort).

Sources, cited as below:

- **OXC rul**: OpenXcom's TFTD rules, `bin/standard/xcom2/*.rul` at commit `4a4bae5` (OpenXcom/OpenXcom master,
  December 2026), file and line. These are the numbers OpenXcom took from the original's data files.
- **OXC src**: OpenXcom's C++ at the same commit: `src/Geoscape/DogfightState.cpp` (DF), `src/Savegame/Ufo.cpp`,
  `Craft.cpp`, `CraftWeapon.cpp`, `CraftWeaponProjectile.cpp`, `src/Mod/RuleCraft.cpp`, `RuleCraftWeapon.cpp`,
  `src/Geoscape/GeoscapeState.cpp`, `src/Engine/Options.cpp`. Line numbers are that commit's. Behaviour only; no code
  is copied here.
- **Decompile**: `Z:/tftd-ref/decompiled/GEOSCAPE.elf` (the DOS Geoscape), routine addresses as Ghidra named them,
  all in `part_0001f4d0.c`:
  - `FUN_00031ad0` starts a dogfight
  - `FUN_00032a10` is one dogfight step (distance, firing, escape)
  - `FUN_00033090` resolves an X-COM projectile reaching the USO
  - `FUN_00033440` is the USO's shot
  - `FUN_000272f0` is the random number routine

  The per-weapon tables (projectile speed `DAT_00073478`, reload by stance `DAT_0007347e`) are in the data segment
  and were not decoded. Their values are OpenXcom's.

Where OpenXcom and the decompile differ, the table says which is which; our design follows the original.

---

## Part 1: the original

### 1.1 Units, the step and the window

- **Distance** is an integer on the radar strip. A fight opens at **640** with the craft heading for **560**
  (Standoff). The status-text timeout starts at 50 (decompile `FUN_00031ad0`: fields `0xe` = 0x280, `0xf` = 0x230,
  `0xc` = 0x32; OXC DF:235, `STANDOFF_DIST = 560` in DogfightState.h:27).
- **A weapon's range** in the rules is in eighths of that scale. A weapon fires when `distance <= range * 8`
  (decompile `FUN_00032a10`: `dist >> 3 <= weapon range`; OXC DF:940). The USO's gun works the same way
  (OXC DF:987; the decompile compares the distance with the USO's range field directly).
- **The step**: everything advances one tick at a time. In OpenXcom a tick is `Options::dogfightSpeed` = **30 ms**
  by default (Options.cpp:135, GeoscapeState.cpp:173). The original's tick rate isn't recovered, and it was tied to
  the DOS frame loop. All the numbers below are in steps.
- **The window can be minimised only at Standoff distance (560 or more)** (OXC DF:1318). While it's minimised the
  fight doesn't advance.

### 1.2 How the distance changes (the stances)

Each stance sets a **target distance**. Each step, the distance moves toward the target at a limited rate. In the
original that rate is a velocity with inertia, field `0x10` in `FUN_00032a10`:

- It **ramps by 1 per step**, up to **+4** when the craft is opening the range and down to **−2** when it's closing.
- It **eases off** when the gap left to the target is smaller than `8 × velocity`.
- It is zeroed on arrival.

OpenXcom drops the ramp and uses a flat **+4 / −2** per step (DF:788–803).

| Stance | Target distance (original, `FUN_00032a10` switch on field `0xd`) | OpenXcom | Fires? | Reload used |
|---|---|---|---|---|
| 0 Standoff | **560** | 560 (DF:1339) | no | none |
| 1 Cautious | **8 × range of the longest-range weapon that has ammo**; 560 if none | same (DF:1349–1362, `minimumDistance()` DF:1252) | yes | `reloadCautious` |
| 2 Standard | **8 × range of the shorter-range armed weapon**; 560 if none | same (DF:1371–1384, `maximumDistance()` DF:1278) | yes | `reloadStandard` |
| 3 Aggressive | **64** | 64 (DF:1405) | yes | `reloadAggressive` |
| 4 Disengage | **632** (0x278). The craft leaves once distance > **559** and the hold timer (field `0x34`) is 0 | 800; ends at > 640 (DF:1419, DF:1008) | no | none |

The targets are recomputed every step, so an empty weapon stops counting toward Cautious or Standard (OXC re-picks
the target when a weapon runs dry, DF:972–984).

**Forced retreat.** When a USO hit takes the craft past **half its damage capacity**:

- **Original** (`FUN_00033440`: `max/2 < damage && stance < 3` gives stance 0): Standoff, Cautious and Standard all
  drop to Standoff. Aggressive keeps fighting.
- **OpenXcom**: only Cautious does (DF:896–899).

### 1.3 Firing: X-COM craft

- A weapon fires when all of these hold (DF:940; decompile `FUN_00032a10`):
  - its countdown is 0
  - the stance is Cautious, Standard or Aggressive
  - `distance <= 8 × range`
  - it has ammo
  - the USO isn't crippled
- On firing, ammo drops by 1 and the countdown is set to the stance's reload (DF:1179–1214).
- Each weapon has its own countdown. The original keeps up to 15 projectiles in flight per weapon.
- **Torpedoes and cannon rounds** (projectile types 0–3) fly at `projectileSpeed` units per step: 8 for all TFTD
  ones (OXC rul craftWeapons.rul). The original also adds the craft's own range velocity to them (`FUN_00032a10`:
  `pos += speed[type] + field_0x10`). A projectile is spent once it has flown `8 × range` (CraftWeaponProjectile.cpp:89–110).
- **Beams** (types 4–5: Gauss, Sonic) resolve over 3 steps (state 8, then 4, then 2, then 1). The original uses
  state 16, halved each step, and checks the hit at 16.
- A projectile **hits or misses when it reaches the USO's distance**.
- **Hit chance** (OXC DF:833, "formula delivered by Volutar"; the decompile `FUN_00033090` passes `5 − size` to the
  roll in the same way):

  `chance% = (accuracy × (100 + 300 / (5 − size)) + 100) / 200`, integer division

  The size index is Very Small 0, Small 1, Medium 2, Large 3, Very Large 4. That gives these size factors:

  | Very Small | Small | Medium | Large | Very Large |
  |---|---|---|---|---|
  | 0.80 | 0.875 | 1.00 | 1.25 | 2.00 |

  The `+ 100` before the division by 200 is the rounding to the nearest point; there is no second step. 100 or more
  always hits.
- **Damage per hit** is uniform from `damage/2` to `damage`, inclusive (DF:836; decompile `FUN_00033090`
  `(rnd + dmg)/2`).
- **Firing stops the moment the USO is crippled**. So a USO is destroyed outright only if the hit that crosses half
  its hit points also reaches the whole of them.

### 1.4 Firing: the USO

- A USO has **one gun**, with `power`, `range` (×8) and `reload` in OXC rul ufos.rul. Power 0 or range 0 means
  unarmed: the Survey Ship.
- It fires when its countdown is 0 and `distance <= 8 × range` (DF:987–1000; decompile `FUN_00032a10` near its end).
- **Countdown after a shot**: `cd = max(1, reload − 2 × difficulty)`, then `countdown = cd + random(0, cd)`
  (OXC DF:1230–1233). The original uses a random roll in `FUN_00032a10` / `FUN_000272f0`.
- **The countdown is the USO's own**: it ticks once per step however many craft are fighting it. The original marks
  the USO "processed this step" with flag 0x20; OXC uses `setInterceptionProcessed`, DF:747.
- **Its shot is a beam that resolves at once**:
  - **Hit chance 60%**: OXC sets accuracy 60 (DF:1238). The original hits when its roll is over 40 (`FUN_00033440`).
    The original's random routine `FUN_000272f0(n)` returns 0 to n inclusive. If the roll there is `random(100)`
    (the argument is passed in a register and wasn't recovered), the chance is 60 in 101, **59.4%**, not 60%. Low
    confidence; we use 60%.
  - **Damage** is uniform from **0 to power**. A 0 does nothing (DF:889–892).
- Difficulty is 0 Beginner, 1 Experienced, 2 Veteran, 3 Genius, 4 Superhuman.
- **Target with several craft**:
  - OpenXcom: the USO shoots at the first craft that comes within its range (`shootingAt`). It keeps that target
    until the craft leaves range (DF:989–1005).
  - Original: one dogfight per step gets the USO's attention, through the counters `DAT_000784ae` and
    `DAT_000784b2` in `FUN_00032a10`.

### 1.5 Crippled, destroyed, escaped, lost

- **USO crippled** when its damage is **more than half its hit points** (`Ufo::isCrashed`, Ufo.cpp:437;
  `FUN_00033090` message 0x1c).
- **USO destroyed** when its damage is **at least its hit points** (Ufo.cpp:447; `FUN_00033090` message 0x1b).
  - A destroyed USO scores **2 × score** for X-COM; a crippled one scores **1 × score** (DF:1093–1135).
- **Crash site or nothing**:
  - **Crippled over the globe's sea-floor polygons**: it sinks and becomes a **crash site** that lasts **24 to 96
    hours** (`random(24, 96) × 3600` s, DF:1146).
  - **Crippled where there's no sea-floor polygon**: it's treated as destroyed and leaves **no site** (DF:1138–1143).
    In TFTD, water-only craft can't engage over land anyway ("UNABLE TO ENGAGE ENEMY WHEN AIRBORNE",
    GeoscapeState.cpp:890).
  - **Destroyed**: there is never a site.
- **Retaliation** after a USO is shot down: odds `100 − 4 × (24 − difficulty)`, so **4% to 20%** (DF:1057–1062).
  The target is half the time the USO's mission region, less `6 × difficulty`, and otherwise the craft's base region.
- **Escape**:
  - **The break-off timer** starts when the first craft engages:
    `breakOffTime + random(0, breakOffTime) − 30 × difficulty`, at least 1 step (DF:508).
  - It ticks once per step and is shared by every craft on that USO.
  - At 0, the USO goes to full speed (DF:768).
  - **Faster than the craft**: the status reads "ALIEN FLYING SUB ESCAPING!" (`STR_UFO_OUTRUNNING_INTERCEPTOR`) and
    the distance opens by **8 per step** (original `FUN_00032a10` sets velocity 8; OXC opens by 4, DF:806). The fight
    ends at distance **> 960** (original 0x3c0; OXC > 640).
  - **No faster than the craft**: it can't get away while the craft keeps after it.
- **Craft damaged**:
  - `getDamagePercentage = floor(100 × damage / damageMax)`.
  - **Over half**: the stance drops to Standoff (see 1.2).
- **Craft lost**:
  - **Original**: when **damage > damageMax**, strictly greater, the craft is destroyed with all aboard
    (`FUN_00033440`: `if (damageMax < damage)`, message 0xc). The damage is then clamped to the maximum. So a
    Barracuda left at exactly 120 of 120 survives.
  - **OpenXcom**: at **damage ≥ damageMax** (`Craft::isDestroyed`, Craft.cpp:918).
  - **We follow the original**: lost only when a hit carries the damage past `damage_max`.
- **After the fight**:
  - A craft that won, with no soldiers or vehicles aboard, **returns to base**. So does a craft that disengaged
    (DF:1015–1030).
  - Low fuel ends the fight at once (DF:738).
- **At base**:
  - **Repairs**: `repairRate` HP per hour, default **1** (RuleCraft.cpp:31; GeoscapeState.cpp:1401). So 60 damage
    on a Barracuda is 60 hours in the pen.
  - **Rearming**: `rearmRate` rounds per hour, default 1 (RuleCraftWeapon.cpp:29; CraftWeapon.cpp:133). Each round
    takes a clip item from the base's stores. With no clip in stores the weapon stays short.
  - **Refuelling**: every 30 minutes (GeoscapeState.cpp:1263).
- **Depth**:
  - The USO's depth is one of **1 Shallow, 2 Normal, 3 Deep, 4 Very Deep** (OXC altitude strings, xcom2 en-US.yml).
  - A craft can't engage below its `maxAltitude` ("UNABLE TO ENGAGE ENEMY AT THIS DEPTH", GeoscapeState.cpp:886).
  - **The Barracuda's is 3: it can't fight at Very Deep.**
- **Simultaneous fights**: at most **4** at a time (GeoscapeState.cpp:876: `_dogfights.size() + … >= 4`). The cap
  is **global**: 4 craft in combat across all USOs, not 4 per USO.

### 1.6 The slice in numbers

**Barracuda** (OXC rul crafts.rul:40–52):

- Damage capacity 120. It drops to Standoff past 60 (original rule). It's lost only past 120: at exactly 120 it
  survives (original rule, 1.5).
- Speed 2400, acceleration 3, fuel 800, refuel 50 per 30 minutes.
- 2 weapon slots.
- Depth limit 3 (Deep).
- Cost $600,000. Score 250.

**Ajax launcher** (craftWeapons.rul:2–16; items.rul:2–12):

- Damage 60: **30 to 60 per hit**.
- Range 32: **256** units.
- Accuracy 70.
- Reload: Cautious 64, Standard 48, Aggressive 32 steps.
- Ammo 6, projectile speed 8, rearm 1 an hour.
- Launcher $16,000 (size 0.8). Torpedoes $3,000 each (size 0.4, 1 a clip).

**D.U.P. Head launcher** (craftWeapons.rul:17–31; items.rul:13–23):

- Damage 110: **55 to 110**.
- Range 50: **400** units.
- Accuracy 80.
- Reload: Cautious 96, Standard 72, Aggressive 48 steps.
- Ammo 3, rearm 1 an hour.
- Launcher $17,000 (size 1). Torpedoes $9,000 each (size 1.5).

**Survey Ship** (ufos.rul:2–11):

- Very Small. 60 HP: **crippled at more than 30**, destroyed at 60.
- Speed 2000. **Unarmed**.
- Break-off time 200: escapes after **200 + random(0,200) − 30 × difficulty** steps. But it's slower than a
  Barracuda, so it can't outrun one.
- Score 50.

**Escort** (ufos.rul:25–34):

- Small. 300 HP: **crippled at more than 150**, destroyed at 300.
- Speed 2800: **faster than a Barracuda**, so it escapes when its timer runs out.
- Gun: power 30 (**0 to 30**, 60% to hit), range 13 (**104** units), reload 56.
- Break-off time 250. Score 75.

**Hit chances in the slice**:

| | Survey Ship (Very Small) | Escort (Small) |
|---|---|---|
| Ajax (70) | **56%** | **61%** |
| D.U.P. Head (80) | **64%** | **70%** |

**What that means**:

- **One Ajax hit cripples a Survey Ship** 30 times in 31, since 31 to 60 damage is over 30. It destroys it
  outright (no site) only on a 60, 1 time in 31.
- **One D.U.P. hit destroys a Survey Ship 51 times in 56 (91%)**: any roll of 60 or more. So against Survey Ships
  the D.U.P. Head usually costs you the crash site.
- **An Escort needs about 4 Ajax hits** (45 on average; cripple at more than 150) or **2 D.U.P. hits** (82.5 on
  average).
  - Destroying it outright is impossible for both. No single hit can carry it from 150 or less to 300, and firing
    stops at the cripple.
  - A full Barracuda (2 Ajax, 12 torpedoes at 61%) cripples an Escort about 99% of the time if it has the time.
- **The Escort's gun reaches 104 and the Ajax reaches 256.** On Cautious or Standard a Barracuda with Ajaxes is
  never shot at.
  - Each hit is 15 on average. At 60% that's about 9 per shot, so about 7 shots on average to push a Barracuda past
    60.
- **The Escort can get away.** Its break-off is 250 to 500 steps on Beginner and 130 to 380 on Superhuman. The
  Barracuda needs about 190 steps to close from 640 to 256 (at −2 a step), then about 3 Standard salvos
  (48 steps apart). The original's real tension is a race against that timer.

### 1.7 Tables for later

**X-COM craft** (OXC rul crafts.rul; repairs default to 1 HP an hour):

| Craft (rul line) | Damage cap | Speed | Accel | Fuel | Weapons | Depth limit | Notes |
|---|---|---|---|---|---|---|---|
| Triton (2) | 160 | 790 | 2 | 1400 | 0 | 4 | transport, can't fight |
| Barracuda (40) | 120 | 2400 | 3 | 800 | 2 | 3 | interceptor |
| Manta (53) | 400 | 4600 | 10 | 30 Zrbite | 2 | 4 | interceptor |
| Hammerhead (64) | 960 | 4030 | 9 | 60 Zrbite | 1 | 4 | transport + 1 weapon |
| Leviathan (98) | 1250 | 5800 | 9 | 50 Zrbite | 2 | 4 | transport, 2 weapons |

`project/geoscape/geo_state.gd` `CRAFT_TYPES` has different speeds: Triton 1250, Hammerhead 2650, Leviathan 4800.
The interception compares USO and craft speeds to decide an escape, so both must come from the same table. Use
these.

**Craft weapons** (OXC rul craftWeapons.rul; reloads are steps for Cautious / Standard / Aggressive):

| Weapon (line) | Dmg (per hit) | Range (units) | Acc | Reload C/S/A | Ammo | Rearm/h | Kind | Hit% VS / S / M / L / VL |
|---|---|---|---|---|---|---|---|---|
| Ajax (2) | 60 (30–60) | 32 (256) | 70 | 64/48/32 | 6 | 1 | torpedo, speed 8 | 56 / 61 / 70 / 88 / 100 |
| D.U.P. Head (17) | 110 (55–110) | 50 (400) | 80 | 96/72/48 | 3 | 1 | torpedo, speed 8 | 64 / 70 / 80 / 100 / 100 |
| Craft Gas Cannon (32) | 15 (7–15) | 8 (64) | 25 | 4/4/4 | 200 | 50 | rounds, speed 8 | 20 / 22 / 25 / 31 / 50 |
| P.W.T. Cannon (48) | 200 (100–200) | 60 (480) | 100 | 64/48/32 | 2 | 1 | torpedo, speed 8 | 80 / 88 / 100 / 100 / 100 |
| Gauss Cannon (63) | 90 (45–90) | 20 (160) | 35 | 24/24/24 | 50 | 50 | beam | 28 / 31 / 35 / 44 / 70 |
| Sonic Oscillator (78) | 150 (75–150) | 55 (440) | 50 | 24/24/24 | 100 | 100 | beam, no clip | 40 / 44 / 50 / 63 / 100 |

Clips and launchers (OXC rul items.rul):

| Item | Clip / price |
|---|---|
| Ajax Torpedoes | 1, $3,000 |
| D.U.P. Head Torpedoes | 1, $9,000 |
| Gas Cannon Rounds (x50) | 50, $1,240 |
| Gauss Cannon Ammo | 1, made only |
| Pulse Wave Torpedoes | 1, made only |
| Sonic Oscillator | needs no clip |

**USOs** (OXC rul ufos.rul):

| USO (line) | Size | HP | Crippled at > | Speed | Gun power (dmg) | Range (units) | Reload | Break-off | Score |
|---|---|---|---|---|---|---|---|---|---|
| Survey Ship (2) | Very Small | 60 | 30 | 2000 | 0 (unarmed) | 0 | 56 | 200 | 50 |
| Escort (25) | Small | 300 | 150 | 2800 | 30 (0–30) | 13 (104) | 56 | 250 | 75 |
| Cruiser (51) | Small | 300 | 150 | 2600 | 25 (0–25) | 35 (280) | 48 | 300 | 125 |
| Heavy Cruiser (77) | Medium | 450 | 225 | 3800 | 60 (0–60) | 20 (160) | 48 | 500 | 250 |
| Hunter (104) | Medium | 500 | 250 | 4500 | 50 (0–50) | 18 (144) | 32 | 500 | 250 |
| Battleship (131) | Large | 1400 | 700 | 4200 | 120 (0–120) | 50 (400) | 24 | 2000 | 500 |
| Dreadnought (160) | Very Large | 3400 | 1700 | 4800 | 140 (0–140) | 60 (480) | 24 | 4000 | 700 |
| Fleet Supply Cruiser (189) | Large | 2000 | 1000 | 3400 | 70 (0–70) | 38 (304) | 24 | 3000 | 400 |

---

## Part 2: our 3D interception (hybrid)

### 2.1 Principles

- **The original's numbers decide every outcome.** These all keep the formulas and values of Part 1:
  - hit chance, damage rolls, hit points and the cripple/destroy thresholds
  - ranges and reloads by stance, ammo
  - the USO's gun and its countdown, the break-off timer and the escape rule
- **The live orders are additions on top**, each with a cost and a cooldown. A player who never touches them gets
  the original's fight, played out in 3D.
- **3D is presentation plus geometry.** Range becomes a real 3D distance between hulls. Depth becomes layers. Hits
  land on real points of the model.

### 2.2 Time and distance

- **The step is 0.1 s of fight time** at 1× (a fixed 10 Hz simulation in `_physics_process`, with rendering
  interpolated between steps).
  - The speed buttons are **1×, 2× and 4×** (4× is about OpenXcom's 30 ms step) and **Pause**.
  - Orders can be given while paused.
- **1 distance unit = 2 m.** So:

| Distance | Units | Metres |
|---|---|---|
| Start | 640 | 1280 |
| Standoff | 560 | 1120 |
| Aggressive | 64 | 128 |
| Ajax reach | 256 | 512 |
| D.U.P. reach | 400 | 800 |
| Escort gun | 104 | 208 |
| Escape | 960 | 1920 |

  - The hulls are at their real size: Barracuda about 14 m, Survey Ship 11.6 m across its walls (11.9 m over the
    corner ribs), Escort 16.4 m long.
- **Range rate** is the original's ramped velocity in units per step: +1 a step up to +4 (opening, 80 m/s) or down
  to −2 (closing, 40 m/s), easing off within `8 × v` of the target.
  - This is the **radial** motion only. The craft also orbits and banks (cosmetic, chosen to keep bearing spacing
    with other craft and a clear line of fire).
- **Torpedoes run at 8 units per step (160 m/s: supercavitating)** plus the launch platform's range velocity, as in
  the original. An Ajax at full range is about a 3.2 s run; a D.U.P. at full range about 5 s.
  - They're **rendered as real models with a cavitation bubble trail**.
  - **The hit roll happens when the torpedo reaches the target's range**, with the modifiers in 2.4. A miss runs
    past and detonates at the end of its run (8 × range units flown) as a distant flash.
- **Typical slice timings at 1×** (Beginner):

| Event | Steps | Seconds |
|---|---|---|
| Close from 640 to Ajax reach | about 190 | 19 |
| Ajax Standard reload | 48 | 4.8 |
| Escort shot interval | 56–112 | 5.6–11.2 |
| Escort break-off | 250–500 | 25–50 |
| Survey Ship break-off | 200–400 | 20–40 |

  That makes a fight 30 to 90 seconds long.

### 2.3 Geometry

- **The arena** is a sphere of water of radius **2 km (1000 units)** centred on the USO and **moving with it**, at the
  USO's Geoscape depth band. So every distance the fight uses lies inside it: the start (640 units, 1.28 km),
  Disengage (632) and escape (960, 1.92 km).
  - Nothing is drawn at the sphere's edge. The murk limits what's seen to a few hundred metres anyway (see 2.9).
  - The scene has a **surface** above (light shafts at Shallow and Normal, none at Deep and below).
  - It has a **sea floor** below (seen at Deep and Very Deep) and a **thermocline**: a shimmering density layer.
- **Two layers**: the **Upper** and **Lower** layer either side of the thermocline. The fight's layers are:

| USO band | Upper layer | Lower layer | USO starts in |
|---|---|---|---|
| Shallow (1) | 1 | 2 | Upper |
| Normal (2) | 2 | 3 | Upper |
| Deep (3) | 3 | 4 | Upper |
| Very Deep (4) | 3 | 4 | Lower |

  - A craft may enter a layer only if the layer's band ≤ its `max_depth`.
  - So a Barracuda (3) can never dive into the Lower layer at Deep. It can't be in a Very Deep fight at all (the
    original's rule, checked on the Geoscape before the fight).
- **Range** is the true 3D distance between hull centres in units. The two layers' mid-planes are **80 m (40 units)
  apart vertically**, so a craft across the layer is at least that far off; that gap is already in the 3D distance
  and **nothing is added on top**. Every range test (weapon reach, the USO's gun, stance targets) uses that range.
- **Stance = preferred range band.** Each stance's target distance is Part 1's. The controller holds the range
  within ±8 units of it.
  - Standoff and Disengage never fire.
  - Cautious, Standard and Aggressive fire automatically when a weapon is ready and in reach, with that stance's
    reload.
  - The original's forced drop to Standoff past half damage applies (damage > `damage_max / 2`; not in Aggressive).
  - **A craft forced to Standoff can pick a firing stance again** at once, as in the original. It's forced back only
    by the next USO hit that lands while it's still past half.
- **Bearings**: craft keep apart. Craft *k* of *n* holds a bearing offset round the USO:

| Craft | Offset |
|---|---|
| 1 | 0° |
| 2 | +60° |
| 3 | −60° |
| 4 | 180° |

  They swim in from the side they arrived from.

### 2.4 Live orders

There are four live orders, on buttons and keys, beside the stance buttons. Each shows its cooldown as a ring.

**Fire now** (per weapon; keys 1 / 2):

- **Effect**: fires the chosen weapon at once, in any stance (Standoff and Disengage included), if it has ammo and
  the range ≤ 8 × range. The torpedo's run limit is unchanged: a shot out of reach is refused with a buzz.
  - Allowed when the weapon's countdown is 0, or **at least half of the reload it was set to has elapsed** (a snap
    shot). The reload is the one in force when the countdown was set: the stance's reload, or a snap shot's repaid
    countdown (below).
- **Costs**:
  - **−15 accuracy** (to the weapon's accuracy before the size factor). For example, an Ajax against a Survey Ship
    drops from 56% to 44%.
  - **A snap shot borrows time and pays it back**: the weapon's next countdown is **the stance's reload plus the
    steps the snap skipped** (what was left on the countdown when it fired). So over any stretch the weapon never
    fires more often than once a reload; a snap only moves one shot earlier and the next one later by the same
    amount. Snapping every time gives the same rate of fire as waiting, at −15 accuracy.
  - **One debt at a time**: a weapon that snapped can't snap again until it has fired on its own reload (its
    borrowed time paid back). So a chain of snaps never creeps a whole reload ahead, and over a fight snapping never
    fires more than waiting (test case 6).
  - No cooldown beyond the weapon's own.
- **Use**: one shot while disengaging through D.U.P. reach (400 units; no weapon reaches the Standoff distance of
  560), or a snap shot at an Escort whose break-off timer is about to run out, where an earlier shot is worth the lost
  accuracy. Otherwise it's worse than waiting: the same number of shots, each less likely to hit.

**Evade** (key E):

- **Effect**:
  - For **2.0 s** (20 steps) the craft jinks: hard turns, a noisemaker decoy and bubble curtain.
  - **If it's the USO's target, the lock breaks.** The USO re-acquires as in 2.5 (1 s, its countdown still
    ticking). **A lock break never resets the USO's countdown**: if the countdown reaches its charge point
    while the USO has no target, the charge waits for the re-acquire, so a lock break delays a shot by at most 1 s.
    **A new lock always charges in full**: a lock broken mid-charge leaves the countdown at the charge point, so the
    shot after the re-acquire still gives its whole 0.6 s warning (at most 0.6 s more delay).
  - **If the USO is charging a shot at this craft** (its 0.6 s charge, see 2.5) when Evade is pressed, that shot
    **still fires at this craft, rolling 20% to hit instead of 60%**. Then the USO sets its normal countdown, and the
    lock breaks.
  - **The USO adapts**: the shot after a shot degraded by Evade can't be degraded (by any craft). So at most every
    other USO shot rolls 20%.
- **Costs**:
  - The craft's range velocity is forced to **+2 a step** (it opens 40 units, 80 m).
  - **Its weapon countdowns don't tick** for the 2 s.
  - Its torpedoes already running are unaffected.
- **Cooldown 10 s** (100 steps).
- **Balance**: however many craft take turns, at most every other USO shot drops to 20%. The USO's average chance
  falls from 60% to at best 40%: a third less damage. Each use gives up 2 s of the craft's reloads and opens the
  range 40 units. Evading away from the charge only buys the 1 s re-acquire delay; with two craft alternating that
  is at most 10 steps in each 50, and the USO keeps at least 80% of its rate of fire.

**Dive / Climb** (keys D / C):

- **Effect**:
  - The craft crosses the thermocline to the other layer in **3.0 s** (30 steps). It doesn't fire, and its
    countdowns don't tick.
  - Range velocity is 0 (the vertical leg only). It's refused if the layer is too deep for the craft.
  - **On arrival in the other layer from the USO**:
    - **If the craft was its target, its lock breaks** (as Evade: re-acquire, countdown untouched). Re-acquiring
      prefers a craft in the USO's own layer (2.5), so with other craft still in its layer it turns to them.
    - The craft's own **first shot after arrival, within 5 s, gets +10 accuracy** (an ambush from the shadow zone).
  - **The USO's fire countdown ticks at half rate only while its current target is across the layer** (its sonar
    can't see well through the thermocline). Craft across the layer that aren't its target don't slow it.
- **Costs**:
  - Torpedoes fired across the layer at other times get **−10 accuracy** (the homing head loses the target in the
    layer).
  - The vertical gap (at least 80 m, 40 units) is part of the 3D range (2.3).
- **Cooldown 15 s** (150 steps).
- **The USO answers**: an armed USO **follows into the other layer when every craft within its gun's reach is
  across** (none left in its own layer to shoot). It waits **8 to 12 s** (random) of that being so, then crosses in
  3 s without firing. If a craft within reach comes back into its layer first, the wait is cancelled. So the advantage
  is temporary.
  - An unarmed USO (the Survey Ship) heads for the layer away from the craft that has hit it last.
- **First shot**: if the craft **arrives at the fight already across the layer** (the player picks "approach from
  above" or "approach from below" in the launch dialog, if the layer is reachable), the USO's first fire countdown
  starts at its full random value instead of 0. So the craft gets the first shot.

**Stance buttons**: Standoff, Cautious, Standard, Aggressive and Disengage, exactly as Part 1. A craft in
Standoff, Disengage or mid-manoeuvre doesn't fire automatically.

**Hold fire** (per weapon; Shift+1 / Shift+2, or the weapon's name on the panel): the weapon fires only on Fire now,
and Cautious and Standard keep to the reach of the weapons still firing (OpenXcom's weapon toggle). It is there for
the D.U.P. Head against a Survey Ship: one D.U.P. hit (55 to 110 against 60 hit points) destroys it outright 9 times
in 10, leaving no crash site, so a fight that opens with a weapon whose average hit would finish the sub says
"D.U.P. MAY DESTROY IT: SHIFT+2 HOLDS ITS FIRE".

**Out of ammunition**: a craft whose launchers are all empty, its last torpedo run, turns to Disengage on its own
("OUT OF AMMUNITION: DISENGAGING").

**Why none of them dominates**:

- Fire now always trades accuracy, and a snap shot's borrowed time is paid back: it never raises the rate of fire.
- Evade can degrade at most every other USO shot, however many craft take turns, and never silences the gun.
- Evade and Dive both stop your own reloads.
- Dive slows the USO only while its current target is across, and its edge expires when the USO follows.
- None of them changes the hit points, damage or the escape timer.
- The best a perfect player gains is taking about a third less damage, plus one or two earlier shots.

### 2.5 The USO in 3D

- **It swims on its mission course** at its Geoscape speed until engaged. Then it **holds course**.
  - In the original it doesn't fight the range at all: the craft does. Our craft own the range too.
- **It turns its weapon face toward its target**: the bow face (`Weapon_1` marker on the model).
- **The gun** (armed USOs) follows Part 1:
  - It fires when its countdown is 0 and its target is within 8 × range.
  - Countdown after a shot: `cd + random(0, cd)`, with `cd = max(1, reload − 2 × difficulty)`.
  - 60% to hit. Damage uniform from 0 to power.
  - **New: a 0.6 s charge tell** (6 steps) before each shot: a glow builds on the weapon face and a rising hum
    plays. **The charge is the last 6 steps of the countdown**: it starts when the countdown reaches 6, and the shot
    resolves when it reaches 0, so the USO fires exactly as often as in the original. (A countdown set below 6 charges
    for what's left.) That's the window for Evade.
  - **Its shot is a sonic pulse beam**: a refracting shock ring with a bubble wake along the line and an impact
    shudder.
- **Target choice** with up to 4 craft:
  - **It keeps its lock** on a target while that target stays within its gun's reach. A lock breaks on Evade, on
    crossing the layer, on leaving reach, or on the target being destroyed.
  - **It picks a new target** among the craft within reach:
    1. Prefer its own layer.
    2. Then the nearest. Craft within 8 units of the nearest count as equally near.
    3. Among those, the most damaged (to finish it off).
  - It **waits 1.0 s** (10 steps) after a lock breaks before choosing again (re-acquiring). Its countdown ticks
    during that second.
- **Shared timers**:
  - **One break-off timer and one gun countdown per USO**, however many craft (as the original).
  - The break-off timer starts when the first craft enters the fight.
- **Escape**: when the timer runs out, the USO turns for the arena's edge at full speed.
  - **Each craft slower than the USO** loses range at **8 units per step**. It's shown as the USO pulling away into
    the murk with the status "ALIEN SUB ESCAPING!".
  - A craft as fast or faster keeps the range (it can chase).
  - **The USO has escaped when every craft is past 960 units** or has disengaged. It then goes back to the
    Geoscape at full speed on its course.

### 2.6 Up to 4 craft in one fight

- **One fight per USO** with up to 4 X-COM craft. **The cap of 4 is global, as in the original**: at most 4 craft in
  combat at once across all USOs. Two USOs can be fought at the same time (each fight in its own window, switched
  like the craft), as long as the craft in both together are no more than 4. A craft reaching a USO while 4 are
  already fighting waits on the Geoscape until a place frees.
- **Each craft keeps its own stance, weapon countdowns, ammo and orders.**
  - The selected craft's buttons are shown. Tab and F1 to F4 switch between them.
  - A hotbar shows each craft's hull, ammo and stance.
- **A craft joining late** enters at 640 units on its own bearing.
  - It can't join an escaping USO unless it's faster.
- **Credit**: the craft whose hit cripples or destroys the USO is `shot_down_by`.
- **When a USO is crippled, every craft's firing stops** (the original's rule).
  - Torpedoes still running at that moment **don't roll**: they run past and self-destruct. OXC resolves a hit only
    while the USO isn't crashed (DF:830), so a crash site is never lost to a torpedo already fired.
  - With several craft this matters: two torpedoes from two craft arriving on the same step resolve in craft order,
    and the second is ignored if the first cripples.

### 2.7 How damage shows

**On the X-COM craft** (by `damage` against `damage_max`; cosmetic, except the original's two rules: the forced
retreat past half and the loss past the whole). The bands' edges are the rules' own, so Flooding starts exactly where
the forced retreat does:

| State | Damage (Barracuda, of 120) | What's shown |
|---|---|---|
| Intact | 0 | clean hull |
| Scarred | over 0, up to a quarter (1–30) | scorch decals at the hit point, a burst of sparks and debris, a brief air-bubble stream |
| Holed | over a quarter, up to half (31–60) | one **breach** decal (torn plating, dark interior) with a **steady leak** of bubbles; a hull-groan sound |
| Flooding | over half, up to three quarters (61–90) | two or more breaches. Trim goes 5–10° down by the bow or stern (the flooded side) and the running lights flicker. **The stance drops to Standoff unless Aggressive** (Part 1). Alarm klaxon in the cockpit audio |
| Critical | over three quarters, up to all of it (91–120) | **fires inside** seen through the canopy and from vents, as orange glow with boiling gas bubbles (no open flame in water); smoke-dark water trailing; heavy list; sparks at every hit point. At exactly 120 the craft still survives (original rule) |
| Lost | a hit past `damage_max` | the pressure hull fails. Implosion flash and shock ring, the hull folds and breaks in two, the pieces sink trailing bubbles. Craft and crew are lost |

**On the USO**:

- Each hit is **a hit on the sub's own battle map** ("Hits on the alien sub are the battle's own damage", below): the
  warhead's blast breaches the pressure hull (`hull_blast_power`: 200 plus a quarter of the hit's damage, so Ajax
  207–215 and D.U.P. Head 213–227, against hulls that break at 200) and the model shows the battle's own wreck pieces
  where it broke. A breach decal, venting gas and a fire's flicker mark **only a hit that broke parts of the map**, at
  the tile it broke, so the fight never shows damage the crash site won't have.
- Past 25%: the drive glow stutters.
- **Crippled** (> 50%):
  - The drive ring goes dark and the ship loses trim.
  - It **sinks**, nose down, trailing debris and a venting plume, out of the arena's floor or into the murk.
  - Status "ALIEN SUB CRIPPLED: SINKING". The camera follows it down for 3 s.
- **Destroyed** (≥ 100%): an internal detonation, the hull bursts along its seams, a debris cloud. Status "ALIEN SUB
  DESTROYED".

**Hit feedback for every shot**:

- A torpedo hit: a detonation sphere, a shock ring, the camera shaking with distance, the sound muffled through water.
- The sounds (interception/sfx.gd, made by the game rather than read from its files): the refusal buzz, the charge's
  rising hum (2.5), the USO's pulse, a torpedo leaving its tube, blasts muffled by the water, the hull groaning when a
  craft is holed or the sub crippled, the cockpit klaxon when the selected craft starts flooding, and the implosion of
  a lost hull. Each is quieter with the camera's distance.
- A miss: the torpedo streaks past and detonates later and far off.
- A damage number floats briefly over the target if the option is on.

### 2.8 Ending and what goes back to the Geoscape

The fight ends when:

- the USO is crippled or destroyed: 3 s of epilogue, then the window closes
- every craft has disengaged, is lost or is past 960 units from an escaped USO
- a craft runs low on fuel: that craft leaves; the fight goes on with the others. Until the fight carries each craft's
  fuel, a craft chasing an escaping USO gives up after `CHASE_STEPS` (60 s), with "LOW ON FUEL: BREAKING OFF"; with
  the out-of-ammunition disengage (2.4) every fight ends on its own

It returns one dictionary:

```gdscript
{
	"uso_id": 17,
	"result": "crashed",          # "crashed" | "destroyed" | "escaped" | "broke_off"
	"uso_damage": 182,            # carried on the USO if it escaped or the craft broke off (as OXC keeps Ufo damage)
	"shot_down_by": 4,            # craft id, or -1
	"site": {"lat": 24.1, "lon": 330.2, "depth": 2, "hours": 61},   # only for "crashed"; hours = rng.randi_range(24, 96)
	"score": 75,                  # crashed: score; destroyed: 2 * score; else 0
	"crafts": [
		{"id": 4, "damage": 38, "lost": false, "ammo": [2, 4], "status": "back"},
		# lost craft: {"id": 9, "damage": 120, "lost": true, ...} -> removed with its crew
	],
}
```

What the Geoscape does with each result:

- **crashed**: the USO is removed and a crash site is placed where it sank.
  - It's placed over a sea-floor polygon. If there's none under it, it counts as destroyed instead (Part 1).
  - The craft go home, unless a craft carries soldiers. Then it can be sent on to the site.
- **destroyed**: the USO is removed. There's no site, and the score is doubled.
- **escaped**: the USO goes on with its damage. The craft go home or may chase again later.
- **broke_off**: the USO goes on with its damage. The craft go home.
- **Every craft that fought and survived goes `"back"`** (home):
  - **Repairs** at 1 HP an hour (status "Repairs") while damage > 0.
  - Then **rearming** at `rearm_rate` an hour from the base's stores.
  - Then refuelling.
- **Retaliation** follows on crashed or destroyed with Part 1's odds.

How it is wired now (geoscape/geoscape.gd, geoscape/geo_state.gd):

- A craft reaching a USO opens "Engage?". **Attack** takes every armed craft over that USO (`interceptors_at`, at
  most 4; a craft with no `weapons` cannot fight and can only break off) into the interception with
  `interception_for` in Engine's `tftd_interception`: the USO's type, `damage` and earlier `hits`, each craft's
  `weapons` ([{type, ammo}]), `damage` and `stance` (default Standoff), the USO's `depth` (default 2), the game's
  `difficulty` (saved; 0 Beginner .. 4 Superhuman) and a seed from the clock. The fight blows the earlier hits again on
  its map before it starts. The Geoscape says "Engaging the alien sub..." while the fight is set up (a few seconds).
- Coming back, `apply_interception` takes the result (only that fight's: Engine's `tftd_interception_of` names it):
  crashed makes a crash site (`kind` "crash", terrain CORAL, `uso_type`, `uso_hits` with the tiles as [x, y, z],
  `depth` the sub's band clamped to the battle's 1..3, as the fight drew it), which `mission_for` hands to the
  crash-site battle at that depth, so its paint is the fight's; destroyed leaves no site; escaped and broke_off keep the USO
  with its `damage` and `hits`. The craft go home with their damage and ammunition; a lost one is removed and anyone
  aboard dies. `score` adds the result's score. Saves without these fields load as an undamaged USO, unarmed craft
  and a score of 0.
- Not yet: repairs, rearming from the stores, the sea-floor check for a crash site, retaliation.

### 2.9 Seeing the fight

At true scale a 14 m hull 512 m away is a few pixels, and the water is murky. So the camera and the markers are
designed for it:

- **Visibility**: the murk (distance fog) lets hulls be seen to about **300 m (150 units)** at Shallow, less deeper
  down. Beyond that a craft or USO is shown by its sonar contact only.
- **Cameras** (key V cycles, mouse orbits):
  - **Chase**: behind and above the selected craft at 30–60 m, turned so the USO stays in frame. The default.
  - **Target**: over the selected craft's shoulder, looking down the line of fire at the USO, its view narrowed with
    range so the USO fills about a fifth of the screen.
  - **Tactical**: well above the arena (at 2 to 3 times the range of the farthest craft), every hull drawn at a fixed
    minimum size on screen, with range rings at the selected craft's weapon reaches, the USO's gun reach and
    Standoff, and the thermocline drawn as a translucent plane. The murk is thinned there, and the surface and its
    light shafts hidden (the camera is above them). No plane of the arena shows an edge: each fades out toward its rim
    and the floor reaches past the murk.
- **Markers**, drawn over the 3D view:
  - Each hull out of sight has a **sonar contact bracket**: a colour for X-COM or alien, its name, range in metres,
    hull state, and a pip above or below for the other layer.
  - The USO's bracket shows its **charge**: it fills over the 6 steps, so Evade has a visible cue even off screen.
  - Each running torpedo has a small trail marker and its time to the target.
  - A **range bar** at the bottom: each craft's distance to the USO on the original's strip, with ticks at each of
    its weapons' reach and the USO's gun reach. It's the original's radar strip, kept as the at-a-glance read.

### 2.10 Slice test cases

The slice's ordinary match-up (Barracuda with Ajaxes on Cautious or Standard against an Escort) never comes within
the Escort's gun (104 units against the Ajax's 256), so Evade and Dive would go untested. So the slice ships these
fixtures as well, run headless with a seeded random generator:

1. **One Barracuda, Ajax ×2, Standard, against a Survey Ship**: the original's fight, no orders. It must cripple the
   Survey Ship almost always, and destroy it outright about 1 time in 31 per crippling hit.
2. **One Barracuda, Ajax ×2, Standard, against an Escort**: the race against the break-off timer.
3. **One Barracuda, Ajax ×2, Aggressive (64 units), against an Escort**: the Escort's gun in reach. With no orders,
   the USO's shots land at its 60%.
4. **Two Barracudas in Aggressive against an Escort, alternating Evade on every charge**: at most every other shot
   rolls 20%; the USO's hit rate per shot stays at or above 40% over many runs, and its rate of fire at or above 80%.
5. **Two Barracudas in Aggressive, one diving whenever it's targeted**: the countdown slows only while the target is
   across; the USO follows only when both are across.
6. **Snap shots every time against waiting** (Fire now at half reload, every shot): the number of shots over a
   fixed time must not exceed waiting's.
7. **Four craft against one Escort, and a fifth arriving**: the fifth waits; the cap holds across two fights at once.
8. **A Barracuda left at exactly 120 of 120**: it survives.

### 2.11 The models

The interception models (built by `tools/blender/craft/build_craft.py`; see `craft_kit.py` for their conventions):

| Model | File | Folder | Size |
|---|---|---|---|
| Barracuda | `Craft_BARRACUDA.glb` | `cache/base/models` (shared with the base's sub pens) | 14.0 × 11.1 × 3.2 m |
| Survey Ship | `USO_SURVEY_SHIP.glb` | `cache/craft/models` | 11.9 × 11.9 × 2.8 m |
| Escort | `USO_ESCORT.glb` | `cache/craft/models` | 16.4 × 8.0 × 3.2 m |
| Ajax launcher, torpedo | `WPN_AJAX.glb`, `PRJ_AJAX.glb` | `cache/craft/models` | pod 3.1 m; torpedo 2.4 m × 0.36 m |
| D.U.P. Head launcher, torpedo | `WPN_DUP.glb`, `PRJ_DUP.glb` | `cache/craft/models` | pod 3.7 m; torpedo 3.3 m × 0.43 m |

- **X-COM's craft stay in `cache/base/models`** because the base's pens load them from there by the rules' craft
  type (`Craft_<TYPE>.glb`). Everything that only the interception uses is in `cache/craft/models`. The loader looks
  in both: X-COM craft in the first, USOs and weapons in the second (`CRAFT_MODEL_DIR` and `FIGHT_MODEL_DIR` in
  Part 3).
- **Extras on each model's top node**:
  - `type` is always **the model's key**: the rules' craft type for X-COM's craft (`BARRACUDA`), the file name for
    the rest (`USO_ESCORT`, `WPN_AJAX`).
  - `name` (USOs and weapons) is **the project's own name**, as `geo_state.gd` and `base_rules.gd` spell it
    ("Escort", "Ajax Launcher", "Ajax Torpedoes").
  - `uso`, `weapon` and `round` carry the rules' `STR_` names.
  - So the data block's dictionaries, keyed by the project's names, find their models by their `model` keys, and a
    model finds its entry by `name`.
- **Origins and axes** (in Godot): +Y up, the bow at −Z. The Barracuda's origin is its waterline (as the pens want);
  in the fight it's placed by its centre, `(0, height / 2 − waterline offset, 0)`, which the loader takes from the
  mesh's bounds. The USOs' and torpedoes' origin is their centre of volume. A launcher's origin is the top of its
  pylon: put it on the craft's `Hardpoint_n` and it hangs below it (−Y in Godot).
- **Empties**: `Hardpoint_1` (starboard) and `Hardpoint_2` (port) on the Barracuda; `Engine_n` (wakes and glow);
  `Weapon_n` (where a USO's shot leaves; the Escort's two alternate shot by shot; the Survey Ship has one though it's
  unarmed, its power being 0); `Damage_n` (where hits land, 2.7); `Muzzle_n` on a launcher (the tube a torpedo leaves,
  taken in turn); `Propulsor` and `Seeker` on a torpedo.
- **Battle-map scale is a different thing, on purpose.** The crash-site maps (UFO01 for the Survey Ship, about 9 × 9
  squares; UFO02 for the Escort, about 7 × 7 and squarish) have their own sizes and shapes, set by the battle's tile
  grid. The interception models follow the UFOpaedia paintings instead: the Escort is elongated (16.4 × 8 m), longer
  than the Survey Ship (11.9 m across), the opposite of their maps. The two never appear together: the battle draws
  its sub from its map, the interception from these models. We accept the mismatch rather than distort either.
- **Torpedo lengths**: the paintings draw the Ajax and the D.U.P. Head torpedoes at about the same length. The D.U.P.
  is kept about a third longer on purpose, so that the heavy round reads as heavy in the fight (its launcher carries
  3, the Ajax's 6). Both have the paintings' stoutness (about 6.7 and 7.7 to 1) and end at their fins.

---

## Part 3: data block for the slice

The slice's craft, weapons and USOs as GDScript dictionary literals:

- Distances are original units (×2 m in 3D). Times are steps of 0.1 s.
- Names follow the project's own (`base_rules.gd` item names, `geo_state.gd` craft type keys). Each entry's `rules`
  key gives the rules' `STR_` name, which the models' `uso` / `weapon` / `round` extras carry; the models' `name`
  extra is the project's name, the dictionary key (2.11).
- Every random roll goes through a `RandomNumberGenerator` passed in, so a fight seeded the same plays the same
  (the tests in 2.10 rely on it).
- Halving uses `>> 1` on non-negative integers (the same as the original's integer division, without GDScript's
  INTEGER_DIVISION warning); `hit_chance` keeps its divisions under `@warning_ignore("integer_division")`.

```gdscript
## Interception rules: OpenXcom's xcom2 rules (commit 4a4bae5) and the DOS Geoscape decompile; see docs/interception.md.
const STEP_SECONDS := 0.1          # one original step at 1x
const METRES_PER_UNIT := 2.0
const START_DIST := 640
const STANDOFF_DIST := 560
const AGGRESSIVE_DIST := 64
const DISENGAGE_DIST := 632        # target; the craft leaves once past 559
const ESCAPE_DIST := 960           # an outrun craft gives up past this
const RANGE_VEL_MAX := 4           # units/step opening
const RANGE_VEL_MIN := -2          # units/step closing
const ESCAPE_VEL := 8              # units/step a faster USO pulls away
const LAYER_SEPARATION := 40       # units (80 m) between the layers' mid-planes; part of the 3D range, never added
const ARENA_RADIUS := 1000         # units (2 km), centred on the USO and moving with it
const SIZE_INDEX := {"very_small": 0, "small": 1, "medium": 2, "large": 3, "very_large": 4}
const DEPTH_NAMES := ["Ground", "Shallow", "Normal", "Deep", "Very Deep"]

## X-COM's craft models are shared with the base's sub pens; the USOs' and weapons' are the interception's own.
const CRAFT_MODEL_DIR := "res://../cache/base/models"
const FIGHT_MODEL_DIR := "res://../cache/craft/models"

const CRAFT := {
	"BARRACUDA": {"name": "Barracuda", "rules": "STR_BARRACUDA", "damage_max": 120, "speed": 2400, "accel": 3,
		"fuel": 800, "weapons": 2, "max_depth": 3, "repair_rate": 1, "model": "Craft_BARRACUDA.glb"},   # CRAFT_MODEL_DIR
}

const WEAPONS := {   # models in FIGHT_MODEL_DIR
	"Ajax Launcher": {"rules": "STR_AJAX_LAUNCHER", "damage": 60, "range": 32, "accuracy": 70,
		"reload": {"cautious": 64, "standard": 48, "aggressive": 32}, "ammo_max": 6, "rearm_rate": 1,
		"clip": "Ajax Torpedoes", "clip_rules": "STR_AJAX_TORPEDOES", "clip_size": 1, "kind": "torpedo", "speed": 8,
		"model": "WPN_AJAX.glb", "projectile_model": "PRJ_AJAX.glb"},
	"D.U.P. Head Launcher": {"rules": "STR_DUP_HEAD_LAUNCHER", "damage": 110, "range": 50, "accuracy": 80,
		"reload": {"cautious": 96, "standard": 72, "aggressive": 48}, "ammo_max": 3, "rearm_rate": 1,
		"clip": "D.U.P. Head Torpedoes", "clip_rules": "STR_DUP_HEAD_TORPEDOES", "clip_size": 1, "kind": "torpedo",
		"speed": 8, "model": "WPN_DUP.glb", "projectile_model": "PRJ_DUP.glb"},
}

const USOS := {   # models in FIGHT_MODEL_DIR
	"Survey Ship": {"rules": "STR_SURVEY_SHIP", "size": "very_small", "damage_max": 60, "speed": 2000, "power": 0,
		"range": 0, "reload": 56, "break_off": 200, "score": 50, "model": "USO_SURVEY_SHIP.glb"},
	"Escort": {"rules": "STR_ESCORT", "size": "small", "damage_max": 300, "speed": 2800, "power": 30, "range": 13,
		"reload": 56, "break_off": 250, "score": 75, "model": "USO_ESCORT.glb"},
}

const USO_ACCURACY := 60           # every USO gun
const USO_CHARGE_STEPS := 6        # the 0.6 s tell: the last 6 steps of the countdown, not added to it (new)
const USO_REACQUIRE_STEPS := 10    # after a lock breaks; the countdown keeps ticking (new)
const USO_FOLLOW_LAYER_STEPS := [80, 120]   # an armed USO follows once every craft in reach is across (new)
const TARGET_TIE_UNITS := 8        # craft this close to the nearest count as equally near (new)
const CHASE_STEPS := 600           # a craft gives up an escaping USO after 60 s of chasing it: low on fuel (2.8)
## A torpedo hit on the sub's own battle map: the warhead breaches the pressure hull, so its blast is at least twice
## the subs' hull armour of 100 (the battle breaks a part at twice its armour), more for a harder hit, within the byte
## the battle keeps a blast's power in. The crash site blows the same powers again.
const HULL_BREACH_POWER := 200

const ORDERS := {
	# a snap shot (at least half the countdown's reload elapsed) sets the next countdown to the stance's reload plus
	# the steps it skipped, so it never raises the rate of fire
	"fire_now": {"accuracy": -15, "snap_after": 0.5},
	# a charged shot at the evading craft rolls 20%; the shot after a degraded one can't be degraded; a lock break
	# never touches the USO's countdown
	"evade": {"steps": 20, "range_vel": 2, "cooldown": 100, "charged_shot_accuracy": 20, "uso_immune_shots": 1},
	# the USO's countdown ticks at half rate only while its current target is across the layer
	"dive_climb": {"steps": 30, "cooldown": 150, "ambush_accuracy": 10, "ambush_steps": 50,
		"across_accuracy": -10, "uso_countdown_rate": 0.5},
}

## Hit chance in percent, as the original rounds it (its integer divisions are meant).
@warning_ignore("integer_division")
static func hit_chance(accuracy: int, size: String) -> int:
	var s: int = SIZE_INDEX[size]
	return mini(100, (accuracy * (100 + 300 / (5 - s)) + 100) / 200)

## Damage of one craft hit: uniform damage/2..damage.
static func craft_hit_damage(damage: int, rng: RandomNumberGenerator) -> int:
	return rng.randi_range(damage >> 1, damage)

## The blast a torpedo hit of `damage` sets off on the sub's map: a breach a few tiles across, larger for a harder hit
## (Ajax 207-215, D.U.P. Head 213-227).
@warning_ignore("integer_division")
static func hull_blast_power(damage: int) -> int:
	return mini(255, HULL_BREACH_POWER + maxi(damage, 0) / 4)

## Damage of one USO hit on a craft: uniform 0..power (a 0 does nothing).
static func uso_hit_damage(power: int, rng: RandomNumberGenerator) -> int:
	return rng.randi_range(0, power)

## The USO's countdown after a shot, and its break-off timer, by difficulty 0 (Beginner) .. 4 (Superhuman).
static func uso_countdown(reload: int, difficulty: int, rng: RandomNumberGenerator) -> int:
	var cd := maxi(1, reload - 2 * difficulty)
	return cd + rng.randi_range(0, cd)

static func break_off_steps(break_off: int, difficulty: int, rng: RandomNumberGenerator) -> int:
	return maxi(1, break_off + rng.randi_range(0, break_off) - 30 * difficulty)

## A weapon's countdown after firing: the stance's reload, plus what a snap shot skipped (0 for an ordinary shot).
static func next_countdown(stance_reload: int, countdown_left: int) -> int:
	return stance_reload + countdown_left

## Crippled above half the hit points, destroyed at all of them.
static func uso_state(damage: int, damage_max: int) -> String:
	return "destroyed" if damage >= damage_max else ("crippled" if damage > damage_max >> 1 else "fighting")

## The original's craft rules: forced back past half, lost only past the whole (at exactly damage_max it survives).
static func craft_forced_back(damage: int, damage_max: int) -> bool:
	return damage > damage_max >> 1

static func craft_lost(damage: int, damage_max: int) -> bool:
	return damage > damage_max
```

## The alien subs' battle maps

Each USO in the 3D interception is its own battle map's model (`TftdMapNode.build_uso_model(tftd_root, uso_type)`,
src/bridge/tftd_map_craft.cpp): the map set down alone by the battle's own code (`tftd::uso_alone`, battlefield.cpp),
its Blender pieces (cache/terrain/models) in the battle's worn paint joined into one mesh, centred, keel at y 0, the
map's north (the Cruiser's long nose, the Hunter's arrowhead) as the bow along -Z. `craft_footprint` takes the types
too. From OpenXcom's xcom2 ufos.rul (battlescapeTerrainData); every map counts the same sets, in this order: BLANKS,
UEXT2, UEXT3, UINT1, UINT2, UINT3 (as `place_vessels` sets them down).

| USO type | Map | Map size (cols x rows x levels) | Tiles filled (units) |
|---|---|---|---|
| Survey Ship | UFO01 | 10 x 10 x 2 | 18 x 20 |
| Escort | UFO02 | 10 x 10 x 2 | 16 x 16 |
| Cruiser | UFO03 | 20 x 20 x 4 | 36 x 36 |
| Heavy Cruiser | UFO04 | 20 x 20 x 3 | 36 x 40 |
| Hunter | UFO05 | 20 x 20 x 4 | 40 x 38 |
| Battleship | UFO06 | 20 x 30 x 4 | 38 x 56 |
| Dreadnought | UFO07 | 30 x 30 x 4 | 60 x 60 |
| Fleet Supply Cruiser | UFO08 | 20 x 30 x 4 | 40 x 58 |

Every part on these maps has a Blender model but UINT3 11 to 13, which the battle draws as nothing too (their
pictures and shapes are empty); a part without a model would be drawn from its picture, as the battle does.

## Hits on the alien sub are the battle's own damage

The fight's USO is `TftdMapNode.build_uso_target(tftd_root, uso_type, depth)` (src/bridge/tftd_uso_target.cpp): the
same pieces, paint, size and bow turn as `build_uso_model`, but live. Its battle map is kept (a model-only map node,
outside the tree) and its pieces are joined by cells of a few tiles on each level, so a hit only joins again the cells
it changed (a few milliseconds to a few dozen).

- `hit(local_point, power)`: the battle's high-explosive blast (`explode`, as `explode_at` sets it off: radius
  power / 20, the original's spread, each part broken at twice its armour into its die part) at the sub's tile nearest
  the point (the node's own space, before any scale). Returns `{tile, power, destroyed}` (parts knocked out). The
  alien subs' hulls have armour 100: a blast under 200 does not break them, though it may break what is inside. So
  the fight sets off a torpedo hit at `hull_blast_power` (200 to 227), never the hit's damage itself: three Ajax-to-
  D.U.P. hits break 3 to 20 parts each on the Survey Ship, and every part of the sub's tiles at the crash site matches
  (tests/uso_damage.gd, for the Survey Ship and the Escort).
- `hits()`: every `{tile, power}` so far, tiles on the sub's own map. `hit_tiles(list)` blows them again, in order.
  Saved games keep the tiles as JSON strings ("(3, 9, 0)"); `hit_tiles` and the crash site read them back.
- The crash site carries them: a site `{kind: "crash", uso_type, uso_hits}` makes `mission_for` send `uso_type` and
  `uso_hits`; the battle (scripts/map_loader.gd) sets the sub down with `alien_sub` (that sub's own map, set down
  first, the craft away from it; a larger field for the large subs) and blows each hit again with `apply_uso_hits`
  at `get_uso_origin() + tile`, before anybody is there. Missions without them pick a sub as before.
