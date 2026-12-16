extends TftdMapNode

@export_global_dir var tftd_root: String = ""
@export var mcd_names: PackedStringArray = ["BLANKS", "SAND", "WEEDS", "CORAL", "ROCKS"]
@export var map_name: String = "CORAL00"
@export_range(0, 3) var depth: int = 1

func _ready() -> void:
	if tftd_root.is_empty():
		push_warning("Set 'Tftd Root' on TftdMapNode in the Inspector to your local TFTD folder.")
		return
	load_map_block(tftd_root, mcd_names, map_name, depth)
	spawn_demo_units(map_name)
