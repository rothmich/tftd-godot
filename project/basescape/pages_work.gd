extends RefCounted
## Research and Manufacture, as the game has them: Current Research, the new projects, the scientists on one;
## Current Production, the production items, starting one, the technicians and units on one. The rules are
## base_research.gd and base_production.gd; the places are the game's (as OpenXcom lays its screens out).

const Research := preload("res://basescape/base_research.gd")
const Production := preload("res://basescape/base_production.gd")

## The game's word for how a project goes (base_research.gd progress_word), its ENGLISH.DAT string.
const PROGRESS_IDS := {"None": 50, "Unknown": 51, "Poor": 52, "Average": 53, "Good": 54, "Excellent": 55}

# ---- research ----

## CURRENT RESEARCH: the scientists, the room in the laboratories, the projects under way.
class CurrentResearch extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE
		backpal = 0

	func paint(px) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK05.SCR")
		Kit.text(px, 5, 8, 310, 17, Text.line(78, "CURRENT RESEARCH"), 1, true, 1)
		Kit.text(px, 10, 24, 150, 9, Text.label(79, "Scientists Available>", Research.scientists_free(state, base)), 1)
		Kit.text(px, 160, 24, 150, 9, Text.label(80, "Scientists Allocated>", Research.scientists_on(state, base)), 1)
		Kit.text(px, 10, 34, 300, 9, Text.label(81, "Laboratory Space Available>", Research.lab_space_free(state, base)), 1)
		Kit.text_wrapped(px, 10, 44, 110, Text.line(82, "RESEARCH PROJECT"), 1)
		Kit.text_wrapped(px, 120, 44, 106, Text.line(83, "SCIENTISTS ALLOCATED"), 1)
		Kit.text(px, 226, 44, 84, 9, Text.line(84, "PROGRESS"), 1)
		var mine := Research.projects(state, base)
		var rows: Array = mine.map(func(r):
			return [Text.topic(r.topic), str(r.scientists), Research.progress(r)])
		list(px, 8, 62, 288, 112, [[16, 158, 0], [174, 58, 0], [232, 70, 0]], rows, 239,
			func(i): go(ResearchInfo.new(host, mine[i])))
		btn(px, 8, 176, 105, 16, Text.line(85, "New Project"), func(): go(NewResearch.new(host)))
		btn(px, 116, 176, 105, 16, "Plan (%d)" % base.get("queue",[]).size(), func(): go(ResearchPlan.new(host)))
		btn(px, 224, 176, 88, 16, Text.line(76, "OK"), back)

class ResearchPlan extends "res://basescape/page.gd":
	func paint(px) -> void:
		Kit.window(px,0,0,320,200,1,"BACK05.SCR")
		Kit.text(px,8,6,304,18,"RESEARCH PLAN",1,true,1)
		Kit.text(px,10,27,300,10,"Select a topic to queue it or remove it.",1)
		Kit.text(px,10,38,300,10,"Free scientists start queued work at midnight.",1)
		var queue: Array = base.get("queue",[])
		var names := queue.duplicate()
		for n in Research.available(state,base):
			if n not in names: names.append(n)
		var rows := []
		for n in names:
			var mark := str(queue.find(n)+1) if n in queue else "+"
			var days := int(Research.topic(n).get("cost",0))
			rows.append([mark,Text.topic(n),str(days)])
		Kit.text(px,12,52,290,10,"Order       Topic                                     Staff days",1)
		list(px,8,64,288,104,[[14,32,0],[47,189,0],[242,50,0]],rows,239,
			func(i): Research.plan(state,base,names[i]); host.redraw())
		btn(px,12,176,296,16,"Back",back)

