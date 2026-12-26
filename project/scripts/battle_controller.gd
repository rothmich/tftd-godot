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

var _fire_mode: int = 0 # 0 move, 1 snap, 2 aimed, 3 throw, 4 auto
var _burst_pending := 0
var _mode_btn_move: Button
var _mode_btn_snap: Button
var _mode_btn_aimed: Button
var _right_press := Vector2.ZERO
var _waypoints: Array[Vector3i] = [] # of a steered shot that is being planned

const BattleOptions := preload("res://scripts/battle_options.gd")
const AlienAI := preload("res://scripts/alien_ai.gd")
var _ai: Node
var _effects: ShotEffects
var _battle_over := false
var _music: AudioStreamPlayer
var _music_on := true
const Debrief = preload("res://geoscape/debrief.gd")
const ResultScreen = preload("res://scripts/mission_summary.gd")
var _result_panel: ResultScreen
var _final_result := {}
var _aborted := false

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
var _free_tu_item := -1
var _invincible_item := -1
var _use_panel := false # the game's own panel is on the screen instead
var _panel: TextureRect
var _panel_scale := 3.0
var _panel_picture: ImageTexture
const HudArt := preload("res://scripts/hud_art.gd")
var _panel_art: Control # the panel drawn as the project's own art (hud_art.gd), where the game's picture would be
var _panel_old_art := false # Options: the game's own picture, enlarged, instead
var _panel_art_item := -1
var _panel_built := false
var _hud_root: Control
var _show_way := false # dots along the way under the mouse (the game shows none)
var _show_way_item := -1
var _view_item := -1
var _reserve := 0 # time units kept back: 0 none, 1 for a snap shot, 2 for an aimed one
var _reserve_kneel := false
var _reserve_btns: Array[Button] = []
var _reserve_kneel_btn: Button
var _layers_btn: Button
var _mental_action:=0
var _menu_item := -1 # the item the hand menu is about
var _throw_item := -1 # the item a click throws (mode 3)
const GrenadeTimer := preload("res://scripts/grenade_timer.gd")
var _fuse_menu: GrenadeTimer
var _launch_btn: Button
# The aliens the selected aquanaut sees, as numbered red boxes at the right of the screen; a click looks at one.
var _spotted_root: Control
var _spotted: Array = []
var _spotted_clock := 0.0
var _done_units: Array = [] # not offered again this turn
var _visited: Array = [] # this round of "next unit"
var _abort_ask: ConfirmationDialog
const Stages=preload("res://geoscape/stages.gd")
var _abort_counts := Vector2i.ZERO
var _sheet: PanelContainer
var _minimap: PanelContainer
var _panel_name: Label
var _panel_tu: Label
var _panel_hp: Label
var _panel_hand: Label
var _panel_move: Label
var _panel_hand_pics: Array[TextureRect] = [] # left box (the left hand), right box (the right hand)
var _panel_hand_rounds: Array[Label] = []
const ItemPictures := preload("res://scripts/item_pictures.gd")
const InventoryScreen := preload("res://scripts/inventory_screen.gd")
var _inventory: Control
var _equipment_layer: CanvasLayer
var _panel_info: Label
var _panel_bars: Control # drawn as the game draws them: the most as an outline, what is left filled in
var _palette := PackedColorArray() # of the panel's picture, kept for the bars' colours
const HandActions := preload("res://scripts/hand_actions.gd")
var _shots_menu: HandActions

const CampaignPrefs := preload("res://geoscape/preferences.gd")

func _ready() -> void:
	preload("res://scripts/tactical_records.gd").watch_shutdown(get_tree())
	CampaignPrefs.apply()
	_show_way = bool(CampaignPrefs.value("preview",false))
	preload("res://geoscape/geo_music.gd").silence(get_tree()) # the battle has its own music
	_map = get_node_or_null(map_node_path) as TftdMapNode
	_cam = get_node_or_null(camera_path) as Camera3D
	BattleOptions.apply_to(_map,_cam)
	_build_preview_assets()
	_build_hud()
	_effects = ShotEffects.new()
	_effects.battlefield = _map
	add_child(_effects)
	_music = AudioStreamPlayer.new()
	_music.bus = "Campaign Music"
	add_child(_music)
	var ask := Timer.new() # the music is recorded while the battle starts
	ask.wait_time = 0.5
	ask.autostart = true
	ask.timeout.connect(_keep_music)
	add_child(ask)

	if _map:
		add_child(preload("res://scripts/selection_marker.gd").new(_map))
		var glow := preload("res://scripts/terrain_glow.gd").new() # alien gear that shines
		glow.name = "TerrainGlow"
		add_child(glow)
		glow.setup(_map)
		_track_squad()
		_map.unit_selected.connect(_on_unit_selected)
		_map.turn_changed.connect(_on_turn_changed)
		_map.unit_moved.connect(_on_unit_moved)
		_map.enemy_spotted.connect(_on_enemy_spotted)
		_map.shot_fired.connect(_on_shot_fired)
		_map.item_thrown.connect(_on_item_thrown)
		_map.item_exploded.connect(_on_item_exploded)
		for u in _map.get_units():
			if u.can_be_wounded():
				u.wounded.connect(_on_unit_wounded.bind(u))
		if not _map.restored and _map.battlefield and _map.terrain in ["LINERT","CARGO"]:
			for member in _map.get_units():
				if member.get_faction()==0 and member.is_alive():
					_map.select_unit_at(member.get_grid_pos())
					_cam.focus(member.global_position)
					break
		_ai = AlienAI.new()
		_ai.setup(_map)
		_ai.alien_turn_finished.connect(_on_alien_turn_finished)
		add_child(_ai)
		_refresh_hud()
		ItemPictures.make_renders(_map, get_tree()) # the inventory pictures, once, in the background
		ItemPictures.render_corpses(_map, self) # and the corpses' from the units' own models
		if not _map.uso_hits.is_empty() or not _map.crash_blasts.is_empty():
			_check_win_loss.call_deferred() # the crash may have killed the entire crew
		_apply_daylight()
		# Only a playable mission gets a deployment screen. Map previews and
		# tactical restores also instantiate this controller.
		if get_tree().current_scene == self and scene_file_path == "res://scenes/battle.tscn" and not _map.restored:
			_prepare_squad()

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
	var options := Button.new()
	options.pressed.connect(_show_options)
	options.text = "Options"
	options.flat = false
	options.focus_mode = Control.FOCUS_NONE
	options.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	options.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	options.offset_right = -12
	options.offset_top = 10
	root.add_child(options)
	_options = MenuButton.new()
	_options.hide()
	root.add_child(_options)
	var menu := _options.get_popup()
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
		menu.add_check_item("Original panel art")
		_panel_art_item = menu.item_count - 1
		menu.set_item_checked(_panel_art_item, _panel_old_art)
	menu.add_check_item("Show the way before walking")
	_show_way_item = menu.item_count - 1
	menu.set_item_checked(_show_way_item, _show_way)
	if _cam and _cam.has_method("set_original_view"):
		menu.add_check_item("The game's own view (V)")
		_view_item = menu.item_count - 1
		menu.set_item_checked(_view_item, _cam.is_original_view())
		_cam.view_mode_changed.connect(func(on: bool): menu.set_item_checked(_view_item, on))
	menu.add_separator()
	menu.add_check_item("Debug: unlimited time units")
	_free_tu_item = menu.item_count - 1
	menu.set_item_checked(_free_tu_item, _map.get_debug_free_tu())
	menu.add_check_item("Debug: squad takes no damage")
	_invincible_item = menu.item_count - 1
	menu.set_item_checked(_invincible_item, _map.get_debug_invincible())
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
	if i == _panel_art_item:
		_panel_old_art = on
		_apply_panel_art()
	if i == _view_item:
		_cam.set_original_view(on)
	if i == _free_tu_item:
		_map.set_debug_free_tu(on)
	if i == _invincible_item:
		_map.set_debug_invincible(on)
	if i == _show_way_item:
		_show_way = on
		_clear_preview()
		_last_hover_tile = Vector3i(-1, -1, -1)

# One button for each aquanaut over the bar: who is left, how they are, and a click selects them.
const STUN_GREY := Color("b0b5bc")

func _stun_overlay(bar: Control, u: TftdUnitNode, maximum: int) -> void:
	var grey := bar.get_node_or_null("Stun") as ColorRect
	if not grey:
		grey = ColorRect.new()
		grey.name = "Stun"
		grey.color = STUN_GREY
		grey.mouse_filter = Control.MOUSE_FILTER_IGNORE
		bar.add_child(grey)
		bar.move_child(grey, 0)
		grey.anchor_bottom = 1.0
	var stun := int(u.get_meta("stun_points", 0)) if is_instance_valid(u) else 0
	grey.anchor_right = float(mini(stun, u.get_health())) / maxi(1, maximum) if stun else 0.0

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
		var alive := is_instance_valid(u) and u.is_conscious()
		var controlled := alive and u.has_meta("original_side")
		var unconscious := is_instance_valid(u) and u.is_alive() and not alive
		b.text = "KO" if unconscious else ("MC" if controlled else str(i+1))
		b.disabled = not alive or u.get_faction()!=0
		b.set_pressed_no_signal(alive and u == selected)
		var part := float(u.get_health()) / maxf(1.0, u.get_max_health()) if alive or unconscious else 0.0
		var strip: ColorRect = b.get_node("Health")
		strip.size.x = 32.0 * part
		_stun_overlay(strip, u, u.get_health() if part else 1)
		strip.color = Color(0.85, 0.25, 0.2).lerp(Color(0.25, 0.85, 0.4), part)
		b.tooltip_text = "%s: TU %d/%d, health %d/%d" % [u.name, u.get_tu(), u.get_max_tu(), u.get_health(), u.get_max_health()] if alive else ("%s unconscious" % u.name if unconscious else "Lost")

func _squad() -> Array:
	var stale: bool = _squad_of != str(_map.map_name) or _squad_units.is_empty()
	for u in _squad_units:
		stale = stale or not is_instance_valid(u)
	if stale: # the squad as the battle began, so that the numbers stay
		_squad_of = str(_map.map_name)
		_squad_units = _map.get_units().filter(func(u): return u.get_faction() == 0 or u.get_meta("original_side",-1)==0)
	return _squad_units

func _select_unit(u: TftdUnitNode) -> void:
	if is_instance_valid(u) and u.is_conscious() and _map.get_active_faction() == 0 and not _battle_over and _map.select_unit_at(u.get_grid_pos()):
		_clear_preview()
		_centre_on_selected()
	_refresh_hud()

func _select_next(step: int) -> void:
	var alive := _squad().filter(func(u): return is_instance_valid(u) and u.is_conscious() and u.get_faction()==0)
	if alive.is_empty():
		return
	var left := alive.filter(func(u): return not _done_units.has(u) or u == _map.get_selected_unit())
	if left.size() > 1 or (left.size() == 1 and left[0] != _map.get_selected_unit()):
		alive = left
	var me: TftdUnitNode = _map.get_selected_unit()
	if step < 0 or me == null: # back through the roster (not in the game, kept for Shift+Tab)
		var at := alive.find(me)
		_select_unit(alive[posmod(at + step, alive.size())] if at >= 0 else alive[0])
		return
	# As in the game: the nearest one not yet visited in this round, the same level counting first; then a new round.
	if not _visited.has(me):
		_visited.append(me)
	var fresh := alive.filter(func(u): return not _visited.has(u))
	if fresh.is_empty():
		_visited = [me]
		fresh = alive.filter(func(u): return u != me)
		if fresh.is_empty():
			return
	var from := me.get_grid_pos()
	fresh.sort_custom(func(a, b):
		var la := absi(a.get_grid_pos().z - from.z); var lb := absi(b.get_grid_pos().z - from.z)
		if la != lb: return la < lb
		return Vector2(a.get_grid_pos().x - from.x, a.get_grid_pos().y - from.y).length_squared() < Vector2(b.get_grid_pos().x - from.x, b.get_grid_pos().y - from.y).length_squared())
	_select_unit(fresh[0])

func _centre_on_selected() -> void:
	var u: TftdUnitNode = _map.get_selected_unit()
	if u and _cam and _cam.has_method("focus"):
		_cam.focus(_map.unit_world_pos(u.get_grid_pos()))
		_map.set_visible_level(u.get_grid_pos().z) # and its level, as in the game
		_refresh_hud()

func _change_level(step: int) -> void:
	var was: int = _map.get_visible_level()
	_map.set_visible_level(posmod(_map.get_visible_level() + step, _map.get_level_count())) # round past the top and bottom, as in the game
	var now: int = _map.get_visible_level()
	if now != was and _map.get_selected_unit(): # as in the game, the aquanaut looks that way (docs/original_sight.md)
		_map.look_up_or_down(_map.get_selected_unit(), 1 if now > was else -1)
	_refresh_hud()

# Pause belongs to the battle, independent of whose orders are allowed.
func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_ESCAPE:
		if not _map or (_result_panel and _result_panel.visible): return
		get_viewport().set_input_as_handled()
		_show_options()

