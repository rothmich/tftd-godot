class_name ShotEffects
extends Node3D
## Draws shots in flight, their trails and what happens where they strike, one look per kind of shot.
## The looks follow the original's sprites: red gauss bolts, lime-green sonic pulses with a teal trail, harpoon bolts
## with fire and gas, the Deep One's green gob, torpedoes that swim along their waypoints and blow up; cyan rings where energy strikes, yellow sparks for bolts, a star for claws.
##
## play() takes the dictionary of TftdMapNode's shot_fired signal. Everything removes itself.

enum Shot { NONE, GAUSS, SONIC, HARPOON, ACID, CLAW, TORPEDO } # as tftd::Shot in weapon_types.h

const GLOW := preload("res://shaders/fx_glow.gdshader")
const BUBBLE := preload("res://shaders/fx_bubble.gdshader")

const LOOKS := {
	Shot.GAUSS: {
		"core": Color(1.0, 0.92, 0.45), "hull": Color(1.0, 0.10, 0.04), "trail": Color(1.0, 0.07, 0.03),
		"light": Color(1.0, 0.25, 0.12), "length": 0.62, "radius": 0.050, "halo": 0.50, "tail": 3.0, "width": 0.085, "bubbles": 2.2},
	Shot.SONIC: {
		"core": Color(0.92, 1.0, 0.55), "hull": Color(0.45, 1.0, 0.08), "trail": Color(0.10, 0.62, 0.42),
		"light": Color(0.50, 1.0, 0.25), "length": 0.34, "radius": 0.095, "halo": 0.72, "tail": 2.4, "width": 0.11, "bubbles": 2.0},
	Shot.HARPOON: {
		"core": Color(1.0, 0.85, 0.35), "hull": Color(1.0, 0.45, 0.06), "trail": Color(0.55, 0.60, 0.66),
		"light": Color(1.0, 0.62, 0.25), "length": 0.0, "radius": 0.0, "halo": 0.34, "tail": 1.5, "width": 0.10, "bubbles": 6.0},
	Shot.ACID: {
		"core": Color(0.80, 1.0, 0.35), "hull": Color(0.25, 0.85, 0.05), "trail": Color(0.16, 0.52, 0.05),
		"light": Color(0.40, 1.0, 0.15), "length": 0.0, "radius": 0.13, "halo": 0.55, "tail": 1.4, "width": 0.13, "bubbles": 0.0},
	Shot.TORPEDO: {
		"core": Color(1.0, 0.90, 0.55), "hull": Color(1.0, 0.42, 0.08), "trail": Color(0.42, 0.56, 0.62),
		"light": Color(1.0, 0.60, 0.25), "length": 0.0, "radius": 0.0, "halo": 0.42, "tail": 2.6, "width": 0.13, "bubbles": 9.0},
}

static var _meshes := {}

var _flights: Array[Dictionary] = []
var _bursts: Array[Dictionary] = []
var _blows: Array[Dictionary] = [] # strikes by hand, followed on the striker's blade until they are over


var battlefield: TftdMapNode
var _faults := {}
var _scan_time := 0.0
var _fx_rng := RandomNumberGenerator.new()
var _scars: Array[MeshInstance3D] = []
var _scar_meshes := {}


# Damage is resolved when a shot is fired. Show the electrical fault only after impact.
func _check_platforms(delta: float) -> void:
	_scan_time -= delta
	if _scan_time > 0.0 or not is_instance_valid(battlefield) or is_flying():
		return
	_scan_time = 0.15
	for unit in battlefield.get_units():
		if not unit.is_alive() or not unit.get_type_key().begins_with("TANK01"):
			continue
		var hp: int = unit.get_health()
		var id: int = unit.get_instance_id()
		if hp >= unit.get_max_health():
			_faults.erase(id)
			continue
		var state: Dictionary = _faults.get(id, {"hp": hp, "wait": 0.0})
		state.wait -= _scan_time
		if state.hp <= hp and state.wait > 0.0:
			continue
		var severity: float = 1.0 - float(hp) / unit.get_max_health()
		_faults[id] = {"hp": hp, "wait": _fx_rng.randf_range(0.8, 1.3) * lerpf(4.0, 1.1, severity)}
		var pivot := unit.get_node_or_null("BodyPivot") as Node3D
		if not pivot or not pivot.is_visible_in_tree():
			continue
		var side := -1.0 if _fx_rng.randf() < 0.5 else 1.0
		var outward := pivot.global_basis.x.normalized() * side
		var at: Vector3 = pivot.global_position + outward * 1.25 + Vector3.UP * 1.68
		var specks := []
		for i in 3 + int(4 * severity):
			var v := outward * _fx_rng.randf_range(0.8, 3.6) + Vector3.UP * _fx_rng.randf_range(1.2, 4.0)
			v += pivot.global_basis.z.normalized() * _fx_rng.randf_range(-2.4, 2.4)
			specks.append({"p": at, "v": v, "life": _fx_rng.randf_range(0.14, 0.32), "size": 0.062})
		_add_cloud(specks, _ball(), _glow_material(Color.WHITE, Color(1, 0.53, 0.1), 0), 19.0, 1.7, false)
		_flash(at, Color(0.52, 0.83, 1.0), 2.0, 1.85, 0.105)


# Use the struck model's own triangles. The collision voxels can be offset from the
# rendered surface, particularly on bevelled walls and slopes.
func _leave_scar(f: Dictionary) -> void:
	if not is_instance_valid(f.get("surface")):
		return
	var surface := f.surface as MeshInstance3D
	if not surface.is_inside_tree() or not surface.is_visible_in_tree() or not surface.mesh:
		return
	var dir: Vector3 = (f.to - f.path[-2]).normalized()
	var triangles := surface.mesh.generate_triangle_mesh()
	if not triangles:
		return
	var hit := triangles.intersect_segment(surface.to_local(f.to - dir * 0.85), surface.to_local(f.to + dir * 0.85))
	if hit.is_empty():
		return
	var normal: Vector3 = (surface.global_basis.inverse().transposed() * hit.normal).normalized()
	if normal.dot(dir) > 0.0:
		normal = -normal
	var mark := MeshInstance3D.new()
	mark.name = "ImpactScar"
	mark.mesh = _scar_mesh(f.kind == Shot.SONIC or f.kind == Shot.ACID)
	mark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	surface.add_child(mark)
	var up := Vector3.RIGHT if absf(normal.y) > 0.95 else Vector3.UP
	var axes := Basis.looking_at(-normal, up).rotated(normal, _fx_rng.randf() * TAU)
	mark.global_transform = Transform3D(axes, surface.to_global(hit.position) + normal * 0.009)
	_scars.append(mark)
	if _scars.size() > 96:
		var oldest: MeshInstance3D = _scars.pop_front()
		if is_instance_valid(oldest):
			oldest.queue_free()


func _scar_mesh(burn: bool) -> QuadMesh:
	if _scar_meshes.has(burn):
		return _scar_meshes[burn]
	var image := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			var p := (Vector2(x, y) - Vector2(31.5, 31.5)) / 32.0
			var a := p.angle()
			var r := p.length() * (1.0 + 0.09 * sin(7*a) + 0.06 * cos(13*a) + _fx_rng.randf_range(-0.09, 0.09))
			var c := Color(0.075, 0.044, 0.027, 0.82 * (1.0 - smoothstep(0.16, 0.96, r)))
			if r < 0.29:
				c = Color(0.019, 0.014, 0.014, 0.96)
			elif not burn and r < 0.43:
				c = Color(0.61, 0.55, 0.46, 0.94) if p.y > 0 else Color(0.16, 0.12, 0.095, 0.91)
			image.set_pixel(x, y, c)
	image.generate_mipmaps()
	var mat := StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_texture = ImageTexture.create_from_image(image)
	mat.roughness = 1.0
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * (0.66 if burn else 0.44)
	quad.material = mat
	_scar_meshes[burn] = quad
	return quad


