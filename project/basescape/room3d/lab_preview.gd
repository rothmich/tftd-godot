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

const SCALE := 1.5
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

## The walls, each a node of the model, by the way they face out (Godot axes): those between the camera and the room
## are cut away, with their doors.
const WALLS := {"N": Vector3(0, 0, -1), "S": Vector3(0, 0, 1), "E": Vector3(1, 0, 0), "W": Vector3(-1, 0, 0)}
const WALL_AT := 4.3        # metres from the middle to the wall's middle

## The surgical lamps' heads as the room model has them (metres, Godot axes), and where they shine.
const LAMP_BIG := Vector3(-0.25, 2.3, -0.92)
const LAMP_SMALL := Vector3(-0.95, 2.38, 0.82)

var room: Node3D
var spots := {}              # name -> {pos: Vector3 (metres), facing: Vector3, kind, station}
var marks := {}
var people: Array = []       # every scientist: {unit, spot, kind, walker, ...}
var corpse: Node3D
var table_top := Vector3()   # metres
var opening := {}            # the opened chest: centre (units, world), radii, rim height; set once the body lies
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
	_rng.seed = 1998
	_load_spots()
	_load_room()
	if room == null:
		return
	_lights_and_world()
	_place_people()
	_camera_and_hud()
	_place_corpse()

# --- the room --------------------------------------------------------------------------------------------------------

func _load_spots() -> void:
	var f := FileAccess.open(spots_path(), FileAccess.READ)
	if f == null:
		load_error = "no " + spots_path()
		push_error(load_error)
		return
	var d: Dictionary = JSON.parse_string(f.get_as_text())
	for s in d.spots:
		var p: Array = s.position
		var fc: Array = s.get("facing", [0, 0, 1])
		spots[s.name] = {"pos": Vector3(p[0], p[1], p[2]), "facing": Vector3(fc[0], fc[1], fc[2]), "kind": s.kind,
			"station": s.get("station", "")}
	marks = d.get("marks", {})
	var t: Array = marks.get("Autopsy_Table", {}).get("position", [0, 1.07, 0])
	table_top = Vector3(t[0], t[1], t[2])

func _load_room() -> void:
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	var err := doc.append_from_file(glb_path(), st)
	if err != OK:
		load_error = "cannot read %s (%d)" % [glb_path(), err]
		push_error(load_error)
		return
	room = doc.generate_scene(st) as Node3D
	room.name = "Room3D"
	room.scale = Vector3.ONE * SCALE
	add_child(room)
	# Take the spots from the model itself where it has them (the JSON is the same, for when it has not).
	for n in room.get_children():
		if String(n.name).begins_with("Spot_") and spots.has(String(n.name)):
			spots[String(n.name)].pos = (n as Node3D).position
			var f: Vector3 = (n as Node3D).basis.z
			spots[String(n.name)].facing = Vector3(f.x, 0, f.z).normalized()
	var roof := room.get_node_or_null("Shell_Roof") as Node3D
	if roof:
		roof.visible = false
	for side in WALLS:
		_walls[side] = []
		for nm in ["Wall_" + side, "Door_" + side]:
			var w := room.get_node_or_null(nm)
			if w:
				_walls[side].append(w)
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

# --- the body on the table ------------------------------------------------------------------------------------------

func _place_corpse() -> void:
	corpse = TftdUnitNode.make("AQUA")
	if corpse == null:
		return
	corpse.name = "AquatoidSoldier"
	add_child(corpse)
	corpse.position = u(table_top)
	corpse.rotation.y = PI / 2   # head to the west, as the room's own stand-in lies
	corpse.lie_on_back()
	corpse.set_head_bend(0.62)   # the chin up, the face to the lamp (it lay with its chin on its chest)
	# The room's stand-in body and its sheet go: this one is opened and covered here, to its own shape.
	for nm in ["Autopsy_Body", "Autopsy_Sheet"]:
		var n := room.get_node_or_null(nm) as Node3D
		if n:
			n.visible = false
	await get_tree().process_frame
	var field := _height_field(_skinned_points(corpse))
	_open_chest(field)
	_make_sheet(field)
	_autopsy_team()

