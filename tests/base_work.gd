extends SceneTree
# Research, manufacture and transfers between bases, by the game's rules (base_research.gd, base_production.gd,
# base_transfer.gd, the tree in tech_rules.gd): what may be begun, what it costs, how time works them, what they give.
# Run: Godot --headless --path project -s res://../tests/base_work.gd

const GeoState := preload("res://geoscape/geo_state.gd")
const Ops := preload("res://basescape/base_ops.gd")
const Rules := preload("res://basescape/base_rules.gd")
const Tech := preload("res://basescape/tech_rules.gd")
const Research := preload("res://basescape/base_research.gd")
const Production := preload("res://basescape/base_production.gd")
const Move := preload("res://basescape/base_transfer.gd")
const Text := preload("res://basescape/game_text.gd")

var _fails := 0

func _check(cond: bool, msg: String) -> void:
	if not cond:
		print("FAIL: ", msg)
		_fails += 1

func _initialize() -> void:
	_research()
	_production()
	_transfers()
	_time()
	_training()
	_text()
	print("FAILS=", _fails)
	quit(_fails)

func _game() -> Array:
	var s = GeoState.new_game()
	var b: Dictionary = s.bases[0]
	Ops.ensure(s, b)
	return [s, b]

func _research() -> void:
	var g := _game()
	var s = g[0]
	var b: Dictionary = g[1]
	var first := Research.available(s, b)
	_check("Gauss Technology" in first and "Medi-Kit" in first and "Particle Disturbance Sensor" in first,
		"research: the topics on offer at the start (%s)" % [first])
	_check(not "Gauss Pistol" in first, "research: not before what it needs")
	_check(not "Aquatoid Corpse" in first, "research: a corpse only with one in the stores")
	b.stores["Aquatoid Corpse"] = 1
	_check("Aquatoid Corpse" in Research.available(s, b), "research: with a corpse in the stores, its autopsy")
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var r := Research.start(s, b, "Gauss Technology", rng)
	_check(not r.is_empty() and int(r.left) >= 25 and int(r.left) <= 75, "research: its real cost 50%% to 150%% (%d)" % int(r.get("left", -1)))
	_check(not "Gauss Technology" in Research.available(s, b), "research: not offered twice at a base")
	_check(Research.progress_word(r) == "None", "research: no scientists, None")
	Research.set_scientists(s, b, r, 999)
	_check(int(r.scientists) == 10, "research: no more scientists than the base has (%d)" % int(r.scientists))
	_check(Research.scientists_free(s, b) == 0 and Research.lab_space_free(s, b) == 40, "research: scientists and room taken")
	var r2 := Research.start(s, b, "Medi-Kit", rng)
	Research.set_scientists(s, b, r2, 5)
	_check(int(r2.scientists) == 0, "research: none free for a second project")
	# the progress word on whole numbers, as the game reckons it
	_check(Research.progress_word({"scientists": 10, "cost": 50, "left": 50}) == "Unknown", "research: Unknown at first")
	_check(Research.progress_word({"scientists": 15, "cost": 50, "left": 30}) == "Excellent", "research: Excellent")
	_check(Research.progress_word({"scientists": 3, "cost": 40, "left": 20}) == "Poor", "research: 7.5% is Poor (whole numbers)")
	_check(Research.progress_word({"scientists": 6, "cost": 40, "left": 20}) == "Good", "research: 15% is Good")
	# days go by: done the day the scientists reach what is left
	var left_at_start := int(r.left)
	var days := 0
	var done := []
	while done.is_empty() and days < 20:
		done = Research.day(s, rng)
		days += 1
	_check(done.size() == 1 and done[0].topic == "Gauss Technology" and days == ceili(float(left_at_start) / 10.0),
		"research: done the day ten scientists reach what was left (%d days for %d)" % [days, left_at_start])
	_check(Research.known(s, "Gauss Technology") and "Gauss Pistol" in done[0].can_research,
		"research: known, and what it opens offered (%s)" % [done[0].get("can_research", [])])
	_check(Research.scientists_free(s, b) == 10, "research: its scientists free again")
	# a live alien: taken at the start, its interrogation gives a free topic
	b.stores["Aquatoid Medic"] = 1
	_check("Aquatoid Medic" in Research.available(s, b), "research: a live alien held, its interrogation")
	var ri := Research.start(s, b, "Aquatoid Medic", rng)
	_check(not ri.is_empty() and not b.stores.has("Aquatoid Medic"), "research: the live alien taken at the start")
	var rep := Research.finish(s, "Aquatoid Medic", b, rng)
	var free_learnt: Array = rep.learnt.filter(func(n): return n != "Aquatoid Medic" and n in Tech.RESEARCH["Aquatoid Medic"].get("free", []))
	_check(free_learnt.size() == 1, "research: one free topic from the interrogation (%s)" % [rep.learnt])
	# a topic of no cost is learnt as soon as it may be
	var zero := []
	for name in Tech.RESEARCH:
		var t: Dictionary = Tech.RESEARCH[name]
		if int(t.get("cost", 0)) == 0 and not t.get("hidden", false) and not t.get("item", false):
			zero.append(name)
	for z in zero:
		if (Tech.RESEARCH[z].get("needs", []) as Array).all(func(n): return Research.known(s, n)):
			_check(Research.known(s, z), "research: %s learnt at once" % z)
	# the whole tree: every topic can be reached (from the start, with every item to hand)
	var all = GeoState.new_game()
	var ab: Dictionary = all.bases[0]
	Ops.ensure(all, ab)
	for name in Tech.RESEARCH:
		ab.stores[name] = 99
	for round in 200:
		var avail := Research.available(all, ab)
		if avail.is_empty():
			break
		for name in avail:
			Research.finish(all, name, ab, rng)
	var left: Array = Tech.RESEARCH.keys().filter(func(n): return not Research.known(all, n) and not Tech.RESEARCH[n].get("hidden", false))
	_check(left.is_empty(), "research: the whole tree reachable (%d not: %s)" % [left.size(), left.slice(0, 6)])
	_check(Research.known(all, "T'leth, Alien City"), "research: to the last mission") if Tech.RESEARCH.has("T'leth, Alien City") else null

