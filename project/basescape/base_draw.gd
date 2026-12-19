extends RefCounted
## Drawing the base itself, shared by the base view and the screen that places a facility: the 6 x 6 cells from the
## game's BASEBITS pictures, and the row of small bases.

const Kit := preload("res://basescape/ui_kit.gd")
const Rules := preload("res://basescape/base_rules.gd")
const Ops := preload("res://basescape/base_ops.gd")
const CELL := 32
const GRID_X := 0
const GRID_Y := 8

## The facilities on their 6 x 6 cells as the game draws them: the floor of every cell, each facility's outline (its
## outline only while it is being built, with the days left), its picture, the joins between finished neighbours and
## the craft in their pens. placing: the facility being placed and the cell under the mouse, drawn flashing.
static func draw_grid(px, page, base: Dictionary, state, placing := "", at := Vector2i(-1, -1)) -> void:
	for y in Rules.GRID:
		for x in Rules.GRID:
			Kit.draw_bit(px, 0, GRID_X + x * CELL, GRID_Y + y * CELL)
	for f in base.fac:
		var r := Rules.facility(f.type)
		var s: int = r.size
		var building: bool = int(f.days) > 0
		for i in s * s:
			var cx: int = GRID_X + (int(f.x) + i % s) * CELL
			var cy: int = GRID_Y + (int(f.y) + i / s) * CELL
			var outline: int = maxi(s * s, 3) if building else 0
			Kit.draw_bit(px, int(r.shape) + i + outline, cx, cy)
		if not building and s == 1 and int(r.pic) >= 0:
			Kit.draw_bit(px, int(r.pic), GRID_X + int(f.x) * CELL, GRID_Y + int(f.y) * CELL)
	# joins between finished facilities: to the right and below
	for f in base.fac:
		if int(f.days) > 0:
			continue
		var s: int = Rules.facility(f.type).size
		for i in s:
			var right := Ops.at(base, int(f.x) + s, int(f.y) + i)
			if not right.is_empty() and int(right.days) <= 0 and right != f:
				Kit.draw_bit(px, 7, GRID_X + (int(f.x) + s) * CELL - CELL / 2, GRID_Y + (int(f.y) + i) * CELL)
			var below := Ops.at(base, int(f.x) + i, int(f.y) + s)
			if not below.is_empty() and int(below.days) <= 0 and below != f:
				Kit.draw_bit(px, 8, GRID_X + (int(f.x) + i) * CELL, GRID_Y + (int(f.y) + s) * CELL - CELL / 2)
	# craft at home, one to a finished pen
	var crafts := Ops.crafts_of(state, base)
	var n := 0
	for f in base.fac:
		if not Rules.facility(f.type).has("crafts") or int(f.days) > 0:
			continue
		if n < crafts.size():
			var c: Dictionary = crafts[n]
			n += 1
			if c.get("status", "home") == "home":
				Kit.draw_bit(px, int(Rules.CRAFT_PICTURE.get(c.type, 33)), GRID_X + int(f.x) * CELL + 16 + 2,
					GRID_Y + int(f.y) * CELL + 16 - 4)
	for f in base.fac:
		if int(f.days) > 0:
			var s: int = Rules.facility(f.type).size
			Kit.text(px, GRID_X + int(f.x) * CELL, GRID_Y + int(f.y) * CELL + s * CELL / 2 - 8, s * CELL, 16,
				str(f.days), 1, true, 1)
	if placing != "" and at.x >= 0:
		var s: int = Rules.facility(placing).size
		if at.x + s <= Rules.GRID and at.y + s <= Rules.GRID:
			var flash := (Time.get_ticks_msec() / 100) % 2 == 0
			for k in 2: # two of the game's pixels thick, bright, flashing
				Kit.frame_rect(px, GRID_X + at.x * CELL + k, GRID_Y + at.y * CELL + k, s * CELL - 2 * k, s * CELL - 2 * k, 1 if flash else 213)

## The other bases in a row of small squares; a click picks one.
static func draw_mini(px, page, state, base: Dictionary, x: int, y: int) -> void:
	for i in Rules.MAX_BASES:
		var bx := x + i * 16
		Kit.draw_bit(px, 41, bx, y)
		if i >= state.bases.size():
			continue
		var b: Dictionary = state.bases[i]
		if int(b.id) == int(base.id):
			Kit.frame_rect(px, bx, y, 16, 16, 1)
		for f in b.get("fac", []):
			var s: int = Rules.facility(f.type).get("size", 1)
			Kit.fill(px, bx + 2 + int(f.x) * 2, y + 2 + int(f.y) * 2, s * 2, s * 2, 80 if int(f.days) > 0 else 8)
		var id: int = b.id
		page.add_hot(bx, y, 16, 16, func(): page.host.set_base(id); page.host.redraw())