## The corpse's skin as it lies (world, units), worked out from its skeleton the way the renderer skins it: the
## close-up mesh, so that no claw or nodule pokes through the sheet (about a tenth of a second, once).
func _skinned_points(unit: Node3D) -> PackedVector3Array:
	var out := PackedVector3Array()
	var mi := unit.find_child("Body", true, false) as MeshInstance3D
	if mi == null:
		mi = unit.find_child("BodyFar", true, false) as MeshInstance3D
	if mi == null or mi.mesh == null:
		return out
	var skel := mi.get_node_or_null(mi.skeleton) as Skeleton3D
	var skin := mi.skin
	if skel == null or skin == null:
		for v in mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
			out.append(mi.global_transform * v)
		return out
	var binds: Array[Transform3D] = []
	for b in skin.get_bind_count():
		var bone := skin.get_bind_bone(b)
		if bone < 0:
			bone = skel.find_bone(skin.get_bind_name(b))
		binds.append(skel.global_transform * skel.get_bone_global_pose(max(bone, 0)) * skin.get_bind_pose(b))
	for si in mi.mesh.get_surface_count():
		var arr := mi.mesh.surface_get_arrays(si)
		var verts: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var bones: PackedInt32Array = arr[Mesh.ARRAY_BONES]
		var weights: PackedFloat32Array = arr[Mesh.ARRAY_WEIGHTS]
		if bones.is_empty():
			continue
		var k := bones.size() / verts.size()
		for i in verts.size():
			var v := verts[i]
			var p := Vector3()
			for j in k:
				var w := weights[i * k + j]
				if w > 0.0:
					p += (binds[bones[i * k + j]] * v) * w
			out.append(p)
	return out

## The highest skin over each little square of the table (units): {x0, z0, cell, nx, nz, h: PackedFloat32Array}.
func _height_field(pts: PackedVector3Array) -> Dictionary:
	var c := u(table_top)
	var f := {"x0": c.x - 1.65, "z0": c.z - 0.7, "cell": 0.02, "nx": 166, "nz": 71}
	var h := PackedFloat32Array()
	h.resize(f.nx * f.nz)
	h.fill(c.y)
	for p in pts:
		var i := int((p.x - f.x0) / f.cell)
		var k := int((p.z - f.z0) / f.cell)
		if i >= 0 and k >= 0 and i < f.nx and k < f.nz:
			h[i * f.nz + k] = max(h[i * f.nz + k], p.y)
	f.h = h
	return f

func _hf(f: Dictionary, x: float, z: float) -> float:
	var i := clampi(int((x - f.x0) / f.cell), 0, f.nx - 1)
	var k := clampi(int((z - f.z0) / f.cell), 0, f.nz - 1)
	return f.h[i * f.nz + k]

## The highest skin within r of a point.
func _hf_max(f: Dictionary, x: float, z: float, r: float) -> float:
	var best := -INF
	var n := int(ceil(r / f.cell))
	for a in range(-n, n + 1):
		for b in range(-n, n + 1):
			if a * a + b * b <= n * n:
				best = max(best, _hf(f, x + a * f.cell, z + b * f.cell))
	return best

func _bone_at(unit: Node3D, bone: String) -> Vector3:
	var sk := unit.find_children("*", "Skeleton3D", true, false)
	if sk.is_empty():
		return unit.global_position
	var skel := sk[0] as Skeleton3D
	var i := skel.find_bone(bone)
	return skel.global_transform * skel.get_bone_global_pose(i).origin if i >= 0 else unit.global_position

# --- the opened chest ---------------------------------------------------------------------------------------------------

var _flesh_mat: ShaderMaterial

