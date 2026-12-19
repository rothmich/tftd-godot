extends SceneTree
## The 3D laboratory preview (project/basescape/room3d/lab_preview.tscn), headless: the room loads, 50 scientists,
## one Aquatoid on the autopsy table, nobody inside the furniture or in someone else at the start, and the walkers
## keep to the free floor for a while.
## Needs cache/base/models/Laboratory.glb (tools/blender/base/build_rooms.py).
## godot --headless --path project --script ../tests/lab_preview.gd
var fails := 0

func check(ok: bool, what: String) -> void:
	print(("ok   " if ok else "FAIL ") + what)
	if not ok:
		fails += 1

func _initialize() -> void:
	var ps = load("res://basescape/room3d/lab_preview.tscn")
	check(ps != null, "the scene loads")
	if ps == null:
		_end()
		return
	var lab = ps.instantiate()
	root.add_child(lab)
	for i in 4:
		await process_frame
	check(lab.room != null, "the room model loads: " + lab.glb_path() + " " + lab.load_error)
	if lab.room == null:
		_end()
		return
	check(lab.room.get_node_or_null("Shell_Roof") != null, "the room has its Shell_Roof")
	var units: Array = lab.scientists()
	var men := units.filter(func(x): return x.get_type_key() == "SCIENTIST").size()
	var women := units.filter(func(x): return x.get_type_key() == "SCIENTISTF").size()
	check(units.size() == 50 and men + women == 50, "50 scientists (%d men, %d women)" % [men, women])
	check(men > 10 and women > 10, "men and women both")
	var corpse = lab.corpse
	check(corpse != null and corpse.get_type_key() == "AQUA" and not corpse.is_alive(), "an Aquatoid, dead")
	if corpse:
		var top: Vector3 = lab.u(lab.table_top)
		var d := Vector2(corpse.global_position.x - top.x, corpse.global_position.z - top.z).length()
		check(d < 0.3 and absf(corpse.global_position.y - top.y) < 0.05, "it lies on the table top (%.2f off)" % d)
		var chest: Vector3 = corpse.get_part_point(1)
		check(absf(chest.y - top.y) < 0.8, "its chest is at the table (%.2f above the top)" % (chest.y - top.y))
	var bad := _misplaced(lab, units)
	check(bad.is_empty(), "nobody inside furniture or anyone else at the start " + str(bad))
	var autopsy: int = lab.people.filter(func(p): return p.kind == "autopsy").size()
	check(autopsy >= 6 and autopsy <= 8, "%d round the autopsy table" % autopsy)
	var walkers: int = lab.people.filter(func(p): return p.walker).size()
	check(walkers >= 5, "%d walk about" % walkers)
	# A click on a person, then on the table, turns the camera to it.
	var someone = units[10]
	var chest: Vector3 = someone.global_position + Vector3(0, 1.6, 0)
	lab._pick(lab.cam.unproject_position(chest))
	var aim: Vector3 = lab._orbit_goal.target
	check(Vector2(aim.x - chest.x, aim.z - chest.z).length() < 0.6, "a click on a person looks at them")
	lab._pick(lab.cam.unproject_position(lab.u(lab.table_top) + Vector3(0.9, 0.3, 0)))
	aim = lab._orbit_goal.target
	check(Vector2(aim.x, aim.z).distance_to(Vector2(lab.table_top.x, lab.table_top.z) * lab.SCALE) < 1.6, "a click on the table looks at it")
	lab.set_view("home")
	# Walk for a while (fast): the walkers stay on the free floor and nobody walks through anyone.
	Engine.time_scale = 4.0
	var went := 0
	var worst := []
	var start := {}
	for p in lab.people:
		start[p.index] = p.unit.position
	var sim := 0.0
	var frames := 0
	var last := {}
	var slides := []
	var nearest := INF
	var dt := 0.0
	while sim < 90.0 and frames < 20000:
		# process_frame comes before this frame's _process: what is seen now is what the last frame's delta did.
		await process_frame
		sim += dt
		frames += 1
		for w in lab.people:
			if not w.walker:
				continue
			# Feet and body go together: no gliding while standing, no walking sideways or backwards, no jumps.
			var now := {"at": w.unit.position, "walking": w.unit.is_walking()}
			if last.has(w.index) and dt > 0.0:
				var v: Vector3 = (now.at - last[w.index].at) / dt
				v.y = 0
				var sp := v.length()
				if sp > 2.4:
					slides.append("%s jumps at %.2f units/s" % [w.unit.name, sp])
				if sp > 0.3 and not now.walking and not last[w.index].walking:
					slides.append("%s glides at %.2f units/s standing" % [w.unit.name, sp])
				if sp > 0.5:
					var off := absf(wrapf(atan2(-v.x, -v.z) - w.unit.get_body_yaw(), -PI, PI))
					if off > 0.6:
						slides.append("%s moves %.0f deg off its facing at %.2f units/s" % [w.unit.name, rad_to_deg(off), sp])
			last[w.index] = now
			var at: Vector3 = w.unit.position / lab.SCALE
			var where := _inside(lab, Vector2(at.x, at.z), 0.12)
			if where != "" or lab.PLATFORM.grow(-0.05).has_point(Vector2(at.x, at.z)):
				worst.append("%s in %s at %s" % [w.unit.name, where if where != "" else "platform", Vector2(at.x, at.z)])
			for o in lab.people:
				if o == w:
					continue
				var dd: float = Vector2(o.unit.position.x - w.unit.position.x, o.unit.position.z - w.unit.position.z).length()
				nearest = min(nearest, dd)
				if dd < 0.3:
					worst.append("%s through %s (%.2f) at %s, %s walking %s %s waits %s %s place %s %s" % [w.unit.name, o.unit.name, dd,
						w.unit.position / lab.SCALE, o.unit.position / lab.SCALE, w.unit.is_walking(), o.unit.is_walking(),
						w.get("waits_for", -1), o.get("waits_for", -1), w.place, o.get("place", "")])
		dt = lab.get_process_delta_time()
	Engine.time_scale = 1.0
	print("     walked %.0f s in %d frames" % [sim, frames])
	for p in lab.people:
		if p.walker and p.unit.position.distance_to(start[p.index]) > 0.5:
			went += 1
	check(went >= 3, "%d walkers have moved" % went)
	check(worst.size() < 5, "walkers keep to the free floor and out of each other %s" % str(worst.slice(0, 6)))
	print("     nearest a walker came to anyone: %.2f units" % nearest)
	check(nearest > 0.45, "no walker comes within a body's width of anyone (%.2f units)" % nearest)
	check(slides.is_empty(), "walkers neither glide, side-step nor jump %s" % str(slides.slice(0, 6)))
	_end()

