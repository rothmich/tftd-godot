extends SceneTree
# The craft at home in the 3D base's sub pens (base3d.gd): a Triton, a Hammerhead and a Leviathan each shown by its
# own model as the battle draws it (TftdMapNode.build_craft_model, its Blender pieces on its map's tiles), shrunk alike
# on every axis and by the same scale for all three, along the pool, inside the pool's water with a little room to
# spare, its keel under the water line and its top above; the pen model's own Craft_Triton hidden; the model drawn
# only while its pen is looked into. Craft with no model of their own (the interceptors) keep the stand-in, smaller
# than the transports. The Hammerhead and the Leviathan cannot be had in play yet: they are put in the state here.
# Needs the game's files, cache/terrain/models (tools/blender/terrain) and cache/base/models/Sub_Pen.glb.
# godot --path project --headless --script ../tests/base3d_subs.gd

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

## How many of a mesh's vertices lie within the hull: over it and between its lowest and highest point there.
func _verts_in_hull(mi: MeshInstance3D, box: AABB, span: Dictionary) -> int:
	if mi.mesh == null or not (mi.global_transform * mi.get_aabb()).intersects(box):
		return 0
	var n := 0
	for si in mi.mesh.get_surface_count():
		for v in mi.mesh.surface_get_arrays(si)[Mesh.ARRAY_VERTEX]:
			var p: Vector3 = mi.global_transform * v
			if not box.grow(0.2).has_point(p):
				continue
			var e = span.get(Vector2i(floori(p.x / CELL), floori(p.z / CELL)))
			if e != null and p.y > e.x + 0.01 and p.y < e.y - 0.01:
				if n < 3:
					print("  %s at %s, the hull there %s" % [mi.name, p, e])
				n += 1
	return n

func _run() -> void:
	var sb := _base_with(["TRITON", "HAMMER", "LEVIATH"])
	var w = B3.new()
	root.add_child(w)
	await process_frame
	var t0 := Time.get_ticks_msec()
	w.build(sb[0], sb[1])
	print("built with three craft models in %d ms" % (Time.get_ticks_msec() - t0))
	_check(w.subs.size() == 3, "three craft at home, three shown (%d)" % w.subs.size())
	var scales := []
	for s in w.subs:
		var type := str(s.craft.type)
		var node: Node3D = s.node
		_check(str(node.get_meta("craft_type", "")) == type, "%s: shown by its own model, not the stand-in" % type)
		var model: Node3D = node.get_child(0) if node.get_child_count() > 0 else null
		var hull: MeshInstance3D = node.find_child("Hull", true, false)
		_check(model != null and hull != null and hull.mesh != null and hull.mesh.get_surface_count() > 0,
			"%s: the battle's model in it, its pieces joined" % type)
		if model == null or hull == null:
			continue
		var sc := model.transform.basis.get_scale()
		_check(absf(sc.x - sc.y) < 1e-4 and absf(sc.x - sc.z) < 1e-4 and sc.x < 1.0,
			"%s: shrunk alike on every axis (%s)" % [type, sc])
		var g := hull.global_transform.basis
		_check(absf(g.x.length() - g.y.length()) < 1e-3 and absf(g.x.length() - g.z.length()) < 1e-3
			and absf(g.x.dot(g.y)) < 1e-3 and absf(g.y.dot(g.z)) < 1e-3, "%s: not squashed in the base either" % type)
		scales.append(sc.x)
		var pen := _pen_of(w, node)
		_check(not pen.is_empty() and not pen.water.is_empty(), "%s: in a pen with its pool" % type)
		if pen.is_empty() or pen.water.is_empty():
			continue
		var cm = pen.get("craft_model")
		_check(cm == null or not (cm as Node3D).visible, "%s: the pen model's own Craft_Triton hidden" % type)
		var water: MeshInstance3D = pen.water[0]
		var pool: AABB = water.global_transform * water.get_aabb()
		var box := _world_box(node)
		_check(box.position.x >= pool.position.x + 0.05 and box.end.x <= pool.end.x - 0.05
			and box.position.z >= pool.position.z + 0.05 and box.end.z <= pool.end.z - 0.05,
			"%s: inside the pool (%s in %s)" % [type, box, pool])
		var wide := pool.size.x < pool.size.z
		_check((box.size.z >= box.size.x) == wide or type == "HAMMER",
			"%s: lying along the pool (%s)" % [type, box.size])
		_check(box.position.y < pool.position.y and box.end.y > pool.position.y + 0.3,
			"%s: afloat, its keel under the water line, its top above (%.2f..%.2f, water %.2f)" % [type, box.position.y,
			box.end.y, pool.position.y])
		# nothing of the pen but its water reaches into the craft: every vertex of the pen's meshes (its walls, pool,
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
			var n := _verts_in_hull(mi as MeshInstance3D, box, span)
			if n > 0:
				hits[str(mi.name)] = n
		_check(hits.is_empty(), "%s: clear of the pen's walls and fittings, vertex by vertex %s" % [type, hits])
		# the paint's checks and the darker foot of its faces: on the model's own coordinates and pieces
		var own := true
		for i in hull.mesh.get_surface_count():
			var mat := hull.mesh.surface_get_material(i)
			if mat is ShaderMaterial and not (mat as ShaderMaterial).get_shader_parameter("own_checks"):
				own = false
		_check(own and hull.mesh.surface_get_format(0) & Mesh.ARRAY_FORMAT_TEX_UV2,
			"%s: its paint's checks on its own coordinates (they stay put as it bobs), its pieces' heights kept" % type)
		# drawn only while its pen is looked into
		_check(not node.visible, "%s: not drawn under the pen's closed roof" % type)
		w.select(pen.f)
		for i in 120:
			await process_frame
			if node.visible:
				break
		_check(node.visible, "%s: drawn once its pen is looked into" % type)
		w.deselect()
	if scales.size() == 3:
		_check(absf(scales[0] - scales[1]) < 1e-5 and absf(scales[0] - scales[2]) < 1e-5,
			"one scale for all three, their sizes to each other as in the battle (%s)" % [scales])
	# the same model twice: read once
	t0 = Time.get_ticks_msec()
	w.build(sb[0], sb[1])
	_check(Time.get_ticks_msec() - t0 < 2000 and w.subs.size() == 3, "built again from the kept models (%d ms)" % (Time.get_ticks_msec() - t0))

	# the interceptors: no model of their own, the stand-in, smaller than a transport's
	var ib := _base_with(["BARRACUDA", "MANTA", "TRITON"])
	w.build(ib[0], ib[1])
	var sizes := {}
	for s in w.subs:
		var type := str(s.craft.type)
		var node: Node3D = s.node
		if type == "TRITON":
			_check(node.has_meta("craft_type"), "TRITON: its own model beside the interceptors")
			continue
		_check(not node.has_meta("craft_type") and node.name.begins_with("Craft"), "%s: the stand-in" % type)
		var hull: MeshInstance3D = node.get_node_or_null("Hull")
		_check(hull != null, "%s: the stand-in's hull" % type)
		if hull:
			sizes[type] = hull.get_aabb().size.z
	if sizes.size() == 2:
		_check(sizes.BARRACUDA < sizes.MANTA and sizes.MANTA < 10.0, "the stand-ins sized by type (%s)" % [sizes])
	w.queue_free()
	await process_frame
