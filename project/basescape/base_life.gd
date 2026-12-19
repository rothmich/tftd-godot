extends RefCounted
## Life in the base: drawn over the game's base view (base_draw.gd), at the game's own pixels and in its palette, so
## that it looks part of the picture. Each kind of room has a little loop of its own (flasks bubbling and screens
## blinking in a laboratory, sparks at a workshop's bench, water lapping in a sub pen, the sonar's sweep, the air
## lock's lights running down the shaft), and there are people in it doing their jobs, as many as the base really has
## on them:
##   laboratories: the scientists on research projects, shared out over the labs in turn, 50 to a lab;
##   workshops: the engineers on production, likewise;
##   living quarters: everyone not at work - scientists and engineers on nothing, aquanauts not on a craft's crew;
##   sub pens: the crew of the craft in the pen, getting it ready;
##   alien containment: the live aliens held.
## A room shows at most a handful of them; when it holds more, a number in its corner says how many.
## Nothing here is kept: who stands where follows from the time and from these numbers alone.

const Kit := preload("res://basescape/ui_kit.gd")
const Rules := preload("res://basescape/base_rules.gd")
const Ops := preload("res://basescape/base_ops.gd")
const CELL := 32
const SHOWN := 6 # the most people drawn in one room

# Colours of the Basescape palette.
const SKIN := 177
const SKIN_DARK := 209
const COAT := 240 # scientists: white coats
const COAT_SHADE := 3
const OVERALL := 164 # engineers: orange overalls
const OVERALL_SHADE := 183
const SUIT := 138 # aquanauts: blue
const SUIT_SHADE := 251
const SHADOW := 40
const ALIEN := 149
const ALIEN_SHADE := 150
const SPARK := [162, 240, 46]
const GLOW_GREEN := 83
const GLOW_RED := 70
const GLOW_CYAN := 133
const WATER := [132, 133, 113]

## Who is where: for each finished facility (by its index in base.fac) a list of the people in it, each a kind
## ("scientist", "engineer", "aquanaut", "alien"); and the number of each room's people altogether.
static func people(state, base: Dictionary) -> Dictionary:
	var id := int(base.id)
	var researching := 0
	for r in state.research:
		if int(r.get("base", id)) == id:
			researching += int(r.get("scientists", 0))
	var producing := 0
	for m in state.manufacture:
		if int(m.get("base", id)) == id:
			producing += int(m.get("engineers", 0))
	researching = mini(researching, int(base.scientists))
	producing = mini(producing, int(base.engineers))
	var crewed := {} # craft id -> its crew at home
	var free_aquanauts := 0
	for s in Ops.soldiers_of(state, base):
		var c := int(s.get("craft", -1))
		var craft: Dictionary = state.find(state.crafts, c) if c >= 0 else {}
		if not craft.is_empty() and craft.get("status", "home") == "home":
			crewed[c] = int(crewed.get(c, 0)) + 1
		elif craft.is_empty():
			free_aquanauts += 1
	var rooms := {}
	var labs := []
	var shops := []
	var quarters := []
	var pens := []
	for i in base.fac.size():
		var f: Dictionary = base.fac[i]
		if int(f.days) > 0:
			continue
		match f.type:
			"Laboratory": labs.append(i)
			"Workshop": shops.append(i)
			"Living Quarters": quarters.append(i)
			"Sub Pen": pens.append(i)
			"Alien Containment": rooms[i] = {"alien": int(base.get("aliens", 0))}
	_share(rooms, labs, "scientist", researching, 50)
	_share(rooms, shops, "engineer", producing, 50)
	_share(rooms, quarters, "scientist", int(base.scientists) - researching, 50)
	_share(rooms, quarters, "engineer", int(base.engineers) - producing, 50)
	_share(rooms, quarters, "aquanaut", free_aquanauts, 50)
	var home := Ops.crafts_of(state, base).filter(func(c): return c.get("status", "home") == "home")
	for k in mini(pens.size(), home.size()):
		rooms[pens[k]] = {"aquanaut": int(crewed.get(int(home[k].id), 0))}
	return rooms

## Fills the rooms in turn, `per` to a room, the last one taking whatever is over.
static func _share(rooms: Dictionary, which: Array, kind: String, count: int, per: int) -> void:
	if which.is_empty() or count <= 0:
		return
	var left := count
	for k in which.size():
		var n := left if k == which.size() - 1 else mini(left, per)
		if n <= 0:
			break
		var room: Dictionary = rooms.get(which[k], {})
		room[kind] = int(room.get(kind, 0)) + n
		rooms[which[k]] = room
		left -= n

