extends Camera3D

@export var map_node_path: NodePath = NodePath("../TftdMapNode")
@export var pan_speed: float = 16.0
@export var orbit_sensitivity: float = 0.006
@export var zoom_speed: float = 2.5
@export var min_distance: float = 6.0
@export var max_distance: float = 60.0
# The view scrolls when the mouse is at the edge of the screen, as in the game.
@export var edge_scroll := true
@export var edge_margin := 0.03 # of the window's height, at least 12 pixels
@export var confine_mouse := true # keeps the pointer in the window, so the edge is always there to push against
var _mouse_seen := false # only a mouse that has moved in the window scrolls (not one a script left in a corner)

var _map: TftdMapNode
var _pivot: Vector3 = Vector3(10.0, 0.0, 10.0)
var _yaw: float = 0.785398
var _pitch: float = 0.65
var _distance: float = 24.0
var _hovered_tile: Vector3i = Vector3i(-1, -1, -1)
const WireBox := preload("res://scripts/wire_box.gd")
var _cursor: Node3D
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

# Only in the game itself, never in a test run from a script, and only once the player's own mouse has moved in the window.
func _confine() -> void:
	if confine_mouse and _mouse_seen and DisplayServer.get_name() != "headless" and get_tree().get_script() == null and not "--script" in OS.get_cmdline_args() \
			and DisplayServer.window_is_focused():
		Input.mouse_mode = Input.MOUSE_MODE_CONFINED

func _exit_tree() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func recenter() -> void:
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
	get_parent().call_deferred("add_child", _cursor)

func set_cursor_colour(colour: Color) -> void:
	_cursor.set_colour(colour)

# The game's own cursor (UFOGRAPH/CURSOR.PCK, read as the battle starts, never stored): a red box that flashes
# yellow over somebody; while aiming, a red crosshair over nobody, a turning yellow one over somebody.
const RED := Color(1.0, 0.18, 0.12)
const YELLOW := Color(1.0, 0.92, 0.25)
const PURPLE := Color(0.78, 0.5, 0.95) # the game's dotted cursor, on the levels under the cursor's cell
const DottedBox := preload("res://scripts/dotted_box.gd")
var _below: Array = [] # one dotted box for each level under the cursor's cell, down to the bottom
var _aiming := false
var _over_unit := false
var _aim_sprite: Sprite3D
var _aim_frames: Array[ImageTexture] = [] # CURSOR.PCK 6..16: 6 red, 7..10 yellow turning; 13, 14 missile; 15, 16 throw
var _cursor_kind := "aim" # what a click does: "aim" (crosshair), "throw" (the arcing arrow) or "launch" (the missile)

func set_cursor_mode(aiming: bool, kind := "aim") -> void:
	_aiming = aiming
	_cursor_kind = kind

func _load_cursor_frames() -> void:
	if not _map or str(_map.tftd_root).is_empty():
		return
	var dir := str(_map.tftd_root).path_join("UFOGRAPH")
	var tab := FileAccess.get_file_as_bytes(dir.path_join("CURSOR.TAB"))
	var pck := FileAccess.get_file_as_bytes(dir.path_join("CURSOR.PCK"))
	var lbm := FileAccess.get_file_as_bytes(dir.path_join("D%d.LBM" % int(_map.depth)))
	var cmap := -1
	for i in lbm.size() - 4:
		if lbm[i] == 0x43 and lbm[i + 1] == 0x4D and lbm[i + 2] == 0x41 and lbm[i + 3] == 0x50:
			cmap = i + 8
			break
	if tab.size() < 44 or pck.is_empty() or cmap < 0:
		return
	for f in range(6, 17):
		var start := tab.decode_u32(f * 4)
		var end := tab.decode_u32((f + 1) * 4) if (f + 1) * 4 < tab.size() else pck.size()
		# Rows of 32: the first byte skips whole rows, 0xFE n skips n pixels, 0xFF ends, anything else is a colour.
		var img := Image.create(32, 30, false, Image.FORMAT_RGBA8) # the crosshair without its floor diamond
		var pos := pck[start] * 32
		var p := start + 1
		while p < end:
			var b := pck[p]
			p += 1
			if b == 0xFF:
				break
			if b == 0xFE:
				pos += pck[p]
				p += 1
				continue
			if pos < 32 * 30:
				img.set_pixel(pos % 32, pos / 32, Color8(lbm[cmap + b * 3], lbm[cmap + b * 3 + 1], lbm[cmap + b * 3 + 2]))
			pos += 1
		_aim_frames.append(ImageTexture.create_from_image(img))
	_aim_sprite = Sprite3D.new()
	_aim_sprite.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_aim_sprite.pixel_size = 2.0 / 32.0 # as wide as a tile
	_aim_sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	_aim_sprite.no_depth_test = true
	_aim_sprite.shaded = false
	_aim_sprite.position = Vector3(0.0, 1.3, 0.0)
	_aim_sprite.visible = false
	_cursor.add_child(_aim_sprite)

