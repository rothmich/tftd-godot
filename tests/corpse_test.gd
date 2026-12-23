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

func run():
	var m=battle()
	m.set_meta("craft_stock",{})
	m.alien_race="TENTAC"
	m.spawn_battlefield_units(3)
	var snap=m.tactical_snapshot()
	var units=m.get_units()
	var i=units.find(units.filter(func(u):return u.get_faction()==1)[0])
	var tile=units[0].get_grid_pos()
	snap.units[i][1]=tile
	await process_frame
	m.free()
	m=battle()
	check(m.restore_tactical(snap),"fixture")
	var u=m.get_units()[0]
	var a=m.get_units()[i]
	a.take_damage(9999)
	for j in 300:
		if not a.is_dying(): break
		await process_frame
	m.reveal_map()
	var id=a.get_meta("corpse_item",-1)
	print("body ",id," ",a.get_grid_pos()," ",tile)
	check(id>=0 and a.visible and a.has_node("Spill"),"visible remains")
	var take=m.inventory_move(u,id,2,0,0)
	print(take)
	m.reveal_map()
	check(take.ok and not a.visible,"pickup hides body")
	snap=m.tactical_snapshot()
	await process_frame
	m.free()
	m=battle()
	check(m.restore_tactical(snap),"restore")
	u=m.get_units()[0]
	a=m.get_units()[i]
	m.reveal_map()
	check(not a.visible and a.get_meta("corpse_item",-1)==id,"carried after reload")
	check(m.inventory_move(u,id,0,0,0).ok and a.visible,"drop")
	check(m.inventory_move(u,id,3,0,0).ok and not a.visible,"left hand")
	var t=m.throw_item(u,id,tile+Vector3i(0,1,0))
	print("throw ",t)
	m.reveal_map()
	check(t.ok and a.visible and a.get_grid_pos()==t.tile,"landed")
	snap=m.tactical_snapshot()
	await process_frame
	m.free()
	tile=Vector3i(15,11,0)
	snap.units[0][1]=tile
	snap.units[0][2]=4
	snap.units[i+1][1]=tile+Vector3i(0,2,0)
	snap.units[i+1][2]=0
	m=battle()
	check(m.restore_tactical(snap),"restore thrown")
	m.reveal_map()
	a=m.get_units()[i]
	check(a.visible and a.get_grid_pos()==t.tile,"landed after reload")
	var alien=m.get_units().filter(func(x):return x.get_faction()==1 and x.is_alive())[0]
	var cam=preload("res://scripts/tactical_camera.gd").new()
	cam.map_node_path=m.get_path()
	root.add_child(cam)
	await process_frame
	cam.focus(Vector3.ZERO)
	var home=cam._pivot
	m.end_turn()
	m.shot_fired.connect(cam.watch_attack)
	var dest=tile+Vector3i(0,1,0)
	var moved=m.unit_move(alien,dest)
	var tracked=false
	for j in 90:
		await process_frame
		if cam._contact_hold>0:tracked=true
		if not m.any_unit_moving():break
	print("Walk ",moved," ",tracked," ",alien.get_grid_pos()," ",alien.get_meta("in_sight",false))
	check(moved and tracked and alien.get_grid_pos()==dest,"follow alien movement")
	var strike=m.unit_fire(alien,tile,false)
	print("Melee ",strike.get("melee",false)," ",cam._watching)
	check(strike.get("melee",false) and cam._watching and strike.get("defended_tile")==tile,"melee focus")
	if cam._watching:cam._advance_attack(3.)
	alien.visible=true
	alien.set_meta("in_sight",false)
	cam.watch_contact(alien)
	check(cam._contact_hold==0 and cam._pivot==home,"lost sight")
	alien.set_meta("in_sight",true)
	cam.watch_contact(alien)
	check(cam._contact_hold>0 and cam._pivot!=home,"contact")
	cam.watch_attack(alien,{"defended_tile":tile,"shooter_seen":false})
	check(cam._watching and cam._pivot==m.unit_world_pos(tile)*Vector3(1,0,1),"hidden attack")
	cam._advance_attack(2.)
	check(cam._pivot==home,"return after contact then attack")
	for j in 100:await process_frame
	print("CORPSE AND CAMERA ", "PASS" if failures==0 else "FAIL")
	quit(failures)
