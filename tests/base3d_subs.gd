extends SceneTree
# The craft at home in the 3D base's sub pens (base3d.gd): a Triton, a Hammerhead and a Leviathan each shown by its
# own model as the battle draws it (TftdMapNode.build_craft_model, its Blender pieces on its map's tiles), a Barracuda
# and a Manta by theirs (cache/base/models/Craft_<TYPE>.glb, tools/blender/craft/build_craft.py), shrunk alike on
# every axis and by the same scale for all five, along the pool, inside the pool's water with a little room to spare,
# its keel under the water line and its top above, clear of the pen's fittings; the pen model's own Craft_Triton
# hidden; the model drawn while its pen is seen into (the roofs open, or flown in to), not under its closed roof. With
# an interceptor's file missing, the stand-in, smaller than a transport. The Hammerhead, the Leviathan and the interceptors cannot be had in play yet: they are put in the
# state here. Needs the game's files, cache/terrain/models (tools/blender/terrain) and cache/base/models (Sub_Pen.glb,
# Craft_BARRACUDA.glb, Craft_MANTA.glb).
# godot --path project --headless --script ../tests/base3d_subs.gd

const GeoState := preload("res://geoscape/geo_state.gd")
const B3 := preload("res://basescape/base3d.gd")
const Ops := preload("res://basescape/base_ops.gd")

var _fails := 0

func _check(cond: bool, msg: String) -> void:
	print(("ok   " if cond else "FAIL ") + msg)
	if not cond:
		_fails += 1

## Waits frame by frame until cond holds, at most secs seconds of real time (headless frames can be far shorter than
## a drawn one, and the roofs fade by time). Whether it came true.
func _until(cond: Callable, secs := 5.0) -> bool:
	var end := Time.get_ticks_msec() + int(secs * 1000.0)
	await process_frame # at least one frame, as a wait always was
	while not cond.call():
		if Time.get_ticks_msec() > end:
			return false
		await process_frame
	return true

func _initialize() -> void:
	await _run()
	print("FAILS=", _fails)
	quit(_fails)

## A base (the starting one, its three pens) with these craft at home.
func _base_with(types: Array) -> Array:
	var s = GeoState.new_game()
	var b: Dictionary = s.bases[0]
	s.crafts = s.crafts.filter(func(c): return int(c.base) != int(b.id))
	for t in types:
		s.crafts.append({"id": s.take_id(), "type": t, "name": "%s-1" % t.capitalize(), "base": b.id, "lat": b.lat,
			"lon": b.lon, "status": "home", "fuel": 100, "target": {}})
	Ops.ensure(s, b)
	return [s, b]

func _pen_of(w, node: Node3D) -> Dictionary:
	for r in w.rooms:
		if r.f.type == "Sub Pen" and r.get("craft_node") == node:
			return r
	var best := {}
	for r in w.rooms: # a stand-in: the pen it floats in
		if r.f.type == "Sub Pen" and Vector2(r.center.x - node.global_position.x, r.center.z - node.global_position.z).length() < 8.0:
			best = r
	return best

func _world_box(n: Node3D) -> AABB:
	var box := AABB()
	var first := true
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var b: AABB = (mi as MeshInstance3D).global_transform * (mi as MeshInstance3D).get_aabb()
		box = b if first else box.merge(b)
		first = false
	return box

const CELL := 0.08 # metres: the grid the hull's height span is kept on

## The hull's lowest and highest point over each CELL of the ground (world coordinates), as low and as high as it
## goes as it bobs and rolls.
func _hull_span(hull: MeshInstance3D, craft: Node3D, bob: float, roll: float) -> Dictionary:
	var grid := {}
	for si in hull.mesh.get_surface_count():
		for v in hull.mesh.surface_get_arrays(si)[Mesh.ARRAY_VERTEX]:
			var p: Vector3 = hull.global_transform * v
			var k := Vector2i(floori(p.x / CELL), floori(p.z / CELL))
			var grow := bob + roll * absf((craft.global_transform.affine_inverse() * p).x) # its bob and roll
			var e = grid.get(k)
			grid[k] = Vector2(p.y - grow, p.y + grow) if e == null else Vector2(minf(e.x, p.y - grow), maxf(e.y, p.y + grow))
	return grid

