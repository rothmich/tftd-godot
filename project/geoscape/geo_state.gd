extends RefCounted
## JSON-safe campaign state. Strategy data is initialized for older saves on load.
const Progress := preload("res://geoscape/alien_progression.gd")
const Strategy := preload("res://geoscape/alien_strategy.gd")
var strategy: Dictionary = {}
var service_news := []

const GeoClock := preload("res://geoscape/geo_clock.gd")
const GeoMath := preload("res://geoscape/geo_math.gd")
const VERSION := 1
const SAVE_DIR := "user://saves"

## The craft X-COM flies: their battle map, top speed in knots and fuel (OpenXcom's xcom2 rules as a reference).
const Rules := preload("res://basescape/base_rules.gd")
const Ops := preload("res://basescape/base_ops.gd")
const CRAFT_TYPES := Rules.TRANSPORTS

# Shared with the visible globe. Never serialized with the campaign.
var sea_map: TftdGeoWorld
const CombatRules := preload("res://interception/rules.gd")

func over_water(u: Dictionary) -> bool:
	if sea_map == null:
		sea_map = TftdGeoWorld.new()
		sea_map.load(preload("res://basescape/ui_kit.gd").root())
	return sea_map.get_polygon_count() > 0 and sea_map.get_texture_at(u.lat, u.lon) >= 0

# All six xcom2 craftWeapons.rul mounts are underwaterOnly. Travel is unrestricted.
func engagement_block(c: Dictionary, u: Dictionary) -> String:
	if u.is_empty(): return "Contact lost."
	if c.get("weapons", []).is_empty(): return "No weapons aboard."
	var depth := int(u.get("depth", 2))
	if depth <= 0 or u.get("airborne", false) or not over_water(u):
		return "Unable to engage enemy when airborne."
	if depth > int(CombatRules.CRAFT.get(c.type, {}).get("max_depth", 0)):
		return "Unable to engage enemy at this depth."
	return ""

var clock := GeoClock.new()
const LEVELS := ["Beginner", "Experienced", "Veteran", "Genius", "Superhuman"]
# Baseline monthly contributions in thousands, standard TFTD countries.rul.
const SPONSORS := {"USA":600, "Alaska":230, "EU Syndicate":240, "Arabian Bloc":320,
	"Egyptian Cartel":250, "Africa Corp":160, "Brazilian Union":140, "New Mexico":245,
	"Asian Coalition":400, "Scandinavia":150, "Neo Japan":300, "Free China":280,
	"Australasia":180, "Federal Korea":310, "Eurasia UC":160, "Icelandic Union":110}
var history: Array = []
var recovery: Dictionary = {}
var containment_shortfall := 0
var research_points := 0
var funds := 0
var next_id := 1
var bases: Array = [] # {id, name, lat, lon, facilities: 6 rows of 6 facility names ("" empty), stores: {item: count}}
var crafts: Array = [] # {id, type, base, lat, lon, status: "home"|"out"|"back"|"there", fuel, target: {kind, id},
#   damage, weapons: [{type, ammo}] (an interceptor's launchers)}
var soldiers: Array = [] # {id, name, base, craft, rank, armour, stats: {...}, missions, kills, dead}
var usos: Array = [] # alien subs: {id, type, lat, lon, to_lat, to_lon, speed, mission, depth (1..4), damage, hits}
var missions: Array = [] # alien missions: {id, kind, race, region, stage}
var sites: Array = [] # where a battle can be fought: {id, kind: "crash"|"terror", lat, lon, terrain, uso_type, uso_hits}
var research: Array = [] # projects under way: {topic, base, scientists, left (scientist-days), cost} (basescape/base_research.gd)
var manufacture: Array = [] # {item, base, engineers, hours_left, produced, total} (basescape/base_production.gd)
var researched: Array = [] # the topics known, by name (basescape/tech_rules.gd)
var log_lines: Array = [] # what happened, newest last
var score := 0 # X-COM's score: subs brought down so far (interception/rules.gd score_for)
var difficulty := 0 # 0 Beginner .. 4 Superhuman (the interception's USO countdown and break-off timer)

func take_id() -> int:
	next_id += 1
	return next_id - 1

## A new game: one base in the North Atlantic with a Triton and eight aquanauts, a crashed alien sub to the
## south-east and a second one under way. Enough to try the whole round from the Geoscape into a battle and back.
# Existing development scenes use the seeded wreck fixture. The player menu
# enters through new_campaign and picks an ocean site before time starts.
static func new_campaign(level := 0) -> RefCounted:
	return new_game(level,true)