const FIRE_SHADER := preload("res://shaders/tactical_fire.gdshader")
var _flames := {}
var _drone_marks := {}


func _update_drone_marks() -> void:
	var trail: Dictionary = battlefield.get_meta("drone_trail", {})
	for tile in _drone_marks.keys():
		if not trail.has(tile) or battlefield.get_tile_parts_xyz(tile).x != trail[tile]:
			_drone_marks[tile].queue_free()
			_drone_marks.erase(tile)
	for tile in trail:
		var seen: bool = tile.z <= battlefield.get_visible_level() and battlefield.get_tile_fog(tile) != 0
		if _drone_marks.has(tile):
			_drone_marks[tile].visible = seen
		elif seen and battlefield.get_tile_parts_xyz(tile).x == trail[tile]:
			var mark := MeshInstance3D.new()
			mark.name = "DroneScorch"
			mark.mesh = _scar_mesh(true)
			mark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mark)
			mark.global_position = battlefield.unit_world_pos(tile) + Vector3.UP * 0.014
			mark.rotation = Vector3(-PI/2, sin(tile.x * 17.4 + tile.y * 3.5) * PI, 0)
			mark.scale = Vector3(2.15, 1.55, 1)
			_drone_marks[tile] = mark

var _fire_clock := 0.0
var _fire_poll := 0.0
var _flame_meshes := {}


func _fire_sprite(small: bool, wet: bool) -> MeshInstance3D:
	var key := int(small) + 2 * int(wet)
	if not _flame_meshes.has(key):
		var mat := ShaderMaterial.new()
		mat.shader = FIRE_SHADER
		mat.set_shader_parameter("submerged", wet)
		var quad := QuadMesh.new()
		quad.material = mat
		quad.size = Vector2(0.85, 1.2) if small else Vector2(2.12, 2.35)
		_flame_meshes[key] = quad
	var node := MeshInstance3D.new()
	node.mesh = _flame_meshes[key]
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.extra_cull_margin = 1.0
	return node


func _update_fire(delta: float) -> void:
	if not is_instance_valid(battlefield):
		return
	_fire_clock += delta
	_fire_poll -= delta
	for flame in _flames.values():
		if is_instance_valid(flame) and flame.has_node("Glow"):
			flame.get_node("Glow").light_energy = 1.65 + 0.38*sin(_fire_clock*13.0 + flame.position.x) + 0.22*sin(_fire_clock*22.8 + flame.position.z)
	if _fire_poll > 0.0 or is_flying():
		return
	_fire_poll = 0.1
	_update_drone_marks()
	_update_smoke()
	var fires := battlefield.fire_tiles()
	var wet: bool = battlefield.get("depth") != 0
	var visible := {}
	var lights := 0
	var cam := get_viewport().get_camera_3d()
	for tile in fires:
		if tile.z > battlefield.get_visible_level() or battlefield.get_tile_fog(tile) != 255:
			continue
		# A fixed offset per tile breaks up rows without shifting on camera moves.
		var seed_xy := Vector2(sin(tile.x * 18.41 + tile.y * 3.75), cos(tile.y * 7.79 + tile.x * 2.67))
		var pos := battlefield.unit_world_pos(tile) + Vector3(seed_xy.x * 0.36, 1.16, seed_xy.y * 0.36)
		if cam and not cam.is_position_in_frustum(pos):
			continue
		if not _flames.has(tile):
			var sprite := _fire_sprite(false, wet)
			add_child(sprite)
			_flames[tile] = sprite
		var flame: MeshInstance3D = _flames[tile]
		flame.global_position = pos
		visible[tile] = true
		if lights < 8:
			if not flame.has_node("Glow"):
				var lamp := _lamp(Color(0.3,1.0,0.74) if wet else Color(1.0,0.39,0.085), 3.25)
				lamp.name = "Glow"
				lamp.reparent(flame, false)
				lamp.position.y = -0.45
			lights += 1
		elif flame.has_node("Glow"):
			flame.get_node("Glow").queue_free()
	for u in battlefield.get_units():
		if not u.is_alive() or int(u.get_meta("burn_rounds", 0)) <= 0 or not u.is_visible_in_tree():
			continue
		var id: int = u.get_instance_id()
		if not _flames.has(id) or not is_instance_valid(_flames[id]):
			var small := _fire_sprite(true, wet)
			u.add_child(small)
			small.position = Vector3(0.23, 0.92, 0.12)
			_flames[id] = small
		visible[id] = true
	for key in _flames.keys():
		if not visible.has(key):
			if is_instance_valid(_flames[key]):
				_flames[key].queue_free()
			_flames.erase(key)


func _ready() -> void: # what takes long is made before the first shot
	_harpoon().free()
	_torpedo().free()
	_solid("dirt", Color(0.20, 0.17, 0.14), 0.0, 1.0)
	_glow_material(Color.WHITE, Color.WHITE, 0)


func _drone_burst(event: Dictionary) -> void:
	if not is_instance_valid(battlefield) or not is_inside_tree():
		return
	var at: Vector3 = event.world
	battlefield.play_sound(29, at)
	if event.tile.z > battlefield.get_visible_level() or battlefield.get_tile_fog(event.tile) == 0:
		return
	var wet: bool = battlefield.get("depth") != 0
	_explode(at, wet)
	_flash(at, Color(0.48, 0.84, 1), 5.0, 3.5, 0.14)
	var metal := _solid("drone_metal", Color(0.24, 0.34, 0.38), 0.81, 0.32)
	var chips := []
	for i in 24:
		var angle := _fx_rng.randf_range(0, TAU)
		var v := Vector3(cos(angle), 0, sin(angle)) * _fx_rng.randf_range(2.5, 9.0)
		v.y = _fx_rng.randf_range(1.0, 6.2)
		chips.append({"p": at, "v": v, "life": _fx_rng.randf_range(0.54, 1.05),
			"size": _fx_rng.randf_range(0.055, 0.135), "spin": angle})
	var plate := BoxMesh.new()
	plate.size = Vector3(1.6, 0.34, 0.9)
	_add_cloud(chips, plate, metal, 15.0, 2.4 if wet else 0.95, false)


func play(result: Dictionary) -> void:
	for event in result.get("drone_blasts", []):
		get_tree().create_timer(event.delay, false).timeout.connect(_drone_burst.bind(event))
	var kind: int = result.get("shot", Shot.NONE)
	var from: Vector3 = result.get("start_world", Vector3.ZERO)
	var to: Vector3 = result.get("end_world", Vector3.ZERO)
	var struck: bool = result.get("hit_type", 0) != 0
	if result.get("melee", false) and result.has("strike"):
		_begin_blow(result, kind, from, to, struck)
		return
	if kind == Shot.CLAW:
		if struck:
			get_tree().create_timer(result.get("flight_time", 0.1), false).timeout.connect(_strike.bind(kind, to, to - from, false))
		return
	if not LOOKS.has(kind) or from.distance_to(to) < 0.05:
		return
	_launch(kind, result.get("path", PackedVector3Array([from, to])), result.get("flight_time", 0.2), struck, result.get("underwater", true))

	if battlefield and result.has("hit_part") and not result.get("destroyed", false):
		_flights[-1].surface = battlefield.get_terrain_instance(result.hit_tile, result.hit_part)

# A grenade or a charge going off where it lies.
func explosion(at: Vector3, wet := true) -> void:
	_explode(at, wet)


func is_busy() -> bool:
	return not _flights.is_empty() or not _bursts.is_empty() or not _blows.is_empty()


func is_flying() -> bool:
	return not _flights.is_empty() or _blows.any(func(b: Dictionary) -> bool: return not b.landed)


