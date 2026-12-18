extends SceneTree
# The craft's model against the rules, tile by tile: where a unit can stand there is room for it and something under
# its feet; where the craft blocks the way there is something to see. For the Triton built in code, for each
# sculpted craft in meshes/craft, and for each of the squad's craft generated from the rules.
# godot --path project --script ../tests/craft_model.gd

var fails := 0

func check(ok: bool, what: String) -> void:
	if not ok:
		fails += 1
		print("FAIL ", what)

func faces_of(map: Node, names: Array) -> Dictionary: # tile (x, z) -> [lowest corner, highest corner] of each triangle over it
	var by_tile := {}
	for n in names:
		var node: MeshInstance3D = map.find_child(n, true, false)
		if node == null: continue
		var f: PackedVector3Array = node.mesh.get_faces()
		for i in range(0, f.size(), 3):
			var lo := f[i].min(f[i + 1]).min(f[i + 2])
			var hi := f[i].max(f[i + 1]).max(f[i + 2])
			for tx in range(floori(lo.x / 2.0), floori(hi.x / 2.0) + 1):
				for tz in range(floori(lo.z / 2.0), floori(hi.z / 2.0) + 1):
					var key := Vector2i(tx, tz)
					if not by_tile.has(key): by_tile[key] = PackedVector3Array()
					by_tile[key].push_back(lo)
					by_tile[key].push_back(hi)
	return by_tile

func test(craft: String, squad := "TRITON") -> void:
	var scene = load("res://scenes/battle.tscn").instantiate()
	var map = scene.get_node("TftdMapNode")
	map.battle_seed = 4
	map.craft = craft
	map.squad_craft = squad
	if squad != "TRITON": craft = "%s %s" % [craft, squad]
	root.add_child(scene)
	await process_frame
	var origin: Vector3 = map.find_child("Triton", true, false).global_position
	var first := Vector3i(roundi(origin.x / 2.0), roundi(origin.z / 2.0), 0)
	var hull := faces_of(map, ["Triton", "TritonDoorA", "TritonDoorB"])
	var roof := faces_of(map, ["TritonRoof"])
	var before := fails
	for level in 2:
		var model: Dictionary = hull if level == 0 else roof
		for ty in range(0, 10 if squad == "HAMMER" else 20):
			for tx in range(0, 10):
				var tile := first + Vector3i(tx, ty, level)
				var here: PackedVector3Array = model.get(Vector2i(tx, ty), PackedVector3Array())
				var name := "%s: tile (%d, %d) level %d" % [craft, tx, ty, level]
				var mid := Vector3(tx * 2.0 + 1.0, 0.0, ty * 2.0 + 1.0)
				if map.is_standable(tile):
					var feet: float = map.unit_world_pos(tile).y
					var in_the_way := 0
					var under := -1.0
					for i in range(0, here.size(), 2): # the middle of the tile, where the unit is
						var lo := here[i]
						var hi := here[i + 1]
						if lo.x > mid.x + 0.45 or hi.x < mid.x - 0.45 or lo.z > mid.z + 0.45 or hi.z < mid.z - 0.45: continue
						if hi.y > feet + 0.25 and lo.y < feet + 1.9: in_the_way += 1
						elif hi.y <= feet + 0.25 and hi.y >= level * 2.4 - 0.1: under = maxf(under, hi.y)
					if level == 0: # a top at the height of the next level belongs to the roof's mesh
						var above: PackedVector3Array = roof.get(Vector2i(tx, ty), PackedVector3Array())
						for i in range(0, above.size(), 2):
							var lo := above[i]
							var hi := above[i + 1]
							if lo.x > mid.x + 0.45 or hi.x < mid.x - 0.45 or lo.z > mid.z + 0.45 or hi.z < mid.z - 0.45: continue
							if hi.y <= feet + 0.25: under = maxf(under, hi.y)
					check(in_the_way == 0, "%s: one can stand here at %.2f, but the model is in the way (%d faces)" % [name, feet, in_the_way])
					if feet - level * 2.4 > 0.3:
						check(absf(under - feet) < 0.3, "%s: feet at %.2f, the model's top at %.2f" % [name, feet, under])
				elif squad == "TRITON" and level == 0 and tx >= 2 and tx <= 6 and ty >= 1 and ty <= 11:
					var solid := 0
					for i in range(0, here.size(), 2):
						if here[i + 1].y > 0.4 and here[i].y < 2.0: solid += 1
					check(solid > 0, "%s: the rules block this tile, the model shows nothing there" % name)
	print(craft, ": ", fails - before, " differences")
	scene.queue_free()
	await process_frame
	await process_frame

func _initialize() -> void:
	await test("triton")
	for squad in ["TRITON", "HAMMER", "LEVIATH"]: await test("generated", squad) # from the rules alone
	var dir := DirAccess.open("res://meshes/craft")
	if dir:
		for f in dir.get_files():
			if f.ends_with(".bin"): await test(f.get_basename())
	print("FAILS=", fails)
	quit(1 if fails > 0 else 0)
