extends Node3D
## The Geoscape: the globe drawn from the player's own game files, the clock running at the game's six speeds, the
## bases, craft, alien subs and battle sites on it, and the way from a craft reaching a site into the battle and back.
## The state (geo_state.gd) lives on in Engine's metadata while a battle is fought, so the Geoscape picks it up again
## when the battle scene hands back its result.

const Prefs := preload("res://geoscape/preferences.gd")
const GeoState := preload("res://geoscape/geo_state.gd")
const GeoClock := preload("res://geoscape/geo_clock.gd")
const GeoMath := preload("res://geoscape/geo_math.gd")
const GLOBE_SHADER := preload("res://geoscape/globe.gdshader")
const GeoArt := preload("res://geoscape/geo_art.gd")
const KitScreen := preload("res://geoscape/kit_screen.gd")
const Kit := preload("res://basescape/ui_kit.gd")
const GeoMusic := preload("res://geoscape/geo_music.gd")
const UiClick := preload("res://scripts/ui_click.gd")
const ExitGuard := preload("res://scripts/exit_guard.gd")
static var TFTD_ROOT: String = preload("res://scripts/game_data.gd").root()
const BATTLE_SCENE := "res://scenes/battle.tscn"
const MENU_SCENE := "res://geoscape/main_menu.tscn"
const BASE_SCENE := "res://basescape/basescape.tscn"
const INTERCEPTION_SCENE := "res://interception/interception.tscn"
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
var _drag_button := MOUSE_BUTTON_NONE
var _drag_from := Vector2.ZERO
var _drag_point := Vector3.ZERO
var _dragged := false
var _marks := {} # "kind:id" -> Node3D
var _panel: Control # kit_screen.gd: the panel at the right, as the base screens draw their buttons
var _dialog: Control # kit_screen.gd over everything while a window is open
var _panel_art: RefCounted # geo_art.gd: the deep behind the globe
var _arrived: Dictionary = {}
var _contacts: Array = []
var _panel_dirty := true
var _music: AudioStreamPlayer # geo_music.gd
var picking := false # Build New Base: a site for the new base to be clicked on the globe
var _bar: Control # kit_screen.gd: the bar over the globe while a site is picked, "SELECT SITE FOR NEW BASE"
var _site := Vector2(NAN, NAN) # the site clicked, its cost being asked
var _site_mark: Node3D # where the base would go, under the mouse while picking
var _hover_at := Vector2(NAN, NAN) # the mouse and the camera when the mark was last placed
var _hover_cam := Transform3D()
var _leaving := false # a scene change asked for
var _news: Array = [] # the popups waiting their turn (research and production news), kept in Engine's "tftd_geo_news"

func _ready() -> void:
	state = Engine.get_meta("tftd_geo_state") if Engine.has_meta("tftd_geo_state") else GeoState.new_game()
	Engine.set_meta("tftd_geo_state", state)
	ExitGuard.ensure(get_tree()) # the state kept in Engine's metadata let go before GDScript shuts down on quitting
	_build_world()
	_build_hud()
	if Engine.has_meta("tftd_mission_result"): # back from a battle
		var result: Dictionary = Engine.get_meta("tftd_mission_result")
		Engine.remove_meta("tftd_mission_result")
		state.apply_result(result)
		_checkpoint()
		if result.has("report") and not result.get("shown",false):_news.append({"what":"debrief","data":result.report})
		for start in range(0,state.service_news.size(),5):
			_news.append({"what":"service","names":state.service_news.slice(start,start+5)})
		var recovered := []
		if state.containment_shortfall>0:
			recovered.append("No containment space for %d live aliens." % state.containment_shortfall)
		for key in state.recovery:
			recovered.append("%d × %s" % [state.recovery[key],key])
		if not recovered.is_empty():
			_news.append({"what":"salvage","names":recovered})
	state.clock.paused = state.strategy.has("ending")
	_music = GeoMusic.shared(get_tree()) # the one player, going on from the base screens and into them
	_geo_music()
	var b: Dictionary = state.bases[0] if not state.bases.is_empty() else {"lat": 0.0, "lon": 0.0}
	_look_at(b.lat, b.lon)
	if state.strategy.get("placing",false) or Engine.get_meta("tftd_new_base",false): # Build New Base, from the base screens
		_begin_new_base()
	# news not yet shown when the Geoscape was left (Allocate Research, a battle) go on being shown on coming back
	var kept: Dictionary = Engine.get_meta("tftd_geo_news", {})
	if kept.get("of") == state:
		_news = kept.queue + _news
	Engine.set_meta("tftd_geo_news", {"of": state, "queue": _news})
	if Engine.has_meta("tftd_interception_result"): # back from an interception
		_back_from_interception()
	if Engine.has_meta("tftd_contact_reports"):
		var reports:Array=Engine.get_meta("tftd_contact_reports")
		Engine.remove_meta("tftd_contact_reports")
		for report in reports:
			_news.append({"what":"service","title":"Interception report","names":report})
		if state.iron_slot():_checkpoint()
	_next_news.call_deferred()

# ---- the globe ----

func _build_world() -> void:
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_CANVAS # the backdrop of GEOBORD.SCR, behind the globe
	env.environment.background_canvas_max_layer = -1
	add_child(env)
	world = TftdGeoWorld.new()
	state.sea_map = world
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
	# The globe in the middle of what the panel leaves free on the left.
	var vp := get_viewport().get_visible_rect().size
	var panel_w := 64.0 * vp.y / 200.0
	_cam.h_offset = panel_w * _dist * tan(deg_to_rad(_cam.fov) / 2.0) / vp.y

## The point of the globe under a point of the screen, (lat, lon); x is NAN if the globe is not there.
func pick(screen: Vector2) -> Vector2:
	var point := _surface_point(screen)
	return GeoMath.to_lat_lon(point) if point != Vector3.ZERO else Vector2(NAN, NAN)

func _surface_point(screen: Vector2) -> Vector3:
	var o := _cam.project_ray_origin(screen)
	var d := _cam.project_ray_normal(screen)
	var b := o.dot(d)
	var c := o.length_squared() - 1.0
	var disc := b * b - c
	if disc < 0.0:
		return Vector3.ZERO
	return (o + d * (-b - sqrt(disc))).normalized()

