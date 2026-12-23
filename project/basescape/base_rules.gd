extends RefCounted
## The numbers of base life: the facilities, the things that can be bought and sold, the craft, the people. Taken from
## OpenXcom's rules for Terror from the Deep (bin/standard/xcom2), which follow the original, as a reference; the
## names are written out here in English.

const Tech := preload("res://basescape/tech_rules.gd")
const GRID := 6 # a base is 6 x 6
const MAX_BASES := 8

## Facilities: size in cells, cost, days to build, monthly upkeep, what they hold, and their BASEBITS pictures (the
## outline shape, and the picture drawn in it for one-cell facilities). "needs": a research topic, or "" for none.
const FACILITIES := {
	"Air Lock": {"size": 1, "cost": 300000, "days": 1, "monthly": 4000, "shape": 2, "pic": 17, "lift": true},
	"Living Quarters": {"size": 1, "cost": 400000, "days": 16, "monthly": 10000, "shape": 1, "pic": 18, "personnel": 50},
	"Laboratory": {"size": 1, "cost": 750000, "days": 26, "monthly": 30000, "shape": 1, "pic": 19, "labs": 50},
	"Workshop": {"size": 1, "cost": 800000, "days": 32, "monthly": 35000, "shape": 1, "pic": 20, "workshops": 50},
	"Standard Sonar": {"size": 1, "cost": 500000, "days": 12, "monthly": 10000, "shape": 2, "pic": 21, "radar": 1695,
		"radar_chance": 10},
	"Wide Array Sonar": {"size": 1, "cost": 800000, "days": 25, "monthly": 15000, "shape": 1, "pic": 22, "radar": 2577,
		"radar_chance": 20},
	"Torpedo Defences": {"size": 1, "cost": 200000, "days": 16, "monthly": 5000, "shape": 2, "pic": 23, "defense": 500,
		"hit": 50},
	"General Stores": {"size": 1, "cost": 150000, "days": 10, "monthly": 5000, "shape": 1, "pic": 24, "storage": 50},
	"Alien Containment": {"size": 1, "cost": 400000, "days": 18, "monthly": 15000, "shape": 1, "pic": 25, "aliens": 10},
	"Gauss Defences": {"size": 1, "cost": 400000, "days": 24, "monthly": 10000, "shape": 3, "pic": 26, "defense": 600,
		"hit": 60, "needs": "Gauss Defences"},
	"Sonic Defences": {"size": 1, "cost": 600000, "days": 34, "monthly": 12000, "shape": 3, "pic": 27, "defense": 900,
		"hit": 70, "needs": "Sonic Defences"},
	"PWT Defences": {"size": 1, "cost": 800000, "days": 34, "monthly": 14000, "shape": 3, "pic": 28, "defense": 1200,
		"hit": 80, "needs": "PWT Defences"},
	"Bombardment Shield": {"size": 1, "cost": 1200000, "days": 38, "monthly": 15000, "shape": 2, "pic": 29,
		"needs": "Bombardment Shield"},
	"M.C. Generator": {"size": 1, "cost": 1300000, "days": 33, "monthly": 5000, "shape": 2, "pic": 30,
		"needs": "M.C. Generator"},
	"M.C. Lab": {"size": 1, "cost": 750000, "days": 24, "monthly": 16000, "shape": 1, "pic": 31, "psi": 10,
		"needs": "M.C. Lab"},
	"Transmission Resolver": {"size": 1, "cost": 1400000, "days": 26, "monthly": 30000, "shape": 2, "pic": 32,
		"radar": 2759, "radar_chance": 100, "needs": "Transmission Resolver"},
	"Sub Pen": {"size": 2, "cost": 200000, "days": 25, "monthly": 25000, "shape": 9, "pic": -1, "crafts": 1},
}
const FACILITY_ORDER := ["Air Lock", "Living Quarters", "Laboratory", "Workshop", "Standard Sonar",
	"Wide Array Sonar", "Torpedo Defences", "General Stores", "Alien Containment", "Gauss Defences", "Sonic Defences",
	"PWT Defences", "Bombardment Shield", "M.C. Generator", "M.C. Lab", "Transmission Resolver", "Sub Pen"]
const MIN_RADAR := 1695 # the shortest sonar's range: facilities with it are "short range"

