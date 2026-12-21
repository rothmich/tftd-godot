extends SceneTree
# Going up and down a level by the game's own step rules, on the Triton: its back ramp, its roof, its wings.
# The ramp's low piece is too far below the middle one for a step up (the game's limit), so nobody climbs it from the
# seabed; from the middle piece the top one lifts a unit onto the roof; from the roof one walks down it, or off an edge.
# The wings (TRITON 5-11, 32-37) are walked from the seabed. The east chamfer's rear end (31, tile (6, 1), 18 voxels up)
# is a step down from the roof and a step back up onto it: the hull's corner pieces beside that slanting step are in
# the way on its own level, but from 16 voxels up the game tests the step's walls again one level up (TACTICAL.elf
# 0x3fbbd), corners and all. Off it onto the wing one may go. From the wing the game refuses the step onto it (the
# hull's corner, 29 at 255 TU, stands beside that slanting step, and from 10 voxels up there is no second test); we
# allow it, our one departure from the game's steps (EXTRA_CLIMBS in src/game/pathfinder.cpp), so the roof is reached
# from the seabed up the east wing. Nothing else changes: the west wing still leads nowhere higher.
# The raised block on the roof (12, the "antenna tower") is cover: a unit kneeling behind it is out of sight and shots
# at it hit the block.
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
	_check(not p.valid or (p.tiles.size() > 2 and O + Vector3i(6, 1, 0) in p.tiles), "the low piece to the middle one is too high a step (the only way round is over the roof)")
	p = _path(map, u, Vector3i(4, 12, 0), Vector3i(4, 5, 1))
	_check(p.valid and not O + Vector3i(4, 10, 0) in p.tiles and O + Vector3i(6, 1, 0) in p.tiles, "so the roof is not reached from the seabed by the ramp, only up the east wing (%s)" % [p])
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

	await _wings(map, u)
	await _cover(map, u)

	print("FAILS=", _fails)
	quit()

func _step(map: TftdMapNode, u: TftdUnitNode, from: Vector3i, to: Vector3i, tu: int, what: String) -> void:
	var p := _path(map, u, from, to)
	_check(p.valid and p.tiles.size() == 2 and p.costs.size() == 1 and p.costs[0] == tu, "%s: one step of %d TU, %s" % [what, tu, p])

