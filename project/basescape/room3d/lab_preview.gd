extends Node3D
## A laboratory as a 3D room: the room model built in Blender (cache/base/models/Laboratory.glb, in metres), its 50
## scientists at the benches, round the autopsy table and walking the free floor, and an Aquatoid Soldier opened on
## the table under the surgical lamp.
##
## Camera: right-drag or the arrow keys to orbit, middle-drag (or shift + right-drag) or W A S D to pan, the wheel or
## +/- to zoom, a left click on a person or the table to look at it, R or Home to go back to the start; T shows the
## ceiling, L the overhead light's shadows, Esc quits. The walls between the camera and the room are cut away.
##
## Places are worked out in metres in the room's own axes (Godot: x east, y up, z south) and put into the scene at
## SCALE (metres -> battle units): the people are at their own size, about 2.6 units (1.8 m) tall.

const Lab := preload("res://basescape/room3d/lab_people.gd")
const SCALE := Lab.SCALE
const ROOM_NAME := "Laboratory"
const LABEL := "Laboratory - 50 scientists - autopsy: Aquatoid Soldier"

## Furniture on the floor in metres (x0, z0, x1, z1): nobody stands inside these. The autopsy platform is apart:
## only the autopsy team is on it.
const FURNITURE: Array[Rect2] = [
	Rect2(-4.2, 0.75, 0.7, 3.45), Rect2(-4.2, -4.2, 0.7, 3.45),   # west benches (terminals)
	Rect2(3.5, 0.75, 0.7, 3.45), Rect2(3.5, -4.2, 0.7, 3.45),     # east benches (microscopes, centrifuges)
	Rect2(-2.85, -4.2, 2.1, 0.7), Rect2(0.75, -4.2, 2.1, 0.7),    # north: tanks, analysers
	Rect2(-2.8, 3.85, 2.0, 0.35), Rect2(0.75, 3.5, 2.1, 0.7),     # south: display wall, sample bench
	Rect2(-1.05, -0.38, 2.1, 0.76),                               # the autopsy table
	Rect2(1.3, 0.62, 0.6, 0.4),                                   # instrument trolley
	Rect2(1.42, -1.04, 0.4, 0.32),                                # scanner foot
	Rect2(-1.78, -1.02, 0.56, 0.4),                               # specimen tray
	Rect2(-1.77, 0.63, 0.44, 0.44),                               # scan monitor
]
const PLATFORM := Rect2(-1.9, -1.15, 3.8, 2.3)

## The free floor's waypoints (metres): the ring round the platform, with a stop before each place on it so that the
## last steps go straight in, between the people standing either side.
const NODES := {
	"nw": Vector2(-2.35, -1.65), "n_ring": Vector2(0, -1.65), "n44": Vector2(1.65, -1.65), "ne": Vector2(2.35, -1.65),
	"w_ring": Vector2(-2.35, 0), "e_ring": Vector2(2.35, 0),
	"sw": Vector2(-2.35, 1.65), "s_ring": Vector2(0, 1.65), "s46": Vector2(1.0, 1.65), "s47": Vector2(1.7, 1.65),
	"se": Vector2(2.35, 1.65),
}
const EDGES := [["nw", "n_ring"], ["n_ring", "n44"], ["n44", "ne"], ["ne", "e_ring"], ["e_ring", "se"],
	["se", "s47"], ["s47", "s46"], ["s46", "s_ring"], ["s_ring", "sw"], ["sw", "w_ring"], ["w_ring", "nw"]]
## Where the walkers go: the stand spots that are theirs, and a few free places (the paths to the doors and the gaps
## between the benches), each joined to a waypoint of the ring; what a person there faces (a point in metres, or ""
## for the table). Every place is a body's width and more off the walkers' lanes.
const PLACES := {
	"Spot_33": ["sw", Vector2(-1.8, 4.2)], "Spot_42": ["nw", ""], "Spot_44": ["n44", ""], "Spot_45": ["ne", ""],
	"Spot_46": ["s46", ""], "Spot_47": ["s47", ""], "Spot_48": ["se", ""],
	"look_tanks": ["n_ring", Vector2(-1.1, -4.2)], "look_out": ["s_ring", Vector2(0, 5.0)],
	"east_gap": ["e_ring", Vector2(3.15, -1.1)], "west_gap": ["w_ring", Vector2(-3.15, 1.1)],
}
const FREE_PLACES := {"look_tanks": Vector2(0.0, -3.2), "look_out": Vector2(0.0, 3.5),
	"east_gap": Vector2(3.25, 0.0), "west_gap": Vector2(-3.25, 0.0)}
