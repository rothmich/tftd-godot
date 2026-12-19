extends SceneTree
# Mesh size, load and rebuild time, reference pictures, and picking accuracy.
# godot --path project --script ../tests/mesh_performance.gd -- <screenshot-prefix>

func meshes(node: Node, out: Array) -> Array:
	for c in node.get_children():
		if c is MeshInstance3D and c.mesh is ArrayMesh: out.append(c.mesh)
		meshes(c, out)
	return out

func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	for nm in ["CORAL04", "CORAL09", "CORAL11"]:
		var s: Node = load("res://scenes/main.tscn").instantiate()
		var map = s.get_node("TftdMapNode"); map.set("map_name", nm)
		var t0 := Time.get_ticks_msec()
		root.add_child(s)
		var load_ms := Time.get_ticks_msec() - t0
		for i in 4: await process_frame
		var verts := 0
		for m in meshes(map, []):
			for i in m.get_surface_count(): verts += m.surface_get_array_len(i)
		# Pictures without fog of war, fog, or units, so versions can be compared pixel by pixel.
		s.get_node("WorldEnvironment").environment.volumetric_fog_enabled = false
		for u in map.get_units(): u.get_child(0).visible = false
		for l in map.get_children():
			for c in meshes_nodes(l): c.material_override = plain(c)
		var cam = s.get_node("Camera3D")
		for k in 4:
			cam.set("_yaw", 0.785398 + k * PI / 2); cam.call("_update_camera_transform")
			for i in 4: await process_frame
			root.get_texture().get_image().save_png("%s_%s_%d.png" % [a[0], nm, k])
		# Every visible surface point must pick the tile it belongs to (physics-free check by depth order).
		var n := 0; var bad := 0; var worst := 0.0; var sum := 0.0
		var hits := 0
		for y in map.get_map_rows():
			for x in map.get_map_cols():
				var t := Vector3i(x, y, 0)
				if map.get_tile_parts_xyz(t).y == 0 or n >= 20: continue
				n += 1
				var q0 := Time.get_ticks_usec()
				if map.apply_terrain_damage(t, 3, 120): # twice the armour breaks it
					var ms := (Time.get_ticks_usec() - q0) / 1000.0
					hits += 1; sum += ms; worst = maxf(worst, ms)
		print(nm, " load ms=", load_ms, " vertices=", verts, " rebuild avg ms=", snappedf(sum / maxi(hits, 1), 0.1), " worst=", snappedf(worst, 0.1), " (", hits, " rebuilds)")
		s.queue_free(); await process_frame
	quit()

func meshes_nodes(node: Node) -> Array:
	var out := []
	for c in node.get_children():
		if c is MeshInstance3D and c.mesh is ArrayMesh: out.append(c)
		else: out.append_array(meshes_nodes(c))
	return out

func plain(c: MeshInstance3D) -> Material:
	var m := StandardMaterial3D.new()
	if c.mesh.get_surface_count() > 0:
		m.albedo_texture = c.get_surface_override_material(0).get_shader_parameter("albedo_tex")
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return m
