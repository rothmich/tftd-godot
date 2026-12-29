extends Control
const BANKS := [
	{"path": "res://../cache/fidelity/aaa/models", "source": "Workshop", "rank": 0},
	{"path": "res://../cache/fidelity/google-dec29/models", "source": "Local", "rank": 1},
	{"path": "res://../cache/fidelity/google-extra/models", "source": "Extra", "rank": 2},
	{"path": "res://../cache/fidelity/defences/models", "source": "Defence", "rank": 3},
	{"path": "res://../cache/terrain/triton-fitted", "source": "Fitted", "rank": 4},
	{"path": "res://../cache/terrain/scenery", "source": "Scenery", "rank": 5},
]
const MUTED := Color("96adbd")
var entries: Array[Dictionary] = []
var selected := -1
var showing_stock := false
var drag_active := false
var azimuth := 0.52
var elevation := 0.22
var radius := 1.0
var distance := 3.0
var pivot: Node3D
var mount: Node3D
var camera: Camera3D
var list: ItemList
var search: LineEdit
var name_text: Label
var detail: Label
var stock_button: Button
var screen: SubViewportContainer
var viewport: SubViewport
var triangles: Label
var resolution: Label
var maps: Label


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_build()
	_scan()
	if not entries.is_empty():
		select_entry(0)


func _label(s: String, size := 13, color := Color("dce8ef")) -> Label:
	var l := Label.new()
	l.text = s
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	return l


func _panel() -> PanelContainer:
	var p := PanelContainer.new()
	var style := StyleBoxFlat.new()
	style.bg_color = Color("0c1b26")
	style.border_color = Color("254053")
	style.set_border_width_all(1)
	style.set_corner_radius_all(4)
	style.content_margin_left = 12
	style.content_margin_right = 12
	style.content_margin_top = 10
	style.content_margin_bottom = 10
	p.add_theme_stylebox_override("panel", style)
	return p


func _button(s: String) -> Button:
	var b := Button.new()
	b.text = s
	b.custom_minimum_size = Vector2(42, 36)
	b.add_theme_font_size_override("font_size", 12)
	return b


