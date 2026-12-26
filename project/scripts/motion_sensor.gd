extends Control
# All decks share one plane. Blips reveal movement only, never identity.
var blips: Dictionary
var facing: int
var elapsed := 0.0

func _ready():
	custom_minimum_size = Vector2(380,410)

func _process(delta):
	elapsed += delta
	queue_redraw()

func _draw():
	var c := Vector2(size.x/2, (size.y-30)/2)
	var pitch := minf(size.x,size.y-30)/19.
	var half := pitch*9.5
	draw_rect(Rect2(Vector2.ZERO,size),Color("03191e"))
	for i in 20:
		var offset := pitch*(i-9.5)
		draw_line(c+Vector2(offset,-half),c+Vector2(offset,half),Color("103a40"))
		draw_line(c+Vector2(-half,offset),c+Vector2(half,offset),Color("103a40"))
	for i in [3,6,9]:
		draw_arc(c,i*pitch,0,TAU,96,Color("216163"),1.,true)
	for tile in blips:
		var p := c+Vector2(tile)*pitch
		var r: float = pitch*(.10+.051*blips[tile])
		draw_circle(p,r*1.46,Color(.31,1.,.74,.2+.14*sin(elapsed*6)))
		draw_circle(p,r,Color("81ffc3"))
	var dir := Vector2.UP.rotated(facing*PI/4)
	var edge := dir.orthogonal()*.35
	draw_colored_polygon(PackedVector2Array([c+dir*pitch*.68,c+(edge-dir*.34)*pitch,c+(-edge-dir*.34)*pitch]),Color("ffcb68"))
	draw_string(ThemeDB.fallback_font,Vector2(0,size.y-9),"MOTION    /    ALL DECKS",HORIZONTAL_ALIGNMENT_CENTER,size.x,14,Color("86c7ca"))