## Keep the grabbed place under the pointer. The camera offset for the panel turns with
## the globe, so in camera axes the hit depends only on screen position and distance.
func _pin(screen: Vector2, point: Vector3) -> bool:
	if point == Vector3.ZERO:
		return false
	var hit := _surface_point(screen)
	if hit == Vector3.ZERO:
		return false
	var local := _cam.global_basis.inverse() * hit
	var span := Vector2(local.y, local.z).length()
	if span < 0.00001:
		return false
	# Solve latitude first. Of the two rotations, take the one nearest the current pitch.
	var pitch := deg_to_rad(_pitch)
	var a := asin(clampf(point.y / span, -1.0, 1.0))
	var phase := atan2(local.y, local.z)
	var first := wrapf(a - phase - pitch, -PI, PI)
	var second := wrapf(PI - a - phase - pitch, -PI, PI)
	var change := first if absf(first) <= absf(second) else second
	var next := clampf(pitch + change, deg_to_rad(-85.0), deg_to_rad(85.0))
	var z := local.z * cos(next) - local.y * sin(next)
	var yaw := atan2(point.x, point.z) - atan2(local.x, z)
	if absf(wrapf(yaw - deg_to_rad(_yaw), -PI, PI)) > PI / 2.0:
		return false # avoid flipping across a pole
	_pitch = rad_to_deg(next)
	_yaw = wrapf(rad_to_deg(yaw), 0.0, 360.0)
	_place_camera()
	return true

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		_drag_button = MOUSE_BUTTON_NONE

func _over_map(screen: Vector2) -> bool:
	return get_viewport().get_visible_rect().has_point(screen) and not _panel._has_point(screen) \
		and not (_bar.visible and _bar.get_global_rect().has_point(screen))

func _pointer(event: InputEventMouse) -> void:
	if _dialog.visible or _leaving or not _over_map(event.position):
		_drag_button = MOUSE_BUTTON_NONE
		return
	if event is InputEventMouseButton:
		var key: MouseButton = event.button_index
		if key == MOUSE_BUTTON_WHEEL_UP or key == MOUSE_BUTTON_WHEEL_DOWN:
			if event.pressed:
				var point := _surface_point(event.position)
				var steps := absf(event.factor) if event.factor != 0.0 else 1.0
				var previous := _dist
				_zoom(pow(0.9, steps if key == MOUSE_BUTTON_WHEEL_UP else -steps))
				if _dist != previous:
					_pin(event.position, point)
				if _drag_button != MOUSE_BUTTON_NONE:
					_dragged = true
					_drag_point = _surface_point(event.position)
		elif key == MOUSE_BUTTON_LEFT or key == MOUSE_BUTTON_MIDDLE:
			if event.pressed:
				if _drag_button != MOUSE_BUTTON_NONE:
					# A release over a GUI control can be consumed before _unhandled_input.
					var held := MOUSE_BUTTON_MASK_LEFT if _drag_button == MOUSE_BUTTON_LEFT else MOUSE_BUTTON_MASK_MIDDLE
					if key != _drag_button and event.button_mask & held:
						return
				_drag_button = key
				_drag_from = event.position
				_drag_point = _surface_point(_drag_from)
				_dragged = false
			elif key == _drag_button:
				_drag_button = MOUSE_BUTTON_NONE
				if key == MOUSE_BUTTON_LEFT and not _dragged and _drag_from.distance_to(event.position) <= 4.0:
					_clicked(event.position)
	elif event is InputEventMouseMotion and _drag_button != MOUSE_BUTTON_NONE:
		var mask := MOUSE_BUTTON_MASK_LEFT if _drag_button == MOUSE_BUTTON_LEFT else MOUSE_BUTTON_MASK_MIDDLE
		if not (event.button_mask & mask):
			_drag_button = MOUSE_BUTTON_NONE # e.g. the panel consumed the release
			return
		if not _dragged and _drag_from.distance_to(event.position) <= 4.0:
			return
		_dragged = true
		if not _pin(event.position, _drag_point):
			# Keep turning through empty space, even when the initial press missed the sphere.
			var scale := rad_to_deg(2.0 * tan(deg_to_rad(_cam.fov) / 2.0) * (_dist - 1.0))
			var turn: Vector2 = event.relative * scale / get_viewport().get_visible_rect().size.y
			_turn(-turn.x, turn.y)
			_drag_point = _surface_point(event.position)

func _desk(which: String) -> void:
	if has_node("CampaignDesk"): return
	_drag_button = MOUSE_BUTTON_NONE
	preload("res://geoscape/campaign_desk.gd").new().open(self,which)

func _unhandled_input(event: InputEvent) -> void:
	if has_node("CampaignDesk"): return
	if not picking and not _dialog.visible and event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_SPACE: state.clock.paused = not state.clock.paused
			KEY_ESCAPE: _on_panel("options")
			KEY_B: _desk("operations")
			KEY_G: _desk("graphs")
			KEY_M: _desk("missions")
			_: return
		get_viewport().set_input_as_handled()
		return
	if picking:
		var esc: bool = event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_ESCAPE
		if _dialog.visible: # Esc on the cost or a refusal is its last choice: Cancel, or OK
			if esc:
				get_viewport().set_input_as_handled()
				_on_dialog(_dialog.button_ids().back())
				return
		elif esc or (event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT):
			get_viewport().set_input_as_handled()
			cancel_new_base()
			return
		elif event is InputEventMouseMotion:
			_hover_site(event.position)
	if event is InputEventMouse:
		_pointer(event)

