extends SceneTree
const State=preload("res://geoscape/geo_state.gd")
const AI=preload("res://geoscape/alien_strategy.gd")
const Prod=preload("res://basescape/base_production.gd")
const Stages=preload("res://geoscape/stages.gd")
func _initialize():
	var s=State.new_campaign(2)
	s.place_first_base(38,332)
	var b=s.bases[0]
	var initial=AI.detection_chance(b)
	b.fac.append({"type":"M.C. Generator","days":1,"x":1,"y":1})
	assert(AI.detection_chance(b)==initial)
	b.fac.back().days=0
	assert(AI.detection_chance(b) in [initial/2,(initial+1)/2])
	var m=AI._order(s,AI.RETALIATION,AI._region(b),0,1)
	AI._launch_wave(s,m)
	var scout=s.find(s.usos,m.active)
	assert(not scout.assault)
	scout.lat=b.lat
	scout.lon=b.lon
	AI.search_for_base(s,m,scout,600)
	assert(m.base_id==-1)
	scout.leg=3
	scout.final=true
	m.wave=AI.Ocean.WAVES["RETALIATION"].size()
	for i in 500:
		AI.search_for_base(s,m,scout,1200+600*i)
		if m.base_id!=-1:break
	assert(m.base_id==b.id and not scout.final)
	AI.finish_wave(s,scout,1)
	AI._launch_wave(s,m)
	assert(s.usos.back().assault and s.usos.back().type=="Dreadnought")
	print("PASS generator, search and targeted assault")
	var item="Particle Disturbance Sensor"
	s.researched.append(item)
	assert(Prod.start(s,b,item)=="")
	var job=s.manufacture.back()
	job.infinite=true
	job.sell=true
	job.engineers=10
	job.hours_left=1
	var cash=s.funds
	var stock=b.stores.get(item,0)
	Prod.hour(s)
	assert(job.produced==1 and job.hours_left==211 and job in s.manufacture)
	assert(s.funds==cash+45600-34000 and b.stores.get(item,0)==stock)
	s=State.from_json(s.to_json())
	assert(s.manufacture.back().sell and s.manufacture.back().infinite)
	print("PASS continuous production, sales, overflow and save")
	for bank in ["GRUNGE","ALSHIP","A_BASE"]:
		var layouts={}
		for n in 200:
			var blocks=Stages.layout(bank,n)
			var filled={}
			for room in blocks:
				var size=2 if int(room[0].right(2))>=11 else 1
				for x in size:
					for y in size:
						var cell=Vector2i(room[1]+x,room[2]+y)
						assert(not filled.has(cell))
						filled[cell]=true
			assert(filled.size()==(16 if bank=="GRUNGE" else 36))
			layouts[str(blocks)]=true
		assert(layouts.size()>190)
		print("PASS ",bank," layouts ",layouts.size())
	var id=randi_range(1000000,2000000000)
	var file=State.iron_path(id)
	assert(not FileAccess.file_exists(file))
	s.strategy.ironman=id
	assert(not s.save("slot1") and s.checkpoint())
	s.funds=48812
	assert(s.checkpoint())
	var loaded=State.from_json(FileAccess.get_file_as_string(file))
	assert(loaded.funds==48812 and loaded.iron_slot()==id)
	DirAccess.remove_absolute(file)
	print("PASS Ironman checkpoint replacement and manual slot exclusion")
	quit()