func _unhandled_key_input(event: InputEvent) -> void:
	if _burst_pending > 0 or not _map or not event.pressed or event.echo or _battle_over or _map.get_active_faction() != 0:
		return
	if _inventory and is_instance_valid(_inventory):
		if event.keycode == KEY_I:
			_toggle_inventory()
			get_viewport().set_input_as_handled()
		return
	match event.keycode:
		KEY_TAB: _select_next(-1 if event.shift_pressed else 1)
		KEY_1: _set_fire_mode(0)
		KEY_2:
			if not _mode_btn_snap.disabled:
				_set_fire_mode(1)
		KEY_3: _on_aimed_pressed()
		KEY_4:
			if not _map.auto_shot_info(_map.get_selected_unit()).is_empty():
				_set_fire_mode(4)
		KEY_C: _centre_on_selected()
		KEY_K: _kneel()
		KEY_M: _toggle_map()
		KEY_P:_mental_attack(_last_hover_tile,event.shift_pressed)
		KEY_I: _toggle_inventory()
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
	if _burst_pending > 0 or not _map or not _cam:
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
		elif event.position.distance_to(_right_press) < 6.0 and (_fire_mode > 0 or _mental_action>0):
			_set_fire_mode(0) # as in the game: a right-click puts the weapon down again
		elif event.position.distance_to(_right_press) < 6.0:
			var toward := _pick_under_mouse(event.position)
			if toward.x >= 0 and _map.order_turn(toward):
				_refresh_hud()
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if _cam.is_scroll_click(event.position): return
		var tile := _pick_under_mouse(event.position)
		if tile.x < 0:
			return
		if _mental_action:
			if _mental_action == 15:
				_read_mind(tile)
			else:
				_mental_attack(tile, _mental_action == 13)
			return
		if _steering():
			_add_waypoint(tile + Vector3i(0, 0, 1) if event.shift_pressed else tile)
			return
		if _fire_mode == 3 and _map.get_selected_unit() != null:
			var thrown: Dictionary = _map.throw_item(_map.get_selected_unit(), _throw_item, tile)
			if thrown.ok:
				_set_fire_mode(0) # as in the game, back to walking
			elif str(thrown.message) != "":
				_cost_label.text = str(thrown.message)
			return
		if _fire_mode > 0 and _map.get_selected_unit() != null:
			if _map.get_selected_unit().is_striking():
				return # still in the last blow: a second click must not cut it off and start it over
			if not _has_target(tile) and not event.ctrl_pressed:
				_cost_label.text = "No target: hold Ctrl to fire at it anyway"
				return
			var force_fire: bool = event.ctrl_pressed and not _map.get_selected_unit().is_melee()
			var shot: Dictionary = _map.fire_auto_shot(tile, force_fire) if _fire_mode == 4 else _map.fire_shot(tile, _fire_mode == 2, force_fire)
			if shot.get("blocked", false):
				_cost_label.text = "Line of fire blocked" if _map.get_selected_unit().is_melee() else "Line of fire blocked (Ctrl: fire anyway)"
			elif not shot.fired and _map.get_selected_unit() != null:
				_cost_label.text = "Auto Shot unavailable" if _fire_mode == 4 and _map.auto_shot_info(_map.get_selected_unit()).is_empty() else "Not enough TUs to fire"
			else: # the shot stays chosen, as in the game: another click fires again; a right-click puts it down
				_refresh_hud()
			return
		# Try selecting a friendly unit on this tile first; otherwise move selected unit
		if _map.select_unit_at(tile):
			_clear_preview()
			_refresh_hud()
		elif _map.get_selected_unit() != null:
			# As far toward the click as the rules allow, keeping back the reserved time units.
			var u: TftdUnitNode = _map.get_selected_unit()
			if not bool(_map.preview_path(tile).valid): # as in the game: nowhere one can stand or get to, no move at all
				_clear_preview()
				_cost_label.text = "Cannot move there"
				return
			var went: int = _map.order_move_toward(tile, _reserved(u))
			_clear_preview()
			match went:
				0: _cost_label.text = "Time units reserved (%d)" % _reserved(u) if _reserved(u) > 0 else "Cannot move"
				2: _cost_label.text = "Not enough time units to get there"
				3: _cost_label.text = "No way there: as close as possible"
			_refresh_hud()

var _saved_turn := -1

func _turn_checkpoint() -> void:
	if get_tree().current_scene!=self or _battle_over or _equipment_layer or _map.get_active_faction()!=0:return
	if _map.get_turn_number()==_saved_turn or _map.any_unit_moving() or _map.any_unit_dying() or _effects.is_flying() or _panic_busy:return
	if not Engine.has_meta("tftd_mission"):return
	var records=preload("res://scripts/tactical_records.gd")
	var issue:String=records.save(self,records.iron_slot())
	if issue.begins_with("Finish"):return
	_saved_turn=_map.get_turn_number()
	if issue!="":_cost_label.text=issue

func _process(delta: float) -> void:
	_lamp_clock += delta
	if _lamp_clock > 0.25 and _map: # aquanauts fall, flares are thrown and picked up
		_lamp_clock = 0.0
		_update_lamps()
		_turn_checkpoint()
		if not _battle_over and _objective()>0 and _map.get_map_cols()>0 and not _effects.is_flying():
			_check_win_loss()
	_spotted_clock -= delta
	if _spotted_clock <= 0.0:
		_spotted_clock = 0.2
		_refresh_spotted()
	if _spotted_root and _spotted_root.get_child_count() > 0: # the red runs up and down a ramp, as the game's does
		var t := fmod(Time.get_ticks_msec() / 1000.0, 1.2) / 1.2
		var glow := 0.75 + 0.45 * (1.0 - absf(t * 2.0 - 1.0))
		_spotted_root.modulate = Color(glow, glow, glow)
	if _use_panel and _panel_info: # the cost under the mouse changes without anything else changing
		_panel_info.text = "%s    %s" % [_turn_label.text, _cost_label.text]
	if _map and _map.any_unit_moving():
		_refresh_hud() # TUs drop with every step

func _mc_known(topic: String) -> bool:
	var mission: Dictionary = Engine.get_meta("tftd_mission", {})
	if mission.get("skirmish", false) or not Engine.has_meta("tftd_geo_state"):
		return true
	return topic in Engine.get_meta("tftd_geo_state").researched

func _scan_motion() -> void:
	if not _mine() or not _mc_known("Particle Disturbance Sensor"): return
	var actor := _map.get_selected_unit()
	var scan := _map.use_sensor(actor,_menu_item)
	if not scan.ok:
		_cost_label.text = "Check sensor and available time units"
		return
	_set_fire_mode(0)
	_refresh_hud()
	var dialog := AcceptDialog.new()
	dialog.name = "MotionSensor"
	dialog.title = "Particle Disturbance Sensor"
	dialog.exclusive = true
	add_child(dialog)
	dialog.visibility_changed.connect(func():
		if not dialog.visible: dialog.queue_free())
	var display := preload("res://scripts/motion_sensor.gd").new()
	display.blips = scan.blips
	display.facing = actor.get_facing()
	dialog.add_child(display)
	dialog.popup_centered()

func _read_mind(tile: Vector3i) -> void:
	if not _mine() or not _mc_known("M.C. Reader"): return
	var target := _map.unit_at(tile)
	var result := _map.use_mc_reader(_map.get_selected_unit(), target, _menu_item)
	if not result.ok:
		_cost_label.text = result.message
		return
	_set_fire_mode(0)
	_map.play_sound(43, target.global_position)
	_refresh_hud()
	_show_reader(target, result)

func _show_reader(u: TftdUnitNode, scan: Dictionary) -> void:
	var stats: Dictionary = u.get_meta("campaign_stats", {})
	var stamina := int(stats.get("stamina", 60))
	var rows := [
		["Time units", u.get_tu(), u.get_max_tu()],
		["Energy", u.get_meta("energy", stamina), stamina],
		["Health", u.get_health(), u.get_max_health()],
		["Stun", u.get_meta("stun_points", 0)], ["Fatal wounds", u.get_total_wounds()],
		["Morale", u.get_meta("morale", 100)], ["Bravery", stats.get("bravery", 50)],
		["Reactions", u.get_reactions()], ["Firing accuracy", u.get_firing_accuracy()],
		["Throwing accuracy", stats.get("throwing", u.get_firing_accuracy())],
		["Melee accuracy", scan.melee], ["Strength", scan.strength]]
	if stats.get("psi_skill", 0) > 0:
		rows.append(["M.C. strength", stats.get("psi_strength", 0)])
		rows.append(["M.C. skill", stats.psi_skill])
	var sides := ["Front", "Right", "Rear", "Left", "Under"]
	for i in sides.size():
		rows.append([sides[i] + " armour", u.get_plate(i)])
	var dialog := AcceptDialog.new()
	dialog.name = "MCReader"
	dialog.title = "M.C. Reader   •   " + str(u.get_meta("alien_role", u.name)).capitalize()
	dialog.exclusive = true
	add_child(dialog)
	dialog.visibility_changed.connect(func():
		if not dialog.visible: dialog.queue_free())
	var grid := GridContainer.new()
	grid.columns = 4
	grid.add_theme_constant_override("h_separation", 14)
	grid.add_theme_constant_override("v_separation", 6)
	dialog.add_child(grid)
	var half := (rows.size() + 1) / 2
	for n in half * 2:
		var index := n / 2 + (n % 2) * half
		if index >= rows.size(): continue
		var row: Array = rows[index]
		var key := Label.new()
		key.text = row[0]
		key.add_theme_color_override("font_color", Color("9ecedd"))
		grid.add_child(key)
		var value := Label.new()
		value.text = "%d / %d" % [row[1], row[2]] if row.size() == 3 else str(row[1])
		value.custom_minimum_size.x = 86
		grid.add_child(value)
	dialog.popup_centered(Vector2i(540, 370))

func _mental_attack(tile:Vector3i,panic:bool)->void:
	if not _mc_known("M.C. Disruptor"):
		_cost_label.text = "M.C. Disruptor research required"
		return
	if not _mine():return
	var user=_map.get_selected_unit()
	var target=_map.unit_at(tile)
	_set_fire_mode(0)
	if not user or not target or not target.visible:
		_cost_label.text="Hover over a visible alien. P controls, Shift+P panics."
		return
	var hit=_map.molecular_attack(user,target,panic)
	if hit>0 and user.has_meta("career"):
		var record:Dictionary=user.get_meta("career")
		record.psi_skill=int(record.get("psi_skill",0))+1
	_squad_units.clear()
	_refresh_hud()
	_cost_label.text=["M.C. resisted","Panic attack succeeded" if panic else "Alien controlled for this turn"][hit] if hit>=0 else "Needs M.C. training, held Disruptor, sight and 25 TU"

const WATER_ONLY := "This equipment will not function above water!"

func _set_fire_mode(mode: int) -> void:
	var selected = _map.get_selected_unit()
	if mode in [1,2,4] and selected and selected.get_meta("sws_ammo",1) <= 0:
		mode = 0
		_cost_label.text = "Out of ammunition"
	if mode in [1,2,4] and _map.weapon_blocked_on_land(_map.get_selected_unit()):
		mode = 0
		_cost_label.text = WATER_ONLY
	_mental_action=0
	_fire_mode = mode
	if _cam and _cam.has_method("set_cursor_mode"): # the game's crosshair while a click shoots, its arc to throw
		_cam.set_cursor_mode(mode > 0, "throw" if mode == 3 else "launch" if _steering() else "aim")
	_waypoints.clear()
	_clear_preview()
	if _launch_btn:
		_launch_btn.visible = false
	_refresh_hud()

# After a shot the weapon is lowered: the next click walks again. What the shot did stays on show.
func _walk_again() -> void:
	var said := _cost_label.text
	_set_fire_mode(0)
	_cost_label.text = said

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
	else:
		_walk_again()

func _waypoint_pos(tile: Vector3i) -> Vector3:
	var at := _map.unit_world_pos(tile)
	return Vector3(at.x, maxf(at.y, tile.z * 2.4) + 1.6, at.z)

# As in the game: a button in the top right corner sends the torpedo once there is a waypoint.
func _show_launch_button() -> void:
	if _launch_btn == null:
		_launch_btn = Button.new()
		_launch_btn.text = "Launch"
		_launch_btn.focus_mode = Control.FOCUS_NONE
		_launch_btn.tooltip_text = "Send the torpedo along the waypoints"
		_launch_btn.add_theme_font_size_override("font_size", 18)
		_launch_btn.add_theme_stylebox_override("normal", _box(Color(0.55, 0.08, 0.05, 0.92), Color(1.0, 0.6, 0.4), 4, 2, 10))
		_launch_btn.add_theme_stylebox_override("hover", _box(Color(0.75, 0.12, 0.08, 0.95), Color(1.0, 0.85, 0.7), 4, 2, 10))
		_launch_btn.set_anchors_preset(Control.PRESET_TOP_RIGHT)
		_launch_btn.grow_horizontal = Control.GROW_DIRECTION_BEGIN
		_launch_btn.offset_right = -12
		_launch_btn.offset_top = 56 # under Options
		_launch_btn.pressed.connect(_on_launch_button)
		_hud_root.add_child(_launch_btn)
	_launch_btn.visible = _steering() and not _waypoints.is_empty()

func _on_launch_button() -> void:
	if _mine() and not _waypoints.is_empty():
		_launch()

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
	_cost_label.text = "Waypoint %d of %d: Launch, or click it again" % [_waypoints.size(), _map.get_max_waypoints(unit)] if _waypoints else "Click to set waypoints"
	_show_launch_button()

