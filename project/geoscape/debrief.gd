extends RefCounted
const Values=preload("res://geoscape/mission_values.gd")

static func tally(m:Dictionary,result:Dictionary,units:Array)->Dictionary:
	var total:Dictionary=m.get("prior",{}).get("report",{"saved":0,"dead":0,"kills":0,"live":0,"points":0}).duplicate()
	var won=result.outcome=="won"
	for u in units:
		var side=int(u.get_meta("original_side",u.get_faction()))
		if side==2:
			if u.is_alive() and won:
				total.saved+=1
				total.points+=30
			else:
				total.dead+=1
				total.points-=60 if u.get_meta("killed_by",1)==0 else 30
		elif side==1 and not u.is_alive():
			var value:int=Values.UNITS.get(u.get_meta("alien_role",""),[10])[0]
			if u.has_meta("captured"):
				if won:
					total.live+=1
					total.points+=2*value
			elif u.get_meta("killed_by",-1)==0:
				total.kills+=1
				total.points+=value
		elif side==0:
			if u.has_meta("soldier_id") and u.get_meta("soldier_id") in result.lost_ids:total.points-=20
			elif u.get_type_key().begins_with("TANK01") and not u.is_alive():total.points-=20
	if won:
		for item in result.salvage:
			var id:String=str(item).to_upper().replace(" ","").replace("-","").replace(".","")
			var count=int(result.salvage[item])
			if item=="Zrbite":count=ceili(count/50.0)
			total.points+=count*int(Values.RECOVERY.get(id,0))
	match m.get("deployment",""):
		"ARTIFACT_SITE_P1","ARTIFACT_SITE_P2":
			if not won:total.points-=750
			elif m.deployment=="ARTIFACT_SITE_P2":total.points+=750
		"ALIEN_COLONY_P2":
			if won:total.points+=500
	return total