## Things that can be bought, with their size in stores, buying and selling price, and hours on the way; and things
## that can only be sold. Keys are the names the stores and craft use.
const ITEMS := {
	"Ajax Launcher": {"size": 0.8, "buy": 16000, "sell": 12000, "hours": 48, "kind": "craft"},
	"Ajax Torpedoes": {"size": 0.4, "buy": 3000, "sell": 2400, "hours": 48, "kind": "craft"},
	"D.U.P. Head Launcher": {"size": 1.0, "buy": 17000, "sell": 12750, "hours": 48, "kind": "craft"},
	"D.U.P. Head Torpedoes": {"size": 1.5, "buy": 9000, "sell": 7200, "hours": 48, "kind": "craft"},
	"Craft Gas Cannon": {"size": 1.5, "buy": 30000, "sell": 22500, "hours": 48, "kind": "craft"},
	"Gas Cannon Rounds (x50)": {"size": 0.1, "buy": 1240, "sell": 1012, "hours": 96, "kind": "craft"},
	"Coelacanth/Gas Cannon": {"size": 6.0, "buy": 420000, "sell": 340000, "hours": 96, "kind": "hwp"},
	"HWP Solid Harpoon Bolts": {"size": 0.1, "buy": 200, "sell": 100, "hours": 48, "kind": "hwp"},
	"Coelacanth/Aqua Jet": {"size": 6.0, "buy": 480000, "sell": 360000, "hours": 96, "kind": "hwp"},
	"HWP Aqua Jet Missiles": {"size": 0.6, "buy": 3000, "sell": 2250, "hours": 48, "kind": "hwp"},
	"Dart Gun": {"size": 0.1, "buy": 800, "sell": 600, "hours": 24, "kind": "equipment"},
	"Dart Clip": {"size": 0.1, "buy": 70, "sell": 52, "hours": 24, "kind": "equipment", "ammo": true},
	"Jet Harpoon": {"size": 0.2, "buy": 3000, "sell": 2250, "hours": 24, "kind": "equipment"},
	"Harpoon Clip": {"size": 0.1, "buy": 200, "sell": 150, "hours": 24, "kind": "equipment", "ammo": true},
	"Gas Cannon": {"size": 0.3, "buy": 6400, "sell": 4800, "hours": 24, "kind": "equipment"},
	"GC-AP Bolts": {"size": 0.1, "buy": 300, "sell": 225, "hours": 24, "kind": "equipment", "ammo": true},
	"GC-HE Bolts": {"size": 0.1, "buy": 500, "sell": 275, "hours": 24, "kind": "equipment", "ammo": true},
	"GC-P Bolts": {"size": 0.1, "buy": 400, "sell": 300, "hours": 24, "kind": "equipment", "ammo": true},
	"Hydro-Jet Cannon": {"size": 0.3, "buy": 13500, "sell": 10125, "hours": 24, "kind": "equipment"},
	"HJC-AP Shells": {"size": 0.1, "buy": 500, "sell": 400, "hours": 24, "kind": "equipment", "ammo": true},
	"HJC-HE Shells": {"size": 0.1, "buy": 700, "sell": 560, "hours": 24, "kind": "equipment", "ammo": true},
	"HJC-P Shells": {"size": 0.1, "buy": 650, "sell": 520, "hours": 24, "kind": "equipment", "ammo": true},
	"Torpedo Launcher": {"size": 0.4, "buy": 4000, "sell": 3000, "hours": 24, "kind": "equipment"},
	"Small Torpedo": {"size": 0.2, "buy": 600, "sell": 480, "hours": 24, "kind": "equipment", "ammo": true},
	"Large Torpedo": {"size": 0.2, "buy": 900, "sell": 720, "hours": 24, "kind": "equipment", "ammo": true},
	"Phosphor Torpedo": {"size": 0.2, "buy": 1200, "sell": 960, "hours": 24, "kind": "equipment", "ammo": true},
	"Magna-Blast Grenade": {"size": 0.1, "buy": 300, "sell": 240, "hours": 24, "kind": "equipment"},
	"Dye Grenade": {"size": 0.1, "buy": 150, "sell": 120, "hours": 24, "kind": "equipment"},
	"Particle Disturbance Grenade": {"size": 0.1, "buy": 500, "sell": 400, "hours": 24, "kind": "equipment"},
	"Magna-Pack Explosive": {"size": 0.25, "buy": 1500, "sell": 1200, "hours": 24, "kind": "equipment"},
	"Thermal Tazer": {"size": 0.1, "buy": 1260, "sell": 945, "hours": 24, "kind": "equipment"},
	"Chemical Flare": {"size": 0.1, "buy": 60, "sell": 40, "hours": 24, "kind": "equipment"},
	# only to be sold
	"Gauss Pistol": {"size": 0.1, "sell": 20000, "kind": "equipment"},
	"Gauss Rifle": {"size": 0.2, "sell": 36900, "kind": "equipment"},
	"Heavy Gauss": {"size": 0.3, "sell": 61000, "kind": "equipment"},
	"Medi-Kit": {"size": 0.1, "sell": 46500, "kind": "equipment"},
	"Vibro Blade": {"size": 0.1, "sell": 1500, "kind": "equipment"},
	"Thermic Lance": {"size": 0.1, "sell": 1800, "kind": "equipment"},
	"Heavy Thermic Lance": {"size": 0.1, "sell": 2000, "kind": "equipment"},
	"Zrbite": {"size": 0.1, "sell": 5000, "kind": "component"},
	"Aqua Plastics": {"size": 0.1, "sell": 6500, "kind": "component"},
	"Plastic Aqua Armour": {"size": 0.5, "sell": 54000, "kind": "equipment", "armour": true},
	"Ion Armour": {"size": 0.5, "sell": 85000, "kind": "equipment", "armour": true},
	"Magnetic Ion Armour": {"size": 0.5, "sell": 115000, "kind": "equipment", "armour": true},
}
## The order the purchase list shows: as the game's.
const BUY_ORDER := ["Ajax Launcher", "Ajax Torpedoes", "D.U.P. Head Launcher", "D.U.P. Head Torpedoes",
	"Craft Gas Cannon", "Gas Cannon Rounds (x50)", "Coelacanth/Gas Cannon", "HWP Solid Harpoon Bolts",
	"Coelacanth/Aqua Jet", "HWP Aqua Jet Missiles", "Dart Gun", "Dart Clip", "Jet Harpoon", "Harpoon Clip",
	"Gas Cannon", "GC-AP Bolts", "GC-HE Bolts", "GC-P Bolts", "Hydro-Jet Cannon", "HJC-AP Shells", "HJC-HE Shells",
	"HJC-P Shells", "Torpedo Launcher", "Small Torpedo", "Large Torpedo", "Phosphor Torpedo", "Magna-Blast Grenade",
	"Dye Grenade", "Particle Disturbance Grenade", "Magna-Pack Explosive", "Thermal Tazer", "Chemical Flare"]
