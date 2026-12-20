extends SceneTree
# The aiming cursor in an alien sub: pointing at the face of a closed door puts it on the tile before the door, the one on the
# eye's side, never on the unseen tile behind it; in the game's view and in the free view turned the other way. (A plain
# wall keeps the game's floor plane in the game's view: the floor right behind it is hidden whole and reached only so.)
# A move ordered to the tile behind a closed door still walks there through the door, as in the game.
# Doors drawn by their model (the hull's entrance, UEXT2 07 + 01, stands well before its voxels and over the level) are
# checked where they are drawn, against the drawn meshes, on four subs, and again once shut at a turn's end.
# godot --headless --path project --script ../tests/picking_sub.gd

var _fails := 0

func _check(cond: bool, msg: String) -> void:
	if not cond:
		print("FAIL: ", msg)
		_fails += 1

func _is_door(map: TftdMapNode, part: int) -> bool:
	return part > 0 and bool(map.get_part_info(part).get("door", false))

# Doors in the walls of the sub: [tile, the tile beyond the wall (west or north of it)].
func _sub_doors(map: TftdMapNode) -> Array:
	var out := []
	for z in map.get_level_count(): for y in range(1, map.get_map_rows()): for x in range(1, map.get_map_cols()):
		var t := Vector3i(x, y, z)
		if map.is_craft_tile(t): continue
		var walls: int = map.get_tile_parts_xyz(t).z
		if _is_door(map, walls >> 16): out.append([t, t - Vector3i(1, 0, 0)])
		if _is_door(map, walls & 0xffff): out.append([t, t - Vector3i(0, 1, 0)])
	return out

# The middle of the door's face on one side, a little above the floor.
func _face(map: TftdMapNode, door: Array, toward: Vector3i) -> Vector3:
	var edge := (map.tile_to_world(door[0]) + map.tile_to_world(door[1])) * 0.5
	var off := map.tile_to_world(toward) - edge
	return edge + off.normalized() * 0.06 + Vector3(0.0, 1.0, 0.0)

# A door of the sub's hull (UEXT2, UEXT3): the entrance.
func _is_hull_door(map: TftdMapNode, door: Array) -> bool:
	var west: bool = door[1].x < door[0].x
	var walls: int = map.get_tile_parts_xyz(door[0]).z
	return str(map.get_door_rig(walls >> 16 if west else walls & 0xffff, 1 if west else 2).get("name", "")).begins_with("UEXT")

# What is drawn, for truth: every model and chunk mesh of the map near a point, as a body of its own.
var _bodies: Array = []

func _clear_bodies() -> void:
	for b in _bodies: b.free()
	_bodies.clear()

func _add_bodies(n: Node, box: AABB) -> void:
	for c in n.get_children():
		if c is MeshInstance3D and c.is_visible_in_tree() and c.mesh:
			var ab: AABB = c.global_transform * c.get_aabb()
			if ab.size.length() < 60.0 and ab.intersects(box):
				var f: PackedVector3Array = c.mesh.get_faces()
				if f.size() > 0:
					var xf: Transform3D = c.global_transform
					for i in f.size(): f[i] = xf * f[i]
					var sh := ConcavePolygonShape3D.new()
					sh.backface_collision = true
					sh.set_faces(f)
					var cs := CollisionShape3D.new()
					cs.shape = sh
					var body := StaticBody3D.new()
					body.add_child(cs)
					body.set_meta("drawn", c)
					root.add_child(body)
					_bodies.append(body)
		_add_bodies(c, box)

# The model drawn for a wall of a tile (slot 1 west, 2 north), or null when it is drawn from its picture.
func _wall_model(map: Node, t: Vector3i, slot: int) -> MeshInstance3D:
	for c in map.find_children("*", "MeshInstance3D", true, false):
		if c.has_meta("tile") and c.get_meta("tile") == t and int(c.get_meta("slot", -1)) == slot and c.is_visible_in_tree():
			return c
	return null

