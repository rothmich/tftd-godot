extends "unit_armor.gd"

func run():
	var scene = load("res://scenes/main.tscn").instantiate()
	scene.get_node("TftdMapNode").map_name = "CORAL01"
	root.add_child(scene)
	for j in 4: await process_frame
	var m = arena(24, -1, 6, null, "TDXCOM_0")
	var state = m.tactical_snapshot()
	m.free()
	state.units[1][20] = 0
	state.units[1][5] = 5
	state.units[1][9][1] = 5
	state.alien_state.clear()
	state.status[1] = {"stun_points": 6}
	state.status[0] = {"stun_points": 10}
	m = arena(24, -1, 6, state)
	var orig = scene._map
	m.set_script(orig.get_script())
	m.tftd_root = orig.tftd_root
	scene._map = m
	scene._squad_units.clear()
	scene._track_squad()
	scene._show_hand_menu(2)
	scene._shots_menu.hide()
	scene._shots_menu.id_pressed.emit(14)
	var dialog = scene.get_children().filter(func(n):return n is AcceptDialog and n.visible)[0]
	var column = dialog.get_children().filter(func(n):return n is VBoxContainer)[0]
	column.get_child(2).pressed.emit()
	check(m.get_units()[1].is_conscious(), "Medi-Kit hand menu stimulant")
	check(scene._hp_bar.get_node("Stun").anchor_right > 0, "stun overlay")
	dialog.hide()
	m.end_turn()
	m.end_turn()
	var msg = scene._notice_list.get_children().back().text
	check(msg == str(m.get_units()[1].name).replace("_"," ") + " has died from a fatal wound", msg)
	scene._map = orig
	scene.queue_free()
	m.queue_free()
	await process_frame
	quit(failures)
