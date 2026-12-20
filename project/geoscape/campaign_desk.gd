extends CanvasLayer
## Campaign records are read from the active save. The clock is suspended by the host.
const Ops := preload("res://basescape/base_ops.gd")
const Research := preload("res://basescape/base_research.gd")
const Production := preload("res://basescape/base_production.gd")
const Prefs := preload("res://geoscape/preferences.gd")
const Hand := preload("res://scripts/hand_actions.gd")
const GOLD := Color("ffe18e")
const INK := Color("b9e7ef")
var host
var state
var paused := false
var body := VBoxContainer.new()
var heading := Label.new()
var page := ""
var series := "funds"
var scroll := ScrollContainer.new()

func open(parent, which: String) -> void:
	host = parent
	state = host.state
	if state:
		paused = state.clock.paused
		state.clock.paused = true
	layer = 90
	name = "CampaignDesk"
	host.add_child(self)
	var veil := ColorRect.new()
	veil.color = Color("010d1cce")
	add_child(veil)
	veil.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var panel := PanelContainer.new()
	veil.add_child(panel)
	panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	panel.anchor_left = .12
	panel.anchor_top = .08
	panel.anchor_right = .88
	panel.anchor_bottom = .92
	var style := Hand._frame(Color("081f32"),Color("4a97a5"),Color("020c18"))
	style.set_content_margin_all(18)
	panel.add_theme_stylebox_override("panel",style)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation",10)
	panel.add_child(column)
	var header := HBoxContainer.new()
	column.add_child(header)
	heading.add_theme_font_size_override("font_size",24)
	heading.add_theme_color_override("font_color",GOLD)
	heading.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	header.add_child(heading)
	button(header,"Close",close)
	column.add_child(HSeparator.new())
	column.add_child(scroll)
	scroll.size_flags_vertical=Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
	scroll.add_child(body)
	body.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	body.add_theme_constant_override("separation",9)
	show_page(which)

func _input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.keycode==KEY_ESCAPE:
		get_viewport().set_input_as_handled()
		close()

func close() -> void:
	name = "ClosingDesk"
	if state: state.clock.paused=paused
	queue_free()
	if host.has_method("_next_news"): host.call_deferred("_next_news")

func line(text: String, accent := false, parent: Control = null) -> Label:
	var label := Label.new()
	label.text=text
	label.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	label.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	label.add_theme_color_override("font_color",GOLD if accent else INK)
	label.add_theme_font_size_override("font_size",18 if accent else 16)
	(parent if parent else body).add_child(label)
	return label

func row() -> HBoxContainer:
	var bar:=HBoxContainer.new()
	bar.add_theme_constant_override("separation",8)
	body.add_child(bar)
	return bar

func button(parent: Control, caption: String, action: Callable) -> Button:
	var b:=Button.new()
	Hand.style_button(b)
	b.text=caption
	b.add_theme_color_override("font_color",GOLD)
	b.custom_minimum_size=Vector2(88,35)
	b.pressed.connect(action)
	parent.add_child(b)
	return b

func show_page(which: String) -> void:
	page=which
	for n in body.get_children():
		body.remove_child(n)
		n.queue_free()
	scroll.scroll_vertical=0
	heading.text=which.capitalize()
	match which:
		"settings": settings()
		"graphs": graphs()
		"funding": funding()
		"ufopaedia": archive()
		"operations": operations()
		"records": records()

func settings() -> void:
	Prefs.apply()
	line("Sound",true)
	for spec in [["Master volume","master",100],["Music","music",100],["Camera pan speed","pan",16]]:
		var r:=row()
		var key:String=spec[1]
		var v:=int(Prefs.value(key,spec[2]))
		var title:=line("%s   %d" % [spec[0],v],false,r)
		var slider:=HSlider.new()
		slider.min_value=4 if key=="pan" else 0
		slider.max_value=40 if key=="pan" else 100
		slider.step=1
		slider.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		slider.value=v
		r.add_child(slider)
		slider.value_changed.connect(func(level):
			title.text="%s   %d" % [spec[0],level]
			Prefs.change(key,int(level)))
	line("Display and controls",true)
	for spec in [["Full screen","fullscreen",DisplayServer.window_get_mode()==DisplayServer.WINDOW_MODE_FULLSCREEN],
			["Scroll at screen edges","edges",true],["Show movement path","preview",false],
			["Pause when a new day starts","pause_day",false],["Show location labels","labels",true]]:
		var box:=CheckBox.new()
		box.text=spec[0]
		box.button_pressed=bool(Prefs.value(spec[1],spec[2]))
		box.toggled.connect(func(on): Prefs.change(spec[1],on))
		body.add_child(box)
	line("Camera and path preferences apply when a battle starts.")
	if state: line("Campaign difficulty   "+state.LEVELS[state.difficulty],true)

