extends SceneTree
# Sight probe: from many tiles and every facing, what the original's look round shows of the map (docs/original_sight.md)
# against what the rays to each tile's middle (the rule used before) showed; then pictures of the worst places from the
# game's camera. The same places and facings come out with any build, so runs before and after a change compare.
#   godot --path project --position 6000,6000 --script ../tests/sight_probe.gd -- <picture-prefix> [tag]
# Headless it only counts (the pictures fail to save). The places pictured go to <picture-prefix>_places.txt; with
# --only=<that file> as a third argument it only takes those pictures (for a build without compare_sight).
var fails := 0
var _door := {}
var _pictured := []

func ck(c: bool, m: String) -> void:
	if not c:
		fails += 1
		if fails < 20: print("FAIL ", m)

func _is_door(map: TftdMapNode, part: int) -> bool:
	if part == 0: return false
	if not _door.has(part): _door[part] = bool(map.get_part_info(part).get("door", false))
	return _door[part]

# Parts drawn in their own colours rather than black: by the original's rule (the floor bit for all of the tile, a door
# also by its own wall bit) and by the rays' (the whole tile when its middle is reached).
# Per part: [floor, west, north, object] -> 2 bits: 1 the original's, 2 the rays'.
func _parts_lit(map: TftdMapNode, t: Vector3i, b: int) -> Array:
	var p: Vector3i = map.get_tile_parts_xyz(t)
	var west: int = p.z >> 16
	var north: int = p.z & 0xffff
	var ground := (b & 4) != 0
	var ray := (b & 8) != 0
	var out := [-1, -1, -1, -1]
	if p.x: out[0] = int(ground) | (int(ray) << 1)
	if west: out[1] = int(ground or (_is_door(map, west) and (b & 1) != 0)) | (int(ray) << 1)
	if north: out[2] = int(ground or (_is_door(map, north) and (b & 2) != 0)) | (int(ray) << 1)
	if p.y: out[3] = int(ground) | (int(ray) << 1)
	return out

const NAMES := ["floor", "west wall", "north wall", "object"]

const DIRS := [Vector2(0, -1), Vector2(1, -1), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1), Vector2(-1, 1), Vector2(-1, 0), Vector2(-1, -1)]

# Counts of parts within 22 tiles that the two rules draw differently, per kind: "miss" lit by the original only,
# "extra" lit by the rays only. "near_*" only those on the viewer's level well inside both rules' reach (19 tiles, 37
# degrees either side of the facing), where neither the range nor the edge of the view differ.
func _compare(map: TftdMapNode, at: Vector3i, facing: int) -> Dictionary:
	var bits: PackedByteArray = map.compare_sight(at, facing)
	var cols: int = map.get_map_cols()
	var rows: int = map.get_map_rows()
	var r := {"miss": [0, 0, 0, 0], "extra": [0, 0, 0, 0], "near_miss": [0, 0, 0, 0], "near_extra": [0, 0, 0, 0], "lit": 0, "examples": [], "sum": Vector2.ZERO}
	var ahead: Vector2 = DIRS[facing].normalized()
	for z in map.get_level_count():
		for y in range(maxi(0, at.y - 22), mini(rows, at.y + 23)):
			for x in range(maxi(0, at.x - 22), mini(cols, at.x + 23)):
				var t := Vector3i(x, y, z)
				var b: int = bits[(z * rows + y) * cols + x]
				if b == 0: continue
				var lit := _parts_lit(map, t, b)
				var off := Vector2(x - at.x, y - at.y)
				var near := z == at.z and off.length() <= 19.0 and (off.length() < 0.5 or off.normalized().dot(ahead) >= 0.8)
				for i in 4:
					if lit[i] < 0: continue
					if lit[i] & 1: r.lit += 1
					if lit[i] == 1:
						r.miss[i] += 1
						if near:
							r.near_miss[i] += 1
							r.sum += off
							if r.examples.size() < 8: r.examples.append("%s %s missing" % [t, NAMES[i]])
					elif lit[i] == 2:
						r.extra[i] += 1
						if near:
							r.near_extra[i] += 1
							r.sum += off
							if r.examples.size() < 8: r.examples.append("%s %s extra" % [t, NAMES[i]])
	return r

func _sum(a: Array) -> int:
	return a[0] + a[1] + a[2] + a[3]

