extends RefCounted
## Transfers between bases, as the original works them (the decompile's transfer screen and cost):
##
## - The distance is the straight line between the two bases through a globe of radius 1024, cut to a whole number.
## - Everything sent arrives together, 6 hours and a further hour for every 200 of that distance (6 to 16 hours).
## - The cost is the distance times a twentieth of the weight sent, cut once on the total: 5 an aquanaut, scientist,
##   engineer or live alien, 25 a craft, 20 an alien corpse, 1 any other item.
## - The receiving base must have room for it: quarters for the people (and a craft's crew), a free sub pen for a
##   craft, store space for the items, alien containment for live aliens; room counts what is on its way there too.
## - A craft goes with its crew and what it carries; a craft that is out cannot go. An aquanaut sent leaves M.C.
##   training.
## - No more than 100 deliveries may be on their way at once, purchases and transfers together.

const Rules := preload("res://basescape/base_rules.gd")
const Ops := preload("res://basescape/base_ops.gd")

const QUEUE := 100

static func distance(a: Dictionary, b: Dictionary) -> int:
	var pa := _point(float(a.lat), float(a.lon))
	var pb := _point(float(b.lat), float(b.lon))
	return int(pa.distance_to(pb))

static func _point(lat: float, lon: float) -> Vector3:
	var la := deg_to_rad(lat)
	var lo := deg_to_rad(lon)
	return Vector3(cos(la) * cos(lo), sin(la), cos(la) * sin(lo)) * 1024.0

static func hours(a: Dictionary, b: Dictionary) -> int:
	return 6 + distance(a, b) * 5 / 1000

## A pick: {"soldiers": [ids], "crafts": [ids], "scientist": n, "engineer": n, "items": {name: n}}.
static func empty_pick() -> Dictionary:
	return {"soldiers": [], "crafts": [], "scientist": 0, "engineer": 0, "items": {}}

static func weight(state, pick: Dictionary) -> int:
	var w: int = 5 * (pick.soldiers.size() + int(pick.scientist) + int(pick.engineer)) + 25 * pick.crafts.size()
	for name in pick.items:
		var kind: String = Rules.item(name).get("kind", "")
		w += int(pick.items[name]) * (5 if kind == "live" else (20 if kind == "corpse" else 1))
	return w

static func cost(state, a: Dictionary, b: Dictionary, pick: Dictionary) -> int:
	return weight(state, pick) * distance(a, b) * 5 / 100

## The deliveries on their way, at every base.
static func queued(state) -> int:
	var n := 0
	for b in state.bases:
		n += b.get("transfers", []).size()
	return n

## How many deliveries the pick makes: one an item, an aquanaut, a craft, the scientists, the engineers.
static func records(state, pick: Dictionary) -> int:
	var n: int = pick.items.size() + pick.soldiers.size() + pick.crafts.size()
	n += (1 if int(pick.scientist) > 0 else 0) + (1 if int(pick.engineer) > 0 else 0)
	for id in pick.crafts:
		n += Ops.crew_of(state, state.find(state.crafts, int(id))).filter(func(s): return not int(s.id) in pick.soldiers).size()
	return n

## The aquanauts going: those picked and the crews of the craft picked.
static func _people(state, pick: Dictionary) -> Array:
	var ids := {}
	for id in pick.soldiers:
		ids[int(id)] = true
	for id in pick.crafts:
		for s in Ops.crew_of(state, state.find(state.crafts, int(id))):
			ids[int(s.id)] = true
	return ids.keys()

