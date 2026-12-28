extends SceneTree
## Check the game's own near and far models for three alien species.
## Args: <stock|stock-control|detail> <optional output folder>

const KEYS := ["GILLMAN", "LOBSTER", "TASOTHS"]
var failures := 0


func check(condition: bool, message: String) -> void:
	if not condition:
		printerr("FAIL ", message)
		failures += 1


func triangle_count(mesh: Mesh) -> int:
	if mesh == null:
		return 0
	var total: int = 0
	for surface in mesh.get_surface_count():
		var indices: int = mesh.surface_get_array_index_len(surface)
		var vertices: int = mesh.surface_get_array_len(surface)
		total += (indices if indices > 0 else vertices) / 3
	return total


func inspect(key: String) -> void:
	var unit: Node3D = TftdUnitNode.make(key)
	check(unit != null, key + " native factory")
	if unit == null:
		return
	root.add_child(unit)
	var pivot := unit.get_node_or_null("BodyPivot") as Node3D
	check(pivot != null, key + " body pivot")
	if pivot == null:
		unit.free()
		return
	var near_count := 0
	var far_count := 0
	var near_signature := HashingContext.new()
	var far_signature := HashingContext.new()
	near_signature.start(HashingContext.HASH_SHA256)
	far_signature.start(HashingContext.HASH_SHA256)
	var pieces := pivot.find_children("*", "MeshInstance3D", true, false)
	for item in pieces:
		var part := item as MeshInstance3D
		if part.mesh != null:
			if part.name == "Far" or part.name.ends_with("Far"):
				far_count += triangle_count(part.mesh)
				for surface in part.mesh.get_surface_count():
					var far_arrays: Array = part.mesh.surface_get_arrays(surface)
					var far_vertices: PackedVector3Array = far_arrays[Mesh.ARRAY_VERTEX]
					far_signature.update(far_vertices.to_byte_array())
			else:
				near_count += triangle_count(part.mesh)
				for surface in part.mesh.get_surface_count():
					var near_arrays: Array = part.mesh.surface_get_arrays(surface)
					var near_vertices: PackedVector3Array = near_arrays[Mesh.ARRAY_VERTEX]
					near_signature.update(near_vertices.to_byte_array())
	check(pieces.size() >= 5, key + " all body parts loaded")
	if key == "LOBSTER":
		check(pivot.get_node_or_null("Torso") is MeshInstance3D, key + " plated torso")
	else:
		var skeletons := pivot.find_children("*", "Skeleton3D", true, false)
		check(not skeletons.is_empty(), key + " skeleton")
		if not skeletons.is_empty():
			var skeleton := skeletons[0] as Skeleton3D
			var body := skeleton.get_node_or_null("Body") as MeshInstance3D
			var body_far := skeleton.get_node_or_null("BodyFar") as MeshInstance3D
			check(body != null and body.skin != null, key + " weighted near")
			check(body_far != null and body_far.skin != null, key + " weighted far")
			check(skeleton.get_bone_count() >= 10, key + " skeleton bones")
			for bone in skeleton.get_bone_count():
				check(skeleton.get_bone_rest(bone).is_finite(), key + " rest " + str(bone))
				check(skeleton.get_bone_pose(bone).is_finite(), key + " pose " + str(bone))
	unit.set_look(0)
	for _frame in 4:
		await process_frame
	check(near_count > 10000 and far_count > 1000 and far_count <= near_count,
		key + " native near/far triangles " + str(near_count) + "/" + str(far_count))
	print("FAUNA ", key, " near=", near_count, " far=", far_count,
		" sha256=", near_signature.finish().hex_encode(),
		" far_sha256=", far_signature.finish().hex_encode())
	unit.free()


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 1 or args[0] not in ["stock", "stock-control", "detail"]:
		printerr("Usage: -- <stock|stock-control|detail>")
		quit(2)
		return
	for key in KEYS:
		await inspect(key)
	print("FAUNA DETAIL FAILS=", failures)
	quit(1 if failures else 0)
