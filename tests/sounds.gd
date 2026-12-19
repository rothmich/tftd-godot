extends SceneTree
# The sound archive, sound numbers under water and on land, sounds of every unit, footsteps, the inventory's sounds.
# godot --path project --script ../tests/sounds.gd

var _fails := 0

func _check(cond: bool, msg: String) -> void:
	if not cond:
		print("FAIL: ", msg)
		_fails += 1

func _initialize() -> void:
	var scene: PackedScene = load("res://scenes/main.tscn")
	var main := scene.instantiate()
	root.add_child(main)

	await process_frame
	await process_frame

	var map := main.get_node("TftdMapNode") as TftdMapNode
	_check(map != null, "TftdMapNode found")
	if map == null:
		print("FAILS=", _fails)
		quit(_fails)
		return

	# 1. Sound count
	var cnt: int = map.get_sound_count()
	_check(cnt == 123, "get_sound_count() == 123 (got %d)" % cnt)

	# 2. Underwater vs land mapping
	_check(map.play_sound(34, Vector3.ZERO) == 34, "depth=1: sound 34 -> 34")
	_check(map.play_sound(48, Vector3.ZERO) == 99, "depth=1: sound 48 -> 99")
	_check(map.play_sound(66, Vector3.ZERO) == 117, "depth=1: sound 66 -> 117")
	_check(map.play_sound(67, Vector3.ZERO) == 48, "depth=1: sound 67 -> 48")
	_check(map.play_sound(68, Vector3.ZERO) == -1, "sound 68 -> -1")
	_check(map.play_sound(-1, Vector3.ZERO) == -1, "sound -1 -> -1")
	_check(map.play_sound(999, Vector3.ZERO) == -1, "sound 999 -> -1")

	map.load_map_block(map.tftd_root, map.mcd_names, map.map_name, 0)
	_check(map.play_sound(34, Vector3.ZERO) == 83, "depth=0: sound 34 -> 83")
	_check(map.play_sound(48, Vector3.ZERO) == 99, "depth=0: sound 48 -> 99")
	_check(map.play_sound(66, Vector3.ZERO) == 117, "depth=0: sound 66 -> 117")
	_check(map.play_sound(67, Vector3.ZERO) == 122, "depth=0: sound 67 -> 122")
	map.load_map_block(map.tftd_root, map.mcd_names, map.map_name, 1)
	map.spawn_demo_units(map.map_name)
	await process_frame

	# 3. All unit types: create_unit & verify fire/hit/death sounds are -1 or playable
	var keys := [
		"TDXCOM_0", "TDXCOM_1", "TDXCOM_2", "TDXCOM_0F", "TDXCOM_1F", "TDXCOM_2F",
		"AQUA", "GILLMAN", "LOBSTER", "TASOTHS", "CALCIN", "DEEPONE",
		"TENTAC", "BIODRON", "ZOMBIE", "HALLUCIN", "TRISCEN", "XARQUID",
		"TANK01", "TANK01S", "TANK01P", "CIVIL_1", "CIVIL_2", "CIVIL_2F", "CIVIL_1T"
	]
	for key in keys:
		var u: TftdUnitNode = map.create_unit(key, Vector3i.ZERO, 4)
		_check(u != null, "create_unit(%s) succeeded" % key)
		if u == null:
			continue
		for pair in [
			["fire", u.get_fire_sound()],
			["hit", u.get_hit_sound()],
			["death", u.get_death_sound()]
		]:
			var sfx: int = pair[1]
			if sfx != -1:
				var entry: int = map.play_sound(sfx, Vector3.ZERO)
				_check(entry >= 0, "%s %s sound %d playable (entry=%d)" % [key, pair[0], sfx, entry])
		u.queue_free()

	await process_frame

	# 4. Walking 2 tiles: footfalls with the feet in turn
	var walker: TftdUnitNode = null
	var dest := Vector3i(-1, -1, -1)
	for u in map.get_units():
		if u.get_faction() != 0 or not u.is_alive() or not map.select_unit_at(u.get_grid_pos()): continue
		for t in map.get_reachable_tiles():
			if map.preview_path(t).get("tiles", []).size() == 3: # start and two steps
				walker = u
				dest = t
				break
		if walker: break

	_check(walker != null, "Found a unit with a 2-tile walkable path")
	if walker != null:
		var phases: Array = []
		walker.footfall.connect(func(ph: int) -> void: phases.append(ph))
		var moved: bool = map.unit_move(walker, dest)
		_check(moved, "unit_move started for 2-tile walk")
		var t_wait := 0.0
		while walker.is_moving() and t_wait < 5.0:
			await process_frame
			t_wait += root.get_process_delta_time()
		# The legs keep step with the ground: three or four footfalls in two tiles, left and right in turn.
		var in_turn := phases.size() >= 3 and phases.size() <= 4
		for i in range(1, phases.size()):
			in_turn = in_turn and phases[i] != phases[i - 1]
		_check(in_turn, "2-tile walk: 3 or 4 footfalls, feet in turn (got %s)" % [str(phases)])

	# 5. A shot is really heard right beside the camera, and not distorted
	await create_timer(3.0).timeout
	_check(_playing(map) == 0, "all earlier sounds have ended")
	var shooter: TftdUnitNode = map.get_units()[0]
	main.get_node("Camera3D").global_position = shooter.global_position + Vector3(0.0, 4.0, 4.0)
	map.unit_fire(shooter, shooter.get_grid_pos() + Vector3i(0, 4, 0), false)
	var peak := -200.0
	var most := 0
	var left := 1.0
	while left > 0.0:
		await process_frame
		left -= root.get_process_delta_time()
		peak = maxf(peak, AudioServer.get_bus_peak_volume_left_db(0, 0))
		most = maxi(most, _playing(map))
	print("shot: %d sounds at once, peak %.1f dB" % [most, peak])
	_check(most >= 1, "the shot plays a sound")
	_check(peak > -30.0 and peak < 0.5, "the shot is audible and does not clip")

	# 6. The inventory, as the game's (TACTICAL 00032aa0): unloading is silent, a clip loaded plays 45, an item put down 44
	await create_timer(2.0).timeout
	var types: Array = map.get_item_types()
	var loader: TftdUnitNode = null
	var gun := {}
	for u in map.get_units():
		if u.get_faction() != 0 or not u.is_alive() or u == shooter: continue
		for it in map.get_unit_items(u):
			if (it.container == 2 or it.container == 3) and it.clip_type >= 0:
				loader = u
				gun = it
		if loader: break
	_check(loader != null, "an aquanaut with a loaded weapon in hand")
	if loader != null:
		var other: int = 3 if gun.container == 2 else 2
		for it in map.get_unit_items(loader): # the other hand free, for unloading
			if it.container == other: map.inventory_move(loader, it.id, 8, 0, 0)
		await create_timer(2.0).timeout
		var before := _playing(map)
		var un: Dictionary = map.inventory_unload(loader, gun.id)
		_check(un.ok, "unloaded (%s)" % str(un.message))
		_check(_playing(map) <= before and not un.has("sound"), "unloading is silent")
		var clip := {}
		for it in map.get_unit_items(loader):
			if it.container == 3 and types[it.type].clip: clip = it
		_check(not clip.is_empty(), "the clip is in the left hand")
		if not clip.is_empty():
			var tu := loader.get_tu()
			var ld: Dictionary = map.inventory_move(loader, clip.id, 2, 0, 0)
			_check(ld.ok and ld.tu == 15 and loader.get_tu() == tu - 15, "loading takes 15 TUs (%s)" % str(ld))
			_check(int(ld.get("sound", -1)) == 45, "loading plays sound 45 (entry %s)" % str(ld.get("sound")))
			_check(_playing(map) > before, "the loading sound is playing")
			var mv: Dictionary = map.inventory_move(loader, gun.id, 3, 0, 0)
			_check(mv.ok and int(mv.get("sound", -1)) == 44, "an item put down plays sound 44 (%s)" % str(mv))
		map.load_map_block(map.tftd_root, map.mcd_names, map.map_name, 0)
		_check(map.play_sound(45, Vector3.ZERO) == 94 and map.play_sound(44, Vector3.ZERO) == 93, "on land: 45 -> 94, 44 -> 93")

	print("FAILS=", _fails)
	quit(_fails)

func _playing(map: Node) -> int:
	var n := 0
	for p in map.find_children("*", "AudioStreamPlayer3D", true, false):
		if p.playing: n += 1
	return n
