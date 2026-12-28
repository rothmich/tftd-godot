extends Camera3D

@export var map_node_path: NodePath = NodePath("../TftdMapNode")
@export var pan_speed: float = 16.0
@export var orbit_sensitivity: float = 0.006
@export var zoom_speed: float = 2.5
@export var min_distance: float = 6.0
@export var max_distance: float = 60.0
# The view scrolls when the mouse is at the edge of the screen, as in the game.
@export var edge_scroll := true
var trigger_scroll := false
@export var edge_margin := 0.03 # of the window's height, at least 12 pixels
@export var confine_mouse := true # keeps the pointer in the window, so the edge is always there to push against
var _mouse_seen := false # only a mouse that has moved in the window scrolls (not one a script left in a corner)

var _map: TftdMapNode
var _pivot: Vector3 = Vector3(10.0, 0.0, 10.0)
var _yaw: float = 0.785398
var _pitch: float = 0.65
var _distance: float = 24.0
# The original, fixed angle can still be inspected without changing its
# isometric projection, the selected level, or the underlying battle map.
var inspection_zoom := 1.0
var _hovered_tile: Vector3i = Vector3i(-1, -1, -1)
const WireBox := preload("res://scripts/wire_box.gd")
var _cursor: Node3D
var _footprint: Array[Node3D] = []
var _box_count := 1
var _velocity := Vector3.ZERO # of the view's pan, eased in and out

# Two ways to look: the game's own fixed view, or the free one that turns and zooms.
# The game's view is an orthographic one from the south-east, 30 degrees down: a tile (2 units) is then
# 32 pixels across and 16 deep, and a level (2.4 units) 24 high, as in the game's 320x200 screen.
# It shows the game's 320x200 pixels of map, fitted to the window, and stays on the level being viewed.
@export var original_view := true
const ORIGINAL_YAW := PI / 4.0
const ORIGINAL_PITCH := PI / 6.0
const ORIGINAL_UNITS_PER_PIXEL := 2.0 * sqrt(2.0) / 32.0 # a tile's diagonal is 32 pixels
const ORIGINAL_SCREEN := Vector2(320.0, 200.0)
const LEVEL_HEIGHT := 2.4
signal view_mode_changed(original: bool)

func _ready() -> void:
	_map = get_node_or_null(map_node_path) as TftdMapNode
	_create_tile_cursor()
	_load_cursor_frames()
	recenter()
	get_viewport().size_changed.connect(_update_camera_transform)
	get_window().focus_entered.connect(_confine)
	get_window().focus_exited.connect(func(): Input.mouse_mode = Input.MOUSE_MODE_VISIBLE)
	_confine()

# Playable scenario scripts can opt in. Leave unattended renderers and tests alone.
func _confine() -> void:
	var scripted := get_tree().get_script() != null or "--script" in OS.get_cmdline_args()
	if scripted and not has_meta("playable_mission"):
		return
	if confine_mouse and _mouse_seen and DisplayServer.get_name() != "headless" and DisplayServer.window_is_focused():
		Input.mouse_mode = Input.MOUSE_MODE_CONFINED

func _exit_tree() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func recenter() -> void:
	_watching = false
	_contact_hold = 0.0
	inspection_zoom = 1.0
	if _map and _map.get_map_cols() > 0:
		_pivot = Vector3(_map.get_map_cols(), 0.0, _map.get_map_rows())
		if _map.get("battlefield") and _map.get_unit_count() > 0: # too large to look at as a whole: start at the squad
			_pivot = _map.unit_world_pos(_map.get_units()[0].get_grid_pos())
			_distance = 15.0
	_update_camera_transform()

func set_original_view(on: bool) -> void:
	if on == original_view:
		return
	original_view = on
	inspection_zoom = 1.0
	_update_camera_transform()
	_update_tile_hover(get_viewport().get_mouse_position())
	view_mode_changed.emit(on)

func is_original_view() -> bool:
	return original_view

# Looks at a place on the map, keeping angle and distance.
func focus(world_pos: Vector3) -> void:
	_pivot = Vector3(world_pos.x, 0.0, world_pos.z)
	_update_camera_transform()

func _create_tile_cursor() -> void:
	_cursor = WireBox.new(RED, 0.04) # a wire box on the tile under the mouse, as in the game
	_cursor.set_box(Vector3(2.0, 2.4, 2.0))
	_cursor.visible = false
	_footprint.append(_cursor)
	for i in 3:
		var cell := WireBox.new(RED,0.04)
		cell.set_box(Vector3(2.0,2.4,2.0))
		cell.visible = false
		_cursor.add_child(cell)
		_footprint.append(cell)
	get_parent().call_deferred("add_child", _cursor)

func set_cursor_colour(colour: Color) -> void:
	for cell in _footprint:
		cell.set_colour(colour)

