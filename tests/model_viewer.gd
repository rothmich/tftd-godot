extends SceneTree
# Look at every unit model by hand: drag to turn, wheel to zoom, left/right for the next one,
# up/down to move the view, space to aim.
# godot --path project --script ../tests/model_viewer.gd [-- <type> [screenshot.png]]
const TYPES := [["TDXCOM_0", "Aquanaut"], ["TDXCOM_0F", "Aquanaut, female"], ["TDXCOM_1", "Plastic Aqua-Armour"],
	["TDXCOM_1F", "Plastic Aqua-Armour, female"], ["TDXCOM_2", "Ion Armour"], ["TDXCOM_2F", "Ion Armour, female"],
	["AQUA", "Aquatoid"], ["GILLMAN", "Gillman"], ["LOBSTER", "Lobsterman"], ["TASOTHS", "Tasoth"],
	["CALCIN", "Calcinite"], ["DEEPONE", "Deep One"],
	["TENTAC", "Tentaculat"], ["BIODRON", "Bio-Drone"], ["ZOMBIE", "Zombie"], ["HALLUCIN", "Hallucinoid"],
	["TRISCEN", "Triscene"], ["XARQUID", "Xarquid"], ["TANK01", "Coelacanth"], ["TANK01S", "Displacer Sonic"], ["TANK01P", "Displacer PWT"], ["CIVIL_1", "Civilian"], ["CIVIL_2", "Sailor"],
	["CIVIL_2F", "Passenger"], ["CIVIL_1T", "Tourist"],
	["TDXCOM_0L", "Aquanaut, above water"], ["TDXCOM_0FL", "Aquanaut, female, above water"], ["TDXCOM_1L", "Plastic Aqua-Armour, above water"],
	["TDXCOM_1FL", "Plastic Aqua-Armour, female, above water"], ["TDXCOM_2L", "Ion Armour, above water"], ["TDXCOM_2FL", "Ion Armour, female, above water"]]
var map
var world: Node3D
var cam: Camera3D
var label: Label
var unit
var index := 0
var yaw := 0.5
var pitch := 0.1
var dist := 4.6
var height := 1.35

func _initialize() -> void:
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	for i in 3: await process_frame
	map = main.get_node("TftdMapNode")
	main.visible = false
	main.process_mode = Node.PROCESS_MODE_DISABLED
	for c in main.find_children("*", "CanvasLayer", true, false): c.visible = false
	# A world of its own, so that the dark battle light stays out.
	var box := SubViewportContainer.new()
	box.stretch = true
	var layer := CanvasLayer.new()
	layer.layer = 100
	root.add_child(layer)
	layer.add_child(box)
	box.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var view := SubViewport.new()
	view.own_world_3d = true
	view.msaa_3d = Viewport.MSAA_4X
	box.add_child(view)
	world = Node3D.new()
	view.add_child(world)
	cam = Camera3D.new()
	cam.fov = 40.0
	cam.near = 0.02
	world.add_child(cam)
	cam.current = true
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.16, 0.18, 0.20)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color.WHITE
	env.ambient_light_energy = 0.45
	cam.environment = env
	var sun := DirectionalLight3D.new()
	sun.light_energy = 1.4
	sun.shadow_enabled = true
	sun.rotation = Vector3(-0.8, 0.6, 0.0)
	world.add_child(sun)
	label = Label.new()
	label.position = Vector2(20, 16)
	label.add_theme_font_size_override("font_size", 22)
	layer.add_child(label)
	box.gui_input.connect(_on_input)
	root.window_input.connect(_on_key)
	var a := OS.get_cmdline_user_args()
	for i in TYPES.size():
		if a.size() > 0 and TYPES[i][0] == a[0]: index = i
	show_unit()
	if a.size() > 1:
		for i in 5: await process_frame
		root.get_texture().get_image().save_png(a[1])
		quit()

func show_unit() -> void:
	if unit: unit.queue_free()
	unit = map.create_unit(TYPES[index][0], Vector3i.ZERO, 4)
	world.add_child(unit)
	label.text = "%s  (%d of %d)\nDrag: turn   Wheel: zoom   Left/Right: next model   Up/Down: move view   Space: aim" % [
		TYPES[index][1], index + 1, TYPES.size()]
	move_camera()

func move_camera() -> void:
	var look := Vector3(0.0, height, 0.0)
	cam.position = look + Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)) * dist
	cam.look_at(look)

func _on_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and e.button_mask != 0:
		yaw -= e.relative.x * 0.008
		pitch = clampf(pitch + e.relative.y * 0.008, -0.6, 1.4)
	elif e is InputEventMouseButton and e.pressed:
		if e.button_index == MOUSE_BUTTON_WHEEL_UP: dist = maxf(0.7, dist * 0.9)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN: dist = minf(12.0, dist * 1.1)
	move_camera()

func _on_key(e: InputEvent) -> void:
	if not (e is InputEventKey and e.pressed): return
	match e.keycode:
		KEY_RIGHT: index = (index + 1) % TYPES.size(); show_unit()
		KEY_LEFT: index = (index + TYPES.size() - 1) % TYPES.size(); show_unit()
		KEY_UP: height = minf(2.8, height + 0.08); move_camera()
		KEY_DOWN: height = maxf(0.1, height - 0.08); move_camera()
		KEY_SPACE: unit.aim_at(unit.global_position + Vector3(0.0, 1.4, 8.0))