func _clicked(screen: Vector2) -> void: # where on Earth: the new base's site, else only told in the log
	var p := pick(screen)
	if is_nan(p.x):
		return
	if picking:
		pick_site(p.x, p.y)
		return
	if _dialog.visible: return
	var best := 22.
	var chosen := ""
	for k in _marks:
		var node: Node3D = _marks[k]
		if not node.visible or node.position.dot(_cam.global_position)<.99: continue
		var dist := _cam.unproject_position(node.global_position).distance_to(screen)
		if dist < best:
			best = dist
			chosen = k
	if chosen.is_empty(): return
	var id := int(chosen.get_slice(":",1))
	match chosen.get_slice(":",0):
		"base": _allocate(id,"")
		"craft":
			var cr: Dictionary = state.find(state.crafts,id)
			if not cr.is_empty():
				_window([cr.name,cr.status.capitalize()], [["Recall",_recall.bind(id)],["Close",func(): pass]])
		"site","uso":
			var site := chosen.begins_with("site")
			var choices := []
			for cr in state.crafts:
				if not BaseOps.ready(cr): continue
				if site:
					if int(GeoState.CRAFT_TYPES.get(cr.type,{}).get("soldiers",0))<1: continue
					if BaseOps.crew_of(state,cr).is_empty(): continue
				elif cr.get("weapons",[]).is_empty(): continue
				choices.append([cr.name,_send.bind(cr.id,id) if site else _chase.bind(cr.id,id)])
			choices.append(["Cancel",func(): pass])
			_window(["Dispatch a submarine" if choices.size()>1 else "No available submarine"],choices)

func _process(delta: float) -> void:
	if has_node("CampaignDesk"): return
	var keys := Vector2(Input.get_axis("ui_left", "ui_right"), Input.get_axis("ui_down", "ui_up"))
	if keys != Vector2.ZERO:
		_yaw += keys.x * delta * 60.0
		_pitch = clampf(_pitch + keys.y * delta * 60.0, -85.0, 85.0)
		_place_camera()
	var moved := _run_clock(state.clock.ticks(delta))
	var c: Dictionary = state.clock.now()
	var sun: Vector2 = GeoMath.subsolar(c.hour * 3600 + c.minute * 60 + c.second, c.day_of_year)
	_globe_mat.set_shader_parameter("sun_dir", GeoMath.to_vector(sun.x, sun.y))
	_update_marks()
	if picking and not _dialog.visible: # the mark under the mouse, wherever the globe has turned or the mouse gone
		var at := get_viewport().get_mouse_position()
		if at != _hover_at or _cam.global_transform != _hover_cam:
			_hover_at = at
			_hover_cam = _cam.global_transform
			_hover_site(at)
	if moved > 0 or _panel_dirty:
		_panel_dirty = false
		_panel.redraw()

## Moves the clock on by the ticks owed, never past an hour's end in one piece, so that the news of the hour
## (the workshops) and of midnight (the labs) come at their moment. As in the game, time stops there: the first
## piece that brings a craft to its target or news ends the moving, and the rest of the time owed is dropped.
## Returns the game seconds moved.
func _run_clock(ticks: int) -> int:
	var moved := 0
	for i in ticks:
		var left: int = GeoClock.SPEEDS[state.clock.speed][1]
		while left > 0:
			var interval:=600 if state.strategy.get("classic",false) else 3600
			var piece := mini(left, interval - state.clock.seconds % interval)
			left -= piece
			state.clock.seconds += piece
			moved += piece
			if state.clock.seconds % 86400 == 0 and Prefs.value("pause_day",false):
				state.clock.paused = true
			var arrived: Array = state.move(piece)
			# One dialog at a time. Other eligible fighters at this contact join the same battle.
			if not arrived.is_empty():
				_contacts.clear()
				var first: Dictionary = arrived[0]
				var group: Array = []
				if first.target.kind == "uso":
					group = state.interceptors_at(first.target.id)
					if not group.is_empty(): first = group[0]
				for craft in arrived:
					if first.target.kind=="uso" and craft.target.kind=="uso" and craft.target.id not in _contacts and _contacts.size()<4:
						if not state.interceptors_at(craft.target.id).is_empty():_contacts.append(craft.target.id)
				for craft in arrived:
					if craft != first and craft not in group: craft.status = "out"
				_arrive(first)
			var told: Array = BaseOps.advance(state, piece) # facilities built, research at midnight, the workshops by the hour
			if state.strategy.get("classic",false) and state.clock.seconds%600==0:
				told.append_array(GeoState.Strategy.ocean_tick(state,state.clock.seconds))
			if state.clock.seconds%86400==0 or (state.iron_slot() and state.clock.seconds%3600==0):
				_checkpoint()
			news(told)
			if not arrived.is_empty() or not told.is_empty() or state.clock.paused:
				state.clock.drop()
				return moved
	return moved

# ---- what is on the globe ----

func _update_marks() -> void:
	var seen := {}
	for b in state.bases:
		if state.strategy.get("placing",false):continue
		_mark("base", b.id, b.name, b.lat, b.lon, seen)
	for cr in state.crafts:
		if cr.status != "home":
			_mark("craft", cr.id, cr.name, cr.lat, cr.lon, seen)
	for u in state.usos:
		if u.get("detected",true): _mark("uso", u.id, "USO %d" % u.id, u.lat, u.lon, seen)
	for s in state.sites:
		_mark("site", s.id, site_name(s)+" %d" % s.id, s.lat, s.lon, seen)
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
	for child in node.get_children():
		if child is Label3D: child.visible=bool(Prefs.value("labels",true))
	var v := GeoMath.to_vector(lat, lon)
	node.position = v * 1.004
	node.basis = Basis.looking_at(v, Vector3.UP if absf(v.y) < 0.99 else Vector3.FORWARD) # upright on the globe

# ---- craft and battles ----


func _geo_music() -> void:
	_music.play_set(GeoMusic.FIRST_MONTH if state.clock.seconds < 30 * 86400 else GeoMusic.GEOSCAPE)

func _arrive(craft: Dictionary) -> void:
	state.clock.paused = true
	_arrived = craft
	if craft.target.get("kind", "") == "uso":
		_engage(craft)
		return
	var site: Dictionary = state.find(state.sites, int(craft.target.get("id", -1)))
	var where := site_name(site).to_lower()
	state.add_log("%s has reached the %s." % [craft.name, where])
	_window(["%s has reached" % craft.name, "the %s." % where, "", "Begin the mission?"],
		[["Begin", _begin_battle], ["Not now", _not_now]])

func confirm_final(cr:Dictionary)->void:
	state.clock.paused=true
	_window(["T’leth • Final assault",cr.name,"Three stages. No return.","Launch the expedition?"],
		[["Launch",_launch_final.bind(cr)],["Cancel",_not_now]])

