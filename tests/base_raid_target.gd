extends SceneTree
const State := preload("res://geoscape/geo_state.gd")
const Ops := preload("res://basescape/base_ops.gd")
const Strategy := preload("res://geoscape/alien_strategy.gd")

func _initialize():
	var s = State.new_campaign()
	s.place_first_base(38,332)
	var home = s.bases[0]
	home.fac.append({"type":"PWT Defences","days":0,"x":1,"y":2})
	home.fac.append({"type":"Bombardment Shield","days":0,"x":4,"y":2})
	var away := Ops.found_base(s,"Meridian",24,320)
	assert(not away.is_empty())
	Ops.place_lift(s,away,2,2)
	away.fac.append({"type":"Gauss Defences","days":0,"x":2,"y":3})
	away.fac.append({"type":"Sonic Defences","days":3,"x":3,"y":3})
	for b in [away,home]:
		var m := Strategy._order(s,Strategy.RETALIATION,Strategy._region(b),s.clock.seconds,150,b.id)
		m.wave = Strategy.Ocean.WAVES.RETALIATION.size()-1
		Strategy._launch_wave(s,m)
		var u: Dictionary = s.find(s.usos,m.active)
		assert(u.to_lat != null and u.route.back()[0]==b.lat and u.route.back()[1]==b.lon)
		u.damage = 375
		Strategy.navigate(u,864000)
		var events := Strategy.ocean_tick(s,s.clock.seconds)
		var raid = events.filter(func(e):return e.kind=="base_raid").front()
		print(b.name," ",raid)
		assert(raid.base == b.id and raid.initial == 375)
		if b.id == away.id:
			assert(not raid.shield and raid.shots.size()==1)
			assert(raid.shots[0].type=="Gauss Defences" and raid.shots[0].x==2 and raid.shots[0].y==3)
		else:
			assert(raid.shield and raid.shots.size()==2)
			assert(raid.shots.all(func(shot):return shot.type=="PWT Defences"))
	print("LOCAL BATTERIES PASS")
	quit()
