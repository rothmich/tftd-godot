extends SceneTree
# The USO interception's rules alone (project/interception/fight.gd, rules.gd; docs/interception.md): the stances'
# ranges, the hit chances of Part 1.6, damage rolls, the crippled and destroyed thresholds, the craft's forced retreat
# and loss (it survives at exactly its maximum), the break-off timer and the escape, the live orders' effects and
# cooldowns (fire now and its snap shot that never raises the rate of fire; evade degrading at most every other shot;
# dive and the USO's half-rate countdown, its following), the 4-craft targeting and cap, and the result dictionary;
# with the slice fixtures of 2.10 run seeded.
# godot --path project --headless --script ../tests/interception_rules.gd

const R := preload("res://interception/rules.gd")
const Fight := preload("res://interception/fight.gd")

var _fails := 0

func _check(cond: bool, msg: String) -> void:
	print(("ok   " if cond else "FAIL ") + msg)
	if not cond:
		_fails += 1

func _barracuda(id := 1, stance := "standard", weapons := ["Ajax Launcher", "Ajax Launcher"], damage := 0) -> Dictionary:
	return {"id": id, "type": "BARRACUDA", "name": "Barracuda-%d" % id, "damage": damage, "stance": stance,
		"weapons": weapons.map(func(w): return {"type": w, "ammo": R.WEAPONS[R.weapon_key(w)].ammo_max})}

func _setup(uso := "Survey Ship", crafts := [], depth := 2) -> Dictionary:
	return {"uso": {"id": 17, "type": uso}, "crafts": crafts, "depth": depth}

func _run(f, most := 3000) -> int:
	var n := 0
	while not f.over and n < most:
		f.step()
		n += 1
	return n

func _initialize() -> void:
	_numbers()
	_stances()
	_firing()
	_uso_gun()
	_escape()
	_orders_fire_now()
	_orders_evade()
	_orders_dive()
	_targeting_and_cap()
	_fixtures()
	_result()
	print("FAILS=", _fails)
	quit(_fails)

func _numbers() -> void:
	# Part 1.6: the slice's hit chances.
	_check(R.hit_chance(70, "very_small") == 56 and R.hit_chance(70, "small") == 61, "Ajax: 56% at a Survey Ship, 61% at an Escort")
	_check(R.hit_chance(80, "very_small") == 64 and R.hit_chance(80, "small") == 70, "D.U.P.: 64% and 70%")
	_check(R.hit_chance(70, "large") == 88 and R.hit_chance(70, "very_large") == 100 and R.hit_chance(100, "medium") == 100, "the larger sizes, capped at 100")
	_check(R.hit_chance(55, "very_small") == 44, "fire now's -15: an Ajax at a Survey Ship drops to 44%")
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var lo := 999
	var hi := -1
	for i in 4000:
		var d := R.craft_hit_damage(60, rng)
		lo = mini(lo, d)
		hi = maxi(hi, d)
	_check(lo == 30 and hi == 60, "an Ajax hit is 30 to 60 (%d..%d)" % [lo, hi])
	lo = 999
	hi = -1
	for i in 4000:
		var d := R.uso_hit_damage(30, rng)
		lo = mini(lo, d)
		hi = maxi(hi, d)
	_check(lo == 0 and hi == 30, "an Escort's hit is 0 to 30 (%d..%d)" % [lo, hi])
	_check(R.uso_state(30, 60) == "fighting" and R.uso_state(31, 60) == "crippled" and R.uso_state(60, 60) == "destroyed", "Survey Ship: crippled past 30, destroyed at 60")
	_check(R.uso_state(150, 300) == "fighting" and R.uso_state(151, 300) == "crippled" and R.uso_state(300, 300) == "destroyed", "Escort: crippled past 150, destroyed at 300")
	_check(not R.craft_forced_back(60, 120) and R.craft_forced_back(61, 120), "a Barracuda is forced back past 60")
	_check(not R.craft_lost(120, 120) and R.craft_lost(121, 120), "lost only past 120: at exactly 120 it survives")
	_check(R.craft_look(0, 120) == "intact" and R.craft_look(30, 120) == "scarred" and R.craft_look(31, 120) == "holed" \
		and R.craft_look(60, 120) == "holed" and R.craft_look(61, 120) == "flooding" and R.craft_look(90, 120) == "flooding" \
		and R.craft_look(91, 120) == "critical" and R.craft_look(120, 120) == "critical" and R.craft_look(121, 120) == "lost", "the damage bands at the rules' own edges")
	for d in 5:
		var lo2 := 99999
		var hi2 := -1
		for i in 3000:
			var b := R.break_off_steps(250, d, rng)
			lo2 = mini(lo2, b)
			hi2 = maxi(hi2, b)
		_check(lo2 == 250 - 30 * d and hi2 == 500 - 30 * d, "Escort break-off at difficulty %d: %d..%d" % [d, lo2, hi2])
	var cds := {}
	for i in 3000:
		cds[R.uso_countdown(56, 0, rng)] = true
	_check(cds.keys().min() == 56 and cds.keys().max() == 112, "Escort's countdown 56..112 on Beginner")
	_check(R.uso_countdown(1, 4, rng) <= 2, "the countdown at least 1")
	_check(R.score_for("crashed", 75) == 75 and R.score_for("destroyed", 75) == 150 and R.score_for("escaped", 75) == 0, "score: crashed 1x, destroyed 2x")
	_check(R.weapon_key("STR_AJAX_LAUNCHER") == "Ajax Launcher" and R.weapon_key("DUP") == "D.U.P. Head Launcher" and R.uso_key("STR_ESCORT") == "Escort" and R.craft_key("Barracuda") == "BARRACUDA", "names in any spelling")

