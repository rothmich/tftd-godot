extends Node3D
## The USO interception in 3D (docs/interception.md Part 2): up to 4 X-COM craft against one alien sub under the sea,
## the original's numbers deciding every outcome (fight.gd, rules.gd), shown with each ship's own model at its true
## size - the Barracuda with its launchers on its hardpoints, the USO built from its own battle map - torpedoes on
## their runs, the USO's charged shots, and the damage on both hulls. A hit on the USO is a hit on its battle map
## (uso_target.gd): recorded as {tile, power} and replayed by the crash-site battle, so the holes are the same.
##
## In: Engine meta "tftd_interception" = {uso: {id, type, damage, hits}, crafts: [{id, type, name, weapons: [{type, ammo}],
## damage, stance}], depth, difficulty, seed}. Without it a demo: a Barracuda (Ajax and D.U.P. Head) against a Survey
## Ship; user args --uso=Escort --crafts=2 --stance=standard --depth=2 --seed=7 vary it.
## Out: Engine meta "tftd_interception_result" = {uso_id, result, uso_damage, hits, crafts, score, shot_down_by}, then
## back to the Geoscape.
##
## Keys: 1 / 2 fire now, Shift+1 / Shift+2 hold or free that weapon's fire, E evade, D dive, C climb, 3-7 Standoff
## Cautious Standard Aggressive Disengage, Tab and F1-F4 the craft, Space pause, - and = slower and faster (1x 2x 4x),
## V the camera; right-drag orbits, the wheel zooms.

signal ended(result: Dictionary)

const R := preload("res://interception/rules.gd")
const Fight := preload("res://interception/fight.gd")
const UsoTarget := preload("res://interception/uso_target.gd")
const Models := preload("res://interception/models.gd")
const Arena := preload("res://interception/arena.gd")
const Fx := preload("res://interception/fx.gd")
const FightCamera := preload("res://interception/fight_camera.gd")
const Hud := preload("res://interception/hud.gd")
const GeoMusic := preload("res://geoscape/geo_music.gd")
const UiClick := preload("res://scripts/ui_click.gd")
const Scars := preload("res://interception/hull_scars.gd")
const Sfx := preload("res://interception/sfx.gd")
const ExitGuard := preload("res://scripts/exit_guard.gd")

const GEOSCAPE := "res://geoscape/geoscape.tscn"
const LAYER_GAP := 80.0          # metres between the layers' mid-planes
const BASE_BEARING := 25.0       # the craft come in from the USO's starboard quarter (degrees from its stern)
const EPILOGUE := 4.0            # fight seconds after the end before the window closes
const USO_COLOUR := Color(0.66, .91, 0.69)   # its weapon's charge and pulse
const DRIVE_COLOUR := Color(0.3, 0.95, 0.85)

var fight = null                 # fight.gd
var uso_t = null                 # uso_target.gd
var setup := {}
var time_speed := 1              # 1, 2 or 4
var _beams := {} # shot id -> contact point until the pulse resolves
var paused := false
var selected := 0
var grouped := false
var stay_on_end := false         # tests and pictures: keep the scene when the fight ends
var finished := false
var result := {}
var status := ""                 # a passing message ("OUT OF REACH")
var frame_ms: Array = []         # the last frames' times (the report)

var arena: Node3D
var fx: Node3D
var cam: Camera3D
var hud: Control
var sfx: Node                    # sfx.gd
var uso_rig: Node3D              # moves and turns; holds the USO node at its honest scale
var uso_node: Node3D
var _uso_scale := 1.0
var _uso_radius := 8.0
var _uso_samples: Array = []     # [point, normal] on the hull, in the USO node's space (the torpedoes' aim)
var _drive: Node3D
var _charge: MeshInstance3D
var _charge_from := 6.0
var _crafts_v: Array = []        # per craft: {rig, prev, cur, yaw, marks, ...}
var _torps := {}                 # id -> {node, start, dir, target_local, miss, s0, s1, left0, ...}
var _uso_prev := Vector3.ZERO
var _uso_cur := Vector3.ZERO
var _acc := 0.0
var _clock := 0.0                # fight seconds shown
var _epilogue := 0.0
const Wreck := preload("res://interception/raid_wreck.gd")
var wreck: Wreck
var _settled := 0.0
var _sink_v := 0.0
var _serial := 0
var _status_left := 0.0
var _rng := RandomNumberGenerator.new()
var _pending_hits: Array = []    # torpedo hits whose blast on the map comes next frame: {aim, normal, power}
var hit_log: Array = []          # each torpedo hit on the sub's map: {tile, power, destroyed, at} (tests, pictures)

func _ready() -> void:
	setup = _read_setup()
	var seed_: int = int(setup.get("seed", 0))
	fight = Fight.new(setup, seed_, int(setup.get("difficulty", 0)))
	_rng.seed = seed_ if seed_ != 0 else int(Time.get_ticks_usec())
	arena = Arena.new()
	arena.name = "Arena"
	add_child(arena)
	arena.setup(fight.depth)
	fx = Fx.new()
	fx.name = "Fx"
	add_child(fx)
	sfx = Sfx.new()
	sfx.name = "Sfx"
	add_child(sfx)
	ExitGuard.ensure(get_tree())
	_build_uso()
	for i in fight.crafts.size():
		_build_craft(i)
	cam = FightCamera.new()
	cam.name = "Camera"
	cam.fight_view = self
	add_child(cam)
	cam.current = true
	var layer := CanvasLayer.new()
	add_child(layer)
	hud = Hud.new()
	hud.view = self
	layer.add_child(hud)
	hud.pressed.connect(_on_hud)
	_snap_positions()
	_snap_positions()
	GeoMusic.shared(get_tree()).play_set(GeoMusic.INTERCEPTION)
	hud.refresh()
	_overkill_hint()

## A weapon whose average hit would finish the sub outright (a D.U.P. Head against a Survey Ship): say how to hold its
## fire, so the sub can be brought down whole enough to leave a crash site.
func _overkill_hint() -> void:
	var left: int = int(fight.uso.data.damage_max) - int(fight.uso.damage)
	for c in fight.crafts:
		for w in c.weapons.size():
			if int(c.weapons[w].data.damage) * 3 >= left * 4:
				_say("%s MAY DESTROY IT: SHIFT+%d HOLDS ITS FIRE" % [str(c.weapons[w].data.short), w + 1])
				_status_left = 6.0
				return

