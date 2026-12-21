extends Control
## One immutable mission report, with OpenXcom-style score and stat gain pages.
const Report = preload("res://geoscape/debrief.gd")
const INK = Color("071823")
const PANEL = Color("102d3d")
const SEA = Color("175065")
const CYAN = Color("76e8e3")
const WHITE = Color("e8f6fa")
const SOFT = Color("a3bac9")
const GOLD = Color("ffda88")
const RED = Color("ff9385")
const STATS = [
	["tu","TU","Time units"],["stamina","STA","Stamina"],["health","HP","Health"],
	["bravery","BRV","Bravery"],["reactions","REA","Reactions"],["firing","FA","Firing accuracy"],
	["throwing","TA","Throwing accuracy"],["melee","MEL","Melee accuracy"],["strength","STR","Strength"],
	["psi_strength","MST","M.C. strength"],["psi_skill","MSK","M.C. skill"]]
const SIZE = Vector2(1140,736)
var actions := HBoxContainer.new()
var frame := PanelContainer.new()
var body := VBoxContainer.new()
var tabs := HBoxContainer.new()
var heading: Label
var context: Label
var foot: Label
var result:Dictionary
var people:Array
var interim:bool

func _style(bg:Color,edge:Color=Color.TRANSPARENT,pad:=0) -> StyleBoxFlat:
	var s:=StyleBoxFlat.new()
	s.bg_color=bg
	s.border_color=edge
	if edge.a>0: s.set_border_width_all(1)
	s.set_corner_radius_all(5)
	s.set_content_margin_all(pad)
	return s

