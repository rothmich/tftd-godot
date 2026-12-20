extends SceneTree
# Hits on an alien sub in the interception are the battle's own damage (TftdMapNode.build_uso_target): a hit is the
# battle's high-explosive blast (explode_at) at the sub's tile nearest the point, on the sub's own battle map, and the
# model then shows the pieces the battle shows there; the same blasts on the same map in a battle knock out the same
# parts; hits() keeps them, hit_tiles() blows them again alike (also as a saved game keeps them, through JSON); a hit
# takes well under 100 ms. A crash site of that sub (the Geoscape's mission: uso_type, uso_hits) is fought on that sub's
# map with those parts gone. Needs the game's files and cache/terrain/models.
# godot --path project --headless --script ../tests/uso_damage.gd
# Pictures (a window far off screen, never focused): ... --script ../tests/uso_damage.gd -- --pictures=<dir>

const ROOT := "C:/Program Files (x86)/Steam/steamapps/common/X-COM Terror from the Deep/TFD"
const SETS := ["BLANKS", "UEXT2", "UEXT3", "UINT1", "UINT2", "UINT3"] # what every alien sub's map counts
const R := preload("res://interception/rules.gd")
## The fight's own blasts (rules.gd hull_blast_power): the weakest Ajax hit, the strongest, the strongest D.U.P. Head.
var POWERS := [R.hull_blast_power(30), R.hull_blast_power(60), R.hull_blast_power(110)]

var _fails := 0

func _check(cond: bool, msg: String) -> void:
	print(("ok   " if cond else "FAIL ") + msg)
	if not cond:
		_fails += 1

# Every part of every tile of the sub's map, by name.
func _parts(size: Vector3i, names: Callable, offset := Vector3i.ZERO) -> Dictionary:
	var out := {}
	for z in size.z: for y in size.y: for x in size.x:
		var t := Vector3i(x, y, z)
		out[t] = names.call(t + offset)
	return out

# The hull's points the three hits land at: the port side, the starboard side, the roof (the node's own space, bow to -Z).
func _points(t: Node3D) -> Array:
	var s: Vector3 = t.get_meta("size")
	return [Vector3(-s.x * 0.5 - 0.5, 1.2, -s.z * 0.15), Vector3(s.x * 0.5 + 0.5, 1.2, s.z * 0.1), Vector3(-s.x * 0.15, s.y + 0.5, s.z * 0.2)]

