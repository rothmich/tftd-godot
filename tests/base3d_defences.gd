extends SceneTree
## Split AAA defence exports in cache/fidelity/defences/models replace the four defensive-room stand-ins when
## installed. The same base simulation and stand-ins remain usable when the optional models are absent.
## Run: godot --path project --headless --script ../tests/base3d_defences.gd

const GeoState := preload("res://geoscape/geo_state.gd")
const B3 := preload("res://basescape/base3d.gd")
const Ops := preload("res://basescape/base_ops.gd")

var fails := 0

func _check(ok: bool, label: String) -> void:
	print(("ok   " if ok else "FAIL ") + label)
	if not ok:
		fails += 1

func _initialize() -> void:
	await _run()
	print("FAILS=", fails)
	quit(fails)

func _run() -> void:
	var state = GeoState.new_game()
	var base: Dictionary = Ops.found_base(state, "Defense model test", 38.0, 332.0)
	# An isolated 2x2 spread exercises the real room planner without depending on campaign layout.
	base.fac.clear()
	for spec in [
		["Gauss Defences", 0, 0], ["Sonic Defences", 4, 0],
		["PWT Defences", 0, 4], ["Torpedo Defences", 4, 4],
	]:
		base.fac.append({"type": spec[0], "x": spec[1], "y": spec[2], "days": 0})
	var world := B3.new()
	root.add_child(world)
	world.build(state, base)
	_check(world.rooms.size() == 4, "all four defensive rooms build in the actual geoscape base")
	var names := ["Gauss Defences", "Sonic Defences", "PWT Defences", "Torpedo Defences"]
	for type in names:
		var room: Dictionary = world.rooms.filter(func(r): return r.f.type == type).front()
		_check(not room.is_empty(), "%s is planned" % type)
		if room.is_empty():
			continue
		var model: Node3D = room.node.get_child(0)
		var spin := model.find_child("Spin_turret", true, false)
		var expected_path := ProjectSettings.globalize_path(B3.DEFENCE_MODELS).path_join(B3.model_name(type) + ".glb")
		var uses_split := FileAccess.file_exists(expected_path)
		if OS.get_cmdline_user_args().has("installed"):
			_check(uses_split, "%s has a local split export" % type)
		if uses_split:
			_check(model.get_meta("defence_source", "") == expected_path, "%s uses the split GLB" % type)
			_check(bool(room.model), "%s loads its installed split defence asset" % type)
			_check(spin is MeshInstance3D, "%s keeps a mesh-bearing Spin_turret pivot" % type)
			_check(world._spinners.any(func(s): return s.node == spin), "%s turret is registered with the base animation loop" % type)
			var doors_ok := true
			for side in ["N", "E", "S", "W"]:
				var door := model.find_child("Door_" + side, true, false)
				doors_ok = doors_ok and door is MeshInstance3D
			_check(doors_ok, "%s keeps its four functional door nodes" % type)
		else:
			_check(spin is Node3D, "%s has a stock stand-in when the split asset is absent" % type)
			if spin:
				_check(world._spinners.any(func(s): return s.node == spin), "%s stock turret is registered when present" % type)
		_check(not room.roof.is_empty(), "%s roof remains discoverable by the cutaway" % type)
		_check(room.spots.size() >= (4 if uses_split else 3), "%s retains crew positions" % type)
		if spin is Node3D:
			var before: float = spin.rotation.y
			spin.rotate_object_local(Vector3.UP, 0.5)
			_check(not is_equal_approx(before, spin.rotation.y), "%s turret pivot accepts rotation" % type)
	var unrigged := Node3D.new()
	var candidate := ProjectSettings.globalize_path(B3.DEFENCE_MODELS).path_join("Gauss_Defences.glb")
	_check(not B3._valid_defence_model("Gauss_Defences", unrigged, candidate), "reject a missing rig")
	var standard := ProjectSettings.globalize_path(B3.MODELS).path_join("Gauss_Defences.glb")
	_check(B3._valid_defence_model("Gauss_Defences", unrigged, standard), "keep standard model compatibility")
	unrigged.free()
	world.queue_free()
	await process_frame
