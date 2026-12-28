extends SceneTree
## Compare the --stock-benthic compatibility export with the detailed default.

func triangles(path: String) -> int:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(path, state) != OK:
		return 0
	var scene := doc.generate_scene(state)
	if scene == null:
		return 0
	var total := 0
	for node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh := (node as MeshInstance3D).mesh as ArrayMesh
		if mesh == null:
			continue
		for i in mesh.get_surface_count():
			var n: int = mesh.surface_get_array_index_len(i)
			total += (n if n > 0 else mesh.surface_get_array_len(i)) / 3
	scene.free()
	return total


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		printerr("Pass -- <stock directory> <benthic directory>")
		quit(2)
		return
	var errors := 0
	var checked := 0
	for bank in ["WEEDS", "CORAL", "SAND", "ROCKS"]:
		var counts := {"WEEDS": 10, "CORAL": 25, "SAND": 20, "ROCKS": 15}
		for i in counts[bank]:
			var file := "%s_%02d.glb" % [bank, i]
			var a := args[0].path_join(file)
			var b := args[1].path_join(file)
			checked += 1
			if not FileAccess.file_exists(a) or not FileAccess.file_exists(b):
				printerr("Missing export ", file)
				errors += 1
			elif bank == "WEEDS":
				var before := triangles(a)
				var after := triangles(b)
				# 30 closed blades and 16 fine leaves replace 36 open strips.
				if before == 0 or after - before != 30 * 174 + 16 * 62 - 36 * 20:
					printerr("Unexpected triangle counts ", file, " ", before, " -> ", after)
					errors += 1
			elif FileAccess.get_sha256(a) != FileAccess.get_sha256(b):
				printerr("Changed unrelated tile ", file)
				errors += 1
	print("Benthic comparison ", checked, " tiles, FAILS=", errors)
	quit(0 if errors == 0 else 1)
