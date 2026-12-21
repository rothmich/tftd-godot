extends SceneTree
func _initialize():run.call_deferred()
func run():
	for key in ["TANK01","TANK01J","TANK01S","TANK01P"]:
		var scene=load("res://scenes/main.tscn").instantiate()
		var m=scene.get_node("TftdMapNode")
		m.xcom_armour=key
		m.map_name="CORAL01"
		m.alien_race="AQUA"
		root.add_child(scene)
		for j in 4:await process_frame
		var tank=m.get_units().filter(func(u):return u.get_faction()==0)[0]
		scene._select_unit(tank)
		var right=scene._panel.get_children().filter(func(v):return v is Button and v.tooltip_text.begins_with("Right hand"))[0]
		right.pressed.emit()
		await process_frame
		var menu=scene._shots_menu
		print(key," icon ",scene._panel_hand_pics[1].texture," buttons ",menu.stack.get_child_count())
		assert(scene._panel_hand_pics[1].texture and menu.visible)
		assert(menu.stack.get_child_count()==(1 if key=="TANK01P" else 2))
		assert(scene._panel_hand_pics[1].texture.get_size()==Vector2(512,768))
		menu.stack.get_child(0).pressed.emit()
		assert(scene._fire_mode==(2 if key=="TANK01P" else 1))
		scene._toggle_inventory()
		await process_frame
		var mount=scene._inventory._items_root.get_node("FixedWeapon")
		assert(mount.texture==scene._panel_hand_pics[1].texture)
		scene._toggle_inventory()
		scene.queue_free()
		for j in 3:await process_frame
	print("ALL MOUNTS PASS")
	quit()
