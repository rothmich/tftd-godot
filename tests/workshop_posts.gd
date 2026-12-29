extends SceneTree
## Exercise the real battle and its fog instead of an isolated GLB scene.
## Use -- stock for installed posts and -- detail for the workshop pair.

const POSTS := ["UINT3_09", "UINT3_10"]
var failures := 0

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func _initialize() -> void:
	run.call_deferred()

func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty() or args[0] not in ["stock", "detail"]:
		push_error("Expected stock or detail after --")
		quit(1)
		return
	var detail := args[0] == "detail"
	Engine.set_meta("tftd_mission", {"terrain": "CORAL", "ship": "TRITON", "seed": 7,
		"hour": 12, "depth": 1, "squad": 4, "uso_type": "Survey Ship", "uso_hits": []})
	var main := load("res://scenes/battle.tscn").instantiate() as Node3D
	root.add_child(main)
	await process_frame
	Engine.remove_meta("tftd_mission")
	var map := main.get_node("TftdMapNode") as TftdMapNode
	var meshes := {}
	var posts: Array[MeshInstance3D] = []
	var hidden := 0
	var tiles := []
	for node in map.find_children("*", "MeshInstance3D", true, false):
		var part := node as MeshInstance3D
		if not part.has_meta("slot") or not part.has_meta("tile"):
			continue
		var tile: Vector3i = part.get_meta("tile")
		var name := map.get_tile_part_names(tile)[part.get_meta("slot")]
		if name not in POSTS:
			continue
		tiles.append([tile, name, part.get_meta("slot"), part.position, map.is_standable(tile)])
		posts.append(part)
		if part.material_override:
			hidden += 1
		var mesh := part.mesh
		check(mesh.get_meta("workshop_post", "") == (name if detail else ""), "Wrong model for " + name)
		if meshes.has(name):
			check(meshes[name] == mesh, "Duplicate resources for " + name)
			continue
		meshes[name] = mesh
		if detail:
			var mat := mesh.surface_get_material(0) as BaseMaterial3D
			check(mat != null, "Missing PBR material for " + name)
			if mat:
				for tex in [mat.albedo_texture, mat.normal_texture, mat.ao_texture,
						mat.roughness_texture, mat.metallic_texture, mat.emission_texture]:
					check(tex != null and tex.get_width() == 4096 and tex.get_height() == 4096, "Missing 4K map for " + name)
	check(posts.size() == 8 and meshes.size() == 2, "Expected eight posts of both kinds")
	check(hidden > 0, "Expected hidden posts before map reveal")
	map.reveal_map()
	await process_frame
	for post in posts:
		check(post.material_override == null, "Post still hidden after reveal")
	print("Workshop posts ", args[0], " instances=", posts.size(), " unique=", meshes.size(),
		" hidden=", hidden, " placement=", hash(tiles), " FAILS=", failures)
	main.free()
	quit(1 if failures else 0)
