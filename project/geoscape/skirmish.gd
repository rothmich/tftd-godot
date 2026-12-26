extends "res://basescape/page.gd"
## OpenXcom NewBattleState settings. The temporary base stays on this menu.
const Geo := preload("res://geoscape/geo_state.gd")
const Crew := preload("res://basescape/pages_crew.gd")
const Tables := preload("res://geoscape/alien_tables.gd")
const Stages := preload("res://geoscape/stages.gd")
const Stock := preload("res://scripts/map_loader.gd").STOCK_IDS
const SAVE := "user://skirmish.json"
const LOADOUTS := "user://skirmish_loadouts.json" # name: the squad, its armour, SWS, cargo and each one's kit
const LOADOUT_MAX := 20
const WATER := ["CORAL","VOLC","SEABED","PIPES","PLANE","ATLAN","MU","GAL","MSUNK"]
const TERRAIN := {"CORAL":"Coral reef","VOLC":"Volcanic seabed","SEABED":"Seabed","PIPES":"Pipelines",
	"PLANE":"Aircraft wreck","ATLAN":"Atlantis","MU":"Mu","GAL":"Galleon","MSUNK":"Shipwreck",
	"PORT":"Port","ISLAND":"Island","CARGO":"Cargo ship","LINERT":"Cruise liner","LINERB":"Lower decks",
	"ALART":"Artifact site","GRUNGE":"Artifact interior","ENTRY":"Colony entrance","A_BASE":"Alien colony",
	"XBASES":"X-COM base","ALSHIP":"T'leth approach","LEVEL":"T'leth interior","CRYPT":"T'leth core"}
const FIXED := {"PORT_TERROR":"PORT","ISLAND_TERROR":"ISLAND","CARGO_SHIP_P1":"CARGO",
	"CRUISE_SHIP_P1":"LINERT","ARTIFACT_SITE_P1":"ALART","ALIEN_BASE_ASSAULT":"ENTRY","BASE_DEFENSE":"XBASES"}
const TITLES := {"CARGO_SHIP_P1":"Cargo ship - upper deck","CARGO_SHIP_P2":"Cargo ship - lower decks",
	"CRUISE_SHIP_P1":"Cruise liner - upper deck","CRUISE_SHIP_P2":"Cruise liner - lower decks",
	"ARTIFACT_SITE_P1":"Artifact site - approach","ARTIFACT_SITE_P2":"Artifact site - interior",
	"ALIEN_BASE_ASSAULT":"Alien colony - approach","ALIEN_COLONY_P2":"Alien colony - interior",
	"TLETH_P1":"T'leth - approach","TLETH_P2":"T'leth - interior","TLETH_P3":"T'leth - core"}
const SHADES := {"CARGO_SHIP_P2":0,"CRUISE_SHIP_P2":0,"ARTIFACT_SITE_P2":15,"ALIEN_BASE_ASSAULT":15,
	"ALIEN_COLONY_P2":0,"BASE_DEFENSE":8,"TLETH_P1":15,"TLETH_P2":15,"TLETH_P3":15}
const CRAFT := ["TRITON","HAMMER","LEVIATH"]
const RACES := ["AQUATOID","GILLMAN","LOBSTERMAN","TASOTH","MIXED_CREW","MIXED_CREW_2"]
const CONDITIONS := ["Random","Crashed","Intact"]
var craft: Dictionary
var kits := {} # roster index (as text): that aquanaut's kit, as the battle's inventory screen left it
var loadouts := {}
var options := {"Mission":"SURVEY_SHIP","Terrain":"CORAL","Transport":"TRITON","Depth":1,
	"Darkness":0,"Difficulty":1,"Alien race":"AQUATOID","Alien tech":0,"Sub condition":"Random"}

func _init(h, remember := true) -> void:
	super(h)
	pal = Kit.PAL_GEOSCAPE
	backpal = 4
	state = Geo.new_campaign(1)
	base = state.bases[0]
	craft = state.crafts[0]
	craft.vehicles = []
	base.stores = {}
	for item in Stock: base.stores[item] = 80
	for item in Rules.ARMOURS.values():
		if item!="": base.stores[item] = 30
	while state.soldiers.size()<30: Ops.new_soldier(state,base)
	# Existing equipment and personnel pages read their context from the menu host.
	h.state = state
	h.base = base
	set_craft(options.Transport)
	loadouts = read_loadouts()
	if remember and FileAccess.file_exists(SAVE):
		var data = JSON.parse_string(FileAccess.get_file_as_string(SAVE))
		if data is Dictionary: restore(data)

