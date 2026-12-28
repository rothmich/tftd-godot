extends Control
## High DPI orbital command strip for the Geoscape. This intentionally remains a
## self-contained Control so the host can attach it beside the legacy KitScreen.

const GeoClock = preload("res://geoscape/geo_clock.gd")

const NAV_ITEMS := [
	["intercept", "INTERCEPT", "target"],
	["bases", "BASES", "base"],
	["graphs", "GRAPHS", "chart"],
	["ufopaedia", "UFOPAEDIA", "archive"],
	["options", "OPTIONS", "sliders"],
	["funding", "FUNDING", "signal"],
]
const MODE_NAMES := ["ORBIT", "SEABED", "CHART"]
const INK := Color("080f19")
const INK_RAISED := Color("0c1723")
const LINE := Color("1b2a38")
const MUTED := Color("718293")
const IVORY := Color("e1e6e4")
const CYAN := Color("62c8cf")
const AMBER := Color("dfae63")

var host: Node
var _clock_label: Label
var _date_label: Label
var _funds_label: Label
var _mode_buttons: Array[Button] = []
var _speed_buttons: Array[Button] = []
var _pause_button: Button
var _ui_scale := 1.0
var _last_speed := -1
var _last_mode := -1
var _last_paused := false
var _tilt_button: Button
var _last_tilt := false
var _all_buttons: Array[Node] = []


func setup(parent_geo: Node) -> void:
	host = parent_geo
	name = "OrbitPanel"
	set_anchors_preset(Control.PRESET_RIGHT_WIDE)
	anchor_left = 1.0
	anchor_right = 1.0
	anchor_top = 0.0
	anchor_bottom = 1.0
	offset_right = 0.0
	offset_top = 0.0
	offset_bottom = 0.0
	# setup() runs while detached, so use the display size until _ready has a viewport.
	custom_minimum_size.x = 64.0 * DisplayServer.window_get_size().y / 200.0
	offset_left = -custom_minimum_size.x
	_ui_scale = maxf(DisplayServer.window_get_size().y / 720.0, 0.1)
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_NONE
	# Only this control uses a supersampled face. Keep the rest of the game theme intact.
	if ThemeDB.fallback_font is FontFile:
		var face := ThemeDB.fallback_font.duplicate() as FontFile
		face.oversampling = 3.
		theme = Theme.new()
		theme.default_font = face
	_build()
	_all_buttons = find_children("*","BaseButton",true,false)
	_sync_state()


func _ready() -> void:
	if not get_viewport().size_changed.is_connected(_resize_panel):
		get_viewport().size_changed.connect(_resize_panel)
	_resize_panel()


func _resize_panel() -> void:
	if not is_inside_tree():
		return
	var viewport_size := get_viewport_rect().size
	custom_minimum_size.x = viewport_size.y * 0.32
	offset_left = -custom_minimum_size.x
	_ui_scale = maxf(viewport_size.y / 720.0, 0.1)
	if get_child_count() > 0:
		var design_body := get_child(0) as Control
		design_body.scale = Vector2.ONE * _ui_scale
		design_body.position = Vector2.ZERO
	queue_redraw()


