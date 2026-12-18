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
var _tu_bar: ProgressBar
var _hp_bar: ProgressBar
var _level_label: Label
var _roster: HBoxContainer
var _squad_units: Array = []
var _squad_of := ""
var _own_bar: Control # the project's own controls
var _options: MenuButton
var _use_panel := false # the game's own panel is on the screen instead
var _panel: TextureRect
var _panel_scale := 3
var _panel_name: Label
var _panel_tu: Label
var _panel_hp: Label
var _panel_hand: Label
var _panel_move: Label
var _panel_info: Label
var _panel_tu_bar: ColorRect
var _panel_hp_bar: ColorRect
var _shots_menu: PopupMenu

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

# The battle screen's controls, in the project's own style: a bar along the bottom with the selected aquanaut, what
# they can do and the turn; the squad above it; the options in the corner.
const HUD_BG := Color(0.035, 0.085, 0.12, 0.90)
const HUD_EDGE := Color(0.16, 0.62, 0.70, 0.9)
const HUD_ACCENT := Color(0.25, 0.90, 0.95)
const HUD_TEXT := Color(0.86, 0.94, 0.96)
const HUD_DIM := Color(0.55, 0.68, 0.72)

func _box(bg: Color, edge: Color, radius := 6, border := 1, pad := 8) -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = bg
	b.border_color = edge
	b.set_border_width_all(border)
	b.set_corner_radius_all(radius)
	b.set_content_margin_all(pad)
	return b

func _hud_theme() -> Theme:
	var t := Theme.new()
	t.default_font_size = 15
	t.set_stylebox("panel", "PanelContainer", _box(HUD_BG, HUD_EDGE))
	t.set_stylebox("normal", "Button", _box(Color(0.08, 0.17, 0.22, 0.95), Color(0.14, 0.40, 0.47), 5, 1, 7))
	t.set_stylebox("hover", "Button", _box(Color(0.11, 0.26, 0.32, 0.98), HUD_EDGE, 5, 1, 7))
	t.set_stylebox("pressed", "Button", _box(Color(0.10, 0.42, 0.48, 1.0), HUD_ACCENT, 5, 2, 6))
	t.set_stylebox("disabled", "Button", _box(Color(0.06, 0.10, 0.13, 0.8), Color(0.10, 0.20, 0.24), 5, 1, 7))
	t.set_stylebox("focus", "Button", StyleBoxEmpty.new())
	t.set_color("font_color", "Button", HUD_TEXT)
	t.set_color("font_hover_color", "Button", Color.WHITE)
	t.set_color("font_pressed_color", "Button", Color.WHITE)
	t.set_color("font_disabled_color", "Button", Color(0.35, 0.45, 0.48))
	t.set_color("font_color", "Label", HUD_TEXT)
	t.set_stylebox("background", "ProgressBar", _box(Color(0.02, 0.05, 0.07, 0.9), Color(0.10, 0.25, 0.30), 3, 1, 0))
	t.set_stylebox("fill", "ProgressBar", _box(HUD_ACCENT, HUD_ACCENT, 3, 0, 0))
	return t

func _hud_button(text: String, tip: String, min_width := 0.0) -> Button:
	var b := Button.new()
	b.text = text
	b.tooltip_text = tip
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(min_width, 34)
	return b

func _hud_bar(colour: Color) -> ProgressBar:
	var bar := ProgressBar.new()
	bar.custom_minimum_size = Vector2(190, 18)
	bar.show_percentage = false
	bar.add_theme_stylebox_override("fill", _box(colour, colour, 3, 0, 0))
	var text := Label.new() # the numbers, on the bar
	text.name = "Text"
	text.set_anchors_preset(Control.PRESET_FULL_RECT)
	text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	text.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	text.add_theme_font_size_override("font_size", 12)
	text.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	text.add_theme_constant_override("outline_size", 4)
	bar.add_child(text)
	return bar

func _hud_group(title: String, into: Control) -> HBoxContainer: # a caption over a row of controls
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 3)
	var cap := Label.new()
	cap.text = title
	cap.add_theme_font_size_override("font_size", 11)
	cap.add_theme_color_override("font_color", HUD_DIM)
	col.add_child(cap)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 4)
	col.add_child(row)
	into.add_child(col)
	return row

