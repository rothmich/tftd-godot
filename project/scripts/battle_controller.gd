extends Node

@export var map_node_path: NodePath = NodePath("TftdMapNode")
@export var camera_path: NodePath = NodePath("Camera3D")

var _map: TftdMapNode
var _cam: Camera3D
var _preview_root: Node3D
var _preview_dot_mesh: SphereMesh
var _preview_mat_ok: StandardMaterial3D
var _preview_mat_bad: StandardMaterial3D
var _last_hover_tile := Vector3i(-1, -1, -1)

var _fire_mode: int = 0 # 0 = Move, 1 = Snap, 2 = Aimed
var _mode_btn_move: Button
var _mode_btn_snap: Button
var _mode_btn_aimed: Button
var _right_press := Vector2.ZERO

const AlienAI := preload("res://scripts/alien_ai.gd")
var _ai: Node
var _battle_over := false
var _result_panel: PanelContainer
var _result_label: Label

# HUD controls
var _turn_label: Label
var _unit_label: Label
var _cost_label: Label
var _end_turn_btn: Button

func _ready() -> void:
	_map = get_node_or_null(map_node_path) as TftdMapNode
	_cam = get_node_or_null(camera_path) as Camera3D
	_build_preview_assets()
	_build_hud()

	if _map:
		_map.unit_selected.connect(_on_unit_selected)
		_map.turn_changed.connect(_on_turn_changed)
		_map.unit_moved.connect(_on_unit_moved)
		_map.enemy_spotted.connect(_on_enemy_spotted)
		_map.shot_fired.connect(_on_shot_fired)
		_ai = AlienAI.new()
		_ai.setup(_map)
		_ai.alien_turn_finished.connect(_on_alien_turn_finished)
		add_child(_ai)
		_refresh_hud()

func _build_preview_assets() -> void:
	_preview_root = Node3D.new()
	_preview_root.name = "PathPreview"
	add_child(_preview_root)

	_preview_dot_mesh = SphereMesh.new()
	_preview_dot_mesh.radius = 0.22
	_preview_dot_mesh.height = 0.44

	_preview_mat_ok = StandardMaterial3D.new()
	_preview_mat_ok.albedo_color = Color(0.2, 0.95, 0.45)
	_preview_mat_ok.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED

	_preview_mat_bad = StandardMaterial3D.new()
	_preview_mat_bad.albedo_color = Color(0.95, 0.25, 0.25)
	_preview_mat_bad.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED

func _build_hud() -> void:
	var canvas := CanvasLayer.new()
	add_child(canvas)

	var panel := PanelContainer.new()
	panel.position = Vector2(16, 16)
	canvas.add_child(panel)

	var vbox := VBoxContainer.new()
	vbox.custom_minimum_size = Vector2(240, 0)
	panel.add_child(vbox)

	_turn_label = Label.new()
	_unit_label = Label.new()
	_cost_label = Label.new()
	_end_turn_btn = Button.new()
	_end_turn_btn.text = "End Turn"
	_end_turn_btn.focus_mode = Control.FOCUS_NONE
	_end_turn_btn.pressed.connect(_on_end_turn_pressed)

	vbox.add_child(_turn_label)
	vbox.add_child(_unit_label)
	vbox.add_child(_cost_label)
	var hbox := HBoxContainer.new()
	_mode_btn_move = Button.new(); _mode_btn_move.text = "Move"
	_mode_btn_snap = Button.new(); _mode_btn_snap.text = "Snap"
	_mode_btn_aimed = Button.new(); _mode_btn_aimed.text = "Aimed"
	_mode_btn_move.pressed.connect(func(): _set_fire_mode(0))
	_mode_btn_snap.pressed.connect(func(): _set_fire_mode(1))
	_mode_btn_aimed.pressed.connect(func(): _set_fire_mode(2))
	hbox.add_child(_mode_btn_move); hbox.add_child(_mode_btn_snap); hbox.add_child(_mode_btn_aimed)
	vbox.add_child(hbox)
	for b in [_mode_btn_move, _mode_btn_snap, _mode_btn_aimed]:
		b.focus_mode = Control.FOCUS_NONE
		b.toggle_mode = true
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	vbox.add_child(_end_turn_btn)
	var sound_btn := CheckButton.new()
	sound_btn.text = "Sound"
	sound_btn.focus_mode = Control.FOCUS_NONE
	sound_btn.button_pressed = not AudioServer.is_bus_mute(0)
	sound_btn.toggled.connect(func(on: bool): AudioServer.set_bus_mute(0, not on))
	vbox.add_child(sound_btn)
	var enhanced_btn := CheckButton.new()
	enhanced_btn.text = "Enhanced sound"
	enhanced_btn.focus_mode = Control.FOCUS_NONE
	enhanced_btn.button_pressed = true
	enhanced_btn.toggled.connect(func(on: bool): _map.set_sound_enhanced(on))
	vbox.add_child(enhanced_btn)
	_build_result_panel(canvas)

