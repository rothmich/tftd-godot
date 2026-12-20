extends RefCounted
## Research, as the original works it (the decompile's daily tick, start and completion; the tree from tech_rules.gd):
##
## - A topic is offered at a base when it is not known (or still has a free or hidden topic to give), all of its
##   "needs" are known or a known topic "unlocks" it, all of its "requires" are known, it is not hidden, it is not under
##   way at this base, and, if it needs its item, the item is in this base's stores.
## - Started, its real cost is drawn: half the listed cost and up to the listed cost more (50% to 150%). A live alien
##   is taken from the stores then. The project stays until it is finished (the original has no way to cancel one).
## - Each day at midnight every scientist on it takes a day off what is left; the day they reach it, it is finished and
##   they are free again.
## - Finished: the topic is known, its "lookup" too; one unknown topic of its "free" list at random; its "unlocks" and
##   whatever it opens are offered; topics of no cost are learnt at once as they become available.

const Tech := preload("res://basescape/tech_rules.gd")
const Rules := preload("res://basescape/base_rules.gd")

static func known(state, topic: String) -> bool:
	return topic in state.researched

static func topic(name: String) -> Dictionary:
	return Tech.RESEARCH.get(name, {})

## The projects under way at a base.
static func projects(state, base: Dictionary) -> Array:
	return state.research.filter(func(r): return int(r.get("base", base.id)) == int(base.id))

## Scientists on projects at the base; scientists free; laboratory space free (50 a finished laboratory).
static func scientists_on(state, base: Dictionary) -> int:
	var n := 0
	for r in projects(state, base):
		n += int(r.get("scientists", 0))
	return n

static func scientists_free(state, base: Dictionary) -> int:
	return int(base.get("scientists", 0)) - scientists_on(state, base)

static func lab_space_free(state, base: Dictionary) -> int:
	var labs := 0
	for f in base.get("fac", []):
		if int(f.days) <= 0:
			labs += int(Rules.facility(f.type).get("labs", 0))
	return labs - scientists_on(state, base)

## Whether a topic still has something to give though known: a free topic, or a hidden one it unlocks, not known yet.
static func _still_gives(state, name: String) -> bool:
	var t := topic(name)
	for f in t.get("free", []):
		if not known(state, f):
			return true
	for u in t.get("unlocks", []):
		if topic(u).get("hidden", false) and not known(state, u):
			return true
	return false

## Topics a known topic unlocks.
static func _unlocked(state) -> Dictionary:
	var out := {}
	for k in state.researched:
		for u in topic(k).get("unlocks", []):
			out[u] = true
	return out

## Whether the topic may be begun at the base now.
static func can_start(state, base: Dictionary, name: String, unlocked := {}) -> bool:
	var t := topic(name)
	if t.is_empty() or t.get("hidden", false) or int(t.get("cost", 0)) <= 0:
		return false
	if known(state, name) and not _still_gives(state, name):
		return false
	if unlocked.is_empty():
		unlocked = _unlocked(state)
	if not unlocked.has(name):
		for n in t.get("needs", []):
			if not known(state, n):
				return false
	for n in t.get("requires", []):
		if not known(state, n):
			return false
	for r in projects(state, base):
		if r.topic == name:
			return false
	if t.get("item", false) and int(base.get("stores", {}).get(name, 0)) <= 0:
		return false
	return true

## The topics that may be begun at the base, in the game's order.
static func available(state, base: Dictionary) -> Array:
	var unlocked := _unlocked(state)
	var out := []
	for name in Tech.RESEARCH:
		if can_start(state, base, name, unlocked):
			out.append(name)
	return out

## Begins a topic: its real cost drawn, a live alien taken from the stores. The project, or {} if it may not be.
static func start(state, base: Dictionary, name: String, rng: RandomNumberGenerator = null) -> Dictionary:
	if not can_start(state, base, name):
		return {}
	var cost := int(topic(name).cost)
	var roll: int = (rng.randi_range(0, cost) if rng else randi_range(0, cost))
	var r := {"topic": name, "base": int(base.id), "scientists": 0, "left": roll + cost / 2, "cost": cost}
	if topic(name).get("consumes", false):
		base.stores[name] = int(base.stores.get(name, 0)) - 1
		if int(base.stores[name]) <= 0:
			base.stores.erase(name)
	r.initial = r.left
	state.research.append(r)
	if base.has("queue"): base.queue.erase(name)
	return r

## Puts n scientists on the project, as many as are free and as the laboratories hold.
static func set_scientists(state, base: Dictionary, r: Dictionary, n: int) -> void:
	var most := int(r.get("scientists", 0)) + mini(scientists_free(state, base), lab_space_free(state, base))
	r.scientists = clampi(n, 0, mini(most, 255))

