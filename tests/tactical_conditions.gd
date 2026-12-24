extends SceneTree

func _initialize(): run.call_deferred()

func run():
	var scene=load("res://scenes/main.tscn").instantiate()
	var m=scene.get_node("TftdMapNode")
	m.map_name="CORAL01"
	m.alien_race="DEEPONE"
	root.add_child(scene)
	for j in 4:await process_frame
	var units=m.get_units()
	var u=units[0]
	var deep=units.filter(func(v):return v.get_type_key()=="DEEPONE")[0]
	var spot=u.get_grid_pos()
	for delta in [Vector3i.RIGHT,Vector3i.LEFT,Vector3i.UP,Vector3i.DOWN]:
		if not m.is_standable(spot+delta) or m.unit_at(spot+delta):continue
		m.debug_place_unit(deep,spot+delta)
		m.unit_turn(u,spot+delta)
		deep.set_facing((u.get_facing()+4)%8)
		if m.can_see(deep,u):break
	assert(m.can_see(deep,u))
	scene._map.turn_changed.disconnect(scene._on_turn_changed)
	m.end_turn()
	deep.set_meta("campaign_stats",{"psi_skill":200,"psi_strength":200})
	assert(m.molecular_attack(deep,u,false)==1)
	assert(scene._notice_list and "MOLECULAR CONTROL" in scene._notice_list.get_child(0).text)
	for v in units:
		if v.get_faction()==1 and v!=u:
			v.set_meta("panic_action","freeze")
			v.panic_action(false)
	var tu=u.get_tu()
	scene._ai.alien_turn_finished.disconnect(scene._on_alien_turn_finished)
	await scene._ai.run_alien_turn()
	assert(u.get_tu()<tu)
	m.end_turn()
	assert(u.get_faction()==0 and not u.has_meta("original_side"))
	print("PASS control announced, soldier acts for aliens and returns")
	for v in units:
		if v.get_faction()==1:v.set_meta("stun_points",0)
	for action in ["freeze","berserk","flee"]:
		u.set_meta("panic_action",action)
		await scene._resolve_panic(u)
		assert(u.get_tu()==0 and not u.has_meta("panic_action"))
	print("PASS panic actions resolve")
	deep.name = "Deep One Terrorist"
	deep.visible = true
	for condition in ["Unconscious", "Regained consciousness"]:
		scene._condition_changed(condition, deep)
		assert(scene._notice_list.get_children().back().text == "Alien   •   " + condition.to_upper())
	assert(deep.name == "Deep One Terrorist")
	print("PASS alien status notices hide rank")
	scene.queue_free()
	await process_frame
	quit()
