extends SceneTree
# The base operations: placing facilities by the game's rule (next to a finished one, on empty cells, inside the base,
# paid for), taking them down only when nothing is cut off from the air lock, building a day at a time, buying with
# its limits (money, quarters, sub pens, stores) and what arrives, selling, choosing a craft's crew and loading it,
# what goes into the battle, a saved game keeping all of it; and every base screen drawn and reached by its button.
# The base in 3D (base3d.gd): its rooms, tunnels, scaffolds and craft built from the base without rendering, what is
# under the mouse, flying in to a room and its staff, placing a facility.
# godot --path project --headless --script ../tests/base_operations.gd

const GeoState := preload("res://geoscape/geo_state.gd")
const Ops := preload("res://basescape/base_ops.gd")
const Rules := preload("res://basescape/base_rules.gd")
const Kit := preload("res://basescape/ui_kit.gd")
const Trade := preload("res://basescape/pages_trade.gd")
const Pages := preload("res://basescape/pages_base.gd")
const UiClick := preload("res://scripts/ui_click.gd")
const Text := preload("res://basescape/game_text.gd")

var _fails := 0

func _check(cond: bool, msg: String) -> void:
	if not cond:
		print("FAIL: ", msg)
		_fails += 1

## Waits frame by frame until cond holds, at most secs seconds of real time (not a frame count: headless frames can be
## far shorter than a drawn one, and the roofs fade by time). Whether it came true.
## Waits for cond: for at least secs of real time and at least 60 frames a second's worth of frames, so a machine
## busy with other Godots (few, slow frames) is not taken for a fault; never longer than a minute.
func _until(cond: Callable, secs := 5.0) -> bool:
	var start := Time.get_ticks_msec()
	var frames := 0
	await process_frame # at least one frame, as a wait always was
	while not cond.call():
		var ms := Time.get_ticks_msec() - start
		if (ms > secs * 1000.0 and frames > int(secs * 60.0)) or ms > 60000:
			return false
		await process_frame
		frames += 1
	return true

func _initialize() -> void:
	_facilities()
	_trade()
	_crew()
	_saved()
	_new_base()
	await _base3d()
	await _screens()
	print("FAILS=", _fails)
	quit(_fails)

## A new base: priced by its region, refused on land, beyond eight bases and without the money; founded empty, its air
## lock placed anywhere first, free and ready at once.
func _new_base() -> void:
	var s = GeoState.new_game()
	_check(Ops.region_at(38.0, 332.0) == "North Atlantic" and Ops.base_cost(38.0, 332.0) == 800000,
		"the first base's site: the North Atlantic, $800,000")
	_check(Ops.region_at(35.0, 18.0) == "Mediterranean" and Ops.base_cost(35.0, 18.0) == 1000000, "the Mediterranean")
	_check(Ops.region_at(10.0, 120.0) == "South China Sea", "the South China Sea")
	_check(Ops.base_cost(45.0, 80.0) == -1 and Ops.why_not_found(s, 45.0, 80.0) != "", "no base on land")
	var funds: int = s.funds
	var b := Ops.found_base(s, "", 35.0, 18.0)
	_check(not b.is_empty() and s.funds == funds - 1000000 and s.bases.size() == 2, "a base founded, paid for")
	_check(b.get("unnamed", false) and b.fac.is_empty() and int(b.scientists) == 0, "empty, no one in it, its name to ask")
	Ops.ensure(s, b)
	_check(int(b.scientists) == 0 and b.fac.is_empty(), "and kept so when brought up to date")
	_check(not Ops.can_place(b, "Living Quarters", 0, 0) and Ops.can_place(b, "Air Lock", 5, 5),
		"its air lock first, anywhere")
	_check(Ops.place_lift(s, b, 5, 5) == "" and s.funds == funds - 1000000 and int(Ops.at(b, 5, 5).days) == 0,
		"the air lock free and ready at once")
	_check(Ops.place_lift(s, b, 0, 0) != "" and Ops.can_place(b, "Living Quarters", 4, 5), "only one; then building on")
	s.funds = 100000
	_check(Ops.found_base(s, "Poor", 38.0, 332.0).is_empty(), "not without the money")
	s.funds = 100000000
	while s.bases.size() < Rules.MAX_BASES:
		Ops.found_base(s, "B", 38.0, 332.0)
	_check(Ops.found_base(s, "Ninth", 38.0, 332.0).is_empty(), "no more than eight bases")

