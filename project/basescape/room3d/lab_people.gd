extends RefCounted
## The laboratory's people and its autopsy, shared by the lab preview (lab_preview.gd) and the 3D base (base3d.gd):
## scientists (TftdUnitNode SCIENTIST / SCIENTISTF, men and women) posed at work at the room model's Spot_n by what
## each spot is for (Laboratory_spots.json: its kind and station), and a dead alien on Autopsy_Table opened at the
## chest under a code-built sheet, with the autopsy team's hands at the body.
##
## Everything is made under `holder`, a node in "units" (the people's own size: SCALE units a metre) whose origin is the
## middle of the room's floor and whose axes are the room's: the lab preview is that node itself; the base puts one
## in each laboratory, scaled 1 / SCALE, so that the units come out at their size in a room built in metres. Places
## in the room are kept in metres (spots, table_top) and put into the holder with u().

const SCALE := 1.5
## A research topic's alien, as its unit type (the corpse on the table): the first word of "<Alien> Corpse".
const ALIENS := {"Aquatoid": "AQUA", "Gillman": "GILLMAN", "Lobster": "LOBSTER", "Tasoth": "TASOTH"}

var holder: Node3D
var spots := {}              # name -> {pos: Vector3 (metres), facing: Vector3, kind, station}
var marks := {}
var table_top := Vector3(0, 1.07, 0)   # metres
var people: Array = []       # every scientist: {unit, spot, kind, station, index, ...}
var corpse: Node3D
var opening := {}            # the opened chest: centre (holder units), radii, rim height; set once the body lies
var extras: Array = []       # what was made for the body (the opened chest, the sheet): freed with it
var team_extras: Array = []  # what the autopsy team holds that is not in a hand (the dish)
var rng := RandomNumberGenerator.new()
var _folk: Node3D

func _init(at: Node3D, seed := 1998) -> void:
	holder = at
	rng.seed = seed

static func u(v: Vector3) -> Vector3:   # metres -> units
	return v * SCALE

## A point of the holder (units) in the world: where hands are sent (set_hand_targets is in world space).
func _w(p: Vector3) -> Vector3:
	return holder.global_transform * p if holder.is_inside_tree() else p

## How big a unit of the holder is in the world (1 in the preview, 1 / SCALE in the base).
func _scale() -> float:
	return (holder.global_transform if holder.is_inside_tree() else holder.transform).basis.get_scale().x

## The autopsy a topic is, as the alien's unit type ("" when it is none): "Aquatoid Corpse" -> AQUA; a corpse or
## autopsy of an alien not known here is an Aquatoid's.
static func autopsy_of(topic: String) -> String:
	if not (topic.containsn("corpse") or topic.containsn("autopsy")):
		return ""
	for k in ALIENS:
		if topic.containsn(k):
			return ALIENS[k]
	return "AQUA"

# --- the spots ---------------------------------------------------------------------------------------------------------

## Reads the room's spots and marks (<Room>_spots.json beside the model); false when there is no such file.
func load_spots(path: String) -> bool:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return false
	var d = JSON.parse_string(f.get_as_text())
	if not d is Dictionary or not d.has("spots"):
		return false
	for s in d.spots:
		if not String(s.get("name", "")).begins_with("Spot_"):
			continue
		var p: Array = s.position
		var fc: Array = s.get("facing", [0, 0, 1])
		spots[s.name] = {"pos": Vector3(p[0], p[1], p[2]), "facing": Vector3(fc[0], fc[1], fc[2]), "kind": s.get("kind", ""),
			"station": s.get("station", "")}
	marks = d.get("marks", {})
	var t: Array = marks.get("Autopsy_Table", {}).get("position", [table_top.x, table_top.y, table_top.z])
	table_top = Vector3(t[0], t[1], t[2])
	return not spots.is_empty()

## The spots as the room model itself has them (its Spot_n empties, children of `model`, in metres), where it has them.
func spots_from_model(model: Node) -> void:
	for n in model.get_children():
		var nm := String(n.name)
		if nm.begins_with("Spot_") and spots.has(nm):
			spots[nm].pos = (n as Node3D).position
			var f: Vector3 = (n as Node3D).basis.z
			spots[nm].facing = Vector3(f.x, 0, f.z).normalized()
		elif nm == "Autopsy_Table":
			table_top = (n as Node3D).position

## The spot names in their number order.
func spot_names() -> Array:
	var names: Array = spots.keys()
	names.sort_custom(func(a, b): return int(String(a).trim_prefix("Spot_")) < int(String(b).trim_prefix("Spot_")))
	return names

