extends Control
## A part of the game's 320 x 200 screen drawn in its own art (geo_art.gd), enlarged to fill this control with the
## pixels kept square, and the buttons on it: each a rectangle in the screen's own coordinates, pressed while the
## mouse is held on it, acting when it is let go over it, as the game's buttons do.

signal pressed(id: String)

const GeoArt := preload("res://geoscape/geo_art.gd")

var art: RefCounted # geo_art.gd
var view := Rect2i(0, 0, 320, 200) # the part of the screen shown
var align_right := false # against the right edge (the Geoscape's panel), else in the middle
var clear_zero := false # colour 0 left see-through (a window over the Geoscape)
## Draws the screen's colour numbers before the buttons go on: func(px: PackedByteArray).
var paint: Callable
var _buttons: Array = [] # {id, rect: Rect2i, label, big, down, lit}
var _held := ""
var _tex := ImageTexture.new()

func _init(art_: RefCounted, view_ := Rect2i(0, 0, 320, 200)) -> void:
	art = art_
	view = view_
	mouse_filter = Control.MOUSE_FILTER_STOP
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST

## A button; `label` empty when the screen's own art already shows one there.
func add_button(id: String, r: Rect2i, label := "", big := false) -> void:
	_buttons.append({"id": id, "rect": r, "label": label, "big": big, "lit": false})

func clear_buttons() -> void:
	_buttons.clear()
	_held = ""

## Shows a button as held down (the chosen speed) until told otherwise.
func set_lit(id: String, on: bool) -> void:
	for b in _buttons:
		if b.id == id:
			b.lit = on
	redraw()

func redraw() -> void:
	var px := GeoArt.blank()
	if paint.is_valid():
		paint.call(px)
	for b in _buttons:
		var r: Rect2i = b.rect
		var down: bool = b.lit or _held == b.id
		if b.label != "":
			art.button(px, r.position.x, r.position.y, r.size.x, r.size.y, b.label, down, b.big)
		elif down: # the art's own button: shown sunk by turning its blue-greys over
			for y in range(r.position.y, r.end.y):
				for x in range(r.position.x, r.end.x):
					var c := px[y * 320 + x]
					if c >= 2 and c <= 7:
						px[y * 320 + x] = 9 - c
	_tex.set_image(art.to_image(px, clear_zero, view))
	queue_redraw()

func _scale() -> float:
	return maxf(1.0, floorf(minf(size.x / view.size.x, size.y / view.size.y) * 4.0) / 4.0)

func _origin() -> Vector2:
	var s := _scale()
	var shown := Vector2(view.size) * s
	return Vector2(size.x - shown.x if align_right else (size.x - shown.x) / 2.0, (size.y - shown.y) / 2.0)

func _draw() -> void:
	draw_texture_rect(_tex, Rect2(_origin(), Vector2(view.size) * _scale()), false)

## Where on the game's screen a point of this control is.
func to_screen(p: Vector2) -> Vector2i:
	var q := (p - _origin()) / _scale()
	return Vector2i(floori(q.x), floori(q.y)) + view.position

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
	if clear_zero:
		return true
	var o := _origin()
	return Rect2(o, Vector2(view.size) * _scale()).has_point(p)

func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED:
		queue_redraw()
