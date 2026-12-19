extends SceneTree
# The battle tunes under water and on land, recorded from the player's GM.CAT in the background; the switch.
# godot --path project --script ../tests/music.gd

var _fails := 0

func _check(cond: bool, msg: String) -> void:
	if not cond:
		print("FAIL: ", msg)
		_fails += 1

func _initialize() -> void:
	var main: Node = (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await process_frame
	await process_frame
	var map := main.get_node("TftdMapNode") as TftdMapNode
	var player: AudioStreamPlayer = main._music if "_music" in main else null
	for n in main.find_children("*", "AudioStreamPlayer", true, false):
		if player == null and n.get_parent().get("_music") == n:
			player = n
	_check(player != null, "the battle has a music player")

	var lengths := {1: 155.0, 0: 192.1}
	for depth in lengths:
		map.load_map_block(map.tftd_root, map.mcd_names, map.map_name, depth)
		var began := Time.get_ticks_msec()
		var longest := 0
		var tune: AudioStreamWAV = map.get_battle_music()
		while tune == null and Time.get_ticks_msec() - began < 60000:
			var t := Time.get_ticks_msec()
			await process_frame
			longest = maxi(longest, Time.get_ticks_msec() - t)
			tune = map.get_battle_music()
		_check(tune != null, "depth %d: the tune is recorded" % depth)
		if tune == null:
			continue
		print("depth %d: %.1f s of music in %.1f s, longest frame %d ms" % [depth, tune.get_length(), (Time.get_ticks_msec() - began) / 1000.0, longest])
		_check(absf(tune.get_length() - lengths[depth]) < 0.2, "depth %d: length %.1f" % [depth, tune.get_length()])
		_check(tune.stereo and tune.loop_mode == AudioStreamWAV.LOOP_FORWARD and tune.loop_end == tune.data.size() / 4, "depth %d: loops as a whole" % depth)
		var data := tune.data
		var peak := 0
		var sum := 0.0
		var count := 0
		for i in range(0, data.size() - 1, 22):
			var v := data.decode_s16(i & ~1)
			peak = maxi(peak, absi(v))
			sum += float(v) * v
			count += 1
		var rms := linear_to_db(sqrt(sum / count) / 32768.0)
		_check(peak < 29300 and peak > 6000, "depth %d: peak %d" % [depth, peak])
		_check(rms > -32.0 and rms < -17.0, "depth %d: level %.1f dB" % [depth, rms])
		_check(absi(data.decode_s16(0) - data.decode_s16(data.size() - 4)) < 1500, "depth %d: no click where it repeats" % depth)
		_check(map.get_battle_music() == tune, "depth %d: recorded once" % depth)

	if player:
		await create_timer(1.2).timeout
		_check(player.playing and player.stream == map.get_battle_music(), "the battle plays it")
		var battle := player.get_parent()
		battle._music_on = false
		battle._keep_music()
		_check(not player.playing, "switched off")
		battle._music_on = true
		battle._keep_music()
		_check(player.playing, "switched on")
	print("FAILS=", _fails)
	quit(_fails)
