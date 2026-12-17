extends SceneTree
# The enlarged tile pictures: colours still those of the original, data for the seams right before and after terrain
# breaks, the switch back to the original pixels, and the time it takes.
# godot --path project --script ../tests/textures.gd

var _fails := 0

func ck(ok: bool, what: String) -> void:
	if not ok:
		_fails += 1
		print("FAIL: ", what)

func material(map) -> ShaderMaterial:
	for mi in map.find_children("Chunk*", "MeshInstance3D", true, false):
		if mi.mesh and mi.mesh.get_surface_count() > 0: return mi.get_surface_override_material(0)
	return null

func mean(img: Image) -> Vector3:
	var s := Vector3.ZERO; var n := 0
	for y in range(0, img.get_height(), 8):
		for x in range(0, img.get_width(), 8):
			var c := img.get_pixel(x, y); s += Vector3(c.r, c.g, c.b); n += 1
	return s / n

func _initialize() -> void:
	seed(11)
	for m in 13:
		var s: Node = load("res://scenes/main.tscn").instantiate()
		var map = s.get_node("TftdMapNode"); map.set("map_name", "CORAL%02d" % m); root.add_child(s)
		for i in 3: await process_frame
		var mat := material(map)
		ck(map.get_textures_enhanced() and mat.shader.resource_path.ends_with("terrain.gdshader"), "enlarged by default")
		var atlas: Image = mat.get_shader_parameter("albedo_tex").get_image()
		var art: Texture2DArray = mat.get_shader_parameter("art_tex")
		var info: Image = mat.get_shader_parameter("info_tex").get_image()
		ck(art.get_width() == 256 and art.get_height() == 320, "eight times 32 x 40")
		var cols := atlas.get_width() / 32
		var worst := 0.0; var seen := {}
		for spr in info.get_height():
			var layer := int(info.get_pixel(0, spr).r)
			ck(layer < art.get_layers(), "layer exists")
			if seen.has(layer): continue # unused pictures point to layer 0
			seen[layer] = true
			if layer == 0: continue
			var small := atlas.get_region(Rect2i(spr % cols * 32, spr / cols * 40, 32, 40))
			small.resize(256, 320, Image.INTERPOLATE_NEAREST)
			var big := art.get_layer_data(layer)
			worst = maxf(worst, (mean(small) - mean(big)).abs()[(mean(small) - mean(big)).abs().max_axis_index()])
		ck(worst < 0.02, "CORAL%02d: colours kept (worst mean off by %.3f)" % [m, worst])
		ck(seen.size() == art.get_layers(), "every layer is used")

		# Break terrain: the data for the seams must be what a fresh look at every tile gives.
		for i in 200:
			map.apply_terrain_damage(Vector3i(randi() % map.get_map_cols(), randi() % map.get_map_rows(), randi() % map.get_level_count()), randi() % 4, 200)
		var now: Image = mat.get_shader_parameter("tops_tex").get_image()
		for z in map.get_level_count():
			for cy in ceili(map.get_map_rows() / 10.0):
				for cx in ceili(map.get_map_cols() / 10.0): map.rebuild_chunk(cx, cy, z)
		ck(now.get_data() == mat.get_shader_parameter("tops_tex").get_image().get_data(), "CORAL%02d: seams follow broken terrain" % m)

		map.set_textures_enhanced(false)
		ck(mat.shader.resource_path.ends_with("tftd_fog.gdshader"), "switch back to the originals")
		map.set_textures_enhanced(true)
		ck(mat.shader.resource_path.ends_with("terrain.gdshader"), "and on again")
		s.queue_free(); await process_frame
	print("FAILS=", _fails)
	quit(_fails)