func _wings(map: TftdMapNode, u: TftdUnitNode) -> void:
	var feet := func(t: Vector3i) -> float: return map.unit_world_pos(O + t).y
	# The game's heights: the outer wing 6 voxels up, the inner 10, the chamfer's rear end 18.
	for t in [Vector3i(8, 2, 0), Vector3i(8, 3, 0), Vector3i(8, 4, 0), Vector3i(0, 2, 0), Vector3i(0, 3, 0)]:
		_check(absf(feet.call(t) - 0.6) < 0.05, "outer wing %s at 0.6: %.2f" % [t, feet.call(t)])
	for t in [Vector3i(7, 2, 0), Vector3i(7, 3, 0), Vector3i(7, 4, 0), Vector3i(1, 1, 0), Vector3i(1, 2, 0), Vector3i(1, 3, 0)]:
		_check(absf(feet.call(t) - 1.0) < 0.05, "inner wing %s at 1.0: %.2f" % [t, feet.call(t)])
	_check(map.is_standable(O + Vector3i(6, 1, 0)) and absf(feet.call(Vector3i(6, 1, 0)) - 1.8) < 0.05, "the chamfer's rear end at 1.8")
	# East wing: the seabed (2 voxels up) to the outer wing, to the inner one, straight and on the slant.
	_step(map, u, Vector3i(9, 3, 0), Vector3i(8, 3, 0), 4, "seabed onto the east wing's tip")
	_step(map, u, Vector3i(8, 3, 0), Vector3i(7, 3, 0), 4, "east wing, up to its root")
	_step(map, u, Vector3i(8, 3, 0), Vector3i(7, 2, 0), 6, "east wing, up to its root on the slant")
	var p := _path(map, u, Vector3i(9, 3, 0), Vector3i(7, 2, 0))
	_check(p.valid and p.cost == 10, "seabed to the east wing's root: 10 TU, %s" % [p])
	# West wing: rows 1 to 3; from the seabed onto its tip, then its root.
	_step(map, u, Vector3i(0, 5, 0), Vector3i(0, 4, 0), 4, "seabed under the west wing's trailing edge")
	_step(map, u, Vector3i(0, 4, 0), Vector3i(0, 3, 0), 4, "seabed onto the west wing's tip")
	_step(map, u, Vector3i(0, 3, 0), Vector3i(1, 2, 0), 6, "west wing, up to its root on the slant")
	_step(map, u, Vector3i(1, 2, 0), Vector3i(1, 1, 0), 4, "west wing root, forward")
	p = _path(map, u, Vector3i(0, 5, 0), Vector3i(1, 1, 0))
	_check(p.valid and p.cost == 18, "seabed to the west wing's front root piece: 18 TU, %s" % [p])
	# Up the east wing onto the roof (our departure from the game, see the top): the wing's root onto the chamfer's rear
	# end on the slant, 6 TU, as the step back down; the seabed straight onto it is still too high a step. The west wing
	# ends at the cabin's side (255 TU, under 16 voxels): no way up there.
	_step(map, u, Vector3i(7, 2, 0), Vector3i(6, 1, 0), 6, "the east wing's root up onto the chamfer's rear end (not in the game)")
	p = _path(map, u, Vector3i(7, 1, 0), Vector3i(6, 1, 0))
	_check(p.valid and p.tiles.size() > 2 and p.tiles[-2] == O + Vector3i(7, 2, 0), "the seabed beside the chamfer's rear end: 16 voxels, too high a step; by the wing's root (%s)" % [p])
	p = _path(map, u, Vector3i(9, 2, 0), Vector3i(5, 2, 1))
	_check(p.valid and p.cost == 20 and p.costs == [4, 4, 6, 6] and p.tiles == [O + Vector3i(9, 2, 0), O + Vector3i(8, 2, 0), O + Vector3i(7, 2, 0), O + Vector3i(6, 1, 0), O + Vector3i(5, 2, 1)],
			"seabed, east wing, chamfer's end, roof: 4 + 4 + 6 + 6 TU, %s" % [p])
	p = _path(map, u, Vector3i(7, 2, 0), Vector3i(4, 5, 1))
	_check(p.valid and O + Vector3i(6, 1, 0) in p.tiles, "the roof is reached from the east wing, by the chamfer's end")
	for t in [Vector3i(1, 1, 0), Vector3i(0, 1, 0), Vector3i(0, 2, 0), Vector3i(0, 3, 0), Vector3i(1, 2, 0), Vector3i(1, 3, 0), Vector3i(0, 5, 0)]:
		p = _path(map, u, t, Vector3i(3, 3, 1))
		_check(p.valid and O + Vector3i(6, 1, 0) in p.tiles, "from the west wing (%s) the roof is reached only round by the east one" % [t])
	# The walk up, a tile at a time, drawn at the tile's height on each; then down again the same way.
	var up := [Vector3i(9, 2, 0), Vector3i(8, 2, 0), Vector3i(7, 2, 0), Vector3i(6, 1, 0), Vector3i(5, 2, 1)]
	map.debug_place_unit(u, O + up[0])
	map.select_unit_at(u.get_grid_pos())
	for way in [up.slice(1), [Vector3i(6, 1, 0), Vector3i(7, 2, 0), Vector3i(8, 2, 0), Vector3i(9, 2, 0)]]:
		for t in way:
			_check(map.order_move(O + t), "walks on to %s" % [t])
			await _idle(map)
			_check(u.get_grid_pos() == O + t, "stands on %s: %s" % [t, u.get_grid_pos() - O])
			_check(absf(u.global_position.y - feet.call(t)) < 0.01, "drawn at %s's height %.2f: %.2f" % [t, feet.call(t), u.global_position.y])
	# And in one go: from the seabed up onto the roof (a walk may stop when it shows something new: then on again).
	map.debug_place_unit(u, O + Vector3i(9, 2, 0))
	map.select_unit_at(u.get_grid_pos())
	for tries in 3:
		if u.get_grid_pos() == O + Vector3i(5, 2, 1) or not map.order_move(O + Vector3i(5, 2, 1)): break
		await _idle(map)
	_check(u.get_grid_pos() == O + Vector3i(5, 2, 1), "walked from the seabed onto the roof: %s" % [u.get_grid_pos() - O])
	_check(absf(u.global_position.y - feet.call(Vector3i(5, 2, 1))) < 0.01, "drawn on the roof")
	# The roof and the chamfer's rear end: down and back up, one slanting step each way, then on down the wing.
	_step(map, u, Vector3i(5, 2, 1), Vector3i(6, 1, 0), 6, "roof down onto the chamfer's rear end")
	_step(map, u, Vector3i(6, 1, 0), Vector3i(5, 2, 1), 6, "chamfer's rear end back up onto the roof")
	_step(map, u, Vector3i(6, 1, 0), Vector3i(7, 2, 0), 6, "chamfer's rear end down onto the east wing")
	p = _path(map, u, Vector3i(6, 1, 0), Vector3i(4, 5, 1))
	_check(p.valid and p.tiles.size() > 1 and p.tiles[1] == O + Vector3i(5, 2, 1), "from the chamfer's end over the roof")
	map.debug_place_unit(u, O + Vector3i(6, 1, 0))
	map.select_unit_at(u.get_grid_pos())
	_check(absf(u.global_position.y - feet.call(Vector3i(6, 1, 0))) < 0.01, "drawn on the chamfer's end")
	_check(map.order_move(O + Vector3i(5, 2, 1)), "walks up onto the roof")
	await _idle(map)
	_check(u.get_grid_pos() == O + Vector3i(5, 2, 1), "on the roof from the chamfer's end")
	_check(absf(u.global_position.y - feet.call(Vector3i(5, 2, 1))) < 0.01, "drawn on the roof")
	_check(map.order_move(O + Vector3i(9, 3, 0)), "and down by the wing to the seabed")
	await _idle(map)
	_check(u.get_grid_pos() == O + Vector3i(9, 3, 0), "back on the seabed")

