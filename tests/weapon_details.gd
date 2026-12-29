extends SceneTree
## Checks stock and detailed inventory weapon GLBs with the Godot glTF importer.

const WEAPONS := [0, 5, 6, 7]

func inspect(path: String) -> Dictionary:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(path, state) != OK:
		return {}
	var root := doc.generate_scene(state)
	if root == null:
		return {}
	var bounds := AABB()
	var first := true
	var triangles := 0
	var parts := 0
	for child in root.find_children("*", "MeshInstance3D", true, false):
		var instance := child as MeshInstance3D
		if instance.mesh == null:
			continue
		parts += 1
		var local := instance.transform * instance.mesh.get_aabb()
		bounds = local if first else bounds.merge(local)
		first = false
		for surface in instance.mesh.get_surface_count():
			var indices: int = instance.mesh.surface_get_array_index_len(surface)
			var vertices: int = instance.mesh.surface_get_array_len(surface)
			triangles += (indices if indices > 0 else vertices) / 3
	root.free()
	return {"bounds": bounds, "triangles": triangles, "parts": parts}

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		printerr("Pass -- <stock model directory> <detail model directory>")
		quit(2)
		return
	var failures := 0
	for item in WEAPONS:
		var filename := "item_%02d.glb" % item
		var stock := inspect(args[0].path_join(filename))
		var detail := inspect(args[1].path_join(filename))
		if stock.is_empty() or detail.is_empty():
			printerr("FAIL: import ", filename)
			failures += 1
			continue
		var a: AABB = stock.bounds
		var b: AABB = detail.bounds
		var tolerance := 0.00002
		var same_bounds := a.position.distance_to(b.position) < tolerance and a.end.distance_to(b.end) < tolerance
		var extra := int(detail.triangles) - int(stock.triangles)
		if not same_bounds or extra < 36:
			printerr("FAIL: %s bounds %s -> %s, %s -> %s; triangles %d -> %d" %
				[filename, a.position, b.position, a.end, b.end, stock.triangles, detail.triangles])
			failures += 1
		else:
			print("PASS ", filename, " ", stock.triangles, " -> ", detail.triangles, " triangles; bounds retained")
	print("Weapon detail checks FAILS=", failures)
	quit(0 if failures == 0 else 1)
