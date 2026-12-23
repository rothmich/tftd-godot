extends SceneTree

func _initialize(): run.call_deferred()

func key(code):
	var event=InputEventKey.new()
	event.keycode=code
	event.pressed=true
	root.push_input(event)
	event.pressed=false
	root.push_input(event)

func run():
	if DisplayServer.get_name()=="headless": root.size=Vector2i(1280,720)
	change_scene_to_file("res://geoscape/main_menu.tscn")
	await scene_changed
	var menu=current_scene
	menu._skirmish()
	var gen=menu.stack.back()
	gen.choose("Mission","CARGO_SHIP_P2")
	gen.choose("Transport","TRITON")
	var mission=gen.plan(42)
	mission.squad=3
	mission.crew=[]
	for i in 3:mission.crew.append({"id":i+1,"name":"Diver %d"%i,"stats":{"tu":60}})
	mission.vehicles=[]
	mission.loadout={"Jet Harpoon":2,"Harpoon Clip":2,"Thermal Tazer":1,"Chemical Flare":3}
	menu.start_skirmish(mission)
	await scene_changed
	for frame in 4: await process_frame
	var battle=current_scene
	var map=battle._map
	var screen=battle.get_node("SquadEquipment").get_child(0)
	var crew=screen.deployment_crew
	var model=screen.layouts
	model.path="user://layout_test_%d.json"%OS.get_process_id()
	model.read_templates(map.get_item_types())
	var flare=map.get_ground_items(crew[0].get_grid_pos()).filter(func(it):return it.type==27)[0]
	assert(map.inventory_move(crew[0],flare.id,9,3,1).ok)
	var source=model.capture(map,crew[0])
	assert(source.size()==2 and source[0].clip_type==3 and source[1].x==3 and source[1].y==1)
	screen._action(6)
	var field=screen._dialog_stack.get_child(1)
	field.text="Harpoon team"
	field.text_changed.emit(field.text)
	screen._dialog_stack.get_child(-1).get_child(-1).pressed.emit()
	assert(model.templates.has("Harpoon team"))
	model.read_templates(map.get_item_types())
	assert(model.templates["Harpoon team"]==source)
	assert(model.save_template("Harpoon team",source))
	assert(model.save_template("Empty",[]))
	model.read_templates(map.get_item_types())
	assert(model.templates.size()==2)
	DirAccess.remove_absolute(model.path)
	print("PASS named template, overwrite, disk reload and slot coordinates")
	screen._action(8)
	screen._action(2)
	screen._action(9)
	assert(model.capture(map,crew[1])==source and model.capture(map,crew[0])==source)
	screen._action(5)
	screen._action(7)
	var list=screen._dialog_stack.get_child(2)
	list.select(1)
	list.item_selected.emit(1)
	screen._dialog_stack.get_child(-1).get_child(-1).pressed.emit()
	assert(model.capture(map,crew[1])==source)
	screen._action(1)
	screen._action(10)
	screen._dialog_stack.get_child(-1).get_child(-1).pressed.emit()
	assert(is_instance_valid(screen._dialog))
	var details=screen._dialog_stack.get_child(2).text

	assert(details.contains(str(crew[2].name).replace("_"," ")) and details.contains(map.get_item_types()[2].name))
	screen._dismiss()
	assert(model.capture(map,crew[0])==source and model.capture(map,crew[1])==source)
	assert(model.capture(map,crew[2])==[source[1]])
	assert(map.get_ground_items(crew[0].get_grid_pos()).size()==1)
	for u in crew:assert(u.get_tu()==60)
	print("PASS copy, paste, load and apply all with limited supplies")
	var unloaded=source.duplicate(true)
	unloaded[0].clip_type=-1
	screen._apply_template(unloaded)
	assert(model.capture(map,crew[0])==unloaded)
	screen._apply_template(source)
	assert(model.capture(map,crew[0])==source)
	assert(map.get_ground_items(crew[0].get_grid_pos()).size()==1)
	print("PASS real ammo unloaded and reloaded")
	var state=preload("res://geoscape/geo_state.gd").new_campaign(1)
	for i in 3:state.soldiers[i].id=i+1
	var prefs=preload("res://scripts/equipment_layouts.gd").new()
	var plan={"deployment":"PORT_TERROR"}
	assert(prefs.restore_preferences(map,crew,state,plan).is_empty())
	prefs.remember(map)
	var copy=preload("res://geoscape/geo_state.gd").from_dict(JSON.parse_string(state.to_json()))
	assert(copy.soldiers[0].equipment_layout==source)
	copy.soldiers[2].equipment_layout=source.duplicate(true)
	screen._action(5)
	var again=preload("res://scripts/equipment_layouts.gd").new()
	assert(again.restore_preferences(map,crew,copy,plan).size()==1)
	assert(again.capture(map,crew[0])==source)
	again.remember(map)
	assert(copy.soldiers[2].equipment_layout==source)
	assert(again.restore_preferences(map,crew,copy,{"stage_inventory":{}}).is_empty())
	print("PASS campaign save and load, preference recall and shortage retention")
	screen._action(0)
	await process_frame
	assert(map.apply_equipment_layouts([crew[0]],[[]]).is_empty())
	assert(model.capture(map,crew[0])==source)
	print("PASS no in-combat template access")
	# Return via a real campaign scene, where the deployment screen owns the preference state.
	mission.skirmish=false
	mission.loadout["Jet Harpoon"]=3
	mission.loadout["Harpoon Clip"]=3
	Engine.set_meta("tftd_geo_state",copy)
	Engine.set_meta("tftd_mission",mission)
	change_scene_to_file("res://scenes/battle.tscn")
	await scene_changed
	for frame in 3:await process_frame
	battle=current_scene
	map=battle._map
	screen=battle.get_node("SquadEquipment").get_child(0)
	for u in screen.deployment_crew:
		assert(model.capture(map,u)==source)
	screen._action(5)
	screen._action(0)
	assert(copy.soldiers[0].equipment_layout.is_empty())
	assert(copy.soldiers[1].equipment_layout==source)
	print("PASS campaign deployment restores preferred gear and remembers edits")
	Engine.remove_meta("tftd_geo_state")
	Engine.remove_meta("tftd_mission")
	quit()
