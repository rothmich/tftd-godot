extends SceneTree
## Compare the same deployment with and without installed static scenery.
## godot --headless --path project --script ../tests/scenery_bank.gd -- ISLAND PORT

const Gallery := preload("res://geoscape/terrain_gallery.gd")
const Kit := preload("res://basescape/ui_kit.gd")
var failures := 0

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, reason: String) -> void:
	if not ok:
		failures += 1
		if failures <= 8:
			push_error(reason)

func inspect(terrain: String, stock: bool) -> Dictionary:
	if stock:
		OS.set_environment("TFTD_SCENERY", "stock")
	else:
		OS.unset_environment("TFTD_SCENERY")
	var map := TftdMapNode.new()
	root.add_child(map)
	var depth := 0 if terrain in ["ISLAND", "PORT"] else 1
	var banks := PackedStringArray(Gallery.BANKS[terrain])
	if terrain in ["GRUNGE", "CRYPT"]:
		map.load_map_block(Kit.root(), banks, Gallery.DEFAULTS[terrain], depth)
	else:
		map.load_battlefield(Kit.root(), banks, terrain, 42, 5, 5, depth)
		map.spawn_battlefield_units(8)
	await process_frame
	var tiles := {}
	var models := {}
	var changed: Array[MeshInstance3D] = []
	var hidden := 0
	for child in map.find_children("*", "MeshInstance3D", true, false):
		var piece := child as MeshInstance3D
		if not piece.has_meta("part") or not piece.has_meta("slot") or not piece.has_meta("tile"):
			continue
		var cell: Vector3i = piece.get_meta("tile")
		var slot: int = piece.get_meta("slot")
		var part: int = piece.get_meta("part")
		var name := map.get_tile_part_names(cell)[slot]
		var mesh: Mesh = piece.get_meta("full_mesh") if piece.has_meta("full_mesh") else piece.mesh
		var fog := piece.material_override != null
		tiles[Vector4i(cell.x, cell.y, cell.z, slot)] = [part, name, piece.position, map.is_standable(cell), fog]
		if not mesh.has_meta("scenery_key"):
			continue
		changed.append(piece)
		if fog:
			hidden += 1
		check(name == mesh.get_meta("scenery_key"), "Wrong replacement at %s" % cell)
		check(not map.get_part_info(part).get("door", false), "Replaced an animated door")
		if models.has(name):
			check(models[name] == mesh, "Unshared mesh " + name)
		else:
			models[name] = mesh
	check(not tiles.is_empty(), "No installed terrain on " + terrain)
	if stock:
		check(changed.is_empty(), "The stock override was ignored")
	else:
		check(not changed.is_empty(), "No compatible detail on " + terrain)
		check(hidden > 0, "Expected unrevealed scenery")
		map.reveal_map()
		await process_frame
		for piece in changed:
			check(piece.material_override == null, "Fog still covers a revealed tile")
		print("Scenery ", terrain, " tiles=", tiles.size(), " changed=", changed.size(),
				" hidden=", hidden, " unique=", models.size(), " keys=", models.keys())
	map.free()
	return tiles

func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		args = PackedStringArray(["ISLAND"])
	for terrain in args:
		if not Gallery.BANKS.has(terrain):
			check(false, "Unknown terrain " + terrain)
			continue
		var prior := await inspect(terrain, true)
		await process_frame
		var revised := await inspect(terrain, false)
		check(prior == revised, "Changed tile IDs, placement, standability or fog on " + terrain)
		await process_frame
	print("Scenery checks ", args.size(), " FAILS=", failures)
	quit(1 if failures else 0)