# path: from the muzzle over the waypoints, if there are any, to where it strikes.
func _launch(kind: int, path: PackedVector3Array, time: float, struck: bool, wet: bool) -> void:
	var from := path[0]
	var to := path[-1]
	var marks := PackedFloat32Array([0.0]) # how far along it the points of the path are
	for i in range(1, path.size()):
		marks.append(marks[-1] + maxf(path[i].distance_to(path[i - 1]), 0.001))
	var look: Dictionary = LOOKS[kind]
	var head := Node3D.new()
	add_child(head)
	head.global_position = from
	match kind:
		Shot.GAUSS:
			head.add_child(_glow_mesh(_capsule(), look.core, look.hull, Vector3(look.radius, look.radius, look.length) * 2.0))
		Shot.SONIC:
			head.add_child(_glow_mesh(_ball(), look.core, look.hull, Vector3(1.0, 1.0, 1.9) * look.radius * 2.0))
			for i in 3: # rings running ahead of one another, like a pulse of sound
				var ring := _glow_mesh(_ring(), look.hull, look.hull, Vector3.ONE * (0.26 - 0.05 * i))
				ring.position.z = 0.16 + 0.17 * i
				ring.set_instance_shader_parameter("strength", 1.5 - 0.4 * i)
				ring.name = "Ring%d" % i
				head.add_child(ring)
		Shot.HARPOON:
			head.add_child(_harpoon())
			var fire := _glow_mesh(_ball(), look.core, look.hull, Vector3(0.10, 0.10, 0.34))
			fire.position.z = 0.36
			head.add_child(fire)
		Shot.ACID:
			for i in 3:
				var gob := _glow_mesh(_ball(), look.core, look.hull, Vector3.ONE * look.radius * (2.0 - 0.55 * i))
				gob.position = Vector3(0.05 * sin(i * 2.1), 0.05 * cos(i * 2.1), 0.15 * i)
				head.add_child(gob)
		Shot.TORPEDO:
			head.add_child(_torpedo())
			var jet := _glow_mesh(_ball(), look.core, look.hull, Vector3(0.10, 0.10, 0.40))
			jet.position.z = 0.52
			head.add_child(jet)
	var halo := _halo(look.light, look.halo)
	head.add_child(halo)
	var lamp := OmniLight3D.new()
	lamp.light_color = look.light
	lamp.light_energy = 2.2
	lamp.omni_range = 5.0
	head.add_child(lamp)

	var ribbon := MeshInstance3D.new()
	ribbon.mesh = ImmediateMesh.new()
	ribbon.material_override = _glow_material(look.trail, look.trail, 2)
	ribbon.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ribbon.extra_cull_margin = 100.0
	ribbon.top_level = true # its points are in world space
	add_child(ribbon)
	ribbon.global_transform = Transform3D.IDENTITY

	var apex := clampf(from.distance_to(to) * 0.25, 0.3, 3.5) if kind == Shot.ACID else 0.0
	_flights.append({"kind": kind, "look": look, "from": from, "to": to, "path": path, "marks": marks, "apex": apex, "time": maxf(time, 0.03), "clock": 0.0,
		"head": head, "ribbon": ribbon, "struck": struck, "wet": wet, "landed": false, "bubbled": 0.0})
	_muzzle(kind, look, from, (path[1] - from).normalized(), wet)


func _process(delta: float) -> void:
	_update_fire(delta)
	_check_platforms(delta)
	for i in range(_flights.size() - 1, -1, -1):
		if not _fly(_flights[i], delta):
			_flights.remove_at(i)
	for i in range(_blows.size() - 1, -1, -1):
		if not _follow_blow(_blows[i], delta):
			_blows.remove_at(i)
	for i in range(_bursts.size() - 1, -1, -1):
		if not _drift(_bursts[i], delta):
			_bursts[i].node.queue_free()
			_bursts.remove_at(i)


static func _at(f: Dictionary, t: float) -> Vector3:
	var marks: PackedFloat32Array = f.marks
	var s := t * marks[-1]
	var i := 1
	while i < marks.size() - 1 and s > marks[i]:
		i += 1
	var p: Vector3 = f.path[i - 1].lerp(f.path[i], (s - marks[i - 1]) / (marks[i] - marks[i - 1]))
	return p + Vector3.UP * 4.0 * f.apex * t * (1.0 - t)


func _fly(f: Dictionary, delta: float) -> bool:
	f.clock += delta
	var look: Dictionary = f.look
	var t: float = minf(f.clock / f.time, 1.0)
	var here := _at(f, t)
	var length: float = maxf(f.marks[-1], 0.1)
	if not f.landed:
		var ahead := _at(f, minf(t + 0.02, 1.0)) - _at(f, maxf(t - 0.02, 0.0))
		f.head.global_position = here
		if ahead.length() > 0.001:
			f.head.look_at(here + ahead, Vector3.RIGHT if absf(ahead.normalized().y) > 0.98 else Vector3.UP)
		if f.kind == Shot.SONIC:
			for i in 3:
				f.head.get_node("Ring%d" % i).scale = Vector3.ONE * (0.15 + 0.20 * fposmod(f.clock * 9.0 + i / 3.0, 1.0)) * 1.4
		elif f.kind == Shot.ACID:
			f.head.scale = Vector3(1.0 + 0.14 * sin(f.clock * 31.0), 1.0 - 0.14 * sin(f.clock * 31.0), 1.0 + 0.1 * cos(f.clock * 23.0))
		while f.wet and look.bubbles > 0.0 and f.bubbled < t * length:
			f.bubbled += 1.0 / look.bubbles
			_bubble(_at(f, minf(f.bubbled / length, t)), f.kind == Shot.HARPOON or f.kind == Shot.TORPEDO)
		if t >= 1.0:
			f.landed = true
			f.head.queue_free()
			if f.struck:
				if f.has("surface"):
					_leave_scar(f)
				_strike(f.kind, f.to, f.to - f.path[-2], f.wet)
	# The tail runs on into the point of impact.
	var tail_t: float = t - look.tail / length
	if f.landed:
		tail_t += (f.clock - f.time) / f.time * maxf(1.0, look.tail / length)
	tail_t = maxf(tail_t, 0.0)
	_draw_ribbon(f, tail_t, t)
	if f.landed and (tail_t >= 1.0 or f.clock > f.time + 0.5):
		f.ribbon.queue_free()
		return false
	return true


# A band along the last stretch of the path, always turned to the camera.
func _draw_ribbon(f: Dictionary, a: float, b: float) -> void:
	var mesh: ImmediateMesh = f.ribbon.mesh
	mesh.clear_surfaces()
	var cam := get_viewport().get_camera_3d()
	if b - a < 0.001 or cam == null:
		return
	const STEPS := 18
	var width: float = f.look.width
	var eye := cam.global_position
	mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i in STEPS + 1:
		var k := float(i) / STEPS
		var t := lerpf(a, b, k)
		var p := _at(f, t)
		var along := (_at(f, minf(t + 0.01, 1.0)) - _at(f, maxf(t - 0.01, 0.0))).normalized()
		var side := along.cross(eye - p).normalized()
		if f.kind == Shot.SONIC:
			p += (side * sin(t * 60.0 - f.clock * 40.0) + Vector3.UP * cos(t * 60.0 - f.clock * 40.0)) * 0.045 * (1.0 - k)
		var w := width * (0.35 + 0.65 * k)
		mesh.surface_set_uv(Vector2(0.0, k))
		mesh.surface_add_vertex(p - side * w)
		mesh.surface_set_uv(Vector2(1.0, k))
		mesh.surface_add_vertex(p + side * w)
	mesh.surface_end()


