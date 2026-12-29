extends SceneTree
## godot --headless --path project --script ../tests/seabed_materials.gd
## Requires the Blender CORAL and ROCKS models under cache/terrain/models.

var failures := 0

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func inspect_bank(map: TftdMapNode) -> WeakRef:
	var motion := map.get_node("SeabedMotion")
	var seen := {}
	var surfaces := 0
	var overrides := 0
	var wrong_pass := 0
	var hidden := 0
	var sample: WeakRef
	for node in map.find_children("*", "MeshInstance3D", true, false):
		var part := node as MeshInstance3D
		if not part.mesh or not part.has_meta("tile") or not part.has_meta("slot"):
			continue
		var names := map.get_tile_part_names(part.get_meta("tile"))
		var slot := int(part.get_meta("slot"))
		if slot < 0 or slot >= names.size():
			continue
		var family := names[slot].get_slice("_", 0)
		if family not in ["CORAL", "ROCKS", "SAND"]:
			continue
		if part.material_override:
			hidden += 1
		for i in part.mesh.get_surface_count():
			var mat := part.mesh.surface_get_material(i)
			if not mat:
				continue
			surfaces += 1
			seen[mat] = true
			if part.get_surface_override_material(i):
				overrides += 1
			if mat.next_pass != (motion.sand_light if family == "SAND" else motion.caustic):
				wrong_pass += 1
			if not sample and family in ["CORAL", "ROCKS"]:
				sample = weakref(mat)
	print("Seabed seed=", map.battle_seed, " surfaces=", surfaces, " shared materials=", seen.size(),
			" overrides=", overrides, " wrong pass=", wrong_pass, " hidden=", hidden)
	check(sample != null, "Build the coral terrain bank first")
	check(surfaces > seen.size(), "Expected repeated terrain surfaces")
	check(hidden > 0, "Expected fog overrides on unrevealed tiles")
	check(overrides == 0, "Caustics still use per-instance overrides")
	check(wrong_pass == 0, "Missing or incorrect caustic pass")
	return sample

func run() -> void:
	var battle: Node = load("res://scenes/battle.tscn").instantiate()
	var map := battle.get_node("TftdMapNode") as TftdMapNode
	map.craft = "triton"
	map.battle_seed = 2
	root.add_child(battle)
	await process_frame
	var previous := inspect_bank(map)
	map.battle_seed = 3
	battle._start_battle("")
	for frame in 3:
		await process_frame
	check(previous != null and previous.get_ref() == null, "Previous terrain material survived the reload")
	inspect_bank(map)
	battle.free()
	print("Seabed materials FAILS=", failures)
	quit(1 if failures else 0)