func _build_hud() -> void:
	var canvas := CanvasLayer.new()
	add_child(canvas)
	var root := Control.new() # passes the mouse on to the map wherever there is no control
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.theme = _hud_theme()
	canvas.add_child(root)

	# Along the bottom: the squad, and under it the bar.
	var bottom := VBoxContainer.new()
	bottom.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bottom.grow_vertical = Control.GROW_DIRECTION_BEGIN
	bottom.offset_left = 12
	bottom.offset_right = -12
	bottom.offset_bottom = -10
	bottom.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bottom.add_theme_constant_override("separation", 6)
	root.add_child(bottom)
	_own_bar = bottom
	_roster = HBoxContainer.new()
	_roster.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_roster.add_theme_constant_override("separation", 4)
	bottom.add_child(_roster)
	var bar := PanelContainer.new()
	bottom.add_child(bar)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 16)
	bar.add_child(row)

	# The selected aquanaut.
	var card := VBoxContainer.new()
	card.custom_minimum_size = Vector2(250, 0)
	card.add_theme_constant_override("separation", 3)
	row.add_child(card)
	_unit_label = Label.new()
	_unit_label.add_theme_font_size_override("font_size", 16)
	card.add_child(_unit_label)
	_tu_bar = _hud_bar(Color(0.14, 0.62, 0.78))
	_hp_bar = _hud_bar(Color(0.20, 0.66, 0.34))
	card.add_child(_tu_bar)
	card.add_child(_hp_bar)
	row.add_child(VSeparator.new())

	# What they do with the next click on the map.
	var modes := _hud_group("ACTION  [1] [2] [3]", row)
	_mode_btn_move = _hud_button("Move", "Click a tile to walk there (1)", 76)
	_mode_btn_snap = _hud_button("Snap", "Click a target for a quick shot (2)", 118)
	_mode_btn_aimed = _hud_button("Aimed", "Click a target for a careful shot, or plan a torpedo's way (3)", 128)
	_mode_btn_move.pressed.connect(func(): _set_fire_mode(0))
	_mode_btn_snap.pressed.connect(func(): _set_fire_mode(1))
	_mode_btn_aimed.pressed.connect(_on_aimed_pressed)
	for b in [_mode_btn_move, _mode_btn_snap, _mode_btn_aimed]:
		b.toggle_mode = true
		modes.add_child(b)

	var squad := _hud_group("SQUAD  [Tab]", row)
	var prev := _hud_button("<", "The aquanaut before (Shift+Tab)", 36)
	var next := _hud_button(">", "The next aquanaut (Tab)", 36)
	var centre := _hud_button("Centre", "Look at the selected aquanaut (C)", 70)
	prev.pressed.connect(func(): _select_next(-1))
	next.pressed.connect(func(): _select_next(1))
	centre.pressed.connect(_centre_on_selected)
	squad.add_child(prev)
	squad.add_child(next)
	squad.add_child(centre)

	var view := _hud_group("VIEW LEVEL  [Q] [E]", row)
	var down := _hud_button("-", "Show one level less (Q)", 36)
	var up := _hud_button("+", "Show one level more (E)", 36)
	_level_label = Label.new()
	_level_label.custom_minimum_size = Vector2(44, 0)
	_level_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	down.pressed.connect(func(): _change_level(-1))
	up.pressed.connect(func(): _change_level(1))
	view.add_child(down)
	view.add_child(_level_label)
	view.add_child(up)

	# What the click would cost or do, the turn, and its end.
	var info := VBoxContainer.new()
	info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	info.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_child(info)
	_turn_label = Label.new()
	_turn_label.add_theme_color_override("font_color", HUD_DIM)
	_turn_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_cost_label = Label.new()
	_cost_label.add_theme_color_override("font_color", HUD_ACCENT)
	_cost_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_cost_label.clip_text = true
	info.add_child(_turn_label)
	info.add_child(_cost_label)
	_end_turn_btn = _hud_button("END TURN", "Hand the turn to the aliens", 120)
	_end_turn_btn.custom_minimum_size.y = 52
	_end_turn_btn.add_theme_stylebox_override("normal", _box(Color(0.30, 0.20, 0.06, 0.95), Color(0.85, 0.60, 0.15), 5, 1, 7))
	_end_turn_btn.add_theme_stylebox_override("hover", _box(Color(0.42, 0.28, 0.08, 1.0), Color(1.0, 0.75, 0.25), 5, 2, 6))
	_end_turn_btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_end_turn_btn.pressed.connect(_on_end_turn_pressed)
	row.add_child(_end_turn_btn)

	# Top right: the options, out of the way.
	var options := MenuButton.new()
	options.text = "Options"
	options.flat = false
	options.focus_mode = Control.FOCUS_NONE
	options.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	options.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	options.offset_right = -12
	options.offset_top = 10
	root.add_child(options)
	_options = options
	var menu := options.get_popup()
	menu.hide_on_checkable_item_selection = false
	menu.add_check_item("Sound")
	menu.add_check_item("Music")
	menu.add_check_item("Enhanced sound")
	menu.add_check_item("Enhanced textures")
	menu.set_item_checked(0, not AudioServer.is_bus_mute(0))
	menu.set_item_checked(1, _music_on)
	menu.set_item_checked(2, true)
	menu.set_item_checked(3, not _map or _map.get_textures_enhanced())
	_build_original_panel(root)
	if _panel:
		menu.add_check_item("The game's own panel")
		menu.set_item_checked(4, true)
	menu.index_pressed.connect(_on_option.bind(menu))
	_build_result_panel(canvas)
	_use_panel = _panel != null
	_own_bar.visible = not _use_panel

