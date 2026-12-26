extends SceneTree

func _initialize():
	run.call_deferred()

func run():
	for key in ["TANK01", "TANK01J"]:
		var unit = TftdUnitNode.make(key)
		root.add_child(unit)
		var body = unit.get_node("BodyPivot")
		var wheels = []
		for name in ["LeftForearm", "RightForearm", "LeftLeg", "RightLeg"]:
			var wheel = body.get_node(name)
			assert(wheel.mesh != null and wheel.has_node("Far"))
			wheels.append(wheel)
		unit.walk_to(Vector3(0,0,-4), 2.0)
		for i in 180:
			await process_frame
			if unit.position.z < -3.999: break
		assert(unit.position.distance_to(Vector3(0,0,-4)) < .001)
		for wheel in wheels:
			var radius = .3312 if wheel in [wheels[0], wheels[1]] else .784
			assert(wheel.basis.is_equal_approx(Basis(Vector3.RIGHT,-4./radius)), str([key,wheel.name,wheel.basis]))
		unit.set_yaw(PI/2)
		for i in 100: await process_frame
		var yaw = body.rotation.y
		assert(absf(yaw-PI/2)<.002)
		for wheel in wheels:
			var radius = .3312 if wheel in [wheels[0], wheels[1]] else .784
			var angle = -(4.+wheel.position.x*yaw)/radius
			assert(wheel.basis.x.distance_to(Vector3.RIGHT)<.001)
			assert(wheel.basis.y.distance_to(Basis(Vector3.RIGHT,angle).y)<.001)
		unit.take_damage(999)
		for i in 180: await process_frame
		assert(not unit.is_dying() and body.transform.is_finite())
		print("PASS ", key, " straight roll, differential turn and wreck")
		unit.free()
	quit()
