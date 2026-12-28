extends "res://geoscape/geoscape.gd"
## The campaign scene owns the clock, contacts, dialogs and placement rules.
## Delegate to its normal camera and HUD unless the local Earth pack is active.

const Orbit := preload("res://geoscape/orbit.gd")
const Navigation := preload("res://geoscape/orbit_navigation.gd")
const OrbitPanel := preload("res://geoscape/orbit_panel.gd")
const OrbitFeatures := preload("res://geoscape/orbit_features.gd")

var _orbit: Orbit
var _earth_mode := 0
var _show_places := true
var _tilted := false
var _flat_range := 3.2
var _orbit_panel: Control
var _tilt_angle := 0.0
var _site_ok := false
var _navigation: Navigation

func _map_resolution() -> int:
	return 4096 if _orbit else super._map_resolution()

func _build_world() -> void:
	if OS.get_environment("TFTD_ORBIT") != "0" and Orbit.read_maps():
		_orbit = Orbit.new()
	super._build_world()
	if not _orbit: return
	var chart = _globe_mat.get_shader_parameter("world_map")
	if not chart:
		_orbit = null
		return
	_navigation = Navigation.new()
	_globe.mesh = _orbit.build(self, _globe_mat, _globe.mesh)
	_globe_mat.set_shader_parameter("world_map", chart)
	_cam.near = 0.001

func _site_bar(back: CanvasLayer, deep: TextureRect, layer: CanvasLayer) -> Control:
	if not _orbit: return super._site_bar(back, deep, layer)
	deep.hide()
	_orbit.background(back)
	_panel.hide()
	var features := OrbitFeatures.new()
	features.setup(self)
	layer.add_child(features)
	_orbit_panel = OrbitPanel.new()
	_orbit_panel.setup(self)
	layer.add_child(_orbit_panel)
	return preload("res://geoscape/orbit_site.gd").new(BAR, Kit.PAL_GEOSCAPE, 4)

func _look_at(lat: float, lon: float) -> void:
	if _orbit: _navigation.cancel()
	super._look_at(lat, lon)

func _on_resized() -> void:
	if _orbit: _navigation.cancel()
	super._on_resized()

func _turn(yaw: float, pitch: float) -> void:
	if _orbit: _navigation.cancel()
	super._turn(yaw, pitch)

func _zoom(k: float) -> void:
	if not _orbit:
		super._zoom(k)
		return
	_navigation.cancel()
	_dist = clampf(1.+(_dist-1.)*k, Navigation.MIN_RANGE, 2.75 if _tilted else Navigation.MAX_RANGE)
	_place_camera()

func _set_earth_mode(index: int) -> void:
	if not _orbit or index < 0 or index > 2: return
	_navigation.cancel()
	_earth_mode = index

func _toggle_tilt() -> void:
	if not _orbit or picking or _dialog.visible or has_node("CampaignDesk"): return
	_navigation.cancel()
	_navigation.preset()
	_tilted = not _tilted
	if _tilted:
		_flat_range = _dist
		_dist = minf(_dist, 1.63)
		_tilt_angle = 66.0
	else:
		_tilt_angle = 0.0
		_dist = _flat_range
	_place_camera()

func _place_camera() -> void:
	if not _orbit:
		super._place_camera()
		return
	var normal := GeoMath.to_vector(_pitch, _yaw)
	_orbit.focus(normal, _dist)
	# At close range centre the aimed-at surface, not the back of a full
	# planet a radius away. Ease into the overview framing while zooming out.
	var focus_range := _dist - 1. + smoothstep(1.75,3.10,_dist)
	if _tilted:
		# The target remains the same latitude and longitude. Pulling the eye
		# south reveals the actual displaced silhouette at a grazing angle.
		var north := (Vector3.UP - normal * normal.y).normalized()
		# Older view tests set only _tilted directly. Keep those views identical
		# while allowing pointer gestures to choose any grazing angle.
		var angle := deg_to_rad(clampf(_tilt_angle if _tilt_angle > 0.0 else 66.0, 0.0, 78.0))
		focus_range = _dist - 1.0
		_cam.position = normal + (normal*cos(angle) - north*sin(angle))*focus_range
		_cam.look_at(normal, north)
	else:
		_cam.position = normal * _dist
		_cam.look_at(Vector3.ZERO, Vector3.UP)
	var vp := get_viewport().get_visible_rect().size
	var panel_w := 64.0 * vp.y / 200.0
	_cam.h_offset = panel_w * focus_range * tan(deg_to_rad(_cam.fov) / 2.0) / vp.y

