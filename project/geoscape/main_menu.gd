extends Control
## The game's first screen: a new game or a saved one on the Geoscape, or a battle on its own as before. Started with
## arguments of its own (`-- --seed=4 --hour=12 ...`), the game goes straight into that battle, so the way the battle
## has always been started and tested keeps working.

const GeoState := preload("res://geoscape/geo_state.gd")
const GEOSCAPE := "res://geoscape/geoscape.tscn"
const BATTLE := "res://scenes/battle.tscn"

func _ready() -> void:
	if not OS.get_cmdline_user_args().is_empty():
		_battle_only.call_deferred()
		return
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var back := ColorRect.new()
	back.color = Color(0.0, 0.04, 0.09)
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(back)
	var box := VBoxContainer.new()
	box.set_anchors_preset(Control.PRESET_CENTER)
	box.custom_minimum_size = Vector2(320, 0)
	box.position = Vector2(-160, -120)
	add_child(box)
	var title := Label.new()
	title.text = "X-COM: Terror from the Deep"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(title)
	for entry in [["New Game", _new_game], ["Load Saved Game", _load_game], ["Battle Only", _battle_only],
			["Quit", func(): get_tree().quit()]]:
		var b := Button.new()
		b.text = entry[0]
		b.pressed.connect(entry[1])
		box.add_child(b)
	var note := Label.new()
	note.name = "Note"
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(note)

func _new_game() -> void:
	Engine.set_meta("tftd_geo_state", GeoState.new_game())
	_clear_mission()
	get_tree().change_scene_to_file(GEOSCAPE)

func _load_game() -> void:
	var s = GeoState.load_slot("slot1")
	if s == null:
		(find_child("Note") as Label).text = "No saved game yet."
		return
	Engine.set_meta("tftd_geo_state", s)
	_clear_mission()
	get_tree().change_scene_to_file(GEOSCAPE)

func _battle_only() -> void:
	_clear_mission()
	get_tree().change_scene_to_file(BATTLE)

func _clear_mission() -> void:
	for key in ["tftd_mission", "tftd_mission_result"]:
		if Engine.has_meta(key):
			Engine.remove_meta(key)
