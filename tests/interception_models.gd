extends SceneTree
## Requires the built combat GLBs. Run with --headless --path project --script ../tests/interception_models.gd
const R := preload("res://interception/rules.gd")
const Models := preload("res://interception/models.gd")

var failures := 0

func check(ok: bool, what: String) -> void:
	if not ok:
		push_error(what)
		failures += 1

func _initialize() -> void:
	check(R.craft_key("HAMMER") == "HAMMERHEAD", "Hammerhead transport key")
	check(R.craft_key("LEVIATH") == "LEVIATHAN", "Leviathan transport key")
	for key in R.CRAFT:
		var data: Dictionary = R.CRAFT[key]
		var weapons := []
		for i in data.weapons:
			weapons.append({"data": R.WEAPONS["Ajax Launcher" if i == 0 else "D.U.P. Head Launcher"]})
		var rig := Models.craft_rig({"name": key, "data": data, "weapons": weapons})
		var hull: Node3D = rig.get_meta("hull")
		check(Models.marker(hull, "Engine_1") != null, key + " engine")
		check(hull.find_children("Hardpoint_*", "", true, false).size() == data.weapons, key + " mounts")
		for i in weapons.size():
			var pod: Node3D = rig.get_meta("pods")[i]
			check(pod.get_parent() == Models.marker(hull, "Hardpoint_%d" % (i + 1)), key + " attachment")
			check(pod.find_children("Muzzle_*", "", true, false).size() == weapons[i].data.ammo_max, key + " tubes")
		print(key, "  ", Models.bounds(rig).size)
		rig.free()
	print("FAILS=", failures)
	quit(failures)
