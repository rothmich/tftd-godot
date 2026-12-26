extends Control
# Independent simulation clocks, cameras and targets. Only render the
# selected contact. Unselected fights keep resolving orders and impacts.
var panels:={}
var buttons:={}
var reports:=[]
var active:=-1
var state
var tabs:=HBoxContainer.new()

func _ready():
	state=Engine.get_meta("tftd_geo_state")
	var orders:Array=Engine.get_meta("tftd_contact_orders")
	Engine.remove_meta("tftd_contact_orders")
	var layout:=VBoxContainer.new()
	add_child(layout)
	layout.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	layout.add_child(tabs)
	for setup in orders:
		var id:=int(setup.uso.id)
		var button:=Button.new()
		button.text="USO %d   •   %s"%[id,", ".join(setup.crafts.map(func(c):return c.name))]
		button.toggle_mode=true
		button.focus_mode=Control.FOCUS_NONE
		button.pressed.connect(select.bind(id))
		tabs.add_child(button)
		buttons[id]=button
		var panel:=SubViewportContainer.new()
		panel.stretch=true
		panel.size_flags_vertical=Control.SIZE_EXPAND_FILL
		layout.add_child(panel)
		var view:=SubViewport.new()
		view.own_world_3d=true
		panel.add_child(view)
		panels[id]=panel
		var scene=preload("res://interception/interception.tscn").instantiate()
		scene.grouped=true
		scene.ended.connect(done.bind(id),CONNECT_ONE_SHOT)
		Engine.set_meta("tftd_interception",setup)
		view.add_child(scene)
	select(int(panels.keys()[0]))

func select(id:int):
	active=id
	for k in panels:
		panels[k].visible=k==id
		buttons[k].button_pressed=k==id
		panels[k].get_child(0).gui_disable_input=k!=id

func done(result:Dictionary,id:int):
	if not panels.has(id) or int(result.uso_id)!=id:return
	var lines:Array=state.apply_interception(result)
	if not lines.is_empty(): reports.append(lines)
	panels[id].queue_free()
	panels.erase(id)
	buttons[id].queue_free()
	buttons.erase(id)
	if panels.is_empty():
		Engine.set_meta("tftd_contact_reports",reports)
		get_tree().change_scene_to_file.call_deferred("res://geoscape/geoscape.tscn")
	elif active==id:select(int(panels.keys()[0]))
