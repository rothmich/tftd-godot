extends CanvasLayer

const Prefs = preload("res://geoscape/preferences.gd")
const Frame = preload("res://scripts/hand_actions.gd")
const PAN := [4, 10, 16, 26, 40]
const RATE := [0.45, 0.7, 1.0, 1.4, 2.0, 3.0]
const ROWS := [
	["Scroll speed", "pan", ["1","2","3","4","5"]],
	["Scroll type", "scroll_type", ["Trigger scroll","Auto-scroll"]],
	["Fire speed", "projectile_rate", ["1","2","3","4","5","6"]],
	["X-COM movement speed", "xcom_rate", ["1","2","3","4","5","6"]],
	["Alien movement speed", "alien_rate", ["1","2","3","4","5","6"]]
]
var battle
var main := VBoxContainer.new()
var more := VBoxContainer.new()
var hint: Label
var card := PanelContainer.new()
var opened := false
var resume_fuse := false
const Records = preload("res://scripts/tactical_records.gd")
var slots:=VBoxContainer.new()
var status:Label
var confirmed:=-1
var mode:=""


static func index_for(key: String) -> int:
	if key == "pan":
		var speed := int(Prefs.value("pan",16))
		var best := 0
		for i in PAN.size():
			if absi(speed-PAN[i]) < absi(speed-PAN[best]): best=i
		return best
	if key == "scroll_type": return clampi(int(Prefs.value(key,1)),0,1)
	return clampi(int(Prefs.value(key,2)),0,RATE.size()-1)

static func apply_to(map,cam) -> void:
	if cam:
		cam.pan_speed = clampf(float(Prefs.value("pan",16)),4,40)
		cam.edge_scroll = bool(Prefs.value("edges",true))
		cam.trigger_scroll = index_for("scroll_type")==0
	if map:
		for key in ["projectile_rate","xcom_rate","alien_rate"]:
			map.set_meta(key,RATE[index_for(key)])

func _ready() -> void:
	battle=get_parent()
	resume_fuse=battle._fuse_menu != null and battle._fuse_menu.visible
	if resume_fuse: battle._fuse_menu.hide()
	name="BattleOptions"
	layer=110
	process_mode=Node.PROCESS_MODE_ALWAYS
	var veil := ColorRect.new()
	veil.color=Color("020b19b8")
	veil.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(veil)
	card.add_theme_stylebox_override("panel",Frame._frame(Color("092337"),Color("59b5be"),Color("02101d")))
	veil.add_child(card)
	var pad:=MarginContainer.new()
	for side in ["left","right","top","bottom"]: pad.add_theme_constant_override("margin_"+side,20)
	card.add_child(pad)
	var stack:=VBoxContainer.new()
	stack.add_theme_constant_override("separation",13)
	pad.add_child(stack)
	var heading:=label("GAME OPTIONS",25,Color("ffdc81"))
	heading.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	stack.add_child(heading)
	stack.add_child(HSeparator.new())
	stack.add_child(main)
	stack.add_child(more)
	stack.add_child(slots)
	slots.hide()
	more.hide()
	main.add_theme_constant_override("separation",10)
	for spec in ROWS: add_row(spec)
	hint=label("",14,Color("9ed5d9"))
	hint.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	main.add_child(hint)
	update_hint()
	var actions:=HBoxContainer.new()
	actions.add_theme_constant_override("separation",10)
	main.add_child(actions)
	var ok:=button("OK")
	ok.name="OK"
	ok.pressed.connect(close)
	actions.add_child(ok)
	var extra:=button("More options")
	extra.pressed.connect(show_more.bind(true))
	actions.add_child(extra)
	for pair in [["Save game","Save"],["Load game","Load"],["Exit game","Exit"]]:
		if Records.iron_slot() and pair[1]=="Load":continue
		var action:=button(pair[0])
		if pair[1]=="Save" and (not battle._mine() or battle._effects.is_flying() or battle._towing>0 or battle._map.any_unit_dying()):
			action.disabled=true
			action.tooltip_text="Save on your turn once all actions have finished."
		action.pressed.connect(open_page.bind(pair[1]))
		actions.add_child(action)
	var grid:=GridContainer.new()
	grid.columns=2
	more.add_child(grid)
	var menu:PopupMenu=battle._options.get_popup()
	for i in menu.item_count:
		if menu.is_item_separator(i): continue
		var check:=CheckBox.new()
		check.text=menu.get_item_text(i)
		check.button_pressed=menu.is_item_checked(i)
		check.toggled.connect(toggle_extra.bind(i))
		grid.add_child(check)
	var back:=button("Back")
	back.pressed.connect(show_more.bind(false))
	more.add_child(back)
	get_viewport().size_changed.connect(fit)
	opened=true
	get_tree().paused=true
	fit()
	fit.call_deferred()
	ok.grab_focus()

