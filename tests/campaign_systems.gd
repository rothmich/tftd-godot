extends SceneTree
const State=preload("res://geoscape/geo_state.gd")
const Ops=preload("res://basescape/base_ops.gd")
const Research=preload("res://basescape/base_research.gd")
var failures=0
func check(ok,msg):
	if not ok: failures+=1
	print("PASS " if ok else "FAIL ",msg)
func _initialize(): run.call_deferred()
func run():
	var state=State.new_game(3)
	var base=state.bases[0]
	Ops.ensure(state,base)
	var r=Research.start(state,base,"Gauss Technology")
	Research.set_scientists(state,base,r,500)
	check(r.scientists==10,"lab capacity")
	r.left=1
	Research.plan(state,base,"Medi-Kit")
	Research.day(state)
	check("Gauss Pistol" in Research.available(state,base),"research tree")
	check(state.research.size()==1 and state.research[0].scientists==10 and base.queue.is_empty(),"queue")
	var copy=State.from_json(state.to_json())
	check(copy.difficulty==3 and copy.research_points==state.research_points and copy.score==state.score,"persistence")
	state.clock.seconds=31*86400
	var f=state.funds
	Ops.advance(state,3600)
	check(state.history.size()==1 and state.funds==f+state.history[0].net and state.settle_month().is_empty(),"monthly ledger")
	var craft=state.crafts[0]
	craft.target={"id":state.sites[0].id}
	var mission=state.mission_for(craft)
	check(mission.difficulty==3,"mission difficulty")
	state.apply_result({"craft_id":craft.id,"site_id":state.sites[0].id,"lost_ids":[state.soldiers[2].id],"outcome":"won","salvage":{"Aquatoid Corpse":1,"Sonic-Blasta Rifle":1}})
	check(state.soldiers[2].dead and not state.soldiers[0].dead and "Aquatoid Corpse" in Research.available(state,base),"casualty identity and salvage")
	var map=TftdMapNode.new()
	root.add_child(map)
	map.load_map_block(preload("res://basescape/ui_kit.gd").root(),PackedStringArray(["BLANKS","SAND","WEEDS","CORAL","ROCKS"]),"CORAL00",1)
	var zero=map.create_unit("AQUA",Vector3i.ZERO,0)
	var tu=zero.get_max_tu()
	var acc=zero.get_firing_accuracy()
	var armor=zero.get_armor()
	var reactions=zero.get_reactions()
	zero.free()
	for level in 5:
		map.set_meta("alien_difficulty",level)
		var u=map.create_unit("AQUA",Vector3i.ZERO,0)
		var k=[0,1,2,4,6][level]
		var m=[40,70,100,110,120][level]
		check(u.get_max_tu()==tu+tu*8*k/100 and u.get_firing_accuracy()==(acc+acc*6*k/100)*m/100 and u.get_armor()==armor*m/100 and u.get_reactions()==reactions+reactions*6*k/100,[level,u.get_max_tu(),u.get_firing_accuracy(),u.get_armor()])
		u.free()
	await process_frame
	map.free()
	print("FAILURES ",failures)
	quit(failures)
