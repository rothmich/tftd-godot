extends SceneTree
## godot --headless --path project --script ../tests/workshop_triton.gd -- detail
## Requires the regular Blender terrain bank and the four private workshop GLBs.

const STATIC_PARTS := ["TRITON_42", "TRITON_43", "TRITON_44", "TRITON_45"]
const TILES := ["TRITON_16", "TRITON_17", "TRITON_42", "TRITON_43", "TRITON_44", "TRITON_45"]
var failures := 0

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func check_candidate_file(name: String) -> void:
	var selected := OS.get_environment("TFTD_TILE_DIR")
	var folder := selected if selected.is_absolute_path() else ProjectSettings.globalize_path("res://../cache/fidelity/aaa/models")
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	var err: Error = document.append_from_file(folder.path_join(name + ".glb"), state)
	check(err == OK, name + " GLB opens in Godot")
	if err != OK:
		return
	var scene: Node = document.generate_scene(state)
	var meshes := scene.find_children("*", "MeshInstance3D", true, false)
	check(meshes.size() == 1, name + " contains one static mesh")
	if meshes.size() == 1:
		var mesh := (meshes[0] as MeshInstance3D).mesh
		check(mesh != null and mesh.get_surface_count() == 1, name + " has one native-loadable surface")
		if mesh != null and mesh.get_surface_count() == 1:
			var mat := mesh.surface_get_material(0) as BaseMaterial3D
			check(mat != null, name + " has PBR material data")
			if mat:
				for slot_id in [BaseMaterial3D.TEXTURE_ALBEDO, BaseMaterial3D.TEXTURE_NORMAL,
						BaseMaterial3D.TEXTURE_AMBIENT_OCCLUSION, BaseMaterial3D.TEXTURE_ROUGHNESS,
						BaseMaterial3D.TEXTURE_METALLIC]:
					var tex: Texture2D = mat.get_texture(slot_id)
					check(tex != null and tex.get_width() == 4096 and tex.get_height() == 4096,
							name + " carries a 4K PBR map")
	scene.free()

func _initialize() -> void:
	run.call_deferred()

func tile_hash(map: TftdMapNode) -> int:
	var names: Array[String] = []
	for z in map.get_level_count():
		for y in map.get_map_rows():
			for x in map.get_map_cols():
				var at := Vector3i(x, y, z)
				names.append_array(Array(map.get_tile_part_names(at)))
	return hash(names)

func collect(map: TftdMapNode, detail: bool, all: Dictionary) -> Array[MeshInstance3D]:
	var seen := {}
	var placed: Array[MeshInstance3D] = []
	for node in map.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		if mi.is_queued_for_deletion() or not mi.has_meta("tile") or not mi.has_meta("slot"):
			continue
		var names := map.get_tile_part_names(mi.get_meta("tile"))
		var slot := int(mi.get_meta("slot"))
		if slot < 0 or slot >= names.size():
			continue
		var name := names[slot]
		if name not in TILES:
			continue
		placed.append(mi)
		if name in ["TRITON_16", "TRITON_17"]:
			check(mi.mesh.get_meta("workshop_static_tile", "") == "", "Animated door received a static replacement")
			if name == "TRITON_16" and slot in [1, 2]:
				var wallword: int = map.get_tile_parts_xyz(mi.get_meta("tile")).z
				var id := wallword >> 16 if slot == 1 else wallword & 0xffff
				var rig: Dictionary = map.get_door_rig(id, slot)
				check(rig.get("name", "") == "TRITON_16" and rig.get("kind", "none") != "none",
						"TRITON_16 retains its native open/close rig")
		if name not in STATIC_PARTS:
			continue
		all[name] = int(all.get(name, 0)) + 1
		var installed: Variant = mi.mesh.get_meta("workshop_static_tile", "")
		check(installed == (name if detail else ""), name + " uses wrong asset mode")
		if detail:
			var mat := mi.mesh.surface_get_material(0) as BaseMaterial3D
			check(mat != null, name + " has a PBR surface")
			if mat:
				for slot_id in [BaseMaterial3D.TEXTURE_ALBEDO, BaseMaterial3D.TEXTURE_NORMAL,
						BaseMaterial3D.TEXTURE_AMBIENT_OCCLUSION, BaseMaterial3D.TEXTURE_ROUGHNESS,
						BaseMaterial3D.TEXTURE_METALLIC]:
					var tex := mat.get_texture(slot_id)
					check(tex != null and tex.get_width() == 4096 and tex.get_height() == 4096,
							name + " has a 4096 PBR map")
			if seen.has(name):
				check(seen[name] == mi.mesh, name + " mesh is shared")
			else:
				seen[name] = mi.mesh
	print("Triton placements ", all)
	return placed