func _build() -> void:
	var background := ColorRect.new()
	background.color = Color("07131b")
	background.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	background.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(background)

	var main := VBoxContainer.new()
	main.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	main.offset_left = 18
	main.offset_right = -18
	main.offset_top = 14
	main.offset_bottom = -14
	main.add_theme_constant_override("separation", 9)
	add_child(main)

	var header := _panel()
	main.add_child(header)
	var header_row := HBoxContainer.new()
	header.add_child(header_row)
	var titles := VBoxContainer.new()
	header_row.add_child(titles)
	titles.add_child(_label("GEOSCAPE ARCHIVE  /  4K MODEL INSPECTION", 11, Color("65ddcf")))
	titles.add_child(_label("3D Workshop", 23, Color("f0f6f8")))
	var header_spacer := Control.new()
	header_spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header_row.add_child(header_spacer)
	var close_button := _button("CLOSE  ×")
	close_button.pressed.connect(_close)
	header_row.add_child(close_button)

	var row := HBoxContainer.new()
	row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	row.add_theme_constant_override("separation", 9)
	main.add_child(row)

	var left_panel := _panel()
	left_panel.custom_minimum_size.x = 255
	left_panel.size_flags_vertical = Control.SIZE_EXPAND_FILL
	row.add_child(left_panel)
	var left_content := VBoxContainer.new()
	left_content.add_theme_constant_override("separation", 8)
	left_panel.add_child(left_content)
	left_content.add_child(_label("MODEL LIBRARY", 11, Color("65ddcf")))
	search = LineEdit.new()
	search.placeholder_text = "Search model key…"
	search.clear_button_enabled = true
	search.text_changed.connect(func(_text: String): _refresh())
	left_content.add_child(search)
	list = ItemList.new()
	list.size_flags_vertical = Control.SIZE_EXPAND_FILL
	list.item_selected.connect(_select_visible)
	left_content.add_child(list)

	screen = SubViewportContainer.new()
	screen.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	screen.size_flags_vertical = Control.SIZE_EXPAND_FILL
	screen.stretch = true
	screen.gui_input.connect(_input_preview)
	row.add_child(screen)
	viewport = SubViewport.new()
	viewport.size = Vector2i(1100, 760)
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d = Viewport.MSAA_2X
	screen.add_child(viewport)

	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color("07131b")
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("91a8ba")
	environment.ambient_light_energy = 0.72
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	environment.tonemap_white = 1.2
	environment.ssao_enabled = true
	environment.ssao_intensity = 1.1
	environment.glow_enabled = true
	environment.glow_intensity = 0.12
	viewport.world_3d = World3D.new()
	viewport.world_3d.environment = environment
	var world_environment := WorldEnvironment.new()
	world_environment.environment = environment
	viewport.add_child(world_environment)

	pivot = Node3D.new()
	pivot.rotation = Vector3(elevation, azimuth, 0)
	viewport.add_child(pivot)
	mount = Node3D.new()
	viewport.add_child(mount)
	camera = Camera3D.new()
	camera.position.z = distance
	camera.near = 0.01
	camera.far = 500
	camera.current = true
	pivot.add_child(camera)

	var key_light := DirectionalLight3D.new()
	key_light.rotation_degrees = Vector3(-31, -28, 9)
	key_light.light_energy = 1.55
	key_light.shadow_enabled = true
	key_light.directional_shadow_max_distance = 35
	viewport.add_child(key_light)
	var cool_light := OmniLight3D.new()
	cool_light.position = Vector3(-3, 2, 2)
	cool_light.light_color = Color("62d8ed")
	cool_light.light_energy = 1.55
	cool_light.omni_range = 12
	viewport.add_child(cool_light)
	var warm_light := OmniLight3D.new()
	warm_light.position = Vector3(3, 1, -2)
	warm_light.light_color = Color("f2b779")
	warm_light.light_energy = 0.82
	warm_light.omni_range = 10
	viewport.add_child(warm_light)

	var right_panel := _panel()
	right_panel.custom_minimum_size.x = 240
	right_panel.size_flags_vertical = Control.SIZE_EXPAND_FILL
	row.add_child(right_panel)
	var right_content := VBoxContainer.new()
	right_content.add_theme_constant_override("separation", 9)
	right_panel.add_child(right_content)
	right_content.add_child(_label("ASSET DETAIL", 11, Color("65ddcf")))
	name_text = _label("Choose a model", 19, Color("f0f6f8"))
	name_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	right_content.add_child(name_text)
	detail = _label("Waiting for local model banks", 12, MUTED)
	detail.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	right_content.add_child(detail)
	right_content.add_child(HSeparator.new())
	for label in ["TRIANGLES / SURFACES", "LARGEST TEXTURE", "MATERIAL MAPS"]:
		right_content.add_child(_label(label, 10, MUTED))
		var value := _label("—", 12)
		value.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		right_content.add_child(value)
		if label == "TRIANGLES / SURFACES":
			triangles = value
		elif label == "LARGEST TEXTURE":
			resolution = value
		else:
			maps = value

	var footer := _panel()
	main.add_child(footer)
	var footer_row := HBoxContainer.new()
	footer_row.add_theme_constant_override("separation", 8)
	footer.add_child(footer_row)
	var previous_button := _button("←  PREVIOUS")
	previous_button.pressed.connect(func(): _step(-1))
	footer_row.add_child(previous_button)
	var next_button := _button("NEXT  →")
	next_button.pressed.connect(func(): _step(1))
	footer_row.add_child(next_button)
	stock_button = _button("SHOW MATCHED STOCK")
	stock_button.pressed.connect(_toggle_stock)
	footer_row.add_child(stock_button)
	var footer_spacer := Control.new()
	footer_spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	footer_row.add_child(footer_spacer)
	var reset_button := _button("RESET VIEW")
	reset_button.pressed.connect(_reset)
	footer_row.add_child(reset_button)
	footer_row.add_child(_label("DRAG TO ROTATE  ·  WHEEL TO ZOOM", 10, MUTED))