## Draws the base's life at time t (seconds) over the facilities already drawn.
static func draw(px: PackedByteArray, state, base: Dictionary, t: float, gx: int, gy: int) -> void:
	var rooms := people(state, base)
	for i in base.fac.size():
		var f: Dictionary = base.fac[i]
		if int(f.days) > 0:
			continue
		var x: int = gx + int(f.x) * CELL
		var y: int = gy + int(f.y) * CELL
		var seed: int = i * 7919 + int(f.x) * 31 + int(f.y) * 17
		match f.type:
			"Laboratory": _lab(px, x, y, t, seed)
			"Workshop": _workshop(px, x, y, t, seed)
			"Living Quarters": _quarters(px, x, y, t, seed)
			"Standard Sonar", "Wide Array Sonar", "Transmission Resolver": _sonar(px, x, y, t, seed)
			"Air Lock": _lift(px, x, y, t)
			"Sub Pen": _pen(px, x, y, t, seed)
			"General Stores": _stores(px, x, y, t, seed)
			"Torpedo Defences", "Gauss Defences", "Sonic Defences", "PWT Defences", "Bombardment Shield", \
					"M.C. Generator":
				_blink(px, x + 16, y + 6, t, seed, GLOW_RED)
		if rooms.has(i):
			_crowd(px, f, rooms[i], x, y, t, seed)

# ---- the rooms' own loops ----

static func _lab(px: PackedByteArray, x: int, y: int, t: float, seed: int) -> void:
	# screens blinking at the benches, a flask bubbling
	_blink(px, x + 8, y + 9, t, seed, GLOW_GREEN)
	_blink(px, x + 23, y + 9, t, seed + 3, GLOW_CYAN)
	var b := int(t * 6.0 + seed) % 6
	_dot(px, x + 15, y + 21 - b / 2, GLOW_CYAN if b < 4 else 0)
	_dot(px, x + 16, y + 20 - (b + 3) % 6 / 2, 132)

static func _workshop(px: PackedByteArray, x: int, y: int, t: float, seed: int) -> void:
	# a welding torch at the bench: a burst of sparks now and then
	var phase := fmod(t + seed * 0.37, 2.2)
	if phase < 0.9:
		var r := RandomNumberGenerator.new()
		r.seed = int(t * 12.0) + seed
		for k in 4:
			_dot(px, x + 21 + r.randi_range(-2, 2), y + 13 + r.randi_range(-2, 1), SPARK[r.randi() % SPARK.size()])
	# a part creeping along the line
	var p := int(fmod(t * 3.0 + seed, 14.0))
	_dot(px, x + 9 + p, y + 24, 186)
	_dot(px, x + 10 + p, y + 24, 168)

static func _quarters(px: PackedByteArray, x: int, y: int, t: float, seed: int) -> void:
	# a screen with something on
	_blink(px, x + 24, y + 9, t * 0.5, seed, GLOW_CYAN)

static func _sonar(px: PackedByteArray, x: int, y: int, t: float, seed: int) -> void:
	# the sweep turning round the dish, and the echo it finds
	var a := t * 2.4 + seed
	for r in range(2, 9):
		_dot(px, x + 16 + roundi(cos(a) * r), y + 16 + roundi(sin(a) * r), GLOW_GREEN if r < 8 else 52)
	if fmod(t + seed, 3.0) < 0.4:
		_dot(px, x + 20, y + 12, GLOW_GREEN)

static func _lift(px: PackedByteArray, x: int, y: int, t: float) -> void:
	# lights running down the shaft
	var k := int(t * 8.0) % 4
	for i in 4:
		_dot(px, x + 10, y + 9 + i * 4, GLOW_RED if i == k else 0)
		_dot(px, x + 21, y + 9 + i * 4, GLOW_RED if i == 3 - k else 0)

static func _pen(px: PackedByteArray, x: int, y: int, t: float, seed: int) -> void:
	# water lapping round the craft: glints moving along
	var r := RandomNumberGenerator.new()
	for k in 10:
		r.seed = seed + k * 101
		var gx := r.randi_range(10, 53)
		var gy := r.randi_range(10, 53)
		var on := fmod(t * 1.5 + k * 0.37, 1.6) < 0.6
		if on:
			_dot(px, x + gx + int(t * 2.0 + k) % 3, y + gy, WATER[k % WATER.size()])

static func _stores(px: PackedByteArray, x: int, y: int, t: float, seed: int) -> void:
	_blink(px, x + 23, y + 23, t * 0.3, seed, GLOW_RED)

static func _blink(px: PackedByteArray, x: int, y: int, t: float, seed: int, c: int) -> void:
	if fmod(t * 1.7 + seed * 0.13, 1.0) < 0.55:
		_dot(px, x, y, c)
		_dot(px, x + 1, y, c)

static func _dot(px: PackedByteArray, x: int, y: int, c: int) -> void:
	if c != 0 and x >= 0 and y >= 0 and x < Kit.W and y < Kit.H:
		px[y * Kit.W + x] = c

# ---- the people ----

