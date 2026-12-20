extends Control
## A part of the game's 320 x 200 screen drawn as the base screens draw theirs (basescape/ui_kit.gd): what `paint`
## records on a Canvas, then the buttons, drawn crisp at the control's full size in one of the game's palettes. Each
## button is a rectangle in the screen's own coordinates, held down while the mouse is pressed on it and acting when
## it is let go over it, as the game's buttons do; a button with a label is Kit's button (pushed in while held, its
## letters darkened as Kit's are; pushed in with its letters bright while lit, as the chosen speed), one without is a
## part of a picture already showing it, rimmed while held as Kit's buttons are pushed in: dark above, light below.

signal pressed(id: String)

const Kit := preload("res://basescape/ui_kit.gd")
const UiClick := preload("res://scripts/ui_click.gd")

var view := Rect2i(0, 0, Kit.W, Kit.H) # the part of the screen shown
var align_right := false # against the right edge (the Geoscape's panel), else in the middle
var modal := false # takes every click (a window over the Geoscape), else only those on the part shown
var colour := 1 # the buttons' colour, as the base screens' and the main menu's
## The game's click (SAMPLE.CAT 120) when the left button alone goes down on a button: on for the text buttons of the
## Geoscape's windows, off for its side panel, time, turn and zoom buttons, which the game leaves silent.
var clicks := false
## Draws what is under the buttons: func(cv: Kit.Canvas).
var paint: Callable
var _buttons: Array = [] # {id, rect: Rect2i, label, px, lit}
var _held := ""
var _canvas = null
var _pal := PackedColorArray()
var _pal_key := ""

func _init(view_ := Rect2i(0, 0, Kit.W, Kit.H), palette := Kit.PAL_GEOSCAPE, backpal := -1) -> void:
	view = view_
	mouse_filter = Control.MOUSE_FILTER_STOP
	if Kit.load_files():
		_pal = Kit.palette(palette, backpal)
	else:
		_pal.resize(256) # the game's files not there: black
	_pal_key = "%d:%d" % [palette, backpal]

## px: the label's letters' size in the game's pixels, if not Kit's small size (a narrow button).
func add_button(id: String, r: Rect2i, label := "", px := 0.0) -> void:
	_buttons.append({"id": id, "rect": r, "label": label, "px": px, "lit": false})

## A button's label changed (a button whose order turns with the state, as Dive and Climb).
func set_label(id: String, label: String) -> void:
	for b in _buttons:
		if b.id == id and b.label != label:
			b.label = label
			redraw()

func clear_buttons() -> void:
	_buttons.clear()
	_held = ""

## Shows a button as held down (the chosen speed) until told otherwise.
func set_lit(id: String, on: bool) -> void:
	for b in _buttons:
		if b.id == id:
			b.lit = on
	redraw()

func is_lit(id: String) -> bool:
	for b in _buttons:
		if b.id == id:
			return b.lit
	return false

## A button's rectangle on the game's screen (tests click in its middle).
func button_rect(id: String) -> Rect2i:
	for b in _buttons:
		if b.id == id:
			return b.rect
	return Rect2i()

func button_ids() -> Array:
	return _buttons.map(func(b): return b.id)

func redraw() -> void:
	var cv := Kit.blank()
	if paint.is_valid():
		paint.call(cv)
	for b in _buttons:
		var r: Rect2i = b.rect
		var held: bool = _held == b.id
		var x := float(r.position.x)
		var y := float(r.position.y)
		if b.label != "":
			Kit.button(cv, x, y, r.size.x, r.size.y, colour, "", held or b.lit)
			Kit.text(cv, x, y + (0.5 if held or b.lit else 0.0), r.size.x, r.size.y, b.label, colour, false, 1, 1,
				held, b.px)
		elif held:
			Kit.fill(cv, x, y, r.size.x, 1, colour + 5)
			Kit.fill(cv, x, y + 1, 1, r.size.y - 1, colour + 5)
			Kit.fill(cv, x + 1, y + r.size.y - 1, r.size.x - 1, 1, colour + 1)
			Kit.fill(cv, x + r.size.x - 1, y + 1, 1, r.size.y - 2, colour + 1)
	_canvas = cv
	queue_redraw()

## What is drawn now (tests).
func snapshot():
	return _canvas

func _scale() -> float:
	return minf(size.x / view.size.x, size.y / view.size.y)

## Where the shown part sits in the control.
func _placed() -> Rect2:
	var shown := Vector2(view.size) * _scale()
	return Rect2(Vector2(size.x - shown.x if align_right else (size.x - shown.x) / 2.0, (size.y - shown.y) / 2.0), shown)

func _draw() -> void:
	if _canvas != null:
		var s := _scale()
		Kit.draw_canvas(self, _canvas, _pal, _pal_key, _placed().position - Vector2(view.position) * s, s)

## Where on the game's screen a point of this control is.
func to_screen(p: Vector2) -> Vector2i:
	var q := (p - _placed().position) / _scale()
	return Vector2i(floori(q.x), floori(q.y)) + view.position

## Where in this control a point of the game's screen is (tests).
func from_screen(p: Vector2) -> Vector2:
	return _placed().position + (p - Vector2(view.position)) * _scale()

func _hit(p: Vector2) -> String:
	var s := to_screen(p)
	for b in _buttons:
		if (b.rect as Rect2i).has_point(s):
			return b.id
	return ""

func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			_held = _hit(event.position)
			if _held != "":
				redraw()
				if clicks and event.button_mask == MOUSE_BUTTON_MASK_LEFT:
					UiClick.click(self)
		else:
			var was := _held
			_held = ""
			if was != "":
				redraw()
				if _hit(event.position) == was:
					pressed.emit(was)
		accept_event()

## Lets clicks outside the drawn part through (the globe beside the panel); a window takes them all.
func _has_point(p: Vector2) -> bool:
	return modal or _placed().has_point(p)

func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED:
		queue_redraw()