func _on_option(i: int, menu: PopupMenu) -> void:
	var on := not menu.is_item_checked(i)
	menu.set_item_checked(i, on)
	match i:
		0: AudioServer.set_bus_mute(0, not on)
		1:
			_music_on = on
			_keep_music()
		2: _map.set_sound_enhanced(on)
		3: _map.set_textures_enhanced(on)
		4: _set_original_panel(on)

# One button for each aquanaut over the bar: who is left, how they are, and a click selects them.
func _refresh_roster() -> void:
	var squad := _squad()
	if _roster.get_child_count() != squad.size():
		for c in _roster.get_children():
			_roster.remove_child(c)
			c.queue_free()
		for i in squad.size():
			var b := _hud_button(str(i + 1), "", 40)
			b.toggle_mode = true
			b.custom_minimum_size = Vector2(40, 40)
			b.pressed.connect(_select_unit.bind(squad[i]))
			var hp := ColorRect.new() # a strip along the bottom: health
			hp.name = "Health"
			hp.mouse_filter = Control.MOUSE_FILTER_IGNORE
			hp.position = Vector2(4, 33)
			hp.size = Vector2(32, 3)
			b.add_child(hp)
			_roster.add_child(b)
	var selected: TftdUnitNode = _map.get_selected_unit()
	for i in squad.size():
		var u: TftdUnitNode = squad[i]
		var b: Button = _roster.get_child(i)
		var alive := is_instance_valid(u) and u.is_alive()
		b.disabled = not alive
		b.set_pressed_no_signal(alive and u == selected)
		var part := float(u.get_health()) / maxf(1.0, u.get_max_health()) if alive else 0.0
		var strip: ColorRect = b.get_node("Health")
		strip.size.x = 32.0 * part
		strip.color = Color(0.85, 0.25, 0.2).lerp(Color(0.25, 0.85, 0.4), part)
		b.tooltip_text = "%s: TU %d/%d, health %d/%d" % [u.name, u.get_tu(), u.get_max_tu(), u.get_health(), u.get_max_health()] if alive else "Lost"

func _squad() -> Array:
	var stale: bool = _squad_of != str(_map.map_name) or _squad_units.is_empty()
	for u in _squad_units:
		stale = stale or not is_instance_valid(u)
	if stale: # the squad as the battle began, so that the numbers stay
		_squad_of = str(_map.map_name)
		_squad_units = _map.get_units().filter(func(u): return u.get_faction() == 0)
	return _squad_units

func _select_unit(u: TftdUnitNode) -> void:
	if is_instance_valid(u) and u.is_alive() and _map.get_active_faction() == 0 and not _battle_over and _map.select_unit_at(u.get_grid_pos()):
		_clear_preview()
		_centre_on_selected()
	_refresh_hud()

