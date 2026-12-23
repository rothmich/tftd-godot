extends SceneTree

func _initialize(): run.call_deferred()

func run():
	var map=TftdMapNode.new()
	root.add_child(map)
	map.load_map_block(preload("res://basescape/ui_kit.gd").root(),PackedStringArray(["BLANKS","SAND","WEEDS","CORAL","ROCKS"]),"CORAL00",1)
	var bodies=[]
	for facing in 8:
		for strength in [42,180]:
			var unit=map.create_unit("LOBSTER",Vector3i(facing,1,0),facing)
			root.add_child(unit)
			bodies.append(unit)
			unit.set_death_delay(.15)
			unit.set_death_blow(Vector3(.2,0,-1),strength)
			unit.take_damage(999)
			assert(unit.is_dying() and not unit.has_node("Spill"))
	for i in 12: await process_frame
	for unit in bodies: assert(unit.is_dying() and not unit.has_node("Spill"))
	for i in 120: await process_frame
	for unit in bodies:
		assert(not unit.is_alive() and not unit.is_dying())
		var span=unit.get_body_extent()
		assert(span.is_finite() and abs(span.x)<.1 and span.y<2.0)
		assert(unit.has_node("Spill"))
		unit.free()
	print("PASS 16 Lobsterman falls, delayed hits and floor contact")
	quit()
