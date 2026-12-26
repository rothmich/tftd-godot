extends SceneTree
# Skirmish loadouts: saved by name from the mission generator, picked from its pulldown, and each aquanaut's kit
# remembered from the battle's inventory screen for the next skirmish.
const Skirmish=preload("res://geoscape/skirmish.gd")
const Layouts=preload("res://scripts/equipment_layouts.gd")
var fails:=0

func check(ok:bool, what:String) -> void:
	if not ok:
		fails+=1
		print("FAIL ",what)

func _initialize(): run.call_deferred()
func run():
	# Keep the player's own files out of the way.
	for path in [Skirmish.LOADOUTS, Skirmish.SAVE]:
		if FileAccess.file_exists(path): DirAccess.rename_absolute(path,path+".testkeep")
	var menu=load("res://geoscape/main_menu.tscn").instantiate()
	root.add_child(menu)
	current_scene=menu
	for i in 5: await process_frame
	var gen=Skirmish.new(menu,false)
	menu.push(gen)
	for i in 2: await process_frame
	check(gen.loadout_name()=="Custom","a fresh squad is Custom")
	# A first squad: Triton, an SWS, three aquanauts in Plastic Aqua Armour, rifles.
	gen.choose("Transport","TRITON")
	for s in gen.state.soldiers: s.craft=-1
	check(gen.Ops.load_vehicle(gen.state,gen.base,gen.craft,"Coelacanth/Gas Cannon",1)==1,"an SWS aboard")
	for i in 3:
		gen.Ops.toggle_crew(gen.state,gen.craft,gen.state.soldiers[i])
		gen.state.soldiers[i].armour="Plastic Aqua Armour"
	gen.Ops.load_craft(gen.base,gen.craft,"Sonic-Blasta Rifle",3)
	gen.Ops.load_craft(gen.base,gen.craft,"Blasta Power Clip",6)
	gen.kits={"1":[{"type":3,"container":2,"x":0,"y":0,"clip_type":-1,"fuse":-1}]}
	check(gen.save_loadout("Assault")=="","saving Assault")
	check(gen.loadout_name()=="Assault","the squad shows its loadout's name")
	var assault=JSON.stringify(gen.setup_data(),"",true)
	# A second squad: Hammerhead, five aquanauts, dart guns.
	gen.choose("Transport","HAMMER")
	for s in gen.state.soldiers: s.craft=-1
	for i in range(5,10): gen.Ops.toggle_crew(gen.state,gen.craft,gen.state.soldiers[i])
	gen.Ops.load_craft(gen.base,gen.craft,"Dart Gun",5)
	gen.kits={}
	check(gen.loadout_name()=="Custom","a changed squad is Custom")
	check(gen.save_loadout("Scouts")=="","saving Scouts")
	check(gen.save_loadout("Custom")!="" and gen.save_loadout("  ")!="","Custom and blank are not names")
	# The pulldown lists both; a click loads one exactly as saved.
	var picker=Skirmish.LoadoutPicker.new(menu,gen)
	menu.push(picker)
	for i in 2: await process_frame
	check(picker.hot.any(func(h): return h.id=="Assault") and picker.hot.any(func(h): return h.id=="Scouts"),"the pulldown lists the loadouts")
	picker._pick("Assault")
	check(menu.stack.back()==gen,"picking closes the pulldown")
	check(gen.loadout_name()=="Assault","Assault picked")
	check(JSON.stringify(gen.setup_data(),"",true)==assault,"Assault comes back exactly")
	check(gen.options.Transport=="TRITON" and gen.craft.vehicles.size()==1 and gen.Ops.crew_of(gen.state,gen.craft).size()==3,"craft, SWS and crew")
	check(gen.state.soldiers[0].armour=="Plastic Aqua Armour" and gen.craft.items.get("Blasta Power Clip",0)==6,"armour and cargo")
	check(gen.base.stores.get("Dart Gun",0)==80,"the Scouts' cargo went back to the stores")
	# The loadouts survive a new generator (read from the file).
	var again=Skirmish.new(menu,false)
	check(again.loadouts.has("Assault") and again.loadouts.has("Scouts"),"loadouts read back")
	again.apply_loadout(again.loadouts.Scouts)
	check(again.loadout_name()=="Scouts" and again.options.Transport=="HAMMER" and again.Ops.crew_of(again.state,again.craft).size()==5,"Scouts in a new generator")
	# Naming: typed letters, then Save; Delete takes one away.
	menu.push(Skirmish.LoadoutPicker.new(menu,gen))
	gen.Ops.load_craft(gen.base,gen.craft,"Medi-Kit",1) # a squad unlike the saved ones
	var name_box=Skirmish.NameLoadout.new(menu,gen,"Custom")
	menu.push(name_box)
	for c in "Night":
		var e:=InputEventKey.new()
		e.pressed=true
		e.unicode=c.unicode_at(0)
		name_box.typed(e)
	name_box._ok()
	check(menu.stack.back()==gen,"saving closes the name box and the pulldown")
	check(gen.loadouts.has("Night") and gen.loadout_name()=="Night","Night saved")
	gen.delete_loadout("Night")
	check(not gen.loadouts.has("Night") and not Skirmish.read_loadouts().has("Night"),"Night deleted")
	# The kits go into the mission by soldier id and come back by roster place.
	gen.apply_loadout(gen.loadouts.Assault)
	var file:=FileAccess.open(Skirmish.SAVE,FileAccess.WRITE)
	file.store_string(JSON.stringify(gen.setup_data()))
	file.close()
	var m=gen.plan(7)
	var id1:=str(gen.state.soldiers[1].id)
	check(m.skirmish_kits.has(id1) and m.skirmish_kits[id1].equipment_layout[0].type==3,"the kit rides with the mission")
	m.skirmish_kits[id1].equipment_layout=[{"type":4,"container":3,"x":0,"y":0,"clip_type":-1,"fuse":-1}]
	Skirmish.store_kits(m)
	var saved=JSON.parse_string(FileAccess.get_file_as_string(Skirmish.SAVE))
	check(saved.kits.has("1") and int(saved.kits["1"][0].type)==4,"the inventory screen's kit is kept by roster place")
	var next=Skirmish.new(menu,true)
	check(next.kits.has("1") and next.kits["1"][0].type==4,"the next skirmish starts with it")
	# The battle side: a skirmish mission's kits are used and written back (no campaign needed).
	menu.start_skirmish(next.plan(9))
	for i in 10: await process_frame
	var map=current_scene._map
	var crew:=[]
	for u in map.get_units():
		if u.has_meta("soldier_id") and int(u.get_meta("soldier_id"))>=0: crew.append(u)
	var mission:Dictionary=Engine.get_meta("tftd_mission")
	var layouts=Layouts.new()
	layouts.restore_preferences(map,crew,null,mission)
	check(mission.skirmish_kits.size()>=crew.size(),"every aquanaut has a kit record")
	layouts.remember(map)
	var kept=JSON.parse_string(FileAccess.get_file_as_string(Skirmish.SAVE))
	check(kept.kits.size()==crew.size() and crew.size()==3,"remember() keeps every aquanaut's kit (%d of %d)" % [kept.kits.size(),crew.size()])
	print("loadouts ",gen.loadouts.keys()," crew ",crew.size())
	current_scene._aborted=true
	current_scene._back_to_geoscape()
	for i in 5: await process_frame
	for path in [Skirmish.LOADOUTS, Skirmish.SAVE]:
		if FileAccess.file_exists(path): DirAccess.remove_absolute(path)
		if FileAccess.file_exists(path+".testkeep"): DirAccess.rename_absolute(path+".testkeep",path)
	print("FAILS=",fails)
	quit(1 if fails else 0)
