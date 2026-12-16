extends SceneTree
func _initialize() -> void:
	Engine.time_scale = 8.0
	seed(7)
	for nm in ["CORAL09", "CORAL10", "CORAL11", "CORAL12"]:
		var s: Node = load("res://scenes/main.tscn").instantiate()
		var map = s.get_node("TftdMapNode"); map.set("map_name", nm)
		root.add_child(s)
		for i in 4: await process_frame
		var st := [0, 0, 0]
		map.shot_fired.connect(func(sh, _r): st[0 if sh.get_faction() == 0 else 1] += 1)
		var n := 0
		while not s._battle_over and n < 12:
			n += 1
			s._on_end_turn_pressed()
			while map.get_active_faction() != 0 and not s._battle_over: await process_frame
		var alive := [0, 0]
		for u in map.get_units(): if u.is_alive(): alive[u.get_faction()] += 1
		print(nm, " idle soldiers: reaction shots ", st[0], ", alien shots ", st[1], ", left ", alive, " after ", n, " turns")
		s.queue_free(); await process_frame
	quit()
