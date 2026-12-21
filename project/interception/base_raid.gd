extends CanvasLayer
## Non-interactive replay of a resolved retaliation. All decisions belong to
## AlienStrategy, including the shield pass and the final hull threshold.
signal finished
const Base := preload("res://basescape/base3d.gd")
const Target := preload("res://interception/uso_target.gd")
const Fx := preload("res://interception/fx.gd")
const BATTERY_AUDIO := ["torpedo", "gauss", "sonic", "pwt"]
const AUDIO := {
	"breach": preload("res://interception/raid_audio/breach.res"),
	"collapse": preload("res://interception/raid_audio/collapse.res"),
	"contact": preload("res://interception/raid_audio/contact.res"),
	"gauss": preload("res://interception/raid_audio/gauss.res"),
	"impact": preload("res://interception/raid_audio/impact.res"),
	"lance": preload("res://interception/raid_audio/lance.res"),
	"pwt": preload("res://interception/raid_audio/pwt.res"),
	"shield": preload("res://interception/raid_audio/shield.res"),
	"sonic": preload("res://interception/raid_audio/sonic.res"),
	"torpedo": preload("res://interception/raid_audio/torpedo.res"),
}
const Combat := preload("res://interception/rules.gd")
const Models := preload("res://interception/models.gd")
const FIRST := 3.2
const INTERVAL := 1.64
const GUNS := ["Torpedo Defences", "Gauss Defences", "Sonic Defences", "PWT Defences"]

var world := Base.new()
var rig := Node3D.new()
var fx := Fx.new()
var duck := AudioEffectAmplify.new()
var target
var report: Dictionary
var origin := Vector3.ZERO
var rooms := []
var caption := Label.new()
var gauge := ProgressBar.new()
var timer := 0.0
var ended := false
var next := 0
var incoming := 1.55
var attacks := 0
var impact := -1.0
var projectile: Node3D
var start := Vector3.ZERO
var destination := Vector3.ZERO
var duration := 0.0
var sinking := false
var wreck := preload("res://interception/raid_wreck.gd").new()
var settled_time := 0.0
var break_at := 0.0
var pass_time := -1.0
var shield_shown := false
var emitter := OmniLight3D.new()
var finish_time := 0.0
var status := ""

func begin(state, base: Dictionary, event: Dictionary) -> void:
	report = event
	layer = 95
	var screen := SubViewportContainer.new()
	add_child(screen)
	screen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	screen.stretch = true
	var view := SubViewport.new()
	view.own_world_3d = true
	view.msaa_3d = Viewport.MSAA_2X
	screen.add_child(view)
	view.add_child(world)
	world.roofs_open = false
	world.build(state, base)
	world.get_node("Surface").shadow_opacity = .60
	for room in world.rooms:
		if room.building:
			continue
		rooms.append(room.center + Vector3.UP * room.height)
		world._set_roof(room, 1.0)
		origin += room.center
	if rooms.is_empty():
		origin = Vector3(30, 0, 30)
		rooms.append(origin)
	else:
		origin /= rooms.size()
	view.add_child(rig)
	view.add_child(fx)
	view.add_child(wreck)
	if report.destroyed:
		wreck.prepare(world, fx)
		wreck.landed.connect(func(strength): _cue("impact", .67 + .13 * strength, -14.0 + strength*6.0))
	# Leave the player's music and master sliders alone.
	var bus := AudioServer.get_bus_index("Campaign Music")
	if bus >= 0:
		duck.volume_db = -7.0
		AudioServer.add_bus_effect(bus, duck)
	target = Target.make(report.ship, 2)
	if not target.live:
		_finish.call_deferred()
		return
	rig.add_child(target.node)
	target.hit_tiles(report.hits)
	var scale_factor := 24.0 / maxf(target.size.x, target.size.z)
	target.node.scale = Vector3.ONE * scale_factor
	target.node.position.y = -.5 * target.size.y * scale_factor
	var fill := OmniLight3D.new()
	fill.light_color = Color(.37,.75,.94)
	fill.omni_range = 24
	fill.light_energy = 2.8
	fill.position = Vector3(0, 7, 3)
	fill.name = "HullLight"
	rig.add_child(fill)
	emitter.position.y = -3.6
	emitter.light_color = Color(.29,.90,.79)
	emitter.omni_range = 29
	rig.add_child(emitter)
	var search := SpotLight3D.new()
	search.light_color = Color(.52,.88,.95)
	search.light_energy = 18
	search.light_volumetric_fog_energy = 1.1
	search.spot_angle = 19
	search.spot_range = 52
	search.position.y = -2.5
	rig.add_child(search)
	search.name = "Search"
	_hud(base.name)
	for i in report.shots.size():
		if report.shots[i].volley > 0:
			pass_time = FIRST + INTERVAL * i - .41
			break
	finish_time = maxf(6.7, _shot_time(report.shots.size()) + 2.5)
	_pose()
	_cue("contact")
	caption.text = "Contact closing" if not report.shots.is_empty() else "No operational batteries"

