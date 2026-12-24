extends RefCounted
## The score page and the Geoscape consume this same ledger.
const Values = preload("res://geoscape/mission_values.gd")
const Career = preload("res://basescape/career.gd")
const COMPONENTS = ["Zrbite","Ion-Beam Accelerators","Magnetic Navigation","Alien Sub Construction",
	"Alien Cryogenics","Alien Cloning","Alien Learning Arrays","Alien Implanter","Examination Room",
	"Aqua Plastics","Alien Reanimation Zone"]
const ROLES = {"AQUA":"AQUATOID_SOLDIER","TASOTHS":"TASOTH_SOLDIER","GILLMAN":"GILLMAN_SOLDIER",
	"LOBSTER":"LOBSTERMAN_SOLDIER","DEEPONE":"DEEP_ONE_TERRORIST","BIODRON":"BIODRONE_TERRORIST",
	"CALCIN":"CALCINITE_TERRORIST","TENTAC":"TENTACULAT_TERRORIST","HALLUCIN":"HALLUCINOID_TERRORIST",
	"XARQUID":"XARQUID_TERRORIST","TRISCEN":"TRISCENE_TERRORIST","ZOMBIE":"ZOMBIE"}
const ORDER = ["Aliens killed","Alien corpses recovered","Live aliens recovered","Alien artifacts recovered",
	"Civilians killed by aliens","Civilians killed by X-COM","Civilians saved","X-COM operatives killed",
	"X-COM operatives missing in action","X-COM weapons platforms destroyed","X-COM weapons platforms lost"]

static func rating(points:int) -> String:
	if points <= -200: return "Terrible"
	if points <= 0: return "Poor"
	if points <= 200: return "OK"
	if points <= 500: return "Good"
	return "Excellent"

static func _add(total:Dictionary, label:String, qty:int, points:int) -> void:
	if not total.rows.has(label): total.rows[label] = {"qty":0,"points":0}
	total.rows[label].qty += qty
	total.rows[label].points += points
	total.points += points

static func captive_name(role:String) -> String:
	return role.capitalize().replace("Gillman","Gill Man").replace("Lobsterman","Lobster Man").replace("Biodrone","Bio-drone")

static func _loss_value(person:Dictionary) -> int:
	var bonus:int = {"Ensign":1,"Lieutenant":3,"Commander":6,"Captain":10}.get(person.get("rank",""),0)
	return 20 + int(person.get("missions",0)) + bonus

