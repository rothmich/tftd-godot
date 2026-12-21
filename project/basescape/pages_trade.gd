extends RefCounted
## Purchase/Recruit, Sell/Sack and Transfer, as the game has them: a list with a number to buy or sell on each line,
## arrows to change it, the total against the funds, and OK to make it so. What is bought arrives some days later.

## Purchase/Recruit: people, the craft for hire, craft weapons and equipment, each at its price.
class Purchase extends "res://basescape/page.gd":
	var order := {} # what -> count
	var _names: Array = []

	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE
		backpal = 6
		_names = ["Aquanaut", "Scientist", "Engineer"]
		_names.append_array(Rules.CRAFT_BUY.keys())
		_names.append_array(Rules.BUY_ORDER)

	func _total() -> int:
		var t := 0
		for w in order:
			t += Ops.buy_price(w) * int(order[w])
		return t

	func _held(w: String) -> int:
		match w:
			"Aquanaut":
				return Ops.soldiers_of(state, base).size()
			"Scientist":
				return int(base.scientists)
			"Engineer":
				return int(base.engineers)
		if Rules.CRAFT_BUY.has(w):
			return Ops.crafts_of(state, base).filter(func(c): return c.type == w).size()
		return int(base.stores.get(w, 0))

	func paint(px) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK13.SCR")
		Kit.text(px, 5, 8, 310, 17, Text.line(123, "Purchase/Hire Personnel"), 1, true, 1)
		Kit.text(px, 10, 24, 150, 9, Text.label(124, "Current Funds>", Kit.money(state.funds)), 1)
		Kit.text(px, 160, 24, 150, 9, Text.label(125, "Cost of Purchases>", Kit.money(_total())), 1)
		Kit.text(px, 152, 44, 70, 9, Text.line(126, "COST PER UNIT"), 1)
		Kit.text(px, 221, 44, 30, 9, "IN BASE", 1, false, 2)
		Kit.text(px, 256, 44, 60, 9, Text.line(127, "QUANTITY"), 1)
		var rows := _names.map(func(w): return [_label(w), Kit.money(Ops.buy_price(w)), str(_held(w)), str(order.get(w, 0))])
		var colours := _names.map(func(w): return 239 if int(order.get(w, 0)) > 0 else 244)
		list(px, 8, 54, 287, 120, [[16, 150, 0], [166, 55, 2], [221, 28, 2], [271, 30, 2]], rows, colours, Callable(), Callable(), true)
		for k in 15:
			var r := k + scroll
			if r >= _names.size():
				break
			var w: String = _names[r]
			arrow(px, 254, 54 + k * 8, 7, 7, "up", func(): _more(w, 1), func(): _more(w, 10), 1, 8)
			arrow(px, 262, 54 + k * 8, 7, 7, "down", func(): _more(w, -1), func(): _more(w, -10), 1, 8)
		btn(px, 8, 176, 148, 16, Text.line(76, "OK"), _ok)
		btn(px, 164, 176, 148, 16, Text.line(49, "CANCEL"), back)

	static func _label(w: String) -> String:
		return Sell._label(w)

	## One more (or less) on the order, as the game checks it: the money, then room for it.
	func _more(w: String, n: int) -> void:
		if n < 0:
			order[w] = maxi(0, int(order.get(w, 0)) + n)
			return
		for i in n:
			if _total() + Ops.buy_price(w) > state.funds:
				message = Text.s(257, "NOT ENOUGH MONEY!")
				return
			# try the whole order so far against the base's room
			var test = state.get_script().from_dict(state.to_dict())
			var b: Dictionary = test.find(test.bases, int(base.id))
			var why := ""
			for x in order:
				why = Ops.purchase(test, b, x, int(order[x]))
				if why != "":
					break
			if why == "":
				why = Ops.purchase(test, b, w, 1)
			if why != "":
				message = why
				return
			order[w] = int(order.get(w, 0)) + 1

	func _ok() -> void:
		for w in order:
			var why := Ops.purchase(state, base, w, int(order[w]))
			if why != "":
				message = why
				return
		order.clear()
		back()