func _cover(map: TftdMapNode, u: TftdUnitNode) -> void:
	var ours := []
	for v in map.get_units():
		if v.get_faction() == 0 and v.is_alive() and v != u: ours.append(v)
	_check(ours.size() >= 3, "aquanauts to shoot with")
	if ours.size() < 3: return
	var mast := O + Vector3i(4, 3, 1)
	_check(not map.is_standable(mast) and map.is_standable(O + Vector3i(3, 3, 1)) and map.is_standable(O + Vector3i(3, 2, 1)) \
			and map.is_standable(O + Vector3i(5, 3, 1)), "one stands beside the mast, not on it")
	var target: TftdUnitNode = ours.pop_back()
	var shooter: TftdUnitNode = ours.pop_back()
	map.debug_place_unit(u, O + Vector3i(9, 6, 0))
	map.debug_place_unit(target, O + Vector3i(3, 2, 1))
	map.debug_place_unit(shooter, O + Vector3i(5, 5, 1))
	shooter.set_facing(7)
	_check(map.has_clear_shot(shooter, target.get_grid_pos()) and map.can_see(shooter, target), "a unit standing behind the mast shows over it")
	map.select_unit_at(target.get_grid_pos())
	map.order_kneel()
	_check(target.is_kneeling(), "kneels")
	map.select_unit_at(shooter.get_grid_pos())
	_check(not map.has_clear_shot(shooter, target.get_grid_pos()), "kneeling behind the mast: no clear shot")
	_check(not map.can_see(shooter, target), "kneeling behind the mast: out of sight")
	var tu := shooter.get_tu()
	var items := map.get_unit_items(shooter)
	for aimed in [false, true]:
		var blocked := map.fire_shot(target.get_grid_pos(), aimed)
		_check(not blocked.fired and blocked.get("blocked", false), "normal fire refused behind mast")
		_check(shooter.get_tu() == tu and map.get_unit_items(shooter) == items, "blocked shot costs no TU or ammunition")
	# Ctrl-click still fires into cover without bypassing projectile collision.
	var on_mast := 0
	var on_unit := 0
	var fired := 0
	while fired < 10:
		var r: Dictionary = map.unit_fire(shooter, target.get_grid_pos(), true, true)
		if not r.get("fired", false):
			map.unit_reload(shooter)
			r = map.unit_fire(shooter, target.get_grid_pos(), true, true)
		if not r.get("fired", false):
			if ours.is_empty(): break
			map.debug_place_unit(shooter, O + Vector3i(9, 7, 0))
			shooter = ours.pop_back()
			map.debug_place_unit(shooter, O + Vector3i(5, 5, 1))
			continue
		fired += 1
		await _idle(map)
		if r.hit_type == 2: on_unit += 1
		elif r.hit_type == 1 and r.hit_tile == mast: on_mast += 1
	_check(fired == 10, "ten shots")
	_check(on_unit == 0 and on_mast >= 6, "shots at a unit kneeling behind the mast hit the mast: %d of %d, the unit %d" % [on_mast, fired, on_unit])
