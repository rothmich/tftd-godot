extends SceneTree
## The real orthographic battle camera, UI input propagation, and tile picking.
## godot --headless --path project --script ../tests/tactical_inspection_zoom.gd

const Battle := preload("res://scenes/battle.tscn")

var failures := 0
var checks := 0
var main: Node3D
var map: TftdMapNode
var camera: Camera3D

func check(ok: bool, label: String) -> void:
	checks += 1
	if ok:
		return
	failures += 1
	push_error(label)

func wheel(at: Vector2, direction: int, control := false, factor := 1.0) -> void:
	var event := InputEventMouseButton.new()
	event.position = at
	event.global_position = at
	event.button_index = direction
	event.ctrl_pressed = control
	event.factor = factor
	event.pressed = true
	root.push_input(event, true)
	await process_frame

func key(code: Key) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.pressed = true
	root.push_input(event, true)
	await process_frame

func capture(label: String) -> void:
	var folder := OS.get_environment("TACTICAL_ZOOM_CAPTURE_DIR")
	if folder.is_empty():
		return
	if DisplayServer.get_name() == "headless" and RenderingServer.get_rendering_device() == null:
		check(false, "optional GPU capture needs a display renderer")
		return
	for i in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	var viewport_texture := root.get_texture()
	check(viewport_texture != null, "optional GPU capture has a rendered viewport")
	if viewport_texture == null:
		return
	var image := viewport_texture.get_image()
	check(image != null and image.get_size() == root.size, "optional GPU capture has the viewport dimensions")
	if image == null:
		return
	var error := image.save_png(folder.path_join(label + ".png"))
	check(error == OK, "save optional " + label + " capture")

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	root.size = Vector2i(1280, 720)
	main = Battle.instantiate()
	map = main.get_node("TftdMapNode") as TftdMapNode
	map.battle_seed = 1
	map.craft = "triton"
	root.add_child(main)
	await process_frame
	await process_frame
	camera = main.get_node("Camera3D") as Camera3D
	check(map.get_map_cols() > 0, "generated tactical map loaded")
	check(camera.projection == Camera3D.PROJECTION_ORTHOGONAL, "battle starts in the original orthographic view")
	check(is_equal_approx(camera.inspection_zoom, 1.0), "inspection starts at 1x")
	var initial_size := camera.size
	var initial_pivot: Vector3 = camera._pivot
	var level := map.get_visible_level()
	# Ordinary wheel input in the original view retains the game's fixed scale.
	await wheel(Vector2(624, 347), MOUSE_BUTTON_WHEEL_UP)
	check(is_equal_approx(camera.inspection_zoom, 1.0) and is_equal_approx(camera.size, initial_size),
		"wheel without Ctrl leaves the original view unchanged")
	var panel := Control.new()
	panel.position = Vector2(40, 40)
	panel.size = Vector2(220, 180)
	panel.mouse_filter = Control.MOUSE_FILTER_STOP
	var ui_consumed := {"value": false}
	panel.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_WHEEL_UP:
			ui_consumed.value = true
			panel.accept_event()
	)
	var layer := CanvasLayer.new()
	layer.layer = 8
	root.add_child(layer)
	layer.add_child(panel)
	await process_frame
	await wheel(Vector2(110, 110), MOUSE_BUTTON_WHEEL_UP, true)
	check(ui_consumed.value, "the UI receives wheel input before unhandled camera input")
	check(is_equal_approx(camera.inspection_zoom, 1.0), "handled UI wheel input never zooms the battle camera")
	layer.queue_free()
	await process_frame
	# This point frames the squad in the generated Triton scene and gives the
	# cursor-anchored check a stable ground tile independent of animated bodies.
	var at := Vector2(632.0, 260.0)
	var before_tile: Vector3i = camera.tile_at(at)
	check(before_tile.x >= 0, "cursor starts on a valid ground tile beside the squad")
	check((at - Vector2(root.size) * .5).length() > 20.0, "cursor is away from the initial view centre")
	if before_tile.x < 0:
		main.queue_free()
		quit(1)
		return
	camera._update_tile_hover(at)
	await process_frame
	await capture("original-1x")
	var controller_pick: Vector3i = main._pick_under_mouse(at)
	check(controller_pick == before_tile, "battle controller agrees with the camera before zoom")
	await wheel(at, MOUSE_BUTTON_WHEEL_UP, true)
	check(is_equal_approx(camera.inspection_zoom, 1.25), "real Ctrl plus wheel input enables 1.25x inspection")
	check(is_equal_approx(camera.size, initial_size / 1.25), "orthographic field of view scales inversely")
	check(map.get_visible_level() == level, "inspection does not change the displayed level")
	check(camera.tile_at(at) == before_tile, "the same gameplay tile remains under the cursor after zoom")
	check(main._pick_under_mouse(at) == controller_pick, "battle controller clicks the same tile after zoom")
	check(camera._pivot.distance_to(initial_pivot) > 0.001, "zoom moves the view pivot to track the cursor")
	var fractional_target := 1.25 / pow(1.25, 0.25)
	await wheel(at, MOUSE_BUTTON_WHEEL_DOWN, true, 0.25)
	check(is_equal_approx(camera.inspection_zoom, fractional_target), "fractional high-resolution wheel movement scales smoothly")
	check(camera.tile_at(at) == before_tile, "fractional zoom preserves cursor picking")
	# Repeated scale changes exercise limits directly without rendering dozens of frames.
	camera.zoom_orthographic(at, 100.0)
	check(is_equal_approx(camera.inspection_zoom, 4.0), "inspection zoom is capped at 4x")
	check(camera.tile_at(at) == before_tile and main._pick_under_mouse(at) == controller_pick,
		"both camera and battle controller preserve cursor picking at 4x")
	await capture("inspection-4x")
	camera.zoom_orthographic(at, 0.001)
	check(is_equal_approx(camera.inspection_zoom, 1.0), "inspection zoom stops at the original 1x size")
	await wheel(at, MOUSE_BUTTON_WHEEL_UP, true)
	check(camera.inspection_zoom > 1.0, "a new inspection can start after zooming out")
	await key(KEY_HOME)
	check(is_equal_approx(camera.inspection_zoom, 1.0), "Home resets the orthographic inspection")
	camera.zoom_orthographic(at, 1.5)
	camera.recenter()
	check(is_equal_approx(camera.inspection_zoom, 1.0), "recenter resets orthographic inspection")
	# Restore all existing view behavior while checking that Ctrl does not change
	# the perspective wheel zoom path.
	camera.set_original_view(false)
	var free_distance: float = camera._distance
	await wheel(at, MOUSE_BUTTON_WHEEL_UP, true)
	check(is_equal_approx(camera.inspection_zoom, 1.0) and camera._distance < free_distance,
		"Ctrl plus wheel retains perspective zoom when the free camera is active")
	camera.set_original_view(true)
	check(is_equal_approx(camera.inspection_zoom, 1.0), "switching back to the original view resets inspection scale")
	camera.zoom_orthographic(at, -1.0)
	check(is_equal_approx(camera.inspection_zoom, 1.0), "invalid zoom factors are ignored")
	print("TACTICAL INSPECTION ZOOM ", checks, " checks, FAILS=", failures)
	main.queue_free()
	await process_frame
	quit(1 if failures else 0)
