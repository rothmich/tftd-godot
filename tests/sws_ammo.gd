extends SceneTree

const Ops = preload("res://basescape/base_ops.gd")
const Rules = preload("res://basescape/base_rules.gd")

func _initialize(): run.call_deferred()

func run():
	var state = {"soldiers":[]}
	for hull in Rules.PLATFORMS:
		var key = Rules.PLATFORMS[hull]
		var ammo = Rules.PLATFORM_AMMO[key][0]
		var size = Rules.PLATFORM_AMMO[key][1]
		var base = {"stores":{}}
		base.stores[hull] = 2
		var craft = {"id":1,"type":"TRITON","vehicles":[]}
		if ammo != "":
			base.stores[ammo] = size-1
			assert(Ops.load_vehicle(state,base,craft,hull,1)==0)
			base.stores[ammo] = size*2
		assert(Ops.load_vehicle(state,base,craft,hull,99)==2)
		assert(base.stores.is_empty())
		assert(Ops.load_vehicle(state,base,craft,hull,-99)==-2)
		assert(base.stores.get(ammo,0)==(0 if ammo=="" else size*2))
		assert(Ops.load_vehicle(state,base,craft,hull,2)==2)
		var returns = [{"model":key,"rounds":1},{"model":key,"rounds":size-1}]
		var shortages = Ops.rearm_vehicles(base,craft,returns)
		if ammo != "":
			assert(shortages.size()==1 and craft.vehicles.size()==1 and base.stores[hull]==1)
			base.stores[ammo] = 2
			assert(Ops.rearm_vehicles(base,craft,[{"model":key,"rounds":size-1}]).is_empty())
			assert(base.stores[ammo]==1)
		else:
			assert(shortages.is_empty() and craft.vehicles.size()==2 and base.stores.is_empty())

		var scene = load("res://scenes/main.tscn").instantiate()
		var m = scene.get_node("TftdMapNode")
		m.xcom_armour = key
		m.map_name = "CORAL01"
		m.alien_race = "AQUA"
		root.add_child(scene)
		for j in 4: await process_frame
		var tank = m.get_units().filter(func(u):return u.get_faction()==0)[0]
		scene._select_unit(tank)
		assert(tank.get_meta("sws_ammo")==size and scene._panel_hand_rounds[1].text==str(size))
		var guided = key=="TANK01P"
		var target = Vector3i(4,4,2)
		if guided: assert(not m.unit_launch(tank,[]).fired)
		assert(tank.get_meta("sws_ammo")==size)
		tank.set_meta("sws_ammo",1)
		var shot = m.unit_launch(tank,[target]) if guided else m.unit_fire(tank,target,false,true)
		assert(shot.fired and tank.get_meta("sws_ammo")==0)
		scene._refresh_panel()
		assert(scene._panel_hand_rounds[1].text=="0")
		var tu = tank.get_tu()
		assert(not m.can_shoot(tank,true) and not m.can_shoot(tank,false))
		var dry = m.unit_launch(tank,[target]) if guided else m.unit_fire(tank,target,false,true)
		assert(not dry.fired and tank.get_tu()==tu)
		var snap = m.tactical_snapshot()
		var fresh = TftdMapNode.new()
		root.add_child(fresh)
		fresh.load_map_block(m.tftd_root,m.mcd_names,m.map_name,m.depth)
		m = fresh
		assert(m.restore_tactical(snap))
		tank = m.get_units().filter(func(u):return u.get_faction()==0)[0]
		assert(tank.get_meta("sws_ammo")==0 and not m.can_shoot(tank,true))
		print("PASS ",key," load, unload, rearm, fire, empty HUD and restore")
		fresh.queue_free()
		scene.queue_free()
		for j in 3: await process_frame
	quit()
