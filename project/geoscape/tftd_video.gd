extends RefCounted
# Original TFTD ANIMS files are indexed FLC with interleaved unsigned PCM.
# Decode one frame at a time and keep the previous indices for delta frames.
var data:PackedByteArray
var offsets:Array[int]=[]
var pixels:PackedByteArray
var palette:PackedByteArray
var sound:AudioStreamWAV
var width:int
var height:int
var seconds:float

func open(file:String)->bool:
	if not FileAccess.file_exists(file):return false
	var f:=FileAccess.open(file,FileAccess.READ)
	if not f or f.get_length()>33554432:return false
	data=f.get_buffer(f.get_length())
	if data.size()<128 or data.decode_u16(4)!=0xaf12:return false
	width=data.decode_u16(8)
	height=data.decode_u16(10)
	seconds=data.decode_u32(16)/1000.
	if width!=320 or height<1 or height>200 or seconds<.02 or seconds>1.:return false
	pixels.resize(width*height)
	palette.resize(768)
	var pcm:=PackedByteArray()
	var i:=128
	while i+16<=data.size():
		var n:=data.decode_u32(i)
		var kind:=data.decode_u16(i+4)
		if n<1:return false
		if kind==0xaaaa:
			if i+16+n>data.size() or data.decode_u16(i+8)!=22050:return false
			pcm.append_array(data.slice(i+16,i+16+n))
			i+=16
		elif kind==0xf1fa:
			if n<16 or i+n>data.size():return false
			offsets.append(i)
		elif kind!=0xf100:return false
		i+=n
	if offsets.is_empty() or pcm.is_empty():return false
	for j in pcm.size():pcm[j]=pcm[j]^128
	sound=AudioStreamWAV.new()
	sound.format=AudioStreamWAV.FORMAT_8_BITS
	sound.mix_rate=22050
	sound.data=pcm
	return true

func decode(index:int)->bool:
	if index<0 or index>=offsets.size():return false
	var i:=offsets[index]
	var end:=i+data.decode_u32(i)
	var count:=data.decode_u16(i+6)
	i+=16
	for j in count:
		if i+6>end:return false
		var next:=i+data.decode_u32(i)
		var kind:=data.decode_u16(i+4)
		i+=6
		if next<i or next>end:return false
		match kind:
			4:
				if i+2>next:return false
				var dst:=0
				var packets:=data.decode_u16(i)
				i+=2
				for k in packets:
					if i+2>next:return false
					dst+=data[i]*3
					var n:=data[i+1]*3 if data[i+1] else 768
					i+=2
					if i+n>next or dst+n>768:return false
					for l in n:palette[dst+l]=data[i+l]
					i+=n
					dst+=n
			7,15:
				if not unpack(i,next,kind==7):return false
			16:
				# TFTD COPY chunks declare two bytes less than the frame payload.
				if i+pixels.size()>end:return false
				pixels=data.slice(i,i+pixels.size())
			18:pass
			_:return false
		i=next
	return true

func unpack(i:int,end:int,delta:bool)->bool:
	var lines:=height
	if delta:
		if i+2>end:return false
		lines=data.decode_u16(i)
		i+=2
	var y:=0
	while lines>0:
		if y>=height or i>=end:return false
		var packets:=width
		if delta:
			if i+2>end:return false
			packets=data.decode_s16(i)
			i+=2
			if packets<0:
				if (packets&0xc000)==0xc000:y-=packets
				else:pixels[(y+1)*width-1]=packets&255
				continue
		else:i+=1
		var x:=0
		while packets>0 and (delta or x<width):
			if i+int(delta)>=end:return false
			if delta:
				x+=data[i]
				i+=1
			var run:=data.decode_s8(i)
			i+=1
			var step:=2 if delta else 1
			var n:=absi(run)*step
			var repeat_value:=run<0 if delta else run>0
			var consumed:=step if repeat_value else n
			if x+n>width or i+consumed>end:return false
			for j in n:pixels[y*width+x+j]=data[i+(j%step if repeat_value else j)]
			i+=consumed
			x+=n
			packets-=1
		if not delta and x!=width:return false
		y+=1
		lines-=1
	return true

func image()->Image:
	var rgb:=PackedByteArray()
	rgb.resize(pixels.size()*3)
	for i in pixels.size():
		var src:=3*pixels[i]
		for j in 3:rgb[3*i+j]=palette[src+j]
	return Image.create_from_data(width,height,false,Image.FORMAT_RGB8,rgb)