## The chest opened from the collar to the belly: the body's skin is cut away inside an ellipsoid (the unit shader's
## cut_centre / cut_radii), and in the hole a bowl of raw flesh with the ribs along its sides and the organs in it; the
## skin's edges are drawn back on both sides and a spreader holds the ribs apart.
func _open_chest(f: Dictionary) -> void:
	var top := u(table_top).y
	var neck := _bone_at(corpse, "Head")
	var hips := (_bone_at(corpse, "LeftLeg") + _bone_at(corpse, "RightLeg")) * 0.5
	var zc := corpse.global_position.z
	var length := hips.x - neck.x                    # the trunk, neck to hips, along +x
	var cx := neck.x + length * 0.47
	# how wide the trunk is there: where the skin stands well up off the table
	var half := 0.05
	for k in 40:
		var dz := k * 0.01
		if _hf(f, cx, zc + dz) > top + 0.08 and _hf(f, cx, zc - dz) > top + 0.08:
			half = dz
	var skin_top := _hf_max(f, cx, zc, 0.03)
	var rx := length * 0.36
	var rz := clampf(half * 0.62, 0.07, 0.17)
	var ry := clampf((skin_top - top) * 0.62, 0.06, 0.16)
	var centre := Vector3(cx, skin_top - 0.012, zc)
	opening = {"centre": centre, "radii": Vector3(rx, ry, rz), "top": skin_top, "neck": neck, "hips": hips,
		"head_top": _hf_max(f, neck.x - 0.38, zc, 0.06), "head_x": neck.x - 0.38}
	for c in corpse.find_children("*", "MeshInstance3D", true, false):
		(c as MeshInstance3D).set_instance_shader_parameter("cut_centre", Vector4(centre.x, centre.y, centre.z, 1.0))
		(c as MeshInstance3D).set_instance_shader_parameter("cut_radii", Vector4(rx, ry, rz, 0.0))
	var chest := Node3D.new()
	chest.name = "OpenedChest"
	add_child(chest)
	# The bowl: the ellipsoid's lower half seen from inside, raw at the rim and dark in the depths.
	if _flesh_mat == null:
		var sh := Shader.new()
		sh.code = """
shader_type spatial;
render_mode cull_disabled;
uniform vec3 rim_col = vec3(0.55, 0.09, 0.10);
uniform vec3 deep_col = vec3(0.09, 0.01, 0.02);
uniform vec3 back_col = vec3(0.16, 0.42, 0.20);
uniform float wet = 0.28;
uniform bool two_coloured = false;
varying float v_depth;
void vertex() { v_depth = COLOR.r; }
void fragment() {
	float n = fract(sin(dot(floor(UV * vec2(90.0, 40.0)), vec2(12.9898, 78.233))) * 43758.5453);
	vec3 c = mix(rim_col, deep_col, smoothstep(0.0, 1.0, v_depth)) * mix(0.85, 1.1, n);
	bool back = two_coloured && !FRONT_FACING;
	ALBEDO = back ? back_col : c;
	ROUGHNESS = back ? 0.6 : wet;
	SPECULAR = 0.6;
}
"""
		_flesh_mat = ShaderMaterial.new()
		_flesh_mat.shader = sh
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var na := 40
	var nb := 12
	var ring := func(a: float, b: float) -> Vector3:   # a round the rim, b from the rim (0) to the bottom (1)
		var ph := b * PI / 2
		return centre + Vector3(rx * cos(a) * cos(ph), -ry * sin(ph), rz * sin(a) * cos(ph))
	for i in na:
		for j in nb:
			var a0 := TAU * i / na
			var a1 := TAU * (i + 1) / na
			var b0 := float(j) / nb
			var b1 := float(j + 1) / nb
			var quad := [[a0, b0], [a1, b0], [a1, b1], [a0, b1]]
			for t in [0, 2, 1, 0, 3, 2]:
				var q: Array = quad[t]
				var p: Vector3 = ring.call(q[0], q[1])
				st.set_color(Color(q[1], 0, 0))
				st.set_uv(Vector2(q[0] / TAU, q[1]))
				st.set_normal((centre - p).normalized())
				st.add_vertex(p)
	var bowl := MeshInstance3D.new()
	bowl.name = "Cavity"
	bowl.mesh = st.commit()
	bowl.material_override = _flesh_mat
	bowl.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	chest.add_child(bowl)
	# The ribs: pale arcs down each side wall.
	var bone_mat := _mat("rib", Color(0.80, 0.78, 0.62), 0.0, 0.45)
	for xi in 5:
		var fx := -0.62 + xi * 0.31
		var kx := sqrt(max(0.0, 1.0 - fx * fx))
		for sgn in [-1.0, 1.0]:
			var pts := PackedVector3Array()
			for t in 7:
				var ph := 0.12 + t / 6.0 * 0.75
				pts.append(centre + Vector3(rx * fx, -ry * kx * sin(ph) * 0.97, sgn * rz * kx * cos(ph) * 0.96))
			_tube(chest, pts, 0.014, bone_mat)
	# The organs, sunk in it: the heart, two lungs, a liver, glistening.
	for o in [[Vector3(-0.22, -0.12, 0.12), Vector3(0.24, 0.30, 0.28), Color(0.30, 0.05, 0.10), "heart"],
			[Vector3(-0.15, -0.10, -0.42), Vector3(0.42, 0.28, 0.26), Color(0.40, 0.27, 0.40), "lung"],
			[Vector3(-0.15, -0.10, 0.48), Vector3(0.42, 0.28, 0.22), Color(0.40, 0.27, 0.40), "lung"],
			[Vector3(0.45, -0.14, -0.05), Vector3(0.28, 0.26, 0.40), Color(0.38, 0.31, 0.09), "liver"],
			[Vector3(0.20, -0.25, 0.30), Vector3(0.15, 0.18, 0.17), Color(0.20, 0.32, 0.12), "gland"]]:
		var mi := MeshInstance3D.new()
		var sp := SphereMesh.new()
		sp.radius = 1.0
		sp.height = 2.0
		sp.radial_segments = 20
		sp.rings = 10
		mi.mesh = sp
		mi.name = "Organ_" + String(o[3])
		var rr: Vector3 = o[1]
		mi.scale = Vector3(rx * rr.x, ry * rr.y, rz * rr.z)
		var at: Vector3 = o[0]
		mi.position = centre + Vector3(rx * at.x, -ry * (0.55 - at.y), rz * at.z)
		mi.material_override = _mat("organ_" + String(o[3]), o[2], 0.0, 0.22)
		chest.add_child(mi)
	# The skin drawn back along both sides: a flap each, green above and raw beneath, pinned back by clamps.
	var steel := _mat("tool_steel", Color(0.88, 0.90, 0.93), 0.85, 0.15, 0.25)
	for sgn in [-1.0, 1.0]:
		var stf := SurfaceTool.new()
		stf.begin(Mesh.PRIMITIVE_TRIANGLES)
		var n := 16
		var rows := []
		for i in n + 1:
			var fx := lerpf(-0.86, 0.86, float(i) / n)
			var kz := sqrt(max(0.0, 1.0 - fx * fx))
			var x := centre.x + rx * fx
			var z_in: float = zc + sgn * (rz * kz)
			var row := []
			for w in 4:   # from the cut edge out over the skin, lifting and turning back
				var dz: float = [0.0, 0.025, 0.055, 0.075][w]
				var lift: float = [0.012, 0.03, 0.03, 0.016][w]
				var z: float = z_in + sgn * dz
				row.append(Vector3(x, _hf(f, x, z_in + sgn * 0.01) + lift, z))
			rows.append(row)
		for i in n:
			for w in 3:
				var a: Vector3 = rows[i][w]
				var b: Vector3 = rows[i + 1][w]
				var c: Vector3 = rows[i + 1][w + 1]
				var d: Vector3 = rows[i][w + 1]
				for v in ([a, b, c, a, c, d] if sgn > 0 else [a, c, b, a, d, c]):
					stf.add_vertex(v)
		stf.generate_normals()
		var flap := MeshInstance3D.new()
		flap.name = "Flap"
		flap.mesh = stf.commit()
		var fm := _flesh_mat.duplicate() as ShaderMaterial
		fm.set_shader_parameter("rim_col", Color(0.20, 0.44, 0.22))
		fm.set_shader_parameter("deep_col", Color(0.20, 0.44, 0.22))
		fm.set_shader_parameter("back_col", Color(0.45, 0.07, 0.09))
		fm.set_shader_parameter("wet", 0.4)
		fm.set_shader_parameter("two_coloured", true)
		flap.material_override = fm
		chest.add_child(flap)
		for i in 2:   # small clamps holding the flap back
			var x := centre.x + rx * (-0.4 + i * 0.8)
			var z_in: float = zc + sgn * rz * sqrt(max(0.0, 1.0 - 0.16))
			var base := Vector3(x, _hf(f, x, z_in + sgn * 0.01) + 0.035, z_in + sgn * 0.04)
			_tube(chest, PackedVector3Array([base, base + Vector3(0.0, 0.015, sgn * 0.05)]), 0.008, steel)
	# The rib spreader: a toothed bar across the cavity at its head end, two arms down into it holding the sides.
	var bar_y := skin_top + 0.05
	var bx := centre.x - rx * 0.92
	_tube(chest, PackedVector3Array([Vector3(bx, bar_y, zc - rz - 0.10), Vector3(bx, bar_y, zc + rz + 0.10)]), 0.013, steel)
	for sgn in [-1.0, 1.0]:
		var z: float = zc + sgn * (rz * 0.86)
		_tube(chest, PackedVector3Array([Vector3(bx, bar_y, z), Vector3(bx + 0.03, bar_y - 0.02, z),
			Vector3(bx + 0.05, centre.y - ry * 0.35, z)]), 0.010, steel)
		_box(chest, Vector3(0.12, 0.07, 0.008), Vector3(bx + 0.09, centre.y - ry * 0.3, z), steel)
	_box(chest, Vector3(0.05, 0.04, 0.05), Vector3(bx, bar_y + 0.01, zc + rz + 0.10), _mat("steel_dark", Color(0.2, 0.22, 0.24), 0.8, 0.35))
	_tube(chest, PackedVector3Array([Vector3(bx, bar_y + 0.03, zc + rz + 0.10), Vector3(bx, bar_y + 0.10, zc + rz + 0.10),
		Vector3(bx - 0.06, bar_y + 0.10, zc + rz + 0.10)]), 0.008, steel)