## A base as the first saves had it (a small grid of names, the stores under their old names): these checks were
## written for it, and it also tries how an old base is brought up to date. A new game now starts with the game's
## own starting base (tests/geoscape.gd).
func _new() -> Array:
	var s = GeoState.new_game()
	var b: Dictionary = s.bases[0]
	var grid := []
	for r in 6:
		grid.append(["", "", "", "", "", ""])
	grid[2][2] = "Access Lift"
	grid[2][3] = "Living Quarters"
	grid[3][2] = "General Stores"
	grid[3][3] = "Sub Pen"
	b.facilities = grid
	b.stores = {"GAUSS_RIFLE": 4, "DART_GUN": 8, "MAGNA_BLAST_GRENADE": 10}
	for key in ["fac", "scientists", "engineers"]:
		b.erase(key)
	Ops.ensure(s, b)
	return [s, b]

func _facilities() -> void:
	var sb := _new()
	var s = sb[0]
	var b: Dictionary = sb[1]
	_check(b.fac.size() == 4 and not Ops.at(b, 2, 2).is_empty() and Ops.at(b, 2, 2).type == "Air Lock",
		"an old base's grid becomes its facility list, the access lift an air lock")
	_check(not Ops.can_place(b, "Laboratory", 0, 0), "not cut off from the rest")
	_check(Ops.can_place(b, "Laboratory", 1, 2), "next to the air lock")
	_check(not Ops.can_place(b, "Laboratory", 2, 2), "not on a facility")
	_check(not Ops.can_place(b, "Sub Pen", 5, 2), "a sub pen does not hang over the edge")
	_check(Ops.can_place(b, "Sub Pen", 0, 1), "a sub pen with a side against a facility")
	var funds: int = s.funds
	_check(Ops.build(s, b, "Laboratory", 1, 2) == "", "building a laboratory")
	_check(s.funds == funds - 750000, "it is paid for at once")
	_check(Ops.at(b, 1, 2).days == 26, "it takes 26 days")
	_check(not Ops.can_place(b, "Workshop", 0, 2), "not next to one still being built (the game's rule)")
	_check(Ops.capacity(b, "labs") == 0, "a laboratory still being built gives no room")
	s.funds = 100
	_check(Ops.build(s, b, "Workshop", 2, 1) == "NOT ENOUGH MONEY!", "no money, no workshop")
	s.funds = 5000000
	# a day at a time
	s.clock.seconds += 25 * 86400
	Ops.advance(s, 25 * 86400)
	_check(int(Ops.at(b, 1, 2).days) == 1, "25 days on, a day left (%d)" % int(Ops.at(b, 1, 2).days))
	s.clock.seconds += 86400
	Ops.advance(s, 86400)
	_check(int(Ops.at(b, 1, 2).days) == 0 and Ops.capacity(b, "labs") == 50, "finished, its 50 places count")
	# taking down
	var lift := Ops.at(b, 2, 2)
	_check(Ops.why_not_dismantle(s, b, lift) != "", "the air lock may not go while anything hangs on it")
	_check(Ops.build(s, b, "General Stores", 0, 2) == "", "stores beyond the laboratory")
	s.clock.seconds += 10 * 86400
	Ops.advance(s, 10 * 86400)
	_check(Ops.why_not_dismantle(s, b, Ops.at(b, 1, 2)).begins_with("CANNOT DISMANTLE"), "the laboratory holds the stores on")
	_check(Ops.why_not_dismantle(s, b, Ops.at(b, 0, 2)) == "", "the stores at the end may go")
	_check(Ops.dismantle(s, b, Ops.at(b, 0, 2)) == "" and Ops.at(b, 0, 2).is_empty(), "taken down")
	_check(Ops.why_not_dismantle(s, b, Ops.at(b, 2, 3)) == "FACILITY IN USE", "the only stores, full of things, may not go")
	_check(b.facilities[2][1] == "Laboratory" and b.facilities[2][0] == "", "the grid of names follows")