func _build() -> void:
	var design_body := Control.new()
	design_body.name = "DesignBody"
	design_body.size = Vector2(230.4, 720.0)
	design_body.clip_contents = true
	design_body.mouse_filter = Control.MOUSE_FILTER_PASS
	add_child(design_body)
	var body := VBoxContainer.new()
	body.position = Vector2(15, 15)
	body.size = Vector2(202.4, 690)
	body.add_theme_constant_override("separation", 0)
	body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	design_body.add_child(body)

	var mast := HBoxContainer.new()
	mast.custom_minimum_size.y = 40
	mast.add_theme_constant_override("separation", 11)
	body.add_child(mast)
	var emblem := _emblem()
	mast.add_child(emblem)
	var title_stack := VBoxContainer.new()
	title_stack.add_theme_constant_override("separation", 2)
	title_stack.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mast.add_child(title_stack)
	title_stack.add_child(_label("X-COM", 15, IVORY, true))
	title_stack.add_child(_label("GLOBAL COMMAND", 9, MUTED, true))

	var rule := _rule()
	body.add_child(rule)
	var live := HBoxContainer.new()
	live.custom_minimum_size.y = 27
	live.alignment = BoxContainer.ALIGNMENT_CENTER
	live.add_theme_constant_override("separation", 8)
	body.add_child(live)
	var live_dot := ColorRect.new()
	live_dot.color = CYAN
	live_dot.custom_minimum_size = Vector2(5, 5)
	live_dot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	live.add_child(live_dot)
	live.add_child(_label("AVAILABLE FUNDS", 9, MUTED, true))
	live.add_spacer(false)
	_funds_label = _label("$0", 10, AMBER, true)
	live.add_child(_funds_label)

	body.add_child(_section_heading("COMMAND", "01"))
	for item in NAV_ITEMS:
		var row := _nav_button(item[0], item[1], item[2])
		body.add_child(row)

	body.add_child(_rule())
	body.add_child(_section_heading("GLOBE LAYER", "02"))
	var modes := HBoxContainer.new()
	modes.custom_minimum_size.y = 34
	modes.add_theme_constant_override("separation", 3)
	body.add_child(modes)
	for i in MODE_NAMES.size():
		var b := _make_button(MODE_NAMES[i], true)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.custom_minimum_size.y = 32
		b.pressed.connect(_select_mode.bind(i))
		modes.add_child(b)
		_mode_buttons.append(b)

	body.add_child(_rule())
	body.add_child(_section_heading("MISSION TIME", "03"))
	var clock_box := VBoxContainer.new()
	clock_box.custom_minimum_size.y = 65
	clock_box.add_theme_constant_override("separation", 3)
	body.add_child(clock_box)
	_clock_label = _label("00:00:00", 22, IVORY, true)
	_clock_label.add_theme_font_size_override("font_size", 22)
	clock_box.add_child(_clock_label)
	_date_label = _label("01 JAN 2040  ·  DAY 001", 10, MUTED, true)
	clock_box.add_child(_date_label)

	var speed_head := HBoxContainer.new()
	speed_head.custom_minimum_size.y = 27
	speed_head.alignment = BoxContainer.ALIGNMENT_CENTER
	speed_head.add_child(_label("TIME COMPRESSION", 9, MUTED, true))
	speed_head.add_spacer(false)
	_pause_button = _make_button("Ⅱ  PAUSE", true)
	_pause_button.custom_minimum_size = Vector2(70, 25)
	_pause_button.pressed.connect(_toggle_pause)
	speed_head.add_child(_pause_button)
	body.add_child(speed_head)
	var speeds := GridContainer.new()
	speeds.columns = 3
	speeds.add_theme_constant_override("h_separation", 4)
	speeds.add_theme_constant_override("v_separation", 4)
	body.add_child(speeds)
	for i in GeoClock.SPEEDS.size():
		var b := _make_button(str(GeoClock.SPEEDS[i][0]).to_upper(), true)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.custom_minimum_size.y = 29
		b.pressed.connect(_dispatch.bind("speed%d" % i))
		speeds.add_child(b)
		_speed_buttons.append(b)

	body.add_child(_rule())
	body.add_child(_section_heading("ORBITAL VIEW", "04"))
	var view_row := HBoxContainer.new()
	view_row.custom_minimum_size.y = 81
	view_row.add_theme_constant_override("separation", 12)
	body.add_child(view_row)
	var pad := GridContainer.new()
	pad.columns = 3
	pad.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pad.add_theme_constant_override("h_separation", 3)
	pad.add_theme_constant_override("v_separation", 3)
	view_row.add_child(pad)
	for id in ["", "up", "", "left", "tilt", "right", "", "down", ""]:
		if id == "tilt":
			_tilt_button = _make_button("TILT", true)
			_tilt_button.pressed.connect(host._toggle_tilt)
			_tilt_button.tooltip_text = "Look across the terrain (T)"
			pad.add_child(_tilt_button)
		elif id.is_empty():
			var gap := Control.new()
			gap.custom_minimum_size = Vector2(28, 22)
			pad.add_child(gap)
		else:
			var glyph: String = {"up":"↑", "down":"↓", "left":"←", "right":"→"}[id]
			var b := _make_button(glyph, true)
			b.custom_minimum_size = Vector2(28, 23)
			b.pressed.connect(_dispatch.bind(id))
			pad.add_child(b)
	var zoom_stack := VBoxContainer.new()
	zoom_stack.custom_minimum_size.x = 47
	zoom_stack.add_theme_constant_override("separation", 4)
	view_row.add_child(zoom_stack)
	var zin := _make_button("+", true)
	zin.custom_minimum_size = Vector2(45, 34)
	zin.pressed.connect(_dispatch.bind("zoom_in"))
	zoom_stack.add_child(zin)
	var zout := _make_button("−", true)
	zout.custom_minimum_size = Vector2(45, 34)
	zout.pressed.connect(_dispatch.bind("zoom_out"))
	zoom_stack.add_child(zout)
	var hint := _label("Drag to rotate   ·   Right-drag to tilt\nWheel zoom   ·   T tilt   ·   L labels", 10, MUTED)
	hint.custom_minimum_size.y = 43
	hint.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	body.add_child(hint)


func _process(_delta: float) -> void:
	_sync_state()


