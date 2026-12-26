extends RefCounted
## What can be done in a base, by the original's rules (docs/base_operations.md), on the saved game's plain data
## (geoscape/geo_state.gd). Every function takes the state or a base and changes them in place, so whatever is done
## here is saved with the game.
##
## A base keeps, besides what the Geoscape gave it:
##   fac: [{type, x, y, days}]  its facilities, days > 0 while still being built
##   scientists, engineers      people not on a craft
##   transfers: [{what, kind ("item"|"soldier"|"scientist"|"engineer"|"craft"), count, hours}]  on their way
## A craft keeps items: {name: count}, what it carries into battle.
## The 6 x 6 "facilities" grid of names is kept up to date too, for whatever reads it.

const Rules := preload("res://basescape/base_rules.gd")
const Research := preload("res://basescape/base_research.gd")
const Production := preload("res://basescape/base_production.gd")

# ---- the base's facilities ----

## Makes sure a base has everything this file uses; a base from an older save is brought up to date.
static func ensure(state, base: Dictionary) -> void:
	_ensure_state(state)
	if not base.has("fac"):
		base.fac = []
		var grid: Array = base.get("facilities", [])
		var seen := {}
		for y in grid.size():
			for x in (grid[y] as Array).size():
				var name: String = grid[y][x]
				if name == "" or seen.has(Vector2i(x, y)):
					continue
				if name == "Access Lift":
					name = "Air Lock"
				if not Rules.FACILITIES.has(name):
					continue
				var size: int = Rules.facility(name).size
				if size > 1 and not _fits(base, x, y, size):
					continue
				for i in size * size:
					seen[Vector2i(x + i % size, y + i / size)] = true
				base.fac.append({"type": name, "x": x, "y": y, "days": 0})
	for key in ["scientists", "engineers"]:
		if not base.has(key):
			base[key] = 10
	if not base.has("transfers"):
		base.transfers = []
	var stores: Dictionary = base.get("stores", {})
	for old in Rules.OLD_NAMES:
		if stores.has(old):
			stores[Rules.OLD_NAMES[old]] = int(stores.get(Rules.OLD_NAMES[old], 0)) + int(stores[old])
			stores.erase(old)
	base.stores = stores
	for c in state.crafts:
		if int(c.base) == int(base.id) and not c.has("items"):
			c.items = {}
	_sync_grid(base)

## The game's research and production brought up to date: projects from the first saves (made before research and
## production were worked out) start again as the game would have them, or go if the game has no such thing.
static func _ensure_state(state) -> void:
	for r in state.research.duplicate():
		if r.has("left"):
			continue
		var t := Research.topic(String(r.get("topic", "")))
		if t.is_empty() or int(t.get("cost", 0)) <= 0:
			state.research.erase(r)
			continue
		r.cost = int(t.cost)
		r.left = int(t.cost)
		r.scientists = int(r.get("scientists", 0))
	for m in state.manufacture.duplicate():
		if m.has("total"):
			continue
		var p := Production.project(String(m.get("item", "")))
		if p.is_empty():
			state.manufacture.erase(m)
			continue
		m.hours_left = int(p.hours)
		m.produced = 0
		m.total = maxi(1, int(m.get("count", 1)))
		m.engineers = int(m.get("engineers", 0))

static func _fits(base: Dictionary, x: int, y: int, size: int) -> bool:
	return x >= 0 and y >= 0 and x + size <= Rules.GRID and y + size <= Rules.GRID

## The facility on a cell, or {} for an empty one.
static func at(base: Dictionary, x: int, y: int) -> Dictionary:
	for f in base.fac:
		var s: int = Rules.facility(f.type).get("size", 1)
		if x >= int(f.x) and x < int(f.x) + s and y >= int(f.y) and y < int(f.y) + s:
			return f
	return {}

static func _sync_grid(base: Dictionary) -> void:
	var grid := []
	for y in Rules.GRID:
		var row := []
		for x in Rules.GRID:
			var f := at(base, x, y)
			row.append(f.type if not f.is_empty() else "")
		grid.append(row)
	base.facilities = grid

