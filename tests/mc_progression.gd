extends SceneTree
const Geo = preload("res://geoscape/geo_state.gd")
const Ops = preload("res://basescape/base_ops.gd")
const Research = preload("res://basescape/base_research.gd")
const Production = preload("res://basescape/base_production.gd")
const Lab = "M.C. Lab"
const Reader = "M.C. Reader"
const Disruptor = "M.C. Disruptor"

func study(s, b, topic):
	var project = Research.start(s, b, topic)
	assert(not project.is_empty(), topic)
	Research.set_scientists(s, b, project, 10)
	for i in 160:
		Research.day(s)
		if topic in s.researched: return
	assert(false, topic)

func _initialize():
	var s = Geo.new_campaign()
	s.place_first_base(38,332)
	var b = s.bases[0]
	Ops.ensure(s,b)
	for role in Research.topic(Lab).needs:
		var branch = Geo.new_game()
		Research.finish(branch, role)
		assert(Research.can_start(branch, branch.bases[0], Lab), role)
	assert(not Research.can_start(s,b,Lab))
	assert(not Ops.build(s,b,Lab,1,2).is_empty())
	var debrief = preload("res://geoscape/debrief.gd")
	b.fac.append({"type":"Alien Containment","days":0,"x":0,"y":0})
	var site = {"kind":"defense","id":s.take_id(),"base_id":b.id,"country":"USA","lat":38,"lon":332}
	s.sites.append(site)
	s.apply_result({"site_id":site.id,"outcome":"won","captives":[debrief.captive_name("DEEP_ONE_TERRORIST"),debrief.captive_name("TASOTH_SOLDIER")]})
	assert(b.stores["Deep One Terrorist"] == 1 and b.stores["Tasoth Soldier"] == 1)
	study(s,b,"Deep One Terrorist")
	assert(not b.stores.has("Deep One Terrorist"))
	study(s,b,Lab)
	assert(not Research.can_start(s,b,Reader))
	var raid = site.duplicate()
	raid.id = s.take_id()
	s.sites.append(raid)
	s.apply_result({"site_id":raid.id,"outcome":"won","salvage":{"M.C. Reader":1}})
	assert(Research.can_start(s,b,Reader))
	study(s,b,Reader)
	assert(b.stores[Reader] == 1 and not Research.can_start(s,b,Disruptor))
	study(s,b,"Tasoth Soldier")
	study(s,b,Disruptor)
	study(s,b,"M.C. Generator")
	var early = Geo.new_game()
	Research.finish(early,"Tasoth Squad Leader")
	assert(not Research.can_start(early,early.bases[0],Disruptor))
	Research.finish(early,Reader)
	assert(Research.can_start(early,early.bases[0],Disruptor))
	print("PASS terror interrogations, recovered Reader, both Tasoth branches and Generator")
	b.stores.Zrbite = 3
	b.stores["Aqua Plastics"] = 1
	for item in [Reader,Disruptor]:
		var before = b.stores.get(item,0)
		assert(Production.start(s,b,item) == "")
		Production.set_engineers(s,b,s.manufacture.back(),10)
		for i in 120:
			Production.hour(s)
		assert(b.stores[item] == before + 1)
	assert(b.stores.get("Zrbite",0)==0 and b.stores.get("Aqua Plastics",0)==0)
	var craft = s.crafts[0]
	for item in [Reader, Disruptor]:
		assert(Ops.load_craft(b, craft, item, 1) == 1)
	assert(craft.items[Reader] == 1 and craft.items[Disruptor] == 1)
	print("PASS recovery, manufacture, material deductions and loading the Triton")
	var cash = s.funds
	for i in 36:
		if Ops.can_place(b, Lab, i%6, i/6):
			assert(Ops.build(s,b,Lab,i%6,i/6) == "")
			break
	assert(s.funds == cash - 750000)
	var person = s.soldiers[0]
	var strength = person.stats.psi_strength
	for i in 24:
		assert(Ops.capacity(b,"psi") == 0)
		s.clock.seconds += 86400
		Ops.advance(s,86400)
	assert(Ops.capacity(b,"psi") == 10)
	while s.soldiers.size() < 11: Ops.new_soldier(s,b)
	for i in 10: assert(Ops.toggle_training(s,b,s.soldiers[i]) == "")
	assert(Ops.toggle_training(s,b,s.soldiers[10]) != "")
	s = Geo.from_dict(s.to_dict().duplicate(true))
	b = s.bases[0]
	person = s.soldiers[0]
	assert(person.training and person.stats.psi_skill == 0)
	s.clock.seconds = 31 * 86400
	Ops.advance(s,3600)
	assert(person.stats.psi_skill >= 16 and person.stats.psi_skill <= 24)
	assert(person.stats.psi_strength == strength and s.soldiers[10].stats.psi_skill == 0)
	for skill in [17,50,51,99,100]:
		person.stats.psi_skill = skill
		Ops.train(s)
		assert(person.stats.psi_skill <= 100 and person.psi_gain == person.stats.psi_skill - skill)
		if skill <= 50: assert(person.psi_gain >= 5 and person.psi_gain <= 12)
		elif skill == 51: assert(person.psi_gain >= 1 and person.psi_gain <= 3)
		else: assert(person.stats.psi_skill == 100)
	assert(Ops.toggle_training(s,b,person) == "" and Ops.used(s,b,"psi") == 9)
	print("PASS construction, capacity, save/load, month rollover and skill tiers")
	quit()
