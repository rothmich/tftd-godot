extends SceneTree
## Smoke-test the actual GLBs, including the textures assigned to the imported meshes.
## godot --headless --path project --script ../tools/blender/workshop/verify.gd -- all

const DEFAULT_DIR := "res://../cache/fidelity/aaa"
const ANCHORS := "res://../tools/blender/workshop/anchors.json"
const FITTING_KEYS := ["UEXT3_00", "UEXT3_01", "UEXT3_02", "UEXT3_06", "UEXT3_09",
		"UINT1_15", "UINT1_19", "UINT1_21", "UINT1_27", "UINT1_29", "UINT1_31", "UINT1_32", "UINT1_38"]


func _check_meshes(node: Node, nodes: Dictionary, errors: Array, maps: Dictionary) -> int:
	nodes[str(node.name)] = node
	var meshes := 0
	if node is MeshInstance3D:
		var mesh := (node as MeshInstance3D).mesh
		if mesh == null or mesh.get_surface_count() == 0:
			errors.append("empty mesh %s" % node.name)
		else:
			meshes += 1
			var painted := false
			for i in mesh.get_surface_count():
				var mat := mesh.surface_get_material(i) as BaseMaterial3D
				if mat == null or mat.albedo_texture == null:
					continue  # Glass can have a constant color.
				painted = true
				if not mat.normal_enabled or not mat.ao_enabled:
					errors.append("disabled normal or occlusion on %s" % node.name)
				var slots := [mat.albedo_texture, mat.normal_texture, mat.ao_texture,
						mat.roughness_texture, mat.metallic_texture]
				if mat.emission_enabled and mat.emission_texture != null:
					slots.append(mat.emission_texture)
				for tex in slots:
					if tex == null or tex.get_width() != 4096 or tex.get_height() != 4096:
						errors.append("missing 4096 texture on %s" % node.name)
					else:
						maps[tex.get_instance_id()] = true
			if not painted:
				errors.append("no textured material on %s" % node.name)
	for child in node.get_children():
		meshes += _check_meshes(child, nodes, errors, maps)
	return meshes


func _check(path: String, layout: Dictionary, count: int) -> Array:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(path, state, 64) != OK:
		return ["GLB import failed"]
	var root := doc.generate_scene(state)
	if root == null:
		return ["scene generation failed"]
	var errors := []
	var maps := {}
	var nodes := {}
	var meshes := _check_meshes(root, nodes, errors, maps)
	if meshes < 1 or count < 3 or maps.size() < count:
		errors.append("found %d mesh nodes and %d bound maps, expected %d maps" %
				[meshes, maps.size(), count])
	for item in layout.get("nodes", []):
		var n := nodes.get(item.name) as Node3D
		if n == null:
			errors.append("missing node %s" % item.name)
			continue
		var p: Array = item.get("translation", [0, 0, 0])
		if not n.position.is_equal_approx(Vector3(p[0], p[1], p[2])):
			errors.append("moved pivot %s" % item.name)
		for child_index in item.get("children", []):
			var child_name: String = layout.nodes[int(child_index)].name
			if not n.has_node(NodePath(child_name)):
				errors.append("missing child %s on %s" % [child_name, n.name])
	root.free()
	return errors


func _initialize() -> void:
	var folder := ProjectSettings.globalize_path(DEFAULT_DIR)
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		printerr("Pass -- all or one or more model names")
		quit(1)
		return
	var manifest_file := folder.path_join("manifest.json")
	if not FileAccess.file_exists(manifest_file) or not FileAccess.file_exists(ANCHORS):
		printerr("Bake at least one model before checking its textures")
		quit(1)
		return
	var manifest = JSON.parse_string(FileAccess.get_file_as_string(manifest_file))
	var anchors = JSON.parse_string(FileAccess.get_file_as_string(ANCHORS))
	if not manifest is Dictionary or not anchors is Dictionary:
		printerr("Could not read the workshop manifest or anchor list")
		quit(1)
		return
	var keys: Array = manifest.keys() if args.size() == 1 and args[0] == "all" else Array(args)
	if args.size() == 1 and args[0] == "fittings":
		keys = FITTING_KEYS
	if args.size() == 1 and args[0] == "all" and keys.size() != 175:
		printerr("Expected all 175 models. For a partial bake, name the keys to check.")
		quit(1)
		return
	var passed := 0
	for key in keys:
		if not manifest.has(key):
			printerr("FAIL: missing model ", key)
			continue
		if key in ["UEXT3_00", "UEXT3_01", "UEXT3_02", "UEXT3_06"] and "alien_hull_rib" not in manifest[key].get("rattle_parts", []):
			printerr("FAIL: missing machined hull rib marker for ", key)
			continue
		if key == "UINT1_38" and "alien_coil_ring" not in manifest[key].get("rattle_parts", []):
			printerr("FAIL: missing coil ring collar marker for ", key)
			continue
		var file := folder.path_join("models/%s.glb" % key)
		if FileAccess.get_sha256(file) != manifest[key].sha256 or manifest[key].uv_overlaps != 0:
			printerr("FAIL: file hash or repeated texture samples for ", key)
			continue
		var errors := _check(file,
				anchors.get(key, {}), manifest[key].texture_maps.size())
		if not errors.is_empty():
			printerr("FAIL: ", key, " ", errors)
			continue
		print("PASS ", key)
		passed += 1
	print("Workshop GLB checks ", passed, "/", keys.size())
	quit(0 if passed == keys.size() and passed > 0 else 1)