func _select_next(step: int) -> void:
	var alive := _squad().filter(func(u): return is_instance_valid(u) and u.is_alive())
	if alive.is_empty():
		return
	var at := alive.find(_map.get_selected_unit())
	_select_unit(alive[posmod(at + step, alive.size())] if at >= 0 else alive[0])

func _centre_on_selected() -> void:
	var u: TftdUnitNode = _map.get_selected_unit()
	if u and _cam and _cam.has_method("focus"):
		_cam.focus(_map.unit_world_pos(u.get_grid_pos()))

func _change_level(step: int) -> void:
	_map.set_visible_level(clampi(_map.get_visible_level() + step, 0, _map.get_level_count() - 1))
	_refresh_hud()

func _unhandled_key_input(event: InputEvent) -> void:
	if not _map or not event.pressed or event.echo or _battle_over or _map.get_active_faction() != 0:
		return
	match event.keycode:
		KEY_TAB: _select_next(-1 if event.shift_pressed else 1)
		KEY_1: _set_fire_mode(0)
		KEY_2:
			if not _mode_btn_snap.disabled:
				_set_fire_mode(1)
		KEY_3: _on_aimed_pressed()
		KEY_C: _centre_on_selected()
		_: return
	get_viewport().set_input_as_handled()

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
	if _use_panel and _panel_info: # the cost under the mouse changes without anything else changing
		_panel_info.text = "%s    %s" % [_turn_label.text, _cost_label.text]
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
	_unit_label.text = str(u.name) if u else "No aquanaut selected"
	for pair in [[_tu_bar, "Time units", u.get_tu() if u else 0, u.get_max_tu() if u else 1], [_hp_bar, "Health", u.get_health() if u else 0, u.get_max_health() if u else 1]]:
		pair[0].max_value = pair[3]
		pair[0].value = pair[2]
		pair[0].modulate.a = 1.0 if u else 0.35
		pair[0].get_node("Text").text = "%s  %d / %d" % [pair[1], pair[2], pair[3]] if u else ""
	_level_label.text = "%d / %d" % [_map.get_visible_level() + 1, _map.get_level_count()]
	_refresh_roster()
	_refresh_panel()
	_mode_btn_snap.disabled = u != null and not _map.can_shoot(u, false)
	_mode_btn_snap.text = "Snap (%d TU)" % _map.get_shot_tu(u, false) if u and not _mode_btn_snap.disabled else "Snap"
	var aimed_text := "Launch" if u and _map.get_max_waypoints(u) > 0 else "Aimed"
	_mode_btn_aimed.text = "%s (%d TU)" % [aimed_text, _map.get_shot_tu(u, true)] if u else aimed_text

# --- The game's own panel -------------------------------------------------------------------------------------------
# The battle panel as the player's game files have it (UFOGRAPH/ICONS.BDY, read when the battle screen is built;
# nothing of it is stored). Its buttons are where the game has them; those the engine has something for work.
const PANEL_TOP := 144 # the panel is the lower part of a 320 x 200 picture
const PANEL_H := 56

func _read_panel() -> ImageTexture:
	if not _map or str(_map.tftd_root).is_empty():
		return null
	var dir := str(_map.tftd_root).path_join("UFOGRAPH")
	var packed := FileAccess.get_file_as_bytes(dir.path_join("ICONS.BDY"))
	var lbm := FileAccess.get_file_as_bytes(dir.path_join("D%d.LBM" % int(_map.depth)))
	if packed.is_empty() or lbm.is_empty():
		return null
	var cmap := -1 # the palette: 256 x RGB after the chunk's name and length
	for i in lbm.size() - 4:
		if lbm[i] == 0x43 and lbm[i + 1] == 0x4D and lbm[i + 2] == 0x41 and lbm[i + 3] == 0x50:
			cmap = i + 8
			break
	if cmap < 0 or cmap + 768 > lbm.size():
		return null
	var pixels := PackedByteArray() # runs: 129 and more repeat the next byte 257 - n times, less copy n + 1 bytes
	var i := 0
	while i < packed.size() and pixels.size() < 320 * 200:
		var c := packed[i]
		i += 1
		if c >= 129:
			if i >= packed.size(): break
			for k in 257 - c: pixels.push_back(packed[i])
			i += 1
		else:
			pixels.append_array(packed.slice(i, i + c + 1))
			i += c + 1
	if pixels.size() < 320 * 200:
		return null
	var rgba := PackedByteArray()
	rgba.resize(320 * PANEL_H * 4)
	for p in 320 * PANEL_H:
		var colour := pixels[PANEL_TOP * 320 + p]
		rgba[p * 4] = lbm[cmap + colour * 3]
		rgba[p * 4 + 1] = lbm[cmap + colour * 3 + 1]
		rgba[p * 4 + 2] = lbm[cmap + colour * 3 + 2]
		rgba[p * 4 + 3] = 255
	return ImageTexture.create_from_image(Image.create_from_data(320, PANEL_H, false, Image.FORMAT_RGBA8, rgba))

