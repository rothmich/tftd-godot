extends Node3D
## The base in 3D, on the sea bed under some 200 m of water (docs/base_operations.md, "The base in 3D"): every facility
## of base.fac on its cells, as its room model (cache/base/models/<Name>.glb, made by tools/blender/base) or, until
## that exists, a stand-in of our own drawn here; facilities still being built as a scaffold with the days left over
## them; tunnels between finished neighbours (as the 2D view's joins); the craft at home in its sub pen; the empty
## cells as sea floor. Around it the water: the sea bed's sand, rocks, kelp and sea grass, the caustics, shafts of
## light from the surface, marine snow, bubbles from the rooms' vents, and the water taking the colours by distance
## (red first) and closing in to blue-green murk (shaders/).
##
## One grid cell is 10 x 10 m: cell (x, y) covers X 10x..10x+10, Z 10y..10y+10, +Y up, north is -Z. A room model is
## built about its own middle, floor at 0; its node "Shell_Roof" (all that hides the inside from above) is faded out
## when the camera flies in to that room (and the roofs of the rooms in front of it, half); empties "Spot_<n>" are
## where the staff stand (facing the spot's +Z here, the -Y of the empty in Blender), "Light_<n>" get a small light
## of the colour, power (Blender watts / 60 * LIGHT_GAIN) and reach in their extras, lit only while the room is looked
## into; "Water_<n>" sheets are open sea water (shaders/pool.gdshader) and the sea bed has a hole under each;
## "Craft_Dock" is where the craft floats in a pen (its extras: the pool's length and width); "Door_<side>" leaves
## are hidden where a tunnel joins; "Vent_<n>" let out bubbles now and then, "Spin_<n>" turn slowly about their up
## axis and "Blink_<n>" blink. The staff walk between their places round the furniture (a grid of where the floor is
## clear, made from the model's own triangles).
##
## Used by basescape.gd in a SubViewport (no class_name: preload it). plan() and build() need no rendering, so the
## scene can be built and counted headless (tests/base_operations.gd).

const Rules := preload("res://basescape/base_rules.gd")
const Ops := preload("res://basescape/base_ops.gd")
const Life := preload("res://basescape/base_life.gd")
const Lab := preload("res://basescape/room3d/lab_people.gd")
const MODELS := "res://../cache/base/models"
## Only the four turret assemblies use this directory. Keep unfinished exports outside it.
const DEFENCE_MODELS := "res://../cache/fidelity/defences/models"
const SPLIT_DEFENCES := ["Gauss_Defences", "Sonic_Defences", "PWT_Defences", "Torpedo_Defences"]
const SH := "res://basescape/shaders/"
const CELL := 10.0
const CUT := 2.8 # the cutaway height: what is above belongs to the roof
const SUN_DIR := Vector3(0.25, -0.93, 0.27) # where the light from the surface goes
const VOLUMETRIC := true # Godot's volumetric fog for the glow round the lamps and the sun's haze
const LIGHT_GAIN := 2.0 # a room light's energy: its Blender watts / 60, times this
const OCC := 0.2 # the staff's walking grid, metres a square
const GRID_BOX := AABB(Vector3(0, 0, 0), Vector3(60, 7, 60)) # the base's 6 x 6 cells and the tallest room on them
static var TFTD_ROOT: String = preload("res://scripts/game_data.gd").root()
## The craft the battle draws from their Blender pieces (tools/blender/terrain/models/<type>): in a pen as the battle
## shows them, shrunk.
const CRAFT_MODELS := ["TRITON", "HAMMER", "LEVIATH"]
## The craft the battle never draws (the interceptors): their own models, cache/base/models/Craft_<TYPE>.glb, built at
## their real size in metres (a metre is a unit of the battle's) by tools/blender/craft/build_craft.py, their origin on
## the centreline at the water line, the bow toward -Z. Shrunk alike with the others; the stand-in, _sub(), while the
## file is missing.
const CRAFT_GLB := ["BARRACUDA", "MANTA"]
## Which end of its map a craft's bow is at (tools/blender/terrain/models/<type>/_hull.py): the Triton's nose and the
## Leviathan's front are the south end, the Hammerhead's round nose the north.
const CRAFT_BOW_SOUTH := {"TRITON": true, "HAMMER": false, "LEVIATH": true}
const CRAFT_MARGIN := 0.25 # metres kept clear between the craft and the pool's sides
## How much of a craft's lower deck (a level, 2.4 in the battle's units) is under water: the Leviathan's broad wings
## a little deeper, so the pen's mooring pads (set for the Triton) stay clear of them as it rides.
const CRAFT_DRAFT := {"TRITON": 0.35, "HAMMER": 0.35, "LEVIATH": 0.55}
## How much deeper than its model's own water line an interceptor rides in the pen, in its own metres: the Manta's
## wing tips, broad and flat at the water, a little lower so the pen's docking clamps (set for the Triton) rest clear
## over them.
const CRAFT_SINK := {"MANTA": 0.25}
const MOORED_BOB := 0.02 # metres a craft's own model rides up and down in its pads (the stand-in, unmoored, 0.06)
const TOP_BOX := AABB(Vector3(0, 0, 0), Vector3(60, 0.5, 60)) # the base's 6 x 6 cells at floor height
const FOV_ROOM := 42.0 # the camera's lens when flown in to a room
const FOV_TOP := 24.0 # and for the view from above: long, so the base looks nearly flat, as the game draws it

var state
var base: Dictionary = {}
var rooms: Array = [] # {f, size, center, building, node, roof: [MeshInstance3D], spots: [Node3D], model, height, roof_a}
var tunnels: Array = [] # {pos, along_x, node}
var frames: Array = [] # the rooms being built: the same dictionaries as in rooms, building = true
var subs: Array = [] # {craft, node}
var camera: Camera3D
var selected: Dictionary = {} # the room (an entry of rooms) flown in to
var hovered: Dictionary = {}
## The tops of the modules off, so that every room is seen into from above, as the game's base view shows them;
## false puts the roofs back on (only the room flown in to is then opened).
var roofs_open := true
var cover_selected := false # the roofs put on while flown in to a room: its own too

var _world := false
var _content: Node3D
var _sig := ""
var _life_sig := ""
var _cam := {"yaw": 0.0, "pitch": deg_to_rad(90.0), "dist": 150.0, "target": Vector3(30, 0, 30), "lift": 0.0, "fov": FOV_TOP}
var _goal := {}
var _workers: Array = []
var _crew: Lab # shared prop and shadow helpers for the selected non-lab room
var _spinners: Array = []
var _blinkers: Array = []
var _fixed_blinkers: Array = [] # the lamp masts'
var _bobbers: Array = []
var _vents: Array = []
var _snow_far: GPUParticles3D
var _snow_near: GPUParticles3D
var _floor_mat: ShaderMaterial
var _post_mat: ShaderMaterial
var _sel_frame: MeshInstance3D
var _hov_frame: MeshInstance3D
var _ghost: Node3D
var _ghost_parts: Array = []
var _ghost_model: Node3D
var _ghost_type := ""
var _ghost_mat: ShaderMaterial
var _pan := Vector3.ZERO # how far the player has moved the look about a room (from its middle)
var _time := 0.0
var _rng := RandomNumberGenerator.new()

static var _scenes := {} # path -> {mtime, scene}
static var _meshes := {}
static var _mats := {}
static var _shaders := {}
static var _occ := {} # a room model's walking grid, by type
static var _pool: ShaderMaterial = null
static var _hull_mats := {}
static var _craft_models := {} # craft type -> its joined mesh as the battle draws it (TftdMapNode.build_craft_model), or null
static var _craft_span := Vector2.ZERO # the largest craft's footprint in the battle's units (x across, y along)
static var craft_dir := MODELS # where the Craft_<TYPE>.glb are looked for (a test points it elsewhere: craft_files())

func _init() -> void:
	_goal = _cam.duplicate()

func _ready() -> void:
	_ensure_world()

## Lets go of the models, meshes and materials kept between builds (the base screens closing). The craft's own
## meshes stay: each takes a second or so to build (craft_model); only a mesh is kept (no nodes), so nothing is left
## to free at exit.
static func forget() -> void:
	_scenes.clear()
	_meshes.clear()
	_mats.clear()
	_shaders.clear()
	_occ.clear()
	_hull_mats.clear()
	_pool = null
	_overlay = null
	_overlay_lit = null

# ---- what is where ----

## The base laid out: its rooms (the facility, its size in cells, its middle, being built or not), the tunnels between
## finished neighbours (where each runs, and whether along X) and the craft at home in their pens. No nodes.
static func plan(st, b: Dictionary) -> Dictionary:
	var out := {"rooms": [], "tunnels": [], "subs": []}
	for f in b.get("fac", []):
		var s: int = Rules.facility(f.type).get("size", 1)
		out.rooms.append({"f": f, "size": s, "building": int(f.days) > 0,
			"center": Vector3((int(f.x) + s * 0.5) * CELL, 0.0, (int(f.y) + s * 0.5) * CELL)})
	# joins between finished facilities, to the right and below, one for each pair of touching cells (the 2D joins)
	for f in b.get("fac", []):
		if int(f.days) > 0:
			continue
		var s: int = Rules.facility(f.type).get("size", 1)
		for i in s:
			var right := Ops.at(b, int(f.x) + s, int(f.y) + i)
			if not right.is_empty() and int(right.days) <= 0 and right != f:
				out.tunnels.append({"pos": Vector3((int(f.x) + s) * CELL, 0.0, (int(f.y) + i + 0.5) * CELL), "along_x": true,
					"a": f, "b": right})
			var below := Ops.at(b, int(f.x) + i, int(f.y) + s)
			if not below.is_empty() and int(below.days) <= 0 and below != f:
				out.tunnels.append({"pos": Vector3((int(f.x) + i + 0.5) * CELL, 0.0, (int(f.y) + s) * CELL), "along_x": false,
					"a": f, "b": below})
	# craft at home, one to a finished pen, in the order the 2D view puts them
	if st != null:
		var crafts := Ops.crafts_of(st, b)
		var n := 0
		for f in b.get("fac", []):
			if not Rules.facility(f.type).has("crafts") or int(f.days) > 0:
				continue
			if n < crafts.size():
				var c: Dictionary = crafts[n]
				n += 1
				if c.get("status", "home") == "home":
					out.subs.append({"craft": c, "pen": f})
	return out

static func signature(st, b: Dictionary) -> String:
	var crafts := []
	if st != null:
		for c in Ops.crafts_of(st, b):
			crafts.append([c.get("id"), c.get("status", "")])
	return JSON.stringify([b.get("id", -1), b.get("fac", []), crafts])

## Who is at work where (base_life.gd's people()) and the autopsy: when only this changes the base is not built
## again, only its people and the laboratory's table are (refresh_life).
static func life_signature(st, b: Dictionary) -> String:
	if st == null:
		return ""
	return JSON.stringify([Life.people(st, b), autopsy_kind(st, b)])

## The alien being opened in the base's laboratory (its unit type, as AQUA), "" when no autopsy is being researched:
## a research project of the base's on a corpse (pages_info.gd's TOPICS: "Aquatoid Corpse" ...) with scientists on it.
static func autopsy_kind(st, b: Dictionary) -> String:
	if st == null:
		return ""
	for r in st.research:
		if int(r.get("base", b.get("id", -1))) != int(b.get("id", -1)) or int(r.get("scientists", 0)) <= 0:
			continue
		var k := Lab.autopsy_of(str(r.get("topic", "")))
		if k != "":
			return k
	return ""

## Builds again if the base (or the base shown) has changed; if only its people have (staff moved on or off a
## project, an autopsy started or stopped), puts them and the laboratory's table right without building again (the
## camera, the faded roof and the walls stay as they are). True if anything changed.
func sync(st, b: Dictionary) -> bool:
	var s := signature(st, b)
	if s != _sig or base.get("id") != b.get("id"):
		build(st, b)
		return true
	state = st
	base = b
	if life_signature(st, b) == _life_sig:
		return false
	refresh_life()
	return true

## The people and the autopsy brought up to date with the state: each laboratory's body laid on or taken off its
## table, and the figures of the room flown in to made again.
func refresh_life() -> void:
	_life_sig = life_signature(state, base)
	var first := true
	for r in rooms:
		if r.f.type != "Laboratory" or r.building:
			continue
		var kind := autopsy_kind(state, base) if first else ""
		first = false
		if r.get("lab") == null:
			continue
		if kind == str(r.get("autopsy", "")):
			continue
		r.autopsy = kind
		var model: Node3D = r.node.get_child(0)
		if kind == "":
			r.lab.clear_corpse()
			Lab.hide_stand_in(model)
		else:
			r.lab.place_corpse(kind, model)
	if not selected.is_empty() and not selected.building:
		_clear_workers()
		_spawn_workers(selected)

## The base's rooms, tunnels, scaffolds and craft, made anew.
func build(st, b: Dictionary) -> void:
	_ensure_world()
	var same_base: bool = not base.is_empty() and base.get("id") == b.get("id")
	var keep: Dictionary = selected.f if not selected.is_empty() else {}
	state = st
	base = b
	_sig = signature(st, b)
	_life_sig = life_signature(st, b)
	for c in _content.get_children():
		_content.remove_child(c)
		c.queue_free()
	rooms.clear()
	tunnels.clear()
	frames.clear()
	subs.clear()
	_workers.clear()
	_crew = null
	_spinners.clear()
	_blinkers.clear()
	_bobbers.clear()
	_vents.clear()
	selected = {}
	hovered = {}
	var p := plan(st, b)
	for r in p.rooms:
		var room: Dictionary = r.duplicate()
		room.roof = []
		room.meshes = []
		room.spots = []
		room.model = false
		room.roof_a = 1.0
		var node := Node3D.new()
		node.name = "%s_%d_%d" % [String(r.f.type).replace(" ", "_").replace(".", ""), int(r.f.x), int(r.f.y)]
		node.position = r.center
		_content.add_child(node)
		room.node = node
		if r.building:
			room.height = 3.6
			node.add_child(_scaffold(r.f, r.size))
			frames.append(room)
		else:
			room.height = 5.4 if r.size == 1 else 4.6
			var m := load_model(model_name(r.f.type))
			if m != null:
				room.model = true
				node.add_child(m)
			else:
				node.add_child(_standin(r.f.type, r.size))
			_prepare(room)
			if m != null and _has_walls(m):
				room.walls = Lab.walls_of(m)
				room.wall_meshes = {}
				for side in room.walls:
					room.wall_meshes[side] = []
					for w in room.walls[side]:
						if w is MeshInstance3D:
							room.wall_meshes[side].append(w)
						room.wall_meshes[side].append_array(w.find_children("*", "MeshInstance3D", true, false))
				room.cut = {}
				room.wall_a = 1.0
			if m != null:
				if r.f.type == "Laboratory":
					_lab_life(room, m)
			_set_roof(room, roof_goal(room)) # as it should be from the start: no roofs coming off at every rebuild
		rooms.append(room)
	for t in p.tunnels:
		var tn := _tunnel(t.along_x)
		tn.position = t.pos
		_content.add_child(tn)
		tunnels.append({"pos": t.pos, "along_x": t.along_x, "node": tn})
		# the doors where it joins stand open (hidden): all of the nearest door's parts (Door_<side>...)
		for f in [t.a, t.b]:
			var r := _room_of(f)
			var best := {}
			var near := 2.6
			for d in r.get("doors", []):
				var dd: float = Vector2(d.at.x - t.pos.x, d.at.z - t.pos.z).length()
				if dd < near:
					near = dd
					best = d
			if not best.is_empty():
				for d in r.doors:
					if d.side == best.side and Vector2(d.at.x - best.at.x, d.at.z - best.at.z).length() < 2.6:
						d.mi.visible = false
						d.mi.set_meta("tunnel_open", true) # stays open: _cut_walls never shows it again
	for s in p.subs:
		var pen := _room_of(s.pen)
		if pen.is_empty():
			continue
		# where it floats: the pen model's Craft_Dock (bow along the empty's +Z here), else the stand-in's pool; shown
		# by its own model (_real_craft), else the pen model's own Triton, else the stand-in
		var at := Transform3D(Basis.IDENTITY, pen.center + Vector3(0, 0.46, 0))
		var size := Vector2(12.9, 5.9)
		if pen.get("dock") != null:
			var dock: Node3D = pen.dock
			var ex: Dictionary = dock.get_meta("extras", {}) if dock.has_meta("extras") else {}
			size = Vector2(float(ex.get("length", 11.0)), float(ex.get("width", 7.0)))
			at = Transform3D(Basis.IDENTITY, pen.center) * _xf_to(dock, pen.node) * Transform3D(Basis(Vector3.UP, PI), Vector3.ZERO)
		var type := str(s.craft.get("type", "TRITON"))
		var real := _real_craft(type, size.x, size.y)
		if real:
			real.transform = at * real.transform
			real.visible = pen.get("seen", false) # some 150 000 triangles: drawn only while the pen is seen into
			pen.craft_node = real
			_content.add_child(real, true)
			# held by the pen's mooring pads: it rides the swell only a little, and does not roll
			_bobbers.append({"node": real, "y": real.position.y, "ph": _rng.randf() * TAU, "a": MOORED_BOB, "r": 0.0})
			subs.append({"craft": s.craft, "node": real})
			continue
		if type == "TRITON" and pen.get("craft_model") != null: # the pen model's own Triton
			var cm: Node3D = pen.craft_model
			cm.visible = true
			subs.append({"craft": s.craft, "node": cm})
			continue
		var sub := _sub(type, size.x, size.y)
		sub.transform = at
		_content.add_child(sub, true)
		_bobbers.append({"node": sub, "y": sub.position.y, "ph": _rng.randf() * TAU, "a": 0.06, "r": 0.012})
		subs.append({"craft": s.craft, "node": sub})
	_set_holes()
	_hov_frame.visible = false
	_sel_frame.visible = false
	if same_base and not keep.is_empty():
		for r in rooms:
			if int(r.f.x) == int(keep.x) and int(r.f.y) == int(keep.y) and r.f.type == keep.type:
				select(r.f)
				return
	if not same_base:
		overview(true)
	elif not keep.is_empty():
		overview()

func _room_of(f: Dictionary) -> Dictionary:
	for r in rooms:
		if r.f == f:
			return r
	return {}

## The file a facility's model is in: "Living Quarters" -> Living_Quarters; "M.C. Lab" -> M.C._Lab or MC_Lab.
static func model_name(type: String) -> String:
	return type.replace(" ", "_")