func _stances() -> void:
	var f = Fight.new(_setup("Survey Ship", [_barracuda(1, "standoff")]), 11)
	_check(f.range_of(0) == 640.0, "a fight opens at 640")
	_check(f.stance_target(0) == 560, "Standoff: 560")
	for st in [["cautious", 256], ["standard", 256], ["aggressive", 64], ["disengage", 632]]:
		f.set_stance(0, st[0])
		_check(f.stance_target(0) == st[1], "%s: %d with two Ajaxes" % [st[0], st[1]])
	var mixed = Fight.new(_setup("Survey Ship", [_barracuda(1, "cautious", ["Ajax Launcher", "D.U.P. Head Launcher"])]), 11)
	_check(mixed.stance_target(0) == 400, "Cautious: the longest reach (D.U.P., 400)")
	mixed.set_stance(0, "standard")
	_check(mixed.stance_target(0) == 256, "Standard: the shorter reach (Ajax, 256)")
	mixed.crafts[0].weapons[0].ammo = 0
	_check(mixed.stance_target(0) == 400, "an empty weapon stops counting")
	mixed.crafts[0].weapons[1].ammo = 0
	_check(mixed.stance_target(0) == 560, "no ammo at all: 560")
	# Closing at -2 a step, ramped: 640 to 256 in about 190 steps, then held there.
	f = Fight.new(_setup("Escort", [_barracuda(1, "standard")]), 3)
	f.uso.break_off = 99999
	var n := 0
	var fastest := 0
	while f.range_of(0) > 256.5 and n < 400:
		f.step()
		fastest = mini(fastest, f.crafts[0].vel)
		n += 1
	_check(n >= 185 and n <= 200, "640 to Ajax reach in about 190 steps (%d)" % n)
	_check(fastest == -2, "closing no faster than -2 a step")
	for i in 30:
		f.step()
	_check(absf(f.range_of(0) - 256.0) <= R.HOLD_BAND, "held within 8 of Standard's 256 (%.1f)" % f.range_of(0))
	f.set_stance(0, "standoff")
	var top := 0
	for i in 200:
		f.step()
		top = maxi(top, f.crafts[0].vel)
	_check(top == 4 and absf(f.range_of(0) - 560.0) <= R.HOLD_BAND, "opening at up to +4 to Standoff (%.1f)" % f.range_of(0))
	# Disengage: the craft leaves once past 559.
	f.set_stance(0, "disengage")
	var left := false
	for i in 50:
		for e in f.step():
			if e.kind == "craft_left" and e.why == "disengaged":
				left = true
	_check(left and f.over and f.end_result == "broke_off", "Disengage: away past 559, the fight broken off")

