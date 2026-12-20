extends Control
## The base screens, as the game has them: the base itself (its 6 x 6 facilities, its name, the funds, the other
## bases) and its buttons, each leading to the game's screen for it. Everything is drawn on the game's 320 x 200
## screen's layout in the game's palettes, with the game's pictures read from the player's own game files and our
## own frames, buttons and letters drawn crisp at the window's size (ui_kit.gd), at the game's shape (8:5).
##
## Pages (page.gd) are kept on a stack: the base view at the bottom, a screen or a popup over it. The state is the
## Geoscape's (geoscape/geo_state.gd, in Engine's metadata), so whatever is done here is in the saved game; the base
## shown is Engine's "tftd_base_id", or the first.
##
## The base itself is in 3D (base3d.gd), drawn into a SubViewport whose picture sits where the game's 6 x 6 grid was
## (x 0..192, y 8..200 of the 320 x 200 screen), under our crisp UI. A page that shows it says so (uses_3d) and gets
## the mouse there first (input_3d).

const Kit := preload("res://basescape/ui_kit.gd")
const Ops := preload("res://basescape/base_ops.gd")
const GeoState := preload("res://geoscape/geo_state.gd")
const Pages := preload("res://basescape/pages_base.gd")
const Base3D := preload("res://basescape/base3d.gd")
const GeoMusic := preload("res://geoscape/geo_music.gd")
const UiClick := preload("res://scripts/ui_click.gd") # the game's click and window sounds (shared)
const PRESS_HOLD := 0.05 # a button stays pressed in at least this long, as the game holds it (10 of its 5 ms ticks)
const REPEAT_FIRST := 0.125 # a held arrow works again after this long (25 ticks)...
const REPEAT_NEXT := 0.03 # ...and then this often (4 ticks and the screen drawn again)
const GEOSCAPE := "res://geoscape/geoscape.tscn"
const VIEW_3D := Rect2(0, 8, 192, 192) # where the base is, on the 320 x 200 screen

var state
var base: Dictionary
var stack: Array = []
var _view: Control
var _canvas = null # the top page's drawing (ui_kit.gd Canvas)
var _pal := PackedColorArray()
var _pal_key := ""
var _dirty := true
var world # base3d.gd: the base in 3D
var _box3d: SubViewportContainer
var _vp: SubViewport
var _keys: Button # the note at the 3D view's bottom left: Show/hide roofs, by a click or R
var clock := 0.0 # seconds the screens have been open, for whatever moves on them
var _held := {} # the button or arrow held down: {page, p, kind, since, next, f, up (let go)}

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var black := ColorRect.new()
	black.color = Color.BLACK
	black.set_anchors_preset(Control.PRESET_FULL_RECT)
	black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(black)
	_view = Control.new()
	_view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_view.clip_contents = true
	_view.draw.connect(_draw_view)
	_box3d = SubViewportContainer.new()
	_box3d.stretch = true
	_box3d.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_box3d.visible = false
	add_child(_box3d)
	_vp = SubViewport.new()
	_vp.own_world_3d = true
	_vp.msaa_3d = Viewport.MSAA_2X
	_vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA
	_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_box3d.add_child(_vp)
	world = Base3D.new()
	_vp.add_child(world)
	add_child(_view)
	_keys = Button.new()
	_keys.flat = true
	_keys.focus_mode = Control.FOCUS_NONE
	_keys.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	_keys.visible = false
	_keys.add_theme_font_override("font", Kit.font())
	_keys.add_theme_color_override("font_color", Color(0.75, 0.9, 0.95, 0.8))
	_keys.add_theme_color_override("font_hover_color", Color(1, 1, 1, 1))
	_keys.add_theme_color_override("font_pressed_color", Color(1, 1, 0.7, 1))
	_keys.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	_keys.add_theme_constant_override("outline_size", 3)
	for st in ["normal", "hover", "pressed", "focus"]:
		var box := StyleBoxEmpty.new()
		box.content_margin_left = 2
		box.content_margin_right = 2
		_keys.add_theme_stylebox_override(st, box)
	_keys.pressed.connect(toggle_roofs)
	add_child(_keys)
	resized.connect(_layout)
	_layout()
	if not Kit.load_files():
		push_error("Base screens: the game's files were not found under " + Kit.root())
		return
	_start()

## The first page: the base view of the base chosen on the Geoscape. (The main menu starts with its own.)
func _start() -> void:
	state = Engine.get_meta("tftd_geo_state") if Engine.has_meta("tftd_geo_state") else GeoState.new_game()
	Engine.set_meta("tftd_geo_state", state)
	var id: int = Engine.get_meta("tftd_base_id") if Engine.has_meta("tftd_base_id") else -1
	set_base(id)
	push(Pages.BaseView.new(self))
	_new_base_steps()
	_open_asked()
	# the Geoscape's music goes on in the base screens, the same tune without a break (or begins, opened alone)
	var month := 30 * 86400
	GeoMusic.shared(get_tree()).play_set(GeoMusic.FIRST_MONTH if float(state.clock.seconds) < month else GeoMusic.GEOSCAPE)