func funding() -> void:
	var f:Dictionary=state.finance()
	line("Balance   $%d       Monthly net   $%+d" % [f.funds,f.net],true)
	line("Base upkeep   $%d" % f.cost,true)
	for b in state.bases:
		var c:=Ops.monthly_costs(state,b)
		line("%s    $%d" % [b.name,c.total],true)
		line("Facilities $%d    Craft $%d    Crew $%d    Labs $%d    Engineers $%d" % [c.facilities,c.crafts,c.soldiers,c.scientists,c.engineers])
	line("Monthly contributions   $%d" % f.income,true)
	for n in state.SPONSORS: line("%s    $%d" % [n,state.SPONSORS[n]*1000])

func operations() -> void:
	heading.text="Base operations"
	for b in state.bases:
		Ops.ensure(state,b)
		var r:=row()
		line("%s    $%d / month" % [b.name,Ops.monthly_costs(state,b).total],true,r)
		for choice in [["Base",""],["Research","research"],["Workshop","manufacture"]]:
			button(r,choice[0],func(): host._allocate(b.id,choice[1]))
		line("Free scientists %d    Free engineers %d    Laboratory spaces %d" % [Research.scientists_free(state,b),Production.engineers_free(state,b),Research.lab_space_free(state,b)])
		var usage:PackedStringArray=[]
		for k in ["personnel","storage","labs","workshops","crafts","aliens"]:
			usage.append("%s %d/%d" % [k.capitalize(),ceili(Ops.used(state,b,k)),Ops.capacity(b,k)])
		line("     ".join(usage))
		for job in Research.projects(state,b):
			line("%s     %d scientists     %s" % [job.topic,job.scientists,Research.progress(job)])
		for topic in b.get("queue",[]): line("Planned    "+topic)
		for job in Production.projects(state,b):
			line("%s     %d/%d complete     %dh left on current unit" % [job.item,job.produced,job.total,job.hours_left])
		for f in b.fac:
			if f.days>0: line("%s    %d days to completion" % [f.type,f.days])
		for t in b.transfers: line("Inbound   %s    %dh" % [t.get("what",t.kind),ceili(t.hours)])
		body.add_child(HSeparator.new())
	if not state.recovery.is_empty():
		line("Last recovery",true)
		for k in state.recovery: line("%s    x%d" % [k,state.recovery[k]])
	line("Activity log",true)
	for i in range(state.log_lines.size()-1,maxi(-1,state.log_lines.size()-31),-1): line(state.log_lines[i])

func archive() -> void:
	heading.text="UFOPAEDIA"
	var topics: Array=state.researched.duplicate()
	topics.sort()
	line("Research archive     %d discoveries     %d points" % [topics.size(),state.research_points],true)
	var filter:=LineEdit.new()
	filter.placeholder_text="Find a topic or recovered item"
	body.add_child(filter)
	var cards:=VBoxContainer.new()
	cards.add_theme_constant_override("separation",8)
	body.add_child(cards)
	var candidates:Dictionary={}
	for topic in topics: candidates[topic]="Completed"
	for b in state.bases:
		Ops.ensure(state,b)
		for r in Research.projects(state,b): candidates[r.topic]="%s   %s" % [b.name,Research.progress(r)]
		for topic in Research.available(state,b):
			if not candidates.has(topic): candidates[topic]="Available at "+str(b.name)
		for item in b.stores:
			if not Research.topic(item).is_empty() and not candidates.has(item): candidates[item]="In stores at "+str(b.name)
	for topic in candidates:
		var info:=Research.topic(topic)
		var card:=VBoxContainer.new()
		cards.add_child(card)
		card.set_meta("search",str(topic).to_lower())
		line("%s    /    %s" % [topic,candidates[topic]],true,card)
		var details:PackedStringArray=[]
		if info.get("cost",0)>0: details.append("%d nominal scientist-days" % info.cost)
		if info.has("points"): details.append("%d points" % info.points)
		if info.get("item",false): details.append("Specimen consumed" if info.get("consumes",false) else "Item required")
		for k in ["needs","requires","unlocks"]:
			if info.has(k): details.append(k.capitalize()+"   "+", ".join(info[k]))
		if info.has("lookup"): details.append("Report   "+str(info.lookup))
		if not details.is_empty(): line("     ".join(details),false,card)
		card.add_child(HSeparator.new())
	filter.text_changed.connect(func(q):
		for card in cards.get_children(): card.visible=str(card.get_meta("search")).contains(q.to_lower()))