# The game's view over the drawn face of a closed door modelled in Blender: every point of the screen where the eye meets
# the door's model first must put the cursor on the door's own tile (the eye's side), never on the tile behind it.
# [points on the door, on the tile before it, behind it]
func _sweep_drawn_door(map: TftdMapNode, cam: Camera3D, t: Vector3i, beyond: Vector3i, label: String) -> Vector3i:
	var slot := 1 if beyond.x < t.x else 2
	cam.set_original_view(true)
	map.set_visible_level(t.z)
	cam.focus(map.tile_to_world(t))
	for i in 3: await process_frame
	var model := _wall_model(map, t, slot)
	if model == null: return Vector3i.ZERO
	var box: AABB = model.global_transform * model.get_aabb()
	_clear_bodies()
	_add_bodies(map, box.grow(2.5))
	for i in 2: await physics_frame
	var lo := Vector2(1e9, 1e9); var hi := Vector2(-1e9, -1e9)
	for k in 8:
		var sp := cam.unproject_position(box.get_endpoint(k))
		lo = Vector2(minf(lo.x, sp.x), minf(lo.y, sp.y)); hi = Vector2(maxf(hi.x, sp.x), maxf(hi.y, sp.y))
	var space := cam.get_world_3d().direct_space_state
	var on := 0; var front := 0; var behind := 0
	for iy in 24: for ix in 24:
		var sp := lo + (hi - lo) * Vector2((ix + 0.5) / 24.0, (iy + 0.5) / 24.0)
		var o := cam.project_ray_origin(sp)
		var q := PhysicsRayQueryParameters3D.create(o, o + cam.project_ray_normal(sp) * 200.0)
		q.hit_back_faces = true
		var hit := space.intersect_ray(q)
		if hit.is_empty() or hit.collider.get_meta("drawn") != model: continue
		on += 1
		var got: Vector3i = cam.tile_at(sp)
		front += int(got == t)
		behind += int(got == beyond)
		if got == beyond or (got != t and on - front <= 2): print("  %s: the drawn door at %s picks %s at %s (hit %s)" % [label, t, got, sp, hit.position])
	_clear_bodies()
	return Vector3i(on, front, behind)

