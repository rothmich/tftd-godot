extends SceneTree
# TU costs and hit chances per race, melee reach and walls, and real strikes in battle.
# godot --path project --script ../tests/weapons_and_melee.gd -- [screenshot-prefix]
var fails := 0
var strikes := 0
var strike_hits := 0
var kills := 0
var arcs := 0
var pictures := 0
var prefix := ""
func ck(c: bool, m: String) -> void:
	if not c:
		fails += 1
		print("FAIL ", m)
func scene(race: String, map_name: String) -> Node:
	var s: Node = load("res://scenes/main.tscn").instantiate()
	var map = s.get_node("TftdMapNode")
	map.set("alien_race", race); map.set("map_name", map_name)
	root.add_child(s)
	return s
func on_shot(sh, r, map, race: String) -> void:
	if sh.get_faction() == 0:
		ck(not r.melee and not r.arc, "gauss rifle is a plain shot"); return
	ck(r.melee == (race == "CALCIN"), race + " melee flag")
	ck(r.arc == (race == "DEEPONE"), race + " arc flag")
	if r.arc: arcs += 1
	if not r.melee: return
	strikes += 1
	var d: Vector3i = (sh.get_grid_pos() - r.hit_tile).abs()
	ck(d.z == 0 and maxi(d.x, d.y) == 1, "strike reaches " + str(d))
	ck(not r.has("destroyed"), "strike damages terrain")
	ck(r.damage >= 0 and r.damage <= 220, "strike damage " + str(r.damage))
	if r.unit:
		strike_hits += 1
		ck(r.unit.get_faction() == 0, "struck its own side")
		if not r.unit.is_alive(): kills += 1
func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 0: prefix = a[0]
	seed(3)
	# race, snap TU, aimed TU, snap %, aimed %: worked out by hand from the rule files
	for r in [["AQUA", 21, 32, 39, 57], ["GILLMAN", 16, 24, 33, 49], ["LOBSTER", 22, 33, 40, 59], ["TASOTHS", 22, 33, 40, 59], ["CALCIN", 10, 10, 85, 85], ["DEEPONE", 15, 30, 37, 55]]:
		var s := scene(r[0], "CORAL00"); var map = s.get_node("TftdMapNode")
		for i in 3: await process_frame
		var us: Array = map.get_units(); var x = us[0]; var al = us[4]
		ck([map.get_shot_tu(x, false), map.get_shot_tu(x, true), map.get_hit_chance(x, false), map.get_hit_chance(x, true)] == [18, 36, 42, 65], "gauss rifle values")
		var got := [map.get_shot_tu(al, false), map.get_shot_tu(al, true), map.get_hit_chance(al, false), map.get_hit_chance(al, true)]
		ck(got == r.slice(1), "%s values %s" % [r[0], got])
		s.queue_free(); await process_frame
	# Reach and walls on every map, against the wall parts themselves.
	var open := 0; var walled := 0
	for mi in 13:
		var s := scene("CALCIN", "CORAL%02d" % mi); var map = s.get_node("TftdMapNode")
		for i in 3: await process_frame
		var c = map.get_units()[4]
		for z in map.get_level_count(): for y in map.get_map_rows(): for x in map.get_map_cols() - 2:
			var p := Vector3i(x, y, z)
			ck(not map.has_shot_from(c, p, p + Vector3i(2, 0, 0)), "distance 2"); ck(not map.has_shot_from(c, p, p), "distance 0")
			if z > 0: ck(not map.has_shot_from(c, p, p + Vector3i(1, 0, -1)), "other level")
			var ok: bool = map.has_shot_from(c, p, p + Vector3i(1, 0, 0))
			var west: int = int(map.get_tile_parts_xyz(p + Vector3i(1, 0, 0)).z) >> 16
			if west == 0: ck(ok, "open neighbour refused " + str(p)); open += 1
			elif not ok: walled += 1
			ck(ok == map.has_shot_from(c, p + Vector3i(1, 0, 0), p), "reach differs by direction")
		s.queue_free(); await process_frame
	print("neighbours open ", open, ", blocked by a wall ", walled)
	ck(walled > 0, "no walls on any map")
	# Battles: idle soldiers, real alien turns.
	Engine.time_scale = 6.0
	for race in ["CALCIN", "DEEPONE", "AQUA", "GILLMAN", "LOBSTER", "TASOTHS"]:
		for mi in ([3, 4, 7, 9] if race == "CALCIN" else [4]):
			var s := scene(race, "CORAL%02d" % mi); var map = s.get_node("TftdMapNode")
			map.shot_fired.connect(on_shot.bind(map, race))
			for i in 4: await process_frame
			var turns := 0
			while not s._battle_over and turns < 12:
				turns += 1
				s._on_end_turn_pressed()
				var t0 := Time.get_ticks_msec(); var before := strikes
				while map.get_active_faction() != 0 and not s._battle_over:
					await process_frame
					if prefix and strikes > before and pictures < 3:
						before = strikes; pictures += 1
						var who = null
						for e in map.get_units():
							if e.get_faction() == 1 and e.is_alive() and (who == null or e.get_tu() < who.get_tu()): who = e
						Engine.time_scale = 0.2
						var cam = s.get_node("Camera3D"); cam.set("_pivot", who.global_position + Vector3.UP); cam.set("_distance", 6.0); cam.set("_yaw", who.get_child(0).rotation.y + 1.3); cam.call("_update_camera_transform")
						for i in 8: await process_frame
						root.get_texture().get_image().save_png("%s_strike%d.png" % [prefix, pictures])
						Engine.time_scale = 6.0
					if Time.get_ticks_msec() - t0 > 40000: ck(false, race + " alien turn stuck"); break
			var alive := [0, 0]
			for u in map.get_units(): if u.is_alive(): alive[u.get_faction()] += 1
			print(race, " CORAL%02d" % mi, " turns ", turns, " alive ", alive)
			s.queue_free(); await process_frame
	print("strikes ", strikes, " hits ", strike_hits, " kills ", kills, " arcs ", arcs)
	ck(strikes > 0, "no strike happened"); ck(arcs > 0, "no arcing shot happened")
	print("FAILS=", fails)
	quit()
