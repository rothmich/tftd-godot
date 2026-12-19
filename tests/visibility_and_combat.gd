extends SceneTree
var fails := 0
func ck(c: bool, m: String) -> void:
	if not c:
		fails += 1
		if fails < 20: print("FAIL ", m)
func units(map) -> Array:
	var r := []
	for l in map.get_children():
		for u in l.get_children():
			if u is TftdUnitNode: r.append(u)
	return r
func load_map(name: String) -> Node:
	var s: Node = load("res://scenes/main.tscn").instantiate()
	s.get_node("TftdMapNode").set("map_name", name)
	root.add_child(s)
	return s
func shot(p: String) -> void:
	for i in 4: await process_frame
	root.get_texture().get_image().save_png(p)
func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	# 1. visibility on every map
	for mi in 13:
		var name := "CORAL%02d" % mi
		var s := load_map(name); var map = s.get_node("TftdMapNode")
		for i in 3: await process_frame
		var n := {0: 0, 128: 0, 255: 0}
		for z in map.get_level_count():
			for y in map.get_map_rows():
				for x in map.get_map_cols(): n[map.get_tile_fog(Vector3i(x, y, z))] += 1
		var seen := 0; var blind := 0; var asym := 0
		var us := units(map)
		for u in us:
			if u.get_faction() == 1 and u.visible: seen += 1
			if u.get_faction() == 1 and not u.visible:
				var cam0 = s.get_node("Camera3D")
				var w: Vector3 = u.global_position + Vector3(0, 1.2, 0)
				var hit: Vector3i = map.pick_unit(cam0.global_position, (w - cam0.global_position).normalized())
				ck(hit != u.get_grid_pos(), name + " hidden alien pickable")
			# each soldier looks at the tile right ahead of it: must see something besides itself
		for u in us:
			if u.get_faction() != 0: continue
			var any := false
			for f in 8:
				u.set_facing(f); map.update_visibility()
				for y in range(-2, 3):
					for x in range(-2, 3):
						if (x or y) and map.get_tile_fog(u.get_grid_pos() + Vector3i(x, y, 0)) == 255: any = true
			if not any: blind += 1
		var t0 := Time.get_ticks_usec()
		for i in 5: map.update_visibility()
		var vis_ms := (Time.get_ticks_usec() - t0) / 5000.0
		ck(blind == 0, name + " blind soldiers " + str(blind))
		print(name, " tiles unseen/seen=", n[0], "/", n[255], " aliens in view=", seen, " visibility ms=", vis_ms)
		s.queue_free(); await process_frame
	# 2. hit rate by range on flat open ground
	var s := load_map("CORAL09"); var map = s.get_node("TftdMapNode")
	for i in 4: await process_frame
	s.set_process(false)
	map.shot_fired.disconnect(s._on_shot_fired)
	var us := units(map)
	var sh = null; var al = null
	for u in us:
		if u.name == "Aquanaut_0": sh = u
		if u.name == "Aquatoid_0": al = u
	for aimed in [false, true]:
		var line := "aimed" if aimed else "snap"
		var pairs := {}
		for from_y in [19]:
			for d in [2, 5, 9, 14]:
				var hits := 0; var N := 400; var clear := true
				for k in N:
					if not sh or not al: break
					sh.call("reset_for_test") if sh.has_method("reset_for_test") else null
				pairs[d] = hits
		print(line, " displayed ", map.get_hit_chance(sh, aimed), "% tu ", map.get_shot_tu(sh, aimed))
	# 3. destruction
	var m2 := {}
	var before := 0; var changed := 0; var t_ms := 0.0; var cnt := 0
	for y in map.get_map_rows():
		for x in map.get_map_cols():
			var t := Vector3i(x, y, 0)
			var p0: Vector3i = map.get_tile_parts_xyz(t)
			if p0.y != 0 and cnt < 25:
				cnt += 1
				ck(not map.apply_terrain_damage(t, 3, 0), "0 damage destroys")
				var q0 := Time.get_ticks_usec()
				var r: bool = map.apply_terrain_damage(t, 3, 120) # twice the armour breaks it
				t_ms += (Time.get_ticks_usec() - q0) / 1000.0
				var p1: Vector3i = map.get_tile_parts_xyz(t)
				ck(r == (p1.y != p0.y) or p1.y == p0.y, "object state")
				if r: changed += 1
	print("objects shot=", cnt, " destroyed/changed=", changed, " avg ms=", t_ms / maxi(cnt, 1))
	ck(map.apply_terrain_damage(Vector3i(10, 10, 0), 0, 120), "floor destroyed")
	print("floor after 1: ", map.get_tile_parts_xyz(Vector3i(10, 10, 0)))
	for i in 4: map.apply_terrain_damage(Vector3i(10, 10, 0), 0, 120)
	ck(map.get_tile_parts_xyz(Vector3i(10, 10, 0)).x != 0, "ground floor never void")
	await shot(a[0] + "_destroyed.png")
	s.queue_free(); await process_frame
	# 4. real firefight: every soldier shoots any alien it can clearly hit, walking toward them otherwise
	Engine.time_scale = 6.0
	for nm in ["CORAL09", "CORAL04", "CORAL10"]:
		s = load_map(nm); map = s.get_node("TftdMapNode")
		for i in 4: await process_frame
		us = units(map)
		var shots := 0; var hitn := 0; var kills := 0; var spots := [0]; var terr := 0; var ff := 0; var exp := 0.0
		map.enemy_spotted.connect(func(_u, c): spots[0] += c)
		var first := true
		for turn in 25:
			for u in us:
				if u.get_faction() != 0 or not u.is_alive(): continue
				ck(map.select_unit_at(u.get_grid_pos()), "select " + u.name)
				for tries in 12:
					if not u.is_alive(): break
					var tgt = null
					for e in us:
						if e.get_faction() == 1 and e.is_alive() and e.visible and map.has_clear_shot(u, e.get_grid_pos()): tgt = e; break
					if tgt and u.get_tu() >= map.get_shot_tu(u, false):
						var tu0: int = u.get_tu(); var hp0: int = tgt.get_health()
						var r: Dictionary = map.unit_fire(u, tgt.get_grid_pos(), false)
						ck(r.fired and u.get_tu() == tu0 - map.get_shot_tu(u, false), "fire TU")
						shots += 1; exp += map.get_hit_chance(u, false)
						if r.unit == tgt:
							hitn += 1
							if not tgt.is_alive(): kills += 1
						elif r.unit != null: ff += 1
						elif r.get("destroyed", false): terr += 1
						if first:
							first = false
							s.get_node("Camera3D").set("_pivot", u.global_position); s.get_node("Camera3D").call("_update_camera_transform")
							await process_frame
							root.get_texture().get_image().save_png(a[0] + "_" + nm + "_shot.png")
						continue
					var best = null; var bd := 1e9
					for t in map.get_reachable_tiles():
						for e in us:
							if e.get_faction() == 1 and e.is_alive():
								var d := Vector3(t - e.get_grid_pos()).length() + randf()
								if d > 1.5 and d < bd: bd = d; best = t
					if best == null or not map.order_move(best): break
					while map.any_unit_moving(): await process_frame
					if map.get_parent() == null: break
			var alive := 0
			for u in us: if u.get_faction() == 1 and u.is_alive(): alive += 1
			if alive == 0: print(nm, " all aliens dead on turn ", map.get_turn_number()); break
			s._on_end_turn_pressed()
			# A battle lost during the alien turn never hands the turn back.
			while map.get_active_faction() != 0 and not s._battle_over: await process_frame
			if s._battle_over: print(nm, " battle over on turn ", map.get_turn_number()); break
		for i in 80: await process_frame
		for u in us:
			if not u.is_alive():
				var body: Node3D = u.get_child(0); var pose := body.transform
				for k in 5: await process_frame
				for k in 4:
					s.get_node("Camera3D").set("_yaw", k * 1.5); s.get_node("Camera3D").call("_update_camera_transform")
				ck(body.transform == pose, "corpse lies still")
				if body.visible and not u.get_type_key().begins_with("TANK01"):
					var e: Vector2 = u.get_body_extent()
					ck(absf(e.x) < 0.10 and e.y < 1.15, "%s lies on the floor: %.2f to %.2f" % [u.name, e.x, e.y])
		var cam = s.get_node("Camera3D")
		for u in us:
			if not u.is_alive() and u.get_faction() == 1:
				cam.set("_pivot", u.global_position); cam.set("_distance", 12.0); cam.call("_update_camera_transform"); break
		await shot(a[0] + "_" + nm + "_after.png")
		print(nm, " shots=", shots, " hit=", hitn, " (", 100.0 * hitn / maxi(shots, 1), "% vs shown ", exp / maxi(shots, 1), "%) kills=", kills, " spotted=", spots[0], " terrain broken=", terr, " friendly fire=", ff)
		s.queue_free(); await process_frame
	print("FAILS=", fails)
	quit()
