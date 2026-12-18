extends SceneTree
# The Displacer: values of both versions, swimming, steered torpedoes, explosions, its own end, and the waypoint controls.
# godot --path project --script ../tests/displacer.gd
var fails := 0
func ck(c: bool, m: String) -> void:
	if not c:
		fails += 1
		if fails < 30: print("FAIL ", m)
func scene(race: String, armour: String, map_name: String) -> Node:
	var s: Node = load("res://scenes/main.tscn").instantiate()
	var map = s.get_node("TftdMapNode")
	map.set("alien_race", race); map.set("xcom_armour", armour); map.set("map_name", map_name)
	root.add_child(s)
	return s
func side(map, faction: int) -> Array:
	return map.get_units().filter(func(u): return u.get_faction() == faction and u.is_alive())
func tiles_of(u) -> Array:
	var p: Vector3i = u.get_grid_pos()
	return [p] if u.get_size() == 1 else [p, p + Vector3i(1, 0, 0), p + Vector3i(0, 1, 0), p + Vector3i(1, 1, 0)]
func check_places(map) -> void:
	var taken := {}
	for u in map.get_units():
		if not u.is_alive(): continue
		for t in tiles_of(u):
			ck(not taken.has(t), "%s shares tile %s" % [u.name, t]); taken[t] = 1
			if not u.is_flying(): ck(map.is_standable(t), "%s stands on a bad tile" % u.name)
func settle(map) -> void:
	for i in 400:
		await process_frame
		if not map.any_unit_dying() and not map.any_unit_moving(): return
	ck(false, "never came to rest")
# Ends the turn and waits until the player may act again.
func next_turn(s, map) -> void:
	s._on_end_turn_pressed()
	var t0 := Time.get_ticks_msec()
	while map.get_active_faction() != 0 and not s._battle_over and Time.get_ticks_msec() - t0 < 40000: await process_frame
	await settle(map)
func wipe(s) -> void:
	root.remove_child(s); s.queue_free(); await process_frame

