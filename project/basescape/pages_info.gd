extends RefCounted
## Base Information (and its Stores and Monthly Costs), Research and Manufacture: the game's screens, at the game's
## places on its 320 x 200 screen. Research and manufacture are only shown: nothing works them yet.

const Draw := preload("res://basescape/base_draw.gd")

## Base Information: people, room, defence and sonar, each as a number and a bar; the base's name.
class BaseInfo extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE

	func paint(px: PackedByteArray) -> void:
		Kit.picture(px, "BACK07.SCR", 0, 0, Kit.W, Kit.H)
		Kit.text(px, 8, 8, 127, 16, str(base.name), 1, true)
		Draw.draw_mini(px, self, state, base, 182, 8)
		Kit.text(px, 8, 30, 300, 9, "PERSONNEL AVAILABLE>PERSONNEL TOTAL>", 1)
		var soldiers := Ops.soldiers_of(state, base)
		var free := soldiers.filter(func(s): return int(s.get("craft", -1)) < 0 or state.find(state.crafts, int(s.craft)).get("status", "home") == "home").size()
		_row(px, 41, "Aquanauts", "%d:%d" % [free, soldiers.size()], free, soldiers.size(), 1.0, 123, 124)
		var eng := int(base.engineers)
		var busy_eng := Ops.used(state, base, "workshops")
		_row(px, 51, "Engineers", "%d:%d" % [eng - busy_eng, eng], eng - busy_eng, eng, 1.0, 123, 124)
		var sci := int(base.scientists)
		var busy_sci := Ops.used(state, base, "labs")
		_row(px, 61, "Scientists", "%d:%d" % [sci - busy_sci, sci], sci - busy_sci, sci, 1.0, 123, 124)
		Kit.text(px, 8, 72, 300, 9, "SPACE USED>SPACE AVAILABLE>", 1)
		var y := 83
		for entry in [["Living Quarters", "personnel"], ["Stores", "storage"], ["Laboratories", "labs"],
				["Workshops", "workshops"]]:
			var u := Ops.used(state, base, entry[1])
			var a := Ops.capacity(base, entry[1])
			_row(px, y, entry[0], "%d:%d" % [floori(u + 0.05), a], u, a, 0.5, 157, 158)
			y += 10
		var pens := Ops.capacity(base, "crafts")
		_row(px, 123, "Sub Pens", "%d:%d" % [int(Ops.used(state, base, "crafts")), pens], Ops.used(state, base, "crafts"), pens, 18.0, 157, 158)
		var d := Ops.defense(base)
		_row(px, 138, "Defence Strength", str(d), d, d, 0.125, 10, 12)
		var det := Ops.detection(base)
		_row(px, 153, "Short Range Detection", str(det.x), det.x, det.x, 25.0, 128, 129)
		_row(px, 163, "Long Range Detection", str(det.y), det.y, det.y, 25.0, 128, 129)
		btn(px, 10, 180, 30, 14, "OK", back)
		btn(px, 46, 180, 80, 14, "TRANSFERS", func(): go(Transfers.new(host)))
		btn(px, 132, 180, 80, 14, "STORES", func(): go(Stores.new(host)))
		btn(px, 218, 180, 92, 14, "MONTHLY COSTS", func(): go(Costs.new(host)))

	func _row(px: PackedByteArray, y: int, label: String, number: String, value: float, most: float, scale: float,
			c: int, border: int) -> void:
		Kit.text(px, 8, y, 114, 9, label, 1)
		Kit.text(px, 126, y, 36, 9, number, 244)
		Kit.bar(px, 166, y + 2, 150, 5, value, most, c, border, scale)

## The stores: everything the base keeps, how many, and the room it takes.
class Stores extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE
		backpal = 0

	func paint(px: PackedByteArray) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK13.SCR")
		Kit.text(px, 10, 8, 300, 17, "STORES", 1, true, 1)
		Kit.text(px, 10, 32, 142, 9, "ITEM", 1)
		Kit.text(px, 152, 32, 88, 9, "QUANTITY", 1)
		Kit.text(px, 240, 32, 74, 9, "SPACE USED", 1)
		var names: Array = base.stores.keys()
		names.sort()
		var rows := names.map(func(n): return [n, str(base.stores[n]), "%.1f" % (Rules.item(n).size * int(base.stores[n]))])
		list(px, 8, 40, 288, 128, [[10, 140, 0], [152, 50, 0], [240, 60, 0]], rows, 244)
		btn(px, 8, 176, 304, 16, "OK", back)

