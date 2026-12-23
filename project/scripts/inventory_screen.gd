extends Control
# The inventory of an aquanaut, laid out as the game's (TACTICAL: its slot lists, 16-pixel cells on a 320 x 200
# screen), with a live 3D portrait and controls shared with the hand menu.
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

signal options_requested
signal closed
signal switch_unit(step: int)

var deployment_crew: Array = []
var layouts := preload("res://scripts/equipment_layouts.gd").new()
var _dialog: Control
var _dialog_stack: VBoxContainer
var _dialog_scale := 1.0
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
const HandMenu := preload("res://scripts/hand_actions.gd")
var _controls: Array[Button] = []
const ACTION_RECTS := [Rect2(222,2,49,18),Rect2(274,2,21,18),Rect2(298,2,21,18),
	Rect2(259,35,60,18),Rect2(263,137,56,13),Rect2(259,118,60,16),
	Rect2(0,-22,66,17),Rect2(69,-22,66,17),Rect2(139,-22,70,17),
	Rect2(212,-22,43,17),Rect2(259,-22,61,17)]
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
	_build_controls()
	_held_pic = TextureRect.new()
	_held_pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_held_pic.visible = false
	add_child(_held_pic)
	resized.connect(_layout)
	show_unit(who)
	if not deployment_crew.is_empty():
		layouts.read_templates(_types)
		var report := layouts.restore_preferences(map,deployment_crew,
			Engine.get_meta("tftd_geo_state",null) if Engine.has_meta("tftd_geo_state") else null,
			Engine.get_meta("tftd_mission",{}))
		_refresh_layout(report)

func show_unit(who: TftdUnitNode) -> void:
	_put_back()
	unit = who
	_message = ""
	_ground_start = 0
	_portrait()
	_layout()

func _layout() -> void:
	if map == null:
		return
	var top := 0 if deployment_crew.is_empty() else 22
	var extent := Vector2(320,200+top)
	_k = maxf(1.0, floorf(minf(size.x / extent.x, size.y / extent.y) * 2.0) / 2.0)
	_corner = ((size - extent * _k) * 0.5 + Vector2(0,top*_k)).floor()
	for i in _controls.size():
		var rect: Rect2 = ACTION_RECTS[i]
		var b := _controls[i]
		b.add_theme_font_size_override("font_size", roundi(_k * [7.,10.,10.,6.5,5.5,6.,6.4,6.4,6.4,6.4,6.4][i]))
		b.position = _to_screen(rect.position)
		b.size = rect.size*_k
	_place_items()
	queue_redraw()

# --- Pictures -----------------------------------------------------------------------------------------------------

var _view: SubViewport
var _diver: TftdUnitNode

func _portrait() -> void:
	if not _view:
		_view = SubViewport.new()
		_view.size = Vector2i(400, 640)
		_view.own_world_3d = true
		_view.transparent_bg = true
		_view.msaa_3d = Viewport.MSAA_4X
		_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		add_child(_view)
		var camera := Camera3D.new()
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = 2.95
		camera.environment = Environment.new()
		camera.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		camera.environment.ambient_light_color = Color(.78,.88,1.)
		camera.environment.ambient_light_energy = .48
		camera.environment.tonemap_mode = Environment.TONE_MAPPER_ACES
		_view.add_child(camera)
		camera.position = Vector3(.85,1.56,-5)
		camera.look_at(Vector3(0,1.31,0))
		for key in [[Vector3(-2,4,-3),1.32,Color(1,.93,.83)],[Vector3(2,3,1),1.75,Color(.50,.85,1)],[Vector3(2,0,-3),.53,Color(.76,.91,1)]]:
			var light := DirectionalLight3D.new()
			light.light_energy = key[1]
			light.light_color = key[2]
			_view.add_child(light)
			light.position = key[0]
			light.look_at(Vector3.ZERO)
	if _diver: _diver.free()
	_diver = TftdUnitNode.make(unit.get_type_key())
	if _diver:
		_view.add_child(_diver)
		_diver.set_look(unit.get_look())
		_diver.set_yaw(-.10)

