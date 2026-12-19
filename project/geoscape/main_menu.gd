extends "res://basescape/basescape.gd"
## The game's first screen, as the game draws it (basescape/ui_kit.gd): its window over the picture, the title and the
## buttons, from the player's own game files. A new game or a saved one goes to the Geoscape; Battle Only is the test
## battle as before. Started with arguments of its own (`-- --seed=4 --hour=12 ...`), the game goes straight into
## that battle, so the way the battle has always been started and tested keeps working.

const MenuGeoState := preload("res://geoscape/geo_state.gd")
const MenuMusic := preload("res://geoscape/geo_music.gd")
const GEOSCAPE_SCENE := "res://geoscape/geoscape.tscn"
const BATTLE := "res://scenes/battle.tscn"

func _ready() -> void:
	if not OS.get_cmdline_user_args().is_empty():
		_battle_only.call_deferred()
		return
	super()

func _start() -> void:
	push(MenuPage.new(self))
	var world := TftdGeoWorld.new() # for its music: the game's main-menu tune (geo_music.gd)
	if world.load(Kit.root()):
		var music = MenuMusic.new()
		music.world = world
		add_child(music)
		music.play_set(MenuMusic.MENU)

class MenuPage extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE
		backpal = 4

	func paint(px: PackedByteArray) -> void:
		Kit.window(px, 32, 20, 256, 160, 1, "BACK01.SCR")
		Kit.text(px, 32, 45, 256, 17, "X-COM", 1, true, 1)
		Kit.text(px, 32, 62, 256, 17, "Terror from the Deep", 1, true, 1)
		btn(px, 64, 90, 92, 20, "NEW GAME", host._new_game)
		btn(px, 164, 90, 92, 20, "BATTLE ONLY", host._battle_only)
		btn(px, 64, 118, 192, 20, "LOAD SAVED GAME", host._load_game)
		btn(px, 64, 146, 192, 20, "QUIT", func(): host.get_tree().quit())

func _new_game() -> void:
	Engine.set_meta("tftd_geo_state", MenuGeoState.new_game())
	_clear_mission()
	get_tree().change_scene_to_file(GEOSCAPE_SCENE)

func _load_game() -> void:
	var s = MenuGeoState.load_slot("slot1")
	if s == null:
		stack.back().message = "No saved game yet."
		redraw()
		return
	Engine.set_meta("tftd_geo_state", s)
	_clear_mission()
	get_tree().change_scene_to_file(GEOSCAPE_SCENE)

func _battle_only() -> void:
	_clear_mission()
	get_tree().change_scene_to_file(BATTLE)

func _clear_mission() -> void:
	for key in ["tftd_mission", "tftd_mission_result", "tftd_base_id"]:
		if Engine.has_meta(key):
			Engine.remove_meta(key)

func to_geoscape() -> void:
	pass # Escape on the first screen does nothing
