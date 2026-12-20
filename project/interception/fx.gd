extends Node3D
## The fight's effects, all made here from plain meshes, lights and particles (nothing read from files), and all run
## on the fight's own clock: at 2x they play twice as fast, paused they stand still. An underwater blast is a white
## flash, a refracting shock shell racing out, a gas bubble that swells and collapses, then a column of bubbles rising
## and debris sinking; the USO's shot a charging glow, then a sonic pulse beam with rings along its line.

var speed := 1.0                 # the fight's time scale (0 paused)
var _live: Array = []            # {node, age, life, update: Callable(e, k)}
var _particles: Array = []       # every CPUParticles3D made here, their speed following the fight's
var _bubble_mat: Material
var _glow_shader: Shader
var _shell_shader: Shader
var _beam_shader: Shader
var _debris_mesh: Mesh

func _ready() -> void:
	_bubble_mat = _make_bubble_mat()
	_glow_shader = Shader.new()
	_glow_shader.code = """
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_back, fog_disabled;
uniform vec4 col : source_color = vec4(1.0);
uniform float energy = 1.0;
void fragment() {
	float f = pow(clamp(dot(NORMAL, VIEW), 0.0, 1.0), 1.6);
	ALBEDO = col.rgb * energy * f;
}
"""
	_shell_shader = Shader.new()
	_shell_shader.code = """
shader_type spatial;
render_mode unshaded, depth_draw_never, cull_back, blend_mix, fog_disabled;
uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap;
uniform float strength = 1.0;
uniform vec4 edge : source_color = vec4(0.8, 0.95, 1.0, 1.0);
void fragment() {
	float rim = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float shell = smoothstep(0.35, 0.95, rim) * (1.0 - smoothstep(0.95, 1.0, rim));
	vec2 off = NORMAL.xy * shell * 0.035 * strength;
	ALBEDO = textureLod(screen, SCREEN_UV - off, 0.0).rgb + edge.rgb * shell * 0.12 * strength;
	ALPHA = clamp(shell * 1.2, 0.0, 1.0) * strength;
}
"""
	_beam_shader = Shader.new()
	_beam_shader.code = """
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled;
uniform vec4 col : source_color = vec4(1.0);
uniform float energy = 1.0;
uniform float t = 0.0;
void fragment() {
	float across = 1.0 - abs(dot(NORMAL, VIEW));
	float core = pow(1.0 - across, 3.0);
	float pulse = 0.6 + 0.4 * sin(UV.y * 60.0 - t * 40.0);
	ALBEDO = col.rgb * energy * core * pulse;
}
"""
	var box := BoxMesh.new()
	box.size = Vector3(0.35, 0.12, 0.25)
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.32, 0.33, 0.35)
	m.metallic = 0.6
	m.roughness = 0.5
	box.material = m
	_debris_mesh = box

func _process(delta: float) -> void:
	var dt := delta * speed
	var keep: Array = []
	for e in _live:
		if not is_instance_valid(e.node):
			continue
		e.age += dt
		var k: float = clampf(e.age / e.life, 0.0, 1.0)
		e.update.call(e, k)
		if e.age >= e.life:
			e.node.queue_free()
		else:
			keep.append(e)
	_live = keep
	_particles = _particles.filter(func(p): return is_instance_valid(p))
	for p in _particles:
		(p as CPUParticles3D).speed_scale = speed

func clear() -> void:
	for e in _live:
		if is_instance_valid(e.node):
			e.node.queue_free()
	_live.clear()

func live_count() -> int:
	return _live.size()

## Something that changes over its life (k from 0 to 1) and goes when done.
func _run(node: Node3D, life: float, update: Callable) -> Dictionary:
	if node.get_parent() == null:
		add_child(node)
	var e := {"node": node, "age": 0.0, "life": maxf(life, 0.01), "update": update}
	_live.append(e)
	update.call(e, 0.0)
	return e

# ---- pieces ----

func flash(pos: Vector3, colour: Color, energy: float, radius: float, life: float) -> void:
	var l := OmniLight3D.new()
	l.light_color = colour
	l.omni_range = radius
	l.omni_attenuation = 1.2
	l.shadow_enabled = false
	l.position = pos
	_run(l, life, func(e, k): (e.node as OmniLight3D).light_energy = energy * pow(1.0 - k, 2.0))

