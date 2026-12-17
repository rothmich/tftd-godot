extends SceneTree
# Every unit type side by side, from the front and the back, in neutral light.
# godot --path project --script ../tests/unit_gallery.gd -- <screenshot-prefix> [type ...]
func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	var types: Array = a.slice(1)
	if types.is_empty(): types = ["TDXCOM_0", "TDXCOM_1", "TDXCOM_2", "AQUA", "GILLMAN", "LOBSTER", "TASOTHS", "CALCIN", "DEEPONE",
		"ZOMBIE", "CIVIL_1", "CIVIL_1T", "CIVIL_2", "CIVIL_2F"]
	var s: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(s)
	for i in 3: await process_frame
	var map = s.get_node("TftdMapNode")
	var sv := SubViewport.new(); sv.own_world_3d = true; sv.size = Vector2i(330 * types.size(), 520) if types.size() > 3 else Vector2i(700 * types.size(), 900)
	sv.msaa_3d = Viewport.MSAA_4X; sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS; root.add_child(sv)
	var cam := Camera3D.new(); cam.projection = Camera3D.PROJECTION_ORTHOGONAL; cam.size = 3.3; sv.add_child(cam); cam.current = true
	var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(0.16, 0.18, 0.20)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color.WHITE; e.ambient_light_energy = 0.5
	cam.environment = e
	var sun := DirectionalLight3D.new(); sun.light_energy = 1.5; sun.shadow_enabled = true; cam.add_child(sun); sun.rotation = Vector3(-0.7, 0.7, 0)
	var step := cam.size * sv.size.x / sv.size.y / types.size()
	for i in types.size():
		var t0 := Time.get_ticks_msec()
		var u = map.create_unit(types[i], Vector3i.ZERO, 4)
		if u == null: print("FAIL no unit ", types[i]); continue
		sv.add_child(u); u.position.x = (i - (types.size() - 1) * 0.5) * step
		var tris := 0
		for c in u.find_children("*", "MeshInstance3D", true, false):
			if c.mesh and c.mesh.get_surface_count() > 0 and not String(c.name).ends_with("Far"): tris += c.mesh.surface_get_array_index_len(0) / 3
		print(types[i], " ", u.name, " triangles ", tris, " ms ", Time.get_ticks_msec() - t0)
	for v in [["front", 0.45], ["back", PI + 0.45]]:
		for u in sv.get_children(): if u is Node3D and u != cam: u.get_child(0).rotation.y = PI + v[1]; u.set_process(false)
		cam.look_at_from_position(Vector3(0, 2.6, 10), Vector3(0, 1.35, 0))
		for i in 5: await process_frame
		sv.get_texture().get_image().save_png("%s_%s.png" % [a[0], v[0]])
	quit()