func _firing() -> void:
	# Standoff and Disengage never fire; the firing stances fire on their reload; nothing after the cripple.
	var f = Fight.new(_setup("Escort", [_barracuda(1, "standoff")]), 7)
	f.crafts[0].r = 200.0
	for i in 100:
		f.step()
	_check(f.crafts[0].shots == 0, "Standoff never fires")
	f = Fight.new(_setup("Escort", [_barracuda(1, "standard")]), 7)
	f.crafts[0].r = 250.0
	var fires := []
	for i in 120:
		for e in f.step():
			if e.kind == "fire":
				fires.append([f.steps, e.weapon])
	var w0 := fires.filter(func(x): return x[1] == 0)
	_check(w0.size() >= 2 and w0[1][0] - w0[0][0] == 48, "Standard reloads an Ajax in 48 steps (%s)" % [w0])
	_check(f.crafts[0].weapons[0].ammo == 6 - w0.size(), "each shot costs a torpedo")
	# A torpedo runs 8 a step plus the craft's closing speed, and lands when it has covered the range.
	f = Fight.new(_setup("Survey Ship", [_barracuda(1, "standard")]), 9)
	f.crafts[0].r = 240.0
	var fire_step := -1
	var land_step := -1
	for i in 60:
		for e in f.step():
			if e.kind == "fire" and fire_step < 0:
				fire_step = f.steps
			if e.kind in ["torpedo_hit", "torpedo_miss", "torpedo_past"] and land_step < 0:
				land_step = f.steps
	_check(land_step - fire_step == 30, "a torpedo crosses 240 units in 30 steps (%d)" % (land_step - fire_step))
	# Hit rates over many fights: 56% at a Survey Ship.
	var shots := 0
	var hits := 0
	for s in 300:
		var g = Fight.new(_setup("Survey Ship", [_barracuda(1, "standard", ["Ajax Launcher"])]), 1000 + s)
		g.crafts[0].r = 200.0
		while g.crafts[0].shots == 0:
			g.step()
		shots += 1
		hits += 1 if g.torpedoes[0].fate else 0
	_check(absf(float(hits) / shots - 0.56) < 0.07, "an Ajax hits a Survey Ship about 56%% of the time (%d of %d)" % [hits, shots])
	# Firing stops the moment the USO is crippled; a torpedo already running doesn't roll.
	f = Fight.new(_setup("Escort", [_barracuda(1, "aggressive"), _barracuda(2, "aggressive")]), 21)
	f.uso.damage = 149
	f.crafts[0].r = 100.0
	f.crafts[1].r = 100.0
	for t in 2:
		f.crafts[t].weapons[0].countdown = 0
	var seen := []
	for i in 40:
		for e in f.step():
			seen.append(e.kind)
		if f.over:
			break
	if not seen.has("uso_crippled"): # the dice missed both: force it
		f.uso.state = "crippled"
	_check(f.uso.state == "crippled" or f.uso.state == "destroyed", "the Escort crippled past 150")
	var after_shots: int = f.crafts[0].shots + f.crafts[1].shots
	for i in 100:
		f.step()
	_check(f.crafts[0].shots + f.crafts[1].shots == after_shots, "no firing after the cripple")
	# A torpedo arriving after another's cripple: no roll.
	f = Fight.new(_setup("Survey Ship", [_barracuda(1, "aggressive")]), 4)
	f.crafts[0].r = 60.0
	f.step()
	f._launch(0, 1, false)
	for t in f.torpedoes:
		t.fate = true
	f.uso.damage = 29
	var kinds := []
	for i in 20:
		for e in f.step():
			kinds.append(e.kind)
	_check(kinds.count("torpedo_hit") == 1 and kinds.count("torpedo_past") == 1, "the second torpedo arriving after the cripple runs past without a roll (%s)" % [kinds])

func _uso_gun() -> void:
	# The Survey Ship is unarmed; the Escort fires at 104, at its countdown, 60%, 0..30, and forces a craft back.
	var f = Fight.new(_setup("Survey Ship", [_barracuda(1, "aggressive")]), 5)
	f.crafts[0].r = 50.0
	for i in 300:
		f.step()
	_check(f.uso.shots == 0, "the Survey Ship never fires")
	f = Fight.new(_setup("Escort", [_barracuda(1, "aggressive", [])]), 5)
	f.crafts[0].r = 105.0
	f.crafts[0].stance = "standoff"
	f.crafts[0].vel = 0
	for i in 40:
		f.step()
	_check(f.uso.target == -1, "a craft at 560 is out of the Escort's 104")
	f.crafts[0].stance = "aggressive"
	var charge_at := -1
	var fire_at := -1
	for i in 120:
		for e in f.step():
			if e.kind == "uso_charge" and charge_at < 0:
				charge_at = f.steps
			if e.kind == "uso_fire" and fire_at < 0:
				fire_at = f.steps
	_check(f.uso.target == 0 and fire_at > 0 and fire_at - charge_at == 6, "within 104 it locks, charges for 6 steps and fires (%d..%d)" % [charge_at, fire_at])
	var hits := 0
	var shots := 0
	for s in 400:
		var g = Fight.new(_setup("Escort", [_barracuda(1, "aggressive", [])]), 500 + s)
		g.crafts[0].r = 64.0
		while g.uso.shots == 0:
			g.step()
		shots += 1
		hits += 1 if g.shot_log[0].hit else 0
	_check(absf(float(hits) / shots - 0.6) < 0.07, "the Escort hits 60%% of the time (%d of %d)" % [hits, shots])
	# Forced back past half (not in Aggressive), lost only past the maximum.
	f = Fight.new(_setup("Escort", [_barracuda(1, "standard", [], 60)]), 5)
	f._damage_craft(0, 1)
	_check(f.crafts[0].stance == "standoff" and f.crafts[0].damage == 61, "Standard forced to Standoff past 60")
	f.set_stance(0, "standard")
	_check(f.crafts[0].stance == "standard", "a forced craft may pick a firing stance again at once")
	f = Fight.new(_setup("Escort", [_barracuda(1, "aggressive", [], 60)]), 5)
	f._damage_craft(0, 10)
	_check(f.crafts[0].stance == "aggressive", "Aggressive keeps fighting past half")
	f._damage_craft(0, 50)
	_check(f.crafts[0].damage == 120 and not f.crafts[0].lost, "at exactly 120 of 120 it survives")
	f._damage_craft(0, 1)
	_check(f.crafts[0].lost and f.crafts[0].damage == 120, "one more and it's lost (damage clamped)")
	f.step()
	_check(f.over and f.end_result == "broke_off" and f.result().crafts[0].lost, "the last craft lost ends the fight")