static func new_game(level := 0, campaign := false) -> RefCounted:
	var s = load("res://geoscape/geo_state.gd").new()
	s.difficulty = clampi(level,0,4)
	s.funds = 5000000
	# The starting base as the game lays it out (OpenXcom's xcom2 startingBase): a Sub Pen fills 2 x 2 cells.
	var facilities := []
	for r in 6:
		facilities.append(["", "", "", "", "", ""])
	for f in [["Air Lock", 2, 2], ["Living Quarters", 3, 2], ["General Stores", 2, 3], ["Laboratory", 3, 3],
			["Workshop", 4, 3], ["Standard Sonar", 1, 3]]:
		facilities[f[2]][f[1]] = f[0]
	for p in [[2, 0], [0, 4], [4, 4]]:
		for i in 4:
			facilities[p[1] + i / 2][p[0] + i % 2] = "Sub Pen"
	var base := {"id": s.take_id(), "name": "Atlantis", "lat": 38.0, "lon": 332.0, "facilities": facilities,
		"stores": {"Hydro-Jet Cannon": 1, "HJC-AP Shells": 6, "Gas Cannon": 1, "GC-AP Bolts": 6, "Dart Gun": 2,
			"Dart Clip": 8, "Jet Harpoon": 2, "Harpoon Clip": 8, "Torpedo Launcher": 1, "Small Torpedo": 4,
			"Magna-Blast Grenade": 5, "Dye Grenade": 5, "Ajax Launcher": 1, "Ajax Torpedoes": 25,
			"D.U.P. Head Launcher": 1, "D.U.P. Head Torpedoes": 10, "Craft Gas Cannon": 2, "Gas Cannon Rounds (x50)": 1},
		"scientists": 10, "engineers": 10}
	s.bases.append(base)
	var craft := {"id": s.take_id(), "type": "TRITON", "name": "Triton-1", "base": base.id, "lat": base.lat,
		"lon": base.lon, "status": "home", "fuel": CRAFT_TYPES.TRITON.fuel, "target": {}}
	s.crafts.append(craft)
	if campaign:
		s.clock.paused=true
		s.funds=6000000
		s.strategy={"classic":true,"placing":true,"seed":randi_range(1,2147483647),
			"countries":{},"serial":0,"next":0,"research_start":0,"last_month":-1}
		# startingBase.rul lists the embarked equipment separately from the stores.
		craft.items={"Magna-Blast Grenade":8,"GC-AP Bolts":2,"GC-HE Bolts":2,"Gas Cannon":1,
			"Dart Gun":3,"Dart Clip":5,"Jet Harpoon":6,"Harpoon Clip":12}
		for i in 8:
			var recruit:=Ops.new_soldier(s,base)
			recruit.craft=craft.id
		for i in 2:
			s.crafts.append({"id":s.take_id(),"type":"BARRACUDA","name":"Barracuda-%d" % (i+1),
				"base":base.id,"lat":base.lat,"lon":base.lon,"status":"home","fuel":800,"target":{},
				"items":{},"damage":0,"weapons":[{"type":"Ajax Launcher","ammo":6},{"type":"Craft Gas Cannon","ammo":200}]})
		Strategy.ensure(s)
		# Initial council grants are in thousands. Distribute the starting grant
		# over sponsors, keeping every share within its country cap.
		var rng:=Strategy.random_for(s,17)
		var remaining:=6000
		for k in SPONSORS:
			var amount:=rng.randi_range(SPONSORS[k],2*SPONSORS[k])
			s.strategy.countries[k].funds=amount*1000
			remaining-=amount
		while remaining!=0:
			for k in SPONSORS:
				if remaining==0:break
				s.strategy.countries[k].funds+=signi(remaining)*1000
				remaining-=signi(remaining)
		return s
	var names := ["Ana Ruiz", "Kenji Sato", "Mara Olsen", "Pierre Dubois", "Ingrid Berg", "Tomas Novak", "Ada Mensah",
		"Liam Byrne"]
	for i in names.size():
		s.soldiers.append({"id": s.take_id(), "name": names[i], "base": base.id, "craft": craft.id, "rank": "Seaman",
			"armour": "Diving Suit", "missions": 0, "kills": 0, "dead": false,
			"stats": {"tu": 50 + i % 4 * 3, "stamina": 45 + i, "health": 30 + i % 5, "bravery": 30 + i * 5 % 40,
				"reactions": 40 + i * 3, "firing": 45 + i * 4, "throwing": 50, "strength": 25 + i % 3 * 5,
				"melee": 40, "psi_strength": 30, "psi_skill": 0}})
	s.sites.append({"id": s.take_id(), "kind": "crash", "lat": 24.0, "lon": 330.0, "terrain": "CORAL",
		"uso_type": "Survey Ship", "uso_hits": [], "crash_seed": randi_range(1, 2147483647)})
	s.missions.append({"id": s.take_id(), "kind": "Alien Surveillance", "race": "Aquatoid", "region": "North Atlantic",
		"stage": 0})
	s.usos.append({"id": s.take_id(), "type": "Escort", "lat": 10.0, "lon": 320.0, "to_lat": 30.0, "to_lon": 300.0,
		"speed": 900, "mission": s.missions[0].id, "depth": 2, "damage": 0, "hits": []})
	# an interceptor to go after it: a Barracuda with an Ajax and a D.U.P. Head launcher, loaded
	s.crafts.append({"id": s.take_id(), "type": "BARRACUDA", "name": "Barracuda-1", "base": base.id, "lat": base.lat,
		"lon": base.lon, "status": "home", "fuel": CRAFT_TYPES.BARRACUDA.fuel, "target": {}, "items": {}, "damage": 0,
		"weapons": [{"type": "Ajax Launcher", "ammo": 6}, {"type": "D.U.P. Head Launcher", "ammo": 3}]})
	Strategy.ensure(s)
	s.add_log("Base Atlantis opened.")
	return s