## NEW RESEARCH PROJECTS: what may be begun at the base; a click asks to begin it.
class NewResearch extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		full = false
		pal = Kit.PAL_GEOSCAPE
		backpal = 0

	func paint(px) -> void:
		Kit.window(px, 45, 30, 230, 140, 1, "BACK05.SCR")
		Kit.text(px, 50, 38, 220, 17, Text.line(86, "NEW RESEARCH PROJECTS"), 1, true, 1)
		var names := Research.available(state, base)
		list(px, 53, 54, 198, 88, [[61, 190, 0]], names.map(func(n): return [Text.topic(n)]), 239,
			func(i): go(ConfirmResearch.new(host, names[i])))
		btn(px, 61, 146, 198, 16, Text.line(76, "OK"), back)

## The topic, once more: OK begins it (its real cost drawn, a live alien taken) and puts scientists on it.
class ConfirmResearch extends "res://basescape/page.gd":
	var topic := ""

	func _init(h, t: String) -> void:
		super(h)
		topic = t
		full = false
		pal = Kit.PAL_GEOSCAPE
		backpal = 0

	func paint(px) -> void:
		Kit.window(px, 45, 60, 230, 80, 1, "BACK05.SCR")
		Kit.text(px, 50, 72, 220, 17, Text.topic(topic), 1, true, 1)
		btn(px, 61, 112, 90, 16, Text.line(91, "START PROJECT"), _ok)
		btn(px, 169, 112, 90, 16, Text.line(49, "CANCEL"), back)

	func _ok() -> void:
		var r := Research.start(state, base, topic)
		host.stack.pop_back() # this
		host.stack.pop_back() # the list
		if not r.is_empty():
			host.push(ResearchInfo.new(host, r))
		host.redraw()

## One project: the scientists on it, more or fewer with the arrows (held, again and again; right click, all).
class ResearchInfo extends "res://basescape/page.gd":
	var r: Dictionary

	func _init(h, project: Dictionary) -> void:
		super(h)
		r = project
		full = false
		pal = Kit.PAL_GEOSCAPE
		backpal = 0

	func paint(px) -> void:
		Kit.window(px, 45, 30, 230, 140, 1, "BACK05.SCR")
		Kit.text(px, 50, 38, 220, 17, Text.topic(r.topic), 1, true, 1)
		Kit.text(px, 61, 60, 198, 9, Text.label(87, "SCIENTISTS AVAILABLE>", Research.scientists_free(state, base)), 1)
		Kit.text(px, 61, 70, 198, 9, Text.label(88, "LABORATORY SPACE AVAILABLE>", Research.lab_space_free(state, base)), 1)
		Kit.text(px, 61, 86, 198, 17, Text.label(80, "Scientists Allocated>", int(r.scientists)), 1, true)
		Kit.text(px, 92, 110, 120, 9, Text.line(89, "Increase"), 1)
		arrow(px, 61, 108, 24, 13, "up", func(): _by(1), func(): _by(9999))
		Kit.text(px, 92, 126, 120, 9, Text.line(90, "Decrease"), 1)
		arrow(px, 61, 124, 24, 13, "down", func(): _by(-1), func(): _by(-9999))
		btn(px, 61, 146, 60, 16, "Pause", func(): _by(-9999))
		btn(px, 125, 146, 60, 16, "Max", func(): _by(9999))
		btn(px, 189, 146, 70, 16, Text.line(76, "OK"), back)

	func _by(n: int) -> void:
		Research.set_scientists(state, base, r, int(r.scientists) + n)
		host.redraw()

# ---- manufacture ----

