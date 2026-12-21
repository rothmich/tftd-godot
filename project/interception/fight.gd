extends RefCounted
## One USO interception, as rules alone (no nodes): the original's fight (docs/interception.md Part 1) with our hybrid
## additions (Part 2): up to 4 craft against one USO, each craft's stance holding a range band, its weapons firing on
## their stance's reload, the USO's one gun and its shared countdown and break-off timer, the escape, crippled and
## destroyed; and the live orders fire now, evade and dive/climb with their exact costs and cooldowns.
## step() advances one step (0.1 s at 1x) and returns what happened in it as events, for the 3D scene to show.
##
## Events (Dictionary, "kind" plus):
##   fire         craft, weapon, torpedo (id), snap (bool), chance
##   torpedo_hit  torpedo, craft, damage, uso_state           torpedo_miss   torpedo, craft
##   torpedo_past torpedo (the USO was crippled first: no roll)  torpedo_spent  torpedo (its run ended)
##   uso_charge   target, steps                               uso_fire  target, hit, damage, degraded, chance
##   lock         target (-1 when broken), why
##   forced_back  craft          craft_lost  craft             craft_left  craft, why ("disengaged" | "outrun" | "fuel")
##   out_of_ammo  craft (every launcher empty: it disengages)  hold  craft, weapon, on
##   craft_joined craft          evade  craft                 dive  craft, to_layer       arrived  craft, layer
##   uso_cross    to_layer       uso_crossed layer            uso_escaping            uso_crippled  by
##   uso_destroyed by            refused craft, order, why    end  result

const R := preload("res://interception/rules.gd")

var rng := RandomNumberGenerator.new()
var difficulty := 0
var depth := 2
var steps := 0
var over := false
var end_result := ""

## The USO: type, data (R.USOS entry), damage, state, countdown, break_off, escaping, target, reacquire, charging,
## degrade_pending, immune, layer, y (0 upper .. 1 lower), crossing, follow_wait, last_hitter, shot_down_by, id
var uso := {}
var crafts: Array = []        # each: see _make_craft
var waiting: Array = []       # set-ups of craft waiting for a place (the cap of 4)
var torpedoes: Array = []     # in flight: id, craft, weapon, left, flown, run, speed, chance, fate, accuracy
var cap := R.MAX_CRAFTS       # places in this fight (4 less those fighting other USOs)
var _next_torpedo := 1
var _events: Array = []
var _half_tick := false
var shot_log: Array = []        # the USO's shots: {hit, degraded} (tests)

## setup: {uso: {id, type, damage}, crafts: [{id, type, name, weapons: [{type, ammo}], damage, stance, approach}],
## depth (1..4)}; approach "across" starts a craft in the other layer if it may go there (it then gets the first shot).
func _init(setup := {}, seed_ := 0, difficulty_ := 0, fighting_elsewhere := 0) -> void:
	if seed_ != 0:
		rng.seed = seed_
	else:
		rng.randomize()
	difficulty = clampi(difficulty_, 0, 4)
	depth = clampi(int(setup.get("depth", 2)), 1, 4)
	cap = R.places_free(fighting_elsewhere)
	var u: Dictionary = setup.get("uso", {})
	var key := R.uso_key(str(u.get("type", "Survey Ship")))
	if key == "":
		key = "Survey Ship"
	var data: Dictionary = R.USOS[key]
	var layers: Array = R.LAYERS[depth]
	uso = {"id": u.get("id", -1), "contact_name": u.get("contact_name",key), "type": key, "data": data, "damage": int(u.get("damage", 0)), "state": "fighting",
		"countdown": R.USO_CHARGE_STEPS, "break_off": R.break_off_steps(int(data.break_off), difficulty, rng),
		"escaping": false, "target": -1, "reacquire": 0, "charging": false, "degrade_pending": false,
		"immune": false, "layer": int(layers[2]), "y": float(layers[2]), "crossing": 0, "follow_wait": -1,
		"last_hitter": -1, "shot_down_by": -1, "shots": 0, "hits": 0, "cross_to": 0, "hits_on_craft": 0}
	uso.state = R.uso_state(uso.damage, data.damage_max)
	for c in setup.get("crafts", []):
		add_craft(c)

