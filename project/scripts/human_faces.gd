extends Node
## Shared by the base, battle and equipment views. Each person owns the
## expression parameters on their body. Visors and shared model assets stay intact.
const HUMANS := ["SCIENTIST","SCIENTISTF","CIVIL_1","CIVIL_1T","CIVIL_2","CIVIL_2F"]
var actors := {}
var elapsed := 0.0

func _ready() -> void:
	get_tree().node_added.connect(_added)

func _added(n: Node) -> void:
	if n is TftdUnitNode:
		_register.call_deferred(n.get_instance_id())

func _register(id: int) -> void:
	# An equipment portrait can be replaced before the deferred call runs.
	var u := instance_from_id(id) as TftdUnitNode
	if not is_instance_valid(u) or not u.is_inside_tree(): return
	var key := u.get_type_key()
	var diver := key.begins_with("TDXCOM_")
	if not diver and not key in HUMANS: return
	if actors.has(id): return
	var materials := {}
	for part in u.find_children("*","MeshInstance3D",true,false):
		var mi := part as MeshInstance3D
		if not mi.mesh or not mi.name in ["Body","BodyFar"]: continue
		var src := mi.get_active_material(0) as ShaderMaterial
		if not src or not src.shader: continue
		if not materials.has(src):
			materials[src] = src.duplicate()
		mi.set_surface_override_material(0,materials[src])
	if materials.is_empty(): return
	var task := key.begins_with("SCIENTIST")
	var fem := key in ["SCIENTISTF", "CIVIL_2F"] or (diver and (key.ends_with("F") or key.ends_with("FL")))
	var fscale := 1.0
	for part in u.find_children("*", "MeshInstance3D", true, false):
		var mi := part as MeshInstance3D
		if mi and mi.mesh and mi.name == "Body":
			if diver:
				# Bare-headed female aquanauts (TDXCOM_*FL) share type_key TDXCOM_*F; check actual mesh height too.
				var top_y := mi.mesh.get_aabb().end.y
				fem = fem or top_y < 2.52
				fscale = 0.965 if fem else 1.0
			elif key == "CIVIL_1T":
				fscale = 0.94
			elif fem:
				fscale = 0.965
			break
	var phase := float(absi(hash(id)) % 1009) / 1009.0
	var state := Vector4(-fscale if fem else fscale, .46 if diver else (-.34 if task else .12), phase, 0)
	var a := {"unit":u,"mats":materials.values(),"state":state,"staff":task,"diver":diver,"hurt":0.0,"hp":u.get_health()}
	actors[id] = a
	u.tree_exiting.connect(_remove.bind(id),CONNECT_ONE_SHOT)
	_update(a,1.0)

func _remove(id: int) -> void:
	actors.erase(id)

func _process(dt: float) -> void:
	elapsed += dt
	if elapsed < .065: return
	for a in actors.values():
		_update(a,elapsed)
	elapsed = 0.0

func _update(a: Dictionary, dt: float) -> void:
	var u: TftdUnitNode = a.unit
	var state: Vector4 = a.state
	var hp := u.get_health()
	if hp < a.hp: a.hurt = .64
	a.hp = hp
	var focus := .48 if a.diver else .13
	var down := 0.0
	if a.staff:
		var job := u.get_busy()
		down = .85 if job in [1,2,3,4,5] else 0.0
		focus = .36 if down > 0 else (-.08 if u.is_moving() else -.69 + .49*state.z)
	elif not a.diver and u.is_moving():
		focus = .84
	elif u.is_kneeling():
		focus = .64
	if hp < u.get_max_health(): focus = maxf(focus,.71)
	if a.hurt > 0:
		focus = 1.24
		a.hurt -= dt
	state.y = move_toward(state.y,focus,dt*4.8) if u.is_alive() else -2.0
	state.w = move_toward(state.w,down,dt*3.8)
	if a.get("sent",false) and state == a.state: return
	a.sent = true
	a.state = state
	for mat in a.mats:
		mat.set_shader_parameter("face_state",state)
