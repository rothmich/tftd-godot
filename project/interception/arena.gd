extends Node3D
## The water the fight is in (docs/interception.md 2.3, 2.9): open water round the USO, two layers either side of a
## shimmering thermocline (the upper layer's mid-plane at y 0, the thermocline at -40 m, the lower's at -80 m), the
## light from above fading with depth (shafts under the surface at Shallow and Normal, none deeper), murk that hides a
## hull past a few hundred metres, drifting particulate round the camera, and a dim sea floor far below (seen at Deep
## and Very Deep). Everything here is drawn round the camera; the fight itself is centred on the USO. No edge is
## ever seen: the planes fade out toward their rims and the floor reaches past the murk. The tactical view (2.9) thins
## the murk, hides the surface and its shafts, and shows the thermocline as a translucent plane.

const LAYER_GAP := 80.0 # metres between the layers' mid-planes (40 units)
const THERMOCLINE_Y := -40.0
## By the USO's depth band: the surface above the upper layer's mid-plane, the floor, the light, the murk.
const BANDS := {
	1: {"surface": 70.0, "floor": -420.0, "sun": 1.5, "fog": 0.0075, "water": Color(0.07, 0.3, 0.36), "shafts": true},
	2: {"surface": 190.0, "floor": -420.0, "sun": 0.9, "fog": 0.0085, "water": Color(0.04, 0.2, 0.28), "shafts": true},
	3: {"surface": 520.0, "floor": -175.0, "sun": 0.42, "fog": 0.0095, "water": Color(0.02, 0.1, 0.17), "shafts": false},
	4: {"surface": 900.0, "floor": -150.0, "sun": 0.22, "fog": 0.0105, "water": Color(0.012, 0.06, 0.11), "shafts": false},
}

var band := 2
var env: Environment
var sun: DirectionalLight3D
var _shafts: Array = []
var _snow: CPUParticles3D
var _thermo: MeshInstance3D
var _floor: MeshInstance3D
var _surface: MeshInstance3D
var _t := 0.0
var tactical := false

func setup(depth_band: int) -> void:
	band = clampi(depth_band, 1, 4)
	var b: Dictionary = BANDS[band]
	var water: Color = b.water
	# The water: a sky that is the water seen every way, brighter up toward the light; the murk in its colour.
	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var sm := ShaderMaterial.new()
	sm.shader = _sky_shader()
	sm.set_shader_parameter("deep", water.darkened(0.75))
	sm.set_shader_parameter("mid", water)
	sm.set_shader_parameter("up", water.lightened(0.34 if b.shafts else 0.18))
	sm.set_shader_parameter("glow", float(b.sun))
	sky.sky_material = sm
	sky.radiance_size = Sky.RADIANCE_SIZE_64
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(.37, .59, .68).lerp(water, .24)
	env.ambient_light_energy = 0.39 + 0.29 * float(b.sun)
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_density = float(b.fog)
	env.fog_light_color = water.lerp(Color(.025,.23,.32),.32)
	env.fog_light_energy = 1.0
	env.fog_sky_affect = 0.0
	env.fog_aerial_perspective = 0.0
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.04
	env.ssao_enabled = true
	env.ssao_radius = 1.5
	env.ssao_intensity = 1.6
	env.glow_enabled = true
	env.glow_intensity = 0.51
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.1
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	env.adjustment_enabled = true
	env.adjustment_saturation = 0.86
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	# The light from above, bluer and weaker deeper down.
	sun = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-52, 32, 0)
	sun.light_color = Color(0.76, 0.91, 0.94)
	sun.light_energy = float(b.sun) * 1.20
	sun.light_specular = .57
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 160.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	add_child(sun)
	# Soft counterlight catches the edges of metallic wings against the deep.
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-24, -140, 0)
	rim.light_color = Color(.42, .74, .85)
	rim.light_energy = .32 + float(b.sun) * .69
	rim.light_specular = .24
	add_child(rim)
	_build_thermocline(water)
	if band >= 3:
		_build_floor(float(b.floor), water)
	if b.shafts:
		_build_surface(float(b.surface), water)
		_build_shafts(float(b.surface))
	_build_snow()

