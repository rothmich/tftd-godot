extends Control
## The fight's controls in the crisp kit of the base screens and the Geoscape (basescape/ui_kit.gd drawn by
## geoscape/kit_screen.gd, in the Geoscape's palette): a bar at the top with the alien sub's type, state and hull, the
## original's radar strip (each craft's range to the USO, ticks at the selected craft's weapon reaches, the USO's gun
## and Standoff) and the time speeds; at the bottom the selected craft's panel (name, hull and state, each weapon with
## its ammo, its reload and its Fire button, its name a toggle that holds its fire, the five stances with Disengage,
## Evade and Dive or Climb with their cooldowns) and a hotbar of every craft (F1 to F4). Over the view, sonar brackets
## on each hull (name, range in metres, hull state, a pip for the other layer), the USO's filling as it charges, and a
## mark on each torpedo; in the tactical view every hull at a fixed size on screen and rings at the weapons' reaches.
## The panels take about a quarter of the window's height (HUD_SHARE of the game's 200-line scale).
## The game's click on every text button (ui_click.gd), as the Geoscape's windows.

signal pressed(id: String)

const Kit := preload("res://basescape/ui_kit.gd")
const KitScreen := preload("res://geoscape/kit_screen.gd")
const R := preload("res://interception/rules.gd")

const TOP := Rect2i(0, 0, 320, 22)
const BOTTOM := Rect2i(0, 146, 320, 54)
const C_UI := 47      # light blue on dark blue
const C_TITLE := 143  # yellow
const C_ALERT := 8    # red
const C_GOOD := 79    # green
const C_DARK := 109   # the panels' ground
# Bars and fills take palette entries as they are (text and buttons take a colour's five shades above it).
const P_GREEN := 81
const P_YELLOW := 145
const P_RED := 9
const P_BLUE := 50
const P_FRAME := 51
const STANCE_LABELS := {"standoff": "STANDOFF", "cautious": "CAUTIOUS", "standard": "STANDARD",
	"aggressive": "AGGRESSIVE", "disengage": "DISENGAGE"}
const STANCE_SHORT := {"standoff": "STOFF", "cautious": "CAUT", "standard": "STD", "aggressive": "AGGR",
	"disengage": "DISG"}

var view: Node = null # interception.gd
var top: Control
var bottom: Control
var overlay: Control
var _scale := 1.0

const HUD_SHARE := 0.72 # of the 200-line screen's scale: the panels' 76 lines take 27% of the height
const MIN_SCALE := 2.0

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay = _Overlay.new()
	overlay.hud = self
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(overlay)
	top = KitScreen.new(TOP, Kit.PAL_GEOSCAPE, 4)
	top.colour = C_UI
	top.clicks = true
	top.paint = _paint_top
	var sx := 252
	top.add_button("pause", Rect2i(sx, 4, 16, 13), "II")
	top.add_button("speed1", Rect2i(sx + 17, 4, 16, 13), "1X")
	top.add_button("speed2", Rect2i(sx + 34, 4, 16, 13), "2X")
	top.add_button("speed4", Rect2i(sx + 51, 4, 16, 13), "4X")
	top.pressed.connect(func(id): pressed.emit(id))
	add_child(top)
	bottom = KitScreen.new(BOTTOM, Kit.PAL_GEOSCAPE, 4)
	bottom.colour = C_UI
	bottom.clicks = true
	bottom.paint = _paint_bottom
	bottom.pressed.connect(func(id): pressed.emit(id))
	add_child(bottom)
	_layout_buttons()
	get_viewport().size_changed.connect(_place)
	_place()

func _layout_buttons() -> void:
	bottom.clear_buttons()
	var y0 := BOTTOM.position.y
	for i in 2:
		bottom.add_button("hold%d" % i, Rect2i(4, y0 + 14 + i * 11, 40, 10), "", 6.5)
		bottom.add_button("fire%d" % i, Rect2i(118, y0 + 14 + i * 11, 30, 10), "FIRE %d" % (i + 1), 6.5)
	bottom.add_button("evade", Rect2i(152, y0 + 14, 52, 10), "EVADE  E", 6.5)
	bottom.add_button("cross", Rect2i(152, y0 + 25, 52, 10), "DIVE  D", 6.5)
	var stances := ["standoff", "cautious", "standard", "aggressive", "disengage"]
	for i in stances.size():
		bottom.add_button("stance_" + stances[i], Rect2i(3 + i * 40, y0 + 38, 40, 12), STANCE_LABELS[stances[i]], 6.5)
	for k in 4:
		bottom.add_button("craft%d" % k, Rect2i(208, y0 + 4 + k * 11, 109, 10), "")

