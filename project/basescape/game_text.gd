extends RefCounted
## The game's own words, read from the player's GEODATA/ENGLISH.DAT (the strategy screens' 1008 strings, each ended by
## a 0 byte) each run and never stored. The screens ask for a string by its number in that file and give the English
## to use if the file is not there; names (facilities, items, research topics, regions, craft, categories) are asked
## by the key the rules use, and NAMES says which string is theirs.
##
## The game's strings keep its marks: "\n" breaks a line; "\x02" parts a message's title from its text (shown big over
## small); "> " ends a label whose value follows.

const Kit := preload("res://basescape/ui_kit.gd")

static var _strings := PackedStringArray()
static var _tried := false

static func _load() -> void:
	if _tried:
		return
	_tried = true
	var data := FileAccess.get_file_as_bytes(Kit.root().path_join("GEODATA/ENGLISH.DAT"))
	if data.is_empty():
		return
	var cur := PackedByteArray()
	for b in data:
		if b == 0:
			_strings.append(cur.get_string_from_ascii() if _ascii(cur) else _latin1(cur))
			cur = PackedByteArray()
		else:
			cur.append(b)
	if not cur.is_empty():
		_strings.append(_latin1(cur))

static func _ascii(b: PackedByteArray) -> bool:
	for c in b:
		if c > 127:
			return false
	return true

static func _latin1(b: PackedByteArray) -> String:
	var s := ""
	for c in b:
		s += char(c)
	return s

## Whether the game's words are there (the file read).
static func ok() -> bool:
	_load()
	return not _strings.is_empty()

## String id of ENGLISH.DAT, as the game has it; fallback when the file is not there.
static func s(id: int, fallback := "") -> String:
	_load()
	return _strings[id] if id >= 0 and id < _strings.size() else fallback

## The same on one line: its line breaks as spaces, its message mark gone (for a heading or a button).
static func line(id: int, fallback := "") -> String:
	return s(id, fallback).replace("\n", " ").replace(char(2), " ").strip_edges()

## A label ending "> " (or ">"), with its value put after it as the game puts it.
static func label(id: int, fallback: String, value) -> String:
	var t := line(id, fallback)
	return t + ("" if t.ends_with(" ") or t.ends_with("$") else " ") + str(value)

## The display name of a thing the rules name by key: the game's string if NAMES has it, else the key.
static func name(key: String) -> String:
	var id: int = NAMES.get(key, -1)
	return line(id, key) if id >= 0 else key

## A message: [title, text] (the game's "\x02" between them); the text "" for a one-part message.
static func message(id: int, fallback := "") -> Array:
	var t := s(id, fallback)
	var at := t.find(char(2))
	return [t.left(at).strip_edges(), t.substr(at + 1).strip_edges()] if at >= 0 else [t.strip_edges(), ""]

