extends CenterContainer
## OpenXcom PrimeGrenadeState: 24 side-turn settings, right click returns to actions.
signal chosen(turns: int)
signal cancelled
signal options_requested

const Actions := preload("res://scripts/hand_actions.gd")
var grid := GridContainer.new()

func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_STOP
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", Actions._frame(Color("03192c"), Color("468698"), Color("031225")))
	add_child(panel)
	var rows := VBoxContainer.new()
	rows.add_theme_constant_override("separation", 5)
	panel.add_child(rows)
	var title := Label.new()
	title.text = "Set Timer"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	title.custom_minimum_size.y = 50
	title.add_theme_font_size_override("font_size", 24)
	title.add_theme_color_override("font_color", Color("ffe38c"))
	title.add_theme_stylebox_override("normal", Actions._frame(Color("123c56"), Color("468698"), Color("031225")))
	rows.add_child(title)
	grid.columns = 8
	grid.add_theme_constant_override("h_separation", 4)
	grid.add_theme_constant_override("v_separation", 6)
	rows.add_child(grid)
	for n in 24:
		var b := Button.new()
		Actions.style_button(b)
		b.text = str(n)
		b.custom_minimum_size = Vector2(48, 48)
		b.add_theme_font_size_override("font_size", 21)
		b.add_theme_color_override("font_color", Color("ffe38c"))
		b.pressed.connect(_finish.bind(n))
		grid.add_child(b)
	hide()

func present() -> void:
	move_to_front()
	show()
	get_tree().paused = true

func _finish(n: int) -> void:
	if not visible: return
	hide()
	get_tree().paused = false
	if n < 0: cancelled.emit()
	else: chosen.emit(n)

func _input(event: InputEvent) -> void:
	if not visible or not event.is_pressed(): return
	if event is InputEventKey:
		get_viewport().set_input_as_handled()
		if event.keycode == KEY_ESCAPE and not event.echo: options_requested.emit()
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT:
		get_viewport().set_input_as_handled()
		_finish(-1)