## Places the bars at the scale of the game's 200-line screen, never wider than the window.
func _place() -> void:
	var vp := get_viewport().get_visible_rect().size
	_scale = maxf(minf(MIN_SCALE, minf(vp.y / 200.0, vp.x / 320.0)), minf(vp.y / 200.0, vp.x / 320.0) * HUD_SHARE)
	top.position = Vector2((vp.x - 320.0 * _scale) * 0.5, 0.0)
	top.size = Vector2(TOP.size) * _scale
	bottom.position = Vector2((vp.x - 320.0 * _scale) * 0.5, vp.y - BOTTOM.size.y * _scale)
	bottom.size = Vector2(BOTTOM.size) * _scale
	refresh()

## The panels redrawn from the fight as it stands.
func refresh() -> void:
	if view == null or view.fight == null:
		return
	var f = view.fight
	for id in ["pause", "speed1", "speed2", "speed4"]:
		top.set_lit(id, false)
	top.set_lit("pause" if view.paused else "speed%d" % view.time_speed, true)
	var sel: int = view.selected
	if sel >= 0 and sel < f.crafts.size():
		var c: Dictionary = f.crafts[sel]
		for s in R.STANCES:
			bottom.set_lit("stance_" + s, c.stance == s)
		bottom.set_label("cross", "DIVE  D" if f.dive_is_down(sel) else "CLIMB  C")
		for w in 2:
			var label := ""
			if w < c.weapons.size():
				var wp: Dictionary = c.weapons[w]
				label = "%d %s" % [w + 1, "HOLD" if wp.hold else wp.data.short]
				bottom.set_lit("hold%d" % w, wp.hold)
			bottom.set_label("hold%d" % w, label)
	top.redraw()
	bottom.redraw()
	overlay.queue_redraw()

func _panel(cv, r: Rect2i) -> void:
	Kit.fill(cv, r.position.x, r.position.y, r.size.x, r.size.y, C_DARK)
	var edge := r.end.y - 1 if r.position.y == 0 else r.position.y
	Kit.fill(cv, r.position.x, edge, r.size.x, 1, P_FRAME)

func _paint_top(cv) -> void:
	var f = view.fight
	_panel(cv, Rect2i(0, 0, 320, 22))
	var u: Dictionary = f.uso
	var state := "ENGAGED"
	var sc := C_UI
	if u.state == "crippled":
		state = "CRIPPLED: SINKING"
		sc = C_TITLE
	elif u.state == "destroyed":
		state = "DESTROYED"
		sc = C_TITLE
	elif u.escaping and f.over:
		state = "ESCAPED"
		sc = C_ALERT
	elif u.escaping:
		state = "ESCAPING!"
		sc = C_ALERT
	elif u.charging:
		state = "CHARGING WEAPON"
		sc = C_ALERT
	elif u.crossing > 0:
		state = "CROSSING THE LAYER"
	Kit.text(cv, 6, 3, 90, 9, "ALIEN SUB: %s" % str(u.contact_name).to_upper(), C_TITLE, false, 0, 0, false, 6.5)
	Kit.text(cv, 6, 11, 60, 9, state, sc, false, 0, 0, false, 6.0)
	var hull := 1.0 - float(u.damage) / float(u.data.damage_max)
	var bar_c := P_GREEN if hull > 0.75 else (P_YELLOW if hull > 0.5 else P_RED)
	Kit.bar(cv, 64, 13, 34, 5, hull * 32.0, 32.0, bar_c, P_FRAME)
	# the radar strip: 0 .. 960 units
	var x0 := 104.0
	var w := 144.0
	var unit := w / float(R.ESCAPE_DIST)
	Kit.fill(cv, x0, 12, w, 1, P_FRAME)
	Kit.text(cv, x0, 2, w, 9, view.range_text(), C_UI, false, 1, 0, false, 6.0)
	var reach: int = f.uso_reach()
	if reach > 0:
		Kit.fill(cv, x0 + reach * unit, 9, 1, 7, P_RED)
	Kit.fill(cv, x0 + R.STANDOFF_DIST * unit, 10, 1, 5, P_BLUE)
	if view.selected >= 0 and view.selected < f.crafts.size():
		for wp in f.crafts[view.selected].weapons:
			Kit.fill(cv, x0 + 8 * int(wp.data.range) * unit, 10, 1, 5, P_YELLOW)
	Kit.fill(cv, x0 - 1, 9, 2, 7, P_RED) # the USO at 0
	for i in f.crafts.size():
		var c: Dictionary = f.crafts[i]
		if c.gone:
			continue
		var x := x0 + minf(f.range_of(i), float(R.ESCAPE_DIST)) * unit
		var col := P_YELLOW if i == view.selected else P_GREEN
		Kit.fill(cv, x - 1, 14, 3, 3, col)
		Kit.fill(cv, x, 13, 1, 5, col)