## Whether a facility of this size may go with its corner on (x, y): inside the base, on empty cells, and next to a
## finished facility on one side or another (as the game: one still being built does not count).
static func can_place(base: Dictionary, type: String, x: int, y: int) -> bool:
	var size: int = Rules.facility(type).get("size", 1)
	if not _fits(base, x, y, size):
		return false
	for i in size * size:
		if not at(base, x + i % size, y + i / size).is_empty():
			return false
	if base.get("fac", []).is_empty(): # a new base: its air lock first, anywhere
		return Rules.facility(type).get("lift", false)
	for i in size * size:
		var c := Vector2i(x + i % size, y + i / size)
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var n: Vector2i = c + d
			if n.x < x or n.x >= x + size or n.y < y or n.y >= y + size:
				var f := at(base, n.x, n.y)
				if not f.is_empty() and int(f.days) <= 0:
					return true
	return false

## Builds it if it may go there and there is the money: "" when done, else why not (the game's message).
static func build(state, base: Dictionary, type: String, x: int, y: int) -> String:
	var prerequisite: String = Rules.facility(type).get("needs", "")
	if not prerequisite.is_empty() and prerequisite not in state.researched:
		return "RESEARCH REQUIRED!"
	if not can_place(base, type, x, y):
		return "CANNOT BUILD HERE!"
	var r := Rules.facility(type)
	if state.funds < int(r.cost):
		return "NOT ENOUGH MONEY!"
	state.funds -= int(r.cost)
	base.fac.append({"type": type, "x": x, "y": y, "days": int(r.days)})
	_sync_grid(base)
	return ""

# ---- a new base ----

const LAND := ["Eurasia", "North America", "Africa"] # the land regions: no base goes there

## The region a point of the globe is in (lat north positive, lon east 0 to 360), or "" for none.
static func region_at(lat: float, lon: float) -> String:
	lon = fposmod(lon, 360.0)
	for name in Rules.REGIONS:
		for a in Rules.REGIONS[name].areas:
			var in_lon: bool = (lon >= a[0] and lon < a[1]) if a[0] <= a[1] else (lon >= a[0] or lon < a[1])
			if in_lon and lat >= a[2] and lat < a[3]:
				return name
	return ""

## What a base at this site costs, by its region as the game prices them; -1 where no base may go (no sea region).
static func base_cost(lat: float, lon: float) -> int:
	var r := region_at(lat, lon)
	return -1 if r == "" or r in LAND else int(Rules.REGIONS[r].cost)

## Why a base may not be founded here now ("" if it may): the game's messages.
static func why_not_found(state, lat: float, lon: float) -> String:
	if state.bases.size() >= Rules.MAX_BASES:
		return "MAXIMUM NUMBER OF BASES REACHED"
	var cost := base_cost(lat, lon)
	if cost < 0:
		return "BASE CANNOT BE BUILT HERE"
	if int(state.funds) < cost:
		return "NOT ENOUGH MONEY!"
	return ""

## Founds a base at the site, paid for at once: empty, no one in it, its air lock to be placed next (place_lift).
## {} if it may not be (see why_not_found). A name "" gives it one for now and has the base screen ask for one.
static func found_base(state, name: String, lat: float, lon: float) -> Dictionary:
	if why_not_found(state, lat, lon) != "":
		return {}
	state.funds -= base_cost(lat, lon)
	var grid := []
	for r in Rules.GRID:
		grid.append(["", "", "", "", "", ""])
	var base := {"id": state.take_id(), "name": name, "lat": lat, "lon": fposmod(lon, 360.0), "facilities": grid,
		"fac": [], "stores": {}, "scientists": 0, "engineers": 0, "transfers": [], "clock": state.clock.seconds}
	if name == "":
		base.name = "Base %d" % (state.bases.size() + 1)
		base.unnamed = true
	state.bases.append(base)
	state.add_log("A new base founded in the %s." % region_at(lat, lon))
	return base

## A new base's air lock, put where the player says: free with the base and ready at once. "" when done, else why not.
static func place_lift(state, base: Dictionary, x: int, y: int) -> String:
	if not base.fac.is_empty() or not can_place(base, "Air Lock", x, y):
		return "CANNOT BUILD HERE!"
	base.fac.append({"type": "Air Lock", "x": x, "y": y, "days": 0})
	_sync_grid(base)
	return ""

