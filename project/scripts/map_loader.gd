extends TftdMapNode

@export_global_dir var tftd_root: String = ""
@export var mcd_names: PackedStringArray = ["BLANKS", "SAND", "WEEDS", "CORAL", "ROCKS"]
@export var map_name: String = "CORAL00"
@export_range(0, 3) var depth: int = 1
@export_group("Battlefield")
@export var battlefield := false ## Many map blocks with the Triton and an alien sub, instead of the one block above
@export var terrain := "CORAL"
@export var battle_seed := 0 ## 0: another one every time
@export_range(-1, 23) var battle_hour := -1 ## local time when the craft lands, for the light (day 6:45 am to 5:15 pm, night 7:15 pm to 4:45 am, twilight between); -1: a time that goes with the seed
@export_range(0, 59) var battle_minute := 0
@export_range(2, 6) var blocks := 4 ## along each side, 10 tiles each
@export_range(1, 26) var squad_size := 8
## The squad's craft: "blender" (its own map tiles, each piece modelled in Blender: tools/blender/terrain/models/TRITON), "original" (from the game files, refined), "triton" (built in code) or a sculpted model such as "petrel" (meshes/craft)
@export var craft := "blender"
## Which of X-COM's craft carried the squad: "TRITON", "HAMMER" (the Hammerhead) or "LEVIATH" (the Leviathan): the name its map and terrain files share
@export var ship := "TRITON"
## A crash site: the hits the sub took in the interception ({tile on its own map, power}: TftdUsoTarget.hits), blown
## again on it once the battlefield is built (the sub itself: alien_sub, its USO type; "" one as the game picks)
@export var uso_hits: Array = []
@export var starter_triton := false
var crash_blasts: Array = []

## The tile sets of each kind of battlefield, in the order its map blocks count them
const TERRAIN_SETS := {
	"LINERT": ["BLANKS","DECKC","LINERA","LINERB","LINERC","LINERD"],
	"CARGO": ["BLANKS","SEA","CARGO1","CARGO2","XBITS","CARGO3"],
	"SEABED": ["BLANKS", "SAND", "ROCKS", "WEEDS", "DEBRIS", "UFOBITS"],
	"PIPES": ["BLANKS", "SAND", "PIPES", "UFOBITS"],
	"PLANE": ["BLANKS", "SAND", "PLANE", "UFOBITS"],
	"ENTRY": ["BLANKS", "SAND", "UEXT2", "UEXT3", "ORGANIC1", "ENTRY"],
	"ATLAN": ["BLANKS", "SAND", "ATLANTIS", "UFOBITS"],
	"MU": ["BLANKS", "SAND", "MU", "UFOBITS"],
	"GAL": ["BLANKS", "SAND", "ROCKS", "ASUNK", "UFOBITS"],
	"MSUNK": ["BLANKS", "SAND", "MSUNK1", "MSUNK2", "UFOBITS"],
	"ALART": ["BLANKS", "SAND", "ROCKS", "WEEDS", "PYRAMID", "UFOBITS"],

	"VOLC": ["BLANKS", "SAND", "VOLC", "UFOBITS"],
	"CORAL": ["BLANKS", "SAND", "WEEDS", "CORAL", "ROCKS"],
	"PORT": ["BLANKS", "SEA", "PORT01", "PORT02"],
	"ISLAND": ["BLANKS", "SEA", "ISLAND1", "ISLAND2", "ISLAND3"],
}

func _ready() -> void:
	tftd_root = preload("res://scripts/game_data.gd").root(tftd_root)
	var currents := preload("res://scripts/seabed_motion.gd").new()
	currents.name = "SeabedMotion"
	add_child(currents)
	var ocean := preload("res://scripts/ocean_life.gd").new()
	ocean.name = "OceanLife"
	add_child(ocean)
	if starter_triton:
		set_meta("starter_triton", true)
		var data_path := OS.get_executable_path().get_base_dir().path_join("tftd-path.txt")
		if FileAccess.file_exists(data_path):
			tftd_root = FileAccess.get_file_as_string(data_path).strip_edges().replace("\\", "/")
	if tftd_root.is_empty():
		push_warning("Set 'Tftd Root' on TftdMapNode in the Inspector to your local TFTD folder.")
		return
	start()

