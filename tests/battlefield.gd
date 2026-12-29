extends SceneTree
# Battlefields of many blocks: the same seed gives the same one, everybody has a place and a way to the enemy, the doors of
# the Triton open, cost TU, let sight through and close again; a short battle played by both sides.
# godot --path project --script ../tests/battlefield.gd

var _fails := 0

func _check(cond: bool, msg: String) -> void:
	if not cond:
		print("FAIL: ", msg)
		_fails += 1

# The turn signal precedes panic movement. Let pending actions finish before
# tearing down the battle and give the audio driver time to release its voices.
func _finish(main: Node) -> void:
	var frames := 0
	while main._panic_busy and frames < 900:
		await process_frame
		frames += 1
	_check(not main._panic_busy, "panic resolution completed")
	# Cancel an alien action interrupted by the last casualty. Its longest
	# scripted reaction waits 2.65 seconds before checking the battle token.
	main._ai.reset_memory()
	await create_timer(3.0).timeout
	for kind in ["AudioStreamPlayer3D", "AudioStreamPlayer"]:
		for player in main.find_children("*", kind, true, false):
			player.stop()
	main.queue_free()
	await process_frame
	var deadline := Time.get_ticks_msec() + 120
	while Time.get_ticks_msec() < deadline:
		await process_frame

func _idle(map: TftdMapNode) -> void:
	var t := 0
	while (map.any_unit_moving() or map.any_unit_dying()) and t < 1500:
		await process_frame
		t += 1
	_check(t < 1500, "a walk got stuck")

func _tiles(map: TftdMapNode) -> int:
	var all := []
	for z in map.get_level_count(): for y in map.get_map_rows(): for x in map.get_map_cols():
		all.append(map.get_tile_parts_xyz(Vector3i(x, y, z)))
	return hash(all)

# How much of the Triton the player does not see.
func _craft_hidden(map: TftdMapNode) -> int:
	var hull := map.find_child("Triton", true, false) as Node3D
	_check(hull != null and hull.mesh.get_faces().size() > 30000, "the Triton has its model")
	if hull == null: return 1
	var x0 := int(hull.global_position.x / 2.0)
	var y0 := int(hull.global_position.z / 2.0)
	var hidden := 0
	for y in range(1, 9): for x in range(3, 6): for z in 2: # cabin and roof
		if y > 1 or z == 0: hidden += int(map.get_tile_fog(Vector3i(x0 + x, y0 + y, z)) != 255)
	for t in [Vector3i(0, 1, 0), Vector3i(8, 4, 0), Vector3i(3, 11, 0), Vector3i(5, 11, 0)]: # wings and bow
		hidden += int(map.get_tile_fog(Vector3i(x0, y0, 0) + t) != 255)
	return hidden

# West walls that are the closed door of the Triton: there are two, one above the other.
func _door(map: TftdMapNode) -> Vector3i:
	var squad: Vector3i = map.get_units()[0].get_grid_pos()
	for y in range(squad.y - 4, squad.y + 5): for x in range(squad.x - 5, squad.x + 6):
		var t := Vector3i(x, y, 0)
		if x < 1 or y < 1 or x >= map.get_map_cols() or y >= map.get_map_rows() - 1: continue
		var a: int = map.get_tile_parts_xyz(t).z >> 16
		if a and a == map.get_tile_parts_xyz(t + Vector3i(0, 1, 0)).z >> 16 and map.get_tile_parts_xyz(t + Vector3i(-1, 0, 0)).x \
				and map.is_standable(t) and map.is_standable(t - Vector3i(1, 0, 0)):
			return t
	return Vector3i(-1, -1, -1)