func place_first_base(lat: float, lon: float) -> void:
	if not strategy.get("placing",false):return
	var b:Dictionary=bases[0]
	b.lat=lat
	b.lon=fposmod(lon,360.0)
	b.unnamed=true
	for sub in crafts:
		sub.lat=b.lat
		sub.lon=b.lon
	strategy.placing=false
	Ops.ensure(self,b)
	Strategy.monthly(self,clock.seconds/3600,[])
	clock.paused=false

func add_log(text: String) -> void:
	log_lines.append("%s  %s" % [clock.text(), text])
	if log_lines.size() > 50:
		log_lines.pop_front()

func find(list: Array, id: int) -> Dictionary:
	for x in list:
		if int(x.id) == id:
			return x
	return {}

## Whole numbers as integers all through, as JSON reads every number back as a float: so a game saved, loaded and
## saved again comes out the same.
static func plain(v: Variant) -> Variant:
	match typeof(v):
		TYPE_FLOAT:
			return int(v) if is_finite(v) and v == floorf(v) and absf(v) < 1e15 else v
		TYPE_ARRAY:
			return (v as Array).map(func(x): return plain(x))
		TYPE_DICTIONARY:
			var out := {}
			for k in v:
				out[k] = plain(v[k])
			return out
	return v

func to_dict() -> Dictionary:
	return plain({"version": VERSION, "strategy":strategy, "seconds": clock.seconds, "speed": clock.speed, "funds": funds, "next_id": next_id,
		"bases": bases, "crafts": crafts, "soldiers": soldiers, "usos": usos, "missions": missions, "sites": sites,
		"research": research, "manufacture": manufacture, "researched": researched, "log": log_lines, "score": score,
		"difficulty": difficulty, "history": history, "research_points": research_points, "recovery": recovery})

static func from_dict(d: Dictionary) -> RefCounted:
	d = plain(d)
	var s = load("res://geoscape/geo_state.gd").new()
	s.clock.seconds = int(d.get("seconds", GeoClock.START_SECONDS))
	s.clock.speed = int(d.get("speed", 0))
	s.funds = int(d.get("funds", 0))
	s.next_id = int(d.get("next_id", 1))
	for key in ["bases", "crafts", "soldiers", "usos", "missions", "sites", "research", "manufacture", "researched"]:
		s.set(key, (d.get(key, []) as Array).duplicate(true))
	s.log_lines = (d.get("log", []) as Array).duplicate()
	s.score = int(d.get("score", 0)) # saves from before the interception: none
	s.difficulty = clampi(int(d.get("difficulty", 0)), 0, 4)
	s.history = d.get("history", []).duplicate(true)
	s.recovery = d.get("recovery", {}).duplicate(true)
	s.research_points = int(d.get("research_points", 0))
	if not d.has("research_points"):
		var tech = load("res://basescape/tech_rules.gd")
		for topic in s.researched:
			s.research_points += int(tech.RESEARCH.get(topic, {}).get("points",0))
	s.set_meta("points",s.research_points)
	s.strategy=d.get("strategy",{}).duplicate(true)
	for sub in s.crafts:
		var home:Dictionary=s.find(s.bases,sub.base)
		if home.is_empty():continue
		Ops.normalize_manifest(home,sub)
		var members:=Ops.crew_of(s,sub)
		for extra in members.slice(Ops.crew_space(sub)):extra.craft=-1
	Strategy.ensure(s)
	return s

