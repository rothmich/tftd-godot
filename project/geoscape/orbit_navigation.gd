extends RefCounted
## Pointer navigation for the strategic globe. No polling global button state,
## so other windows and modal screens cannot begin a gesture on the map.
const Geo := preload("res://geoscape/geo_math.gd")
const Orbit := preload("res://geoscape/orbit.gd")
const STEP := .82
const POLE := 85.
const MIN_RANGE := 1.07
const MAX_RANGE := 7.25
var _button := MOUSE_BUTTON_NONE
var _start := Vector2.ZERO
var _last := Vector2.ZERO
var _dragging := false
var _tilting := false
var _tilt_start := 0.0
var _manual_tilt := false
var _owns_cursor := false
var _anchor := Vector3.ZERO
var _target := 0.
var _focus := Vector2.ZERO
var _zoom_anchor := Vector3.ZERO

func _release_cursor() -> void:
	if _owns_cursor:
		Input.set_default_cursor_shape(Input.CURSOR_ARROW)
		_owns_cursor = false

func cancel() -> void:
	_release_cursor()
	_button = MOUSE_BUTTON_NONE
	_dragging = false
	_tilting = false
	_target = 0.
	_anchor = Vector3.ZERO

func preset() -> void:
	_manual_tilt = false

func on_map(g, point: Vector2) -> bool:
	var rect: Rect2 = g.get_viewport().get_visible_rect()
	rect.size.x -= rect.size.y * .32
	if not rect.has_point(point): return false
	return not (g._bar.visible and g._bar.get_global_rect().has_point(point))

func _point(g, screen: Vector2) -> Vector3:
	var p: Vector2 = g.pick(screen)
	if is_nan(p.x): return Vector3.ZERO
	var radius := 1.
	if g._orbit and not g.picking:
		radius = Orbit.surface_radius(p.x,p.y,g._earth_mode,g._dist)
	return Geo.to_vector(p.x,p.y) * radius

func _pin(g, screen: Vector2, point: Vector3) -> bool:
	# In the zero-longitude, zero-latitude frame the camera ray is independent
	# of orientation. Solve the latitude rotation first and then longitude.
	# Both the tilted eye and the off-axis sidebar fit this same rotation.
	if point == Vector3.ZERO: return false
	var origin: Vector3 = g._cam.project_ray_origin(screen)
	var ray: Vector3 = g._cam.project_ray_normal(screen)
	var b := origin.dot(ray)
	var discriminant := b*b - origin.length_squared() + point.length_squared()
	if discriminant < .000001: return false
	var hit := origin - ray * (b + sqrt(discriminant))
	var pitch := deg_to_rad(g._pitch)
	var yaw := deg_to_rad(g._yaw)
	var local := hit.rotated(Vector3.UP,-yaw).rotated(Vector3.RIGHT,pitch)
	var span := Vector2(local.y,local.z).length()
	if span < .00001: return false
	var a := asin(clampf(point.y/span,-1.,1.))
	var phase := atan2(local.y,local.z)
	var first := wrapf(a-phase-pitch,-PI,PI)
	var second := wrapf(PI-a-phase-pitch,-PI,PI)
	var correction := first if absf(first) <= absf(second) else second
	# Near a pole some cursor positions cannot be reached without rolling.
	# Stop at the pole rather than sending the view through a half-turn.
	var next_pitch := clampf(pitch+correction,deg_to_rad(-POLE),deg_to_rad(POLE))
	var z := local.z*cos(next_pitch)-local.y*sin(next_pitch)
	var next_yaw := atan2(point.x,point.z) - atan2(local.x,z)
	var turn := wrapf(next_yaw-yaw,-PI,PI)
	if absf(turn)>PI*.5: return false
	g._pitch = rad_to_deg(next_pitch)
	g._yaw = wrapf(g._yaw+rad_to_deg(turn),-180.,180.)
	g._place_camera()
	return true

func _drag(g, at: Vector2) -> void:
	var size: Vector2 = g.get_viewport().get_visible_rect().size
	if not _dragging and _start.distance_to(at) < clampf(size.y*.003,4.,8.): return
	if not _owns_cursor:
		Input.set_default_cursor_shape(Input.CURSOR_DRAG)
		_owns_cursor = true
	_dragging = true
	var pin_at := at
	if _tilting:
		# Vertical movement orbits the camera around the chosen geographic
		# location. Horizontal movement turns the globe under the same grab.
		if not g._tilted:
			g._flat_range = g._dist
			_manual_tilt = true
		g._tilt_angle = clampf(_tilt_start-(at.y-_start.y)*172./size.y,0.,78.)
		g._tilted = g._tilt_angle > .01
		g._place_camera()
		pin_at.y = _start.y
	if not _pin(g,pin_at,_anchor):
		# Dragging across empty space or beyond the limb still turns the globe.
		var delta := at - _last
		var per_pixel := rad_to_deg(2.*tan(deg_to_rad(g._cam.fov)*.5)*(g._dist-1.)/size.y)
		g._yaw = wrapf(g._yaw - delta.x*per_pixel,-180.,180.)
		if not _tilting:
			g._pitch = clampf(g._pitch + delta.y*per_pixel,-POLE,POLE)
		g._place_camera()
		_anchor = _point(g,pin_at)
	_last = at

