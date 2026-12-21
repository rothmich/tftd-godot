extends SceneTree
const Light = preload("res://scripts/map_lighting.gd")
var fails:=0
func _initialize(): run.call_deferred()
func check(ok, msg):
	if not ok: fails+=1
	print("PASS " if ok else "FAIL ",msg)
func run():
	var g=load("res://geoscape/terrain_gallery.tscn").instantiate()
	root.add_child(g)
	for key in ["PORT","ISLAND","CARGO","LINERT","LINERB","PIPES"]:
		g.select_family(g.BANKS.keys().find(key))
		var scene=g.map.get_parent()
		var env=scene.get_node("WorldEnvironment").environment
		var sun=scene.get_node("DirectionalLight3D")
		var fill=scene.get_node("FrontLight")
		if key=="PIPES":
			check(env.volumetric_fog_enabled and env.ambient_light_color.b>env.ambient_light_color.r and sun.light_color.b>sun.light_color.r,"water after dry maps")
			continue
		check(not env.volumetric_fog_enabled and sun.light_color.r>sun.light_color.b and sun.shadow_enabled and fill.visible,key+" gallery")
		Light.apply(scene,true,0.0)
		check(not env.volumetric_fog_enabled and sun.visible and sun.light_energy>1.0,key+" day")
		Light.apply(scene,true,0.5)
		check(not env.volumetric_fog_enabled and sun.light_energy<1.0 and sun.visible,key+" twilight")
		Light.apply(scene,true,1.0)
		check(not env.volumetric_fog_enabled and not sun.visible and not fill.visible and env.ambient_light_energy<0.2,key+" night")
		Light.apply(scene,false,0.0)
		check(env.volumetric_fog_enabled and is_equal_approx(env.volumetric_fog_density,.035) and sun.visible,key+" returns to water")
		await process_frame
	g.free()
	print("FAILURES ",fails)
	quit(fails)