func _update_hover(tile: Vector3i) -> void:
	if _fire_mode == 3:
		var u: TftdUnitNode = _map.get_selected_unit()
		if u and tile.x >= 0:
			var reach: int = _map.get_throw_range(u, _throw_item, tile)
			var far := Vector2(tile.x - u.get_grid_pos().x, tile.y - u.get_grid_pos().y).length()
			if reach < 0:
				_cost_label.text = "Too high to throw"
				return
			_cost_label.text = "Throw: %d of %d tiles" % [roundi(far), reach] if far <= reach + 0.5 else "Out of range (%d tiles)" % reach
		return
	if _fire_mode == 0:
		if _show_way:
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
	var burst: Dictionary = _map.auto_shot_info(shooter) if _fire_mode == 4 else {}
	var target: TftdUnitNode = _map.unit_at(tile)
	if not _map.can_shoot(shooter, aimed) or (_fire_mode == 4 and burst.is_empty()):
		_cost_label.text = "This weapon has no such shot"
	elif not _has_target(tile):
		_cost_label.text = "No target (Ctrl: fire anyway)"
	elif target and target.visible:
		if _map.has_clear_shot(shooter, tile):
			if not burst.is_empty():
				_cost_label.text = "Auto Shot Ã— %d   %d%%  (%d TU)" % [burst.rounds, burst.chance, burst.tu]
			else:
				_cost_label.text = "Accuracy: %d%%  (%d TU)" % [_map.get_hit_chance(shooter, aimed), _map.get_shot_tu(shooter, aimed)]
		else:
			_cost_label.text = "Line of fire blocked" if shooter.is_melee() else "Line of fire blocked (Ctrl: fire anyway)"

# Is there somebody seen on the tile to shoot at? Anything else needs Ctrl, as in the game.
func _has_target(tile: Vector3i) -> bool:
	var target: TftdUnitNode = _map.unit_at(tile)
	return target != null and target.visible and target.is_alive() and target != _map.get_selected_unit()

func _pick_under_mouse(screen_pos: Vector2) -> Vector3i:
	if _cam.has_method("tile_at"):
		return _cam.tile_at(screen_pos) # the tile the cursor shows
	var origin := _cam.project_ray_origin(screen_pos)
	var dir := _cam.project_ray_normal(screen_pos)
	var on_unit := _map.pick_unit(origin, dir)
	return on_unit if on_unit.x >= 0 else _map.pick_tile(origin, dir)

func _clear_preview() -> void:
	for c in _preview_root.get_children():
		c.queue_free()
	_cost_label.text = "Path TU: -" if _show_way and not _use_panel else ""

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
		var offset := float(unit.get_size() - 1)
		dot.position = _map.unit_world_pos(tiles[i]) + Vector3(offset, 0.25, offset)
		_preview_root.add_child(dot)

func _on_end_turn_pressed() -> void:
	if _mine():
		_clear_preview()
		_map.end_turn()

func _on_unit_selected(_unit: TftdUnitNode) -> void:
	if _shots_menu: _shots_menu.hide()
	_set_fire_mode(0) # another aquanaut starts with the weapon down: the next click walks
	_last_hover_tile = Vector3i(-1, -1, -1)

func _on_unit_moved(_unit: TftdUnitNode, _new_tile: Vector3i) -> void:
	if _cam and _cam.has_method("watch_contact"):
		_cam.watch_contact(_unit)
	_refresh_hud()

var _panic_busy := false
var _notice_list: VBoxContainer

func _condition_changed(condition: String, unit: TftdUnitNode) -> void:
	if not is_inside_tree(): return
	var friendly: bool = unit.get_meta("original_side",unit.get_faction()) == 0
	if not friendly and not unit.visible: return
	if condition=="Unconscious":
		var delay: float = unit.get_meta("stun_pose",0.0)
		if delay < 0:
			await get_tree().create_timer(-delay,false).timeout
			if not is_instance_valid(unit) or not unit.is_alive() or unit.is_conscious(): return
	_squad_units.clear()
	_refresh_hud.call_deferred()
	if not _notice_list:
		var overlay := CanvasLayer.new()
		overlay.layer = 10
		add_child(overlay)
		_notice_list = VBoxContainer.new()
		overlay.add_child(_notice_list)
		_notice_list.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
		_notice_list.grow_horizontal = Control.GROW_DIRECTION_BOTH
		_notice_list.offset_top = 38
		_notice_list.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var banner := Label.new()
	banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var subject := str(unit.name).replace("_", " ")
	if unit.get_meta("original_side", unit.get_faction()) == 1 and condition in ["Unconscious", "Regained consciousness"]:
		subject = "Alien"
	banner.text = "%s   •   %s" % [subject, condition.to_upper()]
	if condition == "Died from a fatal wound":
		banner.text = "%s has died from a fatal wound" % str(unit.name).replace("_", " ")
	banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	banner.add_theme_font_size_override("font_size",19)
	banner.add_theme_color_override("font_color",Color("ffe087"))
	banner.add_theme_stylebox_override("normal",_box(Color("05192af0"),Color("779eab"),4,1,10))
	_notice_list.add_child(banner)
	if condition in ["Unconscious", "Died from a fatal wound"]: _check_win_loss.call_deferred()
	get_tree().create_timer(5.0 if condition == "Died from a fatal wound" else 3.2,false).timeout.connect(banner.queue_free)

func _resolve_panic(u: TftdUnitNode) -> void:
	var action: String = u.get_meta("panic_action","")
	if action.is_empty(): return
	if not u.is_conscious():
		u.panic_action(false)
		return
	var titles := {"freeze":"Panicked and froze","flee":"Panicked and tried to flee","berserk":"Gone berserk"}
	_condition_changed(titles[action],u)
	if u.visible:
		_cam.focus(u.global_position)
		await get_tree().create_timer(.55,false).timeout
	if not is_instance_valid(u):return
	if not u.is_conscious() or _battle_over:
		u.panic_action(false)
		return
	u.panic_action(true)
	if action=="flee":
		var spots := _map.reachable_tiles_for(u,u.get_tu()).filter(func(t):
			var diff: Vector3i = t-u.get_grid_pos()
			return maxi(absi(diff.x),absi(diff.y)) in range(2,6))
		if not spots.is_empty(): _map.unit_move(u,spots.pick_random())
	elif action=="berserk":
		# No targeting of hidden enemies. Fire wildly on the same level.
		for i in 5:
			if not is_instance_valid(u) or not u.is_conscious() or _battle_over: break
			var goal := u.get_grid_pos()+Vector3i(randi_range(-5,5),randi_range(-5,5),0)
			if goal.x<0 or goal.y<0 or goal.x>=_map.get_map_cols() or goal.y>=_map.get_map_rows(): continue
			if not _map.can_shoot(u,false) or u.is_melee():
				_map.unit_turn(u,goal)
				break
			if not _map.unit_fire(u,goal,false,true).fired: break
			await get_tree().create_timer(.42,false).timeout
	while is_inside_tree() and (_map.any_unit_moving() or _effects.is_flying() or get_tree().paused):
		await get_tree().process_frame
	if is_instance_valid(u): u.panic_action(false)

func _on_turn_changed(_turn: int, active_faction: int) -> void:
	_done_units.clear()
	_visited.clear()
	_squad_units.clear()
	_refresh_hud()
	_panic_busy = true
	_end_turn_btn.disabled = true
	_waypoints.clear()
	var map_name: String = _map.map_name
	while is_inside_tree() and (get_tree().paused or _effects.is_flying() or _towing > 0): # nobody acts before the last shot has struck
		await get_tree().process_frame
	if not is_inside_tree() or _map.map_name!=map_name: return
	for u in _map.get_units():
		if is_instance_valid(u) and u.get_faction()==active_faction and u.get_meta("panic_turn",-1)==_turn:
			await _resolve_panic(u)
	_panic_busy = false
	_end_turn_btn.disabled = active_faction != 0 or _battle_over
	_refresh_hud()
	if active_faction == 1 and is_inside_tree() and not _battle_over and _map.get_active_faction() == 1 and _map.map_name == map_name:
		_ai.run_alien_turn()
	elif active_faction==2 and is_inside_tree() and not _battle_over and _map.get_active_faction()==2 and _map.map_name==map_name:
		await _ai.run_civilian_turn()
		if is_inside_tree() and not _battle_over and _map.get_active_faction()==2 and _map.map_name==map_name:
			_map.end_turn()

func _on_alien_turn_finished() -> void:
	if not _battle_over and _map.get_active_faction() == 1:
		_map.end_turn()

func _build_result_panel(canvas: CanvasLayer) -> void:
	_result_panel = ResultScreen.new()
	canvas.add_child(_result_panel)
	var actions := [["Restart", _on_restart_pressed], ["Next Map", _on_next_map_pressed]]
	if Engine.has_meta("tftd_mission"):
		actions = [["Continue", _back_to_geoscape]]
		if Engine.get_meta("tftd_mission").get("skirmish",false) and not Stages.NEXT.has(_deployment()):
			actions = [["Replay", _replay_skirmish]]
	actions.append(["Main Menu", _leave_mission])
	_result_panel.setup(actions)

# Battle Only has no campaign roster. Give the combat credit system a stable
# local ID, including after a tactical reload, without creating a campaign.
func _track_squad() -> void:
	for u in _map.get_units():
		if not u.condition_changed.is_connected(_condition_changed):
			u.condition_changed.connect(_condition_changed.bind(u))
	if Engine.has_meta("tftd_mission"): return
	var index := 0
	for u in _map.get_units():
		if u.get_meta("original_side",u.get_faction())!=0 or u.get_type_key().begins_with("TANK01"): continue
		index += 1
		if not u.has_meta("soldier_id"): u.set_meta("soldier_id",-index)
		if not u.has_meta("career"): u.set_meta("career",{})

func _summary_mission() -> Dictionary:
	if Engine.has_meta("tftd_mission"): return Engine.get_meta("tftd_mission")
	var crew := []
	for u in _map.get_units():
		if not u.has_meta("soldier_id"): continue
		var stats:Dictionary = u.get_meta("campaign_stats",{}).duplicate()
		stats.merge({"tu":u.get_max_tu(),"health":u.get_max_health(),"reactions":u.get_reactions(),"firing":u.get_firing_accuracy()})
		crew.append({"id":u.get_meta("soldier_id"),"name":str(u.name).replace("_"," "),"stats":stats})
	var kit := {}
	for item in _map.get_meta("craft_stock",{}):
		var label = _map.STOCK_IDS.find_key(item)
		if label!=null: kit[label]=_map.get_meta("craft_stock")[item]
	return {"crew":crew,"loadout":kit,"seed":_map.battle_seed}

func _show_debrief() -> void:
	if not _final_result.is_empty(): return
	var m := _summary_mission()
	_final_result = _mission_result(m)
	_final_result["shown"] = true
	var interim:bool = _final_result.outcome=="won" and Stages.NEXT.has(_deployment())
	var state = Engine.get_meta("tftd_geo_state") if Engine.has_meta("tftd_mission") and Engine.has_meta("tftd_geo_state") else null
	var roster := Debrief.personnel(m,_final_result,state,interim)
	var title:String = {"won":"Mission complete","lost":"Mission failed","aborted":"Mission aborted"}[_final_result.outcome]
	if interim: title = "Advancing to next stage" if _transfer_exit else "Area secured"
	elif _objective()>0 and _final_result.outcome=="won": title = "Objective destroyed"
	var location:String = _deployment() if _deployment()!="" else _map.map_name
	_result_panel.present(_final_result,roster,title,location.replace("_"," "),interim)

func _leave_mission() -> void:
	if preload("res://scripts/tactical_records.gd").iron_slot():
		_back_to_geoscape()
		return
	if not Engine.has_meta("tftd_geo_state"):
		_return_to_menu()
		return
	var ask := ConfirmationDialog.new()
	ask.title = "Return to Main Menu?"
	ask.dialog_text = "This result and unsaved campaign progress will be lost.\nChoose Continue to keep playing."
	ask.ok_button_text = "Leave campaign"
	ask.confirmed.connect(_return_to_menu)
	ask.canceled.connect(ask.queue_free)
	add_child(ask)
	ask.popup_centered()

func _return_to_menu() -> void:
	for key in ["tftd_geo_state","tftd_mission","tftd_mission_result","tftd_geo_news","tftd_base_id","tftd_open","tftd_battle_level"]:
		if Engine.has_meta(key): Engine.remove_meta(key)
	Engine.set_meta("tftd_returning_to_menu",true)
	get_tree().change_scene_to_file("res://geoscape/main_menu.tscn")

var _transfer_exit:=false
func _deployment()->String:
	return Engine.get_meta("tftd_mission",{}).get("deployment","")

func _objective()->int:
	match _deployment():
		"TLETH_P3":return 14
		"ARTIFACT_SITE_P2","ALIEN_COLONY_P2":return 3
	return 0

func _on_exit(u)->bool:
	var p=_map.get_tile_parts_xyz(u.get_grid_pos())
	return _map.get_part_info(p.x).get("special",0)==13 or _map.get_part_info(p.y).get("special",0)==13

func _check_win_loss() -> void:
	if _battle_over or _equipment_layer:
		return
	var alive := [0, 0, 0] # X-COM, aliens, civilians
	for u in _map.get_units():
		if u.is_conscious():
			alive[int(u.get_meta("original_side",u.get_faction()))] += 1
	var objective=_objective()
	if alive[0]>0 and (_map.objective_count(objective)>0 if objective>0 else alive[1]>0):
		return
	_battle_over = true
	_end_turn_btn.disabled = true
	var map_name: String = _map.map_name
	while is_inside_tree() and _battle_over and (get_tree().paused or _burst_pending > 0 or _map.any_unit_dying() or _effects.is_flying()): # let the last one fall first
		await get_tree().process_frame
	if is_inside_tree() and _battle_over and _map.map_name == map_name:
		_show_debrief()

