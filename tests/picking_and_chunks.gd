extends SceneTree
# Compares pick_tile with ray-triangle hits on the real meshes (on the side of a wall, the tile before it counts), and that no chunk is stale after terrain was destroyed.
# Unseen terrain above the ground may be picked (it is drawn black in its shape, and the top of a ledge nobody has
# looked down on must be a place to climb to, as in OpenXcom); "leaks" counts how often that happens.
# godot --path project --script ../tests/picking_and_chunks.gd

func chunks(map) -> Array:
	var out := []
	for l in map.get_children():
		for c in l.get_children():
			if c is MeshInstance3D and str(c.name).begins_with("Chunk_"): out.append(c)
	return out

func first_hit(tris: Array, o: Vector3, d: Vector3) -> Dictionary:
	var best := {}; var bd := INF
	for t in tris:
		var h: Dictionary = t.intersect_ray(o, d)
		if not h.is_empty() and o.distance_to(h.position) < bd: bd = o.distance_to(h.position); best = h
	return best

func _initialize() -> void:
	seed(5)
	var fails := 0
	for mi in 13:
		var nm := "CORAL%02d" % mi
		var s: Node = load("res://scenes/main.tscn").instantiate()
		var map = s.get_node("TftdMapNode"); map.set("map_name", nm)
		root.add_child(s)
		for i in 4: await process_frame
		var cam: Camera3D = s.get_node("Camera3D")
		if cam.has_method("set_original_view"): cam.set_original_view(false) # turned four ways below: the free view
		var same := 0; var seen := 0; var edge := 0; var leaks := 0; var unseen := 0; var us := 0; var picks := 0
		var tris := []
		for c in chunks(map):
			if c.mesh.get_surface_count() > 0: tris.append(c.mesh.generate_triangle_mesh())
		for k in 4:
			cam.set("_yaw", 0.6 + k * PI / 2); cam.call("_update_camera_transform")
			for i in 350:
				var px := Vector2(randf(), randf()) * root.get_visible_rect().size # within the window (64 x 64 when headless)
				var o := cam.project_ray_origin(px); var d := cam.project_ray_normal(px)
				var h := first_hit(tris, o, d)
				if h.is_empty(): continue
				var p: Vector3 = h.position - h.normal * 0.02
				var want := Vector3i(floori(p.x / 2.0), floori(p.z / 2.0), floori(p.y / 2.4))
				# As in the game, the cursor is on the level on show: a ray that passes that level's floor before it
				# hits anything means the cell there.
				var view: int = map.get_visible_level()
				var floor_y := view * 2.4
				if view > 0 and p.y < floor_y and d.y < 0.0:
					var at := o + d * ((floor_y - o.y) / d.y)
					p = at + Vector3(0, 0.01, 0)
					want = Vector3i(floori(at.x / 2.0), floori(at.z / 2.0), view)
				var q0 := Time.get_ticks_usec()
				var got: Vector3i = map.pick_tile(o, d)
				us += Time.get_ticks_usec() - q0; picks += 1
				if map.get_tile_fog(want) > 0:
					seen += 1
					# The side of a wall or a door means the tile on the eye's side of it (tests/picking_sub.gd).
					var eye_side: Vector3 = h.position - d * 0.05
					var before_wall := Vector3i(floori(eye_side.x / 2.0), floori(eye_side.z / 2.0), want.z)
					if got == want or (absf(h.normal.y) < 0.5 and got == before_wall): same += 1
					elif fmod(p.x + 0.05, 2.0) < 0.1 or fmod(p.z + 0.05, 2.0) < 0.1 or fmod(p.y + 0.05, 2.4) < 0.1: edge += 1
					# a floor at the foot of a wall: the wall's voxels (two of the tile's sixteen) may stand wider than it is drawn
					elif got.z == want.z and absi(got.x - want.x) + absi(got.y - want.y) == 1 and \
							(fmod(p.x + 0.3, 2.0) < 0.6 if got.x != want.x else fmod(p.z + 0.3, 2.0) < 0.6): edge += 1
					else: print("  wrong: the mesh at %s (normal %s) is %s, picked %s" % [h.position, h.normal, want, got])
				else:
					unseen += 1
					if got.x >= 0 and got.z > 0 and map.get_tile_fog(got) == 0: leaks += 1
		var wrong := seen - same - edge
		# Destroy everything that can be destroyed on random tiles, then look for stale chunks.
		var changed := 0
		for i in 250:
			var t := Vector3i(randi() % map.get_map_cols(), randi() % map.get_map_rows(), randi() % map.get_level_count())
			if map.apply_terrain_damage(t, randi() % 4, 400): changed += 1
		var stale := 0
		for c in chunks(map):
			var before: Array = c.mesh.surface_get_arrays(0) if c.mesh.get_surface_count() > 0 else []
			var xy := str(c.name).split("_")
			map.rebuild_chunk(int(xy[1]), int(xy[2]), int(str(c.get_parent().name).split("_")[1]))
			var after: Array = c.mesh.surface_get_arrays(0) if c.mesh.get_surface_count() > 0 else []
			if before != after: stale += 1
		fails += int(wrong > 0) + int(stale > 0) + int(seen == 0)
		print(nm, " seen rays ", seen, " exact ", same, " on an edge ", edge, " WRONG ", wrong, " | unseen rays ", unseen, " leaks ", leaks, " | destroyed ", changed, " stale chunks ", stale, " | pick us ", us / maxi(picks, 1))
		s.queue_free(); await process_frame
	print("FAILS=", fails)
	quit()