## How many points of a mesh's faces lie within the hull: over it and between its lowest and highest point there.
## Each triangle near the craft is sampled on a grid finer than CELL, not only at its corners, so a flat pad or gangway
## face crossing the hull between its corners is caught, and so is a hull poking up into a pad (the pad's underside
## then lies between the hull's lowest and highest point).
func _faces_in_hull(mi: MeshInstance3D, box: AABB, span: Dictionary) -> int:
	if mi.mesh == null or not (mi.global_transform * mi.get_aabb()).intersects(box):
		return 0
	var near := box.grow(0.2)
	var n := 0
	for si in mi.mesh.get_surface_count():
		var arr: Array = mi.mesh.surface_get_arrays(si)
		var vs: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX] if arr[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		var count := idx.size() if idx.size() > 0 else vs.size()
		for t in range(0, count - 2, 3):
			var a: Vector3 = mi.global_transform * vs[idx[t] if idx.size() > 0 else t]
			var b: Vector3 = mi.global_transform * vs[idx[t + 1] if idx.size() > 0 else t + 1]
			var c: Vector3 = mi.global_transform * vs[idx[t + 2] if idx.size() > 0 else t + 2]
			var tb := AABB(a, Vector3.ZERO).expand(b).expand(c)
			if not tb.intersects(near):
				continue
			var k := clampi(ceili(maxf(maxf(a.distance_to(b), b.distance_to(c)), c.distance_to(a)) / (CELL * 0.5)), 1, 400)
			for i in k + 1:
				for j in k + 1 - i:
					var p: Vector3 = a + (b - a) * (float(i) / k) + (c - a) * (float(j) / k)
					if not near.has_point(p):
						continue
					var e = span.get(Vector2i(floori(p.x / CELL), floori(p.z / CELL)))
					if e != null and p.y > e.x + 0.01 and p.y < e.y - 0.01:
						if n < 3:
							print("  %s at %s, the hull there %s" % [mi.name, p, e])
						n += 1
	return n

## Everything about one craft shown by its own model in its pen; its model's scale, or -1.
func _check_craft(w, s: Dictionary) -> float:
	var type := str(s.craft.type)
	var node: Node3D = s.node
	_check(str(node.get_meta("craft_type", "")) == type, "%s: shown by its own model, not the stand-in" % type)
	var model: Node3D = node.get_child(0) if node.get_child_count() > 0 else null
	var hull: MeshInstance3D = node.find_child("Hull", true, false)
	_check(model != null and hull != null and hull.mesh != null and hull.mesh.get_surface_count() > 0,
		"%s: its model in it, its pieces joined" % type)
	if model == null or hull == null:
		return -1.0
	var sc := model.transform.basis.get_scale()
	_check(absf(sc.x - sc.y) < 1e-4 and absf(sc.x - sc.z) < 1e-4 and sc.x < 1.0,
		"%s: shrunk alike on every axis (%s)" % [type, sc])
	var g := hull.global_transform.basis
	_check(absf(g.x.length() - g.y.length()) < 1e-3 and absf(g.x.length() - g.z.length()) < 1e-3
		and absf(g.x.dot(g.y)) < 1e-3 and absf(g.y.dot(g.z)) < 1e-3, "%s: not squashed in the base either" % type)
	var pen := _pen_of(w, node)
	_check(not pen.is_empty() and not pen.water.is_empty(), "%s: in a pen with its pool" % type)
	if pen.is_empty() or pen.water.is_empty():
		return sc.x
	var cm = pen.get("craft_model")
	_check(cm == null or not (cm as Node3D).visible, "%s: the pen model's own Craft_Triton hidden" % type)
	var water: MeshInstance3D = pen.water[0]
	var pool: AABB = water.global_transform * water.get_aabb()
	var box := _world_box(node)
	_check(box.position.x >= pool.position.x + 0.05 and box.end.x <= pool.end.x - 0.05
		and box.position.z >= pool.position.z + 0.05 and box.end.z <= pool.end.z - 0.05,
		"%s: inside the pool (%s in %s)" % [type, box, pool])
	var wide := pool.size.x < pool.size.z
	_check((box.size.z >= box.size.x) == wide or type in ["HAMMER", "MANTA"],
		"%s: lying along the pool (%s)" % [type, box.size])
	# the bow toward the pool's far end as the pen's dock has it (the dock empty's +Z), not turned about: north, the
	# gangway to starboard. Its box can't say this for the Hammerhead and the Manta, as wide as they are long
	var bow := -node.global_transform.basis.z.normalized()
	var want := Vector3(0, 0, -1)
	if pen.get("dock") != null:
		want = (pen.dock as Node3D).global_transform.basis.z.normalized()
	_check(absf(bow.z if wide else bow.x) > 0.99 and bow.dot(want) > 0.99 and bow.z < -0.99,
		"%s: its bow along the pool toward its far end, north (%s, the dock %s)" % [type, bow, want])
	_check(box.position.y < pool.position.y and box.end.y > pool.position.y + 0.25,
		"%s: afloat, its keel under the water line, its top above (%.2f..%.2f, water %.2f)" % [type, box.position.y,
		box.end.y, pool.position.y])
	if type in ["BARRACUDA", "MANTA"]:
		var out := (box.end.y - pool.position.y) / box.size.y
		_check(out > 0.2 and out < 0.5, "%s: about a third of it out of the water (%.2f)" % [type, out])
	# nothing of the pen but its water reaches into the craft: every face of the pen's meshes, sampled finely, (its walls, pool,
	# clamps, gangway and railings are all in one, "Room") against the hull's own height span on a fine grid
	# at the middle of its bob, its span grown by how far it bobs and rolls
	var bob := {}
	for bb in w._bobbers:
		if bb.node == node:
			bob = bb
	_check(not bob.is_empty() and bob.a <= 0.03 and bob.r == 0.0, "%s: moored, it rides only a little and does not roll" % type)
	node.position.y = bob.get("y", node.position.y)
	node.rotation.z = 0.0
	var span := _hull_span(hull, node, bob.get("a", 0.06), bob.get("r", 0.012))
	var hits := {}
	for mi in pen.node.find_children("*", "MeshInstance3D", true, false):
		if pen.water.has(mi) or (cm != null and (cm == mi or (cm as Node).is_ancestor_of(mi))):
			continue
		var n := _faces_in_hull(mi as MeshInstance3D, box, span)
		if n > 0:
			hits[str(mi.name)] = n
	_check(hits.is_empty(), "%s: clear of the pen's walls and fittings, face by face %s" % [type, hits])
	if type in B3.CRAFT_MODELS:
		# the paint's checks and the darker foot of its faces: on the model's own coordinates and pieces
		var own := true
		for i in hull.mesh.get_surface_count():
			var mat := hull.mesh.surface_get_material(i)
			if mat is ShaderMaterial and not (mat as ShaderMaterial).get_shader_parameter("own_checks"):
				own = false
		_check(own and hull.mesh.surface_get_format(0) & Mesh.ARRAY_FORMAT_TEX_UV2,
			"%s: its paint's checks on its own coordinates (they stay put as it bobs), its pieces' heights kept" % type)
	else:
		var mats := 0
		for i in hull.mesh.get_surface_count():
			if hull.mesh.surface_get_material(i) != null:
				mats += 1
		_check(mats == hull.mesh.get_surface_count(), "%s: its file's paint on every part (%d)" % [type, mats])
	# drawn while its pen is seen into: with the roofs open (from the start), or flown in to with them on
	_check(w.roofs_open and node.visible, "%s: drawn with the roofs open, as from the start" % type)
	w.set_roofs_open(false)
	_check(await _until(func(): return not node.visible), "%s: not drawn under the pen's closed roof" % type)
	w.select(pen.f)
	_check(await _until(func(): return node.visible), "%s: drawn once its pen is flown in to, the roofs on" % type)
	w.deselect()
	w.set_roofs_open(true)
	# the roofs fade off again (the next craft's check starts from all of them open)
	_check(await _until(func(): return w.rooms.all(func(r): return r.roof_a <= 0.0)) and node.visible, "%s: drawn again with the roofs open" % type)
	return sc.x

func _run() -> void:
	var sb := _base_with(["TRITON", "HAMMER", "LEVIATH"])
	var w = B3.new()
	root.add_child(w)
	await process_frame
	var t0 := Time.get_ticks_msec()
	w.build(sb[0], sb[1])
	print("built with three craft models in %d ms" % (Time.get_ticks_msec() - t0))
	_check(w.subs.size() == 3, "three craft at home, three shown (%d)" % w.subs.size())
	var scales := {}
	for s in w.subs:
		scales[str(s.craft.type)] = await _check_craft(w, s)
	# the same model twice: read once
	t0 = Time.get_ticks_msec()
	w.build(sb[0], sb[1])
	_check(Time.get_ticks_msec() - t0 < 2000 and w.subs.size() == 3, "built again from the kept models (%d ms)" % (Time.get_ticks_msec() - t0))

	# the interceptors: their own models from cache/base/models, at the same scale as the transports
	var ib := _base_with(["BARRACUDA", "MANTA", "TRITON"])
	w.build(ib[0], ib[1])
	_check(w.subs.size() == 3, "two interceptors and a Triton at home, three shown (%d)" % w.subs.size())
	for s in w.subs:
		if str(s.craft.type) != "TRITON":
			scales[str(s.craft.type)] = await _check_craft(w, s)
	var one := scales.size() == 5
	for t in scales:
		one = one and absf(scales[t] - scales.TRITON) < 1e-5
	_check(one, "one scale for all five, their sizes to each other as they are (%s)" % [scales])
	var span: Vector2 = B3._craft_span
	_check(span.x > 19.5, "the Manta's wings, the widest of all, counted in the scale (%s)" % span)
	var sizes := {}
	for s in w.subs:
		sizes[str(s.craft.type)] = _world_box(s.node).size
	if sizes.size() == 3:
		_check(sizes.BARRACUDA.z < sizes.MANTA.z and sizes.MANTA.z < sizes.TRITON.z
			and sizes.MANTA.x > sizes.TRITON.x, "the Barracuda shorter than the Manta, the Manta shorter than the Triton but wider (%s)" % [sizes])
	t0 = Time.get_ticks_msec()
	w.build(ib[0], ib[1])
	_check(Time.get_ticks_msec() - t0 < 2000, "the interceptors' files read once (%d ms)" % (Time.get_ticks_msec() - t0))

	# their files missing: the stand-in, smaller than a transport's
	B3.craft_files("res://../no_such_models")
	w.build(ib[0], ib[1])
	sizes = {}
	for s in w.subs:
		var type := str(s.craft.type)
		var node: Node3D = s.node
		if type == "TRITON":
			_check(node.has_meta("craft_type"), "TRITON: its own model beside the stand-ins")
			continue
		_check(not node.has_meta("craft_type") and node.name.begins_with("Craft"), "%s: the stand-in, its file missing" % type)
		var hull: MeshInstance3D = node.get_node_or_null("Hull")
		_check(hull != null, "%s: the stand-in's hull" % type)
		if hull:
			sizes[type] = hull.get_aabb().size.z
	if sizes.size() == 2:
		_check(sizes.BARRACUDA < sizes.MANTA and sizes.MANTA < 10.0, "the stand-ins sized by type (%s)" % [sizes])
	B3.craft_files()
	w.build(ib[0], ib[1])
	var back := 0
	for s in w.subs:
		if s.node.has_meta("craft_type"):
			back += 1
	_check(back == 3, "their files back, their own models again (%d of 3)" % back)
	w.queue_free()
	await process_frame
	await process_frame
	var orphans := int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT))
	_check(orphans == 0, "nothing left over once the base is gone (%d orphan nodes)" % orphans)