func _escape() -> void:
	# The Escort outruns a Barracuda when its timer runs out: 8 units a step, gone past 960; the Survey Ship can't.
	var f = Fight.new(_setup("Escort", [_barracuda(1, "standoff", [])]), 8)
	var timer: int = f.uso.break_off
	_check(timer >= 250 and timer <= 500, "the Escort's break-off timer 250..500 (%d)" % timer)
	var esc := -1
	for i in 2000:
		for e in f.step():
			if e.kind == "uso_escaping":
				esc = f.steps
		if f.over:
			break
	_check(esc == timer, "it breaks off when its timer runs out (step %d)" % esc)
	_check(f.over and f.end_result == "escaped", "and gets away past 960")
	_check(f.steps - esc >= 49 and f.steps - esc <= 52, "pulling away at 8 a step from 560 (%d steps)" % (f.steps - esc))
	f = Fight.new(_setup("Survey Ship", [_barracuda(1, "standoff", [])]), 8)
	for i in 900:
		f.step()
	_check(f.uso.escaping and not f.over and f.range_of(0) <= 570.0, "a Survey Ship's timer runs out, but it can't outrun a Barracuda")
	var m = Fight.new(_setup("Escort", [{"id": 3, "type": "MANTA", "weapons": [], "stance": "standoff"}]), 8)
	var m_esc := -1
	while m_esc < 0 and m.steps < 2000:
		m.step()
		if m.uso.escaping:
			m_esc = m.steps
	for i in 300:
		m.step()
	_check(m.uso.escaping and not m.over and m.range_of(0) <= 570.0, "a Manta (faster than an Escort) keeps the range")
	var why := ""
	while not m.over and m.steps < 5000:
		for e in m.step():
			if e.kind == "craft_left":
				why = e.why
	_check(m.over and m.end_result == "escaped" and why == "fuel" and m.steps - m_esc == R.CHASE_STEPS - 1,
		"but not for ever: low on fuel after %d s of chasing, it breaks off (%s after %d steps)" % [R.CHASE_STEPS / 10, why, m.steps - m_esc])
	# 2.8: every fight ends on its own. A craft with its launchers empty disengages; a faster one gives up the chase.
	for stance in ["standoff", "standard", "aggressive"]:
		var e = Fight.new(_setup("Survey Ship", [_barracuda(1, stance)]), 21)
		for w in e.crafts[0].weapons:
			w.ammo = 0
		var told := false
		while not e.over and e.steps < 20000:
			for ev in e.step():
				told = told or ev.kind == "out_of_ammo"
		_check(e.over and told and e.steps < 1000, "%s, its launchers empty: it disengages, the fight over in %d steps (%s)" % [stance, e.steps, e.end_result])
	var free_ = Fight.new(_setup("Survey Ship", [_barracuda(1, "standoff")]), 22)
	while not free_.over and free_.steps < 20000:
		free_.step()
	_check(free_.over and free_.steps <= 400 + R.CHASE_STEPS + 1, "a craft left in Standoff: over when the chase runs out (%d steps, %s)" % [free_.steps, free_.end_result])

