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
	var id = map.spawn_item(46,actor.get_grid_pos())
	assert(map.inventory_move(actor,id,3,0,0).ok)
	var initial = actor.get_tu()
	scene._show_hand_menu(3)
	assert(scene._shots_menu.stack.get_child_count()==1)
	scene._shots_menu.hide()
	s.researched.append("M.C. Reader")
	scene._show_hand_menu(3)
	assert(scene._shots_menu.stack.get_child_count()==2)
	scene._shots_menu.stack.get_child(0).pressed.emit()
	assert(scene._mental_action==15)
	scene._read_mind(spotter.get_grid_pos())
	assert(actor.get_tu()==initial and not scene.has_node("MCReader"))
	var tile = spotter.get_grid_pos()
	for d in [Vector3i.DOWN,Vector3i.UP,Vector3i.RIGHT,Vector3i.LEFT]:
		var p = tile+d
		if not map.is_standable(p) or map.unit_at(p):continue
		map.debug_place_unit(enemy,p)
		map.unit_turn(spotter,p)
		if map.can_see(spotter,enemy):break
	actor.set_facing((int(round(atan2(enemy.get_grid_pos().x-actor.get_grid_pos().x,actor.get_grid_pos().y-enemy.get_grid_pos().y)*4.0/PI))+4)%8)
	map.update_visibility()
	assert(map.can_see(spotter,enemy) and not map.can_see(actor,enemy))
	assert(not map.use_mc_reader(spotter,enemy,id).ok)
	assert(not map.use_mc_reader(actor,enemy,-1).ok)
	enemy.visible = false
	assert(not map.use_mc_reader(actor,enemy,id).ok and actor.get_tu()==initial)
	enemy.visible = true
	assert(enemy.get_meta("campaign_stats").has("throwing"))
	enemy.get_meta("campaign_stats").merge({"psi_skill":33,"psi_strength":48},true)
	scene._read_mind(enemy.get_grid_pos())
	var dialog=scene.get_node("MCReader")
	assert(dialog.visible and scene._mental_action==0)
	var lines=dialog.find_children("*","Label",true,false).map(func(l):return l.text)
	assert("M.C. strength" in lines and "48" in lines and "M.C. skill" in lines and "33" in lines)
	assert("Under armour" in lines and "Health" in lines)
	assert(actor.get_tu()==initial-30 and map.get_selected_unit()==actor)
	assert(not map.use_mc_reader(actor,enemy,id).ok and actor.get_tu()==initial-30)
	assert(scene._recovered_items({}).salvage.get("M.C. Reader",0)>=1)
	print("PASS Reader hand menu, research gate, squad sight, stats, recovery and 50 percent TU")
	dialog.hide()
	scene.queue_free()
	Engine.remove_meta("tftd_geo_state")
	Engine.remove_meta("tftd_mission")
	await process_frame
	quit()
