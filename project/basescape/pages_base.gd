extends RefCounted
## The base view and what is done on it: building, placing and taking down facilities, choosing another base. The
## other screens are in pages_*.gd. Positions are the game's, on its 320 x 200 screen (docs/base_operations.md).
## Where the game has its 6 x 6 grid, the base is shown in 3D (base3d.gd, put there by basescape.gd): the mouse
## over it names a room, a click flies in to it, a right click goes to what it is for, a right drag turns the view
## and the wheel brings it nearer.

const Info := preload("res://basescape/pages_info.gd")
const Work := preload("res://basescape/pages_work.gd")
const Crew := preload("res://basescape/pages_crew.gd")
const Trade := preload("res://basescape/pages_trade.gd")
const Draw := preload("res://basescape/base_draw.gd")

const CELL := 32 # a facility cell on the screen (base_draw.gd)
const GRID_X := 0
const GRID_Y := 8
const VIEW_3D := Rect2(0, 8, 192, 192)

## The mouse over the 3D base, shared by the base view and placing: a right drag turns the view (a right click
## without a drag is the page's), the wheel brings it nearer (inside a room, toward the point under the mouse), a
## middle drag moves the look about the room flown in to. Returns true when the event was taken.
class View3D extends RefCounted:
	var dragging := false
	var panning := false
	var moved := 0.0
	var at := Vector2.ZERO

	func input(page, event: InputEvent, p: Vector2, right_click: Callable) -> bool:
		var world = page.host.world
		var inside := VIEW_3D.has_point(p)
		var per_px: float = 320.0 / maxf(1.0, page.host._view.size.x) # screen pixels to the game's
		if event is InputEventMouseButton:
			var e := event as InputEventMouseButton
			if e.button_index == MOUSE_BUTTON_RIGHT:
				if e.pressed and inside:
					dragging = true
					moved = 0.0
					at = p
					return true
				if not e.pressed and dragging:
					dragging = false
					if moved < 4.0:
						right_click.call(p)
					return true
			if e.button_index == MOUSE_BUTTON_MIDDLE:
				panning = e.pressed and inside
				return inside or not e.pressed
			if e.pressed and inside and (e.button_index == MOUSE_BUTTON_WHEEL_UP or e.button_index == MOUSE_BUTTON_WHEEL_DOWN):
				world.zoom(-1.0 if e.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0, page.host.view_uv(p))
				return true
		elif event is InputEventMouseMotion and panning:
			var rel := (event as InputEventMouseMotion).relative * per_px
			world.pan(rel.x * 4.0, rel.y * 4.0)
			return true
		elif event is InputEventMouseMotion and dragging:
			var rel := (event as InputEventMouseMotion).relative * per_px
			moved += rel.length()
			if moved >= 4.0:
				world.orbit(rel.x * 4.0, rel.y * 4.0)
			return true
		return false

