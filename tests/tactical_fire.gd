extends SceneTree
func _initialize(): run.call_deferred()

func scenario(wet):
	var m = TftdMapNode.new()
	root.add_child(m)
	var sets = ["BLANKS","SAND","WEEDS","CORAL","ROCKS"] if wet else ["BLANKS","SEA","ISLAND1","ISLAND2","ISLAND3"]
	m.load_map_block(preload("res://basescape/ui_kit.gd").root(),PackedStringArray(sets),"CORAL01" if wet else "ISLAND01",1 if wet else 0)
	return m

func run():
	for wet in [true,false]:
		var m = scenario(wet)
		m.spawn_demo_units("CORAL01" if wet else "ISLAND01")
		await process_frame
		var u = m.get_units().filter(func(v):return v.get_faction()==0)[0]
		var t = u.get_grid_pos()
		m.set_debug_invincible(true)
		m.explode_at(t,35,1)
		m.set_debug_invincible(false)
		var initial = m.fire_tiles()
		print("FIRE ",wet," ",t," sites ",initial)
		assert(initial.has(t))
		var hp = u.get_health()
		m.end_turn()
		assert(u.get_health()==hp)
		m.end_turn()
		print("Burn ",hp," -> ",u.get_health()," rounds ",u.get_meta("burn_rounds",0))
		assert(u.get_health()<hp and u.get_meta("burn_rounds",0)>0)
		if not wet:
			assert(not m.fire_tiles().is_empty())
		var state = m.tactical_snapshot()
		assert(not state.is_empty() and state.fires==m.fire_tiles())
		m.free()
		m = scenario(wet)
		var ok = m.restore_tactical(bytes_to_var(var_to_bytes(state)))
		for j in 3: await process_frame
		assert(ok and m.fire_tiles()==state.fires)
		u = m.get_units().filter(func(v):return v.get_faction()==0)[0]
		assert(u.get_meta("burn_rounds",0)>0)
		m.set_debug_invincible(true)
		var spread = false
		for j in 30:
			m.end_turn()
			m.end_turn()
			if wet: assert(m.fire_tiles().is_empty())
			for site in m.fire_tiles():
				if not initial.has(site): spread = true
			if m.fire_tiles().is_empty() and j>4: break
		print("Remaining ",m.fire_tiles().size()," spread ",spread)
		assert(m.fire_tiles().is_empty() and spread!=wet)
		assert(u.get_meta("burn_rounds",0)==0)
		m.set_debug_invincible(false)
		m.free()
		await process_frame
	var dry = scenario(false)
	dry.spawn_demo_units("ISLAND01")
	for j in 3: await process_frame
	var snapshot = dry.tactical_snapshot()
	var wall = 0
	var floor_id = 0
	for i in range(1,512):
		var info = dry.get_part_info(i)
		if info.is_empty(): break
		if info.tile_type==1 and info.block_fire: wall = i
		if info.tile_type==0 and info.fuel>0 and info.flammable<=25: floor_id = i
	print("Fire barrier ",wall," fuel ",floor_id)
	assert(wall>0 and floor_id>0)
	dry.free()
	var center = Vector3i(4,4,0)
	for dx in [-1,0,1]:
		var idx = 4*(center.y*snapshot.shape.x+center.x+dx)
		snapshot.tiles[idx] = floor_id
		snapshot.tiles[idx+1] = wall if dx==1 else 0
		snapshot.tiles[idx+3] = 0
	snapshot.fires = {center:5}
	dry = scenario(false)
	var loaded = dry.restore_tactical(snapshot)
	assert(loaded)
	for j in 3: await process_frame
	dry.end_turn()
	dry.end_turn()
	assert(not dry.fire_tiles().has(center+Vector3i.RIGHT))
	print("FIRE PASS")
	dry.free()
	await process_frame
	quit()
