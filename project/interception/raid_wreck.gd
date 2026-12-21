extends Node3D
## The attacker's live map is grouped into small mesh cells on each deck.
## Keep most decks together. Some outer roof panels tear off independently.
var bed := -.06
var rate := 1.0
var at_bottom := false
var open_water := false
const CELL := 10.0
var pieces: Array[RigidBody3D] = []
var extents: Array[AABB] = []
var contacts := 0
var age := 0.0
var last_sound := -1.0
var center := Vector3.ZERO
var fx
signal landed(strength: float)

func _solid(parent: Node3D, at: Vector3, size: Vector3) -> void:
	var shape := BoxShape3D.new()
	shape.size = size
	var collision := CollisionShape3D.new()
	collision.shape = shape
	collision.position = at
	parent.add_child(collision)

func prepare(world, effects) -> void:
	fx = effects
	# Extend the base's level sand apron beyond the orbit so the visible
	# vertex displacement and the actual collision plane agree at impact.
	var floor_mat: ShaderMaterial = world.get_node("SeaFloor").material_override
	floor_mat.set_shader_parameter("base_min", Vector2(-88,-88))
	floor_mat.set_shader_parameter("base_max", Vector2(148,148))
	var ground := StaticBody3D.new()
	add_child(ground)
	_solid(ground, Vector3(30, bed - 2.0, 30), Vector3(240,4,240))
	for room in world.rooms:
		var span: float = CELL * room.size - .45
		_solid(ground, room.center + Vector3.UP * room.height * .5, Vector3(span,room.height,span))
	for rock in world.get_node("Rocks").get_children():
		var radius: Vector3 = rock.scale
		if radius.y < .65:
			continue
		var shape := SphereShape3D.new()
		shape.radius = radius.y * .83
		var collision := CollisionShape3D.new()
		collision.shape = shape
		collision.position = rock.position
		ground.add_child(collision)

func prepare_ocean(effects, floor_height: float) -> void:
	fx = effects
	open_water = true
	bed = floor_height
	var ground := StaticBody3D.new()
	add_child(ground)
	_solid(ground, Vector3(0, bed - 2, 0), Vector3(480,4,480))

# Cut past the long descent together, preserving the relative positions,
# velocities and rotation of all pieces. The arena depth stays unchanged.
func cut_to_bottom() -> void:
	var clearance := 16.0
	for i in pieces.size():
		var box: AABB = pieces[i].global_transform * extents[i]
		clearance = maxf(clearance, center.y - box.position.y + 7.0)
	var shift := Vector3.UP * (bed + clearance - center.y)
	center += shift
	for body in pieces:
		body.global_position += shift
	at_bottom = true

func set_rate(value: float) -> void:
	if value == rate:
		return
	for body in pieces:
		if value == 0.0:
			body.set_meta("v", body.linear_velocity / rate)
			body.set_meta("spin", body.angular_velocity / rate)
			body.freeze = true
		else:
			var velocity: Vector3 = body.get_meta("v") if rate == 0 else body.linear_velocity / rate
			var spin: Vector3 = body.get_meta("spin") if rate == 0 else body.angular_velocity / rate
			body.freeze = false
			body.linear_velocity = velocity * value
			body.angular_velocity = spin * value
		var ratio := maxf(value,1.0) / maxf(rate,1.0)
		body.gravity_scale *= ratio * ratio
		body.angular_damp *= ratio
		body.linear_damp *= ratio
	rate = value