## Opened from a Geoscape popup (Allocate Research / Allocate Manufacture): straight on that screen.
func _open_asked() -> void:
	var what: String = Engine.get_meta("tftd_open", "") if Engine.has_meta("tftd_open") else ""
	if Engine.has_meta("tftd_open"):
		Engine.remove_meta("tftd_open")
	match what:
		"research":
			push(Pages.Work.CurrentResearch.new(self))
		"manufacture":
			push(Pages.Work.CurrentProduction.new(self))

## A base just founded on the Geoscape: its air lock to place, and first its name if it has none yet.
func _new_base_steps() -> void:
	if base.get("fac", []).is_empty():
		push(Pages.PlaceLift.new(self))
	if base.get("unnamed", false):
		push(Pages.NameBase.new(self))

func set_base(id: int) -> void:
	base = state.find(state.bases, id)
	if base.is_empty() and not state.bases.is_empty():
		base = state.bases[0]
	for b in state.bases:
		Ops.ensure(state, b)
	Engine.set_meta("tftd_base_id", int(base.get("id", -1)))
	for p in stack:
		p.base = base

func push(page) -> void:
	stack.append(page)
	if not page.full and is_inside_tree():
		UiClick.window_open(self) # a window opening over the screen, as the game's zoom open
	redraw()

func pop() -> void:
	if stack.size() > 1:
		stack.pop_back().hot.clear()
		stack.back().resumed()
	redraw()

func _exit_tree() -> void:
	# Release button callbacks that retain their own RefCounted pages.
	for page in stack: page.hot.clear()
	Base3D.forget()

func to_geoscape() -> void:
	get_tree().change_scene_to_file(GEOSCAPE)

func redraw() -> void:
	_dirty = true

func _process(delta: float) -> void:
	clock += delta
	_hold()
	if _dirty and not stack.is_empty():
		_dirty = false
		_paint()

func _paint() -> void:
	_sync_3d()
	_canvas = _last_px()
	var top = stack.back()
	_pal_key = "%d:%d" % [top.pal, top.backpal]
	_pal = Kit.palette(top.pal, top.backpal)
	_view.queue_redraw()

func _draw_view() -> void:
	if _canvas != null:
		Kit.draw_canvas(_view, _canvas, _pal, _pal_key, Vector2.ZERO, _view.size.x / Kit.W)

## The screen at the game's shape (8:5), as large as the window allows, in the middle.
func _layout() -> void:
	var s := minf(size.x / Kit.W, size.y / Kit.H)
	_view.size = Vector2(Kit.W, Kit.H) * s
	_view.position = ((size - _view.size) / 2.0).floor()
	_view.queue_redraw()
	if _box3d: # on whole screen pixels, as the canvas puts its pieces
		var a := (_view.position + VIEW_3D.position * s).round()
		_box3d.position = a
		_box3d.size = (_view.position + VIEW_3D.end * s).round() - a
	if _keys:
		_keys.add_theme_font_size_override("font_size", maxi(9, roundi(Kit.SMALL_PX * 0.42 * s)))
		_keys.reset_size()
		_keys_place()

## The note sits just inside the 3D view's bottom left corner.
func _keys_place() -> void:
	if _box3d == null or _keys == null:
		return
	var pad := 3.0
	_keys.position = Vector2(_box3d.position.x + pad, _box3d.position.y + _box3d.size.y - _keys.size.y - pad).round()

## Show/hide roofs, by R or a click on the note: every module's top off, or every one on.
func toggle_roofs() -> void:
	if world and _box3d.visible:
		world.toggle_roofs()
		_keys_text()

## The keys reach the screen whether or not anything has the keyboard's focus (the screen itself never takes it):
## R shows or hides the roofs; Escape backs out one step.
func _unhandled_key_input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed):
		return
	if not stack.is_empty() and stack.back().has_method("typed") and stack.back().typed(event):
		get_viewport().set_input_as_handled() # typing a name
		return
	if event.echo:
		return
	match event.keycode:
		KEY_R:
			toggle_roofs()
		KEY_ESCAPE:
			escape()
		_:
			return
	get_viewport().set_input_as_handled()

## Escape: the top page's own step back first (out of a room flown in to), else the page closed, else from the base
## view back to the Geoscape (the main menu, built on this screen, stays where it is).
func escape() -> void:
	if stack.is_empty():
		return
	var top = stack.back()
	if top.has_method("escape") and top.escape():
		redraw()
	elif stack.size() > 1:
		pop()
	else:
		to_geoscape()