static func model_path(name: String) -> String:
	for path in model_paths(name):
		if FileAccess.file_exists(path):
			return path
	return ""

static func model_paths(name: String) -> Array[String]:
	var names := [name, name.replace(".", ""), name.replace(".", "_").replace("__", "_")]
	var folders := [MODELS]
	if SPLIT_DEFENCES.has(name):
		folders = [DEFENCE_MODELS, MODELS]
	var paths: Array[String] = []
	for folder in folders:
		var dir := ProjectSettings.globalize_path(folder)
		for n in names:
			var p := dir.path_join(n + ".glb")
			if not paths.has(p):
				paths.append(p)
	return paths

static func _valid_defence_model(name: String, model: Node, path: String) -> bool:
	var defence_root := ProjectSettings.globalize_path(DEFENCE_MODELS).trim_suffix("/").trim_suffix("\\") + "/"
	if not SPLIT_DEFENCES.has(name) or not path.begins_with(defence_root):
		return true
	var spin := model.find_child("Spin_turret", true, false)
	if not (spin is MeshInstance3D) or (spin as MeshInstance3D).mesh == null:
		return false
	var roof := model.find_child("Shell_Roof", true, false)
	if not (roof is MeshInstance3D) or (roof as MeshInstance3D).mesh == null:
		return false
	for side in ["N", "E", "S", "W"]:
		var door := model.find_child("Door_" + side, true, false)
		if not (door is MeshInstance3D) or (door as MeshInstance3D).mesh == null:
			return false
	return model.find_children("Spot_*", "Node3D", true, false).size() >= 4

## A room model (or the worker) from cache/base/models, read at run time; null while there is none. Read again
## when the file changes.
static func load_model(name: String) -> Node3D:
	for path in model_paths(name):
		if not FileAccess.file_exists(path):
			continue
		var mtime := FileAccess.get_modified_time(path)
		if not _scenes.has(path) or int(_scenes[path].mtime) != mtime:
			var doc := GLTFDocument.new()
			var gs := GLTFState.new()
			var scene: PackedScene = null
			if doc.append_from_file(path, gs) == OK:
				mipmapped(gs)
				var made := doc.generate_scene(gs)
				if made and _valid_defence_model(name, made, path):
					var packed := PackedScene.new()
					if packed.pack(made) == OK:
						scene = packed
				if made:
					made.free()
			_scenes[path] = {"mtime": mtime, "scene": scene}
		var sc: PackedScene = _scenes[path].scene
		if sc:
			var result := sc.instantiate() as Node3D
			if result and SPLIT_DEFENCES.has(name):
				result.set_meta("defence_source", path)
			return result
	return null

## A model's textures come out of a glTF read at run time without mipmaps, so from afar their fine lines (the floor
## tiles' grout, gratings, hazard stripes) are point-sampled into a crawling moire: make the mip chain, and filter
## them anisotropically for floors seen at a slant.
static func mipmapped(gs: GLTFState) -> void:
	for t in gs.get_images():
		var tex := t as ImageTexture
		if tex == null:
			continue
		var im: Image = tex.get_image()
		if im and not im.has_mipmaps():
			im.generate_mipmaps()
			tex.set_image(im)
	for m in gs.get_materials():
		if m is BaseMaterial3D:
			(m as BaseMaterial3D).texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC

## A node's transform relative to one of its ancestors (the room's node), whether or not it is in the tree.
static func _xf_to(n: Node, top: Node) -> Transform3D:
	var t := Transform3D.IDENTITY
	var c := n
	while c != null and c != top:
		if c is Node3D:
			t = (c as Node3D).transform * t
		c = c.get_parent()
	return t

## The open sea water of the pools, one material for all (its view of the water set every frame).
static func _pool_material() -> ShaderMaterial:
	if _pool == null:
		_pool = ShaderMaterial.new()
		_pool.shader = _shader("pool")
		_pool.set_shader_parameter("sun_dir", SUN_DIR)
	return _pool

## The sea bed opened under every pool of open water (no sand over the shafts).
func _set_holes() -> void:
	var holes := PackedVector4Array()
	var rnd := PackedFloat32Array()
	for r in rooms:
		for w in r.get("water", []):
			var mi := w as MeshInstance3D
			var xf := _xf_to(mi, r.node)
			var box := mi.get_aabb()
			var c: Vector3 = r.center + xf * box.get_center()
			var half := (xf.basis * box.size).abs() * 0.5 + Vector3(0.03, 0, 0.03)
			if holes.size() < 8:
				holes.append(Vector4(c.x, c.z, half.x, half.z))
				rnd.append(1.0 if mi.mesh.surface_get_array_len(0) > 4 else 0.0)
	var n := holes.size()
	while holes.size() < 8:
		holes.append(Vector4(-1000, -1000, 0.001, 0.001))
		rnd.append(0.0)
	_floor_mat.set_shader_parameter("holes", holes)
	_floor_mat.set_shader_parameter("hole_round", rnd)
	_floor_mat.set_shader_parameter("hole_count", n)

## Finds a room's roof, staff spots, lights, water, doors, craft dock, ceiling lamps, vents, spinning and blinking
## parts.
func _prepare(room: Dictionary) -> void:
	room.lights = []
	room.lamps = [] # [mesh, surface, its material]: the lamps high on the walls, dimmed while looking in
	room.doors = [] # {mi, at, side}: the door leaves (and the parts of each Door_<side>), where they are
	room.water = []
	room.dock = null
	room.craft_model = null # the pen model's own sub (Craft_Triton), shown while a craft is home
	room.captives = [] # Captive_n: shown while n aliens are held
	room.trainees = [] # Trainee_n: shown by the number in training
	room.inside = false
	var stack: Array = [room.node]
	var in_roof := {}
	var vents := []
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		var nm := String(n.name)
		var roofed: bool = in_roof.has(n.get_parent()) or nm.begins_with("Shell_Roof")
		if roofed:
			in_roof[n] = true
		if n is MeshInstance3D:
			var mi := n as MeshInstance3D
			if nm.begins_with("Water_"):
				mi.material_override = _pool_material()
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				room.water.append(mi)
			else:
				room.meshes.append(n)
				if roofed:
					room.roof.append(n)
					mi.material_overlay = _caustic_overlay()
				elif nm.begins_with("Door_"):
					room.doors.append({"mi": mi, "at": room.center + _xf_to(mi, room.node) * mi.get_aabb().get_center(),
						"side": nm.get_slice("_", 1)})
				elif mi.mesh:
					for i in mi.mesh.get_surface_count():
						var mat := mi.mesh.surface_get_material(i)
						if mat is BaseMaterial3D and (mat as BaseMaterial3D).emission_enabled and mat.resource_name.begins_with("lamp"):
							room.lamps.append([mi, i, mat])
		if n is Node3D and n != room.node:
			if nm.begins_with("Spot_"):
				room.spots.append(n)
			elif nm.begins_with("Light_"):
				var ex: Dictionary = n.get_meta("extras", {}) if n.has_meta("extras") else {}
				var c: Array = ex.get("colour", [1.0, 0.84, 0.63])
				var l := OmniLight3D.new()
				l.light_color = Color(float(c[0]), float(c[1]), float(c[2]))
				l.light_energy = float(ex.get("energy", 60.0)) / 60.0 * LIGHT_GAIN
				l.omni_range = float(ex.get("range", 6.5 if room.size == 1 else 10.0))
				l.light_volumetric_fog_energy = 0.0
				l.visible = false # lit while the room is looked into
				n.add_child(l)
				room.lights.append(l)
			elif nm == "Craft_Dock":
				room.dock = n
			elif nm.begins_with("Craft_"):
				room.craft_model = n
				n.visible = false
			elif nm.begins_with("Captive_"):
				room.captives.append(n)
			elif nm.begins_with("Trainee_"):
				room.trainees.append(n)
			elif nm.begins_with("Vent_"):
				vents.append(n)
			elif nm.begins_with("Spin_"):
				_spinners.append({"node": n, "speed": 0.4 + 0.3 * (nm.hash() % 5) / 4.0})
			elif nm.begins_with("Blink_"):
				_blinkers.append({"node": n, "ph": float(nm.hash() % 100) / 100.0 * TAU})
		for c in n.get_children():
			stack.push_back(c)
	_show_numbered(room.captives, int(base.get("aliens", 0)))
	_show_numbered(room.trainees, int(base.get("in_training", 0)))
	if room.spots.is_empty(): # a model without spots: a ring of them round the middle
		var n := 4 * int(room.size)
		for i in n:
			var a := TAU * i / n
			var s := Node3D.new()
			s.name = "Spot_%d" % i
			s.position = Vector3(cos(a), 0, sin(a)) * 2.6 * room.size
			s.rotation.y = atan2(cos(a), sin(a)) # facing out, toward the walls
			room.node.add_child(s)
			room.spots.append(s)
	if vents.is_empty(): # a model without vents: one on its top
		var v := Node3D.new()
		v.position = Vector3(1.6, room.height - 0.4, -1.2) * room.size
		room.node.add_child(v)
		vents.append(v)
	for v in vents:
		_vents.append(_vent(v))

## Shows the first n of name_1, name_2 ... (by their number), hides the rest.
static func _show_numbered(nodes: Array, n: int) -> void:
	for nd in nodes:
		nd.visible = String(nd.name).get_slice("_", 1).to_int() <= n

# ---- the camera ----

## The whole base in view as the game's base view has it: straight down, north up, its 6 x 6 cells filling the
## square where the game draws its grid (the view's 192 x 192 pixels), through a long lens so that it looks flat.
func overview(at_once := false) -> void:
	_goal.yaw = 0.0
	_goal.pitch = deg_to_rad(90.0)
	_goal.fov = FOV_TOP
	_goal.lift = 0.0
	_pan = Vector3.ZERO
	var fit := fit_view(TOP_BOX, _goal.yaw, _goal.pitch, _aspect(), FOV_TOP)
	_goal.target = fit.target
	_goal.dist = fit.dist
	if at_once:
		_cam = _goal.duplicate()
		_cam.yaw = _goal.yaw
		_place_camera()

func _aspect() -> float:
	if is_inside_tree():
		var vs := Vector2(get_viewport().get_visible_rect().size)
		if vs.y > 0.0:
			return vs.x / vs.y
	return 1.0

## Where to look from, and from how far, so that a box is wholly in a view turned to yaw and pitch: the box's
## corners measured across the view, the look moved to their middle, then drawn back until the widest fits.
func fit_view(box: AABB, yaw: float, pitch: float, aspect: float, fov := -1.0) -> Dictionary:
	var c := cos(pitch)
	var back := Vector3(sin(yaw) * c, sin(pitch), cos(yaw) * c)
	var right := Vector3(cos(yaw), 0, -sin(yaw)) # level, whatever the pitch (straight down too)
	var up := back.cross(right)
	if fov <= 0.0:
		fov = camera.fov if camera else FOV_ROOM
	var tv := tan(deg_to_rad(fov * 0.5))
	var th := tv * aspect
	var target := box.get_center()
	var dist := 60.0
	for it in 4:
		var lo := Vector2(INF, INF)
		var hi := Vector2(-INF, -INF)
		var need := 0.0
		for i in 8:
			var r := box.get_endpoint(i) - target
			var x := r.dot(right)
			var y := r.dot(up)
			var b := r.dot(back)
			need = maxf(need, maxf(b + absf(x) / th, b + absf(y) / tv))
			var depth := dist - b
			lo = Vector2(minf(lo.x, x / depth), minf(lo.y, y / depth))
			hi = Vector2(maxf(hi.x, x / depth), maxf(hi.y, y / depth))
		dist = need
		# move the look to the middle of what is seen
		var mid := (lo + hi) * 0.5 * dist
		target += right * mid.x + up * mid.y
	return {"target": target, "dist": dist * 1.01}

func orbit(dx: float, dy: float) -> void:
	_goal.yaw -= dx * 0.008
	_goal.pitch = clampf(_goal.pitch + dy * 0.005, deg_to_rad(28.0), deg_to_rad(90.0))
	if selected.is_empty(): # turned away from the top view: the wider lens, for a look across the base
		_goal.fov = lerpf(FOV_ROOM, FOV_TOP, clampf((_goal.pitch - deg_to_rad(70.0)) / deg_to_rad(20.0), 0.0, 1.0))

## Nearer (steps < 0) or farther. Inside a room, nearer goes toward what the room holds, or toward the point under
## the mouse (uv: where in the view, 0..1) when there is one.
func zoom(steps: float, uv := Vector2(-1, -1)) -> void:
	var lo := 40.0
	var hi := 240.0
	if not selected.is_empty():
		lo = 7.0 * selected.size
		hi = 30.0 * selected.size
	var before: float = _goal.dist
	_goal.dist = clampf(_goal.dist * pow(1.13, steps), lo, hi)
	if selected.is_empty() or selected.building:
		return
	var half: float = CELL * selected.size * 0.5 - 1.2
	if steps < 0.0 and uv.x >= 0.0:
		# toward the floor under the mouse, as far as the nearer view goes
		var ray := _ray(uv)
		if not ray.is_empty() and absf(ray.d.y) > 1e-4:
			var t: float = (0.6 - ray.o.y) / ray.d.y
			var at: Vector3 = ray.o + ray.d * t - selected.center
			var k: float = 1.0 - _goal.dist / before
			_pan = _pan.lerp(Vector3(at.x, 0, at.z), clampf(k * 1.4, 0.0, 1.0))
	elif steps < 0.0:
		var focus: Vector3 = selected.get("focus", Vector3.ZERO)
		var k := clampf((15.0 * selected.size - _goal.dist) / (8.0 * selected.size), 0.0, 1.0)
		_pan = _pan.lerp(focus, k)
	elif steps > 0.0:
		_pan = _pan.lerp(Vector3.ZERO, clampf(1.0 - before / _goal.dist, 0.0, 1.0) * 1.5)
	_pan = Vector3(clampf(_pan.x, -half, half), 0, clampf(_pan.z, -half, half))
	_goal.target = selected.center + Vector3(0, 0.6, 0) + _pan

## Moves the look about the room flown in to, by screen pixels of the view (a middle drag).
func pan(dx: float, dy: float) -> void:
	if selected.is_empty():
		return
	var yaw: float = _cam.yaw
	var right := Vector3(cos(yaw), 0, -sin(yaw))
	var fwd := Vector3(-sin(yaw), 0, -cos(yaw))
	var k: float = float(_cam.dist) * 0.0016
	_pan += (-right * dx + fwd * dy) * k
	var half: float = CELL * selected.size * 0.5 - 1.2
	_pan = Vector3(clampf(_pan.x, -half, half), 0, clampf(_pan.z, -half, half))
	_goal.target = selected.center + Vector3(0, 0.6, 0) + _pan

func _place_camera() -> void:
	if camera == null:
		return
	var c: float = cos(_cam.pitch)
	var off := Vector3(sin(_cam.yaw) * c, sin(_cam.pitch), cos(_cam.yaw) * c) * float(_cam.dist)
	# up on the screen is the way the camera faces across the sea bed (north, from the top view); also straight down
	var ahead := Vector3(-sin(_cam.yaw), 0, -cos(_cam.yaw))
	camera.transform = Transform3D(Basis.looking_at(-off, ahead), _cam.target + off)
	camera.fov = float(_cam.get("fov", FOV_ROOM))
	camera.v_offset = -float(_cam.lift) * float(_cam.dist)

# ---- choosing ----

## What is under a point of the view (0..1 across and down): the room hit first, else the cell of the sea floor.
func pointer(uv: Vector2) -> Dictionary:
	var ray := _ray(uv)
	if ray.is_empty():
		return {"fac": {}, "cell": Vector2i(-1, -1)}
	return pick(ray.o, ray.d)

func pick(o: Vector3, d: Vector3) -> Dictionary:
	var best := INF
	var hit := {}
	for r in rooms:
		var h: float = CELL * r.size * 0.5 - 0.5
		var lo := Vector3(r.center.x - h, 0.0, r.center.z - h)
		var hi := Vector3(r.center.x + h, r.height, r.center.z + h)
		var t := _ray_box(o, d, lo, hi)
		if t >= 0.0 and t < best:
			best = t
			hit = r.f
	var cell := Vector2i(-1, -1)
	if not hit.is_empty():
		cell = Vector2i(int(hit.x), int(hit.y))
	else:
		var g := ground_at(o, d)
		if g.x >= 0.0 and g.z >= 0.0 and g.x < CELL * Rules.GRID and g.z < CELL * Rules.GRID:
			cell = Vector2i(int(g.x / CELL), int(g.z / CELL))
	return {"fac": hit, "cell": cell}

## The cell a facility of `size` cells being placed would take with the pointer at uv: centred on the pointer.
func place_cell(uv: Vector2, size: int) -> Vector2i:
	var ray := _ray(uv)
	if ray.is_empty():
		return Vector2i(-1, -1)
	var g := ground_at(ray.o, ray.d)
	if is_nan(g.x):
		return Vector2i(-1, -1)
	var c := Vector2i(floori(g.x / CELL - (size - 1) * 0.5), floori(g.z / CELL - (size - 1) * 0.5))
	if c.x < 0 or c.y < 0 or c.x + size > Rules.GRID or c.y + size > Rules.GRID:
		return Vector2i(-1, -1)
	return c

static func ground_at(o: Vector3, d: Vector3) -> Vector3:
	if absf(d.y) < 1e-5:
		return Vector3(NAN, NAN, NAN)
	var t := -o.y / d.y
	if t < 0.0:
		return Vector3(NAN, NAN, NAN)
	return o + d * t

static func _ray_box(o: Vector3, d: Vector3, lo: Vector3, hi: Vector3) -> float:
	var t0 := -INF
	var t1 := INF
	for k in 3:
		if absf(d[k]) < 1e-8:
			if o[k] < lo[k] or o[k] > hi[k]:
				return -1.0
			continue
		var a := (lo[k] - o[k]) / d[k]
		var b := (hi[k] - o[k]) / d[k]
		t0 = maxf(t0, minf(a, b))
		t1 = minf(t1, maxf(a, b))
	if t1 < maxf(t0, 0.0):
		return -1.0
	return maxf(t0, 0.0)

func _ray(uv: Vector2) -> Dictionary:
	if camera == null:
		return {}
	_place_camera()
	var vs := Vector2(get_viewport().get_visible_rect().size) if is_inside_tree() else Vector2(512, 512)
	var px := uv * vs
	return {"o": camera.project_ray_origin(px), "d": camera.project_ray_normal(px)}

