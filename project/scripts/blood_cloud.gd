extends CPUParticles3D
## Blood in the water from a fatal wound: a slow dark-red cloud that leaves the wounded part of the body, drifts
## up and thins out. It hangs on the unit's body, so it follows him; what it has let go stays where it was.

var part := 0

static func _speck() -> Texture2D:
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1))
	g.set_color(1, Color(1, 1, 1, 0))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(0.5, 0.0)
	t.width = 64
	t.height = 64
	return t

func _init() -> void:
	local_coords = false
	lifetime = 4.5
	amount = 28
	randomness = 0.6
	emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	emission_sphere_radius = 0.07
	direction = Vector3(0, 1, 0)
	spread = 85.0
	gravity = Vector3(0, 0.045, 0) # it rises a little in the water
	initial_velocity_min = 0.06
	initial_velocity_max = 0.22
	damping_min = 0.05
	damping_max = 0.12
	scale_amount_min = 0.6
	scale_amount_max = 1.2
	var grow := Curve.new()
	grow.add_point(Vector2(0.0, 0.25))
	grow.add_point(Vector2(0.35, 0.8))
	grow.add_point(Vector2(1.0, 2.2))
	scale_amount_curve = grow
	var fade := Gradient.new()
	fade.set_color(0, Color(0.42, 0.02, 0.03, 0.0))
	fade.add_point(0.12, Color(0.42, 0.02, 0.03, 0.42))
	fade.add_point(0.55, Color(0.34, 0.03, 0.05, 0.22))
	fade.set_color(fade.get_point_count() - 1, Color(0.28, 0.05, 0.08, 0.0))
	color_ramp = fade
	var quad := QuadMesh.new()
	quad.size = Vector2(0.34, 0.34)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.vertex_color_use_as_albedo = true
	mat.albedo_texture = _speck()
	mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	quad.material = mat
	mesh = quad

## More wounds, more blood.
func set_wounds(count: int) -> void:
	amount = clampi(12 + count * 10, 12, 60)
	emitting = count > 0

## The last of it thins out, then the node goes.
func stop() -> void:
	emitting = false
	get_tree().create_timer(lifetime + 0.2).timeout.connect(queue_free)
