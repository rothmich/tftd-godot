extends RefCounted
# The melee weapons' own noises, made here, not recorded. The vibro blade is a drill: its motor whines up as he aims,
# drops and grinds under the load while the point is in (the pitch wobbling, a rough rasp on it), and whines back up
# as it comes out. The thermal tazer: a crackling buzz with sharp snaps while it is pressed on. The thermic lances:
# the hiss and crackle of a point burning, and under water the low rumble of boiling. Muffled as sound is under water.

const RATE := 22050
static var _streams := {}

static func stream(kind: String, seconds := 0.5) -> AudioStreamWAV:
	var key := "%s%.2f" % [kind, seconds]
	if _streams.has(key):
		return _streams[key]
	var n := int(RATE * seconds)
	var rng := RandomNumberGenerator.new()
	rng.seed = 911
	var data := PackedByteArray()
	data.resize(n * 2)
	var phase := 0.0
	var a := 0.0
	var b := 0.0
	var low := 0.0
	var crackle := 0.0
	for i in n:
		var t := float(i) / RATE
		var u := t / seconds
		var s := 0.0
		if kind == "buzz":
			# A rasp at 150 Hz climbing to 230 as the blade swings, with its own flutter; soft in, cut off.
			var f := lerpf(150.0, 230.0, u) * (1.0 + 0.03 * sin(t * TAU * 31.0))
			phase += f / RATE
			var saw := fposmod(phase, 1.0) * 2.0 - 1.0
			a += (rng.randf_range(-1.0, 1.0) - a) * 0.5
			s = (saw * 0.7 + a * 0.25) * minf(t * 60.0, 1.0) * minf((seconds - t) * 25.0, 1.0)
		else:
			# Hiss (noise, high), crackle (sparse clicks), and a low boil; strongest at the start, dying away.
			a += (rng.randf_range(-1.0, 1.0) - a) * 0.8
			b += (rng.randf_range(-1.0, 1.0) - b) * 0.02
			if rng.randf() < 0.004:
				crackle = rng.randf_range(0.5, 1.0) * (1.0 if rng.randf() < 0.5 else -1.0)
			crackle *= 0.93
			phase += (55.0 + b * 30.0) / RATE
			var boil := sin(phase * TAU) * (0.5 + 0.5 * absf(b) * 8.0)
			s = (a * 0.45 + crackle * 0.8 + boil * 0.35) * minf(t * 80.0, 1.0) * (1.0 - u * 0.7) * minf((seconds - t) * 12.0, 1.0)
		low += (s - low) * 0.38
		data.encode_s16(i * 2, clampi(int(low * 22000.0), -32768, 32767))
	var st := AudioStreamWAV.new()
	st.format = AudioStreamWAV.FORMAT_16_BITS
	st.mix_rate = RATE
	st.data = data
	_streams[key] = st
	return st


static func _wav(data: PackedByteArray) -> AudioStreamWAV:
	var st := AudioStreamWAV.new()
	st.format = AudioStreamWAV.FORMAT_16_BITS
	st.mix_rate = RATE
	st.data = data
	return st