## A round tube along the points (world units) under a node.
func _tube(parent: Node3D, pts: PackedVector3Array, r: float, mat: Material, sides := 8) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings := []
	for i in pts.size():
		var d := (pts[min(i + 1, pts.size() - 1)] - pts[max(i - 1, 0)]).normalized()
		var side := d.cross(Vector3.UP)
		if side.length() < 0.1:
			side = d.cross(Vector3.RIGHT)
		side = side.normalized()
		var up := side.cross(d).normalized()
		var ring := []
		for s in sides:
			var a := TAU * s / sides
			ring.append([pts[i] + (side * cos(a) + up * sin(a)) * r, side * cos(a) + up * sin(a)])
		rings.append(ring)
	for i in pts.size() - 1:
		for s in sides:
			var t := (s + 1) % sides
			for v in [rings[i][s], rings[i + 1][s], rings[i + 1][t], rings[i][s], rings[i + 1][t], rings[i][t]]:
				st.set_normal(v[1])
				st.add_vertex(v[0])
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = mat
	parent.add_child(mi)
	return mi

# --- the sheet ------------------------------------------------------------------------------------------------------------

## A green surgical sheet from the hips over the legs to the table's foot, laid on the legs as they lie (the height
## field of the skin, a little eased between them), falling over the table's sides and its end.
func _make_sheet(f: Dictionary) -> void:
	var top := u(table_top).y
	var zc := corpse.global_position.z
	var hips: Vector3 = opening.get("hips", corpse.global_position)
	var half_w := 0.38 * SCALE + 0.012       # over the table's lip
	var x0 := hips.x - 0.07
	var x_end := u(table_top).x + 1.05 * SCALE + 0.012
	var lip := top + 0.03 * SCALE + 0.01
	# Heights over the top: the skin eased out by the sheet's own stiffness.
	var nx := 70
	var nz := 34
	var hs := []
	for i in nx + 1:
		var x := lerpf(x0, x_end, float(i) / nx)
		var row := PackedFloat32Array()
		for k in nz + 1:
			var z := zc + lerpf(-half_w, half_w, float(k) / nz)
			row.append(max(_hf_max(f, x, z, 0.07) + 0.02, lip))
		hs.append(row)
	# It lies smooth over them: the heights eased out well beyond the skin's own lumps, never into it.
	var raw := []
	for i in nx + 1:
		var row := PackedFloat32Array()
		for k in nz + 1:
			var x := lerpf(x0, x_end, float(i) / nx)
			var z := zc + lerpf(-half_w, half_w, float(k) / nz)
			row.append(max(_hf(f, x, z) + 0.018, lip))
		raw.append(row)
	for pass_i in 10:
		var nh := []
		for i in nx + 1:
			var row := PackedFloat32Array(hs[i])
			for k in range(1, nz):
				var sum := 0.0
				for a in [-1, 0, 1]:
					for b in [-1, 0, 1]:
						sum += hs[clampi(i + a, 0, nx)][k + b]
				row[k] = max(raw[i][k], sum / 9.0)
			nh.append(row)
		hs = nh
	# The whole sheet: a grid over the top, carried on past the edges into its fall.
	var hang := 0.34
	var round_r := 0.05
	var fall := func(e: float) -> Vector2:   # past an edge by e (along the cloth): (out, down)
		var a: float = min(e / round_r, PI / 2)
		return Vector2(round_r * sin(a), round_r * (1.0 - cos(a)) + max(0.0, e - round_r * PI / 2))
	var gx := nx + 10
	var gz := nz + 20
	var pts := []
	for i in gx + 1:
		var row := []
		var ex: float = max(0.0, float(i - nx) / 10.0 * hang)
		var ii: int = min(i, nx)
		for k in gz + 1:
			var kk: int = clampi(k - 10, 0, nz)
			var ez: float = max(0.0, float(10 - k) / 10.0 * hang) if k < 10 else max(0.0, float(k - 10 - nz) / 10.0 * hang)
			var x := lerpf(x0, x_end, float(ii) / nx)
			var z := zc + lerpf(-half_w, half_w, float(kk) / nz)
			var y: float = hs[ii][kk]
			var fx: Vector2 = fall.call(ex)
			var fz: Vector2 = fall.call(ez)
			x += fx.x
			z += fz.x * (-1.0 if k < 10 else 1.0)
			y -= fx.y + fz.y
			y += 0.006 * sin(x * 23.0 + z * 9.0) + 0.012 * sin(x * 5.0 - z * 3.0) * min(1.0, (ex + ez) * 6.0)
			row.append(Vector3(x, y, z))
		pts.append(row)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in gx:
		for k in gz:
			var a: Vector3 = pts[i][k]
			var b: Vector3 = pts[i + 1][k]
			var c: Vector3 = pts[i + 1][k + 1]
			var d: Vector3 = pts[i][k + 1]
			for v in [a, c, b, a, d, c]:
				st.add_vertex(v)
	st.generate_normals()
	var mi := MeshInstance3D.new()
	mi.name = "AutopsySheet"
	mi.mesh = st.commit()
	var drape := StandardMaterial3D.new()
	drape.albedo_color = Color(0.25, 0.45, 0.43)
	drape.roughness = 0.92
	drape.cull_mode = BaseMaterial3D.CULL_DISABLED
	mi.material_override = drape
	add_child(mi)
	# The turned-back edge at the hips, along the sheet's own line.
	var edge := PackedVector3Array()
	for k in gz + 1:
		var p: Vector3 = pts[0][k]
		edge.append(p + Vector3(0.012, 0.022, 0.0))
	_tube(self, edge, 0.026, drape, 10).name = "SheetFold"