func pick(screen: Vector2) -> Vector2:
	if not _orbit or picking or _earth_mode == 2: return super.pick(screen)
	var o := _cam.project_ray_origin(screen)
	var d := _cam.project_ray_normal(screen)
	var b := o.dot(d)
	var c := o.length_squared() - 1.0
	var disc := b * b - c
	if disc < 0.0:
		return Vector2(NAN, NAN)
	var t := -b - sqrt(disc)
	# Placement and the rules chart always use the canonical game sphere.
	# Depth readout follows the displaced floor, particularly in tilted views.
	for j in 4:
		var geo := GeoMath.to_lat_lon(o+d*t)
		var radius := Orbit.surface_radius(geo.x,geo.y,_earth_mode,_dist)
		var hit := disc + radius*radius - 1.
		if hit < .00001: break
		t = -b - sqrt(hit)
	return GeoMath.to_lat_lon(o + d*t)

func _exit_tree() -> void:
	if _navigation: _navigation.cancel()

func _notification(what: int) -> void:
	if _navigation and (what == NOTIFICATION_WM_WINDOW_FOCUS_OUT or what == NOTIFICATION_APPLICATION_FOCUS_OUT):
		_navigation.cancel()

func _input(event: InputEvent) -> void:
	# Keep both ends of a gesture in the same input phase. Otherwise the GUI
	# can retain a pressed button when a drag finishes over the sidebar.
	if _orbit and event is InputEventMouse and _dialog and _navigation.handle(self,event):
		get_viewport().set_input_as_handled()

func _unhandled_input(event: InputEvent) -> void:
	if not _orbit:
		super._unhandled_input(event)
		return
	if has_node("CampaignDesk") or has_node("Ending"): return
	# Orbital mouse gestures run in _input. Do not feed a release over a
	# control to the classic camera a second time.
	if event is InputEventMouse:
		if picking and not _dialog.visible:
			if event is InputEventMouseMotion:
				_hover_site(event.position)
			elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
				get_viewport().set_input_as_handled()
				cancel_new_base()
		return
	if not _dialog.visible and event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_O:
			_set_earth_mode((_earth_mode + 1) % 3)
		elif event.keycode == KEY_T and not picking:
			_toggle_tilt()
		elif event.keycode == KEY_L and not picking:
			_show_places = not _show_places
		else:
			super._unhandled_input(event)
			return
		get_viewport().set_input_as_handled()
		return
	super._unhandled_input(event)

func _move_camera(delta: float) -> void:
	if _orbit:
		if has_node("Ending") or _dialog.visible or _leaving:
			_navigation.cancel()
			return
		_navigation.advance(self, delta)
		if Input.get_axis("ui_left","ui_right") or Input.get_axis("ui_down","ui_up"):
			_navigation.cancel()
	super._move_camera(delta)

func _desk(which: String) -> void:
	if _orbit: _navigation.cancel()
	super._desk(which)

func _set_sun(direction: Vector3) -> void:
	if _orbit:
		_orbit.update(state.clock.seconds, direction, _earth_mode, _cam)
	else:
		super._set_sun(direction)

func _marker_radius() -> float:
	return maxf(16.,20.*get_viewport().get_visible_rect().size.y/1080.) if _orbit else super._marker_radius()

func _marker_visible(node: Node3D) -> bool:
	return node.visible if _orbit else super._marker_visible(node)

func _mark(kind: String, id: int, text: String, lat: float, lon: float, seen: Dictionary) -> void:
	if not _orbit:
		super._mark(kind,id,text,lat,lon,seen)
		return
	var key := "%s:%d" % [kind, id]
	seen[key] = true
	var node: Node3D = _marks.get(key)
	if node == null:
		node = Node3D.new()
		add_child(node)
		_marks[key] = node
	var v := GeoMath.to_vector(lat, lon)
	node.position = v * Orbit.surface_radius(lat,lon,_earth_mode,_dist)
	node.visible = v.dot(_cam.get_camera_transform().origin) > 1.0
	node.set_meta("caption",text)

func _begin_new_base() -> void:
	if _orbit:
		_navigation.cancel()
		if _tilted: _toggle_tilt()
	super._begin_new_base()

func _hover_site(screen: Vector2) -> void:
	if _orbit and not _navigation.on_map(self,screen):
		if _site_mark: _site_mark.visible = false
		return
	super._hover_site(screen)

func _mark_site(lat: float, lon: float, ok: bool) -> void:
	if not _orbit:
		super._mark_site(lat,lon,ok)
		return
	if _site_mark == null:
		_site_mark = Node3D.new()
		add_child(_site_mark)
	_site_mark.position = GeoMath.to_vector(lat,lon)
	_site_mark.visible = true
	_site_ok = ok