const WALKER_SPOTS := ["Spot_33", "Spot_42", "Spot_44", "Spot_45", "Spot_46", "Spot_47", "Spot_48"]
const MAX_MOVING := 3      # walkers on their way at once
const LANE := 0.33          # walkers keep this far to the right of a path's middle (metres): two lanes pass clear
const R_CLEAR := 0.62       # units (0.41 m): a walker comes no nearer than this to anyone, centre to centre
const LOOK := 0.9           # units: how far ahead a walker makes sure its way is clear
const TURNS := [0.0, -0.3, 0.3, -0.6, 0.6, -0.95, 0.95]   # ways tried round someone, to the right first

## The walls (Wall_<side>, Door_<side>) between the camera and the room are cut away (lab_people.gd).
const WALL_AT := 4.3        # metres from the middle to the wall's middle

## The surgical lamps' heads as the room model has them (metres, Godot axes), and where they shine.
const LAMP_BIG := Vector3(-0.25, 2.3, -0.92)
const LAMP_SMALL := Vector3(-0.95, 2.38, 0.82)

var room: Node3D
var lab: Lab                 # the people and the body (lab_people.gd, shared with the 3D base)
var spots := {}              # name -> {pos: Vector3 (metres), facing: Vector3, kind, station}
var marks := {}
var people: Array = []       # every scientist: {unit, spot, kind, walker, ...}
var corpse: Node3D
var table_top := Vector3()   # metres
var cam: Camera3D
var hud: Label
var _orbit := {"target": Vector3(0.4, 1.2, 0.3), "yaw": deg_to_rad(38.0), "pitch": deg_to_rad(50.0), "dist": 19.5}
var _orbit_goal := {}
var _home := {}
var _rng := RandomNumberGenerator.new()
var _reserved := {}          # place -> walker index
var _frame_ms := 0.0
var _walls := {}             # side -> [nodes]
var load_error := ""

static func glb_path() -> String:
	return ProjectSettings.globalize_path("res://").path_join("../cache/base/models/%s.glb" % ROOM_NAME).simplify_path()

static func spots_path() -> String:
	return ProjectSettings.globalize_path("res://").path_join("../cache/base/models/%s_spots.json" % ROOM_NAME).simplify_path()

static func u(v: Vector3) -> Vector3:   # metres -> scene units
	return v * SCALE

static func m2(v: Vector2, y := 0.0) -> Vector3:
	return Vector3(v.x, y, v.y) * SCALE

static func flat(v: Vector3) -> Vector3:
	return Vector3(v.x, 0.0, v.z)

func _ready() -> void:
	lab = Lab.new(self, 1998)
	_rng = lab.rng
	people = lab.people
	_load_spots()
	_load_room()
	if room == null:
		return
	_lights_and_world()
	_place_people()
	_camera_and_hud()
	lab.place_corpse("AQUA", room)
	corpse = lab.corpse

# --- the room --------------------------------------------------------------------------------------------------------

func _load_spots() -> void:
	if not lab.load_spots(spots_path()):
		load_error = "no " + spots_path()
		push_error(load_error)
		return
	spots = lab.spots
	marks = lab.marks
	table_top = lab.table_top