## How worn the alien subs look (shaders/terrain_worn.gdshader), by the presets: A subtle, B medium, C strong
const WEAR_PRESETS := {"0": 0.0, "A": 0.35, "B": 0.65, "C": 1.0}

var quick_level := -1
# OBDATA identifiers. Starting stores from xcom2/startingBase.rul.
const STARTER_STOCK := {0:3, 1:5, 2:6, 3:12, 4:1, 5:2, 6:2, 19:8}
const STOCK_IDS := {"Dart Gun":0,"Dart Clip":1,"Jet Harpoon":2,"Harpoon Clip":3,"Gas Cannon":4,
	"GC-AP Bolts":5,"GC-HE Bolts":6,"GC-P Bolts":7,"Hydro-Jet Cannon":8,"HJC-AP Shells":9,
	"HJC-HE Shells":10,"HJC-P Shells":11,"Torpedo Launcher":12,"Small Torpedo":13,
	"Large Torpedo":14,"Phosphor Torpedo":15,"Gauss Pistol":16,"Gauss Rifle":17,"Heavy Gauss":18,
	"Magna-Blast Grenade":19,"Dye Grenade":20,"Particle Disturbance Grenade":21,
	"Magna-Pack Explosive":22,"Sonic-Blasta Rifle":36,"Thermal Tazer":26,"Chemical Flare":27,"Medi-Kit":24,"Particle Disturbance Sensor":23,
	"Vibro Blade":28,"Thermic Lance":29,"Heavy Thermic Lance":30,"Sonic Cannon":34,"Sonic Pistol":38,
	"Gauss Pistol Clip":47,"Gauss Rifle Clip":48,"Heavy Gauss Clip":49,"Sonic Pulser":44,
	"Cannon Power Clip":35,"Blasta Power Clip":37,"Pistol Power Clip":39,"Disruptor Pulse Launcher":40,
	"Disruptor Ammo":41,"Thermal Shok Launcher":42,"Thermal Shok Bomb":43,"M.C. Reader":46,"M.C. Disruptor":25}
var pending_restore: Dictionary = {}
var restored := false
func _stock() -> void:
	if has_meta("craft_stock"): remove_meta("craft_stock")
	var mission:Dictionary=Engine.get_meta("tftd_mission",{})
	var kit:Dictionary=mission.get("loadout",{})
	if mission.has("loadout") or not kit.is_empty():
		var stock:Dictionary={}
		# The transport limit applies on dispatch. Gear picked up in combat
		# does not disappear when survivors descend to another deck.
		var room := 999999 if mission.has("base_modules") or mission.has("stage_inventory") else 80
		for key in kit:
			if not STOCK_IDS.has(key):continue
			var qty:=clampi(int(kit[key]),0,room)
			stock[STOCK_IDS[key]]=qty
			room-=qty
		set_meta("craft_stock",stock)
	elif starter_triton or (ship=="TRITON" and (terrain in ["LINERT","CARGO","ENTRY"] or not mission.is_empty())):
		set_meta("craft_stock",STARTER_STOCK.duplicate())

var _loading: CanvasLayer

func _progress(index: int, caption: String) -> void:
	if _loading:
		_loading.stage(index,caption)

func start() -> void:
	if DisplayServer.get_name()!="headless" and is_inside_tree():
		_loading=preload("res://scripts/mission_loading.gd").new()
		add_child(_loading)
		_progress(0,"Reading tactical save" if not pending_restore.is_empty() else "Preparing mission")
	_build_mission()
	if _loading:
		_progress(3,"Preparing tactical display")
		# Keep the native turntable alive while the first tactical frame compiles.
		if _loading.player:
			RenderingServer.frame_post_draw.connect(_loading.queue_free, CONNECT_ONE_SHOT)
		else:
			_loading.queue_free()
		_loading=null

