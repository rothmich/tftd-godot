extends SceneTree

func inspect(path: String) -> Dictionary:
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	if document.append_from_file(path, state) != OK:
		return {}
	var scene := document.generate_scene(state)
	if scene == null:
		return {}
	var result := {"triangles": 0, "meshes": 0, "anchors": true}
	for item in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh := (item as MeshInstance3D).mesh
		if mesh == null:
			continue
		result.meshes += 1
		for surface in mesh.get_surface_count():
			var indices: int = int(mesh.surface_get_array_index_len(surface))
			var vertices: int = int(mesh.surface_get_array_len(surface))
			result.triangles += (indices if indices > 0 else vertices) / 3
	for key in ["Autopsy_Table", "Autopsy_Body", "Autopsy_Sheet", "Door_N", "Door_E", "Door_S", "Door_W", "Shell_Roof"]:
		if scene.find_child(key, true, false) == null:
			push_error("Missing Laboratory anchor " + key)
			result.anchors = false
	scene.free()
	return result


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		push_error("Pass -- <stock Laboratory.glb> <built Laboratory.glb>")
		quit(2)
		return
	var stock := inspect(args[0])
	var built := inspect(args[1])
	if stock.is_empty() or built.is_empty():
		push_error("Could not import both Laboratory models")
		quit(1)
		return
	if not bool(stock.anchors) or not bool(built.anchors):
		push_error("One Laboratory variant lost required room, door, light, or autopsy anchors")
		quit(1)
		return
	if int(built.triangles) <= int(stock.triangles):
		print("LABORATORY DETAIL FAILS=1")
		push_error("Detailed Laboratory should add scanner geometry above the stock triangle count")
		quit(1)
		return
	if int(stock.meshes) != int(built.meshes):
		print("LABORATORY DETAIL FAILS=1")
		push_error("Stock-controlled room changed mesh group count")
		quit(1)
		return
	print("LABORATORY DETAIL PASS stock=", stock.triangles, " meshes=", stock.meshes,
		" anchors=8")
	quit(0)