func _production() -> void:
	var g := _game()
	var s = g[0]
	var b: Dictionary = g[1]
	_check(Production.available(s, b).is_empty() or Production.available(s, b).all(func(n): return (Tech.MANUFACTURE[n].get("needs", []) as Array).is_empty()),
		"manufacture: nothing that needs research at the start")
	for n in Tech.MANUFACTURE["Gauss Pistol"].needs if Tech.MANUFACTURE.has("Gauss Pistol") else []:
		s.researched.append(n)
	_check("Gauss Pistol" in Production.available(s, b), "manufacture: offered once its research is known")
	var p: Dictionary = Production.project("Gauss Pistol")
	var funds: int = s.funds
	_check(Production.start(s, b, "Gauss Pistol", 3) == "" and s.funds == funds - int(p.cost), "manufacture: the first unit paid at once")
	var m: Dictionary = Production.projects(s, b)[0]
	_check(Production.space_free(s, b) == 50 - int(p.space), "manufacture: its space held, engineers or not")
	Production.set_engineers(s, b, m, 999)
	_check(int(m.engineers) == mini(10, 50 - int(p.space)), "manufacture: engineers no more than free and room (%d)" % int(m.engineers))
	_check(Production.hours_left(m) == ceili(float(3 * int(p.hours)) / int(m.engineers)), "manufacture: hours left")
	var hours := 0
	var ended := []
	while ended.is_empty() and hours < 10000:
		ended = Production.hour(s)
		hours += 1
	_check(int(b.stores.get("Gauss Pistol", 0)) == 3 and ended.size() == 1 and ended[0].why == "done",
		"manufacture: three made, into the stores (%d)" % int(b.stores.get("Gauss Pistol", 0)))
	_check(s.funds == funds - 3 * int(p.cost), "manufacture: each unit paid for")
	# a unit an hour at most
	s.researched.append_array(Tech.MANUFACTURE.values().map(func(x): return x.get("needs", [])).reduce(func(a, x): return a + x, []))
	var cheap := ""
	for n in Production.available(s, b):
		if int(Production.project(n).hours) <= 10 and Production.project(n).get("uses", {}).is_empty():
			cheap = n
			break
	if cheap != "":
		Production.start(s, b, cheap, 5)
		var mc: Dictionary = Production.projects(s, b).back()
		Production.set_engineers(s, b, mc, 40)
		Production.hour(s)
		_check(int(mc.produced) == mini(5,int(mc.engineers)/int(Production.project(cheap).hours)), "manufacture: all completed units delivered (%s)" % cheap)
	# short of money: it stops
	s.funds = 0
	var short := Production.start(s, b, "Gauss Pistol")
	_check(short == "NOT ENOUGH MONEY!", "manufacture: not begun without the money")