# --- the people ----------------------------------------------------------------------------------------------------

func _place_people() -> void:
	var folk := Node3D.new()
	folk.name = "People"
	add_child(folk)
	var names: Array = spots.keys().filter(func(k): return String(k).begins_with("Spot_"))
	names.sort_custom(func(a, b): return int(String(a).trim_prefix("Spot_")) < int(String(b).trim_prefix("Spot_")))
	var i := 0
	for name in names:
		var s: Dictionary = spots[name]
		var woman := _rng.randf() < 0.5
		var unit = TftdUnitNode.make("SCIENTISTF" if woman else "SCIENTIST")
		if unit == null:
			continue
		unit.name = "Scientist_%02d" % (i + 1)
		folk.add_child(unit)
		unit.position = u(s.pos)
		if name == "Spot_40":   # a step nearer the head than the room's spot: within reach of it
			unit.position.x += 0.3
		unit.set_look(_rng.randi_range(0, 3))
		unit.set_glasses(_rng.randf() < 0.3)
		_nearer_lod(unit)
		_blob(unit)
		var f: Vector3 = s.facing
		unit.set_yaw(atan2(-f.x, -f.z))
		var p := {"unit": unit, "spot": name, "kind": s.kind, "station": s.station, "walker": false, "index": i,
			"waits_for": -1}
		_job(p, s)
		people.append(p)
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