## The people standing where they should not: in furniture, on the platform without being of the autopsy team, or
## closer than a body to another.
func _misplaced(lab, units: Array) -> Array:
	var out := []
	for p in lab.people:
		var at: Vector3 = p.unit.position / lab.SCALE
		var q := Vector2(at.x, at.z)
		var where := _inside(lab, q, 0.12)
		if where != "":
			out.append("%s (%s) in %s" % [p.unit.name, p.spot, where])
		if p.kind != "autopsy" and lab.PLATFORM.has_point(q):
			out.append("%s (%s) on the platform" % [p.unit.name, p.spot])
		if p.kind == "autopsy" and absf(at.y - 0.12) > 0.02:
			out.append("%s (%s) not on the platform" % [p.unit.name, p.spot])
		for o in lab.people:
			if o.index > p.index and o.unit.position.distance_to(p.unit.position) < 0.45 * lab.SCALE:
				out.append("%s and %s too close" % [p.unit.name, o.unit.name])
		if absf(at.x) > 4.2 or absf(at.z) > 4.2:
			out.append("%s outside the walls" % p.unit.name)
	return out

func _inside(lab, q: Vector2, r: float) -> String:
	var i := 0
	for rect in lab.FURNITURE:
		if (rect as Rect2).grow(r).has_point(q):
			return "furniture %d" % i
		i += 1
	return ""

func _end() -> void:
	print("FAILS=%d" % fails)
	quit(1 if fails > 0 else 0)