func _cue(key: String, pitch := 1.0, level := 0.0) -> void:
	var voice := AudioStreamPlayer.new()
	voice.stream = AUDIO[key]
	voice.pitch_scale = pitch
	voice.volume_db = level
	add_child(voice)
	voice.finished.connect(voice.queue_free)
	voice.play()

func _exit_tree() -> void:
	var bus := AudioServer.get_bus_index("Campaign Music")
	if bus >= 0:
		for index in AudioServer.get_bus_effect_count(bus):
			if AudioServer.get_bus_effect(bus, index) == duck:
				AudioServer.remove_bus_effect(bus, index)
				break

func _hud(base_name: String) -> void:
	var bar := ColorRect.new()
	bar.color = Color(.012,.047,.068,.90)
	add_child(bar)
	bar.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	bar.offset_bottom = 78
	var title := Label.new()
	title.text = "%s    /    BASE DEFENCE" % base_name.to_upper()
	title.position = Vector2(26,11)
	title.add_theme_font_size_override("font_size", 19)
	title.add_theme_color_override("font_color", Color(.58,.89,.91))
	bar.add_child(title)
	caption.position = Vector2(26,40)
	bar.add_child(caption)
	var contact := Label.new()
	bar.add_child(contact)
	contact.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	contact.offset_left = -256
	contact.offset_top = 12
	contact.text = str(report.get("contact_name","USO")).to_upper() + "   /   HULL"
	gauge.show_percentage = false
	gauge.max_value = report.hull
	gauge.value = report.hull - report.initial
	bar.add_child(gauge)
	gauge.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	gauge.offset_left = -256
	gauge.offset_right = -30
	gauge.offset_top = 44
	gauge.offset_bottom = 54
	var fill := StyleBoxFlat.new()
	fill.bg_color = Color(.42,.85,.78)
	gauge.add_theme_stylebox_override("fill", fill)
	var skip := Button.new()
	skip.text = "  Skip   [Esc]  "
	add_child(skip)
	skip.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	skip.offset_left = -149
	skip.offset_top = -65
	skip.offset_bottom = -26
	skip.offset_right = -24
	skip.pressed.connect(_finish)

func _shot_time(i: int) -> float:
	var second := pass_time > 0 and FIRST + i * INTERVAL > pass_time
	return FIRST + i * INTERVAL + (1.65 if second else 0.0)

func _input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed("ui_accept"):
		get_viewport().set_input_as_handled()
		_finish()

func _finish() -> void:
	if ended:
		return
	ended = true
	finished.emit()

func _orbit(t: float) -> Vector3:
	var angle := -.78 + t * .34
	return origin + Vector3(cos(angle) * 29.0, 20.0 + 2.3*sin(angle * 2.0), sin(angle) * 29.0)

func _pose() -> void:
	if not sinking:
		rig.position = _orbit(timer)
		rig.look_at(_orbit(timer + .06))
		rig.rotate_object_local(Vector3.FORWARD, .12)
		var aim: Vector3 = rooms[(attacks * 5 + 1) % rooms.size()]
		var search: SpotLight3D = rig.get_node("Search")
		search.look_at(aim)
		emitter.light_energy = 2.0 + 6.0 * smoothstep(incoming - .65, incoming, timer)
	# Follow the raider from outside its turn with the installation in view.
	var radial := (rig.position - origin) * Vector3(1,0,1)
	var side := radial.normalized().cross(Vector3.UP)
	var focus := origin.lerp(rig.position, .43) + Vector3.UP * 1.0
	var eye := origin + radial.normalized() * 44.0 + side * (55.0 + 6.0*cos(timer*.45)) + Vector3.UP * (40.0 + 9.0*sin(timer*.47))
	if timer < 4.64:
		# Establish the approach from the seabed before following the counterfire.
		eye = origin + Vector3(3.0 + timer * 1.1, 27.0, 73.0)
		focus = origin.lerp(rig.position,.34) + Vector3.UP * 1.6
	elif timer > 9.34:
		eye = origin + radial.normalized() * 36.0 + side * 54.0 + Vector3.UP * 25.0
		focus = origin.lerp(rig.position,.54)
	if sinking and not wreck.pieces.is_empty():
		# Stay clear of the tumbling sections and frame the silt on impact.
		focus = wreck.center.lerp(origin, .09) + Vector3.UP * 1.3
		var pull := smoothstep(.0, 5.0, wreck.age)
		eye = focus + radial.normalized() * (38.0 + 9.0 * pull) + side * (29.0 - wreck.age * .85) + Vector3.UP * (18.0 + 10.0*pull)
	var offset := eye - focus
	world._cam = {"target":focus,"dist":offset.length(),"yaw":atan2(offset.x,offset.z),
		"pitch":asin(offset.normalized().y),"lift":0.0,"fov":48.0}
	world._goal = world._cam.duplicate()
	world._place_camera()