# Tiles one can stand on: indoors (a floor overhead and a wall within two tiles: rooms, the craft), beside walls, and in
# the open.
func _places(map: TftdMapNode, limit: int) -> Array:
	var indoors := []
	var walled := []
	var open := []
	for z in map.get_level_count():
		for y in range(1, map.get_map_rows() - 1):
			for x in range(1, map.get_map_cols() - 1):
				var t := Vector3i(x, y, z)
				if not map.is_standable(t) or map.unit_at(t) != null: continue
				var near := false
				for dy in range(-1, 3):
					for dx in range(-1, 3):
						var q := t + Vector3i(dx, dy, 0)
						if q.x < map.get_map_cols() and q.y < map.get_map_rows() and map.get_tile_parts_xyz(q).z != 0: near = true
				var roof := z + 1 < map.get_level_count() and map.get_tile_parts_xyz(t + Vector3i(0, 0, 1)).x != 0
				(indoors if near and roof else (walled if near else open)).append(t)
	var out := []
	for list in [[indoors, limit / 2], [walled, limit / 4], [open, limit / 4]]:
		var step := maxi(1, list[0].size() / maxi(1, list[1]))
		for i in range(0, list[0].size(), step): out.append([list[0][i], list[0] == indoors])
	return out

func _focus_of(at: Vector3i, r: Dictionary) -> Vector3i:
	var n: int = _sum(r.near_miss) + _sum(r.near_extra)
	if n == 0: return at
	var mid: Vector2 = r.sum / n * 0.6 # most of the way to the middle of the differences, the viewer still on the screen
	return at + Vector3i(roundi(mid.x), roundi(mid.y), 0)

func _picture(scene: Node, map: TftdMapNode, at: Vector3i, facing: int, path: String, look := Vector3i(-1, -1, -1)) -> void:
	var squad := []
	for u in map.get_units():
		if u.get_faction() == 0 and u.is_alive(): squad.append(u)
	var corner := Vector3i(0, 0, map.get_level_count() - 1)
	for i in squad.size():
		var u: TftdUnitNode = squad[i]
		u.set_facing(7 if i > 0 else facing)
		map.debug_place_unit(u, at if i == 0 else corner) # the others look off the map
	map.update_visibility()
	map.set_visible_level(at.z)
	var cam := scene.get_node_or_null("Camera3D")
	if cam and cam.has_method("focus"):
		cam.focus(map.unit_world_pos(look if look.x >= 0 else at))
	if map.has_method("show_seen"): # this one look alone, by each rule, drawn by the same build
		var bits: PackedByteArray = map.compare_sight(at, facing)
		var cols: int = map.get_map_cols()
		var rows: int = map.get_map_rows()
		for rule in ["rays", "original"]:
			var shown := PackedByteArray()
			shown.resize(bits.size())
			for i in bits.size():
				var t := Vector3i(i % cols, (i / cols) % rows, i / (cols * rows))
				var b: int = bits[i]
				shown[i] = 7 if map.is_craft_tile(t) else ((7 if b & 8 else 0) if rule == "rays" else b & 7)
			map.show_seen(shown)
			for i in 6: await process_frame
			var p := path.replace(".png", "_" + rule + ".png")
			print("  picture ", p, " (", root.get_texture().get_image().save_png(p), ")")
		map.update_visibility()
		return
	for i in 6: await process_frame
	var err := root.get_texture().get_image().save_png(path)
	print("  picture ", path, " (", err, ")")

func _battle(terrain: String, sets: Array, depth: int, seed_: int) -> Node:
	var s: Node = (load("res://scenes/battle.tscn") as PackedScene).instantiate()
	var map := s.get_node("TftdMapNode") as TftdMapNode
	map.set("terrain", terrain)
	map.set("mcd_names", PackedStringArray(sets))
	map.set("depth", depth)
	map.set("battle_seed", seed_)
	map.set("battle_hour", 12)
	root.add_child(s)
	for i in 4: await process_frame
	return s

const SETS := {"CORAL": [["BLANKS", "SAND", "WEEDS", "CORAL", "ROCKS"], 1], "PORT": [["BLANKS", "SEA", "PORT01", "PORT02"], 0]}