# The drill, timed to the blow: `windup` seconds from the start until the point goes in, `hold` seconds in, then out.
static func drill(windup: float, hold: float) -> AudioStreamWAV:
	var key := "drill%.2f_%.2f" % [windup, hold]
	if _streams.has(key):
		return _streams[key]
	const OUT := 0.16
	const TAIL := 0.30
	var total := windup + hold + OUT + TAIL
	var n := int(RATE * total)
	var rng := RandomNumberGenerator.new()
	rng.seed = 4711
	var data := PackedByteArray()
	data.resize(n * 2)
	var ph := 0.0
	var ph2 := 0.0
	var ph_sub := 0.0
	var ph_rasp := 0.0
	var slow := 0.0 # the load: a slow random wander of the pitch
	var fast := 0.0
	var hiss := 0.0
	var low := 0.0
	var low2 := 0.0
	for i in n:
		var t := float(i) / RATE
		var f := 0.0
		var amp := 1.0
		var load := 0.0 # 0 free running, 1 boring in
		slow += (rng.randf_range(-1.0, 1.0) - slow) * 0.0025
		fast += (rng.randf_range(-1.0, 1.0) - fast) * 0.05
		if t < windup: # spinning up: the whine climbs, quickly at first
			var u := t / maxf(windup, 0.01)
			f = lerpf(150.0, 660.0, (1.0 - exp(-2.6 * u)) / (1.0 - exp(-2.6)))
			amp = lerpf(0.35, 1.0, u)
		elif t < windup + hold: # biting: it bogs down at once, then labours, the pitch wobbling with the load
			var v := t - windup
			var base := 300.0 + (660.0 - 300.0) * exp(-v / 0.025)
			f = base * (1.0 + 0.07 * sin(TAU * 6.5 * v) + 2.0 * slow + 0.02 * fast)
			load = minf(1.0, v / 0.02)
		elif t < windup + hold + OUT: # free again: it races back up
			var w := (t - windup - hold) / OUT
			f = lerpf(300.0, 700.0, w * w * (3.0 - 2.0 * w))
			load = 1.0 - minf(1.0, w * 4.0)
			amp = 0.75 # the bite was the loud part; free again it is only the motor
		else: # and runs down
			var z := (t - windup - hold - OUT) / TAIL
			f = lerpf(700.0, 380.0, z)
			amp = 0.75 * (1.0 - z) * (1.0 - z)
		ph += f / RATE
		ph2 += f * 2.003 / RATE
		ph_sub += f * 0.5 / RATE
		var saw := fposmod(ph, 1.0) * 2.0 - 1.0
		var saw2 := fposmod(ph2, 1.0) * 2.0 - 1.0
		var sub := 1.0 if fposmod(ph_sub, 1.0) < 0.5 else -1.0
		# The grind: a rough rasp, 35-50 times a second, chopping the motor and a band of noise (the blade tearing)
		ph_rasp += (42.0 + 10.0 * fast) / RATE
		var r := fposmod(ph_rasp, 1.0)
		var rasp := clampf(1.0 - r * 3.0, 0.0, 1.0) + 0.25 * rng.randf()
		hiss += (rng.randf_range(-1.0, 1.0) - hiss) * 0.35
		var motor := saw * 0.55 + saw2 * 0.22
		var grind := (motor * 0.7 + sub * 0.30 + hiss * 0.9) * (0.35 + 0.65 * rasp)
		var s := lerpf(motor, grind * 1.45, load) * amp # boring in is the loudest of it
		s *= minf(t * 40.0, 1.0) * minf((total - t) * 30.0, 1.0)
		low += (s - low) * 0.55
		low2 += (low - low2) * 0.7
		data.encode_s16(i * 2, clampi(int(low2 * 21000.0), -32768, 32767))
	_streams[key] = _wav(data)
	return _streams[key]


# The tazer pressed on him for `hold` seconds: a hard mains-like buzz that flickers, crackle, and sharp snaps.
static func tazer(hold: float) -> AudioStreamWAV:
	var key := "tazer%.2f" % hold
	if _streams.has(key):
		return _streams[key]
	var total := hold + 0.12
	var n := int(RATE * total)
	var rng := RandomNumberGenerator.new()
	rng.seed = 1313
	var data := PackedByteArray()
	data.resize(n * 2)
	var flick := 1.0
	var gate := 0.0
	var gate_amp := 0.0
	var snap := 0.0
	var next_snap := 0.003
	var prev := 0.0
	var hp := 0.0
	var low := 0.0
	for i in n:
		var t := float(i) / RATE
		if i % 330 == 0: # the arc flickers: its strength changes every 15 ms
			flick = rng.randf_range(0.45, 1.0)
		var w := sin(TAU * 120.0 * t) + 0.6 * sin(TAU * 240.0 * t + 0.4) + 0.3 * sin(TAU * 360.0 * t)
		var buzz := clampf(w * 2.5, -1.0, 1.0) * 0.30 * flick
		var white := rng.randf_range(-1.0, 1.0)
		hp = white - prev * 0.6 # mostly the high part of the noise
		prev = white
		if gate <= 0.0 and rng.randf() < 0.0035: # a crackle: a few milliseconds of noise
			gate = rng.randf_range(0.002, 0.009)
			gate_amp = rng.randf_range(0.3, 0.9)
		var crackle := 0.0
		if gate > 0.0:
			gate -= 1.0 / RATE
			crackle = hp * gate_amp
		if t >= next_snap and t < hold: # a snap: the arc jumps; the first as the point touches
			snap = rng.randf_range(0.8, 1.0) if next_snap > 0.01 else 1.0
			next_snap = t + rng.randf_range(0.035, 0.09)
		var crack := snap * (hp * 0.7 + (1.0 if snap > 0.6 else -1.0) * 0.5)
		snap *= 0.93
		var s := buzz + crackle * 0.6 + crack
		if t > hold: # the point comes off: only a dying fizz
			s *= exp(-(t - hold) / 0.03)
		s *= minf(t * 400.0, 1.0)
		low += (s - low) * 0.8
		data.encode_s16(i * 2, clampi(int(low * 20000.0), -32768, 32767))
	_streams[key] = _wav(data)
	return _streams[key]


static func player(kind: String, seconds := 0.5, made: AudioStreamWAV = null) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = made if made != null else stream(kind, seconds)
	p.unit_size = 5.0
	p.max_distance = 50.0
	p.attenuation_filter_cutoff_hz = 3000.0
	p.finished.connect(p.queue_free)
	return p