func _paint_bottom(cv) -> void:
	var f = view.fight
	var y0 := BOTTOM.position.y
	_panel(cv, Rect2i(0, y0, 206, 54))
	_panel(cv, Rect2i(205, y0, 115, 54))
	var sel: int = view.selected
	if sel >= 0 and sel < f.crafts.size():
		var c: Dictionary = f.crafts[sel]
		var look := R.craft_look(int(c.damage), int(c.data.damage_max))
		if c.lost:
			look = "lost"
		Kit.text(cv, 6, y0 + 4, 80, 9, str(c.name).to_upper(), C_TITLE, false, 0, 0, false, 6.5)
		var hull := 1.0 - float(c.damage) / float(c.data.damage_max)
		var bar_c := P_GREEN if hull > 0.75 else (P_YELLOW if hull > 0.5 else P_RED)
		Kit.bar(cv, 82, y0 + 6, 44, 5, hull * 42.0, 42.0, bar_c, P_FRAME)
		var lc := C_UI if look in ["intact", "scarred"] else C_ALERT
		var why := "" if not c.gone or c.lost else (" - " + str(c.why).to_upper())
		Kit.text(cv, 130, y0 + 4, 74, 9, look.to_upper() + why + ("  LOWER" if f.across(sel) and not c.gone else ""), lc, false, 0, 0, false, 6.0)
		for w in 2:
			var ry := y0 + 14 + w * 11
			if w >= c.weapons.size():
				Kit.text(cv, 6, ry, 100, 9, "- EMPTY -", C_UI + 3, false, 0, 0, false, 6.0)
				continue
			var wp: Dictionary = c.weapons[w]
			# (its name is the hold toggle's label)
			Kit.text(cv, 47, ry, 30, 9, "%d/%d" % [wp.ammo, wp.data.ammo_max], C_UI if wp.ammo > 0 else C_ALERT, false, 0, 0, false, 6.5)
			# the reload: full when ready; empty with no torpedoes left
			var ready := 1.0 if wp.set_reload <= 0 else 1.0 - float(wp.countdown) / float(wp.set_reload)
			var rc := P_GREEN if wp.countdown == 0 else (P_YELLOW if (wp.set_reload - wp.countdown) * 2 >= wp.set_reload and not wp.get("debt", false) else P_BLUE)
			if wp.ammo <= 0:
				ready = 0.0
			Kit.bar(cv, 74, ry + 2, 40, 5, ready * 38.0, 38.0, rc, P_FRAME)
		_cooldown(cv, Rect2i(152, y0 + 14, 52, 10), c.evade_cd, int(R.ORDERS.evade.cooldown))
		_cooldown(cv, Rect2i(152, y0 + 25, 52, 10), c.dive_cd, int(R.ORDERS.dive_climb.cooldown))
	for k in 4:
		var ry := y0 + 4 + k * 11
		if k >= f.crafts.size():
			continue
		var c: Dictionary = f.crafts[k]
		var col := C_TITLE if k == sel else C_UI
		if k == sel:
			Kit.fill(cv, 209, ry, 107, 10, 53)
		Kit.text(cv, 210, ry, 60, 9, "F%d %s" % [k + 1, str(c.name).to_upper()], col, false, 0, 0, false, 6.0)
		if c.gone:
			Kit.text(cv, 268, ry, 48, 9, "LOST" if c.lost else str(c.why).to_upper(), C_ALERT if c.lost else C_UI, false, 0, 0, false, 6.0)
			continue
		var hull := 1.0 - float(c.damage) / float(c.data.damage_max)
		Kit.bar(cv, 268, ry + 3, 24, 4, hull * 22.0, 22.0, P_GREEN if hull > 0.5 else P_RED, P_FRAME)
		Kit.text(cv, 294, ry, 24, 9, STANCE_SHORT[c.stance], col, false, 0, 0, false, 5.5)

## A cooldown as a band draining along the foot of its button.
func _cooldown(cv, r: Rect2i, left: int, total: int) -> void:
	if left <= 0:
		return
	var w := float(r.size.x - 2) * float(left) / float(total)
	Kit.fill(cv, r.position.x + 1, r.position.y + r.size.y - 2, w, 1, P_RED)

