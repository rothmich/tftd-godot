extends SceneTree
## Headless regression checks for planet layers, host integration and chart rules.
const Orbit := preload("res://geoscape/orbit.gd")
const MathGeo := preload("res://geoscape/geo_math.gd")
const Game := preload("res://geoscape/geo_state.gd")
const SCENE := preload("res://geoscape/geoscape.tscn")
var faults := 0
var total := 0

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, what: String) -> void:
	total += 1
	if not ok:
		faults += 1
		push_error(what)

func frames(n := 2) -> void:
	for i in n: await process_frame

func run() -> void:
	var original := OS.get_environment("TFTD_ORBIT")
	var vs := root.size
	AudioServer.set_bus_mute(0,true)
	OS.unset_environment("TFTD_ORBIT")
	check(not Orbit.read_maps("user://absent-earth-maps/"),"missing maps must select the basic renderer")
	var state = Game.new_game()
	Engine.set_meta("tftd_geo_state",state)
	var scene = SCENE.instantiate()
	root.add_child(scene)
	state.clock.paused = true
	await frames()
	if not scene._orbit:
		push_error("Missing orbital layer. Build the local Earth pack first.")
		quit(1)
		return
	check(scene._globe.mesh.radial_segments >= 1024,"displaced mesh")
	for layer in ["day_tex","relief_tex","height_tex","clouds_tex","lights_tex"]:
		var tex: Texture2D = scene._globe_mat.get_shader_parameter(layer)
		check(tex != null and tex.get_width() >= 8192 and tex.get_height()*2 == tex.get_width(),layer)
	check(Orbit.metres(27.9881,86.925) > 6000., "Everest orientation")
	check(Orbit.metres(11.35,142.2) < -9000., "Mariana Trench orientation")
	if FileAccess.file_exists(ProjectSettings.globalize_path(Orbit.DIRECTORY+"regions/pack.json")) and OS.get_environment("TFTD_EARTH_8K") != "1":
		check(Orbit._local_heights.size()==7200*7200, "regional heights")
		for layer in ["region_height","region_slope"]:
			var detail: Texture2D = scene._globe_mat.get_shader_parameter(layer)
			check(detail and detail.get_width()==7200 and detail.get_height()==7200,layer)
		check(Orbit.metres(19.75,-66.5)<-5000.,"Puerto Rico trench depth")
		check(Orbit.metres(24.,-41.)<-1000.,"Atlantic ridge elevation")
		for corner in Orbit.REGIONS:
			check(Orbit.metres(corner.y-7.,corner.x)==Orbit.metres(corner.y-7.,corner.x,0.),"regional edge fades")
	check(Orbit.metres(-23.,180.) == Orbit.metres(-23.,-180.),"dateline wraps")
	check(Orbit.metres(0.,-30.) > Orbit.metres(0.,-150.),"ridge rises above abyss")
	check(Orbit.surface_radius(11.35,142.2,1) < .984,"seabed displacement")
	check(Orbit.surface_radius(11.35,142.2,0) == 1.,"sea level in orbit")
	check(Orbit.surface_radius(27.9881,86.925,0) > 1.008,"mountain displacement")
	check(Orbit.surface_radius(27.9881,86.925,2) == 1.,"rules sphere")
	state.clock.seconds = 82*86400 + 12*3600
	await frames()
	var noon: Vector3 = scene._globe_mat.get_shader_parameter("sun_dir")
	check(noon.z > .99, "equinox noon")
	state.clock.seconds += 43200
	await frames()
	check(scene._globe_mat.get_shader_parameter("sun_dir").z < -.99,"midnight")
	var drift: float = scene._globe_mat.get_shader_parameter("drift")
	await frames(4)
	check(drift == scene._globe_mat.get_shader_parameter("drift"),"weather paused")
	state.clock.seconds += 3600
	await frames()
	check(drift != scene._globe_mat.get_shader_parameter("drift"),"weather follows campaign")
	var strip = scene._orbit_panel
	check(strip.visible and not scene._panel.visible,"orbital panel only")
	for size in [Vector2i(1280,720),Vector2i(3840,2160),Vector2i(1024,768)]:
		root.size = size
		await frames(3)
		var rect: Rect2 = strip.get_global_rect()
		check(absf(rect.size.x-size.y*.32)<1. and absf(rect.end.x-size.x)<1.,"panel width %s" % size)
		for button in strip._all_buttons:
			check(rect.grow(1.).encloses(button.get_global_rect()),"clipped button "+button.text)
	strip._mode_buttons[1].pressed.emit()
	await frames()
	check(scene._earth_mode == 1 and scene._globe_mat.get_shader_parameter("layer") == 1,"seabed button")
	var previous: float = scene._dist
	strip._tilt_button.pressed.emit()
	await frames()
	check(scene._tilted and scene._dist <= 1.63,"tilt button")
	strip._tilt_button.pressed.emit()
	check(not scene._tilted and is_equal_approx(scene._dist,previous),"tilt returns to original range")
	strip._mode_buttons[2].pressed.emit()
	await frames()
	check(scene._earth_mode == 2,"chart button")
	scene._look_at(35.,320.)
	var point: Vector2 = scene._cam.unproject_position(MathGeo.to_vector(35.,320.))
	var hit: Vector2 = scene.pick(point)
	check(hit.distance_to(Vector2(35.,320.))<.02,"chart unprojection")
	check(scene.site_refused(23.,12.)!="" and scene.site_refused(35.,320.)=="","original placement mask")
	var seen := {}
	scene._mark("base",999,"Far", -35.,140.,seen)
	check(not scene._marks["base:999"].visible,"far-side marker culled")
	scene._mark("base",999,"Near",35.,320.,seen)
	check(scene._marks["base:999"].visible,"near-side marker visible")
	strip._speed_buttons[2].pressed.emit()
	check(not state.clock.paused and state.clock.speed == 2,"speed button")
	strip._pause_button.pressed.emit()
	check(state.clock.paused,"pause button")
	scene._begin_new_base()
	await frames()
	check(strip._speed_buttons[0].disabled and not strip._mode_buttons[0].disabled,"placement controls")
	strip._mode_buttons[0].pressed.emit()
	check(scene._earth_mode==0 and scene.picking and state.clock.paused,"inspect during placement")
	scene._end_new_base()
	scene.queue_free()
	await frames()
	OS.set_environment("TFTD_ORBIT", "0")
	scene = SCENE.instantiate()
	root.add_child(scene)
	await frames()
	check(scene._orbit == null and scene._panel.visible and scene._globe.mesh.radial_segments == 192,"classic fallback")
	check(scene._navigation == null and scene._orbit_panel == null,"no orbital camera or controls when disabled")
	scene._zoom(.001)
	check(is_equal_approx(scene._dist,1.35),"classic minimum distance")
	scene._zoom(100.)
	check(is_equal_approx(scene._dist,6.),"classic maximum distance")
	check(scene._marker_radius()==22.,"classic click target")
	var toggle := InputEventKey.new()
	toggle.keycode = KEY_T
	toggle.pressed = true
	root.push_input(toggle,true)
	check(not scene._tilted and is_equal_approx(scene._dist,6.),"classic camera ignores tilt")
	scene.queue_free()
	root.size = vs
	OS.set_environment("TFTD_ORBIT", original)
	await frames()
	print("Earth ",total," checks FAILS=",faults)
	quit(1 if faults else 0)
