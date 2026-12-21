extends RefCounted

const SURFACE_SETS := ["PORT", "ISLAND", "CARGO", "LINERT", "LINERB"]

static func apply(world: Node, surface: bool, darkness: float, gallery := false, island := false) -> void:
	var day := 1.0 - clampf(darkness, 0.0, 1.0)
	var holder := world.get_node_or_null("WorldEnvironment") as WorldEnvironment
	if holder and holder.environment:
		# PackedScene shares the environment across loads. Isolate this map's settings.
		if not holder.has_meta("local_lighting"):
			holder.environment = holder.environment.duplicate()
			holder.set_meta("local_lighting", true)
		var env := holder.environment
		env.volumetric_fog_enabled = not surface
		env.fog_enabled = false
		env.tonemap_white = 1.6 if surface else 1.0
		if surface:
			env.volumetric_fog_density = 0.0
			env.background_color = Color("10151f").lerp(Color("283139"), day)
			env.ambient_light_color = Color("7986a0").lerp(Color("e2e5e8"), day)
			env.ambient_light_energy = lerpf(0.12, 0.30 if island else 0.65, day)
			if island:
				env.ssao_enabled = true
				env.ssao_radius = 1.15
				env.ssao_intensity = 1.5
				env.ssao_light_affect = 0.35
			env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
		else:
			env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
			env.volumetric_fog_density = 0.002 if gallery else 0.035
			env.volumetric_fog_albedo = Color(0.06, 0.22, 0.3) * lerpf(0.25, 1.0, day)
			env.background_color = Color(0.004, 0.012, 0.022).lerp(Color(0.015, 0.055, 0.09), day)
			env.ambient_light_color = Color(0.65, 0.78, 0.9) if gallery else Color(0.08, 0.22, 0.3)
			env.ambient_light_energy = 0.9 if gallery else lerpf(0.10, 1.1, day)
	var sun := world.get_node_or_null("DirectionalLight3D") as DirectionalLight3D
	if sun:
		if not sun.has_meta("water_transform"):
			sun.set_meta("water_transform", sun.transform)
			sun.set_meta("water_shadow_range", sun.directional_shadow_max_distance)
		if surface:
			sun.look_at_from_position(Vector3(-1.05, 1.14, 0.49) if island else Vector3(-0.8, 1.25, 0.35), Vector3.ZERO)
			sun.light_color = Color("ffaf78").lerp(Color("fff2db"), day)
			sun.directional_shadow_max_distance = 250.0 if gallery else 125.0
		else:
			sun.transform = sun.get_meta("water_transform")
			sun.light_color = Color(0.45, 0.78, 0.9)
			sun.directional_shadow_max_distance = sun.get_meta("water_shadow_range")
		if island:
			sun.shadow_enabled = true
			sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
			sun.directional_shadow_max_distance = 115.0
			sun.shadow_bias = 0.075
			sun.shadow_normal_bias = 1.1
			sun.shadow_blur = 1.0
		sun.light_energy = (0.93 if island else (1.28 if surface else 0.9)) * day
		sun.visible = day > 0.01
	var fill := world.get_node_or_null("FrontLight") as DirectionalLight3D
	if not fill:
		fill = DirectionalLight3D.new()
		fill.name = "FrontLight"
		fill.shadow_enabled = false
		world.add_child(fill)
		fill.look_at_from_position(Vector3(1, 1.1, 1), Vector3.ZERO)
	fill.light_color = Color.WHITE if surface or gallery else Color(1.0, 0.94, 0.84)
	fill.light_energy = (0.15 if island else 0.32 if surface else (1.2 if gallery else 0.75)) * day
	fill.visible = day > 0.01