func terrain() -> String:
	return Stages.BANK.get(options.Mission,FIXED.get(options.Mission,options.Terrain))

func surface() -> bool:
	return terrain() in ["PORT","ISLAND","CARGO","LINERT","LINERB","XBASES"]

func is_sub() -> bool:
	return not FIXED.has(options.Mission) and not Stages.BANK.has(options.Mission)

func set_craft(key: String) -> void:
	options.Transport = key
	craft.type = key
	craft.name = Rules.TRANSPORTS[key].name
	var slots: int = Rules.TRANSPORTS[key].vehicles
	if options.Mission=="BASE_DEFENSE": slots = 0
	while craft.vehicles.size()>slots: Ops.load_vehicle(state,base,craft,craft.vehicles.back(),-1)
	# The defense map deploys people directly at garrison nodes, with no vehicle bays.
	for platform in Rules.PLATFORMS:
		if options.Mission=="BASE_DEFENSE": base.stores.erase(platform)
		else: base.stores[platform] = 4 - craft.vehicles.count(platform)
		var spec: Array = Rules.PLATFORM_AMMO[Rules.PLATFORMS[platform]]
		if spec[0] != "": base.stores[spec[0]] = int(base.stores.get(platform,0)) * int(spec[1])
	for person in Ops.crew_of(state,craft).slice(Ops.crew_space(craft)):
		person.craft = -1

func choices(key: String) -> Array:
	match key:
		"Mission": return Tables.DEPLOY.keys()
		"Terrain": return WATER if is_sub() else [terrain()]
		"Transport": return CRAFT
		"Depth": return [0] if surface() else [1,2,3]
		"Darkness": return [SHADES[options.Mission]] if SHADES.has(options.Mission) else range(16)
		"Difficulty": return range(Geo.LEVELS.size())
		"Alien race": return [Tables.FIXED[options.Mission]] if Tables.FIXED.has(options.Mission) else RACES
		"Alien tech": return range(Tables.LEVELS.size())
		"Sub condition": return CONDITIONS if is_sub() else ["N/A"]
	return []

func label(key: String, value) -> String:
	match key:
		"Mission": return TITLES.get(value,str(value).capitalize())
		"Transport": return Rules.TRANSPORTS[value].name
		"Terrain": return TERRAIN[value]
		"Difficulty": return Geo.LEVELS[value]
		"Alien race": return str(value).capitalize()
		"Depth": return "Surface" if value==0 else str(value)
		"Darkness": return "%d / 15" % value
		"Alien tech": return "%d / 9" % value
	return str(value)

func choose(key: String, value) -> void:
	options[key] = value
	if key in ["Transport","Mission"]: set_craft(options.Transport)

func randomize_options() -> void:
	for key in options:
		var values := choices(key)
		if values.size()>1: choose(key,values.pick_random())

func setup_data() -> Dictionary:
	var data := loadout_data()
	data.settings = options.duplicate()
	return data

## What a loadout keeps: the transport, who goes and in what armour, the SWS, the craft's cargo and each one's kit.
func loadout_data() -> Dictionary:
	return {"transport":options.Transport,"items":craft.items.duplicate(),"vehicles":craft.vehicles.duplicate(),
		"crew":state.soldiers.map(func(s): return [s.craft==craft.id,s.armour]),"kits":kits.duplicate(true)}

## The loadout's name if the squad is exactly as saved, else "Custom".
func loadout_name() -> String:
	var now := JSON.stringify(Geo.plain(loadout_data()),"",true)
	for title in loadouts:
		if JSON.stringify(loadouts[title],"",true)==now: return title
	return "Custom"

static func read_loadouts() -> Dictionary:
	if not FileAccess.file_exists(LOADOUTS): return {}
	var data = JSON.parse_string(FileAccess.get_file_as_string(LOADOUTS))
	if not data is Dictionary: return {}
	var out := {}
	for title in data:
		if data[title] is Dictionary and str(title).strip_edges()!="": out[str(title)] = Geo.plain(data[title])
	return out

func write_loadouts() -> bool:
	var file := FileAccess.open(LOADOUTS+".tmp",FileAccess.WRITE)
	if not file: return false
	var written := file.store_string(JSON.stringify(loadouts))
	file.close()
	return written and DirAccess.rename_absolute(LOADOUTS+".tmp",LOADOUTS)==OK

