extends RefCounted
## Manufacture, as the original works it (the decompile's hourly tick; the projects from tech_rules.gd):
##
## - A project may be made once all its "needs" are known; one of each at a base at a time.
## - Started, the first unit is paid for at once, its money and special materials; a project holds its workshop space
##   from then on, engineers or not. Workshop space: 50 a finished workshop, less each project's engineers and space.
## - Each hour every engineer on a project takes an hour off the unit under way; when it is done the unit goes to the
##   stores (or a new craft to the base), or are sold, then the next is paid for: materials checked first,
##   money last. Short of either, or with all the units made, the project ends.
## - Stopped, the unit under way is lost; units made stay.

const Tech := preload("res://basescape/tech_rules.gd")
const Rules := preload("res://basescape/base_rules.gd")

static func project(name: String) -> Dictionary:
	return Tech.MANUFACTURE.get(name, {})

static func projects(state, base: Dictionary) -> Array:
	return state.manufacture.filter(func(m): return int(m.get("base", base.id)) == int(base.id))

## What may be made, anywhere, now: every project whose research is known.
static func possible(state) -> Array:
	var out := []
	for name in Tech.MANUFACTURE:
		if (Tech.MANUFACTURE[name].get("needs", []) as Array).all(func(n): return n in state.researched):
			out.append(name)
	return out

## What may be begun at the base: possible, and not under way there already.
static func available(state, base: Dictionary) -> Array:
	var on := projects(state, base).map(func(m): return m.item)
	return possible(state).filter(func(n): return not n in on)

static func engineers_on(state, base: Dictionary) -> int:
	var n := 0
	for m in projects(state, base):
		n += int(m.get("engineers", 0))
	return n

static func engineers_free(state, base: Dictionary) -> int:
	return int(base.get("engineers", 0)) - engineers_on(state, base)

static func space_free(state, base: Dictionary) -> int:
	var n := 0
	for f in base.get("fac", []):
		if int(f.days) <= 0:
			n += int(Rules.facility(f.type).get("workshops", 0))
	for m in projects(state, base):
		n -= int(m.get("engineers", 0)) + int(project(m.item).get("space", 0))
	return n

## Sub pens free for a craft to be made: pens, less craft at the base, on their way, and still to be made there.
static func pens_free(state, base: Dictionary) -> int:
	var Ops = load("res://basescape/base_ops.gd")
	var n: int = Ops.capacity(base, "crafts") - int(Ops.used(state, base, "crafts"))
	for m in projects(state, base):
		if project(m.item).get("craft", false):
			n -= int(m.total) - int(m.produced)
	return n

## Why one unit could not be paid for now ("" if it can): the materials first, the money last, as the game asks.
static func short_of(state, base: Dictionary, name: String) -> String:
	var p := project(name)
	var why := ""
	for item in p.get("uses", {}):
		if int(base.get("stores", {}).get(item, 0)) < int(p.uses[item]):
			why = "materials"
	if int(state.funds) < int(p.get("cost", 0)):
		why = "money"
	return why

static func _pay(state, base: Dictionary, name: String) -> void:
	var p := project(name)
	for item in p.get("uses", {}):
		base.stores[item] = int(base.stores.get(item, 0)) - int(p.uses[item])
		if int(base.stores[item]) <= 0:
			base.stores.erase(item)
	state.funds -= int(p.get("cost", 0))

## Begins making units of a project at the base, the first paid for now. "" when begun, else the game's message.
static func start(state, base: Dictionary, name: String, total := 1) -> String:
	var p := project(name)
	if p.is_empty() or not name in available(state, base):
		return "CANNOT PRODUCE THIS!"
	if short_of(state, base, name) == "money":
		return "NOT ENOUGH MONEY!"
	if short_of(state, base, name) == "materials":
		return "NOT ENOUGH SPECIAL MATERIALS!"
	if p.get("craft", false) and pens_free(state, base) < 1:
		return "NO FREE SUB PENS FOR CRAFT PRODUCTION!"
	if int(p.get("space", 0)) > space_free(state, base):
		return "NOT ENOUGH WORK SPACE AVAILABLE!"
	_pay(state, base, name)
	state.manufacture.append({"item": name, "base": int(base.id), "engineers": 0, "hours_left": int(p.hours),
		"produced": 0, "total": maxi(1, total)})
	return ""

## Puts n engineers on it, as many as are free and as the workshops hold.
static func set_engineers(state, base: Dictionary, m: Dictionary, n: int) -> void:
	var most := int(m.engineers) + mini(engineers_free(state, base), space_free(state, base))
	m.engineers = clampi(n, 0, most)

## How many to make in all: no fewer than one more than are made; a craft, no more than the pens free take.
static func set_total(state, base: Dictionary, m: Dictionary, n: int) -> String:
	n = maxi(n, int(m.produced) + 1)
	if project(m.item).get("craft", false) and n > int(m.total) and n - int(m.total) > pens_free(state, base):
		return "NO FREE SUB PENS FOR CRAFT PRODUCTION!"
	m.infinite = false
	m.total = mini(n, 32767)
	return ""

static func stop(state, m: Dictionary) -> void:
	state.manufacture.erase(m)

## Hours to finish all of it at the present engineers (-1: none on it).
static func hours_left(m: Dictionary) -> int:
	var e := int(m.get("engineers", 0))
	if e <= 0 or m.get("infinite",false):
		return -1
	var unit := int(project(m.item).get("hours", 1))
	var work := int(m.hours_left) + (int(m.total) - int(m.produced) - 1) * unit
	return ceili(float(work) / e)

## An hour of the workshops everywhere. What ended: [{item, base, why: "done" / "money" / "materials"}].
static func hour(state) -> Array:
	var out := []
	for m in state.manufacture.duplicate():
		var e := int(m.get("engineers", 0))
		if e <= 0:
			continue
		var base: Dictionary = state.find(state.bases, int(m.base))
		if base.is_empty():
			state.manufacture.erase(m)
			continue
		m.hours_left = int(m.hours_left) - e
		if int(m.hours_left) >= 1:
			continue
		var p := project(m.item)
		var why := ""
		while int(m.hours_left)<=0:
			m.hours_left = int(m.hours_left) + maxi(1,int(p.hours))
			m.produced = int(m.produced) + 1
			_deliver(state, base, p, m.get("sell",false))
			if int(m.produced) >= int(m.total) and not m.get("infinite",false):
				why = "done"
				break
			why = short_of(state, base, m.item)
			if why!="":break
			_pay(state, base, m.item)
		if why != "":
			state.manufacture.erase(m)
			out.append({"item": m.item, "base": int(base.id), "why": why})
			if why == "done":
				state.add_log("Production of %s at %s is complete." % [m.item, base.name])
			else:
				state.add_log("Not enough %s to produce %s at %s." % ["money" if why == "money" else "special materials",
					m.item, base.name])
	return out

## A unit made: into the stores, or a new craft at the base.
static func _deliver(state, base: Dictionary, p: Dictionary, sell:=false) -> void:
	for what in p.get("makes", {}):
		var n := int(p.makes[what])
		if p.get("craft", false):
			var Ops = load("res://basescape/base_ops.gd")
			for i in n:
				Ops._arrive(state, base, {"kind": "craft", "what": what, "count": 1, "quiet": true})
		elif sell:
			state.funds+=n*int(Rules.item(what).get("sell",0))
		else:
			base.stores[what] = int(base.stores.get(what, 0)) + n
