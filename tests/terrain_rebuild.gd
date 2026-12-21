extends SceneTree

func _initialize():
	run.call_deferred()

func run():
	for sub in ["UFO01","UFO05","UFO08"]:
		var m=TftdMapNode.new()
		root.add_child(m)
		m.set_alien_sub(sub)
		m.load_battlefield(preload("res://basescape/ui_kit.gd").root(),PackedStringArray(preload("res://geoscape/terrain_gallery.gd").BANKS["PLANE"]),"PLANE",413+sub.to_int(),5,5,1)
		m.spawn_battlefield_units(8)
		var parts={}
		for z in m.get_level_count():
			for y in m.get_map_rows():
				for x in m.get_map_cols():
					for part in m.get_tile_part_names(Vector3i(x,y,z)):
						if part.begins_with("PLANE_"):parts[part]=true
		print("Aircraft ",sub," rows ",m.get_map_rows()," USO ",m.get_uso_origin()," units ",m.get_units().size()," parts ",parts.size())
		if m.get_units().size()<8 or m.get_uso_origin().x<0 or parts.size()<24:
			quit(1)
			return
		await process_frame
		await process_frame
		m.queue_free()
		await process_frame
	print("Aircraft layout tests passed")
	quit()
