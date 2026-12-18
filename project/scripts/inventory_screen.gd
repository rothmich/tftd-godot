extends Control
# The inventory of an aquanaut, laid out as the game's (TACTICAL: its slot lists, 16-pixel cells on a 320 x 200
# screen), drawn larger. The buttons are the game's (UFOGRAPH/TAC01.BDY) and so is the figure (UFOGRAPH/MAN_*.BDY),
# read from the player's game as the screen opens. As in OpenXcom, alike items on the ground are stacked with a count.
#
# Left-click an item to take it, left-click where it goes to put it there (the game's time units are paid then; a clip
# put on the weapon in a hand loads it); right-click puts it back. Unload takes the clip out of the weapon in hand.

const ItemPictures := preload("res://scripts/item_pictures.gd")
const CELL := 16
const GROUND_COLS := 20
const GROUND_ROWS := 3
const CONTAINERS := [2, 3, 4, 5, 6, 7, 8, 9] # hands, legs, shoulders, backpack, belt
const CELLS := {
	4: [Vector2i(0, 0), Vector2i(1, 0)], 5: [Vector2i(0, 0), Vector2i(1, 0)],
	6: [Vector2i(0, 0), Vector2i(1, 0)], 7: [Vector2i(0, 0), Vector2i(1, 0)],
	8: [Vector2i(0, 0), Vector2i(1, 0), Vector2i(2, 0), Vector2i(0, 1), Vector2i(1, 1), Vector2i(2, 1), Vector2i(0, 2), Vector2i(1, 2), Vector2i(2, 2)],
	9: [Vector2i(0, 0), Vector2i(1, 0), Vector2i(2, 0), Vector2i(3, 0), Vector2i(0, 1), Vector2i(3, 1)],
}
const ORIGIN := {2: Vector2i(0, 64), 3: Vector2i(128, 64), 4: Vector2i(0, 120), 5: Vector2i(128, 120),
	6: Vector2i(16, 40), 7: Vector2i(112, 40), 8: Vector2i(192, 40), 9: Vector2i(192, 104), 0: Vector2i(0, 152)}
const NAMES := {2: "RIGHT HAND", 3: "LEFT HAND", 4: "RIGHT LEG", 5: "LEFT LEG", 6: "RIGHT SHOULDER",
	7: "LEFT SHOULDER", 8: "BACK PACK", 9: "BELT", 0: "GROUND"}

signal closed
signal switch_unit(step: int)

var map: TftdMapNode
var unit: TftdUnitNode
var _types: Array = []
var _k := 2.0 # screen pixels to a game pixel
var _corner := Vector2.ZERO
var _held: Dictionary = {} # the item on the pointer
var _held_pic: TextureRect
var _items_root: Control
var _ground_start := 0 # first stack shown on the ground strip
var _ground_more := false
var _message := ""
var _message_time := 0.0
var _backdrop: Texture2D # the figure and the buttons
var _font: Font

func open(on_map: TftdMapNode, who: TftdUnitNode) -> void:
	map = on_map
	_types = map.get_item_types()
	_font = ThemeDB.fallback_font
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_items_root = Control.new()
	_items_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_items_root)
	_held_pic = TextureRect.new()
	_held_pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_held_pic.visible = false
	add_child(_held_pic)
	resized.connect(_layout)
	show_unit(who)

func show_unit(who: TftdUnitNode) -> void:
	_put_back()
	unit = who
	_ground_start = 0
	_backdrop = _make_backdrop()
	_layout()

func _layout() -> void:
	if map == null:
		return
	_k = maxf(1.0, floorf(minf(size.x / 320.0, size.y / 200.0) * 2.0) / 2.0)
	_corner = ((size - Vector2(320, 200) * _k) * 0.5).floor()
	_place_items()
	queue_redraw()

# --- Pictures -----------------------------------------------------------------------------------------------------

# The figure (MAN_{armour}{M|F}{look}) and the game's buttons over it, in one picture.
func _make_backdrop() -> Texture2D:
	var pal := ItemPictures.palette(map)
	if pal.is_empty() or unit == null:
		return null
	var key := str(unit.get_type_key())
	var armour := key.substr(7, 1) if key.begins_with("TDXCOM_") else "0"
	var sex := "F" if key.ends_with("F") else "M"
	var img := Image.create(320, 200, false, Image.FORMAT_RGBA8)
	for file in ["MAN_%s%s%d.BDY" % [armour, sex, unit.get_look()], "TAC01.BDY"]:
		var px := _bdy(str(map.tftd_root).path_join("UFOGRAPH").path_join(file))
		for p in mini(px.size(), 64000):
			if px[p] != 0:
				img.set_pixel(p % 320, p / 320, pal[px[p]])
	return ImageTexture.create_from_image(img)