## Sell/Sack: what the base keeps and the people not out on a craft; sold for their price (people bring nothing).
class Sell extends "res://basescape/page.gd":
	var order := {}

	func _init(h) -> void:
		super(h)
		pal = Kit.PAL_GEOSCAPE
		backpal = 6

	func _names() -> Array:
		var out := ["Scientist", "Engineer"]
		var items: Array = base.stores.keys()
		items.sort()
		out.append_array(items)
		return out

	func _held(w: String) -> int:
		if w == "Scientist" or w == "Engineer":
			return int(base[w.to_lower() + "s"])
		return int(base.stores.get(w, 0))

	func _value() -> int:
		var t := 0
		for w in order:
			t += int(Rules.item(w).get("sell", 0)) * int(order[w]) if w != "Scientist" and w != "Engineer" else 0
		return t

	func paint(px) -> void:
		Kit.window(px, 0, 0, 320, 200, 1, "BACK13.SCR")
		Kit.text(px, 5, 8, 310, 17, Text.line(230, "Sell Items/Sack Personnel"), 1, true, 1)
		Kit.text(px, 10, 24, 150, 9, Text.label(231, "VALUE OF SALES> ", Kit.money(_value())), 1)
		Kit.text(px, 160, 24, 150, 9, Text.label(232, "FUNDS> ", Kit.money(state.funds)), 1)
		Kit.text(px, 136, 44, 54, 9, Text.line(127, "QUANTITY"), 1)
		Kit.text(px, 190, 44, 96, 9, Text.line(233, "Sell/Sack"), 1)
		Kit.text(px, 270, 44, 40, 9, Text.line(234, "Value"), 1)
		var names := _names()
		var rows := names.map(func(w): return [_label(w), str(_held(w) - int(order.get(w, 0))), str(order.get(w, 0)),
			Kit.money(int(Rules.item(w).get("sell", 0)) if w != "Scientist" and w != "Engineer" else 0)])
		var colours := names.map(func(w): return 239 if int(order.get(w, 0)) > 0 else 244)
		list(px, 8, 54, 287, 120, [[16, 156, 0], [172, 30, 2], [226, 24, 2], [250, 53, 2]], rows, colours, Callable(), Callable(), true)
		for k in 15:
			var r := k + scroll
			if r >= names.size():
				break
			var w: String = names[r]
			var y := 54 + k * 8
			arrow(px, 205, y, 7, 7, "up", func(): order[w] = mini(_held(w), int(order.get(w, 0)) + 1), func(): order[w] = _held(w), 1, 8)
			arrow(px, 213, y, 7, 7, "down", func(): order[w] = maxi(0, int(order.get(w, 0)) - 1), func(): order[w] = 0, 1, 8)
		btn(px, 8, 176, 148, 16, Text.line(233, "Sell/Sack"), _ok)
		btn(px, 164, 176, 148, 16, Text.line(49, "CANCEL"), back)

	## The name the game draws for a thing on these lists (people by the game's words for them, the rest by Text.name).
	static func _label(w: String) -> String:
		match w:
			"Aquanaut":
				return Text.line(540, w)
			"Scientist":
				return Text.line(541, w)
			"Engineer":
				return Text.line(542, "Technician")
		return Text.name(w)

	func _ok() -> void:
		for w in order:
			Ops.sell(state, base, w, int(order[w]))
		order.clear()
		back()

## Transfer: choose the base to send to. Moving things between bases is still to come.
class TransferBase extends "res://basescape/page.gd":
	func _init(h) -> void:
		super(h)
		full = false
		pal = Kit.PAL_GEOSCAPE
		backpal = 6

	func paint(px) -> void:
		Kit.window(px, 20, 30, 280, 140, 1, "BACK13.SCR")
		Kit.text(px, 25, 38, 270, 17, Text.line(149, "Select Destination Base"), 1, true, 1)
		Kit.text(px, 30, 54, 250, 9, Text.label(150, "Current Funds>", Kit.money(state.funds)), 1)
		Kit.text(px, 30, 70, 130, 9, Text.line(68, "Name"), 1)
		Kit.text(px, 160, 70, 130, 9, Text.line(69, "Area"), 1)
		var others: Array = state.bases.filter(func(b): return int(b.id) != int(base.id))
		list(px, 28, 80, 248, 64, [[30, 130, 0], [160, 116, 0]],
			others.map(func(b): return [b.name, Ops.region_at(float(b.lat), float(b.lon))]), 244,
			func(i): host.stack.pop_back(); host.push(TransferItems.new(host, others[i])))
		btn(px, 28, 146, 264, 16, Text.line(49, "CANCEL"), back)

