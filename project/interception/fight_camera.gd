extends Camera3D
## The fight's camera (docs/interception.md 2.9). At true scale the hulls are hundreds of metres apart in murky
## water, so in "auto" a director cuts to what matters: the selected craft from behind with the USO ahead (chase); a
## torpedo followed on its run, then the impact seen from beside the sub; the USO charging its gun, the beam leaving
## toward its target; the crippled sub followed down, the destroyed one bursting. V cycles auto, chase, target (over
## the craft's shoulder down the line of fire, narrowed so the USO fills about a fifth of the view) and tactical
## (high above the arena). Right-drag orbits any shot round its subject, the wheel zooms, middle-click resets.
## Its smoothing runs on real time, so the view can be turned while the fight is paused.

const MODES := ["auto", "chase", "target", "tactical"]

var mode := "auto"
var fight_view: Node = null   # interception.gd: craft_pos(i), craft_dir(i), uso_pos(), uso_radius(), torpedo_pos(id)...
var focus := 0                # the selected craft
var yaw := 0.0                # the free orbit, added to any shot
var pitch := 0.0
var zoom := 1.0
var shot := {}                # the director's current shot: {kind, until, ...}
var _shake := 0.0
var _off := Vector3.ZERO      # the smoothed offset from the subject
var _look_off := Vector3.ZERO
var _subject_key := ""
var _clock := 0.0             # real time
var _drag := false

func _ready() -> void:
	fov = 55.0
	near = 0.3
	far = 3000.0

func cycle_mode() -> void:
	mode = MODES[(MODES.find(mode) + 1) % MODES.size()]
	shot = {}

## The director's cue: a shot of `kind` for `hold` seconds (fight time is not needed: real seconds), if it outranks the
## shot running.
const RANK := {"chase": 0, "torpedo": 2, "charge": 3, "impact": 4, "sink": 5, "burst": 5}
func cue(kind: String, hold: float, data := {}) -> void:
	if mode != "auto":
		return
	var now_rank: int = RANK.get(shot.get("kind", "chase"), 0) if _clock < float(shot.get("until", 0.0)) else -1
	if int(RANK.get(kind, 0)) < now_rank:
		return
	shot = data.duplicate()
	shot.kind = kind
	shot.until = _clock + hold

func shake(amount: float) -> void:
	_shake = minf(_shake + amount, 1.5)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_RIGHT:
			_drag = mb.pressed
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_UP:
			zoom = clampf(zoom * 0.9, 0.25, 4.0)
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			zoom = clampf(zoom * 1.1, 0.25, 4.0)
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_MIDDLE:
			yaw = 0.0
			pitch = 0.0
			zoom = 1.0
	elif event is InputEventMouseMotion and _drag:
		var mm := event as InputEventMouseMotion
		yaw -= mm.relative.x * 0.006
		pitch = clampf(pitch - mm.relative.y * 0.005, -1.2, 1.2)

func _process(delta: float) -> void:
	_clock += delta
	if fight_view == null:
		return
	var want := _frame()
	var subject: Vector3 = want.subject
	var off: Vector3 = want.off
	var look_off: Vector3 = want.look
	# the free orbit and zoom, round the subject
	# (the look turns with it, so the subject stays in view)
	var turn := Basis(Vector3.UP, yaw)
	off = turn * off
	look_off = turn * look_off
	var right := off.cross(Vector3.UP).normalized() if absf(off.normalized().y) < 0.98 else Vector3.RIGHT
	off = Basis(right, pitch) * off
	off *= zoom
	var key: String = want.key
	if key != _subject_key: # a cut
		_subject_key = key
		_off = off
		_look_off = look_off
	else:
		var k := 1.0 - exp(-delta * 4.0)
		_off = _off.lerp(off, k)
		_look_off = _look_off.lerp(look_off, k)
	var pos := subject + _off
	var at := subject + _look_off
	if _shake > 0.0:
		var s := _shake * _shake
		pos += Vector3(sin(_clock * 53.0), sin(_clock * 61.0 + 1.0), sin(_clock * 47.0 + 2.0)) * s * 0.6
		_shake = maxf(0.0, _shake - delta * 1.8)
	global_position = pos
	if pos.distance_to(at) > 0.01:
		look_at(at, Vector3.UP if absf((at - pos).normalized().y) < 0.99 else Vector3.FORWARD)
	fov = lerpf(fov, float(want.fov), 1.0 - exp(-delta * 4.0))

