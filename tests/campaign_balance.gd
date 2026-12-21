extends SceneTree
const State=preload("res://geoscape/geo_state.gd")
const AI=preload("res://geoscape/alien_strategy.gd")
const P=preload("res://geoscape/alien_progression.gd")
func _initialize():
	var count=0
	for difficulty in 5:
		var s=State.new_campaign(difficulty)
		s.place_first_base(38,332)
		s.strategy.seed=3366+difficulty
		for month in 36:
			s.missions.clear()
			s.sites.clear()
			s.clock.seconds=month*31*86400
			AI._orders(s,month,month*31*24,[])
			var retaliation=s.missions.any(func(m):return m.kind==AI.RETALIATION)
			assert(retaliation==(month>=P.RETALIATION[difficulty]))
			assert(s.strategy.get("artifacts",0)<=12)
			for key in P.Tables.DEPLOY:
				var roster=P.roster({"deployment":key,"id":513,"month":month,"depth":1},difficulty,month)
				assert(not roster.is_empty())
				if month>=9:assert(roster.all(func(r):return r.tier==2))
				count+=1
		print("LEVEL ",difficulty," artifacts ",s.strategy.get("artifacts",0))
	print("BALANCE PASS ",count)
	quit()
