extends SceneTree
# The USO interception's scene (project/interception/interception.tscn) run headless: from the Geoscape's setting (the
# Engine meta "tftd_interception") it builds the arena, the USO from its battle map, the Barracudas with their
# launchers, the camera and the HUD; plays simulated time (the fight's own steps, effects and all) until the fight
# ends; and hands back the result dictionary the Geoscape reads, with the USO's hits as tiles of its map. Then the
# demo (no setting), the HUD's buttons and the keys, and the live orders through them; nothing left over.
# godot --path project --headless --script ../tests/interception_scene.gd

const R := preload("res://interception/rules.gd")
const SCENE := "res://interception/interception.tscn"

var _fails := 0

func _check(cond: bool, msg: String) -> void:
	print(("ok   " if cond else "FAIL ") + msg)
	if not cond:
		_fails += 1

func _initialize() -> void:
	AudioServer.set_bus_mute(0, true)
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	await process_frame
	await _geoscape_fight()
	await _escort_fight()
	await _demo_and_controls()
	print("FAILS=", _fails)
	quit(_fails)

func _make(setup = null) -> Node:
	if setup != null:
		Engine.set_meta("tftd_interception", setup)
	elif Engine.has_meta("tftd_interception"):
		Engine.remove_meta("tftd_interception")
	if Engine.has_meta("tftd_interception_result"):
		Engine.remove_meta("tftd_interception_result")
	var s: Node = load(SCENE).instantiate()
	s.stay_on_end = true
	root.add_child(s)
	return s

func _barracuda(id: int, stance := "standard") -> Dictionary:
	return {"id": id, "type": "BARRACUDA", "name": "Barracuda-%d" % id, "damage": 0, "stance": stance,
		"weapons": [{"type": "Ajax Launcher", "ammo": 6}, {"type": "Ajax Launcher", "ammo": 6}]}

## Plays up to `seconds` of fight time in steps, a frame between every few, until the fight closes.
func _play(s: Node, seconds: float) -> void:
	var steps := int(seconds / R.STEP_SECONDS)
	var n := 0
	while n < steps and not s.finished:
		s.run_steps(5)
		n += 5
		await process_frame
	s.time_speed = 4
	var t := 0
	while s.is_processing() and t < 600:
		await process_frame
		t += 1

