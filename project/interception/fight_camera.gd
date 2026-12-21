extends Camera3D
## The fight's camera (docs/interception.md 2.9). At true scale the hulls are hundreds of metres apart in murky
## water, so in "auto" a director cuts to what matters: the selected craft from behind with the USO ahead (chase); a
## torpedo followed on its run, then the impact seen from beside the sub; the USO charging its gun, the beam leaving
## toward its target; the crippled sub followed down, the destroyed one bursting. V cycles auto, chase, target (remote
## three-quarter view of the contact along the bearing) and tactical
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
var _cut_time := -10.0
var _manual_until := 0.0

func _reset_view() -> void:
	yaw = 0.0
	pitch = 0.0
	zoom = 1.0
	_manual_until = 0.0
	_drag = false

func _manual() -> void:
	_manual_until = _clock + 5.0
	if not shot.is_empty():
		shot.until = maxf(shot.until, _manual_until)


func _ready() -> void:
	fov = 55.0
	near = 0.3
	far = 3000.0

func cycle_mode() -> void:
	_reset_view()
	mode = MODES[(MODES.find(mode) + 1) % MODES.size()]
	shot = {}

## The director's cue: a shot of `kind` for `hold` seconds (fight time is not needed: real seconds), if it outranks the
## shot running.
const RANK := {"chase": 0, "torpedo": 2, "charge": 3, "impact": 4, "sink": 5, "burst": 5}
func cue(kind: String, hold: float, data := {}) -> void:
	if mode != "auto" or ((_drag or _clock < _manual_until) and kind not in ["sink", "burst"]):
		return
	# Keep the axis across a salvo. Sonic fire is already visible from chase.
	if kind not in ["burst", "sink"]:
		if _clock - _cut_time < 1.65 and not _subject_key.begins_with("torpedo"):
			return
		if kind in ["impact", "charge"] and _subject_key == "contact":
			return
		hold = maxf(hold, 2.9 if kind == "impact" else 2.25)
	var now_rank: int = RANK.get(shot.get("kind", "chase"), 0) if _clock < float(shot.get("until", 0.0)) else -1
	if int(RANK.get(kind, 0)) < now_rank:
		return
	shot = data.duplicate()
	shot.kind = kind
	shot.until = _clock + hold

func shake(amount: float) -> void:
	_shake = minf(_shake + amount, 1.5)

func _input(event: InputEvent) -> void:
	# Catch release even over a HUD button.
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT and not event.pressed:
		_drag = false
	if event is InputEventMouseMotion and _drag:
		var motion := event as InputEventMouseMotion
		yaw -= motion.relative.x * .0043
		pitch = clampf(pitch - motion.relative.y * .0038, -1.65, 1.3)
		_manual()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and event.keycode == KEY_R:
		_reset_view()
		shot = {}
	if event is InputEventMouseButton and event.pressed:
		match event.button_index:
			MOUSE_BUTTON_RIGHT:
				_drag = true
				_manual()
			MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN:
				var direction := -1.0 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0
				zoom = clampf(zoom * exp(direction * .105 * maxf(event.factor, .1)), .38, 4.0)
				_manual()
			MOUSE_BUTTON_MIDDLE:
				_reset_view()
				shot = {}

func _process(delta: float) -> void:
	if fight_view == null:
		return
	if not fight_view.paused:
		_clock += delta
	if _drag:
		if not Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
			_drag = false
		else:
			_manual()
	var arrows := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
	if arrows.length_squared() > 0.0:
		yaw -= arrows.x * delta * 1.65
		pitch = clampf(pitch - arrows.y * delta * 1.15, -1.65, 1.3)
		_manual()
	var want := _frame()
	var subject: Vector3 = want.subject
	var off: Vector3 = want.off
	var look_off: Vector3 = want.look
	var key: String = want.key
	if mode == "auto" and key != _subject_key and _clock >= _manual_until and not _drag:
		_reset_view()
	# Orbit on a sphere around the subject, never through its poles. Zoom also
	# scales the look-ahead so the hull stays in frame as the camera approaches.
	var elevation := asin(clampf(off.normalized().y, -1.0, 1.0))
	var angle := clampf(elevation + pitch, -1.32, 1.46)
	var bearing := atan2(off.x, off.z) + yaw
	var radius := off.length() * zoom
	off = Vector3(sin(bearing)*cos(angle), sin(angle), cos(bearing)*cos(angle)) * radius
	look_off = Basis(Vector3.UP, yaw) * look_off * minf(zoom, 1.0)
	if key != _subject_key: # a cut
		_cut_time = _clock
		_subject_key = key
		fov = float(want.fov)
		_off = off
		_look_off = look_off
	else:
		var k := 1.0 - exp(-delta * (22.0 if _drag else 10.0))
		_off = _off.lerp(off, k)
		_look_off = _look_off.lerp(look_off, k)
	var pos := subject + _off
	var at := subject + _look_off
	if _shake > 0.0:
		var s := _shake * _shake
		pos += Vector3(sin(_clock * 53.0), sin(_clock * 61.0 + 1.0), sin(_clock * 47.0 + 2.0)) * s * 0.17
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
	if kind == "burst" or (kind == "target" and v.wreck != null):
		var debris = v.wreck
		var d := ur * 2.25 + 13.0
		if debris != null and debris.at_bottom:
			var angle: float = .38 + .068 * debris.age
			var off := Vector3(sin(angle), .57, cos(angle)) * (d + 6.0)
			return {"subject": debris.center, "off": off, "look": Vector3.ZERO, "key":"landing", "fov":47.0}
		return {"subject":debris.center if debris != null and not debris.pieces.is_empty() else uso, "off":Vector3(1,.32,.3) * d,
			"look":Vector3.ZERO, "key":"fracture", "fov":47.0}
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
			var d := ur * 2.54 + 4.0
			var off := side * d * 0.9 + dir * d * (0.55 if kind == "impact" else -0.6) + Vector3.UP * d * (0.36 + 0.13 * sin(_clock * .4))
			return {"subject": uso, "off": off, "look": dir * (ur * 0.4 if kind == "impact" else ur * .6),
				"key": "contact", "fov": 39.0}
		"sink":
			var side := Vector3(1, 0, 0.3).normalized()
			var d := ur * 3.6 + 24.0
			return {"subject": uso, "off": side * d + Vector3.UP * d * 0.15,
				"look": Vector3.DOWN * ur * .3, "key": kind, "fov": 50.0}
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
		# A remote view along the contact bearing. Looking from the interceptor
		# at 1200 m previously rendered solid fog even at maximum magnification.
		var reach := ur * 2.48
		return {"subject": uso, "off": (-flat + side * .68 + Vector3.UP * .56) * reach,
			"look": Vector3.DOWN * ur * .14, "key": "target%d" % focus, "fov": 47.0}
	var span: float = v.craft_span(focus)
	# An establishing view of the selected ship, with headroom for the contact.
	var sweep := cos(_clock * .36) * .46 if mode == "auto" and _clock >= _manual_until else 0.0
	var shoulder := 1.48 + sweep if mode == "auto" else .27
	return {"subject": c, "off": (-flat * 1.60 + Vector3.UP * (.32 + sweep * 1.38) + side * shoulder) * span,
		"look": dir * span * .25 - Vector3.UP * span * .055,
		"key": "chase%d" % focus, "fov": 39.0}
