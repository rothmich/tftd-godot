extends SceneTree
# With the view on a unit's level nothing is drawn over the unit that the game would not draw over it
# (src/bridge/tftd_map_unit_front.cpp). For every tile one can stand on, on every level, with the view on that level,
# in the game's own view:
# - nothing hangs over the body: no rock or weed floating over a unit standing on the seabed under it (the unit stands
#   on top, at the rules' height);
# - nothing drawn above the level's top lies between the body and the eye (the levels above are hidden; a model that
#   reaches above its level is cut there while the level is on show);
# - no model of the unit's own tile's object stands in front of the body (the chunks' objects are left out in front of
#   a unit by the terrain shaders, taken here as done);
# - no model of the level on show reaches above its top.
# And a unit walking up a level (onto the Triton's wing, onto a rock's top) takes the view with it, so it is never
# hidden with its level.
# godot --headless --path project --script ../tests/nothing_overhead.gd [-- --only=CORAL|PORT]

var _fails := 0
var _map: TftdMapNode
var _bodies := {}

const SETS := {"CORAL": ["BLANKS", "SAND", "WEEDS", "CORAL", "ROCKS"], "PORT": ["BLANKS", "SEA", "PORT01", "PORT02"]}
const CONFIGS := [["CORAL", 4, "blender"], ["CORAL", 4, "triton"], ["CORAL", 7, "blender"], ["CORAL", 11, "blender"], ["CORAL", 2, "blender"], ["PORT", 4, "blender"]]

func _check(cond: bool, msg: String) -> void:
	if not cond:
		print("FAIL: ", msg)
		_fails += 1

func _label(m: Node) -> String:
	if m.has_meta("part"):
		return "model of part %d (slot %d) at %s" % [m.get_meta("part"), m.get_meta("slot"), m.get_meta("tile")]
	return String(m.name)

# Everything drawn now, but the units, as bodies to cast rays at.
func _build_truth() -> void:
	for b in _bodies.keys():
		var o = instance_from_id(b)
		if o: o.free()
	_bodies.clear()
	var shapes := {}
	for mi in _map.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		if not m.is_visible_in_tree() or m.mesh == null: continue
		var unit: Node = m
		while unit and not (unit is TftdUnitNode): unit = unit.get_parent()
		if unit: continue
		var shape: ConcavePolygonShape3D = shapes.get(m.mesh) # one for each mesh: the models are many, their meshes few
		if shape == null:
			var faces := m.mesh.get_faces()
			if faces.is_empty(): continue
			shape = ConcavePolygonShape3D.new()
			shape.backface_collision = true
			shape.set_faces(faces)
			shapes[m.mesh] = shape
		var body := StaticBody3D.new()
		var col := CollisionShape3D.new()
		col.shape = shape
		body.add_child(col)
		root.add_child(body)
		body.global_transform = m.global_transform
		_bodies[body.get_instance_id()] = [_label(m), m.has_meta("part"), int(m.get_meta("slot", -1)), m.get_meta("tile", Vector3i(-1, -1, -1))]
	await physics_frame
	await physics_frame

func _hit(from: Vector3, dir: Vector3, reach: float) -> Dictionary:
	var q := PhysicsRayQueryParameters3D.create(from, from + dir * reach)
	q.hit_back_faces = true
	q.hit_from_inside = true
	var hit := root.world_3d.direct_space_state.intersect_ray(q)
	if hit.is_empty(): return {}
	var info: Array = _bodies.get((hit.collider as Object).get_instance_id(), ["?", false, -1, Vector3i(-1, -1, -1)])
	return {"at": hit.position, "what": info[0], "model": info[1], "slot": info[2], "tile": info[3]}

func _load(cfg: Array) -> Node:
	var main: Node = (load("res://scenes/battle.tscn") as PackedScene).instantiate()
	_map = main.get_node("TftdMapNode") as TftdMapNode
	_map.set("terrain", cfg[0])
	_map.set("mcd_names", PackedStringArray(SETS[cfg[0]]))
	if cfg[0] != "CORAL": _map.set("depth", 0)
	_map.set("battle_seed", cfg[1])
	_map.set("battle_hour", 12)
	_map.set("craft", cfg[2])
	root.add_child(main)
	for i in 3: await process_frame
	return main

