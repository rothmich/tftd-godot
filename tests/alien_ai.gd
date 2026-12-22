extends SceneTree
func esc():
	var e:=InputEventKey.new()
	e.keycode=KEY_ESCAPE
	e.pressed=true
	root.push_input(e)
	e.pressed=false
	root.push_input(e)


const Stages=preload("res://geoscape/stages.gd")
const Stock=preload("res://scripts/map_loader.gd").STOCK_IDS
func _initialize(): run.call_deferred()

func run():
	await arena(true)
	await arena()
	var m={"deployment":"CARGO_SHIP_P2","terrain":"CARGO","difficulty":1,"month":1,"seed":312,"squad":6,"depth":0,
		"crew":[],"loadout":{},"stage_inventory":{}}
	var cases=[19,21,20,22,44,19]
	for i in cases.size():
		var kind=cases[i]
		m.crew.append({"id":i+1,"stats":{"tu":60,"firing":80}})
		var label=Stock.find_key(kind)
		m.loadout[label]=m.loadout.get(label,0)+1
		m.stage_inventory[str(i+1)]=[{"type":kind,"container":2,"x":0,"y":0,"clip_type":-1,"clip_rounds":0,"fuse":-1,"rounds":0}]
	m.alien_roster=Stages.Progress.roster(m,1,1)
	Engine.set_meta("tftd_mission",m)
	var scene=load("res://scenes/battle.tscn").instantiate()
	root.add_child(scene)
	current_scene=scene
	for frame in 4:await process_frame
	var map=scene._map
	var crew=map.get_units().filter(func(u):return u.get_faction()==0)
	var ai=scene._ai
	var brain=preload("res://scripts/openxcom_ai.gd")
	assert(brain.fire_method(3,true,true,true)=="auto")
	assert(brain.fire_method(4,true,true,true)=="snap")
	assert(brain.fire_method(13,true,true,true)=="aimed")
	assert(not brain.worthwhile(1,0,false,0,4,true))
	assert(brain.worthwhile(2,0,false,0,0,true))
	assert(not brain.worthwhile(2,1,false,0,0,true))
	var c={"mode":brain.PATROL,"melee":false,"rifle":true,"known":0,"visible":0,"exposed":0,
		"tu":60,"max_tu":60,"hp":30,"max_hp":30,"aggression":2,"ambush":false,
		"distance":8,"base":false,"armed":true,"charging":false,"can_attack":false}
	assert(brain.weights(c)==[33,0,0,0])
	c.known=1
	c.visible=1
	c.exposed=1
	c.ambush=true
	assert(brain.weights(c)==[0,20,37,3])
	c.hp=5
	assert(brain.weights(c)[brain.COMBAT]<37)
	var aliens=map.get_units().filter(func(person):return person.get_faction()==1)
	assert(brain.traits(aliens[0])[0]>0)
	ai._memory[0]=[map.get_turn_number()-4,Vector3i(1,1,0)]
	var state=ai.snapshot()
	ai.restore(state)
	assert(ai.snapshot()==state)
	ai.reset_memory()
	assert(not ai._posts.is_empty())
	print("PASS AI modes, ranges, grenade safety and memory save")
	seed(1407)
	Engine.time_scale=4.0
	var turns=[]
	map.turn_changed.connect(func(_turn,side): turns.append(side))
	var civilians=map.get_units().filter(func(person):return person.get_faction()==2)
	var starts=civilians.map(func(person):return person.get_grid_pos())
	assert(civilians.size()>0)
	map.end_turn()
	var tested := []
	for i in 5400:
		await process_frame
		var side = map.get_active_faction()
		if side in [1,2] and not side in tested and map.any_unit_moving():
			var positions=map.get_units().map(func(u):return u.position)
			esc()
			assert(paused and scene.has_node("BattleOptions"))
			for frame in 340: await process_frame
			assert(map.get_active_faction()==side and positions==map.get_units().map(func(u):return u.position))
			esc()
			await process_frame
			assert(not paused)
			tested.append(side)
			print("PASS pause and resume moving side ",side)
		if map.get_active_faction()==0:
			assert(tested==[1,2])
			print("AI modes ",ai._modes)
			assert(ai._modes.size()>=aliens.size()-1)
			assert(turns==[1,2,0] and map.get_turn_number()==2)
			assert(civilians.map(func(person):return person.get_grid_pos())!=starts)
			print("PASS alien and civilian turn ",turns)
			quit()
			return
	push_error("Alien turn timed out")
	quit(1)

func arena(test_walk=false):
	var m:=TftdMapNode.new()
	root.add_child(m)
	m.load_map_block(preload("res://basescape/ui_kit.gd").root(), PackedStringArray(preload("res://geoscape/terrain_gallery.gd").BANKS.ISLAND), "ISLAND09", 0)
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

	for i in 2:
		var pos := Vector3i(2+2*i,3,0)
		state.units.append(["DEEPONE" if i else "TDXCOM_0",pos,6 if i else 2,80,80,140,140,false,0,PackedByteArray([0,0,0,0,0,0]),true,false,false,true,0,250,100,0,120,100,i,PackedInt32Array(),"Actor%d"%i,Vector3.ZERO,0])
	state.selected = 0
	assert(m.restore_tactical(state))
	if test_walk:
		# East-facing observer at (2,3). The cone ends at (4,5).
		var mover=m.get_units()[1]
		m.end_turn()
		for y in [4,5,6,5]:
			var dest=Vector3i(4,y,0)
			var start=mover.position
			var was_seen=mover.visible
			assert(m.unit_move(mover,dest))
			for frame in 5:
				await process_frame
				if mover.position!=start: break
			assert(mover.position!=start and mover.is_moving())
			assert(mover.visible==(was_seen and y<=5))
			while mover.is_moving(): await process_frame
			assert(mover.get_grid_pos()==dest and mover.visible==(y<=5))
		print("PASS alien step across sight boundary and back")
		m.queue_free()
		return
	var ai=preload("res://scripts/alien_ai.gd").new()
	root.add_child(ai)
	ai.setup(m)
	var shots=[]
	m.shot_fired.connect(func(_who,info):shots.append(info.burst_index))
	var unit=m.get_units()[1]
	m.end_turn()
	ai._modes[1]=ai.Brain.COMBAT
	assert(m.can_see(unit,m.get_units()[0]))
	await ai.run_alien_turn()
	assert(shots.slice(0,3)==[0,1,2])
	print("PASS close-range Deep One burst ",shots)
	ai.queue_free()
	m.queue_free()