func _build_mission() -> void:
	if has_meta("base_modules"): remove_meta("base_modules")
	var deployment: Dictionary = Engine.get_meta("tftd_mission",{})
	if deployment.get("skirmish",false):
		set_meta("skirmish_shade",int(deployment.shade))
		quick_level = deployment.difficulty
		battle_hour = deployment.hour
		battle_minute = 0
		ship = deployment.ship
	elif has_meta("skirmish_shade"):
		remove_meta("skirmish_shade")
	const Stages=preload("res://geoscape/stages.gd")
	for key in ["interior_blocks","interior_size","remaining_rounds","vehicle_hp","vehicle_ammo","stage_inventory"]:
		if has_meta(key):remove_meta(key)
	set_meta("vehicle_hp",deployment.get("vehicle_hp",[]))
	set_meta("vehicle_ammo",deployment.get("vehicle_ammo",[]))
	var stage_name:String=deployment.get("deployment","")
	if has_meta("civilian_models"):remove_meta("civilian_models")
	if stage_name in ["PORT_TERROR","ISLAND_TERROR","CARGO_SHIP_P1","CARGO_SHIP_P2","CRUISE_SHIP_P1","CRUISE_SHIP_P2"]:
		var models=[]
		for i in 16:
			if stage_name.begins_with("CARGO"):models.append("CIVIL_2" if i%2 else "CIVIL_1")
			else:models.append("CIVIL_2F" if i%2 else "CIVIL_1T")
		set_meta("civilian_models",models)
	if Stages.BANK.has(stage_name):
		battlefield=false
		terrain=Stages.BANK[stage_name]
		depth=deployment.depth
		squad_size=deployment.squad
		quick_level=deployment.difficulty
		battle_hour=deployment.get("hour",12)
		var layout=Stages.layout(terrain,deployment.seed)
		if not pending_restore.is_empty():
			layout=pending_restore.get("interior_layout",Stages.legacy_layout(terrain,deployment.seed))
		map_name=layout[0][0]
		mcd_names=PackedStringArray(preload("res://geoscape/terrain_gallery.gd").BANKS[terrain])
		set_meta("interior_blocks",layout)
		var dims=Vector3i(60,60,2)
		if terrain in ["CARGO","LINERB"]:dims=Vector3i(30,70,4)
		elif terrain=="A_BASE":dims=Vector3i(60,60,4)
		elif terrain=="GRUNGE":dims=Vector3i(40,40,4)
		set_meta("interior_size",dims)
		if deployment.has("stage_inventory"):set_meta("stage_inventory",deployment.stage_inventory)
		set_meta("remaining_rounds",deployment.get("remaining_rounds",[]))
		_stock()
	if deployment.get("base_modules",[]).size()==36:
		battlefield=false
		terrain="XBASES"
		map_name="XBASESDEF"
		depth=0
		mcd_names=PackedStringArray(preload("res://geoscape/terrain_gallery.gd").BANKS.XBASES)
		set_meta("base_modules",deployment.base_modules)
		_stock()
	if not pending_restore.is_empty():
		_restore_map()
		return
	if starter_triton and not battlefield and map_name in ["LINERT01","CARGO00"]:
		terrain="LINERT" if map_name=="LINERT01" else "CARGO"
		battlefield=true
		squad_size=4
		mcd_names=PackedStringArray(TERRAIN_SETS[terrain])
	if Engine.has_meta("tftd_battle_level"):
		quick_level = int(Engine.get_meta("tftd_battle_level"))
		Engine.remove_meta("tftd_battle_level")
	$SeabedMotion.lit.clear()
	$OceanLife.reset()
	if has_meta("alien_difficulty"): remove_meta("alien_difficulty")
	if quick_level >= 0: set_meta("alien_difficulty",quick_level)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--difficulty="): set_meta("alien_difficulty",clampi(int(arg.get_slice("=",1)),0,4))
	for arg in OS.get_cmdline_user_args(): # godot --path project -- --wear=A (A, B, C, 0 or a number 0..1)
		if arg.begins_with("--wear="):
			var w := arg.trim_prefix("--wear=").to_upper()
			wear = WEAR_PRESETS[w] if WEAR_PRESETS.has(w) else clampf(float(w), 0.0, 1.0)
	for tag in ["alien_roster","campaign_crew","campaign_vehicles"]:
		if has_meta(tag): remove_meta(tag)
	if Engine.has_meta("tftd_mission"):
		var plan:Dictionary=Engine.get_meta("tftd_mission")
		set_meta("campaign_crew",plan.get("crew",[]))
		set_meta("campaign_vehicles",plan.get("vehicles",[]))
		if not plan.get("alien_roster",[]).is_empty():
			set_meta("alien_roster",plan.alien_roster)
			alien_race=plan.alien_roster[0].model
		if plan.get("deployment","")=="BASE_DEFENSE":
			battlefield=false
			map_name="XBASESDEF"
			terrain="XBASES"
			depth=0
			squad_size=plan.squad
			quick_level=plan.difficulty
			battle_hour=12
			set_meta("defenders",squad_size)
			set_meta("alien_difficulty",quick_level)
			mcd_names=PackedStringArray(preload("res://geoscape/terrain_gallery.gd").BANKS.XBASES)
	if not battlefield:
		if map_name.left(-2) in preload("res://scripts/map_lighting.gd").SURFACE_SETS: depth = 0
		_progress(1,"Building terrain")
		load_map_block(tftd_root, mcd_names, map_name, depth)
		_progress(2,"Deploying units")
		if deployment.get("skirmish",false): set_battle_time(battle_hour,0)
		spawn_demo_units(map_name)
		return
	for arg in OS.get_cmdline_user_args(): # godot --path project -- --seed=4 --craft=triton
		if arg.begins_with("--craft=") and not Engine.has_meta("tftd_mission"):
			craft = arg.trim_prefix("--craft=")
		if arg.begins_with("--ship="): # triton, hammerhead or leviathan
			ship = arg.trim_prefix("--ship=").to_upper().left(7).replace("HAMMERH", "HAMMER")
		if arg.begins_with("--terrain="): # coral (the sea bed) or port (a port under attack)
			var t := arg.trim_prefix("--terrain=").to_upper()
			if TERRAIN_SETS.has(t):
				terrain = t
				mcd_names = PackedStringArray(TERRAIN_SETS[t])
				if t == "PORT" or t == "ISLAND":
					depth = 0 # a terror site is on land: the game's palette of the surface, no water
		if arg.begins_with("--seed="):
			battle_seed = maxi(1, int(arg.trim_prefix("--seed=")))
	if battle_seed == 0:
		battle_seed = randi_range(1, 999999)
	for arg in OS.get_cmdline_user_args(): # godot --path project -- --hour=21 (or 18:30)
		if arg.begins_with("--hour="):
			var hm := arg.trim_prefix("--hour=").split(":")
			battle_hour = clampi(int(hm[0]), 0, 23)
			battle_minute = clampi(int(hm[1]), 0, 59) if hm.size() > 1 else 0
	var crash_seed := battle_seed if starter_triton else 0
	crash_blasts.clear()
	if Engine.has_meta("tftd_mission"): # sent from the Geoscape (geoscape/geo_state.gd mission_for)
		var m: Dictionary = Engine.get_meta("tftd_mission")
		set_meta("alien_difficulty",clampi(int(m.get("difficulty",0)),0,4))
		var t: String = str(m.get("terrain", terrain)).to_upper()
		if TERRAIN_SETS.has(t):
			terrain = t
			mcd_names = PackedStringArray(TERRAIN_SETS[t])
		ship = str(m.get("ship", ship))
		battle_seed = maxi(1, int(m.get("seed", battle_seed)))
		battle_hour = clampi(int(m.get("hour", battle_hour)), 0, 23)
		battle_minute = 0
		depth = int(m.get("depth", depth))
		var capacity := preload("res://basescape/base_ops.gd").crew_space({"type":ship,"vehicles":m.get("vehicles",[])})
		squad_size = clampi(int(m.get("squad", squad_size)), 0, capacity)
		alien_sub = str(m.get("uso_type", "")) # a crash site: the sub that went down, and what hit it
		if m.get("deployment","") in ["ARTIFACT_SITE_P1","ALIEN_BASE_ASSAULT"]:alien_sub="NONE"
		crash_seed = int(m.get("crash_seed", 0))
		uso_hits = m.get("uso_hits", []) as Array
	if terrain in preload("res://scripts/map_lighting.gd").SURFACE_SETS: depth = 0
	if not alien_sub.is_empty() and not TftdMapNode.uso_map(alien_sub).is_empty() and terrain != "PORT" and terrain != "ISLAND":
		var foot := TftdMapNode.craft_footprint(tftd_root, alien_sub) # room for the large ones and the craft beside them
		blocks = clampi(maxi(blocks, ceili(maxf(foot.x, foot.y) / 20.0) + 2), 2, 6)
	if crash_seed != 0 and not alien_sub.is_empty():
		blocks = 6 if TftdMapNode.uso_map(alien_sub) >= "UFO03" else 5
	if battle_hour < 0:
		var t := (battle_seed * 421 + 780) % 1440 # minutes after midnight
		battle_hour = t / 60
		battle_minute = t % 60
	if terrain=="ENTRY":
		blocks=6
		alien_sub="NONE"
		crash_seed=0
		if not Engine.has_meta("tftd_mission"):
			depth=2
			var difficulty:=int(get_meta("alien_difficulty",2))
			set_meta("alien_difficulty",difficulty)
			var roster=preload("res://geoscape/alien_progression.gd").roster({"kind":"colony","depth":depth,"id":battle_seed},difficulty,6)
			set_meta("alien_roster",roster)
			alien_race=roster[0].model
	map_name = "%s battlefield %d" % [terrain, battle_seed]
	craft_model = craft
	squad_craft = ship
	_progress(1,"Building terrain")
	load_battlefield(tftd_root, mcd_names, terrain, battle_seed, blocks, blocks, depth)
	set_battle_time(battle_hour, battle_minute)
	# Seat the crew on intact route nodes. The same blast that opens a bulkhead
	# can now hit the alien behind it. Never replace the dead with fresh units.
	_stock()
	_progress(2,"Deploying units")
	spawn_battlefield_units(squad_size)
	if not uso_hits.is_empty():
		apply_uso_hits(uso_hits)
	if crash_seed != 0 and get_uso_origin().x >= 0:
		_crash_power_sources(crash_seed)
	set_visible_level(0) # the squad is under the roof of the Triton