## A craft joins (at 640 units on its own bearing), or waits for a place; false if it waits or cannot fight here.
func add_craft(c: Dictionary) -> bool:
	var key := R.craft_key(str(c.get("type", "BARRACUDA")))
	if key == "":
		key = "BARRACUDA"
	var data: Dictionary = R.CRAFT[key]
	if int(R.LAYERS[depth][0]) > int(data.max_depth) and int(R.LAYERS[depth][1]) > int(data.max_depth):
		return false # too deep for it in either layer ("UNABLE TO ENGAGE ENEMY AT THIS DEPTH")
	if uso.escaping and int(data.speed) <= int(uso.data.speed):
		return false # it can't catch an escaping USO
	if active_count() >= cap:
		waiting.append(c)
		return false
	var slot := _free_slot()
	var craft := _make_craft(c, key, data, slot)
	crafts.append(craft)
	if steps > 0:
		_emit({"kind": "craft_joined", "craft": crafts.size() - 1})
	return true

func _free_slot() -> int:
	var used := {}
	for c in crafts:
		if not c.gone:
			used[c.slot] = true
	for s in R.MAX_CRAFTS:
		if not used.has(s):
			return s
	return 0

func _make_craft(c: Dictionary, key: String, data: Dictionary, slot: int) -> Dictionary:
	var weapons := []
	for w in c.get("weapons", []):
		var wk := R.weapon_key(str(w.get("type", "")))
		if wk == "":
			continue
		var wd: Dictionary = R.WEAPONS[wk]
		weapons.append({"type": wk, "data": wd, "ammo": clampi(int(w.get("ammo", wd.ammo_max)), 0, int(wd.ammo_max)),
			"countdown": 0, "set_reload": 0, "muzzle": 0, "debt": false, "hold": bool(w.get("hold", false))})
	var stance := str(c.get("stance", "standoff"))
	if not R.STANCES.has(stance):
		stance = "standoff"
	var layer: int = uso.layer
	if str(c.get("approach", "")) == "across" and _layer_ok(data, 1 - uso.layer):
		layer = 1 - uso.layer
		if active_count() == 0:
			uso.countdown = R.uso_countdown(int(uso.data.reload), difficulty, rng) # the craft gets the first shot
	return {"id": c.get("id", crafts.size()), "type": key, "name": str(c.get("name", data.name)), "data": data,
		"damage": clampi(int(c.get("damage", 0)), 0, int(data.damage_max)), "stance": stance, "weapons": weapons,
		"r": float(R.START_DIST), "vel": 0, "layer": layer, "y": float(layer), "slot": slot,
		"evade": 0, "evade_cd": 0, "dive": 0, "dive_cd": 0, "dive_to": layer, "ambush": 0, "chase": 0,
		"gone": false, "why": "", "lost": false, "shots": 0, "hits": 0}

func _layer_ok(data: Dictionary, layer: int) -> bool:
	return int(R.LAYERS[depth][layer]) <= int(data.max_depth)

func active_count() -> int:
	var n := 0
	for c in crafts:
		if not c.gone:
			n += 1
	return n

# ---- geometry ----

## The true 3D range in units between hull centres: the horizontal range and the layers' vertical gap.
func range_of(i: int) -> float:
	var c: Dictionary = crafts[i]
	var dz: float = (float(c.y) - float(uso.y)) * R.LAYER_SEPARATION
	return sqrt(float(c.r) * float(c.r) + dz * dz)

func across(i: int) -> bool:
	return absf(float(crafts[i].y) - float(uso.y)) > 0.5

func uso_reach() -> int:
	return 8 * int(uso.data.range) if int(uso.data.power) > 0 else 0

## The range a stance aims for (the original's targets, recomputed every step).
func stance_target(i: int) -> int:
	var c: Dictionary = crafts[i]
	match c.stance:
		"cautious", "standard":
			var best := -1
			for w in c.weapons:
				if w.ammo <= 0 or w.hold:
					continue
				var reach := 8 * int(w.data.range)
				if best < 0 or (reach > best if c.stance == "cautious" else reach < best):
					best = reach
			return best if best > 0 else R.STANDOFF_DIST
		"aggressive":
			return R.AGGRESSIVE_DIST
		"disengage":
			return R.DISENGAGE_DIST
	return R.STANDOFF_DIST

func manoeuvring(i: int) -> bool:
	return crafts[i].evade > 0 or crafts[i].dive > 0