## Keeps what is drawn round the camera with it, and the water moving.
func follow(cam_pos: Vector3, delta: float, time_scale: float) -> void:
	_t += delta * time_scale
	if _snow:
		_snow.global_position = cam_pos
		_snow.speed_scale = maxf(time_scale, 0.0)
	var flat := Vector3(cam_pos.x, 0, cam_pos.z)
	if _thermo:
		_thermo.global_position = flat + Vector3(0, THERMOCLINE_Y, 0)
	if _floor:
		_floor.global_position = Vector3(snappedf(cam_pos.x, 30.0), _floor.global_position.y, snappedf(cam_pos.z, 30.0)) # by its cells
	if _surface:
		_surface.global_position = Vector3(cam_pos.x, _surface.global_position.y, cam_pos.z)
	for s in _shafts:
		var off: Vector3 = s.get_meta("off")
		var n: MeshInstance3D = s
		n.global_position = flat + off
		n.rotation.y = atan2(cam_pos.x - n.global_position.x, cam_pos.z - n.global_position.z) # faces the camera

## The tactical view on or off: the murk thinned so the whole arena shows from high above, the surface and its
## light shafts hidden (the camera is above them), the thermocline shown as a plane.
func set_tactical(on: bool) -> void:
	if on == tactical or env == null:
		return
	tactical = on
	env.fog_density = float(BANDS[band].fog) * (0.18 if on else 1.0)
	if _surface:
		_surface.visible = not on
	for sh in _shafts:
		(sh as Node3D).visible = not on
	if _thermo:
		(_thermo.material_override as ShaderMaterial).set_shader_parameter("tactical", 1.0 if on else 0.0)

## The water's time for its shaders (follows the fight's speed, stands when paused).
func water_time() -> float:
	return _t

func _process(_d: float) -> void:
	for m in [_thermo, _floor, _surface]:
		if m and m.material_override is ShaderMaterial:
			(m.material_override as ShaderMaterial).set_shader_parameter("t", _t)
	for s in _shafts:
		((s as MeshInstance3D).material_override as ShaderMaterial).set_shader_parameter("t", _t)

func _build_thermocline(water: Color) -> void:
	_thermo = MeshInstance3D.new()
	_thermo.name = "Thermocline"
	var plane := PlaneMesh.new()
	plane.size = Vector2(3200, 3200)
	_thermo.mesh = plane
	var mat := ShaderMaterial.new()
	mat.shader = Shader.new()
	mat.shader.code = """
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_mix, fog_disabled;
uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap;
uniform vec4 tint : source_color;
uniform float t = 0.0;
uniform float tactical = 0.0;
varying vec3 wp;
varying vec2 mid;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; mid = MODEL_MATRIX[3].xz; }
float wave(vec2 p) {
	return sin(p.x * 0.11 + t * 0.7) * cos(p.y * 0.09 - t * 0.5) + 0.6 * sin((p.x + p.y) * 0.23 + t * 1.1)
		+ 0.35 * sin(p.x * 0.47 - p.y * 0.31 - t * 1.7);
}
void fragment() {
	float w = wave(wp.xz);
	float d = length(wp - CAMERA_POSITION_WORLD);
	float near = clamp(1.0 - d / 700.0, 0.0, 1.0);
	vec2 off = vec2(w, wave(wp.zx + 17.0)) * 0.006 * near;
	vec3 under = textureLod(screen, SCREEN_UV + off, 1.5).rgb;
	float sheen = smoothstep(1.0, 1.9, w) * 0.35 + 0.04;
	ALBEDO = mix(under, tint.rgb, max(sheen * 0.35, tactical * 0.3));
	float rim = 1.0 - smoothstep(900.0, 1580.0, length(wp.xz - mid)); // no edge: it fades out toward its rim
	ALPHA = max(near * 0.085, tactical * 0.22) * rim;
}
"""
	mat.set_shader_parameter("tint", water.lightened(0.45))
	_thermo.material_override = mat
	_thermo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_thermo.position.y = THERMOCLINE_Y
	add_child(_thermo)

func prepare_landing() -> float:
	var y: float = BANDS[band].floor
	if not _floor:
		_build_floor(y, BANDS[band].water)
	_floor.material_override.set_shader_parameter("landing", 1.0)
	return y

