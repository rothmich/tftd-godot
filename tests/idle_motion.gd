extends SceneTree
# Standing about (src/bridge/tftd_unit_idle.cpp): a unit on two legs left standing breathes, sways and glances about;
# it stops at once when it aims or walks; the floating and four-legged kinds keep their own motion and no idle.
var fails := 0

func check(ok: bool, what: String) -> void:
	if not ok:
		fails += 1
		print("FAIL ", what)

func wait(seconds: float) -> void:
	await create_timer(seconds).timeout

func spread(points: Array) -> float:
	var lo: Vector3 = points[0]
	var hi: Vector3 = points[0]
	for p in points:
		lo = lo.min(p)
		hi = hi.max(p)
	return (hi - lo).length()

func _initialize() -> void:
	run.call_deferred()

func run() -> void:
	var s: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(s)
	for i in 3: await process_frame
	var map = s.get_node("TftdMapNode")
	var keys := ["TDXCOM_0", "AQUA", "GILLMAN", "LOBSTER", "TASOTHS", "DEEPONE", "ZOMBIE", "CIVIL_1"]
	var units := []
	for i in keys.size():
		var u = map.create_unit(keys[i], Vector3i.ZERO, 4)
		check(u != null, "a " + keys[i])
		if u == null: continue
		s.add_child(u)
		u.position = Vector3(i * 2.0, 0, 0)
		units.append(u)
	var floater = map.create_unit("TENTAC", Vector3i.ZERO, 4)
	s.add_child(floater)
	floater.position = Vector3(-3, 0, 0)
	await wait(4.0)
	for u in units: check(u.get_idle() > 0.8, "%s is standing about (idle %.2f)" % [u.name, u.get_idle()])
	check(floater.get_idle() == 0.0, "the Tentaculat has its own motion, no idle")
	# It moves: the body and the arms, a few millimetres to a few centimetres, never more.
	var body := {}
	var arm := {}
	for u in units:
		body[u] = []
		arm[u] = []
	for k in 50:
		for u in units:
			body[u].append(u.get_part_point(0))
			arm[u].append(u.get_part_point(2))
		await wait(0.1)
	for u in units:
		var b := spread(body[u])
		var a := spread(arm[u])
		print("%-12s body %.1f mm  arm %.1f mm" % [u.name, b * 1000.0, a * 1000.0])
		check(b > 0.002 or a > 0.002, u.name + " moves while standing about")
		check(b < 0.08 and a < 0.08, u.name + " moves only a little")
	# Aiming stops it at once; walking too.
	var aquanaut = units[0]
	aquanaut.aim_at(aquanaut.global_position + Vector3(0, 1.2, -6))
	await wait(0.4)
	check(aquanaut.get_idle() < 0.1, "aiming stops it (idle %.2f)" % aquanaut.get_idle())
	var gill = units[2]
	gill.walk_to(gill.global_position + Vector3(0, 0, -3))
	await wait(0.4)
	check(gill.get_idle() < 0.1, "walking stops it (idle %.2f)" % gill.get_idle())
	print("FAILS=", fails)
	quit(1 if fails else 0)