# ---- orders ----

func set_stance(i: int, stance: String) -> bool:
	if i < 0 or i >= crafts.size() or crafts[i].gone or not R.STANCES.has(stance):
		return false
	crafts[i].stance = stance
	return true

## Holds a weapon's fire (it fires only on Fire now) or frees it: so a D.U.P. Head that would blow a Survey Ship
## apart can be kept back for a crash site (OpenXcom's weapon toggle).
func set_hold(i: int, w: int, on: bool) -> bool:
	if i < 0 or i >= crafts.size() or crafts[i].gone or w < 0 or w >= crafts[i].weapons.size():
		return false
	crafts[i].weapons[w].hold = on
	_emit({"kind": "hold", "craft": i, "weapon": w, "on": on})
	return true

## Why weapon w of craft i can't fire now ("" if it can).
func fire_refusal(i: int, w: int) -> String:
	if i < 0 or i >= crafts.size() or crafts[i].gone:
		return "no craft"
	var c: Dictionary = crafts[i]
	if w < 0 or w >= c.weapons.size():
		return "no weapon"
	var wp: Dictionary = c.weapons[w]
	if uso.state != "fighting" or over:
		return "no target"
	if c.dive > 0:
		return "crossing"
	if wp.ammo <= 0:
		return "no ammo"
	if range_of(i) > 8 * int(wp.data.range):
		return "out of reach"
	# a snap shot: at least half the reload elapsed, and the last snap's borrowed time paid back first
	if wp.countdown > 0 and (wp.debt or (wp.set_reload - wp.countdown) * 2 < wp.set_reload):
		return "reloading"
	return ""

## Fire now: the weapon at once, in any stance, at -15 accuracy; a snap shot repays the steps it skipped.
func fire_now(i: int, w: int) -> String:
	var why := fire_refusal(i, w)
	if why != "":
		_emit({"kind": "refused", "craft": i, "order": "fire_now", "why": why})
		return why
	_launch(i, w, true)
	return ""

func evade_refusal(i: int) -> String:
	if i < 0 or i >= crafts.size() or crafts[i].gone:
		return "no craft"
	if over:
		return "over"
	if crafts[i].evade_cd > 0:
		return "cooldown"
	if crafts[i].dive > 0:
		return "crossing"
	return ""

## Evade: 2 s of jinking, the lock broken (or a charged shot at it degraded to 20%), the range opening, no reloads.
func evade(i: int) -> String:
	var why := evade_refusal(i)
	if why != "":
		_emit({"kind": "refused", "craft": i, "order": "evade", "why": why})
		return why
	var o: Dictionary = R.ORDERS.evade
	var c: Dictionary = crafts[i]
	c.evade = int(o.steps)
	c.evade_cd = int(o.cooldown)
	c.vel = int(o.range_vel)
	if uso.target == i:
		if uso.charging and not uso.immune:
			uso.degrade_pending = true # the shot still comes, at 20%; then the lock breaks
		else:
			_break_lock("evade")
	_emit({"kind": "evade", "craft": i})
	return ""

func dive_refusal(i: int) -> String:
	if i < 0 or i >= crafts.size() or crafts[i].gone:
		return "no craft"
	if over:
		return "over"
	var c: Dictionary = crafts[i]
	if c.dive_cd > 0:
		return "cooldown"
	if c.dive > 0 or c.evade > 0:
		return "busy"
	if not _layer_ok(c.data, 1 - int(c.layer)):
		return "too deep"
	return ""

## Dive or climb (whichever crosses the thermocline from where the craft is): 3 s across, no firing, no reloads.
func dive(i: int) -> String:
	var why := dive_refusal(i)
	if why != "":
		_emit({"kind": "refused", "craft": i, "order": "dive", "why": why})
		return why
	var o: Dictionary = R.ORDERS.dive_climb
	var c: Dictionary = crafts[i]
	c.dive = int(o.steps)
	c.dive_cd = int(o.cooldown)
	c.dive_to = 1 - int(c.layer)
	c.vel = 0
	_emit({"kind": "dive", "craft": i, "to_layer": c.dive_to})
	return ""

## Whether "dive" goes down (else it climbs).
func dive_is_down(i: int) -> bool:
	return int(crafts[i].layer) == 0

# ---- the step ----