## The fight's setting: the Geoscape's (read once), or the demo's from the command line.
func _read_setup() -> Dictionary:
	if Engine.has_meta("tftd_interception"):
		var s: Dictionary = Engine.get_meta("tftd_interception")
		Engine.remove_meta("tftd_interception")
		s = s.duplicate(true)
		s.from_geoscape = true
		return s
	var args := {}
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and a.contains("="):
			args[a.substr(2, a.find("=") - 2)] = a.substr(a.find("=") + 1)
	var n := clampi(int(args.get("crafts", "1")), 1, 4)
	# Standalone demo: --craft=LEVIATHAN --weapon=sonic --uso=Battleship --paused=1
	var key := R.craft_key(str(args.get("craft", "BARRACUDA")))
	if key.is_empty():
		key = "BARRACUDA"
	var weapon := R.weapon_key(str(args.weapon)) if args.has("weapon") else ""
	paused = str(args.get("paused", "0")) == "1"
	var crafts := []
	for i in n:
		var loadout := []
		for slot in int(R.CRAFT[key].weapons):
			var name_ := weapon if not weapon.is_empty() else ("Ajax Launcher" if slot == 0 else "D.U.P. Head Launcher")
			loadout.append({"type": name_, "ammo": R.WEAPONS[name_].ammo_max})
		crafts.append({"id": i + 1, "type": key, "name": "%s-%d" % [R.CRAFT[key].name, i + 1], "damage": 0,
			"stance": str(args.get("stance", "standard")), "weapons": loadout})
	return {"uso": {"id": 1, "type": str(args.get("uso", "Survey Ship"))}, "crafts": crafts,
		"depth": int(args.get("depth", "2")), "seed": int(args.get("seed", "0")), "demo": true}

# ---- building ----

func _build_uso() -> void:
	uso_rig = Node3D.new()
	uso_rig.name = "USO"
	add_child(uso_rig)
	uso_t = UsoTarget.make(str(fight.uso.type), fight.depth)
	if uso_t.node == null:
		var stand := Models._stand_in(Vector3(14, 3, 14), Color(0.35, 0.4, 0.35))
		uso_t.node = stand
	uso_node = uso_t.node
	uso_rig.add_child(uso_node)
	# the hits it took in an earlier fight it got away from, blown again on its map
	uso_t.hit_tiles(setup.get("uso", {}).get("hits", []))
	_uso_scale = uso_t.honest_scale()
	uso_node.scale = Vector3.ONE * _uso_scale
	# centred on its middle height
	var size: Vector3 = uso_t.size
	uso_node.position = Vector3(0, -size.y * 0.5 * _uso_scale, 0)
	_uso_radius = Vector2(size.x, size.z).length() * 0.5 * _uso_scale
	_sample_hull()
	# its drive: a ring of light beneath, and the glow it casts
	_drive = Node3D.new()
	_drive.name = "Drive"
	uso_rig.add_child(_drive)
	var ring := MeshInstance3D.new()
	var tor := TorusMesh.new()
	tor.inner_radius = _uso_radius * 0.32
	tor.outer_radius = _uso_radius * 0.34
	ring.mesh = tor
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = DRIVE_COLOUR * .2
	mat.emission_enabled = true
	mat.emission = DRIVE_COLOUR
	mat.emission_energy_multiplier = .33
	ring.material_override = mat
	ring.position.y = -size.y * 0.5 * _uso_scale + 0.12
	ring.name = "Ring"
	_drive.add_child(ring)
	var l := OmniLight3D.new()
	l.name = "Glow"
	l.light_color = DRIVE_COLOUR
	l.omni_range = _uso_radius * 2.5
	l.light_energy = 2.5
	l.position.y = -size.y * 0.5 * _uso_scale - 2.0
	_drive.add_child(l)
	_charge = fx.charge_glow(USO_COLOUR)
	_charge.visible = false

## Points on the sub's hull, with their facing, for the torpedoes to strike (in the USO node's own space).
func _sample_hull() -> void:
	_uso_samples.clear()
	for mi in uso_t.meshes():
		var m: MeshInstance3D = mi
		if m.mesh == null:
			continue
		var xf := Transform3D()
		var p: Node = m
		while p and p != uso_node:
			xf = (p as Node3D).transform * xf
			p = p.get_parent()
		var faces: PackedVector3Array = m.mesh.get_faces()
		var tris := faces.size() / 3
		if tris == 0:
			continue
		for k in mini(900, tris):
			var t := _rng.randi_range(0, tris - 1) * 3
			var a := xf * faces[t]
			var b := xf * faces[t + 1]
			var c := xf * faces[t + 2]
			var n := (b - a).cross(c - a)
			if n.length() < 0.0001:
				continue
			_uso_samples.append([(a + b + c) / 3.0, n.normalized()])
	if _uso_samples.is_empty():
		_uso_samples.append([Vector3.ZERO, Vector3.UP])

func _build_craft(i: int) -> void:
	var c: Dictionary = fight.crafts[i]
	var rig := Models.craft_rig(c)
	add_child(rig)
	var v := {"rig": rig, "prev": Vector3.ZERO, "cur": Vector3.ZERO, "yaw": 0.0, "bank": 0.0, "marks": [],
		"look": "intact", "lights": [], "wakes": [], "fire": null, "leak": [], "sunk": false, "lost_t": -1.0,
		"jink": 0.0, "trim": Vector3.ZERO}
	var model: Node3D = rig.get_meta("hull")
	Scars.collect(model, rig.get_meta("pods"))
	# its engines: a glow and a wake of bubbles behind each
	for e in model.find_children("Engine_*", "", true, false):
		var g: MeshInstance3D = fx._glow_mesh(Color(0.6, 0.85, 1.0), 1.2)
		g.scale = Vector3(.14, .12, .23)
		(e as Node3D).add_child(g)
		var wake: CPUParticles3D = fx.bubbles(Vector3.ZERO, 108, 0.18, 2.2, 0.126, 1.2, true, e)
		wake.direction = Vector3.BACK
		wake.spread = 12.0
		wake.initial_velocity_min = 3.0
		wake.initial_velocity_max = 6.0
		v.wakes.append(wake)
	var box: AABB = rig.get_meta("box")
	# Anchor running lights to the outermost vertices of the craft itself,
	# not to a point in space beside the cockpit. Ignore effects and use only the hull for ships with a named hull mesh.
	var tips := [Vector3.ZERO, Vector3.ZERO]
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		if not mi.mesh is ArrayMesh or not str(mi.name).ends_with("_hull"):
			continue
		var xf: Transform3D = rig.get_meta("trim").global_transform.affine_inverse() * mi.global_transform
		for surface in mi.mesh.get_surface_count():
			var vertices: PackedVector3Array = mi.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
			for vertex in vertices:
				var pos: Vector3 = xf * vertex
				var idx := 0 if pos.x < 0 else 1
				if absf(pos.x) > absf(tips[idx].x):
					tips[idx] = pos
	for side in [[-1.0, Color(1, 0.15, 0.1)], [1.0, Color(0.1, 1, 0.3)]]:
		var g: MeshInstance3D = fx._glow_mesh(side[1], 2.5)
		g.scale = Vector3.ONE * 0.112
		g.position = tips[v.lights.size()] if tips[v.lights.size()] != Vector3.ZERO else Vector3(side[0] * box.size.x * .5, 0, 0)
		rig.get_meta("trim").add_child(g)
		v.lights.append(g)
	_crafts_v.append(v)
	# a craft that comes to the fight already damaged shows it
	var look := R.craft_look(int(c.damage), int(c.data.damage_max))
	if look != "intact":
		var p := _hull_point(rig.get_meta("hull"), Vector3(_rng.randf_range(-1, 1), 0.3, -1).normalized())
		_mark_craft(_crafts_v.size() - 1, p[0], p[1], look)
		_craft_look(_crafts_v.size() - 1, look)