## The facilities that would be cut off from the air lock if this one went: as the game finds them, spreading from
## the air lock through finished facilities (one still being built passes the way on to nothing).
static func cut_off_by(base: Dictionary, gone: Dictionary) -> Array:
	var lift := {}
	for f in base.fac:
		if Rules.facility(f.type).get("lift", false):
			lift = f
	if lift.is_empty():
		return []
	if gone == lift:
		return base.fac.filter(func(f): return f != lift)
	var reached := {lift: true}
	var todo := [lift]
	while not todo.is_empty():
		var f: Dictionary = todo.pop_back()
		if int(f.days) > 0:
			continue
		var s: int = Rules.facility(f.type).size
		for i in s * s:
			var c := Vector2i(int(f.x) + i % s, int(f.y) + i / s)
			for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var n := at(base, c.x + d.x, c.y + d.y)
				if not n.is_empty() and n != gone and not reached.has(n):
					reached[n] = true
					todo.append(n)
	return base.fac.filter(func(f): return f != gone and not reached.has(f))

## Why a facility may not be taken down, or "": it is in use, or others would be cut off.
static func why_not_dismantle(state, base: Dictionary, f: Dictionary) -> String:
	if not cut_off_by(base, f).is_empty():
		return "CANNOT DISMANTLE FACILITY! All base modules must be connected to the air lock."
	if int(f.days) <= 0:
		var r := Rules.facility(f.type)
		var after := {}
		for k in ["personnel", "storage", "labs", "workshops", "crafts", "aliens", "psi"]:
			after[k] = capacity(base, k) - int(r.get(k, 0))
		for k in after:
			if r.has(k) and used(state, base, k) > after[k] + 0.0001:
				return "FACILITY IN USE"
	return ""

static func dismantle(state, base: Dictionary, f: Dictionary) -> String:
	var why := why_not_dismantle(state, base, f)
	if why != "":
		return why
	base.fac.erase(f)
	_sync_grid(base)
	return ""

## What the finished facilities give: "personnel", "storage", "labs", "workshops", "crafts", "aliens", "psi", "defense".
static func capacity(base: Dictionary, key: String) -> int:
	var n := 0
	for f in base.fac:
		if int(f.days) <= 0:
			n += int(Rules.facility(f.type).get(key, 0))
	return n

## What is taken of it: people, stores, craft in the pens.
static func used(state, base: Dictionary, key: String) -> float:
	match key:
		"personnel":
			return soldiers_of(state, base).size() + int(base.scientists) + int(base.engineers) \
				+ base.transfers.filter(func(t): return t.kind in ["soldier", "scientist", "engineer"]).reduce(
					func(a, t): return a + int(t.count), 0)
		"storage":
			var n := 0.0
			for name in base.stores:
				n += Rules.item(name).size * int(base.stores[name])
			for c in crafts_of(state, base):
				for name in c.get("items", {}):
					n += Rules.item(name).size * int(c.items[name])
			for t in base.transfers:
				if t.kind == "item":
					n += Rules.item(t.what).size * int(t.count)
			return n
		"crafts":
			return crafts_of(state, base).size() + base.transfers.filter(func(t): return t.kind == "craft").size()
		"labs": # the scientists on projects
			return capacity(base, "labs") - Research.lab_space_free(state, base)
		"workshops": # the engineers on projects and the space the projects take
			return capacity(base, "workshops") - Production.space_free(state, base)
		"aliens":
			return aliens_held(base) + base.transfers.filter(func(t): return t.kind == "item" \
				and Rules.item(t.what).get("kind", "") == "live").reduce(func(a, t): return a + int(t.count), 0)
		"psi":
			return soldiers_of(state, base).filter(func(x): return x.get("training", false)).size()
	return 0

static func soldiers_of(state, base: Dictionary) -> Array:
	return state.soldiers.filter(func(s): return int(s.base) == int(base.id) and not s.get("dead", false))

static func crafts_of(state, base: Dictionary) -> Array:
	return state.crafts.filter(func(c): return int(c.base) == int(base.id))

static func defense(base: Dictionary) -> int:
	return capacity(base, "defense")

## Sonar that reaches the shortest range, and farther.
static func detection(base: Dictionary) -> Vector2i:
	var short := 0
	var long := 0
	for f in base.fac:
		var r: int = Rules.facility(f.type).get("radar", 0)
		if int(f.days) > 0 or r == 0:
			continue
		if r == Rules.MIN_RADAR:
			short += 1
		else:
			long += 1
	return Vector2i(short, long)