func glow_ball(pos: Vector3, colour: Color, r0: float, r1: float, energy: float, life: float) -> MeshInstance3D:
	var mi := _glow_mesh(colour, energy)
	mi.position = pos
	_run(mi, life, func(e, k):
		var r := lerpf(r0, r1, 1.0 - pow(1.0 - k, 3.0))
		(e.node as Node3D).scale = Vector3.ONE * r
		((e.node as MeshInstance3D).material_override as ShaderMaterial).set_shader_parameter("energy", energy * pow(1.0 - k, 1.5)))
	return mi

func _glow_mesh(colour: Color, energy: float) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var sp := SphereMesh.new()
	sp.radius = 1.0
	sp.height = 2.0
	sp.radial_segments = 24
	sp.rings = 12
	mi.mesh = sp
	var mat := ShaderMaterial.new()
	mat.shader = _glow_shader
	mat.set_shader_parameter("col", colour)
	mat.set_shader_parameter("energy", energy)
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi

## A refracting shell racing out from a blast (the shock in the water), seen as a bending ring at its edge.
func shock_shell(pos: Vector3, radius: float, life: float, strength := 1.0) -> void:
	var mi := MeshInstance3D.new()
	var sp := SphereMesh.new()
	sp.radius = 1.0
	sp.height = 2.0
	mi.mesh = sp
	var mat := ShaderMaterial.new()
	mat.shader = _shell_shader
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position = pos
	_run(mi, life, func(e, k):
		(e.node as Node3D).scale = Vector3.ONE * maxf(0.1, radius * pow(k, 0.6))
		mat.set_shader_parameter("strength", strength * (1.0 - k)))

## A flat ring of light spreading in a plane (the shock seen edge-on, and the pulse beam's rings).
func ring(pos: Vector3, normal: Vector3, radius: float, colour: Color, life: float, energy := 2.0) -> void:
	var mi := MeshInstance3D.new()
	var tor := TorusMesh.new()
	tor.inner_radius = 0.92
	tor.outer_radius = 1.0
	tor.rings = 48
	tor.ring_segments = 6
	mi.mesh = tor
	var mat := ShaderMaterial.new()
	mat.shader = _glow_shader
	mat.set_shader_parameter("col", colour)
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position = pos
	var n := normal.normalized() if normal.length() > 0.01 else Vector3.UP
	mi.basis = _basis_up(n)
	_run(mi, life, func(e, k):
		var r := maxf(0.05, radius * (1.0 - pow(1.0 - k, 2.5)))
		var b := _basis_up(n)
		(e.node as Node3D).basis = Basis(b.x * r, b.y * (r * 0.4 + 0.2), b.z * r)
		mat.set_shader_parameter("energy", energy * (1.0 - k)))

static func _basis_up(n: Vector3) -> Basis:
	var side := n.cross(Vector3.RIGHT if absf(n.x) < 0.9 else Vector3.FORWARD).normalized()
	return Basis(side, n, side.cross(n).normalized() * -1.0).orthonormalized()

## Bubbles: a one-off burst (or a stream for `life` seconds when stream is true), rising and wobbling.
func bubbles(pos: Vector3, count: int, spread: float, life: float, size := 0.25, rise := 3.0, stream := false,
		parent: Node3D = null) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.amount = maxi(count, 1)
	p.lifetime = clampf(life, 0.3, 8.0)
	p.one_shot = not stream
	p.explosiveness = 0.0 if stream else 0.85
	p.local_coords = false
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = spread
	p.direction = Vector3.UP
	p.spread = 70.0
	p.initial_velocity_min = rise * 0.3
	p.initial_velocity_max = rise
	p.gravity = Vector3(0, rise * 0.6, 0)
	p.damping_min = 1.0
	p.damping_max = 2.5
	p.scale_amount_min = size * 0.4
	p.scale_amount_max = size
	var q := QuadMesh.new()
	q.size = Vector2.ONE
	q.material = _bubble_mat
	p.mesh = q
	var grad := Gradient.new()
	grad.set_color(0, Color(1, 1, 1, 0.9))
	grad.set_color(1, Color(1, 1, 1, 0))
	p.color_ramp = grad
	p.position = pos
	p.speed_scale = speed
	p.emitting = true
	_particles.append(p)
	if parent:
		parent.add_child(p)
		if not stream:
			_run(_holder(p), p.lifetime + 0.5, func(_e, _k): pass)
	else:
		add_child(p)
		if not stream:
			_run(p, p.lifetime + 0.5, func(_e, _k): pass)
	return p

