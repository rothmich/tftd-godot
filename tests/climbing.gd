extends SceneTree
# Going up and down a level by the game's own step rules, on the Triton: its back ramp, its roof, its wings.
# The ramp's low piece is too far below the middle one for a step up (the game's limit), so nobody climbs it from the
# seabed; from the middle piece the top one lifts a unit onto the roof; from the roof one walks down it, or off an edge.
# godot --headless --path project --script ../tests/climbing.gd

var _fails := 0
var O := Vector3i.ZERO # the craft's first tile

func _check(cond: bool, msg: String) -> void:
	if not cond:
		print("FAIL: ", msg)
		_fails += 1

func _idle(map: TftdMapNode) -> void:
	var t := 0
	while (map.any_unit_moving() or map.any_unit_dying()) and t < 3000:
		await process_frame
		t += 1
	_check(t < 3000, "a walk got stuck")

func _path(map: TftdMapNode, u: TftdUnitNode, from: Vector3i, to: Vector3i) -> Dictionary:
	map.debug_place_unit(u, O + from)
	map.select_unit_at(u.get_grid_pos())
	return map.preview_path(O + to)

func _initialize() -> void:
	var main: Node = (load("res://scenes/battle.tscn") as PackedScene).instantiate()
	var map := main.get_node("TftdMapNode") as TftdMapNode
	map.battle_seed = 4
	map.battle_hour = 12
	map.craft = "triton"
	root.add_child(main)
	for i in 3: await process_frame
	map.set_debug_free_tu(true)
	map.set_debug_invincible(true)
	var hull := map.find_child("Triton", true, false) as Node3D
	O = Vector3i(roundi(hull.global_position.x / 2.0), roundi(hull.global_position.z / 2.0), 0)
	var u: TftdUnitNode = null
	for v in map.get_units():
		if v.get_faction() == 0 and v.is_alive(): u = v
	_check(u != null, "an aquanaut")
	if u == null:
		print("FAILS=", _fails)
		quit()
		return

	# The ramp in column 4, rows 11 (low), 10 (middle), 9 (top); the roof from row 8 forward, on the level above.
	var feet := func(t: Vector3i) -> float: return map.unit_world_pos(O + t).y
	_check(feet.call(Vector3i(4, 12, 0)) < feet.call(Vector3i(4, 11, 0)) and feet.call(Vector3i(4, 11, 0)) < feet.call(Vector3i(4, 10, 0)) \
			and feet.call(Vector3i(4, 10, 0)) < feet.call(Vector3i(4, 9, 1)), "the ramp rises: one stands higher on every piece")
	_check(not map.is_standable(O + Vector3i(4, 9, 0)) and map.is_standable(O + Vector3i(4, 9, 1)), "on the top piece one stands on the level above")
	_check(absf(feet.call(Vector3i(4, 9, 1)) - feet.call(Vector3i(4, 8, 1))) < 0.25, "the top piece is about level with the roof")

	# Too high a step up.
	var p := _path(map, u, Vector3i(4, 12, 0), Vector3i(4, 11, 0))
	_check(p.valid and p.tiles.size() == 2, "from the seabed onto the ramp's low piece: one step")
	p = _path(map, u, Vector3i(4, 11, 0), Vector3i(4, 10, 0))
	_check(not p.valid, "the low piece to the middle one is too high a step (and there is no other way)")
	p = _path(map, u, Vector3i(4, 12, 0), Vector3i(4, 5, 1))
	_check(not p.valid, "so the roof is out of reach from the seabed")
	p = _path(map, u, Vector3i(1, 0, 0), Vector3i(1, 1, 0))
	_check(p.valid and p.tiles.size() > 2, "the wing's high plate is not one step from the seabed, but by its low edge")

	# Up the ramp's top onto the roof, and walking it.
	p = _path(map, u, Vector3i(4, 10, 0), Vector3i(4, 5, 1))
	_check(p.valid and O + Vector3i(4, 9, 1) in p.tiles, "from the middle piece the top one takes a unit onto the roof")
	if p.valid:
		# One tile, at the time of the tile on the level (its floor and the piece, as the game counts): no extra for the level.
		_check(p.tiles[1] == O + Vector3i(4, 9, 1) and p.costs[0] == 8 and p.costs[1] == 4, "that step costs what the tile does, %s" % [p.costs])
		_check(map.order_move(O + Vector3i(4, 5, 1)), "walks it")
		await _idle(map)
		_check(u.get_grid_pos() == O + Vector3i(4, 5, 1), "stands on the roof")
		_check(absf(u.global_position.y - map.unit_world_pos(O + Vector3i(4, 5, 1)).y) < 0.01, "drawn on the roof")

	# Down again: the ramp, and off the roof's edge.
	p = _path(map, u, Vector3i(4, 5, 1), Vector3i(4, 12, 0))
	_check(p.valid and O + Vector3i(4, 10, 0) in p.tiles and O + Vector3i(4, 11, 0) in p.tiles, "down the ramp from the roof")
	if p.valid:
		_check(map.order_move(O + Vector3i(4, 12, 0)), "walks down")
		await _idle(map)
		_check(u.get_grid_pos() == O + Vector3i(4, 12, 0), "back on the seabed")
		_check(absf(u.global_position.y - map.unit_world_pos(O + Vector3i(4, 12, 0)).y) < 0.01, "drawn on the seabed")
	p = _path(map, u, Vector3i(5, 8, 1), Vector3i(6, 8, 0))
	_check(p.valid and p.tiles.size() == 2, "off the roof's corner one falls to what is below, in one step")

	print("FAILS=", _fails)
	quit()