func _build_floor(y: float, water: Color) -> void:
	_floor = MeshInstance3D.new()
	_floor.name = "SeaFloor"
	var plane := PlaneMesh.new()
	plane.size = Vector2(9000, 9000) # past the murk every way, even from the tactical view's height
	plane.subdivide_width = 300
	plane.subdivide_depth = 300
	_floor.mesh = plane
	var mat := ShaderMaterial.new()
	mat.shader = Shader.new()
	mat.shader.code = """
shader_type spatial;
uniform vec4 sand : source_color;
uniform float t = 0.0;
uniform float caustics = 0.0;
varying vec3 wp;
uniform float landing = 0.0;
float h(vec2 p) {
	float terrain = sin(p.x * 0.031) * cos(p.y * 0.027) * 6.0 + sin(p.x * 0.11 + p.y * 0.07) * 1.6
		+ sin(p.y * 0.21 - p.x * 0.05) * 0.7;
	return terrain * mix(1.0, smoothstep(120.,180.,length(p)), landing);
}
void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	VERTEX.y += h(w.xz);
	wp = w;
	float e = 0.5;
	vec3 n = normalize(vec3(h(w.xz - vec2(e, 0.0)) - h(w.xz + vec2(e, 0.0)), 2.0 * e, h(w.xz - vec2(0.0, e)) - h(w.xz + vec2(0.0, e))));
	NORMAL = n;
}
void fragment() {
	float ripple = sin(wp.x * 1.3 + sin(wp.z * 0.4) * 2.0) * 0.5 + 0.5;
	vec3 c = sand.rgb * (0.75 + 0.25 * ripple);
	float k = sin(wp.x * 0.35 + t * 1.3) * sin(wp.z * 0.31 - t) + sin((wp.x - wp.z) * 0.22 + t * 0.8);
	ALBEDO = c;
	EMISSION = vec3(0.5, 0.8, 0.9) * smoothstep(1.2, 1.9, k) * caustics;
	ROUGHNESS = 0.95;
	ALPHA = 1.0 - smoothstep(185.0, 470.0, length(wp - CAMERA_POSITION_WORLD));
}
"""
	mat.set_shader_parameter("sand", Color(0.42, 0.4, 0.33).lerp(water, 0.35))
	mat.set_shader_parameter("caustics", 0.05 if band <= 2 else 0.0)
	_floor.material_override = mat
	_floor.position.y = y
	add_child(_floor)

func _build_surface(y: float, water: Color) -> void:
	_surface = MeshInstance3D.new()
	_surface.name = "Surface"
	var plane := PlaneMesh.new()
	plane.size = Vector2(3600, 3600)
	plane.flip_faces = true
	_surface.mesh = plane
	var mat := ShaderMaterial.new()
	mat.shader = Shader.new()
	mat.shader.code = """
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled;
uniform vec4 col : source_color;
uniform float t = 0.0;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float w = sin(wp.x * 0.07 + t * 0.6) * sin(wp.z * 0.05 - t * 0.4) + 0.5 * sin((wp.x + wp.z) * 0.13 + t);
	float d = length(wp.xz - CAMERA_POSITION_WORLD.xz);
	float fade = exp(-d * 0.006);
	ALBEDO = col.rgb * (0.7 + 0.5 * smoothstep(0.4, 1.4, w));
	ALPHA = fade * 0.9;
}
"""
	mat.set_shader_parameter("col", water.lightened(0.6))
	_surface.material_override = mat
	_surface.position.y = y
	_surface.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_surface)

