extends Node3D
const BANKS := {
  "SEABED": [
    "BLANKS",
    "SAND",
    "ROCKS",
    "WEEDS",
    "DEBRIS",
    "UFOBITS"
  ],
  "PIPES": [
    "BLANKS",
    "SAND",
    "PIPES",
    "UFOBITS"
  ],
  "PLANE": [
    "BLANKS",
    "SAND",
    "PLANE",
    "UFOBITS"
  ],
  "ATLAN": [
    "BLANKS",
    "SAND",
    "ATLANTIS",
    "UFOBITS"
  ],
  "MU": [
    "BLANKS",
    "SAND",
    "MU",
    "UFOBITS"
  ],
  "GAL": [
    "BLANKS",
    "SAND",
    "ROCKS",
    "ASUNK",
    "UFOBITS"
  ],
  "MSUNK": [
    "BLANKS",
    "SAND",
    "MSUNK1",
    "MSUNK2",
    "UFOBITS"
  ],
  "VOLC": [
    "BLANKS",
    "SAND",
    "VOLC",
    "UFOBITS"
  ],
  "CORAL": [
    "BLANKS",
    "SAND",
    "WEEDS",
    "CORAL",
    "ROCKS"
  ],
  "ALART": [
    "BLANKS",
    "SAND",
    "ROCKS",
    "WEEDS",
    "PYRAMID",
    "UFOBITS"
  ],
  "PORT": [
    "BLANKS",
    "SEA",
    "PORT01",
    "PORT02"
  ],
  "ISLAND": [
    "BLANKS",
    "SEA",
    "ISLAND1",
    "ISLAND2",
    "ISLAND3"
  ],
  "CARGO": [
    "BLANKS",
    "SEA",
    "CARGO1",
    "CARGO2",
    "XBITS",
    "CARGO3"
  ],
  "XBASES": [
    "BLANKS",
    "XBASES01",
    "XBASES02",
    "XBASES03",
    "XBASES04",
    "XBASES05",
    "XBITS"
  ],
  "ENTRY": [
    "BLANKS",
    "SAND",
    "UEXT2",
    "UEXT3",
    "ORGANIC1",
    "ENTRY"
  ],
  "GRUNGE": [
    "BLANKS",
    "GRUNGE1",
    "GRUNGE2",
    "GRUNGE3",
    "GRUNGE4",
    "GRUNGE5",
    "UFOBITS"
  ],
  "LINERT": [
    "BLANKS",
    "DECKC",
    "LINERA",
    "LINERB",
    "LINERC",
    "LINERD"
  ],
  "LINERB": [
    "BLANKS",
    "SEA",
    "LINERA",
    "LINERB",
    "LINERC",
    "LINERD",
    "DECKC"
  ],
  "A_BASE": [
    "BLANKS",
    "ORGANIC1",
    "ORGANIC2",
    "ORGANIC3",
    "PSYNOM"
  ],
  "ALSHIP": [
    "BLANKS",
    "GRUNGE1",
    "GRUNGE2",
    "GRUNGE3",
    "GRUNGE4",
    "UFOBITS"
  ],
  "LEVEL": [
    "BLANKS",
    "ORGANIC1",
    "ORGANIC2",
    "ORGANIC3",
    "PSYNOM"
  ],
  "CRYPT": [
    "BLANKS",
    "CRYPT1",
    "CRYPT2",
    "CRYPT3",
    "CRYPT4",
    "UFOBITS"
  ]
}
const DEFAULTS := {"SEABED": "SEABED11", "PIPES": "PIPES11", "PLANE": "PLANE", "ATLAN": "ATLAN10", "MU": "MU09", "GAL": "GAL03", "MSUNK": "MSUNK03", "VOLC": "VOLC10", "CORAL": "CORAL10", "ALART": "ALART10", "PORT": "PORT20", "ISLAND": "ISLAND03", "CARGO": "CARGO00", "XBASES": "XBASES13", "ENTRY": "ENTRY03", "GRUNGE": "GRUNGE12", "LINERT": "LINERT01", "LINERB": "LINERB02", "A_BASE": "A_BASE15", "ALSHIP": "ALSHIP16", "LEVEL": "LEVEL05", "CRYPT": "CRYPT05"}
const Kit := preload("res://basescape/ui_kit.gd")
var family := OptionButton.new()
var block := OptionButton.new()
var deck := Label.new()
var map: TftdMapNode
var cam: Camera3D
var level := 0
var bar := HBoxContainer.new()
var cargo_view := OptionButton.new()
var help := Label.new()

func _ready() -> void:
	var ui := CanvasLayer.new()
	add_child(ui)
	ui.add_child(bar)
	bar.position = Vector2(14,12)
	bar.add_theme_constant_override("separation",10)
	for key in BANKS: family.add_item(key)
	bar.add_child(family)
	bar.add_child(block)
	cargo_view.add_item("Blender")
	cargo_view.add_item("Original")
	cargo_view.item_selected.connect(_compare_cargo)
	bar.add_child(cargo_view)
	family.item_selected.connect(select_family)
	block.item_selected.connect(select_block)
	button("−", step.bind(-1))
	bar.add_child(deck)
	button("+", step.bind(1))
	button("Reset view",reset_view)
	button("Menu",leave)
	if _has_local_models():
		button("3D Model Workshop", func(): get_tree().change_scene_to_file("res://geoscape/model_workshop_viewer.tscn"))
	help.text = "  Drag to pan   •   Wheel to zoom"
	bar.add_child(help)
	select_family(1)