func hover(f: Dictionary) -> void:
	var r := _room_of(f) if not f.is_empty() else {}
	if is_same(r, hovered):
		return
	_glow(hovered, false)
	hovered = r
	if not is_same(r, selected):
		_glow(r, true)
	_frame_on(_hov_frame, r if not is_same(r, selected) else {}, Color(0.35, 0.8, 1.0), 0.9)

## The room under the mouse glows at its edges (its meshes' overlay); roofs keep their caustics.
func _glow(r: Dictionary, on: bool) -> void:
	if r.is_empty() or not r.has("meshes"):
		return
	for m in r.meshes:
		if is_instance_valid(m):
			(m as MeshInstance3D).material_overlay = _highlight_overlay() if on else (_caustic_overlay() if m in r.roof else null)
	if r.building: # a scaffold: its frame of posts glows
		for m in r.node.find_children("*", "MeshInstance3D", true, false):
			(m as MeshInstance3D).material_overlay = _highlight_overlay() if on else null

## Flies in to a room: its roof fades, its staff come out at their places.
func select(f: Dictionary) -> void:
	var r := _room_of(f)
	if r.is_empty():
		return
	_clear_workers()
	_glow(r, false)
	selected = r
	cover_selected = false
	_pan = Vector3.ZERO
	_goal.target = r.center + Vector3(0, 0.6, 0)
	_goal.dist = 15.0 * r.size if not r.building else 15.0 * r.size + 9.0
	_goal.pitch = deg_to_rad(60.0)
	_goal.fov = FOV_ROOM
	_goal.lift = 0.11 # the room shown above the page's panel, which covers the view's lower quarter
	if not r.building and not r.has("focus"):
		r.focus = _occupancy(r).focus
	_frame_on(_sel_frame, r, Color(0.45, 1.0, 1.0), 1.6)
	_frame_on(_hov_frame, {}, Color.WHITE, 0.0)
	if not r.building:
		_spawn_workers(r)

func deselect() -> void:
	if selected.is_empty():
		return
	selected = {}
	cover_selected = false
	_clear_workers()
	_frame_on(_sel_frame, {}, Color.WHITE, 0.0)
	overview()

func _frame_on(m: MeshInstance3D, r: Dictionary, c: Color, strength: float) -> void:
	if m == null:
		return
	if r.is_empty():
		m.visible = false
		return
	var w: float = CELL * r.size + 0.4
	m.visible = true
	m.position = Vector3(r.center.x, 0.06, r.center.z)
	m.scale = Vector3(w, 1, w)
	var mat := m.material_override as ShaderMaterial
	mat.set_shader_parameter("colour", c)
	mat.set_shader_parameter("strength", strength)
	mat.set_shader_parameter("size", Vector2(w, w))

