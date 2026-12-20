extends Node3D
# Local random stream so wildlife never changes the tactical dice.
var rng := RandomNumberGenerator.new()
var field: TftdMapNode
var floors := {}
var divers := {}
var clouds: Array[Dictionary] = []
var school: Array[MeshInstance3D] = []
var shoal_time := 0.
var fish_wait := 3.
var track := PackedVector3Array()
var shoal_level := 0
var air := SphereMesh.new()
var sand := QuadMesh.new()
var fish_mesh: ArrayMesh

func _ready() -> void:
	field = get_parent()
	rng.randomize()
	get_tree().node_added.connect(_tile)
	air.radius = .052
	air.height = .104
	air.radial_segments = 10
	air.rings = 5
	var shell := ShaderMaterial.new()
	shell.shader = preload("res://shaders/fx_bubble.gdshader")
	air.material = shell
	var grains := ShaderMaterial.new()
	grains.shader = preload("res://shaders/kicked_sand.gdshader")
	sand.material = grains
	fish_mesh = _fish()

func reset() -> void:
	divers.clear()
	floors.clear()
	for c in clouds: c.node.queue_free()
	clouds.clear()
	_clear_school()
	fish_wait = 3.

func _tile(n: Node) -> void:
	if n is MeshInstance3D and n.get_meta("slot",-1) == 0 and n.has_meta("tile") and field.is_ancestor_of(n):
		var t: Vector3i = n.get_meta("tile")
		if field.get_tile_part_names(t)[0].begins_with("SAND_"): floors[t] = n

func _open(t: Vector3i) -> bool:
	var m = floors.get(t)
	if not is_instance_valid(m) or not m.is_visible_in_tree() or m.material_override != null: return false
	var parts := field.get_tile_part_names(t)
	return parts[1].is_empty() and parts[2].is_empty() and parts[3].is_empty() and _unoccupied(t)

func _unoccupied(t: Vector3i) -> bool:
	var actor := field.unit_at(t)
	return not actor or not actor.is_visible_in_tree()

func _process(dt: float) -> void:
	if field.depth <= 0: return
	for u in field.get_units():
		if u.get_faction() != 0 or not u.is_alive() or not u.is_visible_in_tree(): continue
		var id: int = u.get_instance_id()
		var p: Vector3 = u.global_position
		if not divers.has(id):
			divers[id] = {"pos":p,"breath":rng.randf_range(.15,3.9),"left":0,"step":0.}
		var d: Dictionary = divers[id]
		d.breath -= dt
		if d.breath <= 0.:
			if d.left == 0: d.left = rng.randi_range(4,7)
			var h := clampf(u.get_body_height()*u.scale.y,1.7,2.18)*(.68 if u.is_kneeling() else .91)
			_particle(p + Vector3(.19,h,.06), true)
			d.left -= 1
			d.breath = rng.randf_range(.055,.14) if d.left else rng.randf_range(3.3,5.8)
		var dist: float = p.distance_to(d.pos)
		d.pos = p
		if dist > .001 and dist < 1.6:
			d.step += dist
			if d.step > .77:
				d.step = 0.
				var cell := Vector3i(floori(p.x/2.),floori(p.z/2.),u.get_grid_pos().z)

				var floor_mesh = floors.get(cell)
				if is_instance_valid(floor_mesh) and floor_mesh.material_override == null and absf(field.unit_world_pos(cell).y-p.y)<.38:
					for j in 7: _particle(p+Vector3.UP*.08,false)
	_move_clouds(dt)
	fish_wait -= dt
	if fish_wait <= 0. and school.is_empty(): _route()
	if not school.is_empty(): _swim(dt)

func _particle(p: Vector3, bubble: bool) -> void:
	var obj := MeshInstance3D.new()
	obj.mesh = air if bubble else sand
	obj.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(obj)
	obj.global_position = p
	var v := Vector3(rng.randf_range(-.16,.31),rng.randf_range(.85,1.48),rng.randf_range(-.18,.18))
	if not bubble: v = Vector3(rng.randf_range(-.38,.61),rng.randf_range(.12,.37),rng.randf_range(-.47,.47))
	clouds.append({"node":obj,"age":0.,"life":rng.randf_range(1.1,2.),"vel":v,"bubble":bubble,"size":rng.randf_range(.56,1.24)})

