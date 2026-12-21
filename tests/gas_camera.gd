extends SceneTree

func _initialize():
	run.call_deferred()

func run():
	var craft={"id":1,"type":"BARRACUDA","name":"Barracuda-1","stance":"standard",
		"weapons":[{"type":"Craft Gas Cannon","ammo":200},{"type":"Ajax Launcher","ammo":6}]}
	Engine.set_meta("tftd_interception",{"uso":{"id":7,"type":"Escort","contact_name":"USO"},"crafts":[craft],"depth":2})
	var battle=load("res://interception/interception.tscn").instantiate()
	battle.stay_on_end=true
	root.add_child(battle)
	await process_frame
	var cam=battle.cam
	assert(battle.fight.uso.contact_name=="USO" and battle.fight.uso.type=="Escort")
	cam._clock=10
	cam._cut_time=0
	cam.shot={}
	for i in 8:
		battle._launch({"craft":0,"weapon":0,"torpedo":100+i})
		assert(cam.shot.is_empty() and battle._torps.has(100+i))
		battle._torpedo_hit({"torpedo":100+i,"damage":8,"uso_state":"fighting"})
		assert(cam.shot.is_empty())
		cam._clock+=0.4
	assert(battle._pending_hits.size()==8)
	battle._launch({"craft":0,"weapon":1,"torpedo":200})
	assert(cam.shot.get("kind")=="torpedo" and cam.shot.torpedo==200)
	battle._launch({"craft":0,"weapon":0,"torpedo":201})
	assert(cam.shot.torpedo==200)
	print("GAS CAMERA PASS")
	battle.queue_free()
	await process_frame
	quit()