func _muzzle(kind: int, look: Dictionary, at: Vector3, dir: Vector3, wet: bool) -> void:
	_flash(at, look.light, 4.0, 5.0, 0.12)
	_puff(at + dir * 0.1, look.core, look.hull, 0.06, 0.22, 0.10)
	if kind == Shot.HARPOON or kind == Shot.TORPEDO:
		if wet:
			for i in 14:
				_bubble(at + dir * randf_range(0.0, 0.6) + _jitter(0.12), true)
		_burst(at, 10, 2.5, 0.25, 0.030, Color(1.0, 0.7, 0.25), dir * 4.0, 2.0)


func _strike(kind: int, at: Vector3, dir: Vector3, wet: bool) -> void:
	var back := -dir.normalized()
	var p := at + back * 0.06
	match kind:
		Shot.GAUSS, Shot.SONIC:
			var big := 1.25 if kind == Shot.SONIC else 1.0
			_flash(p, Color(0.25, 0.95, 1.0), 6.0, 7.0, 0.22)
			_puff(p, Color(0.55, 0.95, 1.0), Color(0.03, 0.60, 1.0), 0.10, 0.32 * big, 0.14)
			_shock_ring(p, Color(0.02, 0.62, 1.0), 1.15 * big, 0.34)
			_burst(p, 16, 3.4, 0.42, 0.028, Color(0.25, 0.9, 1.0), back * 1.2, 0.0)
		Shot.HARPOON:
			_flash(p, Color(1.0, 0.8, 0.35), 5.0, 6.0, 0.16)
			_puff(p, Color(1.0, 1.0, 0.75), Color(1.0, 0.75, 0.15), 0.10, 0.34, 0.10)
			_burst(p, 26, 5.5, 0.55, 0.026, Color(1.0, 0.85, 0.25), back * 2.6, 7.0)
		Shot.ACID:
			_flash(p, Color(0.45, 1.0, 0.15), 4.0, 6.0, 0.30)
			_puff(p, Color(0.55, 0.95, 0.15), Color(0.14, 0.55, 0.03), 0.10, 0.40, 0.26)
			_burst(p, 30, 3.6, 0.80, 0.055, Color(0.35, 0.95, 0.08), back * 1.6 + Vector3.UP * 1.5, 9.0)
		Shot.TORPEDO:
			_explode(p, wet)
			return
		Shot.CLAW:
			_flash(p, Color(1.0, 0.9, 0.3), 3.0, 4.0, 0.14)
			_star(p)
			_burst(p, 12, 3.2, 0.30, 0.024, Color(1.0, 0.92, 0.35), back * 0.8, 4.0)
	if wet and kind != Shot.CLAW:
		for i in 9:
			_bubble(p + _jitter(0.22), kind == Shot.HARPOON)


# --- blows by hand ---
# The striker's own animation (tftd_unit_strike.cpp) says how the blow goes; here what it leaves: the vibro blade
# boring in (its edge buzzing, sparks and a churn of bubbles and silt thrown out from the point, or sparks and smoke in
# air), the tazer's arcs crackling from the electrode onto him, the thermic lances' point flaring white-hot where it
# goes in (boiling the water round it, or throwing sparks in air), the snap of a claw. All of it lands at
# "flight_time"; what holds on stays "hold" seconds.

const DRILL_EDGE := Color(0.35, 0.95, 1.0)
const ARC := Color(0.45, 0.65, 1.0)
const KILLED_HOLD := 0.16 # how long a drill or a tazer still bites into one it has killed (battle_controller.gd too)

func _begin_blow(r: Dictionary, kind: int, from: Vector3, to: Vector3, struck: bool) -> void:
	var striker: Variant = r.get("attacker", null)
	if not is_instance_valid(striker):
		striker = null
	var victim: Variant = r.get("unit", null)
	var b := {"strike": String(r.strike), "kind": kind, "striker": striker, "victim": victim if is_instance_valid(victim) else null,
		"from": from, "to": to, "struck": struck, "wet": r.get("underwater", true), "clock": 0.0, "frame": 0,
		"impact": float(r.get("flight_time", 0.2)), "hold": float(r.get("hold", 0.0)), "time": float(r.get("strike_time", 0.6)),
		"landed": false, "glow": null, "lamp": null, "spin": randf() * TAU}
	if not struck and striker != null and b.strike in ["drill", "tazer"]:
		striker.set_strike_skid(true) # it glances off: the point is not held in
		b.hold = 0.12 if b.strike == "drill" else 0.08
	elif struck and b.strike in ["drill", "tazer"] and is_instance_valid(victim) and not victim.is_alive():
		b.hold = minf(b.hold, KILLED_HOLD) # he drops off the point as it goes in: nothing left to bore into or burn
	var ribbon := MeshInstance3D.new()
	ribbon.mesh = ImmediateMesh.new()
	var edge := ARC if b.strike == "tazer" else DRILL_EDGE if b.strike == "drill" else Color(1.0, 0.85, 0.45)
	ribbon.material_override = _glow_material(edge, edge, 2)
	ribbon.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ribbon.extra_cull_margin = 100.0
	ribbon.top_level = true
	add_child(ribbon)
	ribbon.global_transform = Transform3D.IDENTITY
	b.ribbon = ribbon
	_blows.append(b)


func _blade(b: Dictionary) -> Array: # [grip, tip] in the world, now
	var s: Variant = b.striker
	if s != null and is_instance_valid(s) and s.is_alive():
		return [s.get_weapon_grip(), s.get_weapon_tip()]
	return [b.from, b.from.lerp(b.to, 0.9)]


func _follow_blow(b: Dictionary, delta: float) -> bool:
	b.clock += delta
	b.frame += 1
	var blade := _blade(b)
	var grip: Vector3 = blade[0]
	var tip: Vector3 = blade[1]
	var strike: String = b.strike
	var dir: Vector3 = (b.to - b.from).normalized()
	var lance := strike == "thrust" or strike == "ram"
	var big := 1.6 if strike == "ram" else 1.0
	(b.ribbon.mesh as ImmediateMesh).clear_surfaces()
	if strike == "drill":
		_follow_drill(b, grip, tip, dir)
	elif strike == "tazer":
		_follow_tazer(b, grip, tip, dir)
	# The thermic point: hot as it goes in, white at the moment it lands, burning while it is held there.
	if lance:
		var heat := clampf((b.clock - (b.impact - 0.12)) / 0.12, 0.0, 1.0)
		var burning: bool = b.clock >= b.impact and b.clock < b.impact + b.hold
		var fade := 1.0 - clampf((b.clock - b.impact - b.hold) / 0.18, 0.0, 1.0)
		if heat > 0.0 and fade > 0.0 and b.glow == null:
			b.glow = _glow_mesh(_ball(), Color(1.0, 0.95, 0.75), Color(1.0, 0.42, 0.05), Vector3.ONE * 0.1)
			add_child(b.glow)
			b.lamp = _lamp(Color(1.0, 0.55, 0.2), 2.2 * big)
		if b.glow != null:
			var size := (0.07 + (0.10 if burning else 0.0) * (0.8 + 0.2 * sin(b.clock * 60.0))) * big * heat * fade
			b.glow.global_position = tip
			b.glow.scale = Vector3.ONE * maxf(size, 0.001)
			b.lamp.global_position = tip - dir * 0.15
			b.lamp.light_energy = (0.4 + (0.9 if burning else 0.0) * (0.75 + 0.25 * sin(b.clock * 47.0))) * heat * fade
		if burning:
			if b.wet: # the water boils off the point: small quick bubbles that race up and are gone
				for i in int(1 + big):
					if randf() < 0.6:
						_boil(tip + _jitter(0.05 * big))
				if randf() < 0.2:
					var shimmer := _glow_mesh(_ball(), Color(1.0, 0.7, 0.4), Color(0.6, 0.25, 0.05), Vector3.ONE)
					shimmer.material_override.set_shader_parameter("shape", 3)
					_grow(shimmer, tip + Vector3.UP * 0.06, 0.06 * big, 0.18 * big, 0.15)
			else:
				_burst(tip, int(3 * big), 3.0, 0.35, 0.018, Color(1.0, 0.70, 0.25), -dir * 1.5 + Vector3.UP, 7.0)
	if not b.landed and b.clock >= b.impact:
		b.landed = true
		_blow_lands(b, tip, dir)
	if b.clock > maxf(b.time, b.impact + b.hold + 0.2) + 0.1:
		b.ribbon.queue_free()
		if b.glow != null:
			b.glow.queue_free()
		if b.lamp != null:
			b.lamp.queue_free()
		return false
	return true