func _load_room() -> void:
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	var err := doc.append_from_file(glb_path(), st)
	if err != OK:
		load_error = "cannot read %s (%d)" % [glb_path(), err]
		push_error(load_error)
		return
	preload("res://basescape/base3d.gd").mipmapped(st)
	room = doc.generate_scene(st) as Node3D
	room.name = "Room3D"
	room.scale = Vector3.ONE * SCALE
	add_child(room)
	# Take the spots from the model itself where it has them (the JSON is the same, for when it has not).
	lab.spots_from_model(room)
	table_top = lab.table_top
	var roof := room.get_node_or_null("Shell_Roof") as Node3D
	if roof:
		roof.visible = false
	_walls = Lab.walls_of(room)
	for mi in room.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		# Glass, fluids, lights and the floor's grating need no shadows; the walls cast none on the inside either.
		var nm := String(m.name)
		if nm.ends_with("glass") or nm.contains("fluid") or nm.contains("glow") or nm.contains("led") \
				or nm.contains("screen") or nm.contains("viewport") or nm.contains("board") or nm.contains("light_panel"):
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# The surgical lamps' cells: bright, but not a blinding blur when seen from below (the model's glow is for an
		# offline render).
		if nm.contains("lamp_glow") and m.mesh:
			for si in m.mesh.get_surface_count():
				var mat := m.mesh.surface_get_material(si) as StandardMaterial3D
				if mat:
					mat = mat.duplicate()
					mat.emission_energy_multiplier = 1.1
					m.set_surface_override_material(si, mat)

# --- lights and air ---------------------------------------------------------------------------------------------------

func _lights_and_world() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.02, 0.07, 0.10)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.42, 0.58, 0.66)
	env.ambient_light_energy = 0.42
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.0
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.5
	env.glow_hdr_scale = 1.4
	env.ssao_enabled = true
	env.ssao_radius = 1.2
	env.ssao_intensity = 1.6
	env.fog_enabled = true
	env.fog_light_color = Color(0.05, 0.16, 0.20)
	env.fog_density = 0.01
	env.adjustment_enabled = true
	env.adjustment_saturation = 0.92
	env.adjustment_contrast = 1.1
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	# Half-size ambient occlusion: the same look in a close view for a good deal less of the frame.
	RenderingServer.environment_set_ssao_quality(RenderingServer.ENV_SSAO_QUALITY_LOW, true, 0.5, 2, 50.0, 300.0)
	var lights := Node3D.new()
	lights.name = "Lights"
	add_child(lights)
	# The ceiling panels: cool white, soft, no shadows (fifty people and ten cube maps would be too many).
	for key in marks:
		if not String(key).begins_with("Light_"):
			continue
		var p: Array = marks[key].position
		var l := OmniLight3D.new()
		l.name = String(key)
		l.position = u(Vector3(p[0], p[1] - 0.25, p[2]))
		l.light_color = Color(0.82, 0.93, 1.0)
		l.light_energy = 1.05
		l.omni_range = 7.5
		l.omni_attenuation = 1.1
		l.light_specular = 0.3
		lights.add_child(l)
	# One broad light from above. Its shadows are off unless asked for (L): each shadowed light draws all fifty people
	# again; a soft blob under each person stands in for them.
	var s := SpotLight3D.new()
	s.name = "Overhead"
	s.position = u(Vector3(0.0, 3.0, 0.0))
	s.rotation = Vector3(-PI / 2, 0, 0)
	s.spot_angle = 80.0
	s.spot_range = 9.0
	s.spot_attenuation = 0.5
	s.light_energy = 1.7
	s.light_color = Color(0.85, 0.94, 1.0)
	s.shadow_enabled = false
	s.shadow_blur = 1.5
	lights.add_child(s)
	# The surgical lamps: from their heads beside the table, slanting in onto the chest and the head.
	var chest_aim := u(table_top + Vector3(-0.05, 0.05, 0))
	var lamp := SpotLight3D.new()
	lamp.name = "SurgicalLamp"
	lights.add_child(lamp)
	lamp.position = u(LAMP_BIG + (table_top - LAMP_BIG).normalized() * 0.12)
	lamp.look_at(chest_aim, Vector3.UP)
	lamp.spot_angle = 17.0
	lamp.spot_range = 6.0
	lamp.light_energy = 4.0
	lamp.light_color = Color(1.0, 0.98, 0.92)
	lamp.light_specular = 0.12
	lamp.shadow_enabled = true
	lamp.shadow_blur = 0.6
	var lamp2 := SpotLight3D.new()
	lamp2.name = "SatelliteLamp"
	lights.add_child(lamp2)
	lamp2.position = u(LAMP_SMALL + (table_top + Vector3(-0.6, 0, 0) - LAMP_SMALL).normalized() * 0.1)
	lamp2.look_at(u(table_top + Vector3(-0.45, 0.1, 0)), Vector3.UP)
	lamp2.spot_angle = 16.0
	lamp2.spot_range = 5.0
	lamp2.light_energy = 1.8
	lamp2.light_specular = 0.08
	lamp2.light_color = Color(0.95, 0.98, 1.0)
	# The sea's blue at the viewports (east wall, north wall) and the tanks' green.
	for v in [[Vector3(3.9, 1.8, -2.45), Color(0.2, 0.55, 0.9)], [Vector3(3.9, 1.8, 2.45), Color(0.2, 0.55, 0.9)],
			[Vector3(1.8, 1.8, -3.9), Color(0.2, 0.55, 0.9)], [Vector3(-1.8, 1.4, -3.6), Color(0.3, 0.95, 0.6)],
			[Vector3(-1.8, 1.5, 3.7), Color(0.3, 0.75, 0.95)]]:
		var g := OmniLight3D.new()
		g.name = "Glow"
		g.position = u(v[0])
		g.light_color = v[1]
		g.light_energy = 1.4
		g.omni_range = 4.0
		g.omni_attenuation = 1.6
		g.light_specular = 0.1
		lights.add_child(g)

