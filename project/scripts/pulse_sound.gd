extends RefCounted
# The pulse glove's shot, made here, not recorded: the thump of a slug of water driven out of the palm, the rush of
# the jet behind it breaking into bubbles, all muffled as sound is under water. Played higher and softer, without
# the thump, it is the swish of a plain throw in the air.

const RATE := 22050
static var _stream: AudioStreamWAV = null

static func stream() -> AudioStreamWAV:
	if _stream:
		return _stream
	var n := int(RATE * 0.75)
	var rng := RandomNumberGenerator.new()
	rng.seed = 2040
	var data := PackedByteArray()
	data.resize(n * 2)
	var a := 0.0
	var b := 0.0
	var low := 0.0
	var phase := 0.0
	var gurgle := 0.0
	for i in n:
		var t := float(i) / RATE
		# The thump: a low note falling from 70 to 32 Hz, struck hard and gone in a fifth of a second.
		var f := lerpf(70.0, 32.0, minf(t / 0.18, 1.0))
		phase += TAU * f / RATE
		var thump := sin(phase) * exp(-t * 16.0) * minf(t * 900.0, 1.0)
		# The rush: noise, smoothed, swelling in a few hundredths and dying away over half a second, with the
		# flutter of bubbles breaking off (a wobbling level).
		a += (rng.randf_range(-1.0, 1.0) - a) * 0.35
		b += (a - b) * 0.30
		gurgle += (rng.randf_range(-1.0, 1.0) - gurgle) * 0.004
		var rush := b * minf(t * 40.0, 1.0) * exp(-t * 5.5) * (0.75 + 0.25 * sin(t * TAU * (23.0 + gurgle * 40.0)))
		var s := thump * 0.85 + rush * 1.6
		low += (s - low) * 0.32 # muffled: the water takes the highs
		var v := clampi(int(low * 26000.0), -32768, 32767)
		data.encode_s16(i * 2, v)
	_stream = AudioStreamWAV.new()
	_stream.format = AudioStreamWAV.FORMAT_16_BITS
	_stream.mix_rate = RATE
	_stream.data = data
	return _stream


static func player() -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = stream()
	p.unit_size = 6.0
	p.max_distance = 60.0
	p.attenuation_filter_cutoff_hz = 2500.0
	return p