func _trade() -> void:
	var sb := _new()
	var s = sb[0]
	var b: Dictionary = sb[1]
	var funds: int = s.funds
	_check(Ops.purchase(s, b, "Dart Gun", 5) == "", "buying dart guns")
	_check(s.funds == funds - 4000, "paid")
	_check(int(b.stores.get("Dart Gun", 0)) == 8, "they are not here yet")
	s.clock.seconds += 24 * 3600
	Ops.advance(s, 24 * 3600)
	_check(int(b.stores.get("Dart Gun", 0)) == 13, "a day later they are (%d)" % int(b.stores.get("Dart Gun", 0)))
	_check(Ops.purchase(s, b, "Coelacanth/Gas Cannon", 9) == "NOT ENOUGH STORE SPACE!", "the stores hold 50")
	_check(Ops.purchase(s, b, "Aquanaut", 50) == "NOT ENOUGH LIVING SPACE!", "the quarters hold 50 with 28 in")
	_check(Ops.purchase(s, b, "TRITON", 1) == "NO FREE SUB PENS FOR PURCHASE!", "the one pen is taken")
	s.funds = 10
	_check(Ops.purchase(s, b, "Aquanaut", 1) == "NOT ENOUGH MONEY!", "no money")
	s.funds = 1000000
	var before: int = s.soldiers.size()
	_check(Ops.purchase(s, b, "Aquanaut", 2) == "", "recruiting two")
	s.clock.seconds += 72 * 3600
	Ops.advance(s, 72 * 3600)
	_check(s.soldiers.size() == before + 2, "they come three days later")
	funds = s.funds
	_check(Ops.sell(s, b, "Dart Gun", 3) == "" and s.funds == funds + 1800, "selling three dart guns for $600 each")
	_check(Ops.sell(s, b, "Dart Gun", 99) != "", "not more than there are")
	var costs := Ops.monthly_costs(s, b)
	_check(costs.total == costs.crafts + costs.soldiers + costs.engineers + costs.scientists + costs.facilities,
		"the month's bill adds up")
	_check(costs.facilities == 4000 + 10000 + 5000 + 25000, "upkeep of the four facilities")

func _crew() -> void:
	var sb := _new()
	var s = sb[0]
	var b: Dictionary = sb[1]
	var c: Dictionary = s.crafts[0]
	var first: Dictionary = s.soldiers[0]
	_check(Ops.crew_of(s, c).size() == 8, "eight aboard at the start")
	_check(Ops.toggle_crew(s, c, first) == "" and int(first.craft) == -1, "one taken off")
	_check(Ops.toggle_crew(s, c, first) == "" and int(first.craft) == int(c.id), "and put back")
	for i in 10:
		Ops.new_soldier(s, b)
	var refused := ""
	for x in Ops.soldiers_of(s, b):
		if int(x.craft) != int(c.id):
			var why := Ops.toggle_crew(s, c, x)
			if why != "":
				refused = why
	_check(Ops.crew_of(s, c).size() == 14 and refused == "NO MORE SPACE ON CRAFT!", "a Triton takes fourteen")
	_check(Ops.load_craft(b, c, "Dart Gun", 3) == 3 and int(c.items["Dart Gun"]) == 3 and int(b.stores["Dart Gun"]) == 5,
		"three dart guns from the stores onto the craft")
	_check(Ops.load_craft(b, c, "Dart Gun", 99) == 5, "no more than the stores hold")
	_check(Ops.load_craft(b, c, "Dart Gun", -2) == -2 and int(b.stores["Dart Gun"]) == 2, "two back")
	c.target = {"kind": "site", "id": s.sites[0].id}
	var m: Dictionary = s.mission_for(c)
	_check(m.squad == 14 and m.crew.size() == 14, "the battle gets the fourteen aboard")
	_check(int(m.loadout.get("Dart Gun", 0)) == 6, "and what they load (%s)" % str(m.loadout))
	c.status = "out"
	var off: Dictionary = Ops.crew_of(s, c)[0]
	_check(Ops.toggle_crew(s, c, off) == "CRAFT IS OUT!", "the crew of a craft that is out stays as it is")

func _saved() -> void:
	var sb := _new()
	var s = sb[0]
	var b: Dictionary = sb[1]
	Ops.build(s, b, "Living Quarters", 1, 2)
	Ops.purchase(s, b, "Jet Harpoon", 2)
	Ops.load_craft(b, s.crafts[0], "Magna-Blast Grenade", 4)
	var again = GeoState.from_json(s.to_json())
	var b2: Dictionary = again.bases[0]
	_check(again.to_json() == s.to_json(), "a saved game comes back unchanged")
	_check(Ops.at(b2, 1, 2).type == "Living Quarters" and int(Ops.at(b2, 1, 2).days) == 16, "the facility being built")
	_check(b2.transfers.size() == 1 and b2.transfers[0].what == "Jet Harpoon", "the order on its way")
	_check(int(again.crafts[0].items["Magna-Blast Grenade"]) == 4, "the craft's load")