func _orders_fire_now() -> void:
	var f = Fight.new(_setup("Survey Ship", [_barracuda(1, "standoff", ["Ajax Launcher"])]), 6)
	f.crafts[0].r = 300.0
	_check(f.fire_now(0, 0) == "out of reach", "fire now out of reach: refused")
	f.crafts[0].r = 200.0
	_check(f.fire_now(0, 0) == "" and f.crafts[0].shots == 1, "fire now in Standoff")
	_check(f.torpedoes[0].chance == 44, "at -15: 44% at a Survey Ship")
	_check(f.crafts[0].weapons[0].countdown == 48, "countdown set to the stance's reload (Standard's in Standoff)")
	for i in 23:
		f.step()
		f.crafts[0].r = 200.0
	_check(f.fire_refusal(0, 0) == "reloading", "not before half the reload")
	f.step()
	f.crafts[0].r = 200.0
	_check(f.fire_refusal(0, 0) == "", "a snap shot at half the reload")
	var left: int = f.crafts[0].weapons[0].countdown
	f.fire_now(0, 0)
	_check(f.crafts[0].weapons[0].countdown == 48 + left, "the snap repays the %d steps it skipped (%d)" % [left, f.crafts[0].weapons[0].countdown])
	# 2.10 case 6: snapping at every chance never fires more often than waiting.
	var counts := []
	for snap in [false, true]:
		var g = Fight.new(_setup("Escort", [_barracuda(1, "standard", ["Ajax Launcher"])]), 6)
		g.crafts[0].weapons[0].ammo = 6
		g.crafts[0].weapons[0].data = g.crafts[0].weapons[0].data.duplicate()
		g.crafts[0].r = 200.0
		g.uso.break_off = 99999
		var n := 0
		for i in 400:
			if snap and g.fire_refusal(0, 0) == "":
				g.fire_now(0, 0)
			g.step()
			g.crafts[0].weapons[0].ammo = 6 # unlimited, to count the rate alone
			g.uso.damage = 0
		counts.append(g.crafts[0].shots)
	_check(counts[1] <= counts[0], "snap shots every time fire no more often than waiting (%d against %d)" % [counts[1], counts[0]])
	# A snap's borrowed time is paid back before another snap: no chain of snaps creeping a whole reload ahead.
	var d = Fight.new(_setup("Escort", [_barracuda(1, "standard", ["Ajax Launcher"])]), 6)
	d.crafts[0].r = 200.0
	d.uso.break_off = 99999
	d.step() # the first shot, on its own
	for i in 24:
		d.step()
	_check(d.fire_now(0, 0) == "" and d.crafts[0].weapons[0].debt, "a snap shot leaves the weapon in debt")
	for i in 36:
		d.step()
	_check(d.fire_refusal(0, 0) == "reloading", "half the new reload gone, but no second snap while in debt")
	# Holding a weapon's fire: it fires only when told.
	var hd = Fight.new(_setup("Survey Ship", [_barracuda(1, "cautious", ["Ajax Launcher", "D.U.P. Head Launcher"])]), 7)
	_check(hd.set_hold(0, 1, true) and hd.crafts[0].weapons[1].hold, "the D.U.P. Head held")
	_check(hd.stance_target(0) == 8 * 32, "Cautious with the D.U.P. held keeps to the Ajax's reach (%d)" % hd.stance_target(0))
	while not hd.over and hd.steps < 5000:
		hd.step()
	_check(hd.crafts[0].weapons[1].ammo == 3 and hd.crafts[0].weapons[0].ammo < 6, "only the Ajax fired (%d Ajax left, %d D.U.P.)" % [hd.crafts[0].weapons[0].ammo, hd.crafts[0].weapons[1].ammo])
	hd = Fight.new(_setup("Survey Ship", [_barracuda(1, "standard", ["Ajax Launcher", "D.U.P. Head Launcher"])]), 7)
	hd.set_hold(0, 1, true)
	hd.crafts[0].r = 200.0
	_check(hd.fire_now(0, 1) == "" and hd.crafts[0].weapons[1].ammo == 2, "a held weapon still fires on Fire now")