func step() -> Array:
	_events = []
	if over:
		return _events
	steps += 1
	_uso_timers()
	for i in crafts.size():
		if not crafts[i].gone:
			_craft_step(i)
	_torpedoes_step()
	if uso.state == "fighting":
		_uso_layer()
		_uso_target()
		_uso_gun()
	_check_end()
	return _events

func _emit(e: Dictionary) -> void:
	_events.append(e)

func _uso_timers() -> void:
	if uso.state != "fighting" or uso.escaping or active_count() == 0:
		return
	uso.break_off -= 1
	if uso.break_off <= 0:
		uso.break_off = 0
		uso.escaping = true
		_emit({"kind": "uso_escaping"})

func _craft_step(i: int) -> void:
	var c: Dictionary = crafts[i]
	if c.evade_cd > 0:
		c.evade_cd -= 1
	if c.dive_cd > 0:
		c.dive_cd -= 1
	if c.ambush > 0:
		c.ambush -= 1
	var busy := manoeuvring(i)
	# The range.
	if c.dive > 0:
		c.dive -= 1
		var total := int(R.ORDERS.dive_climb.steps)
		c.y = lerpf(float(1 - int(c.dive_to)), float(c.dive_to), 1.0 - float(c.dive) / total)
		c.vel = 0
		if c.dive == 0:
			c.layer = c.dive_to
			c.y = float(c.layer)
			_emit({"kind": "arrived", "craft": i, "layer": c.layer})
			if across(i):
				c.ambush = int(R.ORDERS.dive_climb.ambush_steps)
				if uso.target == i:
					_break_lock("layer")
	elif c.evade > 0:
		c.evade -= 1
		c.vel = int(R.ORDERS.evade.range_vel)
		c.r += c.vel
	elif uso.escaping and int(c.data.speed) <= int(uso.data.speed):
		c.vel = R.ESCAPE_VEL
		c.r += c.vel
	else:
		_close_range(i)
	c.r = clampf(c.r, 1.0, float(R.ARENA_RADIUS))
	if c.stance == "disengage" and range_of(i) > R.DISENGAGE_LEAVE and c.vel >= 0 and not busy:
		_leave(i, "disengaged")
		return
	if uso.escaping and int(c.data.speed) <= int(uso.data.speed) and range_of(i) > R.ESCAPE_DIST:
		_leave(i, "outrun")
		return
	if uso.escaping:
		c.chase += 1
		if c.chase >= R.CHASE_STEPS: # a faster craft can chase, but not for ever
			_leave(i, "fuel")
			return
	# The weapons: their countdowns stand still while it manoeuvres; they fire on their own in a firing stance.
	if busy:
		return
	for w in c.weapons.size():
		var wp: Dictionary = c.weapons[w]
		if wp.countdown > 0:
			wp.countdown -= 1
	_out_of_ammo(i)
	if not ["cautious", "standard", "aggressive"].has(c.stance) or uso.state != "fighting":
		return
	for w in c.weapons.size():
		var wp: Dictionary = c.weapons[w]
		if wp.countdown == 0 and wp.ammo > 0 and not wp.hold and range_of(i) <= 8 * int(wp.data.range):
			_launch(i, w, false)

## A craft whose launchers are all empty, its last torpedo run, turns for home (Disengage): it has nothing left to fight with.
func _out_of_ammo(i: int) -> void:
	var c: Dictionary = crafts[i]
	if c.weapons.is_empty() or c.stance == "disengage" or c.weapons.any(func(w): return w.ammo > 0):
		return
	if torpedoes.any(func(t): return t.craft == i and not t.done):
		return
	c.stance = "disengage"
	_emit({"kind": "out_of_ammo", "craft": i})