func _lamp(color: Color, reach: float) -> OmniLight3D:
	var lamp := OmniLight3D.new()
	lamp.light_color = color
	lamp.omni_range = reach
	lamp.light_energy = 0.0
	add_child(lamp)
	return lamp


# The vibro blade: from the aim to the pull-out its edge is a bright line with a thread of light spinning round it
# (the blade turning); while it bores in, sparks spray back off the point and, under water, a churn of bubbles and a
# cloud of silt and shreds is flung out to the sides; in air the sparks fall and a thin smoke rises.
func _follow_drill(b: Dictionary, grip: Vector3, tip: Vector3, dir: Vector3) -> void:
	var into: float = b.clock - b.impact
	var held: bool = into >= 0.0 and into < b.hold
	var running: bool = b.clock < b.impact + b.hold + 0.18
	var axis := tip - grip
	if axis.length() < 0.02:
		axis = dir * 0.3
	var along := axis.normalized()
	var side := along.cross(Vector3.UP if absf(along.y) < 0.9 else Vector3.RIGHT).normalized()
	var up := side.cross(along).normalized()
	if running:
		var flick := randf_range(0.55, 1.0) * (1.0 if held else 0.7)
		var root := grip.lerp(tip, 0.30)
		var j := (side * randf_range(-1.0, 1.0) + up * randf_range(-1.0, 1.0)) * 0.003
		_strip(b, PackedVector3Array([root + j, tip + j]), 0.016, 1.3 * flick)
		# the spin: a thread of light wound round the blade, turning fast
		b.spin += 2.4 + randf() * 0.6
		var helix := PackedVector3Array()
		for k in 13:
			var u := k / 12.0
			var a: float = b.spin + u * TAU * 2.5
			helix.append(root.lerp(tip, u) + (side * cos(a) + up * sin(a)) * 0.022 * (1.0 - 0.6 * u))
		_strip(b, helix, 0.010, 0.9 * flick)
	if b.lamp == null and b.clock > b.impact - 0.15:
		b.lamp = _lamp(Color(0.45, 0.9, 1.0), 1.3) # small: a near wall must not light up
	if b.lamp != null:
		b.lamp.global_position = tip - dir * 0.12
		b.lamp.light_energy = (randf_range(0.35, 0.75) if held and b.struck else 0.15 if running else 0.0)
	_glare(b, tip, Color(0.45, 0.95, 1.0), randf_range(0.09, 0.16) if held and b.struck else 0.05 if held else 0.0)
	if not held or not b.struck:
		if held and b.frame % 2 == 0: # skidding: a few sparks scraped off
			_burst(tip, 2, 2.4, 0.18, 0.011, Color(0.6, 0.95, 1.0), side * randf_range(-2.0, 2.0) - dir, 4.0 if b.wet else 8.0)
		return
	var flat_side := dir.cross(Vector3.UP).normalized()
	_burst(tip - dir * 0.02, 3, 2.8, 0.22, 0.011, Color(0.65, 0.97, 1.0),
		-dir * 1.4 + flat_side * randf_range(-1.8, 1.8) + Vector3.UP * 0.5, 2.0 if b.wet else 9.0)
	if b.wet:
		for i in 2:
			bubble_moving(tip + _jitter(0.03), flat_side * randf_range(-1.4, 1.4) - dir * 0.4 + Vector3.UP * randf_range(0.2, 0.7), randf_range(0.015, 0.03))
		if b.frame % 2 == 0:
			_silt(tip, flat_side, dir)
	elif b.frame % 3 == 0:
		_smoke(tip + Vector3.UP * 0.03)


# Shreds and silt churned up by the drill: dull specks flung out to both sides, slowed fast by the water.
func _silt(at: Vector3, side: Vector3, dir: Vector3) -> void:
	var specks := []
	for i in 7:
		var s := 1.0 if randf() < 0.5 else -1.0
		specks.append({"p": at + _jitter(0.02), "v": side * s * randf_range(1.4, 3.0) - dir * randf_range(0.0, 0.8) + _jitter(0.5),
			"life": randf_range(0.7, 1.3), "size": randf_range(0.012, 0.030)})
	_add_cloud(specks, _lump(), _solid("silt", Color(0.50, 0.58, 0.40), 0.0, 1.0), -0.15, 4.0, false)


func _smoke(at: Vector3) -> void:
	var puff := _halo(Color(0.55, 0.57, 0.60), 0.5) # a soft grey wisp, not a ring
	_grow(puff, at, 0.06, 0.32, 0.6)
	var tw := puff.create_tween()
	tw.tween_property(puff, "global_position", at + Vector3.UP * 0.4 + _jitter(0.08), 0.6)


# The thermal tazer: a crackle at the electrode as it comes in, and while it is pressed on him arcs jumping from the
# point over him and back to the collar, new ones every frame, a blue flicker of light, sparks, a fizz in the water.
func _follow_tazer(b: Dictionary, grip: Vector3, tip: Vector3, dir: Vector3) -> void:
	var into: float = b.clock - b.impact
	var held: bool = into >= 0.0 and into < b.hold
	var collar := grip.lerp(tip, 0.86)
	if b.lamp == null and b.clock > b.impact - 0.2:
		b.lamp = _lamp(Color(0.5, 0.7, 1.0), 1.5) # small: a near wall must not light up
	var charging := into > -0.2 and into < 0.0
	if b.lamp != null:
		b.lamp.global_position = tip - dir * 0.1
		b.lamp.light_energy = randf_range(0.4, 1.3) if held and b.struck else randf_range(0.05, 0.35) if held or charging else 0.0
	_glare(b, tip, Color(0.5, 0.7, 1.0), randf_range(0.10, 0.20) if held and b.struck else randf_range(0.03, 0.07) if held or charging else 0.0)
	if charging and b.frame % 2 == 0: # charging: a short spark dances at the point
		_strip(b, _bolt(collar, tip + _jitter(0.03), 4, 0.35), 0.010, 1.0)
	if not held:
		return
	var reach: Vector3 = tip + dir * 0.05 # where it is pressed on him
	if b.struck:
		for i in randi_range(3, 5): # onto him, spreading over him from the point
			var on := reach + _jitter(0.22) + dir * randf_range(0.0, 0.1)
			_strip(b, _bolt(tip, on, 7, 0.35), randf_range(0.015, 0.024), randf_range(1.0, 1.6))
		_strip(b, _bolt(collar, tip, 4, 0.5), 0.012, 1.2) # back along the rod
		if randf() < 0.7: # crawling over him
			var a := reach + _jitter(0.25)
			_strip(b, _bolt(a, a + _jitter(0.3), 5, 0.4), 0.010, 1.0)
		if b.frame % 2 == 0:
			_burst(tip, 3, 2.6, 0.16, 0.010, Color(0.6, 0.8, 1.0), -dir * 0.8, 3.0 if b.wet else 8.0)
	else: # nothing to hold it: one arc snaps between the collar and the point and into the water
		_strip(b, _bolt(collar, tip + _jitter(0.08), 5, 0.4), 0.012, 1.1)
	if b.wet:
		for i in (2 if b.struck else 1):
			_boil(tip + _jitter(0.05))


