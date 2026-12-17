extends SceneTree
# The units that are not soldiers: values, 2 x 2 tiles, swimming, zombies, and real battles against each.
# godot --path project --script ../tests/terror_units.gd -- [screenshot-prefix]
const RACES := ["TENTAC", "BIODRON", "ZOMBIE", "HALLUCIN", "TRISCEN", "XARQUID"]
var fails := 0
var steps := 0
var lifted := 0
var strikes := 0
var shots := 0
var zombies := 0
var hatched := 0
var current := ""
func ck(c: bool, m: String) -> void:
	if not c:
		fails += 1
		if fails < 30: print("FAIL ", current, " ", m)
func scene(race: String, armour: String, map_name: String) -> Node:
	var s: Node = load("res://scenes/main.tscn").instantiate()
	var map = s.get_node("TftdMapNode")
	map.set("alien_race", race); map.set("xcom_armour", armour); map.set("map_name", map_name)
	root.add_child(s)
	return s
func tiles_of(u) -> Array:
	var p: Vector3i = u.get_grid_pos()
	return [p] if u.get_size() == 1 else [p, p + Vector3i(1, 0, 0), p + Vector3i(0, 1, 0), p + Vector3i(1, 1, 0)]
# Nobody shares a tile, leaves the map, or (unless it swims) stands on nothing.
func check_places(map) -> void:
	var taken := {}
	for u in map.get_units():
		if not u.is_alive(): continue
		for t in tiles_of(u):
			ck(not taken.has(t), "%s shares tile %s with %s" % [u.name, t, taken.get(t)])
			taken[t] = u.name
			ck(t.x >= 0 and t.y >= 0 and t.x < map.get_map_cols() and t.y < map.get_map_rows(), "%s off the map" % u.name)
			if not u.is_flying(): ck(map.is_standable(t), "%s on a bad tile %s" % [u.name, t])
			ck(map.unit_at(t) == u, "unit_at misses part of %s" % u.name)
func on_step(_tile, map) -> void:
	steps += 1
	check_places(map)
func on_shot(sh, r, map) -> void:
	if sh.get_faction() == 0: return
	if not r.melee:
		shots += 1; return
	strikes += 1
	var near := false
	var struck = r.unit if r.unit else map.unit_at(r.hit_tile)
	for a in tiles_of(sh):
		# hit_tile is only the first tile of a tank
		for b in (tiles_of(struck) if struck else [r.hit_tile]):
			var d: Vector3i = (a - b).abs()
			near = near or (d.z == 0 and maxi(d.x, d.y) == 1)
	ck(near, "strike from afar")
	if sh.get_type_key() == "TENTAC" and r.unit and r.unit.get_size() == 1 and r.damage > r.unit.get_armor():
		var now = map.unit_at(r.hit_tile)
		ck(now != null and now.get_type_key() == "ZOMBIE" and now.get_faction() == 1, "no zombie rose")
		zombies += 1
