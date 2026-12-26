extends RefCounted
## The aquanauts and the craft: the list of aquanauts and each one's sheet (and armour), the craft at the base, each
## craft's screen, choosing its crew and loading its equipment. What is chosen here is what the craft takes into
## battle (geo_state.gd mission_for).

## [name (the English if ENGLISH.DAT is not there), stat key, bar colours, the name's string in ENGLISH.DAT (-1: none)]
const STAT_ROWS := [["TIME UNITS", "tu", 144, 151, 808], ["STAMINA", "stamina", 111, 116, 809],
	["HEALTH", "health", 5, 12, 810], ["BRAVERY", "bravery", 254, 4, 811], ["REACTIONS", "reactions", 35, 40, 812],
	["FIRING ACCURACY", "firing", 12, 24, 813], ["THROWING ACCURACY", "throwing", 241, 248, 814],
	["Melee Accuracy", "melee", 111, 116, -1], ["STRENGTH", "strength", 254, 4, 815]]

## The armour names as the Select Armour list shows them (ENGLISH.DAT 352-354); the rest go through Text.name.
const ARMOUR_IDS := {"Plastic Aqua Armour": 352, "Ion Armour": 353, "Magnetic Ion Armour": 354}

## The aquanauts at this base: name, rank and craft. A click opens one's sheet.
class SoldierList extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE
		backpal = 2

	func paint(px) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK02.SCR")
		Kit.text(px, 5, 8, 310, 17, Text.line(803, "Aquanaut List"), 1, true, 1)
		Kit.text(px, 16, 32, 114, 9, Text.line(320, "NAME"), 1)
		Kit.text(px, 130, 32, 102, 9, Text.line(336, "RANK"), 1)
		Kit.text(px, 222, 32, 82, 9, Text.line(337, "CRAFT"), 1)
		var soldiers := Ops.soldiers_of(state, base)
		var rows := []
		var colours := []
		for s in soldiers:
			var c: Dictionary = state.find(state.crafts, int(s.get("craft", -1)))
			rows.append([s.name, Text.name(str(s.rank)), "Wounded %dd" % s.recovery_days if s.get("recovery_days",0)>0 else c.get("name", Text.line(308, "NONE"))])
			colours.append(244 if not c.is_empty() else 239)
		list(px, 8, 40, 288, 128, [[16, 114, 0], [130, 92, 0], [222, 74, 0]], rows, colours,
			func(i): go(SoldierInfo.new(host, soldiers, i)))
		if Ops.capacity(base, "psi") > 0: # the M.C. Lab's training, as the game adds it with a finished M.C. Lab
			btn(px, 8, 176, 96, 16, "MEMORIAL", func(): go(Memorial.new(host)))
			btn(px, 112, 176, 96, 16, "M.C. TRAINING", func(): go(MCTraining.new(host)))
			btn(px, 216, 176, 96, 16, Text.line(76, "OK"), back)
		else:
			btn(px, 8, 176, 148, 16, "MEMORIAL", func(): go(Memorial.new(host)))
			btn(px, 164, 176, 148, 16, Text.line(76, "OK"), back)

## MOLECULAR CONTROL TRAINING: the aquanauts at the base, their M.C. strength and skill (Unknown until first trained),
## and whether each is in training; a click puts one in or takes one out, as the M.C. Labs' places allow.
class MCTraining extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE
		backpal = 2

	func paint(px) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK02.SCR")
		Kit.text(px, 5, 8, 310, 17, Text.line(792, "MOLECULAR CONTROL TRAINING"), 1, true, 1)
		var left: int = Ops.capacity(base, "psi") - int(Ops.used(state, base, "psi"))
		Kit.text(px, 16, 26, 290, 9, Text.label(793, "Remaining M.C. capacity>", left), 1)
		Kit.text(px, 16, 40, 114, 9, Text.line(320, "NAME"), 1)
		Kit.text_wrapped(px, 130, 36, 56, Text.line(794, "M.C. Strength"), 1)
		Kit.text_wrapped(px, 186, 36, 56, Text.line(795, "M.C. Skill /Improvement"), 1)
		Kit.text_wrapped(px, 248, 36, 56, Text.line(797, "In Training?"), 1)
		var soldiers := Ops.soldiers_of(state, base)
		var rows := []
		var colours := []
		for x in soldiers:
			var st: Dictionary = x.get("stats", {})
			var shown := int(st.get("psi_skill", 0)) > 0
			rows.append([x.name, str(st.get("psi_strength", 0)) if shown else Text.line(51, "Unknown"),
				("%d/+%d" % [int(st.psi_skill), int(x.get("psi_gain", 0))]) if shown else "0/+0",
				Text.line(279, "YES") if x.get("training", false) else Text.line(280, "NO")])
			colours.append(239 if x.get("training", false) else 244)
		list(px, 8, 56, 288, 112, [[16, 114, 0], [130, 50, 0], [186, 56, 0], [248, 50, 0]], rows, colours,
			func(i): _toggle(soldiers[i]))
		btn(px, 8, 176, 304, 16, Text.line(76, "OK"), back)

	func _toggle(x: Dictionary) -> void:
		var why := Ops.toggle_training(state, base, x)
		if why != "":
			message = why
		host.redraw()