# A soft glow round the point, its size set each frame (0: gone).
func _glare(b: Dictionary, at: Vector3, color: Color, radius: float) -> void:
	if b.glow == null:
		if radius <= 0.0:
			return
		b.glow = _halo(color, 0.5)
		add_child(b.glow)
	b.glow.visible = radius > 0.0
	b.glow.global_position = at
	b.glow.scale = Vector3.ONE * maxf(radius, 0.001) * 2.0


# A jagged line from a to c: `n` pieces, each bend thrown out sideways by up to `rough` of the length.
static func _bolt(a: Vector3, c: Vector3, n: int, rough: float) -> PackedVector3Array:
	var pts := PackedVector3Array([a])
	var span := (c - a).length()
	for k in range(1, n):
		var u := k / float(n)
		var off := _jitter(1.0) * span * rough * sin(u * PI) * 0.5
		pts.append(a.lerp(c, u) + off)
	pts.append(c)
	return pts


# A bright line through the points, turned to the camera, on the blow's ribbon for this frame.
func _strip(b: Dictionary, pts: PackedVector3Array, width: float, bright: float) -> void:
	if pts.size() < 2:
		return
	var cam := get_viewport().get_camera_3d()
	var eye: Vector3 = cam.global_position if cam else pts[0] + Vector3.UP * 10.0
	var mesh: ImmediateMesh = b.ribbon.mesh
	mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for k in pts.size():
		var d := pts[mini(k + 1, pts.size() - 1)] - pts[maxi(k - 1, 0)]
		var w := d.cross(eye - pts[k]).normalized() * width
		mesh.surface_set_uv(Vector2(0.0, bright))
		mesh.surface_add_vertex(pts[k] - w)
		mesh.surface_set_uv(Vector2(1.0, bright))
		mesh.surface_add_vertex(pts[k] + w)
	mesh.surface_end()


func _blow_lands(b: Dictionary, tip: Vector3, dir: Vector3) -> void:
	var at: Vector3 = b.to - dir * 0.04
	var strike: String = b.strike
	var wet: bool = b.wet
	var victim: Variant = b.victim
	match strike:
		"drill":
			if b.struck:
				_flash(tip, Color(0.4, 0.95, 1.0), 0.9, 1.3, 0.12)
				_burst(tip, 14, 3.0, 0.28, 0.016, Color(0.55, 0.97, 1.0), -dir * 1.2, 3.0 if wet else 8.0)
				if victim != null and is_instance_valid(victim) and victim.is_alive():
					victim.shudder(b.hold, 0.6)
			else: # the point skids off him: a scrape of sparks thrown aside
				var side := dir.cross(Vector3.UP).normalized()
				_burst(tip, 7, 2.6, 0.22, 0.012, Color(0.6, 0.95, 1.0), side * 1.6 - dir * 0.6, 3.0 if wet else 8.0)
			if wet:
				for i in (6 if b.struck else 4):
					_bubble(tip + _jitter(0.06), randf() < 0.3)
		"tazer":
			if b.struck:
				_flash(tip, Color(0.55, 0.72, 1.0), 1.2, 1.5, 0.14)
				_burst(tip, 18, 4.0, 0.20, 0.012, Color(0.6, 0.8, 1.0), -dir * 0.6, 3.0 if wet else 8.0)
				if victim != null and is_instance_valid(victim) and victim.is_alive():
					victim.shudder(b.hold + 0.05, 1.0)
			else:
				_flash(tip, Color(0.55, 0.72, 1.0), 0.6, 1.2, 0.10)
				_burst(tip, 6, 3.0, 0.14, 0.010, Color(0.6, 0.8, 1.0), Vector3.ZERO, 3.0 if wet else 8.0)
			if wet:
				for i in 5:
					_boil(tip + _jitter(0.08))
		"thrust", "ram":
			var big := 1.6 if strike == "ram" else 1.0
			_flash(tip, Color(1.0, 0.75, 0.35), 1.6 * big, 3.0 * big, 0.25)
			_puff(tip, Color(1.0, 1.0, 0.85), Color(1.0, 0.5, 0.08), 0.06, 0.26 * big, 0.14)
			if b.struck:
				_burst(tip, int(16 * big), 3.2, 0.40, 0.022, Color(1.0, 0.65, 0.2), -dir * 1.4, 4.0)
			if wet:
				for i in int(6 * big):
					_boil(tip + _jitter(0.10 * big))
		"punch":
			if b.struck:
				_shock_ring(at, Color(0.9, 0.9, 0.8), 0.45, 0.20)
				_burst(at, 8, 2.0, 0.25, 0.020, Color(1.0, 0.92, 0.55), -dir * 0.8, 3.0)
		_:
			if b.struck:
				var size := 1.6 if strike == "slam" else 1.0
				# a small warm light: a large or bright one floods the walls and floor round about (green in the water)
				_flash(at, Color(1.0, 0.82, 0.6), 0.9 * size, 1.3 * size, 0.12)
				_star(at, 0.55 * size, Color(1.0, 0.92, 0.7))
				_burst(at, int(12 * size), 3.2, 0.30, 0.024, Color(1.0, 0.92, 0.35), -dir * 0.8, 4.0)
				if strike == "slam":
					_shock_ring(at, Color(0.85, 0.8, 0.55), 1.4, 0.32)
	if wet and strike in ["slam", "lash", "lunge", "claw", "grab"]: # the water it drives before it
		for i in (24 if strike == "slam" else 10):
			_bubble(at + _jitter(0.35), strike == "slam")


# A ball of fire that the water swallows: a white flash, fire, two waves running out, dirt and a cloud of bubbles.
func _explode(at: Vector3, wet: bool) -> void:
	_flash(at + Vector3.UP * 0.6, Color(1.0, 0.72, 0.38), 16.0, 22.0, 0.75)
	_puff(at, Color(1.0, 1.0, 0.92), Color(1.0, 0.85, 0.45), 0.5, 2.3, 0.20)
	for i in 14: # the fire is a heap of billows, not one ball
		var out := _jitter(1.0).normalized() * randf_range(0.5, 1.9)
		out.y = absf(out.y) * 0.8
		_grow(_glow_mesh(_ball(), Color(1.0, 0.78, 0.30), Color(1.0, 0.26, 0.03), Vector3.ONE), at + out, 0.35, randf_range(1.0, 2.2), randf_range(0.35, 0.85))
	if not _meshes.has("wave"):
		var m := SphereMesh.new() # seen large, so finer than the others
		m.radial_segments = 64
		m.rings = 32
		_meshes.wave = m
	var wave := _glow_mesh(_meshes.wave, Color(0.40, 0.66, 0.75), Color(0.07, 0.26, 0.36), Vector3.ONE)
	wave.material_override.set_shader_parameter("shape", 3)
	_grow(wave, at, 1.0, 10.0, 0.42)
	_burst(at, 90, 13.0, 1.0, 0.055, Color(1.0, 0.60, 0.18), Vector3.UP * 3.0, 6.0)
	var dirt := _solid("dirt", Color(0.20, 0.17, 0.14), 0.0, 1.0)
	var lumps := []
	for i in 45:
		lumps.append({"p": at + _jitter(0.4), "v": _jitter(1.0).normalized() * randf_range(3.0, 9.0) + Vector3.UP * randf_range(2.0, 6.0),
			"life": randf_range(0.9, 1.7), "size": randf_range(0.04, 0.13)})
	_add_cloud(lumps, _lump(), dirt, 9.0, 1.5, false)
	if wet:
		for i in 110:
			_bubble(at + _jitter(1.3), true)