func _sweep(cfg: Array, main: Node) -> void:
	_map.reveal_map()
	var cam := main.get_node("Camera3D")
	cam.call("set_original_view", true)
	for i in 3: await process_frame
	var eye: Vector3 = (cam as Camera3D).global_basis.z.normalized() # toward the eye
	var name := "%s %d %s" % cfg
	var counts := {}
	var notes := {}
	for L in _map.get_level_count():
		_map.set_visible_level(L)
		await process_frame
		var ceiling := (L + 1) * 2.4
		# No model of the level on show reaches above its top.
		for mi in _map.find_children("*", "MeshInstance3D", true, false):
			var m := mi as MeshInstance3D
			if not m.is_visible_in_tree() or m.mesh == null: continue
			var p: Node = m
			var lvl := -1
			var unit := false
			while p and p != _map:
				if p is TftdUnitNode: unit = true
				if String(p.name).begins_with("Level_"): lvl = int(String(p.name).trim_prefix("Level_"))
				p = p.get_parent()
			if unit or lvl != L: continue
			var top := (m.global_transform * m.get_aabb()).end.y
			if top > ceiling + 0.03:
				var k := "%s: level %d: %s reaches %.2f m above the level's top" % [name, L, _label(m), top - ceiling]
				_check(false, k)
		await _build_truth()
		for y in _map.get_map_rows():
			for x in _map.get_map_cols():
				var t := Vector3i(x, y, L)
				if not _map.is_standable(t): continue
				var feet := _map.unit_world_pos(t)
				var tile_min := Vector2(x * 2.0 + 0.02, y * 2.0 + 0.02)
				var tile_max := Vector2(x * 2.0 + 1.98, y * 2.0 + 1.98)
				# Where the rules put a unit on a rock or weed its picture does not carry (the part's terrain level).
				var rules_feet := L * 2.4
				var obj := _map.get_tile_parts_xyz(t).y
				if obj > 0 and not _map.is_craft_tile(t):
					var info := _map.get_part_info(obj)
					if not info.get("ground", false) and not info.get("firm", false) and int(info.get("t_level", 0)) <= -4:
						rules_feet += -int(info.t_level) * 0.1
				var under := 0
				var in_wall_model := 0
				var wall_what := ""
				var above_cut := 0
				var own_model := 0
				var whats := {}
				for o in [Vector2.ZERO, Vector2(0.2, 0), Vector2(-0.2, 0), Vector2(0, 0.2), Vector2(0, -0.2)]:
					# Over the head: something with room under it (a unit buried in a bush is the next check's).
					# Over the head, with room under it: a rock or a weed one is drawn under. The plants of the unit's own
					# tile are drawn round it (their parts in front of it left out, as the game draws it over them),
					# unless it stands lower than the rules put it on that tile's object.
					var up := _hit(feet + Vector3(o.x, 0.05, o.y), Vector3.UP, 1.75)
					if not up.is_empty() and (up.at as Vector3).y > feet.y + 0.35:
						var uat: Vector3 = up.at
						var own_plant: bool = not up.model and uat.x > tile_min.x and uat.x < tile_max.x and uat.z > tile_min.y and uat.z < tile_max.y
						# An object's model the map puts in a wall's place of the unit's own tile (a port's crate): by the
						# rules one stands in it, on the floor, and the game draws the unit over it; that order is not
						# kept for Blender's models. Told, not counted.
						var own_wall_model: bool = up.model and up.tile == t and (up.slot == 1 or up.slot == 2)
						if own_wall_model:
							in_wall_model += 1
							wall_what = up.what
						elif not own_plant or feet.y < rules_feet - 0.05:
							under += 1
							whats[up.what] = true
					for h in [0.3, 0.7, 1.1, 1.5, 1.8]:
						var from := feet + Vector3(o.x, h, o.y)
						var hit := {}
						for skip in 8:
							hit = _hit(from, eye, 80.0)
							if hit.is_empty(): break
							var at: Vector3 = hit.at
							var own := at.x > tile_min.x and at.x < tile_max.x and at.z > tile_min.y and at.z < tile_max.y and at.y > feet.y + 0.03
							if own and not hit.model: # the chunks' object of the unit's own tile: left out in front of it
								from = at + eye * 0.01
								continue
							break
						if hit.is_empty(): continue
						if (hit.at as Vector3).y > ceiling + 0.03:
							above_cut += 1
							whats[hit.what] = true
						elif hit.model and hit.slot == 3 and hit.tile == t:
							own_model += 1
							whats[hit.what] = true
				if in_wall_model >= 2:
					notes["%s: %s: stands in %s, in a wall's place of its tile" % [name, t, wall_what]] = true
				var parts := _map.get_tile_parts_xyz(t)
				var what := "%s: %s (floor %d object %d, feet %.2f m up): " % [name, t, parts.x, parts.y, feet.y - L * 2.4]
				for kind in [["something hangs over the unit", under >= 2], ["drawn above the level's top in front of it", above_cut >= 2], ["its tile's object model in front of it", own_model >= 6]]:
					if not kind[1]: continue
					counts[kind[0]] = counts.get(kind[0], 0) + 1
					if counts[kind[0]] <= 8: print("FAIL: ", what, kind[0], " ", whats.keys())
					_fails += 1
	for b in _bodies.keys():
		var o = instance_from_id(b)
		if o: o.free()
	_bodies.clear()
	for n in notes: print("NOTE: ", n)
	print(name, ": ", counts if not counts.is_empty() else "nothing over any unit")