## The month's bill for this base, line by line.
class Costs extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE
		backpal = 0

	func paint(px: PackedByteArray) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK13.SCR")
		Kit.text(px, 10, 8, 300, 17, "MONTHLY COSTS", 1, true, 1)
		var c := Ops.monthly_costs(state, base)
		var soldiers := Ops.soldiers_of(state, base).size()
		Kit.text(px, 120, 28, 60, 9, "Cost per unit", 1, false, 2)
		Kit.text(px, 186, 28, 40, 9, "Quantity", 1, false, 2)
		Kit.text(px, 232, 28, 70, 9, "Total", 1, false, 2)
		var rows := []
		for cr in Ops.crafts_of(state, base):
			var rent: int = Rules.CRAFT_BUY.get(cr.type, {}).get("rent", 0)
			if rent > 0:
				rows.append(["%s rental" % cr.name, Kit.money(rent), "1", Kit.money(rent)])
		rows.append(["Aquanauts", Kit.money(Rules.SOLDIER_SALARY), str(soldiers), Kit.money(c.soldiers)])
		rows.append(["Engineers", Kit.money(Rules.ENGINEER_SALARY), str(base.engineers), Kit.money(c.engineers)])
		rows.append(["Scientists", Kit.money(Rules.SCIENTIST_SALARY), str(base.scientists), Kit.money(c.scientists)])
		rows.append(["Base maintenance", "", "", Kit.money(c.facilities)])
		list(px, 8, 40, 300, 100, [[10, 110, 0], [120, 60, 2], [186, 40, 2], [232, 70, 2]], rows, 244)
		Kit.text(px, 10, 150, 200, 9, "Total", 1)
		Kit.text(px, 220, 150, 80, 9, Kit.money(c.total), 244, false, 2)
		btn(px, 8, 176, 304, 16, "OK", back)

## What is on its way to this base.
class Transfers extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE
		backpal = 6

	func paint(px: PackedByteArray) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK13.SCR")
		Kit.text(px, 10, 8, 300, 17, "TRANSFERS", 1, true, 1)
		Kit.text(px, 10, 32, 150, 9, "ITEM", 1)
		Kit.text(px, 170, 32, 60, 9, "QUANTITY", 1)
		Kit.text(px, 240, 32, 70, 9, "ARRIVAL TIME (hours)", 1)
		var rows: Array = base.transfers.map(func(t): return [t.what, str(t.count), str(ceili(float(t.hours)))])
		list(px, 8, 44, 288, 128, [[10, 150, 0], [170, 50, 0], [240, 60, 0]], rows, 244)
		btn(px, 8, 176, 304, 16, "OK", back)

## Current research: the scientists, the room in the laboratories, the projects under way.
class Research extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE
		backpal = 0

	func paint(px: PackedByteArray) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK05.SCR")
		Kit.text(px, 5, 8, 310, 17, "CURRENT RESEARCH", 1, true, 1)
		var sci := int(base.scientists)
		var labs := Ops.capacity(base, "labs")
		var on := 0
		for r in state.research:
			if int(r.get("base", base.id)) == int(base.id):
				on += int(r.get("scientists", 0))
		Kit.text(px, 10, 24, 150, 9, "Scientists Available> %d" % (sci - on), 1)
		Kit.text(px, 160, 24, 150, 9, "Scientists Allocated> %d" % on, 1)
		Kit.text(px, 10, 34, 300, 9, "Laboratory Space Available> %d" % (labs - on), 1)
		Kit.text_wrapped(px, 10, 44, 110, "RESEARCH PROJECT", 1)
		Kit.text_wrapped(px, 120, 44, 106, "SCIENTISTS ALLOCATED", 1)
		Kit.text(px, 226, 44, 84, 9, "PROGRESS", 1)
		var rows: Array = _mine().map(func(r): return [r.get("topic", "?"), str(r.get("scientists", 0)),
			"Good" if int(r.get("scientists", 0)) > 0 else "-"])
		list(px, 8, 62, 288, 112, [[16, 158, 0], [174, 58, 0], [232, 70, 0]], rows, 239, _more, _less)
		Kit.text(px, 10, 166, 300, 9, "Click a project: one more scientist; right click: one fewer.", 1)
		btn(px, 8, 176, 148, 16, "NEW PROJECT", _new_project)
		btn(px, 164, 176, 148, 16, "OK", back)

	## Projects to start for now, until research is worked out: the first things the game offers.
	const TOPICS := ["Aquatoid Corpse", "Gillman Corpse", "Sonic Pistol", "Alien Sub Construction", "Zrbite",
		"Aqua Plastics", "Alien Origins"]

	func _mine() -> Array:
		return state.research.filter(func(r): return int(r.get("base", base.id)) == int(base.id))

	func _free() -> int:
		var on := 0
		for r in _mine():
			on += int(r.get("scientists", 0))
		return mini(int(base.scientists), Ops.capacity(base, "labs")) - on

	func _new_project() -> void:
		var taken := _mine().map(func(r): return r.topic)
		for t in TOPICS:
			if not t in taken:
				state.research.append({"topic": t, "scientists": 0, "base": int(base.id)})
				return
		message = "Nothing more to research for now."

	func _more(i: int) -> void:
		var r: Dictionary = _mine()[i] if i < _mine().size() else {}
		if r.is_empty():
			return
		if _free() <= 0:
			message = "No more scientists or laboratory space free."
			return
		r.scientists = int(r.scientists) + 1

	func _less(i: int) -> void:
		var r: Dictionary = _mine()[i] if i < _mine().size() else {}
		if not r.is_empty() and int(r.scientists) > 0:
			r.scientists = int(r.scientists) - 1

