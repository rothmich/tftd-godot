extends SceneTree
func _initialize():run.call_deferred()

func scenario():
	var m=TftdMapNode.new()
	root.add_child(m)
	m.load_map_block(preload("res://basescape/ui_kit.gd").root(),PackedStringArray(["BLANKS","SAND","WEEDS","CORAL","ROCKS"]),"CORAL01",1)
	return m

func run():
	for model in ["TANK01","TANK01J","TANK01S","TANK01P"]:
		var m=scenario()
		m.xcom_armour=model
		m.spawn_demo_units("CORAL01")
		await process_frame
		var u=m.get_units().filter(func(v):return v.get_faction()==0)[0]
		assert(u.get_type_key()==model)
		var body=u.get_node("BodyPivot/Torso")
		var prev=0.
		for j in 3:
			u.take_damage(u.get_armor()+21)
			var now=body.get_instance_shader_parameter("burnt")
			assert(now>prev)
			prev=now
		var snap=m.tactical_snapshot()
		m.free()
		m=scenario()
		assert(m.restore_tactical(snap))
		u=m.get_units().filter(func(v):return v.get_faction()==0)[0]
		assert(u.get_type_key()==model)
		assert(is_equal_approx(u.get_node("BodyPivot/Torso").get_instance_shader_parameter("burnt"),prev))
		if model in ["TANK01","TANK01J"]:
			assert(m.get_shot_tu(u,false)==(21 if model=="TANK01" else 31))
			var target=m.get_units().filter(func(v):return v.get_faction()==1)[0]
			var shot=m.unit_fire(u,target.get_grid_pos(),false)
			assert(shot.get("fired",false))
			print(model," shot ",shot.shot," ",shot.start_world)
		print(model," restored wear ",prev)
		await process_frame
		m.free()
	print("SWS PASS")
	quit()
