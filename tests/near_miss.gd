extends SceneTree
func _initialize(): run.call_deferred()
func run():
	var m=TftdMapNode.new()
	root.add_child(m)
	m.load_battlefield(preload("res://basescape/ui_kit.gd").root(),PackedStringArray(["BLANKS","SAND","WEEDS","CORAL","ROCKS"]),"CORAL",1103,4,4,1)
	m.set_meta("craft_stock",{})
	m.spawn_battlefield_units(4)
	var u=m.get_units().filter(func(n):return n.get_faction()==0)[0]
	var id=m.spawn_item(2,u.get_grid_pos())
	assert(m.inventory_move(u,id,2,0,0).ok)
	m.select_unit_at(u.get_grid_pos())
	u.set_facing(0)
	var sk=u.get_node("BodyPivot/Skeleton")
	var pivot=u.get_node("BodyPivot")
	var arm=u.get_node("BodyPivot/LeftForearm")
	var foot=func(side):return sk.global_transform*sk.get_bone_pose(sk.find_bone(side+"Boot"))
	for frame in 40:await process_frame
	for k in [false,true]:
		if k:
			assert(m.order_kneel())
			for frame in 40:await process_frame
		var tu=u.get_tu()
		var spot=u.get_grid_pos()
		var feet=[foot.call("Left"),foot.call("Right")]
		var hand=arm.transform
		var standing=pivot.transform
		var responses=[]
		for shot in [Vector3(.42,.28,0),Vector3(-.42,.28,0),Vector3(1.3,.02,0),Vector3(0,.5,0)]:
			u.flinch_from(shot,.065)
			var drift=0.
			var angle=0.
			var roll=0.
			var hand_drift=0.
			for frame in 27:
				await process_frame
				var p=pivot.rotation
				angle=maxf(angle,absf(p.x))
				if absf(p.z)>absf(roll):roll=p.z
				hand_drift=maxf(hand_drift,arm.position.distance_to(hand.origin))
				for i in 2:
					var now=foot.call(["Left","Right"][i])
					drift=maxf(drift,now.origin.distance_to(feet[i].origin))
				if frame==0:assert(pivot.transform.is_equal_approx(standing))
			print("Kneel ",k," offset ",shot," foot drift ",drift," grip drift ",hand_drift," turn ",roll," pitch ",angle)
			assert(pivot.transform.is_equal_approx(standing) and u.get_tu()==tu and u.get_grid_pos()==spot)
			assert(drift<.001 and hand_drift<.002 and angle<.24)
			responses.append(Vector2(roll,angle))
		assert(responses[0].x*responses[1].x<0 and absf(responses[3].x)<.001)
		assert(responses[2].y<responses[0].y*.3)
	print("NEAR MISS PASS")
	quit()
