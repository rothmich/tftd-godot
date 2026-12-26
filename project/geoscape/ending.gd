extends CanvasLayer
signal finished
var video:RefCounted
var player:AudioStreamPlayer
var video_index:=0
var video_clock:=0.

var folder:String
var prefix:String
var last:int
var frame:=0
var picture:=TextureRect.new()
var caption:=Label.new()
var timer:=Timer.new()
var captions:Dictionary={}
var key:String

# The installed FLOP_INT files are 8-bit IFF PBM, with a CMAP and ByteRun1 BODY.
static func slide(path:String)->Image:
	if not FileAccess.file_exists(path):return null
	var f=FileAccess.open(path,FileAccess.READ)
	if not f:return null
	f.big_endian=true
	if f.get_buffer(4).get_string_from_ascii()!="FORM":return null
	f.seek(8)
	if f.get_buffer(4).get_string_from_ascii()!="PBM ":return null
	var palette=PackedByteArray()
	var data=PackedByteArray()
	var packed=false
	while f.get_position()+8<=f.get_length():
		var chunk=f.get_buffer(4).get_string_from_ascii()
		var n=f.get_32()
		var end=f.get_position()+n
		if end>f.get_length():return null
		match chunk:
			"BMHD":
				if n<20 or f.get_16()!=320 or f.get_16()!=200:return null
				f.seek(end-n+10)
				packed=f.get_8()==1
			"CMAP":palette=f.get_buffer(n)
			"BODY":data=f.get_buffer(n)
		f.seek(end+n%2)
	if palette.size()<768:return null
	var rgb=PackedByteArray()
	rgb.resize(192000)
	var source=0
	var dest=0
	while source<data.size() and dest<rgb.size():
		var tag=0
		if packed:
			tag=data[source]
			source+=1
		if tag==128:continue
		var count=tag+1 if tag<128 else 257-tag
		if dest+3*count>rgb.size():return null
		for j in count:
			if source>=data.size():return null
			var index=3*data[source]
			for c in 3:rgb[dest+c]=palette[index+c]
			dest+=3
			if tag<128:source+=1
		if tag>128:source+=1
	if dest!=rgb.size():return null
	return Image.create_from_data(320,200,false,Image.FORMAT_RGB8,rgb)

func start(root:String,won:bool,prefer_video:=true):
	layer=105
	folder=root.path_join("FLOP_INT")
	prefix="OUT" if won else "GAO"
	last=12 if won else 5
	key="STR_OUTRO_" if won else "STR_GAMEOVER_"
	var language="C:/Program Files/OpenXcom/standard/xcom2/Language/en-US.yml"
	if FileAccess.file_exists(language):
		for line in FileAccess.get_file_as_string(language).split("\n"):
			var text=line.strip_edges()
			if text.begins_with(key):
				captions[text.get_slice(":",0)]=text.substr(text.find(":")+1).strip_edges().trim_prefix('"').trim_suffix('"').replace("{NEWLINE}","\n")
	var back=ColorRect.new()
	back.color=Color.BLACK
	add_child(back)
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.add_child(picture)
	picture.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	picture.anchor_bottom=0.78
	picture.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	back.add_child(caption)
	caption.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	caption.anchor_top=0.79
	caption.anchor_left=0.08
	caption.anchor_right=0.92
	caption.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	caption.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	caption.add_theme_font_size_override("font_size",20)
	add_child(timer)
	timer.timeout.connect(advance)
	video=preload("res://geoscape/tftd_video.gd").new()
	if prefer_video and video.open(root.path_join("ANIMS/"+("OUTRO.VID" if won else "GAMEOVER.VID"))) and video.decode(0):
		picture.anchor_bottom=1.
		picture.texture=ImageTexture.create_from_image(video.image())
		player=AudioStreamPlayer.new()
		player.stream=video.sound
		add_child(player)
		player.play()
		return
	video=null
	advance()

func _process(delta:float):
	if video==null:return
	video_clock+=delta
	var next:=int(video_clock/video.seconds)
	if next>=video.offsets.size():
		advance()
		return
	if next<=video_index:return
	while video_index<next:
		video_index+=1
		if not video.decode(video_index):
			video=null
			player.stop()
			picture.anchor_bottom=.78
			advance()
			return
	picture.texture.update(video.image())

func _input(e):
	if e is InputEventKey and e.pressed and not e.echo:
		get_viewport().set_input_as_handled()
		if e.keycode==KEY_ESCAPE:frame=last
		if e.keycode in [KEY_ESCAPE,KEY_SPACE,KEY_ENTER]:advance()
	elif e is InputEventMouseButton and e.pressed:
		get_viewport().set_input_as_handled()
		if e.button_index==MOUSE_BUTTON_LEFT:advance()

func advance():
	if video!=null:
		video=null
		player.stop()
		frame=last
	while frame<last:
		frame+=1
		var img=slide(folder.path_join("%s%02d.LBM"%[prefix,frame]))
		if not img:continue
		picture.texture=ImageTexture.create_from_image(img)
		caption.text=captions.get(key+str(frame),"T’leth destroyed" if prefix=="OUT" else "Project terminated")
		timer.start(10)
		return
	timer.stop()
	finished.emit()
	queue_free()