func _build_controls() -> void:
	var labels := ["Done", "❮", "❯", "Unload", "More  ›"]
	var hints := ["Close inventory", "Previous aquanaut", "Next aquanaut",
		"Pick up a loaded weapon, then unload it", "Next page of ground items"]
	if not deployment_crew.is_empty():
		labels[0] = "Deploy"
		labels.append("Clear kit")
		hints.append("Return this aquanaut’s gear to the shared equipment pool")
		hints[0] = "Start the mission with these loadouts"
		labels.append_array(["Save Template","Load Template","Copy Equipment","Paste","Apply to All"])
		hints.append_array(["Save this layout by name (Ctrl+S)","Choose a saved layout (Ctrl+L)",
			"Copy this aquanaut’s equipment (Ctrl+C)","Use the copied layout on this aquanaut (Ctrl+V)",
			"Use this aquanaut’s layout for the squad"])
	for i in labels.size():
		var b := Button.new()
		HandMenu.style_button(b)
		b.text = labels[i]
		b.tooltip_text = hints[i]
		b.add_theme_color_override("font_color", Color("ffe38c"))
		b.add_theme_color_override("font_hover_color", Color("fff4c2"))
		b.add_theme_color_override("font_pressed_color", Color("ffdc81"))
		b.add_theme_color_override("font_disabled_color", Color("80a5b5"))
		b.add_theme_stylebox_override("disabled", HandMenu._frame(Color("0b2336"),Color("25495c"),Color("031225")))
		b.add_theme_constant_override("outline_size", 2)
		b.pressed.connect(_action.bind(i))
		b.gui_input.connect(_button_input.bind(i))
		_controls.append(b)
		add_child(b)
	if not deployment_crew.is_empty():
		_controls[9].disabled=true
		_controls[10].disabled=deployment_crew.size()<2

func _button_input(event: InputEvent, i: int) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
		if not _held.is_empty(): _put_back()
		elif i < 3 and deployment_crew.is_empty(): _close()

func _input(event: InputEvent) -> void:
	if deployment_crew.is_empty() or not event is InputEventKey or not event.pressed or event.echo: return
	if is_instance_valid(_dialog):
		if event.keycode==KEY_ESCAPE:
			_dismiss()
			get_viewport().set_input_as_handled()
		return
	if event.ctrl_pressed:
		var shortcut := [KEY_S,KEY_L,KEY_C,KEY_V].find(event.keycode)
		if shortcut>=0:
			_action(6+shortcut)
			get_viewport().set_input_as_handled()
		return
	match event.keycode:
		KEY_ESCAPE: options_requested.emit()
		KEY_LEFT: _action(1)
		KEY_RIGHT, KEY_TAB: _action(1 if event.shift_pressed else 2)
		_: return
	get_viewport().set_input_as_handled()

func _action(i: int) -> void:
	if is_instance_valid(_dialog): return
	if i>=6:
		if deployment_crew.is_empty() or not map.has_meta("equipment_pool"): return
		_put_back()
	match i:
		6: _template_picker(true)
		7: _template_picker(false)
		8:
			layouts.copied=layouts.capture(map,unit)
			_controls[9].disabled=false
			_say("Equipment copied")
		9:
			if layouts.copied!=null: _apply_template(layouts.copied)
		10: _confirm_all()
		0: _close()
		1, 2:
			_put_back()
			switch_unit.emit(-1 if i == 1 else 1)
		3: _unload()
		5:
			if deployment_crew.is_empty() or not map.has_meta("equipment_pool"): return
			_put_back()
			for it in map.get_unit_items(unit):
				map.inventory_move(unit, it.id, 0, 0, 0)
			_ground_start = 0
			_place_items()
			queue_redraw()
		4:
			_ground_start = 0 if not _ground_more else _ground_start + _ground_layout().size()
			_place_items()
			queue_redraw()

