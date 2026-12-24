extends SceneTree
# Run with --headless --path project --script ../tests/unit_armor.gd
const TARGET := Vector3i(4,3,0)
var failures := 0

func _initialize(): run.call_deferred()

func check(ok, label):
	print("PASS " if ok else "FAIL ", label)
	if not ok: failures+=1

func arena(weapon=36, ammo=37, facing=6, saved=null, model="LOBSTER"):
	var depth=1
	var m:=TftdMapNode.new()
	root.add_child(m)
	m.load_map_block(preload("res://basescape/ui_kit.gd").root(), PackedStringArray(preload("res://geoscape/terrain_gallery.gd").BANKS.ISLAND), "ISLAND09", depth)
	var dims := Vector3i(m.get_map_cols(), m.get_map_rows(), 4)
	var fog := PackedByteArray()
	fog.resize(dims.x*dims.y*dims.z)
	fog.fill(255)
	var state = {"shape":dims, "fog":fog, "seen":fog, "units":[]}
	var floor_id := 0
	for y in 10:
		for x in 10:
			var parts := m.get_tile_parts_xyz(Vector3i(x,y,0))
			if parts.x > 1 and parts.y == 0:
				floor_id = parts.x
	var tiles := PackedInt32Array()
	tiles.resize(fog.size()*4)
	for i in range(0,tiles.size(),4):
		tiles[i] = floor_id if i < m.get_map_cols()*m.get_map_rows()*4 else 0
		tiles[i+1] = 0
		tiles[i+2] = 0
		tiles[i+3] = 0
	state.tiles = tiles

	if saved==null:
		var start=TARGET+Vector3i.LEFT*(1 if ammo<0 else 2)
		for i in 2:
			var hp=90 if i else 200
			state.units.append([model if i else "TDXCOM_0", TARGET if i else start, facing if i else 2,
				800,80,hp,hp,false,0,PackedByteArray([0,0,0,0,0,0]),true,i==0,false,true,0,
				20 if i else 12,250,0,10,250,i,PackedInt32Array(),"Actor%d"%i,Vector3.ZERO,0])
		state.selected=0
		state.items=[[weapon,0,2,0,0,start,1 if ammo>=0 else -1,-1,0,-1]]
		if ammo>=0:state.items.append([ammo,0,-1,0,0,start,-1,0,20,-1])
		state.alien_state={1:["LOBSTERMAN_SOLDIER",0,false]}
	else: state=saved
	assert(m.restore_tactical(state))
	return m

func hit(m):
	for i in 12:
		var shot=m.unit_fire(m.get_units()[0],TARGET,false)
		if shot.get("unit")==m.get_units()[1]:return int(shot.damage)
	return -1

func plates(u):
	return [u.get_plate(0),u.get_plate(1),u.get_plate(2),u.get_plate(3),u.get_plate(4)]

func equipment():
	var m=TftdMapNode.new()
	root.add_child(m)
	m.load_map_block(preload("res://basescape/ui_kit.gd").root(), PackedStringArray(preload("res://geoscape/terrain_gallery.gd").BANKS.ISLAND), "ISLAND01", 0)
	m.set_meta("alien_difficulty",2)
	var roles=[]
	for role in ["SOLDIER","NAVIGATOR","TECHNICIAN","COMMANDER"]:
		roles.append({"model":"LOBSTER","role":"LOBSTERMAN_"+role,"stats":[56,90,70,60,78,54],"items":[]})
	m.set_meta("alien_roster",roles)
	var crew=[]
	for suit in ["Diving Suit","Plastic Aqua Armour","Ion Armour","Magnetic Ion Armour"]:
		crew.append({"armour":suit})
	m.set_meta("campaign_crew",crew)
	m.spawn_demo_units("ISLAND01")
	var expected=[[12,8,5,8,2],[60,35,30,35,25],[132,70,100,70,55],[142,80,110,80,65],
		[20,20,15,20,10],[20,20,18,20,10],[20,20,18,20,10],[22,22,20,22,12]]
	var values=m.get_units().map(plates)
	check(values==expected,"campaign suits and Lobster Man ranks "+str(values))
	await process_frame
	await process_frame
	m.queue_free()
	await process_frame
	await process_frame

