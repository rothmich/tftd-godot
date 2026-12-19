extends SceneTree
# The craft's model against the rules, tile by tile: where a unit can stand there is room for it and something under
# its feet; where the craft blocks the way there is something to see. For the Triton built in code, for each
# sculpted craft in meshes/craft, and for each of the squad's craft generated from the rules. And for the Triton drawn from
# its Blender pieces (cache/terrain): where it carries units, its top at their feet, nothing in the way to their knees.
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

func height_at(t: Array, p: Vector2) -> float: # the triangle's height over p (x, z), or NAN outside it
	var a: Vector3 = t[0]
	var v0 := Vector2(t[1].x - a.x, t[1].z - a.z)
	var v1 := Vector2(t[2].x - a.x, t[2].z - a.z)
	var v2 := Vector2(p.x - a.x, p.y - a.z)
	var den := v0.x * v1.y - v1.x * v0.y
	if absf(den) < 1e-9: return NAN
	var s := (v2.x * v1.y - v1.x * v2.y) / den
	var r := (v0.x * v2.y - v2.x * v0.y) / den
	if s < -1e-6 or r < -1e-6 or s + r > 1.0 + 1e-6: return NAN
	return a.y + s * (t[1].y - a.y) + r * (t[2].y - a.y)

# The Blender pieces, placed on their tiles. On every tile a unit can stand on, the model's top under its boots (the
# middle and FOOT off it each way) is within TOP of its feet: not sunk in, not floating over the seabed, a part the
# rules raise the unit on modelled under it. And within KNEE_R of the middle nothing lies between its knees (KNEE over
# its feet) and its chest.
const FOOT := 0.3
const TOP := 0.1
const KNEE := 0.5
const KNEE_R := 0.35

func test_blender() -> void:
	var scene = load("res://scenes/battle.tscn").instantiate()
	var map = scene.get_node("TftdMapNode")
	map.battle_seed = 4
	map.craft = "blender"
	root.add_child(scene)
	await process_frame
	map.reveal_map()
	await process_frame
	var first := Vector3i(1 << 20, 1 << 20, 0)
	for y in map.get_map_rows():
		for x in map.get_map_cols():
			if map.is_craft_tile(Vector3i(x, y, 0)): first = Vector3i(mini(first.x, x), mini(first.y, y), 0)
	first = Vector3i(first.x / 10 * 10, first.y / 10 * 10, 0) # the craft is set down on the map's 10-tile blocks
	var cells := {} # tile (x, y) -> its triangles
	for mi in map.find_children("*", "MeshInstance3D", true, false):
		if not mi.has_meta("tile"): continue
		var at: Vector3i = mi.get_meta("tile")
		if at.x < first.x - 1 or at.x > first.x + 10 or at.y < first.y - 1 or at.y > first.y + 20: continue
		var f: PackedVector3Array = mi.mesh.get_faces()
		var xf: Transform3D = mi.global_transform
		for i in range(0, f.size(), 3):
			var t := [xf * f[i], xf * f[i + 1], xf * f[i + 2]]
			var lo: Vector3 = t[0].min(t[1]).min(t[2])
			var hi: Vector3 = t[0].max(t[1]).max(t[2])
			for tx in range(floori((lo.x - KNEE_R) / 2.0), floori((hi.x + KNEE_R) / 2.0) + 1):
				for tz in range(floori((lo.z - KNEE_R) / 2.0), floori((hi.z + KNEE_R) / 2.0) + 1):
					var key := Vector2i(tx, tz)
					if not cells.has(key): cells[key] = []
					cells[key].append(t)
	var foot := [Vector2.ZERO, Vector2(FOOT, 0), Vector2(-FOOT, 0), Vector2(0, FOOT), Vector2(0, -FOOT)]
	var knee := [Vector2.ZERO, Vector2(KNEE_R, 0), Vector2(-KNEE_R, 0), Vector2(0, KNEE_R), Vector2(0, -KNEE_R)]
	for d in [Vector2(1, 1), Vector2(1, -1), Vector2(-1, 1), Vector2(-1, -1)]: knee.append(d * KNEE_R * 0.7071)
	var before := fails
	var raised := 0
	var stood := 0
	for level in 2:
		for ty in range(0, 20):
			for tx in range(0, 10):
				var tile := first + Vector3i(tx, ty, level)
				if not map.is_standable(tile): continue
				stood += 1
				var feet: float = map.unit_world_pos(tile).y
				var c := Vector2(tile.x * 2.0 + 1.0, tile.y * 2.0 + 1.0)
				var tris: Array = cells.get(Vector2i(tile.x, tile.y), [])
				var name := "blender: tile (%d, %d) level %d" % [tx, ty, level]
				var up := feet - level * 2.4 > 0.25 # the rules raise the unit off its level's floor: a part carries it
				if up: raised += 1
				var tops := []
				var worst := 0.0
				for o in foot:
					var top := -9.0
					for t in tris:
						var h := height_at(t, c + o)
						if not is_nan(h) and h <= feet + KNEE and h >= level * 2.4 - 0.1: top = maxf(top, h)
					tops.append("%.2f" % top)
					if top < -8.0 and not up: continue # the seabed's own floor, drawn from the game's picture
					worst = maxf(worst, absf(top - feet))
				check(worst <= TOP, "%s: feet at %.2f, the model's top under the boots at %s" % [name, feet, ", ".join(tops)])
				var way := 0
				var highest := -9.0
				for o in knee:
					for t in tris:
						var h := height_at(t, c + o)
						if not is_nan(h) and h > feet + KNEE and h < feet + 1.5:
							way += 1
							highest = maxf(highest, h)
				check(way == 0, "%s: feet at %.2f, the model in the way up to %.2f (%d)" % [name, feet, highest, way])
	check(raised >= 14, "blender: the wings and the chamfer's end are stood on (%d raised tiles)" % raised)
	print("blender: ", fails - before, " differences (", stood, " tiles stood on, ", raised, " raised)")
	scene.queue_free()
	await process_frame
	await process_frame

func _initialize() -> void:
	await test("triton")
	await test_blender()
	for squad in ["TRITON", "HAMMER", "LEVIATH"]: await test("generated", squad) # from the rules alone
	var dir := DirAccess.open("res://meshes/craft")
	if dir:
		for f in dir.get_files():
			if f.ends_with(".bin"): await test(f.get_basename())
	print("FAILS=", fails)
	quit(1 if fails > 0 else 0)