# --- the people ----------------------------------------------------------------------------------------------------

## A scientist at every spot, at work there (lab_people.gd); the body on the table is lab.place_corpse()'s.
func _place_people() -> void:
	var i := 0
	for name in lab.spot_names():
		if not lab.add_scientist(name, i).is_empty():
			i += 1
	# The walkers: they start at their spots, and set off one by one.
	var things := ["case", "clipboard", "tablet", "clipboard", "case", "tablet", "clipboard"]
	for p in people:
		if not p.spot in WALKER_SPOTS and p.unit.get_busy() == 4:
			_carry(p)
		if p.spot in WALKER_SPOTS:
			p.carries = things[WALKER_SPOTS.find(p.spot)]
			p.walker = true
			p.place = p.spot
			p.wait = _rng.randf_range(0.5, 9.0)
			p.route = []
			p.blocked = 0.0
			p.side = -1.0
			p.speed = _rng.randf_range(1.6, 2.1)
			_reserved[p.place] = p.index
			_settle(p)
			_carry(p)

func _carry(p: Dictionary) -> void:
	lab.carry(p)

# --- walking ------------------------------------------------------------------------------------------------------------

func place_point(place: String) -> Vector2:   # metres
	if spots.has(place):
		var v: Vector3 = spots[place].pos
		return Vector2(v.x, v.z)
	return FREE_PLACES[place]

## The waypoints from one waypoint to another, by the shortest way over the graph.
func _route(a: String, b: String) -> Array:
	var dist := {a: 0.0}
	var prev := {}
	var open := [a]
	while not open.is_empty():
		open.sort_custom(func(x, y): return dist[x] < dist[y])
		var n: String = open.pop_front()
		if n == b:
			break
		for e in EDGES:
			var o := ""
			if e[0] == n: o = e[1]
			elif e[1] == n: o = e[0]
			else: continue
			var d: float = dist[n] + (NODES[n] as Vector2).distance_to(NODES[o])
			if not dist.has(o) or d < dist[o]:
				dist[o] = d
				prev[o] = n
				if not o in open: open.append(o)
	var path := [b]
	while path[0] != a:
		if not prev.has(path[0]):
			return [a, b]
		path.push_front(prev[path[0]])
	return path