func capture(map: TftdMapNode, main: Node3D, parts: Array[MeshInstance3D], directory: String, phase: String) -> void:
	if parts.is_empty():
		push_error("Cannot capture an empty Triton comparison")
		failures += 1
		return
	map.reveal_map()
	for layer in main.get_children():
		if layer is CanvasLayer:
			layer.visible = false
	var cam := main.get_node("Camera3D") as Camera3D
	cam.set_process(false)
	cam.set_physics_process(false)
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	var pick: MeshInstance3D
	for part in parts:
		if part.get_meta("part_name", "") == "TRITON_45":
			pick = part
			break
	if pick == null:
		for part in parts:
			if map.get_tile_part_names(part.get_meta("tile"))[int(part.get_meta("slot"))] == "TRITON_45":
				pick = part
				break
	if pick == null:
		push_error("Seed 2 did not contain TRITON_45")
		failures += 1
		return
	# Keep the real placement transform, but isolate its authored geometry for
	# an honest close-up comparison without neighboring bulkheads obscuring it.
	for node in map.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		mesh_node.visible = mesh_node == pick
	var focus := pick.to_global(pick.mesh.get_aabb().get_center())
	var bounds := pick.mesh.get_aabb().size
	var thin_axis := 0 if bounds.x <= bounds.y and bounds.x <= bounds.z else (1 if bounds.y <= bounds.z else 2)
	var local_axis: Vector3 = [pick.global_basis.x, pick.global_basis.y, pick.global_basis.z][thin_axis].normalized()
	var positive_area := 0.0
	var negative_area := 0.0
	var faces := pick.mesh.get_faces()
	for index in range(0, faces.size(), 3):
		var edge_a: Vector3 = faces[index + 1] - faces[index]
		var edge_b: Vector3 = faces[index + 2] - faces[index]
		var cross := edge_a.cross(edge_b)
		var area := cross.length() * 0.5
		if area <= 0.000001:
			continue
		var facing := (pick.global_basis * cross.normalized()).normalized().dot(local_axis)
		if facing >= 0.8:
			positive_area += area
		elif facing <= -0.8:
			negative_area += area
	var decorated_side := local_axis if positive_area >= negative_area else -local_axis
	var key := OmniLight3D.new()
	key.omni_range = 8.0
	key.light_energy = 6.0
	key.light_color = Color.WHITE
	main.add_child(key)
	key.global_position = focus + decorated_side * 2.3 + Vector3(0.0, 0.8, 0.0)
	var fill := OmniLight3D.new()
	fill.omni_range = 7.0
	fill.light_energy = 2.4
	fill.light_color = Color("d9efff")
	main.add_child(fill)
	fill.global_position = focus + decorated_side * 1.8 + pick.global_basis.z * 2.2 + Vector3(0.0, 0.4, 0.0)
	cam.size = 3.2
	cam.near = 0.1
	cam.look_at_from_position(focus + decorated_side * 4.2 + Vector3(0.0, 0.25, 0.0), focus)
	for frame in 12:
		await process_frame
	await RenderingServer.frame_post_draw
	DirAccess.make_dir_recursive_absolute(directory)
	var path := directory.path_join(phase + "-triton45.png")
	var err := root.get_texture().get_image().save_png(path)
	check(err == OK, "Save " + path)
	print("Triton capture ", path, " result=", err)
	key.queue_free()
	fill.queue_free()

func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty() or args[0] not in ["stock", "detail"]:
		push_error("Expected stock or detail after --")
		quit(1)
		return
	var detail := args[0] == "detail"
	var out := args[1] if args.size() > 1 else ""
	Engine.set_meta("tftd_mission", {"terrain": "CORAL", "ship": "TRITON", "seed": 2,
		"hour": 12, "depth": 1, "squad": 4, "uso_type": "Survey Ship", "uso_hits": []})
	var main := load("res://scenes/battle.tscn").instantiate() as Node3D
	var map := main.get_node("TftdMapNode") as TftdMapNode
	map.craft = "blender"
	map.battle_seed = 2
	root.add_child(main)
	for frame in 5:
		await process_frame
	Engine.remove_meta("tftd_mission")
	var before := tile_hash(map)
	var occurrences := {}
	var parts := collect(map, detail, occurrences)
	check(occurrences.get("TRITON_42", 0) > 0, "Seed 2 contains static corner post")
	check(occurrences.get("TRITON_44", 0) > 0, "Seed 2 contains equipment partition")
	check(occurrences.get("TRITON_45", 0) > 0, "Seed 2 contains viewing-port partition")
	var visible := parts.filter(func(mi): return mi.material_override == null).size()
	check(visible > 0, "The player's Triton components remain visible at deployment")
	map.reveal_map()
	await process_frame
	for mi in parts:
		check(mi.material_override == null, "Custom mesh preserves reveal and fog state")
	check(before == tile_hash(map), "Rendering replacements preserve collision and tile placement")
	print("Triton ", args[0], " terrain=", before, " visible=", visible, " doors=", map.get_door_motion_count(), " FAILS=", failures)
	if not out.is_empty():
		await capture(map, main, parts, out, args[0])
	if detail:
		check_candidate_file("TRITON_43")
	if out.is_empty():
		var covered := {}
		for name in occurrences:
			covered[name] = true
		for battle_seed in range(1, 13):
			if battle_seed == 2:
				continue
			map.battle_seed = battle_seed
			main._start_battle("")
			await process_frame
			var seed_occurrences := {}
			collect(map, detail, seed_occurrences)
			for name in seed_occurrences:
				covered[name] = true
		for name in STATIC_PARTS:
			if name != "TRITON_43":
				check(covered.has(name), "Seeds 1..12 include verified static part " + name)
		print("Triton seeded coverage ", covered.keys())
	main.queue_free()
	await process_frame
	await process_frame
	print("Triton checks FAILS=", failures)
	quit(1 if failures else 0)
