extends Node
## GEOSCAPE.EXE uses direct SOUND/SAMPLE.CAT entry numbers. Use the same
## enhanced sound bank as the strategy screens. Only supplementary effects
## and the fallback for missing recordings use the local synthesizer.
const Bank := preload("res://scripts/ui_click.gd")
# Firing table at 0x734a4, hit outcomes at 0x33090 and 0x33440.
const FIRE := {"WPN_AJAX.glb": 14, "WPN_DUP.glb": 15, "WPN_SONIC.glb": 18}
const HIT := {"fighting": 21, "crippled": 28, "destroyed": 27}
const ALIEN_MISS := 37
const FRIENDLY_HIT := 31
const DESTROYED := 27
var _last_frame := {}

const RATE := 22050
const NAMES := ["buzz", "hum", "discharge", "pulse", "launch", "blast", "groan", "klaxon", "implode"]

static var _streams := {} # name -> AudioStreamWAV, made once

var _players: Array = []
var played: Array = [] # the names played (the tests)

func _ready() -> void:
	for n in NAMES:
		stream(n)
	for i in 10:
		var p := AudioStreamPlayer.new()
		p.name = "Sfx%d" % i
		add_child(p)
		_players.append(p)

## Plays a sound; `distance` (metres from the camera) makes it quieter, `pitch` faster and higher.
func play(sound: String, distance := 0.0, pitch := 1.0, gain_db := 0.0, entry := -1) -> void:
	# Two identical guns firing together would otherwise sum in phase and clip.
	var recorded: AudioStreamWAV = Bank.stream(entry) if entry >= 0 else null
	if recorded:
		var frame := Engine.get_process_frames()
		if _last_frame.get(entry, -1) == frame:
			return
		_last_frame[entry] = frame
		pitch = 1.0
		distance = minf(distance, 230.0)
	played.append(sound)
	if played.size() > 200:
		played.pop_front()
	var p: AudioStreamPlayer = null
	for q in _players:
		if not (q as AudioStreamPlayer).playing:
			p = q
			break
	if p == null: # every player busy: the oldest sound gives way
		p = _players.pop_front()
		_players.append(p)
	p.stream = recorded if recorded else stream(sound)
	p.pitch_scale = clampf(pitch, 0.25, 4.0)
	p.volume_db = gain_db - clampf((distance - 25.0) / 22.0, 0.0, 26.0)
	p.play()

static func stream(sound: String) -> AudioStreamWAV:
	if not _streams.has(sound):
		_streams[sound] = _make(sound)
	return _streams[sound]

