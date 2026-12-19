extends Control
## The base screens, as the game has them: the base itself (its 6 x 6 facilities, its name, the funds, the other
## bases) and its buttons, each leading to the game's screen for it. Everything is drawn on the game's 320 x 200
## screen's layout in the game's palettes, with the game's pictures read from the player's own game files and our
## own frames, buttons and letters drawn crisp at the window's size (ui_kit.gd), at the game's shape (8:5).
##
## Pages (page.gd) are kept on a stack: the base view at the bottom, a screen or a popup over it. The state is the
## Geoscape's (geoscape/geo_state.gd, in Engine's metadata), so whatever is done here is in the saved game; the base
## shown is Engine's "tftd_base_id", or the first.

const Kit := preload("res://basescape/ui_kit.gd")
const Ops := preload("res://basescape/base_ops.gd")
const GeoState := preload("res://geoscape/geo_state.gd")
const Pages := preload("res://basescape/pages_base.gd")
const GEOSCAPE := "res://geoscape/geoscape.tscn"

var state
var base: Dictionary
var stack: Array = []
var _view: Control
var _canvas = null # the top page's drawing (ui_kit.gd Canvas)
var _pal := PackedColorArray()
var _pal_key := ""
var _dirty := true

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
	add_child(_view)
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
	redraw()

func pop() -> void:
	if stack.size() > 1:
		stack.pop_back()
		stack.back().resumed()
	redraw()

func to_geoscape() -> void:
	get_tree().change_scene_to_file(GEOSCAPE)

func redraw() -> void:
	_dirty = true

func _process(_delta: float) -> void:
	if _dirty and not stack.is_empty():
		_dirty = false
		_paint()

func _paint() -> void:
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

func _to_screen(p: Vector2) -> Vector2i:
	var q := (p - _view.position) / _view.size * Vector2(Kit.W, Kit.H)
	return Vector2i(floori(q.x), floori(q.y))

func _gui_input(event: InputEvent) -> void:
	if stack.is_empty():
		return
	var top = stack.back()
	if event is InputEventMouseButton and event.pressed:
		match event.button_index:
			MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN:
				top.scroll += -1 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1
				top.wheel(event.button_index == MOUSE_BUTTON_WHEEL_UP)
				redraw()
			MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT:
				var p := _to_screen(event.position)
				for h in top.hot:
					if (h.r as Rect2i).has_point(p) and h.id != "":
						top.pressed_id = h.id
				_paint() # the button shown pressed for a moment, as the game does
				top.pressed_id = ""
				top.click(p, event.button_index == MOUSE_BUTTON_RIGHT)
				redraw()
	elif event is InputEventMouseMotion:
		if top.has_method("hover"):
			top.hover(_to_screen(event.position))
	elif event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		if stack.size() > 1:
			pop()
		else:
			to_geoscape()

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
		stack[i].hot.clear()
		stack[i].paint(px)
	stack.back().paint_message(px)
	return px
