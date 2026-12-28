extends SceneTree
## Matching offscreen exposures. Use --previous for an older renderer without terrain streaming.
const State := preload("res://geoscape/geo_state.gd")
const VIEWS := [
	["andes", -33.6, -70.16, 1.095, 16., 1, 66.],
	["tonga", -19.9, -173.75, 1.115, 0., 1, 66.],
	["bahamas", 24., -77., 1.104, 16., 0, 0.],
	["tokyo", 35.45, 139.65, 1.07, 1.7, 0, 66.],
	["nyc", 40.55, -74., 1.07, 2., 0, 66.],
	["london", 51.45, -.10, 1.073, 23., 0, 66.],
	["cloudbanks", -29., 32., 1.48, 8.4, 0, 66.],
	["day", 7., 22., 3.36, 9., 0, 0.],
	["arctic", 76., 13., 1.12, 10., 1, 0.],
	["dateline", -18.2, 180., 1.105, 0., 1, 0.],
	["fjord", 61.1, 6.96, 1.093, 9., 1, 66.],
	["honolulu", 20.93, -157.84, 1.1, 22., 1, 66.],
]
var faults := 0

func _initialize() -> void:
	run.call_deferred()

func run() -> void:
	var args := OS.get_cmdline_user_args()
	var old := "--previous" in args
	var quick := "--quick" in args
	var folder := ProjectSettings.globalize_path("res://../cache/fidelity/earth/review/").path_join("prior" if old else "planet")
	if quick: folder = folder.path_join("quick")
	DirAccess.make_dir_recursive_absolute(folder)
	var v := SubViewport.new()
	v.own_world_3d = true
	v.size = Vector2i(1600,900) if quick else Vector2i(3840,2160)
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(v)
	var state = State.new_game()
	Engine.set_meta("tftd_geo_state",state)
	var g = load("res://geoscape/geoscape.tscn").instantiate()
	v.add_child(g)
	g._music.process_mode = Node.PROCESS_MODE_DISABLED
	state.clock.paused = true
	if g._orbit == null:
		push_error("Planet unavailable")
		quit(1)
		return
	for view in VIEWS:
		var tag: String = view[0]
		if "--only" in args and not tag in args: continue
		g._dist = view[3]
		g._look_at(view[1],view[2])
		g._set_earth_mode(view[5])
		g._tilted = view[6]>0.
		if not old: g._tilt_angle = view[6]
		g._cam.near = .001
		g._place_camera()
		state.clock.seconds = 83*86400 + roundi(view[4]*3600.)
		for i in 6: await process_frame
		if not old and g._orbit.has_method("terrain_ready") and view[3]<1.5:
			var wait := Time.get_ticks_msec()
			while not g._orbit.terrain_ready() and Time.get_ticks_msec()-wait<10000:
				await process_frame
			if not g._orbit.terrain_ready():
				push_error("Unsettled terrain "+tag)
				faults += 1
			print("PLANET settled ",tag," ",Time.get_ticks_msec()-wait,"ms")
			for i in 12: await process_frame
		await RenderingServer.frame_post_draw
		var im := v.get_texture().get_image()
		var path := folder.path_join(tag+".png")
		if im==null or im.get_size()!=v.size or im.save_png(path)!=OK:
			push_error(path)
			faults += 1
			continue
		var lit := 0
		for y in range(25,v.size.y,40):
			for x in range(25,int(v.size.x*.8),40):
				if im.get_pixel(x,y).get_luminance()>.08: lit+=1
		print("PLANET ",tag," ",v.size," lit=",lit)
		if lit < 10:
			push_error("Dark view "+path)
			faults+=1
	g._music.queue_free()
	v.queue_free()
	for i in 5: await process_frame
	print("PLANET review FAILS=",faults)
	quit(1 if faults else 0)
