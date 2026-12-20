extends SceneTree
# A walk stops on the tile where an alien comes into view, as in the game (TACTICAL.elf 0x3c360): the game looks
# round after each step and, before the first one, at each eighth of the turn toward it; what it sees for the first
# time ends the walk there. Covered: straight and diagonal walks, the turn before setting off, a sighting through a
# door the walker just opened, an alien that was in view, went out of it and comes back, and an alien a standing
# squad-mate already has in view (that one stops nobody: the side has seen it).
# Also the rude gesture an aquanaut may make at an alien it sees: it runs and ends without moving the unit or
# spending time units.
# godot --headless --path project --script ../tests/spotting.gd

var _fails := 0
var map: TftdMapNode
var main: Node
var walker: TftdUnitNode
var mate: TftdUnitNode
var alien: TftdUnitNode
const NOWHERE := Vector3i(-1, -1, -1)
var first_case := {}

func _check(cond: bool, msg: String) -> void:
	if not cond:
		print("FAIL: ", msg)
		_fails += 1

func _idle() -> void:
	var t := 0
	while (map.any_unit_moving() or map.any_unit_dying()) and t < 4000:
		await process_frame
		t += 1
	_check(t < 4000, "a walk got stuck")

func _sees(tile: Vector3i, facing: int) -> bool:
	map.debug_place_unit(walker, tile)
	walker.set_facing(facing)
	return map.can_see(walker, alien)

# A straight, open way of n steps along dir, and a tile for the alien whose view along it (one bool per tile of the way,
# facing `facing`, and `start_facing` on the first) `want` accepts by giving the step it must stop on (-1: not this one).
func _find(n: int, dir: Vector3i, facing: int, start_facing: int, want: Callable, near := NOWHERE, hint := []) -> Dictionary:
	if hint.size() == 2: # where it was found before: checked again, searched for only if it no longer holds
		var r := _try(n, dir, facing, start_facing, want, hint[0], [hint[1]])
		if not r.is_empty(): return r
		print("  (the known place no longer holds: searching)")
	if near != NOWHERE: return _try(n, dir, facing, start_facing, want, near, [])
	for y in range(2, map.get_map_rows() - 2, 2):
		for x in range(2, map.get_map_cols() - 2, 2):
			var r := _try(n, dir, facing, start_facing, want, Vector3i(x, y, 0), [])
			if not r.is_empty(): return r
	return {}

func _try(n: int, dir: Vector3i, facing: int, start_facing: int, want: Callable, s: Vector3i, cands: Array) -> Dictionary:
	var cols := map.get_map_cols()
	var rows := map.get_map_rows()
	var e := s + dir * n
	if e.x < 1 or e.y < 1 or e.x >= cols - 1 or e.y >= rows - 1: return {}
	if map.unit_at(e) != null and map.unit_at(e) != walker: return {}
	map.debug_place_unit(walker, s)
	walker.set_facing(start_facing)
	map.select_unit_at(s)
	var pp: Dictionary = map.preview_path(e)
	var straight: bool = pp.get("valid", false) and pp.tiles.size() == n + 1
	for i in (pp.tiles.size() if straight else 0):
		if pp.tiles[i] != s + dir * i: straight = false
	if not straight: return {}
	var side := Vector3i(-dir.y, dir.x, 0)
	if cands.is_empty():
		for a in 60: cands.append(s + dir * (a % 12) + side * ((a / 12) * 2 - 4) + dir * 3)
	for c: Vector3i in cands:
		if c.x < 0 or c.y < 0 or c.x >= cols or c.y >= rows or not map.is_standable(c): continue
		if map.unit_at(c) != null and map.unit_at(c) != alien: continue
		if (c - s).x * side.x + (c - s).y * side.y == 0: continue # not on the way itself
		map.debug_place_unit(alien, c)
		var seen := [_sees(s, start_facing)]
		for i in range(1, n + 1): seen.append(_sees(s + dir * i, facing))
		var k: int = want.call(seen, s)
		if k >= 0:
			print("  found ", s, " alien ", c, " seen ", seen)
			return {"start": s, "end": e, "alien": c, "k": k, "dir": dir, "facing": start_facing, "seen": seen}
	return {}