static func _make(sound: String) -> AudioStreamWAV:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(sound)
	var out := PackedFloat32Array()
	match sound:
		"buzz": # a short, flat refusal
			out = _render(0.26, func(t: float, _s: Dictionary) -> float:
				var sq := signf(sin(TAU * 118.0 * t)) * 0.6 + signf(sin(TAU * 236.0 * t)) * 0.25
				return sq * _env(t, 0.005, 0.26, 0.05) * 0.32)
			out = _lowpass(out, 2400.0)
		"hum": # two beating partials converge as the emitter charges
			out = _render(.62, func(t: float, _s: Dictionary) -> float:
				var k := t / .62
				var phase := TAU * (108*t + 76*t*t + 150*t*t*t)
				var beats := .32*sin(phase*2.014 + 1.5*sin(39*t)) + .19*sin(phase*3.03)
				return (.52*sin(phase) + beats) * (.08 + .45*k*k) * _env(t,.03,.62,.025))
		"discharge": # pressure front, a dispersing harmonic sweep and two water reflections
			out = _render(1.08, func(t: float, st: Dictionary) -> float:
				var phase := TAU * (115*t + 50*(1.0-exp(-20*t)))
				var shock := sin(TAU * (56*t + 4.7*(1.0-exp(-36*t)))) * exp(-11*t)
				var sweep := sin(phase + 1.2*sin(phase*1.52)*exp(-12*t)) + .38*sin(phase*1.493)
				st.wash = .78*float(st.get("wash",0.0)) + .22*rng.randf_range(-1,1)
				var wake := float(st.wash) * (.55+.45*sin(105*t+3*sin(25*t))) * exp(-4*t)
				return (.69*shock + .53*sweep*exp(-6*t) + .76*wake) * _env(t,.003,1.08,.12))
			var echo := _lowpass(out, 1150.0)
			for j in range(int(.093*RATE),out.size()):
				out[j] += .27*echo[j-int(.093*RATE)]
				if j >= int(.217*RATE): out[j] += .14*echo[j-int(.217*RATE)]
		"pulse": # the sonic pulse: a falling chirp and a rush of water
			out = _render(0.55, func(t: float, s: Dictionary) -> float:
				var f := 760.0 * exp(-t * 3.4) + 110.0
				s.ph = float(s.get("ph", 0.0)) + TAU * f / RATE
				return (sin(s.ph) * 0.55 + rng.randf_range(-1.0, 1.0) * 0.3) * exp(-t * 5.0) * _env(t, 0.004, 0.55, 0.05))
			out = _lowpass(out, 1800.0)
		"launch": # a torpedo leaving its tube: a thunk, then bubbles
			var bubbles := _lowpass(_render(0.7, func(t: float, _s: Dictionary) -> float:
				return rng.randf_range(-1.0, 1.0) * (0.5 + 0.5 * sin(TAU * 31.0 * t + sin(TAU * 7.0 * t) * 3.0)) * exp(-t * 4.0)), 2600.0)
			var low := _lowpass(bubbles, 380.0)
			out = _render(0.7, func(t: float, _s: Dictionary) -> float:
				return sin(TAU * 72.0 * t) * exp(-t * 22.0) * 0.8)
			for i in out.size():
				out[i] = out[i] + (bubbles[i] - low[i]) * 0.9
		"blast", "implode": # a detonation heard through water: low, dull, rolling
			var long := sound == "implode"
			var dur := 2.6 if long else 1.7
			var noise := _render(dur, func(_t: float, _s: Dictionary) -> float:
				return rng.randf_range(-1.0, 1.0))
			noise = _lowpass(_lowpass(noise, 420.0 if long else 520.0), 300.0 if long else 360.0)
			out = _render(dur, func(t: float, _s: Dictionary) -> float:
				var thump := sin(TAU * (38.0 if long else 46.0) * t * (1.0 - t * 0.12)) * exp(-t * (3.0 if long else 5.0))
				return thump * 0.9)
			for i in out.size():
				var t := float(i) / RATE
				out[i] = (out[i] + noise[i] * 3.2 * _env(t, 0.008, dur, dur * 0.7) * exp(-t * (1.3 if long else 2.1)))
			if long: # the hull's crack before the roll
				for i in int(0.12 * RATE):
					out[i] += rng.randf_range(-1.0, 1.0) * (1.0 - float(i) / (0.12 * RATE)) * 0.6
		"groan": # a holed hull's plating straining
			var creak := _render(1.7, func(t: float, s: Dictionary) -> float:
				var f := 34.0 - 9.0 * t / 1.7 + 4.0 * sin(TAU * 1.3 * t)
				s.ph = float(s.get("ph", 0.0)) + f / RATE
				var saw: float = fmod(float(s.ph), 1.0) * 2.0 - 1.0
				var grit := rng.randf_range(-1.0, 1.0) * (0.3 if rng.randf() < 0.02 else 0.05)
				return (saw + grit) * sin(PI * clampf(t / 1.7, 0.0, 1.0)))
			out = _lowpass(_lowpass(creak, 520.0), 700.0)
			for i in out.size():
				out[i] *= 0.9
		"klaxon": # the cockpit's flooding alarm, two tones
			out = _render(1.45, func(t: float, _s: Dictionary) -> float:
				var f := 520.0 if fmod(t, 0.36) < 0.18 else 390.0
				var on := 1.0 if fmod(t, 0.36) < 0.32 else 0.0
				return signf(sin(TAU * f * t)) * 0.3 * on * _env(t, 0.01, 1.45, 0.08))
			out = _lowpass(out, 1500.0)
	return _wav(out)

## Samples of a sound: f(t, state) for each, state a dictionary the function may keep phases in.
static func _render(seconds: float, f: Callable) -> PackedFloat32Array:
	var n := int(seconds * RATE)
	var out := PackedFloat32Array()
	out.resize(n)
	var state := {}
	for i in n:
		out[i] = f.call(float(i) / RATE, state)
	return out

## An envelope: up over `attack`, held, down over the last `release` of `length` seconds.
static func _env(t: float, attack: float, length: float, release: float) -> float:
	return clampf(t / maxf(attack, 0.0001), 0.0, 1.0) * clampf((length - t) / maxf(release, 0.0001), 0.0, 1.0)

static func _lowpass(x: PackedFloat32Array, cutoff: float) -> PackedFloat32Array:
	var a := 1.0 - exp(-TAU * cutoff / RATE)
	var y := 0.0
	var out := PackedFloat32Array()
	out.resize(x.size())
	for i in x.size():
		y += a * (x[i] - y)
		out[i] = y
	return out

static func _wav(x: PackedFloat32Array) -> AudioStreamWAV:
	var peak := 0.0001
	for v in x:
		peak = maxf(peak, absf(v))
	var k := minf(1.0, 0.9 / peak) # nothing clips
	var bytes := PackedByteArray()
	bytes.resize(x.size() * 2)
	for i in x.size():
		bytes.encode_s16(i * 2, int(clampf(x[i] * k, -1.0, 1.0) * 32767.0))
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = RATE
	w.stereo = false
	w.data = bytes
	return w