func _initialize() -> void:
	var main: Node = (load("res://scenes/battle.tscn") as PackedScene).instantiate()
	var map := main.get_node("TftdMapNode") as TftdMapNode
	map.battle_seed = 2
	map.craft = "triton"
	root.add_child(main)
	await process_frame
	var cam: Camera3D = main.get_node("Camera3D")
	var walked := 0
	var shut_again := 0 # doors swept again once shut at a turn's end (the alien turn may keep one open: not every seed)
	for s in [2, 3, 4, 6]: # UFO04, UFO01, UFO03 (the night battle the player had: its entrance UEXT2 07 and 01), UFO02
		map.battle_seed = s
		main._start_battle("")
		map.reveal_map()
		for i in 6: await process_frame
		for u in map.get_units(): if is_instance_valid(u): u.visible = false # the units are not what is pointed at here
		var doors := _sub_doors(map)
		var lo_hi := [Vector3i(999, 999, 0), Vector3i(0, 0, 0)] # around the sub's doors
		for door in doors:
			lo_hi[0] = Vector3i(mini(lo_hi[0].x, door[0].x - 3), mini(lo_hi[0].y, door[0].y - 3), 0)
			lo_hi[1] = Vector3i(maxi(lo_hi[1].x, door[0].x + 3), maxi(lo_hi[1].y, door[0].y + 3), 0)
		lo_hi[0] = Vector3i(maxi(lo_hi[0].x, 0), maxi(lo_hi[0].y, 0), 0)
		lo_hi[1] = Vector3i(mini(lo_hi[1].x, map.get_map_cols() - 1), mini(lo_hi[1].y, map.get_map_rows() - 1), 0)
		_check(doors.size() >= 2, "seed %d: the sub has doors (%d)" % [s, doors.size()])
		cam.set_cursor_mode(true)
		var front_ok := 0; var behind := 0; var tried := 0; var hidden := 0
		for door in doors:
			var t: Vector3i = door[0]
			var beyond: Vector3i = door[1]
			# The game's view looks from the south-east: the door's own tile is on the eye's side.
			# Points over the whole face; those hidden by something in front (the first thing the ray meets is not on the
			# door's own tile) are not pointings at the door.
			cam.set_original_view(true)
			map.set_visible_level(t.z)
			cam.focus(map.tile_to_world(t))
			var px: Vector2
			var got: Vector3i
			for along in [-0.6, 0.0, 0.6]:
				for up in [-0.6, 0.0, 0.6]:
					var at := _face(map, door, t) + Vector3(0.0, up, 0.0) + (Vector3(0.0, 0.0, along) if beyond.x < t.x else Vector3(along, 0.0, 0.0))
					px = cam.unproject_position(at)
					if map.pick_tile(cam.project_ray_origin(px), cam.project_ray_normal(px)) != t:
						hidden += 1
						continue
					got = cam.tile_at(px)
					tried += 1
					front_ok += int(got == t)
					behind += int(got == beyond)
					if got == beyond: print("  seed %d, game's view: the face of the door at %s picks %s behind it" % [s, t, got])
			# The free view turned to look from the north-west: then the tile beyond the wall is on the eye's side.
			cam.set_original_view(false)
			cam.set("_yaw", PI / 4.0 + PI)
			cam.set("_distance", 14.0)
			cam.focus(map.tile_to_world(t))
			px = cam.unproject_position(_face(map, door, beyond))
			got = cam.tile_at(px)
			tried += 1
			front_ok += int(got == beyond)
			behind += int(got == t)
			if got == t: print("  seed %d, free view: the face of the door at %s picks %s behind it" % [s, t, got])
		print("seed %d: %d doors, %d of %d pointings on the tile before the door, %d behind it (%d points hidden by something in front)" % [s, doors.size(), front_ok, tried, behind, hidden])
		_check(behind == 0, "seed %d: the cursor went behind a door %d times" % [s, behind])
		_check(tried >= doors.size() * 4 and front_ok * 10 >= tried * 9, "seed %d: only %d of %d pointings at a door on the tile before it" % [s, front_ok, tried])
		cam.set_original_view(true)

		# The doors as drawn: a hull door's model (the entrance) stands well before its voxels and reaches over the level.
		var drawn := Vector3i.ZERO; var modelled := 0
		for door in doors:
			var r: Vector3i = await _sweep_drawn_door(map, cam, door[0], door[1], "seed %d" % s)
			drawn += r
			modelled += int(r.x > 0)
		print("seed %d: %d doors drawn by their model, %d points on them: %d on the tile before, %d behind" % [s, modelled, drawn.x, drawn.y, drawn.z])
		_check(modelled >= 2 and drawn.x >= modelled * 50, "seed %d: the drawn doors were pointed at (%d doors, %d points)" % [s, modelled, drawn.x])
		_check(drawn.z == 0 and drawn.y * 100 >= drawn.x * 98, "seed %d: pointing at a drawn door: %d of %d on the tile before it, %d behind" % [s, drawn.y, drawn.x, drawn.z])

		cam.set_cursor_mode(false)
		for door in doors:
			var t: Vector3i = door[0]
			var b: Vector3i = door[1]
			var axis := t - b
			var along := Vector3i(axis.y, axis.x, 0)
			if not ([t + along, b + along] in doors or [t - along, b - along] in doors): continue
			for fixed in [true, false]:
				cam.set_original_view(fixed)
				if not fixed:
					cam.set("_yaw", PI / 4.0 + PI)
					cam.set("_distance", 14.0)
				map.set_visible_level(t.z)
				cam.focus(map.tile_to_world(t))
				var far := b if fixed else t
				if not map.is_standable(far): continue
				for offset in [-0.22, 0.0, 0.22]:
					var screen := cam.unproject_position(map.unit_world_pos(far) + Vector3(along) * offset)
					_check(cam.tile_at(screen) == far, "seed %d: behind double door %s fixed=%s got %s" % [s, far, fixed, cam.tile_at(screen)])
		cam.set_original_view(true)
		# The floor right behind a plain wall that faces the eye is hidden whole by it: pointing at the wall, where that
		# floor lies, is the only way to reach the tile in the game's view, so a wall must not catch the cursor.
		var reached := 0; var hidden_tiles := 0
		for y in range(lo_hi[0].y, lo_hi[1].y): for x in range(lo_hi[0].x, lo_hi[1].x):
			var t := Vector3i(x, y, 0)
			var east: int = map.get_tile_parts_xyz(t + Vector3i(1, 0, 0)).z >> 16
			if east <= 0 or _is_door(map, east) or not map.is_standable(t) or map.is_craft_tile(t): continue
			if int(map.get_part_info(east).get("voxels", 0)) == 0 or map.get_tile_parts_xyz(t).y > 0: continue # drawn, and nothing on the floor
			map.set_visible_level(0)
			cam.focus(map.tile_to_world(t))
			# Off the tile's middle toward the wall's own row: a ray through the middle runs exactly through the corners.
			var px := cam.unproject_position(map.unit_world_pos(t) + Vector3(0.5, 0.0, -0.5))
			hidden_tiles += 1
			reached += int(cam.tile_at(px) == t)
		print("seed %d: %d of %d tiles behind a plain wall reached by pointing where their floor is" % [s, reached, hidden_tiles])
		_check(hidden_tiles >= 3 and reached * 10 >= hidden_tiles * 9, "seed %d: tiles behind a wall out of the cursor's reach (%d of %d)" % [s, reached, hidden_tiles])

		# As in the game: a click on the tile behind a closed door walks there, opening the door on the way. The hull's
		# doors (the entrance) first; once shut again at the turn's end, the door still holds the cursor.
		doors.sort_custom(func(a, b): return _is_hull_door(map, a) and not _is_hull_door(map, b))
		for door in doors:
			var t: Vector3i = door[0]
			var beyond: Vector3i = door[1]
			if map.is_craft_tile(beyond) or map.is_craft_tile(t): continue # the Triton's door: the sub's are meant here
			if not (map.is_standable(t) and map.is_standable(beyond)) or map.unit_at(t) or map.unit_at(beyond): continue
			var soldier: TftdUnitNode = null
			for u in map.get_units():
				if u.get_faction() == 0 and u.is_alive(): soldier = u
			if soldier == null: break
			map.set_debug_free_tu(true)
			map.debug_place_unit(soldier, t)
			map.select_unit_at(t)
			var closed: int = map.get_tile_parts_xyz(t).z
			var way: Dictionary = map.preview_path(beyond)
			_check(bool(way.valid) and (way.tiles as Array).size() == 2, "seed %d: a closed door is a way, one step (%s)" % [s, way])
			_check(map.order_move(beyond), "seed %d: the move behind the door at %s is ordered" % [s, t])
			_check(map.get_tile_parts_xyz(t).z != closed, "seed %d: the door opens" % s)
			map.set_visible_level(t.z)
			cam.focus(map.tile_to_world(t))
			var open_pick: Vector3i = cam.tile_at(cam.unproject_position(map.unit_world_pos(beyond)))
			_check(open_pick == beyond, "seed %d: through open door expected %s got %s" % [s, beyond, open_pick])
			var frames := 0
			while (map.any_unit_moving() or map.any_unit_dying()) and frames < 1500:
				await process_frame
				frames += 1
			_check(not soldier.is_alive() or soldier.get_grid_pos() == beyond, "seed %d: walked through to %s, is at %s" % [s, beyond, soldier.get_grid_pos()])
			walked += int(soldier.get_grid_pos() == beyond)
			map.set_debug_free_tu(false)
			# Out of the doorway, the turn ends: the sliding door shuts (and slides shut), and holds the cursor as before.
			var away := soldier.get_grid_pos()
			for y in map.get_map_rows(): for x in map.get_map_cols():
				var a := Vector3i(x, y, t.z)
				if map.is_standable(a) and not map.unit_at(a) and absi(a.x - t.x) + absi(a.y - t.y) > 4: away = a
			map.debug_place_unit(soldier, away)
			if map.get_tile_parts_xyz(t).z != closed:
				map.end_turn()
				await create_timer(1.0).timeout
				if map.get_tile_parts_xyz(t).z == closed:
					for u in map.get_units(): if is_instance_valid(u): u.visible = false
					cam.set_cursor_mode(true)
					var r: Vector3i = await _sweep_drawn_door(map, cam, t, beyond, "seed %d, shut again" % s)
					print("seed %d: the door at %s opened and shut again: %d points on it, %d on the tile before, %d behind" % [s, t, r.x, r.y, r.z])
					_check(r.z == 0 and r.y * 100 >= r.x * 98, "seed %d: the door at %s, shut again: %d of %d on the tile before it, %d behind" % [s, t, r.y, r.x, r.z])
					cam.set_cursor_mode(false)
					shut_again += int(r.x > 0)
				else:
					print("seed %d: the door at %s stayed open at the turn's end" % [s, t])
			break
	_check(walked >= 1, "somebody walked through a sub's door")
	_check(shut_again >= 1, "a door was pointed at again once shut (%d)" % shut_again)
	print("walked through a sub's door: ", walked)
	print("FAILS=", _fails)
	quit()
