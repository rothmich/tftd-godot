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

func _ready() -> void:
	if tftd_root.is_empty():
		push_warning("Set 'Tftd Root' on TftdMapNode in the Inspector to your local TFTD folder.")
		return
	start()

func start() -> void:
	if not battlefield:
		load_map_block(tftd_root, mcd_names, map_name, depth)
		spawn_demo_units(map_name)
		return
	for arg in OS.get_cmdline_user_args(): # godot --path project -- --seed=4 --craft=triton
		if arg.begins_with("--craft="):
			craft = arg.trim_prefix("--craft=")
		if arg.begins_with("--seed="):
			battle_seed = maxi(1, int(arg.trim_prefix("--seed=")))
	if battle_seed == 0:
		battle_seed = randi_range(1, 999999)
	for arg in OS.get_cmdline_user_args(): # godot --path project -- --hour=21 (or 18:30)
		if arg.begins_with("--hour="):
			var hm := arg.trim_prefix("--hour=").split(":")
			battle_hour = clampi(int(hm[0]), 0, 23)
			battle_minute = clampi(int(hm[1]), 0, 59) if hm.size() > 1 else 0
	if battle_hour < 0:
		var t := (battle_seed * 421 + 780) % 1440 # minutes after midnight
		battle_hour = t / 60
		battle_minute = t % 60
	map_name = "%s battlefield %d" % [terrain, battle_seed]
	craft_model = craft
	load_battlefield(tftd_root, mcd_names, terrain, battle_seed, blocks, blocks, depth)
	set_battle_time(battle_hour, battle_minute)
	spawn_battlefield_units(squad_size)
	set_visible_level(0) # the squad is under the roof of the Triton