## A node that frees the particles once they are done when they live under another node.
func _holder(p: Node) -> Node3D:
	var h := Node3D.new()
	add_child(h)
	h.tree_exiting.connect(func(): if is_instance_valid(p): p.queue_free())
	return h

## Pieces of plating flung out, slowing in the water and sinking.
func debris(pos: Vector3, count: int, speed_ := 12.0, colour := Color(0.35, 0.36, 0.38), life := 4.0, size := 1.0) -> void:
	var p := CPUParticles3D.new()
	p.amount = maxi(count, 1)
	p.lifetime = life
	p.one_shot = true
	p.explosiveness = 0.95
	p.local_coords = false
	p.direction = Vector3.UP
	p.spread = 180.0
	p.initial_velocity_min = speed_ * 0.3
	p.initial_velocity_max = speed_
	p.gravity = Vector3(0, -2.0, 0)
	p.damping_min = 3.0
	p.damping_max = 6.0
	p.angular_velocity_min = -300.0
	p.angular_velocity_max = 300.0
	p.particle_flag_rotate_y = true
	p.scale_amount_min = 0.5 * size
	p.scale_amount_max = 1.8 * size
	p.mesh = _debris_mesh
	p.color = colour
	p.position = pos
	p.speed_scale = speed
	p.emitting = true
	_particles.append(p)
	_run(p, life + 0.3, func(_e, _k): pass)

## A dark cloud (smoke-dark water, silt) that spreads and thins.
func murk(pos: Vector3, radius: float, colour: Color, life: float) -> void:
	var p := CPUParticles3D.new()
	p.amount = 18
	p.lifetime = life
	p.one_shot = true
	p.explosiveness = 0.9
	p.local_coords = false
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = radius * 0.3
	p.spread = 180.0
	p.initial_velocity_min = radius * 0.2
	p.initial_velocity_max = radius * 0.6
	p.damping_min = 1.0
	p.damping_max = 2.0
	p.gravity = Vector3(0, 0.3, 0)
	p.scale_amount_min = radius * 0.6
	p.scale_amount_max = radius * 1.2
	var q := QuadMesh.new()
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.vertex_color_use_as_albedo = true
	mat.albedo_texture = _soft_dot()
	q.material = mat
	p.mesh = q
	var grad := Gradient.new()
	grad.set_color(0, Color(colour.r, colour.g, colour.b, colour.a))
	grad.set_color(1, Color(colour.r, colour.g, colour.b, 0))
	p.color_ramp = grad
	p.position = pos
	p.speed_scale = speed
	p.emitting = true
	_particles.append(p)
	add_child(p)
	_run(p, life + 0.3, func(_e, _k): pass)

## A torpedo's blast: flash, shock shell and ring, the gas bubble swelling and collapsing, debris, rising bubbles.
func blast(pos: Vector3, size := 1.0, hull_colour := Color(0.3, 0.32, 0.34), debris_count := 24) -> void:
	flash(pos, Color(1.0, 0.85, 0.6), 40.0 * size, 60.0 * size, 0.8)
	glow_ball(pos, Color(1.0, 0.9, 0.7), 0.5 * size, 4.0 * size, 6.0, 0.35)
	shock_shell(pos, 40.0 * size, 0.7)
	ring(pos, Vector3.UP, 22.0 * size, Color(0.7, 0.9, 1.0), 0.6, 1.5)
	# the gas bubble: out to its full size and back (a blast's bubble pulse), glassy at its edge
	var bub := _glow_mesh(Color(0.6, 0.8, 0.9), 0.8)
	bub.position = pos
	_run(bub, 1.1, func(e, k):
		var r := 6.0 * size * sin(PI * minf(k * 1.1, 1.0))
		(e.node as Node3D).scale = Vector3.ONE * maxf(0.05, r)
		((e.node as MeshInstance3D).material_override as ShaderMaterial).set_shader_parameter("energy", 0.6 * (1.0 - k)))
	debris(pos, debris_count, 14.0 * size, hull_colour, 5.0, size)
	bubbles(pos, 60, 2.5 * size, 5.0, 0.45 * size, 5.0)
	murk(pos, 7.0 * size, Color(0.08, 0.1, 0.1, 0.55), 6.0)

