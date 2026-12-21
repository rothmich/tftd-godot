extends RefCounted
## Coordinates are offshore approach and objective pairs, in degrees east.
## Each patrol is assigned to one sponsor, including outside territorial waters.
const Math := preload("res://geoscape/geo_math.gd")
const Clock := preload("res://geoscape/geo_clock.gd")
const Rules := preload("res://basescape/base_rules.gd")
const Ops := preload("res://basescape/base_ops.gd")
const Progress := preload("res://geoscape/alien_progression.gd")
const HOUR := 3600
const ROUTES := {
	"USA":[10000,31,305,35,289], "Alaska":[8000,49,199,56,210],
	"EU Syndicate":[7000,40,333,46,350], "Arabian Bloc":[8000,12,64,20,61],
	"Egyptian Cartel":[9000,34,23,32,30], "Africa Corp":[6000,-22,1,-29,13],
	"Brazilian Union":[5000,-15,336,-21,323], "New Mexico":[7000,17,243,21,250],
	"Asian Coalition":[10000,6,77,12,85], "Scandinavia":[5000,68,353,65,5],
	"Neo Japan":[4000,32,154,35,142], "Free China":[5000,17,116,21,118],
	"Australasia":[2000,-26,166,-32,154], "Federal Korea":[3000,36,135,37,131],
	"Eurasia UC":[2000,77,41,71,35], "Icelandic Union":[4000,54,325,62,337]}
const PROBE := "Surveillance"
const RAID := "Resource raid"
const BLOCKADE := "Interdiction"
const TERROR := "Surface attack"
const PACT := "Infiltration"
const COLONY := "Colony construction"
const SUPPLY := "Colony supply"
# Each successive wave may be stopped independently. The final ship carries the objective.
const SHIPPING := "Shipping attack"
const ARTIFACT := "Artifact investigation"
const RETALIATION := "Retaliation"
const OBJECTIVES := {PROBE:"PROBE_MISSION",RAID:"RESOURCE_RAID",BLOCKADE:"INTERDICTION",PACT:"INFILTRATION",
	COLONY:"BASE",TERROR:"SURFACE_ATTACK",SHIPPING:"SHIP_ATTACK",ARTIFACT:"ARTIFACT",RETALIATION:"RETALIATION"}
const WAVES := {SHIPPING:["Heavy Cruiser"],ARTIFACT:["Cruiser"],RETALIATION:["Dreadnought"],PROBE:["Survey Ship"], RAID:["Escort","Cruiser"], BLOCKADE:["Hunter"],
	TERROR:["Escort","Heavy Cruiser"], PACT:["Survey Ship","Cruiser","Battleship"],
	COLONY:["Cruiser","Fleet Supply Cruiser"], SUPPLY:["Fleet Supply Cruiser"]}

static func ensure(s) -> void:
	if s.strategy.is_empty():
		s.strategy = {"seed":int(s.sites[0].get("crash_seed",12345)) if not s.sites.is_empty() else 12345,
			"next":int(s.clock.seconds/HOUR)+18,"serial":0,"countries":{},"research_start":s.research_points}
	for country in s.SPONSORS:
		if not s.strategy.countries.has(country):
			s.strategy.countries[country] = {"funds":s.SPONSORS[country]*1000,"xcom":0,"alien":0,"pact":false,"pending":false}
	# Migrate the original starter patrol without changing its id or saved position.
	for m in s.missions.duplicate():
		if m.has("country"): continue
		var found := false
		for u in s.usos:
			if u.get("mission",-1) != m.id: continue
			found = true
			m.merge({"country":"USA","kind":PROBE,"wave":1,"active":u.id,"next":0},true)
			u.merge({"detected":true,"country":"USA","deadline":int(s.clock.seconds/HOUR)+12,"final":true})
		if not found: s.missions.erase(m)
	# A legacy patrol or wreck gets a stable identity once, including across month changes.
	for m in s.missions:
		if not m.has("race"): m.race="AQUATOID"
		m.race=str(m.race).to_upper().replace(" ","_")
	for u in s.usos:
		if not u.has("race"):u.race=s.find(s.missions,int(u.get("mission",-1))).get("race","AQUATOID")
		if not u.has("month"):u.month=Progress.month_at(s.clock.seconds)
	for site in s.sites:
		if not site.has("month"):site.month=Progress.month_at(s.clock.seconds)
		if not site.has("race"):site.race="GILLMAN" if site.kind=="terror" else "AQUATOID"

static func random_for(s, salt: int) -> RandomNumberGenerator:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(s.strategy.seed) + 104729*salt
	return rng

