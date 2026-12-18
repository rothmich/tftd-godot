extends RefCounted
# The tow-drone's whir, made here, not recorded: a small electric motor's whine with the pulse of its three
# propeller blades, over the churn of the water it pushes, muffled as sound is under water. One second that loops
# without a seam (every frequency a whole number of cycles in it), played faster or slower for the motor's speed.

const RATE := 22050
static var _stream: AudioStreamWAV = null

static func stream() -> AudioStreamWAV:
	if _stream:
		return _stream
	var n := RATE
	var rng := RandomNumberGenerator.new()
	rng.seed = 1999
	# Churn: noise, smoothed twice, made to loop by fading its end into its start.
	var fade := RATE / 20
	var noise := PackedFloat32Array()
	noise.resize(n + fade) # a little past the end, to fade into the start
	var a := 0.0
	var b := 0.0
	for i in n + fade:
		a += (rng.randf_range(-1.0, 1.0) - a) * 0.18
		b += (a - b) * 0.25
		noise[i] = b
	for i in fade: # the start begins where the end leads on
		var t := float(i) / fade
		noise[i] = noise[i] * t + noise[n + i] * (1.0 - t)
	var data := PackedByteArray()
	data.resize(n * 2)
	var low := 0.0
	for pass_ in 2: # the first time round only settles the filter, so the loop's end runs into its start
		for i in n:
			var t := float(i) / RATE
			var whine := sin(TAU * 236.0 * t) * 0.55 + sin(TAU * 472.0 * t) * 0.22 + sin(TAU * 708.0 * t) * 0.10 \
				+ sin(TAU * 1180.0 * t) * 0.05 # the motor and its overtones
			var blades := 0.62 + 0.38 * pow(0.5 + 0.5 * sin(TAU * 54.0 * t), 3.0) # three blades, 18 turns a second
			var wobble := 1.0 + 0.08 * sin(TAU * 3.0 * t)
			var v := (whine * blades * wobble * 0.6 + noise[i] * 1.6 * blades)
			low += (v - low) * 0.32 # under water: the high end is gone
			if pass_ == 1:
				data.encode_s16(i * 2, int(clampf(low * 0.42, -1.0, 1.0) * 32767.0))
	_stream = AudioStreamWAV.new()
	_stream.format = AudioStreamWAV.FORMAT_16_BITS
	_stream.mix_rate = RATE
	_stream.stereo = false
	_stream.data = data
	_stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
	_stream.loop_begin = 0
	_stream.loop_end = n
	return _stream

# A player that rides on the drone.
static func player() -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = stream()
	p.unit_size = 5.0
	p.max_db = -2.0
	p.volume_db = -8.0
	p.attenuation_filter_cutoff_hz = 3000.0
	return p