## The month's bill: upkeep of the finished facilities, the people's pay and the rent of hired craft.
static func monthly_costs(state, base: Dictionary) -> Dictionary:
	var fac := 0
	for f in base.fac:
		if int(f.days) <= 0:
			fac += int(Rules.facility(f.type).monthly)
	var crafts := 0
	for c in crafts_of(state, base):
		crafts += int(Rules.CRAFT_BUY.get(c.type, {}).get("rent", 0))
	var soldiers := soldiers_of(state, base).size() * Rules.SOLDIER_SALARY
	var eng := int(base.engineers) * Rules.ENGINEER_SALARY
	var sci := int(base.scientists) * Rules.SCIENTIST_SALARY
	return {"crafts": crafts, "soldiers": soldiers, "engineers": eng, "scientists": sci, "facilities": fac,
		"total": crafts + soldiers + eng + sci + fac}

# ---- buying and selling ----

## The price of one: things at their price, an aquanaut at his, scientists and engineers at twice their pay.
static func buy_price(what: String) -> int:
	match what:
		"Aquanaut":
			return Rules.SOLDIER_COST
		"Scientist":
			return Rules.SCIENTIST_SALARY * 2
		"Engineer":
			return Rules.ENGINEER_SALARY * 2
	if Rules.CRAFT_BUY.has(what):
		return int(Rules.CRAFT_BUY[what].cost)
	return int(Rules.item(what).get("buy", 0))

## Orders count of something, as the game checks one at a time: the money, room for people, a free sub pen, room in
## the stores. "" when ordered (it comes in a few days), else the game's message.
static func purchase(state, base: Dictionary, what: String, count: int) -> String:
	if count <= 0:
		return ""
	var price := buy_price(what) * count
	if price > state.funds:
		return "NOT ENOUGH MONEY!"
	var kind := "item"
	var hours := 24
	match what:
		"Aquanaut":
			kind = "soldier"
		"Scientist":
			kind = "scientist"
		"Engineer":
			kind = "engineer"
	if kind != "item":
		hours = Rules.PERSONNEL_HOURS
		if used(state, base, "personnel") + count > capacity(base, "personnel"):
			return "NOT ENOUGH LIVING SPACE!"
	elif Rules.CRAFT_BUY.has(what):
		kind = "craft"
		hours = int(Rules.CRAFT_BUY[what].hours)
		if used(state, base, "crafts") + count > capacity(base, "crafts"):
			return "NO FREE SUB PENS FOR PURCHASE!"
	else:
		hours = int(Rules.item(what).get("hours", 24))
		if used(state, base, "storage") + Rules.item(what).size * count > capacity(base, "storage") + 0.05:
			return "NOT ENOUGH STORE SPACE!"
	state.funds -= price
	base.transfers.append({"what": what, "kind": kind, "count": count, "hours": hours})
	return ""

## Sells (or for people, lets go) count of something kept at the base; "" when done.
static func sell(state, base: Dictionary, what: String, count: int) -> String:
	if count <= 0:
		return ""
	if what == "Scientist" or what == "Engineer":
		var key := what.to_lower() + "s"
		if int(base[key]) < count:
			return "NOT ENOUGH!"
		base[key] = int(base[key]) - count
		return ""
	if int(base.stores.get(what, 0)) < count:
		return "NOT ENOUGH!"
	base.stores[what] = int(base.stores[what]) - count
	if int(base.stores[what]) == 0:
		base.stores.erase(what)
	state.funds += int(Rules.item(what).get("sell", 0)) * count
	return ""

## Lets an aquanaut go: off his craft, his armour back to the stores.
static func sack(state, base: Dictionary, soldier: Dictionary) -> void:
	var store_item: String = Rules.ARMOURS.get(soldier.get("armour", ""), "")
	if store_item != "":
		base.stores[store_item] = int(base.stores.get(store_item, 0)) + 1
	state.soldiers.erase(soldier)

# ---- craft ----

