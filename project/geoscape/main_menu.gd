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
	preload("res://scripts/tactical_records.gd").watch_shutdown(get_tree())
	if Engine.has_meta("tftd_returning_to_menu"):
		Engine.remove_meta("tftd_returning_to_menu")
	elif not OS.get_cmdline_user_args().is_empty():
		_battle_only.call_deferred()
		return
	super()

func _start() -> void:
	push(MenuPage.new(self))
	MenuMusic.shared(get_tree()).play_set(MenuMusic.MENU) # the game's main-menu tune (geo_music.gd)

class MenuPage extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE
		backpal = 4

	func paint(px) -> void:
		Kit.window(px, 32, 10, 256, 180, 1, "BACK01.SCR")
		Kit.text(px, 32, 25, 256, 17, "X-COM", 1, true, 1)
		Kit.text(px, 32, 42, 256, 17, "Terror from the Deep", 1, true, 1)
		btn(px, 64, 64, 192, 20, "SKIRMISH", host._skirmish)
		btn(px, 64, 90, 92, 20, "NEW GAME", host._new_game)
		btn(px, 164, 90, 92, 20, "BATTLE ONLY", host._choose_battle)
		btn(px, 64, 118, 92, 20, "LOAD GAME", host._load_game)
		btn(px, 164, 118, 92, 20, "TERRAIN", host._terrain)
		btn(px, 64, 146, 92, 20, "SETTINGS", host._desk.bind("settings"))
		btn(px, 164, 146, 92, 20, "QUIT", func(): host.get_tree().quit())

func _skirmish() -> void:
	push(preload("res://geoscape/skirmish.gd").new(self))

func start_skirmish(plan: Dictionary) -> void:
	_clear_mission()
	for key in ["tftd_geo_state","tftd_battle_level","tftd_geo_news","tftd_open"]:
		if Engine.has_meta(key): Engine.remove_meta(key)
	Engine.set_meta("tftd_mission",plan)
	get_tree().change_scene_to_file(BATTLE)

func _choose_battle() -> void:
	push(LevelPage.new(self,true))

func _start_battle(level: int) -> void:
	Engine.set_meta("tftd_battle_level",level)
	_battle_only()

class LevelPage extends "res://basescape/page.gd":
	var battle := false
	var iron := false
	func _init(h, quick := false) -> void:
		battle = quick
		super(h)
		pal=Kit.PAL_GEOSCAPE
		backpal=4

	func paint(px) -> void:
		Kit.window(px,32,10,256,180,1,"BACK01.SCR")
		Kit.text(px,40,21,240,17,"BATTLE DIFFICULTY" if battle else "CAMPAIGN DIFFICULTY",1,true,1)
		for i in MenuGeoState.LEVELS.size():
			btn(px,66,44+i*21,188,18,MenuGeoState.LEVELS[i],host._start_battle.bind(i) if battle else host._begin_game.bind(i,iron))
		if not battle:
			btn(px,66,149,188,15,"Ironman: ONE SAVE" if iron else "Ironman: Off",_iron)
		btn(px,66,166,188,16,"Cancel",back)

	func _iron():
		iron=not iron
		host.redraw()

func _desk(which: String) -> void:
	preload("res://geoscape/campaign_desk.gd").new().open(self,which)

func _terrain() -> void:
	get_tree().change_scene_to_file("res://geoscape/terrain_gallery.tscn")

func _new_game() -> void:
	push(LevelPage.new(self))

func _begin_game(level: int, iron:=false) -> void:
	var campaign=MenuGeoState.new_campaign(level)
	if iron:
		var id:=randi_range(10000,2147483646)
		while FileAccess.file_exists(MenuGeoState.iron_path(id)):id=randi_range(10000,2147483646)
		campaign.strategy.ironman=id
	Engine.set_meta("tftd_geo_state",campaign)
	_clear_mission()
	get_tree().change_scene_to_file(GEOSCAPE_SCENE)

func _load_game() -> void:
	_desk("records")

func _battle_only() -> void:
	_clear_mission()
	get_tree().change_scene_to_file(BATTLE)

func _clear_mission() -> void:
	for key in ["tftd_mission", "tftd_mission_result", "tftd_base_id"]:
		if Engine.has_meta(key):
			Engine.remove_meta(key)

func to_geoscape() -> void:
	pass # Escape on the first screen does nothing
