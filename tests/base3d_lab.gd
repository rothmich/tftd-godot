extends SceneTree
# The laboratory in the 3D base (base3d.gd with room3d/lab_people.gd): its scientists are the game's own figures
# (TftdUnitNode SCIENTIST / SCIENTISTF, men and women) at the room's spots, one for each scientist at work there up
# to twenty (beyond that one for three: lab_figures());
# the autopsy body on the table only while an autopsy is being researched; the walls on the camera's side cut away
# while the room is looked into, every other wall kept; the doors where tunnels join open, in every room, also after
# flying in and out; no scientist in a lab with no research; a change of staff puts the people right without building
# the base again.
# Needs cache/base/models/Laboratory.glb and Laboratory_spots.json (tools/blender/base/build_rooms.py).
# godot --path project --headless --script ../tests/base3d_lab.gd

const GeoState := preload("res://geoscape/geo_state.gd")
const B3 := preload("res://basescape/base3d.gd")
const Ops := preload("res://basescape/base_ops.gd")

var _fails := 0

func _check(cond: bool, msg: String) -> void:
	print(("ok   " if cond else "FAIL ") + msg)
	if not cond:
		_fails += 1

func _initialize() -> void:
	await _run()
	print("FAILS=", _fails)
	quit(_fails)

func _lab_room(w) -> Dictionary:
	for r in w.rooms:
		if r.f.type == "Laboratory" and not r.building:
			return r
	return {}

func _wait(cond: Callable, most := 3000) -> void:
	for i in most:
		if cond.call():
			return
		await process_frame

