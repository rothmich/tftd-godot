extends SceneTree
const Ops=preload("res://basescape/base_ops.gd")
const State=preload("res://geoscape/geo_state.gd")
func _initialize(): run.call_deferred()
func run():
	change_scene_to_file("res://geoscape/main_menu.tscn")
	for j in 5:await process_frame
	current_scene._new_game()
	current_scene._begin_game(2)
	for j in 6:await process_frame
	var geo=current_scene
	var s=geo.state
	assert(geo.picking and s.clock.paused and s.strategy.placing)
	print("Site check ",geo.site_refused(38.,332.))
	geo.pick_site(38.,332.)
	geo.confirm_new_base()
	for j in 6:await process_frame
	print("Base ",current_scene.name," pages ",current_scene.stack.size())
	assert(s.bases.size()==1 and s.bases[0].unnamed and s.funds==6000000)
	current_scene.stack.back().text="Meridian"
	current_scene.stack.back()._ok()
	assert(s.bases[0].name=="Meridian")
	var c=s.crafts[1]
	var b=s.bases[0]
	c.damage=2
	c.fuel=700
	c.weapons[0].ammo=4
	c.weapons[1].ammo=170
	for half in range(1,14):
		Ops.service(s,half*1800)
		if half==2:assert(c.damage==1 and not Ops.ready(c))
	print("Service ",c," ajax ",b.stores.get("Ajax Torpedoes"))
	assert(Ops.ready(c) and c.fuel==800 and c.weapons[0].ammo==6 and c.weapons[1].ammo==200)
	assert(b.stores.get("Ajax Torpedoes")==23 and not b.stores.has("Gas Cannon Rounds (x50)"))
	print("NEW GAME AND SERVICE PASS")
	quit()
