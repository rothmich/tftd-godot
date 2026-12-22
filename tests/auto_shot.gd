extends SceneTree
# Isolate mouse modifiers from camera projection in the input test.
class FixedPick extends Camera3D:
	var tile: Vector3i
	func tile_at(_position): return tile
	func is_scroll_click(_position): return false

const Stages=preload("res://geoscape/stages.gd")
const Stock=preload("res://scripts/map_loader.gd").STOCK_IDS
func _initialize(): run.call_deferred()

func run():
	var m={"deployment":"CARGO_SHIP_P2","terrain":"CARGO","difficulty":1,"month":1,"seed":312,"squad":6,"depth":0,
		"crew":[],"loadout":{},"stage_inventory":{}}
	var cases=[[2,3,40,40,9],[8,9,0,0,8],[16,47,30,30,8],[17,48,40,50,8],[2,3,40,40,2],[4,5,0,0,6]]
	for i in cases.size():
		var row=cases[i]
		m.crew.append({"id":i+1,"stats":{"tu":60,"firing":80}})
		for idx in [row[0],row[1]]:
			var label=Stock.find_key(idx)
			m.loadout[label]=m.loadout.get(label,0)+1
		m.stage_inventory[str(i+1)]=[{"type":row[0],"container":2,"x":0,"y":0,"clip_type":row[1],"clip_rounds":row[4],"fuse":-1,"rounds":0}]
	m.alien_roster=Stages.Progress.roster(m,1,1)
	Engine.set_meta("tftd_mission",m)
	var scene=load("res://scenes/battle.tscn").instantiate()
	root.add_child(scene)
	current_scene=scene
	for frame in 4:await process_frame
	var map=scene._map
	var crew=map.get_units().filter(func(u):return u.get_faction()==0)
	var shots=[]
	map.shot_fired.connect(func(_u,r):shots.append(r.burst_index))
	for i in cases.size():
		var row=cases[i]
		var u=crew[i]
		scene._select_unit(u)
		var info=map.auto_shot_info(u)
		scene._show_hand_menu(2)
		var menu=scene._shots_menu.stack.get_children().filter(func(b):return b.get_child(0).text=="Auto Shot")
		print("Weapon ",row[0]," ",info," auto entries ",menu.size())
		if row[0]==8:
			assert(map.weapon_blocked_on_land(u) and scene._cost_label.text==scene.WATER_ONLY)
			assert(not map.fire_auto_shot(u.get_grid_pos()+Vector3i.RIGHT,true).fired)
			assert(map.get_unit_items(u)[0].clip_rounds==8 and u.get_tu()==60)
		if row[2]==0:
			assert(menu.is_empty() and info.is_empty())
			scene._shots_menu.hide()
			continue
		assert(menu.size()==1 and info.tu==row[2]*60/100 and info.chance==row[3]*80/100)
		menu[0].pressed.emit()
		assert(scene._fire_mode==4)
		var tile=Vector3i(u.get_grid_pos().x,0,3)
		var before=u.get_tu()
		shots.clear()
		if i == 0:
			# A squadmate between shooter and target must veto the entire burst.
			var positions = [crew[0].get_grid_pos(), crew[1].get_grid_pos(), crew[2].get_grid_pos()]
			for j in 3:
				map.debug_place_unit(crew[j], Vector3i(2+j, 2, 3))
			var blocked = map.fire_auto_shot(crew[2].get_grid_pos())
			assert(not blocked.fired and blocked.get("blocked", false) and shots.is_empty())
			assert(u.get_tu()==before and map.get_unit_items(u)[0].clip_rounds==row[4])
			var camera = scene._cam
			var pick = FixedPick.new()
			scene._cam = pick
			pick.tile = crew[2].get_grid_pos()
			var click = InputEventMouseButton.new()
			click.button_index = MOUSE_BUTTON_LEFT
			click.pressed = true
			scene._unhandled_input(click)
			assert(scene._cost_label.text.begins_with("Line of fire blocked") and shots.is_empty())
			for j in 3:
				map.debug_place_unit(crew[j], positions[j])
			pick.tile = tile
			scene._unhandled_input(click)
			assert(shots.is_empty() and u.get_tu() == before)
			click.ctrl_pressed = true
			scene._unhandled_input(click)
			scene._cam = camera
			pick.free()
			assert(shots.size() == 3 and u.get_tu() == before-info.tu)
			assert(map.get_unit_items(u)[0].clip_rounds == row[4]-3)
			print("BLOCKED AND CTRL-CLICK PASS")
			await create_timer(.35).timeout
			shots.clear()
			var second = map.fire_auto_shot(tile, true)
			assert(second.fired and shots.size()==3)
			assert(not map.fire_auto_shot(tile, true).fired and map.get_unit_items(u)[0].clip_rounds==3)
			await create_timer(.35).timeout
			continue
		var result=map.fire_auto_shot(tile, true)
		var count=mini(3,row[4])
		assert(result.fired and result.rounds==count and shots.size()==count)
		assert(u.get_tu()==before-info.tu and map.get_unit_items(u)[0].clip_rounds==row[4]-count)
		await create_timer(.35).timeout
		assert(scene._burst_pending==0)
		if i==4:assert(map.auto_shot_info(u).is_empty())
	print("AUTO SHOT PASS")
	scene._battle_over=true
	scene._abort()
	var buttons=scene._result_panel.actions
	assert(buttons.get_child(0).text=="Continue" and buttons.get_child(1).text=="Main Menu")
	Engine.set_meta("tftd_geo_state",preload("res://geoscape/geo_state.gd").new_campaign())
	buttons.get_child(1).pressed.emit()
	var confirm=scene.get_children().filter(func(c):return c is ConfirmationDialog and c.visible).back()
	confirm.confirmed.emit()
	for frame in 5:await process_frame
	assert(current_scene.scene_file_path=="res://geoscape/main_menu.tscn" and not Engine.has_meta("tftd_mission"))
	print("RESULT MENU PASS")
	quit()