func _scan() -> void:
	var found: Array[Dictionary] = []
	for bank in BANKS:
		var base := ProjectSettings.globalize_path(bank.path).replace("\\", "/")
		var dir := DirAccess.open(base)
		if dir == null:
			continue
		var seen_in_bank := {}
		dir.list_dir_begin()
		var file := dir.get_next()
		while not file.is_empty():
			if not dir.current_is_dir() and file.to_lower().ends_with(".glb"):
				var key := file.get_basename()
				if not seen_in_bank.has(key):
					found.append(
						{
							"key": key,
							"path": base.path_join(file),
							"source": bank.source,
							"rank": bank.rank
						}
					)
					seen_in_bank[key] = true
			file = dir.get_next()
		dir.list_dir_end()
	entries.assign(found)
	entries.sort_custom(
		func(a, b):
			return (
				a.key.naturalnocasecmp_to(b.key) < 0
				if a.key != b.key
				else int(a.rank) < int(b.rank)
			)
	)
	_refresh()


func _refresh() -> void:
	if list == null:
		return
	list.clear()
	var q := search.text.strip_edges().to_lower() if search else ""
	for i in entries.size():
		if q.is_empty() or entries[i].key.to_lower().contains(q):
			list.add_item(entries[i].key + "  /  " + entries[i].source)
			list.set_item_metadata(list.item_count - 1, i)
	if selected >= 0 and selected < entries.size():
		for j in list.item_count:
			if int(list.get_item_metadata(j)) == selected:
				list.select(j)
				list.ensure_current_is_visible()
				break


func _select_visible(visual: int) -> void:
	if visual >= 0 and visual < list.item_count:
		select_entry(int(list.get_item_metadata(visual)))


func select_entry(i: int) -> bool:
	if i < 0 or i >= entries.size():
		return false
	selected = i
	showing_stock = false
	return _load_model()


func _load_model(preserve_view: bool = false) -> bool:
	var e: Dictionary = entries[selected]
	var path: String = e.path
	var old_zoom_ratio := distance / radius if radius > 0.0 else 1.5
	for old in mount.get_children():
		mount.remove_child(old)
		old.free()
	if showing_stock:
		var stock := _stock_path(e.key)
		if FileAccess.file_exists(stock):
			path = stock
		else:
			showing_stock = false
	name_text.text = e.key
	detail.text = "Could not load model from " + e.source
	triangles.text = "—"
	resolution.text = "—"
	maps.text = "—"
	stock_button.disabled = true
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(path, state) != OK:
		return false
	var instance := doc.generate_scene(state)
	if instance == null:
		return false
	var box := _measure(instance)
	if not box.valid:
		instance.free()
		return false
	instance.position = -box.aabb.get_center()
	mount.add_child(instance)
	radius = maxf(box.aabb.size.length() * .5, .025)
	if preserve_view:
		distance = maxf(radius * old_zoom_ratio, radius * 1.18)
		camera.position = Vector3(0, 0, distance)
	else:
		_reset_camera()
	name_text.text = e.key
	detail.text = e.source + ("  ·  STOCK MODEL" if showing_stock else "  ·  LOCAL MODEL")
	triangles.text = "%s triangles  ·  %d surfaces" % [String.num_uint64(box.tris), box.surfaces]
	resolution.text = (
		"%d × %d" % [box.size.x, box.size.y] if box.size.x > 0 else "Texture lookup in material"
	)
	maps.text = ", ".join(box.maps) if not box.maps.is_empty() else "Stock game material"
	stock_button.disabled = not FileAccess.file_exists(_stock_path(e.key))
	stock_button.text = "SHOW LOCAL" if showing_stock else "SHOW STOCK MATCH"
	_refresh()
	return true


