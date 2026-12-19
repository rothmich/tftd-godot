extends RefCounted
## The base view and what is done on it: building, placing and taking down facilities, choosing another base. The
## other screens are in pages_*.gd. Positions are the game's, on its 320 x 200 screen (docs/base_operations.md).

const Info := preload("res://basescape/pages_info.gd")
const Crew := preload("res://basescape/pages_crew.gd")
const Trade := preload("res://basescape/pages_trade.gd")
const Draw := preload("res://basescape/base_draw.gd")
const Life := preload("res://basescape/base_life.gd")

const CELL := 32 # a facility cell on the screen (base_draw.gd)
const GRID_X := 0
const GRID_Y := 8

## The base: its facilities on the left, its name, place and funds, the other bases, and the game's eleven buttons.
class BaseView extends "res://basescape/page.gd":
	var animated := true # redrawn a few times a second: the rooms' life (base_life.gd)
	var _hover := ""
	var _hover_cell := Vector2i(-1, -1)

	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_BASESCAPE

	func paint(px: PackedByteArray) -> void:
		Draw.draw_grid(px, self, base, state)
		Kit.text(px, 0, 0, 192, 9, _hover, 1)
		Kit.text(px, 193, 0, 127, 17, str(base.get("name", "")), 244, true)
		Kit.text(px, 194, 16, 126, 9, _area(), 244)
		Kit.text(px, 194, 24, 126, 9, "Funds> " + Kit.money(state.funds), 164)
		Draw.draw_mini(px, self, state, base, 192, 41)
		var buttons := []
		if state.bases.size() < Rules.MAX_BASES:
			buttons.append(["BUILD NEW BASE", _new_base])
		else:
			buttons.append(["", Callable()])
		buttons.append_array([["BASE INFORMATION", func(): go(Info.BaseInfo.new(host))],
			["AQUANAUTS", func(): go(Crew.SoldierList.new(host))],
			["EQUIP CRAFT", func(): go(Crew.CraftList.new(host))],
			["BUILD FACILITIES", func(): go(BuildFacilities.new(host))],
			["RESEARCH", func(): go(Info.Research.new(host))],
			["MANUFACTURE", func(): go(Info.Manufacture.new(host))],
			["TRANSFER", func(): go(Trade.TransferBase.new(host))],
			["PURCHASE/RECRUIT", func(): go(Trade.Purchase.new(host))],
			["SELL/SACK", func(): go(Trade.Sell.new(host))],
			["GEOSCAPE", func(): host.to_geoscape()]])
		for i in buttons.size():
			if buttons[i][0] != "":
				btn(px, 192, 58 + i * 13, 128, 12, buttons[i][0], buttons[i][1])
		# the grid: a click on a facility takes it down, a right click goes to what it is for
		add_hot(GRID_X, GRID_Y, 192, 192, _grid_click, "", _grid_right)

	## What moves over the base: drawn on top of the rest, ten times a second (basescape.gd keeps the rest).
	func paint_life(px: PackedByteArray) -> void:
		Life.draw(px, state, base, host.clock, GRID_X, GRID_Y)

	func _area() -> String:
		var lat: float = base.get("lat", 0.0)
		return "%s Ocean" % ("North Atlantic" if lat >= 0.0 else "South Atlantic")

	func hover(p: Vector2i) -> void:
		var c := Vector2i((p.x - GRID_X) / CELL, (p.y - GRID_Y) / CELL)
		if c == _hover_cell:
			return
		_hover_cell = c
		var f := Ops.at(base, c.x, c.y) if p.x >= GRID_X and p.y >= GRID_Y and p.x < 192 else {}
		var t: String = f.type if not f.is_empty() else ""
		if t == "Sub Pen":
			for cr in Ops.crafts_of(state, base):
				t = "Sub Pen> " + str(cr.name)
				break
		if t != _hover:
			_hover = t
			host.redraw()

	func _cell_at_mouse() -> Vector2i:
		return _hover_cell

	func _grid_click() -> void:
		var f := Ops.at(base, _hover_cell.x, _hover_cell.y)
		if f.is_empty():
			return
		var why := Ops.why_not_dismantle(state, base, f)
		if why != "":
			message = why
			return
		go(Dismantle.new(host, f))

	func _grid_right() -> void:
		var f := Ops.at(base, _hover_cell.x, _hover_cell.y)
		if f.is_empty():
			go(Info.BaseInfo.new(host))
			return
		var r := Rules.facility(f.type)
		if r.has("crafts"):
			go(Crew.CraftList.new(host))
		elif r.has("storage"):
			go(Trade.Sell.new(host))
		elif r.has("personnel"):
			go(Crew.SoldierList.new(host))
		elif r.has("labs"):
			go(Info.Research.new(host))
		elif r.has("workshops"):
			go(Info.Manufacture.new(host))
		elif r.get("lift", false) or r.has("radar"):
			host.to_geoscape()

	func _new_base() -> void:
		message = "Choose the new base's site on the Geoscape (not yet: a later step)."