func _unhandled_input(event: InputEvent) -> void:
	if not _map or not _cam:
		return
	if _battle_over or _map.get_active_faction() != 0:
		return

	if event is InputEventMouseMotion and not Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
		var tile := _pick_under_mouse(event.position)
		if tile != _last_hover_tile:
			_last_hover_tile = tile
			_update_hover(tile)
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT:
		# A right-click without dragging turns the soldier; dragging orbits the camera.
		if event.pressed:
			_right_press = event.position
		elif event.position.distance_to(_right_press) < 6.0:
			var toward := _pick_under_mouse(event.position)
			if toward.x >= 0 and _map.order_turn(toward):
				_refresh_hud()
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var tile := _pick_under_mouse(event.position)
		if tile.x < 0:
			return
		if _fire_mode > 0 and _map.get_selected_unit() != null:
			var shot: Dictionary = _map.fire_shot(tile, _fire_mode == 2)
			if not shot.fired and _map.get_selected_unit() != null:
				_cost_label.text = "Not enough TUs to fire"
			return
		# Try selecting a friendly unit on this tile first; otherwise move selected unit
		if _map.select_unit_at(tile):
			_clear_preview()
			_refresh_hud()
		elif _map.get_selected_unit() != null:
			if _map.order_move(tile):
				_clear_preview()
				_refresh_hud()

func _process(_delta: float) -> void:
	if _map and _map.any_unit_moving():
		_refresh_hud() # TUs drop with every step

func _set_fire_mode(mode: int) -> void:
	_fire_mode = mode
	_clear_preview()
	_refresh_hud()

func _update_hover(tile: Vector3i) -> void:
	if _fire_mode == 0:
		_update_path_preview(tile)
		return
	_clear_preview()
	var shooter: TftdUnitNode = _map.get_selected_unit()
	if shooter == null or tile.x < 0:
		return
	var aimed := _fire_mode == 2
	var target: TftdUnitNode = _map.unit_at(tile)
	if target and target.visible and target.get_faction() == 1:
		if _map.has_clear_shot(shooter, tile):
			_cost_label.text = "Accuracy: %d%%  (%d TU)" % [_map.get_hit_chance(shooter, aimed), _map.get_shot_tu(shooter, aimed)]
		else:
			_cost_label.text = "Line of fire blocked"

func _pick_under_mouse(screen_pos: Vector2) -> Vector3i:
	var origin := _cam.project_ray_origin(screen_pos)
	var dir := _cam.project_ray_normal(screen_pos)
	var on_unit := _map.pick_unit(origin, dir)
	return on_unit if on_unit.x >= 0 else _map.pick_tile(origin, dir)

func _clear_preview() -> void:
	for c in _preview_root.get_children():
		c.queue_free()
	_cost_label.text = "Path TU: -"

func _update_path_preview(dest: Vector3i) -> void:
	_clear_preview()
	if dest.x < 0 or _map.get_selected_unit() == null:
		return

	var info: Dictionary = _map.preview_path(dest)
	if not info.get("valid", false):
		return

	var tiles: Array = info.get("tiles", [])
	var cost: int = info.get("cost", 0)
	var unit: TftdUnitNode = _map.get_selected_unit()
	var affordable := cost <= unit.get_tu()
	_cost_label.text = "Path TU: %d" % cost

	for i in range(1, tiles.size()):
		var dot := MeshInstance3D.new()
		dot.mesh = _preview_dot_mesh
		dot.material_override = _preview_mat_ok if affordable else _preview_mat_bad
		dot.position = _map.unit_world_pos(tiles[i]) + Vector3(0.0, 0.25, 0.0)
		_preview_root.add_child(dot)

