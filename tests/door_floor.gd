extends SceneTree
# Starter Survey Ship. The selected diver and the outer entrance both overlap
# the floor directly past the north interior door in the original camera.
func _initialize() -> void:
	run.call_deferred()

func run() -> void:
	var scene := (load("res://scenes/starter.tscn") as PackedScene).instantiate()
	root.add_child(scene)
	for i in 3: await process_frame
	var map := scene.get_node("TftdMapNode") as TftdMapNode
	var cam = scene.get_node("Camera3D")
	map.reveal_map()
	map.set_visible_level(0)
	var u: TftdUnitNode = map.get_units()[0]
	var start := Vector3i(7,34,0)
	map.debug_place_unit(u,start)
	map.select_unit_at(start)
	cam.focus(map.unit_world_pos(start))
	var passed := 0
	var total := 0
	for tile in [Vector3i(6,33,0),Vector3i(6,35,0),Vector3i(7,34,0),Vector3i(7,35,0)]:
		var centre := map.unit_world_pos(tile)
		for i in range(-6,7):
			for j in range(-6,7):
				var offset := Vector3(i*.1,0,j*.1)
				if offset.length()>.59: continue
				var px: Vector2 = cam.unproject_position(centre+offset)
				total += 1
				if cam.tile_at(px)==tile: passed += 1
	var dest := Vector3i(6,33,0)
	var centre_px: Vector2 = cam.unproject_position(map.unit_world_pos(dest))
	var route: bool = map.preview_path(dest).get("valid",false)
	cam.set_cursor_mode(true)
	var aim: bool = cam.tile_at(centre_px)==start
	cam.set_cursor_mode(false)
	map.debug_place_unit(map.get_units()[1],Vector3i(6,34,0))
	map.select_unit_at(Vector3i(6,34,0))
	var other: bool = cam.tile_at(centre_px)==start
	print("Door floor samples ",passed,"/",total," route ",route," aim ",aim," other unit ",other)
	scene.free()
	quit(0 if total==passed and route and aim and other else 1)