func _move_clouds(dt: float) -> void:
	for i in range(clouds.size()-1,-1,-1):
		var c := clouds[i]
		c.age += dt
		var a: float = c.age/c.life
		var n: MeshInstance3D = c.node
		if a >= 1.:
			n.queue_free()
			clouds.remove_at(i)
			continue
		n.position += c.vel*dt
		if c.bubble:
			n.position.x += dt*.16*sin(c.age*7.+c.size*13.)
			n.scale = Vector3.ONE*c.size*(.72+.52*a)*(1.-smoothstep(.7,1.,a))
		else:
			c.vel *= exp(-1.5*dt)
			n.scale = Vector3.ONE*c.size*(.15+.84*a)
			n.transparency = smoothstep(.05,1.,a)

func _route() -> void:
	fish_wait = 4.
	var cam := get_viewport().get_camera_3d()
	if not cam: return
	var best := INF
	var route := PackedVector3Array()
	var centre := get_viewport().get_visible_rect().size*.5
	for cell in floors:
		if not _open(cell): continue
		var here := field.unit_world_pos(cell)+Vector3.UP*1.56
		if not cam.is_position_in_frustum(here): continue
		var score := cam.unproject_position(here).distance_to(centre)+rng.randf_range(0.,120.)
		if score >= best: continue
		for dir in [Vector3i.RIGHT,Vector3i.DOWN]:
			var path := PackedVector3Array()
			for i in range(-2,3):
				var t: Vector3i = cell+dir*i
				if not _open(t): break
				var at := field.unit_world_pos(t)+Vector3.UP*1.56
				if absf(at.y-here.y)>.58: break
				path.append(at)
			if path.size()==5:
				shoal_level = cell.z
				best = score
				route = path
				break
	if route.is_empty(): return
	if rng.randf()<.5: route.reverse()
	track = route
	shoal_time = 0.
	for i in rng.randi_range(5,8):
		var f := MeshInstance3D.new()
		f.mesh = fish_mesh
		f.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(f)
		school.append(f)

func _swim(dt: float) -> void:
	if field.get_visible_level() < shoal_level:
		_clear_school()
		return
	shoal_time += dt
	var axis := (track[4]-track[0]).normalized()
	var side := axis.cross(Vector3.UP).normalized()
	for i in school.size():
		var f := school[i]
		var a := clampf((shoal_time-i*.29)/6.4,0.,1.)
		var j := mini(3,int(a*4.))
		var p := track[j].lerp(track[j+1],a*4.-j)
		var phase := shoal_time*2.7+i*5.1
		p += side*(.43*sin(i*3.91)+.14*sin(phase)) + Vector3.UP*(.3*cos(i*2.3)+.08*cos(phase))
		f.global_position = p
		f.look_at(p+axis+side*.22*cos(phase))
		f.scale = Vector3.ONE*maxf(.001,(.81+.19*sin(i*3.5))*smoothstep(0.,.13,a)*(1.-smoothstep(.83,1.,a)))
	if shoal_time > 9.:
		_clear_school()
		fish_wait = rng.randf_range(14.,33.)

func _clear_school() -> void:
	for f in school: f.queue_free()
	school.clear()

func _fish() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings := [[-.36,.003,.004],[-.19,.079,.134],[.02,.071,.11],[.23,.019,.033],[.35,.009,.124]]
	for k in 4:
		for j in 10:
			for offset in [Vector2i(0,0),Vector2i(0,1),Vector2i(1,1),Vector2i(0,0),Vector2i(1,1),Vector2i(1,0)]:
				var r: Array = rings[k+offset.x]
				var angle: float = TAU*(j+offset.y)/10.
				var c := Color("397c96") if cos(angle)>.31 else Color("b1e5dc")
				if k==3: c = Color("e1b65e")
				st.set_normal(Vector3(sin(angle),cos(angle),-.35 if k==0 else .12).normalized())
				st.set_color(c)
				st.add_vertex(Vector3(sin(angle)*r[1],cos(angle)*r[2],r[0]))
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/shoal.gdshader")
	st.set_material(mat)
	return st.commit()
