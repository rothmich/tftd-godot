extends RefCounted
# Tactical decision rules ported from OpenXcom AIModule.cpp (OpenXcom Developers,
# 2010-2016, GPL-3.0-or-later). The Godot adapter supplies legal moves and shots.
# https://github.com/OpenXcom/OpenXcom/blob/master/src/Battlescape/AIModule.cpp
enum { PATROL, AMBUSH, COMBAT, ESCAPE }
const Tables := preload("res://geoscape/alien_tables.gd")
const Models := preload("res://geoscape/alien_progression.gd").MODELS

static func traits(unit: TftdUnitNode) -> Array:
	var role: String = unit.get_meta("alien_role", "")
	if not Tables.TRAITS.has(role):
		var species = Models.find_key(unit.get_type_key())
		if species != null:
			role = species + "_SOLDIER"
			if not Tables.TRAITS.has(role):
				for key in Tables.TRAITS:
					if key.begins_with(species + "_"): return Tables.TRAITS[key]
	return Tables.TRAITS.get(role, [3, 2])

# Each multiplication truncates as in AIModule::evaluateAIMode.
static func weights(c: Dictionary) -> Array:
	var escape := 12 if c.melee else 15
	if c.tu > int(c.max_tu / 2): escape = 5
	var ambush := 12 if c.ambush and c.rifle else 0
	var combat := 26 if c.melee and ambush == 0 else 20
	var patrol := 15 if c.visible else 30
	if c.exposed: patrol = 0
	if c.known == 1: combat = int(combat * 1.2)
	if not c.known:
		escape = 0
		combat = 0
	match c.mode:
		PATROL: patrol = int(patrol * 1.1)
		AMBUSH: ambush = int(ambush * 1.1)
		COMBAT: combat = int(combat * 1.1)
		ESCAPE: escape = int(escape * 1.1)
	var third := int(c.max_hp / 3)
	if c.hp < third:
		escape = int(escape * 1.7)
		combat = int(combat * 0.6)
		ambush = int(ambush * 0.75)
	elif c.hp < 2 * third:
		escape = int(escape * 1.4)
		combat = int(combat * 0.8)
		ambush = int(ambush * 0.8)
	elif c.hp < c.max_hp:
		escape = int(escape * 1.1)
	match c.aggression:
		0:
			escape = int(escape * 1.4)
			combat = int(combat * 0.7)
		1: ambush = int(ambush * 1.1)
		2:
			combat = int(combat * 1.4)
			escape = int(escape * 0.7)
	if c.mode == COMBAT: ambush = int(ambush * 1.5)
	if c.exposed:
		escape = int(10 * escape * (c.exposed + 10) / 100)
		combat = int(5 * combat * (c.exposed + 20) / 100)
	else: escape = int(escape / 2)
	if c.visible:
		combat = int(10 * combat * (c.visible + 10) / 100)
		if c.distance < 5: ambush = 0
	ambush = int(ambush * 1.7)
	if c.base:
		escape = int(escape * 0.75)
		ambush = int(ambush * 0.6)
	if not c.armed:
		combat = 0
		ambush = 0
	return [patrol, ambush, combat, escape]

static func choose(c: Dictionary) -> int:
	if c.charging: return COMBAT
	if c.exposed <= 2 and c.hp >= int(2 * c.max_hp / 3):
		match c.mode:
			PATROL:
				if not c.known and not c.exposed: return PATROL
			COMBAT:
				if c.can_attack: return COMBAT
			AMBUSH:
				if c.rifle and c.ambush and not c.visible: return AMBUSH
			ESCAPE:
				if c.exposed and c.known: return ESCAPE
	var odds := weights(c)
	var roll := randi_range(1, maxi(1, odds[0]+odds[1]+odds[2]+odds[3]))
	for mode in [ESCAPE, AMBUSH, COMBAT, PATROL]:
		roll -= odds[mode]
		if roll <= 0: return mode
	return ESCAPE

static func fire_method(distance: int, snap: bool, aimed: bool, burst: bool) -> String:
	if distance < 4 and burst: return "auto"
	if distance > 12 and aimed: return "aimed"
	if snap: return "snap"
	if aimed: return "aimed"
	return "auto" if burst else ""

static func worthwhile(enemies: int, allies: int, near: bool, desperation: int, difficulty: int, grenade: bool) -> bool:
	if grenade and desperation < 6 and enemies < 2: return false
	var bonus := int([0,1,2,4,6][clampi(difficulty,0,4)] / 2)
	return enemies >= 10 or enemies + desperation + bonus > 2 * allies + (4 if near else 0)
