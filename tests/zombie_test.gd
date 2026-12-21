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
	await process_frame
	m.free()
	tile=Vector3i(15,11,0)
	snap.units[0][1]=tile
	snap.units[0][2]=4
	snap.units[i][1]=tile+Vector3i(0,2,0)
	snap.units[i][2]=0
	snap.units[i][19]=250
	snap.units[0][15]=0
	m=battle()
	check(m.restore_tactical(snap),"restore scenario")
	var alien=m.get_units().filter(func(x):return x.get_faction()==1 and x.is_alive())[0]
	var cam=preload("res://scripts/tactical_camera.gd").new()
	cam.map_node_path=m.get_path()
	root.add_child(cam)
	await process_frame
	cam.focus(Vector3.ZERO)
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
	check(strike.get("transformation",false),"infection")
	var host=m.get_units()[0]
	var zombie=m.get_units()[-1]
	check(zombie.get_type_key()=="ZOMBIE" and zombie.get_tu()==0,"spawned zombie")
	check(not host.has_meta("corpse_item"),"host consumed")
	for j in 32:await process_frame
	check(cam._watching and zombie.get_node("BodyPivot").visible and host.is_dying(),"visible conversion")
	for j in 75:await process_frame
	check(not cam._watching and not host.is_dying() and not zombie.has_node("Tendrils"),"settled")
	m.end_turn()
	var after=m.tactical_snapshot()
	check(not after.is_empty() and after.items.all(func(item):return item[0]!=31),"no duplicate body")
	cam.queue_free()
	m.queue_free()
	await process_frame
	m=battle()
	check(m.restore_tactical(after),"save after conversion")
	var born=m.get_units()[-1]
	check(born.get_type_key()=="ZOMBIE" and born.is_alive() and not born.has_node("Tendrils"),"restored zombie")
	await process_frame
	m.queue_free()
	for j in 20:await process_frame
	print("TRANSFORMATION ", "PASS" if failures==0 else "FAIL")
	quit(failures)