## Which spots are filled first when only some of the lab's scientists are there: with an autopsy on, the team at the
## table (surgeons first) and those watching it; then the benches spread over the room's stations (one of each kind
## in turn), then the standing places; the autopsy places last when there is no autopsy.
func fill_order(autopsy: bool) -> Array:
	var surgeons := ["Spot_36", "Spot_35", "Spot_34", "Spot_40", "Spot_39", "Spot_41", "Spot_38", "Spot_37"]
	var team := []
	var watch := []
	var by_station := {}
	var stand := []
	for nm in spot_names():
		var s: Dictionary = spots[nm]
		var kind := String(s.kind)
		if kind == "autopsy":
			team.append(nm)
		elif kind == "stand" and String(s.station).contains("autopsy"):
			watch.append(nm)
		elif kind == "bench":
			if not by_station.has(s.station):
				by_station[s.station] = []
			by_station[s.station].append(nm)
		else:
			stand.append(nm)
	team.sort_custom(func(a, b): return surgeons.find(a) < surgeons.find(b) if surgeons.has(a) and surgeons.has(b) else surgeons.has(a))
	# each bench from its middle outward, then the benches in turn: a short staff is spread over the room
	var lines := []
	for st in by_station:
		var l: Array = by_station[st]
		var mid := (l.size() - 1) / 2.0
		var order := l.duplicate()
		order.sort_custom(func(x, y): return absf(l.find(x) - mid) < absf(l.find(y) - mid))
		lines.append(order)
	var benches := []
	var k := 0
	while benches.size() < by_station.values().reduce(func(acc, l): return acc + l.size(), 0):
		for l in lines:
			if k < l.size():
				benches.append(l[k])
		k += 1
	if autopsy:
		return team + watch + benches + stand
	return benches + stand + watch + team

# --- the people --------------------------------------------------------------------------------------------------------

## A scientist at a spot, at work there; i numbers them (their names, and who is a man or a woman with the rng).
func add_scientist(name: String, i: int) -> Dictionary:
	if _folk == null or not is_instance_valid(_folk):
		_folk = Node3D.new()
		_folk.name = "People"
		holder.add_child(_folk)
	var s: Dictionary = spots[name]
	var woman := rng.randf() < 0.5
	var unit = TftdUnitNode.make("SCIENTISTF" if woman else "SCIENTIST")
	if unit == null:
		return {}
	unit.name = "Scientist_%02d" % (i + 1)
	_folk.add_child(unit)
	unit.position = u(s.pos)
	if name == "Spot_40":   # a step nearer the head than the room's spot: within reach of it
		unit.position.x += 0.3
	unit.set_look(rng.randi_range(0, 3))
	unit.set_glasses(rng.randf() < 0.3)
	_nearer_lod(unit)
	_blob(unit)
	var f: Vector3 = s.facing
	unit.set_yaw(atan2(-f.x, -f.z))
	var p := {"unit": unit, "spot": name, "kind": s.kind, "station": s.station, "walker": false, "index": i,
		"waits_for": -1}
	job(p, s)
	people.append(p)
	return p

## Everyone and what the team holds taken away (the body stays).
func clear_people() -> void:
	for p in people:
		if is_instance_valid(p.unit):
			p.unit.queue_free()
	people.clear()
	for e in team_extras:
		if is_instance_valid(e):
			e.queue_free()
	team_extras.clear()

## The body and all made for it taken away.
func clear_corpse() -> void:
	for e in extras:
		if is_instance_valid(e):
			_drop(e)
	extras.clear()
	if corpse and is_instance_valid(corpse):
		_drop(corpse)
	corpse = null
	opening = {}

## Out of the tree at once (gone from find_child and the picture this frame), freed later.
static func _drop(n: Node) -> void:
	if n.get_parent():
		n.get_parent().remove_child(n)
	n.queue_free()

# --- the body on the table ---------------------------------------------------------------------------------------------

## The dead alien (a unit type: AQUA ...) laid on the autopsy table, head to the west, and opened at the chest under
## a sheet; `room` is the room model, whose own stand-in body and sheet are hidden. Needs the holder in the tree; the
## skin is read a frame later, once the body lies (an await: the caller may go on). The team, if there is one, is set
## to work on it then.
func place_corpse(kind: String, room: Node) -> void:
	clear_corpse()
	var body = TftdUnitNode.make(kind)
	if body == null:
		body = TftdUnitNode.make("AQUA")
	if body == null:
		return
	corpse = body
	corpse.name = "Autopsy_" + kind
	holder.add_child(corpse)
	corpse.position = u(table_top)
	corpse.rotation.y = PI / 2   # head to the west, as the room's own stand-in lies
	corpse.lie_on_back()
	corpse.set_head_bend(0.62)   # the chin up, the face to the lamp (it lay with its chin on its chest)
	_nearer_lod(corpse, 4.0)
	# The room's stand-in body and its sheet go: this one is opened and covered here, to its own shape.
	hide_stand_in(room)
	if not holder.is_inside_tree():
		return
	await holder.get_tree().process_frame
	if not is_instance_valid(holder) or corpse != body or not is_instance_valid(body) or not holder.is_inside_tree():
		return
	var field := _height_field(_skinned_points(corpse))
	_open_chest(field)
	_make_sheet(field)
	autopsy_team()

