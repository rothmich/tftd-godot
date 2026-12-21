extends SceneTree
func _initialize():run.call_deferred()
func run():
	var scene=load("res://scenes/starter.tscn").instantiate()
	root.add_child(scene)
	for j in 6:await process_frame
	var m=scene.get_node("TftdMapNode")
	var soldiers=0
	var enemies=0
	var tank
	for u in m.get_units():
		print("DEPLOY ",u.get_type_key()," ",u.get_grid_pos()," ",m.get_unit_items(u).size())
		if u.get_type_key()=="TANK01":tank=u
		elif u.get_faction()==0:
			soldiers+=1
			assert(m.get_unit_items(u).size()>0)
		elif u.get_faction()==1:enemies+=1
	assert(tank and soldiers==8 and enemies==8)
	assert(m.can_shoot(tank,false) and m.can_shoot(tank,true))
	var start=tank.get_grid_pos()
	var cam=scene.get_node("Camera3D")
	for j in 4:
		var corner=start+Vector3i(j%2,j/2,0)
		cam._hovered_tile=corner
		cam._refresh_footprint()
		assert(cam._box_count==4 and cam._cursor.global_position.is_equal_approx(m.unit_world_pos(start)+Vector3(0,.03,0)))
		var selected=m.select_unit_at(corner)
		assert(selected and m.get_selected_unit()==tank)
	cam._hovered_tile=start+Vector3i(4,0,0)
	cam._refresh_footprint()
	for j in 4:
		var cell=cam._footprint[j]
		var corner=cam._hovered_tile+Vector3i(j%2,j/2,0)
		assert(cell.visible and cell.global_position.is_equal_approx(m.unit_world_pos(corner)+Vector3(0,.03,0)))
	cam.set_cursor_mode(true)
	assert(cam._box_count==1 and not cam._footprint[1].visible)
	cam.set_cursor_mode(false)
	print("FOUR BOXES PASS")
	var far=start
	for tile in m.reachable_tiles_for(tank,tank.get_tu()):
		if tile.x>far.x and tile.y==start.y and tile.x<=start.x+5:far=tile
	print("TANK EXIT ",start," to ",far)
	assert(far.x>=start.x+3)
	var moving=m.unit_move(tank,far)
	assert(moving)
	for j in 240:
		await process_frame
		if not m.any_unit_moving():break
	print("TANK OUT ",tank.get_grid_pos())
	assert(tank.get_grid_pos().x>=start.x+3)
	scene.queue_free()
	for j in 10:await process_frame
	print("DEMO SWS PASS")
	quit()
