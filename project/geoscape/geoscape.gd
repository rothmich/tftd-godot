extends Node3D
## The Geoscape: the globe drawn from the player's own game files, the clock running at the game's six speeds, the
## bases, craft, alien subs and battle sites on it, and the way from a craft reaching a site into the battle and back.
## The state (geo_state.gd) lives on in Engine's metadata while a battle is fought, so the Geoscape picks it up again
## when the battle scene hands back its result.

const GeoState := preload("res://geoscape/geo_state.gd")
const GeoClock := preload("res://geoscape/geo_clock.gd")
const GeoMath := preload("res://geoscape/geo_math.gd")
const GLOBE_SHADER := preload("res://geoscape/globe.gdshader")
const TFTD_ROOT := "C:/Program Files (x86)/Steam/steamapps/common/X-COM Terror from the Deep/TFD" # as main.tscn has it
const BATTLE_SCENE := "res://scenes/battle.tscn"
const MENU_SCENE := "res://geoscape/main_menu.tscn"
const BASE_SCENE := "res://basescape/basescape.tscn"
const BaseOps := preload("res://basescape/base_ops.gd")
const MARK_COLOURS := {"base": Color(0.3, 1.0, 0.4), "craft": Color(1.0, 0.9, 0.2), "uso": Color(1.0, 0.25, 0.2),
	"site": Color(1.0, 0.6, 0.1)}

var state # geo_state.gd
var world: TftdGeoWorld
var _globe: MeshInstance3D
var _globe_mat: ShaderMaterial
var _cam: Camera3D
var _yaw := 0.0
var _pitch := 0.0
var _dist := 3.2
var _drag_from := Vector2(-1, -1)
var _dragged := false
var _marks := {} # "kind:id" -> Node3D
var _time_label: Label
var _funds_label: Label
var _status: Label
var _log: Label
var _speed_buttons: Array[Button] = []
var _craft_box: VBoxContainer
var _ask: ConfirmationDialog
var _arrived: Dictionary = {}
var _list_sig := ""

func _ready() -> void:
	state = Engine.get_meta("tftd_geo_state") if Engine.has_meta("tftd_geo_state") else GeoState.new_game()
	Engine.set_meta("tftd_geo_state", state)
	_build_world()
	_build_hud()
	if Engine.has_meta("tftd_mission_result"): # back from a battle
		var result: Dictionary = Engine.get_meta("tftd_mission_result")
		Engine.remove_meta("tftd_mission_result")
		state.apply_result(result)
	state.clock.paused = false
	var b: Dictionary = state.bases[0] if not state.bases.is_empty() else {"lat": 0.0, "lon": 0.0}
	_look_at(b.lat, b.lon)
	_refresh_crafts()

# ---- the globe ----

func _build_world() -> void:
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.0, 0.0, 0.03)
	add_child(env)
	world = TftdGeoWorld.new()
	var tex: Texture2D = null
	if world.load(TFTD_ROOT):
		tex = ImageTexture.create_from_image(world.render_map(2048, 0))
	else:
		push_warning("Geoscape: the game's world map was not found under " + TFTD_ROOT)
	var sphere := SphereMesh.new()
	sphere.radius = 1.0
	sphere.height = 2.0
	sphere.radial_segments = 192
	sphere.rings = 96
	_globe_mat = ShaderMaterial.new()
	_globe_mat.shader = GLOBE_SHADER
	if tex:
		_globe_mat.set_shader_parameter("world_map", tex)
	_globe = MeshInstance3D.new()
	_globe.name = "Globe"
	_globe.mesh = sphere
	_globe.material_override = _globe_mat
	add_child(_globe)
	_cam = Camera3D.new()
	_cam.fov = 40.0
	add_child(_cam)
	_cam.make_current()

func _look_at(lat: float, lon: float) -> void:
	_pitch = clampf(lat, -80.0, 80.0)
	_yaw = lon
	_place_camera()

func _place_camera() -> void:
	_cam.position = GeoMath.to_vector(_pitch, _yaw) * _dist
	_cam.look_at(Vector3.ZERO, Vector3.UP)

## The point of the globe under a point of the screen, (lat, lon); x is NAN if the globe is not there.
func pick(screen: Vector2) -> Vector2:
	var o := _cam.project_ray_origin(screen)
	var d := _cam.project_ray_normal(screen)
	var b := o.dot(d)
	var c := o.length_squared() - 1.0
	var disc := b * b - c
	if disc < 0.0:
		return Vector2(NAN, NAN)
	return GeoMath.to_lat_lon(o + d * (-b - sqrt(disc)))

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			_dist = maxf(1.35, _dist * 0.9)
			_place_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			_dist = minf(6.0, _dist / 0.9)
			_place_camera()
		elif event.button_index == MOUSE_BUTTON_LEFT:
			if event.pressed:
				_drag_from = event.position
				_dragged = false
			else:
				if not _dragged:
					_clicked(event.position)
				_drag_from = Vector2(-1, -1)
	elif event is InputEventMouseMotion and _drag_from.x >= 0.0:
		if event.position.distance_to(_drag_from) > 4.0:
			_dragged = true
		var k := 0.25 * (_dist - 1.0) / 2.2
		_yaw -= event.relative.x * k
		_pitch = clampf(_pitch + event.relative.y * k, -85.0, 85.0)
		_place_camera()