# First seen at step k, from k on.
func _first_at(seen: Array, _s: Vector3i) -> int:
	var k := seen.find(true)
	if k < 2 or k > seen.size() - 3: return -1
	for i in range(k, seen.size()):
		if not seen[i]: return -1
	return k

# Walks the case and says on which tile the walker ends, and whether the walk was stopped by a sighting.
func _walk(cs: Dictionary, mate_tile := NOWHERE) -> Dictionary:
	map.debug_place_unit(mate, mate_tile if mate_tile != NOWHERE else Vector3i(0, 0, 3))
	map.debug_place_unit(alien, cs.alien)
	map.debug_place_unit(walker, cs.start)
	walker.set_facing(cs.facing)
	map.update_visibility()
	map.select_unit_at(cs.start)
	var spotted := []
	var steps := []
	var cb := func(u: TftdUnitNode, _n: int) -> void: spotted.append(u.get_grid_pos())
	var sc := func(t: Vector3i) -> void: steps.append([t, map.can_see(walker, alien) or map.can_see(mate, alien)])
	map.enemy_spotted.connect(cb)
	walker.step_completed.connect(sc)
	var tu := walker.get_tu()
	var ok := map.order_move(cs.end)
	await _idle()
	map.enemy_spotted.disconnect(cb)
	walker.step_completed.disconnect(sc)
	var at := walker.get_grid_pos()
	var walked_after := 0 # steps taken after the step on which the alien was first seen
	var shown_at := -1
	for i in steps.size():
		if steps[i][1] and shown_at < 0: shown_at = i
	if shown_at >= 0: walked_after = steps.size() - 1 - shown_at
	print("  ", cs.get("name", ""), ": ordered ", ok, " from ", cs.start, " stopped at ", at, " after ", steps.size(),
		" steps; first seen after step ", shown_at + 1, ", walked on ", walked_after, "; spotted ", spotted, " facing ", walker.get_facing())
	return {"at": at, "spotted": spotted, "steps": steps.size(), "walked_after": walked_after, "tu": tu - walker.get_tu()}

# West walls that are the closed door of the Triton (from tests/battlefield.gd).
func _door() -> Vector3i:
	var squad: Vector3i = walker.get_grid_pos()
	for y in range(squad.y - 6, squad.y + 7): for x in range(squad.x - 7, squad.x + 8):
		var t := Vector3i(x, y, 0)
		if x < 1 or y < 1 or x >= map.get_map_cols() or y >= map.get_map_rows() - 1: continue
		var a: int = map.get_tile_parts_xyz(t).z >> 16
		if a and a == map.get_tile_parts_xyz(t + Vector3i(0, 1, 0)).z >> 16 and map.get_tile_parts_xyz(t + Vector3i(-1, 0, 0)).x \
				and map.is_standable(t) and map.is_standable(t - Vector3i(1, 0, 0)):
			return t
	return NOWHERE

