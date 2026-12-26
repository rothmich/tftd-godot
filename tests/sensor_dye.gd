extends SceneTree
const Geo = preload("res://geoscape/geo_state.gd")
func _initialize(): run.call_deferred()

func run():
	var s = Geo.new_campaign()
	s.place_first_base(38,332)
	var m = s.defense_mission({"id":s.take_id(),"kind":"defense","country":"USA","base_id":s.bases[0].id,"lat":38,"lon":332})
	m.loadout = {}
	m.crew[0].stats.merge({"tu":61,"psi_skill":0},true)
	Engine.set_meta("tftd_mission",m)
	Engine.set_meta("tftd_geo_state",s)
	var scene = load("res://scenes/battle.tscn").instantiate()
	root.add_child(scene)
	await process_frame
	var map = scene._map
	var actor = map.get_units()[0]
	var spotter = map.get_units()[1]
	var enemy = map.get_units().filter(func(x):return x.get_faction()==1)[0]
	assert(map.select_unit_at(actor.get_grid_pos()))
	var id = map.spawn_item(23,actor.get_grid_pos())
	assert(map.inventory_move(actor,id,3,0,0).ok)
	var initial = actor.get_tu()
	scene._show_hand_menu(3)
	assert(scene._shots_menu.stack.get_child_count()==1)
	scene._shots_menu.hide()
	s.researched.append("Particle Disturbance Sensor")
	scene._show_hand_menu(3)
	assert(scene._shots_menu.stack.get_child_count()==2)
	scene._shots_menu.stack.get_child(0).pressed.emit()
	assert(scene.has_node("MotionSensor") and actor.get_tu()==initial-15)
	scene.get_node("MotionSensor").hide()
	spotter.set_meta("motion_points",30)
	var contacts=map.use_sensor(actor,id)
	assert(contacts.ok and 6 in contacts.blips.values())
	var tile=spotter.get_grid_pos()
	var dye=map.spawn_item(20,tile)
	assert(map.inventory_move(spotter,dye,2,0,0).ok)
	assert(map.prime_item(spotter,dye,0).ok)
	assert(map.inventory_move(spotter,dye,0,0,0).ok)
	var hp=spotter.get_health()
	map.turn_changed.disconnect(scene._on_turn_changed)
	map.end_turn()
	assert(map.smoke_tiles().has(tile) and spotter.get_health()==hp)
	for i in 2:
		if map.get_active_faction()!=0:map.end_turn()
	var snap=map.tactical_snapshot()
	var restored=TftdMapNode.new()
	root.add_child(restored)
	restored.set_meta('base_modules',m.base_modules)
	if map.battlefield:
		restored.craft_model=map.craft
		restored.squad_craft=map.ship
		restored.load_battlefield(map.tftd_root,map.mcd_names,map.terrain,map.battle_seed,map.blocks,map.blocks,map.depth)
	else:
		restored.load_map_block(map.tftd_root,map.mcd_names,map.map_name,map.depth)
	assert(restored.restore_tactical(snap) and restored.smoke_tiles()==snap.smoke)
	restored.queue_free()
	var records=preload("res://scripts/tactical_records.gd")
	var slot=randi_range(1000000,2000000000)
	var file=Geo.iron_path(slot)
	assert(not FileAccess.file_exists(file))
	s.strategy.ironman=slot
	assert(s.checkpoint())
	assert(records.save(scene,1)!="")
	assert(records.save(scene,slot)=="")
	var data=records.read(slot)
	assert(data.campaign.strategy.ironman==slot and data.state.smoke==snap.smoke)
	assert(s.checkpoint() and records.read(slot).is_empty())
	assert(Geo.from_json(FileAccess.get_file_as_string(file)).iron_slot()==slot)
	DirAccess.remove_absolute(file)
	print("PASS strategic to tactical Ironman and back")
	Engine.remove_meta("tftd_mission")
	Engine.remove_meta("tftd_geo_state")
	print("PASS motion sensor, dye blast and smoke persistence")
	scene.queue_free()
	await process_frame
	quit()