# The game's own cursor (UFOGRAPH/CURSOR.PCK, read as the battle starts, never stored): a red box that flashes
# yellow over somebody; while aiming, a red crosshair over nobody, a turning yellow one over somebody.
const RED := Color(1.0, 0.18, 0.12)
const YELLOW := Color(1.0, 0.92, 0.25)
const PURPLE := Color(0.78, 0.5, 0.95) # the game's dotted cursor, on the levels under the cursor's cell
const DottedBox := preload("res://scripts/dotted_box.gd")
var _below: Array = [] # one dotted box for each level under the cursor's cell, down to the bottom
var _aiming := false
var _over_unit := false
var _over_hostile := false
var _aim_sprite: Sprite3D
var _aim_frames: Array[ImageTexture] = [] # CURSOR.PCK 6..16: 6 red, 7..10 yellow turning; 13, 14 missile; 15, 16 throw
var _cursor_kind := "aim" # what a click does: "aim" (crosshair), "throw" (the arcing arrow) or "launch" (the missile)

func set_cursor_mode(aiming: bool, kind := "aim") -> void:
	_aiming = aiming
	_cursor_kind = kind
	if _map and _cursor and _cursor.is_inside_tree():
		_refresh_footprint()

# The pointers shown over the tile cursor while a click shoots, launches or throws: the game's designs (a ring with
# four darts, a missile, an arcing arrow) drawn afresh here at six times its resolution, so they are as sharp as the
# cursor's box. Frames: 0 the red crosshair, 1-4 the yellow one closing in, 5-6 unused, 7-8 the missile, 9-10 the arc.
const CURSOR_SCALE := 6.0
const CURSOR_W := 192
const CURSOR_H := 180

func _load_cursor_frames() -> void:
	if not _map or _aim_sprite:
		return
	_aim_frames.clear()
	_aim_frames.append(_draw_crosshair(Color8(225, 30, 30), Color8(255, 130, 110), Color8(120, 0, 0), 0.0))
	for k in 4:
		_aim_frames.append(_draw_crosshair(Color8(225, 215, 40), Color8(255, 255, 170), Color8(125, 120, 0), float(k)))
	_aim_frames.append(_aim_frames[0])
	_aim_frames.append(_aim_frames[0])
	_aim_frames.append(_draw_missile(false))
	_aim_frames.append(_draw_missile(true))
	_aim_frames.append(_draw_arc(false))
	_aim_frames.append(_draw_arc(true))
	_aim_sprite = Sprite3D.new()
	_aim_sprite.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_aim_sprite.pixel_size = 2.0 / CURSOR_W # as wide as a tile
	_aim_sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_aim_sprite.no_depth_test = true
	_aim_sprite.shaded = false
	_aim_sprite.position = Vector3(0.0, 1.3, 0.0)
	_aim_sprite.visible = false
	_cursor.add_child(_aim_sprite)

# Shapes are given in the game's 32 x 30 picture units and drawn smooth-edged at CURSOR_SCALE.
static func _sd_segment(p: Vector2, a: Vector2, b: Vector2) -> float:
	var ab := b - a
	var t := clampf((p - a).dot(ab) / ab.length_squared(), 0.0, 1.0)
	return p.distance_to(a + ab * t)

static func _sd_poly(p: Vector2, pts: PackedVector2Array) -> float:
	var d := INF
	var inside := false
	var j := pts.size() - 1
	for i in pts.size():
		d = minf(d, _sd_segment(p, pts[j], pts[i]))
		if (pts[i].y > p.y) != (pts[j].y > p.y) and p.x < (pts[j].x - pts[i].x) * (p.y - pts[i].y) / (pts[j].y - pts[i].y) + pts[i].x:
			inside = not inside
		j = i
	return -d if inside else d

static func _over(img: Image, x: int, y: int, c: Color, dist: float) -> void:
	var a := clampf(0.5 - dist * CURSOR_SCALE, 0.0, 1.0) * c.a # one pixel of soft edge
	if a <= 0.0:
		return
	var under := img.get_pixel(x, y)
	var out_a := a + under.a * (1.0 - a)
	var rgb := (Color(c.r, c.g, c.b) * a + Color(under.r, under.g, under.b) * under.a * (1.0 - a)) / out_a
	img.set_pixel(x, y, Color(rgb.r, rgb.g, rgb.b, out_a))

static func _finish(img: Image) -> ImageTexture:
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

