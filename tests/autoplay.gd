extends SceneTree
var fails := 0
var log_shots := []
func ck(c: bool, m: String) -> void:
	if not c:
		fails += 1
		if fails < 20: print("FAIL ", m)
func idle(map) -> bool:
	var t := Time.get_ticks_msec()
	while map.any_unit_moving():
		await process_frame
		if Time.get_ticks_msec() - t > 20000: return false
	return true
func snap(p) -> void:
	for i in 3: await process_frame
	root.get_texture().get_image().save_png(p)
func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	seed(int(a[1]) if a.size() > 1 else 1)
	Engine.time_scale = 8.0
	var s: Node = load("res://scenes/main.tscn").instantiate()
	var map = s.get_node("TftdMapNode"); map.set("map_name", "CORAL00")
	if a.size() > 2: map.set("alien_race", a[2])
	root.add_child(s)
	for i in 4: await process_frame
	var totals := {"win": 0, "loss": 0, "timeout": 0}
	var stats := {"xs": 0, "xh": 0, "as": 0, "ah": 0, "react_x": 0, "react_a": 0}
	map.shot_fired.connect(func(sh, r):
		var f: int = sh.get_faction()
		var hit: bool = r.unit != null and r.unit.get_faction() != f
		if f == 0: stats.xs += 1; stats.xh += int(hit)
		else: stats.as += 1; stats.ah += int(hit)
		if f != map.get_active_faction(): stats["react_x" if f == 0 else "react_a"] += 1
		ck(sh.get_tu() >= 0, "negative TU"))
	var longest := 0
	for mi in 13:
		ck(map.map_name == "CORAL%02d" % mi, "map is " + map.map_name)
		var us: Array = map.get_units()
		ck(us.size() == 8, map.map_name + " has " + str(us.size()) + " units")
		var gap := 1e9; var seen0 := 0
		for u in us:
			for e in us:
				if u.get_faction() == 0 and e.get_faction() == 1: gap = minf(gap, Vector3(u.get_grid_pos() - e.get_grid_pos()).length())
			if u.get_faction() == 1 and u.visible: seen0 += 1
		if mi in [4, 10]: await snap(a[0] + "_start_" + map.map_name + ".png")
		var goal := {}
		var turn := 0
		while not s._battle_over and turn < 40:
			turn += 1
			for u in us:
				if s._battle_over: break
				if u.get_faction() != 0 or not u.is_alive(): continue
				for act in 6:
					if s._battle_over or not u.is_alive(): break
					var tgt = null
					for e in us:
						if e.get_faction() == 1 and e.is_alive() and e.visible and map.has_clear_shot(u, e.get_grid_pos()): tgt = e; break
					if tgt:
						if not map.unit_fire(u, tgt.get_grid_pos(), false).fired: break
						continue
					var rt: Array = map.reachable_tiles_for(u, u.get_tu() - map.get_shot_tu(u, false))
					if rt.is_empty(): break
					var pick = rt.pick_random()
					if randf() < 0.7: # sweep toward the far corner and back
						var want := Vector3(map.get_map_cols(), map.get_map_rows(), 0) if (turn / 6) % 2 == 0 else Vector3.ZERO
						for t in rt:
							if Vector3(t).distance_to(want) < Vector3(pick).distance_to(want): pick = t
					if not map.unit_move(u, pick): break
					ck(await idle(map), map.map_name + " player walk stuck")
			if s._battle_over: break
			s._on_end_turn_pressed()
			var t0 := Time.get_ticks_msec()
			while map.get_active_faction() != 0 and not s._battle_over:
				await process_frame
				if Time.get_ticks_msec() - t0 > 40000:
					ck(false, map.map_name + " ALIEN TURN STUCK"); break
			longest = maxi(longest, Time.get_ticks_msec() - t0)
			var pos := {}
			for u in us:
				if u.is_alive():
					ck(not pos.has(u.get_grid_pos()), map.map_name + " two units on one tile"); pos[u.get_grid_pos()] = 1
					ck(map.is_standable(u.get_grid_pos()), map.map_name + " unit on bad tile " + str(u.get_grid_pos()))
					ck(u.get_tu() <= u.get_max_tu(), "TU over max")
		var alive := [0, 0]
		for u in us: if u.is_alive(): alive[u.get_faction()] += 1
		var res: String = "timeout" if not s._battle_over else ("win" if alive[0] > 0 else "loss")
		totals[res] += 1
		while map.any_unit_dying(): await process_frame # the panel waits for the last fall
		for i in 3: await process_frame
		ck(s._battle_over == s._result_panel.visible, "result panel")
		print(map.map_name, " ", res, " after ", turn, " turns, soldiers ", alive[0], " aliens ", alive[1], ", start gap ", snappedf(gap, 0.1), ", aliens seen at start ", seen0)
		if mi == 4: await snap(a[0] + "_result.png")
		for i in 3: await process_frame
		s._on_next_map_pressed()
		for i in 4: await process_frame
	ck(map.map_name == "CORAL00", "wraps to CORAL00")
	s._on_restart_pressed()
	for i in 4: await process_frame
	ck(map.map_name == "CORAL00" and map.get_units().size() == 8 and map.get_turn_number() == 1, "restart")
	print(totals, " ", stats, " longest alien turn (8x speed) ms=", longest)
	print("FAILS=", fails)
	quit()