func _bdy(path: String) -> PackedByteArray:
	var packed := FileAccess.get_file_as_bytes(path)
	var px := PackedByteArray()
	var i := 0
	while i < packed.size() and px.size() < 64000:
		var c := packed[i]
		i += 1
		if c >= 129:
			if i >= packed.size():
				break
			for n in 257 - c:
				px.push_back(packed[i])
			i += 1
		else:
			px.append_array(packed.slice(i, i + c + 1))
			i += c + 1
	return px

# --- Drawing ------------------------------------------------------------------------------------------------------

func _to_screen(p: Vector2) -> Vector2:
	return _corner + p * _k

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.0, 0.02, 0.06, 0.94))
	if _backdrop:
		draw_texture_rect(_backdrop, Rect2(_corner, Vector2(320, 200) * _k), false)
	var edge := Color(0.36, 0.62, 0.78)
	for c in CONTAINERS:
		var o: Vector2 = ORIGIN[c]
		if c == 2 or c == 3:
			draw_rect(Rect2(_to_screen(o), Vector2(32, 48) * _k), edge, false, maxf(1.0, _k * 0.5))
		else:
			for cell in CELLS[c]:
				draw_rect(Rect2(_to_screen(o + Vector2(cell) * CELL), Vector2(CELL, CELL) * _k), edge, false, maxf(1.0, _k * 0.5))
		_text(NAMES[c], o + Vector2(0, -7), 5.0, Color(0.55, 0.8, 0.95))
	for x in GROUND_COLS:
		for y in GROUND_ROWS:
			draw_rect(Rect2(_to_screen(Vector2(ORIGIN[0]) + Vector2(x, y) * CELL), Vector2(CELL, CELL) * _k), Color(edge, 0.45), false, maxf(1.0, _k * 0.5))
	_text("GROUND", Vector2(0, 145), 5.0, Color(0.55, 0.8, 0.95))
	if unit:
		_text(str(unit.name).replace("_", " ").to_upper(), Vector2(36, 4), 9.0, Color(1, 1, 1))
		_text("TUs>%d" % unit.get_tu(), Vector2(250, 24), 6.0, Color(1.0, 1.0, 0.6))
	if not _held.is_empty():
		var t: Dictionary = _types[_held.type]
		_text(str(t.name).to_upper(), Vector2(128, 140), 6.0, Color(1.0, 0.85, 0.4))
		var rounds := -1
		var clip_type := -1
		if t.clip:
			rounds = _held.rounds
		elif _held.clip_type >= 0:
			rounds = _held.clip_rounds
			clip_type = _held.clip_type
		if rounds >= 0:
			_text("AMMO:", Vector2(272, 58), 5.0, Color(0.8, 0.95, 1.0))
			_text("ROUNDS", Vector2(272, 65), 5.0, Color(0.8, 0.95, 1.0))
			_text("LEFT=%d" % rounds, Vector2(272, 72), 5.0, Color(0.8, 0.95, 1.0))
		if clip_type >= 0:
			var box := Vector2(272, 88)
			draw_rect(Rect2(_to_screen(box), Vector2(32, 48) * _k), edge, false, maxf(1.0, _k * 0.5))
			var ct: Dictionary = _types[clip_type]
			var pic := ItemPictures.picture(map, ct.bigobs)
			if pic:
				draw_texture_rect(pic, Rect2(_to_screen(box + Vector2((2 - ct.width) * 8, (3 - ct.height) * 8)), Vector2(32, 48) * _k), false)
	if _ground_more or _ground_start > 0:
		_text(">>", Vector2(296, 140), 6.0, Color(1, 1, 0.6))
	if _message != "" and Time.get_ticks_msec() / 1000.0 < _message_time:
		_text(_message, Vector2(70, 188 - 46), 7.0, Color(1.0, 0.45, 0.35))

