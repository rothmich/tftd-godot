extends SceneTree
const State=preload("res://geoscape/geo_state.gd")
const Ops=preload("res://basescape/base_ops.gd")
func _initialize():
	var s=State.new_campaign()
	s.place_first_base(38,332)
	var b=s.bases[0]
	var c=s.crafts[0]
	var p=s.soldiers[0]
	var q=s.soldiers[1]
	var old=p.stats.firing
	var d={"id":s.take_id(),"kind":"defense","base_id":b.id,"country":"USA","lat":38,"lon":332}
	s.sites.append(d)
	s.apply_result({"site_id":d.id,"outcome":"won","lost_ids":[],"service":{
		str(p.id):{"kills":3,"firing":12,"injury":8},str(q.id):{"throwing":5}}})
	print(s.service_news," ",p)
	assert(p.kills==3 and p.missions==1 and p.rank=="Ensign" and p.stats.firing>=old+2)
	assert(p.craft==-1 and p.recovery_days>=4 and p.recovery_days<=12 and q.rank=="Seaman")
	assert(s.defenders(b.id).size()==7 and Ops.toggle_crew(s,c,p)!="")
	s=State.from_json(s.to_json())
	p=s.soldiers[0]
	var days=p.recovery_days
	for i in days:
		s.clock.seconds+=86400
		Ops.advance(s,86400)
	assert(p.recovery_days==0 and Ops.toggle_crew(s,s.crafts[0],p)=="")
	print("CAREER PASS")
	quit()
