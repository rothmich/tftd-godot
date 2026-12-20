extends SceneTree
# Two runs along the Heavy Cruiser's outer hull, on opposite slopes.
func _initialize() -> void:
	var battle: Node = load("res://scenes/battle.tscn").instantiate()
	var map := battle.get_node("TftdMapNode") as TftdMapNode
	map.battle_seed = 2
	map.craft = "triton"
	root.add_child(battle)
	await process_frame
	map.reveal_map()
	map.set_debug_free_tu(true)
	var soldier: TftdUnitNode
	for u in map.get_units():
		if u.get_faction() == 0 and u.is_alive(): soldier = u
	var fails := 0
	for route in [[Vector3i(29,22,0), Vector3i(30,21,0), Vector3i(31,20,0)],
			[Vector3i(34,22,0), Vector3i(33,21,0), Vector3i(32,20,0)]]:
		for reverse in [false, true]:
			if reverse: route.reverse()
			map.debug_place_unit(soldier, route[0])
			map.select_unit_at(route[0])
			var path := map.preview_path(route[2])
			print("Route ", path.tiles, " TU ", path.cost)
			if path.tiles != route or not map.order_move(route[2]):
				print("FAIL expected ", route)
				fails += 1
				continue
			var visited := [route[0]]
			for frame in 1500:
				await process_frame
				if soldier.get_grid_pos() != visited.back(): visited.append(soldier.get_grid_pos())
				if not map.any_unit_moving(): break
			if visited != route:
				print("FAIL walked ", visited)
				fails += 1
	for wall in [Vector3i(30,22,0), Vector3i(33,22,0)]:
		if map.is_standable(wall) or map.preview_path(wall).valid:
			print("FAIL entered wall ", wall)
			fails += 1
	print("FAILS=", fails)
	quit(int(fails != 0))