## Puts an aquanaut on a craft, or takes him off it: "" when done, else why not.
static func toggle_crew(state, craft: Dictionary, soldier: Dictionary) -> String:
	if soldier.get("recovery_days",0)>0:
		return "WOUNDED: %d DAYS" % soldier.recovery_days
	if craft.get("status", "home") != "home":
		return "CRAFT IS OUT!"
	if int(soldier.get("craft", -1)) == int(craft.id):
		soldier.craft = -1
		return ""
	var other: Dictionary = state.find(state.crafts, int(soldier.get("craft", -1)))
	if not other.is_empty() and other.get("status", "home") != "home":
		return "AQUANAUT IS OUT ON ANOTHER CRAFT!"
	if crew_of(state, craft).size() >= crew_space(craft):
		return "NO MORE SPACE ON CRAFT!"
	soldier.craft = craft.id
	return ""

static func crew_of(state, craft: Dictionary) -> Array:
	return state.soldiers.filter(func(s): return int(s.get("craft", -1)) == int(craft.id) and not s.get("dead", false))

static func crew_space(craft: Dictionary) -> int:
	return maxi(0, int(state_craft_type(craft).get("soldiers", 0)) - 4 * craft.get("vehicles", []).size())

static func state_craft_type(craft: Dictionary) -> Dictionary:
	return Rules.TRANSPORTS.get(craft.get("type",""), {})

static func equipment_count(craft: Dictionary) -> int:
	var used := 0
	for n in craft.get("items",{}).values(): used += maxi(0,int(n))
	return used

# Move whole vehicles separately from the equipment pile.
static func load_vehicle(state, base: Dictionary, craft: Dictionary, what: String, count: int) -> int:
	if craft.get("status","home")!="home" or not Rules.PLATFORMS.has(what):return 0
	var aboard: Array = craft.get("vehicles",[])
	var spec: Array = Rules.PLATFORM_AMMO[Rules.PLATFORMS[what]]
	var ammo: String = spec[0]
	var capacity: int = spec[1]
	var available := int(base.stores.get(ammo,0))
	if count>0:
		count=mini(count,mini(int(base.stores.get(what,0)),int(state_craft_type(craft).get("vehicles",0))-aboard.size()))
		count=mini(count,(crew_space(craft)-crew_of(state,craft).size())/4)
		if count<=0:return 0
		if ammo != "": count = mini(count, available / capacity)
		if count <= 0: return 0
		for i in count: aboard.append(what)
	else:
		count=-mini(-count,aboard.count(what))
		for i in -count: aboard.erase(what)
	if ammo != "":
		base.stores[ammo] = available - count * capacity
		if base.stores[ammo] == 0: base.stores.erase(ammo)
	craft.vehicles=aboard
	base.stores[what]=int(base.stores.get(what,0))-count
	if base.stores[what]==0:base.stores.erase(what)
	return count

# Aboard vehicles always have a full magazine. Pool surviving ammunition
# before re-equipping so two partial magazines can supply one vehicle.
static func rearm_vehicles(base: Dictionary, craft: Dictionary, survivors: Array) -> Array:
	var pending := {}
	var shortages := []
	for entry in survivors:
		var hull = Rules.PLATFORMS.find_key(entry.model)
		if hull == null or pending.get(hull,0) >= craft.get("vehicles",[]).count(hull): continue
		var spec: Array = Rules.PLATFORM_AMMO[entry.model]
		var ammo: String = spec[0]
		if ammo.is_empty(): continue
		pending[hull] = int(pending.get(hull,0)) + 1
		base.stores[ammo] = int(base.stores.get(ammo,0)) + clampi(int(entry.rounds),0,spec[1])
	for hull in pending:
		var spec: Array = Rules.PLATFORM_AMMO[Rules.PLATFORMS[hull]]
		var ammo: String = spec[0]
		var capacity: int = spec[1]
		var loaded := mini(pending[hull], int(base.stores[ammo]) / capacity)
		var grounded := int(pending[hull]) - loaded
		base.stores[ammo] -= loaded * capacity
		if grounded > 0:
			for i in grounded: craft.vehicles.erase(hull)
			base.stores[hull] = int(base.stores.get(hull,0)) + grounded
			shortages.append("%d x %s left at base. Need %d more %s." % [grounded,hull,grounded * capacity - base.stores[ammo],ammo])
		if base.stores[ammo] == 0: base.stores.erase(ammo)
	return shortages

