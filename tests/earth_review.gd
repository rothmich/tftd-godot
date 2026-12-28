extends SceneTree
## Offscreen, fixed-view Geoscape captures. Use --before on the previous checkout.
const State := preload("res://geoscape/geo_state.gd")
var folder := ProjectSettings.globalize_path("res://../cache/fidelity/earth/review/")
var vp: SubViewport
var geo
var before := false
var faults := 0
var quick := false

func _initialize() -> void:
	run.call_deferred()

func capture(tag: String, lat: float, lon: float, distance: float, hour: float, mode := 0) -> void:
	geo.state.clock.seconds = 83 * 86400 + roundi(hour * 3600)
	geo._dist = distance
	geo._look_at(lat, lon)
	if not before:
		geo._set_earth_mode(mode)
		geo._tilted = tag.begins_with("tilt")
		geo._place_camera()
	# Match the revised camera offset when rendering the previous build so
	# the terrain slider compares identical rays even at inspection distance.
	if "--baseline" in OS.get_cmdline_user_args() and not geo._tilted:
		geo._cam.h_offset = .32*(distance-1.+smoothstep(1.75,3.10,distance))*tan(deg_to_rad(geo._cam.fov)*.5)
	for i in 8: await process_frame
	var im := vp.get_texture().get_image()
	var path := folder.path_join(("before-" if before else ("quick-" if quick else "")) + tag + ".png")
	if im == null or im.get_size() != vp.size or im.save_png(path) != OK:
		faults += 1
		push_error(path)
		return
	var bright := 0
	for x in range(100, vp.size.x * 3 / 4, 50):
		for y in range(100, vp.size.y - 100, 50):
			if im.get_pixel(x, y).get_luminance() > .09: bright += 1
	if bright < 12:
		faults += 1
		push_error("blank " + path)
	print("GEOVIEW ", tag, "  ", vp.size, " lit=", bright)

func pointer(at: Vector2, key: MouseButton, down := true, amount := 1.) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = key
	event.pressed = down
	event.position = at
	event.global_position = at
	event.factor = amount
	if down and key == MOUSE_BUTTON_LEFT: event.button_mask = MOUSE_BUTTON_MASK_LEFT
	if down and key == MOUSE_BUTTON_RIGHT: event.button_mask = MOUSE_BUTTON_MASK_RIGHT
	vp.push_input(event,true)

func planet_motion() -> void:
	# Tokyo Bay to the offshore trench. The globe sees the same fractional
	# wheel and pointer events as a user, including ordinary pointer capture.
	geo._dist = 3.22
	geo._look_at(35.55,139.75)
	geo.state.clock.seconds = 84*86400 + 2*3600
	var output := folder.path_join("planet/motion")
	DirAccess.make_dir_recursive_absolute(output)
	var overlay := CanvasLayer.new()
	overlay.layer = 10
	vp.add_child(overlay)
	var cursor := Control.new()
	cursor.mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay.add_child(cursor)
	cursor.draw.connect(func():
		var ink := Color("5effd9") if cursor.get_meta("held",false) else Color.WHITE
		cursor.draw_arc(Vector2.ZERO,9.,0.,TAU,36,Color("001522"),4.,true)
		cursor.draw_arc(Vector2.ZERO,9.,0.,TAU,36,ink,1.6,true)
		cursor.draw_circle(Vector2.ZERO,1.7,ink,true,-1.,true))
	for i in 12: await process_frame
	var center: Vector2 = geo._cam.unproject_position(preload("res://geoscape/geo_math.gd").to_vector(35.55,139.75))
	var last := center
	var peak := 0.
	var closest := 5.
	for frame in 420:
		# Smooth wheel motion, then a right-drag to a low viewing angle.
		var a := smoothstep(18.,126.,float(frame))
		var b := smoothstep(18.,126.,float(frame-1))
		if a>b: pointer(center,MOUSE_BUTTON_WHEEL_UP,true,(a-b)*18.)
		var at := center
		var held := MOUSE_BUTTON_NONE
		if frame == 151: pointer(center,MOUSE_BUTTON_RIGHT)
		if frame>=151 and frame<=212:
			at.y -= 353.*smoothstep(151.,212.,float(frame))
			held = MOUSE_BUTTON_RIGHT
		if frame == 213: pointer(last,MOUSE_BUTTON_RIGHT,false)
		if frame>=213 and frame<=245:
			at.y -= 353.*(1.-smoothstep(213.,245.,float(frame)))
		if frame == 240: geo._orbit_panel._mode_buttons[1].pressed.emit()
		if frame == 255: pointer(center,MOUSE_BUTTON_LEFT)
		if frame>=255 and frame<=307:
			at += Vector2(-451.,-20.)*smoothstep(255.,307.,float(frame))
			held = MOUSE_BUTTON_LEFT
		if frame == 308: pointer(last,MOUSE_BUTTON_LEFT,false)
		if frame>=308 and frame<=330:
			at += Vector2(-451.,-20.)*(1.-smoothstep(308.,330.,float(frame)))
		if frame == 332: pointer(center,MOUSE_BUTTON_RIGHT)
		if frame>=332 and frame<=373:
			at.y += 359.*smoothstep(332.,373.,float(frame))
			held = MOUSE_BUTTON_RIGHT
		if frame == 374: pointer(last,MOUSE_BUTTON_RIGHT,false)
		if frame>=374: at.y += 359.*(1.-smoothstep(374.,395.,float(frame)))
		if frame>365:
			var step := smoothstep(365.,410.,float(frame))-smoothstep(365.,410.,float(frame-1))
			if step>0.: pointer(at,MOUSE_BUTTON_WHEEL_DOWN,true,step*6.)
		if at!=last:
			var motion := InputEventMouseMotion.new()
			motion.position = at
			motion.global_position = at
			motion.relative = at-last
			if held==MOUSE_BUTTON_LEFT: motion.button_mask = MOUSE_BUTTON_MASK_LEFT
			if held==MOUSE_BUTTON_RIGHT: motion.button_mask = MOUSE_BUTTON_MASK_RIGHT
			vp.push_input(motion,true)
		last = at
		cursor.position = at
		cursor.set_meta("held",held!=MOUSE_BUTTON_NONE)
		cursor.queue_redraw()
		await process_frame
		await RenderingServer.frame_post_draw
		peak = maxf(peak,geo._tilt_angle)
		closest = minf(closest,geo._dist)
		if frame in [0,149,212,308,419]:
			print("PLANET motion ",frame," range=",geo._dist," angle=",geo._tilt_angle," lat=",geo._pitch," lon=",geo._yaw)
		var image := vp.get_texture().get_image()
		if image==null or image.save_jpg(output.path_join("%04d.jpg" % frame),.98)!=OK:
			faults += 1
			break
	if peak<63. or geo._tilted or closest>1.071 or geo._dist<1.18 or geo._dialog.visible or absf(geo._pitch-35.55)>3.:
		push_error("Zoom or tilt replay incomplete")
		faults += 1