func fracture(target, rig: Node3D, origin: Vector3) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 146
	center = rig.position
	var radial := (center - origin) * Vector3(1,0,1)
	var drift := radial.normalized() * 10.0 - rig.basis.z * 7.5
	if open_water:
		drift = -rig.basis.z * 3.5
	var groups := {}
	# Match the native target's cell layout. The last row can be narrower.
	var dims: Vector3i = target.node.get_map_size()
	var width := maxi(5, ceili(maxi(dims.x,dims.y) / 4.0))
	var per_level := ceili(float(dims.x)/width) * ceili(float(dims.y)/width)
	for m in target.meshes():
		if not m.mesh or not m.visible or m.get_parent() != target.node.get_node("Hull"):
			continue
		var id := int(m.name.get_slice("_",1))
		var key := id % per_level
		if not m.name.begins_with("Cell_") or (id / per_level == dims.z-1 and key % 5 == 1):
			key = -m.get_instance_id()
		if not groups.has(key):
			groups[key] = []
		groups[key].append(m)
	for group in groups.values():
		var bounds: AABB = group.front().get_aabb()
		for m in group:
			bounds = bounds.merge(m.get_aabb())
		var xf: Transform3D = group.front().global_transform
		var size := bounds.size * xf.basis.get_scale().abs()
		var pivot := xf * bounds.get_center()
		var body := RigidBody3D.new()
		body.transform = Transform3D(xf.basis.orthonormalized(), pivot)
		body.mass = clampf(size.x * size.z * size.y, 2, 180)
		body.continuous_cd = true
		body.gravity_scale = rng.randf_range(.56, .8)
		body.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
		body.linear_damp = rng.randf_range(.77, 1.07)
		body.angular_damp = .49
		body.physics_material_override = PhysicsMaterial.new()
		body.physics_material_override.friction = .88
		body.physics_material_override.bounce = .065
		var spread := (pivot - center).normalized()
		body.linear_velocity = drift + spread * rng.randf_range(3.5,7.4) + Vector3.UP * rng.randf_range(-1.8,3.0)
		body.angular_velocity = Vector3(rng.randf_range(-1.2,1.2),rng.randf_range(-.4,.4),rng.randf_range(-1.25,1.25))
		body.contact_monitor = true
		body.max_contacts_reported = 6
		body.body_entered.connect(_contact.bind(body))
		_solid(body, Vector3.ZERO, (size - Vector3(.09,.025,.09)).max(Vector3(.18,.16,.18)))
		add_child(body)
		pieces.append(body)
		extents.append(AABB(-size * .5, size))
		for m in group:
			var fragment := MeshInstance3D.new()
			fragment.mesh = m.mesh
			fragment.material_override = m.material_override
			fragment.transform = body.global_transform.affine_inverse() * m.global_transform
			body.add_child(fragment)
	if not pieces.is_empty():
		target.node.visible = false

func _contact(other: Node, piece: RigidBody3D) -> void:
	if not other is StaticBody3D or piece.has_meta("grounded"):
		return
	piece.set_meta("grounded",true)
	contacts += 1
	var at := piece.position
	at.y = maxf(bed+.15, at.y - 1.1)
	fx.murk(at, 6.1, Color(.34,.44,.39,.74), 3.15)
	fx.bubbles(at, 21, 1.4, 2.0, .17, 3.0)
	if age - last_sound > .39:
		last_sound = age
		landed.emit(clampf(piece.mass / 100.0, .3, 1.0))

func follow(dt: float) -> bool:
	age += dt
	var total := Vector3.ZERO
	var moving := false
	for i in pieces.size():
		var body := pieces[i]
		# A solver permits slight overlap during a hard landing. Keep the
		# displayed plating above the sand even on those contact frames.
		var box: AABB = body.global_transform * extents[i]
		var lift := maxf(0.0, bed - box.position.y)
		var previous: float = body.get_meta("lift", 0.0)
		if lift > 0.0 or previous > 0.0:
			# Undo the preceding frame's correction in the original local axes.
			var old: Vector3 = body.get_meta("offset",Vector3.ZERO)
			var shift := body.basis.inverse() * Vector3.UP * lift
			for mesh in body.get_children():
				if mesh is MeshInstance3D:
					mesh.position += shift - old
			body.set_meta("offset",shift)
			body.set_meta("lift",lift)
		total += body.position
		if body.linear_velocity.length_squared() > .32 or body.angular_velocity.length_squared() > .15:
			moving = true
	if pieces.is_empty():
		return true
	center = total / pieces.size()
	return contacts > 0 and not moving