# Only the pictures listed in a places file, each on its own battlefield as it was made.
func _only(file: String, prefix: String, tag: String) -> void:
	for line in FileAccess.get_file_as_string(file).split("\n", false):
		var f := line.split(" ")
		var s: Node = await _battle(f[0], SETS[f[0]][0], SETS[f[0]][1], int(f[1]))
		var map := s.get_node("TftdMapNode") as TftdMapNode
		var at := Vector3i(int(f[2]), int(f[3]), int(f[4]))
		var look := Vector3i(int(f[7]), int(f[8]), at.z) if f.size() > 8 else at
		await _picture(s, map, at, int(f[5]), "%s_%s%s_%s_%s.png" % [prefix, f[0], f[1], f[6], tag], look)
		s.queue_free()
		for i in 3: await process_frame

func _run(terrain: String, sets: Array, depth: int, seed_: int, prefix: String, tag: String) -> void:
	var s: Node = await _battle(terrain, sets, depth, seed_)
	var map := s.get_node("TftdMapNode") as TftdMapNode
	var name := "%s%d" % [terrain, seed_]
	var places := _places(map, 48)
	var squad_tile: Vector3i = map.get_units()[0].get_grid_pos()
	places.push_front([squad_tile, true]) # in the craft
	var total := {"miss": [0, 0, 0, 0], "extra": [0, 0, 0, 0], "near_miss": [0, 0, 0, 0], "near_extra": [0, 0, 0, 0], "lit": 0}
	var worst_miss := [-1, null, 0, null]
	var worst_extra := [-1, null, 0, null]
	var worst_indoors := [-1, null, 0, null]
	var t0 := Time.get_ticks_msec()
	for pl in places:
		var at: Vector3i = pl[0]
		for f in 8:
			var r := _compare(map, at, f)
			for k in ["miss", "extra", "near_miss", "near_extra"]:
				for i in 4: total[k][i] += r[k][i]
			total.lit += r.lit
			var walls_missing: int = r.near_miss[1] + r.near_miss[2]
			if walls_missing > worst_miss[0]: worst_miss = [walls_missing, at, f, r]
			if pl[1] and _sum(r.near_miss) + _sum(r.near_extra) > worst_indoors[0]: worst_indoors = [_sum(r.near_miss) + _sum(r.near_extra), at, f, r]
			if _sum(r.near_extra) > worst_extra[0]: worst_extra = [_sum(r.near_extra), at, f, r]
	print("%s: %d places x 8 facings (%d ms); parts the original lights: %d" % [name, places.size(), Time.get_ticks_msec() - t0, total.lit])
	for i in 4:
		print("  %-10s lit by the original only %6d (near %5d), by the rays only %6d (near %5d)" % [NAMES[i], total.miss[i], total.near_miss[i], total.extra[i], total.near_extra[i]])
	for w in [["walls_missing", worst_miss], ["rays_extra", worst_extra], ["indoors", worst_indoors]]:
		var d: Array = w[1]
		if d[1] == null: continue
		print("  worst %s: %s facing %d: near missing %s extra %s; %s" % [w[0], d[1], d[2], d[3].near_miss, d[3].near_extra, ", ".join(d[3].examples)])
		var look := _focus_of(d[1], d[3])
		_pictured.append("%s %d %d %d %d %d %s %d %d" % [terrain, seed_, d[1].x, d[1].y, d[1].z, d[2], w[0], look.x, look.y])
		if DisplayServer.get_name() != "headless" and not prefix.is_empty():
			await _picture(s, map, d[1], d[2], "%s_%s_%s_%s.png" % [prefix, name, w[0], tag], look)
	# The original's own rules, whatever the build: the craft's tiles start seen; the viewer's own tile is seen.
	ck(map.get_tile_fog(squad_tile) != 0, name + ": the squad's tile is seen")
	await _rules(map, name, places)
	s.queue_free()
	for i in 3: await process_frame