func _verts(t: Node3D) -> int:
	var n := 0
	for c in t.get_node("Hull").get_children():
		var mi := c as MeshInstance3D
		if mi and mi.mesh:
			for s in mi.mesh.get_surface_count():
				n += (mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	return n

func _mission(hits: Array, type := "Survey Ship") -> Dictionary:
	return {"terrain": "CORAL", "ship": "TRITON", "seed": 7, "hour": 12, "depth": 1, "squad": 4,
		"uso_type": type, "uso_hits": hits}

func _battle(mission: Dictionary) -> Node:
	if mission.is_empty():
		Engine.remove_meta("tftd_mission")
	else:
		Engine.set_meta("tftd_mission", mission)
	var main: Node = (load("res://scenes/battle.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await process_frame
	Engine.remove_meta("tftd_mission")
	return main

func _initialize() -> void:
	await process_frame
	var pictures := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--pictures="):
			pictures = arg.trim_prefix("--pictures=")
	if not pictures.is_empty():
		await _pictures(pictures)
		quit(_fails)
		return
	_check(TftdMapNode.build_uso_target(ROOT, "Triton") == null, "no target for what is no alien sub")
	var t0 := Time.get_ticks_msec()
	var target: Node3D = TftdMapNode.build_uso_target(ROOT, "Survey Ship")
	_check(target != null and target is TftdUsoTarget, "the Survey Ship as a target (%d ms)" % (Time.get_ticks_msec() - t0))
	if target == null:
		quit(1)
		return
	root.add_child(target)
	var model: Node3D = TftdMapNode.build_uso_model(ROOT, "Survey Ship")
	_check((target.get_meta("size") as Vector3).is_equal_approx(model.get_meta("size")) and target.get_meta("bow_turn") == model.get_meta("bow_turn")
		and target.get_meta("parts") == model.get_meta("parts") and is_equal_approx((target.get_node("Hull") as Node3D).rotation_degrees.y, model.get_meta("bow_turn")),
		"the same size, pieces and bow turn as its model (%s, %d pieces)" % [target.get_meta("size"), target.get_meta("parts")])
	var model_verts := 0
	var mm: ArrayMesh = (model.get_node("Hull") as MeshInstance3D).mesh
	for s in mm.get_surface_count():
		model_verts += (mm.surface_get_arrays(s)[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var verts := _verts(target)
	_check(verts == model_verts, "the same pieces as the model, chunk by chunk (%d vertices, the model %d)" % [verts, model_verts])
	var surf_mats := {}
	for c in target.get_node("Hull").get_children():
		var mi := c as MeshInstance3D
		if mi and mi.mesh:
			for s in mi.mesh.get_surface_count():
				var m := mi.mesh.surface_get_material(s)
				surf_mats[m] = true
				if m is ShaderMaterial and (m as ShaderMaterial).shader.resource_path.ends_with("terrain_worn.gdshader"):
					_check(m.get_shader_parameter("own_checks") == true, "worn paint on the model's own coordinates")
	_check(surf_mats.size() <= mm.get_surface_count() + 1, "the chunks share the paints (%d, the model %d)" % [surf_mats.size(), mm.get_surface_count()])
	model.free()

	var size: Vector3i = target.get_map_size()
	_check(size == Vector3i(10, 10, 2), "on its own map, UFO01 (%s)" % size)
	var fresh := _parts(size, target.tile_part_names)
	# The same map in a battle: the sub's map block on its own, with the sets its battle counts.
	var block := TftdMapNode.new()
	root.add_child(block)
	block.load_map_block(ROOT, PackedStringArray(SETS), "UFO01", 1)
	_check(_parts(size, block.get_tile_part_names) == fresh, "the battle's map of it holds the same parts")
	var results := []
	for i in 3:
		var p: Vector3 = _points(target)[i]
		var tile: Vector3i = target.tile_at(p)
		var names: PackedStringArray = target.tile_part_names(tile)
		_check(names.size() == 4 and Array(names).any(func(n): return n.begins_with("U")), "hit %d lands on the sub's tile %s nearest %s (%s)" % [i + 1, tile, p, ",".join(names)])
		var ms := Time.get_ticks_usec()
		var r: Dictionary = target.hit(p, POWERS[i])
		ms = (Time.get_ticks_usec() - ms) / 1000.0
		_check(r.get("tile") == tile and r.get("power") == POWERS[i] and int(r.get("destroyed", 0)) > 0, "hit %d of power %d at %s knocks out %d parts" % [i + 1, POWERS[i], tile, int(r.get("destroyed", 0))])
		_check(ms < 100.0, "hit %d takes %.1f ms" % [i + 1, ms])
		var bt := Time.get_ticks_usec()
		block.explode_at(tile, POWERS[i], 2)
		print("     (the battle's own blast alone: %.1f ms)" % ((Time.get_ticks_usec() - bt) / 1000.0))
		results.append(r)
	var after := _parts(size, target.tile_part_names)
	var gone := 0
	for t in fresh:
		for k in 4:
			gone += int(fresh[t][k] != after[t][k])
	_check(gone == results.reduce(func(a, r): return a + int(r.destroyed), 0), "the parts changed are those the hits counted (%d)" % gone)
	_check(_parts(size, block.get_tile_part_names) == after, "the battle's blasts on the same map knock out the same parts")
	_check(_verts(target) != verts, "the model shows the battle's wrecked pieces (%d vertices, %d before)" % [_verts(target), verts])
	var hits: Array = target.hits()
	_check(hits.size() == 3 and hits.all(func(h): return h.tile is Vector3i and h.power in POWERS)
		and hits.map(func(h): return h.tile) == results.map(func(r): return r.tile), "hits() keeps the three, {tile, power}")

	var again: Node3D = TftdMapNode.build_uso_target(ROOT, "Survey Ship")
	root.add_child(again)
	again.hit_tiles(hits)
	_check(_parts(size, again.tile_part_names) == after and _verts(again) == _verts(target) and again.hits() == hits, "hit_tiles() blows them again alike")
	var saved: Array = JSON.parse_string(JSON.stringify(hits))
	var loaded: Node3D = TftdMapNode.build_uso_target(ROOT, "Survey Ship")
	root.add_child(loaded)
	loaded.hit_tiles(saved)
	_check(_parts(size, loaded.tile_part_names) == after and loaded.hits() == hits, "and from a saved game (JSON: %s)" % JSON.stringify(saved[0]))
	loaded.free()
	again.free()
	block.free()
	# A larger sub, of many chunks: a hit still quick.
	for type in ["Cruiser"]:
		var big: Node3D = TftdMapNode.build_uso_target(ROOT, type)
		root.add_child(big)
		var bs: Vector3 = big.get_meta("size")
		var bt := Time.get_ticks_usec()
		var br: Dictionary = big.hit(Vector3(bs.x * 0.5 + 0.5, 1.2, 0.0), 220)
		var bms := (Time.get_ticks_usec() - bt) / 1000.0
		_check(int(br.destroyed) > 0 and bms < 100.0, "%s (%s cells of %d pieces): a hit at %s knocks out %d parts in %.1f ms" % [type,
			big.get_node("Hull").get_child_count(), int(big.get_meta("parts")), br.tile, int(br.destroyed), bms])
		big.free()

	# The crash site: the Geoscape's mission with the sub and its hits, for each of the slice's subs, hit where the
	# fight's torpedoes strike (its sides and its roof) with the fight's own powers.
	await _crash_site("Survey Ship", "UFO01", hits, fresh, after)
	var esc: Node3D = TftdMapNode.build_uso_target(ROOT, "Escort")
	root.add_child(esc)
	var esc_fresh := _parts(esc.get_map_size(), esc.tile_part_names)
	var esc_broke := 0
	for i in 3:
		esc_broke += int(esc.hit(_points(esc)[i], POWERS[i]).destroyed)
	_check(esc_broke > 0, "the Escort's hull breached by the fight's blasts (%d parts)" % esc_broke)
	var esc_after := _parts(esc.get_map_size(), esc.tile_part_names)
	var esc_gone := 0
	for t in esc_fresh:
		for k in 4:
			esc_gone += int(esc_fresh[t][k] != esc_after[t][k])
	_check(esc_gone == esc_broke, "the parts changed are those the hits counted (%d)" % esc_gone)
	await _crash_site("Escort", "UFO02", esc.hits(), esc_fresh, esc_after)
	esc.free()
	var plain: Node = await _battle(_mission([]))
	var map := plain.get_node("TftdMapNode") as TftdMapNode
	var battle := _parts(size, map.get_tile_part_names, map.get_uso_origin())
	var whole := 0
	var broken := 0
	for t in fresh:
		for k in 4:
			if fresh[t][k].begins_with("U"):
				whole += 1
				broken += int(battle[t][k] != fresh[t][k])
	_check(map.get_uso_map_name() == "UFO01" and whole > 100 and broken == 0, "with no hits, the sub whole (%d parts, %d differ)" % [whole, broken])
	plain.free()
	var other: Node = await _battle({})
	map = other.get_node("TftdMapNode") as TftdMapNode
	_check(map.alien_sub == "" and map.get_uso_map_name() in ["UFO01", "UFO02", "UFO03", "UFO04"], "a battle with no crash site: a sub as the game picks (%s)" % map.get_uso_map_name())
	other.free()
	target.free()
	for i in 3:
		await process_frame
	print("FAILS=", _fails)
	quit(_fails)

## A crash site of `type` with `hits`: fought on its own map, every part of the sub as `after` (the fight's map after
## the hits) has it - every part its map holds before or after the hits, whatever set it is from, but the BLANKS its
## map counts first (there the battle lays its sea bed).
func _crash_site(type: String, map_name: String, hits: Array, fresh: Dictionary, after: Dictionary) -> void:
	var main: Node = await _battle(_mission(hits, type))
	var map := main.get_node("TftdMapNode") as TftdMapNode
	var origin: Vector3i = map.get_uso_origin()
	_check(map.get_uso_map_name() == map_name and origin.x >= 0 and map.alien_sub == type, "the crash site is fought on the %s's own map, at %s" % [type, origin])
	var size := Vector3i.ZERO
	for t in after:
		size = Vector3i(maxi(size.x, t.x + 1), maxi(size.y, t.y + 1), maxi(size.z, t.z + 1))
	var battle := _parts(size, map.get_tile_part_names, origin)
	var mismatch := 0
	var sub_parts := 0
	for t in after:
		for k in 4:
			var was: String = fresh[t][k]
			var now: String = after[t][k]
			if (was == "" or was.begins_with("BLANKS")) and (now == "" or now.begins_with("BLANKS")):
				continue # nothing of the sub there: the battle's sea bed
			sub_parts += 1
			mismatch += int(battle[t][k] != now)
	_check(sub_parts > 100 and mismatch == 0, "its parts as the hits left them: every part of its tiles (%d parts, %d differ)" % [sub_parts, mismatch])
	_check(map.get_unit_count() > 0, "the battle goes on (%d units)" % map.get_unit_count())
	main.free()

# The Survey Ship after the three hits: as the interception shows it, and in its crash-site battle, from the same side.
func _pictures(dir: String) -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	AudioServer.set_bus_mute(0, true)
	DirAccess.make_dir_recursive_absolute(dir)
	root.size = Vector2i(800, 600)
	var anchor := Vector3i(5, 5, 0)
	var view := Vector3(5.0, 13.0, 12.0) # from the anchor tile, on the map's axes (south, above)
	# The fight's model, turned back onto the map's axes so the view matches the battle's.
	var world := Node3D.new()
	root.add_child(world)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.02, 0.12, 0.2)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.5, 0.55, 0.6)
	world.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-55, 35, 0)
	world.add_child(sun)
	var target: Node3D = TftdMapNode.build_uso_target(ROOT, "Survey Ship")
	world.add_child(target)
	target.rotation_degrees.y = -float(target.get_meta("bow_turn"))
	for i in 3:
		target.hit(_points(target)[i], POWERS[i])
	var hits: Array = target.hits()
	var a: Vector3 = target.to_global(target.tile_point(anchor))
	var cam := Camera3D.new()
	world.add_child(cam)
	cam.position = a + view
	cam.look_at(a)
	cam.current = true
	for i in 8:
		await process_frame
	await RenderingServer.frame_post_draw
	var fight := root.get_texture().get_image()
	fight.save_png(dir + "/fight_model.png")
	world.free()
	var main: Node = await _battle(_mission(hits))
	var map := main.get_node("TftdMapNode") as TftdMapNode
	map.reveal_map()
	map.set_visible_level(map.get_level_count() - 1)
	for c in main.find_children("*", "CanvasLayer", true, false):
		(c as CanvasLayer).visible = false
	var o: Vector3i = map.get_uso_origin() + anchor
	var b := Vector3((o.x + 0.5) * 2.0, (o.z + 0.5) * 2.4, (o.y + 0.5) * 2.0)
	var bcam := Camera3D.new()
	main.add_child(bcam)
	bcam.position = b + view
	bcam.look_at(b)
	main.process_mode = Node.PROCESS_MODE_DISABLED # the battle's own camera stays where it is
	for c in main.find_children("*", "Camera3D", true, false):
		(c as Camera3D).current = false
	bcam.current = true
	for i in 12:
		await process_frame
	await RenderingServer.frame_post_draw
	var site := root.get_texture().get_image()
	site.save_png(dir + "/crash_site.png")
	main.free()
	var both := Image.create(fight.get_width() + site.get_width(), maxi(fight.get_height(), site.get_height()), false, fight.get_format())
	site.convert(fight.get_format())
	both.blit_rect(fight, Rect2i(Vector2i.ZERO, fight.get_size()), Vector2i.ZERO)
	both.blit_rect(site, Rect2i(Vector2i.ZERO, site.get_size()), Vector2i(fight.get_width(), 0))
	both.save_png(dir + "/survey_ship_3_hits_side_by_side.png")
	print("pictures in ", dir, "; hits ", hits)
	print("FAILS=", _fails)
