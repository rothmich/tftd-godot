extends RefCounted
## Interception rules: OpenXcom's xcom2 rules (commit 4a4bae5) and the DOS Geoscape decompile; see docs/interception.md
## (Part 3 is this block). Distances are the original's units (x 2 m in 3D), times its steps (0.1 s at 1x). Every
## random roll goes through the RandomNumberGenerator passed in, so a fight seeded the same plays the same.

const STEP_SECONDS := 0.1          # one original step at 1x
const METRES_PER_UNIT := 2.0
const START_DIST := 640
const STANDOFF_DIST := 560
const AGGRESSIVE_DIST := 64
const DISENGAGE_DIST := 632        # target; the craft leaves once past 559
const DISENGAGE_LEAVE := 559
const ESCAPE_DIST := 960           # an outrun craft gives up past this
const RANGE_VEL_MAX := 4           # units/step opening
const RANGE_VEL_MIN := -2          # units/step closing
const ESCAPE_VEL := 8              # units/step a faster USO pulls away
const HOLD_BAND := 8               # the controller holds the range within this of its stance's target
const LAYER_SEPARATION := 40       # units (80 m) between the layers' mid-planes; part of the 3D range, never added
const ARENA_RADIUS := 1000         # units (2 km), centred on the USO and moving with it
const SIZE_INDEX := {"very_small": 0, "small": 1, "medium": 2, "large": 3, "very_large": 4}
const DEPTH_NAMES := ["Ground", "Shallow", "Normal", "Deep", "Very Deep"]
## The fight's two layers by the USO's depth band: [upper band, lower band, the layer the USO starts in (0 upper)].
const LAYERS := {1: [1, 2, 0], 2: [2, 3, 0], 3: [3, 4, 0], 4: [3, 4, 1]}
const MAX_CRAFTS := 4              # in combat at once, across every fight (the original's global cap)
const BEARINGS := [0.0, 60.0, -60.0, 180.0]   # craft k's offset round the USO (degrees)

## X-COM's craft models are shared with the base's sub pens; the USOs' and weapons' are the interception's own.
const CRAFT_MODEL_DIR := "res://../cache/base/models"
const FIGHT_MODEL_DIR := "res://../cache/craft/models"

const STANCES := ["standoff", "cautious", "standard", "aggressive", "disengage"]

const CRAFT := {
	"BARRACUDA": {"name": "Barracuda", "rules": "STR_BARRACUDA", "damage_max": 120, "speed": 2400, "accel": 3,
		"fuel": 800, "weapons": 2, "max_depth": 3, "repair_rate": 1, "model": "Craft_BARRACUDA.glb"},   # CRAFT_MODEL_DIR
	"MANTA": {"name": "Manta", "rules": "STR_MANTA", "damage_max": 400, "speed": 4600, "accel": 10, "fuel": 30,
		"weapons": 2, "max_depth": 4, "repair_rate": 1, "model": "Craft_MANTA.glb"},
	"HAMMERHEAD": {"name": "Hammerhead", "rules": "STR_HAMMERHEAD", "damage_max": 960, "speed": 4030, "accel": 9,
		"fuel": 60, "weapons": 1, "max_depth": 4, "repair_rate": 1, "model": "Craft_HAMMERHEAD.glb"},
	"LEVIATHAN": {"name": "Leviathan", "rules": "STR_LEVIATHAN", "damage_max": 1250, "speed": 5800, "accel": 9,
		"fuel": 50, "weapons": 2, "max_depth": 4, "repair_rate": 1, "model": "Craft_LEVIATHAN.glb"},
}

const WEAPONS := {   # models in FIGHT_MODEL_DIR
	"Sonic Oscillator": {"rules": "STR_SONIC_OSCILLATOR", "damage": 150, "range": 55, "accuracy": 50,
		"reload": {"cautious": 24, "standard": 24, "aggressive": 24}, "ammo_max": 100, "rearm_rate": 100,
		"clip": "", "clip_rules": "", "clip_size": 0, "kind": "beam", "steps": 3,
		"model": "WPN_SONIC.glb", "short": "SONIC"},
	"P.W.T. Cannon":{"rules":"STR_PWT_CANNON","damage":200,"range":60,"accuracy":100,
		"reload":{"cautious":64,"standard":48,"aggressive":32},"ammo_max":2,"rearm_rate":1,
		"clip":"P.W.T. Ammo","clip_rules":"STR_PULSE_WAVE_TORPEDOES","clip_size":1,
		"kind":"torpedo","speed":8,"model":"WPN_DUP.glb","projectile_model":"PRJ_DUP.glb","short":"P.W.T."},
	"Gauss Cannon":{"rules":"STR_GAUSS_CANNON","damage":90,"range":20,"accuracy":35,
		"reload":{"cautious":24,"standard":24,"aggressive":24},"ammo_max":50,"rearm_rate":50,
		"clip":"Gauss Cannon Ammo","clip_rules":"STR_GAUSS_CANNON_AMMO","clip_size":50,
		"kind":"beam","steps":3,"model":"WPN_SONIC.glb","short":"GAUSS"},
	"Craft Gas Cannon": {"rules":"STR_CRAFT_GAS_CANNON","track_round":false,"damage":15,"range":8,"accuracy":25,
		"reload":{"cautious":4,"standard":4,"aggressive":4},"ammo_max":200,"rearm_rate":50,
		"clip":"Gas Cannon Rounds (x50)","clip_rules":"STR_CRAFT_GAS_CANNON_ROUNDS_X50","clip_size":50,
		"kind":"torpedo","speed":8,"model":"WPN_AJAX.glb","projectile_model":"PRJ_AJAX.glb","short":"CANNON"},
	"Ajax Launcher": {"rules": "STR_AJAX_LAUNCHER", "damage": 60, "range": 32, "accuracy": 70,
		"reload": {"cautious": 64, "standard": 48, "aggressive": 32}, "ammo_max": 6, "rearm_rate": 1,
		"clip": "Ajax Torpedoes", "clip_rules": "STR_AJAX_TORPEDOES", "clip_size": 1, "kind": "torpedo", "speed": 8,
		"model": "WPN_AJAX.glb", "projectile_model": "PRJ_AJAX.glb", "short": "AJAX"},
	"D.U.P. Head Launcher": {"rules": "STR_DUP_HEAD_LAUNCHER", "damage": 110, "range": 50, "accuracy": 80,
		"reload": {"cautious": 96, "standard": 72, "aggressive": 48}, "ammo_max": 3, "rearm_rate": 1,
		"clip": "D.U.P. Head Torpedoes", "clip_rules": "STR_DUP_HEAD_TORPEDOES", "clip_size": 1, "kind": "torpedo",
		"speed": 8, "model": "WPN_DUP.glb", "projectile_model": "PRJ_DUP.glb", "short": "D.U.P."},
}