## Which string names each key the rules use (facilities, items, research topics, regions, craft, categories, ranks).
## Filled from ENGLISH.DAT by matching (Z:/tftd-godot-tmp/text); a key not here shows as itself.
const NAMES := {
	# facilities (the Build Facilities list)
	"Air Lock": 584, "Living Quarters": 585, "Laboratory": 586, "Workshop": 587, "Standard Sonar": 588,
	"Wide Array Sonar": 589, "Torpedo Defences": 590, "General Stores": 591, "Alien Containment": 592,
	"Gauss Defences": 593, "Sonic Defences": 594, "PWT Defences": 595, "Bombardment Shield": 596,
	"M.C. Generator": 597, "M.C. Lab": 598, "Transmission Resolver": 599, "Sub Pen": 600,
	# sub weapons, their ammunition and the SWSs (the purchase list)
	"Coelacanth/Gas Cannon": 525, "Coelacanth/Aqua Jet": 526, "Coelacanth/Gauss": 527, "Displacer/Sonic": 528,
	"Displacer/P.W.T.": 529, "Ajax Launcher": 530, "D.U.P. Head Launcher": 531, "Craft Gas Cannon": 532,
	"P.W.T. Cannon": 533, "Gauss Cannon": 534, "Ajax Torpedoes": 536, "D.U.P. Head Torpedoes": 537,
	"Gas Cannon Rounds (x50)": 538, "P.W.T. Ammo": 539, "HWP Solid Harpoon Bolts": 464, "HWP Aqua Jet Missiles": 497,
	"Sonic Oscillator": 620, "P.W. Torpedo": 498, "Gauss Cannon Ammo": 1005,
	# aquanauts' equipment
	"Dart Gun": 857, "Dart Clip": 858, "Jet Harpoon": 859, "Harpoon Clip": 860, "Gas Cannon": 861,
	"GC-AP Bolts": 862, "GC-HE Bolts": 863, "GC-P Bolts": 864, "Hydro-Jet Cannon": 865, "HJC-AP Shells": 866,
	"HJC-HE Shells": 867, "HJC-P Shells": 868, "Torpedo Launcher": 869, "Small Torpedo": 870, "Large Torpedo": 871,
	"Phosphor Torpedo": 872, "Gauss Pistol": 873, "Gauss Rifle": 874, "Heavy Gauss": 875,
	"Magna-Blast Grenade": 876, "Dye Grenade": 877, "Particle Disturbance Grenade": 878,
	"Magna-Pack Explosive": 879, "Particle Disturbance Sensor": 880, "Medi-Kit": 881, "M.C. Disruptor": 882,
	"Thermal Tazer": 883, "Sonic Cannon": 884, "Cannon Power Clip": 885, "Sonic-Blasta Rifle": 886,
	"Blasta Power Clip": 887, "Sonic Pistol": 888, "Pistol Power Clip": 889, "Disruptor Pulse Launcher": 890,
	"Disruptor Ammo": 891, "Thermal Shok Launcher": 892, "Thermal Shok Bomb": 893, "Sonic Pulser": 894,
	"Zrbite": 895, "M.C. Reader": 896, "Chemical Flare": 952, "Gauss Pistol Clip": 45, "Gauss Rifle Clip": 46,
	"Heavy Gauss Clip": 153, "Vibro Blade": 154, "Thermic Lance": 157, "Heavy Thermic Lance": 158,
	# corpses
	"Aquatoid Corpse": 897, "Gill Man Corpse": 898, "Lobster Man Corpse": 899, "Tasoth Corpse": 900,
	"Calcinite Corpse": 901, "Deep One Corpse": 902, "Bio-Drone Corpse": 903, "Tentaculat Corpse": 904,
	"Triscene Corpse": 905, "Hallucinoid Corpse": 906, "Xarquid Corpse": 907,
	# alien parts and materials, armour (the research and workshop lists)
	"Ion-Beam Accelerators": 484, "Magnetic Navigation": 485, "Alien Sub Construction": 486,
	"Alien Cryogenics": 487, "Alien Cloning": 488, "Alien Learning Arrays": 489, "Alien Implanter": 490,
	"Examination Room": 491, "Aqua Plastics": 492, "Plastic Aqua Armour": 494, "Ion Armour": 495,
	"Magnetic Ion Armour": 496,
	# research topics
	"Gauss Technology": 499, "New Fighter Flying Sub": 500, "New Fighter-Transporter": 501,
	"The Latest Flying Sub": 502, "Alien Origins": 520, "The Ultimate Threat": 399, "T'leth, the Alien's City": 522,
	"Aquatoid": 466, "Gill Man": 467, "Lobster Man": 468, "Tasoth": 469, "Calcinite": 470, "Deep One": 471,
	"Bio-drone": 472, "Tentaculat": 473, "Triscene": 474, "Hallucinoid": 475, "Xarquid": 476,
	"Alien Probe Mission": 558, "Alien Interdiction": 559, "Alien Resource Raid": 560, "Alien Infiltration": 561,
	"Alien Colony Expansion": 562, "Alien Surface Attacks": 563, "Floating Base Attack": 564,
	"Colony Supply Missions": 565,
	"Survey Ship": 689, "Escort": 690, "Cruiser": 691, "Heavy Cruiser": 692, "Hunter": 693, "Battleship": 694,
	"Dreadnought": 695, "Fleet Supply Cruiser": 696,
	# production categories
	"Sub Weapon": 454, "Sub Ammunition": 455, "Heavy Weapons System": 456, "Weapon": 457, "Ammunition": 458,
	"Equipment": 459, "ALIEN SUB component": 461,
	# regions
	"North Atlantic": 543, "South Atlantic": 544, "North Pacific": 545, "South Pacific": 546, "Mediterranean": 547,
	"South China Sea": 548, "Indian Ocean": 549, "Sea of Japan": 550, "North Sea": 551, "Caribbean": 552,
	"Antarctic": 553, "Arctic": 554, "Eurasia": 555, "North America": 556, "Africa": 557,
	# craft, by type id and by name
	"TRITON": 569, "HAMMER": 570, "LEVIATH": 571, "BARRACUDA": 572, "MANTA": 573,
	"Triton": 569, "Hammerhead": 570, "Leviathan": 571, "Barracuda": 572, "Manta": 573,
	# ranks
	"Seaman": 327, "Able Seaman": 328, "Ensign": 329, "Lieutenant": 330, "Commander": 331, "Captain": 332,
	# people (the game's engineers are its technicians)
	"Aquanauts": 129, "Engineers": 130, "Scientists": 131, "Aquanaut": 540, "Scientist": 541, "Engineer": 542,
}

