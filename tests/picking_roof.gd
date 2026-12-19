extends SceneTree
# The cursor on the Triton's roof, around an aquanaut standing there (and around one on its east wing): the roof tile
# under the mouse is the one picked, in the game's view and in the free view. What is under the mouse is found by
# casting the ray against the meshes drawn at that moment (the terrain and the bodies).
# The squad waiting in the cabin under the roof must not catch the cursor through it: a unit catches the pointer
# only where nothing drawn on the levels on show is in front of it (TftdMapNode::pick_unit). Pointing at a body still
# picks its unit, on the roof and, with the roof hidden, in the cabin.
# godot --headless --path project --script ../tests/picking_roof.gd

var _fails := 0
var _map: TftdMapNode
var _cam: Camera3D
var _bodies := {} # collision object id -> the unit it stands for (null: terrain)

func _check(cond: bool, msg: String) -> void:
	if not cond:
		print("FAIL: ", msg)
		_fails += 1

# A copy of what is drawn near the craft, as collision shapes: terrain on layer 1, each unit's body on layer 2.
func _build_truth(area: AABB) -> void:
	for b in _bodies.keys():
		var o = instance_from_id(b)
		if o: o.queue_free()
	_bodies.clear()
	for mi in _map.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		if not m.is_visible_in_tree() or m.mesh == null: continue
		if not (m.global_transform * m.get_aabb()).intersects(area): continue
		var unit: Node = m
		while unit and not (unit is TftdUnitNode): unit = unit.get_parent()
		var faces := m.mesh.get_faces()
		if faces.is_empty(): continue
		var shape := ConcavePolygonShape3D.new()
		shape.backface_collision = true
		shape.set_faces(faces)
		var body := StaticBody3D.new()
		body.collision_layer = 2 if unit else 1
		var col := CollisionShape3D.new()
		col.shape = shape
		body.add_child(col)
		root.add_child(body)
		body.global_transform = m.global_transform
		_bodies[body.get_instance_id()] = unit
	await physics_frame
	await physics_frame

# The first drawn thing under a screen point: {at, unit} or {} for nothing.
func _drawn_under(px: Vector2, mask: int) -> Dictionary:
	var q := PhysicsRayQueryParameters3D.create(_cam.project_ray_origin(px), _cam.project_ray_origin(px) + _cam.project_ray_normal(px) * 200.0, mask)
	q.hit_back_faces = true
	var hit := root.world_3d.direct_space_state.intersect_ray(q)
	if hit.is_empty(): return {}
	return {"at": hit.position, "unit": _bodies.get((hit.collider as Object).get_instance_id())}

# Rings 1-3 around the unit: points on the standing surface of each tile of the level on show that is in plain sight.
# Returns [right, tried, stolen by a unit].
func _sweep(u: TftdUnitNode, level: int, craft_only: bool, label: String) -> Array:
	var spot := u.get_grid_pos()
	var right := 0; var tried := 0; var stolen := 0
	var wrong := {}
	for r in [1, 2, 3]:
		for dy in range(-r, r + 1): for dx in range(-r, r + 1):
			if maxi(absi(dx), absi(dy)) != r: continue
			var t := Vector3i(spot.x + dx, spot.y + dy, level)
			if not _map.is_standable(t) or (craft_only and not _map.is_craft_tile(t)): continue
			for oy in [-0.5, 0.0, 0.5]: for ox in [-0.5, 0.0, 0.5]:
				var p := _map.unit_world_pos(t) + Vector3(ox, 0.02, oy)
				var px := _cam.unproject_position(p)
				var seen := _drawn_under(px, 3)
				if seen.is_empty() or seen.unit != null or (seen.at as Vector3).distance_to(p) > 0.15: continue # hidden
				tried += 1
				var got: Vector3i = (_cam as Object).call("tile_at", px)
				if got == t:
					right += 1
					continue
				if _map.pick_unit(_cam.project_ray_origin(px), _cam.project_ray_normal(px)).x >= 0:
					stolen += 1
				wrong["%s->%s" % [t, got]] = 1
	print("  %s: %d of %d points in sight picked right, %d caught by a unit %s" % [label, right, tried, stolen, wrong.keys().slice(0, 8)])
	return [right, tried, stolen]

# Points over the unit's drawn body pick its tile.
func _body(u: TftdUnitNode, label: String) -> void:
	var box := AABB(u.global_position - Vector3(0.8, 0.0, 0.8), Vector3(1.6, 2.4, 1.6))
	var lo := Vector2(1e9, 1e9); var hi := Vector2(-1e9, -1e9)
	for i in 8:
		var c := _cam.unproject_position(box.get_endpoint(i)); lo = lo.min(c); hi = hi.max(c)
	var on := 0; var ok := 0
	for iy in 24: for ix in 16:
		var px := lo + Vector2((hi.x - lo.x) * (ix + 0.5) / 16.0, (hi.y - lo.y) * (iy + 0.5) / 24.0)
		var seen := _drawn_under(px, 3)
		if seen.is_empty() or seen.unit != u: continue
		on += 1
		ok += int((_cam as Object).call("tile_at", px) == u.get_grid_pos())
	print("  %s: %d of %d points on the drawn body pick the unit" % [label, ok, on])
	_check(on >= 8 and ok == on, "%s: %d of %d points on the body pick it" % [label, ok, on])