## The names the first saves used for their stores, and what they are now.
const OLD_NAMES := {"GAUSS_RIFLE": "Gauss Rifle", "DART_GUN": "Dart Gun", "MAGNA_BLAST_GRENADE": "Magna-Blast Grenade"}

## People: what each costs to take on and each month after (hiring costs twice the monthly figure, as the game).
const SOLDIER_COST := 40000
const SOLDIER_SALARY := 20000
const ENGINEER_SALARY := 25000
const SCIENTIST_SALARY := 30000
const PERSONNEL_HOURS := 72

## Craft that can be bought, and their monthly rent; the others are built by X-COM once the aliens' secrets are known.
const CRAFT_BUY := {"BARRACUDA": {"cost": 600000, "rent": 600000, "hours": 72}, "TRITON": {"cost": 500000, "rent": 500000, "hours": 72}}
const CRAFT_PICTURE := {"TRITON": 33, "HAMMER": 34, "LEVIATH": 35, "BARRACUDA": 36, "MANTA": 37} # BASEBITS frames
# OpenXcom standard/xcom2/crafts.rul. Keys follow the DOS map names.
const TRANSPORTS := {
	"TRITON":{"name":"Triton","speed":790,"fuel":1400,"soldiers":14,"vehicles":3,"refuel":50},
	"HAMMER":{"fuel_item":"Zrbite","name":"Hammerhead","speed":4030,"fuel":60,"soldiers":12,"vehicles":0,"refuel":5},
	"LEVIATH":{"fuel_item":"Zrbite","name":"Leviathan","speed":5800,"fuel":50,"soldiers":26,"vehicles":4,"refuel":5},
	"BARRACUDA":{"name":"Barracuda","speed":2400,"fuel":800,"soldiers":0,"vehicles":0,"refuel":50},
	"MANTA":{"fuel_item":"Zrbite","name":"Manta","speed":4600,"fuel":30,"soldiers":0,"vehicles":0,"refuel":5}}