func _draw_crosshair(mid: Color, light: Color, dark: Color, closed: float) -> ImageTexture:
	var img := Image.create(CURSOR_W, CURSOR_H, false, Image.FORMAT_RGBA8)
	var c := Vector2(16.0, 15.0)
	var tip := 4.2 - closed * .38 # the darts close in on the middle frame by frame
	var dart := PackedVector2Array([Vector2(0.0, -tip), Vector2(2.5, -tip - 4.3), Vector2(1.0, -tip - 4.3), Vector2(1.0, -tip - 9.2),
		Vector2(-1.0, -tip - 9.2), Vector2(-1.0,-tip-4.3), Vector2(-2.5, -tip - 4.3)])
	for y in CURSOR_H:
		for x in CURSOR_W:
			var p := Vector2(x + 0.5, y + 0.5) / CURSOR_SCALE - c
			if absf(p.x) > 15.5 or absf(p.y) > 15.5:
				continue
			p = p.rotated(-closed * PI / 8.0)
			var ring := absf(p.length() - 10.5)
			_over(img, x, y, dark, ring - 1.38)
			_over(img, x, y, mid, ring - 0.74)
			var q := Vector2(absf(p.x), -absf(p.y)) if absf(p.y) >= absf(p.x) else Vector2(absf(p.y), -absf(p.x)) # four alike
			var d := _sd_poly(q, dart)
			_over(img, x, y, dark, d - 0.35)
			_over(img, x, y, mid, d)
			_over(img, x, y, light, d + 0.55 + q.x * 0.5) # a bright spine down each dart
	return _finish(img)

func _draw_missile(lit: bool) -> ImageTexture:
	var img := Image.create(CURSOR_W, CURSOR_H, false, Image.FORMAT_RGBA8)
	var body := Color8(196, 196, 226)
	var shade := Color8(120, 120, 170)
	var edge := Color8(52, 52, 100)
	var nose := PackedVector2Array([Vector2(3.0, 13.5), Vector2(8.5, 11.9), Vector2(8.5, 15.1)])
	var fins := PackedVector2Array([Vector2(17.0, 13.5), Vector2(20.5, 9.8), Vector2(22.0, 9.8), Vector2(21.0, 13.5),
		Vector2(22.0, 17.2), Vector2(20.5, 17.2)])
	for y in CURSOR_H:
		for x in CURSOR_W:
			var p := Vector2(x + 0.5, y + 0.5) / CURSOR_SCALE
			if p.y < 8.0 or p.y > 19.0:
				continue
			var tube := _sd_segment(p, Vector2(8.5, 13.5), Vector2(21.0, 13.5)) - 1.6
			var whole := minf(minf(tube, _sd_poly(p, nose)), _sd_poly(p, fins))
			_over(img, x, y, edge, whole - 0.4)
			_over(img, x, y, shade, whole)
			_over(img, x, y, body, maxf(whole, p.y - 13.6)) # lit from above
			_over(img, x, y, Color.WHITE, _sd_segment(p, Vector2(7.0, 12.9), Vector2(16.0, 12.9)) - 0.25)
			_over(img, x, y, Color8(235, 110, 20), maxf(tube, absf(p.x - 19.4) - 0.8)) # the orange band
			for i in 4: # the wake, brighter while it flashes
				var puff := p.distance_to(Vector2(23.6 + i * 2.1, 13.5)) - (0.75 - i * 0.08)
				_over(img, x, y, Color8(255, 190, 90) if lit and i < 2 else Color8(200, 200, 230, 255 if lit else 170), puff)
	return _finish(img)

func _draw_arc(lit: bool) -> ImageTexture:
	var img := Image.create(CURSOR_W, CURSOR_H, false, Image.FORMAT_RGBA8)
	var mid := Color8(128, 136, 208) if lit else Color8(104, 110, 184)
	var light := Color8(214, 220, 255)
	var edge := Color8(36, 36, 104)
	var c := Vector2(14.5, 19.0)
	var head := PackedVector2Array([Vector2(20.0, 15.5), Vector2(28.5, 15.5), Vector2(24.3, 21.5)])
	for y in CURSOR_H:
		for x in CURSOR_W:
			var p := Vector2(x + 0.5, y + 0.5) / CURSOR_SCALE
			if p.y < 5.0 or p.y > 23.0:
				continue
			var q := p - c
			var band := absf(Vector2(q.x, q.y * 1.25).length() - 9.8) - 1.9 # a flattened half ring over the top
			band = maxf(band, q.y + 2.4)
			var whole := minf(band, _sd_poly(p, head))
			whole = minf(whole, p.distance_to(Vector2(4.9, 17.0)) - 1.9) # the round foot it starts from
			_over(img, x, y, edge, whole - 0.45)
			_over(img, x, y, mid, whole)
			_over(img, x, y, light, absf(Vector2(q.x, q.y * 1.25).length() - 10.6) - 0.3 + maxf(0.0, q.y + 4.0))
			_over(img, x, y, Color.WHITE, p.distance_to(Vector2(9.5, 11.6)) - 0.8) # the two glints of the game's arrow
			_over(img, x, y, Color.WHITE, p.distance_to(Vector2(17.5, 10.4)) - 0.8)
	return _finish(img)

