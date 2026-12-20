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
@export_range(1, 12) var squad_size := 8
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
	"SEABED": ["BLANKS", "SAND", "ROCKS", "WEEDS", "DEBRIS", "UFOBITS"],
	"PIPES": ["BLANKS", "SAND", "PIPES", "UFOBITS"],
	"PLANE": ["BLANKS", "SAND", "PLANE", "UFOBITS"],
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
func start() -> void:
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
	if not battlefield:
		load_map_block(tftd_root, mcd_names, map_name, depth)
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
		squad_size = clampi(int(m.get("squad", squad_size)), 1, 12)
		alien_sub = str(m.get("uso_type", "")) # a crash site: the sub that went down, and what hit it
		crash_seed = int(m.get("crash_seed", 0))
		uso_hits = m.get("uso_hits", []) as Array
	if not alien_sub.is_empty() and not TftdMapNode.uso_map(alien_sub).is_empty() and terrain != "PORT" and terrain != "ISLAND":
		var foot := TftdMapNode.craft_footprint(tftd_root, alien_sub) # room for the large ones and the craft beside them
		blocks = clampi(maxi(blocks, ceili(maxf(foot.x, foot.y) / 20.0) + 2), 2, 6)
	if crash_seed != 0 and not alien_sub.is_empty():
		blocks = 6 if TftdMapNode.uso_map(alien_sub) >= "UFO03" else 5
	if battle_hour < 0:
		var t := (battle_seed * 421 + 780) % 1440 # minutes after midnight
		battle_hour = t / 60
		battle_minute = t % 60
	map_name = "%s battlefield %d" % [terrain, battle_seed]
	craft_model = craft
	squad_craft = ship
	load_battlefield(tftd_root, mcd_names, terrain, battle_seed, blocks, blocks, depth)
	set_battle_time(battle_hour, battle_minute)
	# Seat the crew on intact route nodes. The same blast that opens a bulkhead
	# can now hit the alien behind it. Never replace the dead with fresh units.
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