func _transfers() -> void:
	var g := _game()
	var s = g[0]
	var a: Dictionary = g[1]
	s.funds = 100000000
	var b := Ops.found_base(s, "Second", 35.0, 18.0)
	Ops.place_lift(s, b, 2, 2)
	b.fac.append({"type": "Living Quarters", "x": 3, "y": 2, "days": 0})
	b.fac.append({"type": "General Stores", "x": 2, "y": 3, "days": 0})
	Ops.ensure(s, b)
	var d := Move.distance(a, b)
	_check(d > 0 and d < 2048, "transfer: a distance through the globe (%d)" % d)
	_check(Move.hours(a, b) == 6 + d * 5 / 1000, "transfer: 6 hours and one per 200")
	var pick := Move.empty_pick()
	pick.scientist = 3
	pick.items["Dart Gun"] = 1
	_check(Move.cost(s, a, b, pick) == (5 * 3 + 1) * d * 5 / 100, "transfer: the cost by weight and distance")
	var corpse := Move.empty_pick()
	corpse.items["Aquatoid Corpse"] = 1
	_check(Move.weight(s, corpse) == 20, "transfer: a corpse weighs 20")
	var funds: int = s.funds
	_check(Move.send(s, a, b, pick) == "", "transfer: sent")
	_check(int(a.scientists) == 7 and int(a.stores.get("Dart Gun", 0)) == 1 and s.funds < funds, "transfer: taken and paid for")
	Ops.advance(s, 0)
	s.clock.seconds += 3600 * 20
	Ops.advance(s, 3600 * 20)
	_check(int(b.scientists) == 3 and int(b.stores.get("Dart Gun", 0)) == 1, "transfer: arrived")
	# a craft with its crew
	var c: Dictionary = Ops.crafts_of(s, a)[0]
	var crew := Ops.crew_of(s, c).size()
	var cp := Move.empty_pick()
	cp.crafts.append(int(c.id))
	_check(Move.why_not(s, a, b, cp) == "NO FREE SUB PENS FOR TRANSFER!", "transfer: no craft without a free pen")
	b.fac.append({"type": "Sub Pen", "x": 0, "y": 0, "days": 0})
	_check(Move.send(s, a, b, cp) == "" and c.status == "transit", "transfer: a craft on its way")
	s.clock.seconds += 3600 * 20
	Ops.advance(s, 3600 * 20)
	_check(int(c.base) == int(b.id) and c.status == "home" and Ops.crew_of(s, c).size() == crew,
		"transfer: the craft there with its crew (%d)" % crew)
	# live aliens only to containment
	a.stores["Aquatoid Soldier"] = 1
	var lp := Move.empty_pick()
	lp.items["Aquatoid Soldier"] = 1
	_check(Move.why_not(s, a, b, lp) == "NO ALIEN CONTAINMENT FOR TRANSFER!", "transfer: no live alien without containment")