func _animate_cursor() -> void:
	var who: Node3D = _map.unit_at(_hovered_tile) if _map and _cursor.visible and _hovered_tile.x >= 0 else null
	_over_unit = who != null and who.visible and who.is_alive()
	_over_hostile = _over_unit and who.get_faction() == 1
	var t := Time.get_ticks_msec()
	var flash := _over_unit and (t / 150) % 2 == 1
	set_cursor_colour(YELLOW if (_aiming and _over_unit) or (not _aiming and flash) else RED)
	if _aim_sprite:
		_aim_sprite.visible = (_aiming or _over_hostile) and _cursor.visible
		if _aim_sprite.visible and _aim_frames.size() == 11:
			match _cursor_kind:
				"throw": # the game's arc, its second frame flashing over somebody
					_aim_sprite.texture = _aim_frames[10 if _over_unit and (t / 150) % 2 == 1 else 9]
				"launch":
					_aim_sprite.texture = _aim_frames[8 if _over_unit and (t / 150) % 2 == 1 else 7]
				_:
					_aim_sprite.texture = _aim_frames[1 + (t / 90) % 4] if _over_unit else _aim_frames[0]

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		if Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT) and not original_view:
			_yaw -= event.relative.x * orbit_sensitivity
			_pitch = clamp(_pitch + event.relative.y * orbit_sensitivity, 0.25, 1.4)
			_update_camera_transform()
		else:
			_update_tile_hover(event.position)
	elif event is InputEventMouseButton and event.pressed:
		if original_view and (event.button_index == MOUSE_BUTTON_WHEEL_UP or event.button_index == MOUSE_BUTTON_WHEEL_DOWN):
			if event.ctrl_pressed and not _watching and _contact_hold <= 0.0:
				var steps := clampf(event.factor, 0.01, 4.0)
				var step_factor := pow(1.25, steps)
				zoom_orthographic(event.position, step_factor if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0 / step_factor)
				get_viewport().set_input_as_handled()
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP:
			_distance = clamp(_distance - zoom_speed, min_distance, max_distance)
			_update_camera_transform()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_distance = clamp(_distance + zoom_speed, min_distance, max_distance)
			_update_camera_transform()
		elif event.button_index == MOUSE_BUTTON_LEFT:
			_update_tile_hover(event.position)
			if _hovered_tile.x >= 0:
				print("Picked tile: ", _hovered_tile)
	elif event is InputEventKey and event.pressed and not event.echo and _map:
		if event.keycode == KEY_PAGEUP or event.keycode == KEY_E:
			_map.set_visible_level(_map.get_visible_level() + 1)
			print("Visible level: ", _map.get_visible_level())
			_update_camera_transform()
		elif event.keycode == KEY_PAGEDOWN or event.keycode == KEY_Q:
			_map.set_visible_level(_map.get_visible_level() - 1)
			print("Visible level: ", _map.get_visible_level())
			_update_camera_transform()
		elif event.keycode == KEY_HOME and original_view and inspection_zoom != 1.0:
			inspection_zoom = 1.0
			_update_camera_transform()
			_update_tile_hover(get_viewport().get_mouse_position())
			get_viewport().set_input_as_handled()
		elif event.keycode == KEY_V:
			set_original_view(not original_view)
			get_viewport().set_input_as_handled()

## Zoom the game's orthographic view around a screen point, keeping the current level fixed.
func zoom_orthographic(at: Vector2, factor: float) -> void:
	if not original_view or not is_finite(factor) or factor <= 0.0:
		return
	var before := project_ray_origin(at)
	inspection_zoom = clampf(inspection_zoom * factor, 1.0, 4.0)
	_update_camera_transform()
	# Translate only on the floor plane. This retains the point under the
	# pointer while leaving the tactical projection and displayed level alone.
	var shift := before - project_ray_origin(at)
	var ray := project_ray_normal(at)
	if absf(ray.y) < 1e-5:
		return
	shift -= ray * (shift.y / ray.y)
	_pivot += Vector3(shift.x, 0.0, shift.z)
	if _map and _map.get_map_cols() > 0:
		_pivot.x = clampf(_pivot.x, 0.0, _map.get_map_cols() * 2.0)
		_pivot.z = clampf(_pivot.z, 0.0, _map.get_map_rows() * 2.0)
	_update_camera_transform()
	_update_tile_hover(at)

var _shown_level := -1

# Keep the player's view across bursts, including reaction fire on the player's turn.
var _watching := false
var _return_pivot := Vector3.ZERO
var _return_level := 0
var _attack_hold := .55
var _attack_clock := 0.0
var _attack_length := 0.0
var _attack_start := Vector3.ZERO
var _attack_target := Vector3.ZERO
var _attack_decks := Vector2i.ZERO
var _shared_frame := false

var _contact_hold := 0.0

func _remember_view() -> void:
	if not _watching and _contact_hold <= 0.0:
		_return_pivot = _pivot
		_return_level = _map.get_visible_level()
	_velocity = Vector3.ZERO

