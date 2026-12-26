extends SceneTree
func _initialize():
	for name in ["GAMEOVER","OUTRO"]:
		var video=preload("res://geoscape/tftd_video.gd").new()
		var dir:String=preload("res://scripts/game_data.gd").root()
		assert(video.open(dir.path_join("ANIMS/"+name+".VID")),dir)
		for i in video.offsets.size():
			assert(video.decode(i),str([name,i]))
			if i==60:print(name," frame 60 ",video.image().get_data().hex_encode().sha256_text())
		print("PASS ",name," ",video.offsets.size()," frames, ",video.sound.get_length()," seconds")
	quit()