func navigation() -> void:
	# Replay actual input events, with only a recording cursor added to the viewport.
	# At 30 fixed steps per second this yields an eleven-second silent clip.
	geo._dist = 3.22
	geo._look_at(11.35,142.2)
	geo.state.clock.seconds = 83*86400 + 3*3600
	var output := folder.path_join("motion")
	DirAccess.make_dir_recursive_absolute(output)
	var hud := CanvasLayer.new()
	hud.layer = 10
	vp.add_child(hud)
	var cursor := Control.new()
	cursor.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(cursor)
	cursor.draw.connect(func():
		var ink := Color("95fff3") if cursor.get_meta("held",false) else Color.WHITE
		cursor.draw_arc(Vector2.ZERO,10.,0.,TAU,32,Color("06111f"),4.,true)
		cursor.draw_arc(Vector2.ZERO,10.,0.,TAU,32,ink,1.6,true)
		cursor.draw_circle(Vector2.ZERO,2.,ink,true,-1.,true))
	for i in 8: await process_frame
	var here: Vector2 = geo._cam.unproject_position(preload("res://geoscape/geo_math.gd").to_vector(11.35,142.2))
	var last := here
	var closest := 4.
	for frame in 330:
		if frame == 35: geo._orbit_panel._mode_buttons[1].pressed.emit()
		if frame >= 52 and frame < 125 and (frame-52)%6 == 0:
			pointer(here,MOUSE_BUTTON_WHEEL_UP)
		if frame == 145: pointer(here,MOUSE_BUTTON_LEFT)
		if frame >= 146 and frame <= 195:
			var t := smoothstep(145.,195.,float(frame))
			var at := here+Vector2(255.*t,-126.*t)
			var motion := InputEventMouseMotion.new()
			motion.position = at
			motion.global_position = at
			motion.relative = at-last
			motion.button_mask = MOUSE_BUTTON_MASK_LEFT
			vp.push_input(motion,true)
			last = at
		if frame == 196: pointer(last,MOUSE_BUTTON_LEFT,false)
		if frame == 205 or frame == 257: geo._orbit_panel._tilt_button.pressed.emit()
		if frame >= 265 and frame < 314 and (frame-265)%4 == 0:
			pointer(last,MOUSE_BUTTON_WHEEL_DOWN)
		cursor.position = last
		cursor.set_meta("held",frame>=145 and frame<196)
		cursor.visible = frame<205 or frame>=258
		cursor.queue_redraw()
		await process_frame
		await RenderingServer.frame_post_draw
		closest = minf(closest,geo._dist)
		if frame in [0,144,196,241,329]:
			print("GEOVIEW motion ",frame," range=",geo._dist," lat=",geo._pitch," lon=",geo._yaw)
		var im := vp.get_texture().get_image()
		if im == null or im.save_jpg(output.path_join("%04d.jpg" % frame),.98) != OK:
			push_error("Cannot save navigation frame %d" % frame)
			faults += 1
			return
	if closest > 1.20 or geo._dist < 3. or geo._dialog.visible or absf(geo._yaw-142.2)<.1:
		push_error("Navigation did not complete")
		faults += 1