# ---- the view's queries (the camera and the HUD) ----

func craft_count() -> int:
	return _crafts_v.size()

func craft_pos(i: int) -> Vector3:
	return (_crafts_v[i].rig as Node3D).global_position

func craft_span(i: int) -> float:
	var box: AABB = _crafts_v[i].rig.get_meta("box")
	return maxf(box.size.x, box.size.z)

func uso_pos() -> Vector3:
	return uso_rig.global_position

func uso_radius() -> float:
	return _uso_radius

## Whether the sub is there to be marked (gone once destroyed).
func uso_shown() -> bool:
	return uso_node != null and uso_node.visible

func torpedo_alive(id: int) -> bool:
	return _torps.has(id) and is_instance_valid(_torps[id].node)

func torpedo_pos(id: int) -> Vector3:
	return (_torps[id].node as Node3D).global_position if torpedo_alive(id) else uso_pos()

func torpedo_dir(id: int) -> Vector3:
	return -(_torps[id].node as Node3D).global_basis.z if torpedo_alive(id) else Vector3.FORWARD

func range_text() -> String:
	if selected < 0 or selected >= fight.crafts.size():
		return ""
	if _status_left > 0.0 and status != "":
		return status
	var r: float = fight.range_of(selected)
	return "RANGE %d M" % int(r * R.METRES_PER_UNIT)

# ---- the clock ----

func _process(delta: float) -> void:
	var t0 := Time.get_ticks_usec()
	if not _pending_hits.is_empty():
		_apply_hits()
	var ts := 0.0 if paused else float(time_speed)
	if not paused:
		_acc += delta * time_speed
		var n := 0
		while _acc >= R.STEP_SECONDS and n < 8:
			_acc -= R.STEP_SECONDS
			_step()
			n += 1
		if n == 8:
			_acc = 0.0
	var alpha := clampf(_acc / R.STEP_SECONDS, 0.0, 1.0)
	_clock += delta * ts
	fx.speed = ts
	_update_visuals(alpha, delta * ts)
	arena.set_tactical(cam.mode == "tactical")
	arena.follow(cam.global_position, delta, ts)
	hud.overlay.queue_redraw()
	if _status_left > 0.0:
		_status_left -= delta
	if finished:
		_epilogue += delta * ts
		if wreck != null:
			_follow_wreck(delta * ts)
		elif _epilogue >= EPILOGUE:
			_close()
	frame_ms.append((Time.get_ticks_usec() - t0) / 1000.0)
	if frame_ms.size() > 300:
		frame_ms.pop_front()

## Runs n steps at once (tests, pictures): the fight and its effects as if played.
func run_steps(n: int) -> void:
	for i in n:
		_step()
		_update_visuals(1.0, R.STEP_SECONDS)

func _step() -> void:
	_apply_hits()
	if fight.over and finished:
		_snap_positions()
		return
	_snap_positions()
	var events: Array = fight.step()
	for e in events:
		_event(e)
	_snap_positions()
	hud.refresh()

## Where everything stands after a step (the frames between are interpolated).
func _snap_positions() -> void:
	_uso_prev = _uso_cur
	var sink := uso_rig.position.y - _uso_layer_y() if fight.uso.state != "fighting" else 0.0
	_uso_cur = Vector3(0, _uso_layer_y() + sink, 0)
	for i in _crafts_v.size():
		var v: Dictionary = _crafts_v[i]
		v.prev = v.cur
		v.cur = _craft_world(i)

func _uso_layer_y() -> float:
	return -float(fight.uso.y) * LAYER_GAP

func _craft_world(i: int) -> Vector3:
	var c: Dictionary = fight.crafts[i]
	var v: Dictionary = _crafts_v[i]
	if v.sunk:
		return v.cur
	var bearing := deg_to_rad(BASE_BEARING + float(R.BEARINGS[int(c.slot)]) + fight.steps * 0.03 * (1.0 if c.slot % 2 == 0 else -1.0))
	var r: float = float(c.r) * R.METRES_PER_UNIT
	var p := Vector3(sin(bearing) * r, -float(c.y) * LAYER_GAP, cos(bearing) * r)
	if c.evade > 0: # jinking: hard turns across the line
		var side := Vector3(cos(bearing), 0, -sin(bearing))
		# Zero lateral speed at entry and recovery.
		var phase := PI * float(c.evade) / float(R.ORDERS.evade.steps)
		p += (side * 7.0 - Vector3.UP * 1.8) * pow(sin(phase), 2)
	return p

# ---- what happened ----

func _event(e: Dictionary) -> void:
	match e.kind:
		"fire":
			_launch(e)
		"torpedo_hit":
			_torpedo_hit(e)
		"torpedo_miss", "torpedo_past":
			if not _beams.erase(e.torpedo):
				_torpedo_on(e.torpedo, e.kind == "torpedo_past")
		"torpedo_spent":
			_torpedo_end(e.torpedo, true)
		"uso_charge":
			_charge_from = maxf(1.0, float(e.steps))
			# the hum over the charge's steps (heard however far off: it is the warning)
			sfx.play("hum", minf(_cam_dist(uso_pos()), 60.0), 0.62 * time_speed / maxf(float(e.steps) * R.STEP_SECONDS, 0.1), -2.0)
			_serial += 1
			cam.cue("charge", 0.6 + float(e.steps) * R.STEP_SECONDS / maxf(time_speed, 1), {"from": craft_pos(e.target), "serial": _serial})
		"uso_fire":
			_uso_shot(e)
		"forced_back":
			_say("%s FORCED BACK" % str(fight.crafts[e.craft].name).to_upper())
		"out_of_ammo":
			_say("%s OUT OF AMMUNITION: DISENGAGING" % str(fight.crafts[e.craft].name).to_upper())
		"hold":
			var wn: String = fight.crafts[e.craft].weapons[e.weapon].data.short
			_say("%s %s" % [wn, "HOLDING FIRE" if e.on else "FIRING AT WILL"])
		"craft_lost":
			_craft_lost(e.craft)
		"craft_left":
			_say("%s %s" % [str(fight.crafts[e.craft].name).to_upper(), {"disengaged": "DISENGAGED", "outrun": "OUTRUN",
				"fuel": "LOW ON FUEL: BREAKING OFF"}.get(e.why, str(e.why).to_upper())])
		"craft_joined":
			_build_craft(e.craft)
			_crafts_v[e.craft].cur = _craft_world(e.craft)
			_crafts_v[e.craft].prev = _crafts_v[e.craft].cur
		"uso_escaping":
			_say("ALIEN SUB ESCAPING!")
		"uso_crippled":
			_say("ALIEN SUB CRIPPLED: SINKING")
			_cripple()
			sfx.play("groan", _cam_dist(uso_pos()), 0.55, 2.0)
		"uso_destroyed":
			_say("ALIEN SUB DESTROYED")
			_burst()
		"refused":
			_say(str(e.why).to_upper())
			sfx.play("buzz", 0.0, 1.0, -6.0)
		"end":
			_apply_hits()
			finished = true
			_epilogue = 0.0
			result = fight.result(uso_t.hits())

