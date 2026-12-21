extends SceneTree
func _initialize(): run.call_deferred()
func dock_count(map):
	var count=0
	for mi in map.find_children("*","MeshInstance3D",true,false):
		if mi.has_meta("dock_triton"):count+=1
	return count
func run():
	var gallery=load("res://geoscape/terrain_gallery.tscn").instantiate()
	root.add_child(gallery)
	gallery.select_family(gallery.BANKS.keys().find("XBASES"))
	var ok=gallery.cargo_view.visible and gallery.level==2 and gallery.map.get_node_or_null("Level_0/PoolPhysics")==null
	gallery.select_block(gallery.block.item_count-1)
	var pool=gallery.map.get_node_or_null("Level_0/PoolPhysics")
	print("PEN ",gallery.map.get_map_cols()," x ",gallery.map.get_map_rows()," pool ",pool)
	if not pool:quit(1);return
	ok=ok and gallery.map.get_map_cols()==20 and gallery.map.get_map_rows()==20
	var source=TftdMapNode.build_craft_model(preload("res://basescape/ui_kit.gd").root(),"TRITON")
	if not source:quit(1);return
	var expected=int(source.get_meta("parts"))
	source.free()
	var n=dock_count(gallery.map)
	print("DOCKED ",n," / ",expected)
	ok=ok and n==expected and n>0
	gallery.cam.size=27
	var prev=gallery.cam.transform
	var click=InputEventMouseButton.new()
	click.button_index=MOUSE_BUTTON_LEFT
	click.position=gallery.cam.unproject_position(Vector3(14.5,.104,22.5))
	click.pressed=true
	gallery._unhandled_input(click)
	for j in 6:await process_frame
	var damage=gallery.map.apply_terrain_damage(Vector3i(5,2,0),3,1000)
	for j in 3:await process_frame
	print("PEN DAMAGE ",damage," remaining ",dock_count(gallery.map))
	ok=ok and damage and dock_count(gallery.map)<n and dock_count(gallery.map)>0
	gallery.cargo_view.select(1)
	gallery._compare_cargo(1)
	ok=ok and gallery.level==1 and prev==gallery.cam.transform and gallery.cam.size==27
	ok=ok and gallery.map.get_node_or_null("Level_0/PoolPhysics")==null and dock_count(gallery.map)==0
	print("BASE POOL AND ORIGINAL VIEW ",ok)
	gallery.free()
	quit(0 if ok else 1)
