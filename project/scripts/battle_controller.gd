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
var _waypoints: Array[Vector3i] = [] # of a steered shot that is being planned

const AlienAI := preload("res://scripts/alien_ai.gd")
var _ai: Node
var _effects: ShotEffects
var _battle_over := false
var _music: AudioStreamPlayer
var _music_on := true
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
	_effects = ShotEffects.new()
	add_child(_effects)
	_music = AudioStreamPlayer.new()
	add_child(_music)
	var ask := Timer.new() # the music is recorded while the battle starts
	ask.wait_time = 0.5
	ask.autostart = true
	ask.timeout.connect(_keep_music)
	add_child(ask)

	if _map:
		add_child(preload("res://scripts/selection_marker.gd").new(_map))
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
	_mode_btn_aimed.pressed.connect(_on_aimed_pressed)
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
	var music_btn := CheckButton.new()
	music_btn.text = "Music"
	music_btn.focus_mode = Control.FOCUS_NONE
	music_btn.button_pressed = _music_on
	music_btn.toggled.connect(func(on: bool): _music_on = on; _keep_music())
	vbox.add_child(music_btn)
	var enhanced_btn := CheckButton.new()
	enhanced_btn.text = "Enhanced sound"
	enhanced_btn.focus_mode = Control.FOCUS_NONE
	enhanced_btn.button_pressed = true
	enhanced_btn.toggled.connect(func(on: bool): _map.set_sound_enhanced(on))
	vbox.add_child(enhanced_btn)
	var textures_btn := CheckButton.new()
	textures_btn.text = "Enhanced textures"
	textures_btn.focus_mode = Control.FOCUS_NONE
	textures_btn.button_pressed = not _map or _map.get_textures_enhanced()
	textures_btn.toggled.connect(func(on: bool): _map.set_textures_enhanced(on))
	vbox.add_child(textures_btn)
	_build_result_panel(canvas)

# Plays the tune that fits the map, from its start after a pause in the switch or on another kind of map.
func _keep_music() -> void:
	if not _music_on:
		_music.stop()
		return
	var tune: AudioStreamWAV = _map.get_battle_music() if _map else null
	if tune and (_music.stream != tune or not _music.playing):
		_music.stream = tune
		_music.volume_db = -40.0
		_music.play()
		create_tween().tween_property(_music, "volume_db", 0.0, 2.5).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_OUT)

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
		elif event.position.distance_to(_right_press) < 6.0 and not _waypoints.is_empty():
			_waypoints.pop_back() # takes the last waypoint back
			_show_waypoints()
		elif event.position.distance_to(_right_press) < 6.0:
			var toward := _pick_under_mouse(event.position)
			if toward.x >= 0 and _map.order_turn(toward):
				_refresh_hud()
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var tile := _pick_under_mouse(event.position)
		if tile.x < 0:
			return
		if _steering():
			_add_waypoint(tile + Vector3i(0, 0, 1) if event.shift_pressed else tile)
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
	_waypoints.clear()
	_clear_preview()
	_refresh_hud()

# Is the player planning the way of a steered shot?
func _steering() -> bool:
	return _fire_mode == 2 and _map.get_selected_unit() != null and _map.get_max_waypoints(_map.get_selected_unit()) > 0

# The button starts the planning, and sends the shot off once there is a way.
func _on_aimed_pressed() -> void:
	if _steering() and not _waypoints.is_empty() and _map.get_active_faction() == 0:
		_launch()
	else:
		_set_fire_mode(2)

# A click sets the next waypoint (with Shift one level higher); a second click on the last one launches.
func _add_waypoint(tile: Vector3i) -> void:
	var unit: TftdUnitNode = _map.get_selected_unit()
	if not _waypoints.is_empty() and tile == _waypoints[-1]:
		_launch()
		return
	if tile.z >= _map.get_level_count() or _waypoints.size() >= _map.get_max_waypoints(unit) or (_waypoints.is_empty() and _map.unit_at(tile) == unit):
		return
	_waypoints.append(tile)
	_show_waypoints()

func _launch() -> void:
	if _map.any_unit_moving():
		_cost_label.text = "Wait until everybody has stopped"
		return
	var way := _waypoints.duplicate()
	_waypoints.clear()
	_clear_preview()
	if not _map.launch(way).fired: # the plan stays
		_waypoints = way
		_show_waypoints()
		_refresh_hud()
		_cost_label.text = "Cannot launch: too few TUs"

func _waypoint_pos(tile: Vector3i) -> Vector3:
	var at := _map.unit_world_pos(tile)
	return Vector3(at.x, maxf(at.y, tile.z * 2.4) + 1.6, at.z)

func _show_waypoints() -> void:
	_clear_preview()
	var unit: TftdUnitNode = _map.get_selected_unit()
	if unit == null: # shot while he was planning
		_waypoints.clear()
		return
	var from := unit.global_position + Vector3.UP * 1.4
	var mat := _preview_mat_ok if _map.get_shot_tu(unit, true) <= unit.get_tu() else _preview_mat_bad
	for tile in _waypoints:
		var to := _waypoint_pos(tile)
		var n := maxi(1, int(from.distance_to(to) / 0.8))
		for i in range(1, n + 1):
			var dot := MeshInstance3D.new()
			dot.mesh = _preview_dot_mesh
			dot.material_override = mat
			dot.position = from.lerp(to, float(i) / n)
			dot.scale = Vector3.ONE * (1.5 if i == n else 0.35)
			_preview_root.add_child(dot)
		from = to
	_cost_label.text = "Waypoint %d of %d: click it again to launch" % [_waypoints.size(), _map.get_max_waypoints(unit)] if _waypoints else "Click to set waypoints"

