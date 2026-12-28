extends SceneTree
## Drive pointer events through the viewport, including GUI routing and mouse capture.
const Game := preload("res://geoscape/geo_state.gd")
const Geo := preload("res://geoscape/geo_math.gd")
const Scene := preload("res://geoscape/geoscape.tscn")
var globe
var failures := 0
var checks := 0

func _initialize() -> void:
	run.call_deferred()

func expect(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		print("FAIL: ",label)

func step(count := 2) -> void:
	for i in count: await process_frame

# Easing depends on elapsed time. A fixed frame count can under-run on a
# fast headless machine, leaving the globe just short of its target.
func settle_zoom() -> void:
	var deadline := Time.get_ticks_msec() + 2000
	while globe._navigation._target > 0. and Time.get_ticks_msec() < deadline:
		await process_frame
	await step()

func button(p: Vector2, index: int, down := true, amount := 1., shifted := false) -> void:
	var e := InputEventMouseButton.new()
	e.position = p
	e.global_position = p
	e.pressed = down
	e.shift_pressed = shifted
	e.button_index = index as MouseButton
	e.factor = amount
	if down and index == MOUSE_BUTTON_LEFT: e.button_mask = MOUSE_BUTTON_MASK_LEFT
	if down and index == MOUSE_BUTTON_MIDDLE: e.button_mask = MOUSE_BUTTON_MASK_MIDDLE
	if down and index == MOUSE_BUTTON_RIGHT: e.button_mask = MOUSE_BUTTON_MASK_RIGHT
	root.push_input(e,true)

func motion(p: Vector2, amount: Vector2, held := true, middle := false, right := false, shifted := false) -> void:
	var e := InputEventMouseMotion.new()
	e.position = p
	e.global_position = p
	e.relative = amount
	e.button_mask = (MOUSE_BUTTON_MASK_RIGHT if right else (MOUSE_BUTTON_MASK_MIDDLE if middle else MOUSE_BUTTON_MASK_LEFT)) if held else 0
	e.shift_pressed = shifted
	root.push_input(e,true)

func unit_at(p: Vector2) -> Vector3:
	var geo: Vector2 = globe.pick(p)
	if is_nan(geo.x): return Vector3.ZERO
	return Geo.to_vector(geo.x,geo.y)

func drift(a: Vector3, p: Vector2) -> float:
	var b := unit_at(p)
	if b == Vector3.ZERO or a == Vector3.ZERO: return 999.
	return rad_to_deg(a.angle_to(b))

func gesture(size: Vector2i, latitude: float, longitude: float, tilt: bool) -> void:
	root.size = size
	await step(3)
	globe._tilted = tilt
	globe._tilt_angle = 0.
	globe._dist = 1.69 if tilt else 3.15
	globe._look_at(latitude,longitude)
	globe._set_earth_mode(2)
	await step()
	var p := Vector2(size.x*.41,size.y*.54)
	var held := unit_at(p)
	var move := Vector2(size.y*.095,size.y*.045)
	var p2 := p+move
	button(p,MOUSE_BUTTON_LEFT)
	motion(p+Vector2(1.,1.),Vector2(1.,1.))
	expect(absf(globe._pitch-latitude)<.0001,"tiny motion should not spin globe")
	motion(p2,move-Vector2.ONE)
	button(p2,MOUSE_BUTTON_LEFT,false)
	var error := drift(held,p2)
	expect(error < .10, "drag anchor drift %.4f degrees" % error)
	var original: float = globe._dist
	var here := unit_at(p2)
	button(p2,MOUSE_BUTTON_WHEEL_UP)
	await settle_zoom()
	var zoom_error := drift(here,p2)
	print("MOUSE ",size," pitch=",latitude," tilt=",tilt," drag_deg=",error," zoom_deg=",zoom_error," range=",globe._dist)
	expect(globe._dist < original and zoom_error < .10, "wheel zoom under pointer")
	button(p2,MOUSE_BUTTON_WHEEL_DOWN)
	await settle_zoom()
	expect(absf(globe._dist-original)<.002 and drift(here,p2)<.12, "inverse wheel steps")
	var edge := Vector2(size.x-12.,size.y*.45)
	button(edge,MOUSE_BUTTON_WHEEL_UP)
	await step(18)
	expect(absf(globe._dist-original)<.002, "sidebar owns wheel")
	button(p,MOUSE_BUTTON_LEFT)
	motion(p+move,move)
	button(edge,MOUSE_BUTTON_LEFT,false)
	var idle := Vector2(globe._yaw,globe._pitch)
	motion(p,-move,false)
	expect(idle.is_equal_approx(Vector2(globe._yaw,globe._pitch)), "drag released over sidebar")

func boundaries() -> void:
	globe._tilted = false
	globe._dist = 1.25
	globe._look_at(11.35,142.2)
	globe._set_earth_mode(1)
	await step()
	var p := Vector2(786.,540.)
	var location := unit_at(p)
	button(p,MOUSE_BUTTON_WHEEL_UP,true,.5)
	await settle_zoom()
	expect(absf(globe._dist-(1.+.25*sqrt(.82)))<.0002,"high-resolution wheel")
	expect(drift(location,p)<.10,"keep displaced seabed under cursor")
	for i in 30: button(p,MOUSE_BUTTON_WHEEL_UP)
	await settle_zoom()
	expect(is_equal_approx(globe._dist,1.07),"closest zoom")
	for i in 30: button(p,MOUSE_BUTTON_WHEEL_DOWN)
	await settle_zoom()
	expect(is_equal_approx(globe._dist,7.25),"farthest zoom")
	var sky := Vector2(100.,150.)
	var yaw: float = globe._yaw
	button(sky,MOUSE_BUTTON_MIDDLE)
	motion(sky+Vector2(60.,0.),Vector2(60.,0.),true,true)
	expect(not is_equal_approx(yaw,globe._yaw),"middle drag starts over space")
	globe.notification(MainLoop.NOTIFICATION_APPLICATION_FOCUS_OUT)
	yaw = globe._yaw
	motion(sky,Vector2(-60.,0.),true,true)
	button(sky,MOUSE_BUTTON_MIDDLE,false)
	expect(is_equal_approx(yaw,globe._yaw),"focus loss releases pointer")
	globe._dist = 1.07
	globe._set_earth_mode(2)
	globe._look_at(28.,86.9)
	button(p,MOUSE_BUTTON_RIGHT)
	motion(p-Vector2(0.,522.),Vector2(0.,-522.),true,false,true)
	button(p-Vector2(0.,522.),MOUSE_BUTTON_RIGHT,false)
	expect(globe._tilt_angle==78. and globe._cam.near<.003,"full grazing tilt and near plane")
	globe._toggle_tilt()
	expect(not globe._tilted and is_equal_approx(globe._dist,1.07),"exit manual tilt at the same range")
	globe._dist = 1.16
	globe._look_at(24.,-73.)
	var original_pin := unit_at(p)
	button(p,MOUSE_BUTTON_RIGHT)
	for i in range(1,7):
		var drag := p-Vector2(0.,i*30.)
		motion(drag,Vector2(0.,-30.),true,false,true)
		button(drag,MOUSE_BUTTON_WHEEL_DOWN,true,.13)
	button(p-Vector2(0.,180.),MOUSE_BUTTON_RIGHT,false)
	await step(24)
	expect(drift(original_pin,p)<.08,"scroll while tilting preserves the pivot")
	globe._toggle_tilt()
	globe._dist = 2.25
	globe._set_earth_mode(2)
	globe._look_at(35.,320.)
	p = Vector2(786.,540.)
	var grabbed := unit_at(p)
	button(p,MOUSE_BUTTON_RIGHT)
	motion(p+Vector2(0.,-36.),Vector2(0.,-36.),true,false,true)
	expect(globe._tilted and globe._tilt_angle > 0.0,"right drag tilts the camera")
	button(p+Vector2(0.,-36.),MOUSE_BUTTON_RIGHT,false)
	expect(drift(grabbed,p)<.05,"tilt pivots about original surface point")
	var right_tilt: float = globe._tilt_angle
	button(p,MOUSE_BUTTON_RIGHT)
	motion(p+Vector2(0.,36.),Vector2(0.,36.),true,false,true)
	expect(globe._tilt_angle < right_tilt,"reverse right drag lowers tilt smoothly")
	button(p+Vector2(0.,36.),MOUSE_BUTTON_RIGHT,false)
	globe._tilted = false
	globe._tilt_angle = 0.
	globe._place_camera()
	var start_angle: float = globe._tilt_angle
	button(p,MOUSE_BUTTON_LEFT,true,1.,true)
	motion(p+Vector2(0.,-30.),Vector2(0.,-30.),true,false,false,true)
	expect(globe._tilted and globe._tilt_angle > start_angle,"Shift+left drag changes tilt")
	button(p+Vector2(0.,-30.),MOUSE_BUTTON_LEFT,false,1.,true)
	var held_angle: float = globe._tilt_angle
	button(p,MOUSE_BUTTON_LEFT,true)
	motion(p+Vector2(0.,-30.),Vector2(0.,-30.))
	button(p+Vector2(0.,-30.),MOUSE_BUTTON_LEFT,false)
	expect(is_equal_approx(globe._tilt_angle,held_angle),"ordinary left drag remains orbit")
	globe._tilted = false
	globe._tilt_angle = 0.
	globe._place_camera()
	globe._begin_new_base()
	await step()
	p = globe._cam.unproject_position(Geo.to_vector(35.,320.))
	var move := Vector2(40.,-12.)
	button(p,MOUSE_BUTTON_LEFT)
	motion(p+move,move)
	button(p+move,MOUSE_BUTTON_LEFT,false)
	expect(not globe._dialog.visible and globe.picking,"drag avoids placing a base")
	button(p+move,MOUSE_BUTTON_LEFT)
	motion(p+move+Vector2.ONE,Vector2.ONE)
	button(p+move+Vector2.ONE,MOUSE_BUTTON_LEFT,false)
	expect(globe._dialog.visible and globe._dialog.button_ids().size() == 2,"click selects sea site")
	button(p+move,MOUSE_BUTTON_RIGHT)
	expect(globe._dialog.visible and globe.picking,"modal keeps right button from cancelling placement")
	button(p,MOUSE_BUTTON_WHEEL_UP)
	await step(24)
	expect(is_equal_approx(globe._dist,2.25),"modal blocks wheel")
	if globe._dialog.visible: globe._on_dialog(globe._dialog.button_ids().back())
	button(p+move,MOUSE_BUTTON_RIGHT)
	expect(not globe.picking and not globe._tilted,"right click cancels placement without tilting")

func run() -> void:
	AudioServer.set_bus_mute(0,true)
	var state = Game.new_game()
	Engine.set_meta("tftd_geo_state",state)
	globe = Scene.instantiate()
	root.add_child(globe)
	state.clock.paused = true
	await step(3)
	await gesture(Vector2i(1280,720),20.,-28.,false)
	await gesture(Vector2i(3840,2160),20.,179.,false)
	await gesture(Vector2i(1920,1080),57.,5.,true)
	await boundaries()
	globe._music.stop()
	globe._music.queue_free()
	globe.queue_free()
	await step(3)
	print("Mouse ",checks," checks FAILS=",failures)
	quit(1 if failures else 0)