func _base3d() -> void:
	var B3 = load("res://basescape/base3d.gd")
	var sb := _new()
	var s = sb[0]
	var b: Dictionary = sb[1]
	var p: Dictionary = B3.plan(s, b)
	_check(p.rooms.size() == 4, "four rooms at the start")
	_check(p.tunnels.size() == 4, "tunnels: air lock to quarters and stores, both of them to the pen (%d)" % p.tunnels.size())
	_check(p.subs.size() == 1 and p.subs[0].pen.type == "Sub Pen", "the Triton at home in its pen")
	Ops.build(s, b, "Laboratory", 1, 2)
	var w = B3.new()
	root.add_child(w)
	w.build(s, b)
	_check(w.rooms.size() == 5 and w.frames.size() == 1 and w.tunnels.size() == 4,
		"five rooms, one of them a scaffold with no tunnel yet (%d, %d, %d)" % [w.rooms.size(), w.frames.size(), w.tunnels.size()])
	_check(w.subs.size() == 1, "the craft shown")
	var ok := true
	for r in w.rooms:
		if not r.building and (r.roof.is_empty() or r.spots.size() < 2):
			ok = false
	_check(ok, "every finished room has a roof to fade and places for its staff")
	_check(w.frames[0].node.find_child("DaysLeft", true, false).text == "26", "the days left over the scaffold")
	_check(w.pick(Vector3(25, 60, 25), Vector3.DOWN).fac.get("type", "") == "Air Lock", "looking straight down on the air lock")
	var empty: Dictionary = w.pick(Vector3(5, 60, 55), Vector3.DOWN)
	_check(empty.fac.is_empty() and empty.cell == Vector2i(0, 5), "an empty cell of sea floor")
	_check(w.pick(Vector3(35, 3, -20), Vector3(0, 0, 1)).fac.get("type", "") == "Living Quarters",
		"a look along the sea bed hits the first room in the way")
	_check(not w.sync(s, b), "nothing changed, nothing built again")
	s.research.append({"topic": "Sonic Pistol", "scientists": 10, "base": int(b.id)}) # the lab's people: on research
	Ops.at(b, 1, 2).days = 0
	_check(w.sync(s, b) and w.frames.is_empty() and w.tunnels.size() == 5, "the laboratory finished: built again, joined")
	# every tunnel meets an open doorway at both ends (the 2 x 2 sub pen's at each cell's edge, not its middle)
	var shut := []
	var pen_doors := 0
	for t in w.tunnels:
		for r in w.rooms:
			if r.building or r.get("doors", []).is_empty():
				continue
			var half: float = B3.CELL * r.size * 0.5
			var rel: Vector3 = t.pos - r.center
			if absf(rel.x) > half + 1.0 or absf(rel.z) > half + 1.0 or (absf(rel.x) < half - 1.0 and absf(rel.z) < half - 1.0):
				continue # not at this room's wall
			var at: Vector3 = t.pos
			var open: Array = r.doors.filter(func(d): return not d.mi.visible and Vector2(d.at.x - at.x, d.at.z - at.z).length() < 1.5)
			if open.is_empty():
				shut.append("%s at %s" % [r.f.type, t.pos])
			elif r.f.type == "Sub Pen":
				pen_doors += 1
	_check(shut.is_empty() and pen_doors >= 2, "every tunnel meets an open door, the sub pen's too (%d; shut: %s)" % [pen_doors, shut])
	# every modelled room stays on its own cells: nothing of it out across the sea bed or a neighbour's floor
	var spill := []
	for r in w.rooms:
		if r.building or not r.model:
			continue
		var half: float = B3.CELL * r.size * 0.5 + 2.0
		for m in r.node.find_children("*", "MeshInstance3D", true, false):
			var box: AABB = B3._xf_to(m, r.node) * (m as MeshInstance3D).get_aabb()
			if box.position.x < -half or box.position.z < -half or box.end.x > half or box.end.z > half:
				spill.append("%s/%s %s" % [r.f.type, m.name, box])
	_check(spill.is_empty(), "every room's model inside its own cells (%s)" % [spill])
	w.select(Ops.at(b, 1, 2))
	var lab: Dictionary = w.selected
	_check(not lab.is_empty() and lab.f.type == "Laboratory", "flown in to the laboratory")
	# a laboratory model with its spots has a figure for every scientist (tests/base3d_lab.gd), else one for three
	var want: int = 10 if lab.get("lab") != null else B3.figures(10, lab.spots.size())
	_check(w._workers.size() == want and w._workers.size() > 0,
		"its ten scientists as figures (%d of %d)" % [w._workers.size(), want])
	_check(await _until(func(): return lab.roof_a < 1.0), "its roof fading")
	w.deselect()
	# the tops open by default, as the game's view from above; straight down on the base, north up
	_check(w.roofs_open and w.rooms.all(func(r): return r.roof_a <= 0.0), "every module's top open")
	w.overview(true)
	var fwd: Vector3 = -w.camera.global_basis.z
	var up: Vector3 = w.camera.global_basis.y
	_check(fwd.dot(Vector3.DOWN) > 0.999 and up.dot(Vector3(0, 0, -1)) > 0.999, "the view straight down, north up")
	_check(w.pick(w.camera.global_position, fwd).cell == Vector2i(3, 3), "the base's middle in the middle of the view")
	w.set_roofs_open(false)
	_check(await _until(func(): return w.rooms.all(func(r): return r.building or r.roof_a >= 1.0)), "R: the tops back on")
	w.set_roofs_open(true)
	# Show/hide roofs (R or the note) in every view: all on, then all off; flown in, the room's own roof too
	w.toggle_roofs()
	_check(w.roofs_shown() and await _until(func(): return w.rooms.all(func(r): return r.building or r.roof_a >= 1.0)),
		"Show/hide roofs from above: every roof on")
	w.toggle_roofs()
	var off_ok: bool = not w.roofs_shown() and await _until(func(): return w.rooms.all(func(r): return r.roof_a <= 0.0))
	if not off_ok:
		print("  roofs: ", w.rooms.map(func(r): return "%s b=%s a=%.2f goal=%.2f" % [r.f.type, r.building, r.roof_a, w.roof_goal(r)]))
	_check(off_ok, "Show/hide roofs from above: every roof off")
	w.select(lab.f)
	w.toggle_roofs()
	_check(w.roofs_shown() and await _until(func(): return lab.roof_a >= 1.0), "flown in: its own roof on as well")
	w.toggle_roofs()
	_check(not w.roofs_shown() and await _until(func(): return lab.roof_a <= 0.0), "flown in: its roof off again")
	w.deselect()
	_check(w.selected.is_empty() and w._workers.is_empty(), "back out, the figures gone")
	_check(B3.room_info(s, b, Ops.at(b, 1, 2)).lines[0] == "SCIENTISTS AT WORK> 10 OF 50", "what the laboratory does")
	_check(B3.room_info(s, b, Ops.at(b, 3, 3)).lines[0] == "CRAFT> TRITON-1 IN THE PEN", "what the pen holds")
	w.set_ghost("Workshop", Vector2i(0, 2), true)
	_check(w._ghost.visible, "a ghost where a facility is being placed")
	w.set_ghost("", Vector2i(-1, -1), false)
	_check(not w._ghost.visible, "and gone")
	w.queue_free()
	await process_frame

