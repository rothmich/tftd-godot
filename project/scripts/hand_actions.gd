extends Control
## A hand action takes two lines. The lower line holds accuracy and time.
signal id_pressed(id: int)
var stack := VBoxContainer.new()

func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_STOP
	stack.add_theme_constant_override("separation", 3)
	add_child(stack)
	hide()

func clear() -> void:
	for child in stack.get_children():
		stack.remove_child(child)
		child.queue_free()

static func _frame(fill: Color, top: Color, bottom: Color) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = fill
	box.set_border_width_all(2)
	box.border_color = top
	box.shadow_color = bottom
	box.shadow_offset = Vector2(2, 2)
	box.shadow_size = 2
	return box

static func style_button(b: Button) -> void:
	b.focus_mode = FOCUS_NONE
	b.add_theme_stylebox_override("normal", _frame(Color("123c56"),Color("468698"),Color("031225")))
	b.add_theme_stylebox_override("hover", _frame(Color("195978"),Color("87d6de"),Color("041629")))
	b.add_theme_stylebox_override("pressed", _frame(Color("0b2f48"),Color("ffdc81"),Color("031225")))

func action(id: int, title: String, tu: int, chance := -1) -> void:
	var b := Button.new()
	style_button(b)
	b.custom_minimum_size = Vector2(236, 53)
	var detail := "Accuracy  %d%%" % chance if chance >= 0 else ""
	for row in [[title,8,3,18,Color("ffe38c")],[detail,9,28,14,Color("ade9f1")],["TUs  %d" % tu,157,28,14,Color("ade9f1")]]:
		var label := Label.new()
		label.text = row[0]
		label.position = Vector2(row[1],row[2])
		label.add_theme_font_size_override("font_size",row[3])
		label.add_theme_color_override("font_color",row[4])
		label.add_theme_constant_override("outline_size",3)
		label.mouse_filter = MOUSE_FILTER_IGNORE
		b.add_child(label)
	b.pressed.connect(func():
		hide()
		id_pressed.emit(id))
	stack.add_child(b)

func present(at: Vector2) -> void:
	stack.reset_size()
	var extent := stack.get_combined_minimum_size()
	stack.size = extent
	stack.position = (at-Vector2(extent.x*.5,extent.y+8)).clamp(Vector2(6,6),(size-extent-Vector2(6,6)).max(Vector2(6,6)))
	move_to_front()
	show()

func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		accept_event()
		hide()

func _input(event: InputEvent) -> void:
	if not visible: return
	if event is InputEventKey and event.pressed:
		if event.keycode == KEY_ESCAPE: return # handled by the battle controller
		get_viewport().set_input_as_handled()
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT and event.pressed:
		get_viewport().set_input_as_handled()
		hide()
