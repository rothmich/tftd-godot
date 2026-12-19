extends RefCounted
# The melee weapons' own noises, made here, not recorded. The vibro blade: a hard electric buzz, a few hundred
# cycles of a rasping wave that rises as the blade cuts and stops. The thermic lances: the hiss and crackle of a
# point burning, and under water the low rumble of boiling. Muffled as sound is under water.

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


static func player(kind: String, seconds := 0.5) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = stream(kind, seconds)
	p.unit_size = 5.0
	p.max_distance = 50.0
	p.attenuation_filter_cutoff_hz = 3000.0
	p.finished.connect(p.queue_free)
	return p