static func nearest(lat: float, lon: float) -> String:
	var closest := ""
	var best := INF
	for k in ROUTES:
		var a: Array = ROUTES[k]
		var dist := Math.distance_nm(lat,lon,a[3],a[4])
		if dist < best:
			best = dist
			closest = k
	return closest

static func activity(s, k: String, points: int, enemy := false) -> void:
	ensure(s)
	var c: Dictionary = s.strategy.countries[k]
	if enemy: c.alien += points
	else: c.xcom += points

static func plan(s, kind: String, k: String, hour: int, colony := -1) -> Dictionary:
	var m := {"id":s.take_id(),"kind":kind,"country":k,"wave":0,"active":-1,"next":hour,"colony":colony}
	m.month=Progress.month_at(hour*HOUR)
	m.race=Progress.race_for(OBJECTIVES.get(kind,"PROBE_MISSION"),m.month,random_for(s,43700+int(m.id)))
	if kind==SUPPLY:m.race=s.find(s.sites,colony).get("race","AQUATOID")
	s.missions.append(m)
	return m

static func schedule(s, hour: int) -> void:
	var a: Dictionary = s.strategy
	if hour < a.next: return
	var n := int(a.serial)
	var rng := random_for(s,n+300)
	var pool := [PROBE,RAID,BLOCKADE,RAID]
	if hour >= 24*20: pool.append(COLONY)
	if Progress.month_at(hour*HOUR)>=1: pool.append(PACT)
	var kind: String = [RAID,TERROR,PROBE][n] if n < 3 else pool[rng.randi_range(0,pool.size()-1)]
	var eligible := []
	for k in ROUTES:
		if s.missions.any(func(m): return m.country==k): continue
		var c: Dictionary = a.countries[k]
		if kind==PACT and (c.pact or c.pending): continue
		if kind==COLONY and s.sites.any(func(site): return site.kind=="colony" and site.country==k): continue
		eligible.append(k)
	if not eligible.is_empty():
		var k: String = eligible[rng.randi_range(0,eligible.size()-1)]
		if n==0 and "EU Syndicate" in eligible: k="EU Syndicate"
		plan(s,kind,k,hour)
	a.serial += 1
	a.next = hour + maxi(34,rng.randi_range(72,108)-s.difficulty*7-mini(16,hour/1440*3))

static func launch(s, m: Dictionary, hour: int) -> void:
	var a: Array = ROUTES[m.country]
	var ships: Array = WAVES[m.kind]
	var id: int = s.take_id()
	var rng := random_for(s,id)
	var u := {"id":id,"type":ships[m.wave],"lat":float(a[1]),"lon":float(a[2]),"to_lat":float(a[3]),
		"to_lon":float(a[4]),"speed":rng.randi_range(500,900),"mission":m.id,"depth":rng.randi_range(1,3),
		"damage":0,"hits":[],"detected":false,"country":m.country,"deadline":hour+12,"final":m.wave==ships.size()-1}
	u.race=m.race
	u.month=Progress.month_at(hour*HOUR)
	if m.kind==RETALIATION:
		var b:Dictionary=s.find(s.bases,int(m.get("base_id",-1)))
		if not b.is_empty():
			u.to_lat=b.lat
			u.to_lon=b.lon
	s.usos.append(u)
	m.active = id
	m.wave += 1

static func report(s, events: Array, title: String, message: String, target := -1) -> void:
	s.add_log(title+" • "+message)
	events.append({"kind":"contact","title":title,"message":message,"target":target})

static func scan(s, u: Dictionary, hour: int) -> bool:
	var rng := random_for(s,hour*10000+int(u.id))
	for b in s.bases:
		if not b.has("fac"): Ops.ensure(s,b)
		var distance := Math.distance_nm(b.lat,b.lon,u.lat,u.lon)
		for f in b.fac:
			if f.days>0: continue
			var rule := Rules.facility(f.type)
			if distance>rule.get("radar",0): continue
			if rng.randi_range(1,100) <= rule.get("radar_chance",0): return true
	return false

static func recall(s, kind: String, id: int) -> void:
	for c in s.crafts:
		if c.target.get("kind","")==kind and c.target.get("id",-1)==id:
			c.target={}
			c.status="back"

static func finish_wave(s, u: Dictionary, hour: int) -> void:
	recall(s,"uso",u.id)
	var m: Dictionary = s.find(s.missions,int(u.get("mission",-1)))
	if m.is_empty(): return
	if u.get("final",true): s.missions.erase(m)
	else:
		m.active = -1
		m.next = hour+8