## Up to SHOWN people of the room, each going from one place of work to the next, stopping to work at each; then the
## number of them, when not all could be shown.
static func _crowd(px: PackedByteArray, f: Dictionary, room: Dictionary, x: int, y: int, t: float, seed: int) -> void:
	var size: int = Rules.facility(f.type).get("size", 1)
	var total := 0
	for k in room:
		total += int(room[k])
	if total <= 0:
		return
	var shown := mini(total, SHOWN * size)
	var kinds := []
	for k in ["scientist", "engineer", "aquanaut", "alien"]: # shares of the shown, by how many of each there are
		var n := int(room.get(k, 0))
		if n > 0:
			kinds.append([k, maxi(1, roundi(float(n) * shown / total))])
	var order := []
	for k in kinds:
		for j in k[1]:
			order.append(k[0])
	order = order.slice(0, shown)
	var spots := _spots(f.type, size)
	for n in order.size():
		var p := _walk(spots, t, seed + n * 131, n)
		_person(px, x + p.x, y + p.y, order[n], t, seed + n, p.z > 0)
	if total > order.size():
		var s := str(total)
		var w := Kit.text_width(s) + 2
		Kit.fill(px, x + size * CELL - w - 3, y + 3, w, 8, SHADOW)
		Kit.text(px, x + size * CELL - w - 2, y + 3, w, 8, s, 1)

## The places of work in a room, inside its walls (the room's own corner).
static func _spots(type: String, size: int) -> Array:
	var s: Array
	match type:
		"Laboratory": s = [Vector2i(9, 12), Vector2i(21, 12), Vector2i(10, 22), Vector2i(21, 22), Vector2i(15, 17)]
		"Workshop": s = [Vector2i(20, 13), Vector2i(10, 12), Vector2i(11, 21), Vector2i(22, 22), Vector2i(16, 17)]
		"Living Quarters": s = [Vector2i(9, 11), Vector2i(14, 22), Vector2i(21, 13), Vector2i(10, 20), Vector2i(22, 21)]
		"Sub Pen": s = [Vector2i(9, 10), Vector2i(52, 10), Vector2i(9, 52), Vector2i(52, 52), Vector2i(30, 54)]
		_: s = [Vector2i(10, 12), Vector2i(21, 20), Vector2i(12, 21), Vector2i(20, 11)]
	return s

## Where a person is at time t: at a place of work for a while (z = 0), then walking to the next (z = 1).
static func _walk(spots: Array, t: float, seed: int, n: int) -> Vector3i:
	const STAY := 2.6
	const SPEED := 6.0 # pixels a second
	var r := RandomNumberGenerator.new()
	r.seed = seed
	var stay := STAY + r.randf() * 2.0
	var at := (n + r.randi()) % spots.size()
	var clock := fmod(t + r.randf() * 20.0, 400.0)
	var guard := 0
	while guard < 400:
		guard += 1
		var to := (at + 1 + r.randi() % (spots.size() - 1)) % spots.size()
		var a: Vector2i = spots[at]
		var b: Vector2i = spots[to]
		var walk := Vector2(b - a).length() / SPEED
		if clock < stay:
			return Vector3i(a.x, a.y, 0)
		if clock < stay + walk:
			var q := Vector2(a).lerp(Vector2(b), (clock - stay) / walk)
			return Vector3i(roundi(q.x), roundi(q.y), 1)
		clock -= stay + walk
		at = to
	return Vector3i(spots[0].x, spots[0].y, 0)

## A person three pixels wide and six tall, standing with feet at (x, y): head, body in their kind's colours, legs
## that step while walking; at work an arm busy at the bench.
static func _person(px: PackedByteArray, x: int, y: int, kind: String, t: float, seed: int, walking: bool) -> void:
	var body := COAT
	var shade := COAT_SHADE
	var head := SKIN
	match kind:
		"engineer":
			body = OVERALL
			shade = OVERALL_SHADE
		"aquanaut":
			body = SUIT
			shade = SUIT_SHADE
		"alien":
			body = ALIEN
			shade = ALIEN_SHADE
			head = ALIEN
	var step := int(t * 6.0 + seed) % 2
	_dot(px, x - 1, y, SHADOW)
	_dot(px, x + 1, y, SHADOW)
	if walking:
		_dot(px, x - 1 + step, y - 1, shade)
		_dot(px, x + 1 - step * 2 + step, y - 1, shade)
	else:
		_dot(px, x - 1, y - 1, shade)
		_dot(px, x + 1, y - 1, shade)
	_dot(px, x - 1, y - 2, shade)
	_dot(px, x, y - 2, body)
	_dot(px, x + 1, y - 2, shade)
	_dot(px, x - 1, y - 3, body)
	_dot(px, x, y - 3, body)
	_dot(px, x + 1, y - 3, body)
	_dot(px, x, y - 4, head)
	_dot(px, x, y - 5, SKIN_DARK if kind != "alien" else ALIEN_SHADE)
	if not walking and int(t * 4.0 + seed) % 3 == 0: # busy hands
		_dot(px, x + 2, y - 3, head)
