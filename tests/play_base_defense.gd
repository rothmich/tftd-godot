extends SceneTree

class RippleControl extends Node:
	func splash(pos: Vector2) -> bool:
		var world=get_tree().current_scene
		if not world or get_tree().paused: return false
		var map=world.get_node_or_null("TftdMapNode")
		if not map or map.map_name!="XBASESDEF": return false
		var pool=map.get_node_or_null("Level_0/PoolPhysics")
		var cam=world.get_node("Camera3D")
		if not pool: return false
		var hit=Plane(Vector3.UP,0.104).intersects_ray(cam.project_ray_origin(pos),cam.project_ray_normal(pos))
		if hit==null: return false
		pool.splash(hit.x/2.0,hit.z/2.0,2.65,0.0)
		return true

	func _input(event):
		if event is InputEventKey and event.pressed and not event.echo and event.keycode==KEY_R:
			if splash(get_viewport().get_mouse_position()): get_viewport().set_input_as_handled()

func _initialize(): launch.call_deferred()

func launch():
	var battle=load("res://scenes/main.tscn").instantiate()
	var map=battle.get_node("TftdMapNode")
	map.battlefield=false
	map.terrain="XBASES"
	map.map_name="XBASESDEF"
	map.mcd_names=PackedStringArray(preload("res://geoscape/terrain_gallery.gd").BANKS["XBASES"])
	map.depth=0
	map.battle_hour=12
	map.starter_triton=false
	map.set_meta("alien_difficulty",0)
	var cam=battle.get_node("Camera3D")
	cam.set_meta("playable_mission",true)
	root.add_child(battle)
	current_scene=battle
	var control=RippleControl.new()
	root.add_child(control)
	map.set_battle_time(12,0)
	battle._apply_daylight()
	await process_frame
	var crew=map.get_units().filter(func(u):return u.get_faction()==0)
	var enemies=map.get_units().filter(func(u):return u.get_faction()==1)
	if crew.is_empty() or enemies.is_empty() or not map.get_node_or_null("Level_0/PoolPhysics"):
		push_error("Missing base defense deployment or pool")
		quit(1)
		return
	var pos=crew[0].get_grid_pos()
	map.set_visible_level(pos.z)
	map.select_unit_at(pos)
	cam.focus(Vector3(15,0,19))
	await process_frame
	var check=control.splash(cam.unproject_position(Vector3(13,.104,19)))
	print("BASE DEFENSE READY ",crew.size()," vs ",enemies.size()," splash ",check," gear ",map.get_unit_items(crew[0]).size()," selected ",map.get_selected_unit()!=null," at ",pos)
	if DisplayServer.get_name()=="headless":
		for foe in enemies: print(foe.get_grid_pos()," approach ",map.path_cost_for(foe,Vector3i(4,9,1)))
		for j in 10: await process_frame
		quit()
