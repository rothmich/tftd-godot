extends Control
## The game's first screen, in its own art: the window over the aquanaut of BACK01.SCR tinted as the game tints its
## menus (BACKPALS set 4), the title in the big font, the buttons below. A new game or a saved one on the Geoscape, or
## a battle on its own as before. Started with arguments of its own (`-- --seed=4 --hour=12 ...`), the game goes
## straight into that battle, so the way the battle has always been started and tested keeps working.

const GeoState := preload("res://geoscape/geo_state.gd")
const GeoArt := preload("res://geoscape/geo_art.gd")
const ArtScreen := preload("res://geoscape/art_screen.gd")
const GeoMusic := preload("res://geoscape/geo_music.gd")
const GEOSCAPE := "res://geoscape/geoscape.tscn"
const BATTLE := "res://scenes/battle.tscn"

var _screen: Control
var _note := ""

func _ready() -> void:
	if not OS.get_cmdline_user_args().is_empty():
		_battle_only.call_deferred()
		return
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var back := ColorRect.new()
	back.color = Color.BLACK
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(back)
	var art := GeoArt.new(4)
	var picture: PackedByteArray = art.screen("BACK01.SCR")
	_screen = ArtScreen.new(art)
	_screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	_screen.paint = func(px: PackedByteArray) -> void:
		GeoArt.window(px, picture, 32, 20, 256, 160) # the game's main menu window: 256 x 160 at (32, 20)
		var title := "Terror from the Deep"
		art.text(px, "X-COM", 160 - art.text_width("X-COM", true) / 2, 40, 0, true)
		art.text(px, title, 160 - art.text_width(title) / 2, 60)
		if _note != "":
			art.text(px, _note, 160 - art.text_width(_note) / 2, 170)
	_screen.add_button("new", Rect2i(64, 90, 92, 20), "New Game")
	_screen.add_button("battle", Rect2i(164, 90, 92, 20), "Battle Only")
	_screen.add_button("load", Rect2i(64, 118, 92, 20), "Load Saved Game")
	_screen.add_button("quit", Rect2i(164, 118, 92, 20), "Quit")
	_screen.pressed.connect(_on_pressed)
	add_child(_screen)
	_screen.redraw()
	var world := TftdGeoWorld.new() # for its music: the game's main-menu tune
	if world.load(GeoArt.ROOT):
		var music = GeoMusic.new()
		music.world = world
		add_child(music)
		music.play_set(GeoMusic.MENU)

func _on_pressed(id: String) -> void:
	match id:
		"new": _new_game()
		"battle": _battle_only()
		"load": _load_game()
		"quit": get_tree().quit()

func _new_game() -> void:
	Engine.set_meta("tftd_geo_state", GeoState.new_game())
	_clear_mission()
	get_tree().change_scene_to_file(GEOSCAPE)

func _load_game() -> void:
	var s = GeoState.load_slot("slot1")
	if s == null:
		_note = "No saved game yet."
		_screen.redraw()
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