func _initialize() -> void:
	seed(3)
	# Worked out by hand from the rule files: TU of snap and aimed shot, chances, armour, health, TU.
	for r in [["TANK01S", 30, 60, 51, 60, 130, 90, 100], ["TANK01P", 1, 66, 60, 60, 130, 90, 100]]:
		var s := scene("AQUA", r[0], "CORAL01"); var map = s.get_node("TftdMapNode")
		for i in 3: await process_frame
		ck(side(map, 0).size() > 0, "no %s placed" % r[0])
		var u = side(map, 0)[0]
		var got := [map.get_shot_tu(u, false), map.get_shot_tu(u, true), map.get_hit_chance(u, false), map.get_hit_chance(u, true),
			u.get_armor(), u.get_max_health(), u.get_max_tu()]
		ck(got == r.slice(1), "%s values %s" % [r[0], got])
		ck(u.is_flying() and u.get_size() == 2, "it does not swim")
		ck(map.can_shoot(u, false) == (r[0] == "TANK01S") and map.can_shoot(u, true), "kinds of shot")
		ck(map.get_max_waypoints(u) == (0 if r[0] == "TANK01S" else 9), "waypoints")
		var up := Vector3i(-1, -1, -1)
		for t in map.reachable_tiles_for(u, u.get_tu()): if t.z > u.get_grid_pos().z: up = t
		ck(up.x >= 0, "cannot rise")
		ck(map.unit_move(u, up), "does not go up")
		await settle(map)
		var level: int = u.get_grid_pos().z
		ck(level > 0, "still on the ground")
		# Its own side shoots it down: the wreck must lie on the ground.
		Engine.time_scale = 8.0
		for turn in 12:
			for other in side(map, 0):
				while other != u and u.is_alive() and map.unit_fire(other, u.get_grid_pos(), true).fired: await process_frame
			if not u.is_alive(): break
			await next_turn(s, map)
		await settle(map)
		Engine.time_scale = 1.0
		ck(not u.is_alive(), "%s was not shot down" % r[0])
		if not u.is_alive():
			var e: Vector2 = u.get_body_extent()
			ck(absf(e.x) < 0.12 and e.y < 2.6, "wreck reaches from %.2f to %.2f" % [e.x, e.y])
			ck(u.get_grid_pos().z == 0 or map.is_standable(u.get_grid_pos()), "the wreck hangs in the water")
		print(r[0], " rose to level ", level, ", shot down: ", not u.is_alive(), " lies on level ", u.get_grid_pos().z)
		await wipe(s)

	# What a launch refuses.
	var s := scene("TASOTHS", "TANK01P", "CORAL04"); var map = s.get_node("TftdMapNode")
	for i in 3: await process_frame
	var p = side(map, 0)[0]
	var at: Vector3i = p.get_grid_pos()
	var far := Vector3i(map.get_map_cols() - 1, map.get_map_rows() - 1, 0)
	var ten: Array = []
	for i in 10: ten.append(Vector3i(i % 2 + 5, i / 2, 1))
	for bad in [[], [at], [at + Vector3i(1, 1, 0)], ten, [Vector3i(-1, 0, 0)], [Vector3i(0, 0, 99)], [far, far]]:
		ck(not map.unit_launch(p, bad).fired, "launched along %s" % [bad])
	ck(not map.unit_fire(p, far, false).fired, "fired a snap shot")
	ck(p.get_tu() == 100, "a refused launch costs TUs")
	var other = side(map, 1)[0]
	for i in 30: await process_frame
	map.end_turn() # the aliens' own turn
	ck(not map.unit_launch(other, [at]).fired, "a Tasoth launched a torpedo")
	await wipe(s)

	# Steered battles on every map: nobody misplaced, the torpedo ends where it blows up, the blast does what it says.
	var launches := 0; var caught := 0; var killed := 0; var broke := 0; var left_map := 0; var bends := 0; var times := []
	var near_power: Array = []
	Engine.time_scale = 6.0
	for n in 13:
		s = scene(["TASOTHS", "ZOMBIE", "TENTAC", "XARQUID"][n % 4], "TANK01P", "CORAL%02d" % n); map = s.get_node("TftdMapNode")
		for i in 3: await process_frame
		for turn in 3:
			for u in side(map, 0):
				if not u.is_alive() or s._battle_over: continue
				var goal = side(map, 1)
				if goal.is_empty(): break
				var to: Vector3i = goal.pick_random().get_grid_pos()
				var over: Vector3i = (u.get_grid_pos() + to) / 2; over.z = map.get_level_count() - 1
				var way := [over, Vector3i(to.x, to.y, over.z), to]
				if way[0] == way[1]: way.remove_at(0)
				var before := {}
				for x in map.get_units(): before[x] = x.get_health()
				var t0 := Time.get_ticks_usec()
				var r: Dictionary = map.unit_launch(u, way)
				if not r.fired: continue
				times.append((Time.get_ticks_usec() - t0) / 1000.0)
				launches += 1
				ck(u.get_tu() <= 34, "launch was too cheap")
				ck(r.path.size() >= 2 and r.path[0].distance_to(u.global_position) < 3.0, "does not start at the tank")
				if r.hit_type != 0: ck(r.path[-1].distance_to(map.unit_world_pos(r.hit_tile)) < 5.0, "strikes somewhere else")
				if r.path.size() > 2: bends += 1
				if r.hit_type == 0: left_map += 1; ck(r.victims.is_empty() and not r.destroyed, "blew up outside the map")
				if r.destroyed: broke += 1
				for x in before:
					if x.get_health() < before[x]: ck(x in r.victims, "%s was hurt without being listed" % x.name)
				for v in r.victims:
					caught += 1
					if not v.is_alive(): killed += 1
					ck(Vector3(v.get_grid_pos() - r.hit_tile).length() < 16, "caught from afar")
				if r.unit: ck(r.unit in r.victims, "struck but not caught")
				await settle(map)
				for i in 3: await process_frame
				check_places(map)
			if s._battle_over: break
			await next_turn(s, map)
		while map.any_unit_dying(): await process_frame
		for i in 60: await process_frame
		ck(not s._effects.is_busy(), "effects never end")
		for u in map.get_units():
			if u.get_type_key() == "TANK01P" and not u.is_alive():
				var e: Vector2 = u.get_body_extent()
				ck(absf(e.x) < 0.12 and e.y < 2.6, "wreck reaches from %.2f to %.2f" % [e.x, e.y])
		await wipe(s)
	Engine.time_scale = 1.0
	times.sort()
	print("launches ", launches, " with bends ", bends, " caught ", caught, " killed ", killed, " broke terrain ", broke, " left the map ", left_map, " ms each: median ", snappedf(times[times.size() / 2], 0.1), " most ", snappedf(times[-1], 0.1))
	ck(launches > 40 and bends > 10 and killed > 10 and broke > 10, "too little happened")

	# The controls: clicks set waypoints, a second click on the last one launches.
	s = scene("TASOTHS", "TANK01P", "CORAL04"); map = s.get_node("TftdMapNode")
	for i in 3: await process_frame
	p = side(map, 0)[0]
	ck(map.select_unit_at(p.get_grid_pos()), "not selected")
	s._set_fire_mode(2)
	ck(s._steering(), "not steering")
	ck(s._mode_btn_snap.disabled and s._mode_btn_aimed.text == "Launch (66 TU)", "buttons say %s" % s._mode_btn_aimed.text)
	s._add_waypoint(p.get_grid_pos()); ck(s._waypoints.is_empty(), "own tile taken")
	var a := Vector3i(map.get_map_cols() / 2, map.get_map_rows() / 2, 1)
	s._add_waypoint(a); s._add_waypoint(far)
	ck(s._waypoints.size() == 2 and s._preview_root.get_child_count() > 4, "waypoints not shown")
	s._on_unit_selected(p); ck(s._waypoints.is_empty(), "waypoints kept for another unit")
	s._add_waypoint(a); s._add_waypoint(a)
	ck(s._waypoints.is_empty() and p.get_tu() == 34, "second click did not launch (%d TU)" % p.get_tu())
	ck(s._cost_label.text == "Torpedo away", "says " + s._cost_label.text)
	ck(s._effects.is_flying(), "nothing flies")
	while s._effects.is_flying(): await process_frame
	for i in 20: await process_frame
	ck(s._cost_label.text != "Torpedo away", "never tells the result")
	await settle(map)
	if p.is_alive() and not s._battle_over:
		ck(s._fire_mode == 0, "still aiming after the launch") # as in the game: the shot is chosen again
		s._set_fire_mode(2)
		s._add_waypoint(a); s._add_waypoint(far); s._on_aimed_pressed()
		ck(p.get_tu() == 34 and s._cost_label.text.begins_with("Cannot"), "launched without TUs: " + s._cost_label.text)
		ck(s._waypoints.size() == 2, "the plan is gone")
		s._on_end_turn_pressed()
		ck(s._waypoints.is_empty(), "the plan outlives the turn")
	await wipe(s)
	# Terrain: a platform over the blast breaks, and a hidden alien does not show up before the torpedo is there.
	s = scene("AQUA", "TANK01P", "CORAL04"); map = s.get_node("TftdMapNode")
	for i in 3: await process_frame
	var hidden := 0
	for u in side(map, 0):
		for e in side(map, 1):
			if e.visible or not u.is_alive(): continue
			var r: Dictionary = map.unit_launch(u, [Vector3i(u.get_grid_pos().x, u.get_grid_pos().y, 2) + Vector3i(2, 2, 0), e.get_grid_pos()])
			if r.fired and r.unit == e and not e.is_alive():
				hidden += 1
				ck(not e.visible, "a hidden alien shows up too early")
			await settle(map)
	print("hidden aliens killed: ", hidden)
	print("FAILS=", fails)
	quit()
