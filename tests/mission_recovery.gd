extends SceneTree
const Geo=preload("res://geoscape/geo_state.gd")
const Ops=preload("res://basescape/base_ops.gd")
const Research=preload("res://basescape/base_research.gd")
const Battle=preload("res://scripts/battle_controller.gd")
var failures=0
func check(value,label):
	if not value:
		print("FAIL ",label)
		failures+=1
func _initialize():run.call_deferred()
func run():
	var s=Geo.new_game(0)
	var b=s.bases[0]
	Ops.ensure(s,b)
	b.fac.append({"type":"Alien Containment","days":0,"x":5,"y":5})
	var c=s.crafts[0]
	c.items={"Sonic Cannon":1,"Cannon Power Clip":1,"Thermal Tazer":1,"Jet Harpoon":7,"Harpoon Clip":7}
	var site=s.sites[0]
	site.merge({"kind":"crash","terrain":"CORAL","race":"AQUATOID","month":0,"depth":1,"uso_type":"Survey Ship"},true)
	c.target={"kind":"site","id":site.id}
	var mission=s.mission_for(c)
	mission.seed=1103
	mission.crash_seed=0
	mission.alien_roster[0].items=[38,39,39]
	Engine.set_meta("tftd_mission",mission)
	var scene=load("res://scenes/battle.tscn").instantiate()
	var map=scene.get_node("TftdMapNode")
	scene.remove_child(map)
	scene.free()
	root.add_child(map)
	await process_frame
	await process_frame
	var enemy=map.get_units().filter(func(u):return u.get_faction()==1)[0]
	var controller=Battle.new()
	controller._map=map
	controller._result_label=Label.new()
	controller.add_child(controller._result_label)
	map.explode_at(enemy.get_grid_pos(),255,5)
	var win=controller._mission_result(mission)
	print("RESULT ",win)
	check(win.outcome=="won" and win.captives==["Aquatoid Soldier"],"live rank")
	check(not win.salvage.has("Aquatoid Corpse"),"no duplicate corpse")
	check(win.salvage.get("Sonic Pistol")==1 and win.salvage.get("Pistol Power Clip")==2,"gun and loaded/spare clips")
	check(not win.salvage.has("Sonic Cannon") and win.returned==c.items,"returned issue")
	check(win.salvage.get("Aqua Plastics",0)>0,"components")
	controller._result_label.text="MISSION ABORTED"
	var abort=controller._mission_result(mission)
	check(abort.captives.is_empty() and abort.salvage.is_empty(),"abort")
	var full=Geo.from_json(s.to_json())
	var other=full.bases[0]
	other.stores["Aquatoid Medic"]=Ops.capacity(other,"aliens")
	full.apply_result(win)
	check(full.containment_shortfall==1 and not full.recovery.has("Aquatoid Soldier") and full.recovery.has("Sonic Pistol"),"full containment")
	var before=b.stores.duplicate()
	s.apply_result(win)
	check(Research.can_start(s,b,"Aquatoid Soldier"),"available for interrogation")
	for key in win.salvage:
		check(int(b.stores.get(key,0))-int(before.get(key,0))==win.salvage[key],key)
	var saved=Geo.from_json(s.to_json())
	saved.apply_result(win)
	check(saved.bases[0].stores==b.stores,"idempotent and persistent")
	var found=false
	for z in map.get_level_count():
		for y in map.get_map_rows():
			for x in map.get_map_cols():
				var pos=Vector3i(x,y,z)
				if map.get_tile_part_names(pos)[3]=="UINT2_05":
					map.set_tile_part(pos,3,0)
					found=true
	var damaged=controller._recovered_items(mission.loadout).salvage
	check(found and not damaged.has("Zrbite") and not damaged.has("Ion-Beam Accelerators"),"destroyed source")
	controller.free()
	map.free()
	Engine.remove_meta("tftd_mission")
	print("Recovery failures ",failures)
	quit(failures)
