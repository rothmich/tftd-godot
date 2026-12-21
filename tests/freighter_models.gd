extends SceneTree
func _initialize(): run.call_deferred()
func model_count(map):
	var n:=0
	for mesh in map.find_children("*","MeshInstance3D",true,false):
		if mesh.has_meta("tile"): n+=1
	return n
func run():
	var g=load("res://geoscape/terrain_gallery.tscn").instantiate()
	root.add_child(g)
	g.select_family(g.BANKS.keys().find("CARGO"))
	g.step(1)
	g.cam.size=19
	g.cam.position+=Vector3(1,0,7)
	var pos=g.cam.transform
	var n=model_count(g.map)
	g.cargo_view.select(1)
	g._compare_cargo(1)
	var orig=model_count(g.map)
	var fixed=pos==g.cam.transform and g.cam.size==19 and g.level==1
	g.cargo_view.select(0)
	g._compare_cargo(0)
	var again=model_count(g.map)
	var ok=n>0 and orig==0 and again==n and fixed and pos==g.cam.transform and g.cam.size==19 and g.level==1
	print("CARGO MODELS ",n," ORIGINAL ",orig," RESTORED ",again," CAMERA ",fixed)
	for k in ["XBASES"]:
		g.select_family(g.BANKS.keys().find(k))
		ok=ok and not g.cargo_view.visible and model_count(g.map)==0
		print(k," ",model_count(g.map))
		await process_frame
	for k in ["LINERT","LINERB"]:
		g.select_family(g.BANKS.keys().find(k))
		var count=model_count(g.map)
		var where=g.cam.transform
		g.cargo_view.select(1)
		g._compare_cargo(1)
		var before=model_count(g.map)
		g.cargo_view.select(0)
		g._compare_cargo(0)
		print(k," ",count," original ",before," restored ",model_count(g.map))
		ok=ok and g.cargo_view.visible and count>0 and before==0 and model_count(g.map)==count and where==g.cam.transform
	var camera=load("res://scripts/tactical_camera.gd").new()
	for size in [Vector2(1280,720),Vector2(1920,1080)]:
		ok=ok and camera._edge_direction(Vector2(size.x/2,size.y-1),size,size.y*.03)==Vector2.DOWN
		ok=ok and camera._edge_direction(size/2,size,size.y*.03)==Vector2.ZERO
	camera.free()
	g.free()
	print("FREIGHTER TEST ",ok)
	quit(0 if ok else 1)
