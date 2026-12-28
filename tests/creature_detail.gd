extends SceneTree
## Headless regression for the game’s rigged aquanaut and Aquatoid models.
## Use tools/blender/check_creature_detail.py to compare both levels of detail.

var failures := 0


func check(condition: bool, message: String) -> void:
	if not condition:
		printerr("FAIL: ", message)
		failures += 1


func triangles(mesh: Mesh) -> int:
	if mesh == null:
		return 0
	var total := 0
	for surface in mesh.get_surface_count():
		var indices: int = mesh.surface_get_array_index_len(surface)
		var vertices: int = mesh.surface_get_array_len(surface)
		total += (indices if indices > 0 else vertices) / 3
	return total


func inspect_unit(key: String) -> void:
	var unit := TftdUnitNode.make(key)
	check(unit != null, key + " native unit construction")
	if unit == null:
		return
	root.add_child(unit)
	var pivot := unit.get_node_or_null("BodyPivot") as Node3D
	check(pivot != null, key + " body pivot")
	if pivot == null:
		unit.free()
		return
	var required := ["Torso", "LeftArm", "RightArm", "LeftLeg", "RightLeg"]
	for name in required:
		check(pivot.get_node_or_null(NodePath(name)) is MeshInstance3D, key + " " + name)
	var skeleton := pivot.get_node_or_null("Skeleton") as Skeleton3D
	check(skeleton != null, key + " skin skeleton")
	var near := 0
	var far := 0
	if skeleton:
		var body := skeleton.get_node_or_null("Body") as MeshInstance3D
		var distant := skeleton.get_node_or_null("BodyFar") as MeshInstance3D
		check(body != null and body.skin != null, key + " near skinned body")
		check(distant != null and distant.skin != null, key + " far skinned body")
		near = triangles(body.mesh if body else null)
		far = triangles(distant.mesh if distant else null)
		check(near > 1000, key + " near body triangles " + str(near))
		check(far > 250 and far <= near, key + " far body triangles " + str(far))
		check(skeleton.get_bone_count() >= 10, key + " skeleton bone count")
		for bone in skeleton.get_bone_count():
			check(skeleton.get_bone_rest(bone).is_finite(), key + " finite rest pose " + str(bone))
			check(skeleton.get_bone_pose(bone).is_finite(), key + " finite live pose " + str(bone))
	unit.set_look(2)
	for _frame in 4:
		await process_frame
	if skeleton:
		for bone in skeleton.get_bone_count():
			check(skeleton.get_bone_pose(bone).is_finite(), key + " finite pose after update " + str(bone))
	print("CREATURE ", key, " near=", near, " far=", far,
		" bones=", skeleton.get_bone_count() if skeleton else 0)
	unit.free()


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty() or args[0] not in ["aquanaut", "aquatoid"]:
		printerr("Usage: godot --headless --path project --script ../tests/creature_detail.gd -- aquanaut|aquatoid")
		quit(2)
		return
	var keys := ["AQUA"] if args[0] == "aquatoid" else [
		"TDXCOM_0", "TDXCOM_0F", "TDXCOM_1", "TDXCOM_1F", "TDXCOM_2", "TDXCOM_2F"]
	for key in keys:
		await inspect_unit(key)
	print("CREATURE DETAIL FAILS=", failures)
	quit(1 if failures else 0)