func _on_end_turn_pressed() -> void:
	if _map and _map.get_active_faction() == 0 and not _map.any_unit_moving():
		_clear_preview()
		_map.end_turn()

func _on_unit_selected(_unit: TftdUnitNode) -> void:
	_refresh_hud()

func _on_unit_moved(_unit: TftdUnitNode, _new_tile: Vector3i) -> void:
	_refresh_hud()

func _on_turn_changed(_turn: int, active_faction: int) -> void:
	_refresh_hud()
	_end_turn_btn.disabled = active_faction == 1 or _battle_over
	if active_faction == 1 and not _battle_over:
		_ai.run_alien_turn()

func _on_alien_turn_finished() -> void:
	if not _battle_over and _map.get_active_faction() == 1:
		_map.end_turn()

func _build_result_panel(canvas: CanvasLayer) -> void:
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	canvas.add_child(center)
	_result_panel = PanelContainer.new()
	_result_panel.visible = false
	_result_panel.custom_minimum_size = Vector2(320, 120)
	center.add_child(_result_panel)

	var vbox := VBoxContainer.new()
	vbox.alignment = BoxContainer.ALIGNMENT_CENTER
	_result_panel.add_child(vbox)
	_result_label = Label.new()
	_result_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vbox.add_child(_result_label)

	var hbox := HBoxContainer.new()
	hbox.alignment = BoxContainer.ALIGNMENT_CENTER
	vbox.add_child(hbox)
	for entry in [["Restart", _on_restart_pressed], ["Next Map", _on_next_map_pressed]]:
		var b := Button.new()
		b.text = entry[0]
		b.focus_mode = Control.FOCUS_NONE
		b.pressed.connect(entry[1])
		hbox.add_child(b)

func _check_win_loss() -> void:
	if _battle_over:
		return
	var alive := [0, 0, 0] # X-COM, aliens, civilians
	for u in _map.get_units():
		if u.is_alive():
			alive[u.get_faction()] += 1
	if alive[0] > 0 and alive[1] > 0:
		return
	_battle_over = true
	_result_label.text = "MISSION COMPLETE\nAll aliens killed." if alive[0] > 0 else "MISSION FAILED\nThe squad is dead."
	_result_panel.visible = true
	_end_turn_btn.disabled = true

func _start_battle(map_name: String) -> void:
	_ai.reset_memory()
	_map.map_name = map_name
	_map.load_map_block(_map.tftd_root, _map.mcd_names, map_name, _map.depth)
	_map.spawn_demo_units(map_name)
	_battle_over = false
	_result_panel.visible = false
	_end_turn_btn.disabled = false
	_last_hover_tile = Vector3i(-1, -1, -1)
	_set_fire_mode(0)
	_cam.recenter()

func _on_restart_pressed() -> void:
	_start_battle(_map.map_name)

func _on_next_map_pressed() -> void:
	_start_battle("CORAL%02d" % ((int(_map.map_name.substr(5, 2)) + 1) % 13))

func _on_enemy_spotted(_unit: TftdUnitNode, _count: int) -> void:
	_cost_label.text = "Alien spotted!"

func _on_shot_fired(shooter: TftdUnitNode, result: Dictionary) -> void:
	_play_shot_sounds(shooter, result)
	if result.arc:
		_spawn_arc_tracer(result.start_world, result.end_world)
	elif not result.melee:
		_spawn_tracer_and_flash(result.start_world, result.end_world)
	_refresh_hud()
	var hit: TftdUnitNode = result.unit
	if hit and hit.visible:
		_cost_label.text = "%s %s" % [hit.name, "hit" if hit.is_alive() else "killed"]
	elif result.get("destroyed", false):
		_cost_label.text = "Terrain destroyed"
	else:
		_cost_label.text = "Missed"
	_check_win_loss()