## CURRENT PRODUCTION: the engineers, the workshops' room, the money, what is being made.
class CurrentProduction extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE
		backpal = 2

	func paint(px) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK17.SCR")
		Kit.text(px, 5, 8, 310, 17, Text.line(92, "CURRENT PRODUCTION"), 1, true, 1)
		Kit.text(px, 8, 24, 150, 9, Text.label(93, "Technicians Available>", Production.engineers_free(state, base)), 1)
		Kit.text(px, 160, 24, 150, 9, Text.label(94, "Technicians Allocated>", Production.engineers_on(state, base)), 1)
		Kit.text(px, 8, 34, 150, 9, Text.label(95, "Workshop Space Available>", Production.space_free(state, base)), 1)
		Kit.text(px, 160, 34, 150, 9, Text.label(96, "Current Funds>", Kit.money(state.funds)), 1)
		Kit.text(px, 16, 62, 70, 9, Text.line(97, "ITEM"), 1)
		for h in [[88, 52, Text.line(98, "Technicians Allocated")], [142, 44, Text.line(99, "Units Produced")],
				[188, 40, Text.line(100, "Total to Produce")], [230, 40, Text.line(101, "Cost per Unit")],
				[274, 32, Text.line(102, "Days/Hours Left")]]:
			Kit.text_wrapped(px, h[0], 44, h[1], h[2], 1, 1)
		var mine := Production.projects(state, base)
		var rows: Array = mine.map(func(m):
			var h := Production.hours_left(m)
			return [Text.name(m.item), str(m.engineers), str(m.produced), "Endless" if m.get("infinite",false) else str(m.total),
				Kit.money(int(Production.project(m.item).get("cost", 0))),
				"-" if h < 0 else "%d/%d" % [h / 24, h % 24]])
		list(px, 8, 80, 298, 88, [[16, 72, 0], [88, 52, 1], [142, 44, 1], [188, 40, 1], [226, 46, 2], [274, 32, 1]],
			rows, 244, func(i): go(ProductionInfo.new(host, mine[i])))
		btn(px, 8, 176, 148, 16, Text.line(103, "New Production"), func(): go(NewProduction.new(host)))
		btn(px, 164, 176, 148, 16, Text.line(76, "OK"), back)

## PRODUCTION ITEMS: what may be made at the base, and what kind of thing it is.
class NewProduction extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		full = false
		pal = Kit.PAL_GEOSCAPE
		backpal = 2

	func paint(px) -> void:
		Kit.window(px, 0, 22, 320, 156, 1, "BACK17.SCR")
		Kit.text(px, 5, 30, 310, 17, Text.line(104, "Production Items"), 1, true, 1)
		Kit.text(px, 16, 50, 150, 9, Text.line(97, "ITEM"), 1)
		Kit.text(px, 180, 50, 120, 9, Text.line(105, "CATEGORY"), 1)
		var names := Production.available(state, base)
		var rows: Array = names.map(func(n): return [Text.name(n), Text.name(str(Production.project(n).get("category", "")))])
		list(px, 8, 62, 288, 88, [[16, 160, 0], [180, 116, 0]], rows, 244,
			func(i): go(StartProduction.new(host, names[i])))
		btn(px, 8, 154, 304, 16, Text.line(76, "OK"), back)

## What one unit takes: the engineers' hours, the money, the room, the special materials. START PRODUCTION when
## there is the money and the materials for a unit.
class StartProduction extends "res://basescape/page.gd":
	var item := ""

	func _init(h, it: String) -> void:
		super(h)
		item = it
		full = false
		pal = Kit.PAL_GEOSCAPE
		backpal = 2

	func paint(px) -> void:
		var p := Production.project(item)
		Kit.window(px, 0, 20, 320, 160, 1, "BACK17.SCR")
		Kit.text(px, 5, 28, 310, 17, Text.name(item), 1, true, 1)
		Kit.text(px, 16, 50, 290, 9, "%d %s" % [int(p.hours), Text.line(107, "Technician hours to produce one unit")], 1)
		Kit.text(px, 16, 60, 290, 9, Text.label(108, "Cost per unit>$", Kit.money(int(p.cost)).replace("$", "")), 1)
		Kit.text(px, 16, 70, 290, 9, Text.label(109, "Work Space Required>", int(p.space)), 1)
		var uses: Dictionary = p.get("uses", {})
		if not uses.is_empty():
			Kit.text(px, 16, 86, 290, 9, Text.line(110, "SPECIAL MATERIALS REQUIRED"), 1)
			Kit.text_wrapped(px, 16, 96, 120, Text.line(111, "ITEM REQUIRED"), 1)
			Kit.text_wrapped(px, 150, 96, 60, Text.line(112, "UNITS REQUIRED"), 1)
			Kit.text_wrapped(px, 220, 96, 70, Text.line(113, "UNITS AVAILABLE"), 1)
			var rows: Array = uses.keys().map(func(k): return [Text.name(k), str(uses[k]), str(int(base.stores.get(k, 0)))])
			list(px, 8, 114, 288, 32, [[16, 130, 0], [150, 50, 2], [220, 50, 2]], rows, 244)
		btn(px, 8, 156, 148, 16, Text.line(49, "CANCEL"), back)
		if Production.short_of(state, base, item) == "":
			btn(px, 164, 156, 148, 16, Text.line(106, "START PRODUCTION"), _start)

	func _start() -> void:
		var why := Production.start(state, base, item)
		if why != "":
			message = why
			return
		var m: Dictionary = Production.projects(state, base).back()
		host.stack.pop_back() # this
		host.stack.pop_back() # the list
		host.push(ProductionInfo.new(host, m))

