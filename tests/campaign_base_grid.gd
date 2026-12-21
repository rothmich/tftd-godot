extends SceneTree
const State=preload("res://geoscape/geo_state.gd")
func _initialize(): run.call_deferred()
func run():
	var s=State.new_campaign()
	s.place_first_base(38,332)
	var b=s.bases[0]
	b.fac.append({"type":"PWT Defences","x":1,"y":2,"days":2})
	b.stores["Dart Clip"]=90
	var site={"id":s.take_id(),"kind":"defense","country":"USA","base_id":b.id,"lat":38,"lon":332}
	s.sites.append(site)
	var mission=s.defense_mission(site)
	print("LAYOUT ",mission.base_modules)
	assert(mission.base_modules[13]==20 and mission.base_modules[14]==0)
	Engine.set_meta("tftd_mission",mission)
	var battle=load("res://scenes/battle.tscn").instantiate()
	root.add_child(battle)
	for i in 6:await process_frame
	var map=battle.get_node("TftdMapNode")
	var own=map.get_units().filter(func(u):return u.get_faction()==0)
	var enemy=map.get_units().filter(func(u):return u.get_faction()==1)
	print("BASE ",map.get_map_cols()," ",own.size()," ",enemy.size(),"/",mission.alien_roster.size())
	assert(map.get_map_cols()==60 and own.size()==8 and not enemy.is_empty())
	var clips=0
	for x in range(20,30):
		for y in range(30,40):
			clips+=map.get_ground_items(Vector3i(x,y,1)).size()
	print("Ground pile ",clips)
	assert(clips>=80)
	own[0].set_meta("career",{"kills":3,"firing":10})
	var result=battle._mission_result(mission)
	assert(result.service[str(own[0].get_meta("soldier_id"))].kills==3)
	battle.queue_free()
	Engine.remove_meta("tftd_mission")
	s.apply_result({"site_id":site.id,"outcome":"lost","lost_ids":[]})
	assert(s.bases.is_empty() and s.strategy.has("defeat"))
	print("BASE GRID PASS")
	await process_frame
	quit()
