extends SceneTree
var fails := 0
var full_walks := 0
func ck(c: bool, m: String) -> void:
	if not c:
		fails += 1
		if fails < 15: print("FAIL ", m)
func click(p: Vector2, b := MOUSE_BUTTON_LEFT) -> void:
	for d in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = b; e.pressed = d; e.position = p; e.global_position = p
		root.push_input(e)
func hover(p: Vector2) -> void:
	var e := InputEventMouseMotion.new(); e.position = p; e.global_position = p
	root.push_input(e)
func units(map) -> Array:
	var r := []
	for l in map.get_children():
		for u in l.get_children():
			if u is TftdUnitNode: r.append(u)
	return r
func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	Engine.time_scale = 4.0
	for mi in 13:
		var name := "CORAL%02d" % mi
		var s: Node = load("res://scenes/main.tscn").instantiate()
		var map = s.get_node("TftdMapNode"); map.set("map_name", name)
		root.add_child(s)
		for i in 4: await process_frame
		var us := units(map)
		var tot := 0; var multi := 0
		for u in us:
			if u.get_faction() != 0: continue
			ck(map.select_unit_at(u.get_grid_pos()), name + " select")
			var rt: Array = map.get_reachable_tiles()
			tot += rt.size()
			for t in rt:
				var p: Dictionary = map.preview_path(t)
				ck(p.valid and p.cost <= u.get_tu(), name + " reach/path mismatch " + str(t))
				ck(p.tiles[0] == u.get_grid_pos() and p.tiles[-1] == t, name + " endpoints")
				if t.z != u.get_grid_pos().z: multi += 1
				for i in range(1, p.tiles.size()):
					var q: Vector3i = p.tiles[i] - p.tiles[i-1]
					ck(absi(q.x) <= 1 and absi(q.y) <= 1 and q.z <= 1, name + " step") # one level up at most; a fall goes down any way
					ck(map.is_standable(p.tiles[i]), name + " standable")
					for o in us: ck(o == u or not o.visible or o.get_grid_pos() != p.tiles[i], name + " through visible unit")
		print(name, " units=", us.size(), " reachable(total)=", tot, " other-level=", multi)
		if a.size() > 1 and name == a[0]:
			var cam = s.get_node("Camera3D")
			for turn in 3:
				for u in us:
					if u.get_faction() != 0 or not u.is_alive(): continue
					cam.set("_pivot", u.global_position); cam.call("_update_camera_transform")
					await process_frame
					var sp: Vector2 = cam.unproject_position(u.global_position + Vector3(0, 1.6, 0))
					click(sp); await process_frame
					ck(map.get_selected_unit() == u, "click body selects " + u.name)
					if map.get_selected_unit() != u: continue
					var best = null; var bc := -1
					for t in map.get_reachable_tiles():
						var w: Vector2 = cam.unproject_position(map.unit_world_pos(t))
						if not Rect2(300, 20, 900, 680).has_point(w): continue
						var o: Vector3 = cam.project_ray_origin(w); var d: Vector3 = cam.project_ray_normal(w)
						if map.pick_unit(o, d).x >= 0 or map.pick_tile(o, d) != t: continue
						var c: int = map.preview_path(t).cost
						if c > bc: bc = c; best = t
					if best == null: print(u.name, " no clickable tile"); continue
					var w2: Vector2 = cam.unproject_position(map.unit_world_pos(best))
					hover(w2)
					for i in 3: await process_frame
					if turn == 0: root.get_texture().get_image().save_png(a[1] + "_" + u.name + "_path.png")
					var tu0: int = u.get_tu()
					var stopped := [false] # reaction fire or a newly spotted alien ends a walk early
					var on_shot := func(_a, _b): stopped[0] = true
					map.shot_fired.connect(on_shot); map.enemy_spotted.connect(on_shot)
					click(w2); await process_frame
					ck(u.is_moving(), u.name + " started moving")
					var n := 0
					while u.is_moving() and n < 2000:
						n += 1
						if n == 12 and turn == 0: root.get_texture().get_image().save_png(a[1] + "_" + u.name + "_walk.png")
						await process_frame
					map.shot_fired.disconnect(on_shot); map.enemy_spotted.disconnect(on_shot)
					ck(not u.is_moving(), u.name + " walk never ended")
					ck(u.get_tu() >= tu0 - bc, u.name + " overspent TU")
					if u.is_alive(): ck(u.global_position.distance_to(map.unit_world_pos(u.get_grid_pos())) < 0.01, u.name + " position")
					if not stopped[0]:
						full_walks += 1
						ck(u.get_grid_pos() == best, u.name + " arrived")
						ck(u.get_tu() == tu0 - bc, u.name + " TU spent")
					print("turn ", map.get_turn_number(), " ", u.name, " -> ", best, " cost ", bc, " TU left ", u.get_tu())
				if s._battle_over: print("battle over in turn ", turn + 1); break
				s.get("_end_turn_btn").pressed.emit()
				ck(map.get_active_faction() == 1, "alien turn")
				var wait0 := Time.get_ticks_msec()
				while map.get_active_faction() != 0 and not s._battle_over and Time.get_ticks_msec() - wait0 < 60000: await process_frame
				if s._battle_over: print("battle over in turn ", turn + 1); break
				ck(map.get_active_faction() == 0 and map.get_turn_number() == turn + 2, "back to player")
				for u in us: ck(u.get_faction() != 0 or not u.is_alive() or u.get_tu() == u.get_max_tu(), "TU reset")
		s.queue_free(); await process_frame
	print("uninterrupted walks checked: ", full_walks)
	print("FAILS=", fails)
	quit()