func _sync_state() -> void:
	if host == null or not is_instance_valid(host):
		return
	visible = not host.has_node("CampaignDesk")
	if not visible:
		return
	var dialog: Variant = host.get("_dialog")
	var blocked: bool = dialog is Control and dialog.visible
	for child in _all_buttons:
		(child as BaseButton).disabled = blocked or (host.get("picking") and child not in _mode_buttons)
	var state: Variant = host.get("state")
	if state != null and state.get("clock") != null:
		_funds_label.text = _format_currency(int(state.get("funds")))
		var clock: Variant = state.get("clock")
		var calendar: Dictionary = clock.now()
		var time_text := "%02d:%02d:%02d" % [calendar.hour, calendar.minute, calendar.second]
		if _clock_label.text != time_text:
			_clock_label.text = time_text
		var date_text := "%02d %s %04d  ·  DAY %03d" % [calendar.day,
			str(GeoClock.MONTHS[calendar.month - 1]).to_upper().left(3), calendar.year, calendar.day_of_year + 1]
		if _date_label.text != date_text:
			_date_label.text = date_text
		var paused := bool(clock.get("paused"))
		if paused != _last_paused:
			_pause_button.text = "▶  RESUME" if paused else "Ⅱ  PAUSE"
			_last_paused = paused
		var speed := int(clock.get("speed"))
		if speed != _last_speed:
			for i in _speed_buttons.size():
				_style_button(_speed_buttons[i], i == speed)
			_last_speed = speed
	if _last_tilt != host._tilted:
		_last_tilt = host._tilted
		_style_button(_tilt_button,_last_tilt)
	var mode := int(host.get("_earth_mode"))
	if mode != _last_mode:
		for i in _mode_buttons.size():
			_style_button(_mode_buttons[i], i == mode)
		_last_mode = mode


func _format_currency(amount: int) -> String:
	var digits := str(absi(amount))
	var grouped := ""
	while digits.length() > 3:
		grouped = "," + digits.right(3) + grouped
		digits = digits.substr(0, digits.length() - 3)
	grouped = digits + grouped
	return ("−$" if amount < 0 else "$") + grouped


func _dispatch(id: String) -> void:
	if host == null or bool(host.get("picking")) or host._dialog.visible or host.has_node("CampaignDesk"):
		return
	host.call("_on_panel", id)
	_sync_state()


func _select_mode(index: int) -> void:
	if host != null and not host._dialog.visible:
		host.call("_set_earth_mode", index)
		_sync_state()


func _toggle_pause() -> void:
	if host == null or bool(host.get("picking")) or host._dialog.visible or host.has_node("CampaignDesk"):
		return
	var dialog: Variant = host.get("_dialog")
	if dialog is Control and dialog.visible:
		return
	var state: Variant = host.get("state")
	if state != null and state.get("clock") != null:
		var clock: Variant = state.get("clock")
		clock.set("paused", not bool(clock.get("paused")))
	_sync_state()


func _label(value: String, point_size: int, colour: Color, tracked: bool = false) -> Label:
	var label := Label.new()
	label.text = value
	label.add_theme_color_override("font_color", colour)
	label.add_theme_font_size_override("font_size", point_size)
	if tracked:
		label.add_theme_constant_override("outline_size", 0)
	return label


func _rule() -> Control:
	var rule := ColorRect.new()
	rule.color = LINE
	rule.custom_minimum_size.y = 1
	rule.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return rule


func _section_heading(name_text: String, number: String) -> Control:
	var row := HBoxContainer.new()
	row.custom_minimum_size.y = 29
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_child(_label(name_text, 9, MUTED, true))
	row.add_spacer(false)
	row.add_child(_label(number, 9, CYAN, true))
	return row


func _make_button(text_value: String, quiet: bool) -> Button:
	var b := Button.new()
	b.text = text_value
	b.flat = false
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.add_theme_font_size_override("font_size", 10)
	b.add_theme_color_override("font_color", IVORY if not quiet else Color("aab7bd"))
	b.add_theme_color_override("font_hover_color", Color("ffffff"))
	b.add_theme_color_override("font_pressed_color", CYAN)
	var normal := _stylebox(Color.TRANSPARENT, LINE)
	var hover := _stylebox(Color("132432"), Color("396170"))
	var pressed := _stylebox(Color("12333b"), CYAN)
	b.add_theme_stylebox_override("normal", normal)
	b.add_theme_stylebox_override("hover", hover)
	b.add_theme_stylebox_override("pressed", pressed)
	b.add_theme_stylebox_override("focus", normal)
	return b