## The base: its facilities on the left, its name, place and funds, the other bases, and the game's eleven buttons.
class BaseView extends "res://basescape/page.gd":
	var uses_3d := true
	var _hover := ""
	var _hover_cell := Vector2i(-1, -1)
	var _mouse := View3D.new()

	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_BASESCAPE

	func paint(px) -> void:
		Kit.text(px, 0, 0, 192, 9, _hover, 1)
		Kit.text(px, 193, 0, 127, 17, str(base.get("name", "")), 244, true)
		Kit.text(px, 194, 16, 126, 9, _area(), 244)
		Kit.text(px, 194, 24, 126, 9, Text.label(56, "FUNDS> $", Kit.money(state.funds).replace("$", "")), 164)
		Draw.draw_mini(px, self, state, base, 192, 41)
		var buttons := []
		if state.bases.size() < Rules.MAX_BASES:
			buttons.append([Text.line(57, "BUILD NEW BASE"), _new_base])
		else:
			buttons.append(["", Callable()])
		buttons.append_array([[Text.line(58, "BASE INFORMATION"), func(): go(Info.BaseInfo.new(host))],
			[Text.line(820, "AQUANAUTS"), func(): go(Crew.SoldierList.new(host))],
			[Text.line(59, "EQUIP SUBMARINE"), func(): go(Crew.CraftList.new(host))],
			[Text.line(60, "BUILD FACILITIES"), func(): leave_room(); go(BuildFacilities.new(host))],
			[Text.line(61, "RESEARCH"), func(): go(Work.CurrentResearch.new(host))],
			[Text.line(62, "MANUFACTURE"), func(): go(Work.CurrentProduction.new(host))],
			[Text.line(63, "TRANSFER"), func(): go(Trade.TransferBase.new(host))],
			[Text.line(64, "PURCHASE/RECRUIT"), func(): go(Trade.Purchase.new(host))],
			[Text.line(65, "SELL/SACK"), func(): go(Trade.Sell.new(host))],
			[Text.line(66, "GEOSCAPE"), func(): host.to_geoscape()]])
		for i in buttons.size():
			if buttons[i][0] != "":
				btn(px, 192, 58 + i * 13, 128, 12, buttons[i][0], buttons[i][1])
		# the base: a click on a facility flies in to it, a right click goes to what it is for
		add_hot(GRID_X, GRID_Y, 192, 192, _grid_click, "", _grid_right)
		var room := chosen()
		if not room.is_empty():
			_panel(px, room)

	## The facility flown in to, or {}.
	func chosen() -> Dictionary:
		var w = host.world
		return w.selected.f if w and not w.selected.is_empty() else {}

	func _area() -> String:
		return Text.name(Ops.region_at(float(base.get("lat", 0.0)), float(base.get("lon", 0.0))))

	## The chosen room's panel: its name, what it is doing, BACK and DISMANTLE.
	func _panel(px, f: Dictionary) -> void:
		var info: Dictionary = host.world.room_info(state, base, f)
		Kit.window(px, 0, 146, 192, 54, 1)
		add_hot(0, 146, 192, 54, func(): pass) # clicks on the panel stay on it
		# the name across the panel; what it is doing under it, left; BACK and DISMANTLE under it, right
		Kit.text(px, 8, 150, 176, 17, _title(f), 244, true)
		for i in mini(3, info.lines.size()):
			Kit.text(px, 8, 167 + i * 9, 120, 9, _fit(info.lines[i], 120), 164 if i < info.lines.size() - 1 else 1)
		btn(px, 132, 168, 54, 13, "BACK", leave_room)
		btn(px, 132, 183, 54, 13, Text.line(848, "Dismantle"), _dismantle_chosen)

	## A facility's name; a sub pen's with the craft that belongs in it.
	func _title(f: Dictionary) -> String:
		if f.is_empty():
			return ""
		if f.type == "Sub Pen":
			var cr: Dictionary = host.world.craft_in_pen(state, base, f)
			if not cr.is_empty():
				return Text.name(f.type) + "> " + str(cr.name)
		return Text.name(f.type)

	## A line cut at a word to fit w of the game's pixels.
	static func _fit(s: String, w: float) -> String:
		if Kit.text_width(s) <= w:
			return s
		var words := s.split(" ")
		while words.size() > 1:
			words.resize(words.size() - 1)
			var t := " ".join(words) + ".."
			if Kit.text_width(t) <= w:
				return t
		return s

	func input_3d(event: InputEvent, p: Vector2) -> bool:
		if _mouse.input(self, event, p, _right_at):
			return true
		if event is InputEventMouseMotion:
			if VIEW_3D.has_point(p):
				point(host.view_uv(p))
				return false # the host still hands the move to hover()
		elif event is InputEventMouseButton and (event as InputEventMouseButton).pressed and VIEW_3D.has_point(p):
			point(host.view_uv(p)) # what is under the click, before the click is handled
		return false

	## The mouse at a point of the 3D view (0..1): the facility under it is named, and framed.
	func point(uv: Vector2) -> void:
		var hit: Dictionary = host.world.pointer(uv)
		_set_hover(hit.cell, hit.fac)

	func _set_hover(c: Vector2i, f: Dictionary) -> void:
		_hover_cell = c
		host.world.hover(f)
		var t := _title(f)
		if t != _hover:
			_hover = t
			host.redraw()

	func _right_at(p: Vector2) -> void:
		if not chosen().is_empty():
			leave_room()
		else:
			point(host.view_uv(p))
			_grid_right()
		host.redraw()

	## Flies back out to the whole base.
	func leave_room() -> void:
		host.world.deselect()
		host.redraw()

	func escape() -> bool:
		if chosen().is_empty():
			return false
		leave_room()
		return true

	func resumed() -> void:
		host.world.set_ghost("", Vector2i(-1, -1), false)
		var f := chosen()
		if not f.is_empty() and not base.fac.has(f):
			leave_room()

	func _dismantle_chosen() -> void:
		var f := chosen()
		if f.is_empty():
			return
		var why := Ops.why_not_dismantle(state, base, f)
		if why != "":
			message = why
			return
		go(Dismantle.new(host, f))

	## The mouse outside the 3D view: nothing named.
	func hover(p: Vector2i) -> void:
		if not VIEW_3D.has_point(Vector2(p)):
			if _hover != "" or _hover_cell.x >= 0:
				_set_hover(Vector2i(-1, -1), {})

	## A cell of the base chosen as the mouse would (tests, and the 2D way of saying where).
	func point_cell(c: Vector2i) -> void:
		_set_hover(c, Ops.at(base, c.x, c.y))

	## A click on the base: on a facility, fly in to it; on the sea floor, back out.
	func _grid_click() -> void:
		var f := Ops.at(base, _hover_cell.x, _hover_cell.y)
		if f.is_empty():
			leave_room()
			return
		host.world.select(f)
		_set_hover(_hover_cell, f)
		host.redraw()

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
			go(Work.CurrentResearch.new(host))
		elif r.has("workshops"):
			go(Work.CurrentProduction.new(host))
		elif r.get("lift", false) or r.has("radar"):
			host.to_geoscape()

	## Build New Base: the site is chosen on the Geoscape's globe (geoscape.gd), which founds the base (Ops.found_base)
	## and comes back here to it: its name asked, then its air lock placed.
	func _new_base() -> void:
		Engine.set_meta("tftd_new_base", true)
		host.to_geoscape()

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

	func paint(px) -> void:
		Kit.window(px, 192, 40, 128, 160, 1, "BACK05.SCR")
		Kit.text(px, 197, 48, 118, 17, Text.line(77, "Installation"), 1, true, 1)
		var names := _names()
		list(px, 200, 64, 104, 104, [[200, 104, 0]], names.map(func(n): return [Text.name(n)]), 1, _pick)
		btn(px, 200, 176, 112, 16, Text.line(76, "OK"), back)

	func _pick(i: int) -> void:
		var names := _names()
		host.stack.pop_back()
		host.push(PlaceFacility.new(host, names[i]))

