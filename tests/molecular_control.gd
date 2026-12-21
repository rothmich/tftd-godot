extends SceneTree
const State=preload("res://geoscape/geo_state.gd")
func _initialize():run.call_deferred()
func build(data:Dictionary={}):
	var scene=load("res://scenes/battle.tscn").instantiate()
	var map=scene.get_node("TftdMapNode")
	scene.remove_child(map)
	scene.free()
	map.pending_restore=data
	root.add_child(map)
	return map

func run():
	var s=State.new_campaign()
	s.place_first_base(38,332)
	var m=s.defense_mission({"id":s.take_id(),"kind":"defense","country":"USA","base_id":s.bases[0].id,"lat":38,"lon":332})
	m.loadout={}
	m.crew[0].stats.merge({"psi_skill":100,"psi_strength":100,"tu":80},true)
	Engine.set_meta("tftd_mission",m)
	var map=build()
	var u=map.get_units()[0]
	var enemy=map.get_units().filter(func(x):return x.get_faction()==1)[0]
	var tile=u.get_grid_pos()
	var id=map.spawn_item(25,tile)
	print("MC ",map.get_item_types()[25]," ",map.inventory_move(u,id,2,0,0))
	for d in [Vector3i.DOWN,Vector3i.UP,Vector3i.RIGHT,Vector3i.LEFT]:
		var p=tile+d
		if not map.is_standable(p) or map.unit_at(p):continue
		map.debug_place_unit(enemy,p)
		map.unit_turn(u,p)
		if map.can_see(u,enemy):break
	print("Sight ",map.can_see(u,enemy)," ",u.get_tu())
	var tu=u.get_tu()
	assert(map.molecular_attack(u,enemy,false)==1 and enemy.get_faction()==0 and u.get_tu()==tu-25)
	u.set_meta("energy",0)
	u.set_meta("morale",0)
	var snap=map.tactical_snapshot()
	assert(not snap.is_empty())
	map.queue_free()
	await process_frame
	map=build(snap)
	assert(map.restored)
	u=map.get_units()[0]
	assert(u.get_meta("energy")==0 and u.get_meta("morale")==0)
	assert(map.get_units().any(func(x):return x.has_meta("original_side") and x.get_faction()==0))
	map.end_turn()
	assert(not map.get_units().any(func(x):return x.has_meta("original_side")))
	map.end_turn()
	assert(u.get_tu()==0 and u.get_meta("energy")>0)
	map.queue_free()
	Engine.remove_meta("tftd_mission")
	await process_frame
	print("CONTROL PASS")
	quit()
