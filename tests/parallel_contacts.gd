extends SceneTree
func _initialize():run.call_deferred()
func run():
	var state=preload("res://geoscape/geo_state.gd").new_campaign(1)
	state.place_first_base(38,332)
	var orders=[]
	for i in 2:
		var craft=state.crafts[i+1]
		craft.stance="standard"
		var sub={"id":state.take_id(),"type":"Survey Ship","depth":2,"damage":0,"hits":[],"country":"USA","lat":38,"lon":332}
		state.usos.append(sub)
		craft.status="there"
		craft.target={"kind":"uso","id":sub.id}
		orders.append(state.interception_for(sub.id,[craft]))
	Engine.set_meta("tftd_geo_state",state)
	Engine.set_meta("tftd_contact_orders",orders)
	var screen=load("res://interception/contacts.tscn").instantiate()
	root.add_child(screen)
	for i in 12:await process_frame
	assert(screen.panels.size()==2)
	var ids=screen.panels.keys()
	var first=screen.panels[ids[0]].get_child(0).get_child(0)
	var second=screen.panels[ids[1]].get_child(0).get_child(0)
	assert(first.fight.steps>0 and second.fight.steps>0)
	screen.select(ids[1])
	assert(not screen.panels[ids[0]].visible and screen.panels[ids[1]].visible)
	first._close()
	assert(screen.panels.size()==1 and state.crafts[1].status=="back" and state.crafts[2].status=="there")
	print("PASS simultaneous encounters, independent clocks, selection and craft ownership")
	screen.queue_free()
	await process_frame
	Engine.remove_meta("tftd_geo_state")
	quit()
