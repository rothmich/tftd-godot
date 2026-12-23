extends SceneTree
const State=preload("res://geoscape/geo_state.gd")
const Records=preload("res://scripts/tactical_records.gd")
func _initialize():run.call_deferred()
func run():
	var s=State.new_campaign(2)
	s.place_first_base(38,332)
	var c=s.crafts[0]
	c.type="LEVIATH"
	c.vehicles=["Coelacanth/Gas Cannon"]
	s.researched.append("T'leth, the Alien's City")
	var mission=s.start_final(c)
	Engine.set_meta("tftd_geo_state",s)
	Engine.set_meta("tftd_mission",mission)
	var battle=load("res://scenes/battle.tscn").instantiate()
	root.add_child(battle)
	current_scene=battle
	for i in 5:await process_frame
	var u=battle._map.get_units()[0]
	var weapon=battle._map.get_unit_items(u)
	assert(not weapon.is_empty())
	var tank=battle._map.get_units().filter(func(v):return v.get_type_key()=="TANK01")[0]
	tank.set_meta("sws_ammo",11)
	u.set_meta("energy",13)
	u.add_wounds(2,1)
	var slot=1000000+Time.get_ticks_usec()
	assert(not FileAccess.file_exists(Records.path(slot)))
	assert(Records.save(battle,slot)=="")
	Engine.set_meta("tftd_mission",{"deployment":"BASE_DEFENSE","base_modules":[]})
	assert(Records.load_slot(self,slot))
	DirAccess.remove_absolute(ProjectSettings.globalize_path(Records.path(slot)))
	for i in 6:await process_frame
	battle=current_scene
	assert(battle._map.restored and battle._map.terrain=="ALSHIP")
	u=battle._map.get_units()[0]
	assert(u.get_meta("energy")==13 and u.get_wounds(2)==1)
	var plan=battle.Stages.advance(mission,battle._mission_result(mission),battle._map)
	assert(plan.vehicle_ammo==[11] and plan.prior.vehicle_returns[0].rounds==11)
	assert(plan.crew.size()==8 and plan.crew[0].energy==13 and plan.crew[0].wounds[2]==1)
	Engine.set_meta("tftd_mission",plan)
	change_scene_to_file("res://scenes/battle.tscn")
	for i in 8:await process_frame
	assert(current_scene._map.terrain=="LEVEL")
	u=current_scene._map.get_units()[0]
	assert(u.get_meta("energy")==13 and u.get_total_wounds()==1)
	tank=current_scene._map.get_units().filter(func(v):return v.get_type_key()=="TANK01")[0]
	assert(tank.get_meta("sws_ammo")==11)
	var after=current_scene._map.get_unit_items(u)
	assert(after.size()==weapon.size())
	for i in after.size():
		for k in ["type","clip_type","container","x","y","rounds","clip_rounds"]:
			assert(after[i][k]==weapon[i][k])
	print("HANDOFF PASS")
	Engine.remove_meta("tftd_geo_state")
	Engine.remove_meta("tftd_mission")
	quit()
