extends SceneTree
## Matched four-room close view for reviewing the new defence exports against the stock stand-ins.
## Run once with `before`, once with `after` (windowed Godot, 2560x1200).

const B3 := preload("res://basescape/base3d.gd")
const TYPES := ["Gauss Defences", "Sonic Defences", "PWT Defences", "Torpedo Defences"]

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var after := args.has("after")
	root.size = Vector2i(2560, 1200)
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
	var stage := Node3D.new()
	stage.name = "DefenceModelReview"
	root.add_child(stage)

	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("07151d")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("91b8c8")
	env.ambient_light_energy = 0.65
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var world_env := WorldEnvironment.new()
	world_env.environment = env
	stage.add_child(world_env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, -28, -12)
	sun.light_energy = 2.2
	sun.shadow_enabled = true
	stage.add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-20, 140, 0)
	fill.light_color = Color("64bad0")
	fill.light_energy = 0.6
	stage.add_child(fill)
	var floor := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(52, 20)
	floor.mesh = plane
	floor.position = Vector3(0, -0.16, 0)
	var floor_mat := StandardMaterial3D.new()
	floor_mat.albedo_color = Color("102a34")
	floor_mat.roughness = 0.88
	floor.material_override = floor_mat
	stage.add_child(floor)

	var builder := B3.new()
	var x_positions := [-18.0, -6.0, 6.0, 18.0]
	for i in TYPES.size():
		var model: Node3D = B3.load_model(B3.model_name(TYPES[i])) if after else builder._standin(TYPES[i], 1)
		if model == null or (after and not str(model.get_meta("defence_source", "")).begins_with(ProjectSettings.globalize_path(B3.DEFENCE_MODELS))):
			push_error("Could not load split turret model for " + TYPES[i])
			quit(1)
			return
		model.position = Vector3(x_positions[i], 0, 0)
		var roof := model.find_child("Shell_Roof", true, false)
		if roof:
			roof.visible = false # same open-roof cutaway for both sets
		stage.add_child(model)
		print("gallery ", TYPES[i], ": ", model.find_children("*", "MeshInstance3D", true, false).size(), " meshes")

	builder.free()
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 24.0
	camera.position = Vector3(0, 38, 45)
	stage.add_child(camera)
	camera.look_at(Vector3(0, 0.4, 0), Vector3.UP)
	camera.current = true
	var banner := Label.new()
	banner.text = "4K DEFENCE ROOMS" if after else "STOCK PROCEDURAL DEFENCE ROOMS"
	banner.position = Vector2(64, 48)
	banner.add_theme_font_size_override("font_size", 38)
	banner.add_theme_color_override("font_color", Color("d7f1fc"))
	root.add_child(banner)
	var subtitle := Label.new()
	subtitle.text = "Gauss     Sonic     PWT     Torpedo      •      identical camera, lights, spacing and cutaway"
	subtitle.position = Vector2(64, 102)
	subtitle.add_theme_font_size_override("font_size", 22)
	subtitle.add_theme_color_override("font_color", Color("90b8c7"))
	root.add_child(subtitle)
	await RenderingServer.frame_post_draw
	await create_timer(0.8).timeout
	await RenderingServer.frame_post_draw
	RenderingServer.force_draw()
	var review_dir := ProjectSettings.globalize_path("res://../cache/review")
	DirAccess.make_dir_recursive_absolute(review_dir)
	var out_path := review_dir.path_join("base-defence-%s.png" % ("after" if after else "before"))
	var error := root.get_texture().get_image().save_png(out_path)
	if error != OK:
		push_error("Could not save comparison screenshot: " + out_path)
		quit(1)
		return
	else:
		print("Saved matched defence screenshot: ", out_path)
	stage.queue_free()
	banner.queue_free()
	subtitle.queue_free()
	await process_frame
	quit(0)