## The facility being placed, as a ghost on its cells: green where it may go, red where not. type "" to take it away.
func set_ghost(type: String, cell: Vector2i, ok: bool) -> void:
	if _ghost == null:
		return
	if type == "" or cell.x < 0:
		_ghost.visible = false
		_floor_mat.set_shader_parameter("grid", 0.0 if type == "" else 1.0)
		return
	_floor_mat.set_shader_parameter("grid", 1.0)
	var s: int = Rules.facility(type).get("size", 1)
	var w := CELL * s - 0.6
	_ghost.visible = true
	_ghost.position = Vector3((cell.x + s * 0.5) * CELL, 0.0, (cell.y + s * 0.5) * CELL)
	var c := Color(0.3, 1.0, 0.45) if ok else Color(1.0, 0.3, 0.22)
	for m in _ghost_parts:
		(m as Node3D).scale = Vector3(w, 1, w)
		var mat := (m as MeshInstance3D).material_override as ShaderMaterial
		mat.set_shader_parameter("colour", c)
		mat.set_shader_parameter("size", Vector2(w, w))
	# the facility itself, drawn as light
	if type != _ghost_type:
		_ghost_type = type
		if _ghost_model:
			_ghost_model.queue_free()
		var m := load_model(model_name(type))
		if m == null:
			m = _standin(type, s)
		_ghost_model = m
		_ghost.add_child(m)
		for mi in m.find_children("*", "MeshInstance3D", true, false):
			(mi as MeshInstance3D).material_override = _ghost_mat
			(mi as MeshInstance3D).material_overlay = null
			(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_ghost_mat.set_shader_parameter("colour", c)

# ---- the staff ----

## What a room is doing, for the panel and its staff: lines of text, how many work there and who they are.
static func room_info(st, b: Dictionary, f: Dictionary) -> Dictionary:
	var r := Rules.facility(f.type)
	var lines := []
	var staff := 0
	var role := "aquanaut"
	if int(f.days) > 0:
		lines.append("BUILDING> %d DAY%s LEFT" % [int(f.days), "" if int(f.days) == 1 else "S"])
		lines.append("UPKEEP ONCE BUILT> " + _money(int(r.get("monthly", 0))))
		return {"lines": lines, "staff": 0, "role": role}
	var share := func(total: int, key: String) -> int:
		var i := 0
		for g in b.fac:
			if g == f:
				break
			if int(g.days) <= 0 and Rules.facility(g.type).has(key):
				i += 1
		var cap: int = int(r.get(key, 0))
		return clampi(total - i * cap, 0, cap)
	if r.has("personnel"):
		var home := 0
		if st != null:
			for s in Ops.soldiers_of(st, b):
				var c: Dictionary = st.find(st.crafts, int(s.get("craft", -1))) if int(s.get("craft", -1)) >= 0 else {}
				if c.is_empty() or c.get("status", "home") == "home":
					home += 1
		var people := int(Ops.used(st, b, "personnel")) if st != null else 0
		var here: int = share.call(people, "personnel")
		lines.append("LIVING HERE> %d OF %d" % [here, int(r.personnel)])
		lines.append("AQUANAUTS AT HOME> %d" % home)
		staff = mini(here, home)
		role = "aquanaut"
	elif r.has("labs"):
		var n: int = share.call(int(b.get("scientists", 0)), "labs")
		lines.append("SCIENTISTS AT WORK> %d OF %d" % [n, int(r.labs)])
		lines.append("RESEARCH> NO PROJECT YET")
		staff = n
		role = "scientist"
	elif r.has("workshops"):
		var n: int = share.call(int(b.get("engineers", 0)), "workshops")
		lines.append("ENGINEERS AT WORK> %d OF %d" % [n, int(r.workshops)])
		lines.append("PRODUCTION> NOTHING YET")
		staff = n
		role = "engineer"
	elif r.has("storage"):
		var used := Ops.used(st, b, "storage") if st != null else 0.0
		lines.append("STORES> %.1f OF %d UNITS" % [used, Ops.capacity(b, "storage")])
		lines.append("KINDS OF ITEMS> %d" % b.get("stores", {}).size())
		staff = 1 + int(used > 25.0)
		role = "engineer"
	elif r.has("crafts"):
		var craft := craft_in_pen(st, b, f)
		if craft.is_empty():
			lines.append("CRAFT> NONE (A FREE PEN)")
		else:
			var at: String = {"home": "IN THE PEN", "out": "OUT", "back": "RETURNING", "there": "AT ITS TARGET"}.get(
				craft.get("status", "home"), "OUT")
			lines.append("CRAFT> %s %s" % [str(craft.get("name", "")).to_upper(), at])
			lines.append("CREW ASSIGNED> %d" % Ops.crew_of(st, craft).size())
		staff = 3 if not craft.is_empty() and craft.get("status", "home") == "home" else 1
		role = "engineer"
	elif r.get("lift", false):
		lines.append("THE WAY IN AND OUT")
		lines.append("OF THE BASE")
		staff = 2
	elif r.has("radar"):
		lines.append("RANGE> %d NAUTICAL MILES" % int(r.radar))
		lines.append("DETECTION CHANCE> %d%%" % int(r.get("radar_chance", 0)))
		staff = 2
		role = "scientist"
	elif r.has("defense"):
		lines.append("DEFENCE STRENGTH> %d" % int(r.defense))
		lines.append("HIT RATIO> %d%%" % int(r.get("hit", 0)))
		staff = 2
	elif r.has("aliens"):
		lines.append("ALIENS HELD> 0 OF %d" % int(r.aliens))
		staff = 1
	elif r.has("psi"):
		lines.append("M.C. TRAINING PLACES> %d" % int(r.psi))
		staff = 1
		role = "scientist"
	else:
		lines.append_array({"Bombardment Shield": ["SHIELDS THE BASE", "FROM BOMBARDMENT"],
			"M.C. Generator": ["GUARDS THE BASE", "AGAINST MIND CONTROL"]}.get(f.type, []))
		staff = 1
		role = "engineer"
	lines.append("UPKEEP> %s A MONTH" % _money(int(r.get("monthly", 0))))
	return {"lines": lines, "staff": staff, "role": role}

## The craft that belongs in a finished pen (at home or out): the base's craft given to its finished pens in turn, as
## the 2D view does; {} for a free pen or one still being built.
static func craft_in_pen(st, b: Dictionary, f: Dictionary) -> Dictionary:
	if st == null or int(f.get("days", 0)) > 0:
		return {}
	var n := 0
	var crafts := Ops.crafts_of(st, b)
	for g in b.get("fac", []):
		if Rules.facility(g.type).has("crafts") and int(g.days) <= 0:
			if g == f:
				return crafts[n] if n < crafts.size() else {}
			n += 1
	return {}

static func _money(n: int) -> String:
	var s := str(n)
	var out := ""
	while s.length() > 3:
		out = "," + s.right(3) + out
		s = s.left(s.length() - 3)
	return "$" + s + out

## The figures in a room, each by its trade: from who is where (base_life.gd's people(): scientists at research,
## engineers at production, the rest and the free aquanauts in the quarters, a craft's crew in its pen), else from the
## room's own staff (room_info); one figure for every three people of a trade, no more than `spots` in all.
## The rooms whose people come from people() alone: empty there means nobody (a laboratory with no research, a
## workshop with no production, quarters with everyone at work), not the room's own staff.
const PEOPLED := ["Laboratory", "Workshop", "Living Quarters"]
static func crowd(st, b: Dictionary, f: Dictionary, spots: int) -> Array:
	var who: Dictionary = {}
	for i in b.fac.size():
		var g: Dictionary = b.fac[i]
		if int(g.x) == int(f.x) and int(g.y) == int(f.y) and g.type == f.type:
			who = Life.people(st, b).get(i, {})
			break
	var out := []
	if who.is_empty() and st != null and f.type in PEOPLED:
		return out # nobody at work there: the idle are in the quarters (people())
	if who.is_empty() or f.type == "Alien Containment":
		var info := room_info(st, b, f)
		for k in figures(int(info.staff), spots):
			out.append(str(info.role))
		return out
	for kind in ["scientist", "engineer", "aquanaut"]:
		for k in figures(int(who.get(kind, 0)), spots - out.size()):
			out.append(kind)
	return out

## How many figures stand in a room for its staff: one for every three, at least one, no more than it has places.
static func figures(staff: int, spots: int) -> int:
	if staff <= 0:
		return 0
	return mini(spots, maxi(1, ceili(staff / 3.0)))

## Where the staff may walk in a room: a grid of OCC-metre squares over its cells, made once for each kind of room
## from its own triangles: floor where an up-facing face lies at floor level, blocked where anything stands between
## knee and head height (furniture, walls, rails), widened by a person's half-width. Also the room's focus: the
## middle of its biggest gathering of things away from the walls, where a nearer look goes.
func _occupancy(r: Dictionary) -> Dictionary:
	var key := "%s/%s" % [r.f.type, r.model]
	if _occ.has(key):
		return _occ[key]
	var half: float = CELL * r.size * 0.5
	var n := int(ceil(half * 2.0 / OCC))
	var floor := PackedByteArray()
	floor.resize(n * n)
	var block := PackedByteArray()
	block.resize(n * n)
	var stuff := PackedFloat32Array()
	stuff.resize(n * n)
	# The low table in quarters is below knee height. Its top is not flooring.
	var flat_limit := .15 if r.f.type == "Living Quarters" else .45
	var wall_in: float = half - 0.6 - 0.25 # the walls' inner faces
	for m in r.meshes:
		var mi := m as MeshInstance3D
		if m in r.roof or mi.mesh == null:
			continue
		var xf := _xf_to(mi, r.node)
		var faces := mi.mesh.get_faces()
		for i in range(0, faces.size(), 3):
			var a: Vector3 = xf * faces[i]
			var b: Vector3 = xf * faces[i + 1]
			var c: Vector3 = xf * faces[i + 2]
			var ylo := minf(a.y, minf(b.y, c.y))
			var yhi := maxf(a.y, maxf(b.y, c.y))
			if yhi < -0.05 or ylo > 1.8:
				continue
			var nrm := (b - a).cross(c - a)
			var flat := ylo > -0.06 and yhi < flat_limit and yhi - ylo < 0.04 and absf(nrm.y) > 0.9 * nrm.length()
			if not flat and yhi < 0.15:
				continue # lines, sills and kerbs on the floor: walked over
			var la := a.distance_to(b)
			var lb := a.distance_to(c)
			var na := int(la / (OCC * 0.6)) + 1
			var nb := int(lb / (OCC * 0.6)) + 1
			for u in na + 1:
				for v in nb + 1:
					var su := float(u) / na
					var sv := float(v) / nb
					if su + sv > 1.0:
						continue
					var q := a + (b - a) * su + (c - a) * sv
					var ix := int((q.x + half) / OCC)
					var iz := int((q.z + half) / OCC)
					if ix < 0 or iz < 0 or ix >= n or iz >= n:
						continue
					if flat:
						floor[iz * n + ix] = 1
					elif q.y > 0.15 and q.y < 1.8 and not (flat_limit > .15 and q.y < 0.5 and yhi - ylo < 0.04):
						block[iz * n + ix] = 1
						if maxf(absf(q.x), absf(q.z)) < wall_in - 0.9 and absf(q.x) + absf(q.z) < wall_in * 1.3:
							stuff[iz * n + ix] += 0.4 + q.y
	# walkable: floor, nothing standing on it within a person's half-width
	var walk := PackedByteArray()
	walk.resize(n * n)
	for z in n:
		for x in n:
			if floor[z * n + x] == 0:
				continue
			var ok := true
			for dz in range(-1, 2):
				for dx in range(-1, 2):
					var xx := x + dx
					var zz := z + dz
					if xx < 0 or zz < 0 or xx >= n or zz >= n or block[zz * n + xx] != 0:
						ok = false
			walk[z * n + x] = 1 if ok else 0
	var astar := AStarGrid2D.new()
	astar.region = Rect2i(0, 0, n, n)
	astar.cell_size = Vector2(OCC, OCC)
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.update()
	for z in n:
		for x in n:
			if walk[z * n + x] == 0:
				astar.set_point_solid(Vector2i(x, z))
	# the focus: the most things in a 3 m spread
	var focus := Vector3.ZERO
	var best := 0.0
	var rad := int(1.5 / OCC)
	var step := 2
	for z in range(0, n, step):
		for x in range(0, n, step):
			var sum := 0.0
			for dz in range(-rad, rad + 1, step):
				for dx in range(-rad, rad + 1, step):
					var xx := x + dx
					var zz := z + dz
					if xx >= 0 and zz >= 0 and xx < n and zz < n:
						sum += stuff[zz * n + xx]
			if sum > best:
				best = sum
				focus = Vector3((x + 0.5) * OCC - half, 0, (z + 0.5) * OCC - half)
	var out := {"n": n, "half": half, "walk": walk, "astar": astar, "focus": focus * 0.75}
	_occ[key] = out
	return out

static func _cell_of(o: Dictionary, p: Vector3) -> Vector2i:
	return Vector2i(int((p.x + o.half) / OCC), int((p.z + o.half) / OCC))

static func _free(o: Dictionary, c: Vector2i) -> bool:
	return c.x >= 0 and c.y >= 0 and c.x < o.n and c.y < o.n and o.walk[c.y * o.n + c.x] != 0

## The nearest free square to p (room space) within `most` metres, as a point; p itself when there is none.
static func _nearest_free(o: Dictionary, p: Vector3, most := 1.2) -> Vector3:
	var c := _cell_of(o, p)
	if _free(o, c):
		return p
	var reach := int(most / OCC)
	for ring in range(1, reach + 1):
		var best := Vector2i(-1, -1)
		var bd := INF
		for dz in range(-ring, ring + 1):
			for dx in range(-ring, ring + 1):
				if maxi(absi(dx), absi(dz)) != ring:
					continue
				var q := c + Vector2i(dx, dz)
				if _free(o, q) and Vector2(dx, dz).length() < bd:
					bd = Vector2(dx, dz).length()
					best = q
		if best.x >= 0:
			return Vector3((best.x + 0.5) * OCC - o.half, p.y, (best.y + 0.5) * OCC - o.half)
	return Vector3(NAN, NAN, NAN)

## The staff's places in a room: each spot moved off anything standing on it to the nearest clear floor (still
## facing its work), the spots with no clear floor near them left out.
func _places(r: Dictionary) -> Array:
	if r.has("places"):
		return r.places
	var o := _occupancy(r)
	var out := []
	for sp in r.spots:
		var p := _nearest_free(o, (sp as Node3D).position)
		if is_nan(p.x):
			continue
		var clash := false
		for q in out:
			if Vector2(q.at.x - p.x, q.at.z - p.z).length() < 0.6:
				clash = true
		if not clash:
			out.append({"at": p, "face": _yaw_of(sp)})
	r.places = out
	return out

func _spawn_workers(r: Dictionary) -> void:
	if r.get("lab") != null:
		_spawn_scientists(r)
		return
	var places := _places(r)
	var roles := crowd(state, base, r.f, places.size())
	if roles.is_empty():
		return
	var holder := Node3D.new()
	holder.name = "RoomCrew"
	holder.scale = Vector3.ONE / Lab.SCALE
	r.node.add_child(holder)
	_crew = Lab.new(holder)
	# A full room has no free station. Keep a couple of clear floor stops
	# for short breaks, without counting them as jobs or adding people.
	r.stops = places.duplicate()
	var grid := _occupancy(r)
	for target in [Vector3(-1.1,0,.2),Vector3(.8,0,-1.2),Vector3(.4,0,.9)]:
		var at := _nearest_free(grid,target)
		if is_nan(at.x): continue
		var clear := true
		for pl in r.stops:
			if at.distance_to(pl.at) < 1.05: clear = false
		if clear: r.stops.append({"at":at,"face":atan2(-at.x,-at.z)})
	var order := range(places.size())
	order.shuffle()
	var i := 0
	for k in order:
		if i >= roles.size():
			break
		var pl: Dictionary = places[k]
		var role := str(roles[i])
		var u := _worker(role, i)
		if not u: continue
		holder.add_child(u)
		u.position = Lab.u(pl.at)
		u.set_yaw(pl.face + PI)
		_crew._nearer_lod(u, 9.0)
		_crew._blob(u)
		var w := {"node": u, "room": r, "spot": k, "mode": "idle",
			"t": _rng.randf_range(2.0, 6.0), "face": pl.face, "role": role,
			"pace": _rng.randf_range(.93, 1.22), "index": i}
		_duty(w)
		_workers.append(w)
		i += 1

# ---- the laboratory: its scientists and the autopsy (room3d/lab_people.gd, shared with the lab preview) ----

## A laboratory model with its spots' file (Laboratory_spots.json: what each spot is for) gets its people from
## lab_people.gd: a node in the people's units (1 / SCALE) over its floor. The base's first laboratory has the
## autopsy, when one is being researched: the dead alien on the table, opened; otherwise the model's own body and
## sheet are hidden and the table is empty.
func _lab_life(room: Dictionary, model: Node3D) -> void:
	room.lab = null
	var first := true
	for r in rooms:
		if r.f.type == "Laboratory" and not r.building:
			first = false
	var kind := autopsy_kind(state, base) if first else ""
	var path := model_path("Laboratory").get_basename() + "_spots.json"
	var holder := Node3D.new()
	holder.name = "LabLife"
	holder.scale = Vector3.ONE / Lab.SCALE
	var lab := Lab.new(holder, hash([int(room.f.x), int(room.f.y)]))
	if not lab.load_spots(path):
		holder.free()
		Lab.hide_stand_in(model)
		return
	lab.spots_from_model(model)
	room.node.add_child(holder)
	room.lab = lab
	room.autopsy = kind
	if kind == "":
		Lab.hide_stand_in(model)
	else:
		lab.place_corpse(kind, model) # goes on a frame later (it reads the body as it lies)

## The scientists in a laboratory: a figure for each scientist at work there (base_life.gd's people()) up to
## LAB_FULL, then one for every three more (lab_figures), no more than the room has spots; each posed at the work of
## its spot, the autopsy team first while there is an autopsy. Men and women, the same ones each time for the same
## room. They cast no shadows (a soft blob under each instead): each figure drawn again for every shadow cascade
## costs too much in a full laboratory.
func _spawn_scientists(r: Dictionary) -> void:
	var lab: Lab = r.lab
	lab.clear_people()
	lab.rng.seed = hash([int(r.f.x), int(r.f.y)])
	var order := lab.fill_order(str(r.get("autopsy", "")) != "")
	var n := mini(lab_figures(lab_staff(state, base, r.f)), order.size())
	for i in n:
		var p := lab.add_scientist(order[i], i)
		if p.is_empty():
			continue
		if p.unit.get_busy() == 4:
			lab.carry(p)
		for g in p.unit.find_children("*", "GeometryInstance3D", true, false):
			(g as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_workers.append({"node": p.unit, "room": r, "spot": -1, "unit": true, "mode": "busy"})
	lab.autopsy_team()

## The game's figures are dear to draw (about 0.4 ms each on a laptop's GPU in a lit room): every scientist is
## shown up to LAB_FULL, beyond that one for every three more, so that a full laboratory (50) has 30.
const LAB_FULL := 20
static func lab_figures(staff: int) -> int:
	if staff <= LAB_FULL:
		return maxi(0, staff)
	return LAB_FULL + ceili((staff - LAB_FULL) / 3.0)

## The scientists in a laboratory: those on research there by base_life.gd's people() (none with no research: the
## idle ones are in the quarters); with no state, the room's own staff as room_info() counts it.
static func lab_staff(st, b: Dictionary, f: Dictionary) -> int:
	if st == null:
		return int(room_info(st, b, f).staff)
	for i in b.fac.size():
		var g: Dictionary = b.fac[i]
		if int(g.x) == int(f.x) and int(g.y) == int(f.y) and g.type == f.type:
			return int(Life.people(st, b).get(i, {}).get("scientist", 0))
	return 0

func _clear_workers() -> void:
	if _crew != null:
		if is_instance_valid(_crew.holder):
			_crew.holder.queue_free()
		_crew = null
	for w in _workers:
		if is_instance_valid(w.node):
			w.node.queue_free()
	_workers.clear()
	for r in rooms:
		if r.get("lab") != null:
			r.lab.clear_people()

static func _yaw_of(n: Node3D) -> float:
	var z := n.transform.basis.z
	return atan2(z.x, z.z)

# Use the civilian skeleton and its native hand and foot animation. Colours
# are linear shader values. Never recolour the shared lab or battle material.
const WORKWEAR := {
	"engineer": [Vector3(.76,.155,.025), Vector3(.058,.072,.092)],
	"aquanaut": [Vector3(.035,.12,.235), Vector3(.018,.039,.075)]
}

func _worker(role: String, i: int) -> TftdUnitNode:
	var variant := absi(hash([role,i]))
	var u := TftdUnitNode.make("SCIENTISTF" if i % 2 else "SCIENTIST")
	if not u: return null
	u.name = "%s_%02d" % [role.capitalize(),i+1]
	u.set_look((i / 2 + hash(role)) & 3)
	u.set_glasses((variant >> 6) % 5 == 0)
	for part in u.find_children("*","MeshInstance3D",true,false):
		var mi := part as MeshInstance3D
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if not WORKWEAR.has(role) or not mi.name in ["Body","BodyFar"] or not mi.mesh: continue
		var mat := mi.get_active_material(0) as ShaderMaterial
		if not mat: continue
		var key := "duty/%s/%s" % [role,mat.get_instance_id()]
		if not _mats.has(key):
			var uniform := mat.duplicate() as ShaderMaterial
			uniform.set_shader_parameter("col_cloth",WORKWEAR[role][0])
			uniform.set_shader_parameter("col_hard",WORKWEAR[role][1])
			uniform.set_shader_parameter("coat_tie",false)
			uniform.set_shader_parameter("col_shirt",Vector3(.035,.065,.085))
			_mats[key] = uniform
		mi.set_surface_override_material(0,_mats[key])
	return u

func _duty(w: Dictionary) -> void:
	var u: TftdUnitNode = w.node
	if not w.has("task"):
		var room := str(w.room.f.type)
		var task := 0
		if room == "Living Quarters":
			task = [0,7,4,0,4,7][w.index % 6]
		elif room.contains("Sonar") or room.contains("Lab"):
			task = 2
		elif room == "Workshop":
			task = 1 if w.index % 3 else 4
		else:
			task = [4,7,0][w.index % 3]
		w.task = task
		if task == 4:
			w.prop = {"unit":u, "carries":"clipboard" if w.role == "scientist" else "tablet"}
	u.set_yaw(w.face + PI)
	u.set_work_height(.94 * Lab.SCALE)
	var on_break: bool = w.spot >= w.room.places.size()
	u.set_busy(7 if on_break and w.task in [1,2] else w.task)
	if w.has("prop"): _crew.carry(w.prop)

## A way from one point of a room to another round what stands in it: the grid's shortest path, cut to the corners
## that matter (straight runs where the floor between is clear). Empty when there is none.
static func _route(o: Dictionary, from: Vector3, to: Vector3) -> PackedVector3Array:
	var a := _cell_of(o, from)
	var b := _cell_of(o, to)
	var astar: AStarGrid2D = o.astar
	var out := PackedVector3Array()
	if not astar.is_in_boundsv(a) or not astar.is_in_boundsv(b) or astar.is_point_solid(b):
		return out
	var was_solid := astar.is_point_solid(a)
	astar.set_point_solid(a, false) # a figure standing a little inside something may still step out
	var ids := astar.get_id_path(a, b)
	astar.set_point_solid(a, was_solid)
	if ids.size() < 2:
		return out
	var pts := []
	for c in ids:
		pts.append(Vector3((c.x + 0.5) * OCC - o.half, from.y, (c.y + 0.5) * OCC - o.half))
	pts[pts.size() - 1] = Vector3(to.x, from.y, to.z)
	var k := 0
	out.append(pts[0])
	while k < pts.size() - 1:
		var far := k + 1
		for j in range(pts.size() - 1, k + 1, -1):
			if _clear_line(o, pts[k], pts[j]):
				far = j
				break
		out.append(pts[far])
		k = far
	return out

static func _clear_line(o: Dictionary, a: Vector3, b: Vector3) -> bool:
	var steps := int(a.distance_to(b) / (OCC * 0.5)) + 1
	for i in steps + 1:
		if not _free(o, _cell_of(o, a.lerp(b, float(i) / steps))):
			return false
	return true

func _walk(delta: float) -> void:
	for w in _workers:
		if w.get("unit",false) or not is_instance_valid(w.node): continue
		var u: TftdUnitNode = w.node
		if w.mode == "walk":
			if u.is_walking(): continue
			w.mode = "idle"
			w.t = _rng.randf_range(3.0,9.0)
			_duty(w)
			continue
		w.t -= delta
		if w.t > 0.0: continue
		w.t = _rng.randf_range(3.0,7.0)
		var places: Array = w.room.stops
		if _workers.any(func(o): return o.mode == "walk"): continue
		var free := []
		for i in places.size():
			var ok := true
			for o in _workers:
				var at: Vector3 = o.node.position / Lab.SCALE
				if o.spot == i or Vector2(at.x-places[i].at.x,at.z-places[i].at.z).length() < .8:
					ok = false
					break
			if ok: free.append(i)
		if not free.is_empty() and _rng.randf() < .45:
			var i: int = free[_rng.randi() % free.size()]
			var grid := _occupancy(w.room)
			var astar: AStarGrid2D = grid.astar
			var occupied: Array[Vector2i] = []
			for o in _workers:
				if o.node == u: continue
				var cell := _cell_of(grid, o.node.position / Lab.SCALE)
				for y in range(-2,3):
					for x in range(-2,3):
						var q := cell + Vector2i(x,y)
						if astar.is_in_boundsv(q) and not astar.is_point_solid(q):
							occupied.append(q)
							astar.set_point_solid(q)
							grid.walk[q.y * grid.n + q.x] = 0
			var path := _route(grid,u.position / Lab.SCALE,places[i].at)
			for q in occupied:
				astar.set_point_solid(q,false)
				grid.walk[q.y * grid.n + q.x] = 1
			if not path.is_empty():
				w.spot = i
				w.face = places[i].face
				w.mode = "walk"
				u.set_busy(0)
				if w.has("prop"): _crew.carry(w.prop)
				for j in path.size(): path[j] = Lab.u(path[j])
				u.walk_path(path,w.pace * Lab.SCALE)
				continue
		# Glance away between tasks. Keep hands at a bench while working.
		if w.task in [0,7]:
			u.set_yaw(w.face + PI + _rng.randf_range(-.55,.55))
			u.set_busy(7 if _rng.randf() < .4 else 0)

# ---- every frame ----

func _process(delta: float) -> void:
	_time += delta
	var k := 1.0 - exp(-delta * 3.2)
	_cam.yaw = lerp_angle(_cam.yaw, _goal.yaw, k)
	_cam.pitch = lerpf(_cam.pitch, _goal.pitch, k)
	_cam.dist = lerpf(_cam.dist, _goal.dist, k)
	_cam.target = (_cam.target as Vector3).lerp(_goal.target, k)
	_cam.lift = lerpf(_cam.lift, _goal.lift, k)
	_cam.fov = lerpf(float(_cam.fov), float(_goal.fov), k)
	_place_camera()
	if _post_mat:
		var water := [_post_mat, _pool] if _pool else [_post_mat]
		for m in water:
			m.set_shader_parameter("clear", float(_cam.dist) * 0.95)
			m.set_shader_parameter("focus", _cam.target)
			m.set_shader_parameter("reach", maxf(30.0, float(_cam.dist) * 0.6))
	var fronts := _in_front()
	for r in rooms:
		var a := roof_goal(r, fronts)
		if r.roof_a != a: # exactly: a roof left a hair from its goal would never count as on or off
			_set_roof(r, move_toward(r.roof_a, a, delta * 1.6))
	_cut_walls()
	for r in frames: # the days left over a scaffold: not while flown in to it (the panel says them)
		var lab: Node3D = r.node.find_child("DaysLeft", true, false)
		if lab:
			var show := not is_same(r, selected)
			if lab.visible != show:
				lab.visible = show
				var lab2: Node3D = r.node.find_child("DaysWord", true, false)
				if lab2:
					lab2.visible = show
	for s in _spinners:
		(s.node as Node3D).rotate_object_local(Vector3.UP, s.speed * delta)
	for b in _blinkers + _fixed_blinkers:
		(b.node as Node3D).visible = fmod(_time * 0.8 + b.ph, TAU) < 0.6
	for b in _bobbers:
		(b.node as Node3D).position.y = b.y + sin(_time * 0.6 + b.ph) * b.a
		(b.node as Node3D).rotation.z = sin(_time * 0.45 + b.ph) * b.r
	for v in _vents:
		v.t -= delta
		if v.t <= 0.0:
			var p: GPUParticles3D = v.p
			p.emitting = not p.emitting
			v.t = _rng.randf_range(2.0, 5.0) if p.emitting else _rng.randf_range(4.0, 16.0)
	_walk(delta)
	if _snow_near and camera:
		_snow_near.global_position = camera.global_position + (-camera.global_basis.z) * 6.0
	if _snow_far:
		_snow_far.global_position = _cam.target + Vector3(0, 10, 0)

# ---- the water and the sea bed ----

## How much of a room's roof shows: none with the roofs open or when flown in to it; a little for the rooms between
## the camera and the room flown in to; else all of it.
func roof_goal(r: Dictionary, fronts := {}) -> float:
	if roofs_open:
		return 0.0
	if cover_selected:
		return 1.0
	if is_same(r, selected):
		return 0.0
	return 0.18 if fronts.has(r.node) else 1.0

## A room's roof shown to a = 0..1. Gone, it still casts its shadow while the room is flown in to with the roofs on
## (the room lit by its own lamps); with all the roofs open the light from above falls in. A room's own lights come
## on only while it is flown in to, or while its roof is off with the others on.
func _set_roof(r: Dictionary, a: float) -> void:
	r.roof_a = a
	for m in r.roof:
		var mi := m as MeshInstance3D
		mi.transparency = 1.0 - a
		mi.visible = a > 0.0 or not roofs_open
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if a > 0.0 \
			else GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	_look_in(r, is_same(r, selected) or (a < 0.98 and not roofs_open))
	# a craft's own model (some 150 000 triangles): drawn while its pen is seen into, the roofs open or its own off,
	# hidden under the pen's closed roof
	r.seen = a < 0.98 or is_same(r, selected)
	if r.get("craft_node") != null:
		(r.craft_node as Node3D).visible = r.seen
	_dim_lamps(r, a < 0.98)

## Opens (true) or closes the tops of all the modules.
## The player's Show/hide roofs (R, or the note at the view's corner), in every view: every roof off, or every
## roof on, the room flown in to included. Flying in to a room with the roofs on still opens that one, as before.
func toggle_roofs() -> void:
	if roofs_open:
		set_roofs_open(false)
		cover_selected = not selected.is_empty()
	elif not selected.is_empty() and not cover_selected:
		set_roofs_open(true)
	else:
		cover_selected = false
		set_roofs_open(true)

## Whether the roofs are shown, as the player sees it.
func roofs_shown() -> bool:
	return not roofs_open and (selected.is_empty() or cover_selected)

func set_roofs_open(on: bool) -> void:
	if on == roofs_open:
		return
	roofs_open = on
	for r in rooms:
		_set_roof(r, r.roof_a)

## The rooms whose roofs stand between the camera and the room flown in to (their node -> true): half faded.
func _in_front() -> Dictionary:
	var out := {}
	if selected.is_empty():
		return out
	var back := Vector2(sin(_cam.yaw), cos(_cam.yaw)) # from the room toward the camera, across the sea bed
	var reach_far: float = CELL * 1.6 / maxf(0.35, tan(_cam.pitch)) + CELL * 0.5
	for r in rooms:
		if is_same(r, selected):
			continue
		var rel := Vector2(r.center.x - selected.center.x, r.center.z - selected.center.z)
		var along := rel.dot(back)
		var side := absf(rel.cross(back))
		var reach_side: float = CELL * (selected.size + r.size) * 0.5 - 0.5
		if along > 0.5 and along < reach_far + CELL * (selected.size + r.size) * 0.5 and side < reach_side:
			out[r.node] = true
	return out

## The walls of the room flown in to that stand between the camera and its inside (Wall_<side> and Door_<side> of
## its model) fade out with its roof and are gone once it is nearly off, as in the lab preview, and come back as the
## roof does. Only models with Wall_<side> nodes (the laboratory's) have walls to cut: a kit_base room's Door_<side>
## is only its door leaves. Every other room keeps its walls, and a door a tunnel opened stays open.
func _cut_walls() -> void:
	if camera == null:
		return
	for r in rooms:
		if not r.has("walls"):
			continue
		var cut: Dictionary = r.cut
		if is_same(r, selected):
			cut = Lab.sides_to_cut(camera.global_position - r.center, CELL * r.size * 0.5 - 0.7)
		var a := clampf((float(r.roof_a) - 0.35) / 0.6, 0.0, 1.0)
		if not is_same(r, selected):
			cut = {}
			a = 1.0
		if cut == r.cut and is_equal_approx(a, float(r.wall_a)):
			continue
		for side in r.walls:
			var wa := a if cut.has(side) else 1.0
			for w in r.walls[side]:
				(w as Node3D).visible = wa > 0.0 and not (w as Node).has_meta("tunnel_open")
			for mi in r.wall_meshes[side]:
				(mi as GeometryInstance3D).transparency = 1.0 - wa
		r.cut = cut
		r.wall_a = a

## Whether a room model has walls of its own to cut away (Wall_<side>, as the laboratory's kit.py model has).
static func _has_walls(m: Node) -> bool:
	for side in Lab.WALLS:
		if m.get_node_or_null("Wall_" + side) != null:
			return true
	return false

## A room looked into (its roof faded) or not: its lights on, the lamps high on its walls dimmed so that they do not
## blaze in the eye looking down past them.
func _look_in(r: Dictionary, on: bool) -> void:
	if r.get("inside", false) == on:
		return
	r.inside = on
	for l in r.get("lights", []):
		(l as Light3D).visible = on

## The lamps high on a room's walls dimmed while it is open from above, so that they do not blaze in the eye.
func _dim_lamps(r: Dictionary, on: bool) -> void:
	if r.get("dimmed", false) == on:
		return
	r.dimmed = on
	for e in r.get("lamps", []):
		var mi: MeshInstance3D = e[0]
		var mat: BaseMaterial3D = e[2]
		if on:
			var key := "dim/%d" % mat.get_instance_id()
			if not _mats.has(key):
				var dm := mat.duplicate() as BaseMaterial3D
				dm.emission_energy_multiplier = mat.emission_energy_multiplier * 0.12
				_mats[key] = dm
			mi.set_surface_override_material(e[1], _mats[key])
		else:
			mi.set_surface_override_material(e[1], null)

func _ensure_world() -> void:
	if _world:
		return
	_world = true
	_rng.seed = 2040
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.004, 0.03, 0.05)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.16, 0.34, 0.38)
	env.ambient_light_energy = 0.45
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.0
	env.ssao_enabled = true
	env.ssao_radius = 1.2
	env.ssao_intensity = 1.6
	env.glow_enabled = true
	env.glow_intensity = 0.7
	env.glow_bloom = 0.04
	env.glow_hdr_threshold = 1.1
	if VOLUMETRIC:
		env.volumetric_fog_enabled = true
		env.volumetric_fog_density = 0.006
		env.volumetric_fog_albedo = Color(0.45, 0.8, 0.85)
		env.volumetric_fog_length = 90.0
		env.volumetric_fog_detail_spread = 2.0
		env.volumetric_fog_ambient_inject = 0.0
		env.volumetric_fog_sky_affect = 0.0
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.name = "Surface"
	sun.light_color = Color(0.62, 0.92, 1.0)
	sun.light_energy = 0.85
	sun.shadow_enabled = true
	sun.shadow_blur = 2.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 200.0
	sun.light_volumetric_fog_energy = 0.35
	sun.basis = Basis.looking_at(SUN_DIR, Vector3(0, 0, -1))
	add_child(sun)
	camera = Camera3D.new()
	camera.fov = 42.0
	camera.near = 0.1
	camera.far = 420.0
	camera.current = true
	add_child(camera)
	_content = Node3D.new()
	_content.name = "Base"
	add_child(_content)
	_sea_floor()
	_scenery()
	_shafts()
	_snow()
	_floodlights()
	var post := MeshInstance3D.new() # the water over everything opaque
	post.name = "Water"
	var q := QuadMesh.new()
	q.size = Vector2(2, 2)
	post.mesh = q
	var pm := ShaderMaterial.new()
	pm.shader = _shader("water_post")
	pm.render_priority = -100
	_post_mat = pm
	pm.set_shader_parameter("sun_dir", SUN_DIR)
	post.material_override = pm
	post.extra_cull_margin = 16384.0
	post.custom_aabb = AABB(Vector3(-1e5, -1e5, -1e5), Vector3(2e5, 2e5, 2e5))
	post.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(post)
	_sel_frame = _marker_quad()
	_hov_frame = _marker_quad()
	add_child(_sel_frame)
	add_child(_hov_frame)
	_ghost = Node3D.new()
	_ghost.name = "Ghost"
	_ghost.visible = false
	add_child(_ghost)
	var floor_q := _marker_quad()
	floor_q.position = Vector3(0, 0.05, 0)
	(floor_q.material_override as ShaderMaterial).set_shader_parameter("fill", 0.35)
	floor_q.visible = true
	_ghost.add_child(floor_q)
	_ghost_parts.append(floor_q)
	_ghost_mat = ShaderMaterial.new()
	_ghost_mat.shader = _shader("ghost")
	_ghost_mat.render_priority = 2
	overview(true)

