extends "res://basescape/page.gd"
## OpenXcom NewBattleState settings. The temporary base stays on this menu.
const Geo := preload("res://geoscape/geo_state.gd")
const Crew := preload("res://basescape/pages_crew.gd")
const Tables := preload("res://geoscape/alien_tables.gd")
const Stages := preload("res://geoscape/stages.gd")
const Stock := preload("res://scripts/map_loader.gd").STOCK_IDS
const SAVE := "user://skirmish.json"
# Quick setups by technology level, as the old strategy guides kit a squad out (UFOpaedia's TFTD Strategy Guide,
# Best Starting Weapons and Weapons by Role; Kasey Chang's TFTD walkthrough): the armour for everyone, the SWS for the
# bays, and per aquanaut aboard how many of each item the craft carries ([item, per aquanaut, at least]); scaled down
# together to fit the craft's 80 places.
const PRESETS := {
	# A Gas Cannon for everyone (it fires on land and under water), AP and HE about one to one; a dozen Magna-Blast
	# grenades to a full squad, a few Magna-Packs for the tough ones, a Tazer each for captures, flares, and a pair of
	# Hydro-Jet Cannons with phosphor shells to light the dark (under water only). No harpoons or dart guns.
	"Low tech": {"armour":"Diving Suit","sws":"Coelacanth/Gas Cannon","items":[["Gas Cannon",1,1],["GC-AP Bolts",0.75,2],
		["GC-HE Bolts",0.75,2],["Magna-Blast Grenade",0.8,2],["Magna-Pack Explosive",0.2,2],["Thermal Tazer",1,1],
		["Chemical Flare",0.5,2],["Hydro-Jet Cannon",0.2,1],["HJC-P Shells",0.3,2],["Medi-Kit",0.2,1]]},
	# The Gauss Rifle for its auto shot, but Gas Cannons with AP kept (two to ten) for the Lobstermen and Tasoths
	# Gauss hardly hurts; no Heavy Gauss (no auto shot). Thermic Lances, grenades, a sensor for the scouts.
	"Medium tech": {"armour":"Plastic Aqua Armour","sws":"Coelacanth/Gas Cannon","items":[["Gauss Rifle",1,1],
		["Gauss Rifle Clip",1.5,2],["Gas Cannon",0.2,1],["GC-AP Bolts",0.6,2],["Magna-Blast Grenade",0.5,2],
		["Particle Disturbance Grenade",0.2,1],["Thermic Lance",0.5,1],["Thermal Tazer",0.25,1],
		["Particle Disturbance Sensor",0,1],["Chemical Flare",0.25,1],["Medi-Kit",0.25,1]]},
	# Sonic-Blasta Rifles with one clip each (the guides: one is enough), two to ten Sonic Cannons, a Disruptor Pulse
	# Launcher for under water, a Sonic Pulser each (twice a grenade), Thermic Lances.
	"High tech": {"armour":"Ion Armour","sws":"Displacer/Sonic","items":[["Sonic-Blasta Rifle",1,1],
		["Blasta Power Clip",1,1],["Sonic Cannon",0.2,1],["Cannon Power Clip",0.4,1],["Disruptor Pulse Launcher",0.1,1],
		["Disruptor Ammo",0.3,2],["Sonic Pulser",1,1],["Particle Disturbance Grenade",0.2,1],["Thermic Lance",0.5,1],
		["Particle Disturbance Sensor",0,1],["Chemical Flare",0.25,1],["Medi-Kit",0.25,1]]},
	# The assault on the colonies and T'leth: Magnetic Ion Armour, more Sonic Cannons and Disruptor rounds with reloads,
	# M.C. Disruptors for the strongest minds and a reader, extra grenades and Medi-Kits for the long stages. The
	# Displacer/Sonic stays: the guides rate the P.W.T. poorly (eight shots, none on land).
	"Molecular control": {"armour":"Magnetic Ion Armour","sws":"Displacer/Sonic","items":[["Sonic-Blasta Rifle",1,1],
		["Blasta Power Clip",1,1],["Sonic Cannon",0.3,1],["Cannon Power Clip",0.9,2],["Disruptor Pulse Launcher",0.2,1],
		["Disruptor Ammo",0.6,2],["M.C. Disruptor",0.25,1],["M.C. Reader",0,1],["Sonic Pulser",1,1],
		["Particle Disturbance Grenade",0.3,1],["Thermic Lance",0.5,1],["Chemical Flare",0.25,1],["Medi-Kit",0.4,1]]},
}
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
var preset := "" # the preset last picked, and the squad it made (shown by name while nothing is changed)
var _preset_made := ""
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
	data.preset = [preset,_preset_made]
	return data