func _run() -> void:
	var s = GeoState.new_game()
	var b: Dictionary = s.bases[0]
	Ops.ensure(s, b)
	var w = B3.new()
	root.add_child(w)
	await process_frame # in the tree: the autopsy body is read as it lies there
	w.build(s, b)
	var r := _lab_room(w)
	_check(not r.is_empty() and r.model, "the starting base has its laboratory, from the room model")
	if r.is_empty() or r.get("lab") == null:
		_check(false, "the laboratory has its spots (Laboratory_spots.json beside the model)")
		return
	var lab = r.lab
	var model: Node = r.node.get_child(0)
	# no autopsy: the table is empty
	_check(lab.corpse == null and str(r.autopsy) == "", "no autopsy being researched: no body")
	_check(not model.get_node("Autopsy_Body").visible and not model.get_node("Autopsy_Sheet").visible,
		"the model's own body and sheet hidden")
	# the doors where the tunnels join (quarters north, stores west, workshop east) open; the south one shut
	for side in ["N", "W", "E"]:
		var shut := (model.get_node("Door_" + side) as Node).find_children("*", "MeshInstance3D", true, false) \
			.filter(func(m): return m.visible)
		_check(shut.is_empty(), "the %s door open onto its tunnel (%d parts still shown)" % [side, shut.size()])
	var south := (model.get_node("Door_S") as Node).find_children("*", "MeshInstance3D", true, false).filter(func(m): return m.visible)
	_check(not south.is_empty(), "the south door, with no tunnel, shut")

	# no research: nobody in the lab (the idle scientists are in the quarters), and nothing built again for people
	w.select(r.f)
	_check(w._workers.is_empty(), "no research: nobody at work in the lab (%d)" % w._workers.size())
	w.deselect()
	_check(B3.lab_staff(s, b, r.f) == 0, "no research: no lab staff")
	var node: Node3D = r.node
	s.research.append({"topic": "Sonic Pistol", "scientists": 10, "base": int(b.id)})
	_check(w.sync(s, b), "research started: the people put right")
	r = _lab_room(w)
	_check(r.node == node, "only the people changed: the base not built again")
	# scientists: the ten on research, the game's figures
	w.select(r.f)
	var units: Array = w._workers.map(func(x): return x.node)
	var men := units.filter(func(u): return u is TftdUnitNode and u.get_type_key() == "SCIENTIST").size()
	var women := units.filter(func(u): return u is TftdUnitNode and u.get_type_key() == "SCIENTISTF").size()
	_check(units.size() == 10 and men + women == 10, "ten scientists as TftdUnitNode (%d: %d men, %d women)" % [units.size(), men, women])
	_check(units.all(func(u): return u.get_parent().get_parent() == r.node.get_node("LabLife")), "in the laboratory")
	var h: float = units[0].get_body_height() * units[0].global_basis.get_scale().y if units.size() > 0 else 0.0
	_check(h > 1.5 and h < 2.0, "at their own size in the room (%.2f m)" % h)
	var busy := units.filter(func(u): return u.get_busy() != 0).size()
	_check(busy >= 8, "at work (%d of %d busy)" % [busy, units.size()])
	var same: Array = units.map(func(u): return [u.get_type_key(), u.position])
	w.deselect()
	_check(w._workers.is_empty() and lab.people.is_empty(), "back out: the figures gone")
	w.select(r.f)
	_check(w._workers.map(func(x): return [x.node.get_type_key(), x.node.position]) == same,
		"the same people in the same places each time")
	w.deselect()

	# the count follows the scientists at work there
	s.research[0].scientists = 4
	_check(w.sync(s, b), "six taken off: the people put right")
	r = _lab_room(w)
	w.select(r.f)
	_check(w._workers.size() == 4, "four on research: four in the lab (%d)" % w._workers.size())
	_check(r.lab.corpse == null, "no autopsy on a pistol")
	w.deselect()
	b.scientists = 60
	s.research[0].scientists = 50
	w.sync(s, b)
	r = _lab_room(w)
	w.select(r.f)
	_check(w._workers.size() == B3.lab_figures(50) and B3.lab_figures(50) >= 25,
		"fifty on research: the lab full (%d figures)" % w._workers.size())
	_check(B3.lab_figures(10) == 10 and B3.lab_figures(20) == 20 and B3.lab_figures(0) == 0, "every scientist shown up to twenty")
	var pts := {}
	var close := 0
	for x in w._workers:
		for q in pts:
			if (q as Vector3).distance_to(x.node.position) < 0.4 * 1.5:
				close += 1
		pts[x.node.position] = true
	_check(close == 0, "nobody in anyone else (%d too close)" % close)
	w.deselect()

	# the autopsy: only while it is being researched, on the first laboratory's table
	s.research.clear()
	s.research.append({"topic": "Aquatoid Corpse", "scientists": 0, "base": int(b.id)})
	w.sync(s, b)
	r = _lab_room(w)
	_check(r.lab.corpse == null, "an autopsy with nobody on it: no body")
	s.research[0].scientists = 10
	b.scientists = 10
	_check(w.sync(s, b), "scientists on the autopsy: the table put right")
	r = _lab_room(w)
	lab = r.lab
	await _wait(func(): return not lab.opening.is_empty())
	_check(lab.corpse != null and lab.corpse.get_type_key() == "AQUA" and not lab.corpse.is_alive(), "a dead Aquatoid")
	if lab.corpse:
		var top: Vector3 = r.node.global_transform * lab.table_top
		var at: Vector3 = lab.corpse.global_position
		_check(Vector2(at.x - top.x, at.z - top.z).length() < 0.2 and absf(at.y - top.y) < 0.05,
			"on the autopsy table (%s, the table %s)" % [at, top])
	_check(not lab.opening.is_empty(), "opened at the chest")
	model = r.node.get_child(0)
	_check(not model.get_node("Autopsy_Body").visible and not model.get_node("Autopsy_Sheet").visible,
		"the model's stand-in body and sheet hidden for ours")
	_check(r.node.find_child("AutopsySheet", true, false) != null, "our own sheet over it")
	w.select(r.f)
	var team: Array = lab.people.filter(func(p): return p.kind == "autopsy")
	_check(team.size() == 8, "the autopsy team at the table first (%d of %d)" % [team.size(), lab.people.size()])
	_check(team.filter(func(p): return p.get("team", false)).size() == 8, "set to work on the body")

	# the walls: cut on the camera's side while looking in, kept elsewhere and when back out
	w.set_roofs_open(false) # what follows watches the roofs come off and back on
	w._goal.yaw = deg_to_rad(42.0)
	await _wait(func(): return r.roof_a < 0.3)
	await process_frame
	var at: Vector3 = w.camera.global_position - r.center
	var hidden := []
	for side in r.walls:
		if r.walls[side].any(func(n): return not n.visible):
			hidden.append(side)
	hidden.sort()
	var want := []
	for side in ["E", "N", "S", "W"]:
		if at.dot({"N": Vector3(0, 0, -1), "S": Vector3(0, 0, 1), "E": Vector3(1, 0, 0), "W": Vector3(-1, 0, 0)}[side]) > 4.3:
			want.append(side)
	_check(not want.is_empty() and hidden == want, "the walls on the camera's side cut away (%s, the camera beyond %s)" % [hidden, want])
	var kept := true
	for o in w.rooms:
		if not is_same(o, r) and o.has("walls"):
			for side in o.walls:
				for n in o.walls[side]:
					kept = kept and n.visible
	_check(kept, "every other room keeps its walls")
	_check(model.get_node("Door_S").visible == not hidden.has("S"), "the doors go with their wall")
	w.deselect()
	await _wait(func(): return r.roof_a > 0.6)
	await process_frame
	var all_up := true
	for side in r.walls:
		for n in r.walls[side]:
			all_up = all_up and n.visible
	_check(all_up, "back out: the walls up again")
	var still := (model.get_node("Door_E") as Node).find_children("*", "MeshInstance3D", true, false).filter(func(m): return m.visible)
	_check(still.is_empty(), "and the doors onto the tunnels still open")

	# the other rooms: none has walls to cut (a kit_base room's Door_<side> is only its leaves), and flying in to each
	# and out again leaves every door a tunnel opened open
	var opened := {}
	for o in w.rooms:
		if o.get("model", false) and o.f.type != "Laboratory":
			_check(not o.has("walls"), "%s: no walls to cut" % o.f.type)
		opened[o.node] = o.get("doors", []).filter(func(d): return not d.mi.visible).map(func(d): return d.mi)
	for o in w.rooms:
		if o.building:
			continue
		w.select(o.f)
		await _wait(func(): return o.roof_a < 0.3)
		w.deselect()
		await _wait(func(): return o.roof_a > 0.99)
	await process_frame
	var reshut := []
	for o in w.rooms:
		for mi in opened[o.node]:
			if mi.visible:
				reshut.append(o.f.type)
	_check(reshut.is_empty(), "every door a tunnel opened still open after flying in and out (shut again: %s)" % [reshut])

	# the research stopped: the body goes
	s.research.clear()
	w.sync(s, b)
	r = _lab_room(w)
	_check(r.lab.corpse == null and r.node.find_child("AutopsySheet", true, false) == null, "no autopsy: no body, no sheet")
	w.queue_free()
	await process_frame