const USOS := {   # the slice's two with their models; the rest from Part 1.7, drawn from their battle maps
	"Survey Ship": {"rules": "STR_SURVEY_SHIP", "size": "very_small", "damage_max": 60, "speed": 2000, "power": 0,
		"range": 0, "reload": 56, "break_off": 200, "score": 50, "model": "USO_SURVEY_SHIP.glb"},
	"Escort": {"rules": "STR_ESCORT", "size": "small", "damage_max": 300, "speed": 2800, "power": 30, "range": 13,
		"reload": 56, "break_off": 250, "score": 75, "model": "USO_ESCORT.glb"},
	"Cruiser": {"rules": "STR_CRUISER", "size": "small", "damage_max": 300, "speed": 2600, "power": 25, "range": 35,
		"reload": 48, "break_off": 300, "score": 125},
	"Heavy Cruiser": {"rules": "STR_HEAVY_CRUISER", "size": "medium", "damage_max": 450, "speed": 3800, "power": 60,
		"range": 20, "reload": 48, "break_off": 500, "score": 250},
	"Hunter": {"rules": "STR_HUNTER", "size": "medium", "damage_max": 500, "speed": 4500, "power": 50, "range": 18,
		"reload": 32, "break_off": 500, "score": 250},
	"Battleship": {"rules": "STR_BATTLESHIP", "size": "large", "damage_max": 1400, "speed": 4200, "power": 120,
		"range": 50, "reload": 24, "break_off": 2000, "score": 500},
	"Dreadnought": {"rules": "STR_DREADNOUGHT", "size": "very_large", "damage_max": 3400, "speed": 4800, "power": 140,
		"range": 60, "reload": 24, "break_off": 4000, "score": 700},
	"Fleet Supply Cruiser": {"rules": "STR_FLEET_SUPPLY_CRUISER", "size": "large", "damage_max": 2000, "speed": 3400,
		"power": 70, "range": 38, "reload": 24, "break_off": 3000, "score": 400},
}

const USO_ACCURACY := 60           # every USO gun
const USO_CHARGE_STEPS := 6        # the 0.6 s tell: the last 6 steps of the countdown, not added to it (new)
const USO_REACQUIRE_STEPS := 10    # after a lock breaks; the countdown keeps ticking (new)
const USO_FOLLOW_LAYER_STEPS := [80, 120]   # an armed USO follows once every craft in reach is across (new)
const USO_CROSS_STEPS := 30        # the USO's own crossing of the thermocline, without firing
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
	return clampi((maxi(accuracy, 0) * (100 + 300 / (5 - s)) + 100) / 200, 0, 100)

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

## How the craft's damage shows (2.7): the bands' edges are the rules' own.
static func craft_look(damage: int, damage_max: int) -> String:
	if damage > damage_max:
		return "lost"
	if damage <= 0:
		return "intact"
	if damage * 4 <= damage_max:
		return "scarred"
	if damage * 2 <= damage_max:
		return "holed"
	if damage * 4 <= damage_max * 3:
		return "flooding"
	return "critical"

## The score of a fight's end: crashed its score, destroyed twice that, else nothing.
static func score_for(result: String, score: int) -> int:
	return score if result == "crashed" else (2 * score if result == "destroyed" else 0)

## How many craft may join a fight while `fighting_elsewhere` are in combat with other USOs.
static func places_free(fighting_elsewhere: int) -> int:
	return maxi(0, MAX_CRAFTS - fighting_elsewhere)

# ---- names, in any spelling the Geoscape or the rules use ----

static func craft_key(type: String) -> String:
	var k := type.strip_edges().to_upper().replace(" ", "_").trim_prefix("STR_")
	# Transport keys used by base operations and the battlescape.
	if k == "HAMMER":
		return "HAMMERHEAD"
	if k == "LEVIATH":
		return "LEVIATHAN"
	return k if CRAFT.has(k) else ""

static func weapon_key(type: String) -> String:
	if WEAPONS.has(type):
		return type
	var k := type.strip_edges().to_upper().replace(" ", "_").replace(".", "")
	for name in WEAPONS:
		var w: Dictionary = WEAPONS[name]
		var plain := (name as String).to_upper().replace(" ", "_").replace(".", "")
		if k == w.rules or k == plain or ("STR_" + k) == w.rules or plain.begins_with(k):
			return name
	return ""

static func uso_key(type: String) -> String:
	if USOS.has(type):
		return type
	var k := type.strip_edges().to_upper().replace(" ", "_").trim_prefix("STR_")
	for name in USOS:
		if USOS[name].rules == "STR_" + k:
			return name
	return ""
