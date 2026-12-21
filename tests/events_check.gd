extends SceneTree
const State=preload("res://geoscape/geo_state.gd")
const Strategy=preload("res://geoscape/alien_strategy.gd")
const Ops=preload("res://basescape/base_ops.gd")
const Research=preload("res://basescape/base_research.gd")
const GeoScene=preload("res://geoscape/geoscape.gd")
const Desk=preload("res://geoscape/campaign_desk.gd")
const Battle=preload("res://scripts/battle_controller.gd")
var failures:=0
func check(value,label):
	if not value:
		print("FAIL ",label)
		failures+=1
func _initialize():
	var s=State.new_game(4)
	s.strategy.seed=1234
	var b=s.bases[0]
	Ops.ensure(s,b)
	b.fac.append({"type":"Alien Containment","days":0,"x":5,"y":5})
	s.apply_result({"craft_id":s.crafts[0].id,"site_id":s.sites[0].id,"outcome":"won","captives":["Aquatoid Soldier"]})
	check(s.recovery.has("Aquatoid Soldier") and Research.can_start(s,b,"Aquatoid Soldier"),"interrogation")
	# Older saves can lack depth for surface sites.
	var port={"kind":"terror","terrain":"PORT","race":"GILLMAN","id":53}
	var original=Strategy.Progress.roster(port,4,0)
	port.depth=0
	check(original==Strategy.Progress.roster(port,4,0),"legacy surface roster")
	var events=[]
	var kinds={}
	for month in range(1,37):
		var h=24*(int(month*365.25/12)+14)
		var first=s.missions.size()
		Strategy.monthly(s,h,events)
		var count=s.missions.size()
		Strategy.monthly(s,h,events)
		check(count==s.missions.size() and count>first,"once per month")
		for mission in s.missions.slice(first):
			var k=mission.kind
			kinds[k]=1
			if k==Strategy.ARTIFACT:check(month>=6,"early artifact")
			if k==Strategy.SHIPPING:check(month>=3,"early shipping")
			if k==Strategy.RETALIATION:check(month>=8,"early retaliation")
	check(s.strategy.artifacts<=12,"artifact limit")
	for kind in [Strategy.ARTIFACT,Strategy.SHIPPING,Strategy.TERROR,Strategy.RETALIATION]:
		check(kinds.has(kind),kind)
	var m=Strategy.plan(s,Strategy.RETALIATION,"USA",1000)
	m.base_id=b.id
	Strategy.launch(s,m,1000)
	Strategy.complete(s,s.usos.back(),m,1012,events)
	var site=s.sites.back()
	check(site.kind=="defense" and site.base_id==b.id and not events.is_empty(),"base contact")
	s.apply_result({"site_id":site.id,"outcome":"won"})
	check(not s.sites.has(site),"defense resolved")
	print("Campaign event failures ",failures)
	quit(failures)