func _stylebox(fill: Color, border: Color) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = fill
	box.border_color = border
	box.set_border_width_all(1)
	box.set_corner_radius_all(2)
	box.content_margin_left = 5
	box.content_margin_right = 5
	box.content_margin_top = 3
	box.content_margin_bottom = 3
	return box


func _style_button(button: Button, selected: bool) -> void:
	button.add_theme_stylebox_override("normal", _stylebox(Color("12333b") if selected else Color("0a131d"), CYAN if selected else LINE))
	button.add_theme_color_override("font_color", IVORY if selected else Color("93a2ad"))


func _nav_button(id: String, label_text: String, icon_name: String) -> Control:
	var button := Button.new()
	button.flat = false
	button.focus_mode = Control.FOCUS_NONE
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	button.custom_minimum_size.y = 32
	button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	button.add_theme_font_size_override("font_size", 12)
	button.add_theme_color_override("font_color", IVORY)
	button.add_theme_color_override("font_hover_color", Color("ffffff"))
	button.add_theme_stylebox_override("normal", _stylebox(Color.TRANSPARENT, Color.TRANSPARENT))
	button.add_theme_stylebox_override("hover", _stylebox(Color("111d28"), Color("1c303d")))
	button.add_theme_stylebox_override("pressed", _stylebox(Color("102c33"), CYAN))
	button.text = label_text
	for state in ["normal","hover","pressed","disabled"]:
		var style := button.get_theme_stylebox("normal" if state == "disabled" else state).duplicate() as StyleBoxFlat
		style.content_margin_left = 35.
		button.add_theme_stylebox_override(state,style)
	button.pressed.connect(_dispatch.bind(id))
	var icon := _VectorIcon.new()
	icon.mouse_filter = MOUSE_FILTER_IGNORE
	icon.icon_name = icon_name
	icon.custom_minimum_size = Vector2(17, 17)
	icon.position = Vector2(6, 6)
	button.add_child(icon)
	return button


func _emblem() -> Control:
	var icon := _VectorIcon.new()
	icon.icon_name = "planet"
	icon.tint = CYAN
	icon.custom_minimum_size = Vector2(31, 31)
	return icon


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), INK)
	draw_rect(Rect2(Vector2.ZERO, Vector2(1.0, size.y)), LINE)
	draw_rect(Rect2(Vector2(1, 0), Vector2(2, size.y)), Color(CYAN, 0.17))


class _VectorIcon extends Control:
	var icon_name := "planet"
	var tint := Color("9aabb4")

	func _draw() -> void:
		var c := tint
		var center := size * 0.5
		var r := minf(size.x, size.y) * 0.34
		if icon_name in ["target", "planet"]:
			draw_arc(center, r, 0, TAU, 28, c, 1.3, true)
			draw_line(Vector2(center.x-r-3, center.y), Vector2(center.x+r+3, center.y), c, 1.1, true)
			draw_line(Vector2(center.x, center.y-r-3), Vector2(center.x, center.y+r+3), c, 1.1, true)
			if icon_name == "planet":
				draw_arc(center, r+3, -0.55, 2.6, 28, c, 1.1, true)
		elif icon_name == "base":
			draw_rect(Rect2(center.x-r, center.y-r, r*2, r*2), c, false, 1.2)
			draw_line(center+Vector2(-r, 0), center+Vector2(r,0), c, 1.1, true)
			draw_line(center+Vector2(0,-r), center+Vector2(0,r), c, 1.1, true)
		elif icon_name == "chart":
			draw_line(Vector2(3,size.y-3), Vector2(size.x-2,size.y-3), c, 1.1, true)
			draw_line(Vector2(3,size.y-3), Vector2(3,3), c, 1.1, true)
			draw_polyline(PackedVector2Array([Vector2(5,size.y-6), Vector2(9,size.y-11), Vector2(12,size.y-8), Vector2(18,4)]), c, 1.4, true)
		elif icon_name == "archive":
			draw_rect(Rect2(3,4,size.x-6,size.y-8), c, false, 1.1)
			for y in [7.0, 11.0, 15.0]: draw_line(Vector2(6,y), Vector2(size.x-6,y), c, 1.0, true)
		elif icon_name == "sliders":
			for pair in [[4.0,8.0],[9.0,13.0],[14.0,6.0]]:
				var y: float = pair[0]
				draw_line(Vector2(3,y), Vector2(size.x-3,y), c, 1.0, true)
				draw_circle(Vector2(pair[1],y), 1.8, c)
		elif icon_name == "signal":
			draw_arc(Vector2(center.x, size.y-2), r, -PI, 0.0, 16, c, 1.2, true)
			draw_arc(Vector2(center.x, size.y-2), r*0.57, -PI, 0.0, 16, c, 1.2, true)
			draw_circle(Vector2(center.x,size.y-3),1.5,c)