func _screens() -> void:
	if not Kit.load_files():
		print("(no game files: the screens are not drawn)")
		return
	Engine.set_meta("tftd_geo_state", GeoState.new_game())
	var host = load("res://basescape/basescape.tscn").instantiate()
	root.add_child(host)
	await process_frame
	var labels := ["BASE INFORMATION", "AQUANAUTS", Text.line(59, "EQUIP SUBMARINE"), "BUILD FACILITIES", "RESEARCH", "MANUFACTURE",
		"TRANSFER", "PURCHASE/RECRUIT", "SELL/SACK"]
	for label in labels:
		host._paint()
		var spot := Rect2i()
		for h in host.stack.back().hot:
			if h.id == label:
				spot = h.r
		_check(spot.size != Vector2i.ZERO, "the base view has a %s button" % label)
		host.click_at(spot.get_center().x, spot.get_center().y)
		_check(host.stack.size() == 2, "%s opens its screen" % label)
		var drawn = host.snapshot()
		_check(drawn.cmds.size() > 10, "%s is drawn" % label)
		host.pop()
	# the base in 3D: a click on a room flies in to it, its panel, back out; a right click goes to its screen
	var view = host.stack.back()
	_check(host.world.rooms.size() == host.base.fac.size(), "the base view shows the base in 3D")
	view.point_cell(Vector2i(2, 3))
	host.click_at(80, 100)
	_check(view.chosen().get("type", "") == "General Stores", "a click on a room flies in to it")
	host._paint()
	var ids := []
	for h in view.hot:
		ids.append(h.id)
	_check("BACK" in ids and Text.line(848, "Dismantle") in ids, "its panel has BACK and DISMANTLE")
	for h in view.hot:
		if h.id == Text.line(848, "Dismantle"):
			host.click_at(h.r.get_center().x, h.r.get_center().y)
	_check(view.message != "" and not Ops.at(host.base, 2, 3).is_empty(), "the stores may not go (full, or holding the base together)")
	host.click_at(10, 10) # the message away
	_check(view.escape() and view.chosen().is_empty(), "Escape flies back out")
	view.point_cell(Vector2i(2, 3))
	host.click_at(80, 100, true)
	_check(host.stack.size() == 2 and host.stack.back() is Trade.Sell,
		"a right click on the stores goes to selling")
	host.pop()
	# placing a facility by clicks: Build Facilities, the first in the list, a cell next to the air lock
	host.click_at(256, 116) # BUILD FACILITIES
	host.click_at(220, 66) # the first line: Living Quarters
	var page = host.stack.back()
	_check(page.get("type") == "Living Quarters", "picking a facility goes to placing it")
	page.set_cell(Vector2i(0, 0))
	_check(host.world._ghost.visible, "its ghost on the cells under the mouse")
	host.click_at(48, 80)
	_check(Ops.at(host.base, 0, 0).is_empty() and page.message != "", "not where it may not go")
	host.click_at(10, 10)
	page.set_cell(Vector2i(1, 2))
	host.click_at(48, 80)
	_check(not Ops.at(host.base, 1, 2).is_empty(), "a click on a free cell beside the air lock builds it")
	_check(not host.world._ghost.visible, "the ghost gone")
	host._paint()
	_check(host.world.frames.size() == 1, "and its scaffold in the 3D base")
	await _keys(host)
	await _presses(host)
	_new_base_screens(host)
	host.queue_free()