# Repair old saves once. Put excess back in stores, preserving item order.
static func normalize_manifest(base: Dictionary, craft: Dictionary) -> void:
	var room := int(Rules.CRAFT_ITEMS_MAX.get(craft.type,0))
	for key in craft.get("items",{}).keys():
		var total:=maxi(0,int(craft.items[key]))
		var aboard:=mini(total,room)
		if total>aboard:base.stores[key]=int(base.stores.get(key,0))+total-aboard
		if aboard>0:craft.items[key]=aboard
		else:craft.items.erase(key)
		room-=aboard

## Moves count of an item between the stores and a craft (count > 0 onto it, < 0 off it). Returns what moved.
static func load_craft(base: Dictionary, craft: Dictionary, what: String, count: int) -> int:
	if craft.get("status","home")!="home" or Rules.PLATFORMS.has(what): return 0
	if not craft.has("items"):
		craft.items = {}
	if count > 0:
		var room: int = maxi(0,int(Rules.CRAFT_ITEMS_MAX.get(craft.type, 0)) - equipment_count(craft))
		count = mini(mini(count, int(base.stores.get(what, 0))), room)
	else:
		count = -mini(-count, int(craft.items.get(what, 0)))
	if count == 0:
		return 0
	base.stores[what] = int(base.stores.get(what, 0)) - count
	craft.items[what] = int(craft.items.get(what, 0)) + count
	for d in [base.stores, craft.items]:
		if int(d.get(what, 0)) == 0:
			d.erase(what)
	return count

# Stores and craft condition travel with the campaign, including partially
# serviced weapons. Refuelling ticks twice per hour, repairs and reloads hourly.
const Intercept := preload("res://interception/rules.gd")

static func _consume(b:Dictionary,key:String) -> bool:
	if b.stores.get(key,0)<=0:return false
	b.stores[key]-=1
	if b.stores[key]==0:b.stores.erase(key)
	return true

static func service(s, at:int) -> Array:
	var news:=[]
	for c in s.crafts:
		if c.status!="home":continue
		var b:Dictionary=s.find(s.bases,c.base)
		if b.is_empty():continue
		var data:Dictionary=Rules.TRANSPORTS[c.type]
		var full_hour:=at%3600==0
		var previous:String=c.get("service","")
		var problem:=""
		c.service=""
		if c.get("damage",0)>0:
			if full_hour:c.damage-=1
			if c.damage>0:
				c.service="Repairs"
				continue
			full_hour=false
		var rearming:=false
		for w in c.get("weapons",[]):
			var rule:Dictionary=Intercept.WEAPONS.get(w.type,{})
			if rule.is_empty() or w.ammo>=rule.ammo_max:continue
			if rule.clip!="" and b.stores.get(rule.clip,0)<=0:
				problem=rule.clip
				continue
			if full_hour:
				if rule.clip!="":_consume(b,rule.clip)
				w.ammo=mini(rule.ammo_max,w.ammo+rule.rearm_rate)
				full_hour=false
			if w.ammo<rule.ammo_max:rearming=true
		if rearming:c.service="Rearming"
		elif c.get("fuel",data.fuel)<data.fuel:
			if data.has("fuel_item") and not _consume(b,data.fuel_item):
				problem="Zrbite"
			else:c.fuel=mini(data.fuel,c.fuel+data.refuel)
			if c.fuel<data.fuel:c.service="Refuelling"
		if not problem.is_empty() and c.get("shortage","")!=problem:
			var msg:="%s needs %s at %s." % [c.name,problem,b.name]
			s.add_log(msg)
			news.append({"kind":"contact","title":"Supplies required","message":msg,"target":-1})
		c.shortage=problem
		if previous!="" and c.service=="":s.add_log("%s ready at %s." % [c.name,b.name])
	return news

static func mounts(c:Dictionary) -> int:
	return Intercept.CRAFT.get(Intercept.craft_key(c.type),{}).get("weapons",0)

static func fit(b:Dictionary,c:Dictionary,slot:int,weapon:String) -> void:
	if c.status!="home" or slot<0 or slot>=mounts(c):return
	var guns:Array=c.get("weapons",[])
	if slot>guns.size():return
	if weapon!="" and (not Intercept.WEAPONS.has(weapon) or not _consume(b,weapon)):return
	if slot<guns.size():
		var old:Dictionary=guns.pop_at(slot)
		var rule:Dictionary=Intercept.WEAPONS[old.type]
		b.stores[old.type]=b.stores.get(old.type,0)+1
		if rule.clip_size>0 and old.ammo>=rule.clip_size:
			b.stores[rule.clip]=b.stores.get(rule.clip,0)+int(old.ammo)/int(rule.clip_size)
	if weapon!="":
		guns.insert(slot,{"type":weapon,"ammo":0})
		if c.get("service","")=="":c.service="Rearming"
	c.weapons=guns