func open_page(which:String) -> void:
	confirmed=-1
	mode=which
	main.hide()
	more.hide()
	for c in slots.get_children():
		slots.remove_child(c)
		c.queue_free()
	slots.show()
	slots.add_theme_constant_override("separation",7)
	slots.custom_minimum_size.x=595
	status=label("Choose a slot to "+which.to_lower()+".",16,Color("ffdc81"))
	status.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	slots.add_child(status)
	if which=="Exit":
		status.text="Exit to desktop? Unsaved progress will be lost."
		var leave:=button("Exit game")
		if Records.iron_slot():status.text="Ironman saves before exiting. Finish any action first."
		leave.pressed.connect(func():
			if Records.iron_slot():
				var issue:=Records.save(battle,Records.iron_slot())
				if issue!="":
					status.text=issue
					return
			get_tree().quit())
		slots.add_child(leave)
	else:
		var choices=range(0 if which=="Load" else 1,7)
		if Records.iron_slot():choices=[Records.iron_slot()]
		for i in choices:
			var data:=Records.read(i)
			var b:=button("%s     %s" % ["Ironman" if i>=10000 else ("Auto" if i==0 else str(i)),Records.describe(data)])
			b.disabled=which=="Load" and data.is_empty()
			b.pressed.connect(slot_action.bind(i))
			slots.add_child(b)
	var back:=button("Cancel" if which=="Exit" else "Back")
	back.pressed.connect(show_more.bind(false))
	slots.add_child(back)
	back.grab_focus()
	fit.call_deferred()

func slot_action(i:int) -> void:
	if confirmed!=i and (mode=="Load" or not Records.read(i).is_empty()):
		confirmed=i
		status.text=("Select slot %d again to replace the current battle." if mode=="Load" else "Select slot %d again to overwrite its save.") % i
		return
	if mode=="Load":
		status.text="Loading battle…"
		confirmed=-1
		load_record.call_deferred(i)
	else:
		var issue:=Records.save(battle,i)
		if issue.is_empty():
			open_page("Save")
			status.text="Battle saved in slot %d." % i
		else:status.text=issue

func load_record(i:int) -> void:
	if not Records.load_slot(get_tree(),i):
		status.text="This battle could not be restored. Your current game is still open."

func toggle_extra(_on:bool,i:int) -> void:
	battle._on_option(i,battle._options.get_popup())

func label(caption:String,px:int,tint:Color) -> Label:
	var l:=Label.new()
	l.text=caption
	l.add_theme_font_size_override("font_size",px)
	l.add_theme_color_override("font_color",tint)
	return l

func button(caption:String) -> Button:
	var b:=Button.new()
	b.text=caption
	b.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	b.custom_minimum_size=Vector2(50,42)
	b.add_theme_font_size_override("font_size",17)
	b.add_theme_color_override("font_pressed_color",Color("092337"))
	b.add_theme_color_override("font_hover_pressed_color",Color("092337"))
	b.add_theme_stylebox_override("normal",Frame._frame(Color("123c56"),Color("468698"),Color("031225")))
	b.add_theme_stylebox_override("hover",Frame._frame(Color("195978"),Color("87d6de"),Color("041629")))
	var chosen:=Frame._frame(Color("ffdc81"),Color("fff3bf"),Color("a26e29"))
	b.add_theme_stylebox_override("pressed",chosen)
	b.add_theme_stylebox_override("hover_pressed",chosen)
	return b

func add_row(spec:Array) -> void:
	var row:=HBoxContainer.new()
	row.name=spec[1]
	var title:=label(spec[0],17,Color("daf1f5"))
	title.custom_minimum_size.x=236
	row.add_child(title)
	var choices:=HBoxContainer.new()
	choices.custom_minimum_size.x=344
	choices.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	row.add_child(choices)
	var group:=ButtonGroup.new()
	for i in spec[2].size():
		var b:=button(spec[2][i])
		b.toggle_mode=true
		b.button_group=group
		b.button_pressed=index_for(spec[1])==i
		b.pressed.connect(choose.bind(spec[1],i))
		choices.add_child(b)
	main.add_child(row)

func choose(key:String,i:int) -> void:
	if key=="scroll_type" and not battle._cam.edge_scroll: Prefs.change("edges",true)
	Prefs.change(key,PAN[i] if key=="pan" else i)
	apply_to(battle._map,battle._cam)
	update_hint()

func update_hint() -> void:
	hint.text="Hold the left mouse button at the screen edge to scroll." if battle._cam.trigger_scroll else "Move the pointer to the screen edge to scroll."
	if not battle._cam.edge_scroll: hint.text="Edge scrolling is off. Choose a scroll type to enable it."

func show_more(on:bool) -> void:
	slots.hide()
	main.visible=not on
	more.visible=on
	fit.call_deferred()

func fit() -> void:
	var size:=get_viewport().get_visible_rect().size
	card.reset_size()
	var factor:=minf(1.35,minf((size.x-16)/card.size.x,(size.y-16)/card.size.y))
	card.scale=Vector2.ONE*maxf(.1,factor)
	card.position=((size-card.size*card.scale)*.5).round()

func _input(event:InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode==KEY_ESCAPE:
		get_viewport().set_input_as_handled()
		if more.visible or slots.visible: show_more(false)
		else: close()

func close() -> void:
	if not opened: return
	opened=false
	if resume_fuse: battle._fuse_menu.present()
	else: get_tree().paused=false
	queue_free()

func _exit_tree() -> void:
	if opened: get_tree().paused=false
