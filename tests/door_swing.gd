extends SceneTree
# Hinged doors of the terror sites swing open: while the leaf swings, the wall under it is drawn without the open
# record's held-open leaf (no frame shows both), also over a chunk rebuild mid-swing; once the swing ends the wall
# shows the open record's model, and nothing of the motion is left over.
# godot --path project --headless --script ../tests/door_swing.gd

var _fails := 0
var _checked := 0

func _check(cond: bool, msg: String) -> void:
	if not cond:
		print("FAIL: ", msg)
		_fails += 1

func _key(f: PackedVector3Array, i: int) -> String:
	var v := []
	for k in 3: v.append("%d,%d,%d" % [roundi(f[i + k].x * 500.0), roundi(f[i + k].y * 500.0), roundi(f[i + k].z * 500.0)])
	v.sort()
	return "|".join(v)

func _tris(mesh: Mesh) -> Dictionary:
	var out := {}
	if mesh == null: return out
	for s in mesh.get_surface_count(): # as the game draws it: every surface's triangles, by index
		var arr := mesh.surface_get_arrays(s)
		var pos: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX] if arr[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		var f := PackedVector3Array()
		if idx.is_empty(): f = pos
		else:
			f.resize(idx.size())
			for i in idx.size(): f[i] = pos[idx[i]]
		for i in range(0, f.size() - 2, 3): out[_key(f, i)] = true
	return out

# The model the chunk placed for this wall.
func _placed(map: Node, t: Vector3i, slot: int) -> MeshInstance3D:
	for mi in map.find_children("*", "MeshInstance3D", true, false):
		if mi.is_queued_for_deletion() or mi.get_parent().is_queued_for_deletion(): continue
		if mi.get_meta("tile", Vector3i(-1, -1, -1)) == t and int(mi.get_meta("slot", -1)) == slot and mi.has_meta("part"):
			return mi
	return null

func _initialize() -> void:
	var done := {}
	for run in [["PORT", 1], ["PORT", 2], ["PORT", 3], ["ISLAND", 1], ["ISLAND", 2]]:
		var main: Node = (load("res://scenes/battle.tscn") as PackedScene).instantiate()
		var map := main.get_node("TftdMapNode")
		map.battle_seed = run[1]
		map.battle_hour = 12
		map.terrain = run[0]
		map.mcd_names = PackedStringArray(map.TERRAIN_SETS[run[0]])
		map.depth = 0
		root.add_child(main)
		for i in 4: await process_frame
		map.set_debug_free_tu(true)
		map.set_debug_invincible(true)
		map.reveal_map()
		for z in map.get_level_count():
			for y in range(1, map.get_map_rows()):
				for x in range(1, map.get_map_cols()):
					var t := Vector3i(x, y, z)
					for north in [true, false]:
						var w: int = map.get_tile_parts_xyz(t).z
						var part: int = (w & 0xffff) if north else (w >> 16)
						if part <= 0 or not map.get_part_info(part).get("door", false): continue
						var slot := 2 if north else 1
						var rig: Dictionary = map.get_door_rig(part, slot)
						var nm: String = "%s_%s" % [rig.get("name", ""), "N" if north else "W"]
						if rig.get("kind", "none") != "hinge" or done.has(nm): continue
						var outside := t - (Vector3i(0, 1, 0) if north else Vector3i(1, 0, 0))
						var unit = null
						for u in map.get_units():
							if u.get_faction() == 0 and u.is_alive(): unit = u; break
						if unit == null or map.get_active_faction() != 0: continue
						map.debug_place_unit(unit, t if map.is_standable(t) else outside)
						var toward := outside if unit.get_grid_pos() == t else t
						unit.set_facing(0 if (north and toward == outside) else 4 if north else 6 if toward == outside else 2)
						map.reveal_map()
						var before := _placed(map, t, slot)
						if before == null: continue
						var shut := _tris(before.mesh)
						map.set_door_motion_hold(0.0)
						if not map.unit_turn(unit, toward):
							map.set_door_motion_hold(-1.0)
							continue
						done[nm] = true
						_checked += 1
						_check(map.get_door_motion_count() >= 1, "%s: the leaf swings" % nm)
						var during := []
						for f in [0.0, 0.1, 0.3, 0.5, 0.7, 0.9, 0.99]:
							map.set_door_motion_hold(f)
							for i in 2: await process_frame
							if f == 0.5: # a chunk rebuilt mid-swing keeps the leaf out of it
								map.rebuild_chunk(t.x / 10, t.y / 10, t.z)
								for i in 2: await process_frame
							var mi := _placed(map, t, slot)
							_check(mi != null, "%s: the wall keeps a model while the leaf swings" % nm)
							during.append(_tris(mi.mesh) if mi else {})
						map.set_door_motion_hold(-1.0)
						for i in 90:
							await process_frame
							if map.get_door_motion_count() == 0: break
						_check(map.get_door_motion_count() == 0, "%s: the swing ends" % nm)
						var after := _placed(map, t, slot)
						_check(after != null, "%s: the open door has its model" % nm)
						if after == null: continue
						var open := _tris(after.mesh)
						var held := [] # the held-open leaf: what the open model has and the shut one has not
						for k in open:
							if not shut.has(k): held.append(k)
						_check(held.size() > 0, "%s: the open model has a swung leaf" % nm)
						for di in during.size():
							var both := 0
							for k in held: both += int(during[di].has(k))
							_check(both == 0, "%s: frame %d shows the held-open leaf with the swinging one (%d of %d triangles)" % [nm, di, both, held.size()])
						_check(main.find_children("DoorMoving", "", true, false).filter(func(n): return not n.is_queued_for_deletion()).is_empty(), "%s: no moving leaf left over" % nm)
		main.queue_free()
		for i in 3: await process_frame
	print("hinged doors checked: ", done.keys())
	_check(_checked >= 4, "found hinged doors to check (%d)" % _checked)
	print("FAILS=", _fails)
	quit(_fails)