static func ready(c:Dictionary) -> bool:
	return c.get("status","home")=="home" and c.get("service","")=="" and c.get("damage",0)==0

# ---- time ----

## Moves the base's life on by game time: facilities get built a day at a time, research goes on at midnight, the
## workshops and deliveries by the hour. What happened that the game tells the player of, in order:
## [{kind: "research", topic, base, learnt, can_research, can_produce, facilities}, {kind: "production", item, base,
## why: "done" / "money" / "materials"}].
static func advance(state, seconds: int) -> Array:
	var news := []
	# Legacy campaigns also need repairs and servicing after fitting new weapons.
	for half in range((int(state.clock.seconds)-seconds)/1800 + 1,int(state.clock.seconds)/1800+1):
		news.append_array(service(state,half*1800))
	var hour_before := int(state.clock.seconds - seconds) / 3600
	var hour_now := int(state.clock.seconds) / 3600
	for h in range(hour_before + 1, hour_now + 1):
		if state.has_method("advance_strategy"):
			news.append_array(state.advance_strategy(h))
		for e in Production.hour(state):
			e.kind = "production"
			news.append(e)
		if h % 24 == 0:
			preload("res://basescape/career.gd").recover(state)
			for e in Research.day(state):
				e.kind = "research"
				news.append(e)
			var GeoClock = load("res://geoscape/geo_clock.gd")
			if int(GeoClock.calendar(h * 3600).day) == 1: # the month over: its M.C. training
				train(state)
				if state.has_method("settle_month"):
					var row: Dictionary = state.settle_month(h*3600)
					if not row.is_empty(): news.append({"kind":"budget","row":row})
	for base in state.bases:
		ensure(state, base)
		var day_before := int(base.get("clock", state.clock.seconds - seconds)) / 86400
		var day_now := int(state.clock.seconds) / 86400
		base.clock = state.clock.seconds
		for i in maxi(0, day_now - day_before):
			for f in base.fac:
				if int(f.days) > 0:
					f.days = int(f.days) - 1
					if int(f.days) == 0:
						state.add_log("%s completed at %s." % [f.type, base.name])
						news.append({"kind":"facility","base":base.id,"facility":f.type})
		var hours := seconds / 3600.0
		var arrivals := []
		for t in base.transfers.duplicate():
			t.hours = float(t.hours) - hours
			if float(t.hours) <= 0.0:
				_arrive(state, base, t)
				base.transfers.erase(t)
				arrivals.append("%d × %s" % [t.count, t.what])
		if not arrivals.is_empty():
			news.append({"kind":"arrivals","base":base.id,"location":base.name,"names":arrivals})
		refresh_counts(state, base)
	return news

## An aquanaut in M.C. training, or out of it: in, while the base's M.C. Labs have a place free.
static func toggle_training(state, base: Dictionary, x: Dictionary) -> String:
	if x.get("training", false):
		x.erase("training")
	elif used(state, base, "psi") >= capacity(base, "psi"):
		return "NO M.C. TRAINING PLACES FREE!"
	else:
		x.training = true
	refresh_counts(state, base)
	return ""

## The month's M.C. training, at its end: each aquanaut in training at a base with an M.C. Lab gains M.C. skill, much
## the first time (16 to 24, which shows the M.C. strength), then 5 to 12 up to 50, then 1 to 3 (OpenXcom's numbers,
## as the UFOpaedia gives the game's). M.C. strength never changes.
static func train(state, rng: RandomNumberGenerator = null) -> void:
	if rng == null:
		rng = RandomNumberGenerator.new()
		rng.seed = int(state.clock.seconds)
	for base in state.bases:
		if capacity(base, "psi") <= 0:
			continue
		for x in soldiers_of(state, base):
			if not x.get("training", false):
				continue
			var st: Dictionary = x.get("stats", {})
			var skill := int(st.get("psi_skill", 0))
			var gain := rng.randi_range(16, 24) if skill <= 16 else (rng.randi_range(5, 12) if skill <= 50 else (
				rng.randi_range(1, 3) if skill < 100 else 0))
			st.psi_skill = mini(100, skill + gain)
			x.stats = st
			x.psi_gain = maxi(0, st.psi_skill - skill)