func _marker_quad() -> MeshInstance3D:
	var m := MeshInstance3D.new()
	var p := PlaneMesh.new()
	p.size = Vector2(1, 1)
	m.mesh = p
	var mat := ShaderMaterial.new()
	mat.shader = _shader("marker")
	mat.render_priority = 1
	m.material_override = mat
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.visible = false
	return m

static func _shader(name: String) -> Shader:
	if not _shaders.has(name):
		_shaders[name] = load(SH + name + ".gdshader")
	return _shaders[name]

static var _overlay: ShaderMaterial = null
static var _overlay_lit: ShaderMaterial = null
static func _highlight_overlay() -> ShaderMaterial:
	if _overlay_lit == null:
		_overlay_lit = ShaderMaterial.new()
		_overlay_lit.shader = _shader("caustic_overlay")
		_overlay_lit.set_shader_parameter("highlight", 1.0)
	return _overlay_lit

static func _caustic_overlay() -> ShaderMaterial:
	if _overlay == null:
		_overlay = ShaderMaterial.new()
		_overlay.shader = _shader("caustic_overlay")
		_overlay.render_priority = 0
	return _overlay

func _sea_floor() -> void:
	var m := MeshInstance3D.new()
	m.name = "SeaFloor"
	var p := PlaneMesh.new()
	p.size = Vector2(700, 700)
	p.subdivide_width = 220
	p.subdivide_depth = 220
	m.mesh = p
	m.position = Vector3(30, 0, 30)
	_floor_mat = ShaderMaterial.new()
	_floor_mat.shader = _shader("seafloor")
	m.material_override = _floor_mat
	m.extra_cull_margin = 40.0
	add_child(m)

## Rocks, kelp and sea grass round the base (never on its cells, which are kept free to build on).
func _scenery() -> void:
	var rocks := Node3D.new()
	rocks.name = "Rocks"
	add_child(rocks)
	var rmat := ShaderMaterial.new()
	rmat.shader = _shader("rock")
	for i in 70:
		var p := _outside(8.0, 150.0)
		var s := _rng.randf_range(0.4, 2.6) * (2.2 if _rng.randf() < 0.12 else 1.0)
		var r := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 1.0
		sm.height = 2.0
		sm.radial_segments = 14
		sm.rings = 8
		r.mesh = sm
		var mat: ShaderMaterial = rmat.duplicate()
		mat.set_shader_parameter("seed", _rng.randf() * 100.0)
		r.material_override = mat
		r.position = Vector3(p.x, -0.25 * s, p.y)
		r.scale = Vector3(s * _rng.randf_range(0.8, 1.5), s * _rng.randf_range(0.5, 0.9), s * _rng.randf_range(0.8, 1.4))
		r.rotation.y = _rng.randf() * TAU
		rocks.add_child(r)
		# a few small ones about a big one
		if s > 1.5:
			for k in 3:
				var c: MeshInstance3D = r.duplicate()
				c.position = r.position + Vector3(_rng.randf_range(-1, 1), 0, _rng.randf_range(-1, 1)).normalized() * s * 1.4
				c.scale = r.scale * _rng.randf_range(0.2, 0.4)
				rocks.add_child(c)
	# kelp: tall ribbons in clumps, some near the base's edge
	var kelp_mat := ShaderMaterial.new()
	kelp_mat.shader = _shader("kelp")
	kelp_mat.set_shader_parameter("height", 11.0)
	var blade := _ribbon(11.0, 0.32, 14)
	for i in 16:
		var c := _outside(6.0, 90.0)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = blade
		var n := _rng.randi_range(5, 11)
		mm.instance_count = n
		for k in n:
			var b := Basis(Vector3.UP, _rng.randf() * TAU).scaled(Vector3.ONE * _rng.randf_range(0.5, 1.15))
			mm.set_instance_transform(k, Transform3D(b, Vector3(_rng.randf_range(-1.6, 1.6), 0, _rng.randf_range(-1.6, 1.6))))
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = kelp_mat
		mi.position = Vector3(c.x, -0.1, c.y)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
	# sea grass: patches of short blades
	var grass_mat := ShaderMaterial.new()
	grass_mat.shader = _shader("kelp")
	grass_mat.set_shader_parameter("height", 0.9)
	grass_mat.set_shader_parameter("sway", 0.9)
	grass_mat.set_shader_parameter("colour", Color(0.20, 0.30, 0.14))
	grass_mat.set_shader_parameter("tip", Color(0.42, 0.50, 0.22))
	var gblade := _ribbon(0.9, 0.05, 3)
	for i in 22:
		var c := _outside(4.0, 70.0)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = gblade
		var n := _rng.randi_range(60, 140)
		mm.instance_count = n
		var rad := _rng.randf_range(1.5, 4.0)
		for k in n:
			var a := _rng.randf() * TAU
			var d := sqrt(_rng.randf()) * rad
			var b := Basis(Vector3.UP, _rng.randf() * TAU).scaled(Vector3.ONE * _rng.randf_range(0.5, 1.3))
			mm.set_instance_transform(k, Transform3D(b, Vector3(cos(a) * d, 0, sin(a) * d)))
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = grass_mat
		mi.position = Vector3(c.x, -0.05, c.y)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)

## A point on the sea bed at least `gap` m outside the base's 60 x 60 m and at most `most` m from its middle.
func _outside(gap: float, most: float) -> Vector2:
	for i in 100:
		var p := Vector2(30, 30) + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(30.0, most)
		if p.x < -gap or p.y < -gap or p.x > 60.0 + gap or p.y > 60.0 + gap:
			return p
	return Vector2(-40, -40)

## A blade of kelp or grass: a strip that narrows to its tip, twisted a little.
static func _ribbon(h: float, w: float, segs: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var pts := []
	for i in segs + 1:
		var t := float(i) / segs
		var ww := w * (1.0 - t * 0.85) * (0.6 + 0.4 * sin(t * PI + 0.3))
		var tw := t * 1.2
		var side := Vector3(cos(tw), 0, sin(tw)) * ww * 0.5
		var c := Vector3(sin(t * 3.0) * 0.08 * h / 10.0, t * h, 0)
		pts.append([c - side, c + side, t])
	for i in segs:
		var a: Array = pts[i]
		var b: Array = pts[i + 1]
		for v in [[a[0], 0.0, a[2]], [b[0], 0.0, b[2]], [b[1], 1.0, b[2]], [a[0], 0.0, a[2]], [b[1], 1.0, b[2]], [a[1], 1.0, a[2]]]:
			st.set_uv(Vector2(v[1], 1.0 - v[2]))
			st.set_normal(Vector3(0, 0, 1))
			st.add_vertex(v[0])
	return st.commit()

## Shafts of light from the surface, slanting with the light, here and there round the base.
func _shafts() -> void:
	var up := -SUN_DIR.normalized()
	var mat := ShaderMaterial.new()
	mat.shader = _shader("shaft")
	mat.render_priority = 5
	for i in 14:
		var p := Vector2(30, 30) + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(0.0, 110.0)
		var m := MeshInstance3D.new()
		var q := QuadMesh.new()
		var h := 150.0
		q.size = Vector2(_rng.randf_range(5.0, 16.0), h)
		q.center_offset = Vector3(0, h * 0.5, 0)
		m.mesh = q
		var mm: ShaderMaterial = mat.duplicate()
		mm.set_shader_parameter("seed", _rng.randf() * 10.0)
		mm.set_shader_parameter("strength", _rng.randf_range(0.18, 0.4))
		m.material_override = mm
		var x := up.cross(Vector3.FORWARD).normalized()
		m.basis = Basis(x, up, x.cross(up))
		m.position = Vector3(p.x, -2.0, p.y) - up * 0.0
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.extra_cull_margin = 20.0
		add_child(m)

## Marine snow: flecks drifting slowly down everywhere; a finer near cloud round the camera.
func _snow() -> void:
	var make := func(extent: Vector3, amount: int, smin: float, smax: float, strength: float) -> GPUParticles3D:
		var p := GPUParticles3D.new()
		var pm := ParticleProcessMaterial.new()
		pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
		pm.emission_box_extents = extent
		pm.direction = Vector3(0.3, -1, 0.1)
		pm.spread = 40.0
		pm.initial_velocity_min = 0.02
		pm.initial_velocity_max = 0.12
		pm.gravity = Vector3(0.02, -0.05, 0.01)
		pm.scale_min = smin
		pm.scale_max = smax
		pm.turbulence_enabled = true
		pm.turbulence_noise_strength = 0.6
		pm.turbulence_noise_scale = 6.0
		pm.turbulence_influence_min = 0.02
		pm.turbulence_influence_max = 0.06
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 0))
		g.set_color(1, Color(1, 1, 1, 0))
		g.add_point(0.2, Color(1, 1, 1, 1))
		g.add_point(0.8, Color(1, 1, 1, 1))
		var gt := GradientTexture1D.new()
		gt.gradient = g
		pm.color_ramp = gt
		p.process_material = pm
		p.amount = amount
		p.lifetime = 30.0
		p.preprocess = 30.0
		p.local_coords = false
		p.visibility_aabb = AABB(-extent * 1.5, extent * 3.0)
		var q := QuadMesh.new()
		q.size = Vector2(1, 1)
		var sm := ShaderMaterial.new()
		sm.shader = _shader("particle")
		sm.render_priority = 6
		sm.set_shader_parameter("strength", strength)
		q.material = sm
		p.draw_pass_1 = q
		p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(p)
		return p
	_snow_far = make.call(Vector3(55, 18, 55), 5000, 0.05, 0.16, 0.5)
	_snow_near = make.call(Vector3(14, 9, 14), 2500, 0.02, 0.06, 0.6)

## A vent's bubbles: a stream rising and wobbling, let out now and then.
func _vent(at: Node3D) -> Dictionary:
	var p := GPUParticles3D.new()
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.emission_sphere_radius = 0.12
	pm.direction = Vector3.UP
	pm.spread = 12.0
	pm.initial_velocity_min = 0.4
	pm.initial_velocity_max = 0.8
	pm.gravity = Vector3(0, 1.4, 0)
	pm.damping_min = 0.6
	pm.damping_max = 1.2
	pm.scale_min = 0.03
	pm.scale_max = 0.11
	pm.turbulence_enabled = true
	pm.turbulence_noise_strength = 1.5
	pm.turbulence_noise_scale = 1.5
	pm.turbulence_influence_min = 0.1
	pm.turbulence_influence_max = 0.25
	p.process_material = pm
	p.amount = 40
	p.lifetime = 7.0
	p.local_coords = false
	p.emitting = false
	p.visibility_aabb = AABB(Vector3(-4, -1, -4), Vector3(8, 40, 8))
	var q := QuadMesh.new()
	q.size = Vector2(1, 1)
	var sm := ShaderMaterial.new()
	sm.shader = _shader("particle")
	sm.render_priority = 7
	sm.set_shader_parameter("bubble", true)
	sm.set_shader_parameter("tint", Color(0.75, 0.95, 1.0))
	sm.set_shader_parameter("strength", 1.1)
	q.material = sm
	p.draw_pass_1 = q
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	at.add_child(p)
	return {"p": p, "t": _rng.randf_range(0.5, 12.0)}

## Lamp masts at the base's corners, their beams on the rooms.
func _floodlights() -> void:
	for c in [Vector2(-6, -6), Vector2(66, -6), Vector2(66, 66), Vector2(-6, 66)]:
		var mast := Node3D.new()
		mast.position = Vector3(c.x, 0, c.y)
		mast.rotation.y = atan2(30.0 - c.x, 30.0 - c.y) # its lamp (+Z) toward the base
		add_child(mast)
		_cyl(mast, 0.18, 0.25, 9.0, Vector3.ZERO, "hull_dark", 8)
		_box(mast, Vector3(1.4, 0.5, 0.8), Vector3(0, 9.0, 0), "hull")
		_box(mast, Vector3(1.2, 0.35, 0.1), Vector3(0, 9.0, 0.42), "lamp_lens")
		_box(mast, Vector3(1.5, 0.08, 0.5), Vector3(0, 9.3, 0.55), "hull_dark") # its hood
		_fixed_blinkers.append({"node": _ball(mast, 0.08, Vector3(0, 9.6, 0), "red_dim"), "ph": c.x * 0.1})
		var l := SpotLight3D.new()
		l.light_color = Color(1.0, 0.9, 0.76)
		l.light_energy = 4.5
		l.spot_range = 70.0
		l.spot_angle = 30.0
		l.spot_attenuation = 1.1
		l.light_volumetric_fog_energy = 0.35
		l.position = Vector3(0, 9.0, 0.5)
		var d := Vector2(30, 30).distance_to(c)
		l.rotation.x = -atan2(9.0, d * 0.75) # tilted down at the base's near half
		l.rotation.y = PI # a light shines along its -Z; the mast's lamp faces +Z
		mast.add_child(l)

# ---- our stand-ins, until the rooms' models are made ----

const PAINT := {
	"hull": [Color(0.30, 0.58, 0.60), 0.25, 0.45, 0.0],
	"hull_dark": [Color(0.10, 0.20, 0.22), 0.3, 0.5, 0.0],
	"cream": [Color(0.80, 0.76, 0.62), 0.05, 0.65, 0.0],
	"deck": [Color(0.36, 0.40, 0.40), 0.35, 0.7, 0.0],
	"concrete": [Color(0.34, 0.35, 0.34), 0.0, 0.95, 0.0],
	"hazard": [Color(0.95, 0.70, 0.08), 0.15, 0.5, 0.0],
	"black": [Color(0.04, 0.045, 0.05), 0.3, 0.6, 0.0],
	"steel": [Color(0.58, 0.61, 0.62), 0.85, 0.32, 0.0],
	"warm": [Color(1.0, 0.76, 0.46), 0.0, 0.5, 4.0],
	"lamp": [Color(1.0, 0.82, 0.6), 0.0, 0.5, 1.6],
	"lamp_lens": [Color(1.0, 0.86, 0.66), 0.0, 0.3, 0.55],
	"red_dim": [Color(1.0, 0.18, 0.08), 0.0, 0.4, 1.4],
	"screen": [Color(0.30, 0.92, 1.0), 0.0, 0.3, 3.0],
	"screen_g": [Color(0.35, 1.0, 0.45), 0.0, 0.3, 3.0],
	"red": [Color(1.0, 0.18, 0.08), 0.0, 0.4, 6.0],
	"amber": [Color(1.0, 0.55, 0.08), 0.0, 0.4, 5.0],
	"purple": [Color(0.65, 0.3, 1.0), 0.0, 0.3, 4.0],
	"blue_glow": [Color(0.3, 0.65, 1.0), 0.0, 0.3, 4.0],
	"tank": [Color(0.25, 0.95, 0.65), 0.0, 0.2, 1.6],
	"glass": [Color(0.55, 0.85, 0.9, 0.28), 0.0, 0.05, 0.0],
	"glass_lit": [Color(0.55, 0.8, 0.75), 0.2, 0.08, 0.9],
	"mattress": [Color(0.80, 0.76, 0.68), 0.0, 0.9, 0.0],
	"blanket": [Color(0.18, 0.32, 0.52), 0.0, 0.9, 0.0],
	"crate": [Color(0.40, 0.45, 0.30), 0.1, 0.8, 0.0],
	"crate2": [Color(0.58, 0.40, 0.18), 0.1, 0.8, 0.0],
	"orange": [Color(0.88, 0.40, 0.10), 0.25, 0.55, 0.0],
	"sub": [Color(0.66, 0.68, 0.62), 0.25, 0.4, 0.0],
	"suit_sci": [Color(0.86, 0.88, 0.86), 0.0, 0.7, 0.0],
	"suit_eng": [Color(0.90, 0.48, 0.12), 0.0, 0.7, 0.0],
	"suit_aqua": [Color(0.16, 0.36, 0.55), 0.1, 0.6, 0.0],
	"skin": [Color(0.78, 0.60, 0.48), 0.0, 0.6, 0.0],
	"hair": [Color(0.15, 0.11, 0.08), 0.0, 0.8, 0.0],
}