func _text(parent, value:String, width:=0, color:=WHITE, size:=19, align:=HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l:=Label.new()
	l.text=value
	l.horizontal_alignment=align
	l.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size",size)
	l.add_theme_color_override("font_color",color)
	l.custom_minimum_size.x=width
	l.text_overrun_behavior=TextServer.OVERRUN_TRIM_ELLIPSIS
	if width==0: l.size_flags_horizontal=SIZE_EXPAND_FILL
	parent.add_child(l)
	return l

func _button(parent, caption:String, action:Callable, width:=140) -> Button:
	var b:=Button.new()
	b.text=caption
	b.custom_minimum_size=Vector2(width,42)
	b.add_theme_font_size_override("font_size",18)
	b.add_theme_color_override("font_color",WHITE)
	b.add_theme_color_override("font_hover_color",Color.WHITE)
	b.add_theme_color_override("font_pressed_color",CYAN)
	b.add_theme_stylebox_override("normal",_style(PANEL,SEA,5))
	b.add_theme_stylebox_override("hover",_style(SEA,CYAN,5))
	b.add_theme_stylebox_override("pressed",_style(INK,CYAN,5))
	b.pressed.connect(action)
	parent.add_child(b)
	return b

func _bar(parent, color:Color, height:=1):
	var line:=ColorRect.new()
	line.color=color
	line.custom_minimum_size.y=height
	parent.add_child(line)

func _row(parent, bg:Color=PANEL, height:=35) -> HBoxContainer:
	var backing:=PanelContainer.new()
	backing.add_theme_stylebox_override("panel",_style(bg,Color.TRANSPARENT,4))
	backing.custom_minimum_size.y=height
	parent.add_child(backing)
	var row:=HBoxContainer.new()
	row.add_theme_constant_override("separation",8)
	backing.add_child(row)
	return row

func _scroll() -> VBoxContainer:
	var scroll:=ScrollContainer.new()
	scroll.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
	scroll.size_flags_vertical=SIZE_EXPAND_FILL
	scroll.follow_focus=true
	body.add_child(scroll)
	var box:=VBoxContainer.new()
	box.size_flags_horizontal=SIZE_EXPAND_FILL
	box.add_theme_constant_override("separation",2)
	scroll.add_child(box)
	return box

func _fit():
	var scale_factor:=minf(size.x/(SIZE.x+36),size.y/(SIZE.y+36))
	frame.scale=Vector2.ONE*scale_factor
	frame.position=(size-SIZE*scale_factor)*0.5

func setup(buttons:Array):
	hide()
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var shade:=ColorRect.new()
	shade.color=Color(0.005,0.018,0.035,0.84)
	add_child(shade)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(frame)
	frame.size=SIZE
	frame.add_theme_stylebox_override("panel",_style(INK,SEA,26))
	var stack:=VBoxContainer.new()
	frame.add_child(stack)
	stack.add_theme_constant_override("separation",12)
	context=_text(stack,"",0,CYAN,16)
	var top:=HBoxContainer.new()
	stack.add_child(top)
	heading=_text(top,"",0,WHITE,30)
	top.add_child(tabs)
	for title in ["Score","Stats","Recovery"]:
		_button(tabs,title,show_page.bind(tabs.get_child_count()),124)
	_bar(stack,SEA,2)
	body.size_flags_vertical=SIZE_EXPAND_FILL
	body.add_theme_constant_override("separation",6)
	stack.add_child(body)
	_bar(stack,SEA,2)
	var bottom:=HBoxContainer.new()
	stack.add_child(bottom)
	foot=_text(bottom,"",0,SOFT,17)
	bottom.add_child(actions)
	for entry in buttons:
		_button(actions,entry[0],entry[1])
	actions.get_child(0).add_theme_stylebox_override("normal",_style(SEA,CYAN,5))
	resized.connect(_fit)
	_fit()

func present(data:Dictionary, roster:Array, title:String, mission:String, next:bool):
	result=data
	people=roster
	interim=next
	heading.text=title
	context.text="X-COM    /    MISSION DEBRIEFING      •      "+mission.to_upper()
	if interim: context.text+="      •      STAGE REPORT"
	elif data.outcome=="aborted": context.text+="      •      %d RETURNED"%data.survivors
	show_page(0)
	show()
	_fit()

func show_page(index:int, selected:=-1):
	for node in body.get_children():
		body.remove_child(node)
		node.queue_free()
	for b in tabs.get_children():
		var active:bool=b.get_index()==index
		b.add_theme_stylebox_override("normal",_style(SEA if active else PANEL,CYAN if active else SEA,5))
		b.add_theme_color_override("font_color",CYAN if active else WHITE)
	if index==0: _score()
	elif index==2: _recovery()
	elif selected>=0: _chart(people[selected])
	else: _stats()

func _section(box, title):
	_text(box,title,0,CYAN,16).custom_minimum_size.y=32

func _score():
	var report:Dictionary=result.report
	var header:=_row(body,SEA)
	_text(header,"  Mission statistics",0,WHITE,18)
	_text(header,"Quantity",150,WHITE,18,HORIZONTAL_ALIGNMENT_RIGHT)
	_text(header,"Score    ",180,WHITE,18,HORIZONTAL_ALIGNMENT_RIGHT)
	var box:=_scroll()
	var labels:=Report.ORDER.duplicate()
	for key in report.rows:
		if key not in labels and key not in Report.COMPONENTS: labels.append(key)
	var components:=false
	for key in labels+Report.COMPONENTS:
		if not report.rows.has(key): continue
		if key in Report.COMPONENTS and not components:
			_section(box,"RECOVERY")
			components=true
		var v:Dictionary=report.rows[key]
		var r:=_row(box,PANEL if box.get_child_count()%2==0 else Color("0c2331"))
		_text(r,"  "+key)
		_text(r,str(v.qty),150,SOFT,19,HORIZONTAL_ALIGNMENT_RIGHT)
		_text(r,"%d    "%v.points,180,RED if v.points<0 else GOLD,19,HORIZONTAL_ALIGNMENT_RIGHT)
	if report.rows.is_empty(): _text(box,"No scoring events recorded.",0,SOFT)
	var total:=_row(body,SEA,54)
	_text(total,"  Rating    "+report.rating,0,WHITE,22)
	_text(total,"Total score     %d   "%report.points,375,GOLD,23,HORIZONTAL_ALIGNMENT_RIGHT)
	foot.text="Running score • Continue to the next stage" if interim else "Select Stats for individual gains or Recovery for the inventory."

func _recovery():
	var box:=_scroll()
	var groups:Dictionary={"LIVE ALIENS":{},"RECOVERED EQUIPMENT AND MATERIALS":result.salvage,"RETURNED EQUIPMENT":result.returned}
	for name_key in result.captives:
		var live:Dictionary=groups["LIVE ALIENS"]
		live[name_key]=int(live.get(name_key,0))+1
	for key in groups:
		var items:Dictionary=groups[key]
		if items.is_empty(): continue
		_section(box,key)
		var names:=items.keys()
		names.sort()
		for item in names:
			var r:=_row(box)
			_text(r,"  "+item)
			_text(r,"× %d   "%int(items[item]),146,GOLD,19,HORIZONTAL_ALIGNMENT_RIGHT)
	if box.get_child_count()==0: _text(box,"Nothing recovered.",0,SOFT,21)
	foot.text="Live aliens require free containment space." if not result.captives.is_empty() else "Returned gear is listed separately from recovered equipment."

func _stats():
	var header:=_row(body,SEA)
	_text(header,"  Aquanaut",0,WHITE,17)
	for field in STATS:
		_text(header,field[1],51,CYAN,16,HORIZONTAL_ALIGNMENT_CENTER).tooltip_text=field[2]
	_text(header,"Kills",47,WHITE,16,HORIZONTAL_ALIGNMENT_CENTER)
	_text(header,"Status",160,WHITE,16,HORIZONTAL_ALIGNMENT_CENTER)
	var box:=_scroll()
	for i in people.size():
		var p:Dictionary=people[i]
		var r:=_row(box,PANEL if i%2==0 else Color("0c2331"))
		var b:=_button(r,p.name,show_page.bind(1,i),0)
		b.size_flags_horizontal=SIZE_EXPAND_FILL
		b.custom_minimum_size.y=31
		b.alignment=HORIZONTAL_ALIGNMENT_LEFT
		b.clip_text=true
		b.tooltip_text=p.name+"  •  "+p.rank
		for field in STATS:
			var diff:=int(p.after.get(field[0],0))-int(p.before.get(field[0],0)) if p.before.has(field[0]) else 0
			var cell:=_text(r,"+%d"%diff if diff>0 else "·",51,GOLD if diff>0 else SOFT,18,HORIZONTAL_ALIGNMENT_CENTER)
			cell.tooltip_text=field[2]
		_text(r,str(p.kills),47,WHITE,18,HORIZONTAL_ALIGNMENT_CENTER)
		_text(r,"Promoted" if p.promoted and p.status=="Fit" else p.status,160,RED if p.dead else CYAN,16,HORIZONTAL_ALIGNMENT_CENTER)
	if people.is_empty(): _text(box,"No aquanauts deployed.",0,SOFT)
	foot.text="Gains are awarded after the final stage." if interim else "Select an aquanaut to compare their stats before and after the mission."

func _chart(p:Dictionary):
	var head:=_row(body,SEA)
	_text(head,"  "+p.name+"    /    "+p.rank,0,WHITE,21)
	_text(head,p.status+"    •    "+("%d kill"%p.kills if p.kills==1 else "%d kills"%p.kills),292,GOLD,17,HORIZONTAL_ALIGNMENT_RIGHT)
	_button(head,"Back to stats",show_page.bind(1))
	var box:=_scroll()
	for field in STATS:
		var key:String=field[0]
		var start:=int(p.before.get(key,0))
		var end:=int(p.after.get(key,0))
		var hidden:bool=not p.before.has(key) or not p.after.has(key) or (key=="psi_strength" and p.after.get("psi_skill",0)==0)
		var r:=_row(box)
		_text(r,"  "+field[2],213,WHITE,18)
		var graph:=Control.new()
		graph.size_flags_horizontal=SIZE_EXPAND_FILL
		graph.size_flags_vertical=SIZE_SHRINK_CENTER
		graph.custom_minimum_size.y=12
		r.add_child(graph)
		var cap:=maxi(end,_cap(key))
		for layer in [[cap,INK],[end,GOLD],[start,CYAN]]:
			if hidden and layer[1]!=INK: continue
			var bar:=ColorRect.new()
			bar.color=layer[1]
			graph.add_child(bar)
			bar.anchor_right=float(layer[0])/cap
			bar.anchor_bottom=1
		_text(r,"Unknown" if hidden else "%d   →   %d"%[start,end],153,SOFT,18,HORIZONTAL_ALIGNMENT_CENTER)
		_text(r,"+%d"%(end-start) if end>start and not hidden else "",65,GOLD,19,HORIZONTAL_ALIGNMENT_CENTER)
	foot.text="Teal shows the starting value. Gold shows the gain."
	if p.dead: foot.text="No stat gains for lost operatives."
	elif interim: foot.text="Gains are awarded after the final stage."
	elif p.promoted: foot.text="Promoted to %s. Gold shows the gain."%p.rank

func _cap(key:String) -> int:
	return Report.Career.CAPS.get(key,100)