static func tally(m:Dictionary, result:Dictionary, units:Array, state=null) -> Dictionary:
	var known:Array = state.researched if state!=null else []
	var manifest:Array = state.soldiers if state!=null else m.get("crew",[])
	var values := {}
	for person in manifest: values[person.id] = _loss_value(person)
	var total:Dictionary = m.get("prior",{}).get("report",{"saved":0,"dead":0,"kills":0,"live":0,"points":0}).duplicate(true)
	if not total.has("rows"):
		total.rows = {}
		if total.points: total.rows["Previous stage"] = {"qty":1,"points":total.points}
	var won:bool = result.outcome == "won"
	var lost_platforms:Array = result.get("lost_vehicles",[]).duplicate()
	for u in units:
		var side := int(u.get_meta("original_side",u.get_faction()))
		if side == 2:
			if u.is_alive() and won:
				total.saved += 1
				_add(total,"Civilians saved",1,30)
			else:
				total.dead += 1
				var friendly:bool = u.get_meta("killed_by",1)==0
				_add(total,"Civilians killed by X-COM" if friendly else "Civilians killed by aliens",1,-50 if friendly else -30)
		elif side == 1 and not u.is_conscious():
			var role = u.get_meta("alien_role",ROLES.get(u.get_type_key(),""))
			var value:int = Values.UNITS.get(role,[10])[0]
			if u.has_meta("captured"):
				if won and not result.get("crossing",false):
					total.live += 1
					_add(total,"Live aliens recovered",1,10 if captive_name(role) in known else 2*value)
			elif u.get_meta("killed_by",-1)==0:
				total.kills += 1
				_add(total,"Aliens killed",1,value)
		elif side == 0:
			if u.get_type_key().begins_with("TANK01"):
				if not u.is_alive():
					_add(total,"X-COM weapons platforms destroyed",1,-20)
					lost_platforms.erase(u.get_type_key())
			elif not u.is_alive() or u.get_meta("soldier_id",-1) in result.lost_ids:
				var cost:int = values.get(u.get_meta("soldier_id",-1),20)
				_add(total,"X-COM operatives missing in action" if u.is_alive() else "X-COM operatives killed",1,-cost)
	if not lost_platforms.is_empty():
		_add(total,"X-COM weapons platforms lost",lost_platforms.size(),-20*lost_platforms.size())
	if won:
		for item in result.salvage:
			var id := str(item).to_upper().replace(" ","").replace("-","").replace(".","")
			var count := int(result.salvage[item])
			var points := int(Values.RECOVERY.get(id,0))
			if count <= 0 or points == 0: continue
			var label:String = item if item in COMPONENTS else ("Alien corpses recovered" if id.ends_with("CORPSE") else "Alien artifacts recovered")
			if label=="Alien artifacts recovered" and item in known: continue
			_add(total,label,count,points*(ceili(count/50.0) if item=="Zrbite" else count))
	match m.get("deployment",""):
		"ARTIFACT_SITE_P1","ARTIFACT_SITE_P2":
			if not won: _add(total,"Artifact site objective failed",1,-750)
			elif m.deployment=="ARTIFACT_SITE_P2": _add(total,"Artifact site destroyed",1,750)
		"ALIEN_COLONY_P2":
			if won: _add(total,"Alien colony destroyed",1,500)
	total.rating = rating(total.points)
	return total

# Mirror the campaign participant order so the seeded roll and promotion
# quotas agree with apply_result. No live soldier or campaign state is edited.
static func personnel(m:Dictionary, result:Dictionary, state, interim:bool) -> Array:
	var roster:Array = []
	var participants:Array = []
	var strategy := {}
	var site_id:int = result.site_id
	if state != null and not state.find(state.sites,site_id).is_empty():
		var site:Dictionary = state.find(state.sites,site_id)
		strategy = state.strategy
		roster = state.soldiers.duplicate(true)
		var defenders := []
		if site.kind=="defense":
			for person in state.defenders(site.base_id): defenders.append(person.id)
		for person in roster:
			if person.dead: continue
			if (person.id in defenders if site.kind=="defense" else person.craft==result.craft_id):
				participants.append(person)
	else:
		roster = m.get("crew",[]).duplicate(true)
		participants = roster
		strategy = {"seed":m.get("seed",0)}
	var before := {}
	for person in participants:
		person.merge({"name":"Aquanaut %s"%person.id,"kills":0,"missions":0,"dead":false,"rank":"Seaman","stats":{},"craft":-1})
		before[person.id] = person.duplicate(true)
		person.dead = person.id in result.lost_ids
	if not interim:
		Career.finish({"soldiers":roster,"strategy":strategy},participants,result.service,site_id)
	var rows := []
	for person in participants:
		var record:Dictionary = result.service.get(str(person.id),{})
		if record.is_empty(): continue
		var old:Dictionary = before[person.id]
		var condition:String = "Fit"
		if person.dead: condition = "Killed" if record.get("killed",false) else "Missing"
		elif interim: condition = "Advancing"
		elif person.get("recovery_days",0)>0: condition = "Wounded · %d d"%person.recovery_days
		var row := {"name":old.name,"rank":person.rank,"promoted":old.rank!=person.rank,
			"before":old.stats,"after":person.stats,"status":condition,"kills":int(record.get("kills",0)),
			"injury":int(record.get("injury",0)),"dead":person.dead}
		rows.append(row)
	return rows
