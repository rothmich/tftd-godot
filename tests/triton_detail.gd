extends SceneTree

const EPS := 0.001
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		_fail("usage: --script tests/triton_detail.gd -- EXPLICIT_STOCK_DIR DEFAULT_DETAIL_DIR")
		quit(1)
		return
	for key in ["TRITON_02", "TRITON_15"]:
		var before := _inspect(args[0].path_join(key + ".glb"))
		var after := _inspect(args[1].path_join(key + ".glb"))
		if before.is_empty() or after.is_empty():
			continue
		_check(after.meshes == before.meshes + 1, key + " batches all fittings in one mesh")
		_check(after.triangles > before.triangles, key + " adds renderable triangles")
		_check(absf(after.min_x - before.min_x) <= EPS and absf(after.max_x - before.max_x) <= EPS,
			key + " preserves X footprint")
		_check(absf(after.min_z - before.min_z) <= EPS and absf(after.max_z - before.max_z) <= EPS,
			key + " preserves Z footprint")
		_check(absf(after.min_y - before.min_y) <= EPS, key + " preserves lower collision datum")
		var rise: float = after.max_y - before.max_y
		_check(rise >= 0.012 and rise <= 0.040, key + " added detail stays below 40 mm (rise=" + str(rise) + ")")
		print(key, " boundsY ", before.min_y, "..", before.max_y, " -> ", after.min_y, "..", after.max_y,
			" triangles ", before.triangles, " -> ", after.triangles, " detail rise ", rise)
	if failures == 0:
		print("PASS Triton detail regression")
	quit(1 if failures else 0)

func _inspect(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		_fail("missing GLB: " + path)
		return {}
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	var error := document.append_from_file(path, state)
	if error != OK:
		_fail("cannot parse " + path + " error=" + str(error))
		return {}
	var root := document.generate_scene(state)
	if root == null:
		_fail("cannot instantiate " + path)
		return {}
	var stats := {"meshes": 0, "triangles": 0, "min_x": INF, "max_x": -INF, "min_y": INF, "max_y": -INF,
		"min_z": INF, "max_z": -INF}
	_scan(root, Transform3D.IDENTITY, stats)
	root.free()
	_check(stats.triangles > 0, "has triangles: " + path)
	return stats

func _scan(node: Node, parent: Transform3D, stats: Dictionary) -> void:
	var transform := parent
	if node is Node3D:
		transform = parent * (node as Node3D).transform
	if node is MeshInstance3D:
		var mesh := (node as MeshInstance3D).mesh
		if mesh != null:
			stats.meshes += 1
			for surface in range(mesh.get_surface_count()):
				var arrays := mesh.surface_get_arrays(surface)
				var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
				var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
				stats.triangles += (indices.size() if not indices.is_empty() else vertices.size()) / 3
				for vertex in vertices:
					var point := transform * vertex
					stats.min_x = minf(stats.min_x, point.x)
					stats.max_x = maxf(stats.max_x, point.x)
					stats.min_y = minf(stats.min_y, point.y)
					stats.max_y = maxf(stats.max_y, point.y)
					stats.min_z = minf(stats.min_z, point.z)
					stats.max_z = maxf(stats.max_z, point.z)
	for child in node.get_children():
		_scan(child, transform, stats)

func _check(condition: bool, label: String) -> void:
	if not condition:
		_fail(label)

func _fail(label: String) -> void:
	failures += 1
	push_error("FAIL " + label)
