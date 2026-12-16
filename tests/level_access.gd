extends SceneTree
func _initialize() -> void:
	for mi in [1,2,3,4,5,6,8,10,11,12]:
		var name := "CORAL%02d" % mi
		var s: Node = load("res://scenes/main.tscn").instantiate()
		var map = s.get_node("TftdMapNode"); map.set("map_name", name)
		root.add_child(s)
		for i in 3: await process_frame
		var us := []
		for l in map.get_children():
			for u in l.get_children():
				if u is TftdUnitNode and u.get_faction() == 0: us.append(u)
		var up := {}; var ex = null
		for u in us:
			map.select_unit_at(u.get_grid_pos())
			for z in map.get_level_count():
				if z == u.get_grid_pos().z: continue
				for y in map.get_map_rows():
					for x in map.get_map_cols():
						var t := Vector3i(x, y, z)
						if not map.is_standable(t): continue
						var p: Dictionary = map.preview_path(t)
						if p.valid:
							up[t] = true
							if ex == null or p.cost < ex[0]: ex = [p.cost, u.get_grid_pos(), p.tiles]
		var st := []
		for z in map.get_level_count():
			var n := 0
			for y in map.get_map_rows():
				for x in map.get_map_cols():
					if map.is_standable(Vector3i(x, y, z)): n += 1
			st.append(n)
		print(name, " standable per level ", st, " reachable on other levels ", up.size(), " e.g. ", ex)
		s.queue_free(); await process_frame
	quit()