## The points a walker goes through from a point to a place (metres), kept to the right of each path's middle.
func walk_points_from(start: Vector2, first_node: String, to_place: String) -> PackedVector2Array:
	var mid: Array = []
	for n in _route(first_node, PLACES[to_place][0]):
		mid.append(NODES[n])
	var pts := PackedVector2Array()
	var all: Array = [start] + mid + [place_point(to_place)]
	for k in range(1, all.size() - 1):
		var a: Vector2 = all[k - 1]
		var p: Vector2 = all[k]
		var b: Vector2 = all[k + 1]
		var d1 := (p - a).normalized() if p.distance_to(a) > 0.01 else (b - p).normalized()
		var d2 := (b - p).normalized() if b.distance_to(p) > 0.01 else d1
		var r1 := Vector2(-d1.y, d1.x)   # right of the way, seen from above with z south
		var r2 := Vector2(-d2.y, d2.x)
		var r := (r1 + r2)
		r = r.normalized() / max(0.5, r.normalized().dot(r1)) if r.length() > 0.01 else r1
		pts.append(p + r * LANE)
	pts.append(all[-1])
	return pts

func walk_points(from_place: String, to_place: String) -> PackedVector2Array:
	return walk_points_from(place_point(from_place), PLACES[from_place][0], to_place)

## Whether the floor is free of furniture, the platform and the walls here (metres), with room for a body.
func floor_ok(q: Vector2) -> bool:
	if absf(q.x) > 3.85 or absf(q.y) > 3.85 or PLATFORM.grow(0.08).has_point(q):
		return false
	for r in FURNITURE:
		if (r as Rect2).grow(0.2).has_point(q):
			return false
	return true

## Whether a person could stand here (metres): free floor, clear of everyone else but the one asking.
func free_floor(q: Vector2, who := -1) -> bool:
	if not floor_ok(q):
		return false
	for o in people:
		if o.index != who and Vector2(o.unit.position.x, o.unit.position.z).distance_to(q * SCALE) < R_CLEAR:
			return false
	return true

func _set_off(p: Dictionary) -> bool:
	var choices: Array = PLACES.keys().filter(func(k): return k != p.place and not _reserved.has(k))
	if choices.is_empty():
		return false
	var to: String = choices[_rng.randi() % choices.size()]
	_reserved.erase(p.place)
	_reserved[to] = p.index
	_go(p, walk_points(p.place, to), to)
	return true

func _go(p: Dictionary, pts: PackedVector2Array, to: String) -> void:
	p.route = []
	for q in pts:
		p.route.append(Vector3(q.x, spots[p.spot].pos.y, q.y) * SCALE)
	p.place = to
	p.blocked = 0.0
	p.unit.set_busy(0)
	_carry(p)

## Kept waiting a long while (two walkers face to face, each waiting for the other): the one who gives way goes
## somewhere else, from where it stands by the nearest waypoint.
func _reroute(p: Dictionary) -> void:
	var at: Vector3 = p.unit.position / SCALE
	var here := Vector2(at.x, at.z)
	var choices: Array = PLACES.keys().filter(func(k): return k != p.place and not _reserved.has(k))
	if choices.is_empty():
		p.blocked = 0.0
		return
	var near := ""
	for n in NODES:
		if near == "" or here.distance_to(NODES[n]) < here.distance_to(NODES[near]):
			near = n
	var to: String = choices[_rng.randi() % choices.size()]
	_reserved.erase(p.place)
	_reserved[to] = p.index
	_go(p, walk_points_from(here, near, to), to)

func _settle(p: Dictionary) -> void:
	var unit = p.unit
	var face = PLACES[p.place][1]
	var at := place_point(p.place)
	var look := Vector2(table_top.x, table_top.z) if face is String else face as Vector2
	# Someone close by: turn to talk.
	var mate = null
	for o in people:
		if o == p or o.unit.is_walking() or (o.walker and not o.route.is_empty()):
			continue
		var op: Vector3 = o.unit.position / SCALE
		if Vector2(op.x, op.z).distance_to(at) < 1.0 and (o.walker or String(o.kind) == "stand"):
			mate = o
			break
	if mate != null and _rng.randf() < 0.7:
		var mp: Vector3 = mate.unit.position / SCALE
		look = Vector2(mp.x, mp.z)
		unit.set_busy(0)
		if mate.walker:
			mate.unit.face_toward(unit.position)
			mate.unit.set_busy(0)
	else:
		unit.set_busy(4 if p.get("carries", "") != "case" and _rng.randf() < 0.65 else 0)
	unit.face_toward(m2(look))