static func complete(s, u: Dictionary, m: Dictionary, hour: int, events: Array) -> void:
	var k: String = m.country
	var points := 0 if m.kind==PROBE else 10
	if u.final:
		match m.kind:
			RAID: points=50
			BLOCKADE: points=30
			PACT:
				points=0
				s.strategy.countries[k].pending=true
				report(s,events,"Alien infiltration",k+" will leave the funding council at month end.")
			TERROR,COLONY,SHIPPING,ARTIFACT,RETALIATION:
				objective_site(s,m,u,hour,events)
				points=50 if m.kind==COLONY else 10
			SUPPLY: points=50
	activity(s,k,points,true)
	if u.detected and not points: s.add_log("%s • %s left sonar range." % [k,u.type])
	if points: s.add_log("%s • %s • Alien activity +%d" % [k,m.kind,points])
	s.usos.erase(u)
	finish_wave(s,u,hour)

# Resolve the arrival prompt first if travel and expiry land on the same tick.
# Waiting over a site must not suspend the deadline indefinitely.
static func just_arrived(s, id: int, hour: int) -> bool:
	return s.crafts.any(func(c): return c.status=="there" and c.target.get("id",-1)==id and c.get("arrival_time",-1)==hour*HOUR)

# Process the calendar once per campaign month even when the clock advances a day at a time.
static func monthly(s, hour: int, events: Array) -> void:
	var a: Dictionary=s.strategy
	var month := Progress.month_at(hour*HOUR)
	if month<=int(a.get("last_month",0)): return
	a.last_month=month
	var rng:=random_for(s,720000+month)
	# OpenXcom missionScripts: an artifact preempts shipping, which preempts port terror.
	var kind:=TERROR
	if month>=6 and int(a.get("artifacts",0))<12 and rng.randi_range(1,100)<=50:
		kind=ARTIFACT
		a.artifacts=int(a.get("artifacts",0))+1
	elif month>=3 and rng.randi_range(1,100)<=60:
		kind=SHIPPING
	var recent: Array=a.get("recent_"+kind,[])
	var options:=ROUTES.keys().filter(func(k):return k not in recent)
	var country:String=options[rng.randi_range(0,options.size()-1)]
	recent.append(country)
	if recent.size()>(12 if kind==ARTIFACT else 5):recent.pop_front()
	a["recent_"+kind]=recent
	plan(s,kind,country,hour+rng.randi_range(3,72))
	plan(s,PROBE,ROUTES.keys()[rng.randi_range(0,ROUTES.size()-1)],hour+24)
	if month>=6:
		plan(s,BLOCKADE,ROUTES.keys()[rng.randi_range(0,ROUTES.size()-1)],hour+72)
	if Progress.retaliation_due(s,month) and not s.bases.is_empty():
		var base:Dictionary=s.bases[rng.randi_range(0,s.bases.size()-1)]
		var retaliation:=plan(s,RETALIATION,nearest(base.lat,base.lon),hour+3)
		retaliation.base_id=base.id

static func objective_site(s, m:Dictionary, u:Dictionary, hour:int, events:Array) -> void:
	var rng:=random_for(s,int(m.id)+7810)
	var site:Dictionary={"id":s.take_id(),"country":m.country,"lat":u.lat,"lon":u.lon,
		"race":m.race,"month":Progress.month_at(hour*HOUR),"crew_seed":int(s.strategy.seed)+int(m.id),
		"kind":"terror","terrain":"PORT" if m.id%2 else "ISLAND","depth":0,"expires":(hour+36)*HOUR}
	var title:="Surface attack"
	var message:=str(m.country)+" needs help within 36 hours."
	match m.kind:
		COLONY:
			site.merge({"kind":"colony","terrain":"ATLAN","depth":2,"expires":0,"supply":hour+120},true)
			title="Alien colony"
			message=str(m.country)+" • Destroy the colony to stop resupply."
		SHIPPING,ARTIFACT:
			var hours:=rng.randi_range(4,10)
			site.expires=(hour+hours)*HOUR
			if m.kind==ARTIFACT:
				site.merge({"kind":"artifact","terrain":"ALART","depth":2},true)
				title="Artifact site"
			else:
				site.kind="ship"
				site.terrain="CARGO" if rng.randi_range(0,1)==0 else "LINERT"
				title="Cargo ship attack" if site.terrain=="CARGO" else "Cruise liner attack"
			message="%s • Respond within %d hours." % [m.country,hours]
		RETALIATION:
			var base:Dictionary=s.find(s.bases,int(m.get("base_id",-1)))
			if base.is_empty():return
			site.merge({"kind":"defense","terrain":"XBASES","base_id":base.id,"lat":base.lat,"lon":base.lon,"expires":(hour+6)*HOUR},true)
			title="Base under attack"
			message="%s • Defend the base within 6 hours." % base.name
	s.sites.append(site)
	report(s,events,title,message,site.id)