func to_json() -> String:
	return JSON.stringify(to_dict(), "\t")

static func from_json(text: String) -> RefCounted:
	var d = JSON.parse_string(text)
	return from_dict(d) if d is Dictionary else null

func iron_slot() -> int:
	return int(strategy.get("ironman",0))

static func iron_path(id:int) -> String:
	return SAVE_DIR+"/iron%d.run"%id

func checkpoint() -> bool:
	return save("iron" if iron_slot() else "auto")

func save(slot: String) -> bool:
	if iron_slot() and slot!="iron":return false
	DirAccess.make_dir_recursive_absolute(SAVE_DIR)
	var file:=iron_path(iron_slot()) if iron_slot() else "%s/%s.json" % [SAVE_DIR,slot]
	var f:=FileAccess.open(file+".tmp",FileAccess.WRITE)
	if not f:return false
	var text:=to_json()
	f.store_string(text)
	f.flush()
	f.close()
	if FileAccess.get_file_as_string(file+".tmp")!=text:return false
	return DirAccess.rename_absolute(file+".tmp",file)==OK

static func load_slot(slot: String) -> RefCounted:
	var path := "%s/%s.json" % [SAVE_DIR, slot]
	if not FileAccess.file_exists(path):
		return null
	return from_json(FileAccess.get_file_as_string(path))

## Moves every craft and alien sub on for `game_seconds`; returns the crafts that arrived where they were going.
func move(game_seconds: int) -> Array:
	var arrived := []
	var hours := game_seconds / 3600.0
	# The subs first, so that a craft chasing one closes on where it is now.
	for u in usos:
		if u.has("route"):
			Strategy.navigate(u,game_seconds)
			continue
		var p: Vector2 = GeoMath.move_toward(u.lat, u.lon, u.to_lat, u.to_lon, u.speed * hours)
		u.lat = p.x
		u.lon = p.y
		if GeoMath.distance_nm(u.lat, u.lon, u.to_lat, u.to_lon) < 1.0 and not u.has("deadline"): # legacy sandbox patrol
			u.to_lat = clampf(u.lat + (20.0 if u.lat < 20.0 else -20.0), -60.0, 60.0)
			u.to_lon = fposmod(u.lon + 25.0, 360.0)
	for c in crafts:
		if strategy.get("classic",false) and c.status in ["out","back","there"]:
			var burn:=1 if CRAFT_TYPES[c.type].has("fuel_item") else maxi(1,int(CRAFT_TYPES[c.type].speed)/100)
			var elapsed:=int(c.get("fuel_seconds",0))+game_seconds
			c.fuel_seconds=elapsed%600
			c.fuel=maxi(0,int(c.fuel)-burn*(elapsed/600))
			var home:=find(bases,c.base)
			if not home.is_empty() and c.status!="back":
				var distance:=GeoMath.distance_nm(c.lat,c.lon,home.lat,home.lon)
				var reserve:=ceili(distance*6.0/CRAFT_TYPES[c.type].speed)*burn
				if c.fuel<=reserve+burn:
					c.status="back"
					c.target={}
					add_log("%s returning on low fuel." % c.name)
		if c.status != "out" and c.status != "back":
			continue
		var to := _target_point(c)
		if to.x > 900.0:
			c.status = "back"
			to = _target_point(c)
		var p: Vector2 = GeoMath.move_toward(c.lat, c.lon, to.x, to.y, CRAFT_TYPES[c.type].speed * hours)
		c.lat = p.x
		c.lon = p.y
		if p.distance_to(to) < 1e-4 or GeoMath.distance_nm(p.x, p.y, to.x, to.y) < 1.0:
			if c.status == "back":
				c.status = "home"
				c.target = {}
				if strategy.get("classic",false):
					c.service="Repairs" if c.get("damage",0)>0 else "Refuelling"
				else:c.fuel = CRAFT_TYPES[c.type].fuel
				add_log("%s is back at base." % c.name)
			else:
				# Shadowing a contact still burns fuel. Prompt again only once it is attackable.
				if c.get("shadowing", false) and c.target.get("kind") == "uso":
					if not engagement_block(c, find(usos, c.target.id)).is_empty():
						continue
				c.erase("shadowing")
				c.status = "there"
				c.arrival_time = clock.seconds
				arrived.append(c)
	return arrived