func save_loadout(title: String) -> String:
	title = title.strip_edges()
	if title=="" or title=="Custom": return "Choose a name first."
	if not loadouts.has(title) and loadouts.size()>=LOADOUT_MAX: return "No more room: delete a loadout first."
	loadouts[title] = Geo.plain(loadout_data())
	return "" if write_loadouts() else "The loadouts could not be saved."

func delete_loadout(title: String) -> void:
	if loadouts.erase(title): write_loadouts()

## The squad as a loadout has it: everyone off the craft first, then the SWS (they take crew room), the crew in
## roster order with their armour, the cargo and the kits.
func apply_loadout(data: Dictionary) -> void:
	if not data.get("crew") is Array or not data.get("items") is Dictionary or not data.get("vehicles") is Array: return
	if data.get("transport") in CRAFT and choices("Transport").size()>1: set_craft(data.transport)
	for person in state.soldiers: person.craft = -1
	while not craft.vehicles.is_empty(): Ops.load_vehicle(state,base,craft,craft.vehicles.back(),-1)
	for item in craft.get("items",{}).keys(): Ops.load_craft(base,craft,item,-int(craft.items[item]))
	for vehicle in data.vehicles:
		if vehicle in Rules.PLATFORMS and options.Mission!="BASE_DEFENSE": Ops.load_vehicle(state,base,craft,vehicle,1)
	for i in mini(data.crew.size(),state.soldiers.size()):
		var row = data.crew[i]
		if not row is Array or row.size()!=2: continue
		if row[0]: Ops.toggle_crew(state,craft,state.soldiers[i])
		if row[1] in Rules.ARMOURS: state.soldiers[i].armour = row[1]
	craft.items = {}
	for item in data.items:
		if item in Stock and typeof(data.items[item]) in [TYPE_INT,TYPE_FLOAT]:
			Ops.load_craft(base,craft,item,clampi(int(data.items[item]),0,80))
	kits = {}
	if data.get("kits") is Dictionary:
		for key in data.kits:
			if str(key).is_valid_int() and data.kits[key] is Array: kits[str(int(key))] = Geo.plain(data.kits[key])

## Called by the battle's inventory screen when it closes: the kits it left, by soldier id, kept by roster place
## in the generator's save so the next skirmish starts with them.
static func store_kits(mission: Dictionary) -> void:
	if not FileAccess.file_exists(SAVE) or not mission.get("skirmish_slots") is Dictionary: return
	var data = JSON.parse_string(FileAccess.get_file_as_string(SAVE))
	if not data is Dictionary: return
	var by_place := {}
	for id in mission.get("skirmish_kits",{}):
		var record = mission.skirmish_kits[id]
		if mission.skirmish_slots.has(id) and record is Dictionary and record.get("equipment_layout") is Array:
			by_place[str(mission.skirmish_slots[id])] = record.equipment_layout
	data.kits = by_place
	var file := FileAccess.open(SAVE, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(data))
		file.close()

func restore(data: Dictionary) -> void:
	if not data.get("settings") is Dictionary: return
	for key in options:
		var value = data.settings.get(key)
		if typeof(options[key])==TYPE_INT and value is float: value = int(value)
		if key=="Terrain" and value in WATER: options[key] = value
		elif key=="Depth" and value in [1,2,3]: options[key] = value
		elif key=="Darkness" and value in range(16): options[key] = value
		elif key=="Alien race" and value in RACES: options[key] = value
		elif key=="Sub condition" and value in CONDITIONS: options[key] = value
		elif value in choices(key) and choices(key).size()>1: choose(key,value)
	apply_loadout(data)

