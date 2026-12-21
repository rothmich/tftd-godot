extends SceneTree
const Geo = preload("res://geoscape/geo_state.gd")
const Report = preload("res://geoscape/debrief.gd")

func _initialize():
	run.call_deferred()

func capture(page):
	for i in 4: await process_frame
	if not OS.get_cmdline_user_args().is_empty() and OS.get_cmdline_user_args()[0].is_absolute_path():
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0].path_join(page+".png"))

func run():
	for pair in [[-200,"Terrible"],[-199,"Poor"],[0,"Poor"],[1,"OK"],[200,"OK"],[201,"Good"],[500,"Good"],[501,"Excellent"]]:
		assert(Report.rating(pair[0])==pair[1])
	var previous = {"outcome":"won","salvage":{"Sonic Pistol":2,"Zrbite":50}}
	assert(Report.tally({},previous,[],{"soldiers":[],"researched":["Sonic Pistol"]}).points==5)
	assert(Report._loss_value({"rank":"Ensign","missions":7})==28)
	var state = Geo.new_game(0)
	var craft = state.crafts[0]
	var site = state.sites[0]
	craft.target={"kind":"site","id":site.id}
	var m = state.mission_for(craft)
	m.seed=1103
	m.crash_seed=0
	m.alien_roster[0].items=[38,39,39]
	Engine.set_meta("tftd_mission",m)
	Engine.set_meta("tftd_geo_state",state)
	var scene = load("res://scenes/battle.tscn").instantiate()
	root.add_child(scene)
	current_scene=scene
	for i in 10: await process_frame
	var units = scene._map.get_units()
	var crew = units.filter(func(u):return u.get_faction()==0)
	var enemies = units.filter(func(u):return u.get_faction()==1)
	crew[0].set_meta("career",{"firing":12,"reactions":3,"kills":1})
	crew[1].set_meta("career",{"bravery":11,"throwing":7})
	crew[1].take_damage(crew[1].get_armor()+6)
	for a in enemies:
		a.set_meta("killed_by",0)
		a.take_damage(2000)
	var old = state.soldiers.duplicate(true)
	scene._check_win_loss()
	for i in 350:
		if scene._result_panel.visible: break
		await process_frame
	var panel = scene._result_panel
	assert(panel.visible)
	var r:Dictionary=scene._final_result
	assert(r.outcome=="won" and r.report.kills==enemies.size())
	var points := 0
	for v in r.report.rows.values(): points += int(v.points)
	assert(points==r.report.points)
	assert(state.soldiers==old)
	assert(panel.people.size()==crew.size())
	var rows:Array=panel.people.duplicate(true)
	assert(rows[0].after.firing>rows[0].before.firing)
	await capture("score")
	panel.tabs.get_child(1).pressed.emit()
	await capture("stats")
	panel.show_page(1,0)
	await capture("chart")
	panel.tabs.get_child(2).pressed.emit()
	await capture("recovery")
	assert(state.soldiers==old)
	assert(Report.personnel(m,r,state,true)[0].before==rows[0].before)
	var second=Report.tally({"prior":r},{"outcome":"won","salvage":{"Zrbite":50}},[])
	assert(second.points==points+5 and r.report.points==points)
	panel.actions.get_child(0).pressed.emit()
	for i in 10: await process_frame
	for row in rows:
		var p=state.soldiers.filter(func(u):return u.name==row.name)[0]
		assert(p.stats==row.after and p.rank==row.rank and p.missions==1)
		if p.recovery_days>0: assert(row.status=="Wounded · %d d"%p.recovery_days)
	print("DEBRIEF PASS ",rows.size()," aquanauts, ",points," points")
	quit()
