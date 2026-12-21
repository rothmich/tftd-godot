extends SceneTree

func _initialize():
	run.call_deferred()

func run():
	var scene=load("res://scenes/starter.tscn").instantiate()
	root.add_child(scene)
	current_scene=scene
	for i in 5: await process_frame
	var m=scene._map
	var crew = m.get_units().filter(func(u):return u.get_faction()==0 and u.get_size()==1)
	assert(crew.size()>1)
	crew[0].take_damage(2000)
	m.debug_place_unit(crew[1],Vector3i(2,2,0))
	for i in 160: await process_frame
	scene._abort()
	var p=scene._result_panel
	assert(p.visible and p.heading.text=="Mission aborted")
	assert(p.people.size()==crew.size())
	assert(p.people[0].status=="Killed" and p.people[1].status=="Missing")
	assert(p.result.report.rows.has("X-COM operatives killed"))
	assert(p.result.report.rows.has("X-COM operatives missing in action"))
	p.show_page(1)
	p.show_page(1,0)
	p.show_page(2)
	p.show_page(0)
	await process_frame
	print("BATTLE ONLY PASS ",p.people.size()," operatives")
	quit()