static func _has_local_models() -> bool:
	for bank in preload("res://geoscape/model_workshop_viewer.gd").BANKS:
		var absolute := ProjectSettings.globalize_path(bank.path)
		var dir := DirAccess.open(absolute)
		if dir == null:
			continue
		dir.list_dir_begin()
		var file := dir.get_next()
		while not file.is_empty():
			if not dir.current_is_dir() and file.to_lower().ends_with(".glb"):
				dir.list_dir_end()
				return true
			file = dir.get_next()
		dir.list_dir_end()
	return false

func button(title: String, action: Callable) -> void:
	var b := Button.new()
	b.text = title
	b.pressed.connect(action)
	bar.add_child(b)

func select_family(idx: int) -> void:
	family.select(idx)
	var key := family.get_item_text(idx)
	help.text = "  Drag to pan   •   Wheel to zoom" + ("   •   Click water to splash" if key=="XBASES" else "")
	cargo_view.visible = BANKS.has(key)
	block.clear()
	var selected := 0
	for file in DirAccess.get_files_at(Kit.root().path_join("MAPS")):
		var stem := file.get_basename().to_upper()
		if file.get_extension().to_upper() != "MAP" or not stem.begins_with(key): continue
		if stem != key and not stem.trim_prefix(key).is_valid_int(): continue
		if stem == DEFAULTS[key]: selected = block.item_count
		block.add_item(stem)
	if key == "XBASES" and block.item_count >= 20:
		block.add_item("XBASESPEN")
	if block.item_count: select_block(selected)
	else: deck.text = "Map data unavailable"

func select_block(idx: int) -> void:
	block.select(idx)
	var key := family.get_item_text(family.selected)
	if map: map.get_parent().free()
	var world := preload("res://scenes/main.tscn").instantiate()
	world.set_script(null)
	map = world.get_node("TftdMapNode")
	cam = world.get_node("Camera3D")
	map.set_script(null)
	cam.set_script(null)
	add_child(world)
	map.set_textures_enhanced(true)
	if BANKS.has(key) and cargo_view.selected==1:
		map.set_meta("cargo_original",true)
	var surface := key in preload("res://scripts/map_lighting.gd").SURFACE_SETS
	map.load_map_block(Kit.root(),PackedStringArray(BANKS[key]),block.get_item_text(idx),0 if surface else 1)
	map.set_battle_time(12,0)
	map.reveal_map()
	level = 0 if key in ["GRUNGE","CARGO","LINERB","ALSHIP","A_BASE","CRYPT","LEVEL"] else map.get_level_count()-1
	if key == "XBASES":
		var module := 16 if block.get_item_text(idx) == "XBASESPEN" else int(block.get_item_text(idx).right(2))
		level = 2 if module >= 1 and module <= 15 else (1 if module in [16,17,18,19] else 0)
	step(0)
	preload("res://scripts/map_lighting.gd").apply(world,surface,0.0,true,key=="ISLAND")
	if key in ["CARGO","LINERT","LINERB","XBASES","A_BASE","LEVEL"]:
		world.get_node("WorldEnvironment").environment.ssao_enabled = true
	reset_view()

func step(delta: int) -> void:
	if not map: return
	level = clampi(level+delta,0,maxi(0,map.get_level_count()-1))
	map.set_visible_level(level)
	deck.text = "Deck %d / %d" % [level+1,map.get_level_count()]

func reset_view() -> void:
	if not map: return
	var target := Vector3(map.get_map_cols(),1.6,map.get_map_rows())
	if family.get_item_text(family.selected) == "XBASES":
		target.y += level * 2.4
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = maxf(map.get_map_cols(),map.get_map_rows())*2.42
	cam.look_at_from_position(target+Vector3(1,1.17,1).normalized()*maxf(34,cam.size),target)

func leave() -> void:
	get_tree().change_scene_to_file("res://geoscape/main_menu.tscn")

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"): leave()
	if not cam: return
	if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
		cam.position += (cam.basis.y*event.relative.y-cam.basis.x*event.relative.x)*cam.size/get_viewport().get_visible_rect().size.y
	if event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_LEFT and map and family.get_item_text(family.selected) == "XBASES":
			var pool := map.get_node_or_null("Level_0/PoolPhysics")
			if pool:
				var hit = Plane(Vector3.UP,0.104).intersects_ray(cam.project_ray_origin(event.position),cam.project_ray_normal(event.position))
				if hit != null: pool.splash(hit.x/2.0,hit.z/2.0,2.45,0.0)
		if event.button_index == MOUSE_BUTTON_WHEEL_UP: cam.size = maxf(4,cam.size*.87)
		if event.button_index == MOUSE_BUTTON_WHEEL_DOWN: cam.size = minf(180,cam.size/.87)

# Keep the selected deck and camera framing identical when comparing a map.
func _compare_cargo(_index: int) -> void:
	if not map: return
	var transform_before := cam.transform
	var size_before := cam.size
	var deck_before := level
	select_block(block.selected)
	step(deck_before-level)
	cam.transform = transform_before
	cam.size = size_before