func _launch_final(cr:Dictionary)->void:
	var plan:Dictionary=state.start_final(cr)
	if plan.is_empty():return
	Engine.set_meta("tftd_geo_state",state)
	Engine.set_meta("tftd_mission",plan)
	_go(BATTLE_SCENE)

func _defend(id:int) -> void:
	var site:Dictionary=state.find(state.sites,id)
	if site.is_empty():return
	var mission:Dictionary=state.defense_mission(site)
	if mission.is_empty():return
	Engine.set_meta("tftd_geo_state",state)
	Engine.set_meta("tftd_mission",mission)
	_go(BATTLE_SCENE)

func _begin_battle() -> void:
	if _arrived.is_empty():
		return
	Engine.set_meta("tftd_geo_state", state)
	Engine.set_meta("tftd_mission", state.mission_for(_arrived))
	_go(BATTLE_SCENE)

func _not_now() -> void: # the craft waits over the site; Intercept sends it home
	state.clock.paused = false

## Intercept: a craft at base goes to a site or after an alien sub; one that is out is called home.
func _intercept() -> void:
	var rows := []
	for cr in state.crafts:
		var id := int(cr.id)
		if BaseOps.ready(cr):
			if int(GeoState.CRAFT_TYPES.get(cr.type, {}).get("soldiers", 0)) > 0 and not BaseOps.crew_of(state,cr).is_empty(): # a transport, to a battle site
				for k in state.sites.size():
					var site: Dictionary = state.sites[k]
					if site.kind=="defense":continue
					var sid := int(site.id)
					var where := site_name(site).to_lower()
					rows.append(["%s to %s %d" % [cr.name, where, sid],
						func(): _send(id, sid)])
			for u in state.usos:
				if not u.get("detected",true) or cr.get("weapons",[]).is_empty(): continue
				var uid := int(u.id)
				rows.append(["%s to USO %d" % [cr.name,uid], func(): _chase(id, uid)])
		elif cr.status != "home":
			rows.append(["Recall %s" % cr.name, func(): _recall(id)])
	if rows.size()>6 or state.crafts.any(func(cr): return cr.status=="there"):
		_desk("missions")
		return
	if rows.is_empty():
		_desk("missions")
		return
	rows.append(["Mission control",_desk.bind("missions")])
	rows.append(["Cancel", func(): pass])
	_window(["Launch Interception"], rows)

func _chase(craft_id: int, uso_id: int) -> void:
	state.send_craft(craft_id, "uso", uso_id)
	state.clock.paused = false

## A craft has caught up with an alien sub: the interception music, and the choice to attack or not. An attack is
## the 3D interception (interception/), with every armed craft over the sub (up to 4); a craft with no weapons can
## only break off.
func _engage(craft: Dictionary) -> void:
	_music.play_set(GeoMusic.INTERCEPTION)
	state.add_log("%s is in range of the USO." % craft.name)
	var uso_id := int(craft.target.get("id", -1))
	var reason: String = state.engagement_block(craft, state.find(state.usos, uso_id))
	if not reason.is_empty():
		var options := [["Disengage", func(): _break_off(craft, "%s breaks off." % craft.name)]]
		if not craft.get("weapons", []).is_empty() and not state.find(state.usos, uso_id).is_empty():
			options.push_front(["Keep tracking", func():
				craft.status = "out"
				craft.shadowing = true
				_after_fight()])
		_window([craft.name, reason], options)
		return
	var options:=[["Attack",func():_attack(craft)],["Disengage",func():_break_off(craft,"%s breaks off."%craft.name)]]
	if _contacts.size()>1 and uso_id in _contacts:
		options.insert(1,["Engage all %d contacts"%_contacts.size(),_attack_all])
	_window(["%s is in range" % craft.name, "of the alien sub.", "", "Engage?"],options)

func _attack_all() -> void:
	var orders:=[]
	for id in _contacts:
		var sub:Dictionary=state.find(state.usos,id)
		if sub.is_empty():continue
		var pending:=[]
		for craft in state.crafts:
			if craft.status=="out" and craft.target.get("kind")=="uso" and craft.target.id==id and craft.get("arrival_time",-1)==state.clock.seconds:
				craft.status="there"
				pending.append(craft)
		var group:Array=state.interceptors_at(id)
		for craft in pending:
			if craft not in group:craft.status="out"
		if group.is_empty():continue
		var setup:Dictionary=state.interception_for(id,group)
		setup.seed+=int(id)
		orders.append(setup)
		for fighter in group:state.add_log("%s engages USO %d."%[fighter.name,id])
	if orders.is_empty():
		_after_fight()
		return
	Engine.set_meta("tftd_contact_orders",orders)
	_go("res://interception/contacts.tscn")

## Into the interception: its setting in Engine's "tftd_interception" (geo_state.gd interception_for), the fight it is
## kept in "tftd_interception_of" so only its result is taken back.
func _attack(craft: Dictionary) -> void:
	var uso_id := int(craft.target.get("id", -1))
	var fighters: Array = state.interceptors_at(uso_id)
	if craft not in fighters:
		_break_off(craft, "%s breaks off." % craft.name)
		return
	state.add_log("%s attacks the USO." % ", ".join(fighters.map(func(c): return str(c.name))))
	Engine.set_meta("tftd_geo_state", state)
	Engine.set_meta("tftd_interception", state.interception_for(uso_id, fighters))
	Engine.set_meta("tftd_interception_of", {"of": state, "uso_id": uso_id})
	# the fight takes some seconds to set up (the sub from its battle map, the models): say so before it starts
	_leaving = true
	_window(["Engaging the alien sub...", "", "Interception under way."], [])
	await get_tree().process_frame
	await get_tree().process_frame
	_go(INTERCEPTION_SCENE)