func _process(dt: float) -> void:
	_frame_ms = lerp(_frame_ms, dt * 1000.0, 0.05)
	_walkers(dt)
	_camera(dt)
	if hud:
		hud.text = "%s\n%.1f ms a frame" % [LABEL, _frame_ms]

func _walkers(dt: float) -> void:
	var moving := people.filter(func(q): return q.walker and not q.route.is_empty()).size()
	for p in people:
		if not p.walker:
			continue
		if p.route.is_empty():
			p.wait -= dt
			if p.wait <= 0.0:
				if moving < MAX_MOVING and _set_off(p):
					moving += 1
				else:
					p.wait = _rng.randf_range(1.0, 4.0)
			continue
		_steer(p, dt)

## One walker's step this frame: on along its route, round anyone in the way if it can, else waiting; nobody comes
## nearer to anyone than R_CLEAR, and the way ahead is free floor.
func _steer(p: Dictionary, dt: float) -> void:
	var unit = p.unit
	var at: Vector3 = unit.position
	# A waypoint passed: on to the next a little before it, so that it turns as it walks instead of stopping.
	while p.route.size() > 1 and flat(p.route[0] - at).length() < 0.35:
		p.route.pop_front()
	var goal: Vector3 = p.route[0]
	var to := flat(goal - at)
	var dist := to.length()
	if p.route.size() == 1 and dist < 0.01:
		p.route.clear()
		unit.stop_walking()
		p.blocked = 0.0
		p.waits_for = -1
		_settle(p)
		_carry(p)
		p.wait = _rng.randf_range(5.0, 16.0)
		return
	var want: Vector3 = to / max(dist, 1e-4)
	var look: float = min(LOOK, dist)
	var dir := Vector3()
	var order: Array = TURNS if p.side < 0.0 else TURNS.map(func(a): return -a)
	for a in order:
		var d: Vector3 = want.rotated(Vector3.UP, a)
		var l: float = look if a == 0.0 else clampf(look, 0.35, 0.6)
		if _way_clear(p, at, d, l):
			dir = d
			if a != 0.0:
				p.side = signf(a)
			break
	if dir == Vector3():
		p.blocked += dt
		if unit.is_walking():
			unit.stop_walking()
		# Two who wait for each other: the later one gives way after a while, the other a while after.
		if p.blocked > (3.0 if p.waits_for > p.index or p.waits_for < 0 else 6.0):
			_reroute(p)
		return
	p.blocked = 0.0
	p.waits_for = -1
	var target: Vector3 = goal if dir.is_equal_approx(want) and dist <= LOOK else at + dir * max(look, 0.35)
	target.y = goal.y
	unit.walk_to(target, p.speed)

## Whether a walker at `at` can go l units the way d: free floor, and nobody within R_CLEAR of the way.
func _way_clear(p: Dictionary, at: Vector3, d: Vector3, l: float) -> bool:
	for f in [0.5, 1.0]:
		var q: Vector3 = (at + d * l * f) / SCALE
		if not floor_ok(Vector2(q.x, q.z)):
			return false
	for o in people:
		if o == p:
			continue
		var op: Vector3 = o.unit.position
		var rel := flat(op - at)
		var now := rel.length()
		if now < R_CLEAR:
			if rel.dot(d) > 0.0:
				p.waits_for = o.index
				return false   # already close: only away from them
			continue
		var t := clampf(rel.dot(d) / l, 0.0, 1.0)
		if flat(op - (at + d * l * t)).length() < R_CLEAR:
			p.waits_for = o.index
			return false
	return true

# --- camera ----------------------------------------------------------------------------------------------------------