## One aquanaut's sheet: rank, missions, kills, craft, armour, and his stats as bars.
class SoldierInfo extends "res://basescape/page.gd":
	var all: Array
	var i := 0

	func _init(h, soldiers: Array, index: int) -> void:
		super(h)
		all = soldiers
		i = index
		pal = Kit.PAL_GEOSCAPE

	func paint(px) -> void:
		if all.is_empty():
			back()
			return
		var s: Dictionary = all[i]
		Kit.picture(px, "BACK06.SCR", 0, 0, Kit.W, Kit.H)
		var rank := maxi(0, Rules.RANKS.find(s.get("rank", "Seaman")))
		Kit.draw_bit(px, 42 + rank, 4, 4)
		Kit.text(px, 40, 9, 210, 16, s.name, 1, true)
		btn(px, 0, 33, 28, 14, "<<", func(): i = (i - 1 + all.size()) % all.size(); host.redraw())
		btn(px, 30, 33, 48, 14, Text.line(76, "OK"), back)
		btn(px, 80, 33, 28, 14, ">>", func(): i = (i + 1) % all.size(); host.redraw())
		btn(px, 130, 33, 110, 14, ArmourChoice.shown(str(s.get("armour", "Diving Suit"))), func(): go(ArmourChoice.new(host, s)))
		btn(px, 260, 33, 60, 14, "SACK", func(): go(Sack.new(host, s)))
		Kit.text(px, 0, 48, 130, 9, Text.label(804, "RANK>", Text.name(str(s.rank))), 1)
		Kit.text(px, 130, 48, 100, 9, Text.label(805, "MISSIONS>", int(s.get("missions", 0))), 1)
		Kit.text(px, 220, 48, 100, 9, Text.label(806, "KILLS>", int(s.get("kills", 0))), 1)
		var c: Dictionary = state.find(state.crafts, int(s.get("craft", -1)))
		Kit.text(px, 0, 56, 130, 9, Text.label(245, "CRAFT>", c.get("name", Text.line(50, "None"))), 1)
		if s.get("recovery_days",0)>0:
			Kit.text(px, 0, 67, 320, 9, "WOUNDED   %d DAYS TO RECOVERY" % s.recovery_days, 1)
		var stats: Dictionary = s.get("stats", {})
		var rows := STAT_ROWS.duplicate()
		if stats.get("psi_skill", 0) > 0:
			rows.append(["M.C. Strength", "psi_strength", 144, 151, 794])
			rows.append(["M.C. Skill", "psi_skill", 111, 116, -1])
		for r in rows.size():
			var row: Array = rows[r]
			var y := 80 + r * 10
			var v := int(stats.get(row[1], 0))
			Kit.text(px, 6, y, 120, 9, Text.line(int(row[4]), row[0]), 1)
			Kit.text(px, 131, y, 18, 9, str(v), 244)
			Kit.bar(px, 150, y, 170, 7, v, v, int(row[2]), int(row[3]))

## Choosing an aquanaut's armour from what the stores hold.
class ArmourChoice extends "res://basescape/page.gd":
	var s: Dictionary

	## An armour's name as the Select Armour list shows it.
	static func shown(key: String) -> String:
		return Text.line(ARMOUR_IDS[key], key.to_upper()) if ARMOUR_IDS.has(key) else Text.name(key)

	func _init(h, soldier: Dictionary) -> void:
		super(h)
		s = soldier
		full = false
		pal = Kit.PAL_GEOSCAPE
		backpal = 4

	func paint(px) -> void:
		Kit.window(px, 64, 40, 192, 120, 1, "BACK14.SCR")
		Kit.text(px, 69, 48, 182, 17, Text.line(355, "Select Armour"), 1, true, 1)
		var names: Array = Rules.ARMOURS.keys()
		var rows := names.map(func(n): return [shown(n), "" if Rules.ARMOURS[n] == "" else str(base.stores.get(Rules.ARMOURS[n], 0))])
		list(px, 72, 68, 176, 64, [[80, 120, 0], [210, 30, 2]], rows, 1, func(k): _pick(names[k]))
		btn(px, 120, 136, 80, 16, Text.line(49, "CANCEL"), back)

	func _pick(name: String) -> void:
		var item: String = Rules.ARMOURS[name]
		if item != "" and int(base.stores.get(item, 0)) <= 0:
			message = "NOT ENOUGH IN STORES!"
			return
		var old: String = Rules.ARMOURS.get(s.get("armour", ""), "")
		if old != "":
			base.stores[old] = int(base.stores.get(old, 0)) + 1
		if item != "":
			base.stores[item] = int(base.stores[item]) - 1
			if int(base.stores[item]) == 0:
				base.stores.erase(item)
		s.armour = name
		back()

