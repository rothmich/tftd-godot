extends SceneTree
const State := preload("res://geoscape/geo_state.gd")
const Strategy := preload("res://geoscape/alien_strategy.gd")
## Run windowed to see a shield-assisted kill. Use -- --breach to test skipping into base defence.

func _initialize():
	run.call_deferred()

func run():
	var s = State.new_campaign()
	s.place_first_base(38,332)
	var b = s.bases[0]
	b.name = "Atlantis"
	s.strategy.seed = 124
	var u = {"type":"Dreadnought","damage":0}
	var rng := RandomNumberGenerator.new()
	rng.seed = 212
	var guns = ["Torpedo Defences","Gauss Defences","Sonic Defences","PWT Defences","Bombardment Shield"]
	var cells = [[1,2],[4,2],[2,4],[3,4],[4,1]]
	for i in guns.size():
		b.fac.append({"type":guns[i],"x":cells[i][0],"y":cells[i][1],"days":2})
	var r = Strategy.base_salvo(b,u,rng)
	assert(r.shots.is_empty() and not r.destroyed)
	for i in 4:b.fac[-5+i].days=0
	r = Strategy.base_salvo(b,u,rng)
	assert(r.shots.size()==4 and not r.shield)
	b.fac[-1].days=0
	var m=Strategy.plan(s,Strategy.RETALIATION,"USA",0)
	m.base_id=b.id
	Strategy.launch(s,m,0)
	var events=[]
	Strategy.complete(s,s.usos.back(),m,1,events)
	r=events.front()
	assert(r.shield and r.shots.size() == 5 and r.destroyed and s.score == 1400)
	assert(r.shots.back().volley == 1 and r.shots.back().remaining == 0)
	assert(s.strategy.countries.USA.xcom == 1400)
	assert(s.find(s.missions,m.id).is_empty())
	assert(s.sites.any(func(site):return site.kind=="defense") != r.destroyed)
	# Repeat with a damaged attacker, then an undefended base.
	u.damage = 3399
	rng.seed = 0
	var damaged = Strategy.base_salvo(b,u,rng)
	assert(damaged.initial == 3399 and damaged.destroyed and damaged.shots.size() < 8)
	var lost = State.new_campaign()
	lost.place_first_base(38,332)
	var wave = Strategy.plan(lost,Strategy.RETALIATION,"USA",0)
	wave.base_id = lost.bases[0].id
	Strategy.launch(lost,wave,0)
	var breach = []
	Strategy.complete(lost,lost.usos.back(),wave,1,breach)
	assert(breach.front().shots.is_empty() and not breach.front().destroyed)
	assert(lost.sites.back().kind == "defense" and lost.score == 0)
	assert(lost.defense_mission(lost.sites.back()).squad == 8)
	var skip := "--breach" in OS.get_cmdline_user_args()
	if skip:
		s = lost
		events = breach
	print("DEFENCES PASS")
	if "--rules-only" in OS.get_cmdline_user_args():
		quit()
		return
	Engine.set_meta("tftd_geo_state",s)
	var geo=load("res://geoscape/geoscape.tscn").instantiate()
	root.add_child(geo)
	await process_frame
	s.clock.paused=false
	var bus := AudioServer.get_bus_index("Campaign Music")
	assert(bus >= 0)
	var effects := AudioServer.get_bus_effect_count(bus)
	var level := AudioServer.get_bus_volume_db(bus)
	geo.news(events)
	assert(AudioServer.get_bus_effect_count(bus) == effects + 1)
	var raid=geo.get_node("BaseRaid")
	var frozen=s.clock.seconds
	var landed := false
	var min_y := INF
	if skip:
		await process_frame
		var key := InputEventKey.new()
		key.keycode = KEY_ESCAPE
		key.pressed = true
		raid._input(key)
	while is_instance_valid(raid) and raid.is_inside_tree():
		# Sample after both physics and the frame presentation update.
		await create_timer(0.0).timeout
		assert(s.clock.seconds==frozen)
		if is_instance_valid(raid) and raid.is_inside_tree() and raid.sinking and raid.wreck.contacts > 0:
			landed = true
			for body in raid.wreck.pieces:
				for mesh in body.get_children():
					if mesh is MeshInstance3D:
						var box: AABB = mesh.global_transform * mesh.get_aabb()
						min_y = minf(min_y, box.position.y)
			if Engine.get_process_frames() % 30 == 0:
				print("Wreck ",raid.wreck.age," pieces ",raid.wreck.pieces.size()," contacts ",raid.wreck.contacts," min y ",min_y," settled ",raid.settled_time)
	if not skip:
		assert(landed and min_y >= -.061)
	await process_frame
	assert(geo._dialog.visible)
	assert(geo._dialog_actions.size() == (3 if skip else 2))
	assert(geo.process_mode != Node.PROCESS_MODE_DISABLED)
	assert(AudioServer.get_bus_effect_count(bus) == effects)
	assert(is_equal_approx(AudioServer.get_bus_volume_db(bus), level))
	print("CINEMATIC AND AUDIO PASS")
	# Let the Geoscape's window-open chime finish before terminating the test.
	if root.has_node("GeoMusic"):
		root.get_node("GeoMusic").stop()
	await create_timer(1.25).timeout
	geo.queue_free()
	Engine.remove_meta("tftd_geo_state")
	await process_frame
	await process_frame
	quit()
