extends SceneTree
# Renders the carved unit models from the original game's viewing angle, facing all 8 directions.
# godot --path project --script ../tests/unit_models.gd -- <screenshot-prefix>
func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	var t0 := Time.get_ticks_msec()
	var s: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(s)
	for i in 3: await process_frame
	print("first load ms ", Time.get_ticks_msec() - t0)
	var map = s.get_node("TftdMapNode")
	var sv := SubViewport.new(); sv.size = Vector2i(320, 400); sv.transparent_bg = true; sv.own_world_3d = true
	sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS; root.add_child(sv)
	var cam := Camera3D.new(); cam.projection = Camera3D.PROJECTION_ORTHOGONAL; cam.size = 40.0 / 11.3137
	sv.add_child(cam); cam.current = true
	var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(0, 0, 0, 0)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color.WHITE; e.ambient_light_energy = 1.0
	cam.environment = e
	var dir := Vector3(cos(deg_to_rad(30)) * sqrt(0.5), 0.5, cos(deg_to_rad(30)) * sqrt(0.5))
	for pair in [["Aquanaut", 0], ["Aquatoid", 4]]:
		var u = map.get_units()[pair[1]]
		var body: Node3D = u.get_child(0).duplicate()
		sv.add_child(body)
		var faces := 0
		for c in body.find_children("*", "MeshInstance3D", true, false):
			if c.mesh == null or c.name.ends_with("Far"): continue # a skinned body has empty parts
			if c.mesh.get_surface_count(): faces += c.mesh.surface_get_array_index_len(0) / 3
			print("  ", c.name, " pivot ", c.position.snapped(Vector3.ONE * 0.01), " box ", c.mesh.get_aabb().size.snapped(Vector3.ONE * 0.01))
		print(pair[0], " triangles ", faces)
		var target := Vector3(0, 1.2, 0)
		cam.look_at_from_position(target + dir * 20.0, target)
		for d in 8:
			body.rotation = Vector3(0, -d * PI / 4, 0)
			for i in 3: await process_frame
			sv.get_texture().get_image().save_png("%s_%s_%d.png" % [a[0], pair[0], d])
		body.queue_free()
	quit()