## Back from an interception: its result applied (geo_state.gd apply_interception) and told; the clock waits on the
## window. A result from a fight this game did not start (the interception's demo) is dropped.
func _back_from_interception() -> void:
	var result: Dictionary = Engine.get_meta("tftd_interception_result")
	Engine.remove_meta("tftd_interception_result")
	var of: Dictionary = Engine.get_meta("tftd_interception_of", {})
	if Engine.has_meta("tftd_interception_of"):
		Engine.remove_meta("tftd_interception_of")
	if of.get("of") != state or int(of.get("uso_id", -1)) != int(result.get("uso_id", -2)):
		return
	var lines: Array = state.apply_interception(result)
	if state.iron_slot():_checkpoint()
	_panel_dirty = true
	if lines.is_empty():
		return
	state.clock.paused = true
	_notice(lines, [["OK", _after_fight]])

func _break_off(craft: Dictionary, text: String) -> void:
	# Other fighters sharing this prompt still need their own orders if we disengage.
	if craft.target.get("kind") == "uso":
		for other in state.interceptors_at(craft.target.id):
			if other != craft: other.status = "out"
	craft.erase("shadowing")
	craft.target = {}
	craft.status = "back"
	state.add_log(text)
	_notice([text], [["OK", _after_fight]])

func _after_fight() -> void:
	state.clock.paused = false
	_geo_music()

func _send(craft_id: int, site_id: int) -> void:
	state.send_craft(craft_id, "site", site_id)
	state.clock.paused = false

func _recall(craft_id: int) -> void:
	var c: Dictionary = state.find(state.crafts, craft_id)
	if not c.is_empty() and c.status != "home":
		c.status = "back"
		state.clock.paused = false

# ---- Build New Base ----

const BAR := Rect2i(0, 0, 256, 28) # the game's bar over the globe, "SELECT SITE FOR NEW BASE" and Cancel

## Build New Base, asked on the base screens (Engine's "tftd_new_base"): the clock stops, the panel's buttons rest, and
## the bar asks for a site on the globe; a click there is refused on land or wherever the game refuses a base (its
## message shown), else the cost and the area are shown to be confirmed. Cancel, Esc or the right button go back to
## the base screens.
func _begin_new_base() -> void:
	picking = true
	state.clock.paused = true
	_bar.visible = true
	_bar.redraw()
	_panel_dirty = true

## A site clicked while picking (lat north, lon east 0..360, as GeoMath and the base rules both have them).
func pick_site(lat: float, lon: float) -> void:
	var why := site_refused(lat, lon)
	_mark_site(lat, lon, why == "") # the mark stays on the site while the window is up
	if why != "":
		_window([why], [["OK", func(): pass]])
		return
	_site = Vector2(lat, fposmod(lon, 360.0))
	_window(["FIRST BASE" if state.strategy.get("placing",false) else "COST> %s" % Kit.money(BaseOps.base_cost(lat, lon)), "AREA> %s" % BaseOps.region_at(lat, lon)],
		[["OK", confirm_new_base], ["Cancel", func(): _site = Vector2(NAN, NAN)]])

## Why no base may go here ("" if it may): land, then whatever the base rules refuse (no sea region, the money, the
## number of bases).
func site_refused(lat: float, lon: float) -> String:
	if world and world.get_polygon_count() > 0 and world.get_texture_at(lat, lon) < 0:
		return "BASE CANNOT BE BUILT HERE"
	return BaseOps.why_not_found(state, lat, lon)

## OK on the cost: the base founded (paid for), and the base screens to it, which ask its name and its air lock's spot.
func confirm_new_base() -> void:
	if is_nan(_site.x):
		return
	var base:Dictionary
	if state.strategy.get("placing",false):
		state.place_first_base(_site.x,_site.y)
		_checkpoint()
		base=state.bases[0]
	else:
		base=BaseOps.found_base(state,"",_site.x,_site.y)
	if base.is_empty():
		_window([BaseOps.why_not_found(state, _site.x, _site.y)], [["OK", func(): pass]])
		return
	_end_new_base()
	Engine.set_meta("tftd_base_id", int(base.id))
	Engine.set_meta("tftd_geo_state", state)
	_go(BASE_SCENE)

## Cancel: back to the base screens, to the base they showed.
func cancel_new_base() -> void:
	_end_new_base()
	if state.strategy.get("placing",false):
		_to_menu()
		return
	_go(BASE_SCENE)

func _end_new_base() -> void:
	picking = false
	_site = Vector2(NAN, NAN)
	if Engine.has_meta("tftd_new_base"):
		Engine.remove_meta("tftd_new_base")
	_bar.visible = false
	if _site_mark:
		_site_mark.visible = false

## Where the base would go, under the mouse while picking: a mark on the globe, green at sea, red where refused.
func _hover_site(screen: Vector2) -> void:
	var p := pick(screen)
	if is_nan(p.x):
		if _site_mark:
			_site_mark.visible = false
		return
	_mark_site(p.x, p.y, site_refused(p.x, p.y) == "")

func _mark_site(lat: float, lon: float, ok: bool) -> void:
	if _site_mark == null:
		_site_mark = MeshInstance3D.new()
		var ring := TorusMesh.new()
		ring.inner_radius = 0.018
		ring.outer_radius = 0.026
		ring.rings = 24
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		ring.material = mat
		_site_mark.mesh = ring
		add_child(_site_mark)
	var v := GeoMath.to_vector(lat, lon)
	_site_mark.visible = true
	_site_mark.position = v * 1.004
	_site_mark.basis = Basis.looking_at(v, Vector3.UP if absf(v.y) < 0.99 else Vector3.FORWARD) \
		* Basis(Vector3.RIGHT, PI / 2.0) # the ring's axis along the globe's up there: lying flat on the sea
	(_site_mark.mesh.material as StandardMaterial3D).albedo_color = MARK_COLOURS.base if ok else MARK_COLOURS.uso

func _on_resized() -> void:
	_drag_button = MOUSE_BUTTON_NONE
	_place_camera()
	_place_bar()

## The bar at the top left of the window, at the panel's scale (as tall as the window is 200 of the game's pixels),
## smaller only if the panel leaves it less room than that: never under the panel, at any shape of window.
func _place_bar() -> void:
	var vp := get_viewport().get_visible_rect().size
	var s := minf(vp.x / 64.0, vp.y / 200.0) # the panel's scale (kit_screen.gd: as it fits)
	var free := maxf(vp.x - 64.0 * s, 1.0)
	s = minf(s, free / BAR.size.x)
	_bar.position = Vector2.ZERO
	_bar.size = Vector2(BAR.size) * s
	_bar.redraw()

