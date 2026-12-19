extends RefCounted
## One of the base screens, drawn as the game draws it (ui_kit.gd) on the 320 x 200 screen. A page paints itself and
## says where its buttons are; basescape.gd keeps a stack of them (a popup is drawn over the page under it) and hands
## clicks to the top one. Lists scroll with the wheel and the arrow buttons, as the game's.

const Kit := preload("res://basescape/ui_kit.gd")
const Rules := preload("res://basescape/base_rules.gd")
const Ops := preload("res://basescape/base_ops.gd")

var host # basescape.gd
var state # geo_state.gd
var base: Dictionary
var full := true # covers the whole screen; a popup does not
var pal := Kit.PAL_BASESCAPE
var backpal := -1
var hot: Array = [] # {r: Rect2i, f: Callable, rf: Callable (right click), id}
var pressed_id := "" # the button held down, drawn pressed
var message := "" # an error the game would show; drawn over the page until the next click
var scroll := 0

func _init(h = null) -> void:
	host = h
	if h:
		state = h.state
		base = h.base

# ---- for the pages to fill in ----

func paint(_px) -> void:
	pass

func wheel(_up: bool) -> void:
	pass

## Called when the page comes back on top (a page above it was closed).
func resumed() -> void:
	pass

# ---- helpers ----

func add_hot(x: int, y: int, w: int, h: int, f: Callable, id := "", rf := Callable()) -> void:
	hot.append({"r": Rect2i(x, y, w, h), "f": f, "rf": rf, "id": id})

## A button that does f when clicked.
func btn(px, x: int, y: int, w: int, h: int, label: String, f: Callable, c := 1) -> void:
	Kit.button(px, x, y, w, h, c, label, pressed_id == label)
	add_hot(x, y, w, h, f, label)

func click(p: Vector2i, right: bool) -> bool:
	if message != "":
		message = ""
		return true
	for i in range(hot.size() - 1, -1, -1):
		var h: Dictionary = hot[i]
		if (h.r as Rect2i).has_point(p):
			if right and h.rf.is_valid():
				h.rf.call()
				return true
			if not right and h.f.is_valid():
				h.f.call()
				return true
	return false

## The game's error box: a window in the middle, as tall as its message needs, the message and an OK below it.
func paint_message(px) -> void:
	if message == "":
		return
	var lines := _wrap(message, 200)
	var h := 40 + lines.size() * 16
	var y := 100 - h / 2
	Kit.window(px, 40, y, 240, h, 1, "BACK13.SCR")
	for i in lines.size():
		Kit.text(px, 50, y + 10 + i * 16, 220, 16, lines[i], 1, true, 1)
	Kit.button(px, 120, y + h - 24, 80, 16, 1, "OK")

static func _wrap(s: String, w: int) -> Array:
	var out := []
	var line := ""
	for word in s.split(" "):
		var t := word if line == "" else line + " " + word
		if Kit.text_width(t, true) > w and line != "":
			out.append(line)
			line = word
		else:
			line = t
	if line != "":
		out.append(line)
	return out

## A list as the game draws one: rows of 8 pixels, columns of text, scrolled; clicking a row calls f(index), a right
## click rf(index). cols: [[x, width, align], ...]; rows: arrays of strings; colours per row (or one for all).
func list(px, x: int, y: int, w: int, h: int, cols: Array, rows: Array, colour, f := Callable(),
		rf := Callable()) -> void:
	var visible := h / 8
	scroll = clampi(scroll, 0, maxi(0, rows.size() - visible))
	for i in visible:
		var r := i + scroll
		if r >= rows.size():
			break
		var c: int = colour[r] if colour is Array else colour
		for k in cols.size():
			var col: Array = cols[k]
			Kit.text(px, int(col[0]), y + i * 8, int(col[1]), 8, str(rows[r][k]), c, false, int(col[2]) if col.size() > 2 else 0)
		if f.is_valid() or rf.is_valid():
			add_hot(x, y + i * 8, w, 8, f.bind(r) if f.is_valid() else Callable(), "", rf.bind(r) if rf.is_valid() else Callable())
	if rows.size() > visible: # the scroll arrows, at the list's right edge outside its columns
		Kit.arrow_button(px, x + w + 2, y, 9, 10, 1, "up")
		add_hot(x + w + 2, y, 9, 10, func(): scroll -= visible / 2; host.redraw())
		Kit.arrow_button(px, x + w + 2, y + h - 10, 9, 10, 1, "down")
		add_hot(x + w + 2, y + h - 10, 9, 10, func(): scroll += visible / 2; host.redraw())

func back() -> void:
	host.pop()

func go(page) -> void:
	host.push(page)