func _text(s: String, at: Vector2, px: float, colour: Color) -> void:
	var fs := int(px * _k)
	draw_string_outline(_font, _to_screen(at) + Vector2(0, fs), s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, int(_k), Color(0, 0, 0, 0.9))
	draw_string(_font, _to_screen(at) + Vector2(0, fs), s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, colour)

func _process(_delta: float) -> void:
	if _held_pic.visible:
		var t: Dictionary = _types[_held.type]
		_held_pic.position = get_local_mouse_position() - Vector2(t.width * 8, t.height * 8) * _k
	if _message != "" and Time.get_ticks_msec() / 1000.0 >= _message_time:
		_message = ""
		queue_redraw()

# --- Items --------------------------------------------------------------------------------------------------------

func _item_pic(item: Dictionary, at: Vector2) -> TextureRect:
	var t: Dictionary = _types[item.type]
	var r := TextureRect.new()
	r.texture = ItemPictures.picture(map, t.bigobs)
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_SCALE
	r.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	r.size = Vector2(32, 48) * _k
	r.position = _to_screen(at)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r

# Alike items lying on the ground: the same kind with the same load (OpenXcom's stacks).
func _ground_stacks() -> Array:
	var stacks := []
	for it in map.get_ground_items(unit.get_grid_pos()):
		var t: Dictionary = _types[it.type]
		if it.type >= 58: # the pieces of the large bodies and the civilians are not shown, as in the game
			continue
		var found := false
		for s in stacks:
			var a: Dictionary = s[0]
			if a.type == it.type and a.clip_type == it.clip_type and a.clip_rounds == it.clip_rounds and (not t.clip or a.rounds == it.rounds):
				s.append(it)
				found = true
				break
		if not found:
			stacks.append([it])
	return stacks

# Lays the stacks out on the ground strip as the game lays out its items: first fit, column by column.
func _ground_layout() -> Array:
	var stacks := _ground_stacks()
	var used := {}
	var out := []
	_ground_more = false
	for i in range(_ground_start, stacks.size()):
		var t: Dictionary = _types[stacks[i][0].type]
		var spot := Vector2i(-1, -1)
		for x in GROUND_COLS - t.width + 1:
			for y in GROUND_ROWS - t.height + 1:
				var free := true
				for dx in t.width:
					for dy in t.height:
						if used.has(Vector2i(x + dx, y + dy)):
							free = false
				if free:
					spot = Vector2i(x, y)
					break
			if spot.x >= 0:
				break
		if spot.x < 0:
			_ground_more = true
			break
		for dx in t.width:
			for dy in t.height:
				used[spot + Vector2i(dx, dy)] = true
		out.append([stacks[i], spot])
	return out

func _place_items() -> void:
	for c in _items_root.get_children():
		c.queue_free()
	if unit == null:
		return
	for it in map.get_unit_items(unit):
		if not _held.is_empty() and it.id == _held.id:
			continue
		var t: Dictionary = _types[it.type]
		var at := Vector2(ORIGIN[it.container]) + Vector2(it.x, it.y) * CELL
		if it.container == 2 or it.container == 3: # in the middle of the hand
			at = Vector2(ORIGIN[it.container]) + Vector2((2 - t.width) * 8, (3 - t.height) * 8)
		_items_root.add_child(_item_pic(it, at))
	for entry in _ground_layout():
		var stack: Array = entry[0]
		var spot: Vector2i = entry[1]
		var left := stack.filter(func(it): return _held.is_empty() or it.id != _held.id)
		if left.is_empty():
			continue
		var t: Dictionary = _types[left[0].type]
		var at := Vector2(ORIGIN[0]) + Vector2(spot) * CELL
		_items_root.add_child(_item_pic(left[0], at))
		if left.size() > 1:
			var n := Label.new()
			n.text = str(left.size())
			n.add_theme_font_size_override("font_size", int(6 * _k))
			n.add_theme_color_override("font_color", Color(1, 1, 0.7))
			n.add_theme_color_override("font_outline_color", Color(0, 0, 0))
			n.add_theme_constant_override("outline_size", int(_k * 1.5))
			n.position = _to_screen(at + Vector2(t.width * CELL - 8, t.height * CELL - 8))
			n.mouse_filter = Control.MOUSE_FILTER_IGNORE
			_items_root.add_child(n)

# --- Clicks -------------------------------------------------------------------------------------------------------

func _say(s: String) -> void:
	_message = s
	_message_time = Time.get_ticks_msec() / 1000.0 + 2.0
	queue_redraw()