func _start_battle(map_name: String) -> void:
	_ai.reset_memory()
	_map.map_name = map_name
	_map.start()
	_apply_daylight()
	_battle_over = false
	_track_squad()
	_final_result = {}
	_aborted = false
	_transfer_exit = false
	_result_panel.visible = false
	_end_turn_btn.disabled = false
	_last_hover_tile = Vector3i(-1, -1, -1)
	_set_fire_mode(0)
	_cam.recenter()
	if get_tree().current_scene == self and scene_file_path == "res://scenes/battle.tscn": _prepare_squad()

# The battle's outcome for the Geoscape (geoscape/geo_state.gd apply_result): won, lost or aborted, and how many of
# the squad came home. Campaign roster order follows deployment order.
func _replay_skirmish() -> void:
	get_tree().change_scene_to_file("res://scenes/battle.tscn")

func _back_to_geoscape() -> void:
	var mission: Dictionary = Engine.get_meta("tftd_mission")
	var result = _final_result if not _final_result.is_empty() else _mission_result(mission)
	if result.outcome=="won" and Stages.NEXT.has(mission.get("deployment","")):
		Engine.set_meta("tftd_mission",Stages.advance(mission,result,_map))
		get_tree().change_scene_to_file("res://scenes/battle.tscn")
		return
	if mission.get("skirmish",false):
		_return_to_menu()
		return
	Engine.set_meta("tftd_mission_result",result)
	Engine.remove_meta("tftd_mission")
	get_tree().change_scene_to_file("res://geoscape/geoscape.tscn")

func _mission_result(mission: Dictionary) -> Dictionary:
	var alive := [0, 0, 0]
	for u in _map.get_units():
		if u.is_conscious():
			alive[int(u.get_meta("original_side",u.get_faction()))] += 1
	var outcome := "aborted" if _aborted else "won" if alive[1] == 0 and alive[0] > 0 else "lost"
	if _transfer_exit or (_objective()>0 and _map.objective_count(_objective())==0 and alive[0]>0):outcome="won"
	elif _objective()>0 and outcome=="won":outcome="lost"
	var survivors: int = _abort_counts.x if outcome == "aborted" else alive[0]
	if outcome=="won":
		for unit in _map.get_units():
			if unit.is_alive() and not unit.is_conscious() and unit.get_meta("original_side",unit.get_faction())==0:
				survivors += 1
	var lost_ids := []
	var service := {}
	var lost_vehicles := []
	var vehicle_returns := []
	var crew: Array = mission.get("crew",[])
	var index := 0
	for u in _map.get_units():
		if u.get_meta("original_side",u.get_faction()) != 0: continue
		var lost:bool=not u.is_alive() or (outcome=="lost" and not u.is_conscious()) or (outcome=="aborted" and not _map.is_craft_tile(u.get_grid_pos()))
		if _transfer_exit and not lost and not _on_exit(u):lost=true
		if u.get_type_key().begins_with("TANK01"):
			if lost:lost_vehicles.append(u.get_type_key())
			else: vehicle_returns.append({"model":u.get_type_key(),"rounds":u.get_meta("sws_ammo")})
			continue
		if index < crew.size():
			var id := int(u.get_meta("soldier_id",crew[index].id))
			var record: Dictionary = u.get_meta("career",{}).duplicate(true)
			record.killed = not u.is_alive()
			record.injury = maxi(0,u.get_max_health()-u.get_health())
			service[str(id)] = record
			if lost: lost_ids.append(id)
		index+=1
	var captives := []
	if outcome=="won":
		for alien in _map.get_units():
			if not alien.has_meta("captured"):continue
			var role:String=alien.get_meta("alien_role",Debrief.ROLES.get(alien.get_type_key(),""))
			captives.append(Debrief.captive_name(role))
	var loot := _recovered_items(mission.get("loadout",{})) if outcome=="won" else {}
	if _transfer_exit:
		loot.salvage={}
		captives.clear()
	var result := {"craft_id":mission.get("craft_id",-1),"site_id":mission.get("site_id",-1),
		"outcome":outcome,"survivors":survivors,"aliens_left":alive[1],"salvage":loot.get("salvage",{}),
		"returned":loot.get("returned",{}),"issued":mission.get("loadout",{}),"service":service,"lost_ids":lost_ids,"lost_vehicles":lost_vehicles,"vehicle_returns":vehicle_returns,"captives":captives}
	# An item picked up in an earlier stage can be in the current kit
	# without being part of the transport's original loadout.
	if mission.has("prior"):
		for item in result.returned:
			var extra=maxi(0,int(result.returned[item])-int(mission.prior.issued.get(item,0)))
			if extra>0:result.salvage[item]=int(result.salvage.get(item,0))+extra
	result.crossing=_transfer_exit
	result.deployment=mission.get("deployment","")
	var state = Engine.get_meta("tftd_geo_state") if Engine.has_meta("tftd_mission") and Engine.has_meta("tftd_geo_state") else null
	result.report=Debrief.tally(mission,result,_map.get_units(),state)
	Stages.merge(result,mission.get("prior",{}))
	return result

func _on_restart_pressed() -> void:
	_start_battle(_map.map_name)

func _on_next_map_pressed() -> void:
	if _map.battlefield:
		if _map.starter_triton:
			_map.terrain = "VOLC" if _map.terrain == "CORAL" else "CORAL"
			_map.mcd_names = PackedStringArray(_map.TERRAIN_SETS[_map.terrain])
		_map.battle_seed = 0
		_start_battle("")
		return
	_start_battle("CORAL%02d" % ((int(_map.map_name.substr(5, 2)) + 1) % 13))

func _on_enemy_spotted(_unit: TftdUnitNode, _count: int) -> void:
	_cost_label.text = "Alien spotted!"

func _on_shot_fired(shooter: TftdUnitNode, result: Dictionary) -> void:
	if shooter == _map.get_selected_unit() and shooter.has_meta("sws_ammo"):
		if shooter.get_meta("sws_ammo") == 0:
			_cost_label.text = "Out of ammunition"
			_walk_again()
		else:
			_refresh_panel()
	# The simulation resolves the burst as a single order. Space out the
	# muzzle reports and projectiles even when the first hit kills the target.
	var index := int(result.get("burst_index", 0))
	if index > 0:
		_burst_pending += 1
		await get_tree().create_timer(float(result.burst_delay), false).timeout
		_burst_pending -= 1
		if not is_inside_tree() or not is_instance_valid(shooter): return
	if _cam and _cam.has_method("watch_attack") and is_instance_valid(shooter):
		_cam.watch_attack(shooter, result)
	_play_shot_sounds(shooter, result)
	_effects.play(result)
	_refresh_hud()
	if result.has("victims"): # it is under way for a while: tell nothing yet
		_cost_label.text = "Shot fired" if result.has("drone_blasts") else "Torpedo away"
		_check_win_loss()
		await get_tree().create_timer(result.flight_time, false).timeout
		if not is_inside_tree():
			return
	var hit: TftdUnitNode = result.unit if is_instance_valid(result.unit) else null
	var victims: Array = result.get("victims", [])
	var seen := victims.filter(func(u: Variant) -> bool: return is_instance_valid(u) and u.visible)
	if result.has("victims") and result.hit_type != 0:
		var killed := seen.filter(func(u: TftdUnitNode) -> bool: return not u.is_alive()).size()
		var out := seen.filter(func(u):return u.is_alive() and not u.is_conscious()).size()
		_cost_label.text = "Blast  %d caught, %d unconscious, %d killed" % [seen.size(),out,killed]
	elif hit and hit.visible:
		_cost_label.text = "%s %s" % [hit.name, "hit" if hit.is_conscious() else ("unconscious" if hit.is_alive() else "killed")]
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

	var flight: float = result.get("flight_time", 0.14)
	if result.get("melee", false) and result.has("strike"):
		# A blow: the swing is heard as it comes down, not while it is wound back.
		_strike_noises(result, end_world)
		var swing := maxf(0.0, flight - 0.14)
		if swing > 0.0:
			await get_tree().create_timer(swing, false).timeout
			if not is_inside_tree():
				return
		flight -= swing
	if fire_sfx >= 0:
		_map.play_sound(fire_sfx, start_world)

	await get_tree().create_timer(flight, false).timeout
	if not is_inside_tree():
		return

	if hit_type != 0 and hit_sfx >= 0:
		_map.play_sound(hit_sfx, end_world)
	for c in cries.slice(0, 5): # more at once is only noise
		if c[0] >= 0:
			_map.play_sound(c[0], c[1])

const StrikeSound := preload("res://scripts/strike_sound.gd")

# The vibro blade drills: its motor from the aim to the pull-out, the main noise of the blow. The tazer crackles
# while it is pressed on; a thermic lance's point burns while it is held in.
func _strike_noises(result: Dictionary, at: Vector3) -> void:
	var strike: String = result.strike
	if not strike in ["drill", "tazer", "thrust", "ram"]:
		return
	var flight: float = result.get("flight_time", 0.2)
	var hold: float = result.get("hold", 0.3)
	var victim: Variant = result.get("unit", null)
	if strike in ["drill", "tazer"] and victim is TftdUnitNode and is_instance_valid(victim) and not victim.is_alive():
		hold = minf(hold, ShotEffects.KILLED_HOLD) # he drops off the point: the drill runs free, the tazer has nothing to bite
	var wet := int(_map.depth) > 0
	var sound: AudioStreamPlayer3D
	if strike == "drill":
		var held := hold if result.get("hit_type", 0) != 0 else minf(hold, 0.14) # a miss skids off at once
		sound = StrikeSound.player("", 0.0, StrikeSound.drill(snappedf(flight, 0.02), snappedf(held, 0.02)))
		sound.volume_db = 4.0
	else:
		var start := flight - 0.02 if strike == "tazer" else flight
		await get_tree().create_timer(start, false).timeout
		if not is_inside_tree():
			return
		if strike == "tazer":
			var held := hold if result.get("hit_type", 0) != 0 else 0.08
			sound = StrikeSound.player("", 0.0, StrikeSound.tazer(snappedf(held, 0.02)))
			sound.volume_db = 2.0
		else:
			sound = StrikeSound.player("sizzle", snappedf(hold + 0.25, 0.05))
			if strike == "ram":
				sound.volume_db = 3.0
	add_child(sound)
	sound.global_position = at
	if wet and (strike == "thrust" or strike == "ram"): # the drill and the tazer are timed to the blow: not slowed
		sound.pitch_scale = 0.8
	sound.play()

func _refresh_hud() -> void:
	if not _map:
		return
	_mode_btn_move.button_pressed = _fire_mode == 0
	_mode_btn_snap.button_pressed = _fire_mode == 1
	_mode_btn_aimed.button_pressed = _fire_mode == 2
	var side: String = ["X-COM Turn", "Alien Turn...", "Civilian Turn..."][_map.get_active_faction()]
	_turn_label.text = "Turn %d â€” %s â€” %s" % [_map.get_turn_number(), side, _local_time()]

	var u: TftdUnitNode = _map.get_selected_unit()
	_unit_label.text = str(u.name) if u else "No aquanaut selected"
	for pair in [[_tu_bar, "Time units", u.get_tu() if u else 0, u.get_max_tu() if u else 1], [_hp_bar, "Health", u.get_health() if u else 0, u.get_max_health() if u else 1]]:
		pair[0].max_value = pair[3]
		pair[0].value = pair[2]
		pair[0].modulate.a = 1.0 if u else 0.35
		pair[0].get_node("Text").text = "%s  %d / %d" % [pair[1], pair[2], pair[3]] if u else ""
	_stun_overlay(_hp_bar, u, u.get_max_health() if u else 1)
	_hp_bar.tooltip_text = "Stun %d" % u.get_meta("stun_points", 0) if u else ""
	_level_label.text = "%d / %d" % [_map.get_visible_level() + 1, _map.get_level_count()]
	_refresh_roster()
	_refresh_panel()
	var blow := _melee_action(u)
	_mode_btn_aimed.disabled = u != null and (not _map.can_shoot(u, true) or blow != "")
	_mode_btn_snap.disabled = u != null and not _map.can_shoot(u, false)
	var snap_text := blow if blow != "" else "Snap"
	_mode_btn_snap.text = "%s (%d TU)" % [snap_text, _map.get_shot_tu(u, false)] if u and not _mode_btn_snap.disabled else snap_text
	var aimed_text := "Launch" if u and _map.get_max_waypoints(u) > 0 else "Aimed"
	_mode_btn_aimed.text = "%s (%d TU)" % [aimed_text, _map.get_shot_tu(u, true)] if u else aimed_text

# --- The game's own panel -------------------------------------------------------------------------------------------
# The battle panel as the player's game files have it (UFOGRAPH/ICONS.BDY, read when the battle screen is built;
# nothing of it is stored), across the whole width of the screen, with its buttons where the game has them.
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
	_palette.resize(256)
	for c in 256:
		_palette[c] = Color8(lbm[cmap + c * 3], lbm[cmap + c * 3 + 1], lbm[cmap + c * 3 + 2])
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
	# Enlarged four times with its edges kept (Scale2x, twice), so that the small panel is not a blur of squares.
	var art := pixels.slice(PANEL_TOP * 320, (PANEL_TOP + PANEL_H) * 320)
	var w := 320
	var h := PANEL_H
	for pass_no in 2:
		art = _scale2x(art, w, h)
		w *= 2
		h *= 2
	var rgba := PackedByteArray()
	rgba.resize(w * h * 4)
	for p in w * h:
		var colour := art[p]
		rgba[p * 4] = lbm[cmap + colour * 3]
		rgba[p * 4 + 1] = lbm[cmap + colour * 3 + 1]
		rgba[p * 4 + 2] = lbm[cmap + colour * 3 + 2]
		rgba[p * 4 + 3] = 255
	var img := Image.create_from_data(w, h, false, Image.FORMAT_RGBA8, rgba)
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