func plan(seed_value: int) -> Dictionary:
	var key: String = options.Mission
	var kind := "crash" if is_sub() else ("terror" if surface() else "site")
	if key=="BASE_DEFENSE": kind="defense"
	var site := {"id":seed_value,"deployment":key,"kind":kind,"terrain":terrain(),"crew_seed":seed_value,
		"depth":0 if surface() else options.Depth,"month":options["Alien tech"],"race":Tables.FIXED.get(key,options["Alien race"])}
	if is_sub():
		site.uso_type = key
		var condition: String = options["Sub condition"]
		site.crash_seed = seed_value if condition=="Crashed" or (condition=="Random" and seed_value%2==0) else 0
	state.sites.clear()
	state.sites.append(site)
	craft.target = {"id":site.id}
	state.difficulty = options.Difficulty
	var mission: Dictionary = state.mission_for(craft)
	mission.skirmish = true
	# Each aquanaut's kit, by soldier id, and where each stands on the roster (for remembering them afterwards).
	mission.skirmish_kits = {}
	mission.skirmish_slots = {}
	for i in state.soldiers.size():
		var id := str(state.soldiers[i].id)
		mission.skirmish_slots[id] = i
		if kits.has(str(i)): mission.skirmish_kits[id] = {"equipment_layout":kits[str(i)].duplicate(true)}
	mission.seed = seed_value
	mission.shade = SHADES.get(key,options.Darkness)
	mission.hour = 12 if mission.shade==0 else (0 if mission.shade>=14 else 18)
	if key=="BASE_DEFENSE": mission.base_modules = state.base_modules(base)
	return mission

func launch() -> void:
	if Ops.crew_of(state,craft).is_empty() and craft.vehicles.is_empty():
		message = "Select a squad or a weapons platform first."
		return
	var file := FileAccess.open(SAVE, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(setup_data()))
		file.close()
	host.start_skirmish(plan(randi_range(1,999982)))

func _cycle(key: String, step: int) -> void:
	var values := choices(key)
	choose(key,values[posmod(values.find(options[key])+step,values.size())])

func _field(px, key: String, x: int, y: int, width: int) -> void:
	var values := choices(key)
	var locked := values.size()==1
	var current = values.front() if locked else options[key]
	Kit.text(px,x,y,width,9,key.to_upper(),1,false,1)
	var caption := label(key,current)
	if locked:
		Kit.text(px,x,y+11,width,10,caption,244,false,1)
		return
	arrow(px,x,y+9,14,13,"left",_cycle.bind(key,-1))
	arrow(px,x+width-14,y+9,14,13,"right",_cycle.bind(key,1))
	Kit.button(px,x+16,y+9,width-32,13,1,caption,pressed_id==key)
	add_hot(x+16,y+9,width-32,13,func(): go(Picker.new(host,self,key)),key)

func paint(px) -> void:
	Kit.window(px,3,3,314,194,1,"BACK01.SCR")
	Kit.text(px,10,7,300,17,"MISSION GENERATOR",1,true,1)
	_field(px,"Mission",14,26,292)
	for i in 4:
		_field(px,["Terrain","Depth","Darkness","Sub condition"][i],14,49+22*i,142)
		_field(px,["Alien race","Alien tech","Difficulty","Transport"][i],164,49+22*i,142)
	# The loadout: a pulldown of the saved squads, with saving and deleting in it.
	Kit.text(px,14,140,60,13,"LOADOUT",1,false,0)
	Kit.button(px,66,139,240,13,1,loadout_name(),pressed_id=="Loadout")
	add_hot(66,139,240,13,func(): go(LoadoutPicker.new(host,self)),"Loadout")
	var summary := "%d / %d aquanauts     %d SWS     %d / 80 items" % [Ops.crew_of(state,craft).size(),Ops.crew_space(craft),craft.vehicles.size(),Ops.equipment_count(craft)]
	Kit.text(px,10,155,300,9,summary,1,false,1)
	btn(px,14,166,92,13,"Select Squad",func(): go(Crew.CraftCrew.new(host,craft)))
	btn(px,110,166,100,13,"Equip Craft",func(): go(Crew.CraftEquipment.new(host,craft)))
	btn(px,214,166,92,13,"Randomize",randomize_options)
	btn(px,14,181,144,13,"Deploy" if Ops.crew_of(state,craft).is_empty() else "Equip Aquanauts",launch)
	btn(px,162,181,144,13,"Cancel",back)

class Picker extends "res://basescape/page.gd":
	var generator
	var field: String
	func _init(h, page, key: String) -> void:
		super(h)
		generator = page
		field = key
		pal = Kit.PAL_GEOSCAPE
		backpal = 4
		full = false

	func paint(px) -> void:
		var values: Array = generator.choices(field)
		var cols := 2 if values.size()>11 else 1
		var count := ceili(float(values.size())/cols)
		var top := 100 - (count*13+46)/2
		Kit.window(px,8,top,304,count*13+46,1,"BACK01.SCR")
		Kit.text(px,16,top+6,288,14,field.to_upper(),1,true,1)
		var width := 288/cols
		for i in values.size():
			var x := 16+(i/count)*width
			var y := top+22+(i%count)*13
			var value = values[i]
			var caption: String = generator.label(field,value)
			Kit.button(px,x,y,width-2,12,1,caption,value==generator.options[field])
			add_hot(x,y,width-2,12,_pick.bind(value),caption)
		btn(px,106,top+24+count*13,108,15,"Cancel",back)

	func _pick(value) -> void:
		generator.choose(field,value)
		back()