static func _m(key: String) -> StandardMaterial3D:
	if not _mats.has(key):
		var p: Array = PAINT.get(key, PAINT.hull)
		var m := StandardMaterial3D.new()
		var c: Color = p[0]
		m.albedo_color = c
		m.metallic = p[1]
		m.roughness = p[2]
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		if float(p[3]) > 0.0:
			m.emission_enabled = true
			m.emission = c
			m.emission_energy_multiplier = p[3]
		if c.a < 1.0:
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			m.metallic_specular = 0.9
		_mats[key] = m
	return _mats[key]

static func _mesh(key: String, make: Callable) -> Mesh:
	if not _meshes.has(key):
		_meshes[key] = make.call()
	return _meshes[key]

static func _put(p: Node3D, mesh: Mesh, pos: Vector3, mat: String, rot_y := 0.0) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = _m(mat)
	mi.position = pos
	mi.rotation.y = rot_y
	p.add_child(mi)
	return mi

static func _box(p: Node3D, size: Vector3, pos: Vector3, mat: String, rot_y := 0.0) -> MeshInstance3D:
	var mesh := _mesh("box%s" % size, func():
		var b := BoxMesh.new()
		b.size = size
		return b)
	return _put(p, mesh, pos, mat, rot_y)

## A cylinder (or cone) standing on pos; sides 8 make an octagon, flat sides toward the four winds.
static func _cyl(p: Node3D, r_top: float, r_bot: float, h: float, pos: Vector3, mat: String, sides := 16,
		caps := true) -> MeshInstance3D:
	var mesh := _mesh("cyl%f/%f/%f/%d/%s" % [r_top, r_bot, h, sides, caps], func():
		var c := CylinderMesh.new()
		c.top_radius = r_top
		c.bottom_radius = r_bot
		c.height = h
		c.radial_segments = sides
		c.rings = 1
		c.cap_top = caps
		c.cap_bottom = caps
		return c)
	var mi := _put(p, mesh, pos + Vector3(0, h * 0.5, 0), mat, PI / 8.0 if sides == 8 else 0.0)
	return mi

static func _ball(p: Node3D, r: float, pos: Vector3, mat: String, squash := 1.0, hemi := false, sides := 16) -> MeshInstance3D:
	var mesh := _mesh("ball%f/%s/%d" % [r, hemi, sides], func():
		var s := SphereMesh.new()
		s.radius = r
		s.height = r if hemi else r * 2.0
		s.is_hemisphere = hemi
		s.radial_segments = sides
		s.rings = maxi(4, sides / 2)
		return s)
	var mi := _put(p, mesh, pos, mat, PI / 8.0 if sides == 8 else 0.0)
	mi.scale.y = squash
	return mi

static func _capsule(p: Node3D, r: float, h: float, pos: Vector3, mat: String) -> MeshInstance3D:
	var mesh := _mesh("cap%f/%f" % [r, h], func():
		var c := CapsuleMesh.new()
		c.radius = r
		c.height = h
		c.radial_segments = 10
		c.rings = 3
		return c)
	return _put(p, mesh, pos, mat)

static func _torus(p: Node3D, r_in: float, r_out: float, pos: Vector3, mat: String) -> MeshInstance3D:
	var mesh := _mesh("tor%f/%f" % [r_in, r_out], func():
		var t := TorusMesh.new()
		t.inner_radius = r_in
		t.outer_radius = r_out
		t.rings = 24
		t.ring_segments = 8
		return t)
	return _put(p, mesh, pos, mat)

static func _spot(p: Node3D, i: int, pos: Vector3, face_to: Vector3) -> void:
	var s := Node3D.new()
	s.name = "Spot_%d" % i
	s.position = pos
	var d := face_to - pos
	s.rotation.y = atan2(d.x, d.z)
	p.add_child(s)

static func _marker(p: Node3D, name: String, pos: Vector3) -> Node3D:
	var n := Node3D.new()
	n.name = name
	n.position = pos
	p.add_child(n)
	return n

## A one-cell pressure module: an octagonal hull on a plinth, cream inside, a door frame on every side, portholes;
## its upper hull and dome (Shell_Roof) with a hatch, a beacon and a vent, banded in the facility's colour.
func _module(root: Node3D, accent: String) -> Node3D:
	_cyl(root, 4.45, 4.45, 0.25, Vector3.ZERO, "concrete", 8)
	_cyl(root, 4.12, 4.12, 0.12, Vector3(0, 0.25, 0), "deck", 8)
	_cyl(root, 4.22, 4.22, CUT - 0.25, Vector3(0, 0.25, 0), "hull", 8, false)
	_cyl(root, 4.05, 4.05, 2.1, Vector3(0, 0.37, 0), "cream", 8, false)
	_cyl(root, 4.34, 4.34, 0.16, Vector3(0, CUT - 0.16, 0), "hull_dark", 8, false)
	_cyl(root, 4.3, 4.3, 0.2, Vector3(0, 0.25, 0), "hull_dark", 8, false)
	for i in 4: # portholes on the slanted faces
		var a := PI / 4.0 + i * PI / 2.0
		var at := Vector3(sin(a), 0, cos(a)) * 4.2
		_box(root, Vector3(0.9, 0.35, 0.08), at + Vector3(0, 1.75, 0), "warm", a)
	for i in 4: # a door frame on every side, at the middle, for the tunnels
		var a := i * PI / 2.0
		var dir := Vector3(sin(a), 0, cos(a))
		_box(root, Vector3(1.8, 2.35, 0.5), dir * 4.12 + Vector3(0, 1.18, 0), "hull_dark", a)
		_box(root, Vector3(1.15, 1.95, 0.56), dir * 4.12 + Vector3(0, 1.1, 0), "steel", a)
		_box(root, Vector3(1.8, 0.16, 0.56), dir * 4.12 + Vector3(0, 2.3, 0), "hazard", a)
	var roof := Node3D.new()
	roof.name = "Shell_Roof"
	root.add_child(roof)
	_cyl(roof, 4.22, 4.22, 0.75, Vector3(0, CUT, 0), "hull", 8, false)
	_cyl(roof, 4.25, 4.25, 0.18, Vector3(0, CUT + 0.4, 0), accent, 8, false)
	_ball(roof, 4.22, Vector3(0, CUT + 0.75, 0), "hull", 0.42, true, 8)
	_cyl(roof, 4.0, 4.0, 0.06, Vector3(0, CUT + 0.72, 0), "hull_dark", 8) # the ceiling, seen through the dome's rim
	_cyl(roof, 0.75, 0.8, 0.3, Vector3(0, CUT + 2.45, 0), "hull_dark", 12) # hatch
	_cyl(roof, 0.55, 0.55, 0.08, Vector3(0, CUT + 2.75, 0), "hazard", 12)
	_cyl(roof, 0.05, 0.05, 1.4, Vector3(-1.3, CUT + 2.0, 0.9), "steel", 6)
	var bl := _ball(roof, 0.1, Vector3(-1.3, CUT + 3.45, 0.9), "red", 1.0, false, 8)
	bl.name = "Blink_beacon"
	_box(roof, Vector3(0.6, 0.35, 0.6), Vector3(1.8, CUT + 1.65, -1.4), "hull_dark")
	_marker(roof, "Vent_0", Vector3(1.8, CUT + 1.85, -1.4))
	_marker(root, "Light_0", Vector3(-1.2, 2.5, 0.0))
	_marker(root, "Light_1", Vector3(1.4, 2.5, 0.6))
	return roof

func _standin(type: String, s: int) -> Node3D:
	var root := Node3D.new()
	root.name = "StandIn"
	if s == 2:
		_pen(root)
		return root
	match type:
		"Living Quarters":
			_module(root, "blanket")
			for i in 6: # bunks along the walls
				var a := PI / 6.0 + i * TAU / 6.0
				var at := Vector3(sin(a), 0, cos(a)) * 3.05
				_box(root, Vector3(2.0, 0.12, 0.95), at + Vector3(0, 0.75, 0), "steel", a + PI / 2.0)
				_box(root, Vector3(1.9, 0.14, 0.85), at + Vector3(0, 0.88, 0), "mattress", a + PI / 2.0)
				_box(root, Vector3(1.2, 0.06, 0.88), at + Vector3(0, 0.97, 0) + Vector3(sin(a + PI / 2), 0, cos(a + PI / 2)) * 0.3, "blanket", a + PI / 2.0)
				_box(root, Vector3(2.0, 0.12, 0.95), at + Vector3(0, 1.85, 0), "steel", a + PI / 2.0)
				_box(root, Vector3(1.9, 0.14, 0.85), at + Vector3(0, 1.98, 0), "mattress", a + PI / 2.0)
			_cyl(root, 0.9, 0.9, 0.08, Vector3(0, 0.95, 0), "cream", 16) # the mess table
			_cyl(root, 0.12, 0.2, 0.7, Vector3(0, 0.25, 0), "steel", 8)
			for i in 4:
				var a := i * TAU / 4.0 + PI / 4.0
				_cyl(root, 0.25, 0.25, 0.45, Vector3(sin(a), 0, cos(a)) * 1.35 + Vector3(0, 0.37, 0), "blanket", 10)
				_spot(root, i, Vector3(sin(a), 0, cos(a)) * 1.5 + Vector3(0, 0.37, 0), Vector3(0, 0.37, 0))
			_spot(root, 4, Vector3(2.0, 0.37, -0.4), Vector3(3.2, 0.37, -1.0))
			_spot(root, 5, Vector3(-2.0, 0.37, 0.6), Vector3(-3.2, 0.37, 1.0))
		"Laboratory":
			_module(root, "screen")
			_cyl(root, 1.3, 1.3, 0.9, Vector3(0, 0.37, 0), "cream", 16) # the round bench
			_cyl(root, 1.35, 1.35, 0.06, Vector3(0, 1.27, 0), "steel", 16)
			_cyl(root, 0.35, 0.35, 0.7, Vector3(0, 1.33, 0), "tank", 12) # a specimen under glass
			_cyl(root, 0.4, 0.4, 0.75, Vector3(0, 1.33, 0), "glass", 12)
			for i in 6: # consoles round the walls, each with its screen
				var a := i * TAU / 6.0 + PI / 6.0
				var dir := Vector3(sin(a), 0, cos(a))
				_box(root, Vector3(1.4, 0.95, 0.6), dir * 3.4 + Vector3(0, 0.85, 0), "hull_dark", a)
				_box(root, Vector3(1.1, 0.6, 0.05), dir * 3.68 + Vector3(0, 1.75, 0), "screen" if i % 2 == 0 else "screen_g", a)
				_spot(root, i, dir * 2.55 + Vector3(0, 0.37, 0), dir * 3.4 + Vector3(0, 0.37, 0))
			for i in 2: # tall tanks with something green in them
				var at := Vector3(-2.1 + i * 4.2, 0.37, -2.2 + i * 0.6)
				_cyl(root, 0.42, 0.42, 1.9, at, "tank", 12)
				_cyl(root, 0.48, 0.48, 2.0, at, "glass", 12)
				_cyl(root, 0.5, 0.5, 0.15, at + Vector3(0, 1.95, 0), "steel", 12)
		"Workshop":
			_module(root, "orange")
			_box(root, Vector3(2.6, 0.9, 1.0), Vector3(0, 0.82, 0.6), "steel") # bench
			_box(root, Vector3(1.4, 1.6, 1.2), Vector3(-2.2, 1.17, -1.2), "orange") # a press
			_box(root, Vector3(1.45, 0.2, 1.25), Vector3(-2.2, 2.0, -1.2), "hazard")
			_box(root, Vector3(1.2, 1.1, 2.0), Vector3(2.4, 0.92, -0.9), "hull_dark") # a lathe
			_cyl(root, 0.25, 0.25, 1.5, Vector3(2.4, 1.5, -0.9), "steel", 10).rotation.x = PI / 2.0
			var arm := _marker(root, "Spin_arm", Vector3(0.2, 0.37, -1.8)) # a robot arm, turning
			_cyl(arm, 0.3, 0.4, 0.6, Vector3.ZERO, "orange", 12)
			_box(arm, Vector3(0.2, 1.4, 0.2), Vector3(0, 1.2, 0), "orange")
			_box(arm, Vector3(1.2, 0.18, 0.18), Vector3(0.5, 1.9, 0), "orange")
			for i in 3:
				_box(root, Vector3(0.8, 0.8, 0.8), Vector3(-2.6 + i * 0.25, 0.77 + i * 0.8 * float(i < 2), 2.0 - i * 0.9 * float(i == 2)), "crate2")
			_spot(root, 0, Vector3(-0.6, 0.37, 1.5), Vector3(-0.6, 0.37, 0.6))
			_spot(root, 1, Vector3(0.7, 0.37, 1.5), Vector3(0.7, 0.37, 0.6))
			_spot(root, 2, Vector3(-1.0, 0.37, -0.6), Vector3(-2.2, 0.37, -1.2))
			_spot(root, 3, Vector3(1.4, 0.37, -0.3), Vector3(2.4, 0.37, -0.9))
			_spot(root, 4, Vector3(0.2, 0.37, -0.6), Vector3(0.2, 0.37, -1.8))
			_spot(root, 5, Vector3(1.0, 0.37, 2.4), Vector3(0, 0.37, 0.6))
		"General Stores":
			_module(root, "crate")
			for i in 3: # racks of crates
				var z := -2.0 + i * 1.6
				_box(root, Vector3(4.2, 0.08, 0.9), Vector3(0, 1.2, z), "steel")
				_box(root, Vector3(4.2, 0.08, 0.9), Vector3(0, 2.15, z), "steel")
				for k in 4:
					var x := -1.6 + k * 1.05
					_box(root, Vector3(0.08, 2.3, 0.08), Vector3(x - 0.45 * float(k == 0) + 0.45 * float(k == 3), 1.5, z - 0.42), "hull_dark")
					_box(root, Vector3(0.8, 0.7, 0.75), Vector3(x, 0.72, z), "crate" if (i + k) % 2 == 0 else "crate2")
					if (i * 3 + k) % 3 != 0:
						_box(root, Vector3(0.75, 0.6, 0.7), Vector3(x, 1.55, z), "crate2" if k % 2 == 0 else "crate")
			_spot(root, 0, Vector3(0.6, 0.37, -1.2), Vector3(0.6, 0.37, -2.0))
			_spot(root, 1, Vector3(-1.0, 0.37, 0.4), Vector3(-1.0, 0.37, -0.4))
			_spot(root, 2, Vector3(1.6, 0.37, 2.4), Vector3(1.6, 0.37, 1.2))
		"Air Lock":
			_module(root, "hazard")
			_cyl(root, 1.5, 1.5, 0.06, Vector3(0, 0.37, 0), "hazard", 16)
			_cyl(root, 1.1, 1.1, 2.4, Vector3(0, 0.4, 0), "steel", 16, false) # the lock's chamber
			_cyl(root, 1.0, 1.0, 2.3, Vector3(0, 0.4, 0), "glass", 16)
			_torus(root, 1.0, 1.25, Vector3(0, 1.4, 0), "hull_dark")
			_box(root, Vector3(1.4, 1.0, 0.6), Vector3(2.6, 0.87, 1.5), "hull_dark", -PI / 4.0)
			_box(root, Vector3(1.0, 0.5, 0.05), Vector3(2.85, 1.65, 1.75), "screen", -PI / 4.0)
			_box(root, Vector3(0.6, 2.0, 0.5), Vector3(-2.9, 1.37, 1.2), "suit_aqua") # suits on the wall
			_box(root, Vector3(0.6, 2.0, 0.5), Vector3(-2.9, 1.37, 0.4), "suit_aqua")
			_spot(root, 0, Vector3(2.0, 0.37, 0.9), Vector3(2.6, 0.37, 1.5))
			_spot(root, 1, Vector3(-1.9, 0.37, 0.4), Vector3(-1.0, 0.37, -0.4))
			var roof: Node3D = root.get_node("Shell_Roof")
			_cyl(roof, 1.1, 1.1, 1.2, Vector3(0, CUT + 1.5, 0), "hull", 16) # the lock's trunk up through the dome
			_cyl(roof, 1.3, 1.3, 0.2, Vector3(0, CUT + 2.7, 0), "hazard", 16)
		"Standard Sonar", "Wide Array Sonar", "Transmission Resolver":
			var roof := _module(root, "screen_g")
			for i in 3:
				var a := -PI / 3.0 + i * PI / 3.0 + PI
				var dir := Vector3(sin(a), 0, cos(a))
				_box(root, Vector3(1.6, 0.95, 0.7), dir * 3.3 + Vector3(0, 0.85, 0), "hull_dark", a)
				_box(root, Vector3(1.3, 0.7, 0.05), dir * 3.62 + Vector3(0, 1.8, 0), "screen_g", a)
				_spot(root, i, dir * 2.4 + Vector3(0, 0.37, 0), dir * 3.3 + Vector3(0, 0.37, 0))
			_cyl(root, 0.7, 0.9, 1.0, Vector3(0, 0.37, 0.8), "hull_dark", 12) # the processor
			_cyl(root, 0.5, 0.5, 0.05, Vector3(0, 1.37, 0.8), "screen_g", 12)
			var spin := _marker(roof, "Spin_dish", Vector3(0, CUT + 2.7, 0))
			if type == "Standard Sonar":
				_cyl(spin, 0.15, 0.15, 0.8, Vector3.ZERO, "steel", 8)
				var dish := _ball(spin, 1.3, Vector3(0, 1.0, 0.0), "cream", 0.35, true, 16)
				dish.rotation.x = PI * 0.6
			elif type == "Wide Array Sonar":
				_cyl(spin, 0.2, 0.2, 0.6, Vector3.ZERO, "steel", 8)
				_box(spin, Vector3(5.4, 0.25, 0.4), Vector3(0, 0.7, 0), "cream")
				for k in 5:
					_box(spin, Vector3(0.12, 1.1, 0.5), Vector3(-2.4 + k * 1.2, 1.3, 0), "hull_dark")
			else:
				_cyl(roof, 0.25, 0.5, 4.0, Vector3(0, CUT + 2.6, 0), "steel", 8)
				for k in 3:
					_torus(spin, 0.9 - k * 0.2, 1.0 - k * 0.2, Vector3(0, 1.0 + k * 1.2, 0), "blue_glow")
				_ball(roof, 0.3, Vector3(0, CUT + 6.8, 0), "blue_glow")
		"Torpedo Defences", "Gauss Defences", "Sonic Defences", "PWT Defences":
			var glow: String = {"Torpedo Defences": "amber", "Gauss Defences": "blue_glow", "Sonic Defences": "screen",
				"PWT Defences": "purple"}[type]
			var roof := _module(root, "hazard" if type == "Torpedo Defences" else glow)
			_cyl(root, 0.9, 1.1, 2.0, Vector3(0, 0.37, 0), "hull_dark", 12) # the loader under the turret
			_torus(root, 0.95, 1.15, Vector3(0, 1.6, 0), glow)
			for i in 4: # racks of rounds
				var a := PI / 4.0 + i * PI / 2.0
				var dir := Vector3(sin(a), 0, cos(a))
				_box(root, Vector3(1.4, 1.2, 0.5), dir * 3.2 + Vector3(0, 0.97, 0), "steel", a)
				for k in 3:
					_cyl(root, 0.13, 0.13, 1.0, dir * 3.0 + Vector3(0, 0.75 + k * 0.32, 0), "orange" if glow == "amber" else glow, 8).rotation.z = PI / 2.0
			_box(root, Vector3(1.2, 0.9, 0.6), Vector3(0, 0.82, -2.9), "hull_dark")
			_box(root, Vector3(1.0, 0.5, 0.05), Vector3(0, 1.6, -3.2), "screen")
			_spot(root, 0, Vector3(0, 0.37, -2.1), Vector3(0, 0.37, -2.9))
			_spot(root, 1, Vector3(1.6, 0.37, 1.6), Vector3(2.2, 0.37, 2.2))
			_spot(root, 2, Vector3(-1.6, 0.37, 1.4), Vector3(-2.2, 0.37, 2.2))
			var turret := _marker(roof, "Spin_turret", Vector3(0, CUT + 2.5, 0))
			_cyl(turret, 1.2, 1.4, 0.6, Vector3.ZERO, "hull_dark", 12)
			_box(turret, Vector3(1.8, 1.0, 2.0), Vector3(0, 1.0, 0), "hull")
			match type:
				"Torpedo Defences":
					for k in 2:
						_cyl(turret, 0.28, 0.28, 2.4, Vector3(-0.45 + k * 0.9, 1.1, 1.0), "steel", 10).rotation.x = PI / 2.0 - 0.35
				"Gauss Defences":
					for k in 2:
						_box(turret, Vector3(0.18, 0.18, 3.0), Vector3(-0.3 + k * 0.6, 1.4, 1.6), "blue_glow")
				"Sonic Defences":
					var d := _ball(turret, 1.0, Vector3(0, 1.4, 1.1), "cream", 0.5, true, 16)
					d.rotation.x = PI / 2.0
					_ball(turret, 0.25, Vector3(0, 1.4, 1.3), "screen")
				_:
					_ball(turret, 1.0, Vector3(0, 1.5, 0.3), "purple", 0.8)
					_cyl(turret, 0.35, 0.45, 2.0, Vector3(0, 1.6, 0.6), "hull_dark", 10).rotation.x = PI / 2.0 - 0.3
		"Alien Containment":
			_module(root, "tank")
			for i in 4: # cells of water lit from below, something floating in them
				var a := PI / 4.0 + i * PI / 2.0
				var at := Vector3(sin(a), 0, cos(a)) * 2.6 + Vector3(0, 0.37, 0)
				_cyl(root, 0.85, 0.85, 0.2, at, "hull_dark", 12)
				_cyl(root, 0.75, 0.75, 2.1, at + Vector3(0, 0.2, 0), "tank", 12)
				_cyl(root, 0.82, 0.82, 2.2, at + Vector3(0, 0.2, 0), "glass", 12)
				_ball(root, 0.3, at + Vector3(0, 1.3, 0), "hull_dark", 1.4)
			_box(root, Vector3(1.2, 0.9, 0.6), Vector3(0, 0.82, 0), "hull_dark")
			_box(root, Vector3(1.0, 0.5, 0.05), Vector3(0, 1.55, 0.31), "screen_g")
			_spot(root, 0, Vector3(0, 0.37, 0.9), Vector3(0, 0.37, 0))
			_spot(root, 1, Vector3(-1.2, 0.37, -0.2), Vector3(-2.0, 0.37, -1.8))
		"Bombardment Shield", "M.C. Generator":
			var glow := "blue_glow" if type == "Bombardment Shield" else "purple"
			var roof := _module(root, glow)
			_cyl(root, 0.7, 0.7, 2.4, Vector3(0, 0.37, 0), glow, 16) # the core
			_cyl(root, 1.2, 1.4, 0.4, Vector3(0, 0.37, 0), "hull_dark", 16)
			var rings := _marker(root, "Spin_rings", Vector3(0, 0.37, 0))
			for k in 3:
				_torus(rings, 1.05, 1.25, Vector3(0, 0.6 + k * 0.7, 0), "steel")
			for i in 2:
				_box(root, Vector3(1.4, 0.9, 0.6), Vector3(-2.6 + i * 5.2, 0.82, 1.6), "hull_dark", (1 - i * 2) * PI / 3.0)
				_spot(root, i, Vector3(-1.9 + i * 3.8, 0.37, 1.0), Vector3(-2.6 + i * 5.2, 0.37, 1.6))
			_ball(roof, 1.0, Vector3(0, CUT + 2.8, 0), glow, 0.6)
			_torus(roof, 1.1, 1.3, Vector3(0, CUT + 2.6, 0), "steel")
		"M.C. Lab":
			_module(root, "purple")
			for i in 5: # training chairs with their helmets, in a ring
				var a := i * TAU / 5.0
				var dir := Vector3(sin(a), 0, cos(a))
				_box(root, Vector3(0.7, 0.5, 0.7), dir * 2.4 + Vector3(0, 0.62, 0), "hull_dark", a)
				_box(root, Vector3(0.7, 0.9, 0.15), dir * 2.75 + Vector3(0, 1.1, 0), "hull_dark", a)
				_ball(root, 0.25, dir * 2.65 + Vector3(0, 1.75, 0), "purple", 0.8)
				_spot(root, i, dir * 2.3 + Vector3(0, 0.37, 0), Vector3(0, 0.37, 0))
			_cyl(root, 0.6, 0.8, 1.1, Vector3(0, 0.37, 0), "hull_dark", 12)
			_ball(root, 0.45, Vector3(0, 1.8, 0), "purple")
		_:
			_module(root, "hull")
	return root