func measure_pan(mode: int, distance := 2.58) -> void:
	geo._tilted = false
	geo._dist = distance
	geo._set_earth_mode(mode)
	var lat := 24. if distance < 2. else 30.
	geo._look_at(lat,-42.)
	for i in 40: await process_frame
	var samples: Array[float] = []
	var start := Time.get_ticks_usec()
	for i in 120:
		geo._look_at(lat,-42.+i*(.025 if distance < 2. else .25))
		await process_frame
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		samples.append((now-start)/1000.)
		start = now
	samples.sort()
	print("GEOVIEW pan ",mode, " range=",distance," frames=120 p50_ms=",samples[59]," p95_ms=",samples[113])

func close() -> void:
	if is_instance_valid(geo._music):
		geo._music.stop()
		geo._music.queue_free()
	vp.queue_free()
	for i in 4: await process_frame
	print("Earth review FAILS=", faults)
	quit(1 if faults else 0)

func run() -> void:
	before = "--before" in OS.get_cmdline_user_args()
	quick = "--quick" in OS.get_cmdline_user_args()
	var detail := "--detail" in OS.get_cmdline_user_args()
	if detail:
		folder = folder.path_join("previous" if "--baseline" in OS.get_cmdline_user_args() else "close")
	if OS.get_environment("TFTD_EARTH_8K") == "1": folder = folder.path_join("fallback")
	DirAccess.make_dir_recursive_absolute(folder)
	AudioServer.set_bus_mute(0, true)
	vp = SubViewport.new()
	vp.own_world_3d = true
	vp.size = Vector2i(1600,900) if quick else Vector2i(3840,2160)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var campaign = State.new_game()
	Engine.set_meta("tftd_geo_state", campaign)
	geo = load("res://geoscape/geoscape.tscn").instantiate()
	var start := Time.get_ticks_msec()
	vp.add_child(geo)
	# Silent captures have no audio timeline. Stop the shared player before
	# it loads a track into the dummy mixer on the first process frame.
	geo._music.process_mode = Node.PROCESS_MODE_DISABLED
	campaign.clock.paused = true
	print("GEOVIEW build ms ", Time.get_ticks_msec() - start)
	if not before and geo._orbit:
		print("GEOVIEW texture width ",geo._globe_mat.get_shader_parameter("day_tex").get_width(), " segments ",geo._globe.mesh.radial_segments)
	if not before and (not geo.has_method("_set_earth_mode") or geo._orbit == null):
		push_error("orbital scene unavailable")
		quit(1)
		return
	if "--planet-demo" in OS.get_cmdline_user_args():
		await planet_motion()
		await close()
		return
	if "--navigation" in OS.get_cmdline_user_args():
		await navigation()
		await close()
		return
	if detail:
		# The archived build can still use this test rig below its old interactive zoom limit.
		await capture("trench",11.95,142.4,1.205,3.,1)
		await capture("tilt-peaks",27.75,86.,1.22,2.2,1)
		await capture("ridge",24.,-41.,1.25,14.,1)
		await capture("canyon",19.75,-66.5,1.21,15.,1)
		await capture("tilt-water",-32.,34.,1.65,9.3)
		await capture("clouds",22.,22.,2.96,11.)
		await capture("terminator",37.,20.,2.29,16.4)
		await capture("tilt-pacific",9.3,142.3,1.21,3.,1)
		await close()
		return
	if "--timings" in OS.get_cmdline_user_args():
		await capture("tilt-sunrise", 72., 18., 1.63, 22.8)
		await measure_pan(0)
		await measure_pan(1)
		await measure_pan(1,1.20)
		await close()
		return
	await capture("orbit", 13, 26, 3.24, 10.0)
	await capture("dusk", 37, 20, 2.29, 16.4)
	await capture("seabed", 26, -40, 2.35, 14.0, 1)
	if not before:
		await capture("tilt-himalaya", 27.3, 86.5, 1.35, 2.2, 1)
		await capture("tilt-atlantic", 23., -42., 1.52, 14., 1)
		await capture("tilt-dawn", 69.7, 18., 1.63, 22.8)
		await capture("tilt-trench", 10.5, 143., 1.41, 3., 1)
		await capture("tilt-sundown", 35., -2., 1.54, 18.18)
		await capture("tilt-glint", -32., 34., 1.65, 9.3)
		if not quick:
			geo._begin_new_base()
			await capture("placement",20.,-24.,3.4,12.)
			geo._end_new_base()
	if not quick:
		await capture("midnight", 39, -84, 1.92, 3.25)
		await capture("himalaya", 27, 85, 1.43, 2.2)
		await capture("mariana", 15, 144, 1.55, 3.0, 1)
		await capture("chart", 32, -25, 2.72, 16.0, 2)
		await capture("dateline", -24, 180, 2.6, 0.0)
		await capture("pole", 80, 32, 2.12, 10.0)
	await close()