func _clicked(screen: Vector2) -> void:
	var p := pick(screen)
	if is_nan(p.x):
		return
	var tex := world.get_texture_at(p.x, p.y) if world else -1
	_status.text = "%.2f°%s  %.2f°%s  %s" % [absf(p.x), "N" if p.x >= 0.0 else "S", absf(p.y if p.y <= 180.0 else p.y - 360.0),
		"E" if p.y <= 180.0 else "W", "sea (texture %d)" % tex if tex >= 0 else "land"]

func _process(delta: float) -> void:
	var keys := Vector2(Input.get_axis("ui_left", "ui_right"), Input.get_axis("ui_down", "ui_up"))
	if keys != Vector2.ZERO:
		_yaw += keys.x * delta * 60.0
		_pitch = clampf(_pitch + keys.y * delta * 60.0, -85.0, 85.0)
		_place_camera()
	var moved: int = state.clock.advance(delta)
	if moved > 0:
		for craft in state.move(moved):
			_arrive(craft)
		BaseOps.advance(state, moved) # facilities built a day at a time, orders arriving
	var c: Dictionary = state.clock.now()
	var sun: Vector2 = GeoMath.subsolar(c.hour * 3600 + c.minute * 60 + c.second, c.day_of_year)
	_globe_mat.set_shader_parameter("sun_dir", GeoMath.to_vector(sun.x, sun.y))
	_time_label.text = state.clock.text()
	_funds_label.text = "Funds $%s" % _thousands(state.funds)
	_log.text = "\n".join(state.log_lines.slice(-5))
	_update_marks()
	var sig := ",".join(state.crafts.map(func(cr): return cr.status))
	if sig != _list_sig: # the craft list follows their status
		_refresh_crafts()

# ---- what is on the globe ----

func _update_marks() -> void:
	var seen := {}
	for b in state.bases:
		_mark("base", b.id, b.name, b.lat, b.lon, seen)
	for cr in state.crafts:
		if cr.status != "home":
			_mark("craft", cr.id, cr.name, cr.lat, cr.lon, seen)
	for u in state.usos:
		_mark("uso", u.id, "USO", u.lat, u.lon, seen)
	for s in state.sites:
		_mark("site", s.id, "Crash site" if s.kind == "crash" else "Terror site", s.lat, s.lon, seen)
	for key in _marks.keys():
		if not seen.has(key):
			_marks[key].queue_free()
			_marks.erase(key)

func _mark(kind: String, id: int, text: String, lat: float, lon: float, seen: Dictionary) -> void:
	var key := "%s:%d" % [kind, id]
	seen[key] = true
	var node: Node3D = _marks.get(key)
	if node == null:
		node = Node3D.new()
		var dot := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3.ONE * 0.022
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_color = MARK_COLOURS[kind]
		box.material = mat
		dot.mesh = box
		node.add_child(dot)
		var label := Label3D.new()
		label.text = text
		label.font_size = 28
		label.pixel_size = 0.0009
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		label.position = Vector3(0.0, 0.035, 0.0)
		label.modulate = MARK_COLOURS[kind]
		label.outline_size = 6
		label.no_depth_test = true
		node.add_child(label)
		add_child(node)
		_marks[key] = node
	var v := GeoMath.to_vector(lat, lon)
	node.position = v * 1.004
	node.basis = Basis.looking_at(v, Vector3.UP if absf(v.y) < 0.99 else Vector3.FORWARD) # upright on the globe

# ---- craft and battles ----

func _arrive(craft: Dictionary) -> void:
	state.clock.paused = true
	_arrived = craft
	var site: Dictionary = state.find(state.sites, int(craft.target.get("id", -1)))
	state.add_log("%s has reached the %s." % [craft.name, "crash site" if site.get("kind", "") == "crash" else "site"])
	_ask.dialog_text = "%s has reached the %s.\nBegin the mission?" % [craft.name,
		"crash site" if site.get("kind", "") == "crash" else "terror site"]
	_ask.popup_centered()

func _begin_battle() -> void:
	if _arrived.is_empty():
		return
	Engine.set_meta("tftd_geo_state", state)
	Engine.set_meta("tftd_mission", state.mission_for(_arrived))
	get_tree().change_scene_to_file(BATTLE_SCENE)