func _panel_spot(x: int, y: int, w: int, h: int, tip: String, action: Callable) -> Button: # a place on the panel to click
	var b := Button.new()
	b.flat = true
	b.focus_mode = Control.FOCUS_NONE
	b.tooltip_text = tip
	b.position = Vector2(x, y) * _panel_scale
	b.size = Vector2(w, h) * _panel_scale
	b.add_theme_stylebox_override("normal", StyleBoxEmpty.new())
	b.add_theme_stylebox_override("hover", _box(Color(1, 1, 1, 0.16), Color(1, 1, 1, 0.5), 2, 1, 0))
	b.add_theme_stylebox_override("pressed", _box(Color(0, 0, 0, 0.25), Color(1, 1, 1, 0.7), 2, 1, 0))
	b.add_theme_stylebox_override("disabled", _box(Color(0, 0, 0, 0.35), Color(0, 0, 0, 0), 2, 0, 0))
	if action.is_valid():
		b.pressed.connect(action)
	else:
		b.disabled = true # the engine has nothing for it yet
	_panel.add_child(b)
	return b

func _panel_text(x: int, y: int, w: int, h: int, colour: Color) -> Label:
	var l := Label.new()
	l.position = Vector2(x, y) * _panel_scale
	l.size = Vector2(w, h) * _panel_scale
	l.clip_text = true
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_theme_font_size_override("font_size", int(6.5 * _panel_scale))
	l.add_theme_color_override("font_color", colour)
	_panel.add_child(l)
	return l

