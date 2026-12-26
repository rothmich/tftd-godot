extends SceneTree
# Skirmish loadout presets: Low, Medium and High tech and Molecular control, picked from the mission generator's
# pulldown, each setting the armour, the SWS and the cargo; and each aquanaut's kit remembered from the battle's
# inventory screen for the next skirmish.
const Skirmish=preload("res://geoscape/skirmish.gd")
const Layouts=preload("res://scripts/equipment_layouts.gd")
var fails:=0

func check(ok:bool, what:String) -> void:
	if not ok:
		fails+=1
		print("FAIL ",what)

func _initialize(): run.call_deferred()
func run():
	if FileAccess.file_exists(Skirmish.SAVE): DirAccess.rename_absolute(Skirmish.SAVE,Skirmish.SAVE+".testkeep")
	var menu=load("res://geoscape/main_menu.tscn").instantiate()
	root.add_child(menu)
	current_scene=menu
	for i in 5: await process_frame
	var gen=Skirmish.new(menu,false)
	menu.push(gen)
	for i in 2: await process_frame
	check(gen.loadout_name()=="Custom","a fresh squad is Custom")
	# Every preset names only things the stores hold, and fits the craft.
	for title in gen.PRESETS:
		var spec:Dictionary=gen.PRESETS[title]
		check(spec.armour in gen.Rules.ARMOURS and spec.sws in gen.Rules.PLATFORMS,title+": armour and SWS exist")
		for row in spec.items: check(row[0] in gen.Stock,title+": "+row[0]+" is stocked")
	# The pulldown lists the four; a click sets the squad.
	gen.Ops.load_vehicle(gen.state,gen.base,gen.craft,"Coelacanth/Gas Cannon",1)
	var picker=Skirmish.PresetPicker.new(menu,gen)
	menu.push(picker)
	for i in 2: await process_frame
	check(gen.PRESETS.keys().all(func(t): return picker.hot.any(func(h): return h.id==t)),"the pulldown lists the presets")
	picker._pick("High tech")
	check(menu.stack.back()==gen,"picking closes the pulldown")
	var crew:int=gen.Ops.crew_of(gen.state,gen.craft).size()
	check(gen.loadout_name()=="High tech","High tech shown")
	check(gen.state.soldiers.all(func(s): return s.armour=="Ion Armour"),"everyone in Ion Armour")
	check(gen.craft.vehicles==["Displacer/Sonic"],"the SWS is a Displacer/Sonic")
	check(gen.craft.items.get("Sonic-Blasta Rifle",0)==crew and gen.craft.items.get("Blasta Power Clip",0)==crew,"a rifle and one clip each (%d aboard)" % crew)
	check(not gen.craft.items.has("Dart Gun"),"no starting weapons aboard")
	check(gen.Ops.equipment_count(gen.craft)<=80,"fits the craft")
	# Low tech on the same squad swaps it all back.
	gen.apply_preset("Low tech")
	check(gen.craft.vehicles==["Coelacanth/Gas Cannon"] and gen.state.soldiers[0].armour=="Diving Suit","Low tech SWS and armour")
	check(gen.craft.items.get("Gas Cannon",0)==crew and not gen.craft.items.has("Jet Harpoon") and not gen.craft.items.has("Sonic-Blasta Rifle"),"a Gas Cannon each, no harpoons, no sonics")
	check(gen.base.stores.get("Sonic-Blasta Rifle",0)==80,"the sonics went back to the stores")
	# Molecular control: M.C. Disruptors and a reader.
	gen.apply_preset("Molecular control")
	check(gen.craft.items.get("M.C. Disruptor",0)>=1 and gen.craft.items.get("M.C. Reader",0)==1,"M.C. gear aboard")
	check(gen.state.soldiers[0].armour=="Magnetic Ion Armour" and gen.craft.vehicles==["Displacer/Sonic"],"Magnetic Ion Armour and a Displacer/Sonic")
	# A big squad: everything scaled to fit 80 places, at least one of each.
	gen.choose("Transport","LEVIATH")
	for s in gen.state.soldiers: s.craft=-1
	for i in 26: gen.Ops.toggle_crew(gen.state,gen.craft,gen.state.soldiers[i])
	gen.apply_preset("Medium tech")
	var big:int=gen.Ops.crew_of(gen.state,gen.craft).size()
	check(big>20 and gen.Ops.equipment_count(gen.craft)<=80,"%d aboard, %d items" % [big,gen.Ops.equipment_count(gen.craft)])
	check(gen.PRESETS["Medium tech"].items.all(func(r): return gen.craft.items.get(r[0],0)>=1),"at least one of each")
	# Changing the squad makes it Custom; the setup save keeps the preset's name.
	gen.Ops.load_craft(gen.base,gen.craft,"Gauss Rifle Clip",-1)
	check(gen.loadout_name()=="Custom","a changed squad is Custom")
	gen.apply_preset("Medium tech")
	var again=Skirmish.new(menu,false)
	again.restore(JSON.parse_string(JSON.stringify(gen.setup_data())))
	check(again.loadout_name()=="Medium tech","the preset's name survives a restart")
	# Kits: forgotten by a preset, carried by the mission, kept by roster place after the battle.
	gen.kits={"1":[{"type":3,"container":2,"x":0,"y":0,"clip_type":-1,"fuse":-1}]}
	gen.apply_preset("High tech")
	check(gen.kits.is_empty(),"a preset forgets the old kits")
	gen.choose("Transport","TRITON")
	for s in gen.state.soldiers: s.craft=-1
	for i in 3: gen.Ops.toggle_crew(gen.state,gen.craft,gen.state.soldiers[i])
	gen.apply_preset("High tech")
	gen.kits={"1":[{"type":3,"container":2,"x":0,"y":0,"clip_type":-1,"fuse":-1}]}
	var file:=FileAccess.open(Skirmish.SAVE,FileAccess.WRITE)
	file.store_string(JSON.stringify(gen.setup_data()))
	file.close()
	var m=gen.plan(7)
	var id1:=str(gen.state.soldiers[1].id)
	check(m.skirmish_kits.has(id1) and m.skirmish_kits[id1].equipment_layout[0].type==3,"the kit rides with the mission")
	m.skirmish_kits[id1].equipment_layout=[{"type":4,"container":3,"x":0,"y":0,"clip_type":-1,"fuse":-1}]
	Skirmish.store_kits(m)
	var next=Skirmish.new(menu,true)
	check(next.kits.has("1") and next.kits["1"][0].type==4,"the next skirmish starts with the kit")
	check(next.loadout_name()=="High tech","kits do not change the preset's name")
	# The battle side: a skirmish's kits are used and written back (no campaign needed).
	menu.start_skirmish(next.plan(9))
	for i in 10: await process_frame
	var map=current_scene._map
	var units:=[]
	for u in map.get_units():
		if u.has_meta("soldier_id") and int(u.get_meta("soldier_id"))>=0: units.append(u)
	var mission:Dictionary=Engine.get_meta("tftd_mission")
	var layouts=Layouts.new()
	layouts.restore_preferences(map,units,null,mission)
	layouts.remember(map)
	var kept=JSON.parse_string(FileAccess.get_file_as_string(Skirmish.SAVE))
	check(kept.kits.size()==units.size() and units.size()==3,"remember() keeps every aquanaut's kit (%d of %d)" % [kept.kits.size(),units.size()])
	current_scene._aborted=true
	current_scene._back_to_geoscape()
	for i in 5: await process_frame
	if FileAccess.file_exists(Skirmish.SAVE): DirAccess.remove_absolute(Skirmish.SAVE)
	if FileAccess.file_exists(Skirmish.SAVE+".testkeep"): DirAccess.rename_absolute(Skirmish.SAVE+".testkeep",Skirmish.SAVE)
	print("FAILS=",fails)
	quit(1 if fails else 0)
