extends SceneTree
const State=preload("res://geoscape/geo_state.gd")
const A=preload("res://geoscape/alien_strategy.gd")
const Ops=preload("res://basescape/base_ops.gd")
var failures:=0
func check(ok,desc):
	if not ok: failures+=1
	print("PASS " if ok else "FAIL ",desc)
func clean():
	var s=State.new_game()
	s.usos.clear()
	s.missions.clear()
	s.sites.clear()
	s.strategy.next=999999
	s.strategy.seed=1234
	return s
func advance(s,hours):
	var events=[]
	for h in hours:
		s.clock.seconds+=3600
		s.move(3600)
		events.append_array(Ops.advance(s,3600))
	return events
func _initialize(): run.call_deferred()
func run():
	var s=clean()
	var b=s.bases[0]
	Ops.ensure(s,b)
	b.fac.append({"type":"Transmission Resolver","days":0,"x":0,"y":0})
	var m=A.plan(s,A.RAID,"EU Syndicate",13)
	var events=advance(s,1)
	check(events.any(func(e):return e.kind=="contact") and s.usos.front().detected,"sonar detection and alert")
	advance(s,12)
	check(s.usos.is_empty() and m.next==33,"first wave leaves and schedules second")
	var restored=State.from_json(s.to_json())
	advance(s,8)
	advance(restored,8)
	check(s.usos==restored.usos and s.usos.front().final,"next wave survives save/load")
	s.apply_interception({"uso_id":s.usos[0].id,"result":"destroyed","score":120})
	advance(s,12)
	advance(restored,12)
	check(s.missions.is_empty() and s.strategy.countries["EU Syndicate"].alien==10 and restored.strategy.countries["EU Syndicate"].alien==60,"interception prevents final raid")
	s=clean()
	A.plan(s,A.TERROR,"USA",13)
	advance(s,33)
	check(s.sites.size()==1 and s.sites[0].kind=="terror","surface attack creates tactical site")
	var lost=State.from_json(s.to_json())
	var edge=State.from_json(s.to_json())
	var transport=edge.crafts[0]
	edge.sites[0].expires=edge.clock.seconds+3600
	transport.lat=edge.sites[0].lat
	transport.lon=edge.sites[0].lon
	edge.send_craft(transport.id,"site",edge.sites[0].id)
	advance(edge,1)
	check(transport.status=="there" and not edge.sites.is_empty(),"arrival at deadline permits dispatch")
	advance(edge,1)
	check(transport.status=="back" and edge.sites.is_empty(),"waiting cannot prevent expiry")
	var tr=s.crafts[0]
	s.send_craft(tr.id,"site",s.sites[0].id)
	advance(s,5)
	var mission=s.mission_for(tr)
	check(tr.status=="there" and mission.depth==0 and mission.terrain in ["PORT","ISLAND"],"transport reaches surface attack")
	var result={"craft_id":tr.id,"site_id":s.sites[0].id,"outcome":"won"}
	s.apply_result(result)
	s.apply_result(result)
	advance(lost,36)
	check(s.strategy.countries.USA.xcom==180 and lost.strategy.countries.USA.alien==220 and lost.sites.is_empty(),"defended and ignored attacks differ, no double credit")
	s=clean()
	A.plan(s,A.COLONY,"Alaska",13)
	advance(s,33+120)
	check(s.sites.front().kind=="colony" and s.usos.front().type=="Fleet Supply Cruiser","colony attracts supply traffic")
	s.apply_result({"craft_id":s.crafts[0].id,"site_id":s.sites[0].id,"outcome":"won"})
	check(s.usos.is_empty() and s.missions.is_empty() and s.sites.is_empty(),"destroying colony stops supply")
	s=clean()
	A.plan(s,A.PACT,"USA",13)
	advance(s,53)
	check(s.strategy.countries.USA.pending,"infiltration pending at month end")
	A.activity(s,"Alaska",400)
	A.activity(s,"Free China",400,true)
	var income=s.contribution()
	var cash=s.funds
	s.clock.seconds=31*86400
	events=Ops.advance(s,3600)
	var row=s.history.back()
	check(row.period=="Jan 2040" and row.income==income and s.funds==cash+row.net and row.next_income==s.contribution() and s.settle_month().is_empty(),"monthly cash flow and single settlement")
	check(row.countries.USA.pact and row.countries.USA.funds==0 and row.countries.Alaska.delta>0 and row.countries["Free China"].delta<0,"pact, increase, reduction")
	check(A.totals(s).rating==0 and State.from_json(s.to_json()).history==s.history,"monthly reset and report persistence")
	s=State.new_game(4)
	var data=s.to_dict()
	data.erase("strategy")
	for u in data.usos:
		for key in ["country","deadline","detected","final"]:u.erase(key)
	data.missions[0]={"id":data.missions[0].id,"stage":0}
	s=State.from_dict(data)
	check(s.usos.front().detected and s.strategy.countries.size()==16,"legacy save migration")
	advance(s,90*24)
	check(s.history.size()==2 and s.strategy.serial>20 and s.missions.size()<10,"90 days at Superhuman")
	print("FAILURES ",failures)
	quit(failures)
