extends SceneTree
const Geo=preload("res://geoscape/geo_state.gd")
const Ops=preload("res://basescape/base_ops.gd")
const AI=preload("res://geoscape/alien_strategy.gd")
func _initialize(): run.call_deferred()
func run():
	var s=Geo.new_campaign(1)
	s.strategy.seed=440
	s.place_first_base(38,332)
	var contacts=0
	var events=[]
	for i in 144*95:
		s.clock.seconds+=600
		s.move(600)
		if s.clock.seconds%3600==0:events=Ops.advance(s,3600)
		else:events=[]
		events.append_array(AI.ocean_tick(s,s.clock.seconds))
		for e in events:
			if e.kind=="contact":
				contacts+=1
				if contacts<8:print(e.title," ",e.message," at ",s.clock.seconds/3600)
		if i%720==0:s=Geo.from_json(s.to_json())
	print("MONTHS ",s.history.size()," contacts ",contacts," balance ",s.funds)
	assert(s.history.size()==3 and contacts>0)
	for m in range(4,26):
		s.clock.seconds=30*86400*m+86400*10
		AI.monthly(s,s.clock.seconds/3600,[])
		for job in s.missions.duplicate():
			if not job.has("region"):continue
			while job.wave<AI.Ocean.WAVES[AI.OBJECTIVES[job.kind]].size():
				AI._launch_wave(s,job)
				AI.navigate(s.usos[-1],3600*1000)
				assert(s.usos[-1].finished)
		s.missions.clear()
		s.usos.clear()
	print("OCEAN SIMULATION PASS")
	quit()