## Build Facilities: the list of what can be built, over the right of the base view.
class BuildFacilities extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		full = false
		pal = Kit.PAL_BASESCAPE
		backpal = 0

	func _names() -> Array:
		var out := []
		for name in Rules.FACILITY_ORDER:
			var r := Rules.facility(name)
			if r.get("lift", false):
				continue
			if r.get("needs", "") != "" and not (state.get("researched") if "researched" in state else []).has(r.needs):
				continue
			out.append(name)
		return out

	func paint(px: PackedByteArray) -> void:
		Kit.window(px, 192, 40, 128, 160, 1, "BACK05.SCR")
		Kit.text(px, 197, 48, 118, 17, "INSTALLATION", 1, true, 1)
		var names := _names()
		list(px, 200, 64, 104, 104, [[200, 104, 0]], names.map(func(n): return [n]), 1, _pick)
		btn(px, 200, 176, 112, 16, "OK", back)

	func _pick(i: int) -> void:
		var names := _names()
		host.stack.pop_back()
		host.push(PlaceFacility.new(host, names[i]))

## Placing a facility: the base view with the facility's outline flashing under the mouse, and what it costs.
class PlaceFacility extends "res://basescape/page.gd":
	var type := ""
	var _cell := Vector2i(-1, -1)

	func _init(h, t: String) -> void:
		super(h)
		type = t
		pal = Kit.PAL_BASESCAPE
		backpal = 0

	func paint(px: PackedByteArray) -> void:
		Draw.draw_grid(px, self, base, state, type, _cell)
		Kit.window(px, 192, 40, 128, 160, 1, "BACK01.SCR")
		var r := Rules.facility(type)
		Kit.text(px, 202, 50, 110, 9, type, 1)
		Kit.text(px, 202, 62, 110, 9, "COST>", 1)
		Kit.text(px, 202, 70, 110, 17, Kit.money(int(r.cost)), 244, true)
		Kit.text(px, 202, 90, 110, 9, "CONSTRUCTION TIME>", 1)
		Kit.text(px, 202, 98, 110, 17, "%d days" % int(r.days), 244, true)
		Kit.text(px, 202, 118, 110, 9, "MAINTENANCE>", 1)
		Kit.text(px, 202, 126, 110, 17, Kit.money(int(r.monthly)), 244, true)
		btn(px, 200, 176, 112, 16, "CANCEL", back)
		add_hot(GRID_X, GRID_Y, 192, 192, _place)

	func hover(p: Vector2i) -> void:
		var c := Vector2i((p.x - GRID_X) / CELL, (p.y - GRID_Y) / CELL) if p.x < 192 and p.y >= GRID_Y else Vector2i(-1, -1)
		if c != _cell:
			_cell = c
			host.redraw()

	func _place() -> void:
		var why := Ops.build(state, base, type, _cell.x, _cell.y)
		if why == "":
			back()
		else:
			message = why

## Taking a facility down, once more asked.
class Dismantle extends "res://basescape/page.gd":
	var f: Dictionary

	func _init(h, fac: Dictionary) -> void:
		super(h)
		f = fac
		full = false
		pal = Kit.PAL_BASESCAPE
		backpal = 6

	func paint(px: PackedByteArray) -> void:
		Kit.window(px, 20, 60, 152, 80, 1, "BACK13.SCR")
		Kit.text(px, 25, 75, 142, 9, "DISMANTLE", 1, false, 1)
		Kit.text(px, 25, 85, 142, 9, f.type, 1, false, 1)
		btn(px, 36, 115, 44, 16, "OK", _ok)
		btn(px, 112, 115, 44, 16, "CANCEL", back)

	func _ok() -> void:
		var why := Ops.dismantle(state, base, f)
		back()
		if why != "":
			host.stack.back().message = why