func _restore_view() -> void:
	_watching = false
	_contact_hold = 0.0
	_map.set_visible_level(_return_level)
	_pivot = _return_pivot
	_update_camera_transform()

func _event_focus(pos: Vector3) -> void:
	_pivot = Vector3(pos.x,0.0,pos.z) if original_view else pos
	_update_camera_transform()

func watch_contact(unit: TftdUnitNode) -> void:
	if _watching or _map.get_active_faction() != 1 or not is_instance_valid(unit):
		return
	# Visibility persists for the turn. Only track a live line of sight.
	if unit.get_faction() != 1 or not unit.is_alive() or not unit.visible or not unit.get_meta("in_sight", false):
		return
	_remember_view()
	_contact_hold = .58
	var deck := unit.get_grid_pos().z
	if deck != _map.get_visible_level():
		_map.set_visible_level(deck)
	_event_focus(unit.global_position)

func watch_attack(shooter: TftdUnitNode, result: Dictionary) -> void:
	if not result.has("defended_tile") or shooter.get_faction()!=1:
		return
	_remember_view()
	_contact_hold = 0.0
	_watching = true
	_attack_hold = 1.95 if result.get("transformation",false) else .55
	_attack_clock = 0.
	_attack_length = maxf(.06,float(result.get("flight_time",.15)))
	var target: Vector3i = result.defended_tile
	var source := shooter.get_grid_pos() if result.get("shooter_seen",false) and shooter.get_meta("in_sight",shooter.visible) else target
	_attack_decks = Vector2i(source.z,target.z)
	_attack_start = _map.unit_world_pos(source)
	_attack_target = _map.unit_world_pos(target)
	_map.set_visible_level(source.z)
	# Frame both ends when they fit above the bottom panel. Otherwise travel with the shot.
	_event_focus(_attack_target)
	var size_px := get_viewport().get_visible_rect().size
	var safe := Rect2(size_px*.10,size_px*Vector2(.80,.61))
	_shared_frame = source.z==target.z and safe.has_point(unproject_position(_attack_start)) and safe.has_point(unproject_position(_attack_target))
	if not _shared_frame:
		_event_focus(_attack_start)

func _advance_attack(delta: float) -> void:
	_attack_clock += delta
	if _attack_clock >= _attack_length+_attack_hold:
		_restore_view()
	elif not _shared_frame:
		var progress := clampf(_attack_clock/_attack_length,0.,1.)
		var level := roundi(lerpf(_attack_decks.x,_attack_decks.y,progress))
		if level!=_map.get_visible_level():
			_map.set_visible_level(level)
		_event_focus(_attack_start.lerp(_attack_target,progress))


func _process(delta: float) -> void:
	if _watching:
		_advance_attack(delta)
		return
	if _map and _map.get_active_faction() == 1 and _map.any_unit_moving():
		for mover in _map.get_units():
			if mover.get_faction() == 1 and mover.is_moving():
				watch_contact(mover)
	if _contact_hold > 0.0:
		_contact_hold -= delta
		if _contact_hold <= 0.0 or _map.get_active_faction() != 1:
			_restore_view()
		return
	_animate_cursor()
	if original_view and _map and _map.get_visible_level() != _shown_level: # a level chosen anywhere: follow it
		_shown_level = _map.get_visible_level()
		_update_camera_transform()
	var yaw := ORIGINAL_YAW if original_view else _yaw
	var forward := Vector3(-sin(yaw), 0.0, -cos(yaw))
	var right := Vector3(cos(yaw), 0.0, -sin(yaw))
	if original_view: # up the screen is farther up a slope of 30 degrees: as fast on screen both ways
		forward *= 2.0
	var move := Vector3.ZERO

	if Input.is_key_pressed(KEY_W): move += forward
	if Input.is_key_pressed(KEY_S): move -= forward
	if Input.is_key_pressed(KEY_D): move += right
	if Input.is_key_pressed(KEY_A): move -= right

	var edge := _edge_push()
	var want := Vector3.ZERO
	if move.length_squared() > 0.0 or edge != Vector2.ZERO:
		var way := move.normalized() if move.length_squared() > 0.0 else Vector3.ZERO
		way += right * edge.x - forward * edge.y
		var speed := pan_speed * (2.0 if Input.is_key_pressed(KEY_SHIFT) else 1.0) * (1.0 / inspection_zoom if original_view else clampf(_distance / 24.0, 0.6, 2.0))
		want = way.limit_length(1.0) * speed
	# Starts and stops in a fifth of a second rather than at once.
	_velocity = _velocity.lerp(want, 1.0 - exp(-delta * 14.0))
	if want == Vector3.ZERO and _velocity.length() < 0.05:
		_velocity = Vector3.ZERO
	if _velocity != Vector3.ZERO:
		_pivot += _velocity * delta
		if _map and _map.get_map_cols() > 0: # not off the map
			_pivot.x = clampf(_pivot.x, 0.0, _map.get_map_cols() * 2.0)
			_pivot.z = clampf(_pivot.z, 0.0, _map.get_map_rows() * 2.0)
		_update_camera_transform()
		# The map moved under a still mouse: what it points at changed.
		_update_tile_hover(get_viewport().get_mouse_position())
		if Engine.get_process_frames() % 3 == 0:
			var ev := InputEventMouseMotion.new()
			ev.position = get_viewport().get_mouse_position()
			ev.global_position = ev.position
			Input.parse_input_event(ev)