## The units change to their lighter mesh 16 units from the camera; in a room seen close that is everyone, so here
## they change nearer (FAR_FROM units, 3 m), which keeps fifty of them quick.
const FAR_FROM := 4.5

func _nearer_lod(unit: Node3D) -> void:
	for c in unit.find_children("*", "MeshInstance3D", true, false):
		var mi := c as MeshInstance3D
		if mi.visibility_range_end > FAR_FROM:
			mi.visibility_range_end = FAR_FROM
		if mi.visibility_range_begin > FAR_FROM:
			mi.visibility_range_begin = FAR_FROM

var _blob_tex: Texture2D

## A soft shadow on the floor under a person, cheaper than a shadowed light.
func _blob(unit: Node3D) -> void:
	if _blob_tex == null:
		var g := Gradient.new()
		g.set_color(0, Color(0, 0, 0, 0.75))
		g.set_color(1, Color(0, 0, 0, 0))
		var t := GradientTexture2D.new()
		t.gradient = g
		t.fill = GradientTexture2D.FILL_RADIAL
		t.fill_from = Vector2(0.5, 0.5)
		t.fill_to = Vector2(0.5, 0.0)
		t.width = 64
		t.height = 64
		_blob_tex = t
	var d := Decal.new()
	d.name = "Blob"
	d.texture_albedo = _blob_tex
	d.size = Vector3(1.05, 0.4, 0.8)
	d.position = Vector3(0, 0.1, 0)
	d.albedo_mix = 1.0
	d.modulate = Color(1, 1, 1, 0.8)
	d.upper_fade = 0.2
	d.lower_fade = 0.2
	d.cull_mask = 1
	unit.add_child(d)

## What one does at a spot: the pose and how high the work is (units above the feet). The autopsy team's hands are
## set on the body itself once it lies there (_autopsy_team).
func _job(p: Dictionary, s: Dictionary) -> void:
	var unit = p.unit
	var bench: float = 0.9 * SCALE
	var table: float = (table_top.y - (s.pos as Vector3).y) * SCALE
	match String(s.station):
		"terminal":
			unit.set_busy(2); unit.set_work_height(bench)
		"microscope":
			unit.set_busy(3); unit.set_work_height(bench)
		"centrifuge", "analyzer", "sample bench":
			unit.set_busy(1); unit.set_work_height(bench)
		"tank":
			unit.set_busy(4 if _rng.randf() < 0.5 else 1); unit.set_work_height(1.1 * SCALE)
		"display wall":
			unit.set_busy(6 if p.spot == "Spot_31" else (4 if p.spot == "Spot_30" else 7))
		"watching the autopsy", "by the north door":
			unit.set_busy(7 if _rng.randf() < 0.5 else 4)
		_:
			pass
	if String(s.kind) == "autopsy":
		match String(p.spot):
			"Spot_34", "Spot_35", "Spot_36", "Spot_40":   # the surgeons: over the head and the chest
				unit.set_busy(5); unit.set_work_height(table + 0.22)
			"Spot_37":   # notes
				unit.set_busy(4)
			"Spot_38":   # at the scanner's panel
				unit.face_toward(u(Vector3(1.5, s.pos.y, -0.88)))
				unit.set_busy(1); unit.set_work_height(1.0 * SCALE)
			"Spot_39":   # holding a dish for what comes out
				unit.set_busy(1); unit.set_work_height(table + 0.1)
			"Spot_41":   # at the instrument trolley
				unit.set_busy(1); unit.set_work_height(0.95 * SCALE)
	# Those by the north door talk to each other.
	if p.spot == "Spot_49" or p.spot == "Spot_50":
		var other := "Spot_50" if p.spot == "Spot_49" else "Spot_49"
		unit.face_toward(u(spots[other].pos))
		unit.set_busy(0 if p.spot == "Spot_49" else 4)