func _initialize() -> void:
	main = (load("res://scenes/battle.tscn") as PackedScene).instantiate()
	map = main.get_node("TftdMapNode") as TftdMapNode
	map.battle_seed = 4
	map.battle_hour = 12
	map.craft = "triton"
	root.add_child(main)
	for i in 3: await process_frame
	map.set_debug_free_tu(true)
	var xs := []
	var al := []
	for v in map.get_units():
		if not v.is_alive(): continue
		if v.get_faction() == 0 and v.can_kneel(): xs.append(v)
		elif v.get_faction() == 1: al.append(v)
	_check(xs.size() >= 2 and al.size() >= 1, "a squad and an alien")
	if xs.size() < 2 or al.is_empty():
		print("FAILS=", _fails)
		quit()
		return
	walker = xs[0]
	mate = xs[1]
	alien = al[0]
	var door := _door()
	for v in map.get_units(): # nobody else looks or is looked at
		if v.is_alive() and v != walker and v != mate and v != alien: v.take_damage(9999)
	await _idle()
	for i in 30: await process_frame
	map.set_debug_invincible(true)
	map.debug_place_unit(mate, Vector3i(0, 0, 3))

	# Straight on: it stops on the tile it first sees the alien from, the step that showed it the last one.
	var cs := _find(10, Vector3i(1, 0, 0), 2, 2, _first_at, NOWHERE, [Vector3i(24, 8, 0), Vector3i(38, 6, 0)])
	first_case = cs
	cs["name"] = "east"
	_check(not cs.is_empty(), "a straight way with an alien coming into view")
	if not cs.is_empty():
		var r: Dictionary = await _walk(cs)
		_check(r.at == cs.start + cs.dir * cs.k, "straight: stops where the alien comes into view (%s, wanted %s)" % [r.at, cs.start + cs.dir * cs.k])
		_check(r.walked_after == 0 and r.spotted.size() == 1, "straight: not a step further, and it is told once")

		# The same alien, already in view of a squad-mate who stands still: the side has seen it, nobody stops for it.
		var m := NOWHERE
		for t in [cs.alien + Vector3i(-3, 0, 0), cs.alien + Vector3i(0, 3, 0), cs.alien + Vector3i(0, -3, 0), cs.alien + Vector3i(-2, 2, 0), cs.alien + Vector3i(-2, -2, 0)]:
			if m == NOWHERE and map.is_standable(t) and map.unit_at(t) == null:
				map.debug_place_unit(mate, t)
				mate.set_facing(0)
				for f in 8:
					mate.set_facing(f)
					if map.can_see(mate, alien):
						m = t
						break
		if m != NOWHERE:
			var keep := mate.get_facing()
			map.debug_place_unit(mate, m)
			mate.set_facing(keep)
			var r2: Dictionary = await _walk(cs, m)
			_check(r2.at == cs.end and r2.spotted.is_empty(), "an alien the side already sees stops nobody, as in the game (%s)" % [r2.at])
		map.debug_place_unit(mate, Vector3i(0, 0, 3))

	# Diagonally.
	cs = _find(8, Vector3i(1, 1, 0), 3, 3, _first_at, NOWHERE, [Vector3i(22, 2, 0), Vector3i(30, 18, 0)])
	cs["name"] = "diagonal"
	_check(not cs.is_empty(), "a diagonal way with an alien coming into view")
	if not cs.is_empty():
		var r: Dictionary = await _walk(cs)
		_check(r.at == cs.start + cs.dir * cs.k and r.walked_after == 0, "diagonal: stops where the alien comes into view (%s, wanted %s)" % [r.at, cs.start + cs.dir * cs.k])

	# On turning to set off: no step at all, and it ends facing the way it saw the alien.
	cs = _find(6, Vector3i(1, 0, 0), 2, 6, func(seen: Array, s: Vector3i) -> int:
		if seen[0]: return -1
		return 0 if _sees(s, 2) else -1, NOWHERE, [Vector3i(6, 2, 0), Vector3i(9, 0, 0)])
	cs["name"] = "turn first"
	_check(not cs.is_empty(), "an alien behind the walker, in view once it turns to set off")
	if not cs.is_empty():
		var r: Dictionary = await _walk(cs)
		_check(r.at == cs.start and r.steps == 0 and r.spotted.size() == 1, "turning to set off shows the alien: no step (%s)" % [r.at])
		_check(map.can_see(walker, alien), "and it faces where it saw it from (%d)" % walker.get_facing())

	# In view, out of it behind something, and back: seen again, it stops the walk again.
	cs = _find(10, Vector3i(1, 0, 0), 2, 2, func(seen: Array, _s: Vector3i) -> int:
		if not seen[0]: return -1
		var gone := seen.find(false)
		if gone < 1: return -1
		var back := seen.find(true, gone)
		return back if back > gone and back < seen.size() - 1 else -1, NOWHERE, [Vector3i(28, 14, 0), Vector3i(35, 10, 0)])
	cs["name"] = "lost and seen again"
	if cs.is_empty():
		print("  (no way found where an alien goes out of view and comes back)")
	else:
		var r: Dictionary = await _walk(cs)
		_check(r.at == cs.start + cs.dir * cs.k, "seen again after going out of view: stops there (%s, wanted %s)" % [r.at, cs.start + cs.dir * cs.k])

	# Through the door it opens: it takes the step into the doorway and stops there.
	if door == NOWHERE:
		print("  (no Triton door found)")
	else:
		cs = _find(4, Vector3i(1, 0, 0), 2, 2, func(seen: Array, _s: Vector3i) -> int:
			return 1 if not seen[0] and seen[1] and seen[2] else -1, door - Vector3i(1, 0, 0))
		cs["name"] = "through a door"
		_check(not cs.is_empty(), "an alien outside the Triton's door")
		if not cs.is_empty():
			var closed := map.get_tile_parts_xyz(door).z
			var r: Dictionary = await _walk(cs)
			_check(map.get_tile_parts_xyz(door).z != closed, "the door opened")
			_check(r.at == door and r.spotted.size() == 1, "through the door it opened: stops in the doorway (%s, wanted %s)" % [r.at, door])

	await _gesture_checks(first_case)
	print("FAILS=", _fails)
	quit()

