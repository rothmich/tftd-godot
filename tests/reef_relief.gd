extends SceneTree
## Compare the --stock-relief compatibility output with the refined default. No battle or game data required.
## godot --headless --path project --script ../tests/reef_relief.gd -- ../cache/refined-default ../cache/legacy-stock

func _initialize() -> void:
	run.call_deferred()

func inspect(path: String) -> Dictionary:
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	# Compare the exported positions before Godot quantizes them for drawing.
	const FORCE_DISABLE_MESH_COMPRESSION := 64
	if document.append_from_file(path, state, FORCE_DISABLE_MESH_COMPRESSION) != OK: return {}
	var scene := document.generate_scene(state)
	if not scene: return {}
	root.add_child(scene)
	var meshes := scene.find_children("*", "MeshInstance3D", true, false)
	if scene is MeshInstance3D: meshes.append(scene)
	var points := {}
	var heights := PackedFloat32Array()
	var triangles := 0
	if meshes.size() == 1:
		var instance := meshes[0] as MeshInstance3D
		for surface in instance.mesh.get_surface_count():
			var arrays := instance.mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var indices = arrays[Mesh.ARRAY_INDEX]
			triangles += (indices.size() if indices != null else vertices.size()) / 3
			for vertex in vertices:
				var p := instance.global_transform * vertex
				if not points.has(p):
					points[p] = true
					heights.append(p.y)
	scene.free()
	if triangles == 0: return {}
	heights.sort()
	return {"points": points, "heights": heights, "triangles": triangles}

func compare(stock: String, relief: String, name: String) -> bool:
	var before := inspect(stock)
	var after := inspect(relief)
	if before.is_empty() or after.is_empty(): return false
	if before.triangles != after.triangles or before.heights != after.heights: return false
	# All floor and cap positions, tile boundaries and shared boulder joins
	# must coincide with the original, including points split at UV seams.
	var coral := name.begins_with("CORAL")
	var top: float = before.heights[-1]
	var cap := {}
	var changed := false
	for p: Vector3 in before.points:
		# The walkable cap uses a 24 by 24 quad grid over a two-metre tile.
		# Its lowest vertices can sit below the highest point on the wall.
		if coral and p.y > top - 0.12:
			var grid := Vector2(p.x, p.z) * 12.0
			if grid.distance_to(grid.round()) < 0.0001:
				if not after.points.has(p): return false
				cap[Vector2i(grid.round())] = true
		if after.points.has(p): continue
		if p.x < 0.001 or p.z < 0.001 or p.x > 1.999 or p.z > 1.999: return false
		if coral and p.y <= -0.419: return false
		changed = true
	return changed and (not coral or cap.size() == 25 * 25)

func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		push_error("Pass the stock and relief GLB directories after --")
		quit(1)
		return
	var failures := 0
	var checked := 0
	var banks := {"CORAL": 25, "ROCKS": 15, "WEEDS": 10, "SAND": 20}
	for bank in banks:
		for index in banks[bank]:
			var name := "%s_%02d.glb" % [bank, index]
			var stock := args[0].path_join(name)
			var relief := args[1].path_join(name)
			var ok := FileAccess.file_exists(stock) and FileAccess.file_exists(relief)
			if ok and (bank == "CORAL" or (bank == "ROCKS" and index < 11)):
				ok = compare(stock, relief, name)
			elif ok:
				ok = FileAccess.get_sha256(stock) == FileAccess.get_sha256(relief)
			if not ok:
				push_error("Unexpected geometry, missing file or unintended change in " + name)
				failures += 1
			checked += 1
	print("REEF RELIEF ", checked, " GLBs, FAILS=", failures)
	quit(int(failures > 0))