func _not_now() -> void: # the craft waits over the site; send it home with Return
	state.clock.paused = false

func _send(craft_id: int) -> void:
	if state.sites.is_empty():
		_status.text = "No site to send it to."
		return
	state.send_craft(craft_id, "site", int(state.sites[0].id))
	state.clock.paused = false
	_refresh_crafts()

func _recall(craft_id: int) -> void:
	var c: Dictionary = state.find(state.crafts, craft_id)
	if not c.is_empty() and c.status != "home":
		c.status = "back"
		state.clock.paused = false
	_refresh_crafts()

# ---- the panel ----

func _build_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var panel := PanelContainer.new()
	panel.anchor_left = 1.0
	panel.anchor_right = 1.0
	panel.offset_left = -260.0
	panel.offset_top = 10.0
	panel.offset_right = -10.0
	layer.add_child(panel)
	var box := VBoxContainer.new()
	panel.add_child(box)
	_time_label = Label.new()
	box.add_child(_time_label)
	_funds_label = Label.new()
	box.add_child(_funds_label)
	var speeds := GridContainer.new()
	speeds.columns = 3
	box.add_child(speeds)
	for i in GeoClock.SPEEDS.size():
		var b := Button.new()
		b.text = GeoClock.SPEEDS[i][0]
		b.toggle_mode = true
		b.button_pressed = i == state.clock.speed
		b.focus_mode = Control.FOCUS_NONE
		b.pressed.connect(_set_speed.bind(i))
		speeds.add_child(b)
		_speed_buttons.append(b)
	var pause := Button.new()
	pause.text = "Pause"
	pause.focus_mode = Control.FOCUS_NONE
	pause.pressed.connect(func(): state.clock.paused = not state.clock.paused)
	box.add_child(pause)
	box.add_child(HSeparator.new())
	_craft_box = VBoxContainer.new()
	box.add_child(_craft_box)
	box.add_child(HSeparator.new())
	for entry in [["Bases", _to_base], ["Save", _save], ["Load", _load], ["Main menu", _to_menu]]:
		var b := Button.new()
		b.text = entry[0]
		b.focus_mode = Control.FOCUS_NONE
		b.pressed.connect(entry[1])
		box.add_child(b)
	_status = Label.new()
	_status.position = Vector2(12, 10)
	layer.add_child(_status)
	_log = Label.new()
	_log.anchor_top = 1.0
	_log.anchor_bottom = 1.0
	_log.offset_top = -110.0
	_log.offset_left = 12.0
	layer.add_child(_log)
	_ask = ConfirmationDialog.new()
	_ask.title = "Mission"
	_ask.ok_button_text = "Begin"
	_ask.cancel_button_text = "Not now"
	_ask.confirmed.connect(_begin_battle)
	_ask.canceled.connect(_not_now)
	layer.add_child(_ask)

func _set_speed(i: int) -> void:
	state.clock.speed = i
	state.clock.paused = false
	for j in _speed_buttons.size():
		_speed_buttons[j].button_pressed = j == i

func _refresh_crafts() -> void:
	_list_sig = ",".join(state.crafts.map(func(cr): return cr.status))
	for c in _craft_box.get_children():
		c.queue_free()
	for cr in state.crafts:
		var row := HBoxContainer.new()
		var name := Label.new()
		name.text = "%s (%s)" % [cr.name, cr.status]
		name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(name)
		var b := Button.new()
		b.focus_mode = Control.FOCUS_NONE
		if cr.status == "home":
			b.text = "Launch"
			b.pressed.connect(_send.bind(int(cr.id)))
		else:
			b.text = "Return"
			b.pressed.connect(_recall.bind(int(cr.id)))
		row.add_child(b)
		_craft_box.add_child(row)

## The base screens (basescape/), for the first base; their buttons lead back here.
func _to_base() -> void:
	if state.bases.is_empty():
		return
	if not Engine.has_meta("tftd_base_id"):
		Engine.set_meta("tftd_base_id", int(state.bases[0].id))
	get_tree().change_scene_to_file(BASE_SCENE)

func _save() -> void:
	_status.text = "Saved." if state.save("slot1") else "Could not save."

func _load() -> void:
	var s = GeoState.load_slot("slot1")
	if s == null:
		_status.text = "No saved game."
		return
	state = s
	Engine.set_meta("tftd_geo_state", state)
	_refresh_crafts()
	_status.text = "Loaded."

func _to_menu() -> void:
	get_tree().change_scene_to_file(MENU_SCENE)

static func _thousands(n: int) -> String:
	var s := str(absi(n))
	var out := ""
	while s.length() > 3:
		out = "," + s.right(3) + out
		s = s.left(s.length() - 3)
	return ("-" if n < 0 else "") + s + out