func _idle_watch(u: TftdUnitNode, what: String) -> void:
	var t := 0
	var hidden := 0
	while (_map.any_unit_moving() or _map.any_unit_dying()) and t < 3000:
		await process_frame
		if u.is_visible() and not u.is_visible_in_tree(): hidden += 1
		t += 1
	_check(t < 3000, "%s: the walk got stuck" % what)
	_check(hidden == 0, "%s: the unit was hidden with its level for %d frames" % [what, hidden])
	_check(_map.get_visible_level() == u.get_grid_pos().z, "%s: the view is on level %d, the unit on %d" % [what, _map.get_visible_level(), u.get_grid_pos().z])

# Walks that go up a level: from the seabed onto a tile one level up (a rock's top, the craft's wing), and between two
# tiles on the seabed by way of the level above.
func _walks(cfg: Array) -> void:
	var name := "%s %d %s" % cfg
	var u: TftdUnitNode = null
	for v in _map.get_units():
		if v.get_faction() == 0 and v.is_alive(): u = v
	if u == null:
		_check(false, name + ": an aquanaut")
		return
	_map.set_debug_free_tu(true)
	_map.set_debug_invincible(true)
	var ups := 0
	var throughs := 0
	for y in _map.get_map_rows():
		for x in _map.get_map_cols():
			var top := Vector3i(x, y, 1)
			if ups >= 3 and throughs >= 2: break
			if not _map.is_standable(top) or _map.unit_at(top) != null: continue
			for d in [Vector3i(1, 0, 0), Vector3i(-1, 0, 0), Vector3i(0, 1, 0), Vector3i(0, -1, 0)]:
				var a: Vector3i = Vector3i(x, y, 0) + d
				if a.x < 0 or a.y < 0 or a.x >= _map.get_map_cols() or a.y >= _map.get_map_rows(): continue
				if not _map.is_standable(a) or _map.unit_at(a) != null: continue
				_map.debug_place_unit(u, a)
				_map.select_unit_at(a)
				var pv: Dictionary = _map.preview_path(top)
				if not pv.valid or (pv.tiles as Array).size() > 2: continue
				if ups < 3:
					_map.set_visible_level(0)
					_map.order_move(top)
					await _idle_watch(u, "%s: up from %s to %s" % [name, a, top])
					ups += 1
				# On to the seabed beyond it, from the seabed on this side.
				var b: Vector3i = Vector3i(x, y, 0) - d
				if throughs < 2 and b.x >= 0 and b.y >= 0 and b.x < _map.get_map_cols() and b.y < _map.get_map_rows() and _map.is_standable(b) and _map.unit_at(b) == null:
					_map.debug_place_unit(u, a)
					_map.select_unit_at(a)
					var pv2: Dictionary = _map.preview_path(b)
					var via := false
					for s in (pv2.tiles if pv2.valid else []):
						if (s as Vector3i).z > 0: via = true
					if via:
						_map.set_visible_level(0)
						_map.order_move(b)
						await _idle_watch(u, "%s: over %s from %s to %s" % [name, top, a, b])
						throughs += 1
				break
	print(name, ": %d walks up a level, %d over the level above" % [ups, throughs])
	_check(ups > 0, name + ": a walk up a level was found")

func _initialize() -> void:
	var only := "" # -- --only=PORT: the maps of one terrain
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="): only = a.trim_prefix("--only=")
	for cfg in CONFIGS:
		if only != "" and cfg[0] != only: continue
		var main := await _load(cfg)
		await _sweep(cfg, main)
		if cfg[0] == "CORAL": await _walks(cfg)
		main.queue_free()
		for i in 3: await process_frame
	print("FAILS=", _fails)
	quit(1 if _fails > 0 else 0)