static func hour_step(s, hour: int) -> Array:
	ensure(s)
	var events := []
	for site in s.sites.duplicate():
		if site.kind=="colony" and hour>=site.supply:
			plan(s,SUPPLY,site.country,hour,site.id)
			site.supply=hour+120
		if site.get("expires",0)<=0 or hour*HOUR<site.expires: continue
		if just_arrived(s,site.id,hour): continue
		recall(s,"site",site.id)
		s.sites.erase(site)
		if site.kind in ["terror","artifact","ship","defense"]:
			activity(s,site.country,200,true)
			report(s,events,{"ship":"Ship lost","artifact":"Artifact site lost","defense":"Base overrun"}.get(site.kind,"Surface attack unanswered"),site.country+" • Alien activity +200")
		else: s.add_log("Wreck %d is no longer accessible." % site.id)
	monthly(s,hour,events)
	schedule(s,hour)
	for m in s.missions.duplicate():
		if m.active==-1 and hour>=m.next: launch(s,m,hour)
		var u: Dictionary = s.find(s.usos,m.active)
		if u.is_empty(): continue
		if hour>=u.deadline:
			if just_arrived(s,u.id,hour): continue
			complete(s,u,m,hour,events)
		elif not u.detected and scan(s,u,hour):
			u.detected=true
			report(s,events,"Sonar contact",u.type+" • "+u.country+" • "+m.kind,u.id)
	return events

static func intercepted(s, u: Dictionary, points: int) -> void:
	ensure(s)
	activity(s,u.get("country",nearest(u.lat,u.lon)),maxi(0,points))
	finish_wave(s,u,int(s.clock.seconds/HOUR))

static func battle(s, site: Dictionary, won: bool, lost: int) -> void:
	var k: String = site.get("country",nearest(site.lat,site.lon))
	var points := 250 if site.kind=="colony" else 180 if site.kind in ["terror","artifact","ship","defense"] else 75
	if won:
		activity(s,k,points)
		s.score+=points
		if site.kind=="colony":
			for m in s.missions.duplicate():
				if m.get("colony",-1)!=site.id: continue
				var u: Dictionary = s.find(s.usos,m.active)
				if not u.is_empty():
					recall(s,"uso",u.id)
					s.usos.erase(u)
				s.missions.erase(m)
	else:
		activity(s,k,200 if site.kind in ["terror","artifact","ship","defense"] else 50,true)
		if site.kind=="colony": s.sites.append(site)
	if lost>0: activity(s,k,lost*10,true)
	s.add_log("%s • %s • %d points, %d casualties" % [k,site.kind,points if won else 0,lost])

static func totals(s) -> Dictionary:
	ensure(s)
	var xcom := maxi(0,s.research_points-int(s.strategy.research_start))
	var alien := 0
	for c in s.strategy.countries.values():
		xcom+=int(c.xcom)
		alien+=int(c.alien)
	return {"xcom":xcom,"alien":alien,"rating":xcom-alien}

static func settle(s, row: Dictionary, at: int) -> void:
	var rng := random_for(s,at/HOUR+800000)
	var total := totals(s)
	var changes := {}
	var adjustment := 0
	for k in s.SPONSORS:
		var c: Dictionary = s.strategy.countries[k]
		var old := int(c.funds)
		var good := int(total.xcom)/10 + int(c.xcom)
		var bad := int(total.alien)/20 + int(c.alien)
		var step := (old/1000*rng.randi_range(5,20)/100)*1000
		if c.pending:
			c.pact=true
			c.pending=false
			c.alien+=150
		if c.pact: c.funds=0
		elif good>bad+30 and rng.randi_range(0,good)>bad: c.funds=mini(old+step,int(ROUTES[k][0])*1000)
		elif bad>good+30 and rng.randi_range(0,bad)>good: c.funds=maxi(0,old-step)
		changes[k]={"xcom":c.xcom,"alien":c.alien,"funds":c.funds,"delta":c.funds-old,"pact":c.pact}
		adjustment+=int(c.funds)-old
	row.merge(totals(s),true)
	row.countries=changes
	row.change=adjustment
	row.next_income=row.income+adjustment
	for c in s.strategy.countries.values():
		c.xcom=0
		c.alien=0
	s.strategy.research_start=s.research_points
