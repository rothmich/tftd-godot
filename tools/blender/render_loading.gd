extends SceneTree
func _initialize():run.call_deferred()
func run():
	# Render the whole rotation at double the old linear resolution.
	root.mode=Window.MODE_WINDOWED # not the player's saved fullscreen or maximised window: its own size
	root.size=Vector2i(1152,1344)
	root.set_flag(Window.FLAG_NO_FOCUS,true) # rendered off to the side: never takes the player's keyboard or mouse
	root.msaa_3d=Viewport.MSAA_4X
	var world=Node3D.new()
	root.add_child(world)
	var env=WorldEnvironment.new()
	env.environment=Environment.new()
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color("06121e")
	env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color=Color("c5e3ff")
	env.environment.ambient_light_energy=.36
	env.environment.ssao_enabled=true
	world.add_child(env)
	var map=TftdMapNode.new()
	world.add_child(map)
	map.visible=false
	map.load_map_block(preload("res://basescape/ui_kit.gd").root(),PackedStringArray(["BLANKS","SAND","WEEDS","CORAL","ROCKS"]),"CORAL00",1)
	var key=DirectionalLight3D.new()
	key.rotation_degrees=Vector3(-33,-30,0)
	key.light_energy=1.25
	key.shadow_enabled=true
	world.add_child(key)
	var rim=DirectionalLight3D.new()
	rim.rotation_degrees=Vector3(-27,190,0)
	rim.light_color=Color("78e5ff")
	rim.light_energy=1.85
	world.add_child(rim)
	var cam=Camera3D.new()
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=3.15
	world.add_child(cam)
	var sample=false
	var specs=[["TDXCOM_0",2.94,1.12],["TDXCOM_2F",2.94,1.12],["LOBSTER",3.2,1.14],["GILLMAN",2.78,1.02],["AQUA",2.4,.84],["TASOTHS",3.3,1.17],["TENTAC",2.92,1.12],["HALLUCIN",4.95,1.32],["XARQUID",5.0,1.15],["TANK01",5.15,1.08]]
	for spec in specs:
		var actor=spec[0]
		if "--sws" in OS.get_cmdline_user_args() and actor!="TANK01":continue
		var unit=map.create_unit(actor,Vector3i.ZERO,4)
		unit.set_meta("no_idle",true) # standing still: no breath or sway, so the turn loops without a jump
		world.add_child(unit)
		unit.position=Vector3.ZERO
		cam.size=spec[1]
		var target=Vector3(0,spec[2],0)
		var frames=[]
		for j in range(-5,3 if sample else 144):
			var a=.54+maxi(j,0)*TAU/(4. if sample else 144.)
			cam.look_at_from_position(target+Vector3(sin(a),.18,cos(a))*6.,target)
			await RenderingServer.frame_post_draw
			if j>=0:
				var im=root.get_texture().get_image()
				frames.append(im.save_jpg_to_buffer(.96))
		unit.free()
		if not sample:
			var data=Resource.new()
			data.set_meta("frames",frames)
			print(actor," ",ResourceSaver.save(data,"res://loading/"+actor+".res"))
	world.free()
	quit()