func _say(text: String) -> void:
	status = text
	_status_left = 2.5

## A torpedo leaves its tube: the launch flash and bubbles, its model running with a wake and a glowing propulsor,
## aimed at a point of the hull facing it (or wide of the sub when it will miss).
func _launch(e: Dictionary) -> void:
	var i: int = e.craft
	var c: Dictionary = fight.crafts[i]
	var v: Dictionary = _crafts_v[i]
	var wp: Dictionary = c.weapons[e.weapon]
	var pods: Array = v.rig.get_meta("pods")
	var pod: Node3D = pods[e.weapon] if e.weapon < pods.size() else v.rig
	var muzzles := pod.find_children("Muzzle_*", "", true, false)
	var muzzle: Node3D = muzzles[(int(wp.muzzle) - 1) % muzzles.size()] if not muzzles.is_empty() else pod
	var start := muzzle.global_position
	var t: Dictionary = {}
	for x in fight.torpedoes:
		if x.id == e.torpedo:
			t = x
	# where it is going: a point on the hull facing it, or wide of the sub
	var dir := (start - uso_pos()).normalized()
	var local_dir := (uso_node.global_basis.inverse() * dir).normalized()
	var best: Array = _uso_samples[0]
	var best_score := -INF
	for k in 40:
		var s: Array = _uso_samples[_rng.randi_range(0, _uso_samples.size() - 1)]
		var score: float = (s[0] as Vector3).dot(local_dir) + (s[1] as Vector3).dot(local_dir) * 2.0 + _rng.randf() * 1.5
		if score > best_score:
			best_score = score
			best = s
	var side := dir.cross(Vector3.UP).normalized()
	if side.length() < 0.1:
		side = Vector3.RIGHT
	var miss := side * (_uso_radius + _rng.randf_range(5.0, 12.0)) * (1.0 if _rng.randf() < 0.5 else -1.0) \
		+ Vector3.UP * _rng.randf_range(-4.0, 4.0)
	if wp.data.kind == "beam":
		var hit := bool(t.get("fate", false))
		var end := uso_node.to_global(best[0]) if hit else uso_pos() + miss
		_beams[e.torpedo] = {"aim": best[0], "normal": best[1], "start": start}
		fx.pulse_beam(start, end, Color(.54, .84, .91), hit)
		sfx.play("pulse", _cam_dist(start), 1.0, -2.0, Sfx.FIRE[wp.data.model])
		return
	var node := Models.torpedo(wp.data)
	add_child(node)
	node.global_position = start
	# the propulsor: a glow and a wake of bubbles
	var prop := Models.marker(node, "Propulsor")
	var at: Node3D = prop if prop else node
	var g: MeshInstance3D = fx._glow_mesh(Color(0.7, 0.9, 1.0), 2.5)
	g.scale = Vector3.ONE * 0.35
	at.add_child(g)
	var l := OmniLight3D.new()
	l.light_color = Color(0.6, 0.85, 1.0)
	l.omni_range = 6.0
	l.light_energy = 2.0
	at.add_child(l)
	var trail: CPUParticles3D = fx.bubbles(Vector3.ZERO, 90, 0.15, 2.2, 0.22, 0.6, true, at)
	_torps[e.torpedo] = {"node": node, "start": start, "aim": best[0], "normal": best[1], "fate": t.get("fate", true),
		"miss": miss, "s_prev": 0.0, "s_cur": 0.0, "left0": maxf(float(t.get("left", 1.0)), 1.0), "trail": trail,
		"curve": Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-0.5, 0.5), _rng.randf_range(-1, 1)) * 3.0,
		"passed": false, "vel": dir * -1.0, "craft": i, "weapon": wp.data, "pos": start}
	fx.flash(start, Color(0.8, 0.95, 1.0), 10.0, 20.0, 0.3)
	fx.glow_ball(start, Color(0.85, 0.95, 1.0), 0.2, .72, 1.7, 0.14)
	sfx.play("launch", _cam_dist(start), 1.0, -2.0, Sfx.FIRE.get(wp.data.model, -1))
	fx.bubbles(start, 30, 0.6, 2.0, 0.3, 2.0)
	# Keep rapid cannon bursts in the current view. They share the torpedo
	# simulation, but a single round can arrive in one tenth of a second.
	if wp.data.get("track_round",true) and cam.mode == "auto" and (i == selected or cam.shot.get("kind", "") != "torpedo"):
		cam.cue("torpedo", 12.0, {"torpedo": e.torpedo})

## The torpedo's place along its run: from the muzzle to its aim on the hull (or past the sub), bowed a little.
func _torpedo_world(tv: Dictionary, s: float) -> Vector3:
	var target: Vector3
	if tv.fate:
		target = uso_node.to_global(tv.aim)
	else:
		target = uso_pos() + tv.miss
	return (tv.start as Vector3).lerp(target, s) + (tv.curve as Vector3) * sin(PI * clampf(s, 0.0, 1.0))

func _torpedo_hit(e: Dictionary) -> void:
	var id: int = e.torpedo
	var beam := _beams.has(id)
	if not beam and not _torps.has(id):
		return
	var tv: Dictionary = _beams[id] if beam else _torps[id]
	var p := uso_node.to_global(tv.aim)
	# the hit on the sub's own battle map, at the point struck: the warhead's blast (rules.gd hull_blast_power) breaks
	# the tiles there as the battle breaks them, and the model shows the battle's wreck pieces; the breach's scorch,
	# venting and fire only where the map was broken, at the tile the battle broke
	# (the map's blast and the model's redraw a frame later, under the detonation's flash, so that its cost and the
	# effects' do not fall in one frame; at once for the hit that ends the fight, its result being taken now)
	var power := R.hull_blast_power(int(e.damage))
	_pending_hits.append({"aim": tv.aim, "normal": tv.normal, "power": power})
	if str(e.get("uso_state", "fighting")) != "fighting":
		_apply_hits()
	fx.blast(p, 0.8 + float(e.damage) / 110.0, Color(0.3, 0.33, 0.3), 24)
	sfx.play("blast", _cam_dist(p), 1.0, -7.0 if e.uso_state == "destroyed" else -1.0, Sfx.HIT.get(e.uso_state, 21))
	if beam or tv.weapon.get("track_round",true):
		_shake_at(p, 1.0)
		_serial += 1
		cam.cue("impact", 1.65 if beam else 2.4, {"from": tv.start, "serial": _serial})
	else:
		_shake_at(p, 0.12)
	if beam:
		_beams.erase(id)
	else:
		_torpedo_end(id, false)

## The torpedo hits waiting for their blast on the sub's map: each breaks the tiles where it struck, and only a hit
## that broke something is marked, at the tile it broke.
func _apply_hits() -> void:
	for h in _pending_hits:
		var rec: Dictionary = uso_t.hit(h.aim, h.power)
		var broke := int(rec.get("destroyed", 0))
		if broke > 0:
			_mark_uso(uso_t.tile_point(rec.tile), h.normal, h.power)
		elif not uso_t.live: # a stand-in with no map: nothing to break, the scorch alone
			_mark_uso(h.aim, h.normal, h.power)
		hit_log.append({"tile": rec.get("tile", Vector3i(-1, -1, -1)), "power": h.power, "destroyed": broke, "at": h.aim})
	_pending_hits.clear()