# ---- the panel ----

## The panel: the right 64 x 200 of the game's screen, against the right of the window and as tall as it, drawn as the
## base screens draw their buttons (basescape/ui_kit.gd, crisp at the window's size, in the Geoscape's palette): the
## game's buttons where the game has them (as OpenXcom places them), the funds, the clock and the date in the box
## between, the time speeds, and GEOBORD.SCR's own picture of the globe's turn and zoom buttons at the bottom.
const PANEL_BUTTONS := [["intercept", "INTERCEPT"], ["bases", "BASES"], ["graphs", "GRAPHS"],
	["ufopaedia", "UFOPAEDIA"], ["options", "OPTIONS"], ["funding", "FUNDING"]]
const PANEL_ART_Y := 154 # GEOBORD.SCR's picture of the turn and zoom buttons, from here down
const SPEED_PX := 7.0 # the speeds' letters, a little smaller than Kit's 8 so that "30 Mins" clears its 31-wide button

func _build_hud() -> void:
	_panel_art = GeoArt.new()
	var back := CanvasLayer.new() # behind the globe: the rest of GEOBORD.SCR, the deep
	back.layer = -1
	add_child(back)
	var deep := TextureRect.new()
	deep.texture = ImageTexture.create_from_image(_panel_art.to_image(_panel_art.screen("GEOBORD.SCR"), false,
		Rect2i(0, 0, 256, 200)))
	deep.set_anchors_preset(Control.PRESET_FULL_RECT)
	deep.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	deep.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	deep.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	back.add_child(deep)
	var layer := CanvasLayer.new()
	add_child(layer)
	_panel = KitScreen.new(Rect2i(256, 0, 64, 200))
	_panel.align_right = true
	_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	_panel.paint = _paint_panel
	for i in PANEL_BUTTONS.size():
		_panel.add_button(PANEL_BUTTONS[i][0], Rect2i(257, i * 12, 63, 11), PANEL_BUTTONS[i][1])
	for i in GeoClock.SPEEDS.size():
		_panel.add_button("speed%d" % i, Rect2i(257 + (i % 2) * 32, 112 + (i / 2) * 14, 31, 13),
			GeoClock.SPEEDS[i][0], SPEED_PX) # as the game writes them: "30 Mins" fits its button, "30 MINS" hardly
	_panel.add_button("left", Rect2i(259, 176, 12, 10))
	_panel.add_button("right", Rect2i(283, 176, 12, 10))
	_panel.add_button("up", Rect2i(271, 162, 13, 12))
	_panel.add_button("down", Rect2i(271, 187, 13, 12))
	_panel.add_button("zoom_in", Rect2i(295, 156, 23, 23))
	_panel.add_button("zoom_out", Rect2i(300, 182, 13, 17))
	_panel.pressed.connect(_on_panel)
	layer.add_child(_panel)
	_panel.set_lit("speed%d" % state.clock.speed, true)
	# The bar over the globe while a site for a new base is picked: the game's top left 256 x 28, at the panel's scale
	# and at the top left of what the panel leaves free (_place_bar), whatever the window's shape.
	_bar = KitScreen.new(BAR, Kit.PAL_GEOSCAPE, 4)
	_bar.set_anchors_preset(Control.PRESET_TOP_LEFT)
	_bar.paint = func(cv) -> void:
		Kit.window(cv, BAR.position.x, BAR.position.y, BAR.size.x, BAR.size.y, _bar.colour, "BACK13.SCR")
		Kit.text(cv, 8, 6, 180, 16, "SELECT SITE FOR NEW BASE", _bar.colour, true, 0, 1)
	_bar.add_button("cancel", Rect2i(186, 8, 54, 12), "CANCEL")
	_bar.clicks = true # a text button: the game's click
	_bar.pressed.connect(func(id: String) -> void:
		if id == "cancel":
			cancel_new_base())
	_bar.visible = false
	layer.add_child(_bar)
	_place_bar()
	get_viewport().size_changed.connect(_on_resized)
	_dialog = KitScreen.new(Rect2i(0, 0, Kit.W, Kit.H), Kit.PAL_GEOSCAPE, 4) # the windows' palette: BACK13's colours
	_dialog.clicks = true # its OK, Cancel and other text buttons click, as the game's windows' do
	_dialog.modal = true
	_dialog.set_anchors_preset(Control.PRESET_FULL_RECT)
	_dialog.visible = false
	_dialog.pressed.connect(_on_dialog)
	layer.add_child(_dialog)

func _paint_panel(cv) -> void:
	Kit.fill(cv, 256, 0, 64, PANEL_ART_Y, 0)
	Kit.picture(cv, "GEOBORD.SCR", 256, PANEL_ART_Y, 64, 200 - PANEL_ART_Y)
	var c: Dictionary = state.clock.now()
	Kit.button(cv, 257, 72, 63, 39, _panel.colour, "", true) # the readout's box, a plate pushed in
	# four lines a full 9 apart, so that letters and their edges do not run into the next line's
	var lines := [Kit.money(state.funds), "%02d:%02d:%02d" % [c.hour, c.minute, c.second], GeoClock.WEEKDAYS[c.weekday],
		"%d %s %d" % [c.day, GeoClock.MONTHS[c.month - 1].left(3), c.year]]
	for i in lines.size():
		Kit.text(cv, 257, 73.5 + i * 9, 63, 9, lines[i], _panel.colour, false, 1)

func _on_panel(id: String) -> void:
	if picking: # the panel's buttons do nothing while a site is picked, as the game's
		return
	if id.begins_with("speed"):
		var i := int(id.trim_prefix("speed"))
		for j in GeoClock.SPEEDS.size():
			_panel.set_lit("speed%d" % j, j == i)
		state.clock.speed = i
		state.clock.paused = false
		_panel_dirty = true
		return
	match id:
		"intercept": _intercept()
		"bases": _to_base()
		"graphs","ufopaedia","funding": _desk(id)
		"options": _window(["Game Options",GeoState.LEVELS[state.difficulty]],
			[["Save / Load",_desk.bind("records")],["Settings",_desk.bind("settings")],
			["Base Operations",_desk.bind("operations")],["Leave Campaign",_confirm_exit],["Cancel",func(): pass]])
		"left": _turn(-15.0, 0.0)
		"right": _turn(15.0, 0.0)
		"up": _turn(0.0, 15.0)
		"down": _turn(0.0, -15.0)
		"zoom_in": _zoom(0.8)
		"zoom_out": _zoom(1.25)
		_: return

