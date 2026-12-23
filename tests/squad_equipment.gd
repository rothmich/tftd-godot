extends SceneTree

func _initialize(): run.call_deferred()

func key(code):
	var event=InputEventKey.new()
	event.keycode=code
	event.pressed=true
	root.push_input(event)
	event.pressed=false
	root.push_input(event)

func run():
	if DisplayServer.get_name()=="headless": root.size=Vector2i(1280,720)
	change_scene_to_file("res://geoscape/main_menu.tscn")
	await scene_changed
	var menu=current_scene
	menu._skirmish()
	var gen=menu.stack.back()
	gen.choose("Mission","CARGO_SHIP_P2")
	gen.choose("Transport","TRITON")
	var mission=gen.plan(42)
	mission.squad=2
	mission.crew=[{"id":1,"stats":{"tu":60}},{"id":2,"stats":{"tu":65}}]
	mission.vehicles=[]
	mission.loadout={"Jet Harpoon":1,"Harpoon Clip":2,"Thermal Tazer":1}
	menu.start_skirmish(mission)
	await scene_changed
	for frame in 4: await process_frame
	var battle=current_scene
	var map=battle._map
	assert(battle.has_node("SquadEquipment"))
	var screen=battle.get_node("SquadEquipment").get_child(0)
	assert(screen.can_process() and not battle.can_process())
	var a=screen.unit
	var b=screen.deployment_crew[1]
	var start=[a.get_tu(),b.get_tu()]
	var gun=map.get_unit_items(a).filter(func(it):return it.type==2)[0]
	assert(gun.clip_type==3 and map.get_ground_items(b.get_grid_pos()).size()==1)
	screen._hold(gun)
	screen._unload()
	assert(map.get_unit_items(a).size()==3)
	var clip=map.get_unit_items(a).filter(func(it):return it.container==3)[0]
	assert(map.inventory_move(a,clip.id,2,0,0).ok)
	screen._take(Vector2(16,88))
	screen._drop(Vector2(8,160))
	key(KEY_RIGHT)
	assert(screen.unit==b)
	var pool=map.get_ground_items(b.get_grid_pos())
	assert(pool.size()==2)
	var tazer=pool.filter(func(it):return it.type==26)[0]
	assert(map.inventory_move(b,gun.id,2,0,0).ok)
	assert(map.inventory_move(b,tazer.id,3,0,0).ok)
	assert(map.get_ground_items(a.get_grid_pos()).is_empty())
	assert([a.get_tu(),b.get_tu()]==start)
	print("PASS shared stock, unloading, reloading and switching without TU costs")
	key(KEY_ESCAPE)
	await process_frame
	assert(paused and battle.has_node("BattleOptions"))
	key(KEY_ESCAPE)
	await process_frame
	assert(not paused and screen.can_process())
	screen._action(0)
	await process_frame
	assert(not map.has_meta("equipment_pool") and battle.can_process())
	assert(map.get_turn_number()==1 and map.get_active_faction()==0)
	assert(map.get_unit_items(b).filter(func(it):return it.id==gun.id and it.clip_type==3).size()==1)
	assert(map.inventory_move(b,tazer.id,0,0,0).ok)
	assert(b.get_tu()<start[1] and map.get_ground_items(a.get_grid_pos()).is_empty())
	print("PASS Deploy retains equipment, restores local ground and TU costs")
	# A campaign stage keeps exact clip counts and positions from its predecessor.
	mission.skirmish=false
	mission.loadout={"Jet Harpoon":1,"Harpoon Clip":1}
	mission.stage_inventory={"1":[{"type":2,"container":2,"x":0,"y":0,"rounds":0,"clip_type":3,"clip_rounds":4,"fuse":-1}]}
	Engine.set_meta("tftd_mission",mission)
	change_scene_to_file("res://scenes/battle.tscn")
	await scene_changed
	battle=current_scene
	map=battle._map
	screen=battle.get_node("SquadEquipment").get_child(0)
	a=screen.unit
	assert(map.get_unit_items(a)[0].clip_rounds==4)
	screen._controls[5].pressed.emit()
	assert(map.get_unit_items(a).is_empty() and map.get_ground_items(a.get_grid_pos())[0].clip_rounds==4)
	screen._controls[2].pressed.emit()
	screen._take(Vector2(8,160))
	screen._drop(Vector2(16,88))
	assert(map.get_unit_items(screen.unit)[0].clip_rounds==4)
	screen._controls[0].pressed.emit()
	await process_frame
	assert(map.tactical_snapshot().items.size()>0)
	print("PASS stage equipment preserves partially used clips and Clear kit")
	Engine.remove_meta("tftd_mission")
	change_scene_to_file("res://geoscape/main_menu.tscn")
	await scene_changed
	current_scene._start_battle(1)
	await scene_changed
	assert(current_scene.has_node("SquadEquipment"))
	screen=current_scene.get_node("SquadEquipment").get_child(0)
	assert(screen.deployment_crew.size()>0)
	screen._controls[0].pressed.emit()
	await process_frame
	assert(current_scene.can_process() and not current_scene.has_node("SquadEquipment"))
	print("PASS Battle Only equipment and deploy")
	quit()
