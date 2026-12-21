extends SceneTree
func _initialize(): launch.call_deferred()
func launch():
	var battle=load("res://scenes/main.tscn").instantiate()
	var map=battle.get_node("TftdMapNode")
	map.battlefield=false
	map.terrain="CARGO"
	map.map_name="CARGO01" if "--lower" in OS.get_cmdline_user_args() else "CARGO00"
	map.mcd_names=PackedStringArray(["BLANKS","SEA","CARGO1","CARGO2","XBITS","CARGO3"])
	map.depth=0
	map.starter_triton=true
	map.battle_hour=12
	map.set_meta("alien_difficulty",0)
	battle.get_node("Camera3D").set_meta("playable_mission",true)
	root.add_child(battle)
	current_scene=battle
	map.set_battle_time(12,0)
	battle._apply_daylight()
	await process_frame
	var crew=map.get_units().filter(func(u):return u.get_faction()==0)
	var enemies=map.get_units().filter(func(u):return u.get_faction()==1)
	if crew.size()>0:
		var pos=crew[0].get_grid_pos()
		map.set_visible_level(pos.z)
		map.select_unit_at(pos)
		battle.get_node("Camera3D").focus(map.unit_world_pos(pos))
		print("Deployment ",pos," kit ",map.get_unit_items(crew[0]).size()," selected ",map.get_selected_unit()!=null)
	print("CARGO READY ",crew.size()," vs ",enemies.size()," fog ",battle.get_node("WorldEnvironment").environment.volumetric_fog_enabled," time ",battle._local_time())
