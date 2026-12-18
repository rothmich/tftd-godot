extends TftdMapNode

@export_global_dir var tftd_root: String = ""
@export var mcd_names: PackedStringArray = ["BLANKS", "SAND", "WEEDS", "CORAL", "ROCKS"]
@export var map_name: String = "CORAL00"
@export_range(0, 3) var depth: int = 1
@export_group("Battlefield")
@export var battlefield := false ## Many map blocks with the Triton and an alien sub, instead of the one block above
@export var terrain := "CORAL"
@export var battle_seed := 0 ## 0: another one every time
@export_range(2, 6) var blocks := 4 ## along each side, 10 tiles each
@export_range(1, 12) var squad_size := 8
## The squad's craft: "original" (from the game files, refined), "triton" (built in code) or a sculpted model such as "petrel" (meshes/craft)
@export var craft := "original"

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
	if battle_seed == 0:
		battle_seed = randi_range(1, 999999)
	map_name = "%s battlefield %d" % [terrain, battle_seed]
	craft_model = craft
	load_battlefield(tftd_root, mcd_names, terrain, battle_seed, blocks, blocks, depth)
	spawn_battlefield_units(squad_size)
	set_visible_level(0) # the squad is under the roof of the Triton
