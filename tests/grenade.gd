extends SceneTree

const Stages=preload("res://geoscape/stages.gd")
const Stock=preload("res://scripts/map_loader.gd").STOCK_IDS
func _initialize(): run.call_deferred()

func run():
	if DisplayServer.get_name()=='headless': root.size=Vector2i(1280,720)
	var m={"deployment":"CARGO_SHIP_P2","terrain":"CARGO","difficulty":1,"month":1,"seed":312,"squad":6,"depth":0,
		"crew":[],"loadout":{},"stage_inventory":{}}
	var cases=[19,21,20,22,44,19]
	for i in cases.size():
		var kind=cases[i]
		m.crew.append({"id":i+1,"stats":{"tu":60,"firing":80}})
		var label=Stock.find_key(kind)
		m.loadout[label]=m.loadout.get(label,0)+1
		m.stage_inventory[str(i+1)]=[{"type":kind,"container":2,"x":0,"y":0,"clip_type":-1,"clip_rounds":0,"fuse":-1,"rounds":0}]
	m.alien_roster=Stages.Progress.roster(m,1,1)
	Engine.set_meta("tftd_mission",m)
	var scene=load("res://scenes/battle.tscn").instantiate()
	root.add_child(scene)
	current_scene=scene
	for frame in 4:await process_frame
	var map=scene._map
	var crew=map.get_units().filter(func(u):return u.get_faction()==0)
	var u=crew[0]
	scene._select_unit(u)
	var item=map.get_unit_items(u)[0]
	scene._show_hand_menu(2)
	var actions=scene._shots_menu.stack
	assert(actions.get_child_count()==2)
	actions.get_child(1).pressed.emit()
	var timer=scene._fuse_menu
	assert(timer.visible and timer.grid.columns==8 and timer.grid.get_child_count()==24)
	for n in 24: assert(timer.grid.get_child(n).text==str(n))
	var right=InputEventMouseButton.new()
	right.pressed=true
	right.button_index=MOUSE_BUTTON_RIGHT
	root.push_input(right)
	assert(not paused and scene._shots_menu.visible and u.get_tu()==60)
	assert(map.get_unit_items(u)[0].fuse==-1)
	actions.get_child(1).pressed.emit()
	await process_frame
	await process_frame
	var button=timer.grid.get_child(1)
	assert(button.size.x>0 and timer.get_global_rect().encloses(timer.grid.get_global_rect()))
	var motion=InputEventMouseMotion.new()
	motion.position=button.get_global_rect().get_center()
	root.push_input(motion,true)
	for down in [true,false]:
		var click=InputEventMouseButton.new()
		click.button_index=MOUSE_BUTTON_LEFT
		click.position=button.get_global_rect().get_center()
		click.pressed=down
		root.push_input(click,true)

	assert(not paused and u.get_tu()==30 and map.get_unit_items(u)[0].fuse==1)
	scene._show_hand_menu(2)
	assert(actions.get_child_count()==1)
	scene._shots_menu.hide()
	assert(not map.prime_item(u,item.id,0).ok and u.get_tu()==30)
	scene._select_unit(crew[1])
	scene._show_hand_menu(2)
	actions.get_child(1).pressed.emit()
	assert(not timer.visible and map.get_unit_items(crew[1])[0].fuse==0 and crew[1].get_tu()==30)
	var pack=map.get_unit_items(crew[3])[0]
	assert(map.prime_item(crew[3],pack.id,23).ok)
	var start=map.tactical_snapshot()
	var fresh= TftdMapNode.new()
	root.add_child(fresh)
	for key in ["interior_blocks","interior_size"]: fresh.set_meta(key,scene._map.get_meta(key))
	fresh.load_map_block(scene._map.tftd_root,scene._map.mcd_names,scene._map.map_name,0)
	assert(fresh.restore_tactical(start))
	map=fresh
	crew=map.get_units().filter(func(person):return person.get_faction()==0)
	u=crew[0]
	assert(map.get_unit_items(u)[0].fuse==1)
	var blasts=[]
	map.item_exploded.connect(func(r):blasts.append(r.center))
	map.end_turn()
	assert(blasts.is_empty() and map.get_unit_items(u)[0].fuse==0)
	map.end_turn()
	assert(blasts.is_empty() and map.get_unit_items(u)[0].fuse==0 and map.get_unit_items(crew[3])[0].fuse==21)
	assert(map.get_active_faction()==2)
	map.end_turn()
	assert(map.get_active_faction()==0 and map.get_unit_items(crew[3])[0].fuse==21)
	assert(map.inventory_move(u,item.id,0,0,0).ok)
	map.end_turn()
	assert(blasts==[u.get_grid_pos()])
	blasts.clear()
	fresh= TftdMapNode.new()
	root.add_child(fresh)
	for key in ["interior_blocks","interior_size"]: fresh.set_meta(key,scene._map.get_meta(key))
	fresh.load_map_block(scene._map.tftd_root,scene._map.mcd_names,scene._map.map_name,0)
	assert(fresh.restore_tactical(start))
	map=fresh
	map.item_exploded.connect(func(r):blasts.append(r.center))
	u=map.get_units().filter(func(person):return person.get_faction()==0)[0]
	assert(map.inventory_move(u,item.id,0,0,0).ok)
	map.end_turn()
	assert(blasts.is_empty())
	map.end_turn()
	assert(blasts.size()==1)
	blasts.clear()
	var mine=start.items.filter(func(row):return row[0]==21)[0]
	var origin=start.units[0][1]
	mine[1]=-1
	mine[2]=0
	mine[5]=origin
	fresh=TftdMapNode.new()
	root.add_child(fresh)
	for key in ["interior_blocks","interior_size"]: fresh.set_meta(key,scene._map.get_meta(key))
	fresh.load_map_block(scene._map.tftd_root,scene._map.mcd_names,scene._map.map_name,0)
	assert(fresh.restore_tactical(start))
	fresh.item_exploded.connect(func(r):blasts.append(r.center))
	u=fresh.get_units()[0]
	var walked=false
	for dest in fresh.reachable_tiles_for(u,20):
		if dest.z==origin.z and (dest-origin).length_squared()==1 and fresh.unit_move(u,dest):
			walked=true
			break
	assert(walked)
	for tick in 180:
		await process_frame
		if not blasts.is_empty(): break
	assert(blasts==[origin])
	print("PASS proximity step")
	print("PASS grenade timer, cancellation, cost, proximity arming, reload and side turns")
	quit()