## A base founded on the Geoscape, opened: its name asked (typed), then its air lock placed, nothing else first.
func _new_base_screens(host) -> void:
	while host.stack.size() > 1:
		host.pop()
	var b := Ops.found_base(host.state, "", 35.0, 18.0)
	host.set_base(int(b.id))
	host._new_base_steps()
	var ask = host.stack.back()
	_check(ask.has_method("typed"), "a new base: its name asked first")
	for ch in "Nemo":
		var ev := InputEventKey.new()
		ev.pressed = true
		ev.unicode = ch.unicode_at(0)
		ask.typed(ev)
	host.click_at(128, 122) # OK
	_check(b.name == "Nemo" and not b.has("unnamed"), "named as typed")
	var lift = host.stack.back()
	_check(lift is Pages.PlaceLift, "then its air lock to place")
	lift.escape()
	lift.back() # not until it is placed
	_check(host.stack.back() == lift, "and no way round it")
	lift._cell = Vector2i(1, 4)
	lift._place()
	_check(host.stack.size() == 1 and not Ops.at(b, 1, 4).is_empty(), "placed: the new base's view")

## The mouse at a point of the 320 x 200 screen, through the screen's own input: pressed, let go, or moved.
func _mouse(host, p: Vector2, how: String) -> void:
	var at: Vector2 = host._view.position + (p + Vector2(0.5, 0.5)) * host._view.size.x / Kit.W
	var ev: InputEvent
	if how == "move":
		ev = InputEventMouseMotion.new()
	else:
		ev = InputEventMouseButton.new()
		ev.button_index = MOUSE_BUTTON_LEFT
		ev.pressed = how == "down"
	ev.position = at
	host._gui_input(ev)