## The note's words.
func _keys_text() -> void:
	if _keys == null or world == null:
		return
	_keys.text = "R: Show/hide roofs"
	_keys.reset_size()
	_keys_place()

## The 3D base shown while the page at the bottom of what is drawn wants it, built anew when the base changes.
func _sync_3d() -> void:
	if world == null or stack.is_empty():
		return
	var first := stack.size() - 1
	while first > 0 and not stack[first].full:
		first -= 1
	var on: bool = stack[first].get("uses_3d") == true
	if on:
		world.sync(state, base)
	if on != _box3d.visible:
		_box3d.visible = on
		_keys.visible = on
		_keys_text()
		_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
		world.process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED

## A point of the 320 x 200 screen in the 3D view, 0..1 across and down.
func view_uv(p: Vector2) -> Vector2:
	return (p - VIEW_3D.position) / VIEW_3D.size

func _to_screen_f(p: Vector2) -> Vector2:
	return (p - _view.position) / _view.size * Vector2(Kit.W, Kit.H)

func _to_screen(p: Vector2) -> Vector2i:
	var q := (p - _view.position) / _view.size * Vector2(Kit.W, Kit.H)
	return Vector2i(floori(q.x), floori(q.y))

func _gui_input(event: InputEvent) -> void:
	if stack.is_empty():
		return
	var top = stack.back()
	if event is InputEventMouseButton and not event.pressed and event.button_index == MOUSE_BUTTON_LEFT and not _held.is_empty():
		_held.up = true # let go, wherever the mouse is now (the game does not ask where)
		_hold()
	if _box3d.visible and event is InputEventMouse and top.has_method("input_3d"):
		if top.input_3d(event, _to_screen_f(event.position)):
			accept_event()
			return
	if event is InputEventMouseButton and event.pressed:
		match event.button_index:
			MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN:
				top.scroll += -1 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1
				top.wheel(event.button_index == MOUSE_BUTTON_WHEEL_UP)
				redraw()
			MOUSE_BUTTON_LEFT:
				_press(top, _to_screen(event.position))
			MOUSE_BUTTON_RIGHT:
				top.click(_to_screen(event.position), true)
				redraw()
	elif event is InputEventMouseMotion:
		var p := _to_screen(event.position)
		if top.track(p):
			redraw()
		if top.has_method("hover"):
			top.hover(p)

## A left press, as the game answers it: a button clicks and is shown pressed in, and works when let go; an arrow is
## pressed in and works at once and then again while held; a row works at once. The error box's OK is a button too.
func _press(top, p: Vector2i) -> void:
	_held = {}
	var h: Dictionary = top.hot_at(p) if top.message == "" else {"kind": "button", "id": top.MESSAGE_OK}
	match h.get("kind", ""):
		"button":
			UiClick.click(self)
			top.pressed_id = h.id
			_held = {"page": top, "p": p, "kind": "button", "since": clock, "up": false}
		"repeat":
			top.pressed_id = h.id
			_held = {"page": top, "p": p, "kind": "repeat", "next": clock + REPEAT_FIRST, "f": h.f, "up": false}
			top.click(p, false)
		_:
			top.click(p, false)
	redraw()

## What a held button or arrow does as time goes by: a button let go (and held its least) works; an arrow held
## works again; an arrow let go comes back up.
func _hold() -> void:
	if _held.is_empty():
		return
	var page = _held.page
	if stack.is_empty() or stack.back() != page:
		page.pressed_id = ""
		_held = {}
		return
	match _held.kind:
		"button":
			if _held.up and clock - float(_held.since) >= PRESS_HOLD:
				var p: Vector2i = _held.p
				page.pressed_id = ""
				_held = {}
				page.click(p, false)
				redraw()
		"repeat":
			if _held.up or page.message != "":
				page.pressed_id = ""
				_held = {}
				redraw()
			elif clock >= float(_held.next):
				_held.next = clock + REPEAT_NEXT
				(_held.f as Callable).call()
				redraw()

## Tests: click at a point of the 320 x 200 screen as the player would.
func click_at(x: int, y: int, right := false) -> void:
	var top = stack.back()
	_paint()
	top.click(Vector2i(x, y), right)
	_paint()

## Tests: what the screen draws now (ui_kit.gd Canvas).
func snapshot():
	_paint()
	return _canvas

func _last_px():
	var px := Kit.blank()
	var first := stack.size() - 1
	while first > 0 and not stack[first].full:
		first -= 1
	for i in range(first, stack.size()):
		stack[i].begin_paint()
		stack[i].paint(px)
	stack.back().paint_message(px)
	return px