func _build_shafts(surface_y: float) -> void:
	var mat_shader := Shader.new()
	mat_shader.code = """
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_add, fog_disabled;
uniform float t = 0.0;
uniform float phase = 0.0;
uniform float strength = 0.12;
void fragment() {
	float along = UV.y;
	float u = UV.x + .16 * UV.y + .017 * sin(phase + t*.27 + UV.y*5.0);
	float across = abs(u - 0.54) * 2.0;
	float flick = 0.65 + 0.35 * sin(t * 0.7 + phase) * sin(t * 0.43 + phase * 2.1);
	float a = (1.0 - smoothstep(0.0, 1.0, across)) * (1.0 - along) * smoothstep(0.0, 0.08, along) * flick;
	float d = length(VERTEX);
	a *= smoothstep(8.0, 40.0, d) * exp(-d * 0.006);
	float fine = .52 + .27*sin(u*33.0 + phase + t*.19) + .17*sin(u*72.0-phase-t*.24);
	ALBEDO = vec3(.36,.74,.81) * a * strength * fine;
	ALPHA = 1.0;
}
"""
	var rng := RandomNumberGenerator.new()
	rng.seed = 99
	for i in 26:
		var mi := MeshInstance3D.new()
		var q := QuadMesh.new()
		var w := rng.randf_range(13.0, 42.0)
		var h := surface_y + 140.0
		q.size = Vector2(w, h)
		q.center_offset = Vector3(0, -h * 0.5, 0)
		mi.mesh = q
		var mat := ShaderMaterial.new()
		mat.shader = mat_shader
		mat.set_shader_parameter("phase", rng.randf() * TAU)
		mat.set_shader_parameter("strength", 0.067 if band == 1 else 0.035)
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var a := rng.randf() * TAU
		var r := rng.randf_range(25.0, 160.0)
		mi.set_meta("off", Vector3(cos(a) * r, surface_y, sin(a) * r))
		mi.rotation.z = deg_to_rad(rng.randf_range(-13, -9)) # the shafts lean a little, as the light does
		add_child(mi)
		_shafts.append(mi)

func _build_snow() -> void:
	_snow = CPUParticles3D.new()
	_snow.name = "Particulate"
	_snow.amount = 2200
	_snow.lifetime = 3.8
	_snow.preprocess = 3.8
	_snow.local_coords = false
	_snow.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	_snow.emission_box_extents = Vector3(45, 30, 45)
	_snow.direction = Vector3(0.2, -1, 0.1)
	_snow.spread = 40.0
	_snow.initial_velocity_min = 0.05
	_snow.initial_velocity_max = 0.35
	_snow.gravity = Vector3(0.05, -0.04, 0.02)
	_snow.scale_amount_min = 0.5
	_snow.scale_amount_max = 1.6
	var q := QuadMesh.new()
	q.size = Vector2(0.064, 0.064)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(0.75, 0.85, 0.8, 0.45)
	mat.vertex_color_use_as_albedo = true
	var dust := GradientTexture2D.new()
	dust.width = 32
	dust.height = 32
	dust.fill = GradientTexture2D.FILL_RADIAL
	dust.fill_from = Vector2(.5,.5)
	dust.fill_to = Vector2(1,.5)
	dust.gradient = Gradient.new()
	dust.gradient.colors = PackedColorArray([Color.WHITE, Color(1,1,1,0)])
	mat.albedo_texture = dust
	q.material = mat
	_snow.mesh = q
	var grad := Gradient.new()
	grad.set_color(0, Color(1, 1, 1, 0))
	grad.set_color(1, Color(1, 1, 1, 0))
	grad.add_point(0.15, Color(1, 1, 1, 1))
	grad.add_point(0.85, Color(1, 1, 1, 1))
	_snow.color_ramp = grad
	add_child(_snow)

static func _sky_shader() -> Shader:
	var s := Shader.new()
	s.code = """
shader_type sky;
uniform vec4 deep : source_color;
uniform vec4 mid : source_color;
uniform vec4 up : source_color;
uniform float glow = 1.0;
void sky() {
	float y = EYEDIR.y;
	float scatter = smoothstep(-.63, .44, y);
	vec3 c = mix(deep.rgb*.7, mid.rgb*1.13, pow(scatter, 1.65));
	c = mix(c, up.rgb, smoothstep(.025, .93, y));
	c += up.rgb * pow(max(y, 0.0), 6.0) * glow * 0.6;
	vec3 light_dir = normalize(vec3(-.35, .82, -.44));
	float halo = pow(max(0.,dot(EYEDIR,light_dir)), 5.);
	c += vec3(.09,.23,.27)*glow*halo;
	COLOR = c;
}
"""
	return s
