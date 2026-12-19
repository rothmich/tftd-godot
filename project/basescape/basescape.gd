extends Control
## The base screens, as the game has them: the base itself (its 6 x 6 facilities, its name, the funds, the other
## bases) and its buttons, each leading to the game's screen for it. Everything is drawn on the game's 320 x 200
## screen in the game's palettes, letters and pictures, read from the player's own game files (ui_kit.gd), and shown
## enlarged with its edges kept to fill the window at the game's shape.
##
## Pages (page.gd) are kept on a stack: the base view at the bottom, a screen or a popup over it. The state is the
## Geoscape's (geoscape/geo_state.gd, in Engine's metadata), so whatever is done here is in the saved game; the base
## shown is Engine's "tftd_base_id", or the first.

const Kit := preload("res://basescape/ui_kit.gd")
const Ops := preload("res://basescape/base_ops.gd")
const GeoState := preload("res://geoscape/geo_state.gd")
const Pages := preload("res://basescape/pages_base.gd")
const SHADER := preload("res://basescape/scale4x.gdshader")
const GEOSCAPE := "res://geoscape/geoscape.tscn"

var state
var base: Dictionary
var stack: Array = []
var _view: TextureRect
var _tex: ImageTexture
var _dirty := true
var _pal_key := ""
var _still := PackedByteArray() # the base view without its life, while only the life moves
var clock := 0.0 # seconds the screens have been open, for whatever moves on them
var _frame := 0.0
const FRAME := 0.1 # the rooms' life is drawn ten times a second

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var black := ColorRect.new()
	black.color = Color.BLACK
	black.set_anchors_preset(Control.PRESET_FULL_RECT)
	black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(black)
	_view = TextureRect.new()
	_view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_view.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_view.stretch_mode = TextureRect.STRETCH_SCALE
	var mat := ShaderMaterial.new()
	mat.shader = SHADER
	_view.material = mat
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

func _process(delta: float) -> void:
	clock += delta
	_frame += delta
	if _frame >= FRAME and not stack.is_empty() and stack.back().get("animated") == true:
		_frame = 0.0
		if not _dirty and not _still.is_empty(): # only what moves: the rest is kept from the last full paint
			var px := _still.duplicate()
			stack.back().paint_life(px)
			_show(px, stack.back())
	if _dirty and not stack.is_empty():
		_dirty = false
		_paint()

func _paint() -> void:
	var px := Kit.blank()
	var first := stack.size() - 1
	while first > 0 and not stack[first].full:
		first -= 1
	for i in range(first, stack.size()):
		stack[i].hot.clear()
		stack[i].paint(px)
	var top = stack.back()
	top.paint_message(px)
	_still = PackedByteArray()
	if top.has_method("paint_life") and top.message == "":
		_still = px.duplicate()
		top.paint_life(px)
	_show(px, top)

func _show(px: PackedByteArray, top) -> void:
	# The colour numbers go to the card as they are; the shader colours them from the palette (scale4x.gdshader).
	var img := Image.create_from_data(Kit.W, Kit.H, false, Image.FORMAT_R8, px)
	if _tex == null:
		_tex = ImageTexture.create_from_image(img)
	else:
		_tex.update(img)
	var key := "%d/%d" % [top.pal, top.backpal]
	var mat := _view.material as ShaderMaterial
	if key != _pal_key:
		_pal_key = key
		var colours := Kit.palette(top.pal, top.backpal)
		var strip := Image.create(256, 1, false, Image.FORMAT_RGBA8)
		for i in 256:
			strip.set_pixel(i, 0, colours[i])
		mat.set_shader_parameter("palette_tex", ImageTexture.create_from_image(strip))
	_view.texture = _tex
	mat.set_shader_parameter("indexed", true)
	mat.set_shader_parameter("screen_tex", _tex)

## The screen at the game's shape (8:5), as large as the window allows, in the middle.
func _layout() -> void:
	var s := minf(size.x / Kit.W, size.y / Kit.H)
	_view.size = Vector2(Kit.W, Kit.H) * s
	_view.position = (size - _view.size) / 2.0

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

## Tests: a picture of the screen as it is now.
func snapshot() -> Image:
	_paint()
	return Kit.to_image(_last_px(), Kit.palette(stack.back().pal, stack.back().backpal))

func _last_px() -> PackedByteArray:
	var px := Kit.blank()
	var first := stack.size() - 1
	while first > 0 and not stack[first].full:
		first -= 1
	for i in range(first, stack.size()):
		stack[i].hot.clear()
		stack[i].paint(px)
	stack.back().paint_message(px)
	return px