func _camera_and_hud() -> void:
	cam = Camera3D.new()
	cam.name = "Camera"
	cam.fov = 40.0
	cam.near = 0.1
	cam.far = 200.0
	add_child(cam)
	cam.current = true
	_home = _orbit.duplicate()
	_orbit_goal = _orbit.duplicate()
	_apply_orbit()
	var layer := CanvasLayer.new()
	add_child(layer)
	hud = Label.new()
	hud.text = LABEL
	hud.position = Vector2(14, 10)
	hud.add_theme_color_override("font_color", Color(0.75, 0.93, 0.95))
	hud.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8))
	hud.add_theme_font_size_override("font_size", 16)
	layer.add_child(hud)
	var help := Label.new()
	help.text = "right-drag / arrows: orbit   middle-drag / WASD: pan   wheel: zoom   click: look at a person or the table   R: reset   T: ceiling   L: shadows"
	help.add_theme_color_override("font_color", Color(0.55, 0.72, 0.75))
	help.add_theme_font_size_override("font_size", 12)
	help.anchor_top = 1.0
	help.anchor_bottom = 1.0
	help.offset_left = 14
	help.offset_top = -26
	layer.add_child(help)

## Views for pictures and tests: "home", "autopsy", "body", "bench".
func set_view(view: String) -> void:
	match view:
		"autopsy":
			_orbit_goal = {"target": u(table_top) + Vector3(-0.3, 0.1, 0), "yaw": deg_to_rad(28.0), "pitch": deg_to_rad(34.0), "dist": 6.2}
		"body":
			_orbit_goal = {"target": u(table_top) + Vector3(-0.2, 0.2, 0), "yaw": deg_to_rad(5.0), "pitch": deg_to_rad(62.0), "dist": 3.6}
		"bench":
			_orbit_goal = {"target": u(Vector3(-3.4, 1.15, -2.4)), "yaw": deg_to_rad(65.0), "pitch": deg_to_rad(22.0), "dist": 6.5}
		_:
			_orbit_goal = _home.duplicate()
	_orbit = _orbit_goal.duplicate()
	_apply_orbit()

func _apply_orbit() -> void:
	var o := _orbit
	var dir := Vector3(sin(o.yaw) * cos(o.pitch), sin(o.pitch), cos(o.yaw) * cos(o.pitch))
	cam.position = o.target + dir * o.dist
	cam.look_at(o.target, Vector3.UP)
	_cut_walls()

## The walls the camera is outside of are hidden, so that it always looks into the room.
func _cut_walls() -> void:
	var cut := Lab.sides_to_cut(cam.position / SCALE, WALL_AT)
	for side in _walls:
		for w in _walls[side]:
			w.visible = not cut.has(side)

## Pans the target over the floor: by (right, forward) in the camera's own frame, units.
func pan(right: float, forward: float) -> void:
	var r := cam.global_basis.x
	r.y = 0
	var f := -cam.global_basis.z
	f.y = 0
	if f.length() < 0.05:
		f = cam.global_basis.y
		f.y = 0
	var t: Vector3 = _orbit_goal.target + r.normalized() * right + f.normalized() * forward
	var lim := 4.2 * SCALE
	t.x = clampf(t.x, -lim, lim)
	t.z = clampf(t.z, -lim, lim)
	_orbit_goal.target = t

func _camera(dt: float) -> void:
	if cam == null:
		return
	var turn := 1.6 * dt
	if Input.is_key_pressed(KEY_LEFT): _orbit_goal.yaw -= turn
	if Input.is_key_pressed(KEY_RIGHT): _orbit_goal.yaw += turn
	if Input.is_key_pressed(KEY_UP): _orbit_goal.pitch = clamp(_orbit_goal.pitch + turn * 0.6, deg_to_rad(8), deg_to_rad(88))
	if Input.is_key_pressed(KEY_DOWN): _orbit_goal.pitch = clamp(_orbit_goal.pitch - turn * 0.6, deg_to_rad(8), deg_to_rad(88))
	if Input.is_key_pressed(KEY_EQUAL) or Input.is_key_pressed(KEY_KP_ADD): _orbit_goal.dist = max(2.5, _orbit_goal.dist * (1.0 - dt))
	if Input.is_key_pressed(KEY_MINUS) or Input.is_key_pressed(KEY_KP_SUBTRACT): _orbit_goal.dist = min(45.0, _orbit_goal.dist * (1.0 + dt))
	var step: float = dt * clampf(_orbit_goal.dist * 0.6, 2.0, 12.0)
	if Input.is_key_pressed(KEY_A): pan(-step, 0.0)
	if Input.is_key_pressed(KEY_D): pan(step, 0.0)
	if Input.is_key_pressed(KEY_W): pan(0.0, step)
	if Input.is_key_pressed(KEY_S): pan(0.0, -step)
	var k: float = min(1.0, dt * 6.0)
	_orbit.target = (_orbit.target as Vector3).lerp(_orbit_goal.target, k)
	_orbit.yaw = lerp_angle(_orbit.yaw, _orbit_goal.yaw, k)
	_orbit.pitch = lerp(_orbit.pitch, _orbit_goal.pitch, k)
	_orbit.dist = lerp(_orbit.dist, _orbit_goal.dist, k)
	_apply_orbit()

