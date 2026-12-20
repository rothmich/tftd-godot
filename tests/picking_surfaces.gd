extends SceneTree
# godot --headless --path project --script ../tests/picking_surfaces.gd
# With the Blender coral and Triton tiles installed, a cursor ray can enter
# a diagonal neighbour before crossing the intended walking surface.
func _initialize() -> void:
	var battle: Node = load("res://scenes/battle.tscn").instantiate()
	var map := battle.get_node("TftdMapNode") as TftdMapNode
	map.set("battle_seed", 3)
	map.set("craft", "blender")
	root.add_child(battle)
	await process_frame
	var cam: Camera3D = battle.get_node("Camera3D")
	map.reveal_map()
	for unit in map.get_units():
		unit.visible = false
	var failures := 0
	for fixed in [true, false]:
		cam.set_original_view(fixed)
		var points := [Vector3i(24, 30, 0), Vector3i(3, 18, 1), Vector3i(10, 29, 1)] if fixed else [Vector3i(2, 13, 0), Vector3i(4, 18, 0), Vector3i(23, 22, 1)]
		for tile: Vector3i in points:
			map.set_visible_level(tile.z)
			var pos := map.unit_world_pos(tile)
			cam.focus(pos)
			var screen := cam.unproject_position(pos)
			var got: Vector3i = cam.tile_at(screen)
			if not map.is_standable(tile) or got != tile:
				print("FAIL fixed=", fixed, " expected ", tile, " got ", got)
				failures += 1
			if not fixed:
				# Aiming must still hit the obstacle rather than the floor behind it.
				cam.set_cursor_mode(true)
				var ray_hit := map.pick_tile(cam.project_ray_origin(screen), cam.project_ray_normal(screen))
				if cam.tile_at(screen) != ray_hit:
					print("FAIL changed aim at ", tile)
					failures += 1
				cam.set_cursor_mode(false)
	# Just inside the east edge of the Scout's north partition door.
	# Its collision voxels used to catch this ray in the next cell.
	cam.set_original_view(true)
	map.set_visible_level(0)
	var door := Vector3i(36, 4, 0)
	cam.focus(map.tile_to_world(door))
	var edge := map.tile_to_world(door) + Vector3(0.99, 2.1377, -0.7705)
	var pick: Vector3i = cam.tile_at(cam.unproject_position(edge))
	if pick != door:
		print("FAIL door edge expected ", door, " got ", pick)
		failures += 1
	print("FAILS=", failures)
	quit(int(failures != 0))