func graphs() -> void:
	var f:Dictionary=state.finance()
	var samples:Array=state.history.duplicate()
	if samples.is_empty() or samples.back().period!=f.period: samples.append(f)
	else: samples[-1]=f
	var bar:=row()
	for k in ["funds","cost","research","score","scientists","active_subs"]:
		var b:=button(bar,k.capitalize(),func(): series=k; graphs_refresh())
		b.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		b.disabled=k==series
	var plot:=Plot.new()
	plot.series=series
	plot.samples=samples.slice(maxi(0,samples.size()-12))
	plot.custom_minimum_size=Vector2(300,210)
	body.add_child(plot)
	line("%s    %s    %d" % [f.period,series.capitalize(),f[series]],true)
	line("Monthly snapshots. The latest point shows the current campaign.")
	if samples.size()==1: line("The next point appears on the first day of the next month.")

func graphs_refresh() -> void:
	show_page("graphs")

class Plot extends Control:
	var series: String
	var samples: Array
	func _draw() -> void:
		var font:=ThemeDB.fallback_font
		var vals:=samples.map(func(d): return float(d[series]))
		var high:=maxf(1.,vals.max())
		var low:=minf(0.,vals.min())
		var w:=size.x-112.
		var h:=size.y-44.
		for j in 5:
			var y:=14.+h*j/4.
			draw_line(Vector2(86,y),Vector2(size.x-12,y),Color("315468"))
			draw_string(font,Vector2(0,y+5),str(roundi(lerpf(high,low,j/4.))),HORIZONTAL_ALIGNMENT_RIGHT,78,13,Color("bee0ea"))
		var last:=Vector2.ZERO
		for i in vals.size():
			var at:=Vector2(90.+w*i/maxi(1,vals.size()-1),14.+h*(high-vals[i])/(high-low))
			if i>0: draw_line(last,at,Color("6fdfd6"),2.5,true)
			draw_circle(at,4,Color("ffd378"))
			if i==0 or i==vals.size()-1: draw_string(font,Vector2(at.x-23,size.y-4),samples[i].period,HORIZONTAL_ALIGNMENT_LEFT,-1,12)
			last=at

func records() -> void:
	heading.text="Campaign saves"
	var manager=load("res://geoscape/geo_state.gd")
	for i in range(1,7):
		var key:="slot%d" % i
		var saved=manager.load_slot(key)
		var r:=row()
		var desc:="Empty"
		if saved: desc="%s    %s    $%d" % [saved.clock.text(),saved.LEVELS[saved.difficulty],saved.funds]
		line("%d    %s" % [i,desc],false,r)
		if state:
			var save_button:=button(r,"Save",func(): pass)
			save_button.pressed.connect(func():
				if saved and save_button.text!="Replace?":
					save_button.text="Replace?"
					return
				if state.save(key): show_page("records")
				else: save_button.text="Failed")
		var load_button:=button(r,"Load",func():
			Engine.set_meta("tftd_geo_state",saved)
			for tag in ["tftd_mission","tftd_mission_result","tftd_base_id","tftd_geo_news","tftd_open"]:
				if Engine.has_meta(tag): Engine.remove_meta(tag)
			get_tree().change_scene_to_file("res://geoscape/geoscape.tscn"))
		load_button.disabled=not saved
