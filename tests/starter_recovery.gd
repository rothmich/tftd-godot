extends SceneTree
# godot --path project --headless --script ../tests/starter_recovery.gd
func _initialize() -> void:
	run.call_deferred()

func run() -> void:
	var scene := (load("res://scenes/starter.tscn") as PackedScene).instantiate()
	root.add_child(scene)
	await process_frame
	var map = scene.get_node("TftdMapNode")
	var weapons := []
	var aliens := 0
	var ok: bool = map.get_uso_map_name() == "UFO01" and map.squad_craft == "TRITON"
	for u in map.get_units():
		if u.get_faction() == 0:
			var items: Array = map.get_unit_items(u)
			ok = ok and u.is_alive() and items.size() == 4
			if items.size() == 4:
				weapons.append(items[0].type)
				ok = ok and items[0].clip_rounds > 0 and items[1].type == items[0].clip_type and items[2].type == items[0].clip_type and items[3].type == 19
		else:
			ok = ok and u.get_type_key() == "AQUA"
			aliens += 1
	ok = ok and weapons == [2,2,4,2,2,8,2,2] and aliens == 8
	print("Starter weapons ", weapons, " Aquatoids ", aliens, " OK ", ok)
	scene.free()
	quit(0 if ok else 1)