func _geoscape_fight() -> void:
	var setup := {"uso": {"id": 17, "type": "Survey Ship"}, "crafts": [_barracuda(4)], "depth": 2, "seed": 31}
	var s := _make(setup)
	await process_frame
	_check(not Engine.has_meta("tftd_interception"), "the setting read once and taken away")
	_check(s.fight != null and s.fight.crafts.size() == 1 and s.fight.uso.type == "Survey Ship", "a Barracuda against a Survey Ship")
	_check(s.uso_node != null and s.uso_node.find_children("*", "MeshInstance3D", true, false).size() > 0, "the USO drawn from its battle map")
	_check(s.uso_t.footprint.x > 0.0 and s._uso_scale > 0.9 and s._uso_scale < 1.5, "at its honest scale (%.2f: its map's %s m)" % [s._uso_scale, s.uso_t.footprint])
	var rig: Node3D = s._crafts_v[0].rig
	var box: AABB = rig.get_meta("box")
	_check(box.size.z > 13.0 and box.size.z < 15.0, "the Barracuda 14 m long (%.1f)" % box.size.z)
	_check((rig.get_meta("pods") as Array).size() == 2 and (rig.get_meta("pods")[0] as Node3D).get_parent().name == "Hardpoint_1", "its launchers on its hardpoints")
	_check(s.cam != null and s.cam.current and s.hud != null, "a camera and the HUD")
	var music = root.get_node_or_null("GeoMusic")
	_check(music != null and music._set == [9, 10, 11], "the interception's music")
	var saw_torpedo := false
	var steps := 0
	while not s.finished and steps < 1500:
		s.run_steps(1)
		steps += 1
		if not s._torps.is_empty():
			saw_torpedo = true
		if steps % 10 == 0:
			await process_frame
	_check(saw_torpedo, "torpedoes on their runs")
	_check(s.finished, "the fight ends (%d steps, %s)" % [steps, s.fight.end_result])
	await _play(s, 0)
	_check(not s.is_processing() and Engine.has_meta("tftd_interception_result"), "after its epilogue the result is handed back")
	var r: Dictionary = Engine.get_meta("tftd_interception_result", {})
	_check(r.get("uso_id") == 17 and r.get("result") in ["crashed", "destroyed"], "the Survey Ship goes down (%s)" % r.get("result"))
	_check(r.get("uso_damage", 0) > 30 and r.get("score", 0) in [50, 100] and r.get("shot_down_by") == 4, "damage %d, score %d, shot down by craft 4" % [r.get("uso_damage", 0), r.get("score", 0)])
	var hits: Array = r.get("hits", [])
	_check(hits.size() == s.fight.uso.hits and hits.size() >= 1, "each hit recorded on the sub's map (%d)" % hits.size())
	var foot: Vector2 = s.uso_t.footprint
	var ok_tiles := true
	for h in hits:
		var tile: Vector3i = h.tile
		ok_tiles = ok_tiles and h.power > 0 and tile.x >= 0 and tile.y >= 0 and tile.x <= 12 and tile.y <= 12 and tile.z >= 0 and tile.z <= 1
	_check(ok_tiles, "as tiles of its map with their power (%s)" % [hits])
	# the same damage on the model as on the map: every hit a breach of the hull (power 200 or more, rules.gd
	# hull_blast_power), and the breach's marks only where the battle's blast broke parts
	var log_: Array = s.hit_log
	var broke: Array = log_.filter(func(h): return h.destroyed > 0)
	var decals: int = s.uso_node.find_children("*", "Decal", true, false).size()
	_check(log_.size() == hits.size() and log_.all(func(h): return h.power >= 200 and h.power <= 255),
		"each hit a breaching blast (%s)" % [log_.map(func(h): return h.power)])
	_check(broke.size() >= 1 and decals == broke.size(), "a breach's marks for each hit that broke the map (%d of %d hits, %d marks)" % [broke.size(), log_.size(), decals])
	_check(s.sfx.played.has("launch") and s.sfx.played.has("blast"), "the launches and the blasts heard (%s)" % [s.sfx.played.slice(0, 8)])
	var c: Array = r.get("crafts", [])
	_check(c.size() == 1 and c[0].id == 4 and c[0].ammo.size() == 2 and not c[0].lost, "the craft's damage, ammo and fate")
	print("frames: ", s.frame_stats())
	s.queue_free()
	await process_frame

func _escort_fight() -> void:
	# Two Barracudas in Aggressive with no launchers (empty ones would send them home), against an Escort: its charged
	# shots, damage on the hulls, until it breaks off and outruns them.
	var a := _barracuda(1, "aggressive")
	var b := _barracuda(2, "aggressive")
	for c in [a, b]:
		c.weapons = []
	var setup := {"uso": {"id": 5, "type": "Escort"}, "crafts": [a, b], "depth": 2, "seed": 12}
	var s := _make(setup)
	await process_frame
	_check(s.fight.crafts.size() == 2 and s._crafts_v.size() == 2, "two craft")
	s.fight.uso.break_off = 700 # time to close to its gun's reach before it breaks off
	var shots := 0
	var steps := 0
	while not s.finished and steps < 3000:
		var before: int = s.fight.uso.shots
		s.run_steps(1)
		shots += s.fight.uso.shots - before
		steps += 1
		if steps % 10 == 0:
			await process_frame
	_check(shots > 0, "the Escort fired %d times" % shots)
	var marked := 0
	for v in s._crafts_v:
		marked += (v.marks as Array).size()
	var damaged: bool = s.fight.crafts.any(func(c): return c.damage > 0)
	_check(damaged and marked > 0, "its hits show on the hulls (%d marks)" % marked)
	_check(s.sfx.played.has("hum") and s.sfx.played.has("pulse"), "its charges hum and its pulses are heard")
	_check(s.finished, "ended: %s" % s.fight.end_result)
	await _play(s, 0)
	var r: Dictionary = Engine.get_meta("tftd_interception_result", {})
	_check(r.get("result") in ["escaped", "broke_off"] and r.get("score", -1) == 0 and r.get("crafts", []).size() == 2, "a result for both craft (%s)" % r.get("result"))
	_check(r.get("uso_damage", -1) == 0 and r.get("hits", [1]).is_empty(), "no hits on the USO")
	print("frames: ", s.frame_stats())
	s.queue_free()
	await process_frame