## A miss runs on past the sub (or one arriving after the cripple runs past and self-destructs).
func _torpedo_on(id: int, self_destruct: bool) -> void:
	if not _torps.has(id):
		return
	var tv: Dictionary = _torps[id]
	tv.passed = true
	if self_destruct:
		tv.fuse = 0.6

func _torpedo_end(id: int, detonate: bool) -> void:
	if not _torps.has(id):
		return
	var tv: Dictionary = _torps[id]
	var node: Node3D = tv.node
	if is_instance_valid(node):
		if detonate:
			fx.blast(node.global_position, 0.6, Color(0.3, 0.3, 0.3), 6)
			sfx.play("blast", _cam_dist(node.global_position), 1.25, -6.0)
			_shake_at(node.global_position, 0.5 if tv.weapon.get("track_round",true) else 0.06)
		var trail: CPUParticles3D = tv.trail
		if is_instance_valid(trail):
			trail.emitting = false
			trail.reparent(fx)
			fx._run(trail, trail.lifetime + 0.2, func(_e, _k): pass)
		node.queue_free()
	_torps.erase(id)

## A breach where a torpedo struck the sub: a scorched hole, venting gas, a flicker of fire inside.
func _mark_uso(local: Vector3, normal: Vector3, power: int) -> void:
	var d := Decal.new()
	d.texture_albedo = _scorch_tex()
	var sz := clampf(power / 20.0, 1.5, 5.0)
	d.size = Vector3(sz, 3.0, sz)
	d.modulate = Color(0.15, 0.1, 0.08)
	d.albedo_mix = 0.95
	d.upper_fade = 0.2
	d.lower_fade = 0.2
	uso_node.add_child(d)
	d.position = local
	d.basis = Fx._basis_up(normal)
	var vent: CPUParticles3D = fx.bubbles(Vector3.ZERO, 50, 0.6, 3.5, 0.35, 2.2, true, d)
	vent.position = Vector3.ZERO
	var l := OmniLight3D.new()
	l.light_color = Color(1.0, 0.45, 0.15)
	l.omni_range = 4.0
	l.light_energy = 3.0
	l.position = normal * 0.6
	l.set_meta("flicker", true)
	d.add_child(l)

func _scorch_tex() -> Texture2D:
	if has_meta("scorch"):
		return get_meta("scorch")
	var g := GradientTexture2D.new()
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(1.0, 0.5)
	var grad := Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.35, 0.7, 1.0])
	grad.colors = PackedColorArray([Color(0, 0, 0, 1), Color(0.05, 0.03, 0.02, 0.95), Color(0.2, 0.15, 0.1, 0.5), Color(0.3, 0.25, 0.2, 0.0)])
	g.gradient = grad
	g.width = 128
	g.height = 128
	set_meta("scorch", g)
	return g

## The USO's shot: the charge glow gone, the pulse beam to the craft (or past it), and the damage shown on it.
func _uso_shot(e: Dictionary) -> void:
	_charge.visible = false
	var i: int = e.target
	var a := _charge.global_position
	var target := craft_pos(i)
	var b := target
	var impact := []
	if e.hit and int(e.damage) > 0:
		var hull: Node3D = _crafts_v[i].rig.get_meta("hull")
		impact = _hull_point(hull, (a - target).normalized())
		b = hull.to_global(impact[0])
	if not e.hit:
		var side := (target - a).cross(Vector3.UP).normalized()
		b = target + side * _rng.randf_range(8.0, 14.0) * (1.0 if _rng.randf() < 0.5 else -1.0) + (target - a).normalized() * 30.0
	fx.pulse_beam(a, b, USO_COLOUR, e.hit)
	# The original selects one sample according to the outcome of the alien shot.
	var craft: Dictionary = fight.crafts[i]
	var entry := Sfx.ALIEN_MISS
	if e.hit:
		entry = Sfx.DESTROYED if craft.damage > craft.data.damage_max else Sfx.FRIENDLY_HIT
	# A distinct launch transient under the original outcome sample.
	var distance := minf(_cam_dist(a), _cam_dist(b))
	sfx.play("discharge", minf(distance, 100.0), _rng.randf_range(.97, 1.03), -5.0)
	sfx.play("pulse", distance, 1.0, -2.5, entry)
	if e.hit and int(e.damage) > 0:
		_craft_hit(i, impact)
	_shake_at(b, 0.8 if e.hit else 0.3)

## A hit on a craft: sparks, debris and a bubble burst at a point of its hull facing the USO, a scorch there; its look
## (2.7) caught up with its damage.
func _craft_hit(i: int, p: Array) -> void:
	var v: Dictionary = _crafts_v[i]
	var rig: Node3D = v.rig
	var model: Node3D = rig.get_meta("hull")
	var world := model.to_global(p[0])
	fx.flash(world, Color(1.0, 0.7, 0.4), 12.0, 14.0, 0.4)
	fx.glow_ball(world, Color(1.0, 0.75, 0.5), 0.13, 0.84, 2.1, 0.13)
	fx.murk(world, 2.0, Color(.12,.20,.21,.38), 2.7)
	fx.debris(world, 10, 8.0, Color(0.35, 0.37, 0.4), 3.0, 0.5)
	fx.bubbles(world, 25, 0.4, 2.5, 0.25, 2.5)
	var c: Dictionary = fight.crafts[i]
	var look := R.craft_look(int(c.damage), int(c.data.damage_max))
	if look in ["holed", "flooding", "critical"]: # the plating straining
		sfx.play("groan", _cam_dist(world), _rng.randf_range(0.85, 1.1), -1.0)
	if look in ["flooding", "critical"] and v.look != look and i == selected: # the cockpit's alarm
		sfx.play("klaxon", 0.0, 1.0, -8.0)
	_mark_craft(i, p[0], p[1], look, true)
	_craft_look(i, look)

## A point on the craft's hull facing `dir` (world), in the model's space: [point, normal].
func _hull_point(model: Node3D, dir: Vector3) -> Array:
	return Scars.point(model, dir, _rng)

func _mark_craft(i: int, local: Vector3, normal: Vector3, look: String, fresh := false) -> void:
	var v: Dictionary = _crafts_v[i]
	var model: Node3D = v.rig.get_meta("hull")
	var big := look in ["holed", "flooding", "critical", "lost"]
	var d := Scars.stamp(model, local, normal, v.rig.get_meta("length"), big, _rng.randf()*TAU, fresh)
	v.marks.append(d)
	if big: # a breach: a steady leak of bubbles
		var leak: CPUParticles3D = fx.bubbles(Vector3.ZERO, 40, 0.25, 3.0, 0.22, 1.8, true, d)
		v.leak.append(leak)