const PLATFORMS := {"Coelacanth/Gas Cannon":"TANK01","Coelacanth/Aqua Jet":"TANK01J",
	"Displacer/Sonic":"TANK01S","Displacer/P.W.T.":"TANK01P"}
# Individual SWS rounds per hull. Sonic carries a self-contained charge.
const PLATFORM_AMMO := {
	"TANK01": ["HWP Solid Harpoon Bolts", 30],
	"TANK01J": ["HWP Aqua Jet Missiles", 8],
	"TANK01S": ["", 100],
	"TANK01P": ["P.W. Torpedo", 8],
}
const CRAFT_ITEMS_MAX := {"TRITON": 80, "HAMMER": 80, "LEVIATH": 80}

## The armour an aquanaut can wear, and the item it is kept as in the stores.
const ARMOURS := {"Diving Suit": "", "Plastic Aqua Armour": "Plastic Aqua Armour", "Ion Armour": "Ion Armour",
	"Magnetic Ion Armour": "Magnetic Ion Armour"}
const RANKS := ["Seaman", "Able Seaman", "Ensign", "Lieutenant", "Commander", "Captain"]

static func facility(name: String) -> Dictionary:
	return FACILITIES.get(name, {})

## An item's numbers: from ITEMS, else from what research and the workshops bring (tech_rules.gd ITEMS_EXTRA).
static func item(name: String) -> Dictionary:
	return ITEMS.get(name, Tech.ITEMS_EXTRA.get(name, {"size": 0.1, "sell": 0, "kind": "other"}))

## The regions of the world, as the game divides it, and what a base costs in each: areas as
## [lon from, lon to (east, 0 to 360; from > to wraps past 0), lat from, lat to (north positive)]. The land regions
## are here only to say whose land a site is; bases go under the sea. From OpenXcom's regions.rul for Terror from the
## Deep (its latitudes north negative, turned over here).
const REGIONS := {
	"North Atlantic": {"cost": 800000, "areas": [[266, 292, 50, 70], [291, 349, 30, 66], [279.5, 292, 30, 43.5], [349, 355, 30, 42]]},
	"South Atlantic": {"cost": 950000, "areas": [[300, 347.5, 3, 30], [317.5, 11, -22, 4], [297, 11, -40, -22], [305, 320, -5, 3]]},
	"North Pacific": {"cost": 900000, "areas": [[142, 230, 20, 70], [230, 243, 30, 57]]},
	"South Pacific": {"cost": 600000, "areas": [[142, 230, -8, 20], [230, 266, -8, 30], [142, 292, -65, -8]]},
	"Mediterranean": {"cost": 1000000, "areas": [[1, 40, 30, 48], [353, 1, 32, 41]]},
	"South China Sea": {"cost": 650000, "areas": [[101, 142, -30, 24], [96, 101, -30, 3]]},
	"Indian Ocean": {"cost": 550000, "areas": [[54.5, 78, -40.5, 24], [78, 101, 3, 24], [78, 96, -40, 3]]},
	"Sea of Japan": {"cost": 500000, "areas": [[112, 142, 24, 47.5], [133, 142, 47.5, 50]]},
	"North Sea": {"cost": 750000, "areas": [[349, 27, 50, 66], [349, 5, 41, 50]]},
	"Caribbean": {"cost": 800000, "areas": [[266, 301, -8, 30]]},
	"Antarctic": {"cost": 750000, "areas": [[292, 142, -80, -40], [96, 142, -40, -30], [142, 212, -80, -64], [212, 292, -80, -64]]},
	"Arctic": {"cost": 600000, "areas": [[0, 360, 70, 80], [292, 40, 66, 70], [27, 40, 58, 68.25]]},
	"Eurasia": {"cost": 500000, "areas": [[40, 118, 24, 70], [118, 142, 50, 70]]},
	"North America": {"cost": 500000, "areas": [[230, 266, 57, 70], [240.5, 279.5, 30, 57]]},
	"Africa": {"cost": 500000, "areas": [[347.5, 11, 3, 30], [11, 40, -40, 30], [40, 55, -40, 24]]},
}