# --- Drawing ------------------------------------------------------------------------------------------------------

func _to_screen(p: Vector2) -> Vector2:
	return _corner + p * _k

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.0, 0.02, 0.06, 0.94))
	if _view and _diver:
		draw_texture_rect(_view.get_texture(), Rect2(_to_screen(Vector2(40, 14)), Vector2(80, 128)*_k), false)
	var edge := Color(0.36, 0.62, 0.78)
	for c in CONTAINERS:
		var o: Vector2 = ORIGIN[c]
		if c == 2 or c == 3:
			draw_rect(Rect2(_to_screen(o), Vector2(32, 48) * _k), edge, false, maxf(1.0, _k * 0.5))
		else:
			for cell in CELLS[c]:
				draw_rect(Rect2(_to_screen(o + Vector2(cell) * CELL), Vector2(CELL, CELL) * _k), edge, false, maxf(1.0, _k * 0.5))
		_text("MOUNT" if c==2 and unit and ItemPictures.MOUNTS.has(unit.get_type_key()) else NAMES[c], o + Vector2(0, -7), 5.0, Color(0.55, 0.8, 0.95))
	for x in GROUND_COLS:
		for y in GROUND_ROWS:
			draw_rect(Rect2(_to_screen(Vector2(ORIGIN[0]) + Vector2(x, y) * CELL), Vector2(CELL, CELL) * _k), Color(edge, 0.45), false, maxf(1.0, _k * 0.5))
	_text("GROUND" if deployment_crew.is_empty() else "SQUAD EQUIPMENT", Vector2(0, 145), 5.0, Color(0.55, 0.8, 0.95))
	if unit:
		if unit.has_meta("sws_ammo") and _held.is_empty():
			_text("ROUNDS", Vector2(272, 58), 5.0, Color("ccefff"))
			_text("%d / %d" % [unit.get_meta("sws_ammo"),unit.get_meta("sws_capacity")], Vector2(272, 67), 6.0, Color("ffe38c"))
		_text(str(unit.name).replace("_", " ").to_upper(), Vector2(36, 4), 9.0, Color(1, 1, 1))
		if deployment_crew.is_empty():
			_text("%d TU" % unit.get_tu(), Vector2(261, 24), 6.0, Color(1.0, 1.0, 0.6))
		else:
			_text("EQUIP SQUAD   %d / %d" % [deployment_crew.find(unit)+1, deployment_crew.size()], Vector2(222, 23), 6.0, Color("ffe38c"))
			if _held.is_empty() and _message.is_empty():
				_text("Share gear below. No TU cost.", Vector2(106, 143), 5.5, Color("b1d9ea"))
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
	if _message != "" and Time.get_ticks_msec() / 1000.0 < _message_time:
		_text(_message, Vector2(70, 188 - 46), 7.0, Color(1.0, 0.45, 0.35))

func _text(s: String, at: Vector2, px: float, colour: Color) -> void:
	var fs := int(px * _k)
	draw_string_outline(_font, _to_screen(at) + Vector2(0, fs), s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, int(_k), Color(0, 0, 0, 0.9))
	draw_string(_font, _to_screen(at) + Vector2(0, fs), s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, colour)

func _process(_delta: float) -> void:
	if _controls.is_empty(): return
	_controls[3].disabled = _held.is_empty() or _held.clip_type < 0
	_controls[4].disabled = not _ground_more and _ground_start == 0
	_controls[4].text = "‹  First" if _ground_start > 0 and not _ground_more else "More  ›"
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
	if item.fuse >= 0:
		var marker := Label.new()
		marker.text = "!"
		marker.mouse_filter = Control.MOUSE_FILTER_IGNORE
		marker.add_theme_font_size_override("font_size", int(10 * _k))
		marker.add_theme_color_override("font_color", Color("ffb441"))
		marker.add_theme_constant_override("outline_size", 4)
		marker.position = Vector2(9, 12) * _k
		r.add_child(marker)
		var pulse := create_tween().bind_node(marker).set_loops()
		pulse.tween_property(marker, "modulate:a", 0.35, 0.4)
		pulse.tween_property(marker, "modulate:a", 1.0, 0.4)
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
			if it.fuse < 0 and a.fuse < 0 and a.type == it.type and a.clip_type == it.clip_type and a.clip_rounds == it.clip_rounds and (not t.clip or a.rounds == it.rounds):
				s.append(it)
				found = true
				break
		if not found:
			stacks.append([it])
	return stacks