# Time units (row 41) and health (row 49) from x 170, a point to a pixel up to 101: rows 0 and 2 and an end cap
# to the most, the middle row to what is left. Energy and morale occupy rows 45 and 53.
# `ci` is the node being drawn: a panel being rebuilt can still draw once before it is freed, and must draw
# on itself, not on the new panel's bars.
func _draw_panel_bars(ci: Control) -> void:
	var u: TftdUnitNode = _map.get_selected_unit() if _map else null
	if u == null or _palette.size() < 256:
		return
	var k := _panel_scale
	var energy:int=u.get_meta("energy",60)
	var stamina:int=u.get_meta("campaign_stats",{}).get("stamina",60)
	var morale:int=u.get_meta("morale",100)
	var stun := clampi(u.get_meta("stun_points", 0), 0, mini(101, u.get_health()))
	if not _panel_old_art: # the same bars, smooth, over the panel's own art
		HudArt.draw_bars(ci, k, [[41, u.get_tu(), u.get_max_tu(), _palette[0x97], _palette[0x94]],
			[45,energy,stamina,_palette[0x37],_palette[0x34]],[53,morale,100,_palette[0x57],_palette[0x54]],
			[49, u.get_health(), u.get_max_health(), _palette[0x0B], _palette[9]]])
		if stun: ci.draw_rect(Rect2(Vector2(170.45, 49.7) * k, Vector2(stun - 0.2, 1.6) * k), STUN_GREY)
		return
	for bar in [[41, u.get_tu(), u.get_max_tu(), 0x97, 0x94], [45,energy,stamina,0x37,0x34],[53,morale,100,0x57,0x54],[49, u.get_health(), u.get_max_health(), 0x0B, 9]]:
		var most := mini(bar[2], 101)
		var now := clampi(bar[1], 0, most)
		var y: float = bar[0]
		var edge: Color = _palette[bar[3]]
		ci.draw_rect(Rect2(Vector2(170, y) * k, Vector2(most, 1) * k), edge)
		ci.draw_rect(Rect2(Vector2(170, y + 2) * k, Vector2(most, 1) * k), edge)
		ci.draw_rect(Rect2(Vector2(170 + most, y) * k, Vector2(1, 3) * k), edge)
		ci.draw_rect(Rect2(Vector2(170, y + 1) * k, Vector2(now, 1) * k), _palette[bar[4]])
	if stun: ci.draw_rect(Rect2(Vector2(170, 50) * k, Vector2(stun, 1) * k), STUN_GREY)

func _scale2x(src: PackedByteArray, w: int, h: int) -> PackedByteArray:
	var out := PackedByteArray()
	out.resize(w * h * 4)
	for y in h:
		for x in w:
			var p := src[y * w + x]
			var a := src[maxi(y - 1, 0) * w + x]
			var d := src[mini(y + 1, h - 1) * w + x]
			var c := src[y * w + maxi(x - 1, 0)]
			var b := src[y * w + mini(x + 1, w - 1)]
			var o := y * 4 * w + x * 2
			out[o] = a if c == a and c != d and a != b else p
			out[o + 1] = b if a == b and a != c and b != d else p
			out[o + w * 2] = c if d == c and d != b and c != a else p
			out[o + w * 2 + 1] = d if b == d and b != a and d != c else p
	return out

func _panel_spot(x: float, y: float, w: float, h: float, tip: String, action: Callable) -> Button: # a place to click
	var b := Button.new()
	b.flat = false # a flat button draws none of the boxes: the lit look of a chosen one would never show
	b.focus_mode = Control.FOCUS_NONE
	b.tooltip_text = tip
	b.position = Vector2(x, y) * _panel_scale
	b.size = Vector2(w, h) * _panel_scale
	b.add_theme_stylebox_override("normal", StyleBoxEmpty.new())
	b.add_theme_stylebox_override("hover", _box(Color(1, 1, 1, 0.16), Color(1, 1, 1, 0.5), 2, 1, 0))
	b.add_theme_stylebox_override("pressed", _box(Color(1.0, 0.85, 0.25, 0.55), Color(1.0, 0.95, 0.5, 1.0), 2, 2, 0)) # lit, as a chosen button is
	b.add_theme_stylebox_override("hover_pressed", _box(Color(1.0, 0.9, 0.35, 0.5), Color(1.0, 1.0, 0.7, 1.0), 2, 2, 0))
	b.add_theme_stylebox_override("disabled", _box(Color(0, 0, 0, 0.35), Color(0, 0, 0, 0), 2, 0, 0))
	if action.is_valid():
		b.pressed.connect(action)
	else:
		b.disabled = true # the engine has nothing for it
	_panel.add_child(b)
	return b

# The lit, hovered and greyed looks of a small button cover the button as drawn (HudArt.SMALL[i], the game's own
# rectangle), though the place to click stays the game's click area.
func _fit_look(b: Button, i: int) -> void:
	var s: Array = HudArt.SMALL[i]
	var at := Vector2(s[0], s[1]) * _panel_scale
	var end := Vector2(s[0] + s[2], s[1] + s[3]) * _panel_scale
	for state in ["hover", "pressed", "hover_pressed", "disabled"]:
		var box := b.get_theme_stylebox(state) as StyleBoxFlat
		if box == null:
			continue
		box.expand_margin_left = b.position.x - at.x
		box.expand_margin_top = b.position.y - at.y
		box.expand_margin_right = end.x - (b.position.x + b.size.x)
		box.expand_margin_bottom = end.y - (b.position.y + b.size.y)

func _panel_text(x: float, y: float, w: float, h: float, colour: Color) -> Label:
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

# Builds the panel for the size the screen has now; called again whenever that changes.
func _build_original_panel(root: Control) -> void:
	_hud_root = root
	if _panel_picture == null:
		_panel_picture = _read_panel()
		if _panel_picture == null:
			return
		get_viewport().size_changed.connect(func(): _build_original_panel(_hud_root))
	if _panel:
		_panel.queue_free()
		_panel_info.queue_free()
	var screen := get_viewport().get_visible_rect().size
	_panel_scale = maxf(2.0, floorf(screen.x / 480.0)) # small, in the middle
	var left := floorf((screen.x - 320 * _panel_scale) * 0.5)
	_panel = TextureRect.new()
	_panel.texture = _panel_picture
	_panel.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_panel.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_panel.stretch_mode = TextureRect.STRETCH_SCALE
	_panel.position = Vector2(left, screen.y - PANEL_H * _panel_scale)
	_panel.size = Vector2(320, PANEL_H) * _panel_scale
	_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	_panel.visible = _use_panel or not _panel_built
	root.add_child(_panel)
	root.move_child(_panel, 0)
	_panel_art = HudArt.new() # under everything laid over the panel
	_panel_art.depth = int(_map.depth)
	_panel_art.size = _panel.size
	_panel.add_child(_panel_art)
	_apply_panel_art()
	# Two rows of seven buttons, as the picture has them.
	var top := [
		["Aquanaut up a level", func(): _unit_level(1)],
		["Show one level more (E)", func(): _change_level(1)],
		["Map (M)", _toggle_map],
		["Inventory (I)", _toggle_inventory],
		["The next aquanaut (Tab)", func(): _select_next(1)],
		["Show all levels, or only up to the aquanaut's", _toggle_layers],
		["End the turn", _on_end_turn_pressed],
	]
	var low := [
		["Aquanaut down a level", func(): _unit_level(-1)],
		["Show one level less (Q)", func(): _change_level(-1)],
		["Kneel down (4 TU) or stand up (8 TU) (K)", _kneel],
		["Look at the selected aquanaut (C)", _centre_on_selected],
		["Done with this aquanaut: the next one", _next_and_done],
		["Options", _show_options],
		["Abort the mission", _ask_abort],
	]
	for i in 7:
		_panel_spot(48 + 32 * i, 0, 32, 16, top[i][0], top[i][1]) # the game's click areas are the whole cells
		_panel_spot(48 + 32 * i, 16, 32, 16, low[i][0], low[i][1])
	# Time units kept back: for kneeling, for nothing, for a snap shot, for an aimed one; and giving the rest away.
	_reserve_btns.clear()
	var spots := [[54, 34, 20, 10, "Keep no time units back", 0], [75, 34, 20, 10, "Keep the time units for a snap shot", 1],
		[54, 44, 20, 9, "Keep the time units for an aimed shot", 2]]
	for s in spots:
		var b := _panel_spot(s[0], s[1], s[2], s[3], s[4], _set_reserve.bind(s[5]))
		b.toggle_mode = true
		_reserve_btns.append(b)
		_fit_look(b, 1 + s[5])
	_fit_look(_panel_spot(75, 44, 20, 9, "Auto shot: no weapon in this engine fires one", Callable()), 4)
	_reserve_kneel_btn = _panel_spot(97, 34, 9, 19, "Keep the time units for kneeling down as well", Callable())
	_fit_look(_reserve_kneel_btn, 5)
	_reserve_kneel_btn.disabled = false
	_reserve_kneel_btn.toggle_mode = true
	_reserve_kneel_btn.toggled.connect(func(on: bool): _reserve_kneel = on)
	_reserve_kneel_btn.set_pressed_no_signal(_reserve_kneel)
	# As in the game: a right-click, and only that, gives away the rest of the time units.
	var spend := _panel_spot(43, 34, 9, 20, "Right-click: give away the rest of the time units", func(): pass)
	spend.button_mask = MOUSE_BUTTON_MASK_RIGHT
	_fit_look(spend, 0)
	spend.pressed.connect(_spend_all)
	# The hands: walking on the left, the weapon's shots on the right.
	_panel_spot(8, 4, 32, 48, "Left hand", _show_hand_menu.bind(3)).button_mask = MOUSE_BUTTON_MASK_LEFT | MOUSE_BUTTON_MASK_RIGHT
	_panel_spot(280, 4, 32, 48, "Right hand: shots, priming, throwing", _show_hand_menu.bind(2)).button_mask = MOUSE_BUTTON_MASK_LEFT | MOUSE_BUTTON_MASK_RIGHT
	var stats := _panel_spot(106, 34, 158, 18, "The aquanaut's sheet", _toggle_sheet) # name and bars, as in the game
	stats.add_theme_stylebox_override("hover", StyleBoxEmpty.new())
	stats.add_theme_stylebox_override("pressed", StyleBoxEmpty.new())
	_panel_hand_pics.clear()
	_panel_hand_rounds.clear()
	for box in [Vector2(8, 4), Vector2(280, 4)]: # what is in each hand, as the game shows it
		var pic := TextureRect.new()
		pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		pic.stretch_mode = TextureRect.STRETCH_SCALE
		pic.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
		pic.position = box * _panel_scale
		pic.size = Vector2(32, 48) * _panel_scale
		_panel.add_child(pic)
		_panel_hand_pics.append(pic)
		var n := _panel_text(box.x, box.y, 16, 7, Color(1.0, 1.0, 0.7)) # rounds left, in the corner
		_panel_hand_rounds.append(n)
	_panel_move = _panel_text(8, 20, 31, 14, Color(0.75, 0.95, 1.0))
	_panel_hand = _panel_text(280, 14, 32, 26, Color(0.75, 0.95, 1.0))
	for l in [_panel_move, _panel_hand]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.autowrap_mode = TextServer.AUTOWRAP_WORD
	# The readouts: name, time units and health as numbers and as bars.
	_panel_name = _panel_text(136, 32.3, 134, 8, Color(0.80, 0.90, 1.0))
	_panel_name.add_theme_font_size_override("font_size", int(6.0 * _panel_scale)) # its tails clear the counters at 41
	_panel_tu = _panel_text(134, 41, 17, 7, Color(1.0, 1.0, 0.7)) # on the counters
	_panel_hp = _panel_text(134, 49, 17, 7, Color(1.0, 0.85, 0.8))
	for l in [_panel_tu, _panel_hp]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.add_theme_font_size_override("font_size", int(5.6 * _panel_scale)) # the counters are 7 high
		l.add_theme_constant_override("line_spacing", 0)
	_panel_bars = Control.new()
	_panel_bars.size = _panel.size
	_panel_bars.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel_bars.draw.connect(_draw_panel_bars.bind(_panel_bars))
	_panel.add_child(_panel_bars)
	# What the click would cost or do, over the panel.
	_panel_info = Label.new()
	_panel_info.position = Vector2(0, _panel.position.y - 30)
	_panel_info.size = Vector2(screen.x, 26)
	_panel_info.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_panel_info.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel_info.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	_panel_info.add_theme_constant_override("outline_size", 6)
	_panel_info.visible = _panel.visible
	root.add_child(_panel_info)
	if _shots_menu == null:
		_shots_menu = HandActions.new()
		_shots_menu.id_pressed.connect(func(id: int):
			if id == 2: _on_aimed_pressed()
			elif id == 14: _show_medikit()
			elif id == 16: _scan_motion()
			elif id == 10: _prime()
			elif id in [12,13,15]:
				_set_fire_mode(0)
				_mental_action=id
				_cam.set_cursor_mode(true,"aim")
				_cost_label.text = "Select a visible target" if id == 15 else "Select a visible alien"
			elif id == 11:
				_set_fire_mode(3)
				_throw_item = _menu_item
			else: _set_fire_mode(id))
		_fuse_menu = GrenadeTimer.new()
		_fuse_menu.chosen.connect(_prime_with)
		_fuse_menu.cancelled.connect(_shots_menu.show)
		_fuse_menu.options_requested.connect(_show_options)
		root.add_child(_fuse_menu)
		root.add_child(_shots_menu)
		_abort_ask = ConfirmationDialog.new()
		_abort_ask.title = "Abort the mission"
		_abort_ask.ok_button_text = "Abort"
		_abort_ask.confirmed.connect(_abort)
		root.add_child(_abort_ask)
	if _panel_built:
		_refresh_hud()
	_panel_built = true