## Current production: the engineers, the room in the workshops, what is being made.
class Manufacture extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE
		backpal = 2

	func paint(px: PackedByteArray) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK17.SCR")
		Kit.text(px, 5, 8, 310, 17, "CURRENT PRODUCTION", 1, true, 1)
		var eng := int(base.engineers)
		var on := 0
		for m in state.manufacture:
			if int(m.get("base", base.id)) == int(base.id):
				on += int(m.get("engineers", 0))
		Kit.text(px, 8, 24, 150, 9, "Engineers Available> %d" % (eng - on), 1)
		Kit.text(px, 160, 24, 150, 9, "Engineers Allocated> %d" % on, 1)
		Kit.text(px, 8, 34, 150, 9, "Workshop Space Available> %d" % (Ops.capacity(base, "workshops") - on), 1)
		Kit.text(px, 160, 34, 150, 9, "Current Funds> " + Kit.money(state.funds), 1)
		Kit.text(px, 10, 52, 80, 9, "ITEM", 1)
		Kit.text_wrapped(px, 112, 44, 56, "ENGINEERS ALLOCATED", 1)
		Kit.text_wrapped(px, 168, 44, 56, "UNITS PRODUCED", 1)
		Kit.text_wrapped(px, 222, 44, 44, "COST PER UNIT", 1)
		Kit.text_wrapped(px, 260, 44, 60, "DAYS/ HOURS LEFT", 1)
		var rows: Array = _mine().map(func(m): return [m.get("item", "?"), str(m.get("engineers", 0)),
			"0/%d" % int(m.get("count", 1)), "-", "-"])
		list(px, 8, 80, 288, 88, [[16, 115, 0], [131, 15, 0], [146, 52, 0], [198, 56, 0], [254, 48, 0]], rows, 244,
			_more, _less)
		Kit.text(px, 10, 166, 300, 9, "Click an item: one more engineer; right click: one fewer.", 1)
		btn(px, 8, 176, 148, 16, "NEW PRODUCTION", _new_item)
		btn(px, 164, 176, 148, 16, "OK", back)

	## Things to make for now, until production is worked out: what the stores can take.
	const MAKE := ["Dart Gun", "Jet Harpoon", "Gas Cannon", "Torpedo Launcher", "Magna-Blast Grenade", "Chemical Flare"]

	func _mine() -> Array:
		return state.manufacture.filter(func(m): return int(m.get("base", base.id)) == int(base.id))

	func _free() -> int:
		var on := 0
		for m in _mine():
			on += int(m.get("engineers", 0))
		return mini(int(base.engineers), Ops.capacity(base, "workshops")) - on

	func _new_item() -> void:
		var taken := _mine().map(func(m): return m.item)
		for t in MAKE:
			if not t in taken:
				state.manufacture.append({"item": t, "engineers": 0, "count": 1, "base": int(base.id)})
				return
		message = "Nothing more to make for now."

	func _more(i: int) -> void:
		var m: Dictionary = _mine()[i] if i < _mine().size() else {}
		if m.is_empty():
			return
		if _free() <= 0:
			message = "No more engineers or workshop space free."
			return
		m.engineers = int(m.engineers) + 1

	func _less(i: int) -> void:
		var m: Dictionary = _mine()[i] if i < _mine().size() else {}
		if not m.is_empty() and int(m.engineers) > 0:
			m.engineers = int(m.engineers) - 1