# Lays the stacks out on the ground strip as the game lays out its items: first fit, column by column.
func _ground_layout() -> Array:
	var stacks := _ground_stacks()
	if _ground_start >= stacks.size(): _ground_start = 0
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
	if ItemPictures.MOUNTS.has(unit.get_type_key()):
		var mount:=TextureRect.new()
		mount.name="FixedWeapon"
		mount.texture=ItemPictures.mount(unit.get_type_key())
		mount.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
		mount.texture_filter=CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		mount.size=Vector2(32,48)*_k
		mount.position=_to_screen(Vector2(ORIGIN[2]))
		mount.mouse_filter=Control.MOUSE_FILTER_IGNORE
		_items_root.add_child(mount)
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
		return
	if event.button_index != MOUSE_BUTTON_LEFT:
		return
	if _held.is_empty():
		_take(p)
	else:
		_drop(p)

func _close() -> void:
	_put_back()
	if not deployment_crew.is_empty(): layouts.remember(map)
	closed.emit()

func _take(p: Vector2) -> void:
	var c := _container_at(p)
	if c==2 and ItemPictures.MOUNTS.has(unit.get_type_key()):
		_say("%s • Fixed weapon"%ItemPictures.LABELS[unit.get_type_key()])
		return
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
	if c==2 and ItemPictures.MOUNTS.has(unit.get_type_key()):
		_say("%s • Fixed weapon"%ItemPictures.LABELS[unit.get_type_key()])
		return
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

# Pre-mission layouts. The modal belongs to this screen so closing it never
# unpauses the battlefield or passes a click through to the inventory.
func _dismiss() -> void:
	if not is_instance_valid(_dialog): return
	_dialog.hide()
	_dialog.queue_free()
	_dialog=null

func _dialog_button(row: Control, caption: String, action: Callable) -> Button:
	var b := Button.new()
	HandMenu.style_button(b)
	b.text=caption
	b.size_flags_horizontal=SIZE_EXPAND_FILL
	b.custom_minimum_size.y=34*_dialog_scale
	b.add_theme_font_size_override("font_size",roundi(15*_dialog_scale))
	b.add_theme_color_override("font_color",Color("ffe38c"))
	b.pressed.connect(action)
	row.add_child(b)
	return b

func _dialog_label(caption: String, heading:=false) -> Label:
	var label := Label.new()
	label.text=caption
	label.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	label.add_theme_font_size_override("font_size",roundi((21 if heading else 15)*_dialog_scale))
	label.add_theme_color_override("font_color",Color("ffe38c") if heading else Color("c3e6f2"))
	_dialog_stack.add_child(label)
	return label

func _modal(title: String) -> void:
	_dismiss()
	_dialog_scale=clampf(minf(size.y/800.0,size.x/1100.0),0.65,2.0)
	var veil := ColorRect.new()
	_dialog=veil
	veil.name="EquipmentDialog"
	veil.color=Color("020b19d9")
	add_child(veil)
	veil.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	var center := CenterContainer.new()
	veil.add_child(center)
	center.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	var panel := PanelContainer.new()
	var style := HandMenu._frame(Color("081e32"),Color("468698"),Color("031225"))
	style.set_content_margin_all(18*_dialog_scale)
	panel.add_theme_stylebox_override("panel",style)
	panel.custom_minimum_size.x=480*_dialog_scale
	center.add_child(panel)
	_dialog_stack=VBoxContainer.new()
	_dialog_stack.add_theme_constant_override("separation",roundi(11*_dialog_scale))
	panel.add_child(_dialog_stack)
	_dialog_label(title,true)

