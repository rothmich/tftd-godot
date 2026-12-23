extends SceneTree
const State = preload("res://geoscape/geo_state.gd")
const Ops = preload("res://basescape/base_ops.gd")
const Strategy = preload("res://geoscape/alien_strategy.gd")
func _initialize(): run.call_deferred()

func run():
	var s=State.new_campaign(2)
	s.strategy.seed=12345
	assert(s.crafts.size()==3 and s.funds==6000000 and s.sites.is_empty() and s.usos.is_empty())
	assert(s.contribution()==6000000 and s.clock.paused and s.soldiers.size()==8)
	s.place_first_base(38,332)
	assert(s.missions.size()==2 and s.missions[0].race=="AQUATOID" and s.missions[0].region=="North Atlantic")
	assert(not s.clock.paused and s.funds==6000000 and s.crafts[2].lon==332)
	var b=s.bases[0]
	var c=s.crafts[0]
	assert(Ops.equipment_count(c)==39 and Ops.crew_space(c)==14)
	b.stores["Dart Clip"]=100
	var moved=Ops.load_craft(b,c,"Dart Clip",100)
	assert(moved==41 and Ops.equipment_count(c)==80)
	c.items["Dart Clip"]+=5
	var copy=State.from_json(s.to_json())
	assert(Ops.equipment_count(copy.crafts[0])==80)
	for item in c.items:
		assert(copy.bases[0].stores.get(item,0)+copy.crafts[0].items.get(item,0)==b.stores.get(item,0)+c.items[item])
	s=copy
	for i in 12:
		s.clock.seconds+=600
		s.move(600)
		Strategy.ocean_tick(s,s.clock.seconds)
	assert(s.usos.size()==1 and s.usos[0].type=="Survey Ship" and s.usos[0].race=="AQUATOID")
	print("First contact ",s.usos[0])
	var escort=s.crafts[1]
	escort.target={"kind":"uso","id":s.usos[0].id}
	escort.status="there"
	var setup=s.interception_for(s.usos[0].id,[escort])
	setup.depth=2
	var fight=preload("res://interception/fight.gd").new(setup)
	assert(fight.active_count()==1)
	print("Weapons ",setup.crafts[0].weapons)
	s.apply_interception({"uso_id":s.usos[0].id,"result":"crashed","score":50,"crafts":[{"id":escort.id,"damage":3,"ammo":[4,172]}]})
	assert(s.sites.size()==1 and s.usos.is_empty())
	for spec in [["TRITON",14],["HAMMER",12],["LEVIATH",26],["TRITON",10]]:
		var state=State.from_json(s.to_json())
		b=state.bases[0]
		c=state.crafts[0]
		c.type=spec[0]
		if spec[1]==10:
			b.stores["Coelacanth/Gas Cannon"]=1
			b.stores["HWP Solid Harpoon Bolts"]=30
			var added=Ops.load_vehicle(state,b,c,"Coelacanth/Gas Cannon",1)
			assert(added==1 and Ops.crew_space(c)==10)
		for j in 20:
			var recruit=Ops.new_soldier(state,b)
			Ops.toggle_crew(state,c,recruit)
		c.target={"kind":"site","id":state.sites[0].id}
		var mission=state.mission_for(c)
		assert(mission.squad==spec[1] and mission.crew.size()==spec[1])
		Engine.set_meta("tftd_mission",mission)
		var battle=load("res://scenes/battle.tscn").instantiate()
		root.add_child(battle)
		for j in 5: await process_frame
		var map=battle.get_node("TftdMapNode")
		var us=map.get_units().filter(func(v):return v.get_faction()==0)
		print("DEPLOY ",spec," got ",us.size()," first ",us[0].name," TU ",us[0].get_max_tu()," HP ",us[0].get_max_health())
		assert(us.size()==spec[1]+mission.vehicles.size())
		assert(us[0].get_max_tu()==mission.crew[0].stats.tu and us[0].get_max_health()==mission.crew[0].stats.health)
		assert(us[0].get_meta("soldier_id")==mission.crew[0].id)
		if spec[1]==10:
			var tank=us.filter(func(v):return v.get_type_key()=="TANK01")[0]
			assert(tank.get_meta("sws_ammo")==30)
			tank.set_meta("sws_ammo",24)
			var result=battle._mission_result(mission)
			result.outcome="won"
			state.apply_result(result)
			assert(c.vehicles.is_empty() and b.stores["Coelacanth/Gas Cannon"]==1)
			assert(b.stores["HWP Solid Harpoon Bolts"]==24)
		battle.queue_free()
		Engine.remove_meta("tftd_mission")
		for j in 6: await process_frame
	print("CAMPAIGN DEPLOYMENT PASS")
	quit()