## Where a craft is heading: its target, or its base on the way back. (1000, 0) if the target is gone.
func _target_point(c: Dictionary) -> Vector2:
	if c.status == "back":
		var b := find(bases, int(c.base))
		return Vector2(b.lat, b.lon)
	var kind: String = c.target.get("kind", "")
	var t := find(sites if kind == "site" else usos if kind == "uso" else [], int(c.target.get("id", -1)))
	return Vector2(t.lat, t.lon) if not t.is_empty() else Vector2(1000.0, 0.0)

func send_craft(craft_id: int, kind: String, target_id: int) -> bool:
	var c := find(crafts, craft_id)
	if kind=="site" and find(sites,target_id).get("kind","")=="defense":return false
	if strategy.get("classic",false):
		if c.is_empty() or not Ops.ready(c):return false
		if kind=="site" and (find(sites,target_id).is_empty() or Ops.crew_of(self,c).is_empty()):return false
		if kind=="uso" and (not find(usos,target_id).get("detected",false) or c.get("weapons",[]).is_empty()):return false
	if c.is_empty() or c.status == "there":
		return false
	c.erase("shadowing")
	c.target = {"kind": kind, "id": target_id}
	c.status = "out"
	add_log("%s launched." % c.name)
	return true

func contribution() -> int:
	var value := 0
	Strategy.ensure(self)
	for k in SPONSORS: value += int(strategy.countries[k].funds)
	return value

func finance() -> Dictionary:
	var ops = load("res://basescape/base_ops.gd")
	var cost := 0
	var scientists := 0
	var staff := 0
	for b in bases:
		ops.ensure(self,b)
		cost += int(ops.monthly_costs(self,b).total)
		scientists += int(b.scientists)
		staff += int(b.engineers)
	var date := clock.now()
	return {"period":"%s %d" % [GeoClock.MONTHS[date.month-1].left(3),date.year],
		"funds":funds,"income":contribution(),"cost":cost,"net":contribution()-cost,
		"scientists":scientists,"technicians":staff,"research":research_points,
		"score":score,"projects":research.size(),"active_subs":usos.filter(func(u): return u.get("detected",true)).size()}.merged(Strategy.totals(self))

func settle_month(at := -1) -> Dictionary:
	if at<0: at=clock.seconds
	var date := GeoClock.calendar(maxi(0,at-1))
	var row := finance()
	row.period="%s %d" % [GeoClock.MONTHS[date.month-1].left(3),date.year]
	if not history.is_empty() and history.back().period == row.period: return {}
	Strategy.settle(self,row,at)
	funds += int(row.net)
	row.funds = funds
	if strategy.get("classic",false):
		var poor:bool=row.rating <= -900+100*int([0,1,2,4,6][difficulty])
		var debt:bool=funds <= -1000000
		if (poor and strategy.get("poor",false)) or (debt and strategy.get("debt",false)):
			strategy.defeat="Council funding withdrawn"
			clock.paused=true
		elif poor or debt:row.warning="Council warning"
		strategy.poor=poor
		strategy.debt=debt
	history.append(row)
	if history.size()>24: history.pop_front()
	add_log("Monthly funding $%d, upkeep $%d, balance $%d." % [row.income,row.cost,funds])
	return row

## The battle a craft that has arrived at a site will fight: what the battle scene needs to set itself up.
func final_ready(craft:Dictionary)->bool:
	return "T'leth, the Alien's City" in researched and craft.get("type","")=="LEVIATH" and Ops.ready(craft) and not Ops.crew_of(self,craft).is_empty() and not strategy.has("ending")

func start_final(craft:Dictionary)->Dictionary:
	if not final_ready(craft):return {}
	var site={"id":take_id(),"kind":"tleth","deployment":"TLETH_P1","terrain":"ALSHIP",
		"lat":craft.lat,"lon":craft.lon,"depth":3,"country":Strategy.nearest(craft.lat,craft.lon)}
	sites.append(site)
	craft.target={"kind":"site","id":site.id}
	craft.status="there"
	return mission_for(craft)