## The saved loadouts as a pulldown: a click loads one. Save As names the squad as it is now; Delete, then a
## click, takes one away.
class LoadoutPicker extends "res://basescape/page.gd":
	var generator
	var deleting := false
	func _init(h, page) -> void:
		super(h)
		generator = page
		pal = Kit.PAL_GEOSCAPE
		backpal = 4
		full = false

	func paint(px) -> void:
		var names: Array = generator.loadouts.keys()
		names.sort_custom(func(a, b): return a.naturalnocasecmp_to(b) < 0)
		var cols := 2 if names.size()>8 else 1
		var count := maxi(1,ceili(float(names.size())/cols))
		var top := 100 - (count*13+62)/2
		Kit.window(px,8,top,304,count*13+62,1,"BACK01.SCR")
		Kit.text(px,16,top+6,288,14,"DELETE WHICH LOADOUT?" if deleting else "LOADOUT",1,true,1)
		if names.is_empty():
			Kit.text(px,16,top+22,288,12,"No loadouts yet: set up a squad, then Save As.",244,false,1)
		var width := 288/cols
		var current: String = generator.loadout_name()
		for i in names.size():
			var x := 16+(i/count)*width
			var y := top+22+(i%count)*13
			var title: String = names[i]
			Kit.button(px,x,y,width-2,12,1,title,title==current)
			add_hot(x,y,width-2,12,_pick.bind(title),title)
		var y2 := top+26+count*13
		Kit.text(px,16,y2,288,9,"Saves the squad, armour, SWS, cargo and each aquanaut's kit." if not deleting else "Click the loadout to delete.",244,false,1)
		if deleting:
			btn(px,106,y2+12,108,15,"Cancel",func(): deleting=false)
			return
		btn(px,16,y2+12,92,15,"Save As",func(): go(NameLoadout.new(host,generator,current)))
		btn(px,114,y2+12,92,15,"Delete",func(): deleting=not names.is_empty())
		btn(px,212,y2+12,92,15,"Cancel",back)

	func escape() -> bool:
		if deleting:
			deleting = false
			host.redraw()
			return true
		return false

	func _pick(title: String) -> void:
		if deleting:
			generator.delete_loadout(title)
			deleting = false
			return
		generator.apply_loadout(generator.loadouts[title])
		back()

## The name for a new loadout, typed: letters, Backspace, Enter (Save). A name already used replaces that loadout.
class NameLoadout extends "res://basescape/page.gd":
	var generator
	var text := ""
	func _init(h, page, title: String) -> void:
		super(h)
		generator = page
		text = "" if title=="Custom" else title
		pal = Kit.PAL_GEOSCAPE
		backpal = 4
		full = false

	func paint(px) -> void:
		Kit.window(px,32,60,256,84,1,"BACK01.SCR")
		Kit.text(px,37,68,246,17,"LOADOUT NAME?",1,true,1)
		Kit.fill(px,52,90,216,14,0)
		Kit.text(px,56,92,208,9,text + "_",244)
		var taken: bool = generator.loadouts.has(text.strip_edges())
		Kit.text(px,37,107,246,9,"Replaces the loadout of that name." if taken else "",244,false,1)
		btn(px,64,120,92,16,"Replace" if taken else "Save",_ok)
		btn(px,164,120,92,16,"Cancel",back)

	## A key typed: true if it was taken.
	func typed(event: InputEventKey) -> bool:
		if event.keycode == KEY_BACKSPACE:
			text = text.left(-1)
		elif event.keycode == KEY_ENTER or event.keycode == KEY_KP_ENTER:
			_ok()
		elif event.unicode >= 32 and event.unicode < 127 and text.length() < 24:
			text += char(event.unicode)
		else:
			return false
		host.redraw()
		return true

	func _ok() -> void:
		var error: String = generator.save_loadout(text)
		if error != "":
			message = error
			host.redraw()
			return
		back() # the name box
		host.pop() # and the pulldown, back to the generator