## The original's ramped range velocity: +1 a step up to +4 opening or down to -2 closing, easing off within 8 x v of
## the target, zeroed on arrival; held within the band about the stance's target.
func _close_range(i: int) -> void:
	var c: Dictionary = crafts[i]
	var want := float(stance_target(i))
	var dz: float = (float(c.y) - float(uso.y)) * R.LAYER_SEPARATION
	var target_r := sqrt(maxf(want * want - dz * dz, 1.0))
	var gap: float = target_r - c.r
	var v: int = c.vel
	if absf(gap) < 0.5:
		c.r = target_r
		c.vel = 0
		return
	if gap > 0.0:
		if v < 0:
			v += 1
		elif v > 0 and gap < 8.0 * v:
			v = maxi(1, v - 1)
		else:
			v = mini(R.RANGE_VEL_MAX, v + 1)
	else:
		if v > 0:
			v -= 1
		elif v < 0 and -gap < 8.0 * -v:
			v = mini(-1, v + 1)
		else:
			v = maxi(R.RANGE_VEL_MIN, v - 1)
	c.vel = v
	if v > 0 and gap > 0.0:
		c.r += minf(float(v), gap)
	elif v < 0 and gap < 0.0:
		c.r += maxf(float(v), gap)
	else:
		c.r += float(v)
	if (gap > 0.0 and c.r >= target_r) or (gap < 0.0 and c.r <= target_r):
		c.r = target_r
		c.vel = 0

func _leave(i: int, why: String) -> void:
	var c: Dictionary = crafts[i]
	c.gone = true
	c.why = why
	if uso.target == i:
		_break_lock(why)
	_emit({"kind": "craft_left", "craft": i, "why": why})
	_admit_waiting()

func _admit_waiting() -> void:
	while not waiting.is_empty() and active_count() < cap:
		var c: Dictionary = waiting.pop_front()
		add_craft(c)

## A torpedo leaves: ammo -1, the countdown set (a snap shot repays what it skipped), its hit rolled now and applied
## on arrival (the same odds as rolling on arrival; the scene can steer a miss wide of the hull from the start).
func _launch(i: int, w: int, snap: bool) -> void:
	var c: Dictionary = crafts[i]
	var wp: Dictionary = c.weapons[w]
	var reloads: Dictionary = wp.data.reload
	var stance_reload := int(reloads.get(c.stance, reloads.standard))
	var acc := int(wp.data.accuracy)
	if snap:
		acc += int(R.ORDERS.fire_now.accuracy)
	if across(i):
		if c.ambush > 0:
			acc += int(R.ORDERS.dive_climb.ambush_accuracy)
		else:
			acc += int(R.ORDERS.dive_climb.across_accuracy)
	elif c.ambush > 0:
		acc += int(R.ORDERS.dive_climb.ambush_accuracy)
	c.ambush = 0
	var left_on_countdown := int(wp.countdown) if snap else 0
	wp.countdown = R.next_countdown(stance_reload, left_on_countdown)
	wp.debt = left_on_countdown > 0 # a snap's borrowed time: no other snap until it is paid back
	wp.set_reload = wp.countdown
	wp.ammo -= 1
	wp.muzzle += 1
	c.shots += 1
	var chance := R.hit_chance(acc, uso.data.size)
	var t := {"id": _next_torpedo, "craft": i, "weapon": w, "left": range_of(i), "range0": range_of(i), "flown": 0.0,
		"run": 8.0 * int(wp.data.range), "speed": float(int(wp.data.get("speed", 0)) + maxi(0, -int(c.vel))),
		"chance": chance, "fate": rng.randi_range(0, 99) < chance, "done": false}
	if wp.data.kind == "beam":
		t.beam_steps = int(wp.data.steps)
	_next_torpedo += 1
	torpedoes.append(t)
	_emit({"kind": "fire", "craft": i, "weapon": w, "torpedo": t.id, "snap": snap, "chance": chance})

func _torpedoes_step() -> void:
	for t in torpedoes:
		if t.done:
			continue
		# The oscillator resolves on its third tick regardless of range or relative velocity.
		if t.has("beam_steps"):
			t.beam_steps -= 1
			if t.beam_steps <= 0:
				_resolve(t)
				t.done = true
			continue
		t.flown += t.speed
		var outran: bool = uso.escaping and int(uso.data.speed) > int(crafts[t.craft].data.speed)
		t.left -= t.speed - (float(R.ESCAPE_VEL) if outran else 0.0) # a faster USO pulls away from it too
		if t.has("passed"):
			if t.flown >= t.run:
				t.done = true
				_emit({"kind": "torpedo_spent", "torpedo": t.id})
			continue
		if t.left <= 0.0:
			t.passed = true
			_resolve(t)
			if t.done:
				continue
		if t.flown >= t.run:
			t.done = true
			_emit({"kind": "torpedo_spent", "torpedo": t.id})
	torpedoes = torpedoes.filter(func(t): return not t.done)