## The squad: the transport, who goes and in what armour, the SWS, the craft's cargo and each one's kit.
func loadout_data() -> Dictionary:
	return {"transport":options.Transport,"items":craft.items.duplicate(),"vehicles":craft.vehicles.duplicate(),
		"crew":state.soldiers.map(func(s): return [s.craft==craft.id,s.armour]),"kits":kits.duplicate(true)}

func _squad_key() -> String:
	var data := loadout_data()
	data.erase("kits")
	return JSON.stringify(Geo.plain(data),"",true)

## The preset's name while the squad is as the preset made it, else "Custom".
func loadout_name() -> String:
	return preset if preset!="" and _squad_key()==_preset_made else "Custom"

## A preset: everyone in its armour, the SWS aboard swapped for its kind (as many as before), and the cargo for the
## aquanauts aboard (at least one of each), scaled down together if it would not fit. The kits are forgotten: they
## were made for other weapons.
func apply_preset(title: String) -> void:
	var spec: Dictionary = PRESETS[title]
	for person in state.soldiers: person.armour = spec.armour
	var bays: int = craft.vehicles.size()
	while not craft.vehicles.is_empty(): Ops.load_vehicle(state,base,craft,craft.vehicles.back(),-1)
	if options.Mission!="BASE_DEFENSE":
		for i in bays: Ops.load_vehicle(state,base,craft,spec.sws,1)
	for item in craft.get("items",{}).keys(): Ops.load_craft(base,craft,item,-int(craft.items[item]))
	var people := maxi(1,Ops.crew_of(state,craft).size())
	var want := {}
	var total := 0
	for row in spec.items:
		want[row[0]] = maxi(int(row[2]),int(round(float(row[1])*people)))
		total += want[row[0]]
	var room: int = Rules.CRAFT_ITEMS_MAX.get(craft.type,80)
	for item in want:
		var n: int = want[item] if total<=room else maxi(1,int(floor(want[item]*float(room)/total)))
		Ops.load_craft(base,craft,item,n)
	kits = {}
	preset = title
	_preset_made = _squad_key()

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
	if data.get("preset") is Array and data.preset.size()==2 and data.preset[0] in PRESETS:
		preset = data.preset[0]
		_preset_made = str(data.preset[1])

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
	# The loadout: a pulldown of quick setups by technology level.
	Kit.text(px,14,141,60,13,"LOADOUT",1,false,0)
	Kit.button(px,66,139,240,13,1,loadout_name(),pressed_id=="Loadout")
	add_hot(66,139,240,13,func(): go(PresetPicker.new(host,self)),"Loadout")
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

## The presets as a pulldown: a click sets the squad's armour, SWS and cargo for that technology level.
class PresetPicker extends "res://basescape/page.gd":
	var generator
	func _init(h, page) -> void:
		super(h)
		generator = page
		pal = Kit.PAL_GEOSCAPE
		backpal = 4
		full = false

	func paint(px) -> void:
		var names: Array = generator.PRESETS.keys()
		var top := 100 - (names.size()*13+62)/2
		Kit.window(px,8,top,304,names.size()*13+62,1,"BACK01.SCR")
		Kit.text(px,16,top+6,288,14,"LOADOUT",1,true,1)
		var current: String = generator.loadout_name()
		for i in names.size():
			var y := top+22+i*13
			Kit.button(px,16,y,286,12,1,names[i],names[i]==current)
			add_hot(16,y,286,12,_pick.bind(names[i]),names[i])
		var y2 := top+26+names.size()*13
		Kit.text(px,16,y2,288,9,"Armour, SWS and weapons for the aquanauts aboard.",244,false,1)
		btn(px,106,y2+12,108,15,"Cancel",back)

	func _pick(title: String) -> void:
		generator.apply_preset(title)
		back()