# How far into the screen's edges the mouse is, -1..1 on each axis; zero when it is not at an edge.
func is_scroll_click(at: Vector2) -> bool:
	var area:=get_viewport().get_visible_rect().size
	return trigger_scroll and edge_scroll and _edge_direction(at,area,maxf(12.0,area.y*edge_margin))!=Vector2.ZERO

func _edge_push() -> Vector2:
	if trigger_scroll and not Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT): return Vector2.ZERO
	if not edge_scroll or not _mouse_seen or not DisplayServer.window_is_focused():
		return Vector2.ZERO
	if Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT) and not original_view: # orbiting
		return Vector2.ZERO
	var vp := get_viewport()
	var size := vp.get_visible_rect().size
	var at := vp.get_mouse_position()
	var m := maxf(12.0, size.y * edge_margin)
	return _edge_direction(at, size, m)

func _edge_direction(at: Vector2, size: Vector2, m: float) -> Vector2:
	if at.x < -m or at.y < -m or at.x > size.x + m or at.y > size.y + m: # well outside the window
		return Vector2.ZERO
	var push := Vector2.ZERO
	if at.x < m: push.x = -1.0
	elif at.x > size.x - m: push.x = 1.0
	if at.y < m: push.y = -1.0
	elif at.y > size.y - m: push.y = 1.0
	return push

func _input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index==MOUSE_BUTTON_LEFT and event.pressed and is_scroll_click(event.position):
		_mouse_seen=true
		get_viewport().set_input_as_handled()
		return
	if event is InputEventMouseMotion and event.relative != Vector2.ZERO and not _mouse_seen:
		_mouse_seen = true
		_confine()

func _update_camera_transform() -> void:
	if original_view:
		_update_original_view()
		return
	projection = PROJECTION_PERSPECTIVE
	var offset := Vector3(
		sin(_yaw) * cos(_pitch),
		sin(_pitch),
		cos(_yaw) * cos(_pitch)
	) * _distance
	global_position = _pivot + offset
	look_at(_pivot, Vector3.UP)

# The game's screen fitted to the window: all of its 320x200 pixels show, and a little more on the longer side.
func _update_original_view() -> void:
	var win := get_viewport().get_visible_rect().size
	if win.x <= 0.0 or win.y <= 0.0:
		return
	projection = PROJECTION_ORTHOGONAL
	if win.x / win.y >= ORIGINAL_SCREEN.x / ORIGINAL_SCREEN.y:
		keep_aspect = KEEP_HEIGHT
		size = ORIGINAL_SCREEN.y * ORIGINAL_UNITS_PER_PIXEL / inspection_zoom
	else:
		keep_aspect = KEEP_WIDTH
		size = ORIGINAL_SCREEN.x * ORIGINAL_UNITS_PER_PIXEL / inspection_zoom
	# As in the game, the level being viewed stays where it is on the screen when it changes.
	var level := _map.get_visible_level() if _map else 0
	var target := _pivot + Vector3(0.0, level * LEVEL_HEIGHT, 0.0)
	var back := 40.0 # far enough that nothing on the screen is cut off (it shows less than 20 units); no farther, or the water's haze builds up over the distance and dulls every colour
	global_position = target + Vector3(sin(ORIGINAL_YAW) * cos(ORIGINAL_PITCH), sin(ORIGINAL_PITCH), cos(ORIGINAL_YAW) * cos(ORIGINAL_PITCH)) * back
	look_at(target, Vector3.UP)
	near = 0.5
	far = 200.0

func _update_tile_hover(screen_pos: Vector2) -> void:
	if not _map or not _cursor or not _cursor.is_inside_tree():
		return
	_hovered_tile = tile_at(screen_pos)
	_refresh_footprint()

func _refresh_footprint() -> void:
	_cursor.visible = _hovered_tile.x >= 0
	_box_count = 1
	var anchor := _hovered_tile
	if _cursor.visible and not _aiming:
		# Friendly selection previews the unit being picked. Empty ground
		# previews the mover at the same NW anchor as the pathfinder.
		var occupant := _map.unit_at(anchor)
		var mover := _map.get_selected_unit()
		if occupant and occupant.get_faction()==0 and occupant.is_alive():
			mover = occupant
			anchor = mover.get_grid_pos()
		if mover and mover.get_size()==2:
			_box_count = 4
	for i in _footprint.size():
		var cell := _footprint[i]
		cell.visible = _cursor.visible and i < _box_count
		if not cell.visible:
			continue
		var at := anchor + Vector3i(i%2,i/2,0)
		if at.x >= _map.get_map_cols() or at.y >= _map.get_map_rows():
			cell.position = Vector3((i%2)*2,0,(i/2)*2)
		else:
			cell.global_position = _map.unit_world_pos(at)+Vector3(0,.03,0)
	_show_levels_below()