## The counts the 3D base shows: aliens held, aquanauts in M.C. training.
static func refresh_counts(state, base: Dictionary) -> void:
	base.aliens = aliens_held(base)
	base.in_training = soldiers_of(state, base).filter(func(x): return x.get("training", false)).size()

## Live aliens in the base's stores (each race and rank an item of kind "live").
static func aliens_held(base: Dictionary) -> int:
	var n := 0
	for name in base.get("stores", {}):
		if Rules.item(name).get("kind", "") == "live":
			n += int(base.stores[name])
	return n

static func _arrive(state, base: Dictionary, t: Dictionary) -> void:
	match t.kind:
		"item":
			base.stores[t.what] = int(base.stores.get(t.what, 0)) + int(t.count)
		"scientist", "engineer":
			base[t.kind + "s"] = int(base.get(t.kind + "s", 0)) + int(t.count)
		"soldier":
			if t.has("id"): # one sent from another base
				var x: Dictionary = state.find(state.soldiers, int(t.id))
				if not x.is_empty():
					x.base = base.id
			else:
				for i in int(t.count):
					new_soldier(state, base)
		"craft":
			if t.has("id"): # one sent from another base, with what it carries
				var c: Dictionary = state.find(state.crafts, int(t.id))
				if not c.is_empty():
					c.base = base.id
					c.status = "home"
					c.lat = base.lat
					c.lon = base.lon
			else:
				var kind: Dictionary = (state.get_script() as Script).get_script_constant_map().get("CRAFT_TYPES", {}).get(t.what, {})
				var n: int = state.crafts.filter(func(c): return c.type == t.what).size() + 1
				var dry:bool=state.strategy.get("classic",false) and kind.has("fuel_item")
				state.crafts.append({"id": state.take_id(), "type": t.what, "name": "%s-%d" % [kind.get("name",
					String(t.what).capitalize()), n], "base": base.id, "lat": base.lat, "lon": base.lon, "status": "home",
					"fuel": 0 if dry else int(kind.get("fuel", 1400)), "service":"Refuelling" if dry else "", "target": {}, "items": {}})
	if not t.get("quiet", false):
		state.add_log("%d %s arrived at %s." % [int(t.count), t.what, base.name])

const FIRST := ["Ana", "Kenji", "Mara", "Pierre", "Ingrid", "Tomas", "Ada", "Liam", "Sofia", "Yusuf", "Mei", "Ivan",
	"Nadia", "Carlos", "Freya", "Kwame", "Elena", "Raj", "Hana", "Olaf"]
const LAST := ["Ruiz", "Sato", "Olsen", "Dubois", "Berg", "Novak", "Mensah", "Byrne", "Costa", "Demir", "Chen",
	"Petrov", "Haddad", "Silva", "Lund", "Owusu", "Rossi", "Patel", "Kim", "Larsen"]

## A new aquanaut, with stats in the game's starting ranges.
static func new_soldier(state, base: Dictionary) -> Dictionary:
	var n: int = state.take_id()
	var rng := RandomNumberGenerator.new()
	rng.seed = n * 7919 + int(state.clock.seconds) + int(state.strategy.get("seed",0))
	var s := {"id": n, "name": "%s %s" % [FIRST[rng.randi() % FIRST.size()], LAST[rng.randi() % LAST.size()]],
		"base": base.id, "craft": -1, "rank": "Seaman", "armour": "Diving Suit", "missions": 0, "kills": 0,
		"dead": false, "stats": {"tu": rng.randi_range(50, 60), "stamina": rng.randi_range(40, 70),
		"health": rng.randi_range(25, 40), "bravery": rng.randi_range(1, 6) * 10, "reactions": rng.randi_range(30, 60),
		"firing": rng.randi_range(40, 70), "throwing": rng.randi_range(50, 80), "strength": rng.randi_range(20, 40),
		"melee": rng.randi_range(20, 40), "psi_strength": rng.randi_range(0, 100), "psi_skill": 0}}
	state.soldiers.append(s)
	return s
