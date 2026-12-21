extends SceneTree
const Combat := preload("res://interception/interception.tscn")
func _initialize():
	run.call_deferred()

func run():
	var ship := {"type":"LEVIATHAN","id":7,"name":"Leviathan","stance":"standard",
		"weapons":[{"type":"Sonic Oscillator","ammo":100},{"type":"Sonic Oscillator","ammo":100}]}
	var config := {"uso":{"type":"Survey Ship","id":42},"crafts":[ship],"depth":2,"seed":347}
	Engine.set_meta("tftd_interception",config)
	var s = Combat.instantiate()
	s.stay_on_end = true
	root.add_child(s)
	s.run_steps(87)
	var checked := false
	var lowest := INF
	for frame in 630:
		await create_timer(0.0).timeout
		if not s.is_processing():
			break
		if s.wreck == null:
			continue
		var w = s.wreck
		if not checked:
			print("FRACTURE ",w.pieces.size()," ",s.result)
			assert(w.pieces.size() > 1)
			checked = true
			if DisplayServer.get_name()=="headless":
				s.order("pause")
				var at: Vector3 = w.pieces[0].position
				for i in 8: await process_frame
				assert(at.distance_to(w.pieces[0].position)<.01)
				s.order("speed2")
		if w.at_bottom:
			for body in w.pieces:
				for m in body.get_children():
					if m is MeshInstance3D:
						var bounds: AABB = m.global_transform * m.get_aabb()
						lowest = minf(lowest,bounds.position.y-w.bed)
			if frame%30==0:print("CONTACTS ",w.contacts," depth ",w.center.y," clearance ",lowest)
	print("RESULT ",s.fight.end_result)
	assert(checked and s.wreck.contacts > 0 and lowest >= -.001 and lowest < .5)
	assert(not s.is_processing() and Engine.get_meta("tftd_interception_result").result == "destroyed")
	print("OCEAN WRECK PASS")
	s.queue_free()
	if root.has_node("GeoMusic"):root.get_node("GeoMusic").stop()
	await process_frame
	# Fixed-FPS headless runs can exit before the audio thread drains stopped voices.
	if DisplayServer.get_name() == "headless":
		for i in 6:
			OS.delay_msec(25)
			await process_frame
	await process_frame
	quit()