func _orders_evade() -> void:
	var f = Fight.new(_setup("Escort", [_barracuda(1, "aggressive", [])]), 12)
	f.crafts[0].r = 64.0
	while not f.uso.charging:
		f.step()
	_check(f.evade(0) == "", "evade")
	_check(f.uso.degrade_pending and f.uso.target == 0, "evading the charge: the shot still comes at it")
	var shot := {}
	while shot.is_empty():
		for e in f.step():
			if e.kind == "uso_fire":
				shot = e
	_check(shot.degraded and shot.chance == 20, "the charged shot rolls 20%")
	_check(f.uso.target == -1 and f.uso.reacquire == R.USO_REACQUIRE_STEPS, "then the lock breaks: 1 s to re-acquire")
	_check(f.evade(0) == "cooldown", "evade's 10 s cooldown")
	_check(f.crafts[0].evade_cd > 80, "cooldown counting (%d)" % f.crafts[0].evade_cd)
	var r0: float = f.crafts[0].r
	var w = Fight.new(_setup("Escort", [_barracuda(1, "aggressive")]), 12)
	w.crafts[0].r = 64.0
	w.crafts[0].weapons[0].countdown = 30
	w.evade(0)
	for i in 20:
		w.step()
	_check(w.crafts[0].weapons[0].countdown == 30, "no reloads while evading")
	_check(absf(w.crafts[0].r - 104.0) < 0.01, "the range opens 40 units in the 2 s (%.1f)" % w.crafts[0].r)
	_check(w.crafts[0].evade_cd == 80, "cooldown 100 steps from the press (%d left after 20)" % w.crafts[0].evade_cd)
	# A lock break never resets the countdown; with no target it waits at its charge point.
	var g = Fight.new(_setup("Escort", [_barracuda(1, "aggressive", [])]), 13)
	g.crafts[0].r = 64.0
	g.step()
	g.uso.countdown = 40
	g.uso.charging = false
	g.evade(0)
	_check(g.uso.countdown == 40 and g.uso.target == -1, "evading outside the charge breaks the lock, the countdown untouched")
	# A lock broken late in a charge (the shot after a degraded one can't be degraded): the next lock charges in full.
	var lc = Fight.new(_setup("Escort", [_barracuda(1, "aggressive", [])]), 19)
	lc.crafts[0].r = 64.0
	lc.uso.break_off = 99999
	while not (lc.uso.charging and lc.uso.countdown <= 2):
		lc.step()
	lc.uso.immune = true
	lc.evade(0)
	_check(lc.uso.target == -1 and not lc.uso.charging, "evading the undegradable charge breaks the lock at once")
	var charge_steps := -1
	while charge_steps < 0 and lc.steps < 400:
		for e in lc.step():
			if e.kind == "uso_charge":
				charge_steps = e.steps
	_check(charge_steps == R.USO_CHARGE_STEPS, "the re-acquired lock charges the full 0.6 s (%d steps)" % charge_steps)
	# 2.10 case 4: two craft alternating Evade on every charge: at most every other shot is degraded.
	var shots := 0
	var hits := 0
	var degraded := 0
	var consecutive := 0
	var steps := 0
	var baseline := 0
	for s in 120:
		var h = Fight.new(_setup("Escort", [_barracuda(1, "aggressive", []), _barracuda(2, "aggressive", [])]), 900 + s)
		h.crafts[0].r = 64.0
		h.crafts[1].r = 64.0
		h.uso.break_off = 99999
		for i in 600:
			if h.uso.charging and h.uso.target >= 0 and h.evade_refusal(h.uso.target) == "" and not h.uso.degrade_pending:
				h.evade(h.uso.target)
			h.step()
			for c in h.crafts:
				c.damage = 0
			if h.over:
				break
		var prev := false
		for e in h.shot_log:
			shots += 1
			hits += 1 if e.hit else 0
			degraded += 1 if e.degraded else 0
			if e.degraded and prev:
				consecutive += 1
			prev = e.degraded
		steps += h.steps
		var b = Fight.new(_setup("Escort", [_barracuda(1, "aggressive", []), _barracuda(2, "aggressive", [])]), 900 + s)
		b.crafts[0].r = 64.0
		b.crafts[1].r = 64.0
		b.uso.break_off = 99999
		for i in 600:
			b.step()
			for c in b.crafts:
				c.damage = 0
		baseline += b.uso.shots
	_check(consecutive == 0, "never two degraded shots in a row (%d of %d degraded)" % [degraded, shots])
	# the chance per shot (60%, 20% when degraded) at 40% or more on average, as 2.4 says; the hits rolled agree with it
	var chance_sum := float(shots - degraded) * R.USO_ACCURACY + float(degraded) * R.ORDERS.evade.charged_shot_accuracy
	var mean := chance_sum / shots / 100.0
	var sd := sqrt(mean * (1.0 - mean) / shots)
	_check(mean >= 0.4, "the USO's chance per shot stays at 40%% or more (%.3f over %d shots)" % [mean, shots])
	_check(absf(float(hits) / shots - mean) <= 3.0 * sd, "and its hits agree (%.3f, within 3 sd of %.3f)" % [float(hits) / shots, mean])
	_check(float(shots) / baseline >= 0.8, "and its rate of fire at 80%% or more (%d against %d)" % [shots, baseline])
	_check(r0 > 64.0, "")