func mission_for(craft: Dictionary) -> Dictionary:
	var site := find(sites, int(craft.target.get("id", -1)))
	var c := clock.now()
	var utc: float = c.hour + c.minute / 60.0
	var month := Progress.month_at(clock.seconds)
	var forces := Progress.roster(site,difficulty,month)
	var manifest:=Ops.crew_of(self,craft).slice(0,Ops.crew_space(craft))
	var home:=find(bases,craft.base)
	if not home.is_empty():Ops.normalize_manifest(home,craft)
	return {"race":site.get("race","AQUATOID"),"alien_roster":forces,"deployment":Progress.deployment(site),"month":int(site.get("month",month)),
		"difficulty": difficulty, "craft_id": craft.id, "site_id": site.get("id", -1), "terrain": site.get("terrain", "CORAL"),
		"ship": craft.type, "seed": int(clock.seconds) % 999983 + 1,
		"hour": GeoMath.local_hour(utc, site.get("lon", 0.0)),
		"depth": 0 if site.get("kind", "") in ["terror","ship","defense"] else int(site.get("depth", 1)),
		"squad": manifest.size(),
		"vehicles":craft.get("vehicles",[]).map(func(v):return Rules.PLATFORMS[v]),
		"crew": manifest.map(
			func(s): return {"id": s.id, "name": s.name, "rank": s.rank, "armour": s.get("armour", "Diving Suit"),
				"stats": s.get("stats", {})}),
		"loadout": (craft.get("items", {}) as Dictionary).duplicate(),
		# a crash site: the sub that went down and the hits it took in the interception ({tile on its own map, power}),
		# which its battle blows again on it (scripts/map_loader.gd)
		"uso_type": site.get("uso_type", "") if site.get("kind", "") == "crash" else "",
		"uso_hits": (site.get("uso_hits", []) as Array).duplicate(true),
		# Original saves have no seed. The site id keeps those rolls stable too.
		"crash_seed": int(site.get("crash_seed", site.id)) if site.get("kind") == "crash" else 0}

func defenders(base_id:int) -> Array:
	var home := []
	for soldier in soldiers:
		if soldier.dead or soldier.get("recovery_days",0)>0 or int(soldier.base)!=base_id:continue
		var craft:=find(crafts,int(soldier.craft))
		if craft.is_empty() or craft.status=="home":home.append(soldier)
	return home

func base_modules(b: Dictionary) -> Array:
	Ops.ensure(self,b)
	var cells := []
	cells.resize(36)
	cells.fill(20)
	for room in b.fac:
		if room.days > 0: continue
		var id := Rules.FACILITY_ORDER.find(room.type)
		if id < 0: continue
		var side := int(Rules.facility(room.type).get("size",1))
		for y in side:
			for x in side:
				cells[(int(room.y)+y)*6+int(room.x)+x] = id+y*side+x
	return cells

func defense_mission(site: Dictionary) -> Dictionary:
	var b := find(bases, site.base_id)
	if b.is_empty(): return {}
	var layout := base_modules(b)
	var kit := {}
	var items := preload("res://scripts/map_loader.gd").STOCK_IDS
	for what in b.stores:
		if items.has(what) and b.stores[what]>0: kit[what] = mini(999,int(b.stores[what]))
	var crew:=defenders(site.base_id)
	if crew.is_empty():return {}
	return {"craft_id":-1,"site_id":site.id,"deployment":"BASE_DEFENSE","terrain":"XBASES","depth":0,
		"base_modules":layout,"loadout":kit,"crew":crew.duplicate(true),"squad":crew.size(),"difficulty":difficulty,"hour":12,"seed":site.id,
		"alien_roster":Progress.roster(site,difficulty,Progress.month_at(clock.seconds))}

