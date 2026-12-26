extends SceneTree
const State=preload("res://geoscape/geo_state.gd")
const Ops=preload("res://basescape/base_ops.gd")
const R=preload("res://basescape/base_research.gd")
const P=preload("res://basescape/base_production.gd")
func _initialize():
	var s=State.new_campaign(2)
	s.place_first_base(38,332)
	var b=s.bases[0]
	# Fixtures stand in for recovered cargo, prisoners, hiring and a sold interceptor.
	s.crafts.pop_back()
	b.scientists=50
	b.engineers=10
	for name in ["Aquatoid Soldier","Gill Man Commander","Lobster Man Commander","Deep One Corpse","Deep One Terrorist","Alien Sub Construction","Magnetic Navigation","Ion-Beam Accelerators","Aqua Plastics","Zrbite"]:
		b.stores[name]=200
	var rng=RandomNumberGenerator.new()
	rng.seed=4893
	for name in ["Aquatoid Soldier","Alien Origins","Gill Man Commander","The Ultimate Threat","Lobster Man Commander","T'leth, the Alien's City","Deep One Corpse","Aqua Plastics","Plastic Aqua Armour","Ion-Beam Accelerators","Deep One Terrorist","Ion Armour","Magnetic Navigation","Magnetic Ion Armour","Transmission Resolver","Zrbite","Alien Sub Construction","New Fighter Flying Sub","New Fighter-Transporter","The Latest Flying Sub"]:
		if R.known(s,name):continue
		assert(R.can_start(s,b,name),name)
		var r=R.start(s,b,name,rng)
		R.set_scientists(s,b,r,50)
		for i in 50:
			R.day(s,rng)
			if R.known(s,name):break
		assert(R.known(s,name),name)
	s=State.from_json(s.to_json())
	b=s.bases[0]
	var why=P.start(s,b,"Leviathan")
	assert(why=="",why)
	P.set_engineers(s,b,s.manufacture.back(),10)
	for i in 3400:P.hour(s)
	var c=s.crafts.back()
	assert(c.type=="LEVIATH")
	for u in s.soldiers:u.craft=c.id
	for i in 200:Ops.service(s,(i+1)*1800)
	assert(s.final_ready(c),str(c))
	var mission=s.start_final(c)
	assert(mission.deployment=="TLETH_P1" and mission.crew.size()==8)
	s.apply_result({"craft_id":c.id,"site_id":mission.site_id,"outcome":"won","deployment":"TLETH_P3","lost_ids":[]})
	assert(State.from_json(s.to_json()).strategy.ending=="victory")
	print("PASS research, manufacture, refuelling, T'leth launch and victory")
	quit()
