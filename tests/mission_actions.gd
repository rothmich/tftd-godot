extends SceneTree
# Run with --headless --fixed-fps 30 --quit-after 600 --script ../tests/mission_actions.gd
func _initialize(): run.call_deferred()

func run():
	for wet in [false,true]:
		var b=load("res://scenes/starter.tscn" if wet else "res://scenes/main.tscn").instantiate()
		var m=b.get_node("TftdMapNode")
		var cam=b.get_node("Camera3D")
		if not wet:
			m.terrain="XBASES"
			m.map_name="XBASESDEF"
			m.mcd_names=PackedStringArray(preload("res://geoscape/terrain_gallery.gd").BANKS.XBASES)
			m.battlefield=false
			m.depth=0
			cam.set_meta("playable_mission",true)
		root.add_child(b)
		current_scene=b
		await process_frame
		var squad=m.get_units().filter(func(u):return u.get_faction()==0 and u.is_alive())
		var aliens=m.get_units().filter(func(u):return u.get_faction()==1 and u.is_alive())
		var u=squad[0]
		var start=u.get_grid_pos()
		var hand=m.get_unit_items(u).filter(func(it):return it.container==2 or it.container==3)[0]
		var id=hand.id
		var flat=m.get_throw_range(u,id)
		var elevated=m.get_throw_range(u,id,start+Vector3i(0,0,1))
		var down=m.get_throw_range(u,id,start-Vector3i(0,0,1))
		print("RANGE ",flat," above ",elevated," below ",down)
		var res=m.throw_item(u,id,start+Vector3i(0,1,0))
		print("THROW ",res," overarm ",u.get_meta("overarm_throw",false))
		assert(res.ok and res.underwater==wet and u.get_meta("overarm_throw")==(not wet))
		assert(b._towing==1)
		assert(down==flat if wet else down>flat)
		for j in 90:await process_frame
		assert(b._towing==0)
		m.turn_changed.disconnect(b._on_turn_changed)
		m.end_turn()
		var home=cam._pivot
		var fired=false
		for a in aliens:
			a.visible=true
			var r=m.unit_fire(a,start,false)
			if not r.get("fired",false):continue
			print("SHOT ",r.get("defended_tile")," seen ",r.get("shooter_seen")," tracking ",cam._watching)
			assert(cam._watching and r.defended_tile==start and r.shooter_seen)
			fired=true
			for j in 80:await process_frame
			assert(not cam._watching and cam._pivot.is_equal_approx(home))
			break
		assert(fired)
		cam.watch_attack(aliens[0],{"defended_tile":start,"shooter_seen":false,"flight_time":.4})
		assert(cam._pivot.is_equal_approx(m.unit_world_pos(start)*Vector3(1,0,1)))
		cam._advance_attack(1.2)
		assert(not cam._watching and cam._pivot.is_equal_approx(home))
		for j in 75:await process_frame
		b.queue_free()
		await process_frame
	print("MISSION CHECK PASS")
	for j in 12:await process_frame
	quit()
