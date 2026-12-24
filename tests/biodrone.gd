extends SceneTree

const Effects = preload("res://scripts/shot_effects.gd")
const Target := Vector3i(3,3,0)
var failures := 0

# Controlled island arena with an armoured shooter, two wounded drones
# and a fourth drone beyond both blast radii.

func _initialize():
	run.call_deferred()

func check(ok: bool, label: String):
	print("PASS " if ok else "FAIL ", label)
	if not ok:
		failures += 1

func build(state = null, melee := false, airborne := false):
	var m := TftdMapNode.new()
	root.add_child(m)
	m.load_map_block(preload("res://basescape/ui_kit.gd").root(), PackedStringArray(preload("res://geoscape/terrain_gallery.gd").BANKS.ISLAND), "ISLAND09", 0)
	if state == null:
		var dims := Vector3i(m.get_map_cols(), m.get_map_rows(), 4)
		var fog := PackedByteArray()
		fog.resize(dims.x*dims.y*dims.z)
		fog.fill(255)
		state = {"shape":dims, "fog":fog, "seen":fog, "units":[]}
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
		for i in 4:
			var pos = [Vector3i(1,3,0),Target,Target+Vector3i.DOWN,Vector3i(dims.x-1,dims.y-1,0)][i]
			if airborne: pos.z = 1
			if melee and i==0: pos = Target + Vector3i.LEFT
			var hp := 140 if i == 0 else 1
			state.units.append(["CALCIN" if melee and i==0 else "BIODRON",pos,2,800,80,hp,140,false,0,PackedByteArray([0,0,0,0,0,0]),true,false,false,true,0,250 if i==0 else 0,200,0,120,100,0 if i==0 else 1,PackedInt32Array(),"Drone%d"%i,Vector3.ZERO,0])
		state.selected = 0
	if not m.restore_tactical(state):
		push_error("Invalid fixture")
		quit(2)
	return m

func run():
	var m = build()
	var fx := Effects.new()
	fx.battlefield = m
	root.add_child(fx)
	var result := {}
	for i in 12:
		result = m.unit_fire(m.get_units()[0], Target, true)
		if result.has("drone_blasts"): break

	var bursts: Array = result.get("drone_blasts",[])
	check(bursts.size()==2, "direct sonic kill and one secondary detonation")
	check(bursts.size()==2 and bursts[1].delay>bursts[0].delay, "secondary follows initial impact")
	check(m.get_units()[3].is_alive(), "outside blast range")
	check(result.get("destroyed",false), "terrain damaged")
	fx.play(result)
	for j in 50: await process_frame
	check(not fx._bursts.is_empty(), "blast animation runs")
	fx.free()
	m.free()
	m = build(null,false,true)
	for i in 12:
		result = m.unit_fire(m.get_units()[0], Target+Vector3i.BACK, true)
		if result.has("drone_blasts"): break
	bursts = result.get("drone_blasts",[])
	check(bursts.size()==2 and bursts[0].tile.z==1 and bursts[1].tile.z==1, "airborne chain stays at impact height")
	await process_frame
	m.free()
	m = build(null,true)
	for i in 10:
		var hit = m.unit_fire(m.get_units()[0],Target,false)
		if not m.get_units()[1].is_alive():
			check(not hit.has("drone_blasts") and m.get_units()[2].is_alive(), "melee kill is safe")
			break
	check(not m.get_units()[1].is_alive(), "melee attack landed")
	await process_frame
	m.free()
	for type in [2,5,1]:
		m = build()
		m.get_units()[1].set_meta("alien_role","BioDrone")
		var hit = m.explode_at(Target,120,type)
		check(not hit.has("drone_blasts") and not m.get_units()[1].is_conscious(), "excluded blast type %d"%type)
		if type==5: check(m.get_units()[1].is_alive() and m.get_units()[1].has_meta("captured"), "stun captures safely")
		await process_frame
		m.free()
	m = build()
	var unit = m.get_units()[0]
	var dest := Vector3i(2,3,0)
	check(m.unit_move(unit,dest), "drone moves")
	for i in 70: await process_frame
	fx = Effects.new()
	fx.battlefield = m
	root.add_child(fx)
	fx._update_drone_marks()
	check(fx._drone_marks.has(dest), "visible scorch mesh")
	fx.free()
	var save = m.tactical_snapshot()

	check(save.drone_trail.has(dest), "completed step scorches floor")
	check(unit.get_health()==140, "immune to own fire")
	m.free()
	m = build(save)
	check(m.tactical_snapshot().drone_trail == save.drone_trail, "trail survives restore")
	await process_frame
	m.free()
	print("DRONE FAILURES ",failures)
	quit(int(failures>0))