func _mine() -> bool: # may the player give an order now?
	return not _panic_busy and not _equipment_layer and _burst_pending == 0 and _map != null and not _battle_over and _map.get_active_faction() == 0 and not _map.any_unit_moving()

func _show_options() -> void:
	if not _map or (_result_panel and _result_panel.visible): return
	if get_tree().paused and not (_fuse_menu and _fuse_menu.visible): return
	if _shots_menu: _shots_menu.hide()
	add_child(BattleOptions.new())

func _show_shots() -> void:
	_show_hand_menu(2)

# What can be done with what is in a hand: the weapon's shots, priming a grenade, throwing anything.
# Vehicle guns are fixed parts of the rig.
const MOUNTS := ItemPictures.MOUNTS

func _show_hand_menu(hand: int) -> void:
	var u: TftdUnitNode = _map.get_selected_unit()
	if u == null or not _mine():
		return
	var types: Array = _map.get_item_types()
	var held := {}
	var right_weapon := false
	for it in _map.get_unit_items(u):
		if it.container == hand:
			held = it
		if it.container == 2 and not types.is_empty():
			var rt: Dictionary = types[it.type]
			right_weapon = rt.firearm or rt.melee or not (rt.ammo as Array).is_empty()
	_shots_menu.clear()
	var mounted := hand == 2 and MOUNTS.has(u.get_type_key())
	if mounted and int(u.get_meta("sws_ammo")) <= 0:
		_cost_label.text = "Out of ammunition"
		_walk_again()
		return
	if held.is_empty() and not types.is_empty() and not mounted:
		return
	var t: Dictionary = types[held.type] if not held.is_empty() else {}
	var is_weapon: bool = not t.is_empty() and (t.firearm or t.melee or not (t.ammo as Array).is_empty())
	var shots := mounted or types.is_empty() or (is_weapon and (hand == 2 or not right_weapon)) # the engine fights with this one
	_menu_item = held.get("id", -1)
	if not t.is_empty():
		if held.type == 23 and _mc_known("Particle Disturbance Sensor"):
			_shots_menu.action(16, "Use Sensor", u.get_max_tu()/4)
		if held.type == 24:
			_shots_menu.action(14, "Use Medi-Kit", 10)
		if held.type == 46 and _mc_known("M.C. Reader"):
			_shots_menu.action(15, "Use M.C. Reader", u.get_max_tu() / 2)
		if held.type == 25 and _mc_known("M.C. Disruptor"):
			_shots_menu.action(12,"Molecular Control",25)
			_shots_menu.action(13,"Panic",25)
		_shots_menu.action(11, "Throw", u.get_max_tu() * 25 / 100)
		if t.grenade > 0 and held.fuse < 0:
			_shots_menu.action(10, "Prime Grenade", u.get_max_tu() * 50 / 100)
	if shots and _map.weapon_blocked_on_land(u):
		_cost_label.text = WATER_ONLY
		_refresh_hud()
		if mounted: return
	if shots and t.get("melee", false) and not t.get("firearm", false):
		# A blade, a lance or the tazer: one blow, as in the game ("Stun" for the tazer, "Hit" for the rest).
		if _map.can_shoot(u, false):
			_shots_menu.action(1, _melee_action(u), _map.get_shot_tu(u, false), _map.get_hit_chance(u, false))
		_shots_menu.present(get_viewport().get_mouse_position())
		return
	var burst: Dictionary = _map.auto_shot_info(u)
	if shots and not burst.is_empty():
		_shots_menu.action(4, "Auto Shot", burst.tu, burst.chance)
	if shots and _map.can_shoot(u, false):
		_shots_menu.action(1, "Snap Shot", _map.get_shot_tu(u, false), _map.get_hit_chance(u, false))
	if shots and _map.can_shoot(u, true):
		var title := "Launch" if _map.get_max_waypoints(u) > 0 else "Aimed Shot"
		_shots_menu.action(2, title, _map.get_shot_tu(u, true), _map.get_hit_chance(u, true))
	_shots_menu.present(get_viewport().get_mouse_position())

# Priming: a timed grenade asks when; a proximity grenade is armed at once.
func _show_medikit() -> void:
	if not _mine(): return
	var actor := _map.get_selected_unit()
	var patient := _map.medikit_target(actor)
	if not patient:
		_condition_changed("Face an adjacent aquanaut to treat them", actor)
		return
	var item := _menu_item
	var window := AcceptDialog.new()
	window.title = "Medi-Kit   •   " + str(patient.name).replace("_", " ")
	window.exclusive = true
	window.visibility_changed.connect(func():
		if not window.visible: window.queue_free())
	add_child(window)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 9)
	window.add_child(column)
	var status := Label.new()
	column.add_child(status)
	var part := OptionButton.new()
	for i in WOUND_PARTS.size():
		part.add_item(WOUND_PARTS[i].capitalize())
		if patient.get_wounds(i): part.select(i)
	column.add_child(part)
	var actions := ["Stimulant", "Heal selected wound", "Painkiller"]
	var buttons: Array[Button] = []
	for title in actions:
		var button := _hud_button(title, "", 350)
		column.add_child(button)
		buttons.append(button)
	var message := Label.new()
	column.add_child(message)
	var refresh := func():
		var doses := Vector3i.ZERO
		for it in _map.get_unit_items(actor):
			if it.id == item: doses = it.doses
		status.text = "Health %d/%d    Stun %d    %s\nEnergy %d    Morale %d    Medic TU %d" % [
			patient.get_health(), patient.get_max_health(), patient.get_meta("stun_points", 0),
			"Awake" if patient.is_conscious() else "Unconscious",
			patient.get_meta("energy", patient.get_meta("campaign_stats", {}).get("stamina", 60)),
			patient.get_meta("morale", 100), actor.get_tu()]
		for i in WOUND_PARTS.size():
			part.set_item_text(i, "%s   •   %d fatal wounds" % [WOUND_PARTS[i].capitalize(), patient.get_wounds(i)])
		for i in buttons.size():
			buttons[i].text = "%s   •   %d left   •   10 TU" % [actions[i], doses[i]]
			buttons[i].disabled = doses[i] == 0 or actor.get_tu() < 10
	for i in buttons.size():
		buttons[i].pressed.connect(func():
			var result := _map.use_medikit(actor, patient, item, i, part.selected)
			message.text = result.message
			refresh.call()
			_refresh_hud())
	refresh.call()
	window.popup_centered(Vector2i(400, 340))

func _prime() -> void:
	var u: TftdUnitNode = _map.get_selected_unit()
	if u == null or _menu_item < 0:
		return
	var types: Array = _map.get_item_types()
	for it in _map.get_unit_items(u):
		if it.id == _menu_item:
			if types[it.type].grenade == 2:
				_prime_with(0)
			else:
				_fuse_menu.present()
			return

func _prime_with(turns: int) -> void:
	var u: TftdUnitNode = _map.get_selected_unit()
	if u == null:
		return
	var res: Dictionary = _map.prime_item(u, _menu_item, turns)
	_cost_label.text = "Grenade is Activated!" if res.ok else str(res.message)
	_refresh_hud()

# A thrown item flies in an arc, turning over, and lies where it lands.
# The light, as the game has it (the rules are in tftd_map_light.cpp): the sun's shade for the hour sets the overall
# light; at night every living aquanaut is a lamp for 15 tiles around, and so is a chemical flare lying on the ground.
# By day they make no difference (a tile takes the brighter of the two), so their lamps fade in with the dark.
var _darkness := 0.0 # 0 full sun .. 1 the sun's shade at its darkest
var _unit_lamps := {} # unit -> its OmniLight3D
var _flare_lamps: Array[OmniLight3D] = []
var _lamp_clock := 0.0
const LAMP_REACH := 30.0 # 15 tiles

# The local time the craft landed at, and what light it gives (it stays for the whole battle, as in the game).
func _local_time() -> String:
	var shade: int = _map.get_sun_shade()
	var light := "day" if shade == 0 else "night" if shade >= 16 else "dusk" if _map.get_battle_hour() >= 12 else "dawn"
	return "%02d:%02d %s" % [_map.get_battle_hour(), _map.get_battle_minute(), light]

func _apply_daylight() -> void:
	_darkness = clampf(_map.get_sun_shade() / 16.0, 0.0, 1.0)
	var holder := get_node("WorldEnvironment") as WorldEnvironment
	if holder.has_meta("outside_environment"):
		holder.environment = holder.get_meta("outside_environment")
		holder.remove_meta("outside_environment")
	var interior: bool = _map.map_name == "XBASESDEF"
	if interior:
		_darkness = 0.0 # No daylight cycle or night-time helmet lights indoors.
	preload("res://scripts/map_lighting.gd").apply(self, int(_map.depth) == 0, _darkness, false, _map.get("terrain") == "ISLAND" or str(_map.get("map_name")).begins_with("ISLAND"))
	if interior:
		preload("res://scripts/base_lighting.gd").apply(self, _map)
	_update_lamps()

func _make_lamp(colour: Color) -> OmniLight3D:
	var lamp := OmniLight3D.new()
	lamp.light_color = colour
	lamp.omni_range = LAMP_REACH
	lamp.omni_attenuation = 0.3 # nearly even to its edge: a shade a tile over 15 tiles, as the game fades it
	lamp.light_energy = 0.9 * _darkness
	# Squad lamps overlap at close range. Limit glare without reducing their reach.
	lamp.light_specular = 0.10
	lamp.shadow_enabled = false # the game's light goes through walls
	lamp.visible = _darkness > 0.01
	return lamp

func _update_lamps() -> void:
	if not _map:
		return
	for u in _map.get_units():
		var lit: bool = u.get_faction() == 0 and u.is_conscious()
		if lit and not _unit_lamps.has(u):
			var lamp := _make_lamp(Color(0.75, 0.9, 1.0))
			lamp.position = Vector3(0.0, 1.6, 0.0)
			u.add_child(lamp)
			_unit_lamps[u] = lamp
		elif not lit and _unit_lamps.has(u):
			if is_instance_valid(_unit_lamps[u]):
				_unit_lamps[u].queue_free()
			_unit_lamps.erase(u)
	var flares: Array = _map.get_flare_tiles()
	while _flare_lamps.size() < flares.size():
		var lamp := _make_lamp(Color(0.45, 1.0, 0.7))
		lamp.light_energy *= 1.6 # a chemical glow: it reads on the floor next to an aquanaut's own light
		add_child(lamp)
		_flare_lamps.append(lamp)
	for i in _flare_lamps.size():
		var on := i < flares.size()
		_flare_lamps[i].visible = on and _darkness > 0.01
		if on:
			_flare_lamps[i].global_position = _map.unit_world_pos(flares[i]) + Vector3(0.0, 0.4, 0.0)

# The pulse glove: under water nothing can be thrown by arm, so the aquanaut holds the item out in the free hand and a
# palm-mounted hydro-jet fires a slug of pressurised water behind it. The item shoots off in a trail of bubbles, the
# water slows it, and it sinks the last bit, turning over, to lie where it came down. The reach and the time units are
# the game's own throw (the heavier the shorter). Above water it is a plain throw: the hand comes up and the item
# arcs over. The item is drawn lying on the floor once it is down.
const PulseSound := preload("res://scripts/pulse_sound.gd")
const PRESENT_TIME := 0.38 # the hand held out before the jet fires
var _towing := 0 # throws under way