## Letting an aquanaut go.
class Sack extends "res://basescape/page.gd":
	var s: Dictionary

	func _init(h, soldier: Dictionary) -> void:
		super(h)
		s = soldier
		full = false
		pal = Kit.PAL_GEOSCAPE
		backpal = 6

	func paint(px) -> void:
		Kit.window(px, 48, 60, 224, 80, 1, "BACK13.SCR")
		Kit.text(px, 53, 75, 214, 9, "SACK " + str(s.name) + "?", 1, false, 1)
		btn(px, 64, 110, 80, 16, Text.line(76, "OK"), _ok)
		btn(px, 176, 110, 80, 16, Text.line(49, "CANCEL"), back)

	func _ok() -> void:
		Ops.sack(state, base, s)
		host.stack.pop_back() # this
		host.stack.pop_back() # the sheet
		host.redraw()

## The fallen.
class Memorial extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_BASESCAPE
		backpal = 1

	func paint(px) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK02.SCR")
		Kit.text(px, 5, 8, 310, 17, "MEMORIAL", 1, true, 1)
		var dead: Array = state.soldiers.filter(func(s): return s.get("dead", false))
		list(px, 8, 40, 288, 128, [[16, 150, 0], [170, 100, 0]], dead.map(func(s): return [s.name, Text.name(str(s.rank))]), 244)
		btn(px, 8, 176, 304, 16, Text.line(76, "OK"), back)

## The craft at the base: name, status, weapons, crew and HWPs. A click opens a craft (unless it is out).
class CraftList extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_BASESCAPE
		backpal = 4

	func paint(px) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK14.SCR")
		Kit.text(px, 16, 8, 298, 17, "INTERCEPTION CRAFT", 1, true)
		Kit.text(px, 16, 24, 298, 17, Text.label(319, "Base>", base.name), 1, true)
		Kit.text(px, 16, 40, 94, 9, Text.line(320, "NAME"), 1)
		Kit.text(px, 110, 40, 50, 9, Text.line(321, "STATUS"), 1)
		Kit.text_wrapped(px, 160, 40, 50, Text.line(642, "WEAPON SYSTEMS"), 1)
		Kit.text(px, 210, 40, 58, 9, Text.line(643, "CREW"), 1)
		Kit.text(px, 268, 40, 46, 9, Text.line(644, "SWSs"), 1)
		var crafts := Ops.crafts_of(state, base)
		var rows := crafts.map(func(c): return [c.name, _status(c), "%d/%d" % [c.get("weapons",[]).size(),Ops.mounts(c)], str(Ops.crew_of(state, c).size()), str(c.get("vehicles",[]).size())])
		list(px, 8, 58, 288, 118, [[16, 94, 0], [110, 50, 0], [160, 50, 1], [210, 58, 1], [268, 28, 1]], rows, 244,
			func(i): _open(crafts[i]))
		btn(px, 16, 176, 288, 16, Text.line(76, "OK"), back)

	static func _status(c: Dictionary) -> String:
		if c.get("service","")!="":return c.service.to_upper()
		match c.get("status", "home"):
			"home":
				return Text.line(268, "READY")
			"out", "there":
				return Text.line(269, "OUT")
			"back":
				return "RETURNING"
		return str(c.status).to_upper()

	func _open(c: Dictionary) -> void:
		if c.get("status", "home") != "home":
			return
		go(CraftInfo.new(host, c))