# --- building blocks ---

func _flash(at: Vector3, color: Color, energy: float, reach: float, time: float) -> void:
	var lamp := OmniLight3D.new()
	lamp.light_color = color
	lamp.light_energy = energy
	lamp.omni_range = reach
	add_child(lamp)
	lamp.global_position = at
	var tw := lamp.create_tween()
	tw.tween_property(lamp, "light_energy", 0.0, time).set_ease(Tween.EASE_IN)
	tw.tween_callback(lamp.queue_free)


func _puff(at: Vector3, core: Color, hull: Color, from: float, to: float, time: float) -> void:
	_grow(_glow_mesh(_ball(), core, hull, Vector3.ONE), at, from * 1.2, to * 0.8, time * 0.6) # the hot heart
	var shell := _glow_mesh(_ball(), core, hull, Vector3.ONE)
	shell.material_override.set_shader_parameter("shape", 3)
	_grow(shell, at, from * 2.0, to * 2.0, time * 1.3)


func _shock_ring(at: Vector3, color: Color, size: float, time: float) -> void:
	for i in 2:
		var ring := _glow_mesh(_ring(), color, color, Vector3.ONE)
		_grow(ring, at, 0.12, size * (1.0 - 0.38 * i), time * (1.0 - 0.2 * i))
		_face_camera(ring)


func _star(at: Vector3, size := 1.0, tint := Color(1.0, 0.80, 0.08)) -> void:
	var star := MeshInstance3D.new()
	star.mesh = _star_mesh()
	star.material_override = _glow_material(tint, tint * Color(1.0, 0.9, 0.5), 0)
	star.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_grow(star, at, 0.35 * size, 1.05 * size, 0.24 if size >= 1.0 else 0.18)
	_face_camera(star)
	star.rotate_object_local(Vector3.BACK, randf_range(-0.4, 0.4))


func _face_camera(node: Node3D) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam and cam.global_position.distance_to(node.global_position) > 0.1:
		var s := node.scale
		node.look_at(cam.global_position, Vector3.UP if absf((cam.global_position - node.global_position).normalized().y) < 0.98 else Vector3.RIGHT)
		node.scale = s


# Swells from one size to the other while it fades.
func _grow(node: MeshInstance3D, at: Vector3, from: float, to: float, time: float) -> void:
	add_child(node)
	node.global_position = at
	node.scale = Vector3.ONE * from
	var tw := node.create_tween().set_parallel()
	tw.tween_property(node, "scale", Vector3.ONE * to, time).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_method(func(v: float) -> void: node.set_instance_shader_parameter("strength", v), 1.6, 0.0, time).set_ease(Tween.EASE_IN)
	tw.chain().tween_callback(node.queue_free)


# Glowing specks: thrown out evenly plus `push`, slowed by the water, pulled down by `fall`.
func _burst(at: Vector3, count: int, speed: float, life: float, size: float, color: Color, push: Vector3, fall: float) -> void:
	var specks := []
	for i in count:
		specks.append({"p": at, "v": _jitter(1.0).normalized() * speed * randf_range(0.35, 1.0) + push * randf_range(0.5, 1.0),
			"life": life * randf_range(0.55, 1.0), "size": size * randf_range(0.6, 1.3)})
	_add_cloud(specks, _ball(), _glow_material(color.lerp(Color.WHITE, 0.5), color, 0), fall, 2.6, false)


func _bubble(at: Vector3, large: bool) -> void:
	# One cloud takes them all until it is half a second old.
	var cloud: Dictionary = {}
	for b in _bursts:
		if b.bubbles and b.clock < 0.5 and b.specks.size() < 120:
			cloud = b
			break
	if cloud.is_empty():
		var mat := ShaderMaterial.new()
		mat.shader = BUBBLE
		cloud = _add_cloud([], _ball(), mat, -1.1, 1.8, true)
	cloud.specks.append({"p": at + _jitter(0.03), "v": _jitter(0.25) + Vector3.UP * 0.25, "life": cloud.clock + randf_range(0.7, 1.5),
		"born": cloud.clock, "size": randf_range(0.022, 0.045) * (1.6 if large else 1.0)})


# A bubble boiled off something hot: small, racing up, gone within half a second.
func _boil(at: Vector3) -> void:
	bubble_moving(at, Vector3.UP * randf_range(0.8, 1.3) + _jitter(0.2), randf_range(0.014, 0.026))
	for c in _bursts:
		if c.bubbles and not c.specks.is_empty():
			var sp: Dictionary = c.specks[c.specks.size() - 1]
			if sp.p.distance_to(at) < 0.2:
				sp.life = c.clock + randf_range(0.30, 0.5)
				return


# A bubble sent off at a speed: the pulse glove's jet and the wake of what it throws.
func bubble_moving(at: Vector3, v: Vector3, size := 0.03) -> void:
	_bubble(at, false)
	for b in _bursts:
		if b.bubbles and not b.specks.is_empty():
			var s: Dictionary = b.specks[b.specks.size() - 1]
			if s.p.distance_to(at) < 0.2:
				s.v = v + _jitter(0.15)
				s.size = size * randf_range(0.7, 1.3)
				return


func _add_cloud(specks: Array, mesh: Mesh, mat: Material, fall: float, drag: float, bubbles: bool) -> Dictionary:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = 120 if bubbles else specks.size()
	mm.visible_instance_count = 0
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.material_override = mat
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.extra_cull_margin = 100.0
	add_child(node)
	var cloud := {"node": node, "specks": specks, "clock": 0.0, "fall": fall, "drag": drag, "bubbles": bubbles}
	_bursts.append(cloud)
	return cloud


func _drift(b: Dictionary, delta: float) -> bool:
	b.clock += delta
	var mm: MultiMesh = b.node.multimesh
	var shown := 0
	for s in b.specks:
		if b.clock >= s.life:
			continue
		s.v += Vector3.DOWN * b.fall * delta
		s.v *= exp(-b.drag * delta)
		s.p += s.v * delta
		var left: float = 1.0 - (b.clock - s.get("born", 0.0)) / (s.life - s.get("born", 0.0))
		var size: float = s.size * 2.0 * (minf(left * 5.0, 1.0) if b.bubbles else left)
		var xf := Transform3D(Basis().scaled(Vector3.ONE * size), s.p)
		if s.has("spin"):
			xf.basis = xf.basis.rotated(Vector3.UP, s.spin).rotated(Vector3.RIGHT, b.clock * (11.0 + s.spin))
		elif not b.bubbles and s.v.length() > 0.4: # sparks are drawn out along their way
			var along: Vector3 = s.v.normalized()
			var side := along.cross(Vector3.RIGHT if absf(along.y) > 0.9 else Vector3.UP).normalized()
			xf.basis = Basis(side * size, side.cross(along) * size, along * size * (1.0 + s.v.length() * 0.7))
		mm.set_instance_transform(shown, b.node.global_transform.affine_inverse() * xf)
		shown += 1
	mm.visible_instance_count = shown
	return shown > 0 or b.clock < 0.1


static func _jitter(r: float) -> Vector3:
	return Vector3(randf_range(-r, r), randf_range(-r, r), randf_range(-r, r))


# shape 0: solid, bright in the middle; 1: soft disc facing the camera; 2: ribbon, fading toward its tail.
static func _glow_material(core: Color, hull: Color, shape: int) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = GLOW
	mat.set_shader_parameter("core", core)
	mat.set_shader_parameter("hull", hull)
	mat.set_shader_parameter("shape", shape)
	return mat


# Kept for good: Godot drops a standard material's shader with its last user and compiles it anew for the next shot.
static func _solid(name: String, color: Color, metallic: float, roughness: float) -> StandardMaterial3D:
	if not _meshes.has(name):
		var mat := StandardMaterial3D.new()
		mat.albedo_color = color
		mat.metallic = metallic
		mat.roughness = roughness
		_meshes[name] = mat
	return _meshes[name]