## What a battle came back with: the site is done, the craft goes home, the dead are marked.
func apply_result(result: Dictionary) -> void:
	service_news = []
	recovery = {}
	containment_shortfall = 0
	var craft := find(crafts, int(result.get("craft_id", -1)))
	var site_id := int(result.get("site_id", -1))
	var site := find(sites,site_id)
	if site.is_empty():return
	var defense:bool=site.kind=="defense"
	if defense:
		craft={"id":-1,"base":site.base_id}
	elif craft.is_empty():return
	sites.erase(site)
	Strategy.recall(self,"site",site_id)
	craft.status = "back"
	craft.target = {}
	var aboard: Array = soldiers.filter(func(s): return int(s.craft) == int(craft.id) and not s.dead)
	if defense:aboard=defenders(site.base_id)
	var lost := maxi(0, aboard.size() - int(result.get("survivors", aboard.size())))
	if result.has("lost_ids"):
		lost = 0
		for soldier in aboard:
			if int(soldier.id) in result.lost_ids:
				soldier.dead = true
				lost += 1
	else:
		for i in lost: aboard[i].dead = true
	service_news = preload("res://basescape/career.gd").finish(self,aboard,result.get("service",{}),site_id)
	var outcome: String = result.get("outcome", "?")
	if site.kind=="tleth":
		strategy.ending="victory" if outcome=="won" and result.get("deployment","")=="TLETH_P3" else "defeat"
		clock.paused=true
	Strategy.battle(self,site,outcome=="won",lost,result.get("report",{}))
	add_log("Mission at the %s: %s. %d aquanauts lost." % [site.kind, outcome, lost])
	if not defense and result.has("lost_vehicles"):
		for model in result.lost_vehicles:
			craft.get("vehicles",[]).erase(Rules.PLATFORMS.find_key(model))
		var depot := find(bases,int(craft.base))
		if not depot.is_empty():
			for shortage in Ops.rearm_vehicles(depot,craft,result.get("vehicle_returns",[])):
				add_log("%s — %s" % [craft.name,shortage])
	if outcome == "won":
		# The original issue stays aboard. Subtract spent or destroyed supplies.
		if not defense and result.has("returned"):
			var stock=preload("res://scripts/map_loader.gd").STOCK_IDS
			var kit:Dictionary=craft.get("items",{})
			for item in kit.keys():
				if not stock.has(item):continue
				kit[item]=mini(int(kit[item]),int(result.returned.get(item,0)))
				if kit[item]<=0:kit.erase(item)
		if not strategy.get("classic",false):funds += 200000
		var home := find(bases,int(craft.base))
		if not home.is_empty():
			if defense and result.has("returned"):
				for item in result.get("issued",{}):
					var spent := maxi(0,int(result.issued[item])-int(result.returned.get(item,0)))
					home.stores[item] = maxi(0,int(home.stores.get(item,0))-spent)
					if home.stores[item]==0: home.stores.erase(item)
			var ops=load("res://basescape/base_ops.gd")
			ops.ensure(self,home)
			var free_cells:=int(ops.capacity(home,"aliens")-ops.used(self,home,"aliens"))
			var tech=preload("res://basescape/tech_rules.gd")
			for prisoner in result.get("captives",[]):
				if tech.ITEMS_EXTRA.get(prisoner,{}).get("kind","")!="live":continue
				if free_cells<=0:
					containment_shortfall+=1
					add_log("No free Alien Containment for %s." % prisoner)
					continue
				home.stores[prisoner]=int(home.stores.get(prisoner,0))+1
				recovery[prisoner]=int(recovery.get(prisoner,0))+1
				add_log("Captured %s for interrogation at %s." % [prisoner,home.name])
				free_cells-=1
			home.aliens=ops.aliens_held(home)
			for item in result.get("salvage",{}):
				var count := int(result.salvage[item])
				if count <= 0: continue
				home.stores[item] = int(home.stores.get(item,0)) + count
				recovery[item] = count
				add_log("Recovered %d x %s at %s." % [count,item,home.name])

## The craft that can fight the alien sub a craft has reached: those over it now, armed, at most the 4 a fight holds.
func interceptors_at(uso_id: int) -> Array:
	var u := find(usos, uso_id)
	var out := []
	for c in crafts:
		if c.status == "there" and c.target.get("kind", "") == "uso" and int(c.target.get("id", -1)) == uso_id \
				and out.size() < 4 and engagement_block(c, u).is_empty():
			out.append(c)
	return out

## What the interception (interception/interception.tscn) is set up with: the sub, its damage and the hits it took
## before, and the craft with their launchers, damage and stance.
func interception_for(uso_id: int, fighters: Array) -> Dictionary:
	var u := find(usos, uso_id)
	return {"uso": {"id": uso_id, "contact_name": Strategy.contact_name(u), "type": u.get("type", "Survey Ship"), "damage": int(u.get("damage", 0)),
			"hits": (u.get("hits", []) as Array).duplicate(true)},
		"crafts": fighters.map(func(c): return {"id": c.id, "type": c.type, "name": c.name,
			"damage": int(c.get("damage", 0)), "stance": str(c.get("stance", "standoff")),
			"weapons": (c.get("weapons", []) as Array).duplicate(true)}),
		"depth": int(u.get("depth", 2)), "difficulty": difficulty, "seed": int(clock.seconds) % 999983 + 1}

