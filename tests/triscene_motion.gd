extends SceneTree
# Run with the rendering driver enabled to inspect instance uniforms.
func _initialize():
	run.call_deferred()

func run():
	var unit = TftdUnitNode.make("TRISCEN")
	root.add_child(unit)
	assert(unit.get_size() == 2)
	var body = unit.get_node("BodyPivot")
	var goal = Vector3(3, 0, 3)
	unit.walk_to(goal, 3.0)
	var phases = {}
	for frame in 150:
		await process_frame
		for part in ["LeftArm", "RightArm", "LeftLeg", "RightLeg"]:
			var limb = body.get_node(part)
			var angles = limb.get_instance_shader_parameter("hand_cut")
			if angles == null: continue
			assert(angles.is_finite() and angles.w == -1.0)
			if limb.has_node("Far"):
				assert(angles == limb.get_node("Far").get_instance_shader_parameter("hand_cut"))
			if angles.z < -0.01: phases[part] = true
		if not unit.is_walking(): break
	assert(phases.size() == 4 and unit.position.distance_to(goal) < .01)
	unit.aim_at(goal + Vector3(0, 1, 5))
	for i in 20: await process_frame
	unit.set_death_blow(Vector3(.4, 0, -1), 180)
	unit.take_damage(999)
	for i in 120: await process_frame
	assert(not unit.is_dying() and not unit.is_alive())
	assert(body.transform.is_finite())
	print("PASS Triscene diagonal gait, near/far sync and collapse")
	quit()