func _time() -> void:
	var g := _game()
	var s = g[0]
	var b: Dictionary = g[1]
	var r := Research.start(s, b, "Gauss Technology")
	Research.set_scientists(s, b, r, 10)
	var news := []
	for i in 24 * 10:
		s.clock.seconds += 3600
		news.append_array(Ops.advance(s, 3600))
	_check(Research.known(s, "Gauss Technology") and news.any(func(e): return e.kind == "research"),
		"time: research done at a midnight, told (%d news)" % news.size())
	# an old save's stub projects brought up to date
	var old = GeoState.new_game()
	old.research.append({"topic": "Medi-Kit", "scientists": 2, "base": int(old.bases[0].id)})
	old.research.append({"topic": "No Such Thing", "scientists": 0, "base": int(old.bases[0].id)})
	old.manufacture.append({"item": "Dart Gun", "engineers": 1, "count": 2, "base": int(old.bases[0].id)})
	Ops.ensure(old, old.bases[0])
	_check(old.research.size() == 1 and int(old.research[0].left) > 0, "time: an old save's research kept as the game has it")
	_check(old.manufacture.size() == 0 or old.manufacture[0].has("total"), "time: an old save's production")
	var back = GeoState.from_json(s.to_json())
	_check(back.researched == s.researched, "time: what is known is saved")

func _training() -> void:
	var g := _game()
	var s = g[0]
	var b: Dictionary = g[1]
	var x: Dictionary = Ops.soldiers_of(s, b)[0]
	_check(Ops.toggle_training(s, b, x) != "", "training: none without an M.C. Lab")
	b.fac.append({"type": "M.C. Lab", "x": 5, "y": 5, "days": 0})
	_check(Ops.toggle_training(s, b, x) == "" and x.training and int(b.in_training) == 1, "training: in, and counted")
	var lab: Dictionary = b.fac.back()
	_check(Ops.why_not_dismantle(s, b, lab) != "", "training: the M.C. Lab not taken down while in use")
	var skill := int(x.stats.psi_skill)
	var rng := RandomNumberGenerator.new()
	Ops.train(s, rng)
	_check(int(x.stats.psi_skill) - skill >= 16 and int(x.stats.psi_skill) - skill <= 24, "training: the first month 16 to 24")
	var strength := int(x.stats.psi_strength)
	Ops.train(s, rng)
	_check(int(x.stats.psi_strength) == strength, "training: M.C. strength never changes")
	for i in Ops.soldiers_of(s, b).size():
		Ops.toggle_training(s, b, Ops.soldiers_of(s, b)[i])
	_check(int(Ops.used(s, b, "psi")) <= 10, "training: no more than the lab's ten places")

## The game's own words, from the player's ENGLISH.DAT: names, research topics as its lists show them, messages.
func _text() -> void:
	if not Text.ok():
		print("(no game files: the words are the English fallbacks)")
		_check(Text.name("Air Lock") == "Air Lock" and Text.line(57, "BUILD NEW BASE") == "BUILD NEW BASE", "text: fallbacks")
		return
	_check(Text.line(57) == "BUILD NEW BASE" and Text.line(59) == "EQUIP SUBMARINE", "text: the base view's buttons")
	_check(Text.name("Air Lock") == "Air-Lock" and Text.name("Engineers") == "Technicians", "text: the game's names")
	_check(Text.name("No Such Thing") == "No Such Thing", "text: a name the game lacks, as it is")
	_check(Text.topic("M.C. Lab") == "M.C.-Lab" and Text.name("M.C. Lab") != "M.C.-Lab", "text: a topic as the research list has it")
	_check(Text.topic("Aquatoid Soldier") == "Aquatoid Soldier" and Text.topic("Aquatoid autopsy") == "Aquatoid autopsy",
		"text: live aliens and autopsies built as the game builds them (%s, %s)" % [Text.topic("Aquatoid Soldier"),
		Text.topic("Aquatoid autopsy")])
	var m := Text.message(253)
	_check(m[0].begins_with("NO FREE SUB PENS") and m[1] != "", "text: a message's title and its text")
	_check(Text.shown("NOT ENOUGH MONEY!").begins_with("NOT ENOUGH MONEY") and Text.shown("ODD") == "ODD", "text: the rules' messages")
	var research_named := 0
	for name in Tech.RESEARCH:
		if Text.topic(name) != name or Text.NAMES.has(name) or Text.TOPICS.has(name):
			research_named += 1
	_check(research_named >= 90, "text: most research topics have the game's name (%d)" % research_named)