func _on_item_thrown(unit: TftdUnitNode, res: Dictionary) -> void:
	_refresh_hud()
	var mesh: Mesh = _map.get_item_type_mesh(res.type)
	var to: Vector3 = res.to
	if mesh == null or unit == null:
		_map.refresh_ground_items()
		return
	_towing += 1
	var wet: bool = res.get("underwater", int(_map.depth) > 0)
	var weight := 3
	var types: Array = _map.get_item_types()
	if res.type >= 0 and res.type < types.size():
		weight = int(types[res.type].get("weight", 3))
	var item := MeshInstance3D.new()
	item.mesh = mesh
	add_child(item)
	unit.present_hand(to, PRESENT_TIME + (0.45 if wet else 0.17), not wet)
	var sound: AudioStreamPlayer3D = null
	if wet:
		sound = PulseSound.player()
		add_child(sound)
	var hold := func(_t: float) -> void: # in the hand, coming up toward the target
		if is_instance_valid(item) and is_instance_valid(unit):
			var palm := unit.get_present_palm()
			var aim := to - palm
			item.global_position = palm + Vector3(aim.x, 0.0, aim.z).normalized() * 0.09
			if Vector3(aim.x, 0.0, aim.z).length() > 0.01:
				item.look_at(item.global_position + Vector3(aim.x, 0.0, aim.z), Vector3.UP)
	var start := [Vector3.ZERO]
	var fire := func() -> void:
		start[0] = item.global_position
		if wet:
			if is_instance_valid(unit):
				unit.kick_hand()
			sound.global_position = start[0]
			sound.play()
			var way: Vector3 = (to - start[0]).normalized()
			for i in 22: # the jet: a cone of bubbles driven out of the palm
				var cone := (way + Vector3(randf_range(-0.35, 0.35), randf_range(-0.25, 0.3), randf_range(-0.35, 0.35))).normalized()
				_effects.bubble_moving(start[0] - way * 0.05, cone * randf_range(1.5, 5.0), 0.028)
			for i in 6: # and the backwash round the hand
				_effects.bubble_moving(start[0] - way * 0.12, (-way + Vector3(randf_range(-1, 1), randf_range(-0.2, 1), randf_range(-1, 1))).normalized() * 0.8, 0.022)
			_effects._shock_ring(start[0] + way * 0.08, Color(0.75, 0.9, 1.0, 0.22), 0.32, 0.16) # the pressure wave, faint
	var flat := Vector3(to.x - res.from.x, 0.0, to.z - res.from.z)
	var dist := maxf(flat.length(), 0.3)
	# Under water the jet starts it fast and the water takes the speed off; in the air it arcs at an even pace.
	var drag := 2.4 + weight * 0.12 if wet else 0.0
	var time := clampf(0.30 + dist / 11.0, 0.45, 2.2)
	if res.has("defended_tile") and _cam and _cam.has_method("watch_attack"):
		res["flight_time"] = PRESENT_TIME + time
		_cam.watch_attack(unit, res)
	if not wet:
		# Release above shoulder height. Rise to the apex and fall under the same gravity.
		var release_y: float = res.from.y + .28
		var apex := maxf(release_y,to.y) + clampf(dist*.115,.17,4.5)
		time = sqrt(2.*(apex-release_y)/9.81) + sqrt(2.*(apex-to.y)/9.81)
	var spin := Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)).normalized()
	var rate := randf_range(5.0, 9.0) / sqrt(float(maxi(weight, 1)))
	var trail := [Vector3.ZERO, 0.0]
	var fly := func(t: float) -> void:
		if not is_instance_valid(item):
			return
		var a: Vector3 = start[0]
		var s := t if drag == 0.0 else (1.0 - exp(-drag * t * time)) / (1.0 - exp(-drag * time)) # how far along
		var p := a.lerp(to, s)
		if wet:
			p.y = lerpf(a.y, to.y + 0.04, pow(s, 2.4)) # glides, then sinks as it slows
		else:
			p.y = lerpf(a.y, to.y, t) + .5*9.81*time*time*t*(1.-t)
		var spun := (1.0 - exp(-2.0 * t)) * rate * time if wet else t * rate * time * 1.6
		item.global_position = p
		item.basis = Basis(spin, spun) * Basis.looking_at(Vector3(flat.x, 0.0, flat.z).normalized() if flat.length() > 0.01 else Vector3.FORWARD, Vector3.UP)
		if wet: # the wake: bubbles shed along the way, fewer as it slows
			if (trail[0] as Vector3) == Vector3.ZERO:
				trail[0] = p
			var gap := 0.10 + s * 0.25
			var last: Vector3 = trail[0]
			while last.distance_to(p) > gap:
				last = last.move_toward(p, gap)
				_effects.bubble_moving(last, Vector3(randf_range(-0.2, 0.2), randf_range(0.1, 0.5), randf_range(-0.2, 0.2)), 0.02 + 0.015 * (1.0 - s))
			trail[0] = last
	var tween := create_tween()
	tween.tween_method(hold, 0.0, 1.0, PRESENT_TIME)
	tween.tween_callback(fire)
	tween.tween_method(fly, 0.0, 1.0, time)
	tween.tween_callback(func():
		if wet and is_instance_valid(item): # it settles in a puff of silt and a few bubbles
			for i in 5:
				_effects.bubble_moving(to + Vector3(randf_range(-0.15, 0.15), 0.05, randf_range(-0.15, 0.15)), Vector3(0.0, randf_range(0.2, 0.6), 0.0), 0.02)
		item.queue_free()
		if sound:
			sound.queue_free()
		_towing -= 1
		_map.refresh_ground_items()
		_cost_label.text = "Thrown")

func _wounds_text(u: TftdUnitNode) -> String:
	var parts: Array[String] = []
	for p in WOUND_PARTS.size():
		if u.get_wounds(p) > 0:
			parts.append("%s %d" % [WOUND_PARTS[p], u.get_wounds(p)])
	return ", ".join(parts) if not parts.is_empty() else "none"

const BloodCloudScript := preload("res://scripts/blood_cloud.gd")
const WOUND_PARTS := ["head", "torso", "right arm", "left arm", "right leg", "left leg"]

## A fatal wound: under water a cloud of blood leaves that part of the body for as long as it bleeds.
func _on_unit_wounded(part: int, wounds: int, u: TftdUnitNode) -> void:
	if _cost_label:
		_cost_label.text = "%s: fatal wound to the %s" % [str(u.name).replace("_", " "), WOUND_PARTS[part]]
	if int(_map.depth) <= 0:
		return
	var body := u.get_node_or_null("BodyPivot") as Node3D
	if body == null:
		return
	var cloud: CPUParticles3D = body.get_node_or_null("Blood%d" % part)
	if cloud == null:
		cloud = BloodCloudScript.new()
		cloud.name = "Blood%d" % part
		cloud.part = part
		body.add_child(cloud)
		if not u.unit_died.is_connected(_stop_bleeding):
			u.unit_died.connect(_stop_bleeding.bind(u))
	cloud.position = u.get_wound_place(part)
	cloud.set_wounds(wounds)

func _stop_bleeding(u: TftdUnitNode) -> void:
	var body := u.get_node_or_null("BodyPivot")
	if body == null:
		return
	for c in body.get_children():
		if c.has_method("set_wounds"):
			c.stop()

func _on_item_exploded(res: Dictionary) -> void:
	var at: Vector3 = res.world
	_effects.explosion(at + Vector3.UP * 0.4, int(_map.depth) > 0) # no bubbles above water
	_map.play_sound(29, at)
	var victims: Array = res.get("victims", [])
	var seen := victims.filter(func(u: Variant) -> bool: return is_instance_valid(u) and u.visible)
	var killed := seen.filter(func(u: TftdUnitNode) -> bool: return not u.is_alive()).size()
	_cost_label.text = "Grenade: %d caught, %d killed" % [seen.size(), killed]
	_refresh_hud()
	_check_win_loss()

# Up or down a level: by whatever way the rules give the aquanaut from where they stand.
func _unit_level(step: int) -> void:
	var u: TftdUnitNode = _map.get_selected_unit()
	if u == null or not _mine():
		return
	var to := u.get_grid_pos() + Vector3i(0, 0, step)
	if not _move_allowed(u, to):
		return
	if _map.order_move(to):
		_map.set_visible_level(maxi(_map.get_visible_level(), to.z))
	else:
		_cost_label.text = "No way %s from here" % ("up" if step > 0 else "down")
	_refresh_hud()

func _kneel() -> void:
	var u: TftdUnitNode = _map.get_selected_unit()
	if u == null or not _mine():
		return
	if not u.can_kneel():
		_cost_label.text = "Cannot kneel"
	elif not _map.order_kneel():
		_cost_label.text = "Not enough TUs to %s" % ("stand up" if u.is_kneeling() else "kneel")
	else:
		_cost_label.text = "Kneeling" if u.is_kneeling() else "Standing"
	_refresh_hud()

func _spend_all() -> void:
	if _mine() and _map.order_spend_all():
		_clear_preview()
		_refresh_hud()

func _set_reserve(kind: int) -> void:
	_reserve = kind
	_refresh_hud()

# The time units the selected aquanaut is to keep.
func _reserved(u: TftdUnitNode) -> int:
	var keep := 0
	if _reserve > 0 and _map.can_shoot(u, _reserve == 2):
		keep = _map.get_shot_tu(u, _reserve == 2)
	if _reserve_kneel and u.can_kneel() and not u.is_kneeling():
		keep += 4
	return keep

# Would the walk leave what is kept back? Says so if not.
func _move_allowed(u: TftdUnitNode, dest: Vector3i) -> bool:
	var keep := _reserved(u)
	if keep == 0:
		return true
	var cost: int = _map.path_cost_for(u, dest)
	if cost < 0:
		return true # no way at all: the order itself says so
	if u.is_kneeling():
		cost += 8
	if cost <= u.get_tu() - keep:
		return true
	_cost_label.text = "Time units reserved (%d)" % keep
	_refresh_panel()
	return false

func _toggle_layers() -> void:
	var top: int = _map.get_level_count() - 1
	var u: TftdUnitNode = _map.get_selected_unit()
	_map.set_visible_level(top if _map.get_visible_level() < top else (u.get_grid_pos().z if u else 0))
	_refresh_hud()

func _next_and_done() -> void:
	var u: TftdUnitNode = _map.get_selected_unit()
	if u and not _done_units.has(u):
		_done_units.append(u)
	_select_next(1)

# The mission ends with whoever is aboard the craft.
func _ask_abort() -> void:
	if _battle_over or _map.get_active_faction() != 0:
		return
	var aboard := 0
	var out := 0
	for u in _squad():
		if is_instance_valid(u) and u.is_alive():
			if _map.is_craft_tile(u.get_grid_pos()): aboard += 1
			else: out += 1
	_abort_counts = Vector2i(aboard, out)
	_abort_ask.dialog_text = "%d aboard the craft would return.\n%d outside would be left behind." % [aboard, out]
	_transfer_exit=false
	if not _abort_ask.canceled.is_connected(_cancel_transfer):_abort_ask.canceled.connect(_cancel_transfer)
	if Stages.NEXT.has(_deployment()):
		var crossing=0
		for u in _squad():
			if u.is_alive() and _on_exit(u):crossing+=1
		if crossing>0:
			_transfer_exit=true
			_abort_ask.dialog_text="Advance %d units on the exit tiles? All others will be left behind."%crossing
	_abort_ask.popup_centered()

func _cancel_transfer()->void:
	_transfer_exit=false

func _abort() -> void:
	_battle_over = true
	_clear_preview()
	_aborted = not _transfer_exit
	_end_turn_btn.disabled = true
	_show_debrief()

func _refresh_spotted() -> void:
	if _hud_root == null or _map == null:
		return
	var seen: Array = []
	var u: TftdUnitNode = _map.get_selected_unit()
	if u and not _battle_over and _map.get_active_faction() == 0:
		for other in _map.get_units():
			if other.get_faction() == 1 and other.is_conscious() and other.visible and _map.can_see(u, other):
				seen.append(other)
		seen = seen.slice(0, 10) # the game has room for ten
	if seen == _spotted and _spotted_root and _spotted_root.is_inside_tree():
		return
	_spotted = seen
	if _spotted_root:
		_spotted_root.queue_free()
	_spotted_root = Control.new()
	_spotted_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(_spotted_root)
	var sc := _panel_scale if _use_panel and _panel else 2.0
	var screen := get_viewport().get_visible_rect().size
	var bottom := _panel.position.y if _use_panel and _panel else screen.y - 150.0
	# As in the game: 15 by 11, stacked upward every 12 from just over the panel, 5 from the right edge.
	for i in seen.size():
		var b := Button.new()
		b.text = str(i + 1)
		b.focus_mode = Control.FOCUS_NONE
		b.tooltip_text = "Look at this alien"
		b.size = Vector2(15.0, 11.0) * sc
		b.position = Vector2(screen.x - 20.0 * sc, bottom - (16.0 + 12.0 * i) * sc)
		b.add_theme_font_size_override("font_size", int(7 * sc))
		b.add_theme_color_override("font_color", Color.WHITE)
		b.add_theme_color_override("font_hover_color", Color.WHITE)
		b.add_theme_stylebox_override("normal", _box(Color(0.72, 0.06, 0.04), Color(1.0, 0.45, 0.4), 1, 1, 0))
		b.add_theme_stylebox_override("hover", _box(Color(0.9, 0.12, 0.08), Color(1.0, 0.8, 0.75), 1, 1, 0))
		b.add_theme_stylebox_override("pressed", _box(Color(0.5, 0.03, 0.02), Color(1.0, 0.8, 0.75), 1, 1, 0))
		b.pressed.connect(_look_at_alien.bind(seen[i]))
		_spotted_root.add_child(b)

## The blow of the hand weapon an aquanaut fights with: "Stun" for one that stuns (the Thermal Tazer), "Hit" for the
## other blades and lances; "" for a gun or an empty hand.
func _melee_action(u: TftdUnitNode) -> String:
	if u == null or not u.is_melee() or not u.get_type_key().begins_with("TDXCOM_"):
		return ""
	var types: Array = _map.get_item_types()
	for it in _map.get_unit_items(u):
		if it.container in [2, 3] and it.type < types.size() and types[it.type].melee:
			return "Stun" if int(types[it.type].get("damage", -1)) == 5 or it.type == 26 else "Hit"
	return "Hit"

func _look_at_alien(alien: TftdUnitNode) -> void:
	if not is_instance_valid(alien):
		return
	_cam.focus(alien.global_position)
	_map.set_visible_level(alien.get_grid_pos().z)
	_refresh_hud()

# Share only the stock issued to this mission. Spare items remain on the
# deployment tile (or in base stores) when the squad enters combat.
func _prepare_squad() -> void:
	if _equipment_layer or _map.get_item_types().is_empty(): return
	var crew := _squad().filter(func(u): return u.is_alive() and u.get_type_key().begins_with("TDXCOM_"))
	if crew.is_empty(): return
	_map.set_meta("equipment_pool", _map.get_meta("deployment_stock", {}))
	if _map.has_meta("deployment_stock"): _map.remove_meta("deployment_stock")
	_equipment_layer = CanvasLayer.new()
	_equipment_layer.name = "SquadEquipment"
	_equipment_layer.layer = 100
	_equipment_layer.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(_equipment_layer)
	var screen := InventoryScreen.new()
	_equipment_layer.add_child(screen)
	screen.deployment_crew = crew
	screen.open(_map, crew[0])
	screen.options_requested.connect(_show_options)
	screen.switch_unit.connect(func(step: int):
		screen.show_unit(crew[posmod(crew.find(screen.unit) + step, crew.size())]))
	screen.closed.connect(_deploy_squad)
	# Freeze the battlefield and its input while the inventory and Escape
	# menu retain their own processing modes.
	process_mode = Node.PROCESS_MODE_DISABLED