## The room model's own body and sheet hidden (no autopsy, or one of ours on the table).
static func hide_stand_in(room: Node) -> void:
	if room == null:
		return
	for nm in ["Autopsy_Body", "Autopsy_Sheet"]:
		var n := room.get_node_or_null(nm) as Node3D
		if n:
			n.visible = false

# --- the walls ---------------------------------------------------------------------------------------------------------

## The walls, each a node of the model, by the way they face out (Godot axes): those between the camera and the room
## are cut away, with their doors.
const WALLS := {"N": Vector3(0, 0, -1), "S": Vector3(0, 0, 1), "E": Vector3(1, 0, 0), "W": Vector3(-1, 0, 0)}

## The room model's walls and doors by side: {side: [nodes]} (Wall_<side>, Door_<side>).
static func walls_of(room: Node) -> Dictionary:
	var out := {}
	for side in WALLS:
		out[side] = []
		for nm in ["Wall_" + side, "Door_" + side]:
			var w := room.get_node_or_null(nm)
			if w:
				out[side].append(w)
	return out

## Which sides' walls stand between a camera at `at` (the room's own space, metres) and the room, whose walls are
## `wall_at` metres from its middle: those are cut away.
static func sides_to_cut(at: Vector3, wall_at: float) -> Dictionary:
	var out := {}
	for side in WALLS:
		if at.dot(WALLS[side]) >= wall_at - 0.05:
			out[side] = true
	return out

## The corpse's skin as it lies (world, units), worked out from its skeleton the way the renderer skins it: the
## close-up mesh, so that no claw or nodule pokes through the sheet (about a tenth of a second, once).
func _skinned_points(unit: Node3D) -> PackedVector3Array:
	var out := PackedVector3Array()
	var inv := holder.global_transform.affine_inverse()
	var mi := unit.find_child("Body", true, false) as MeshInstance3D
	if mi == null:
		mi = unit.find_child("BodyFar", true, false) as MeshInstance3D
	if mi == null or mi.mesh == null:
		return out
	var skel := mi.get_node_or_null(mi.skeleton) as Skeleton3D
	var skin := mi.skin
	if skel == null or skin == null:
		for v in mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
			out.append(inv * (mi.global_transform * v))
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
			out.append(inv * p)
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
		return unit.position
	var skel := sk[0] as Skeleton3D
	var i := skel.find_bone(bone)
	return holder.global_transform.affine_inverse() * (skel.global_transform * skel.get_bone_global_pose(i).origin) if i >= 0 else unit.position

# --- the opened chest ---------------------------------------------------------------------------------------------------

var _flesh_mat: ShaderMaterial

## The chest opened from the collar to the belly: the body's skin is cut away inside an ellipsoid (the unit shader's
## cut_centre / cut_radii), and in the hole a bowl of raw flesh with the ribs along its sides and the organs in it; the
## skin's edges are drawn back on both sides and a spreader holds the ribs apart.
func _open_chest(f: Dictionary) -> void:
	var top := u(table_top).y
	var neck := _bone_at(corpse, "Head")
	var hips := (_bone_at(corpse, "LeftLeg") + _bone_at(corpse, "RightLeg")) * 0.5
	var zc := corpse.position.z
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
		# the unit shader cuts in world space
		var wc: Vector3 = holder.global_transform * centre
		var ws: float = holder.global_transform.basis.get_scale().x
		(c as MeshInstance3D).set_instance_shader_parameter("cut_centre", Vector4(wc.x, wc.y, wc.z, 1.0))
		(c as MeshInstance3D).set_instance_shader_parameter("cut_radii", Vector4(rx * ws, ry * ws, rz * ws, 0.0))
	var chest := Node3D.new()
	chest.name = "OpenedChest"
	holder.add_child(chest)
	extras.append(chest)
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
	var zc := corpse.position.z
	var hips: Vector3 = opening.get("hips", corpse.position)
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
	holder.add_child(mi)
	extras.append(mi)
	# The turned-back edge at the hips, along the sheet's own line.
	var edge := PackedVector3Array()
	for k in gz + 1:
		var p: Vector3 = pts[0][k]
		edge.append(p + Vector3(0.012, 0.022, 0.0))
	var fold := _tube(holder, edge, 0.026, drape, 10)
	fold.name = "SheetFold"
	extras.append(fold)