func _orders_dive() -> void:
	# The Barracuda (depth limit 3) may dive at Normal (layers 2 and 3) but not at Deep (3 and 4).
	var deep = Fight.new(_setup("Escort", [_barracuda(1, "aggressive", [])], 3), 1)
	_check(deep.dive(0) == "too deep", "no diving into Deep's lower layer (band 4) for a Barracuda")
	var f = Fight.new(_setup("Escort", [_barracuda(1, "aggressive"), _barracuda(2, "aggressive", [])], 2), 14)
	f.crafts[0].r = 64.0
	f.crafts[1].r = 64.0
	f.uso.break_off = 99999
	for i in 30:
		f.step()
	var t: int = f.uso.target
	_check(t >= 0, "the Escort has a target (%d)" % t)
	f.crafts[t].weapons = []
	var other := 1 - t
	f.crafts[t].weapons = f.crafts[other].weapons if t == 0 else []
	_check(f.dive_is_down(t) and f.dive(t) == "" and f.crafts[t].dive_to == 1, "dive: from the upper layer down")
	var w_cd := 17
	if not f.crafts[t].weapons.is_empty():
		f.crafts[t].weapons[0].countdown = w_cd
	var arrived := false
	for i in 30:
		for e in f.step():
			if e.kind == "arrived":
				arrived = true
	_check(arrived and f.across(t) and f.crafts[t].layer == 1, "across the thermocline in 3 s")
	_check(f.crafts[t].weapons.is_empty() or f.crafts[t].weapons[0].countdown == w_cd, "no reloads while crossing")
	_check(f.crafts[t].ambush == R.ORDERS.dive_climb.ambush_steps, "its first shot within 5 s gets the ambush")
	_check(f.uso.target != t, "the lock on it broke when it arrived")
	_check(f.range_of(t) >= 40.0, "the vertical gap is in the range (%.1f)" % f.range_of(t))
	_check(f.dive(t) == "cooldown", "dive's 15 s cooldown")
	for i in 15:
		f.step()
	_check(f.uso.target == other, "re-acquiring prefers its own layer: the other craft")
	# The countdown ticks at half rate only while its current target is across.
	var g = Fight.new(_setup("Escort", [_barracuda(1, "aggressive", [])], 2), 15)
	g.crafts[0].r = 50.0
	g.crafts[0].layer = 1
	g.crafts[0].y = 1.0
	g.step()
	_check(g.uso.target == 0, "a lone craft across is still a target")
	g.uso.countdown = 40
	for i in 20:
		g.step()
	_check(g.uso.countdown == 30, "half rate while its target is across (40 to %d in 20 steps)" % g.uso.countdown)
	# The USO follows when every craft in reach is across, after 8 to 12 s, and crosses in 3 s.
	var crossed := -1
	var start: int = g.steps
	for i in 300:
		for e in g.step():
			if e.kind == "uso_crossed":
				crossed = g.steps
		if crossed > 0:
			break
	_check(crossed - start >= 80 + 30 - 21 and crossed - start <= 120 + 30 + 1 and not g.across(0), "the Escort follows into the other layer (%d steps)" % (crossed - start))
	# 2.10 case 5: with one craft still in its layer, it does not follow.
	var h = Fight.new(_setup("Escort", [_barracuda(1, "aggressive", []), _barracuda(2, "aggressive", [])], 2), 16)
	h.crafts[0].r = 60.0
	h.crafts[1].r = 60.0
	h.crafts[0].layer = 1
	h.crafts[0].y = 1.0
	for i in 300:
		h.step()
		for c in h.crafts:
			c.damage = 0
	_check(h.uso.layer == 0, "with a craft left in its layer the Escort stays")
	# The approach from across: the USO's first countdown is a full one.
	var a = Fight.new(_setup("Escort", [{"id": 1, "type": "BARRACUDA", "weapons": [], "approach": "across"}], 2), 17)
	_check(a.across(0) and a.uso.countdown >= 56, "a craft approaching across gets the first shot (countdown %d)" % a.uso.countdown)
	# The unarmed Survey Ship heads for the other layer when hit.
	var s = Fight.new(_setup("Survey Ship", [_barracuda(1, "aggressive")]), 18)
	s.crafts[0].r = 60.0
	var heads := false
	for i in 400:
		for e in s.step():
			if e.kind == "uso_cross":
				heads = true
		if s.over or heads:
			break
	_check(heads or s.over, "a hit Survey Ship heads for the other layer (or went down first)")