func _confirm_exit() -> void:
	_window(["Leave this campaign?","Unsaved progress will be lost."],[["Main Menu",_to_menu],["Cancel",func(): pass]])

func _turn(yaw: float, pitch: float) -> void:
	_yaw += yaw
	_pitch = clampf(_pitch + pitch, -85.0, 85.0)
	_place_camera()

func _zoom(k: float) -> void:
	_dist = clampf(_dist * k, 1.35, 6.0)
	_place_camera()

# ---- windows ----

var _dialog_actions := {}

# Only acknowledgement windows can resume time. Preserve the normal OK
# callback (for example, restarting the Geoscape music after a fight).
func _notice(lines: Array, choices: Array) -> void:
	var buttons := choices.duplicate()
	var acknowledge: Callable = buttons[0][1]
	buttons.insert(1, ["OK - 5 secs", func():
		acknowledge.call()
		state.clock.drop()
		_on_panel("speed0")])
	_window(lines, buttons)

## A window in the game's look over the Geoscape: lines of text, then a button for each choice; the clock stops
## while it is open.
func _window(lines: Array, choices: Array) -> void:
	_drag_button = MOUSE_BUTTON_NONE
	var was_paused: bool = state.clock.paused
	state.clock.paused = true
	var h := 24 + lines.size() * 10 + choices.size() * 18
	var y0 := 100 - h / 2
	_dialog.paint = func(cv) -> void:
		Kit.window(cv, 32, y0, 256, h, _dialog.colour, "BACK13.SCR")
		for i in lines.size():
			Kit.text(cv, 32, y0 + 12 + i * 10, 256, 9, lines[i], _dialog.colour, false, 1)
	_dialog.clear_buttons()
	_dialog_actions.clear()
	for i in choices.size():
		var id := "c%d" % i
		_dialog.add_button(id, Rect2i(96, y0 + 16 + lines.size() * 10 + i * 18, 128, 15), choices[i][0])
		var act: Callable = choices[i][1]
		_dialog_actions[id] = func():
			state.clock.paused = was_paused # as it was before the window opened; the choice may start it
			act.call()
	_dialog.visible = true
	_dialog.redraw()
	UiClick.window_open(self) # the game's window opening (SAMPLE.CAT 98); its buttons click (_dialog.clicks)

func _on_dialog(id: String) -> void:
	_dialog.visible = false
	_panel_dirty = true
	if _dialog_actions.has(id):
		_dialog_actions[id].call()
	_next_news() # the next waiting popup, if the choice opened no window of its own

# ---- research and production news ----

const NEWS_LIST_MAX := 8 # names in a "We can now research" list before "and N more"
const NEWS_PRODUCE_MAX := 4 # productions in a "We can now produce" list, as the game's (and one facility)
const NEWS_TEXT_W := 232.0 # a line's width in the window, inside its frame

## The news Ops.advance tells (base_ops.gd), queued as the game's popups: for a research done, "Research Completed",
## then what may now be researched, then what may now be made; for a production ended, its message. They show one at
## a time, the clock stopped while one is open, and wait while another window is open or a site is being picked.
func news(items: Array) -> void:
	for e in items:
		match String(e.get("kind", "")):
			"base_raid","contact","budget","facility","arrivals": _news.append(e.merged({"what":e.kind}))
			"research":
				_news.append({"what": "queued" if e.get("queued",false) else "done", "topic": e.topic, "base":e.base})
				if not (e.get("can_research", []) as Array).is_empty():
					_news.append({"what": "research", "base": int(e.base), "names": e.can_research.duplicate()})
				var produce: Array = (e.get("can_produce", []) as Array).slice(0, NEWS_PRODUCE_MAX)
				var facilities: Array = e.get("facilities", [])
				if not produce.is_empty() or not facilities.is_empty():
					_news.append({"what": "produce", "base": int(e.base), "names": produce,
						"facility": facilities[0] if not facilities.is_empty() else ""})
			"production":
				_news.append({"what": "production", "base": int(e.base), "item": e.item, "why": e.get("why", "done")})
	_next_news()

