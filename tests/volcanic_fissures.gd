extends SceneTree
## Compare the stock volcanic bank with its optional broken vent collars.

const DECORATED := [15, 16, 17, 19, 20, 31, 40, 41, 43]

func triangle_count(path: String) -> int:
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	if document.append_from_file(path, state) != OK:
		return -1
	var scene := document.generate_scene(state)
	if scene == null:
		return -1
	var total := 0
	var nodes := scene.find_children("*", "MeshInstance3D", true, false)
	if scene is MeshInstance3D:
		nodes.append(scene)
	for item in nodes:
		var mesh := (item as MeshInstance3D).mesh as ArrayMesh
		if mesh == null:
			continue
		for surface in mesh.get_surface_count():
			var indices: PackedInt32Array = mesh.surface_get_arrays(surface)[Mesh.ARRAY_INDEX]
			if indices.size() > 0:
				total += indices.size() / 3
			else:
				total += mesh.surface_get_array_len(surface) / 3
	scene.free()
	return total

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		printerr("Pass -- <stock directory> <fissured directory>")
		quit(2)
		return
	var failures := 0
	var changed := 0
	var affected := {}
	for index in DECORATED:
		affected["VOLC_%02d.glb" % index] = true
	for index in 79:
		if index == 33:
			continue
		var file := "VOLC_%02d.glb" % index
		var original := args[0].path_join(file)
		var revised := args[1].path_join(file)
		if not FileAccess.file_exists(original) or not FileAccess.file_exists(revised):
			printerr("FAIL missing model ", file)
			failures += 1
			continue
		var before := triangle_count(original)
		var after := triangle_count(revised)
		if before < 1 or after < 1:
			printerr("FAIL unreadable GLB ", file)
			failures += 1
			continue
		var differs := FileAccess.get_sha256(original) != FileAccess.get_sha256(revised)
		if affected.has(file):
			if not differs or after <= before:
				printerr("FAIL vent details missing on ", file, " ", before, " -> ", after)
				failures += 1
			else:
				changed += 1
				print("PASS ", file, " ", before, " -> ", after, " triangles")
		elif differs or after != before:
			printerr("FAIL unintended change on ", file)
			failures += 1
	print("VOLCANIC BANK 78 models, ", changed, " changed, FAILS=", failures)
	quit(0 if failures == 0 and changed == DECORATED.size() else 1)
