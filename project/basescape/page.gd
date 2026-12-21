extends RefCounted
## One of the base screens, drawn as the game draws it (ui_kit.gd) on the 320 x 200 screen. A page paints itself and
## says where its buttons are; basescape.gd keeps a stack of them (a popup is drawn over the page under it) and hands
## clicks to the top one. Lists scroll with the wheel and the arrow buttons, as the game's.
##
## What a press does, as the game has it: a button ("button") clicks and is shown pressed in while it is held, and does
## its work when let go; a small arrow ("repeat") is shown pressed in and works at once, then again and again while it
## is held; a list's row ("row") works at once. The row under the mouse of a list that can be chosen from is lit.

const Kit := preload("res://basescape/ui_kit.gd")
const Rules := preload("res://basescape/base_rules.gd")
const Ops := preload("res://basescape/base_ops.gd")
const Text := preload("res://basescape/game_text.gd") # the game's own words (GEODATA/ENGLISH.DAT)

var host # basescape.gd
var state # geo_state.gd
var base: Dictionary
var full := true # covers the whole screen; a popup does not
var pal := Kit.PAL_BASESCAPE
var backpal := -1
var hot: Array = [] # {r: Rect2i, f: Callable, rf: Callable (right click), id, kind: "button" / "repeat" / "row"}
var pressed_id := "" # the button held down, drawn pressed
var mouse := Vector2i(-1, -1) # where the mouse is on the 320 x 200 screen
var lit_rows: Array = [] # the rows of the lists that can be chosen from, as last painted: Rect2i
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

## A place that does f when clicked (rf when right-clicked). kind: "button" (the default when it has an id), "repeat"
## or "row" (the default without one); see above.
func add_hot(x: int, y: int, w: int, h: int, f: Callable, id := "", rf := Callable(), kind := "") -> void:
	if kind == "":
		kind = "button" if id != "" else "row"
	hot.append({"r": Rect2i(x, y, w, h), "f": f, "rf": rf, "id": id, "kind": kind})

## A button that does f when clicked.
func btn(px, x: int, y: int, w: int, h: int, label: String, f: Callable, c := 1) -> void:
	Kit.button(px, x, y, w, h, c, label, pressed_id == label)
	add_hot(x, y, w, h, f, label)

## A small arrow button (dir "up", "down", "left", "right") that does f at once and again while held; rf on a right
## click, once. Its place on the screen names it, so a held one stays pressed while the page is painted again.
func arrow(px, x: int, y: int, w: int, h: int, dir: String, f: Callable, rf := Callable(), c := 1, hit_h := 0) -> void:
	var id := "arrow:%d:%d" % [x, y]
	Kit.arrow_button(px, x, y, w, h, c, dir, pressed_id == id)
	add_hot(x, y, w, hit_h if hit_h > 0 else h, f, id, rf, "repeat")

## The topmost place under p, or {}.
func hot_at(p: Vector2i) -> Dictionary:
	for i in range(hot.size() - 1, -1, -1):
		if (hot[i].r as Rect2i).has_point(p):
			return hot[i]
	return {}

## Called before the page paints itself: what it says about its buttons and rows is said anew.
func begin_paint() -> void:
	hot.clear()
	lit_rows.clear()

## The mouse moved to p: true if the lit row changes, so the page must be painted again.
func track(p: Vector2i) -> bool:
	var before := _lit_index(mouse)
	mouse = p
	return _lit_index(p) != before

func _lit_index(p: Vector2i) -> int:
	if message != "":
		return -1
	for i in lit_rows.size():
		if (lit_rows[i] as Rect2i).has_point(p):
			return i
	return -1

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

## The game's error box: a window in the middle, as tall as its message needs, the message and an OK below it. A
## message of the game's (game_text.gd) may have a title and a text, parted by "\x02": the title big, the text small.
func paint_message(px) -> void:
	if message == "":
		return
	var msg := Text.shown(message) # the game's words for the rules' message, when it has them
	var at := msg.find(char(2))
	var title := (msg.left(at) if at >= 0 else msg).replace("\n", " ").strip_edges()
	var body := msg.substr(at + 1).replace("\n", " ").strip_edges() if at >= 0 else ""
	var lines := _wrap(title, 200)
	var small := _wrap_small(body, 216) if body != "" else []
	var h := 40 + lines.size() * 16 + small.size() * 9 + (4 if body != "" else 0)
	var y := 100 - h / 2
	Kit.window(px, 40, y, 240, h, 1, "BACK13.SCR")
	for i in lines.size():
		Kit.text(px, 50, y + 10 + i * 16, 220, 16, lines[i], 1, true, 1)
	for i in small.size():
		Kit.text(px, 52, y + 14 + lines.size() * 16 + i * 9, 216, 9, small[i], 1, false, 1)
	Kit.button(px, 120, y + h - 24, 80, 16, 1, Text.line(76, "OK"), pressed_id == MESSAGE_OK)

const MESSAGE_OK := "message:OK" # the error box's OK, pressed as a button (any click closes the box)

static func _wrap_small(s: String, w: int) -> Array:
	var out := []
	var line := ""
	for word in s.split(" "):
		var t := word if line == "" else line + " " + word
		if Kit.text_width(t) > w and line != "":
			out.append(line)
			line = word
		else:
			line = t
	if line != "":
		out.append(line)
	return out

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
## A list that can be chosen from (one with f or rf, or chooser: a list worked by arrows in its rows) has the row
## under the mouse lit, as the game lights it: the window's picture behind the row brighter by ten shades.
func list(px, x: int, y: int, w: int, h: int, cols: Array, rows: Array, colour, f := Callable(),
		rf := Callable(), chooser := false) -> void:
	var visible := h / 8
	scroll = clampi(scroll, 0, maxi(0, rows.size() - visible))
	var lit := chooser or f.is_valid() or rf.is_valid()
	for i in visible:
		var r := i + scroll
		if r >= rows.size():
			break
		if lit:
			var band := Rect2i(x, y + i * 8, w, 8)
			lit_rows.append(band)
			if message == "" and band.has_point(mouse):
				Kit.highlight(px, band.position.x, band.position.y, band.size.x, band.size.y)
		var c: int = colour[r] if colour is Array else colour
		for k in cols.size():
			var col: Array = cols[k]
			Kit.text(px, int(col[0]), y + i * 8, int(col[1]), 8, str(rows[r][k]), c, false, int(col[2]) if col.size() > 2 else 0)
		if f.is_valid() or rf.is_valid():
			add_hot(x, y + i * 8, w, 8, f.bind(r) if f.is_valid() else Callable(), "", rf.bind(r) if rf.is_valid() else Callable())
	if rows.size() > visible:
		# The row highlight can end before the last numeric column.
		# Leave a gap for the text outline and keep the hit box outside it.
		var scroll_x := x + w + 2
		for col in cols:
			scroll_x = maxi(scroll_x, int(col[0]) + int(col[1]) + 3)
		arrow(px, scroll_x, y, 9, 10, "up", func(): scroll -= 1; host.redraw())
		arrow(px, scroll_x, y + h - 10, 9, 10, "down", func(): scroll += 1; host.redraw())

func back() -> void:
	host.pop()

func go(page) -> void:
	host.push(page)
