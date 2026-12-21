extends SceneTree
func _initialize(): run.call_deferred()
func run():
	var m=TftdMapNode.new()
	root.add_child(m)
	m.load_battlefield(preload("res://basescape/ui_kit.gd").root(),PackedStringArray(preload("res://geoscape/terrain_gallery.gd").BANKS["ISLAND"]),"ISLAND",42,5,5,0)
	m.spawn_battlefield_units(8)
	# Keep reaction fire out of the door timing test.
	var column=0
	for actor in m.get_units():
		if actor.get_faction()!=0:
			m.debug_place_unit(actor,Vector3i(column,0,0))
			column+=1
	m.reveal_map()
	var u=m.get_units()[0]
	var cam=preload("res://scripts/tactical_camera.gd").new()
	cam._map=m
	for start in [Vector3i(37,23,0),Vector3i(35,23,0),Vector3i(34,23,0),Vector3i(33,23,0)]:
		m.debug_place_unit(u,start)
		m.select_unit_at(start)
		for z in 2:
			m.set_visible_level(z)
			var goal=Vector3i(32,23,z)
			var dir=Vector3(-1,-.8164966,-1).normalized()
			var pick=cam._pick_on_level(m.unit_world_pos(goal)-dir*40,dir)
			var res=m.preview_path(pick)
			assert(pick==Vector3i(32,23,1))
			assert(res.valid and res.tiles.back()==pick and res.tiles.has(Vector3i(33,23,0)))
			print("Landing ",start," -> ",res.tiles)
	m.debug_place_unit(u,Vector3i(32,22,0))
	assert(cam._stair_landing(Vector3i(32,23,0)).x<0)
	cam.free()
	m.set_visible_level(3)
	for level in [1,2]:
		var tile=Vector3i(35,23,level)
		var slab=m.get_terrain_instance(tile,0)
		var bounds=slab.global_transform*slab.get_aabb()
		print("Slab ",bounds)
		assert(bounds.position.y<=level*2.4 and bounds.end.y<=level*2.4+.201)
	for i in [26,27,41,42]:
		var rig=m.get_door_rig(i,2 if i in [26,41] else 1)
		assert(rig.kind=="hinge" and absf(absf(rig.pieces[0].turn)-PI/2)<.001)
	var entry=Vector3i(38,23,0)
	m.set_visible_level(0)
	m.debug_place_unit(u,entry)
	m.select_unit_at(entry)
	var dest=Vector3i(37,23,0)
	var ok=m.unit_move(u,dest)
	print("Door walk ",ok)
	assert(ok)
	for tick in 300:
		await process_frame
		if not m.any_unit_moving() and not m.get_door_motion_count():break
	print("Door end ",m.get_tile_part_names(entry)," at ",u.get_grid_pos())
	assert(u.get_grid_pos()==dest and m.get_tile_part_names(entry)[1]=="ISLAND1_09")
	var leaf=m.get_terrain_instance(entry,1)
	print("Swung bounds ",leaf.get_aabb())
	assert(leaf.get_aabb().size.x>1.5 and leaf.get_aabb().size.z>1.5)
	# Returning through the opening should leave the panel where it is.
	assert(m.unit_move(u,entry))
	for tick in 150:
		await process_frame
		if not m.any_unit_moving():break
	print("Back through frame ",u.get_grid_pos()," ",m.get_tile_part_names(entry))
	assert(u.get_grid_pos()==entry and m.get_tile_part_names(entry)[1]=="ISLAND1_09")
	var across=entry+Vector3i(0,-1,0)
	print("Across panel ",m.preview_path(across))
	m.set_door_motion_hold(.5)
	var start_pos=u.global_position
	assert(m.unit_move(u,across))
	for tick in 12:await process_frame
	print("Held close ",m.get_door_motion_count()," travel ",u.global_position.distance_to(start_pos))
	assert(m.get_door_motion_count()==1 and u.global_position.is_equal_approx(start_pos))
	m.set_door_motion_hold(-1)
	for tick in 150:
		await process_frame
		if m.get_door_motion_count()>0:assert(u.global_position.is_equal_approx(start_pos))
		if not m.any_unit_moving():break
	print("After close ",u.get_grid_pos()," ",m.get_tile_part_names(entry))
	assert(u.get_grid_pos()==across and m.get_tile_part_names(entry)[1]=="ISLAND1_07")
	# The upstairs doorway faces north. Cross its open panel from outside the tile.
	var upstairs=Vector3i(33,25,1)
	m.set_visible_level(1)
	var v=m.get_units()[1]
	m.debug_place_unit(v,upstairs+Vector3i(0,-1,0))
	m.select_unit_at(v.get_grid_pos())
	assert(m.unit_move(v,upstairs))
	for tick in 150:
		await process_frame
		if not m.any_unit_moving() and not m.get_door_motion_count():break
	print("Upstairs open ",m.get_tile_part_names(upstairs))
	assert(v.get_grid_pos()==upstairs and m.get_tile_part_names(upstairs)[2]=="ISLAND1_08")
	m.debug_place_unit(v,upstairs+Vector3i(-1,0,0))
	m.set_door_motion_hold(.5)
	start_pos=v.global_position
	assert(m.unit_move(v,upstairs))
	for tick in 12:await process_frame
	assert(m.get_door_motion_count()==1 and v.global_position.is_equal_approx(start_pos))
	m.set_door_motion_hold(-1)
	for tick in 150:
		await process_frame
		if m.get_door_motion_count()>0:assert(v.global_position.is_equal_approx(start_pos))
		if not m.any_unit_moving():break
	print("Upstairs closed ",m.get_tile_part_names(upstairs)," at ",v.get_grid_pos())
	assert(v.get_grid_pos()==upstairs and m.get_tile_part_names(upstairs)[2]=="ISLAND1_06")
	print("ISLAND PASS")
	m.queue_free()
	await process_frame
	quit()
