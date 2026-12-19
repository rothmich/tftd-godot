extends RefCounted
## Life in the base: who is where. The 3D base view (base3d.gd) puts figures in each room from these numbers, as
## many as the base really has on each job:
##   laboratories: the scientists on research projects, shared out over the labs in turn, 50 to a lab;
##   workshops: the engineers on production, likewise;
##   living quarters: everyone not at work - scientists and engineers on nothing, aquanauts not on a craft's crew;
##   sub pens: the crew of the craft in the pen, getting it ready;
##   alien containment: the live aliens held.
## Nothing here is kept: it follows from the base's numbers alone.

const Ops := preload("res://basescape/base_ops.gd")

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
