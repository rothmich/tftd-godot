extends SceneTree
const State = preload("res://geoscape/geo_state.gd")
const AI = preload("res://geoscape/alien_strategy.gd")
const Ops = preload("res://basescape/base_ops.gd")
const Fight = preload("res://interception/fight.gd")

func _initialize():
	run.call_deferred()

func run():
	var s = State.new_campaign()
	s.place_first_base(38,332)
	var b = s.bases[0]
	var mission = AI.plan(s,AI.RAID,"USA",0)
	AI.launch(s,mission,0)
	var u = s.usos.back()
	u.lat=b.lat
	u.lon=b.lon
	u.race="LOBSTERMAN"
	var original=u.type
	var events=[]
	for step in 100:
		AI.check_contact(s,u,mission,step,events)
		if u.detected:break
	assert(events.size()==1 and not u.decoded)
	var msg=events[0].message
	assert(not original in msg and not mission.kind in msg and not "Lobster" in msg)
	assert(Fight.new(s.interception_for(u.id,[])).uso.contact_name=="USO")
	assert(s.interception_for(u.id,[]).uso.type==original)
	b.fac.append({"type":"Transmission Resolver","days":1,"x":1,"y":1})
	AI.check_contact(s,u,mission,101,events)
	assert(events.size()==1)
	b.fac.back().days=0
	u.lat=-40
	AI.check_contact(s,u,mission,102,events)
	assert(events.size()==1)
	u.lat=b.lat
	AI.check_contact(s,u,mission,103,events)
	AI.check_contact(s,u,mission,104,events)
	assert(events.size()==2 and original in events[1].message and "Lobsterman" in events[1].message and mission.kind in events[1].message)
	assert(State.from_json(s.to_json()).usos.back().decoded)
	assert(Fight.new(s.interception_for(u.id,[])).uso.contact_name==original)
	print("SONAR PASS")
	Engine.set_meta("tftd_geo_state",s)
	var geo=load("res://geoscape/geoscape.tscn").instantiate()
	root.add_child(geo)
	await process_frame
	geo._on_panel("speed5")
	geo.news(events)
	assert(s.clock.paused and geo._dialog._buttons[1].label=="OK - 5 secs")
	geo._on_dialog("c0")
	assert(s.clock.paused and s.clock.speed==5)
	geo._on_dialog("c1")
	assert(not s.clock.paused and s.clock.speed==0 and geo._panel.is_lit("speed0"))
	assert(geo._run_clock(1)==5)
	b.transfers.append({"kind":"item","count":2,"what":"Dart Clip","hours":1})
	geo._on_panel("speed4")
	s.clock.seconds+=3600
	geo.news(Ops.advance(s,3600))
	assert(geo._dialog.visible and geo._dialog._buttons[1].label=="OK - 5 secs")
	geo._on_dialog("c1")
	assert(s.clock.speed==0)
	print("FIVE SECOND PASS")
	geo.queue_free()
	Engine.remove_meta("tftd_geo_state")
	Engine.remove_meta("tftd_geo_news")
	await process_frame
	quit()
