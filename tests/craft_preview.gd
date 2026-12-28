extends SceneTree
## Exercise preview selection with tiny local GLBs. No game data or external models required.
const Base := preload("res://basescape/base3d.gd")
const Models := preload("res://interception/models.gd")
const Rules := preload("res://interception/rules.gd")
const ENV := "TFTD_CRAFT_PREVIEW_DIR"

var failures := 0


func check(ok: bool, reason: String) -> void:
	if not ok:
		printerr("FAIL: ", reason)
		failures += 1


func fixture(file: String, mounts: int, width: float) -> bool:
	var hull := Node3D.new()
	hull.name = "PreviewFixture"
	var body := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = Vector3(width, 1, 3)
	body.mesh = mesh
	hull.add_child(body)
	body.owner = hull
	for i in range(mounts + 1):
		var child := Node3D.new()
		child.name = "Engine_1" if i == 0 else "Hardpoint_%d" % i
		hull.add_child(child)
		child.owner = hull
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var ok := doc.append_from_scene(hull, state) == OK and doc.write_to_filesystem(state, file) == OK
	hull.free()
	return ok


func _initialize() -> void:
	var dir := ProjectSettings.globalize_path("user://preview-%d-%d" % [OS.get_process_id(), Time.get_ticks_usec()])
	var custom := dir.path_join("custom")
	if DirAccess.make_dir_recursive_absolute(custom) != OK:
		quit(1)
		return
	var name := "Craft_MANTA.glb"
	var missing_mount := "Craft_BARRACUDA.glb"
	check(fixture(dir.path_join(name), 2, 7.0), "valid fixture")
	check(fixture(dir.path_join(missing_mount), 1, 8.0), "incomplete fixture")
	check(fixture(custom.path_join(name), 2, 9.0), "explicit directory")
	OS.unset_environment(ENV)
	var workshop := ProjectSettings.globalize_path("res://../cache/fidelity/aaa/models")
	var automatic := Models.preview_hull(name)
	OS.set_environment(ENV, workshop)
	var explicit := Models.preview_hull(name)
	check((automatic == null) == (explicit == null), "default uses available workshop models")
	if automatic != null and explicit != null:
		check(Models.bounds(automatic).is_equal_approx(Models.bounds(explicit)), "same hull bounds")
	if automatic: automatic.free()
	if explicit: explicit.free()
	OS.set_environment(ENV, "stock")
	check(Models.preview_hull(name) == null, "stock comparison ignores workshop")
	OS.set_environment(ENV, dir)
	check(Models.preview_hull("Craft_HAMMERHEAD.glb") == null, "missing file")
	check(Models.preview_hull("custom/" + name) == null, "only rule filenames")
	check(Models.preview_hull(missing_mount) == null, "incomplete weapon mounts")
	var rig := Models.craft_rig({"name": "MANTA", "data": Rules.CRAFT.MANTA, "weapons": []})
	check(is_equal_approx(Models.bounds(rig).size.x, 7.0), "interception hull")
	rig.free()
	var dock := Base.craft_model("MANTA")
	check(dock != null and is_equal_approx(Models.bounds(dock).size.x, 7.0), "sub pen hull")
	if dock:
		dock.free()
	Base.craft_files(custom)
	dock = Base.craft_model("MANTA")
	check(dock != null and is_equal_approx(Models.bounds(dock).size.x, 9.0), "explicit folder wins")
	if dock:
		dock.free()
	Base.craft_files()
	OS.unset_environment(ENV)
	for path in [dir.path_join(name), dir.path_join(missing_mount), custom.path_join(name), custom, dir]:
		DirAccess.remove_absolute(path)
	print("Craft preview FAILS=", failures)
	quit(0 if failures == 0 else 1)