func _unhandled_input(ev: InputEvent) -> void:
	if cam == null:
		return
	if ev is InputEventMouseMotion:
		var panning: bool = (ev.button_mask & MOUSE_BUTTON_MASK_MIDDLE) != 0 or ((ev.button_mask & MOUSE_BUTTON_MASK_RIGHT) != 0 and ev.shift_pressed)
		if panning:
			var k: float = _orbit_goal.dist * 0.0016
			pan(-ev.relative.x * k, ev.relative.y * k)
		elif ev.button_mask & MOUSE_BUTTON_MASK_RIGHT:
			_orbit_goal.yaw -= ev.relative.x * 0.006
			_orbit_goal.pitch = clamp(_orbit_goal.pitch + ev.relative.y * 0.005, deg_to_rad(8), deg_to_rad(88))
	elif ev is InputEventMouseButton and ev.pressed:
		match ev.button_index:
			MOUSE_BUTTON_WHEEL_UP: _orbit_goal.dist = max(2.5, _orbit_goal.dist * 0.88)
			MOUSE_BUTTON_WHEEL_DOWN: _orbit_goal.dist = min(45.0, _orbit_goal.dist / 0.88)
			MOUSE_BUTTON_LEFT: _pick(ev.position)
	elif ev is InputEventKey and ev.pressed and not ev.echo:
		match ev.keycode:
			KEY_R, KEY_HOME: _orbit_goal = _home.duplicate()
			KEY_L:
				var oh := find_child("Overhead", true, false) as Light3D
				if oh: oh.shadow_enabled = not oh.shadow_enabled
			KEY_T:
				var roof := room.get_node_or_null("Shell_Roof") as Node3D
				if roof: roof.visible = not roof.visible
			KEY_ESCAPE: get_tree().quit()

## A click: the nearest person (a line from feet to head) or the table under the ray.
func _pick(at: Vector2) -> void:
	var from := cam.project_ray_origin(at)
	var dir := cam.project_ray_normal(at)
	var best := INF
	var target = null
	var near := 2.5
	for p in people:
		var unit = p.unit
		var foot: Vector3 = unit.global_position
		var head: Vector3 = foot + Vector3(0, unit.get_body_height(), 0)
		var hit := Geometry3D.get_closest_points_between_segments(from, from + dir * 200.0, foot, head)
		var off: float = hit[0].distance_to(hit[1])
		var along := from.distance_to(hit[0])
		if off < 0.45 and along < best:
			best = along
			target = foot + Vector3(0, unit.get_body_height() * 0.6, 0)
			near = 4.5
	var box := AABB(u(table_top) - Vector3(1.6, 1.6, 0.6), Vector3(3.2, 2.0, 1.2))
	var hit_t = box.intersects_ray(from, dir)
	if hit_t != null and from.distance_to(hit_t) < best + 0.8:   # the table, unless someone is well in front of it
		target = u(table_top) + Vector3(0, 0.1, 0)
		near = 5.5
	if target != null:
		_orbit_goal.target = target
		_orbit_goal.dist = near
		_orbit_goal.pitch = clamp(_orbit_goal.pitch, deg_to_rad(18), deg_to_rad(55))

# --- for tests ---------------------------------------------------------------------------------------------------------

func scientists() -> Array:
	return people.map(func(p): return p.unit)

func frame_ms() -> float:
	return _frame_ms
