extends SceneTree
# Run without a battle controller so end_turn() hands off without AI orders.
# godot --headless --path project --script ../tests/contact_memory.gd
var failures := 0

func check(ok: bool, msg: String) -> void:
	if not ok: failures += 1
	print("PASS " if ok else "FAIL ",msg)

func _initialize() -> void:
	run.call_deferred()

func run() -> void:
	var scene := (load("res://scenes/starter.tscn") as PackedScene).instantiate()
	var map := scene.get_node("TftdMapNode") as TftdMapNode
	scene.remove_child(map)
	scene.free()
	root.add_child(map)
	await process_frame
	var crew := map.get_units().filter(func(u): return u.get_faction()==0)
	var aliens := map.get_units().filter(func(u): return u.get_faction()==1)
	var viewer: TftdUnitNode = crew[0]
	var target: TftdUnitNode = aliens[0]
	for i in range(1,crew.size()): map.debug_place_unit(crew[i],Vector3i(i,1,3))
	map.debug_place_unit(viewer,Vector3i(37,17,0))
	viewer.set_facing(4)
	map.debug_place_unit(target,Vector3i(37,19,0))
	check(map.can_see(viewer,target) and target.visible,"initial contact")
	viewer.set_facing(0)
	map.update_visibility()
	check(not map.can_see(viewer,target) and target.visible,"turning away retains contact without sight")
	viewer.set_facing(4)
	check(map.update_visibility()==1 and map.update_visibility()==0,"reacquisition interrupts once")
	viewer.set_facing(0)
	map.update_visibility()
	map.end_turn()
	check(not target.visible and map.get_turn_number()==1,"unseen alien hidden at handoff")
	map.debug_place_unit(target,Vector3i(37,20,0))
	check(not target.visible and not map.can_see(viewer,target),"unseen movement stays hidden")
	map.end_turn()
	check(not target.visible and map.get_turn_number()==2,"unseen contact expires on return")
	map.end_turn()
	check(not target.visible,"unspotted alien stays hidden")
	viewer.set_facing(4)
	map.update_visibility()
	check(target.visible,"new contact during alien turn")
	map.end_turn()
	check(target.visible and map.can_see(viewer,target),"still visible on return")
	viewer.set_facing(0)
	map.update_visibility()
	map.end_turn()
	map.debug_place_unit(crew[1],Vector3i(37,18,0))
	crew[1].set_facing(4)
	map.end_turn()
	check(target.visible and map.can_see(crew[1],target),"another aquanaut maintains contact")
	await process_frame
	viewer.set_facing(4)
	map.end_turn()
	check(map.can_see(viewer,target) and map.can_see(crew[1],target),"two observers during alien turn")
	viewer.take_damage(10000)
	check(target.visible and target.get_meta("in_sight"),"second live observer maintains sight")
	crew[1].take_damage(10000)
	check(not target.visible and not target.get_meta("in_sight"),"last observer loses vision immediately on death")
	map.free()
	print("FAILURES ",failures)
	quit(1 if failures else 0)
