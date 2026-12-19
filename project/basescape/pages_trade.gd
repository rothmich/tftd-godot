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
		Kit.text(px, 5, 8, 310, 17, "PURCHASE/HIRE PERSONNEL", 1, true, 1)
		Kit.text(px, 10, 24, 150, 9, "Current Funds> " + Kit.money(state.funds), 1)
		Kit.text(px, 160, 24, 150, 9, "Cost of Purchases> " + Kit.money(_total()), 1)
		Kit.text(px, 152, 44, 70, 9, "COST PER UNIT", 1)
		Kit.text(px, 221, 44, 30, 9, "IN BASE", 1, false, 2)
		Kit.text(px, 256, 44, 60, 9, "QUANTITY", 1)
		var rows := _names.map(func(w): return [_label(w), Kit.money(Ops.buy_price(w)), str(_held(w)), str(order.get(w, 0))])
		var colours := _names.map(func(w): return 239 if int(order.get(w, 0)) > 0 else 244)
		list(px, 8, 54, 287, 120, [[16, 150, 0], [166, 55, 2], [221, 28, 2], [271, 30, 2]], rows, colours)
		for k in 15:
			var r := k + scroll
			if r >= _names.size():
				break
			var w: String = _names[r]
			Kit.arrow_button(px, 254, 54 + k * 8, 7, 7, 1, "up")
			add_hot(254, 54 + k * 8, 7, 8, func(): _more(w, 1), "", func(): _more(w, 10))
			Kit.arrow_button(px, 262, 54 + k * 8, 7, 7, 1, "down")
			add_hot(262, 54 + k * 8, 7, 8, func(): _more(w, -1), "", func(): _more(w, -10))
		btn(px, 8, 176, 148, 16, "OK", _ok)
		btn(px, 164, 176, 148, 16, "CANCEL", back)

	static func _label(w: String) -> String:
		match w:
			"TRITON":
				return "Triton"
		return w

	## One more (or less) on the order, as the game checks it: the money, then room for it.
	func _more(w: String, n: int) -> void:
		if n < 0:
			order[w] = maxi(0, int(order.get(w, 0)) + n)
			return
		for i in n:
			if _total() + Ops.buy_price(w) > state.funds:
				message = "NOT ENOUGH MONEY!"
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
		Kit.text(px, 5, 8, 310, 17, "SELL ITEMS/SACK PERSONNEL", 1, true, 1)
		Kit.text(px, 10, 24, 150, 9, "Value of Sales> " + Kit.money(_value()), 1)
		Kit.text(px, 160, 24, 150, 9, "Funds> " + Kit.money(state.funds), 1)
		Kit.text(px, 136, 44, 54, 9, "QUANTITY", 1)
		Kit.text(px, 190, 44, 96, 9, "SELL/SACK", 1)
		Kit.text(px, 270, 44, 40, 9, "VALUE", 1)
		var names := _names()
		var rows := names.map(func(w): return [w, str(_held(w) - int(order.get(w, 0))), str(order.get(w, 0)),
			Kit.money(int(Rules.item(w).get("sell", 0)) if w != "Scientist" and w != "Engineer" else 0)])
		var colours := names.map(func(w): return 239 if int(order.get(w, 0)) > 0 else 244)
		list(px, 8, 54, 287, 120, [[16, 156, 0], [172, 30, 2], [226, 24, 2], [250, 53, 2]], rows, colours)
		for k in 15:
			var r := k + scroll
			if r >= names.size():
				break
			var w: String = names[r]
			var y := 54 + k * 8
			Kit.arrow_button(px, 205, y, 7, 7, 1, "up")
			add_hot(205, y, 7, 8, func(): order[w] = mini(_held(w), int(order.get(w, 0)) + 1), "",
				func(): order[w] = _held(w))
			Kit.arrow_button(px, 213, y, 7, 7, 1, "down")
			add_hot(213, y, 7, 8, func(): order[w] = maxi(0, int(order.get(w, 0)) - 1), "", func(): order[w] = 0)
		btn(px, 8, 176, 148, 16, "SELL/SACK", _ok)
		btn(px, 164, 176, 148, 16, "CANCEL", back)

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
		Kit.text(px, 25, 38, 270, 17, "SELECT DESTINATION BASE", 1, true, 1)
		Kit.text(px, 30, 54, 250, 9, "CURRENT FUNDS> " + Kit.money(state.funds), 1)
		Kit.text(px, 30, 70, 130, 9, "NAME", 1)
		Kit.text(px, 160, 70, 130, 9, "AREA", 1)
		var others: Array = state.bases.filter(func(b): return int(b.id) != int(base.id))
		list(px, 28, 80, 248, 64, [[30, 130, 0], [160, 116, 0]], others.map(func(b): return [b.name, "-"]), 244,
			func(i): message = "Transfers between bases are still to come.")
		btn(px, 28, 146, 264, 16, "CANCEL", back)