func _buttons() -> HBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation",roundi(9*_dialog_scale))
	_dialog_stack.add_child(row)
	return row

func _template_picker(saving: bool) -> void:
	_modal("Save Template" if saving else "Load Template")
	var names := layouts.templates.keys()
	names.sort()
	if layouts._read_error and saving:
		_dialog_label("The saved templates file could not be read. It has been left unchanged.")
		_dialog_button(_buttons(),"Back",_dismiss)
		return
	if not saving and names.is_empty():
		_dialog_label("Save a template from an equipped aquanaut first.")
		_dialog_button(_buttons(),"Back",_dismiss)
		return
	var input := LineEdit.new()
	input.max_length=40
	input.placeholder_text="Template name"
	input.add_theme_font_size_override("font_size",roundi(17*_dialog_scale))
	_dialog_stack.add_child(input)
	input.visible=saving
	var list := ItemList.new()
	list.custom_minimum_size.y=185*_dialog_scale
	list.add_theme_font_size_override("font_size",roundi(16*_dialog_scale))
	list.add_theme_constant_override("v_separation",roundi(6*_dialog_scale))
	for title in names: list.add_item(title)
	list.visible=not names.is_empty()
	_dialog_stack.add_child(list)
	var status := _dialog_label("Choose a name or select a template to replace." if saving else "Replaces this aquanaut’s current kit using available supplies.")
	var row := _buttons()
	_dialog_button(row,"Cancel",_dismiss)
	var accept := _dialog_button(row,"Save" if saving else "Load",func():
		var title := input.text.strip_edges()
		if title.is_empty(): return
		if saving:
			if not layouts.save_template(title,layouts.capture(map,unit)):
				status.text="Could not save. Check your equipment template file."
				return
			_dismiss()
			_say("Template saved")
		else:
			_dismiss()
			_apply_template(layouts.templates[title]))
	accept.disabled=true
	var choose := func(value: String):
		var title := value.strip_edges()
		accept.disabled=title.is_empty()
		if saving: accept.text="Replace" if layouts.templates.has(title) else "Save"
	list.item_selected.connect(func(i):
		input.text=names[i]
		choose.call(input.text))
	input.text_changed.connect(choose)
	input.text_submitted.connect(func(_value):
		if not accept.disabled and accept.text=="Save": accept.pressed.emit())
	if saving: input.grab_focus()
	else:
		list.select(0)
		list.item_selected.emit(0)
		list.grab_focus()

func _confirm_all() -> void:
	_modal("Apply to All")
	_dialog_label("Replace the other %d kits with %s’s current layout? Items will be shared in squad order. Any shortages will be listed." % [deployment_crew.size()-1,str(unit.name).replace("_"," ")])
	var row := _buttons()
	_dialog_button(row,"Cancel",_dismiss)
	_dialog_button(row,"Apply to All",func():
		_dismiss()
		var people := deployment_crew.filter(func(u): return u!=unit)
		var layout := layouts.capture(map,unit)
		_refresh_layout(layouts.apply(map,people,people.map(func(_u): return layout))))

func _apply_template(layout: Array) -> void:
	_refresh_layout(layouts.apply(map,[unit],[layout]))

func _refresh_layout(report: Array) -> void:
	_ground_start=0
	_place_items()
	queue_redraw()
	if report.is_empty(): return
	_modal("Missing equipment")
	_dialog_label("Available gear has been assigned. These items could not be equipped.")
	var details := RichTextLabel.new()
	details.custom_minimum_size.y=160*_dialog_scale
	details.add_theme_font_size_override("normal_font_size",roundi(15*_dialog_scale))
	details.text="\n\n".join(report)
	_dialog_stack.add_child(details)
	_dialog_button(_buttons(),"OK",_dismiss)
