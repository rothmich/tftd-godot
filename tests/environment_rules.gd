extends SceneTree
func _initialize(): run.call_deferred()

func run():
	seed(142)
	for depth in [0,1]:
		var m=arena(depth,false)
		var target=Vector3i(6,7,0)
		for i in 8:
			var u=m.get_units()[i]
			var blocked=depth==0 and i<5
			print("weapon ",i," depth ",depth," snap ",m.can_shoot(u,false)," aim ",m.can_shoot(u,true))
			assert(m.weapon_blocked_on_land(u)==blocked)
			if blocked:
				assert(not m.can_shoot(u,false) and not m.can_shoot(u,true))
				assert(m.auto_shot_info(u).is_empty() and m.get_max_waypoints(u)==0)
				assert(not m.unit_auto_shot(u,target,true).fired)
				assert(not m.unit_fire(u,target,true,true).fired)
				assert(not m.unit_fire(u,target,false,true).fired)
				assert(not m.unit_launch(u,[target]).fired)
				assert(u.get_tu()==80)
			else:
				assert(m.can_shoot(u,true) or m.can_shoot(u,false))
		m.end_turn()
		m.end_turn()
		assert(m.get_active_faction()==0 and m.get_turn_number()==2)
		m.queue_free()
		await process_frame
	print("PASS surface, underwater and no-civilian turns")
	var map=arena(0,true)
	var ai=preload("res://scripts/alien_ai.gd").new()
	root.add_child(ai)
	ai.setup(map)
	var civilian=map.get_units()[0]
	var hostile=map.get_units()[1]
	map.end_turn()
	map.end_turn()
	assert(map.get_active_faction()==2 and map.can_see(civilian,hostile))
	var start=civilian.get_grid_pos()
	await ai.run_civilian_turn()
	assert(ai.snapshot().civilians.has(0))
	assert((civilian.get_grid_pos()-hostile.get_grid_pos()).length()>(start-hostile.get_grid_pos()).length())
	print("PASS civilian escaped ",start," -> ",civilian.get_grid_pos())
	check_civilian_sight()
	quit()

func check_civilian_sight():
	# Fully explored terrain must not reveal an unseen person.
	var m=arena(0,true,true)
	var observer=m.get_units()[0]
	var person=m.get_units()[1]
	assert(m.update_visibility()==0 and not person.visible)
	assert(m.unit_turn(observer,person.get_grid_pos()))
	assert(person.visible and m.can_see(observer,person))
	assert(m.unit_turn(observer,Vector3i(1,4,0)))
	assert(not m.can_see(observer,person) and person.visible)
	var saved=m.tactical_snapshot()
	var restored=TftdMapNode.new()
	root.add_child(restored)
	restored.load_map_block(preload("res://basescape/ui_kit.gd").root(), PackedStringArray(preload("res://geoscape/terrain_gallery.gd").BANKS.ISLAND), "ISLAND09", 0)
	assert(restored.restore_tactical(saved))
	m=restored
	observer=m.get_units()[0]
	person=m.get_units()[1]
	assert(m.update_visibility()==0 and person.visible and not person.get_meta("in_sight"))
	for side in [1,2]:
		m.end_turn()
		assert(m.get_active_faction()==side and person.visible)
	m.debug_place_unit(person,Vector3i(7,4,0))
	assert(person.visible and not m.can_see(observer,person))
	m.end_turn()
	assert(m.get_active_faction()==0 and not person.visible)
	assert(m.unit_turn(observer,person.get_grid_pos()))
	assert(person.visible and person.get_meta("in_sight"))
	for side in [1,2,0]: m.end_turn()
	assert(person.visible and m.can_see(observer,person))
	print("PASS civilian sight, saved contact, expiration and reacquisition")

func arena(depth,neutral,sight=false):
	var m:=TftdMapNode.new()
	root.add_child(m)
	m.load_map_block(preload("res://basescape/ui_kit.gd").root(), PackedStringArray(preload("res://geoscape/terrain_gallery.gd").BANKS.ISLAND), "ISLAND09", depth)
	var dims := Vector3i(m.get_map_cols(), m.get_map_rows(), 4)
	var fog := PackedByteArray()
	fog.resize(dims.x*dims.y*dims.z)
	fog.fill(255)
	var state = {"shape":dims, "fog":fog, "seen":fog, "units":[]}
	var floor_id := 0
	for y in 10:
		for x in 10:
			var parts := m.get_tile_parts_xyz(Vector3i(x,y,0))
			if parts.x > 1 and parts.y == 0:
				floor_id = parts.x
	var tiles := PackedInt32Array()
	tiles.resize(fog.size()*4)
	for i in range(0,tiles.size(),4):
		tiles[i] = floor_id if i < m.get_map_cols()*m.get_map_rows()*4 else 0
		tiles[i+1] = 0
		tiles[i+2] = 0
		tiles[i+3] = 0
	state.tiles = tiles

	state.items=[]
	var models=["TDXCOM_0","TDXCOM_0","TDXCOM_0","TANK01J","TANK01P","TANK01","TANK01S","TDXCOM_0"]
	if neutral: models=["CIVIL_1","DEEPONE"]
	for i in models.size():
		var pos=Vector3i(1+i%4*2,1+i/4*3,0) if not neutral else Vector3i(4+i*2,4,0)
		var held=not neutral and (i<3 or i==7)
		var side=(2 if i==0 else 1) if neutral else 0
		state.units.append([models[i],pos,2,80,80,100,100,false,0,PackedByteArray([0,0,0,0,0,0]),true,held,false,true,0,0,100,0,120,100,side,PackedInt32Array(),"Actor%d"%i,Vector3.ZERO,0])
		if held:
			var gear=[[8,9],[12,13],[40,41],[4,5]][mini(i,3)]
			var id=state.items.size()
			state.items.append([gear[0],i,2,0,0,pos,id+1,-1,0,-1])
			state.items.append([gear[1],i,-1,0,0,pos,-1,id,8,-1])
	if sight:
		state.units[0][0]="TDXCOM_0"
		state.units[0][2]=6
		state.units[0][20]=0
		state.units[1][0]="CIVIL_1"
		state.units[1][10]=false
		state.units[1][13]=false
		state.units[1][20]=2
	assert(m.restore_tactical(state))
	return m