## The first waiting popup, if no window is open and no site is being picked.
var _ending_played:=false
func _next_news() -> void:
	if has_node("Ending"):return
	if has_node("BaseRaid") or has_node("CampaignDesk") or _dialog.visible or picking or _leaving or not is_inside_tree():
		return
	if state.strategy.has("defeat"):
		state.strategy.ending="defeat"
		_news.clear()
	if state.strategy.has("ending") and _news.is_empty():
		state.clock.paused=true
		var won=state.strategy.ending=="victory"
		if not _ending_played:
			_ending_played=true
			var slides=preload("res://geoscape/ending.gd").new()
			slides.name="Ending"
			add_child(slides)
			_music.stream_paused=true
			slides.finished.connect(func():
				_music.stream_paused=false
				slides.name="FinishedSlides"
				_next_news.call_deferred())
			slides.start(TFTD_ROOT,won)
			return
		var ending=["T’LETH DESTROYED","The Sleeper is dead.","X-COM has saved Earth."] if won else ["PROJECT TERMINATED",state.strategy.get("defeat","The expedition to T’leth failed.")]
		_window(ending+["Final score %d"%state.score],[["Main menu",_to_menu]])
		return
	if _news.is_empty(): return
	var n: Dictionary = _news.pop_front()
	var base_id := int(n.get("base", -1))
	var ok := ["OK", func(): pass]
	match n.what:
		"base_raid":
			var b: Dictionary = state.find(state.bases, base_id)
			if b.is_empty():
				_next_news.call_deferred()
				return
			var raid := preload("res://interception/base_raid.gd").new()
			var prior_mode := process_mode
			var prior_pause: bool = state.clock.paused
			state.clock.paused = true
			process_mode = Node.PROCESS_MODE_DISABLED
			raid.process_mode = Node.PROCESS_MODE_ALWAYS
			raid.name = "BaseRaid"
			add_child(raid)
			raid.finished.connect(func():
				process_mode = prior_mode
				state.clock.paused = prior_pause
				remove_child(raid)
				raid.queue_free()
				_next_news.call_deferred(), CONNECT_ONE_SHOT)
			raid.begin(state, b, n)
		"arrivals":
			_notice(["Arrivals at %s" % n.location] + _list(n.names), [ok, ["View base",_allocate.bind(base_id,"")]])
		"debrief":
			var report:Dictionary=n.data
			_notice(["Mission debriefing","Aliens killed %d     Captured %d"%[report.kills,report.live],
				"Civilians saved %d     Lost %d"%[report.saved,report.dead],"Mission score %d"%report.points],[ok])
		"service":
			_notice([n.get("title","Personnel report")] + _list(n.names),[ok])
		"salvage":
			_notice(["Recovered at base"]+_list(n.names),[ok,["Research archive",_desk.bind("ufopaedia")]])
		"contact":
			var choices := [ok]
			var site:Dictionary=state.find(state.sites,int(n.target))
			if site.get("kind","")=="defense" and not state.defenders(site.base_id).is_empty():
				choices.append(["Defend",_defend.bind(site.id)])
			elif n.target>=0: choices.append(["Dispatch",_desk.bind("missions")])
			_notice([n.title]+_wrap(n.message.replace(" â€¢ "," - ")),choices)
		"budget":
			_notice([n.row.get("warning","Monthly report")+" - "+n.row.period,"X-COM %d   Aliens %d   Rating %+d" % [n.row.xcom,n.row.alien,n.row.rating],
				"Funding $%d" % n.row.income,"Upkeep $%d" % n.row.cost,"Balance $%d" % n.row.funds,
				"Next funding $%d (%+d)" % [n.row.next_income,n.row.change]],[ok,["Council report",_desk.bind("funding")]])
		"facility":
			_notice(["Construction complete",n.facility],[ok,["View base",_allocate.bind(base_id,"")]])
		"queued","done":
			_notice(["Research started" if n.what=="queued" else "Research Completed",""]+_wrap(n.topic),[ok,["Laboratory",_allocate.bind(base_id,"research")]])
		"research":
			_notice(["We can now research", ""] + _list(n.names),
				[ok, ["Allocate Research", func(): _allocate(base_id, "research")]])
		"produce":
			var names: Array = n.names.duplicate()
			if n.facility != "":
				names.append(n.facility)
			var choices := [ok]
			if not (n.names as Array).is_empty():
				choices.append(["Allocate Manufacture", func(): _allocate(base_id, "manufacture")])
			_notice(["We can now produce", ""] + _list(names), choices)
		"production":
			var base_name := String(state.find(state.bases, base_id).get("name", ""))
			var at := " at %s" % base_name if base_name != "" else "" # no base of that id: the item alone
			var text := "Production of %s%s is complete" % [n.item, at]
			if n.why == "money":
				text = "Not enough money to produce %s%s" % [n.item, at]
			elif n.why == "materials":
				text = "Not enough special materials to produce %s%s" % [n.item, at]
			_notice(_wrap(text), [ok])

## Names one to a line (each wrapped to the window), no more than will fit: past NEWS_LIST_MAX, "and N more".
func _list(names: Array) -> Array:
	var out := []
	for i in mini(names.size(), NEWS_LIST_MAX):
		out.append_array(_wrap(String(names[i])))
	if names.size() > NEWS_LIST_MAX:
		out.append("and %d more" % (names.size() - NEWS_LIST_MAX))
	return out

## A text broken at its spaces into lines that fit the window.
func _wrap(s: String) -> Array:
	var out := []
	var line := ""
	for word in s.split(" "):
		var t := word if line == "" else line + " " + word
		if line != "" and Kit.text_width(t) > NEWS_TEXT_W:
			out.append(line)
			line = word
		else:
			line = t
	out.append(line)
	return out

## Allocate Research / Allocate Manufacture: that base's Current Research or Current Production on the base screens;
## the news still waiting are shown on coming back.
func _allocate(base_id: int, page: String) -> void:
	Engine.set_meta("tftd_base_id", base_id)
	Engine.set_meta("tftd_open", page)
	Engine.set_meta("tftd_geo_state", state)
	_go(BASE_SCENE)

func _save() -> void:
	var ok: bool = state.save("slot1")
	_window(["Game saved." if ok else "Could not save."], [["OK", func(): pass]])

func _load() -> void:
	var s = GeoState.load_slot("slot1")
	if s == null:
		_window(["No saved game."], [["OK", func(): pass]])
		return
	state = s
	Engine.set_meta("tftd_geo_state", state)
	_news.clear() # the news were the game left behind
	Engine.set_meta("tftd_geo_news", {"of": state, "queue": _news})
	_panel_dirty = true

## The base screens (basescape/), for the first base; their buttons lead back here.
func _to_base() -> void:
	if state.bases.is_empty():
		return
	if not Engine.has_meta("tftd_base_id"):
		Engine.set_meta("tftd_base_id", int(state.bases[0].id))
	_go(BASE_SCENE)

## Leaves the Geoscape for another scene; no more popups are opened on the way out (they wait in "tftd_geo_news").
func _go(path: String) -> void:
	_leaving = true
	get_tree().change_scene_to_file(path)

func _checkpoint() -> void:
	if get_tree().current_scene!=self or state.strategy.get("placing",false):return
	if not state.checkpoint(): _news.append({"what":"service","title":"Saved games","names":["Autosave failed. Check free disk space."]})

func _to_menu() -> void:
	if state.iron_slot():_checkpoint()
	_go(MENU_SCENE)

static func site_name(site: Dictionary) -> String:
	return {"terror":"Surface attack","colony":"Alien colony","artifact":"Artifact site","defense":"Base defense","ship":"Ship attack"}.get(site.get("kind",""),"Crash site")
