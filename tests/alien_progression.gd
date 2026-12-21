extends SceneTree
const Geo=preload("res://geoscape/geo_state.gd")
const Strategy=preload("res://geoscape/alien_strategy.gd")
const P=preload("res://geoscape/alien_progression.gd")
var failures:=0
func check(ok,desc):
	if not ok:
		failures+=1
		print("FAIL ",desc)
func _initialize():run.call_deferred()

func run():
	for level in 5:
		var s=Geo.new_game(level)
		var start=P.RETALIATION[level]
		check(not P.retaliation_due(s,start-1) and P.retaliation_due(s,start),"retaliation gate")
		s.researched.append("The Ultimate Threat")
		check(P.retaliation_due(s,0),"research override")
		var rng=RandomNumberGenerator.new()
		rng.seed=456
		check(P.race_for("SURFACE_ATTACK",0,rng)=="GILLMAN","January port")
		for name in P.Tables.DEPLOY:
			for month in [0,3,6,9,26]:
				var site={"deployment":name,"month":month,"race":"MIXED_CREW","depth":1,"id":174}
				var crew=P.roster(site,level,0)
				check(crew.size()>0,name)
				if month>=9:check(crew.all(func(a):return a.tier==2),"late equipment")
				if name=="SURVEY_SHIP":check(crew.size()==1,"survey size")
				if name=="ESCORT":check(crew.size()>=[3,3,4,4,6][level] and crew.size()<=[6,6,7,7,9][level],"escort size")
		var m=Strategy.plan(s,Strategy.RAID,"USA",20)
		Strategy.launch(s,m,20)
		var sub=s.usos.back()
		s.apply_interception({"uso_id":sub.id,"result":"crashed","score":12})
		var wreck=s.sites.back()
		check(wreck.race==m.race,"race propagated")
		s.crafts[0].target={"kind":"site","id":wreck.id}
		var reload=Geo.from_json(s.to_json())
		check(reload.mission_for(reload.crafts[0]).alien_roster==s.mission_for(s.crafts[0]).alien_roster,"persistent crew")
	print("TABLES CHECKED")
	for fixture in [["crash","CORAL","AQUATOID",0,0,"Survey Ship"],["terror","PORT","GILLMAN",0,0,""],
			["crash","VOLC","LOBSTERMAN",9,4,"Battleship"],["ship","CARGO","MIXED_CREW",4,2,""],
			["defense","XBASES","TASOTH",10,4,""],["artifact","ALART","MIXED_CREW",7,3,""],
			["colony","ENTRY","LOBSTERMAN",9,4,""]]:
		var s=Geo.new_game(fixture[4])
		var site=s.sites[0]
		site.merge({"kind":fixture[0],"terrain":fixture[1],"race":fixture[2],"month":fixture[3],
			"depth":0 if fixture[0] in ["defense","ship","terror"] else 1,"uso_type":fixture[5],"base_id":s.bases[0].id,"crash_seed":381},true)
		s.crafts[0].target={"kind":"site","id":site.id}
		var mission=s.defense_mission(site) if fixture[0]=="defense" else s.mission_for(s.crafts[0])
		mission.seed=1103
		mission.crash_seed=0 # audit equipment before casualty rolls
		var roster=mission.alien_roster
		Engine.set_meta("tftd_mission",mission)
		var scene=load("res://scenes/battle.tscn").instantiate()
		var map=scene.get_node("TftdMapNode")
		scene.remove_child(map)
		scene.free()
		root.add_child(map)
		if fixture[0]=="colony":
			check(map.get_map_cols()==60 and map.get_map_rows()==60 and map.get_level_count()==4,"colony surface")
			for part in range(2,164):
				check(map.get_part_info(part).get("modelled",false),"upper colony model %d"%part)
		var enemies=map.get_units().filter(func(u):return u.get_faction()==1)
		print("DEPLOY ",mission.deployment," ",enemies.size(),"/",roster.size()," on ",map.terrain)
		check(enemies.size()==roster.size(),fixture)
		check(map.get_units().filter(func(u):return u.get_faction()==0).size()==mission.squad,"squad size")
		var civilians=map.get_units().filter(func(u):return u.get_faction()==2)
		check(civilians.size()==(16 if fixture[0] in ["terror","ship"] else 0),"civilians")
		for j in mini(enemies.size(),roster.size()):
			var enemy=enemies[j]
			var row=roster[j]
			check(enemy.get_type_key()==row.model and enemy.get_max_health()==row.stats[1],row.role)
			if row.items.is_empty() or row.role.ends_with("TERRORIST"):continue
			var contents=[]
			for it in map.get_unit_items(enemy):
				contents.append(it.type)
				if it.clip_type>=0:contents.append(it.clip_type)
			contents.sort()
			var expected=row.items.duplicate()
			expected.sort()
			check(contents==expected,[row.role,contents,expected])
		if fixture[0]=="crash" and fixture[5]=="Survey Ship":
			var prisoner=enemies[0]
			map.explode_at(prisoner.get_grid_pos(),255,5)
			check(prisoner.has_meta("captured"),"stun capture")
		await process_frame
		await process_frame
		map.queue_free()
		Engine.remove_meta("tftd_mission")
		await process_frame
	print("FAILURES ",failures)
	quit(failures)