func thermal_shok():
	var m=arena(42,43)
	var actor=m.get_units()[0]
	var target=m.get_units()[1]
	var hp=target.get_health()
	target.set_meta("stun_points",hp-1)
	var shot=m.unit_fire(actor,TARGET,true)
	check(shot.fired and shot.has("victims") and target in shot.victims,"Thermal Shok detonates on contact")
	check(actor.get_meta("stun_points",0)>0,"nearby unit hit by stun blast")
	check(target.is_alive() and not target.is_conscious() and target.has_meta("captured") and target.get_health()==hp,"live knockout, HP preserved")
	target.set_meta("stun_points",hp)
	var saved=m.tactical_snapshot()
	m.free()
	m=arena(42,43,6,saved)
	target=m.get_units()[1]
	check(target.is_alive() and not target.is_conscious() and target.get_tu()==0,"unconscious after reload")
	m.end_turn()
	check(target.is_conscious() and not target.has_meta("captured") and target.get_tu()>0,"wake when stun drops below health")
	m.free()

func deep_one_reaction():
	var m=arena(36,37,6,null,"DEEPONE")
	var snap=m.tactical_snapshot()
	m.free()
	snap.units[0][17]=0
	snap.units[1][17]=100
	m=arena(36,37,6,snap)
	var mover=m.get_units()[0]
	var deep=m.get_units()[1]
	var dest=TARGET+Vector3i.LEFT
	var tu=deep.get_tu()
	check(m.can_shoot(deep,false) and m.can_see(deep,mover),"Deep One armed and watching")
	check(m.unit_move(mover,dest),"move in sight of Deep One")
	for tick in 120:
		await process_frame
		if not m.any_unit_moving():break
	check(mover.get_grid_pos()==dest and deep.get_tu()==tu,"Deep One skips reaction even with superior reactions")
	m.free()

func run():
	await deep_one_reaction()
	thermal_shok()
	await equipment()
	for pair in [[6,0],[4,1],[2,2],[0,3]]:
		var m=arena(36,37,pair[0])
		var victim=m.get_units()[1]
		var expected=[20,20,15,20,10]
		var roll=hit(m)
		var side=pair[1]
		var net=maxi(0,roll/2-expected[side])
		check(roll>=47 and roll<=142 and victim.get_health()==90-net,"sonic damage side %d roll %d hp %d"%[side,roll,victim.get_health()])
		if net>0:expected[side]-=net/10+1
		check(plates(victim)==expected,"wear limited to plate %d "%side+str(plates(victim)))
		var state=m.tactical_snapshot()
		m.queue_free()
		var loaded=arena(36,37,6,state)
		check(plates(loaded.get_units()[1])==expected,"saved armour")
		loaded.queue_free()
		await process_frame
		await process_frame
	var m=arena(2,3)
	var victim=m.get_units()[1]
	check(hit(m)>=16 and victim.get_health()==90 and victim.get_armor()==20,"harpoon deflected")
	m.queue_free()
	await process_frame
	await process_frame
	m=arena(28,-1)
	victim=m.get_units()[1]
	var raw=hit(m)
	check(raw>=40 and raw<=120 and victim.get_health()==maxi(0,110-raw*2),"vibro blade uses 80 power and double damage")
	m.queue_free()
	await process_frame
	await process_frame
	m=arena(26,-1)
	victim=m.get_units()[1]
	raw=hit(m)
	check(raw>=40 and raw<=120 and victim.get_meta("stun_points",0)==raw*110/100-20 and victim.get_armor()==20,"tazer stun without wear")
	m.queue_free()
	await process_frame
	await process_frame
	m=arena()
	victim=m.get_units()[1]
	m.explode_at(TARGET,120,2)
	check(victim.get_health()>=46 and victim.get_health()<90 and victim.get_plate(4)<10 and victim.get_armor()==20,"HE uses underside and 30 percent power")
	m.queue_free()
	await process_frame
	await process_frame
	m=arena()
	var shooter=m.get_units()[0]
	var pos=shooter.get_grid_pos()
	var hp=shooter.get_health()
	m.debug_place_unit(m.get_units()[1],Vector3i(8,3,0))
	shooter.set_meta("stun_points",199)
	check(m.can_see(shooter,m.get_units()[1]),"observer conscious before impact")
	m.explode_at(pos,40,5)
	check(shooter.get_health()==hp and shooter.get_tu()==0 and not m.can_see(shooter,m.get_units()[1]),"stun suppresses actions and sight without HP loss")
	m.queue_free()
	await process_frame
	await process_frame
	print("ARMOUR FAILURES ",failures)
	quit(1 if failures else 0)