func _deploy_squad() -> void:
	if not _equipment_layer: return
	_map.remove_meta("equipment_pool")
	_equipment_layer.hide()
	_equipment_layer.queue_free()
	_equipment_layer = null
	process_mode = Node.PROCESS_MODE_INHERIT
	_map.update_visibility()
	if not _map.get_selected_unit():
		for member in _squad():
			if member.is_conscious():
				_select_unit(member)
				break
	_refresh_hud()
	_check_win_loss()

# Ordinary inventory uses the current tile and normal time costs.
func _toggle_inventory() -> void:
	if _inventory and is_instance_valid(_inventory):
		_inventory.queue_free()
		_inventory = null
		_cam.edge_scroll = bool(CampaignPrefs.value("edges",true))
		_refresh_hud()
		return
	var u: TftdUnitNode = _map.get_selected_unit()
	if u == null or u.get_faction() != 0 or not _mine() or _map.get_item_types().is_empty():
		return
	_set_fire_mode(0)
	_cam.edge_scroll = false # the view stays put behind the screen
	_inventory = InventoryScreen.new()
	_hud_root.add_child(_inventory)
	_inventory.open(_map, u)
	_inventory.closed.connect(_toggle_inventory)
	_inventory.switch_unit.connect(func(step: int):
		_select_next(step)
		var now: TftdUnitNode = _map.get_selected_unit()
		if now and _inventory:
			_inventory.show_unit(now))

# The aquanaut's sheet: what the engine knows of them. Nobody carries anything but their weapon yet.
func _toggle_sheet() -> void:
	if _sheet and is_instance_valid(_sheet):
		_sheet.queue_free()
		_sheet = null
		return
	var u: TftdUnitNode = _map.get_selected_unit()
	if u == null:
		return
	_sheet = PanelContainer.new()
	var box := VBoxContainer.new()
	box.custom_minimum_size = Vector2(340, 0)
	_sheet.add_child(box)
	var title := Label.new()
	title.text = str(u.name).replace("_", " ")
	title.add_theme_font_size_override("font_size", 20)
	box.add_child(title)
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 24)
	box.add_child(grid)
	var rows := [["Time units", "%d / %d" % [u.get_tu(), u.get_max_tu()]], ["Health", "%d / %d" % [u.get_health(), u.get_max_health()]],
		["Stun", str(u.get_meta("stun_points",0))], ["Armour · front / rear", "%d / %d" % [u.get_plate(0), u.get_plate(2)]],
		["Right / left / under", "%d / %d / %d" % [u.get_plate(1), u.get_plate(3), u.get_plate(4)]], ["Firing accuracy", str(u.get_firing_accuracy())], ["Reactions", str(u.get_reactions())],
		["Fatal wounds", _wounds_text(u)], ["Stance", "Kneeling" if u.is_kneeling() else "Standing"], ["In the right hand", str(u.get_weapon_key()).replace("_", " ").capitalize()]]
	var mental: Dictionary = u.get_meta("campaign_stats", {})
	if mental.get("psi_skill", 0) > 0:
		rows.append(["M.C. strength / skill", "%d / %d" % [mental.get("psi_strength", 0), mental.psi_skill]])
	if _map.can_shoot(u, false):
		var burst: Dictionary = _map.auto_shot_info(u)
		if not burst.is_empty():
			rows.append(["Auto Shot", "%d%%, %d TU" % [burst.chance, burst.tu]])
		rows.append([_melee_action(u) if _melee_action(u) != "" else "Snap shot", "%d%%, %d TU" % [_map.get_hit_chance(u, false), _map.get_shot_tu(u, false)]])
	if _map.can_shoot(u, true) and _melee_action(u) == "":
		rows.append(["Launch" if _map.get_max_waypoints(u) > 0 else "Aimed shot", "%d%%, %d TU" % [_map.get_hit_chance(u, true), _map.get_shot_tu(u, true)]])
	for r in rows:
		for k in 2:
			var l := Label.new()
			l.text = r[k]
			if k == 0: l.add_theme_color_override("font_color", HUD_DIM)
			grid.add_child(l)
	var close := _hud_button("Close", "", 80)
	close.size_flags_horizontal = Control.SIZE_SHRINK_END
	close.pressed.connect(_toggle_sheet)
	box.add_child(close)
	_hud_root.add_child(_sheet)
	_sheet.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_sheet.position.y -= 80

# The map: the level in view from above, what has been seen of it, the squad and the aliens in sight. A click looks there.
func _toggle_map() -> void:
	if _minimap and is_instance_valid(_minimap):
		_minimap.queue_free()
		_minimap = null
		return
	var cols: int = _map.get_map_cols()
	var rows: int = _map.get_map_rows()
	var level: int = _map.get_visible_level()
	var img := Image.create(cols * 3, rows * 3, false, Image.FORMAT_RGBA8)
	img.fill(Color(0.01, 0.03, 0.05))
	for y in rows:
		for x in cols:
			var seen := 0
			var z := level
			var parts := Vector3i.ZERO
			while z >= 0: # the highest thing at or below the level in view
				seen = _map.get_tile_fog(Vector3i(x, y, z))
				parts = _map.get_tile_parts_xyz(Vector3i(x, y, z))
				if seen > 0 and parts != Vector3i.ZERO: break
				z -= 1
			if z < 0:
				continue
			var depth := 1.0 - 0.22 * (level - z)
			var c := Color(0.10, 0.24, 0.30) if parts.x > 0 else Color(0.03, 0.08, 0.11)
			if _map.is_craft_tile(Vector3i(x, y, z)): c = Color(0.30, 0.34, 0.38)
			if parts.y > 0: c = c.lightened(0.28)
			c = c * depth * (1.0 if seen == 255 else 0.6)
			c.a = 1.0
			img.fill_rect(Rect2i(x * 3, y * 3, 3, 3), c)
			var wall := Color(0.75, 0.85, 0.9) * (1.0 if seen == 255 else 0.6)
			wall.a = 1.0
			if parts.z >= 65536: img.fill_rect(Rect2i(x * 3, y * 3, 1, 3), wall)
			if parts.z % 65536 > 0: img.fill_rect(Rect2i(x * 3, y * 3, 3, 1), wall)
	for u in _map.get_units():
		if not u.is_alive() or (u.get_faction() != 0 and not u.visible):
			continue
		var at: Vector3i = u.get_grid_pos()
		var dot := Color(1.0, 0.9, 0.2) if u.get_faction() == 0 else Color(1.0, 0.2, 0.15)
		if u == _map.get_selected_unit(): dot = Color.WHITE
		img.fill_rect(Rect2i(at.x * 3, at.y * 3, 3 * u.get_size(), 3 * u.get_size()), dot)
	var screen := get_viewport().get_visible_rect().size
	var room := Vector2(screen.x * 0.8, (screen.y - PANEL_H * _panel_scale) * 0.86)
	var zoom := maxf(1.0, floorf(minf(room.x / img.get_width(), room.y / img.get_height())))
	_minimap = PanelContainer.new()
	var box := VBoxContainer.new()
	_minimap.add_child(box)
	var title := Label.new()
	title.text = "Level %d of %d: click to look there" % [level + 1, _map.get_level_count()]
	title.add_theme_color_override("font_color", HUD_DIM)
	box.add_child(title)
	var picture := TextureRect.new()
	picture.texture = ImageTexture.create_from_image(img)
	picture.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.custom_minimum_size = Vector2(img.get_size()) * zoom
	picture.mouse_filter = Control.MOUSE_FILTER_STOP
	picture.gui_input.connect(func(event: InputEvent):
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			var tile := Vector3i(int(event.position.x / (3 * zoom)), int(event.position.y / (3 * zoom)), level)
			if _cam and _cam.has_method("focus"): _cam.focus(_map.unit_world_pos(tile))
			_toggle_map())
	box.add_child(picture)
	_hud_root.add_child(_minimap)
	_minimap.position = Vector2((screen.x - picture.custom_minimum_size.x) * 0.5 - 8, maxf(8.0, (room.y / 0.86 - picture.custom_minimum_size.y) * 0.5 - 20))

# The panel's art: the project's own drawing, or (Options, "Original panel art") the game's picture enlarged.
func _apply_panel_art() -> void:
	if _panel == null or _panel_art == null:
		return
	_panel.texture = _panel_picture if _panel_old_art else null
	_panel_art.visible = not _panel_old_art
	if _panel_bars:
		_panel_bars.queue_redraw()

# Which of the two sets of controls is on the screen.
func _set_original_panel(on: bool) -> void:
	_use_panel = on and _panel != null
	if _panel:
		_panel.visible = _use_panel
		_panel_info.visible = _use_panel
	_own_bar.visible = not _use_panel
	_refresh_hud()

func _refresh_panel() -> void:
	if not _use_panel or _panel == null:
		return
	var u: TftdUnitNode = _map.get_selected_unit()
	_panel_name.text = str(u.name).replace("_", " ") + ("   (kneeling)" if u.is_kneeling() else "") if u else ""
	_panel_tu.text = str(u.get_tu()) if u else ""
	_panel_hp.text = str(u.get_health()) if u else ""
	_panel_bars.queue_redraw()
	_panel_move.text = ""
	_panel_hand.text = ["", "\n\n\nSNAP", "\n\n\nLAUNCH" if u and _map.get_max_waypoints(u) > 0 else "\n\n\nAIMED", "\n\n\nTHROW", "\n\n\nAUTO"][_fire_mode]
	var types: Array = _map.get_item_types()
	var in_hand := {}
	if u:
		for it in _map.get_unit_items(u):
			if it.container == 2 or it.container == 3:
				in_hand[it.container] = it
	for i in 2:
		var it: Dictionary = in_hand.get(3 if i == 0 else 2, {})
		var pic := _panel_hand_pics[i]
		pic.texture = null
		_panel_hand_rounds[i].text = ""
		if i == 1 and u and MOUNTS.has(u.get_type_key()):
			_panel_hand_rounds[i].text = str(u.get_meta("sws_ammo"))
			pic.texture = ItemPictures.mount(u.get_type_key())
			pic.position = Vector2(280,4) * _panel_scale
			if not pic.texture:
				_panel_hand.text = "FIRE"
			continue
		if it.is_empty() or types.is_empty():
			continue
		var t: Dictionary = types[it.type]
		pic.texture = ItemPictures.picture(_map, t.bigobs)
		pic.position = (Vector2(8 if i == 0 else 280, 4) + Vector2((2 - t.width) * 8, (3 - t.height) * 8)) * _panel_scale
		if it.fuse >= 0:
			_panel_hand_rounds[i].text = "!"
		elif it.clip_type >= 0:
			_panel_hand_rounds[i].text = str(it.clip_rounds)
		elif not (t.ammo as Array).is_empty():
			_panel_hand_rounds[i].text = "0"
	for i in _reserve_btns.size():
		_reserve_btns[i].set_pressed_no_signal(_reserve == i)
	_panel_info.text = "%s    %s" % [_turn_label.text, _cost_label.text]

# Inventory indices are local to the tactical item table. Count loose and
# loaded clips once, including equipment picked up by surviving divers.
func _recovered_items(manifest: Dictionary) -> Dictionary:
	const STOCK=preload("res://scripts/map_loader.gd").STOCK_IDS
	const EXTRA={45:"Zrbite",50:"Aquatoid Corpse",51:"Gill Man Corpse",52:"Lobster Man Corpse",
		53:"Tasoth Corpse",54:"Calcinite Corpse",55:"Deep One Corpse",56:"Bio-Drone Corpse",57:"Tentaculat Corpse"}
	const PARTS={2:"Ion-Beam Accelerators",3:"Magnetic Navigation",4:"Alien Sub Construction",
		5:"Alien Cryogenics",6:"Alien Cloning",7:"Alien Learning Arrays",8:"Alien Implanter",
		9:"Examination Room",10:"Aqua Plastics",11:"Alien Reanimation Zone"}
	const LARGE={"HALLUCIN":"Hallucinoid Corpse","XARQUID":"Xarquid Corpse","TRISCEN":"Triscene Corpse"}
	var inventory:=_map.recovery_inventory()
	var salvage:Dictionary={}
	var returned:Dictionary={}
	for it in inventory.items:
		for idx in [it.type,it.clip_type]:
			if idx<0:continue
			var name_key=EXTRA.get(idx) if EXTRA.has(idx) else STOCK.find_key(idx)
			if name_key==null:continue
			if manifest.has(name_key) and int(returned.get(name_key,0))<int(manifest[name_key]):
				returned[name_key]=int(returned.get(name_key,0))+1
			elif idx>=28:
				salvage[name_key]=int(salvage.get(name_key,0))+1
	# Large aliens have no single-tile corpse in the tactical item table.
	for unit in _map.get_units():
		if unit.is_alive() or unit.has_meta("captured") or unit.get_faction()!=1:continue
		var body:String=LARGE.get(unit.get_type_key(),"")
		if body!="":salvage[body]=int(salvage.get(body,0))+1
	# Only intact components at the end of combat contribute to recovery.
	for kind in inventory.parts:
		var count:int=inventory.parts[kind]
		if kind==10:count=int(count/10)
		if count>0:salvage[PARTS[kind]]=count
		if kind==2:salvage["Zrbite"]=int(salvage.get("Zrbite",0))+50*count
	return {"salvage":salvage,"returned":returned}