## A two-by-two sub pen: a hangar round a moon pool, a gantry over it, doors at every cell's side, its roof with the
## great hatch the craft goes out by.
func _pen(root: Node3D) -> void:
	var h := 9.4
	_box(root, Vector3(19.4, 0.25, 19.4), Vector3(0, 0.125, 0), "concrete")
	_box(root, Vector3(18.4, 0.12, 18.4), Vector3(0, 0.31, 0), "deck")
	for i in 4:
		var a := i * PI / 2.0
		var dir := Vector3(sin(a), 0, cos(a))
		_box(root, Vector3(18.8, CUT - 0.25, 0.3), dir * (h - 0.15) + Vector3(0, 0.25 + (CUT - 0.25) / 2.0, 0), "hull", a)
		_box(root, Vector3(18.0, 2.0, 0.08), dir * (h - 0.4) + Vector3(0, 1.4, 0), "cream", a)
		_box(root, Vector3(19.0, 0.16, 0.45), dir * (h - 0.15) + Vector3(0, CUT - 0.08, 0), "hull_dark", a)
		for k in [-1, 1]: # doors at each cell's middle, to meet the tunnels of one-cell neighbours
			var side: Vector3 = Vector3(cos(a), 0, -sin(a)) * 5.0 * k
			_box(root, Vector3(1.8, 2.35, 0.55), dir * (h - 0.2) + side + Vector3(0, 1.18, 0), "hull_dark", a)
			_box(root, Vector3(1.15, 1.95, 0.6), dir * (h - 0.2) + side + Vector3(0, 1.1, 0), "steel", a)
			_box(root, Vector3(1.8, 0.16, 0.6), dir * (h - 0.2) + side + Vector3(0, 2.3, 0), "hazard", a)
		for k in [-1, 1]:
			_box(root, Vector3(1.4, 0.3, 0.08), dir * (h + 0.0) + Vector3(cos(a), 0, -sin(a)) * 1.5 * k + Vector3(0, 1.8, 0), "warm", a)
	# the moon pool, rimmed in hazard paint, with its dark water
	_box(root, Vector3(6.6, 0.1, 13.6), Vector3(0, 0.38, 0), "hazard")
	_box(root, Vector3(6.0, 0.12, 13.0), Vector3(0, 0.39, 0), "black")
	var pool := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(5.9, 12.9)
	pool.mesh = pm
	pool.material_override = _pool_material()
	pool.position = Vector3(0, 0.46, 0)
	root.add_child(pool)
	# a gantry along the pool
	for x in [-4.4, 4.4]:
		for z in [-6.5, 0.0, 6.5]:
			_box(root, Vector3(0.3, 2.3, 0.3), Vector3(x, 1.5, z), "hazard")
		_box(root, Vector3(0.35, 0.35, 14.0), Vector3(x, 2.6, 0), "hull_dark")
	_box(root, Vector3(9.2, 0.4, 0.5), Vector3(0, 2.55, -2.5), "orange")
	_box(root, Vector3(0.6, 0.5, 0.7), Vector3(0, 2.2, -2.5), "hull_dark")
	# stores and tanks in the corners
	for c in [Vector3(-7.4, 0, -7.4), Vector3(7.4, 0, -7.4), Vector3(-7.4, 0, 7.4), Vector3(7.4, 0, 7.4)]:
		_cyl(root, 0.7, 0.7, 2.2, c + Vector3(0, 0.37, 0), "orange" if c.x < 0 else "cream", 12)
		_box(root, Vector3(1.0, 0.8, 1.0), c + Vector3(-signf(c.x) * 1.6, 0.77, 0), "crate")
		_box(root, Vector3(0.9, 0.7, 0.9), c + Vector3(-signf(c.x) * 1.6, 0.77, -signf(c.z) * 1.4), "crate2")
	_box(root, Vector3(1.6, 1.0, 0.7), Vector3(6.6, 0.87, 0), "hull_dark", PI / 2.0)
	_box(root, Vector3(1.3, 0.6, 0.05), Vector3(6.25, 1.7, 0), "screen", PI / 2.0)
	var spots := [[Vector3(-3.9, 0.37, -4.0), Vector3(-3.0, 0.37, -4.0)], [Vector3(3.9, 0.37, 3.0), Vector3(3.0, 0.37, 3.0)],
		[Vector3(5.8, 0.37, 0.0), Vector3(6.6, 0.37, 0.0)], [Vector3(-3.9, 0.37, 4.5), Vector3(-3.0, 0.37, 4.5)],
		[Vector3(-6.0, 0.37, -6.0), Vector3(-7.4, 0.37, -7.4)], [Vector3(6.0, 0.37, 6.2), Vector3(7.4, 0.37, 7.4)]]
	for i in spots.size():
		_spot(root, i, spots[i][0], spots[i][1])
	var roof := Node3D.new()
	roof.name = "Shell_Roof"
	root.add_child(roof)
	for i in 4:
		var a := i * PI / 2.0
		var dir := Vector3(sin(a), 0, cos(a))
		_box(roof, Vector3(18.8, 1.4, 0.3), dir * (h - 0.15) + Vector3(0, CUT + 0.7, 0), "hull", a)
		_box(roof, Vector3(19.0, 0.2, 0.4), dir * (h - 0.15) + Vector3(0, CUT + 0.55, 0), "hazard" if i % 2 == 0 else "hull_dark", a)
	_box(roof, Vector3(18.8, 0.3, 18.8), Vector3(0, CUT + 1.55, 0), "hull_dark")
	for k in 5: # ribs
		_box(roof, Vector3(0.5, 0.35, 19.0), Vector3(-8.0 + k * 4.0, CUT + 1.85, 0), "hull")
	for k in [-1, 1]: # the hatch over the pool, its two leaves
		_box(roof, Vector3(3.3, 0.25, 13.6), Vector3(k * 1.68, CUT + 1.95, 0), "cream")
		_box(roof, Vector3(0.25, 0.27, 13.6), Vector3(k * 3.3, CUT + 1.96, 0), "hazard")
	var bl := _ball(roof, 0.12, Vector3(8.6, CUT + 2.1, 8.6), "red", 1.0, false, 8)
	bl.name = "Blink_pen"
	_marker(roof, "Vent_0", Vector3(-7.0, CUT + 1.9, 6.5))
	_marker(root, "Light_0", Vector3(-4.0, 2.4, -4.0))
	_marker(root, "Light_1", Vector3(4.0, 2.4, 4.0))
	_marker(root, "Light_2", Vector3(-4.0, 2.4, 4.0))
	_marker(root, "Light_3", Vector3(4.0, 2.4, -4.0))

## A tunnel between two rooms' doors: the rooms stand 1.2 m apart, wall to wall, and each doorway has a collar
## standing 0.25 m out (1.8 m wide, 2.5 m high outside, 1.2 x 2.2 m inside); the tunnel is a short square sleeve of
## the same section joining the two collars, open at both ends: hull plates outside with a band and a rib, the
## lining, a lamp strip under its top and a grating floor inside. Built along Z, turned for one running along X.
func _tunnel(along_x: bool) -> Node3D:
	var t := Node3D.new()
	t.name = "Tunnel"
	var tube := Node3D.new()
	tube.rotation.y = 0.0 if not along_x else PI / 2.0
	t.add_child(tube)
	var L := 1.0 # 0.7 m between the collars' faces, and 0.15 m into each
	for side in [-1, 1]:
		_box(tube, Vector3(0.3, 2.5, L), Vector3(side * 0.75, 1.25, 0), "hull").material_overlay = _caustic_overlay()
		_box(tube, Vector3(0.02, 2.2, L), Vector3(side * 0.6, 1.1, 0), "cream")
		_box(tube, Vector3(0.08, 0.5, L * 0.6), Vector3(side * 0.92, 0.25, 0), "hull_dark") # the skirt
	_box(tube, Vector3(1.8, 0.3, L), Vector3(0, 2.35, 0), "hull").material_overlay = _caustic_overlay()
	_box(tube, Vector3(1.2, 0.02, L), Vector3(0, 2.2, 0), "cream")
	_box(tube, Vector3(1.2, 0.12, L), Vector3(0, -0.06, 0), "deck")
	_box(tube, Vector3(0.16, 0.04, L * 0.8), Vector3(0, 2.18, 0), "warm")
	# a rib round it, and a hazard band on its top
	for k in [-1, 1]:
		_box(tube, Vector3(0.12, 2.62, 0.16), Vector3(k * 0.92, 1.31, 0), "hull_dark")
	_box(tube, Vector3(1.96, 0.12, 0.16), Vector3(0, 2.56, 0), "hull_dark")
	_box(tube, Vector3(1.2, 0.02, 0.3), Vector3(0, 2.51, 0.3), "hazard")
	return t