func _update_hover(tile: Vector3i) -> void:
	if _fire_mode == 0:
		_update_path_preview(tile)
		return
	if _steering():
		_show_waypoints()
		return
	_clear_preview()
	var shooter: TftdUnitNode = _map.get_selected_unit()
	if shooter == null or tile.x < 0:
		return
	var aimed := _fire_mode == 2
	var target: TftdUnitNode = _map.unit_at(tile)
	if not _map.can_shoot(shooter, aimed):
		_cost_label.text = "This weapon has no such shot"
	elif target and target.visible and target.get_faction() == 1:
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
	_waypoints.clear()
	_refresh_hud()

func _on_unit_moved(_unit: TftdUnitNode, _new_tile: Vector3i) -> void:
	_refresh_hud()

func _on_turn_changed(_turn: int, active_faction: int) -> void:
	_refresh_hud()
	_end_turn_btn.disabled = active_faction == 1 or _battle_over
	_waypoints.clear()
	var map_name: String = _map.map_name
	while is_inside_tree() and _effects.is_flying(): # nobody acts before the last shot has struck
		await get_tree().process_frame
	if active_faction == 1 and is_inside_tree() and not _battle_over and _map.get_active_faction() == 1 and _map.map_name == map_name:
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
	_end_turn_btn.disabled = true
	var map_name: String = _map.map_name
	while is_inside_tree() and _battle_over and (_map.any_unit_dying() or _effects.is_flying()): # let the last one fall first
		await get_tree().process_frame
	if is_inside_tree() and _battle_over and _map.map_name == map_name:
		_result_panel.visible = true

func _start_battle(map_name: String) -> void:
	_ai.reset_memory()
	_map.map_name = map_name
	_map.start()
	_battle_over = false
	_result_panel.visible = false
	_end_turn_btn.disabled = false
	_last_hover_tile = Vector3i(-1, -1, -1)
	_set_fire_mode(0)
	_cam.recenter()

func _on_restart_pressed() -> void:
	_start_battle(_map.map_name)

func _on_next_map_pressed() -> void:
	if _map.battlefield:
		_map.battle_seed = 0
		_start_battle("")
		return
	_start_battle("CORAL%02d" % ((int(_map.map_name.substr(5, 2)) + 1) % 13))

func _on_enemy_spotted(_unit: TftdUnitNode, _count: int) -> void:
	_cost_label.text = "Alien spotted!"

func _on_shot_fired(shooter: TftdUnitNode, result: Dictionary) -> void:
	_play_shot_sounds(shooter, result)
	_effects.play(result)
	_refresh_hud()
	if result.has("victims"): # it is under way for a while: tell nothing yet
		_cost_label.text = "Torpedo away"
		_check_win_loss()
		await get_tree().create_timer(result.flight_time).timeout
		if not is_inside_tree():
			return
	var hit: TftdUnitNode = result.unit if is_instance_valid(result.unit) else null
	var victims: Array = result.get("victims", [])
	var seen := victims.filter(func(u: Variant) -> bool: return is_instance_valid(u) and u.visible)
	if result.has("victims") and result.hit_type != 0:
		var killed := seen.filter(func(u: TftdUnitNode) -> bool: return not u.is_alive()).size()
		_cost_label.text = "Explosion: %d caught, %d killed" % [seen.size(), killed]
	elif hit and hit.visible:
		_cost_label.text = "%s %s" % [hit.name, "hit" if hit.is_alive() else "killed"]
	elif result.get("destroyed", false):
		_cost_label.text = "Terrain destroyed"
	else:
		_cost_label.text = "Missed"
	if not result.has("victims"):
		_check_win_loss()

# The shot at once, hit and death when it arrives.
func _play_shot_sounds(shooter: TftdUnitNode, result: Dictionary) -> void:
	var fire_sfx: int = shooter.get_fire_sound() if is_instance_valid(shooter) else -1
	var hit_sfx: int = shooter.get_hit_sound() if is_instance_valid(shooter) else -1
	var hit_type: int = result.get("hit_type", 0)
	var start_world: Vector3 = result.get("start_world", Vector3.ZERO)
	var end_world: Vector3 = result.get("end_world", Vector3.ZERO)

	var cries := [] # of those it killed: sound and place
	for victim in result.get("victims", [result.get("unit", null)]):
		if victim is TftdUnitNode and is_instance_valid(victim) and not victim.is_alive():
			cries.append([victim.get_death_sound(), victim.global_position if result.has("victims") else end_world])

	if fire_sfx >= 0:
		_map.play_sound(fire_sfx, start_world)

	await get_tree().create_timer(result.get("flight_time", 0.14)).timeout
	if not is_inside_tree():
		return

	if hit_type != 0 and hit_sfx >= 0:
		_map.play_sound(hit_sfx, end_world)
	for c in cries.slice(0, 5): # more at once is only noise
		if c[0] >= 0:
			_map.play_sound(c[0], c[1])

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
	_mode_btn_snap.disabled = u != null and not _map.can_shoot(u, false)
	_mode_btn_snap.text = "Snap (%d TU)" % _map.get_shot_tu(u, false) if u and not _mode_btn_snap.disabled else "Snap"
	var aimed_text := "Launch" if u and _map.get_max_waypoints(u) > 0 else "Aimed"
	_mode_btn_aimed.text = "%s (%d TU)" % [aimed_text, _map.get_shot_tu(u, true)] if u else aimed_text