# --- the people at work ------------------------------------------------------------------------------------------------

## The units change to their lighter mesh 16 units from the camera; in a room seen close that is everyone, so here
## they change nearer (FAR_FROM, in metres), which keeps fifty of them quick.
const FAR_FROM := 3.0 # metres

func _nearer_lod(unit: Node3D, metres := FAR_FROM) -> void:
	var far: float = metres * SCALE * _scale()
	for c in unit.find_children("*", "MeshInstance3D", true, false):
		var mi := c as MeshInstance3D
		if mi.visibility_range_end > far:
			mi.visibility_range_end = far
		if mi.visibility_range_begin > far:
			mi.visibility_range_begin = far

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
## set on the body itself once it lies there (autopsy_team).
func job(p: Dictionary, s: Dictionary) -> void:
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
			unit.set_busy(4 if rng.randf() < 0.5 else 1); unit.set_work_height(1.1 * SCALE)
		"display wall":
			unit.set_busy(6 if p.spot == "Spot_31" else (4 if p.spot == "Spot_30" else 7))
		"watching the autopsy", "by the north door":
			unit.set_busy(7 if rng.randf() < 0.5 else 4)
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
		if spots.has(other):
			unit.face_toward(u(spots[other].pos))
		unit.set_busy(0 if p.spot == "Spot_49" else 4)

## The team at the table, their hands at the work on the body: two at the chest with a scalpel and forceps, one at the
## neck, one holding the head; a dish held ready over the table, the instruments taken from the trolley.
func autopsy_team() -> void:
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
		if p.get("team", false) or String(p.kind) != "autopsy":
			continue
		p.team = true
		var unit = p.unit
		var who := String(p.spot)
		match who:
			"Spot_36":   # north side, at the chest: the scalpel at the cut's edge, forceps lifting the flap
				unit.set_hand_targets(_w(Vector3(c.x + r.x * 0.45, top + 0.05, zc - r.z * 1.1)),
					_w(Vector3(c.x - r.x * 0.3, top + 0.10, zc - r.z * 0.6)), true, 1.0)
				_in_hand(unit, true, _prop("scalpel"))
				_in_hand(unit, false, _prop("forceps"))
			"Spot_35":   # south side, by the neck: forceps deep in the chest, the other hand at the throat
				unit.set_hand_targets(_w(Vector3(neck.x - 0.02, top + 0.03, zc + 0.16)),
					_w(Vector3(c.x - r.x * 0.4, top + 0.09, zc + r.z * 0.5)), true, 0.7)
				_in_hand(unit, true, _prop("forceps"))
			"Spot_34":   # north side, by the head: a probe at the brow, the other hand on the skull
				unit.set_hand_targets(_w(Vector3(hx + 0.18, ht + 0.03, zc - 0.12)),
					_w(Vector3(hx - 0.05, ht + 0.10, zc - 0.17)), true, 0.5)
				_in_hand(unit, true, _prop("probe"))
			"Spot_40":   # at the head end: both hands on the skull, holding it still
				unit.set_hand_targets(_w(Vector3(hx - 0.10, ht - 0.10, zc - 0.26)),
					_w(Vector3(hx - 0.10, ht - 0.10, zc + 0.26)), true, 0.0)
			"Spot_39":   # a steel dish held ready over the table's edge
				var dish := _prop("dish")
				holder.add_child(dish)
				team_extras.append(dish)
				dish.position = Vector3(c.x + 0.95, top + 0.12, zc + 0.78)
				unit.set_hand_targets(_w(dish.position + Vector3(-0.21, -0.03, 0.03)), _w(dish.position + Vector3(0.21, -0.03, 0.03)), true, 0.0)
			"Spot_41":   # taking an instrument from the trolley
				var t := u(Vector3(1.6, PLATFORM_TOP + 0.92, 0.82))
				unit.set_hand_targets(_w(t + Vector3(0.12, 0.04, -0.08)), _w(t + Vector3(-0.14, 0.05, 0.02)), true, 0.6)
			"Spot_38":   # reading the scan off a tablet (the scanner's panel is out of reach from the spot)
				unit.set_busy(4)
				p.carries = "tablet"
				carry(p)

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
func carry(p: Dictionary) -> void:
	var unit = p.unit
	if not p.has("thing"):
		p.thing = _prop(p.get("carries", "clipboard"))
	if unit.get_busy() == 4 and p.thing.name != "Holding_case":
		_at_chest(unit, p.thing)
	elif p.thing.name == "Holding_case":
		_in_hand(unit, true, p.thing)
	else:
		_in_hand(unit, false, p.thing, Vector3(deg_to_rad(-80), 0, 0))