## The craft's look by its damage band: flooding trims it down by the bow or stern and makes its lights flicker,
## critical lights fires inside (an orange glow with boiling gas) and trails dark water.
func _craft_look(i: int, look: String) -> void:
	var v: Dictionary = _crafts_v[i]
	if v.look == look:
		return
	v.look = look
	var rig: Node3D = v.rig
	var box: AABB = rig.get_meta("box")
	if look in ["flooding", "critical"]:
		v.trim = Vector3(deg_to_rad(_rng.randf_range(5.0, 10.0)) * (1.0 if _rng.randf() < 0.5 else -1.0), 0.0,
			deg_to_rad(_rng.randf_range(-4.0, 4.0)) * (2.0 if look == "critical" else 1.0))
		while v.marks.size() < 2: # two breaches or more
			var p := _hull_point(rig.get_meta("hull"), Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-1, 0.3), _rng.randf_range(-1, 1)).normalized())
			_mark_craft(i, p[0], p[1], "holed")
	if look == "critical" and v.fire == null:
		var fire := Node3D.new()
		fire.name = "Fire"
		(rig.get_meta("trim") as Node3D).add_child(fire)
		var l := OmniLight3D.new()
		l.light_color = Color(1.0, 0.45, 0.12)
		l.omni_range = box.size.z * 0.8
		l.light_energy = 4.0
		l.set_meta("flicker", true)
		fire.add_child(l)
		# the fires seen through the canopy and from the vents: orange glows on its back
		for k in 3:
			var glow: MeshInstance3D = fx._glow_mesh(Color(1.0, 0.5, 0.15), 1.6)
			glow.scale = Vector3.ONE * (0.35 + 0.1 * k)
			glow.position = Vector3((k - 1) * box.size.x * 0.15, box.size.y * 0.42, (k - 1) * box.size.z * 0.18)
			fire.add_child(glow)
		var boil: CPUParticles3D = fx.bubbles(Vector3(0, box.size.y * 0.4, 0), 60, 1.2, 2.5, 0.3, 2.5, true, fire)
		boil.color = Color(1.0, 0.7, 0.45)
		var smoke: CPUParticles3D = CPUParticles3D.new() # dark water trailing
		smoke.amount = 40
		smoke.lifetime = 5.0
		smoke.local_coords = false
		smoke.direction = Vector3.UP
		smoke.spread = 30.0
		smoke.initial_velocity_min = 0.3
		smoke.initial_velocity_max = 1.0
		smoke.gravity = Vector3(0, 0.4, 0)
		smoke.scale_amount_min = 2.0
		smoke.scale_amount_max = 4.5
		var q := QuadMesh.new()
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.vertex_color_use_as_albedo = true
		m.albedo_texture = Fx._soft_dot()
		q.material = m
		smoke.mesh = q
		var grad := Gradient.new()
		grad.set_color(0, Color(0.03, 0.03, 0.03, 0.5))
		grad.set_color(1, Color(0.03, 0.03, 0.03, 0.0))
		smoke.color_ramp = grad
		fire.add_child(smoke)
		fx._particles.append(smoke)
		v.fire = fire

## The craft lost: the pressure hull fails - an implosion flash and shock, the hull folding as it sinks, trailing
## bubbles and debris. Craft and crew are lost.
func _craft_lost(i: int) -> void:
	var v: Dictionary = _crafts_v[i]
	var p := craft_pos(i)
	fx.flash(p, Color(0.9, 0.95, 1.0), 22.0, 34.0, .25)
	fx.shock_shell(p, 18.0, .48, .49)
	fx.murk(p, 8.0, Color(.16,.28,.30,.63), 4.7)
	fx.debris(p, 40, 10.0, Color(0.3, 0.32, 0.35), 6.0, 1.0)
	fx.bubbles(p, 90, 3.0, 6.0, 0.5, 4.0)
	sfx.play("implode", _cam_dist(p), 1.0, 2.0)
	_shake_at(p, 1.2)
	v.lost_t = 0.0
	_say("%s LOST" % str(fight.crafts[i].name).to_upper())

## Crippled: the drive goes dark, the sub loses trim and sinks nose down, venting.
func _cripple() -> void:
	_drive.visible = false
	_charge.visible = false
	fx.bubbles(uso_pos(), 80, _uso_radius * 0.5, 5.0, 0.4, 3.0)
	fx.murk(uso_pos(), 10.0, Color(0.06, 0.08, 0.08, 0.5), 8.0)
	_sink_v = 0.5
	cam.cue("sink", 60.0)

## Destroyed: an internal detonation, the hull bursting along its seams in a debris cloud.
func _burst() -> void:
	_drive.visible = false
	_charge.visible = false
	var c := uso_pos()
	for k in 5:
		var s: Array = _uso_samples[_rng.randi_range(0, _uso_samples.size() - 1)]
		var at := uso_node.to_global(s[0])
		fx._later(k * 0.12, fx.blast.bind(at, 1.1, Color(0.3, 0.35, 0.3), 16))
	fx._later(0.35, func(): _wreck_audio(preload("res://interception/raid_audio/collapse.res"), 1.0, -4.0))
	fx._later(0.55, func():
		fx.flash(c, Color(1.0, 0.9, 0.7), 65.0, 90.0, .32)
		fx.glow_ball(c, Color(1.0, 0.85, 0.6), 2.0, _uso_radius * .69, 3.3, .26)
		fx.shock_shell(c, 54.0, .77, .56)
		fx.murk(c, _uso_radius, Color(.38,.52,.54,.68), 3.1)
		fx.debris(c, 120, 22.0, Color(0.3, 0.35, 0.3), 7.0, 2.0)
		fx.bubbles(c, 200, _uso_radius * 0.6, 7.0, 0.7, 5.0)
		fx.murk(c, 18.0, Color(0.05, 0.06, 0.06, 0.6), 9.0)
		if uso_t.live:
			wreck = Wreck.new()
			add_child(wreck)
			wreck.prepare_ocean(fx, arena.prepare_landing())
			wreck.fracture(uso_t, uso_rig, c)
			wreck.set_rate(fx.speed)
			wreck.landed.connect(_landing_sound)
		uso_node.visible = false
		_shake_at(c, 1.5))
	cam.cue("burst", 60.0)

func _landing_sound(strength: float) -> void:
	_wreck_audio(preload("res://interception/raid_audio/impact.res"), .64 + .2 * strength, -11.0 + 6.0 * strength)

func _wreck_audio(stream: AudioStream, pitch: float, db: float) -> void:
	var voice := AudioStreamPlayer.new()
	voice.stream = stream
	voice.pitch_scale = pitch
	voice.volume_db = db
	add_child(voice)
	voice.finished.connect(voice.queue_free)
	voice.play()

func _follow_wreck(dt: float) -> void:
	wreck.set_rate(fx.speed)
	if dt <= 0:
		return
	if wreck.pieces.is_empty():
		if _epilogue >= EPILOGUE:
			_close()
		return
	if wreck.age >= 1.65 and not wreck.at_bottom:
		wreck.cut_to_bottom()
		for body in wreck.pieces:
			fx.bubbles(body.position, 18, 1.5, 2.9, .21, 3.2)
	var resting := wreck.follow(dt)
	_settled = _settled + dt if resting else 0.0
	if _settled > 1.32 or wreck.age > 11.0:
		_close()

func _cam_dist(p: Vector3) -> float:
	return cam.global_position.distance_to(p) if cam else 0.0