# The last answer and what it was for: with the mouse, the view and the level unchanged and nobody walking, the same
# answer again, so a unit's breathing and swaying gun cannot flick the cursor between it and the tile beside it.
var _pick_memo := {}

# The tile under a point of the screen: the one the cursor shows, and the one a click there means.
func tile_at(screen_pos: Vector2) -> Vector3i:
	var standing := PackedInt32Array() # who is to be seen where, and on his feet or not
	for u in _map.get_units():
		if u.visible and u.is_alive():
			var at: Vector3i = u.get_grid_pos()
			standing.append(((at.z * 256 + at.y) * 256 + at.x) * 2 + int(u.is_conscious()))
	var key := [screen_pos, global_transform, _map.get_visible_level(), _aiming, Input.is_key_pressed(KEY_CTRL), standing]
	if not _pick_memo.is_empty() and _pick_memo.key == key and not _map.any_unit_moving():
		return _pick_memo.tile
	var tile := _tile_at(screen_pos)
	_pick_memo = {"key": key, "tile": tile}
	return tile

func _tile_at(screen_pos: Vector2) -> Vector3i:
	var origin := project_ray_origin(screen_pos)
	var dir := project_ray_normal(screen_pos)
	var on_unit := _map.pick_unit(origin, dir)
	if on_unit.x >= 0:
		# From the southeast the selected diver can cover a whole doorway.
		# Allow a move there without picking through other units or aiming.
		var selected := _map.get_selected_unit()
		if not _aiming and not Input.is_key_pressed(KEY_CTRL) and selected and selected.get_grid_pos() == on_unit:
			var behind := _walk_surface(origin, dir, on_unit.z)
			if behind != on_unit and _behind_door(behind, origin, dir, on_unit):
				return behind
		return on_unit
	if original_view:
		return _pick_on_level(origin, dir)
	var hit := _map.pick_tile(origin, dir)
	# Keep the depth of the free-view ray. Only recover a movement destination
	# when the ray caught an impassable side instead of the floor beside it.
	if hit.x < 0 or _aiming or Input.is_key_pressed(KEY_CTRL):
		return hit
	var floor_hit := _walk_surface(origin, dir, hit.z)
	var landing := _stair_landing(floor_hit)
	if landing.x>=0 and hit.z==_map.get_visible_level():
		return landing
	if floor_hit != hit and _behind_door(floor_hit, origin, dir, hit):
		return floor_hit
	if _map.is_standable(hit):
		return hit
	if hit.z == _map.get_visible_level():
		var door := _map.pick_wall_front(origin, dir)
		if door.x >= 0:
			return door
	return floor_hit if floor_hit.x >= 0 else hit

# Intersect each candidate with its own standing height. Projecting to the
# level base first can put us in a different cell at a step or diagonal.
func _walk_surface(origin: Vector3, dir: Vector3, level: int) -> Vector3i:
	var result := Vector3i(-1, -1, -1)
	if dir.y >= -1e-5:
		return result
	var bottom := level * LEVEL_HEIGHT
	var first := origin + dir * maxf(0.0, (bottom + LEVEL_HEIGHT - origin.y) / dir.y)
	var last := origin + dir * ((bottom - origin.y) / dir.y)
	var width := _map.tile_to_world(Vector3i(0, 0, level)).x * 2.0
	var lo := first.min(last) / width
	var hi := first.max(last) / width
	var best := INF
	for y in range(maxi(0, floori(lo.z)), mini(_map.get_map_rows(), floori(hi.z) + 1)):
		for x in range(maxi(0, floori(lo.x)), mini(_map.get_map_cols(), floori(hi.x) + 1)):
			var cell := Vector3i(x, y, level)
			var t := (_map.unit_world_pos(cell).y - origin.y) / dir.y
			if t <= 0.0 or t >= best:
				continue
			var at := (origin + dir * t) / width
			if floori(at.x) == x and floori(at.z) == y and _map.is_standable(cell):
				result = cell
				best = t
	return result

func _door_at(cell: Vector3i, west: bool) -> bool:
	if cell.x < 0 or cell.y < 0 or cell.x >= _map.get_map_cols() or cell.y >= _map.get_map_rows():
		return false
	var walls := _map.get_tile_parts_xyz(cell).z
	var part := walls >> 16 if west else walls & 0xffff
	return part > 0 and bool(_map.get_part_info(part).get("door", false))

