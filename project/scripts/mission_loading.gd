extends CanvasLayer
## Map generation is synchronous. Present each completed stage before the next
## blocking operation, including when replacing a paused tactical save.
const MODELS := [
	["TDXCOM_0", "Aquanaut", "X-COM   /   Diving suit"],
	["TDXCOM_2F", "Aquanaut", "X-COM   /   Ion armour"],
	["TANK01", "Coelacanth", "X-COM   /   Gas cannon"],
	["GILLMAN", "Gill Man", "Alien forces   /   Infantry"],
	["LOBSTER", "Lobster Man", "Alien forces   /   Infantry"],
	["AQUA", "Aquatoid", "Alien forces   /   Infantry"],
	["TASOTHS", "Tasoth", "Alien forces   /   Infantry"],
	["HALLUCIN", "Hallucinoid", "Alien forces   /   Terror unit"],
	["TENTAC", "Tentaculat", "Alien forces   /   Terror unit"],
	["XARQUID", "Xarquid", "Alien forces   /   Terror unit"]
]
static var bag: Array = []
static var last := -1
static var rng := RandomNumberGenerator.new()

static func next_model() -> Array:
	if bag.is_empty():
		bag = range(MODELS.size())
		for i in range(bag.size()-1,0,-1):
			var j := rng.randi_range(0,i)
			var tmp: int = bag[j]
			bag[j] = bag[i]
			bag[i] = tmp
		if bag.back() == last:
			bag.reverse()
	last = bag.pop_back()
	return MODELS[last]

var player: TftdLoading
var label := ""
var step := 0
var display: RID

func _ready() -> void:
	layer = 120
	process_mode = Node.PROCESS_MODE_ALWAYS
	if OS.get_name() == "Windows":
		var model := next_model()
		var path := "res://loading/%s.res" % model[0]
		if ResourceLoader.exists(path):
			var sequence := load(path)
			player = TftdLoading.new()
			var window := DisplayServer.window_get_native_handle(DisplayServer.WINDOW_HANDLE,get_window().get_window_id())
			if sequence and player.start(window,sequence.get_meta("frames",[]),model[1],model[2]):
				return
			player = null
	display = RenderingServer.canvas_item_create()
	RenderingServer.canvas_item_set_parent(display,get_canvas())

func _exit_tree() -> void:
	if player:
		player.stop()
	if display.is_valid():
		RenderingServer.free_rid(display)
		display = RID()

func stage(index: int, caption: String) -> void:
	if player:
		player.stage(index,caption)
		return
	step = index
	label = caption
	RenderingServer.canvas_item_clear(display)
	_paint()
	RenderingServer.force_draw(true)

func _paint() -> void:
	var size := get_viewport().get_visible_rect().size
	var scale_factor := clampf(minf(size.x / 960., size.y / 620.), 0.5, 2.4)
	var accent := Color("66edcf")
	var faded := Color("315e72")
	RenderingServer.canvas_item_add_rect(display,Rect2(Vector2.ZERO,size),Color("05111e"))
	RenderingServer.canvas_item_add_set_transform(display,Transform2D(0.,Vector2.ONE*scale_factor,0.,size*.5))
	var c := Vector2(0,-61)
	for r in [22,46,70]:
		var points := PackedVector2Array()
		for j in 97:
			points.append(c+Vector2.RIGHT.rotated(j*TAU/96.)*r)
		RenderingServer.canvas_item_add_polyline(display,points,PackedColorArray([faded]),1.2,true)
	for j in 24:
		var ray := Vector2.RIGHT.rotated(j*TAU/24.)
		RenderingServer.canvas_item_add_line(display,c+ray*74.,c+ray*(82 if j%3==0 else 77),faded,1.4,true)
	for j in 30:
		var ray := Vector2.RIGHT.rotated(step*1.65-1.-j*.032)
		RenderingServer.canvas_item_add_line(display,c,c+ray*70.,Color(accent,0.52*(1.-j/30.)),2.,true)
	for p in [Vector2(-25,18),Vector2(22,-41),Vector2(36,-21)]:
		RenderingServer.canvas_item_add_circle(display,c+p,2.4,accent)
	ThemeDB.fallback_font.draw_string(display,Vector2(-170,69),"X-COM   /   BATTLESCAPE",HORIZONTAL_ALIGNMENT_CENTER,340,20,accent)
	ThemeDB.fallback_font.draw_string(display,Vector2(-170,104),label,HORIZONTAL_ALIGNMENT_CENTER,340,17,Color("c4d8e8"))
	for i in 4:
		RenderingServer.canvas_item_add_rect(display,Rect2(-139+i*71,132,65,4),accent if i<=step else faded)
