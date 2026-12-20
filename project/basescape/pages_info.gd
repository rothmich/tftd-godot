extends RefCounted
## Base Information (and its Stores, Transfers and Monthly Costs): the game's screens, at the game's places on its
## 320 x 200 screen. Research and Manufacture are in pages_work.gd.

const Draw := preload("res://basescape/base_draw.gd")
const Research := preload("res://basescape/base_research.gd")
const Production := preload("res://basescape/base_production.gd")

## Base Information: people, room, defence and sonar, each as a number and a bar; the base's name.
class BaseInfo extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE

	func paint(px) -> void:
		Kit.picture(px, "BACK07.SCR", 0, 0, Kit.W, Kit.H)
		Kit.text(px, 8, 8, 127, 16, str(base.name), 1, true)
		Draw.draw_mini(px, self, state, base, 182, 8)
		Kit.text(px, 8, 30, 300, 9, Text.line(128, "PERSONNEL AVAILABLE> PERSONNEL TOTAL>"), 1)
		var soldiers := Ops.soldiers_of(state, base)
		var free := soldiers.filter(func(s): return int(s.get("craft", -1)) < 0 or state.find(state.crafts, int(s.craft)).get("status", "home") == "home").size()
		_row(px, 41, Text.line(129, "Aquanauts"), "%d:%d" % [free, soldiers.size()], free, soldiers.size(), 1.0, 123, 124)
		var eng := int(base.engineers)
		var busy_eng: int = Production.engineers_on(state, base)
		_row(px, 51, Text.line(130, "Engineers"), "%d:%d" % [eng - busy_eng, eng], eng - busy_eng, eng, 1.0, 123, 124)
		var sci := int(base.scientists)
		var busy_sci: int = Research.scientists_on(state, base)
		_row(px, 61, Text.line(131, "Scientists"), "%d:%d" % [sci - busy_sci, sci], sci - busy_sci, sci, 1.0, 123, 124)
		Kit.text(px, 8, 72, 300, 9, Text.line(132, "SPACE USED> SPACE AVAILABLE>"), 1)
		var y := 83
		for entry in [[Text.line(133, "Living Quarters"), "personnel"], [Text.line(134, "Stores"), "storage"],
				[Text.line(135, "Laboratories"), "labs"], [Text.line(136, "Workshops"), "workshops"]]:
			var u := Ops.used(state, base, entry[1])
			var a := Ops.capacity(base, entry[1])
			_row(px, y, entry[0], "%d:%d" % [floori(u + 0.05), a], u, a, 0.5, 157, 158)
			y += 10
		var pens := Ops.capacity(base, "crafts")
		_row(px, 123, Text.line(137, "Sub Pens"), "%d:%d" % [int(Ops.used(state, base, "crafts")), pens], Ops.used(state, base, "crafts"), pens, 18.0, 157, 158)
		var d := Ops.defense(base)
		_row(px, 138, Text.line(139, "Defence Strength"), str(d), d, d, 0.125, 10, 12)
		var det := Ops.detection(base)
		_row(px, 153, Text.line(138, "Short Range Detection"), str(det.x), det.x, det.x, 25.0, 128, 129)
		_row(px, 163, Text.line(933, "Long Range Detection"), str(det.y), det.y, det.y, 25.0, 128, 129)
		btn(px, 10, 180, 30, 14, Text.line(76, "OK"), back)
		btn(px, 46, 180, 80, 14, Text.line(140, "TRANSFERS"), func(): go(Transfers.new(host)))
		btn(px, 132, 180, 80, 14, Text.line(934, "STORES"), func(): go(Stores.new(host)))
		btn(px, 218, 180, 92, 14, Text.line(954, "MONTHLY COSTS"), func(): go(Costs.new(host)))

	func _row(px, y: int, label: String, number: String, value: float, most: float, scale: float,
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

	func paint(px) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK13.SCR")
		Kit.text(px, 10, 8, 300, 17, Text.line(934, "STORES"), 1, true, 1)
		Kit.text(px, 10, 32, 142, 9, Text.line(97, "ITEM"), 1)
		Kit.text(px, 152, 32, 88, 9, Text.line(127, "QUANTITY"), 1)
		Kit.text(px, 240, 32, 74, 9, Text.line(335, "SPACE USED>").trim_suffix(">"), 1)
		var names: Array = base.stores.keys()
		names.sort()
		var rows := names.map(func(n): return [Text.name(n), str(base.stores[n]), "%.1f" % (Rules.item(n).size * int(base.stores[n]))])
		list(px, 8, 40, 288, 128, [[10, 140, 0], [152, 50, 0], [240, 60, 0]], rows, 244, Callable(), Callable(), true)
		btn(px, 8, 176, 304, 16, Text.line(76, "OK"), back)

## The month's bill for this base, line by line.
class Costs extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE
		backpal = 0

	func paint(px) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK13.SCR")
		Kit.text(px, 10, 8, 300, 17, Text.line(954, "MONTHLY COSTS"), 1, true, 1)
		var c := Ops.monthly_costs(state, base)
		var soldiers := Ops.soldiers_of(state, base).size()
		Kit.text(px, 10, 28, 110, 9, Text.line(955, "Flying Sub Rental"), 1)
		Kit.text(px, 120, 28, 60, 9, Text.line(958, "Cost per unit"), 1, false, 2)
		Kit.text(px, 186, 28, 40, 9, Text.line(959, "Quantity"), 1, false, 2)
		Kit.text(px, 232, 28, 70, 9, Text.line(960, "Total"), 1, false, 2)
		var rows := []
		for cr in Ops.crafts_of(state, base):
			var rent: int = Rules.CRAFT_BUY.get(cr.type, {}).get("rent", 0)
			if rent > 0:
				rows.append([Text.name(cr.type), Kit.money(rent), "1", Kit.money(rent)])
		rows.append([Text.line(956, "Salaries"), "", "", ""])
		rows.append([Text.line(129, "Aquanauts"), Kit.money(Rules.SOLDIER_SALARY), str(soldiers), Kit.money(c.soldiers)])
		rows.append([Text.line(130, "Engineers"), Kit.money(Rules.ENGINEER_SALARY), str(base.engineers), Kit.money(c.engineers)])
		rows.append([Text.line(131, "Scientists"), Kit.money(Rules.SCIENTIST_SALARY), str(base.scientists), Kit.money(c.scientists)])
		rows.append([Text.line(957, "Base maintenance"), "", "", Kit.money(c.facilities)])
		list(px, 8, 40, 300, 100, [[10, 110, 0], [120, 60, 2], [186, 40, 2], [232, 70, 2]], rows, 244)
		Kit.text(px, 10, 150, 200, 9, Text.line(960, "Total"), 1)
		Kit.text(px, 220, 150, 80, 9, Kit.money(c.total), 244, false, 2)
		btn(px, 8, 176, 304, 16, Text.line(76, "OK"), back)

## What is on its way to this base.
class Transfers extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE
		backpal = 6

	func paint(px) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK13.SCR")
		Kit.text(px, 10, 8, 300, 17, Text.line(141, "TRANSFERS"), 1, true, 1)
		Kit.text(px, 10, 32, 150, 9, Text.line(97, "ITEM"), 1)
		Kit.text(px, 170, 32, 60, 9, Text.line(127, "QUANTITY"), 1)
		Kit.text(px, 240, 32, 70, 9, Text.line(142, "ARRIVAL TIME (hours)"), 1)
		var rows: Array = base.transfers.map(func(t): return [Text.name(t.what), str(t.count), str(ceili(float(t.hours)))])
		list(px, 8, 44, 288, 128, [[10, 150, 0], [170, 50, 0], [240, 60, 0]], rows, 244, Callable(), Callable(), true)
		btn(px, 8, 176, 304, 16, Text.line(76, "OK"), back)