func _measure(root: Node) -> Dictionary:
	var out := {
		"valid": false, "aabb": AABB(), "tris": 0, "surfaces": 0, "size": Vector2i.ZERO, "maps": []
	}
	var seen := {}
	var stack: Array[Dictionary] = [{"node": root, "transform": Transform3D.IDENTITY}]
	while not stack.is_empty():
		var item: Dictionary = stack.pop_back()
		var n: Node = item.node
		var xform: Transform3D = item.transform
		if n is Node3D:
			xform = xform * (n as Node3D).transform
		if n is MeshInstance3D and n.mesh:
			var m: Mesh = n.mesh
			var a: AABB = xform * m.get_aabb()
			out.aabb = a if not out.valid else out.aabb.merge(a)
			out.valid = true
			for s in m.get_surface_count():
				out.surfaces += 1
				var mat = m.surface_get_material(s)
				if mat is BaseMaterial3D:
					for prop in [
						"albedo_texture",
						"normal_texture",
						"ao_texture",
						"roughness_texture",
						"metallic_texture",
						"emission_texture"
					]:
						var tex = mat.get(prop)
						if tex is Texture2D:
							var sz := Vector2i(tex.get_width(), tex.get_height())
							out.size = sz if sz.x > out.size.x or sz.y > out.size.y else out.size
							seen[prop.trim_suffix("_texture").to_upper()] = true
				var arr := m.surface_get_arrays(s)
				if arr.size() > Mesh.ARRAY_INDEX and arr[Mesh.ARRAY_INDEX] is PackedInt32Array:
					out.tris += arr[Mesh.ARRAY_INDEX].size() / 3
		for child in n.get_children():
			stack.append({"node": child, "transform": xform})
	out.maps.assign(seen.keys())
	out.maps.sort()
	return out


func _stock_path(key: String) -> String:
	return ProjectSettings.globalize_path("res://../cache/terrain/models").path_join(key + ".glb")


func _toggle_stock() -> void:
	if selected < 0:
		return
	if not FileAccess.file_exists(_stock_path(entries[selected].key)):
		return
	showing_stock = not showing_stock
	_load_model(true)


func _step(by: int) -> void:
	if entries.is_empty():
		return
	var shown: Array[int] = []
	var q := search.text.strip_edges().to_lower()
	for i in entries.size():
		if q.is_empty() or entries[i].key.to_lower().contains(q):
			shown.append(i)
	if shown.is_empty():
		return
	select_entry(shown[posmod(shown.find(selected) + by, shown.size())])


func _reset() -> void:
	azimuth = 1.12
	elevation = .22
	pivot.rotation = Vector3(elevation, azimuth, 0)
	_reset_camera()


func _reset_camera() -> void:
	distance = maxf(radius / tan(deg_to_rad(camera.fov * .42)) * 1.13, radius * 1.55)
	camera.position = Vector3(0, 0, distance)


func _orbit(d: Vector2) -> void:
	azimuth = wrapf(azimuth - d.x * .008, -TAU, TAU)
	elevation = clampf(elevation - d.y * .008, -1.3, 1.3)
	pivot.rotation = Vector3(elevation, azimuth, 0)


func _zoom(f: float) -> void:
	distance = clampf(distance * f, maxf(.04, radius * 1.18), radius * 18.0)
	camera.position = Vector3(0, 0, distance)


func _input_preview(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_LEFT:
			drag_active = e.pressed
		elif e.button_index == MOUSE_BUTTON_WHEEL_UP and e.pressed:
			_zoom(.88)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN and e.pressed:
			_zoom(1.14)
	elif e is InputEventMouseMotion and drag_active:
		_orbit(e.relative)


func _unhandled_key_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		if e.keycode == KEY_ESCAPE:
			_close()
		elif e.keycode == KEY_LEFT:
			_step(-1)
		elif e.keycode == KEY_RIGHT:
			_step(1)
		elif e.keycode == KEY_HOME:
			_reset()


func _close() -> void:
	get_tree().change_scene_to_file("res://geoscape/terrain_gallery.tscn")