## The team at the table, their hands at the work on the body: two at the chest with a scalpel and forceps, one at the
## neck, one holding the head; a dish held ready over the table, the instruments taken from the trolley.
func _autopsy_team() -> void:
	if opening.is_empty():
		return
	var c: Vector3 = opening.centre
	var r: Vector3 = opening.radii
	var top: float = opening.top
	var zc := c.z
	var hx: float = opening.head_x
	var ht: float = opening.head_top
	var neck: Vector3 = opening.neck
	for p in people:
		var unit = p.unit
		var who := String(p.spot)
		match who:
			"Spot_36":   # north side, at the chest: the scalpel at the cut's edge, forceps lifting the flap
				unit.set_hand_targets(Vector3(c.x + r.x * 0.45, top + 0.05, zc - r.z * 1.1),
					Vector3(c.x - r.x * 0.3, top + 0.10, zc - r.z * 0.6), true, 1.0)
				_in_hand(unit, true, _prop("scalpel"))
				_in_hand(unit, false, _prop("forceps"))
			"Spot_35":   # south side, by the neck: forceps deep in the chest, the other hand at the throat
				unit.set_hand_targets(Vector3(neck.x - 0.02, top + 0.03, zc + 0.16),
					Vector3(c.x - r.x * 0.4, top + 0.09, zc + r.z * 0.5), true, 0.7)
				_in_hand(unit, true, _prop("forceps"))
			"Spot_34":   # north side, by the head: a probe at the brow, the other hand on the skull
				unit.set_hand_targets(Vector3(hx + 0.18, ht + 0.03, zc - 0.12),
					Vector3(hx - 0.05, ht + 0.10, zc - 0.17), true, 0.5)
				_in_hand(unit, true, _prop("probe"))
			"Spot_40":   # at the head end: both hands on the skull, holding it still
				unit.set_hand_targets(Vector3(hx - 0.10, ht - 0.10, zc - 0.26),
					Vector3(hx - 0.10, ht - 0.10, zc + 0.26), true, 0.0)
			"Spot_39":   # a steel dish held ready over the table's edge
				var dish := _prop("dish")
				add_child(dish)
				dish.position = Vector3(c.x + 0.95, top + 0.12, zc + 0.78)
				unit.set_hand_targets(dish.position + Vector3(-0.21, -0.03, 0.03), dish.position + Vector3(0.21, -0.03, 0.03), true, 0.0)
			"Spot_41":   # taking an instrument from the trolley
				var t := u(Vector3(1.6, PLATFORM_TOP + 0.92, 0.82))
				unit.set_hand_targets(t + Vector3(0.12, 0.04, -0.08), t + Vector3(-0.14, 0.05, 0.02), true, 0.6)
			"Spot_38":   # reading the scan off a tablet (the scanner's panel is out of reach from the spot)
				unit.set_busy(4)
				p.carries = "tablet"
				_carry(p)

const PLATFORM_TOP := 0.12

# --- things in hands ----------------------------------------------------------------------------------------------------

var _mats := {}

func _mat(key: String, c: Color, metal := 0.0, rough := 0.5, glow := 0.0) -> StandardMaterial3D:
	if not _mats.has(key):
		var m := StandardMaterial3D.new()
		m.albedo_color = c
		m.metallic = metal
		m.roughness = rough
		if glow > 0.0:
			m.emission_enabled = true
			m.emission = c
			m.emission_energy_multiplier = glow
		_mats[key] = m
	return _mats[key]