## Placing a facility: the base view with the facility's outline flashing under the mouse, and what it costs.
class PlaceFacility extends "res://basescape/page.gd":
	var uses_3d := true
	var type := ""
	var _cell := Vector2i(-1, -1)
	var _mouse := View3D.new()

	func _init(h, t: String) -> void:
		super(h)
		type = t
		pal = Kit.PAL_BASESCAPE
		backpal = 0
		if h and h.world:
			h.world.deselect()
			h.world.set_ghost(type, Vector2i(-1, -1), false)

	func paint(px) -> void:
		Kit.text(px, 0, 0, 192, 9, "PLACE> " + Text.name(type).to_upper(), 1)
		Kit.window(px, 192, 40, 128, 160, 1, "BACK01.SCR")
		var r := Rules.facility(type)
		Kit.text(px, 202, 50, 110, 9, Text.name(type), 1)
		Kit.text(px, 202, 62, 110, 9, Text.line(72, "COST>"), 1)
		Kit.text(px, 202, 70, 110, 17, Kit.money(int(r.cost)), 244, true)
		Kit.text(px, 202, 90, 110, 9, Text.line(73, "CONSTRUCTION TIME>"), 1)
		Kit.text(px, 202, 98, 110, 17, str(int(r.days)) + Text.s(74, " days"), 244, true)
		Kit.text(px, 202, 118, 110, 9, Text.line(75, "MAINTENANCE>"), 1)
		Kit.text(px, 202, 126, 110, 17, Kit.money(int(r.monthly)), 244, true)
		btn(px, 200, 176, 112, 16, Text.line(49, "CANCEL"), back)
		add_hot(GRID_X, GRID_Y, 192, 192, _place)

	func hover(p: Vector2i) -> void:
		if not VIEW_3D.has_point(Vector2(p)):
			set_cell(Vector2i(-1, -1))

	func input_3d(event: InputEvent, p: Vector2) -> bool:
		if _mouse.input(self, event, p, func(_at): back()):
			return true
		if event is InputEventMouse and VIEW_3D.has_point(p):
			set_cell(host.world.place_cell(host.view_uv(p), int(Rules.facility(type).size)))
			return event is InputEventMouseMotion
		return false

	## The cells the facility would take (its top-left one), shown as a ghost: green where it may go, red where not.
	func set_cell(c: Vector2i) -> void:
		if c == _cell:
			return
		_cell = c
		if host.world:
			host.world.set_ghost(type, c, c.x >= 0 and Ops.can_place(base, type, c.x, c.y))
		host.redraw()

	func back() -> void:
		if host.world:
			host.world.set_ghost("", Vector2i(-1, -1), false)
		super()

	func _place() -> void:
		if _cell.x < 0:
			return
		var why := Ops.build(state, base, type, _cell.x, _cell.y)
		if why == "":
			back()
		else:
			message = why