# At an isometric angle even one closed leaf can cover the floor behind it.
# Reserve the middle of each walkable tile for movement, leaving the rest
# of the face for the near tile. Aiming and other units take precedence.
func _behind_door(cell: Vector3i, origin: Vector3, dir: Vector3, hit: Vector3i) -> bool:
	if cell.x < 0 or maxi(absi(cell.x - hit.x), absi(cell.y - hit.y)) > 2:
		return false
	var centre := _map.unit_world_pos(cell)
	var point := origin + dir * ((centre.y - origin.y) / dir.y)
	var width := _map.tile_to_world(Vector3i.ZERO).x * 2.0
	if point.distance_squared_to(centre) > width * width * 0.09:
		return false
	for west in [true, false]:
		var axis := Vector3i(1, 0, 0) if west else Vector3i(0, 1, 0)
		var component := dir.x if west else dir.z
		if absf(component) < 0.001:
			continue
		var owner := cell + axis if component < 0.0 else cell
		if _door_at(owner, west):
			return true
	return false

# When the deck above is hidden, a click just past two rising treads
# selects the landing. Approach from the side still selects the lower room.
func _stair_landing(cell: Vector3i) -> Vector3i:
	var none := Vector3i(-1,-1,-1)
	if cell.x < 0 or cell.y < 0 or cell.z < 0 or cell.z+1 >= _map.get_level_count():
		return none
	var mover := _map.get_selected_unit()
	if not mover or mover.get_size() != 1:
		return none
	var offset := mover.get_grid_pos()-cell
	if offset.z != 0 or offset == Vector3i.ZERO:
		return none
	var upper := cell + Vector3i(0,0,1)
	var base := _map.tile_to_world(cell).y
	for axis in [Vector3i.RIGHT,Vector3i.LEFT,Vector3i.UP,Vector3i.DOWN]:
		var along: int = offset.x*axis.x+offset.y*axis.y
		if along<1 or absi(offset.x*axis.y-offset.y*axis.x)>(1 if along>=3 else 0):
			continue
		var high: Vector3i = cell+axis
		var low: Vector3i = high+axis
		if low.x<0 or low.y<0 or low.x>=_map.get_map_cols() or low.y>=_map.get_map_rows():
			continue
		var top := roundi((_map.unit_world_pos(high).y-base)*24.0/LEVEL_HEIGHT)
		var foot := roundi((_map.unit_world_pos(low).y-base)*24.0/LEVEL_HEIGHT)
		if not ((top==16 and foot==8) or (top==18 and foot==12)):
			continue
		if _map.is_standable(upper) and not _map.is_standable(high+Vector3i(0,0,1)):
			return upper
	return none

func _pick_on_level(origin: Vector3, dir: Vector3) -> Vector3i:
	var none := Vector3i(-1, -1, -1)
	if absf(dir.y) < 1e-5:
		return none
	var before_wall: Vector3i = _map.pick_wall_front(origin, dir) if _map.has_method("pick_wall_front") else none
	var level := _map.get_visible_level()
	if not _aiming and not Input.is_key_pressed(KEY_CTRL):
		var surface := _walk_surface(origin, dir, level)
		var landing := _stair_landing(surface)
		if landing.x >= 0:
			return landing
		if surface.x >= 0 and (before_wall.x < 0 or _behind_door(surface, origin, dir, before_wall)):
			return surface
	if before_wall.x >= 0:
		return before_wall
	# Preserve obstacle targeting, empty air and the original aiming plane.
	var base := _map.tile_to_world(Vector3i(0, 0, level)) # the middle of the first tile, at the level's bottom
	var step := _map.tile_to_world(Vector3i(1, 1, level)) - base
	var tile := none
	var y := base.y
	for i in 2: # first the level's bottom, then the height one stands at on the tile found there
		var t := (y - origin.y) / dir.y
		if t <= 0.0:
			return none
		var p := origin + dir * t
		tile = Vector3i(floori(p.x / step.x), floori(p.z / step.z), level)
		if tile.x < 0 or tile.y < 0 or tile.x >= _map.get_map_cols() or tile.y >= _map.get_map_rows():
			return none
		y = _map.unit_world_pos(tile).y
	return tile

# As in the game: the cursor drawn dotted on every level under its cell, so the stack says how high up it is.
func _show_levels_below() -> void:
	var levels := _hovered_tile.z if _hovered_tile.x >= 0 and _cursor.visible else 0
	while _below.size() < levels * _box_count:
		var box := DottedBox.new(PURPLE)
		get_parent().add_child(box)
		_below.append(box)
	for i in _below.size():
		var box: Node3D = _below[i]
		box.visible = i < levels * _box_count
		if box.visible: # level i, on its floor
			var at := _footprint[i % _box_count].global_position
			box.global_position = Vector3(at.x, (i / _box_count) * 2.4 + 0.03, at.z)