func _box(parent: Node3D, size: Vector3, at: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = size
	mi.mesh = b
	mi.material_override = mat
	mi.position = at
	parent.add_child(mi)
	return mi

## A thing to hold, in units, its grip at the origin: a clipboard (lying in x-z, the paper up), a sample case
## hanging below its handle, a tablet, an instrument along -z (scalpel, forceps, probe), a steel dish.
func _prop(kind: String) -> Node3D:
	var n := Node3D.new()
	n.name = "Holding_" + kind
	var steel := _mat("tool_steel", Color(0.88, 0.90, 0.93), 0.85, 0.15, 0.25)
	match kind:
		"clipboard":
			_box(n, Vector3(0.30, 0.012, 0.40), Vector3(0, 0, 0), _mat("board", Color(0.30, 0.26, 0.20), 0.0, 0.7))
			_box(n, Vector3(0.26, 0.004, 0.33), Vector3(0, 0.008, 0.02), _mat("paper", Color(0.86, 0.90, 0.90), 0.0, 0.8))
			_box(n, Vector3(0.10, 0.02, 0.04), Vector3(0, 0.012, -0.18), _mat("clip", Color(0.7, 0.72, 0.74), 0.8, 0.3))
		"case":
			_box(n, Vector3(0.05, 0.03, 0.16), Vector3(0, 0.0, 0), _mat("rubber", Color(0.08, 0.09, 0.1), 0.0, 0.6))
			_box(n, Vector3(0.10, 0.30, 0.42), Vector3(0, -0.17, 0), _mat("case", Color(0.62, 0.68, 0.70), 0.6, 0.35))
			_box(n, Vector3(0.105, 0.04, 0.43), Vector3(0, -0.12, 0), _mat("case_band", Color(0.1, 0.45, 0.5), 0.2, 0.5))
		"tablet":
			_box(n, Vector3(0.28, 0.02, 0.20), Vector3(0, 0, 0), _mat("tab", Color(0.06, 0.07, 0.08), 0.3, 0.4))
			_box(n, Vector3(0.25, 0.004, 0.17), Vector3(0, 0.011, 0), _mat("tab_screen", Color(0.25, 0.75, 0.85), 0.0, 0.3, 1.2))
		"scalpel":   # a steel handle with a dark grip, the blade beyond the fingers
			_box(n, Vector3(0.026, 0.022, 0.20), Vector3(0, 0, -0.06), steel)
			_box(n, Vector3(0.03, 0.026, 0.07), Vector3(0, 0, 0.0), _mat("grip", Color(0.08, 0.30, 0.32), 0.1, 0.5))
			_box(n, Vector3(0.008, 0.04, 0.07), Vector3(0, -0.008, -0.19), steel)
		"forceps":   # two long tines meeting at the tips
			for s in [-1.0, 1.0]:
				var t := _box(n, Vector3(0.012, 0.014, 0.24), Vector3(s * 0.016, 0, -0.08), steel)
				t.rotation.y = s * 0.09
		"probe":
			_box(n, Vector3(0.022, 0.022, 0.16), Vector3(0, 0, -0.02), _mat("grip", Color(0.08, 0.30, 0.32), 0.1, 0.5))
			_box(n, Vector3(0.008, 0.008, 0.16), Vector3(0, 0, -0.17), steel)
		"dish":
			var mi := MeshInstance3D.new()
			var c := CylinderMesh.new()
			c.top_radius = 0.17
			c.bottom_radius = 0.12
			c.height = 0.05
			mi.mesh = c
			mi.material_override = _mat("dish_steel", Color(0.82, 0.85, 0.88), 0.9, 0.2)
			mi.scale = Vector3(1.4, 1, 0.85)
			n.add_child(mi)
			var o := MeshInstance3D.new()
			var sp := SphereMesh.new()
			sp.radius = 0.07
			sp.height = 0.06
			o.mesh = sp
			o.material_override = _mat("organ_dish", Color(0.35, 0.16, 0.38), 0.0, 0.22)
			o.position = Vector3(0.03, 0.035, 0)
			n.add_child(o)
	return n

## Into a hand: on the forearm (it moves with the arm), held at the palm, along the hand and tipped down to the work.
func _in_hand(unit: Node3D, right: bool, thing: Node3D, turn := Vector3()) -> void:
	var arm := unit.find_child("RightForearm" if right else "LeftForearm", true, false) as Node3D
	if arm == null:
		return
	if thing.get_parent():
		thing.get_parent().remove_child(thing)
	arm.add_child(thing)
	var palm: Vector3 = unit.get_palm_offset(right)
	if thing.name.begins_with("Holding_case") or thing.name.begins_with("Holding_clipboard") or thing.name.begins_with("Holding_tablet"):
		thing.position = palm + Vector3(0, -0.03, 0)
		thing.rotation = turn
		return
	# An instrument: on along the line of the forearm, out past the fingers to the work; the grip in the palm.
	var along := palm.normalized()
	thing.basis = Basis.looking_at(along, Vector3(0, 0, 1))
	thing.position = palm + along * 0.07

## Held before the chest in the body's own space (the clipboard pose, busy 4).
func _at_chest(unit: Node3D, thing: Node3D) -> void:
	var pivot := unit.get_node_or_null("BodyPivot") as Node3D
	if pivot == null:
		return
	if thing.get_parent():
		thing.get_parent().remove_child(thing)
	pivot.add_child(thing)
	var s: float = unit.get_body_height() / 2.6
	thing.position = Vector3(-0.03 * s, 1.57 * s, -0.31 * s)
	thing.rotation = Vector3(deg_to_rad(55.0), 0, 0)

## Whoever writes on a clipboard has one; a walker carries what they have.
func _carry(p: Dictionary) -> void:
	var unit = p.unit
	if not p.has("thing"):
		p.thing = _prop(p.get("carries", "clipboard"))
	if unit.get_busy() == 4 and p.thing.name != "Holding_case":
		_at_chest(unit, p.thing)
	elif p.thing.name == "Holding_case":
		_in_hand(unit, true, p.thing)
	else:
		_in_hand(unit, false, p.thing, Vector3(deg_to_rad(-80), 0, 0))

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
	var at := cam.position / SCALE
	for side in _walls:
		var n: Vector3 = WALLS[side]
		var show := at.dot(n) < WALL_AT - 0.05
		for w in _walls[side]:
			w.visible = show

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