func _demo_and_controls() -> void:
	var s := _make()
	await process_frame
	_check(s.fight.crafts.size() == 1 and s.fight.uso.type == "Survey Ship" and s.setup.get("demo", false), "standalone: the demo, a Barracuda against a Survey Ship")
	var w: Array = s.fight.crafts[0].weapons
	_check(w.size() == 2 and w[0].type == "Ajax Launcher" and w[1].type == "D.U.P. Head Launcher", "with an Ajax and a D.U.P. Head")
	# the HUD's buttons
	s.order("stance_aggressive")
	_check(s.fight.crafts[0].stance == "aggressive", "a stance button")
	s.order("pause")
	_check(s.paused, "pause")
	s.order("speed4")
	_check(not s.paused and s.time_speed == 4, "4x")
	s.order("slower")
	_check(s.time_speed == 2, "slower: 2x")
	# the keys
	var key := InputEventKey.new()
	key.pressed = true
	key.keycode = KEY_3
	s._unhandled_input(key)
	_check(s.fight.crafts[0].stance == "standoff", "key 3: Standoff")
	key.keycode = KEY_E
	s._unhandled_input(key)
	_check(s.fight.crafts[0].evade == R.ORDERS.evade.steps, "key E: evade")
	key.keycode = KEY_E
	s._unhandled_input(key)
	_check(s.status == "COOLDOWN", "evade again: refused, on its cooldown")
	key.keycode = KEY_1
	s._unhandled_input(key)
	_check(s.status == "OUT OF REACH", "key 1 at 640 units: out of reach")
	s.fight.crafts[0].r = 200.0
	s.fight.crafts[0].evade = 0
	s.order("fire1")
	_check(s.fight.crafts[0].weapons[1].ammo == 2 and s._torps.size() == 1, "fire now: a D.U.P. on its way")
	key.keycode = KEY_D
	s.fight.crafts[0].dive_cd = 0
	s._unhandled_input(key)
	_check(s.fight.crafts[0].dive > 0, "key D: dive")
	for t in s.fight.torpedoes: # the D.U.P. runs wide: the Survey Ship stays to be fought
		t.fate = false
	s.run_steps(R.ORDERS.dive_climb.steps)
	s.hud.refresh()
	var cross: Dictionary = s.hud.bottom._buttons.filter(func(b): return b.id == "cross")[0]
	_check(s.fight.crafts[0].layer == 1 and cross.label.begins_with("CLIMB"), "below the thermocline the HUD's button climbs (%s)" % cross.label)
	s.fight.crafts[0].dive_cd = 0
	s.hud.bottom.pressed.emit("cross")
	_check(s.fight.crafts[0].dive > 0 and s.fight.crafts[0].dive_to == 0, "and pressed, it climbs")
	key.keycode = KEY_2
	key.shift_pressed = true
	s._unhandled_input(key)
	key.shift_pressed = false
	s.hud.refresh()
	var hold: Dictionary = s.hud.bottom._buttons.filter(func(b): return b.id == "hold1")[0]
	_check(s.fight.crafts[0].weapons[1].hold and hold.label == "2 HOLD" and hold.lit, "Shift+2: the D.U.P. Head holds its fire (%s)" % hold.label)
	s.hud.bottom.pressed.emit("hold1")
	_check(not s.fight.crafts[0].weapons[1].hold, "its button frees it")
	s.order("fire0")
	_check(s.sfx.played.has("buzz"), "a refused order buzzes")
	key.keycode = KEY_V
	s._unhandled_input(key)
	_check(s.cam.mode == "chase", "key V: the camera's next mode")
	s.cam.mode = "tactical"
	await process_frame
	_check(s.arena.tactical and not s.arena._surface.visible, "the tactical view: the murk thinned, the surface hidden")
	s.cam.mode = "chase"
	await process_frame
	_check(not s.arena.tactical, "and back")
	# the HUD's own click on a button
	var bottom: Control = s.hud.bottom
	_check(bottom.button_ids().has("stance_cautious") and bottom.button_ids().has("evade") and bottom.button_ids().has("fire0"), "the panel's buttons")
	s.hud.top.pressed.emit("speed1")
	_check(s.time_speed == 1, "the speed buttons")
	for i in 30:
		await process_frame
	var stats: Dictionary = s.frame_stats()
	print("frames: ", stats)
	var orphans_before := int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT))
	s.queue_free()
	await process_frame
	await process_frame
	var left := int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT))
	_check(left <= orphans_before, "nothing left over (%d orphans)" % left)