## TRANSFER: what may go to the base chosen (the aquanauts not on a craft, the craft at home, the free scientists and
## engineers, the stores), how many here, how many to send, how many there; the arrows in each row pick (the
## receiving base's room asked at each one, as the game asks); TRANSFER asks the cost.
class TransferItems extends "res://basescape/page.gd":
	const Move := preload("res://basescape/base_transfer.gd")
	var to: Dictionary
	var pick := {}
	var _rows: Array = [] # [{label, kind: "soldier"/"craft"/"scientist"/"engineer"/"item", key, here, there}]

	func _init(h, dest: Dictionary) -> void:
		super(h)
		to = dest
		pick = Move.empty_pick()
		pal = Kit.PAL_GEOSCAPE
		backpal = 6

	func _make_rows() -> void:
		_rows = []
		for s in Ops.soldiers_of(state, base):
			if int(s.get("craft", -1)) < 0:
				_rows.append({"label": s.name, "kind": "soldier", "key": int(s.id), "here": 1, "there": 0})
		for c in Ops.crafts_of(state, base):
			if c.status == "home":
				_rows.append({"label": c.name, "kind": "craft", "key": int(c.id), "here": 1,
					"there": Ops.crafts_of(state, to).filter(func(x): return x.type == c.type).size()})
		_rows.append({"label": Sell._label("Scientist"), "kind": "scientist", "key": "scientist",
			"here": Move.free_staff(state, base, "scientist"), "there": int(to.get("scientists", 0))})
		_rows.append({"label": Sell._label("Engineer"), "kind": "engineer", "key": "engineer",
			"here": Move.free_staff(state, base, "engineer"), "there": int(to.get("engineers", 0))})
		for name in base.stores:
			if int(base.stores[name]) > 0:
				_rows.append({"label": Text.name(name), "kind": "item", "key": name, "here": int(base.stores[name]),
					"there": int(to.stores.get(name, 0))})
		_rows = _rows.filter(func(r): return int(r.here) > 0)

	func _picked(r: Dictionary) -> int:
		match r.kind:
			"soldier":
				return 1 if r.key in pick.soldiers else 0
			"craft":
				return 1 if r.key in pick.crafts else 0
			"scientist", "engineer":
				return int(pick[r.kind])
		return int(pick.items.get(r.key, 0))

	func paint(px) -> void:
		_make_rows()
		Kit.window(px, 0, 0, 320, 200, 1, "BACK13.SCR")
		Kit.text(px, 5, 8, 310, 17, Text.line(147, "Transfer"), 1, true, 1)
		Kit.text(px, 10, 24, 300, 9, "To> %s   %s" % [to.name, Text.label(151, "Cost", Kit.money(Move.cost(state, base, to, pick)))], 1)
		Kit.text(px, 16, 44, 120, 9, Text.line(97, "ITEM"), 1)
		Kit.text_wrapped(px, 140, 36, 40, Text.line(127, "QUANTITY"), 1)
		Kit.text_wrapped(px, 186, 36, 56, Text.line(148, "AMOUNT TO TRANSFER"), 1)
		Kit.text_wrapped(px, 248, 36, 60, Text.line(853, "AMOUNT AT DESTINATION"), 1)
		var rows: Array = _rows.map(func(r): return [r.label, str(int(r.here) - _picked(r)), str(_picked(r)), str(r.there)])
		var colours: Array = _rows.map(func(r): return 239 if _picked(r) > 0 else 244)
		list(px, 8, 54, 295, 120, [[16, 120, 0], [140, 34, 2], [180, 40, 2], [250, 53, 2]], rows, colours,
			Callable(), Callable(), true)
		for k in 15:
			var i := k + scroll
			if i >= _rows.size():
				break
			var r: Dictionary = _rows[i]
			arrow(px, 226, 54 + k * 8, 7, 7, "up", func(): _more(r, 1), func(): _more(r, 9999), 1, 8)
			arrow(px, 234, 54 + k * 8, 7, 7, "down", func(): _more(r, -1), func(): _more(r, -9999), 1, 8)
		btn(px, 8, 176, 148, 16, Text.line(147, "Transfer"), _send)
		btn(px, 164, 176, 148, 16, Text.line(49, "CANCEL"), back)

	## One more (or fewer) of a row, as far as there are here and the receiving base has room.
	func _more(r: Dictionary, n: int) -> void:
		var step := 1 if n > 0 else -1
		for i in absi(n):
			var now := _picked(r)
			if (step > 0 and now >= int(r.here)) or (step < 0 and now <= 0):
				break
			var before := pick.duplicate(true)
			_put(r, now + step)
			if step > 0:
				var why := Move.why_not(state, base, to, pick)
				if why != "" and why != "NOT ENOUGH MONEY!" and why != "NOT ENOUGH TRANSFER SUPPORT!":
					pick = before
					message = why
					break
		host.redraw()

	func _put(r: Dictionary, n: int) -> void:
		match r.kind:
			"soldier", "craft":
				var key := "soldiers" if r.kind == "soldier" else "crafts"
				pick[key].erase(r.key)
				if n > 0:
					pick[key].append(r.key)
			"scientist", "engineer":
				pick[r.kind] = n
			_:
				if n > 0:
					pick.items[r.key] = n
				else:
					pick.items.erase(r.key)

	func _send() -> void:
		if Move.weight(state, pick) == 0:
			back()
			return
		go(ConfirmTransfer.new(host, self))

## Transfer Items to the base: the cost; OK sends them.
class ConfirmTransfer extends "res://basescape/page.gd":
	const Move := preload("res://basescape/base_transfer.gd")
	var items_page

	func _init(h, p) -> void:
		super(h)
		items_page = p
		full = false
		pal = Kit.PAL_GEOSCAPE
		backpal = 6

	func paint(px) -> void:
		Kit.window(px, 40, 60, 240, 80, 1, "BACK13.SCR")
		Kit.text(px, 45, 70, 230, 17, Text.s(851, "Transfer Items to ") + str(items_page.to.name), 1, true, 1)
		Kit.text(px, 45, 90, 230, 9, Text.label(151, "Cost", Kit.money(Move.cost(state, base, items_page.to, items_page.pick))), 1, false, 1)
		btn(px, 56, 112, 96, 16, Text.line(76, "OK"), _ok)
		btn(px, 168, 112, 96, 16, Text.line(49, "CANCEL"), back)

	func _ok() -> void:
		var why := Move.send(state, base, items_page.to, items_page.pick)
		back()
		if why != "":
			host.stack.back().message = why
		else:
			host.pop() # the transfer list too