## Why the pick may not go to the base ("" if it may): the game's messages.
static func why_not(state, from: Dictionary, to: Dictionary, pick: Dictionary) -> String:
	if int(from.id) == int(to.id):
		return "CANNOT TRANSFER TO THE SAME BASE!"
	var people := _people(state, pick).size() + int(pick.scientist) + int(pick.engineer)
	if people > 0 and Ops.used(state, to, "personnel") + people > Ops.capacity(to, "personnel"):
		return "NO FREE ACCOMODATION!"
	if pick.crafts.size() > 0 and Ops.used(state, to, "crafts") + pick.crafts.size() > Ops.capacity(to, "crafts"):
		return "NO FREE SUB PENS FOR TRANSFER!"
	var space := 0.0
	var live := 0
	for name in pick.items:
		space += Rules.item(name).size * int(pick.items[name])
		if Rules.item(name).get("kind", "") == "live":
			live += int(pick.items[name])
	if space > 0.0 and Ops.used(state, to, "storage") + space > Ops.capacity(to, "storage") + 0.0001:
		return "NOT ENOUGH STORE SPACE!"
	if live > 0 and Ops.capacity(to, "aliens") <= 0:
		return "NO ALIEN CONTAINMENT FOR TRANSFER!"
	if queued(state) + records(state, pick) > QUEUE:
		return "NOT ENOUGH TRANSFER SUPPORT!"
	if int(state.funds) < cost(state, from, to, pick):
		return "NOT ENOUGH MONEY!"
	return ""

## Sends the pick: paid for, taken from the base, on its way. "" when sent, else why not.
static func send(state, from: Dictionary, to: Dictionary, pick: Dictionary) -> String:
	for id in pick.crafts:
		var c: Dictionary = state.find(state.crafts, int(id))
		if c.is_empty() or int(c.base) != int(from.id) or c.status != "home":
			return "CRAFT NOT AT BASE!"
	for id in pick.soldiers:
		var s: Dictionary = state.find(state.soldiers, int(id))
		if s.is_empty() or int(s.base) != int(from.id) or s.dead:
			return "CANNOT TRANSFER!"
	if int(pick.scientist) > int(from.scientists) - _busy(state, from, "scientist") \
			or int(pick.engineer) > int(from.engineers) - _busy(state, from, "engineer"):
		return "NOT ENOUGH STAFF!"
	for name in pick.items:
		if int(from.stores.get(name, 0)) < int(pick.items[name]):
			return "NOT ENOUGH ITEMS!"
	var why := why_not(state, from, to, pick)
	if why != "":
		return why
	var h := hours(from, to)
	state.funds -= cost(state, from, to, pick)
	for id in pick.crafts:
		var c: Dictionary = state.find(state.crafts, int(id))
		c.base = -1
		c.status = "transit"
		to.transfers.append({"kind": "craft", "id": int(c.id), "what": c.type, "count": 1, "hours": h})
	for id in _people(state, pick):
		var s: Dictionary = state.find(state.soldiers, int(id))
		if not int(s.craft) in pick.crafts.map(func(x): return int(x)):
			s.craft = -1
		s.base = -1
		s.erase("training")
		to.transfers.append({"kind": "soldier", "id": int(s.id), "what": s.name, "count": 1, "hours": h})
	for kind in ["scientist", "engineer"]:
		if int(pick[kind]) > 0:
			from[kind + "s"] = int(from[kind + "s"]) - int(pick[kind])
			to.transfers.append({"kind": kind, "what": kind.capitalize() + "s", "count": int(pick[kind]), "hours": h})
	for name in pick.items:
		var n := int(pick.items[name])
		if n <= 0:
			continue
		from.stores[name] = int(from.stores[name]) - n
		if int(from.stores[name]) <= 0:
			from.stores.erase(name)
		to.transfers.append({"kind": "item", "what": name, "count": n, "hours": h})
	state.add_log("Transfer from %s to %s: arriving in %d hours." % [from.name, to.name, h])
	return ""

## Scientists or engineers at work (on research or production), who may not be sent.
static func _busy(state, base: Dictionary, kind: String) -> int:
	var n := 0
	for p in (state.research if kind == "scientist" else state.manufacture):
		if int(p.get("base", -1)) == int(base.id):
			n += int(p.get("scientists" if kind == "scientist" else "engineers", 0))
	return n

static func free_staff(state, base: Dictionary, kind: String) -> int:
	return int(base.get(kind + "s", 0)) - _busy(state, base, kind)
