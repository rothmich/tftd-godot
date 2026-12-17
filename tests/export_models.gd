extends SceneTree
# Writes the sculpted unit models as plain Godot scenes, to look at them in the editor:
# res://models/<name>.scn for each unit and res://models/all_units.tscn with all of them side by side.
# The game does not use these files, it builds its models itself. Run again after a model has changed.
# godot --path project --script ../tests/export_models.gd
const TYPES := [["TDXCOM_0", "Aquanaut"], ["TDXCOM_0F", "AquanautFemale"], ["TDXCOM_1", "PlasticAquaArmour"],
	["TDXCOM_1F", "PlasticAquaArmourFemale"], ["TDXCOM_2", "IonArmour"], ["TDXCOM_2F", "IonArmourFemale"],
	["AQUA", "Aquatoid"], ["GILLMAN", "Gillman"], ["LOBSTER", "Lobsterman"], ["TASOTHS", "Tasoth"],
	["CALCIN", "Calcinite"], ["DEEPONE", "DeepOne"],
	["TENTAC", "Tentaculat"], ["BIODRON", "BioDrone"], ["ZOMBIE", "Zombie"], ["HALLUCIN", "Hallucinoid"],
	["TRISCEN", "Triscene"], ["XARQUID", "Xarquid"], ["TANK01", "Coelacanth"], ["TANK01S", "Displacer Sonic"], ["TANK01P", "Displacer PWT"], ["CIVIL_1", "Civilian"], ["CIVIL_2", "Sailor"],
	["CIVIL_2F", "Passenger"], ["CIVIL_1T", "Tourist"]]
const PARTS := ["Torso", "LeftArm", "RightArm", "LeftForearm", "RightForearm", "LeftLeg", "RightLeg", "Shell", "Body"] # Body: the people's skinned body, in its rest pose
const DIR := "res://models/"

func _initialize() -> void:
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	for i in 3: await process_frame
	var map = main.get_node("TftdMapNode")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DIR))
	var all := Node3D.new()
	all.name = "AllUnits"
	var fails := 0
	for i in TYPES.size():
		var unit = map.create_unit(TYPES[i][0], Vector3i.ZERO, 4)
		root.add_child(unit)
		await process_frame
		var out := Node3D.new()
		out.name = TYPES[i][1]
		var count := 0
		for part in PARTS:
			var src := unit.find_child(part, true, false) as MeshInstance3D
			if src == null or src.mesh == null: continue
			var mat := src.get_surface_override_material(0) as ShaderMaterial
			# Only our own sculptures: anything else could hold pixels of the original game.
			var shader := mat.shader.resource_path.get_file() if mat else ""
			if not (shader.begins_with("unit_s") or shader == "creature.gdshader"):
				print("SKIPPED ", TYPES[i][1], "/", part)
				continue
			var copy := copy_mesh(src, out, out)
			copy.transform = unit.global_transform.affine_inverse() * src.global_transform
			var far := src.get_node_or_null("Far") as MeshInstance3D
			if far: copy_mesh(far, copy, out)
			count += 1
		unit.queue_free()
		if count == 0:
			print("FAIL no parts: ", TYPES[i][1])
			fails += 1
			continue
		var packed := PackedScene.new()
		packed.pack(out)
		var path: String = DIR + String(TYPES[i][1]).to_snake_case() + ".scn"
		var err := ResourceSaver.save(packed, path, ResourceSaver.FLAG_COMPRESS)
		if err != OK: fails += 1
		print("%s: %d parts, error %d" % [path, count, err])
		out.free()
		var inst: Node3D = load(path).instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
		all.add_child(inst)
		inst.owner = all
		inst.position = Vector3((i % 6 - 2.5) * 4.2, 0.0, (i / 6) * 5.0)
		var label := Label3D.new()
		label.name = TYPES[i][1] + "Label"
		label.text = TYPES[i][1]
		label.pixel_size = 0.006
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		label.position = inst.position + Vector3(0.0, -0.3, 0.6)
		all.add_child(label)
		label.owner = all
	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.light_energy = 1.4
	sun.shadow_enabled = true
	sun.rotation = Vector3(-0.8, 0.6, 0.0)
	all.add_child(sun)
	sun.owner = all
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.16, 0.18, 0.20)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color.WHITE
	env.ambient_light_energy = 0.45
	var we := WorldEnvironment.new()
	we.name = "Environment"
	we.environment = env
	all.add_child(we)
	we.owner = all
	var cam := Camera3D.new()
	cam.name = "Camera"
	cam.position = Vector3(0.0, 7.0, 24.0)
	cam.rotation = Vector3(-0.3, 0.0, 0.0)
	all.add_child(cam)
	cam.owner = all
	var scene := PackedScene.new()
	scene.pack(all)
	if ResourceSaver.save(scene, DIR + "all_units.tscn") != OK: fails += 1
	all.free()
	print("FAILS=", fails)
	quit(fails)

func copy_mesh(src: MeshInstance3D, parent: Node, scene_root: Node) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = src.name
	mi.mesh = src.mesh
	mi.set_surface_override_material(0, src.get_surface_override_material(0))
	mi.cast_shadow = src.cast_shadow
	mi.visibility_range_begin = src.visibility_range_begin
	mi.visibility_range_end = src.visibility_range_end
	var offset = src.get_instance_shader_parameter("part_offset")
	if offset != null: mi.set_instance_shader_parameter("part_offset", offset)
	parent.add_child(mi)
	mi.owner = scene_root
	return mi