func _animate_cursor() -> void:
	var t := Time.get_ticks_msec()
	var flash := _over_unit and (t / 150) % 2 == 1
	_cursor.set_colour(YELLOW if (_aiming and _over_unit) or (not _aiming and flash) else RED)
	if _aim_sprite:
		_aim_sprite.visible = _aiming and _cursor.visible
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
			pass # the game's view has one size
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
		elif event.keycode == KEY_V:
			set_original_view(not original_view)
			get_viewport().set_input_as_handled()

var _shown_level := -1

func _process(delta: float) -> void:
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
		var speed := pan_speed * (2.0 if Input.is_key_pressed(KEY_SHIFT) else 1.0) * (1.0 if original_view else clampf(_distance / 24.0, 0.6, 2.0))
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
func _edge_push() -> Vector2:
	if not edge_scroll or not _mouse_seen or not DisplayServer.window_is_focused():
		return Vector2.ZERO
	if Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT) and not original_view: # orbiting
		return Vector2.ZERO
	var vp := get_viewport()
	var size := vp.get_visible_rect().size
	var at := vp.get_mouse_position()
	var m := maxf(12.0, size.y * edge_margin)
	if at.x < -m or at.y < -m or at.x > size.x + m or at.y > size.y + m: # well outside the window
		return Vector2.ZERO
	var push := Vector2.ZERO
	if at.x < m: push.x = -1.0
	elif at.x > size.x - m: push.x = 1.0
	if at.y < m: push.y = -1.0
	elif at.y > size.y - m: push.y = 1.0
	return push

func _input(event: InputEvent) -> void:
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
		size = ORIGINAL_SCREEN.y * ORIGINAL_UNITS_PER_PIXEL
	else:
		keep_aspect = KEEP_WIDTH
		size = ORIGINAL_SCREEN.x * ORIGINAL_UNITS_PER_PIXEL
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
	var origin := project_ray_origin(screen_pos)
	var dir := project_ray_normal(screen_pos)
	var on_unit := _map.pick_unit(origin, dir)
	_hovered_tile = on_unit if on_unit.x >= 0 else (_pick_on_level(origin, dir) if original_view else _map.pick_tile(origin, dir))
	var who: Node3D = _map.unit_at(_hovered_tile) if _hovered_tile.x >= 0 else null
	_over_unit = who != null and who.visible and who.is_alive()
	if _hovered_tile.x >= 0:
		_cursor.global_position = _map.unit_world_pos(_hovered_tile) + Vector3(0.0, 0.03, 0.0) # where one would stand on it
		_cursor.visible = true
	else:
		_cursor.visible = false
	_show_levels_below()

# The game's own view picks as the game does: the tile of the level on show that lies under the pointer, whatever
# stands in front of it. A wall or a door frame between the eye and a floor does not catch the cursor, so the tiles
# of a doorway or a corridor can each be chosen.
func _pick_on_level(origin: Vector3, dir: Vector3) -> Vector3i:
	var none := Vector3i(-1, -1, -1)
	if absf(dir.y) < 1e-5:
		return none
	var level := _map.get_visible_level()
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
	while _below.size() < levels:
		var box := DottedBox.new(PURPLE)
		get_parent().add_child(box)
		_below.append(box)
	var at := _cursor.global_position
	for i in _below.size():
		var box: Node3D = _below[i]
		box.visible = i < levels
		if box.visible: # level i, on its floor
			box.global_position = Vector3(at.x, i * 2.4 + 0.03, at.z)