## The shot wanted now: {subject, off, look, key, fov}.
func _frame() -> Dictionary:
	var v = fight_view
	var n: int = v.craft_count()
	if n > 0:
		focus = clampi(focus, 0, n - 1)
	var uso: Vector3 = v.uso_pos()
	var ur: float = v.uso_radius()
	var kind := mode
	if mode == "auto":
		kind = shot.get("kind", "chase") if _clock < float(shot.get("until", 0.0)) else "chase"
		if kind == "torpedo" and not v.torpedo_alive(int(shot.get("torpedo", -1))):
			kind = "chase"
	match kind:
		"torpedo":
			var id: int = shot.torpedo
			var p: Vector3 = v.torpedo_pos(id)
			var fwd: Vector3 = v.torpedo_dir(id)
			var side := fwd.cross(Vector3.UP).normalized()
			return {"subject": p, "off": -fwd * 8.0 + Vector3.UP * 2.2 + side * 1.5, "look": fwd * 40.0,
				"key": "torpedo%d" % id, "fov": 60.0}
		"impact", "charge":
			var from: Vector3 = shot.get("from", uso + Vector3(0, 0, 100))
			var dir := (from - uso)
			dir.y = 0.0
			dir = dir.normalized() if dir.length() > 0.1 else Vector3.BACK
			var side := dir.cross(Vector3.UP).normalized()
			var d := ur * 3.2 + 18.0
			var off := side * d * 0.9 + dir * d * (0.55 if kind == "impact" else -0.6) + Vector3.UP * d * 0.32
			return {"subject": uso, "off": off, "look": dir * (ur * 0.4 if kind == "impact" else ur * 1.6),
				"key": "%s%d" % [kind, int(shot.get("serial", 0))], "fov": 50.0}
		"sink", "burst":
			var side := Vector3(1, 0, 0.3).normalized()
			var d := ur * 3.6 + 24.0
			return {"subject": uso, "off": side * d + Vector3.UP * d * (0.15 if kind == "sink" else 0.35),
				"look": Vector3.DOWN * (ur * 0.3 if kind == "sink" else 0.0), "key": kind, "fov": 50.0}
		"tactical":
			var far_ := 60.0
			for i in n:
				far_ = maxf(far_, v.craft_pos(i).distance_to(uso))
			return {"subject": uso, "off": Vector3(0.0, far_ * 2.2, far_ * 1.1), "look": Vector3.ZERO,
				"key": "tactical", "fov": 50.0}
	if n == 0:
		return {"subject": uso, "off": Vector3(40, 15, 40), "look": Vector3.ZERO, "key": "uso", "fov": 55.0}
	var c: Vector3 = v.craft_pos(focus)
	var to_uso := uso - c
	var dist := to_uso.length()
	var dir := to_uso / maxf(dist, 0.01)
	var flat := Vector3(dir.x, 0, dir.z).normalized() if Vector2(dir.x, dir.z).length() > 0.01 else Vector3.FORWARD
	var side := flat.cross(Vector3.UP).normalized()
	if kind == "target":
		var fov_ := clampf(rad_to_deg(2.0 * atan(ur * 2.5 / maxf(dist, 1.0))), 3.0, 60.0)
		return {"subject": c, "off": -flat * 16.0 + Vector3.UP * 4.5 + side * 4.0, "look": to_uso, "key": "target%d" % focus,
			"fov": fov_}
	# chase: behind and above, turned so that the USO is ahead in frame
	return {"subject": c, "off": -flat * 34.0 + Vector3.UP * 9.0 + side * 9.0, "look": dir * 12.0 + Vector3.DOWN * 3.0,
		"key": "chase%d" % focus, "fov": 55.0}
