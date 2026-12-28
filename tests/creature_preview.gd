extends SceneTree
## Probe the real unit factory from creature_preview.py. Each run starts with a fresh model cache.

func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var report := {}
	for key in ["AQUA", "LOBSTER", "TDXCOM_0"]:
		var unit := TftdUnitNode.make(key)
		if not unit:
			quit(1)
			return
		root.add_child(unit)
		var rigid: bool = key == "LOBSTER"
		var pivot := unit.get_node("BodyPivot")
		var paths := ["Torso", "Torso/Far"] if rigid else ["Skeleton/Body", "Skeleton/BodyFar"]
		var counts := []
		for path in paths:
			var part := pivot.get_node(path) as MeshInstance3D
			if part == null or part.mesh == null or (not rigid and part.skin == null):
				quit(1)
				return
			counts.append(part.mesh.surface_get_array_index_len(0) / 3)
		var rig := [str(unit.get_palm_offset(false)), str(unit.get_palm_offset(true))]
		for index in 10:
			rig.append(str(unit.get_body_extent(index)))
		report[key] = {"faces": counts, "rig": rig}
		unit.free()
	print("MODEL_PROBE ", JSON.stringify(report))
	quit(0)