# In the original USO terrain tables only UINT2 record 5 has MCD special=2.
# A glowing console or a spent source is not a reactor. Read the explosive
# strength from the surviving object and roll once per source, before any
# secondary blast can change its neighbours. Keep these separate from gun hits.
func _crash_power_sources(crash_seed: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = crash_seed
	var origin := get_uso_origin()
	for z in get_level_count():
		for y in range(origin.y, get_map_rows()):
			for x in range(origin.x, get_map_cols()):
				var tile := Vector3i(x, y, z)
				if get_tile_part_names(tile)[3] != "UINT2_05": continue
				var power := int(get_part_info(get_tile_parts_xyz(tile).y).get("he_strength", 0))
				if power > 0 and rng.randi_range(0, 3) < 3:
					crash_blasts.append({"tile": tile - origin, "power": power})
	if not crash_blasts.is_empty():
		apply_uso_hits(crash_blasts)

func _restore_map() -> void:
	var data:=pending_restore
	pending_restore={}
	if quick_level>=0: set_meta("alien_difficulty",quick_level)
	if battlefield:
		craft_model=craft
		squad_craft=ship
		_progress(1,"Building terrain")
		load_battlefield(tftd_root,mcd_names,terrain,battle_seed,blocks,blocks,depth)
	else:
		_progress(1,"Building terrain")
		load_map_block(tftd_root,mcd_names,map_name,depth)
	set_battle_time(battle_hour,battle_minute)
	_stock()
	_progress(2,"Restoring units and damage")
	restored=restore_tactical(data)