func _gui_input(event: InputEvent) -> void:
	if not (event is InputEventMouseButton and event.pressed):
		return
	accept_event()
	var p: Vector2 = (event.position - _corner) / _k # in the game's 320 x 200
	if event.button_index == MOUSE_BUTTON_RIGHT:
		if not _held.is_empty():
			_put_back()
		elif p.y < 22.0 and p.x >= 236.0:
			_close()
		return
	if event.button_index != MOUSE_BUTTON_LEFT:
		return
	# The game's buttons.
	if p.y < 22.0 and p.x >= 236.0:
		if p.x < 273.0:
			_close()
		else:
			_put_back()
			switch_unit.emit(-1 if p.x < 297.0 else 1)
		return
	if p.x >= 236.0 and p.y >= 32.0 and p.y < 56.0:
		_unload()
		return
	if p.x >= 288.0 and p.y >= 137.0 and p.y < 152.0:
		_ground_start = 0 if not _ground_more else _ground_start + _ground_layout().size()
		_place_items()
		queue_redraw()
		return
	if _held.is_empty():
		_take(p)
	else:
		_drop(p)

func _close() -> void:
	_put_back()
	closed.emit()

func _take(p: Vector2) -> void:
	var c := _container_at(p)
	if c < 0:
		return
	if c == 0:
		for entry in _ground_layout():
			var t: Dictionary = _types[entry[0][0].type]
			var r := Rect2(Vector2(ORIGIN[0]) + Vector2(entry[1]) * CELL, Vector2(t.width, t.height) * CELL)
			if r.has_point(p):
				_hold(entry[0][0])
				return
		return
	for it in map.get_unit_items(unit):
		if it.container != c:
			continue
		var t: Dictionary = _types[it.type]
		var r := Rect2(Vector2(ORIGIN[c]) + Vector2(it.x, it.y) * CELL, Vector2(t.width, t.height) * CELL)
		if c == 2 or c == 3 or r.has_point(p):
			_hold(it)
			return

func _hold(item: Dictionary) -> void:
	_held = item
	var t: Dictionary = _types[item.type]
	_held_pic.texture = ItemPictures.picture(map, t.bigobs)
	_held_pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_held_pic.stretch_mode = TextureRect.STRETCH_SCALE
	_held_pic.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_held_pic.size = Vector2(32, 48) * _k
	_held_pic.visible = true
	_place_items()
	queue_redraw()

func _put_back() -> void:
	_held = {}
	if _held_pic:
		_held_pic.visible = false
	if _items_root:
		_place_items()
	queue_redraw()

func _drop(p: Vector2) -> void:
	var t: Dictionary = _types[_held.type]
	var c := _container_at(p)
	if c < 0:
		return
	var cell := Vector2i.ZERO
	if c != 0 and c != 2 and c != 3: # the cell under the item's top left corner, as the game finds it
		var corner := p - Vector2(t.width * CELL, t.height * CELL) * 0.5 + Vector2(7, 7)
		cell = Vector2i(((corner - Vector2(ORIGIN[c])) / CELL).floor())
	var res: Dictionary = map.inventory_move(unit, _held.id, c, cell.x, cell.y)
	if res.ok:
		_held = {}
		_held_pic.visible = false
		_place_items()
		queue_redraw()
	elif str(res.message) != "":
		_say(str(res.message))

func _unload() -> void:
	if _held.is_empty() or _held.clip_type < 0:
		return
	var res: Dictionary = map.inventory_unload(unit, _held.id)
	if res.ok:
		_held = {}
		_held_pic.visible = false
		_place_items()
		queue_redraw()
	elif str(res.message) != "":
		_say(str(res.message))

# Which container a point of the 320 x 200 screen lies in: hands are their whole box, the ground its strip.
func _container_at(p: Vector2) -> int:
	for c in [2, 3]:
		if Rect2(Vector2(ORIGIN[c]), Vector2(32, 48)).has_point(p):
			return c
	for c in [4, 5, 6, 7, 8, 9]:
		for cell in CELLS[c]:
			if Rect2(Vector2(ORIGIN[c]) + Vector2(cell) * CELL, Vector2(CELL, CELL)).has_point(p):
				return c
	if Rect2(Vector2(ORIGIN[0]), Vector2(GROUND_COLS, GROUND_ROWS) * CELL).has_point(p):
		return 0
	return -1