func _resolve(t: Dictionary) -> void:
	var i: int = t.craft
	if uso.state != "fighting":
		_emit({"kind": "torpedo_past", "torpedo": t.id, "craft": i})
		return
	if not t.fate:
		_emit({"kind": "torpedo_miss", "torpedo": t.id, "craft": i})
		return
	var c: Dictionary = crafts[i]
	var wp: Dictionary = c.weapons[t.weapon]
	var dmg := R.craft_hit_damage(int(wp.data.damage), rng)
	uso.damage += dmg
	uso.hits += 1
	c.hits += 1
	uso.last_hitter = i
	var state := R.uso_state(uso.damage, uso.data.damage_max)
	t.done = true
	_emit({"kind": "torpedo_hit", "torpedo": t.id, "craft": i, "damage": dmg, "uso_state": state})
	if state != "fighting":
		uso.state = state
		uso.shot_down_by = c.id
		uso.charging = false
		_emit({"kind": "uso_" + state, "by": i})
	elif int(uso.data.power) == 0 and uso.crossing == 0 and not across(i):
		_start_uso_cross() # the unarmed one heads for the layer away from the craft that hit it last

func _start_uso_cross() -> void:
	uso.crossing = R.USO_CROSS_STEPS
	uso.cross_to = 1 - int(uso.layer)
	uso.follow_wait = -1
	_emit({"kind": "uso_cross", "to_layer": uso.cross_to})

func _uso_layer() -> void:
	if uso.crossing > 0:
		uso.crossing -= 1
		uso.y = lerpf(float(1 - int(uso.cross_to)), float(uso.cross_to), 1.0 - float(uso.crossing) / R.USO_CROSS_STEPS)
		if uso.crossing == 0:
			uso.layer = uso.cross_to
			uso.y = float(uso.layer)
			_emit({"kind": "uso_crossed", "layer": uso.layer})
		return
	if uso_reach() <= 0:
		return
	# An armed USO follows into the other layer once every craft within its gun's reach is across, after 8 to 12 s.
	var in_reach := 0
	var all_across := true
	for i in crafts.size():
		if crafts[i].gone or crafts[i].dive > 0:
			continue
		if range_of(i) <= uso_reach():
			in_reach += 1
			if not across(i):
				all_across = false
	if in_reach > 0 and all_across:
		if uso.follow_wait < 0:
			uso.follow_wait = rng.randi_range(R.USO_FOLLOW_LAYER_STEPS[0], R.USO_FOLLOW_LAYER_STEPS[1])
		else:
			uso.follow_wait -= 1
			if uso.follow_wait <= 0:
				_start_uso_cross()
	else:
		uso.follow_wait = -1

func _break_lock(why: String) -> void:
	if uso.target < 0:
		return
	uso.target = -1
	uso.reacquire = R.USO_REACQUIRE_STEPS
	uso.charging = false
	uso.degrade_pending = false
	_emit({"kind": "lock", "target": -1, "why": why})

## The USO's lock: kept while its target stays in reach; else, after the re-acquire, its own layer first, then the
## nearest (within 8 units counts as as near), then the most damaged.
func _uso_target() -> void:
	var reach := uso_reach()
	if reach <= 0:
		return
	if uso.target >= 0:
		var t: int = uso.target
		if crafts[t].gone or range_of(t) > reach:
			_break_lock("reach")
		return
	if uso.reacquire > 0:
		uso.reacquire -= 1
		return
	var pick := choose_target()
	if pick >= 0:
		uso.target = pick
		uso.just_acquired = true
		# a new lock always charges its full 0.6 s: a lock broken mid-charge never leaves a shot with no warning
		uso.countdown = maxi(int(uso.countdown), R.USO_CHARGE_STEPS)
		_emit({"kind": "lock", "target": pick, "why": "acquired"})

func choose_target() -> int:
	var reach := uso_reach()
	var cands := []
	for i in crafts.size():
		if not crafts[i].gone and range_of(i) <= reach:
			cands.append(i)
	if cands.is_empty():
		return -1
	var same := cands.filter(func(i): return not across(i))
	if not same.is_empty():
		cands = same
	var nearest := INF
	for i in cands:
		nearest = minf(nearest, range_of(i))
	cands = cands.filter(func(i): return range_of(i) <= nearest + R.TARGET_TIE_UNITS)
	var best := -1
	var best_frac := -1.0
	for i in cands:
		var f: float = float(crafts[i].damage) / float(crafts[i].data.damage_max)
		if f > best_frac:
			best_frac = f
			best = i
	return best

