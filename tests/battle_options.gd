extends SceneTree
var failures:=0
func check(ok:bool,title:String):
	print("PASS " if ok else "FAIL ",title)
	if not ok: failures+=1
func esc():
	var e:=InputEventKey.new()
	e.keycode=KEY_ESCAPE
	e.pressed=true
	root.push_input(e)
	e.pressed=false
	root.push_input(e)
func _initialize(): run.call_deferred()
func run():
	if DisplayServer.get_name()=="headless": root.size=Vector2i(1280,720)
	var battle=load("res://scenes/main.tscn").instantiate()
	var map=battle.get_node("TftdMapNode")
	map.battlefield=false
	map.terrain="LINERT"
	map.map_name="LINERT01"
	map.mcd_names=PackedStringArray(preload("res://geoscape/terrain_gallery.gd").BANKS["LINERT"])
	map.depth=0
	map.starter_triton=true
	root.add_child(battle)
	for j in 4: await process_frame
	var cam=battle.get_node("Camera3D")
	var crew=map.get_units().filter(func(u):return u.get_faction()==0)
	map.select_unit_at(crew[0].get_grid_pos())
	esc()
	for j in 4: await process_frame
	var dialog=battle.get_node_or_null("BattleOptions")
	check(paused and dialog!=null,"Escape pauses and opens")
	if dialog==null:quit(1);return

	check(dialog.main.get_child_count()==7,"five controls plus hint and actions")
	var pref=preload("res://geoscape/preferences.gd")
	for pair in [["scroll_type",0],["pan",26],["xcom_rate",5],["alien_rate",1],["projectile_rate",4],["edges",true]]:
		pref.config.set_value("settings",pair[0],pair[1])
	dialog.apply_to(map,cam)
	check(cam.pan_speed==26 and cam.is_scroll_click(Vector2(root.get_visible_rect().size.x/2,root.get_visible_rect().size.y-1)) and not cam.is_scroll_click(root.get_visible_rect().size/2),"trigger scrolling")
	check(map.get_meta("xcom_rate")==3.0 and map.get_meta("alien_rate")==.7 and map.get_meta("projectile_rate")==2.0,"independent speeds")
	dialog.show_more(true)
	esc()
	await process_frame
	check(paused and dialog.main.visible,"back from extra options")
	esc()
	await process_frame
	check(not paused,"Escape resumes")
	battle._burst_pending=1
	esc()
	await process_frame
	check(paused and battle.has_node("BattleOptions"),"pause between shots")
	esc()
	await process_frame
	battle._burst_pending=0
	battle._fuse_menu.present()
	esc()
	await process_frame
	check(paused and battle.has_node("BattleOptions"),"options over fuse selection")
	esc()
	for j in 2: await process_frame
	check(paused and battle._fuse_menu.visible,"resume fuse selection")
	battle._fuse_menu._finish(-1)
	battle._show_options()
	await process_frame
	check(paused,"HUD options opens")
	battle.get_node("BattleOptions").close()
	await process_frame
	var u=crew[0]
	map.set_debug_free_tu(true)
	for run in [[Vector3i(4,9,0),Vector3i(4,7,1)],[Vector3i(4,23,1),Vector3i(4,21,2)],[Vector3i(15,19,2),Vector3i(13,19,3)]]:
		var low:Vector3i=run[0]
		var high:Vector3i=run[1]
		map.debug_place_unit(u,low)
		map.select_unit_at(low)
		var route=map.preview_path(high-Vector3i(0,0,1))
		print("Up ",route)
		check(route.valid and route.tiles.size()==3 and route.tiles[-1]==high,"click behind stairs from "+str(low))
		map.debug_place_unit(u,high)
		map.select_unit_at(high)
		var down=map.preview_path(low)
		print("Down ",down)
		check(down.valid and down.tiles.size()==3,"down from "+str(high))
	map.debug_place_unit(u,Vector3i(4,23,1))
	map.select_unit_at(u.get_grid_pos())
	map.set_visible_level(1)
	cam.focus(u.global_position)
	var phases: Array=[]
	u.footfall.connect(func(foot): phases.append(foot))
	check(map.order_move(Vector3i(4,21,2)),"start upper-deck walk")
	for i in 240:
		await process_frame
		if not u.is_moving(): break
	check(u.get_grid_pos()==Vector3i(4,21,2) and map.get_visible_level()==2 and phases.size()>=2,"movement, level follow and footfalls")
	cam.set_original_view(true)
	for z in 4:
		map.set_visible_level(z)
		cam.focus(Vector3(15,0,15))
		var source:=Vector3(15,z*2.4,15)
		var entry=map.play_sound(4,source)
		var located=false
		for child in map.get_children():
			if child is AudioStreamPlayer3D and child.playing and child.global_position.distance_to(source)<.05: located=true
		check(entry==53 and located,"deck "+str(z+1)+" positional surface audio")
	battle.queue_free()
	for j in 8: await process_frame
	quit(1 if failures else 0)