## What an interception came back with (docs/interception.md 2.8): crashed, the sub is gone and a crash site marks
## where it sank, carrying its type and the hits on its map (the crash-site battle blows them again); destroyed, it is
## gone with no site; escaped or broken off, it goes on with its damage and hits. Every craft that fought goes home
## with its damage and what ammunition it has left; a lost craft is gone, with anyone aboard. Returns the lines to show.
func apply_interception(result: Dictionary) -> Array:
	var lines := []
	var u := find(usos, int(result.get("uso_id", -1)))
	if u.is_empty(): return lines
	var res: String = result.get("result", "broke_off")
	# A legacy or resumed interception over land has no seabed for a wreck.
	if res == "crashed" and not over_water(u):
		res = "destroyed"
	if res in ["crashed","destroyed"]:
		Strategy.intercepted(self,u,int(result.get("score",0)))
	var hits: Array = (result.get("hits", []) as Array).map(func(h): return {"tile": _tile_list(h.get("tile")),
		"power": int(h.get("power", 0))})
	for r in result.get("crafts", []):
		var c := find(crafts, int(r.get("id", -1)))
		if c.is_empty():
			continue
		if r.get("lost", false):
			crafts.erase(c)
			for x in soldiers:
				if int(x.get("craft", -1)) == int(c.id) and not x.dead:
					x.dead = true
			Strategy.activity(self,u.get("country",Strategy.nearest(u.lat,u.lon)),100,true)
			add_log("%s is lost." % c.name)
			lines.append("%s is lost." % c.name)
			continue
		c.damage = int(r.get("damage", 0))
		var ammo: Array = r.get("ammo", [])
		var k := 0
		for w in c.get("weapons", []):
			if k < ammo.size():
				w.ammo = int(ammo[k])
			k += 1
		c.target = {}
		c.status = "back"
	if not u.is_empty():
		match res:
			"crashed":
				usos.erase(u)
				# its battle at the depth it was fought at (the sub's paint the fight showed, D<depth>.LBM)
				var wreck_seed := randi_range(1, 2147483647)
				sites.append({"id": take_id(), "kind": "crash", "lat": u.lat, "lon": u.lon, "terrain": CRASH_TERRAINS[wreck_seed % CRASH_TERRAINS.size()],
					"country":u.get("country",Strategy.nearest(u.lat,u.lon)), "expires":clock.seconds+72*3600,
					"race":u.get("race","AQUATOID"), "month":u.get("month",Progress.month_at(clock.seconds)), "uso_type": u.type, "decoded":u.get("decoded",false), "uso_hits": hits, "crash_seed": wreck_seed,
					"depth": crash_depth(int(u.get("depth", 2)))})
				add_log("The %s is crippled and sinks." % Strategy.contact_name(u))
				lines.append_array(["The USO is crippled", "and sinks to the sea bed.", "", "A crash site is marked."])
			"destroyed":
				usos.erase(u)
				add_log("The %s is destroyed." % Strategy.contact_name(u))
				lines.append_array(["The USO is destroyed."])
			_:
				u.damage = int(result.get("uso_damage", u.get("damage", 0)))
				u.hits = hits
				var text := "The USO has escaped." if res == "escaped" else "The craft break off."
				add_log(text)
				lines.append(text)
	score += int(result.get("score", 0))
	return lines

## The battle depth of a crash site from the sub's depth band (1..4): the band the interception drew it at, the battle
## having depths 1 to 3 (interception/uso_target.gd builds the sub at the same).
# Pick once per wreck. Re-entering a saved mission keeps its scenery and impact seed.
const CRASH_TERRAINS := ["CORAL","VOLC","SEABED","PIPES","PLANE","ATLAN","MU","GAL","MSUNK","ALART"]

static func crash_depth(uso_depth: int) -> int:
	return clampi(uso_depth, 1, 3)

## A tile as a plain [x, y, z] (it saves to JSON and back unchanged, and the battle reads it so).
static func _tile_list(t: Variant) -> Array:
	if t is Vector3i or t is Vector3:
		return [int(t.x), int(t.y), int(t.z)]
	if t is Array and (t as Array).size() >= 3:
		return [int(t[0]), int(t[1]), int(t[2])]
	if t is String: # "(x, y, z)"
		var p := (t as String).strip_edges().trim_prefix("(").trim_suffix(")").split(",")
		if p.size() >= 3:
			return [int(p[0]), int(p[1]), int(p[2])]
	return [0, 0, 0]

func advance_strategy(hour: int) -> Array:
	return Strategy.hour_step(self,hour)