## A craft: its picture, damage and fuel, and the way to its crew and equipment.
class CraftInfo extends "res://basescape/page.gd":
	var c: Dictionary

	func _init(h, craft: Dictionary) -> void:
		super(h)
		c = craft
		pal = Kit.PAL_BASESCAPE
		backpal = 4

	func paint(px) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK14.SCR")
		Kit.text(px, 80, 8, 140, 16, str(c.name), 1, true, 1)
		var kind:=preload("res://interception/rules.gd").craft_key(c.type)
		var hull:int=preload("res://interception/rules.gd").CRAFT.get(kind,{}).get("damage_max",160)
		Kit.text(px, 14, 24, 100, 17, Text.label(645, "DAMAGE>", "%d%%" % ceili(100.0*c.get("damage",0)/hull)), 1)
		var fuel_max: int = Rules.TRANSPORTS[c.type].fuel
		Kit.text(px, 228, 24, 82, 17, Text.label(306, "FUEL>", "%d%%" % clampi(int(float(c.get("fuel", fuel_max)) * 100.0 / fuel_max), 0, 100)), 1)
		Kit.draw_bit(px, int(Rules.CRAFT_PICTURE.get(c.type, 33)), 144, 52)
		btn(px, 14, 96, 64, 16, Text.line(323, "CREW"), func(): go(CraftCrew.new(host, c)))
		btn(px, 14, 120, 64, 16, Text.line(324, "EQUIPMENT"), func(): go(CraftEquipment.new(host, c)))
		btn(px, 128, 168, 64, 24, Text.line(76, "OK"), back)
		var guns:Array=c.get("weapons",[])
		for slot in mini(Ops.mounts(c),guns.size()+1):
			var label:="Fit weapon"
			if slot<guns.size():label="%s  %d" % [Ops.Intercept.WEAPONS[guns[slot].type].short,guns[slot].ammo]
			btn(px,14+198*slot,52,94,18,label,_choose.bind(slot))
		if c.get("shortage","")!="":
			Kit.text(px,12,148,296,9,"Required: "+str(c.shortage),1,false,1)
		var crew := Ops.crew_of(state, c).size()
		for k in crew:
			Kit.draw_bit(px, 38, 85 + (k % 20) * 10, 91 + (k / 20) * 13)
		var items := 0
		for n in c.get("items", {}):
			items += int(c.items[n])
		for k in ceili(items / 4.0):
			Kit.draw_bit(px, 40, 85 + k * 10, 121)

	func _choose(slot:int) -> void:
		go(ChooseWeapon.new(host,c,slot))

class ChooseWeapon extends "res://basescape/page.gd":
	var craft:Dictionary
	var slot:int
	func _init(h,c:Dictionary,index:int) -> void:
		super(h)
		craft=c
		slot=index
		pal=Kit.PAL_BASESCAPE
		backpal=4

	func paint(px) -> void:
		Kit.window(px,0,0,320,200,1,"BACK14.SCR")
		Kit.text(px,10,10,300,17,craft.name+"   /   Weapon "+str(slot+1),1,true,1)
		var y:=35
		for n in Ops.Intercept.WEAPONS:
			if base.stores.get(n,0)<=0:continue
			var clip:String=Ops.Intercept.WEAPONS[n].clip
			btn(px,20,y,168,16,n,_select.bind(n))
			Kit.text(px,200,y+4,110,9,"Ammo  %d" % base.stores.get(clip,0) if clip!="" else "Self charging",1)
			y+=19
		if slot<craft.get("weapons",[]).size():btn(px,20,168,128,18,"Remove",_select.bind(""))
		btn(px,172,168,128,18,"Cancel",back)

	func _select(weapon:String) -> void:
		Ops.fit(base,craft,slot,weapon)
		back()

## Choosing the crew: every aquanaut at the base, those aboard in another colour; a click puts one on or takes him
## off; a right click opens his sheet.
class CraftCrew extends "res://basescape/page.gd":
	var c: Dictionary

	func _init(h, craft: Dictionary) -> void:
		super(h)
		c = craft
		pal = Kit.PAL_GEOSCAPE
		backpal = 2

	func paint(px) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK02.SCR")
		Kit.text(px, 16, 7, 300, 17, Text.s(333, "Select Squad for ") + str(c.name), 1, true)
		var crew := Ops.crew_of(state, c).size()
		Kit.text(px, 16, 24, 110, 9, Text.label(334, "SPACE AVAILABLE>", Ops.crew_space(c) - crew), 1)
		Kit.text(px, 122, 24, 110, 9, Text.label(335, "SPACE USED>", crew), 1)
		Kit.text(px, 16, 32, 114, 9, Text.line(320, "NAME"), 1)
		Kit.text(px, 122, 32, 102, 9, Text.line(336, "RANK"), 1)
		Kit.text(px, 224, 32, 84, 9, Text.line(337, "CRAFT"), 1)
		var soldiers := Ops.soldiers_of(state, base)
		var rows := []
		var colours := []
		for s in soldiers:
			var on: Dictionary = state.find(state.crafts, int(s.get("craft", -1)))
			rows.append([s.name, Text.name(str(s.rank)), "Wounded %dd" % s.recovery_days if s.get("recovery_days",0)>0 else on.get("name", Text.line(308, "NONE"))])
			colours.append(239 if int(s.get("craft", -1)) == int(c.id) else (244 if on.is_empty() else 1))
		list(px, 8, 40, 288, 128, [[16, 106, 0], [122, 102, 0], [224, 72, 0]], rows, colours, _toggle.bind(soldiers),
			func(i): go(SoldierInfo.new(host, soldiers, i)))
		btn(px, 164, 176, 148, 16, Text.line(76, "OK"), back)

	func _toggle(i: int, soldiers: Array) -> void:
		var why := Ops.toggle_crew(state, c, soldiers[i])
		if why != "":
			message = why

