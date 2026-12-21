extends SceneTree
var failures:=0
func check(ok, msg):
	if not ok:
		print("FAIL ",msg)
		failures+=1
func _initialize():run.call_deferred()

func battle():
	var m=TftdMapNode.new()
	root.add_child(m)
	m.load_battlefield(preload("res://basescape/ui_kit.gd").root(),PackedStringArray(["BLANKS","SAND","WEEDS","CORAL","ROCKS"]),"CORAL",1103,4,4,1)
	return m

func held(u):
	var out={}
	for mesh in u.find_children("*","MeshInstance3D",true,false):
		if mesh.has_meta("hand") and mesh.visible and not mesh.is_queued_for_deletion():
			var hand=mesh.get_meta("hand")
			check(not out.has(hand),"duplicate hand")
			out[hand]=mesh
	return out

func equip(m,u,idx,h):
	var id=m.spawn_item(idx,u.get_grid_pos())
	check(m.inventory_move(u,id,h,0,0).ok,["equip",idx,h])
	var nodes=held(u)
	check(nodes.has(h) and nodes[h].mesh==m.get_item_type_mesh(idx) and nodes[h].get_aabb().size.length()>.001,["model",idx,h])
	return id

func run():
	var m=battle()
	m.set_meta("craft_stock",{})
	m.spawn_battlefield_units(12)
	var people=m.get_units().filter(func(u):return u.get_faction()==0)
	check(people.size()==12,"squad")
	var pairs=[[38,19],[24,38],[23,27],[2,24],[38,38],[-1,2],[19,-1],[-1,27],[26,23],[-1,-1],[38,-1],[19,20]]
	for i in pairs.size():
		var u=people[i]
		for h in 2:
			if pairs[i][h]>=0:equip(m,u,pairs[i][h],2+h)
		check(held(u).size()==2-pairs[i].count(-1),["count",i])
	var snapshot=m.tactical_snapshot()
	for i in [0,1,3,4,5,10]:
		var u=people[i]
		var muzzle=u.aim_at(u.global_position+Vector3(1,1,4))
		var gun=held(u)[3 if i in [1,5] else 2]
		check(u.get_weapon_grip().distance_to(gun.global_position)<.001 and muzzle.distance_to(u.get_weapon_tip())<.001,["aim",i])
	for i in [0,6]:
		var u=people[i]
		var hand=3 if i==0 else 2
		var id=m.get_unit_items(u).filter(func(it):return it.container==hand)[0].id
		var result=m.throw_item(u,id,u.get_grid_pos()+Vector3i(0,1,0))
		check(result.ok and not held(u).has(hand) and u.get_meta("throw_from_left")== (hand==3),["throw",i])
	var swap=people[10]
	var pistol=m.get_unit_items(swap)[0].id
	check(m.inventory_move(swap,pistol,3,0,0).ok and held(swap).has(3) and not held(swap).has(2),"swap")
	check(m.inventory_move(swap,pistol,0,0,0).ok and held(swap).is_empty(),"drop")
	people[2].take_damage(9999)
	check(held(people[2]).is_empty(),"gear removed on death")
	await process_frame
	await process_frame
	m.queue_free()
	await process_frame
	m=battle()
	check(m.restore_tactical(snapshot),"restore")
	people=m.get_units().filter(func(u):return u.get_faction()==0)
	for i in people.size():
		var nodes=held(people[i])
		for h in 2:
			var idx=pairs[i][h]
			check(not nodes.has(2+h) if idx<0 else nodes.has(2+h) and nodes[2+h].mesh==m.get_item_type_mesh(idx),["restored",i,h])
	await process_frame
	await process_frame
	print("Hand failures ",failures)
	quit(failures)