## A new base's air lock: placed anywhere on the empty base, free and ready at once; it cannot be put off.
class PlaceLift extends PlaceFacility:
	func _init(h) -> void:
		super(h, "Air Lock")

	func paint(px) -> void:
		Kit.text(px, 0, 0, 192, 9, Text.line(146, "SELECT POSITION FOR AIR-LOCK"), 1)
		Kit.window(px, 192, 40, 128, 160, 1, "BACK01.SCR")
		Kit.text(px, 202, 50, 110, 9, Text.name("Air Lock"), 1)
		Kit.text_wrapped(px, 202, 66, 110, "The new base's way in. Click a cell of the base for it.", 1)
		add_hot(GRID_X, GRID_Y, 192, 192, _place)

	func escape() -> bool:
		return true # no way out but placing it

	func back() -> void:
		if not base.fac.is_empty(): # placed: only then may the page go
			super()

	func _place() -> void:
		if _cell.x < 0:
			return
		if Ops.place_lift(state, base, _cell.x, _cell.y) == "":
			back()

## The new base's name, typed: letters, Backspace, Enter (OK).
class NameBase extends "res://basescape/page.gd":
	var text := ""

	func _init(h) -> void:
		super(h)
		full = false
		pal = Kit.PAL_BASESCAPE
		backpal = 6

	func paint(px) -> void:
		Kit.window(px, 32, 60, 192, 80, 1, "BACK13.SCR")
		Kit.text(px, 37, 70, 182, 17, Text.line(145, "Base Name?"), 1, true, 1)
		Kit.fill(px, 52, 92, 152, 14, 0)
		Kit.text(px, 56, 94, 144, 9, text + "_", 244)
		btn(px, 88, 114, 80, 16, Text.line(76, "OK"), _ok)

	func escape() -> bool:
		return true

	## A key typed: true if it was taken.
	func typed(event: InputEventKey) -> bool:
		if event.keycode == KEY_BACKSPACE:
			text = text.left(-1)
		elif event.keycode == KEY_ENTER or event.keycode == KEY_KP_ENTER:
			_ok()
		elif event.unicode >= 32 and event.unicode < 127 and text.length() < 16:
			text += char(event.unicode)
		else:
			return false
		host.redraw()
		return true

	func _ok() -> void:
		if text.strip_edges() == "":
			return
		base.name = text.strip_edges()
		base.erase("unnamed")
		back()

## Taking a facility down, once more asked.
class Dismantle extends "res://basescape/page.gd":
	var f: Dictionary

	func _init(h, fac: Dictionary) -> void:
		super(h)
		f = fac
		full = false
		pal = Kit.PAL_BASESCAPE
		backpal = 6

	func paint(px) -> void:
		Kit.window(px, 20, 60, 152, 80, 1, "BACK13.SCR")
		Kit.text(px, 25, 75, 142, 9, Text.line(848, "Dismantle"), 1, false, 1)
		Kit.text(px, 25, 85, 142, 9, Text.name(f.type), 1, false, 1)
		btn(px, 36, 115, 44, 16, Text.line(76, "OK"), _ok)
		btn(px, 112, 115, 44, 16, Text.line(49, "CANCEL"), back)

	func _ok() -> void:
		var why := Ops.dismantle(state, base, f)
		back()
		if why != "":
			host.stack.back().message = why