func _shake_at(p: Vector3, amount: float) -> void:
	var d := cam.global_position.distance_to(p)
	cam.shake(amount * clampf(60.0 / maxf(d, 1.0), 0.05, 1.0))

# ---- the frame ----

func _update_visuals(alpha: float, dt: float) -> void:
	var t := _clock
	# the USO: its layer, sinking once crippled, turning its weapon face to its target
	var up := _uso_prev.lerp(_uso_cur, alpha)
	if fight.uso.state == "crippled":
		_sink_v = minf(_sink_v + dt * 1.2, 6.0)
		uso_rig.position.y -= _sink_v * dt
		uso_rig.rotation.x = lerp_angle(uso_rig.rotation.x, deg_to_rad(-24.0), 1.0 - exp(-dt * 0.7))
		uso_rig.rotation.z = lerp_angle(uso_rig.rotation.z, deg_to_rad(9.0), 1.0 - exp(-dt * 0.5))
		if _rng.randf() < dt * 6.0:
			var s: Array = _uso_samples[_rng.randi_range(0, _uso_samples.size() - 1)]
			fx.bubbles(uso_node.to_global(s[0]), 12, 1.0, 3.0, 0.3, 2.5)
	elif fight.uso.state == "fighting":
		uso_rig.position = up + Vector3(0, sin(t * 0.4) * 0.3, 0)
		var want_yaw := uso_rig.rotation.y
		var tg: int = fight.uso.target
		if fight.uso.escaping:
			var away := Vector3.ZERO
			for i in _crafts_v.size():
				away += uso_rig.global_position - craft_pos(i)
			if away.length() > 0.1:
				want_yaw = atan2(-away.x, -away.z)
		elif tg >= 0 and tg < _crafts_v.size():
			var d := craft_pos(tg) - uso_rig.global_position
			want_yaw = atan2(-d.x, -d.z)
		uso_rig.rotation.y = lerp_angle(uso_rig.rotation.y, want_yaw, 1.0 - exp(-dt * 0.28))
		# its drive glow, stuttering past a quarter's damage
		var dmg: float = float(fight.uso.damage) / float(fight.uso.data.damage_max)
		var glow: OmniLight3D = _drive.get_node("Glow")
		var stutter := dmg > 0.25 and sin(t * 23.0) * sin(t * 7.3) > 0.35
		glow.light_energy = 0.3 if stutter else 2.5 + sin(t * 3.0) * 0.4
		(_drive.get_node("Ring") as MeshInstance3D).visible = not stutter
		# the charge, building over its last 6 steps
		if fight.uso.charging and tg >= 0:
			var face_dir := (craft_pos(tg) - uso_rig.global_position).normalized()
			_charge.global_position = uso_rig.global_position + face_dir * (_uso_radius * 0.8 + 2.5)
			var left := float(fight.uso.countdown) - alpha
			Fx.set_charge(_charge, clampf(1.0 - left / _charge_from, 0.05, 1.0), t)
		else:
			_charge.visible = false
	# the craft
	for i in _crafts_v.size():
		_update_craft(i, alpha, dt, t)
	# the torpedoes
	for id in _torps.keys():
		var tv: Dictionary = _torps[id]
		if not is_instance_valid(tv.node):
			_torps.erase(id)
			continue
		var node: Node3D = tv.node
		var before := node.global_position
		if tv.passed:
			var v: Vector3 = tv.vel
			node.global_position += v * dt
			if tv.has("fuse"):
				tv.fuse -= dt
				if tv.fuse <= 0.0:
					_torpedo_end(id, true)
					continue
		else:
			var tf: Dictionary = {}
			for x in fight.torpedoes:
				if x.id == id:
					tf = x
			if not tf.is_empty():
				var s_now := clampf(1.0 - float(tf.left) / float(tv.left0), 0.0, 1.0)
				var s_next := clampf(1.0 - (float(tf.left) - float(tf.speed)) / float(tv.left0), 0.0, 1.0)
				var s := lerpf(s_now, s_next, alpha) if not paused else s_now
				node.global_position = _torpedo_world(tv, s)
		var moved := node.global_position - before
		if moved.length() > 0.001:
			if not tv.passed and dt > 0.0:
				tv.vel = moved / dt
			node.look_at(node.global_position + moved, Vector3.UP if absf(moved.normalized().y) < 0.99 else Vector3.FORWARD)
	_flicker(t)

func _update_craft(i: int, alpha: float, dt: float, t: float) -> void:
	var v: Dictionary = _crafts_v[i]
	var c: Dictionary = fight.crafts[i]
	var rig: Node3D = v.rig
	if v.lost_t >= 0.0: # lost: folding, rolling over and sinking
		v.lost_t += dt
		rig.position.y -= (2.0 + v.lost_t * 2.5) * dt
		rig.rotation.z += dt * 0.6
		rig.rotation.x = lerp_angle(rig.rotation.x, deg_to_rad(35.0), 1.0 - exp(-dt * 0.8))
		var model: Node3D = rig.get_meta("hull")
		model.scale = model.scale.lerp(Vector3(1.0, 0.55, 0.85), 1.0 - exp(-dt * 2.0))
		if _rng.randf() < dt * 8.0:
			fx.bubbles(rig.global_position, 10, 3.0, 3.0, 0.35, 3.0)
		for w in v.wakes:
			(w as CPUParticles3D).emitting = false
		v.sunk = true
		return
	if c.gone and c.why == "outrun" or (c.gone and c.why == "disengaged"):
		# away into the murk, turned from the sub
		var away := (rig.global_position - uso_pos())
		away.y = 0.0
		rig.position += away.normalized() * 40.0 * dt
		rig.rotation.y = lerp_angle(rig.rotation.y, atan2(-away.x, -away.z), 1.0 - exp(-dt * 1.5))
		return
	var p: Vector3 = (v.prev as Vector3).lerp(v.cur, alpha)
	rig.position = p + Vector3(0, sin(t * 0.47 + i) * 0.12, 0)
	# heading: at the sub when closing or holding; away when opening the range in Standoff or Disengage
	var to_uso := uso_pos() - p
	var want := atan2(-to_uso.x, -to_uso.z)
	if c.vel > 1 and c.stance in ["standoff", "disengage"]:
		want += PI
	if not v.has("rudder"):
		v.yaw = want
		v.rudder = 0.0
	if c.evade > 0:
		want -= .26 * sin(TAU * float(c.evade) / float(R.ORDERS.evade.steps))
	var rate := clampf(angle_difference(v.yaw, want) * 1.55, -.62, .62)
	v.rudder = move_toward(v.rudder, rate, dt * .84)
	v.yaw += v.rudder * dt
	v.bank = lerpf(v.bank, -v.rudder * .32, 1.0 - exp(-dt * 2.1))
	var pitch := 0.0
	if c.dive > 0:
		pitch = deg_to_rad(-13.0) if int(c.dive_to) == 1 else deg_to_rad(13.0)
	rig.rotation = Vector3(lerp_angle(rig.rotation.x, pitch, 1.0 - exp(-dt * 2.0)), v.yaw, v.bank)
	var trim: Node3D = rig.get_meta("trim")
	trim.rotation = trim.rotation.lerp(v.trim, 1.0 - exp(-dt * 0.8))