## A facility being built: its slab with the floor's first plates laid, the lower hull ring rising in plates, a
## frame of posts and beams up to the roof's height with its trusses across the top and braces in the bays, a crane,
## stacks of plates and crates, a welder at work (a blinking arc), work lamps, and the days left over it.
func _scaffold(f: Dictionary, s: int) -> Node3D:
	var root := Node3D.new()
	root.name = "Scaffold"
	var h := CELL * s * 0.5 - 0.6
	var top := 4.2 + 0.6 * (s - 1)
	_box(root, Vector3(h * 2.0 + 0.4, 0.25, h * 2.0 + 0.4), Vector3(0, 0.125, 0), "concrete")
	# floor plates laid over part of the slab
	var plates := int(f.x) * 3 + int(f.y) * 5
	for i in 4 * s:
		for k in 4 * s:
			if (i * 7 + k * 3 + plates) % 5 < 3:
				var cell := h * 2.0 / (4 * s)
				_box(root, Vector3(cell - 0.06, 0.06, cell - 0.06), Vector3(-h + (i + 0.5) * cell, 0.28, -h + (k + 0.5) * cell), "deck")
	# the frame: posts round the edge, beams at three heights, trusses across the top
	var n := 2 * s + 1
	var step := 2.0 * h / (n - 1)
	for i in n:
		for k in n:
			if i != 0 and i != n - 1 and k != 0 and k != n - 1:
				continue
			var x := -h + step * i
			var z := -h + step * k
			_box(root, Vector3(0.24, top, 0.24), Vector3(x, 0.25 + top * 0.5, z), "hazard" if (i + k) % 2 == 0 else "steel")
			_box(root, Vector3(0.5, 0.1, 0.5), Vector3(x, 0.3, z), "hull_dark") # its foot plate
	for i in 4:
		var a := i * PI / 2.0
		var dir := Vector3(sin(a), 0, cos(a))
		for y in [1.4, 2.8, top + 0.15]:
			_box(root, Vector3(h * 2.0 + 0.24, 0.16, 0.16), dir * h + Vector3(0, y, 0), "steel" if y < top else "hazard", a)
		# braces: an X in every bay of the lower tier
		for b in n - 1:
			var along := -h + step * (b + 0.5)
			var side := Vector3(cos(a), 0, -sin(a))
			for sgn in [-1, 1]:
				var br := _box(root, Vector3(0.07, 0.07, sqrt(step * step + 1.15 * 1.15)), dir * h + side * along + Vector3(0, 0.82, 0), "hull_dark")
				br.basis = Basis(Vector3.UP, a + PI / 2.0) * Basis(Vector3.RIGHT, sgn * atan2(1.15, step))
	for i in n:
		var x := -h + step * i
		_box(root, Vector3(0.14, 0.22, h * 2.0), Vector3(x, top + 0.15, 0), "hull_dark") # trusses across
	# the lower hull going up: plates all round to waist height, more on some sides
	for i in 4:
		var a := i * PI / 2.0
		var dir := Vector3(sin(a), 0, cos(a))
		var side := Vector3(cos(a), 0, -sin(a))
		for b in n - 1:
			var along := -h + step * (b + 0.5)
			var tall := 1.1 + 1.3 * float((b + i + int(f.x)) % 3 == 0)
			_box(root, Vector3(step - 0.1, tall, 0.14), dir * (h - 0.2) + side * along + Vector3(0, 0.25 + tall * 0.5, 0), "hull", a)
	# a crane on a mast in one corner
	var mast := Node3D.new()
	mast.position = Vector3(-h + 0.8, 0.25, -h + 0.8)
	root.add_child(mast)
	_box(mast, Vector3(0.4, top + 2.4, 0.4), Vector3(0, (top + 2.4) * 0.5, 0), "hazard")
	_box(mast, Vector3(0.32, 0.32, h * 1.6), Vector3(0, top + 2.4, h * 0.6), "hazard")
	_box(mast, Vector3(0.05, 2.0, 0.05), Vector3(0, top + 1.4, h * 1.2), "black")
	_box(mast, Vector3(2.0, 0.12, 1.2), Vector3(0, top + 0.35, h * 1.2), "hull") # a plate on the hook
	# stacks of plates, crates and a cable drum
	for k in s:
		var at := Vector3(h * 0.35 - k * 4.0, 0.25, -h * 0.35 + k * 3.0)
		for j in 4:
			_box(root, Vector3(2.2, 0.1, 1.2), at + Vector3(0, 0.05 + j * 0.11, 0), "hull" if j % 2 == 0 else "hull_dark")
		_box(root, Vector3(1.0, 0.8, 1.0), at + Vector3(-1.9, 0.4, 0.6), "crate")
		_box(root, Vector3(0.9, 0.6, 1.4), at + Vector3(-1.9, 0.3, -0.8), "crate2")
		var drum := _cyl(root, 0.5, 0.5, 0.6, at + Vector3(1.5, 0.5, 1.4), "orange", 14)
		drum.rotation.x = PI / 2.0
	# a welder at work, its arc blinking
	var weld := Vector3(-h * 0.4, 0.25, h - 1.0)
	_box(root, Vector3(0.7, 0.8, 0.5), weld + Vector3(0, 0.4, -0.9), "orange")
	var arc := _ball(root, 0.1, weld + Vector3(0.3, 0.9, 0.55), "blue_glow")
	arc.name = "Blink_arc"
	_blinkers.append({"node": arc, "ph": float(f.y)})
	for c in [Vector3(h - 0.5, 0, h - 0.5), Vector3(-h + 0.6, 0, h - 0.5)]:
		_cyl(root, 0.05, 0.05, 2.4, c, "steel", 6)
		_box(root, Vector3(0.4, 0.25, 0.25), c + Vector3(0, 2.45, 0), "amber")
		var l := OmniLight3D.new()
		l.light_color = Color(1.0, 0.7, 0.35)
		l.light_energy = 2.0
		l.omni_range = 7.0 * s
		l.light_volumetric_fog_energy = 0.3
		l.position = c + Vector3(0, 2.6, 0)
		root.add_child(l)
	var lab := Label3D.new()
	lab.name = "DaysLeft"
	lab.text = "%d" % int(f.days)
	lab.font_size = 96
	lab.outline_size = 18
	lab.pixel_size = 0.03
	lab.modulate = Color(1.0, 0.9, 0.55)
	lab.outline_modulate = Color(0.0, 0.05, 0.08, 0.9)
	lab.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	lab.no_depth_test = true
	lab.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	lab.position = Vector3(0, top + 2.4, 0)
	root.add_child(lab)
	var lab2 := Label3D.new()
	lab2.name = "DaysWord"
	lab2.text = "DAYS" if int(f.days) != 1 else "DAY"
	lab2.font_size = 40
	lab2.outline_size = 10
	lab2.pixel_size = 0.03
	lab2.modulate = Color(0.8, 0.95, 1.0)
	lab2.outline_modulate = Color(0.0, 0.05, 0.08, 0.9)
	lab2.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	lab2.no_depth_test = true
	lab2.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	lab2.position = Vector3(0, top + 2.2, 0)
	root.add_child(lab2)
	return root

## A craft's own model, as the battle draws it (TftdMapNode.build_craft_model: its Blender pieces on its map's tiles),
## read once and kept; null for a craft that has none (or with the game's files or the models missing).
## An interceptor's (CRAFT_GLB) is its Craft_<TYPE>.glb, its meshes joined into one, at its real size.
static func craft_model(type: String) -> Node3D:
	if not CRAFT_MODELS.has(type) and not CRAFT_GLB.has(type):
		return null
	if not _craft_models.has(type):
		if CRAFT_GLB.has(type):
			_craft_models[type] = _glb_mesh(type)
		else:
			var built: Node3D = TftdMapNode.build_craft_model(TFTD_ROOT, type)
			var hull: MeshInstance3D = built.get_node_or_null("Hull") if built else null
			_craft_models[type] = hull.mesh if hull else null
			if built:
				built.free()
	var mesh: Mesh = _craft_models[type]
	if mesh == null:
		return null
	var m := Node3D.new()
	m.name = type
	var hull := MeshInstance3D.new()
	hull.name = "Hull"
	hull.mesh = mesh
	m.add_child(hull)
	return m

## Where the interceptors' models are looked for (the usual place when ""), the ones read before forgotten.
static func craft_files(dir := "") -> void:
	craft_dir = dir if dir != "" else MODELS
	for t in CRAFT_GLB:
		_craft_models.erase(t)
	_craft_span = Vector2.ZERO

## An interceptor's Craft_<TYPE>.glb read and its meshes joined into one (each where it lies under the file's top),
## nothing of the file's nodes kept; null while there is no file.
static func _glb_mesh(type: String) -> Mesh:
	var path := ProjectSettings.globalize_path(craft_dir).path_join("Craft_%s.glb" % type)
	if not FileAccess.file_exists(path):
		return null
	var doc := GLTFDocument.new()
	var gs := GLTFState.new()
	if doc.append_from_file(path, gs) != OK:
		return null
	mipmapped(gs)
	var made := doc.generate_scene(gs)
	if made == null:
		return null
	var joined := ArrayMesh.new()
	for mi in made.find_children("*", "MeshInstance3D", true, false):
		var m: Mesh = (mi as MeshInstance3D).mesh
		if m == null:
			continue
		var xf := _xf_to(mi, made)
		for i in m.get_surface_count():
			var st := SurfaceTool.new()
			st.append_from(m, i, xf)
			st.commit(joined)
			var mat: Material = (mi as MeshInstance3D).get_surface_override_material(i)
			joined.surface_set_material(joined.get_surface_count() - 1, mat if mat else m.surface_get_material(i))
	made.free()
	return joined if joined.get_surface_count() > 0 else null

## How much every craft is shrunk to float in a pool of the given width and length: one scale for all of them, so
## they keep their sizes to each other as in the battle - the widest and the longest craft fit the pool, CRAFT_MARGIN
## clear of its sides, never squashed. A craft's size: the tiles its map fills (2 units a side; each model keeps
## within its tiles), read from the game's map files, so no model has to be built to know it; an interceptor's, its
## model's own size in metres (the Manta, some 20 m from wing tip to wing tip, the widest of all).
static func craft_scale(pool: Vector2) -> float:
	if _craft_span == Vector2.ZERO:
		for t in CRAFT_MODELS:
			_craft_span = _craft_span.max(TftdMapNode.craft_footprint(TFTD_ROOT, t))
		for t in CRAFT_GLB:
			var m := craft_model(t)
			if m:
				var box: AABB = (m.get_child(0) as MeshInstance3D).get_aabb()
				_craft_span = _craft_span.max(Vector2(box.size.x, box.size.z))
				m.free()
		if _craft_span == Vector2.ZERO:
			_craft_span = Vector2(18, 22)
	var room := pool - Vector2(2, 2) * CRAFT_MARGIN
	return minf(room.x / _craft_span.x, room.y / _craft_span.y)

## A craft's own model ready to float in a pen's pool (its length and width in metres): a node "Craft" with its
## origin at the water line and the bow toward -Z, as _sub(); the model in it shrunk alike on every axis
## (craft_scale), its middle over the pool's, its lower deck CRAFT_DRAFT under water (an interceptor's own water
## line, its model's origin, at the pool's, CRAFT_SINK lower). Null for a craft with no model of its own.
func _real_craft(type: String, length: float, width: float) -> Node3D:
	var m := craft_model(type)
	if m == null:
		return null
	var k := craft_scale(Vector2(width, length))
	var root := Node3D.new()
	root.name = "Craft"
	root.set_meta("craft_type", type)
	if CRAFT_GLB.has(type):
		# its bow already toward -Z; its middle (the Manta's single pod is off the centreline) over the pool's
		var c: Vector3 = (m.get_child(0) as MeshInstance3D).get_aabb().get_center()
		m.transform = Transform3D(Basis.IDENTITY.scaled(Vector3(k, k, k)), Vector3(-c.x, -float(CRAFT_SINK.get(type, 0.0)), -c.z) * k)
		root.add_child(m)
		return root
	# the map's north is -Z: a bow at its south end turned about
	var turn := Basis(Vector3.UP, PI) if CRAFT_BOW_SOUTH.get(type, false) else Basis.IDENTITY
	m.transform = Transform3D(turn.scaled(Vector3(k, k, k)), Vector3(0, -float(CRAFT_DRAFT.get(type, 0.35)) * 2.4 * k, 0))
	root.add_child(m) # its paint's checks lie on the model's own coordinates: a voxel of the battle's, shrunk with it
	return root

## The craft at home with no model of its own (any craft while the game's files or its model are missing): a stand-in
## of our own, sized to the pool it floats in (length and width in metres; smaller for an interceptor), its origin at
## the water line, its bow toward -Z: a long round hull, a little flattened, painted plates with an anti-fouling red below the water line (shaders/sub_hull.gdshader), a
## flat deck with hatches, the sail (its windows lit, planes on its sides, a mast), a lit bow window, side thruster
## pods, a cross of fins at the stern and a ducted screw.
func _sub(type: String, length := 11.0, width := 7.0) -> Node3D:
	var root := Node3D.new()
	root.name = "Craft"
	var ks: float = {"BARRACUDA": 0.6, "MANTA": 0.68, "HAMMER": 0.8, "LEVIATH": 1.05}.get(type, 1.0) # an interceptor smaller
	var L := minf(length * 0.86, 13.0) * ks
	var R := minf(1.55, width * 0.24) * minf(1.0, ks + 0.15)
	var cy := -0.35 # the hull's axis, under the water line
	var sq := 0.82 # its section flattened
	var prof := [[-0.5, 0.0], [-0.495, 0.22], [-0.48, 0.45], [-0.455, 0.64], [-0.42, 0.8], [-0.37, 0.92], [-0.3, 0.99],
		[-0.2, 1.0], [0.18, 1.0], [0.27, 0.96], [0.35, 0.86], [0.42, 0.68], [0.47, 0.48], [0.5, 0.3]]
	var hull := MeshInstance3D.new()
	hull.name = "Hull"
	hull.mesh = _lathe(prof, L, R, sq, cy, 32)
	hull.material_override = _hull_mat(1.0)
	root.add_child(hull)
	var top := cy + R * sq # the top of the hull
	# the deck: a flat walkway along the top, its edges painted, two hatches
	_box(root, Vector3(R * 0.9, 0.08, L * 0.55), Vector3(0, top - 0.02, -L * 0.04), "deck")
	for k in [-1, 1]:
		_box(root, Vector3(0.06, 0.09, L * 0.55), Vector3(k * R * 0.45, top, -L * 0.04), "hazard")
	for z in [-L * 0.28, L * 0.17]:
		_cyl(root, 0.34, 0.36, 0.14, Vector3(0, top, z), "hull_dark", 16)
		_cyl(root, 0.38, 0.38, 0.04, Vector3(0, top + 0.02, z), "hazard", 16, false)
	# the sail: a teardrop in plan, standing on the deck forward of the middle
	var sail := MeshInstance3D.new()
	sail.name = "Sail"
	var sl := L * 0.3
	var sw := R * 0.55
	var outline := PackedVector2Array()
	for i in 24:
		var a := TAU * i / 24.0
		var x := sin(a) * sw * 0.5
		var z := -cos(a) * sl * 0.5
		if z > 0.0: # the after half narrows to an edge
			x *= 1.0 - (z / (sl * 0.5)) * 0.75
		outline.append(Vector2(x, z))
	sail.mesh = _extrude(outline, top - 0.1, top + 1.45, 0.86)
	sail.material_override = _hull_mat(0.0)
	sail.position = Vector3(0, 0, -L * 0.1)
	root.add_child(sail)
	var st := top + 1.45
	_box(root, Vector3(sw * 0.8, 0.22, 0.05), Vector3(0, st - 0.35, -L * 0.1 - sl * 0.42), "warm") # its windows
	for k in [-1, 1]:
		_box(root, Vector3(0.05, 0.18, sl * 0.3), Vector3(k * sw * 0.42, st - 0.35, -L * 0.1 - sl * 0.22), "warm", -k * 0.1)
		_box(root, Vector3(1.1, 0.06, 0.5), Vector3(k * (sw * 0.4 + 0.55), st - 0.6, -L * 0.1 - sl * 0.12), "hull_dark") # planes
		_ball(root, 0.06, Vector3(k * sw * 0.36, st + 0.02, -L * 0.1 + sl * 0.05), "red" if k < 0 else "screen_g") # running lights
	_cyl(root, 0.05, 0.06, 1.0, Vector3(0, st - 0.05, -L * 0.1 + sl * 0.1), "steel", 8) # the mast
	_cyl(root, 0.12, 0.12, 0.1, Vector3(0, st + 0.95, -L * 0.1 + sl * 0.1), "hull_dark", 10)
	_box(root, Vector3(sw * 0.86, 0.05, sl * 0.5), Vector3(0, st - 0.04, -L * 0.1 - sl * 0.05), "hull_dark") # the top's walk
	# the bow window, lit from inside
	var bow := _ball(root, R * 0.38, Vector3(0, cy + R * 0.25, -L * 0.47), "glass_lit", 0.7)
	bow.scale = Vector3(1.2, 0.7, 0.9)
	# thruster pods low on each side, and the orange band round the hull
	for k in [-1, 1]:
		var pod := _capsule(root, R * 0.24, L * 0.34, Vector3(k * R * 0.98, cy - R * 0.25, L * 0.14), "sub")
		pod.rotation.x = PI / 2.0
		var ring := _torus(root, R * 0.17, R * 0.27, Vector3(k * R * 0.98, cy - R * 0.25, L * 0.3), "hull_dark")
		ring.rotation.x = PI / 2.0
	var band := MeshInstance3D.new()
	band.mesh = _lathe([[-0.5, 1.0], [0.5, 1.0]], 0.45, R * 1.012, sq, cy, 32)
	band.material_override = _m("orange")
	band.position = Vector3(0, 0, L * 0.12)
	root.add_child(band)
	# the stern: a cross of fins, the ducted screw
	for k in 4:
		var a := k * PI / 2.0
		var fin := _box(root, Vector3(0.08, R * 0.95, L * 0.12), Vector3(0, 0, 0), "hull_dark")
		fin.basis = Basis(Vector3.BACK, a)
		fin.position = Vector3(0, cy, L * 0.43) + Basis(Vector3.BACK, a) * Vector3(0, R * 0.55, 0)
	var duct := _torus(root, R * 0.42, R * 0.56, Vector3(0, cy, L * 0.5), "hull_dark")
	duct.rotation.x = PI / 2.0
	duct.scale = Vector3(1, 1.6, 1) # a deep ring
	_cyl(root, 0.12, 0.2, 0.4, Vector3(0, cy, L * 0.5 - 0.2), "steel", 10).rotation.x = PI / 2.0
	for k in 5:
		var blade := _box(root, Vector3(0.06, R * 0.42, 0.14), Vector3.ZERO, "steel")
		var a := TAU * k / 5.0
		blade.basis = Basis(Vector3.BACK, a) * Basis(Vector3.UP, 0.5)
		blade.position = Vector3(0, cy, L * 0.5) + Basis(Vector3.BACK, a) * Vector3(0, R * 0.22, 0)
	return root

static func _hull_mat(panel: float) -> ShaderMaterial:
	if not _hull_mats.has(panel):
		var m := ShaderMaterial.new()
		m.shader = _shader("sub_hull")
		m.set_shader_parameter("panel", panel)
		m.set_shader_parameter("water_y", 0.0)
		_hull_mats[panel] = m
	return _hull_mats[panel]

## A body turned about the Z axis: prof is [z / length, radius / r] pairs, from the -Z end to the +Z end; its section
## flattened by sq, its axis at height cy.
static func _lathe(prof: Array, length: float, r: float, sq: float, cy: float, sides: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings := []
	for p in prof:
		var ring := []
		for i in sides + 1:
			var a := TAU * i / sides
			ring.append(Vector3(cos(a) * r * float(p[1]), cy + sin(a) * r * float(p[1]) * sq, float(p[0]) * length))
		rings.append(ring)
	for j in rings.size() - 1:
		for i in sides:
			var a: Vector3 = rings[j][i]
			var b: Vector3 = rings[j][i + 1]
			var c: Vector3 = rings[j + 1][i + 1]
			var d: Vector3 = rings[j + 1][i]
			for v in [a, c, b, a, d, c]: # clockwise seen from outside: Godot's front
				st.add_vertex(v)
	st.generate_normals()
	return st.commit()

## A prism: a closed outline (x, z) from y0 up to y1, its top drawn in by `taper` (1: straight up), capped.
static func _extrude(outline: PackedVector2Array, y0: float, y1: float, taper: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := outline.size()
	var mid := Vector2.ZERO
	for p in outline:
		mid += p / n
	for i in n:
		var p := outline[i]
		var q := outline[(i + 1) % n]
		var pt := mid + (p - mid) * taper
		var qt := mid + (q - mid) * taper
		var a := Vector3(p.x, y0, p.y)
		var b := Vector3(q.x, y0, q.y)
		var c := Vector3(qt.x, y1, qt.y)
		var d := Vector3(pt.x, y1, pt.y)
		for v in [a, b, c, a, c, d]:
			st.add_vertex(v)
		for v in [Vector3(mid.x, y1, mid.y), d, c]:
			st.add_vertex(v)
	st.generate_normals()
	return st.commit()