# The look round's shape on the viewer's level: its own tile in full; nothing behind it (90 degrees about the facing);
# nothing past 21 tiles straight on or 14 on the slant (a straight step counts 2, a slanting one 3, the count under 41
# before the last step). Then the map's own record: a superset of what each aquanaut's look marks, kept after he moves on.
func _rules(map: TftdMapNode, name: String, places: Array) -> void:
	var cols: int = map.get_map_cols()
	var rows: int = map.get_map_rows()
	var bad_own := 0
	var bad_cone := 0
	var bad_reach := 0
	for k in range(0, places.size(), 4):
		var at: Vector3i = places[k][0]
		for f in 8:
			var bits: PackedByteArray = map.compare_sight(at, f)
			if (bits[(at.z * rows + at.y) * cols + at.x] & 7) != 7: bad_own += 1
			var ahead: Vector2 = DIRS[f].normalized()
			for y in rows:
				for x in cols:
					if (bits[(at.z * rows + y) * cols + x] & 7) == 0 or (x == at.x and y == at.y): continue
					var d := Vector2(x - at.x, y - at.y)
					if d.normalized().dot(ahead) < 0.7070: bad_cone += 1
					var lo := mini(absi(x - at.x), absi(y - at.y))
					var hi := maxi(absi(x - at.x), absi(y - at.y))
					if 3 * lo + 2 * (hi - lo) > (43 if lo > 0 else 42): # the last step began under 41
						bad_reach += 1
						if bad_reach < 4: print("  beyond reach: from %s facing %d: (%d, %d) bits %d" % [at, f, x, y, bits[(at.z * rows + y) * cols + x]])
	ck(bad_own == 0, "%s: the viewer's own tile is seen in full (%d)" % [name, bad_own])
	ck(bad_cone == 0, "%s: nothing outside the 90 degrees is seen on the viewer's level (%d)" % [name, bad_cone])
	ck(bad_reach == 0, "%s: nothing beyond 21 tiles straight, 14 on the slant (%d)" % [name, bad_reach])
	if not map.has_method("get_tile_seen"): return # a build from before the original's rules
	var u: TftdUnitNode = null
	for v in map.get_units():
		if v.get_faction() == 0 and v.is_alive(): u = v; break
	if u == null: return
	var at: Vector3i = places[places.size() / 2][0]
	map.debug_place_unit(u, at)
	var mine: PackedByteArray = map.compare_sight(at, u.get_facing())
	var missing := 0
	for z in map.get_level_count():
		for y in rows:
			for x in cols:
				var b: int = mine[(z * rows + y) * cols + x] & 7
				if (map.get_tile_seen(Vector3i(x, y, z)) & b) != b: missing += 1
	ck(missing == 0, "%s: the map marks all an aquanaut's look marks (%d)" % [name, missing])
	var before := []
	for z in map.get_level_count(): for y in rows: for x in cols: before.append(map.get_tile_seen(Vector3i(x, y, z)))
	map.debug_place_unit(u, squad_corner(map))
	map.update_visibility()
	var lost := 0
	var i := 0
	for z in map.get_level_count(): for y in rows: for x in cols:
		if (map.get_tile_seen(Vector3i(x, y, z)) & before[i]) != before[i]: lost += 1
		i += 1
	ck(lost == 0, "%s: what was seen stays seen (%d)" % [name, lost])
	# Looking up from the seabed: more of the levels above, never less.
	map.debug_place_unit(u, at)
	var above_before := _seen_count(map, at.z + 1)
	map.look_up_or_down(u, 1)
	ck(_seen_count(map, at.z + 1) >= above_before, name + ": a look up keeps what was seen above")
	print("  %s rules checked; a look up from %s: %d -> %d tiles seen on the level above" % [name, at, above_before, _seen_count(map, at.z + 1)])

func _seen_count(map: TftdMapNode, z: int) -> int:
	if z >= map.get_level_count(): return 0
	var n := 0
	for y in map.get_map_rows(): for x in map.get_map_cols(): n += int((map.get_tile_seen(Vector3i(x, y, z)) & 4) != 0)
	return n

func squad_corner(map: TftdMapNode) -> Vector3i:
	return Vector3i(0, 0, map.get_level_count() - 1)

func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	var prefix: String = a[0] if a.size() > 0 else ""
	var tag: String = a[1] if a.size() > 1 else "now"
	if a.size() > 2 and a[2].begins_with("--only="):
		await _only(a[2].trim_prefix("--only="), prefix, tag)
		quit(0)
		return
	await _run("CORAL", ["BLANKS", "SAND", "WEEDS", "CORAL", "ROCKS"], 1, 3, prefix, tag)
	await _run("PORT", ["BLANKS", "SEA", "PORT01", "PORT02"], 0, 2, prefix, tag)
	await _run("PORT", ["BLANKS", "SEA", "PORT01", "PORT02"], 0, 7, prefix, tag)
	if not prefix.is_empty():
		var out := FileAccess.open(prefix + "_places.txt", FileAccess.WRITE)
		if out: out.store_string("\n".join(_pictured) + "\n")
	print("sight_probe: ", "OK" if fails == 0 else "%d FAILED" % fails)
	quit(fails)