func _flicker(t: float) -> void:
	for i in _crafts_v.size():
		var v: Dictionary = _crafts_v[i]
		var bad: bool = v.look in ["flooding", "critical"]
		for g in v.lights:
			(g as Node3D).visible = not bad or sin(t * 17.0 + i) * sin(t * 5.1) > -0.2
		if v.fire:
			var l: OmniLight3D = (v.fire as Node3D).get_child(0)
			l.light_energy = 3.0 + 2.0 * sin(t * 13.0) * sin(t * 4.7 + 1.0)
	for d in uso_node.get_children():
		if d is Decal:
			for l in d.get_children():
				if l is OmniLight3D:
					(l as OmniLight3D).light_energy = maxf(0.0, 2.0 + 2.5 * sin(t * 11.0 + d.position.x) * sin(t * 3.3))

# ---- orders ----

func _unhandled_input(event: InputEvent) -> void:
	var k := event as InputEventKey
	if k == null or not k.pressed or k.echo:
		return
	match k.keycode:
		KEY_ESCAPE:
			if not finished or fight.uso.state != "destroyed":
				return
			_close()
		KEY_1: order("hold0" if k.shift_pressed else "fire0")
		KEY_2: order("hold1" if k.shift_pressed else "fire1")
		KEY_E: order("evade")
		KEY_D: order("dive")
		KEY_C: order("climb")
		KEY_3: order("stance_standoff")
		KEY_4: order("stance_cautious")
		KEY_5: order("stance_standard")
		KEY_6: order("stance_aggressive")
		KEY_7: order("stance_disengage")
		KEY_TAB: order("next")
		KEY_F1, KEY_F2, KEY_F3, KEY_F4: order("craft%d" % (k.keycode - KEY_F1))
		KEY_SPACE: order("pause")
		KEY_MINUS, KEY_KP_SUBTRACT: order("slower")
		KEY_EQUAL, KEY_KP_ADD: order("faster")
		KEY_V: cam.cycle_mode()
		_: return
	get_viewport().set_input_as_handled()

func _on_hud(id: String) -> void:
	order(id)

## Every order, from a button or a key.
func order(id: String) -> void:
	var c_ok: bool = selected >= 0 and selected < fight.crafts.size()
	var n0: int = fight._events.size()
	if id.begins_with("stance_") and c_ok:
		fight.set_stance(selected, id.trim_prefix("stance_"))
	elif id.begins_with("fire") and c_ok:
		fight.fire_now(selected, int(id.trim_prefix("fire")))
	elif id.begins_with("hold") and c_ok:
		var w := int(id.trim_prefix("hold"))
		if w < fight.crafts[selected].weapons.size():
			fight.set_hold(selected, w, not fight.crafts[selected].weapons[w].hold)
	elif id == "cross" and c_ok: # the HUD's button: dive or climb, whichever crosses from where the craft is
		fight.dive(selected)
	elif id == "evade" and c_ok:
		fight.evade(selected)
	elif id in ["dive", "climb"] and c_ok:
		if (id == "dive") == fight.dive_is_down(selected):
			fight.dive(selected)
		else:
			_say("ALREADY " + ("BELOW" if id == "dive" else "ABOVE"))
	elif id.begins_with("craft"):
		var k := int(id.trim_prefix("craft"))
		if k < fight.crafts.size():
			selected = k
			cam.focus = k
	elif id == "next" and fight.crafts.size() > 0:
		selected = (selected + 1) % fight.crafts.size()
		cam.focus = selected
	elif id == "pause":
		paused = not paused
	elif id.begins_with("speed"):
		time_speed = int(id.trim_prefix("speed"))
		paused = false
	elif id == "slower":
		time_speed = maxi(1, time_speed >> 1)
	elif id == "faster":
		time_speed = mini(4, time_speed << 1)
	if wreck != null:
		wreck.set_rate(0.0 if paused else float(time_speed))
	# an order given between steps shows what it did at once (a launch, an evade, a refusal)
	var events: Array = fight._events
	for k in range(n0, events.size()):
		_event(events[k])
	hud.refresh()

# ---- the end ----

func _close() -> void:
	_apply_hits()
	if not result.has("result"):
		result = fight.result(uso_t.hits())
	if grouped:
		set_process(false)
		ended.emit(result)
		return
	Engine.set_meta("tftd_interception_result", result)
	ended.emit(result)
	set_process(false)
	if stay_on_end:
		return
	if setup.get("demo", false) and result.result == "crashed" and not Engine.has_meta("tftd_geo_state"):
		var recovery := demo_recovery(setup, result, fight.uso.type, fight.depth)
		if not recovery.is_empty():
			Engine.remove_meta("tftd_interception_result") # already applied below, never score twice
			Engine.set_meta("tftd_geo_state", recovery.state)
			Engine.set_meta("tftd_mission", recovery.mission)
			get_tree().change_scene_to_file("res://scenes/battle.tscn")
			return
	get_tree().change_scene_to_file(GEOSCAPE)

## Standalone recovery uses a fresh, in-memory campaign. Only the dispatch
## and travel time are skipped. The campaign owns the site and debrief.
static func demo_recovery(config: Dictionary, outcome: Dictionary, uso_type: String, depth: int) -> Dictionary:
	if outcome.get("result") != "crashed" or not config.get("demo", false):
		return {}
	var state := preload("res://geoscape/geo_state.gd").new_game()
	state.sites.clear() # discard the starter Survey Ship
	var target: Dictionary = state.usos[0]
	target.type = uso_type
	target.depth = depth
	var report := outcome.duplicate(true)
	report.uso_id = target.id
	# Demo ids start at one and can collide with campaign ids. Give each
	# interceptor its own campaign record, separate from the recovery Triton.
	var transport: Dictionary = state.crafts[0]
	var template: Dictionary = state.crafts.pop_back()
	for c in config.crafts:
		var craft := template.duplicate(true)
		var key: String = {"LEVIATHAN":"LEVIATH", "HAMMERHEAD":"HAMMER"}.get(c.type, c.type)
		craft.merge({"id":state.take_id(), "name":c.name, "type":key, "weapons":c.weapons.duplicate(true),
			"fuel":state.CRAFT_TYPES[key].fuel, "lat":target.lat, "lon":target.lon}, true)
		state.crafts.append(craft)
		for r in report.crafts:
			if r.id == c.id:
				r.id = craft.id
				break
	state.apply_interception(report)
	if state.sites.is_empty():
		return {}
	var site: Dictionary = state.sites[0]
	state.send_craft(transport.id, "site", site.id)
	transport.lat = site.lat
	transport.lon = site.lon
	transport.status = "there"
	state.clock.paused = true
	return {"state":state, "mission":state.mission_for(transport)}

## Average and worst frame times in ms over the last frames (the report).
func frame_stats() -> Dictionary:
	if frame_ms.is_empty():
		return {"avg": 0.0, "max": 0.0}
	var s := 0.0
	for x in frame_ms:
		s += x
	return {"avg": s / frame_ms.size(), "max": frame_ms.max()}