## One project: the engineers on it and the units to make, more or fewer with the arrows; STOP PRODUCTION.
class ProductionInfo extends "res://basescape/page.gd":
	var m: Dictionary

	func _init(h, project: Dictionary) -> void:
		super(h)
		m = project
		full = false
		pal = Kit.PAL_GEOSCAPE
		backpal = 2

	func paint(px) -> void:
		Kit.window(px, 0, 20, 320, 160, 1, "BACK17.SCR")
		Kit.text(px, 5, 28, 310, 17, Text.name(m.item), 1, true, 1)
		Kit.text(px, 16, 50, 290, 9, Text.label(115, "TECHNICIANS AVAILABLE>", Production.engineers_free(state, base)), 1)
		Kit.text(px, 16, 60, 290, 9, Text.label(116, "WORKSHOP SPACE AVAILABLE>", Production.space_free(state, base)), 1)
		Kit.text(px, 16, 76, 150, 17, Text.line(117, "Technicians") + " " + Text.line(118, "Allocated"), 1, false)
		Kit.text(px, 16, 86, 100, 17, str(m.engineers), 244, true)
		arrow(px, 120, 80, 24, 13, "up", func(): _eng(1), func(): _eng(9999))
		arrow(px, 120, 96, 24, 13, "down", func(): _eng(-1), func(): _eng(-9999))
		Kit.text(px, 168, 76, 150, 17, Text.line(121, "Units to") + " " + Text.line(122, "Produce"), 1, false)
		Kit.text(px, 168, 86, 100, 17, "Endless" if m.get("infinite",false) else str(m.total), 244, true)
		arrow(px, 272, 80, 24, 13, "up", func(): _units(1), func(): _units(10))
		arrow(px, 272, 96, 24, 13, "down", func(): _units(-1), func(): _units(-10))
		Kit.text(px, 16, 120, 290, 9, Text.line(99, "Units Produced") + "> %d" % int(m.produced), 1)
		if not Production.project(m.item).get("craft",false):
			btn(px,8,134,148,16,"Continuous: On" if m.get("infinite",false) else "Continuous: Off",_toggle.bind("infinite"))
			btn(px,164,134,148,16,"Sell output" if m.get("sell",false) else "Keep output",_toggle.bind("sell"))
		btn(px, 8, 156, 148, 16, Text.line(114, "STOP PRODUCTION"), _stop)
		btn(px, 164, 156, 148, 16, Text.line(76, "OK"), back)

	func _toggle(key:String) -> void:
		m[key]=not m.get(key,false)
		if key=="infinite" and not m[key]:m.total=maxi(int(m.total),int(m.produced)+1)
		host.redraw()

	func _eng(n: int) -> void:
		Production.set_engineers(state, base, m, int(m.engineers) + n)
		host.redraw()

	func _units(n: int) -> void:
		var why := Production.set_total(state, base, m, int(m.total) + n)
		if why != "":
			message = why
		host.redraw()

	func _stop() -> void:
		Production.stop(state, m)
		back()
