extends RefCounted
const Tables := preload("res://geoscape/alien_tables.gd")
const Clock := preload("res://geoscape/geo_clock.gd")
const MODELS := {"AQUATOID":"AQUA","GILLMAN":"GILLMAN","LOBSTERMAN":"LOBSTER","TASOTH":"TASOTHS",
	"CALCINITE":"CALCIN","DEEP":"DEEPONE","HALLUCINOID":"HALLUCIN","TENTACULAT":"TENTAC",
	"XARQUID":"XARQUID","BIODRONE":"BIODRON","TRISCENE":"TRISCEN"}
const RETALIATION := [14,13,12,10,8]

static func month_at(seconds: int) -> int:
	var date := Clock.calendar(seconds)
	return (int(date.year)-Clock.START_YEAR)*12+int(date.month)-1

static func race_for(objective: String, month: int, rng: RandomNumberGenerator) -> String:
	var options := {}
	for entry in Tables.RACES.get(objective,[]):
		if month<int(entry[0]): break
		options = entry[1]
	var total := 0
	for w in options.values(): total+=int(w)
	if total<1: return "AQUATOID"
	var draw := rng.randi_range(1,total)
	for race in options:
		draw-=int(options[race])
		if draw<=0: return str(race)
	return "AQUATOID"

static func deployment(site: Dictionary) -> String:
	if site.has("deployment"): return str(site.deployment)
	match site.get("kind","crash"):
		"terror": return "ISLAND_TERROR" if site.terrain=="ISLAND" else "PORT_TERROR"
		"colony": return "ALIEN_BASE_ASSAULT"
		"ship": return "CARGO_SHIP_P1" if site.terrain=="CARGO" else "CRUISE_SHIP_P1"
		"artifact": return "ARTIFACT_SITE_P1"
		"defense": return "BASE_DEFENSE"
	var vessel := str(site.get("uso_type","Survey Ship")).to_upper().replace(" ","_")
	return vessel if Tables.DEPLOY.has(vessel) else "SURVEY_SHIP"

static func roster(site: Dictionary, level: int, default_month: int) -> Array:
	var mission := deployment(site)
	var month := clampi(int(site.get("month",default_month)),0,Tables.LEVELS.size()-1)
	var race := str(Tables.FIXED.get(mission,site.get("race","AQUATOID"))).to_upper().replace(" ","_")
	if not Tables.MEMBERS.has(race): race="AQUATOID"
	if site.get("kind","") not in ["terror","ship","defense"] and int(site.get("depth",1))>0: race+="_UNDERWATER"
	var members: Array=Tables.MEMBERS[race]
	var rng := RandomNumberGenerator.new()
	rng.seed=int(site.get("crew_seed",site.get("crash_seed",site.get("id",1))))+70439
	var crew := []
	for group in Tables.DEPLOY[mission]:
		var lo := int(group[1])
		var hi := int(group[2])
		var count := lo if level<2 else (hi if level>=4 else lo+(hi-lo)/2)
		count+=rng.randi_range(0,int(group[3]))+rng.randi_range(0,int(group[4]))
		var role: String=members[group[0]]
		var kits: Array=group[6]
		for j in count:
			var tier: int=Tables.LEVELS[month][rng.randi_range(0,9)]
			var gear: Array=[] if kits.is_empty() else Tables.KITS[kits[mini(tier,kits.size()-1)]]
			var v:Array=preload("res://geoscape/mission_values.gd").UNITS.get(role,[10,30,0,50,60,50])
			crew.append({"mental":{"psi_strength":v[1],"psi_skill":v[2],"bravery":v[3],"stamina":v[4],"throwing":v[5]},"model":MODELS[role.get_slice("_",0)],"role":role,"stats":Tables.STATS[role],
				"items":gear,"tier":tier,"outside":rng.randi_range(1,100)<=int(group[5])})
	return crew

static func retaliation_due(s, month: int) -> bool:
	return month>=RETALIATION[clampi(int(s.difficulty),0,4)] or "The Ultimate Threat" in s.researched
