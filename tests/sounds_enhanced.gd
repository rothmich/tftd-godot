extends SceneTree
# The cleaned-up sounds: format, ends, length, and that making them never holds up the game.
# godot --path project --script ../tests/sounds_enhanced.gd

var _fails := 0

func _check(cond: bool, msg: String) -> void:
	if not cond:
		print("FAIL: ", msg)
		_fails += 1

func _raw_body_len(raw: PackedByteArray) -> int:
	if raw.size() >= 12 and raw.slice(0, 4).get_string_from_ascii() == "FORM" \
			and raw.slice(8, 12).get_string_from_ascii() == "8SVX":
		var pos := 12
		while pos + 8 <= raw.size():
			var id := raw.slice(pos, pos + 4).get_string_from_ascii()
			var sz := (raw[pos + 4] << 24) | (raw[pos + 5] << 16) | (raw[pos + 6] << 8) | raw[pos + 7]
			if id == "BODY":
				return min(raw.size() - (pos + 8), sz)
			pos += 8 + sz + (sz & 1)
	return raw.size()

func _initialize() -> void:
	var scene: PackedScene = load("res://scenes/main.tscn")
	var main := scene.instantiate()
	root.add_child(main)

	await process_frame
	await process_frame

	var map := main.get_node("TftdMapNode") as TftdMapNode
	var cnt: int = map.get_sound_count()
	_check(cnt == 123, "get_sound_count() == 123 (got %d)" % cnt)

	var longest := 0
	var t0 := Time.get_ticks_msec()
	for i in range(cnt):
		var raw_wav: AudioStreamWAV = map.get_sound_stream(i, false)
		var t1 := Time.get_ticks_msec()
		var enh_wav: AudioStreamWAV = map.get_sound_stream(i, true)
		longest = maxi(longest, Time.get_ticks_msec() - t1)
		_check(enh_wav != null, "entry %d enhanced not null" % i)
		if enh_wav == null or raw_wav == null:
			continue

		_check(enh_wav.mix_rate == 44100, "entry %d rate == 44100 (got %d)" % [i, enh_wav.mix_rate])
		var data := enh_wav.data
		_check(data.size() > 0, "entry %d data not empty" % i)
		if data.size() < 2:
			continue

		var n_samples := data.size() / 2
		var first_s := data.decode_s16(0)
		var last_s := data.decode_s16((n_samples - 1) * 2)
		_check(abs(first_s) <= 256, "entry %d first sample near 0 (got %d)" % [i, first_s])
		_check(abs(last_s) <= 256, "entry %d last sample near 0 (got %d)" % [i, last_s])

		var clipped := false
		for s in range(n_samples):
			var v := data.decode_s16(s * 2)
			if v >= 32767 or v <= -32767:
				clipped = true
				break
		_check(not clipped, "entry %d has no full-scale sample" % i)

		var orig_ms := float(_raw_body_len(raw_wav.data)) * 1000.0 / 11025.0
		var enh_ms := float(n_samples) * 1000.0 / 44100.0
		_check(abs(enh_ms - orig_ms) <= 5.0, "entry %d length diff <= 5 ms (orig=%.2f, enh=%.2f)" % [i, orig_ms, enh_ms])

	var elapsed_ms := Time.get_ticks_msec() - t0
	print("Enhanced all %d entries in %d ms" % [cnt, elapsed_ms])
	_check(longest < 120, "no sound keeps the game waiting (longest %d ms)" % longest)

	print("FAILS=", _fails)
	quit(_fails)