func _wheel(g, event: InputEventMouseButton) -> void:
	var amount := absf(event.factor) if event.factor != 0. else 1.
	var steps := minf(amount,6.) * (1. if event.button_index == MOUSE_BUTTON_WHEEL_UP else -1.)
	_focus = event.position
	# A simultaneous wheel gesture shares the tilt pivot, even though the
	# pointer has moved vertically to change the angle.
	if _tilting: _focus.y = _start.y
	_zoom_anchor = _point(g,_focus)
	var from: float = _target if _target > 0. else g._dist
	_target = clampf(1.+(from-1.)*pow(STEP,steps),MIN_RANGE,maxf(g._dist,2.75) if g._tilted else MAX_RANGE)
	if _button != MOUSE_BUTTON_NONE: _dragging = true
	_advance(g,.25)

func _advance(g, weight: float) -> void:
	g._dist = lerpf(g._dist,_target,weight)
	if absf(g._dist-_target)<.00005:
		g._dist = _target
		_target = 0.
	if g._tilted and _manual_tilt: g._flat_range = g._dist
	g._place_camera()
	if not _pin(g,_focus,_zoom_anchor): _zoom_anchor = Vector3.ZERO
	if _button != MOUSE_BUTTON_NONE:
		_anchor = _point(g,Vector2(_last.x,_start.y) if _tilting else _last)

func advance(g, delta: float) -> void:
	if _target > 0.:
		_advance(g,1.-exp(-26.*delta))

func handle(g, event: InputEventMouse) -> bool:
	if g._dialog.visible or g.has_node("CampaignDesk") or g.has_node("Ending") or g._leaving:
		cancel()
		return false
	if event is InputEventMouseMotion:
		if _button == MOUSE_BUTTON_NONE: return false
		var held := MOUSE_BUTTON_MASK_LEFT if _button == MOUSE_BUTTON_LEFT else (MOUSE_BUTTON_MASK_MIDDLE if _button == MOUSE_BUTTON_MIDDLE else MOUSE_BUTTON_MASK_RIGHT)
		if not (event.button_mask & held):
			cancel()
			return false
		if not _tilting:
			_target = 0.
		_drag(g,event.position)
		if _tilting and _target>0.:
			_focus = Vector2(_last.x,_start.y)
			_zoom_anchor = _anchor
		return true
	if not event is InputEventMouseButton: return false
	var key: int = event.button_index
	var inside := on_map(g,event.position)
	if key == MOUSE_BUTTON_WHEEL_UP or key == MOUSE_BUTTON_WHEEL_DOWN:
		if not inside: return false
		if event.pressed: _wheel(g,event)
		return true
	if key != MOUSE_BUTTON_LEFT and key != MOUSE_BUTTON_MIDDLE and key != MOUSE_BUTTON_RIGHT: return false
	if event.pressed:
		if not inside or _button != MOUSE_BUTTON_NONE: return false
		# Right-click remains the immediate Build New Base cancel gesture.
		# Outside placement it begins a tilt drag; Shift+left does the same.
		if key == MOUSE_BUTTON_RIGHT and g.picking: return false
		var tilt_gesture := key == MOUSE_BUTTON_RIGHT or (key == MOUSE_BUTTON_LEFT and event.shift_pressed)
		if tilt_gesture and (not g._orbit or g.picking): return false
		_target = 0.
		_button = key as MouseButton
		_tilting = tilt_gesture
		_tilt_start = g._tilt_angle if g._tilt_angle > 0.0 else (66.0 if g._tilted else 0.0)
		_start = event.position
		_last = _start
		_anchor = _point(g,_start)
		_dragging = false
		return true
	if key != _button: return false
	# A release still belongs to the original drag if it crosses a HUD edge.
	var threshold := clampf(g.get_viewport().get_visible_rect().size.y*.003,4.,8.)
	var click := key == MOUSE_BUTTON_LEFT and inside and not _tilting and not _dragging and _start.distance_to(event.position)<threshold
	if _tilting and _dragging:
		g._tilted = g._tilt_angle > .5
		if not g._tilted: g._tilt_angle = 0.
		g._place_camera()
	_release_cursor()
	_button = MOUSE_BUTTON_NONE
	_dragging = false
	if click: g._clicked(event.position)
	_tilting = false
	return true