## The USO's shot: a sonic pulse beam from `a` to `b`, rings racing along it, a shudder where it lands.
func pulse_beam(a: Vector3, b: Vector3, colour: Color, hit: bool) -> void:
	var dist := a.distance_to(b)
	if dist < 0.5:
		return
	var mi := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.6
	cyl.bottom_radius = 0.6
	cyl.height = 1.0
	cyl.radial_segments = 12
	cyl.rings = 1
	mi.mesh = cyl
	var mat := ShaderMaterial.new()
	mat.shader = _beam_shader
	mat.set_shader_parameter("col", colour)
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var dir := (b - a) / dist
	var bas := _basis_up(dir)
	mi.position = (a + b) * 0.5
	_run(mi, 0.45, func(e, k):
		var w: float = 1.0 + k * 2.5
		(e.node as Node3D).basis = Basis(bas.x * w, bas.y * dist, bas.z * w)
		mat.set_shader_parameter("energy", 4.0 * (1.0 - k) * (1.0 - k))
		mat.set_shader_parameter("t", e.age))
	var n := int(clampf(dist / 12.0, 3, 14))
	for i in n:
		var at := a.lerp(b, (i + 0.5) / n)
		var r_ := ring.bind(at, dir, 3.5, colour, 0.5, 2.5)
		_later(0.25 * float(i) / n, r_)
	flash(a, colour, 18.0, 40.0, 0.35)
	_later(0.25, func():
		flash(b, colour, 25.0 if hit else 10.0, 35.0, 0.5)
		shock_shell(b, 14.0, 0.45, 0.8)
		if hit:
			bubbles(b, 30, 1.5, 3.0, 0.3, 3.0))

## Calls f after `delay` seconds of fight time.
func _later(delay: float, f: Callable) -> void:
	var n := Node3D.new()
	_run(n, delay, func(e, k):
		if k >= 1.0 and not e.has("done"):
			e.done = true
			f.call())

## The glow building on the USO's weapon face over its charge: returns the node to move with the sub.
func charge_glow(colour: Color) -> MeshInstance3D:
	var mi := _glow_mesh(colour, 0.0)
	mi.scale = Vector3.ONE * 0.1
	var l := OmniLight3D.new()
	l.name = "Light"
	l.light_color = colour
	l.omni_range = 18.0
	l.light_energy = 0.0
	mi.add_child(l)
	add_child(mi)
	return mi

## Sets a charge glow's build-up: k 0 (nothing) to 1 (about to fire), flickering as it grows.
static func set_charge(mi: MeshInstance3D, k: float, t: float) -> void:
	var flick := 0.85 + 0.15 * sin(t * 47.0)
	mi.scale = Vector3.ONE * maxf(0.05, (0.6 + 3.4 * k) * flick)
	(mi.material_override as ShaderMaterial).set_shader_parameter("energy", 1.0 + 7.0 * k * k * flick)
	(mi.get_node("Light") as OmniLight3D).light_energy = 12.0 * k * k * flick
	mi.visible = k > 0.0

static func _soft_dot() -> Texture2D:
	var g := GradientTexture2D.new()
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(1.0, 0.5)
	var grad := Gradient.new()
	grad.set_color(0, Color(1, 1, 1, 1))
	grad.set_color(1, Color(1, 1, 1, 0))
	g.gradient = grad
	g.width = 64
	g.height = 64
	return g

func _make_bubble_mat() -> Material:
	var mat := ShaderMaterial.new()
	var s := Shader.new()
	s.code = """
shader_type spatial;
render_mode unshaded, depth_draw_never, blend_mix, cull_disabled;
void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	MODELVIEW_MATRIX = MODELVIEW_MATRIX * mat4(vec4(length(MODEL_MATRIX[0].xyz), 0.0, 0.0, 0.0), vec4(0.0, length(MODEL_MATRIX[1].xyz), 0.0, 0.0), vec4(0.0, 0.0, length(MODEL_MATRIX[2].xyz), 0.0), vec4(0.0, 0.0, 0.0, 1.0));
}
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	if (r > 1.0) discard;
	float rim = smoothstep(0.65, 0.95, r) * (1.0 - smoothstep(0.95, 1.0, r));
	float spec = smoothstep(0.25, 0.0, length(p - vec2(-0.35, -0.35)));
	ALBEDO = vec3(0.85, 0.95, 1.0) * (rim + spec) * COLOR.rgb;
	ALPHA = clamp(rim * 0.8 + spec, 0.0, 1.0) * COLOR.a;
}
"""
	mat.shader = s
	return mat
