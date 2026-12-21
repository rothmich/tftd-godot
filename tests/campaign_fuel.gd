extends SceneTree
const State=preload("res://geoscape/geo_state.gd")
const Ops=preload("res://basescape/base_ops.gd")
func _initialize(): run.call_deferred()
func run():
	for model in ["MANTA","HAMMER","LEVIATH"]:
		var s=State.new_campaign()
		s.place_first_base(38,332)
		var b=s.bases[0]
		s.crafts.clear()
		Ops._arrive(s,b,{"kind":"craft","what":model,"count":1,"quiet":true})
		var c=s.crafts[0]
		assert(c.fuel==0 and not Ops.ready(c))
		var notices=Ops.service(s,1800)
		assert(notices.size()==1 and c.shortage=="Zrbite" and c.fuel==0)
		b.stores.Zrbite=2
		for j in 3:Ops.service(s,(j+2)*1800)
		assert(c.fuel==10 and not b.stores.has("Zrbite") and not Ops.ready(c))
		s=State.from_json(s.to_json())
		b=s.bases[0]
		c=s.crafts[0]
		var needed=int(State.CRAFT_TYPES[model].fuel)/5
		b.stores.Zrbite=needed-2
		for j in 14:Ops.service(s,(j+5)*1800)
		assert(c.fuel==State.CRAFT_TYPES[model].fuel and Ops.ready(c) and not b.stores.has("Zrbite"))
		c.status="there"
		s.move(599)
		assert(c.fuel==State.CRAFT_TYPES[model].fuel)
		s.move(1)
		assert(c.fuel==State.CRAFT_TYPES[model].fuel-1)
		c.fuel=2
		c.lon+=15
		s.move(600)
		assert(c.status in ["back","home"])
		print(model," full tank ",needed," Zrbite, reserve ",c.status)
	var s=State.new_campaign()
	s.place_first_base(38,332)
	var b=s.bases[0]
	var c=s.crafts[1]
	c.status="there"
	s.move(600)
	assert(c.fuel==776)
	c.status="home"
	Ops.fit(b,c,1,"D.U.P. Head Launcher")
	assert(c.weapons[1].ammo==0 and b.stores["Gas Cannon Rounds (x50)"]==5)
	for j in 8:Ops.service(s,(j+1)*1800)
	assert(c.weapons[1].ammo==3 and b.stores["D.U.P. Head Torpedoes"]==7)
	assert(Ops.ready(c) and c.fuel==800 and not b.stores.has("Zrbite"))
	print("FUEL AND FITTING PASS")
	quit()