# With the roll forced: an aquanaut who sees the alien shakes his fist, without a step, a time unit or a hold-up; he
# does it once for that alien; a walk, an aim or a throw comes first.
func _gesture_checks(cs: Dictionary) -> void:
	if cs.is_empty(): return
	map.set_debug_gesture(1)
	map.debug_place_unit(mate, Vector3i(0, 0, 3))
	var stand: Vector3i = cs.start + cs.dir * cs.k # he sees the alien from here
	map.debug_place_unit(alien, Vector3i(1, 0, 3))
	map.debug_place_unit(walker, stand)
	walker.set_facing(cs.facing)
	for i in 20: await process_frame
	map.set_debug_gesture(1)
	var tu := walker.get_tu()
	var pos := walker.position
	map.debug_place_unit(alien, cs.alien) # comes into view
	_check(alien.visible and walker.is_gesturing(), "seen for the first time: the gesture starts (forced roll)")
	var took := 0.0 # in the game's own time
	var moved := false
	var busy := false
	while walker.is_gesturing() and took < 4.0:
		await process_frame
		took += walker.get_process_delta_time()
		moved = moved or walker.position.distance_to(pos) > 0.001 or walker.get_grid_pos() != stand
		busy = busy or map.any_unit_moving()
	print("  gesture took ", took, " s")
	_check(not walker.is_gesturing() and took > 0.6 and took < 2.0, "the gesture ends after a second or so (%.2f s, one frame either way)" % took)
	_check(not moved and not busy and walker.get_tu() == tu, "it moves nothing, holds nothing up, costs no time units")
	_check(walker.get_facing() == cs.facing, "and he still faces the way he did")

	# Once for that alien: out of view and back, no second one.
	map.debug_place_unit(alien, Vector3i(1, 0, 3))
	map.set_debug_gesture(-1)
	map.debug_place_unit(alien, cs.alien)
	_check(not walker.is_gesturing(), "one gesture per alien")
	map.set_debug_gesture(0)

	# Aiming comes first.
	_check(walker.play_gesture(alien.global_position), "asked for by hand")
	for i in 5: await process_frame
	_check(walker.is_gesturing(), "it runs")
	walker.aim_at(alien.global_position)
	await process_frame
	await process_frame
	_check(not walker.is_gesturing(), "aiming ends it")
	for i in 60: await process_frame

	# Asked for on the way, it waits for the walk to end, and is dropped if the walk lasts.
	map.debug_place_unit(walker, cs.start)
	walker.set_facing(cs.facing)
	map.debug_place_unit(alien, Vector3i(1, 0, 3))
	map.select_unit_at(cs.start)
	_check(map.order_move(cs.end), "a walk")
	_check(walker.play_gesture(walker.global_position + Vector3(0, 1, -5)), "a gesture asked for on the way")
	while map.any_unit_moving():
		await process_frame
	_check(not walker.is_gesturing(), "not done while walking: dropped after a moment")
	await _idle()