func _uso_gun() -> void:
	if uso_reach() <= 0:
		return
	var t: int = uso.target
	var tick := true
	if t >= 0 and across(t): # its sonar can't see well through the thermocline: half rate
		_half_tick = not _half_tick
		tick = _half_tick
	# With no target it waits at its charge point; a lock taken this step starts the charge from there (6 steps).
	var held: bool = uso.get("just_acquired", false) and uso.countdown <= R.USO_CHARGE_STEPS
	uso.just_acquired = false
	if tick and uso.countdown > 0 and not held:
		var waits: bool = (t < 0 or uso.crossing > 0) and uso.countdown <= R.USO_CHARGE_STEPS
		if not waits:
			uso.countdown -= 1
	if t < 0 or uso.crossing > 0:
		return
	if uso.countdown <= R.USO_CHARGE_STEPS and not uso.charging:
		uso.charging = true
		_emit({"kind": "uso_charge", "target": t, "steps": uso.countdown})
	if uso.countdown > 0:
		return
	# The shot: a beam that lands at once.
	var degraded: bool = uso.degrade_pending and not uso.immune
	var chance := int(R.ORDERS.evade.charged_shot_accuracy) if degraded else R.USO_ACCURACY
	var hit := rng.randi_range(0, 99) < chance
	var dmg := R.uso_hit_damage(int(uso.data.power), rng) if hit else 0
	uso.shots += 1
	if hit:
		uso.hits_on_craft = int(uso.get("hits_on_craft", 0)) + 1
	shot_log.append({"hit": hit, "degraded": degraded, "step": steps, "target": t})
	uso.countdown = R.uso_countdown(int(uso.data.reload), difficulty, rng)
	uso.charging = false
	uso.degrade_pending = false
	uso.immune = degraded
	_emit({"kind": "uso_fire", "target": t, "hit": hit, "damage": dmg, "degraded": degraded, "chance": chance})
	if dmg > 0:
		_damage_craft(t, dmg)
	if degraded and uso.target == t:
		_break_lock("evade")

func _damage_craft(i: int, dmg: int) -> void:
	var c: Dictionary = crafts[i]
	var dmax := int(c.data.damage_max)
	c.damage += dmg
	if R.craft_lost(c.damage, dmax):
		c.damage = dmax
		c.lost = true
		c.gone = true
		c.why = "lost"
		_break_lock("lost")
		_emit({"kind": "craft_lost", "craft": i})
		_admit_waiting()
		return
	if R.craft_forced_back(c.damage, dmax) and ["standoff", "cautious", "standard"].has(c.stance):
		if c.stance != "standoff":
			c.stance = "standoff"
			_emit({"kind": "forced_back", "craft": i})

func _check_end() -> void:
	if uso.state == "crippled":
		_finish("crashed")
	elif uso.state == "destroyed":
		_finish("destroyed")
	elif active_count() == 0 and waiting.is_empty():
		_finish("escaped" if uso.escaping else "broke_off")

func _finish(result: String) -> void:
	over = true
	end_result = result
	_emit({"kind": "end", "result": result})

## The fight's outcome for the Geoscape (docs/interception.md 2.8); hits are the USO's recorded tile hits.
func result(hits: Array = []) -> Dictionary:
	var res := end_result if end_result != "" else ("escaped" if uso.escaping else "broke_off")
	var out_crafts := []
	for c in crafts:
		out_crafts.append({"id": c.id, "damage": c.damage, "lost": c.lost,
			"ammo": c.weapons.map(func(w): return w.ammo), "status": "lost" if c.lost else "back"})
	for c in waiting: # never got a place: unharmed, home
		out_crafts.append({"id": c.get("id", -1), "damage": int(c.get("damage", 0)), "lost": false,
			"ammo": c.get("weapons", []).map(func(w): return int(w.get("ammo", 0))), "status": "back"})
	return {"uso_id": uso.id, "result": res, "uso_damage": uso.damage, "hits": hits,
		"shot_down_by": uso.shot_down_by if res in ["crashed", "destroyed"] else -1,
		"score": R.score_for(res, int(uso.data.score)), "crafts": out_crafts}