func _build_original_panel(root: Control) -> void:
	var picture := _read_panel()
	if picture == null:
		return
	_panel_scale = maxi(2, int(get_viewport().get_visible_rect().size.x / 480.0))
	_panel = TextureRect.new()
	_panel.texture = picture
	_panel.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_panel.stretch_mode = TextureRect.STRETCH_SCALE
	_panel.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_panel.size = Vector2(320, PANEL_H) * _panel_scale
	_panel.offset_left = -160 * _panel_scale
	_panel.offset_right = 160 * _panel_scale
	_panel.offset_top = -PANEL_H * _panel_scale
	_panel.offset_bottom = 0
	_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	root.add_child(_panel)
	# Two rows of seven buttons, as the picture has them.
	var none := Callable()
	var top := [
		["Aquanaut up a level (not in this engine yet)", none],
		["Show one level more (E)", func(): _change_level(1)],
		["Map (not in this engine yet)", none],
		["Inventory (not in this engine yet)", none],
		["The next aquanaut (Tab)", func(): _select_next(1)],
		["Show all levels", func(): _change_level(99)],
		["End the turn", _on_end_turn_pressed],
	]
	var low := [
		["Aquanaut down a level (not in this engine yet)", none],
		["Show one level less (Q)", func(): _change_level(-1)],
		["Kneel (not in this engine yet)", none],
		["Look at the selected aquanaut (C)", _centre_on_selected],
		["The aquanaut before (Shift+Tab)", func(): _select_next(-1)],
		["Options", _show_options],
		["Abort the mission (not in this engine yet)", none],
	]
	for i in 7:
		_panel_spot(52 + 32 * i, 2, 25, 13, top[i][0], top[i][1])
		_panel_spot(52 + 32 * i, 18, 25, 13, low[i][0], low[i][1])
	# The hands: the weapon's shots on the right, walking on the left.
	_panel_spot(8, 5, 32, 48, "Move: click a tile to walk there (1)", func(): _set_fire_mode(0))
	_panel_spot(280, 5, 32, 48, "Weapon: choose a shot", _show_shots)
	_panel_hand = _panel_text(281, 22, 30, 14, Color(0.75, 0.95, 1.0))
	_panel_hand.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_panel_move = _panel_text(9, 22, 30, 14, Color(0.75, 0.95, 1.0))
	_panel_move.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	# The readouts: name, time units and health as numbers and as bars.
	_panel_name = _panel_text(136, 32, 132, 8, Color(0.80, 0.90, 1.0))
	_panel_tu = _panel_text(135, 41, 16, 7, Color(1.0, 1.0, 0.7))
	_panel_hp = _panel_text(135, 49, 16, 7, Color(1.0, 0.85, 0.8))
	for l in [_panel_tu, _panel_hp]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_panel_tu_bar = ColorRect.new()
	_panel_hp_bar = ColorRect.new()
	_panel_tu_bar.color = Color(0.72, 0.72, 0.20)
	_panel_hp_bar.color = Color(0.85, 0.15, 0.12)
	for pair in [[_panel_tu_bar, 41], [_panel_hp_bar, 49]]:
		pair[0].position = Vector2(172, pair[1] + 1) * _panel_scale
		pair[0].size = Vector2(0, 2) * _panel_scale
		pair[0].mouse_filter = Control.MOUSE_FILTER_IGNORE
		_panel.add_child(pair[0])
	# What the click would cost or do, over the panel.
	_panel_info = Label.new()
	_panel_info.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_panel_info.offset_left = -160 * _panel_scale
	_panel_info.offset_right = 160 * _panel_scale
	_panel_info.offset_bottom = -(PANEL_H + 2) * _panel_scale
	_panel_info.offset_top = _panel_info.offset_bottom - 26
	_panel_info.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_panel_info.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel_info.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	_panel_info.add_theme_constant_override("outline_size", 6)
	root.add_child(_panel_info)
	_shots_menu = PopupMenu.new()
	_shots_menu.id_pressed.connect(func(id: int):
		if id == 2: _on_aimed_pressed()
		else: _set_fire_mode(id))
	root.add_child(_shots_menu)

func _show_options() -> void:
	var menu := _options.get_popup()
	menu.position = Vector2i(get_viewport().get_mouse_position()) - Vector2i(0, 150)
	menu.popup()

func _show_shots() -> void:
	var u: TftdUnitNode = _map.get_selected_unit()
	if u == null:
		return
	_shots_menu.clear()
	if _map.can_shoot(u, false):
		_shots_menu.add_item("Snap shot  (%d TU)" % _map.get_shot_tu(u, false), 1)
	if _map.can_shoot(u, true):
		_shots_menu.add_item("%s  (%d TU)" % ["Launch" if _map.get_max_waypoints(u) > 0 else "Aimed shot", _map.get_shot_tu(u, true)], 2)
	_shots_menu.add_item("Cancel: walk", 0)
	_shots_menu.position = Vector2i(get_viewport().get_mouse_position()) - Vector2i(60, 110)
	_shots_menu.popup()

# Which of the two sets of controls is on the screen.
func _set_original_panel(on: bool) -> void:
	_use_panel = on and _panel != null
	if _panel:
		_panel.visible = _use_panel
		_panel_info.visible = _use_panel
	_own_bar.visible = not _use_panel
	_refresh_hud()

func _refresh_panel() -> void:
	if not _use_panel:
		return
	var u: TftdUnitNode = _map.get_selected_unit()
	_panel_name.text = str(u.name).replace("_", " ") if u else ""
	_panel_tu.text = str(u.get_tu()) if u else ""
	_panel_hp.text = str(u.get_health()) if u else ""
	_panel_tu_bar.size.x = (mini(u.get_tu(), 96) if u else 0) * _panel_scale
	_panel_hp_bar.size.x = (mini(u.get_health(), 96) if u else 0) * _panel_scale
	_panel_move.text = "MOVE" if _fire_mode == 0 else ""
	_panel_hand.text = ["", "SNAP", "LAUNCH" if u and _map.get_max_waypoints(u) > 0 else "AIMED"][_fire_mode]
	_panel_info.text = "%s    %s" % [_turn_label.text, _cost_label.text]