func _attack() -> void:
	var at: Vector3 = rooms[(attacks * 5 + 1) % rooms.size()]
	var from := rig.position - Vector3.UP * 1.6
	fx.pulse_beam(from, at, Color(.57,.96,.71), true)
	_cue("lance", 1.0 - .045 * (attacks % 3))
	fx._later(.27, func():
		fx.blast(at, .72, Color(.25,.30,.33), 7)
		_cue("impact", .93 + .05 * (attacks % 3), -2.0))
	attacks += 1
	incoming += 3.3

func _fire(shot: Dictionary) -> void:
	var kind := GUNS.find(shot.type)
	var missile := kind in [0,3]
	duration = .93 if missile else .26
	impact = timer + duration
	start = Vector3((shot.x + .5) * Base.CELL, 5.7, (shot.y + .5) * Base.CELL)
	destination = _orbit(impact) - Vector3.UP
	if not shot.hit:
		destination += Vector3.UP * 13.0 + (destination - origin).normalized() * 14.0
	status = "%s    /    %s" % [shot.type.trim_suffix(" Defences"), "Second salvo" if shot.volley > 0 else "Firing"]
	caption.text = status
	_cue(BATTERY_AUDIO[kind], 1.0 if shot.volley == 0 else .93)
	if missile:
		projectile = Models.load_glb(Combat.FIGHT_MODEL_DIR, "PRJ_AJAX.glb" if kind == 0 else "PRJ_DUP.glb")
		if not projectile:
			projectile = Node3D.new()
		world.add_child(projectile)
		projectile.position = start
		projectile.look_at(destination)
		var trail := fx.bubbles(Vector3.ZERO, 160, .14, .93, .24, 1.7, true, projectile)
		trail.direction = Vector3.BACK
		fx.flash(start, Color(.75,.91,.98), 13, 15, .3)
		fx.bubbles(start, 50, .64, 2.0)
	else:
		fx.pulse_beam(start, destination, Color(.64,.84,1) if kind == 2 else Color(1,.75,.45), shot.hit)

func _strike(shot: Dictionary) -> void:
	impact = -1.0
	if projectile:
		projectile.queue_free()
		projectile = null
	next += 1
	caption.text = status.get_slice("    /",0) + ("    /    Hit   −%d" % shot.amount if shot.hit else "    /    Miss")
	if not shot.hit:
		fx.bubbles(destination, 35, 1.6, 1.4)
		return
	gauge.value = shot.remaining
	target.hit(target.node.to_local(destination), Combat.hull_blast_power(shot.amount / 6))
	fx.blast(destination, 1.55)
	_cue("breach", 1.02 - .038 * (next % 4))
	if shot.remaining <= 0:
		sinking = true
		emitter.visible = false
		rig.get_node("Search").visible = false
		_cue("collapse")
		fx._later(.4, func(): fx.blast(rig.position + rig.basis.x * 5.0, 2.5))
		fx._later(.78, func(): fx.blast(rig.position - rig.basis.z * 6.0, 1.65))
		fx.murk(rig.position, 10, Color(.14,.26,.28,.68), 4.6)
		fx.bubbles(rig.position, 220, 5.0, 4, .41, 6)
		caption.text = "%s destroyed   /   Base secure" % report.get("contact_name","USO")
		break_at = timer + .43
		finish_time = break_at + 10.0

func _process(delta: float) -> void:
	if ended or report.is_empty() or not target.live:
		return
	var dt := minf(delta, .1)
	timer += dt
	if sinking:
		if timer < break_at:
			rig.position -= rig.basis.z * dt * 7.5
			rig.rotate_object_local(Vector3.FORWARD, .32 * dt)
		elif wreck.pieces.is_empty():
			wreck.fracture(target, rig, origin)
			rig.get_node("HullLight").visible = false
		else:
			var stable := wreck.follow(dt)
			rig.position = wreck.center
			settled_time = settled_time + dt if stable else 0.0
			if settled_time >= 1.45:
				_finish()
				return
	_pose()
	if timer >= finish_time:
		_finish()
		return
	if sinking:
		return
	if not shield_shown and pass_time > 0 and timer >= pass_time:
		caption.text = "Bombardment Shield   /   Second pass"
		_cue("shield")
		fx.shock_shell(origin + Vector3.UP * 3, 32, 1.35, .44)
		shield_shown = true
	if timer >= incoming and timer < finish_time - 1.8:
		_attack()
	if next < report.shots.size():
		var shot: Dictionary = report.shots[next]
		if impact < 0 and timer >= _shot_time(next):
			_fire(shot)
		if projectile:
			var progress := clampf(1.0 - (impact - timer) / duration, 0, 1)
			projectile.position = start.lerp(destination, progress) + Vector3.UP * 2.7 * sin(PI * progress)
		if impact > 0 and timer >= impact:
			_strike(shot)
	elif timer >= finish_time - 1.9:
		caption.text = "Outer defences breached   /   Intruders approaching"