func _view(game: bool, level: int, at: Vector3i) -> void:
	_cam.call("set_original_view", game)
	if not game:
		_cam.set("_distance", 18.0)
	_map.set_visible_level(level)
	_cam.call("focus", _map.tile_to_world(at))
	await process_frame
	await process_frame

func _initialize() -> void:
	var main: Node = (load("res://scenes/battle.tscn") as PackedScene).instantiate()
	_map = main.get_node("TftdMapNode") as TftdMapNode
	_map.battle_seed = 4
	_map.battle_hour = 12
	root.add_child(main) # the craft as the game shows it by default ("blender")
	for i in 3: await process_frame
	_map.reveal_map()
	_cam = main.get_node("Camera3D")
	var O := Vector3i(999, 999, 0)
	for y in _map.get_map_rows(): for x in _map.get_map_cols():
		if _map.is_craft_tile(Vector3i(x, y, 0)): O = Vector3i(mini(O.x, x), mini(O.y, y), 0)
	var squad := []
	for v in _map.get_units():
		if v.get_faction() == 0 and v.is_alive(): squad.append(v)
	_check(squad.size() >= 4, "a squad")
	var u: TftdUnitNode = squad[0]
	var area := AABB(Vector3(O.x - 4, -1, O.y - 4) * Vector3(2, 1, 2), Vector3(20 * 2, 8, 22 * 2))
	var under_roof := 0
	for v in squad:
		if v != u and _map.is_craft_tile(v.get_grid_pos()) and _map.is_standable(v.get_grid_pos() + Vector3i(0, 0, 1)): under_roof += 1
	_check(under_roof >= 3, "aquanauts in the cabin under the roof (%d)" % under_roof)

	# On the roof; the rest of the squad in the cabin below it.
	_map.debug_place_unit(u, O + Vector3i(4, 5, 1))
	_check(u.get_grid_pos() == O + Vector3i(4, 5, 1), "on the roof: %s" % u.get_grid_pos())
	for game in [true, false]:
		await _view(game, 1, u.get_grid_pos())
		await _build_truth(area)
		var label := ("game's view" if game else "free view") + ", on the roof"
		var r := _sweep(u, 1, true, label)
		_check(r[1] >= 100, "%s: enough points in sight (%d)" % [label, r[1]])
		_check(r[0] * 100 >= r[1] * 95, "%s: only %d of %d roof points picked right" % [label, r[0], r[1]])
		_body(u, label)
	# The cabin's units are not caught through the roof; with the roof hidden they are, by their bodies.
	await _view(true, 1, u.get_grid_pos())
	var through := 0; var covered := 0
	for v in squad:
		if v == u or not _map.is_craft_tile(v.get_grid_pos()) or v.get_grid_pos().z != 0: continue
		for h in [0.6, 1.2, 1.8]:
			var px := _cam.unproject_position(v.global_position + Vector3(0, h, 0))
			var seen := _drawn_under(px, 3)
			if seen.is_empty() or seen.unit == v: continue # in sight (by the open ramp)
			covered += 1
			if _map.pick_unit(_cam.project_ray_origin(px), _cam.project_ray_normal(px)) == v.get_grid_pos():
				through += 1
				print("    through: ", v.get_grid_pos(), " h=", h, " first drawn ", seen.at, " ", seen.unit)
	print("  units in the cabin caught through the roof: %d of %d pointings at them" % [through, covered])
	_check(covered >= 10 and through == 0, "%d of %d pointings caught a unit in the cabin through the roof" % [through, covered])
	await _view(true, 0, u.get_grid_pos())
	await _build_truth(area)
	for v in squad:
		if v != u and _map.is_craft_tile(v.get_grid_pos()):
			_body(v, "game's view, level 0, in the cabin at %s" % v.get_grid_pos())
			break

	# On the east wing, the roof shown: the cabin's units are under it.
	_map.debug_place_unit(u, O + Vector3i(7, 3, 0))
	for game in [true, false]:
		await _view(game, 1, u.get_grid_pos())
		await _build_truth(area)
		var label := ("game's view" if game else "free view") + ", from the wing"
		var r := _sweep(u, 1, true, label)
		_check(r[1] >= 50 and r[2] == 0 and r[0] * 100 >= r[1] * 95, "%s: %d of %d roof points right, %d caught by a unit" % [label, r[0], r[1], r[2]])
	print("FAILS=", _fails)
	quit(1 if _fails else 0)