## The game's message for each the rules give (title, "\x02", text), by the English the rules write.
const MESSAGES := {
	"NO FREE SUB PENS FOR CRAFT PRODUCTION!": 251, "NO FREE SUB PENS FOR PURCHASE!": 252,
	"NO FREE SUB PENS FOR TRANSFER!": 253, "CANNOT BUILD HERE!": 254, "NO FREE ACCOMODATION!": 255,
	"NOT ENOUGH WORK SPACE AVAILABLE!": 256, "NOT ENOUGH MONEY!": 257, "NOT ENOUGH TRANSFER SUPPORT!": 258,
	"NOT ENOUGH STORE SPACE!": 260, "NOT ENOUGH LIVING SPACE!": 261, "BASE CANNOT BE BUILT HERE": 619,
	"FACILITY IN USE": 849, "CANNOT DISMANTLE FACILITY! All base modules must be connected to the air lock.": 850,
	"NO ALIEN CONTAINMENT FOR TRANSFER!": 852,
}

## The name of a research topic as the research lists show it: the game's research-list string where it has its own
## (the M.C. Lab, the shield, Heavy Gauss Cannon...), an autopsy or a live alien built as the game builds them (the
## race, then " autopsy" or the rank), else as name().
static func topic(key: String) -> String:
	if TOPICS.has(key):
		return line(TOPICS[key], key)
	if key.ends_with(" autopsy"):
		var race := key.trim_suffix(" autopsy")
		return name(_race(race)) + s(412, " autopsy")
	for rank in RANKS:
		if key.ends_with(" " + rank):
			var race := key.trim_suffix(" " + rank)
			if NAMES.has(_race(race)):
				return name(_race(race)) + s(RANKS[rank], " " + rank)
	return name(key)

static func _race(r: String) -> String:
	return {"Gillman": "Gill Man", "Lobsterman": "Lobster Man", "Bio-Drone": "Bio-drone"}.get(r, r)

## The research list's own strings for topics named otherwise elsewhere.
const TOPICS := {"Bombardment Shield": 512, "M.C. Generator": 513, "M.C. Lab": 514, "Heavy Gauss": 505}
## The ranks of the aliens, as the game adds them to a race's name for its live aliens.
const RANKS := {"Commander": 477, "Navigator": 478, "Medic": 479, "Technician": 480, "Squad Leader": 481,
	"Soldier": 482, "Terrorist": 483}

## A message the rules give, in the game's words when it has them (else as the rules wrote it).
static func shown(msg: String) -> String:
	return s(MESSAGES[msg], msg) if MESSAGES.has(msg) else msg