## The progress word the game shows: None, Unknown, Poor, Average, Good, Excellent (the decompile's test, on whole
## numbers: the share of the listed cost done against a third of it, then scientists to listed cost in hundredths).
static func progress_word(r: Dictionary) -> String:
	var s := int(r.get("scientists", 0))
	var c := maxi(1, int(r.get("cost", 1)))
	if s == 0:
		return "None"
	if c - int(r.get("left", c)) <= c / 3:
		return "Unknown"
	var k := s * 100 / c
	return "Excellent" if k > 25 else ("Good" if k > 13 else ("Average" if k > 7 else "Poor"))

## A day of research everywhere (at midnight). What was finished: [{topic, base, learnt: [...], can_research: [...],
## can_produce: [...], facilities: [...]}].
static func day(state, rng: RandomNumberGenerator = null) -> Array:
	var done := []
	for r in state.research.duplicate():
		var s := int(r.get("scientists", 0))
		if s <= 0:
			continue
		if s < int(r.left):
			r.left = int(r.left) - s
			continue
		state.research.erase(r)
		var base: Dictionary = state.find(state.bases, int(r.base))
		var report := finish(state, r.topic, base, rng)
		report.base = int(r.base)
		done.append(report)
		state.add_log("Research completed: %s." % r.topic)
	for b in state.bases:
		for name in b.get("queue",[]).duplicate():
			if known(state,name) and not _still_gives(state,name):
				b.queue.erase(name)
				continue
			var free := mini(scientists_free(state,b),lab_space_free(state,b))
			if free <= 0: break
			if not can_start(state,b,name): continue
			var next := start(state,b,name,rng)
			if next.is_empty(): continue
			set_scientists(state,b,next,free)
			state.add_log("%s started at %s with %d scientists." % [name,b.name,next.scientists])
			done.append({"topic":name,"base":b.id,"queued":true})
	return done

## Learns a topic and what follows from it. Returns what was learnt and what may now be researched and made.
static func finish(state, name: String, base := {}, rng: RandomNumberGenerator = null) -> Dictionary:
	var could_research := {}
	if not base.is_empty():
		for n in available(state, base):
			could_research[n] = true
	var could_make := {}
	var Production = load("res://basescape/base_production.gd")
	for n in Production.possible(state):
		could_make[n] = true
	var could_build := _facilities(state)
	var learnt := []
	_learn(state, name, learnt)
	var t := topic(name)
	if t.has("lookup"):
		_learn(state, t.lookup, learnt)
	var free: Array = (t.get("free", []) as Array).filter(func(f): return not known(state, f))
	if not free.is_empty():
		var pick: String = free[(rng.randi() if rng else randi()) % free.size()]
		_learn(state, pick, learnt)
		if topic(pick).has("lookup"):
			_learn(state, topic(pick).lookup, learnt)
	for u in t.get("unlocks", []):
		var h := topic(u)
		if h.get("hidden", false) and not known(state, u) and (h.get("requires", []) as Array).all(func(q): return known(state, q)):
			_learn(state, u, learnt)
	_cascade(state, learnt)
	var out := {"topic": name, "learnt": learnt, "can_research": [], "can_produce": [], "facilities": []}
	if not base.is_empty():
		out.can_research = available(state, base).filter(func(n): return not could_research.has(n))
	out.can_produce = Production.possible(state).filter(func(n): return not could_make.has(n))
	out.facilities = _facilities(state).filter(func(n): return not could_build.has(n))
	return out

static func _learn(state, name: String, learnt: Array) -> void:
	if not known(state, name):
		state.researched.append(name)
		learnt.append(name)
		var points := int(topic(name).get("points",0))
		state.research_points += points
		state.score += points
		state.set_meta("points",state.research_points)

## Topics of no cost (not hidden, needing no item) are learnt as soon as they may be.
static func _cascade(state, learnt: Array) -> void:
	var again := true
	while again:
		again = false
		var unlocked := _unlocked(state)
		for name in Tech.RESEARCH:
			var t: Dictionary = Tech.RESEARCH[name]
			if known(state, name) or int(t.get("cost", 0)) > 0 or t.get("hidden", false) or t.get("item", false):
				continue
			var ok: bool = unlocked.has(name) or (t.get("needs", []) as Array).all(func(n): return known(state, n))
			if ok and (t.get("requires", []) as Array).all(func(n): return known(state, n)):
				_learn(state, name, learnt)
				again = true

## The facilities whose research is known (or that need none).
static func _facilities(state) -> Array:
	var out := []
	for name in Rules.FACILITY_ORDER:
		var need: String = Rules.facility(name).get("needs", "")
		if need == "" or known(state, need):
			out.append(name)
	return out

static func plan(state, base: Dictionary, name: String) -> bool:
	if not base.has("queue"): base.queue = []
	if name in base.queue:
		base.queue.erase(name)
		return false
	if not can_start(state,base,name): return false
	base.queue.append(name)
	return true

static func progress(r: Dictionary) -> String:
	if int(r.scientists) == 0: return "Paused"
	var left := maxi(1,int(r.left))
	var days := ceili(float(left)/int(r.scientists))
	var full := maxi(left,int(r.get("initial",r.cost)))
	return "%d%%  %dd" % [100*(full-left)/full,days]