## Buttons, arrows and rows as the game answers a press: a button clicks and stays pressed in while held, working when
## let go; a list's arrow works at once and again while held; the row under the mouse of a list is lit.
func _presses(host) -> void:
	while host.stack.size() > 1:
		host.pop()
	host._paint()
	var spot := Rect2i()
	for h in host.stack.back().hot:
		if h.id == "PURCHASE/RECRUIT":
			spot = h.r
	UiClick.last_entry = -1
	_mouse(host, spot.get_center(), "down")
	host._paint()
	var pressed: Array = host.snapshot().cmds.filter(func(c): return c[0] == "button" and c[3])
	_check(host.stack.size() == 1 and host.stack.back().pressed_id == "PURCHASE/RECRUIT" and pressed.size() == 1,
		"press: a button held down is pressed in, and has not worked yet")
	_check(UiClick.last_entry == UiClick.CLICK and UiClick.played > 0, "press: it clicks, the game's own click")
	_mouse(host, spot.get_center(), "up")
	_check(await _until(func(): return host.stack.size() == 2, 2.0), "press: let go, it works")
	var buy = host.stack.back()
	_check(buy.pressed_id == "", "press: and comes back up")
	host._paint()
	var arrow := {}
	for h in buy.hot:
		if h.kind == "repeat" and arrow.is_empty() and h.r.position.x == 254:
			arrow = h
	_check(not arrow.is_empty(), "press: the purchase list's rows have arrows")
	var name: String = buy._names[0]
	UiClick.last_entry = -1
	_mouse(host, arrow.r.get_center(), "down")
	_check(int(buy.order.get(name, 0)) == 1 and UiClick.last_entry == -1, "press: an arrow works at once, silently")
	await _until(func(): return false, 0.4)
	_check(int(buy.order.get(name, 0)) > 2 or buy.message != "", "press: held, it works again and again (%d)" % int(buy.order.get(name, 0)))
	_mouse(host, arrow.r.get_center(), "up")
	await process_frame
	_check(buy.pressed_id == "", "press: let go, the arrow comes back up")
	buy.message = ""
	_mouse(host, Vector2(60, 58), "move")
	var lit: Array = host.snapshot().cmds.filter(func(c): return c[0] == "lit")
	_check(lit.size() == 1 and (lit[0][1] as Rect2).has_point(Vector2(60, 58)), "the row under the mouse lit")
	_mouse(host, Vector2(60, 185), "move")
	_check(host.snapshot().cmds.filter(func(c): return c[0] == "lit").is_empty(), "and not once it has gone")
	host.pop()

## A key pressed as the player does, through Godot's input, nothing having the keyboard's focus.
func _press(key: Key) -> void:
	for down in [true, false]:
		var ev := InputEventKey.new()
		ev.keycode = key
		ev.physical_keycode = key
		ev.pressed = down
		Input.parse_input_event(ev)
		await process_frame
	await process_frame

## R and Escape on the base screen without focus: Escape closes a screen, flies out of a room, then goes to the
## Geoscape; R shows and hides the roofs.
func _keys(host) -> void:
	while host.stack.size() > 1:
		host.pop()
	host._paint()
	_check(host.get_viewport().gui_get_focus_owner() == null, "keys: nothing has the keyboard's focus")
	var shown: bool = host.world.roofs_shown()
	await _press(KEY_R)
	_check(host.world.roofs_shown() != shown, "keys: R shows or hides the roofs")
	await _press(KEY_R)
	_check(host.world.roofs_shown() == shown, "keys: R again puts them back")
	var spot := Rect2i()
	for h in host.stack.back().hot:
		if h.id == "BASE INFORMATION":
			spot = h.r
	host.click_at(spot.get_center().x, spot.get_center().y)
	_check(host.stack.size() == 2, "keys: a screen open")
	await _press(KEY_ESCAPE)
	_check(host.stack.size() == 1, "keys: Escape closes it")
	var view = host.stack.back()
	view.point_cell(Vector2i(2, 3))
	host.click_at(80, 100)
	_check(not view.chosen().is_empty() and not host.world.selected.is_empty(), "keys: flown in to a room")
	await _press(KEY_ESCAPE)
	_check(view.chosen().is_empty() and host.world.selected.is_empty() and host.stack.size() == 1,
		"keys: Escape flies back out to the whole base")
	await _press(KEY_ESCAPE)
	for i in 30:
		if current_scene != null:
			break
		await process_frame
	_check(current_scene != null and current_scene.scene_file_path == host.GEOSCAPE,
		"keys: Escape from the base view goes to the Geoscape")
	if current_scene != null:
		current_scene.queue_free()
		await process_frame

