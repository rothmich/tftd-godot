extends SceneTree
# How hard terrain is, against the original's rules (docs/original_terrain_damage.md): a direct hit does 50 to 150 % of
# the weapon's power and breaks a part at twice its armour; a blast breaks it where its power is at least twice the
# armour, losing 10 a tile, and stays on its own level; armour 255 stands. Prints shots and blasts to break
# representative parts of a port terror site and the sea bed.
# godot --path project --headless --script ../tests/terrain_toughness.gd

const TRIALS := 400
# name, power, damage type (0 AP, 3 gauss, 4 sonic)
const WEAPONS := [["Gauss pistol", 45, 3], ["Gauss rifle", 60, 3], ["Gauss cannon", 75, 3], ["Sonic pistol", 80, 4],
	["Sonic-Blasta", 95, 4], ["Sonic cannon", 130, 4], ["Harpoon", 32, 0], ["Solid bolt", 60, 0]]

var _fails := 0

func ck(c: bool, m: String) -> void:
	if not c:
		print("FAIL: ", m)
		_fails += 1

func battle(terrain: String) -> Node:
	Engine.set_meta("tftd_mission", {"terrain": terrain, "seed": 3, "hour": 12, "depth": 0 if terrain == "PORT" else 1})
	var s: Node = load("res://scenes/main.tscn").instantiate()
	var map: TftdMapNode = s.get_node("TftdMapNode")
	map.battlefield = true
	map.craft = "triton"
	root.add_child(s)
	await process_frame
	Engine.remove_meta("tftd_mission")
	return s

# The first part of the battle's MCD sets that fits.
func find_part(map: TftdMapNode, want: Callable) -> int:
	var i := 1
	while true:
		var info: Dictionary = map.get_part_info(i)
		if info.is_empty(): return -1
		if want.call(info): return i
		i += 1
	return -1

# The chance of the game's direct hit, (power / 2 + 0..power) x modifier / 100 >= 2 x armour.
func chance(power: int, armor: int, pct: int) -> float:
	var ok := 0
	for r in power + 1:
		if (power / 2 + r) * pct / 100 >= 2 * armor: ok += 1
	return float(ok) / (power + 1)

func shots(p: float) -> String:
	return "never" if p <= 0.0 else "%.1f" % (1.0 / p)

# Direct hits on one part at `tile`, put back after each.
func direct(map: TftdMapNode, label: String, part: int, slot: int, tile: Vector3i) -> void:
	var info: Dictionary = map.get_part_info(part)
	var line := "%-34s A%-3d" % [label, info.armor]
	for w in WEAPONS:
		var broke := 0
		var pct: int = 100
		for k in TRIALS:
			map.set_tile_part(tile, slot, part)
			pct = map.terrain_modifier(w[2], tile, slot)
			var d: int = map.terrain_hit_damage(w[1], w[2], tile, slot)
			if d >= 0 and map.apply_terrain_damage(tile, slot, d): broke += 1
		var want := chance(w[1], info.armor, pct)
		var got := float(broke) / TRIALS
		if want == 0.0 or want == 1.0: ck(got == want, "%s by %s: %.2f, the rules give %.2f" % [label, w[0], got, want])
		else: ck(absf(got - want) < 0.08, "%s by %s: %.2f, the rules give %.2f" % [label, w[0], got, want])
		line += " | %s %s" % [w[0], shots(got)]
	map.set_tile_part(tile, slot, part)
	print(line)

# Empties walls and objects of a stretch of the level so that a blast goes straight east from `c`.
func clear(map: TftdMapNode, c: Vector3i) -> void:
	for y in range(c.y - 2, c.y + 3):
		for x in range(c.x - 2, mini(c.x + 14, map.get_map_cols())):
			for slot in [1, 2, 3]: map.set_tile_part(Vector3i(x, y, c.z), slot, 0)

# A blast of `power` at `c` against the part `d` tiles to the east: it breaks at power - 10 d >= 2 x armour, within the
# radius power / 20 + 1. A west wall is struck from the tile before it as well.
func blasts(map: TftdMapNode, label: String, part: int, slot: int, c: Vector3i, power: int) -> void:
	var info: Dictionary = map.get_part_info(part)
	var reach := []
	for d in range(1, 13):
		var t := c + Vector3i(d, 0, 0)
		if t.x >= map.get_map_cols(): break
		clear(map, c)
		map.set_tile_part(t, slot, part)
		map.explode_at(c, power, 2)
		var broke: bool = map.get_tile_parts_xyz(t) != parts_with(map, t, slot, part)
		var dist := d - 1 if slot == 1 else d # a west wall: the tile before it strikes with the most
		var want: bool = info.armor != 255 and dist <= power / 20 + 1 and power - 10 * dist >= 2 * info.armor
		ck(broke == want, "%s %d tiles from a blast of %d: %s, the rules say %s" % [label, d, power, broke, want])
		if broke: reach.append(d)
	print("%-34s A%-3d blast %3d breaks it out to %s tiles" % [label, info.armor, power, reach.max() if not reach.is_empty() else 0])

func parts_with(map: TftdMapNode, t: Vector3i, slot: int, part: int) -> Vector3i:
	var p := map.get_tile_parts_xyz(t)
	match slot:
		1: return Vector3i(p.x, p.y, part * 65536 + (p.z & 65535))
		2: return Vector3i(p.x, p.y, (p.z >> 16) * 65536 + part)
		3: return Vector3i(p.x, part, p.z)
	return Vector3i(part, p.y, p.z)