## Loading a craft: each item in the stores and on the craft; the arrows move one, a right click as many as can go.
class CraftEquipment extends "res://basescape/page.gd":
	var c: Dictionary

	func _init(h, craft: Dictionary) -> void:
		super(h)
		c = craft
		pal = Kit.PAL_GEOSCAPE
		backpal = 2

	func _aboard(n: String) -> int:
		return c.get("vehicles",[]).count(n) if n in Rules.PLATFORMS else int(c.get("items",{}).get(n,0))

	func _load(n: String, count: int) -> void:
		if n in Rules.PLATFORMS:
			var spec: Array = Rules.PLATFORM_AMMO[Rules.PLATFORMS[n]]
			var stock := int(base.stores.get(spec[0],0))
			if count > 0 and base.stores.get(n,0) > 0 and spec[0] != "" and stock < spec[1]:
				message = "Not enough %s\n%d available, %d needed" % [spec[0],stock,spec[1]]
				return
			Ops.load_vehicle(state,base,c,n,count)
		else: Ops.load_craft(base,c,n,count)

	func _names() -> Array:
		var names := {}
		for n in base.stores:
			if n in Rules.PLATFORMS or (Rules.item(n).get("kind", "") == "equipment" and not Rules.item(n).get("armour", false)):
				names[n] = true
		for n in c.get("items", {}):
			names[n] = true
		for n in c.get("vehicles",[]): names[n]=true
		var out: Array = names.keys()
		out.sort_custom(func(a, b):
			var ia := Rules.BUY_ORDER.find(a)
			var ib := Rules.BUY_ORDER.find(b)
			return (ia if ia >= 0 else 999) < (ib if ib >= 0 else 999) or (ia == ib and a < b))
		return out

	func paint(px) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK04.SCR")
		Kit.text(px, 16, 7, 300, 17, Text.s(339, "Equipment for ") + str(c.name), 1, true)
		var on := 0
		for n in c.get("items", {}):
			on += int(c.items[n])
		Kit.text(px, 16, 24, 110, 9, Text.label(334, "SPACE AVAILABLE>", int(Rules.CRAFT_ITEMS_MAX.get(c.type, 80)) - on), 1)
		Kit.text(px, 130, 24, 110, 9, Text.label(335, "SPACE USED>", on), 1)
		Kit.text(px, 244, 24, 71, 9, Text.line(820, "AQUANAUTS") + "> %d" % Ops.crew_of(state, c).size(), 1)
		Kit.text(px, 16, 32, 144, 9, Text.line(97, "ITEM"), 1)
		Kit.text(px, 160, 32, 42, 9, Text.line(934, "STORES"), 1, false, 2)
		Kit.text(px, 245, 32, 50, 9, Text.line(337, "CRAFT"), 1)
		var names := _names()
		var rows := names.map(func(n):
			var label := ("  " if Rules.item(n).get("ammo", false) else "") + Text.name(n)
			if n in Rules.PLATFORMS:
				var spec: Array = Rules.PLATFORM_AMMO[Rules.PLATFORMS[n]]
				label += " (%d)" % spec[1]
			return [label, str(base.stores.get(n, 0)), str(_aboard(n))])
		var colours := names.map(func(n): return 239 if _aboard(n) > 0 else 244)
		list(px, 8, 40, 288, 128, [[16, 156, 0], [172, 30, 2], [255, 41, 0]], rows, colours, Callable(), Callable(), true)
		var visible := 16
		for k in visible:
			var r := k + scroll
			if r >= names.size():
				break
			var n: String = names[r]
			var y := 40 + k * 8
			arrow(px, 203, y, 10, 7, "left", func(): _load(n, -1), func(): _load(n, -999), 1, 8)
			arrow(px, 215, y, 10, 7, "right", func(): _load(n, 1), func(): _load(n, 999), 1, 8)
		btn(px, 16, 176, 288, 16, Text.line(76, "OK"), back)