## The sonar brackets and torpedo marks over the 3D view; in the tactical view the range rings and every hull's mark.
class _Overlay extends Control:
	var hud = null
	var _labels: Array = [] # the label rectangles placed this frame, so that none lies over another

	func _draw() -> void:
		_labels.clear()
		if hud == null or hud.view == null or hud.view.fight == null:
			return
		var v = hud.view
		var cam := get_viewport().get_camera_3d()
		if cam == null:
			return
		var f = v.fight
		if size.x < 120.0 or size.y < 120.0:
			return
		var font := Kit.font()
		var fs := int(maxf(11.0, hud._scale * 5.5))
		var top_y: float = TOP.size.y * hud._scale + 4.0
		var bot_y: float = size.y - BOTTOM.size.y * hud._scale - 4.0
		var tactical: bool = v.cam != null and v.cam.mode == "tactical"
		if tactical:
			_rings(cam, v, f, font, fs, top_y, bot_y)
		# the USO, while there is one to see
		var up: Vector3 = v.uso_pos()
		if v.uso_shown():
			var label := "%s  %s" % [str(f.uso.contact_name).to_upper(), _hull_text(f.uso.damage, f.uso.data.damage_max)]
			_bracket(cam, up, v.uso_radius(), Color(1.0, 0.35, 0.3), label, font, fs, top_y, bot_y,
				float(f.uso.countdown) if f.uso.charging else -1.0, 0, tactical)
		for i in f.crafts.size():
			var c: Dictionary = f.crafts[i]
			if c.gone and not c.lost:
				continue
			var p: Vector3 = v.craft_pos(i)
			var txt := "%s  %d M  %s" % [str(c.name).to_upper(), int(f.range_of(i) * R.METRES_PER_UNIT),
				R.craft_look(int(c.damage), int(c.data.damage_max)).to_upper()]
			if c.lost:
				txt = "%s  LOST" % str(c.name).to_upper()
			var pip := 0
			if f.across(i):
				pip = 1 if float(c.y) > float(f.uso.y) else -1
			_bracket(cam, p, 8.0, Color(0.45, 1.0, 0.6) if i == v.selected else Color(0.4, 0.8, 0.9), txt, font, fs,
				top_y, bot_y, -1.0, pip, tactical)
		for t in f.torpedoes:
			var id: int = t.id
			if not v.torpedo_alive(id):
				continue
			var p: Vector3 = v.torpedo_pos(id)
			if cam.is_position_behind(p) or cam.global_position.distance_to(p) < 0.5:
				continue
			var s := cam.unproject_position(p)
			if s.y < top_y or s.y > bot_y:
				continue
			var col := Color(1.0, 0.9, 0.4)
			draw_polyline(PackedVector2Array([s + Vector2(0, -5), s + Vector2(5, 0), s + Vector2(0, 5), s + Vector2(-5, 0), s + Vector2(0, -5)]), col, 1.5)
			if not t.has("passed"):
				var secs: float = maxf(float(t.left), 0.0) / maxf(float(t.speed), 1.0) * R.STEP_SECONDS
				_label(s + Vector2(8, 4), "%.1f S" % secs, font, fs - 2, col, top_y, bot_y)

	## Rings on the USO's layer at the selected craft's weapons' reaches (yellow), the USO's gun (red) and Standoff
	## (blue), each named; the thermocline is the arena's plane.
	func _rings(cam: Camera3D, v, f, font: Font, fs: int, top_y: float, bot_y: float) -> void:
		var centre: Vector3 = v.uso_pos()
		var rings := []
		if f.uso_reach() > 0:
			rings.append([f.uso_reach(), Color(1.0, 0.35, 0.3, 0.8), "USO GUN"])
		rings.append([R.STANDOFF_DIST, Color(0.4, 0.6, 1.0, 0.7), "STANDOFF"])
		if v.selected >= 0 and v.selected < f.crafts.size():
			for wp in f.crafts[v.selected].weapons:
				rings.append([8 * int(wp.data.range), Color(1.0, 0.9, 0.35, 0.8), str(wp.data.short)])
		for r in rings:
			var radius: float = float(r[0]) * R.METRES_PER_UNIT
			var pts := PackedVector2Array()
			var ok := true
			for k in 73:
				var a := TAU * k / 72.0
				var w := centre + Vector3(cos(a) * radius, 0.0, sin(a) * radius)
				if cam.is_position_behind(w):
					ok = false
					break
				pts.append(cam.unproject_position(w))
			if not ok:
				continue
			draw_polyline(pts, r[1], 1.5, true)
			var tip := cam.unproject_position(centre + Vector3(radius, 0.0, 0.0))
			_label(tip + Vector2(4, -4), "%s %d M" % [r[2], int(radius)], font, fs - 2, r[1], top_y, bot_y)

	func _hull_text(d: int, m: int) -> String:
		return "%d%%" % clampi(int(round(100.0 * (1.0 - float(d) / float(m)))), 0, 100)

	## A label kept on the screen between the panels and off the labels already placed (moved up, then down).
	func _label(at: Vector2, text: String, font: Font, fs: int, col: Color, top_y: float, bot_y: float) -> void:
		var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		var h := float(fs) + 2.0
		var pos := Vector2(clampf(at.x, 4.0, size.x - w - 4.0), clampf(at.y, top_y + h, bot_y))
		for tries in 12:
			var r := Rect2(pos - Vector2(0, h - 2.0), Vector2(w, h))
			var hit := false
			for o in _labels:
				if (o as Rect2).intersects(r):
					hit = true
					pos.y = (o as Rect2).position.y - 1.0 if pos.y - h > top_y + h else (o as Rect2).end.y + h - 1.0
					break
			if not hit:
				break
		pos.y = clampf(pos.y, top_y + h, bot_y)
		_labels.append(Rect2(pos - Vector2(0, h - 2.0), Vector2(w, h)))
		draw_string_outline(font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 3, Color(0, 0, 0, 0.8))
		draw_string(font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)

	func _bracket(cam: Camera3D, p: Vector3, radius: float, col: Color, text: String, font: Font, fs: int, top_y: float,
			bot_y: float, charge: float, pip := 0, tactical := false) -> void:
		if cam.global_position.distance_to(p) < 0.5:
			return
		var behind := cam.is_position_behind(p)
		var s := cam.unproject_position(p)
		var dist := cam.global_position.distance_to(p)
		var px := radius / maxf(dist, 0.1) * (size.y * 0.5) / tan(deg_to_rad(cam.fov * 0.5))
		var half := clampf(px, 10.0, 160.0)
		var r := Rect2(Vector2(14, top_y + 6), (size - Vector2(28, top_y + 6 + (size.y - bot_y) + 6)).max(Vector2(4, 4)))
		var off_screen := behind or not r.has_point(s)
		if not off_screen and px > 70.0 and not tactical:
			return # in plain sight: no bracket needed
		if off_screen: # held at the view's edge, pointing the way
			var c := size * 0.5
			var d := (s - c) * (-1.0 if behind else 1.0)
			if d.length() < 1.0:
				d = Vector2(0, 1)
			var k := minf(absf((r.size.x * 0.5) / maxf(absf(d.x), 0.01)), absf((r.size.y * 0.5) / maxf(absf(d.y), 0.01)))
			s = c + d * k
			s = s.clamp(r.position, r.end)
			half = 8.0
		elif tactical: # every hull at a fixed size on screen: a solid mark in its colour, whatever the distance
			half = clampf(px, 7.0, 160.0)
			draw_circle(s, maxf(4.0, minf(px, 12.0)), Color(col, 0.85))
		# the whole box between the panels
		half = minf(half, (bot_y - top_y) * 0.4)
		s.y = clampf(s.y, top_y + half + 4.0, bot_y - half - 4.0)
		var a := s - Vector2(half, half)
		var b := s + Vector2(half, half)
		var l := maxf(5.0, half * 0.35)
		for corner in [[a, Vector2(1, 0), Vector2(0, 1)], [Vector2(b.x, a.y), Vector2(-1, 0), Vector2(0, 1)],
				[Vector2(a.x, b.y), Vector2(1, 0), Vector2(0, -1)], [b, Vector2(-1, 0), Vector2(0, -1)]]:
			draw_line(corner[0], corner[0] + corner[1] * l, col, 1.6)
			draw_line(corner[0], corner[0] + corner[2] * l, col, 1.6)
		if pip != 0:
			var py := a.y - 6.0 if pip < 0 else b.y + 6.0
			draw_colored_polygon(PackedVector2Array([Vector2(s.x - 4, py), Vector2(s.x + 4, py), Vector2(s.x, py + (4.0 if pip > 0 else -4.0))]), col)
		if charge >= 0.0: # the USO's charge filling over its 6 steps
			var k := clampf(1.0 - charge / float(R.USO_CHARGE_STEPS), 0.0, 1.0)
			draw_rect(Rect2(Vector2(a.x, b.y + 4), Vector2((b.x - a.x) * k, 4)), Color(1.0, 0.5, 0.2))
			draw_rect(Rect2(Vector2(a.x, b.y + 4), Vector2(b.x - a.x, 4)), Color(1.0, 0.5, 0.2), false, 1.0)
		_label(Vector2(a.x, a.y - 5), text, font, fs, col, top_y, bot_y)