func _initialize() -> void:
	seed(5)
	var main: Node = (load("res://scenes/battle.tscn") as PackedScene).instantiate()
	var map := main.get_node("TftdMapNode") as TftdMapNode
	map.battle_seed = 1
	map.craft = "triton" # the checks below are about that model and its sliding door leaves
	root.add_child(main)
	await process_frame
	_check(map.get_map_cols() == 40 and map.get_map_rows() == 40, "40 x 40 tiles")
	var first := _tiles(map)
	var slowest := 0
	var squad_starts := {}
	for s in range(1, 13):
		map.battle_seed = s
		var t0 := Time.get_ticks_msec()
		main._start_battle("")
		slowest = maxi(slowest, Time.get_ticks_msec() - t0)
		if s == 1: _check(_tiles(map) == first, "the same seed gives the same battlefield")
		if s == 2: _check(_tiles(map) != first, "another seed gives another one")
		var sides := [0, 0]
		var taken := {}
		for u in map.get_units():
			sides[u.get_faction()] += 1
			_check(map.is_standable(u.get_grid_pos()), "seed %d: %s stands at %s" % [s, u.name, u.get_grid_pos()])
			_check(not taken.has(u.get_grid_pos()), "seed %d: two units at %s" % [s, u.get_grid_pos()])
			taken[u.get_grid_pos()] = true
		_check(sides == [8, 8], "seed %d: 8 against 8, not %s" % [s, sides])

		await process_frame # the last battle is gone then
		_check(_craft_hidden(map) == 0, "seed %d: the player sees all of his craft from the start" % s)

		# Every alien has at least one reachable standing position beside it.
		# A large value here intentionally tests path connectivity, not the
		# soldier's 120 TU walk budget. reachable_tiles_for clamps its budget
		# to 2 * energy, so it cannot answer a whole-map connectivity question.
		var soldier: TftdUnitNode = map.get_units()[0]
		squad_starts[soldier.get_grid_pos()] = true
		var energy: int = int(soldier.get_meta("energy", -1))
		_check(energy > 0, "seed %d: spawned soldier has native energy metadata" % s)
		var reach := {}
		for tile in map.reachable_tiles_for(soldier, 100000): reach[tile] = true
		var cut_off := []
		var over_turn := []
		var outside_blocked := map.path_cost_for(soldier, Vector3i(-1, -1, 0))
		_check(outside_blocked < 0, "seed %d: out-of-bounds target is unreachable" % s)
		for u in map.get_units():
			if u.get_faction() != 1:
				continue
			var nearby_path := false
			var cheapest := 2147483647
			for d in [Vector3i(1, 0, 0), Vector3i(-1, 0, 0), Vector3i(0, 1, 0), Vector3i(0, -1, 0)]:
				var tu: int = map.path_cost_for(soldier, u.get_grid_pos() + d)
				if tu >= 0:
					nearby_path = true
					if tu < cheapest:
						cheapest = tu
			if not nearby_path:
				cut_off.append("%s blocked" % u.get_grid_pos())
			else:
				var in_walk_range := false
				for d in [Vector3i(1, 0, 0), Vector3i(-1, 0, 0), Vector3i(0, 1, 0), Vector3i(0, -1, 0)]:
					in_walk_range = in_walk_range or reach.has(u.get_grid_pos() + d)
				if cheapest > 2 * energy:
					over_turn.append("%s %dTU (within_turn=%s)" % [u.get_grid_pos(), cheapest, in_walk_range])
				if not in_walk_range and cheapest <= 2 * energy:
					cut_off.append("%s missing from reach set despite %d TU path" % [u.get_grid_pos(), cheapest])
		if not cut_off.is_empty() or not over_turn.is_empty():
			print("path diagnostics seed=", s, " start=", soldier.get_grid_pos(), " blocked=", cut_off, " beyond one turn=", over_turn)
		_check(cut_off.is_empty(), "seed %d: alien connectivity failure: %s" % [s, cut_off])

		var door := _door(map)
		_check(door.x >= 0, "seed %d: the Triton has a door" % s)
		if door.x < 0: continue
		var inside: TftdUnitNode = null
		for u in map.get_units():
			if u.get_grid_pos() == door - Vector3i(1, 0, 0): inside = u
		_check(inside != null, "seed %d: somebody stands at the door" % s)
		if inside == null: continue
		var closed := map.get_tile_parts_xyz(door).z
		var seen := 0
		for y in map.get_map_rows(): for x in map.get_map_cols(): seen += int(map.get_tile_fog(Vector3i(x, y, 0)) == 255)
		var floor_cost: int = map.path_cost_for(inside, door)
		map.select_unit_at(inside.get_grid_pos())
		_check(map.order_move(door), "seed %d: walks through the door" % s)
		_check(map.get_tile_parts_xyz(door).z != closed and map.get_tile_parts_xyz(door + Vector3i(0, 1, 0)).z != closed, "seed %d: both leaves open" % s)
		await _idle(map)
		_check(inside.get_grid_pos() == door or inside.get_grid_pos() == door - Vector3i(1, 0, 0), "seed %d: came out" % s)
		if inside.get_grid_pos() == door:
			_check(map.path_cost_for(inside, door - Vector3i(1, 0, 0)) == 4, "seed %d: an open door costs nothing extra" % s)
			_check(floor_cost >= 5, "seed %d: the closed one did (%d)" % [s, floor_cost])
			var now := 0
			for y in map.get_map_rows(): for x in map.get_map_cols(): now += int(map.get_tile_fog(Vector3i(x, y, 0)) == 255)
			_check(_craft_hidden(map) == 0, "seed %d: the craft stays in sight" % s)
			_check(map.find_child("TritonDoorA", true, false).position.z < map.find_child("Triton", true, false).position.z - 1.0, "seed %d: the panels slide" % s)
			_check(now > seen, "seed %d: the door lets sight through (%d, %d)" % [s, seen, now])
			map.end_turn()
			main._ai.reset_memory() # no alien moves in between
			_check(map.get_tile_parts_xyz(door).z == closed, "seed %d: shuts at the turn's end, somebody beside it or not (as the game)" % s)
			map.end_turn()
			for step in [Vector3i(2, 0, 0), Vector3i(1, 0, 0), Vector3i(2, 1, 0), Vector3i(1, 1, 0), Vector3i(1, -1, 0)]:
				if map.unit_move(inside, door + step): break
			await _idle(map)
			var others := false
			for u in map.get_units():
				var d: Vector3i = u.get_grid_pos() - door
				others = others or (u.is_alive() and d.z == 0 and d.x in [-1, 0] and d.y in [0, 1])
			map.end_turn()
			main._ai.reset_memory()
			if not others: _check(map.get_tile_parts_xyz(door).z == closed, "seed %d: closes behind him" % s)
	print("slowest start ", slowest, " ms")
	_check(squad_starts.size() > 1, "deployment seeds vary the first soldier's starting tile")
	print("distinct soldier starts: ", squad_starts.size())

	if OS.get_cmdline_user_args().has('--reachability-only'):
		await _finish(main)
		print('reachability deployments: 12 seeds, FAILS=', _fails)
		quit(_fails)
		return

	# A battle: the squad walks toward the far side, the aliens play themselves.
	map.battle_seed = 3
	main._start_battle("")
	for round in 6:
		for u in map.get_units():
			if u.get_faction() != 0 or not u.is_alive() or main._battle_over: continue
			map.select_unit_at(u.get_grid_pos())
			var tiles: Array = map.get_reachable_tiles()
			if tiles.is_empty(): continue
			map.order_move(tiles.pick_random())
			await _idle(map)
		if main._battle_over: break
		main._on_end_turn_pressed()
		var t := 0
		while (map.get_active_faction() != 0 or main._panic_busy) and t < 4000 and not main._battle_over:
			await process_frame
			t += 1
		_check(t < 4000, "the alien turn ends")
		var places := {}
		for u in map.get_units():
			if not u.is_alive(): continue
			_check(not places.has(u.get_grid_pos()) and map.is_standable(u.get_grid_pos()), "after round %d: %s at %s" % [round, u.name, u.get_grid_pos()])
			places[u.get_grid_pos()] = true
	print("battle: round ", map.get_turn_number())
	await _finish(main)
	print("FAILS=", _fails)
	quit(_fails)