# A part with an HE strength of HE type 0 goes off when a shot breaks it, not when a blast does (the original queues only
# parts of another HE type from a blast, as smoke: 00021948). A weak object a few tiles beyond it, out of the first
# blast's reach, shows whether it went off.
func secondary(map: TftdMapNode, c: Vector3i) -> void:
	var bomb := -1
	var weak := -1
	var i := 1
	while true: # the strongest high explosive object, the weakest plain one
		var info: Dictionary = map.get_part_info(i)
		if info.is_empty(): break
		if info.tile_type == 3 and info.armor > 0 and info.armor < 255:
			if info.he_type == 0 and info.he_strength > 0 and (bomb < 0 or info.he_strength > map.get_part_info(bomb).he_strength): bomb = i
			if info.he_strength == 0 and info.he_type == 0 and (weak < 0 or info.armor < map.get_part_info(weak).armor): weak = i
		i += 1
	if bomb < 0 or weak < 0:
		ck(false, "no exploding part or no weak object in the port")
		return
	var b: Dictionary = map.get_part_info(bomb)
	var w: Dictionary = map.get_part_info(weak)
	var power: int = maxi(20, 2 * b.armor + 10) # the bomb one tile east is struck with power - 10
	var k: int = power / 20 + 1 # the target one tile beyond the first blast's reach
	ck(b.he_strength - 10 * k >= 2 * w.armor and k <= b.he_strength / 10 + 1, "parts unfit for the test")
	var bt := c + Vector3i(1, 0, 0)
	var tt := bt + Vector3i(k, 0, 0)
	clear(map, c)
	map.set_tile_part(bt, 3, bomb)
	map.set_tile_part(tt, 3, weak)
	map.explode_at(c, power, 2)
	ck(map.get_tile_parts_xyz(bt).y != bomb, "the blast did not break the exploding part")
	ck(map.get_tile_parts_xyz(tt).y == weak, "an HE part broken by a blast went off")
	clear(map, c)
	map.set_tile_part(bt, 3, bomb)
	map.set_tile_part(tt, 3, weak)
	ck(map.apply_terrain_damage(bt, 3, 2 * b.armor), "a direct hit of twice the armour did not break the exploding part")
	ck(map.get_tile_parts_xyz(tt).y != weak, "an HE part broken by a shot did not go off")
	print("exploding part A%d HE %d, target A%d %d tiles beyond it: a blast of %d breaks it quietly, a shot sets it off" % [b.armor, b.he_strength, w.armor, k, power])

func _initialize() -> void:
	# The port: its walls and doors, the Triton.
	var s := await battle("PORT")
	var map: TftdMapNode = s.get_node("TftdMapNode")
	var c := Vector3i(8, 8, 0)
	var wall := find_part(map, func(i: Dictionary) -> bool: return i.tile_type == 1 and i.armor == 45 and not i.door and i.material == 0)
	var door := find_part(map, func(i: Dictionary) -> bool: return i.tile_type == 1 and i.armor == 70 and i.door and i.material == 0)
	var soft_door := find_part(map, func(i: Dictionary) -> bool: return i.tile_type == 1 and i.armor == 50 and i.door and i.material == 1)
	var hull := find_part(map, func(i: Dictionary) -> bool: return i.armor == 255 and i.tile_type == 3 and i.big_wall)
	ck(wall > 0 and door > 0 and soft_door > 0 and hull > 0, "parts of the port and the Triton not found")
	var t := c + Vector3i(2, 0, 0)
	clear(map, c)
	direct(map, "port wall (west wall)", wall, 1, t)
	direct(map, "port door", door, 1, t)
	direct(map, "port door of material 1", soft_door, 1, t)
	direct(map, "Triton hull (armour 255)", hull, 3, t)
	map.set_tile_part(t, 3, hull)
	ck(not map.apply_terrain_damage(t, 3, 509) and map.apply_terrain_damage(t, 3, 510), "armour 255: a direct hit of 510 breaks it, 509 not")
	for p in [50, 70, 100, 120]: blasts(map, "port wall (west wall)", wall, 1, c, p)
	for p in [100, 210]: blasts(map, "port door", door, 1, c, p)
	blasts(map, "Triton hull (armour 255)", hull, 3, c, 210)
	# The blast stays on its level: the floor above it is struck, an object above is not.
	if map.get_level_count() > 1:
		var weak := find_part(map, func(i: Dictionary) -> bool: return i.tile_type == 3 and i.armor > 0 and i.armor <= 20)
		var floor := find_part(map, func(i: Dictionary) -> bool: return i.tile_type == 0 and i.armor > 0 and i.armor <= 20)
		clear(map, c)
		var up := c + Vector3i(1, 0, 1)
		map.set_tile_part(up, 3, weak)
		map.set_tile_part(up, 0, floor)
		map.explode_at(c, 100, 2)
		var after := map.get_tile_parts_xyz(up)
		ck(after.y == weak, "an object on the level above was blown away")
		ck(after.x != floor, "the floor above the blast stood")
	secondary(map, c)
	s.queue_free()
	await process_frame

	# The sea bed: coral.
	s = await battle("CORAL")
	map = s.get_node("TftdMapNode")
	var coral := find_part(map, func(i: Dictionary) -> bool: return i.tile_type == 3 and i.armor == 35 and i.big_wall)
	ck(coral > 0, "no coral")
	clear(map, c)
	direct(map, "coral (object)", coral, 3, c + Vector3i(2, 0, 0))
	for p in [50, 70, 100]: blasts(map, "coral (object)", coral, 3, c, p)
	s.queue_free()
	await process_frame
	print("terrain toughness: ", "OK" if _fails == 0 else "%d FAILED" % _fails)
	quit(_fails)