static func _glow_mesh(mesh: Mesh, core: Color, hull: Color, size: Vector3) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = _glow_material(core, hull, 0)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.scale = size
	return mi


static func _halo(color: Color, radius: float) -> MeshInstance3D:
	if not _meshes.has("quad"):
		_meshes.quad = QuadMesh.new()
	var mi := MeshInstance3D.new()
	mi.mesh = _meshes.quad
	mi.material_override = _glow_material(color, color, 1)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.scale = Vector3.ONE * radius * 2.0
	mi.extra_cull_margin = radius * 2.0
	return mi


static func _ball() -> Mesh: # 1 m across
	if not _meshes.has("ball"):
		var m := SphereMesh.new()
		m.radius = 0.5
		m.height = 1.0
		m.radial_segments = 16
		m.rings = 8
		_meshes.ball = m
	return _meshes.ball


static func _capsule() -> Mesh: # 1 m across and long, pointed, along z
	if not _meshes.has("capsule"):
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		const N := 12
		var profile := [[-0.5, 0.0], [-0.42, 0.34], [-0.28, 0.48], [0.0, 0.46], [0.5, 0.0]] # the point of flight is at -z
		for r in profile.size() - 1:
			for i in N:
				var quad := []
				for c in [[r, i], [r, i + 1], [r + 1, i + 1], [r + 1, i]]:
					var a: float = TAU * c[1] / N
					quad.append(Vector3(cos(a) * profile[c[0]][1], sin(a) * profile[c[0]][1], profile[c[0]][0]))
				for k in [0, 2, 1, 0, 3, 2]:
					var n := Vector3(quad[k].x, quad[k].y, 0.0)
					st.set_normal(n.normalized() if n.length() > 0.001 else Vector3(0, 0, signf(quad[k].z)))
					st.add_vertex(quad[k])
		_meshes.capsule = st.commit()
	return _meshes.capsule


static func _lump() -> Mesh:
	if not _meshes.has("lump"):
		var m := SphereMesh.new()
		m.radius = 0.5
		m.height = 0.8
		m.radial_segments = 5
		m.rings = 2
		_meshes.lump = m
	return _meshes.lump


static func _ring() -> Mesh: # 1 m across, its axis along z
	if not _meshes.has("ring"):
		var torus := TorusMesh.new()
		torus.inner_radius = 0.43
		torus.outer_radius = 0.50
		torus.rings = 40
		torus.ring_segments = 8
		var st := SurfaceTool.new()
		st.append_from(torus, 0, Transform3D(Basis(Vector3.RIGHT, PI / 2.0), Vector3.ZERO))
		_meshes.ring = st.commit()
	return _meshes.ring


static func _star_mesh() -> Mesh: # five points, hollow, 1 m across, facing -z and +z
	if not _meshes.has("star"):
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		st.set_normal(Vector3(0, 0, 1))
		for i in 10:
			var a := [TAU * i / 10.0 + PI / 2.0, TAU * (i + 1) / 10.0 + PI / 2.0]
			var r := [0.5 if i % 2 == 0 else 0.22, 0.5 if i % 2 == 1 else 0.22]
			var p := []
			for k in 2:
				p.append(Vector3(cos(a[k]), sin(a[k]), 0.0) * r[k])
				p.append(Vector3(cos(a[k]), sin(a[k]), 0.0) * r[k] * 0.55)
			for k in [0, 1, 3, 0, 3, 2]:
				st.add_vertex(p[k])
		_meshes.star = st.commit()
	return _meshes.star


# A finned steel bolt, 0.6 m long, its tip toward -z.
static func _harpoon() -> Node3D:
	var steel := _solid("steel", Color(0.62, 0.66, 0.72), 0.8, 0.35)
	var bolt := Node3D.new()
	var parts := [["shaft", Vector3(0, 0, 0.04), 0.020, 0.020, 0.44], ["tip", Vector3(0, 0, -0.26), 0.0, 0.045, 0.18]]
	for p in parts:
		if not _meshes.has(p[0]):
			var c := CylinderMesh.new()
			c.top_radius = p[2]
			c.bottom_radius = p[3]
			c.height = p[4]
			c.radial_segments = 10
			_meshes[p[0]] = c
		var mi := MeshInstance3D.new()
		mi.mesh = _meshes[p[0]]
		mi.material_override = steel
		mi.position = p[1]
		mi.rotation.x = -PI / 2.0 # the top of the cylinder forward
		bolt.add_child(mi)
	if not _meshes.has("fin"):
		var b := BoxMesh.new()
		b.size = Vector3(0.15, 0.008, 0.11)
		_meshes.fin = b
	for i in 2:
		var fin := MeshInstance3D.new()
		fin.mesh = _meshes.fin
		fin.material_override = steel
		fin.position.z = 0.21
		fin.rotation.z = PI / 2.0 * i
		bolt.add_child(fin)
	return bolt


# 0.9 m long with an orange nose, as it looks out of the launcher; toward -z.
static func _torpedo() -> Node3D:
	var steel := _solid("casing", Color(0.50, 0.60, 0.63), 0.7, 0.4)
	var paint := _solid("nose paint", Color(0.88, 0.30, 0.06), 0.0, 0.45)
	if not _meshes.has("torpedo"):
		var c := CylinderMesh.new()
		c.top_radius = 0.065
		c.bottom_radius = 0.065
		c.height = 0.62
		var tail := CylinderMesh.new()
		tail.top_radius = 0.065
		tail.bottom_radius = 0.035
		tail.height = 0.14
		var nose := SphereMesh.new()
		nose.radius = 0.065
		nose.height = 0.26
		var fin := BoxMesh.new()
		fin.size = Vector3(0.28, 0.010, 0.12)
		_meshes.torpedo = [c, tail, nose, fin]
	var body := Node3D.new()
	var parts := [[0, 0.0, steel, 0.0], [1, 0.38, steel, 0.0], [2, -0.31, paint, 0.0], [3, 0.36, steel, 0.0], [3, 0.36, steel, PI / 2.0]]
	for p in parts:
		var mi := MeshInstance3D.new()
		mi.mesh = _meshes.torpedo[p[0]]
		mi.material_override = p[2]
		mi.position.z = p[1]
		if p[0] < 3:
			mi.rotation.x = -PI / 2.0
		mi.rotation.z = p[3]
		body.add_child(mi)
	return body

var _clouds := {}
var _cloud_quad: QuadMesh

func _update_smoke() -> void:
	var smoke := battlefield.smoke_tiles()
	for tile in _clouds.keys():
		if not smoke.has(tile):
			_clouds[tile].queue_free()
			_clouds.erase(tile)
	for tile in smoke:
		var visible_here: bool = tile.z <= battlefield.get_visible_level() and battlefield.get_tile_fog(tile)==255
		if not visible_here:
			if _clouds.has(tile): _clouds[tile].visible=false
			continue
		if not _cloud_quad:
			_cloud_quad=QuadMesh.new()
			_cloud_quad.size=Vector2(3.9,3.2)
			var material := ShaderMaterial.new()
			material.shader=preload("res://shaders/dye.gdshader")
			material.set_shader_parameter("wet",battlefield.depth!=0)
			_cloud_quad.material=material
		if not _clouds.has(tile):
			var cloud := MeshInstance3D.new()
			cloud.mesh=_cloud_quad
			cloud.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(cloud)
			cloud.global_position=battlefield.unit_world_pos(tile)+Vector3.UP*1.15
			_clouds[tile]=cloud
		_clouds[tile].visible=true
		_clouds[tile].set_instance_shader_parameter("density",smoke[tile]/15.)
