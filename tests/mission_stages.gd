extends SceneTree
const Stages=preload("res://geoscape/stages.gd")
func _initialize(): run.call_deferred()
func run():
	for stage in Stages.BANK:
		var mission={"deployment":stage,"terrain":Stages.BANK[stage],"difficulty":1,"month":8,"seed":35,"squad":2,"crew":[{"id":5,"current_health":12,"stats":{"health":30}},{"id":8}],"loadout":{"Dart Gun":2,"Dart Clip":4},"depth":0 if "SHIP" in stage else 3}
		mission.remaining_rounds=[[1,3],[1,4],[1,2],[1,1]]
		mission.alien_roster=Stages.Progress.roster(mission,1,8)
		Engine.set_meta("tftd_mission",mission)
		var battle=load("res://scenes/battle.tscn").instantiate()
		root.add_child(battle)
		for i in 6:await process_frame
		var map=battle.get_node("TftdMapNode")
		var own=map.get_units().filter(func(u):return u.get_faction()==0)
		var enemy=map.get_units().filter(func(u):return u.get_faction()==1)
		print("STAGE ",stage," ",own.size()," ",enemy.size(),"/",mission.alien_roster.size())
		assert(own.size()==2 and own[0].get_health()==12 and not enemy.is_empty())
		print("OBJECTIVES ",stage," ",map.objective_count(3)," ",map.objective_count(14)," ",map.objective_count(13))
		if stage=="TLETH_P3":assert(map.objective_count(14)==8)
		if stage in ["ARTIFACT_SITE_P2","ALIEN_COLONY_P2"]:assert(map.objective_count(3)==1)
		if "SHIP" in stage:
			var result=battle._mission_result(mission)
			assert(result.report.dead==16)
			print("CIVILIANS ",result.report)
		if stage=="TLETH_P1":
			var result=battle._mission_result(mission)
			var next=Stages.advance(mission,result,map)
			print("ROUNDS ",next.remaining_rounds)
			var rounds=next.remaining_rounds.duplicate()
			for gear in next.stage_inventory.values():
				for item in gear:
					if item.clip_type>=0:rounds.append([item.clip_type,item.clip_rounds])
					if item.type==1:rounds.append([item.type,item.rounds])
			assert(next.crew[0].current_health==12 and [1,3] in rounds and rounds.size()==4)
		var goal=battle._objective()
		if goal:
			var targets=[]
			for z in map.get_level_count():
				for y in map.get_map_rows():
					for x in map.get_map_cols():
						var tile=Vector3i(x,y,z)
						var p=map.get_tile_parts_xyz(tile)
						if p.y and map.get_part_info(p.y).get("special",0)==goal:targets.append(tile)
			for t in targets:map.explode_at(t,200,2)
			print("AFTER BLAST ",stage," ",targets.size()," remaining ",map.objective_count(goal))
			assert(map.objective_count(goal)==0 and battle._mission_result(mission).outcome=="won")
		battle.queue_free()
		await process_frame
	Engine.remove_meta("tftd_mission")
	print("STAGES PASS")
	quit()