# The shot at once, hit and death when it arrives.
func _play_shot_sounds(shooter: TftdUnitNode, result: Dictionary) -> void:
	var fire_sfx: int = shooter.get_fire_sound() if is_instance_valid(shooter) else -1
	var hit_sfx: int = shooter.get_hit_sound() if is_instance_valid(shooter) else -1
	var hit_type: int = result.get("hit_type", 0)
	var start_world: Vector3 = result.get("start_world", Vector3.ZERO)
	var end_world: Vector3 = result.get("end_world", Vector3.ZERO)

	var victim: Variant = result.get("unit", null)
	var victim_died := false
	var death_sfx := -1
	if victim is TftdUnitNode and is_instance_valid(victim):
		if not victim.is_alive():
			victim_died = true
			death_sfx = victim.get_death_sound()

	if fire_sfx >= 0:
		_map.play_sound(fire_sfx, start_world)

	var delay := 0.14
	if result.get("melee", false):
		delay = 0.10
	elif result.get("arc", false):
		delay = 0.18

	await get_tree().create_timer(delay).timeout
	if not is_inside_tree():
		return

	if hit_type != 0 and hit_sfx >= 0:
		_map.play_sound(hit_sfx, end_world)
	if victim_died and death_sfx >= 0:
		_map.play_sound(death_sfx, end_world)

func _refresh_hud() -> void:
	if not _map:
		return
	_mode_btn_move.button_pressed = _fire_mode == 0
	_mode_btn_snap.button_pressed = _fire_mode == 1
	_mode_btn_aimed.button_pressed = _fire_mode == 2
	var side := "X-COM Turn" if _map.get_active_faction() == 0 else "Alien Turn..."
	_turn_label.text = "Turn %d — %s" % [_map.get_turn_number(), side]

	var u: TftdUnitNode = _map.get_selected_unit()
	if u:
		_unit_label.text = "%s | TU: %d/%d | HP: %d/%d" % [
			u.name, u.get_tu(), u.get_max_tu(), u.get_health(), u.get_max_health()
		]
	else:
		_unit_label.text = "No aquanaut selected"
	_mode_btn_snap.text = "Snap (%d TU)" % _map.get_shot_tu(u, false) if u else "Snap"
	_mode_btn_aimed.text = "Aimed (%d TU)" % _map.get_shot_tu(u, true) if u else "Aimed"

func _spawn_arc_tracer(start_pos: Vector3, end_pos: Vector3) -> void:
	const SEGMENTS := 16
	var apex := clampf(start_pos.distance_to(end_pos) * 0.25, 0.3, 3.5)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(0.55, 0.95, 1.0)
	var bead := SphereMesh.new()
	bead.radius = 0.06
	bead.height = 0.12
	bead.radial_segments = 8
	bead.rings = 4
	bead.material = mat
	var beads := MultiMesh.new()
	beads.transform_format = MultiMesh.TRANSFORM_3D
	beads.mesh = bead
	beads.instance_count = SEGMENTS + 1
	for i in SEGMENTS + 1:
		var t := float(i) / SEGMENTS
		var p := start_pos.lerp(end_pos, t) + Vector3.UP * 4.0 * apex * t * (1.0 - t)
		beads.set_instance_transform(i, Transform3D(Basis(), p))
	var trail := MultiMeshInstance3D.new()
	trail.multimesh = beads
	add_child(trail)
	await get_tree().create_timer(0.18).timeout
	trail.queue_free()

func _spawn_tracer_and_flash(start_pos: Vector3, end_pos: Vector3) -> void:
	var beam := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	var dist := start_pos.distance_to(end_pos)
	cyl.top_radius = 0.04
	cyl.bottom_radius = 0.04
	cyl.height = max(dist, 0.1)
	beam.mesh = cyl

	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.4, 1.0, 0.9)
	mat.emission_enabled = true
	mat.emission = Color(0.4, 1.0, 0.9)
	mat.emission_energy_multiplier = 4.0
	beam.material_override = mat

	add_child(beam)
	beam.global_position = (start_pos + end_pos) * 0.5
	if dist > 0.05:
		var up := Vector3.RIGHT if absf((end_pos - start_pos).normalized().y) > 0.99 else Vector3.UP
		beam.look_at(end_pos, up)
		beam.rotate_object_local(Vector3.RIGHT, PI * 0.5)

	var flash := OmniLight3D.new()
	flash.light_color = Color(0.5, 1.0, 0.95)
	flash.light_energy = 5.0
	flash.omni_range = 8.0
	add_child(flash)
	flash.global_position = end_pos

	await get_tree().create_timer(0.14).timeout
	beam.queue_free()
	flash.queue_free()
