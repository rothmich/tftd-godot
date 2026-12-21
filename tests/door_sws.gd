extends SceneTree
func _initialize(): run.call_deferred()
func run():
	var scene = load("res://scenes/starter.tscn").instantiate()
	root.add_child(scene)
	for j in 6: await process_frame
	var m = scene.get_node("TftdMapNode")
	var fx = scene._effects
	var tank = m.get_units().filter(func(u): return u.get_type_key()=="TANK01")[0]
	var start = tank.get_grid_pos()
	var origin = tank.global_position
	assert(fx._faults.is_empty())
	m.set_door_motion_hold(0.45)
	var moved = m.unit_move(tank,start+Vector3i(5,0,0))
	assert(moved)
	for j in 14: await process_frame
	print("Held doors ",m.get_door_motion_count()," travel ",origin.distance_to(tank.global_position))
	assert(m.get_door_motion_count() >= 2 and origin.is_equal_approx(tank.global_position))
	m.set_door_motion_hold(-1)
	for j in 240:
		if m.get_door_motion_count() > 0: assert(origin.is_equal_approx(tank.global_position))
		await process_frame
		if not m.any_unit_moving(): break
	print("Travel ",tank.get_grid_pos()-start)
	assert(tank.get_grid_pos().x >= start.x+3)
	tank.take_damage(tank.get_armor()+1)
	for j in 10:
		await process_frame
		if fx._faults.has(tank.get_instance_id()): break
	assert(tank.get_health()==tank.get_max_health()-1)
	assert(tank.get_node("BodyPivot/Torso").get_instance_shader_parameter("burnt")<0.002)
	print("Faults ",fx._faults," sparks ",fx._bursts.size())
	assert(fx._faults.has(tank.get_instance_id()) and fx._bursts.size()>0)
	var tile = start
	var pos = m.unit_world_pos(tile)
	print("Surface ",m.get_terrain_instance(tile,0)," at ",pos)
	for kind in [1,2]:
		fx.play({"shot":kind,"hit_type":1,"hit_part":0,"hit_tile":tile,"start_world":pos+Vector3.UP*2,"end_world":pos+Vector3.RIGHT*0.25*kind,"flight_time":0.15})
		for j in 10: await process_frame
	print("Marks ",fx._scars.size())
	assert(fx._scars.size()==2)
	for scar in fx._scars:
		assert(scar.get_parent()==m.get_terrain_instance(tile,0))
		assert(scar.global_basis.z.y>0.7)
	var first = fx._scars[0]
	m.rebuild_chunk(int(tile.x/10),int(tile.y/10),tile.z)
	for j in 3: await process_frame
	assert(not is_instance_valid(first))
	scene.queue_free()
	for j in 5: await process_frame
	print("DOORS SPARKS SCARS PASS")
	quit()