func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	seed(5)
	# type, snap TU, aimed TU, snap %, aimed %, size: worked out by hand from the rule files
	for r in [["TENTAC", 14, 14, 80, 80, 1], ["BIODRON", 24, 48, 77, 90, 1], ["ZOMBIE", 6, 6, 80, 80, 1],
			["HALLUCIN", 9, 9, 90, 90, 2], ["TRISCEN", 21, 43, 68, 80, 2], ["XARQUID", 12, 24, 48, 65, 2]]:
		current = r[0]
		var s := scene(r[0], "TANK01", "CORAL04"); var map = s.get_node("TftdMapNode")
		for i in 3: await process_frame
		var alien = null; var tank = null
		for u in map.get_units():
			if u.get_faction() == 1: alien = u
			else: tank = u
		ck(alien != null and tank != null, "nobody placed")
		if alien == null or tank == null: continue
		var got := [map.get_shot_tu(alien, false), map.get_shot_tu(alien, true), map.get_hit_chance(alien, false), map.get_hit_chance(alien, true), alien.get_size()]
		ck(got == r.slice(1), "values %s" % [got])
		ck([map.get_shot_tu(tank, false), map.get_shot_tu(tank, true), map.get_hit_chance(tank, false), map.get_hit_chance(tank, true), tank.get_size()] == [21, 56, 36, 54, 2], "gas cannon values")
		check_places(map)
		# Every tile a unit may go to has room for all of it.
		var n := 0
		for t in map.reachable_tiles_for(alien, alien.get_tu()):
			n += 1
			if t.z != alien.get_grid_pos().z: lifted += 1
			for i in alien.get_size() ** 2:
				var q: Vector3i = t + Vector3i(i % 2, i / 2, 0)
				if not alien.is_flying(): ck(map.is_standable(q), "may walk onto %s" % q)
				var o = map.unit_at(q)
				ck(o == null or o == alien, "may walk into %s" % q)
		print(r[0], " can reach ", n, " tiles")
		s.queue_free(); await process_frame
	ck(lifted > 0, "no swimmer can change level")
	# A zombie that dies lets a Tentaculat out.
	current = "hatching"
	var z := scene("ZOMBIE", "TDXCOM_2", "CORAL04"); var zm = z.get_node("TftdMapNode")
	for i in 3: await process_frame
	zm.shot_fired.connect(func(_sh, r):
		if r.unit and r.unit.get_type_key() == "ZOMBIE" and not r.unit.is_alive():
			var now = zm.unit_at(r.unit.get_grid_pos())
			ck(now != null and now.get_type_key() == "TENTAC", "no Tentaculat came out")
			hatched += 1)
	Engine.time_scale = 8.0
	for turn in 14:
		if z._battle_over or hatched > 0: break
		for u in zm.get_units():
			if u.get_faction() != 0 or not u.is_alive(): continue
			for e in zm.get_units():
				if e.get_faction() == 1 and e.is_alive() and zm.can_see(u, e):
					while u.is_alive() and e.is_alive() and zm.unit_fire(u, e.get_grid_pos(), false).fired: await process_frame
		z._on_end_turn_pressed()
		var t0 := Time.get_ticks_msec()
		while zm.get_active_faction() != 0 and not z._battle_over and Time.get_ticks_msec() - t0 < 30000: await process_frame
	z.queue_free(); await process_frame
	# Battles: idle soldiers or tanks, real alien turns.
	for race in RACES:
		for side in ["TDXCOM_0", "TANK01", "TANK01S"]:
			current = race + " against " + side
			var s := scene(race, side, "CORAL07"); var map = s.get_node("TftdMapNode")
			map.shot_fired.connect(on_shot.bind(map))
			for i in 4: await process_frame
			for u in map.get_units(): u.step_completed.connect(on_step.bind(map))
			var turns := 0
			while not s._battle_over and turns < 10:
				turns += 1
				s._on_end_turn_pressed()
				var t0 := Time.get_ticks_msec()
				while map.get_active_faction() != 0 and not s._battle_over:
					await process_frame
					if Time.get_ticks_msec() - t0 > 40000: ck(false, "alien turn stuck"); break
				check_places(map)
			var alive := [0, 0]
			for u in map.get_units(): if u.is_alive(): alive[u.get_faction()] += 1
			print(current, ": turns ", turns, " alive ", alive)
			if a.size() > 0:
				for u in map.get_units(): u.visible = true
				for i in 6: await process_frame
				root.get_texture().get_image().save_png("%s_%s_%s.png" % [a[0], race, side])
			s.queue_free(); await process_frame
	print("steps ", steps, " strikes ", strikes, " shots ", shots, " zombies ", zombies, " hatched ", hatched, " other levels ", lifted)
	ck(strikes > 0 and shots > 0, "no attacks"); ck(zombies > 0, "nobody became a zombie"); ck(hatched > 0, "nothing hatched")
	print("FAILS=", fails)
	quit()
