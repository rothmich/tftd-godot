extends SceneTree

## Integration check for explicit-stock and default-detailed Triton station GLBs.
## Pass those model directories after --.

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		_fail("usage: --script ../tests/triton_stations.gd -- <stock models dir> <detailed models dir>")
		quit(1)
		return
	var failures := 0
	var stock_dir := _directory(args[0])
	var detailed_dir := _directory(args[1])
	for number in [38, 39]:
		var filename := "TRITON_%02d.glb" % number
		var stock := _inspect_glb(stock_dir.path_join(filename), false)
		var detailed := _inspect_glb(detailed_dir.path_join(filename), true)
		if stock.is_empty() or detailed.is_empty():
			failures += 1
			continue
		if absf(stock.bounds_min.y - detailed.bounds_min.y) > 0.001 or absf(stock.bounds_max.y - detailed.bounds_max.y) > 0.001:
			_fail("floor contact or seat height differs from stock for %s" % filename)
			failures += 1
		if detailed.triangles <= stock.triangles:
			_fail("default station did not add geometry over explicit stock for %s" % filename)
			failures += 1
		# The new frame may be narrower, but must not extend past the original footprint.
		for axis in [Vector3.AXIS_X, Vector3.AXIS_Z]:
			if detailed.bounds_min[axis] < stock.bounds_min[axis] - 0.001 or detailed.bounds_max[axis] > stock.bounds_max[axis] + 0.001:
				_fail("frame extends past the stock footprint for %s" % filename)
				failures += 1
		print("%s stock=%s detailed=%s" % [filename, stock, detailed])
	if failures > 0:
		_fail("%d model(s) did not pass" % failures)
		quit(1)
		return
	print("TRITON_STATIONS=PASS")
	quit(0)

func _directory(path: String) -> String:
	return ProjectSettings.globalize_path(path if path.is_absolute_path() else "res://" + path)

func _inspect_glb(path: String, is_detailed: bool) -> Dictionary:
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	var error := document.append_from_file(path, state, 0)
	if error != OK:
		_fail("GLB parse failed (%s): %s" % [path, error_string(error)])
		return {}
	var root := document.generate_scene(state)
	if root == null:
		_fail("GLB scene generation failed: %s" % path)
		return {}
	get_root().add_child(root)
	var mesh_count := 0
	var triangle_count := 0
	var surface_count := 0
	var material_colors := {}
	var min_point := Vector3(INF, INF, INF)
	var max_point := Vector3(-INF, -INF, -INF)
	var pending: Array[Node] = [root]
	while not pending.is_empty():
		var node: Node = pending.pop_back()
		for child in node.get_children():
			pending.append(child)
		if node is not MeshInstance3D or node.mesh == null:
			continue
		mesh_count += 1
		var mesh: Mesh = node.mesh
		for surface in mesh.get_surface_count():
			surface_count += 1
			var arrays := mesh.surface_get_arrays(surface)
			if arrays[Mesh.ARRAY_INDEX] != null:
				triangle_count += arrays[Mesh.ARRAY_INDEX].size() / 3
			else:
				triangle_count += arrays[Mesh.ARRAY_VERTEX].size() / 3
			var material: Material = node.get_active_material(surface)
			if material is BaseMaterial3D:
				material_colors[material.albedo_color.to_html(false)] = true
		var aabb := mesh.get_aabb()
		for x in [aabb.position.x, aabb.end.x]:
			for y in [aabb.position.y, aabb.end.y]:
				for z in [aabb.position.z, aabb.end.z]:
					var point: Vector3 = node.global_transform * Vector3(x, y, z)
					min_point = min_point.min(point)
					max_point = max_point.max(point)
	root.queue_free()
	if mesh_count == 0 or surface_count == 0 or triangle_count == 0:
		_fail("empty mesh in %s" % path)
		return {}
	# The upstream mesh builder expects each terrain part within its 2 m tile
	# and 2.4 m level; allow 1 mm for glTF float conversion.
	if min_point.x < -0.001 or min_point.y < -0.001 or min_point.z < -0.001 or max_point.x > 2.001 or max_point.z > 2.001 or max_point.y > 2.401:
		_fail("mesh exceeds terrain tile/level: %s bounds %s .. %s" % [path, min_point, max_point])
		return {}
	if is_detailed and (surface_count < 7 or material_colors.size() < 6 or triangle_count > 50000):
		_fail("detailed station exceeded the mesh budget or lost materials: %s (%d surfaces, %d colors, %d triangles)" % [path, surface_count, material_colors.size(), triangle_count])
		return {}
	return {"meshes": mesh_count, "surfaces": surface_count, "colors": material_colors.size(), "triangles": triangle_count,
		"bounds_min": min_point, "bounds_max": max_point}

func _fail(message: String) -> void:
	push_error("TRITON_STATIONS=FAIL " + message)