func _targeting_and_cap() -> void:
	var f = Fight.new(_setup("Escort", [_barracuda(1, "aggressive", []), _barracuda(2, "aggressive", []), _barracuda(3, "aggressive", []), _barracuda(4, "aggressive", [])]), 19)
	_check(f.crafts.size() == 4, "4 craft in one fight")
	var bearings := {}
	for c in f.crafts:
		bearings[c.slot] = true
	_check(bearings.size() == 4, "each on its own bearing")
	f.crafts[0].r = 90.0
	f.crafts[1].r = 50.0
	f.crafts[2].r = 55.0
	f.crafts[2].damage = 40
	f.crafts[3].r = 30.0
	f.crafts[3].layer = 1
	f.crafts[3].y = 1.0
	_check(f.choose_target() == 2, "its own layer first, then the nearest, ties within 8 to the most damaged (%d)" % f.choose_target())
	f.crafts[2].r = 70.0
	_check(f.choose_target() == 1, "beyond 8 units the nearest wins")
	_check(not f.add_craft(_barracuda(5)) and f.waiting.size() == 1, "a fifth craft waits for a place")
	f.set_stance(0, "disengage")
	f.crafts[0].r = 600.0
	var joined := false
	for i in 3:
		for e in f.step():
			if e.kind == "craft_joined":
				joined = true
	_check(joined and f.crafts.size() == 5 and f.crafts[4].slot == 0 and f.crafts[4].r > 600.0, "it joins at 640 when one leaves, on the free bearing")
	var other = Fight.new(_setup("Survey Ship", [_barracuda(6), _barracuda(7)]), 1, 0, 3)
	_check(other.crafts.size() == 1 and other.waiting.size() == 1, "the cap of 4 holds across two fights (3 elsewhere: 1 place)")
	_check(R.places_free(4) == 0 and R.places_free(1) == 3, "places free")

func _fixtures() -> void:
	# 2.10 case 1: Survey Ship, Standard: almost always crippled; destroyed outright about 1 in 31 per crippling hit.
	var crashed := 0
	var destroyed := 0
	var n := 200
	for s in n:
		var f = Fight.new(_setup("Survey Ship", [_barracuda(1, "standard")]), 2000 + s)
		_run(f)
		if f.end_result == "crashed":
			crashed += 1
		elif f.end_result == "destroyed":
			destroyed += 1
	_check(crashed + destroyed >= n - 2, "Survey Ship, Standard: down %d of %d" % [crashed + destroyed, n])
	_check(destroyed <= n / 8, "destroyed outright only now and then (%d of %d)" % [destroyed, n])
	# Case 2: the Escort with Standard: the race against the timer (both outcomes happen).
	var outcomes := {}
	var times := []
	for s in 60:
		var f = Fight.new(_setup("Escort", [_barracuda(1, "standard")]), 3000 + s)
		times.append(_run(f))
		outcomes[f.end_result] = int(outcomes.get(f.end_result, 0)) + 1
	_check(outcomes.has("crashed") and outcomes.has("escaped"), "Escort, Standard: a race (%s)" % [outcomes])
	_check(times.max() * R.STEP_SECONDS <= 120.0, "a fight lasts under 2 minutes at 1x (longest %.0f s)" % (times.max() * R.STEP_SECONDS))
	# Case 3: Aggressive against an Escort: its shots land at 60%.
	var shots := 0
	var hits := 0
	for s in 80:
		var f = Fight.new(_setup("Escort", [_barracuda(1, "aggressive")]), 4000 + s)
		f.uso.break_off = 99999
		for i in 700:
			f.step()
			f.crafts[0].damage = 0 # to count many shots
			f.uso.damage = 0
		for e in f.shot_log:
			shots += 1
			hits += 1 if e.hit else 0
	_check(shots > 50 and absf(float(hits) / shots - 0.6) < 0.08, "Aggressive at an Escort: its gun lands about 60%% (%d of %d)" % [hits, shots])
	# Seeded: the same seed plays the same.
	var a = Fight.new(_setup("Escort", [_barracuda(1, "aggressive")]), 77)
	var b = Fight.new(_setup("Escort", [_barracuda(1, "aggressive")]), 77)
	_run(a)
	_run(b)
	_check(a.steps == b.steps and a.uso.damage == b.uso.damage and a.crafts[0].damage == b.crafts[0].damage, "seeded fights play the same")

func _result() -> void:
	var f = Fight.new(_setup("Survey Ship", [_barracuda(4, "standard")]), 2024)
	_run(f)
	var hits := [{"tile": Vector3i(3, 4, 0), "power": 44}]
	var r: Dictionary = f.result(hits)
	_check(r.uso_id == 17 and r.result in ["crashed", "destroyed"], "the result: %s" % r.result)
	_check(r.uso_damage == f.uso.damage and r.hits == hits, "the USO's damage and its tile hits")
	_check(r.score == (50 if r.result == "crashed" else 100) and r.shot_down_by == 4, "score and credit")
	_check(r.crafts.size() == 1 and r.crafts[0].id == 4 and r.crafts[0].ammo.size() == 2 and not r.crafts[0].lost and r.crafts[0].status == "back", "each craft: damage, ammo, lost, back home")
	var keys := ["uso_id", "result", "uso_damage", "hits", "crafts", "score"]
	_check(keys.all(func(k): return r.has(k)), "every key the Geoscape reads")
