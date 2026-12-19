extends Control
# The battle panel drawn as the project's own art: the same layout as the game's panel (UFOGRAPH/ICONS.BDY, the
# lower 320 x 56 of its picture), every plate, button, window and glyph in the same place and of the same size,
# in the same colours (the olive metal, the lavender buttons with navy glyphs), but drawn as smooth shapes at the
# size of the screen instead of the game's pixels enlarged. Nothing of the game's picture is used: the numbers below
# are positions in the game's 320 x 56 panel units, measured once from the picture, and the colours of its scheme.
#
# The control covers the panel; it draws at whatever size it is given (k = screen pixels to a panel unit).
# battle_controller.gd lays the click areas, the hand pictures and the text over it.

var depth := 1 # 0 on land: the windows are a dark red-brown there, as the game's palette has them; else near black

# The game's colours, as numbers.
const OLIVE := [Color8(255, 255, 123), Color8(239, 231, 107), Color8(227, 207, 95), Color8(211, 187, 79),
	Color8(179, 175, 7), Color8(155, 155, 7), Color8(131, 135, 7), Color8(107, 115, 0), Color8(83, 95, 0), Color8(55, 75, 0)]
const CREAM := Color8(255, 255, 199)
const WHITE := Color8(255, 255, 255)
const PALE := Color8(227, 227, 227)
const LAVENDER := Color8(191, 191, 215)
const LAV_DARK := Color8(135, 135, 179)
const STEEL := Color8(83, 111, 147)
const STEEL_2 := Color8(75, 107, 147)
const NAVY := Color8(23, 23, 99)
const BLACK := Color8(0, 0, 0)
const BROWN := Color8(99, 43, 0)

# The fourteen buttons: cells of 32 x 16 from x 48; the button face is 24 x 12, 4 in and 2 down in its cell.
const CELL_X := 48.0
const CELL_W := 32.0
const CELL_H := 16.0
# The small buttons under them (x, y, w, h), and what each shows.
const SMALL := [[43, 34, 10, 21, "spend"], [54, 34, 20, 10, "none"], [75, 34, 21, 10, "snap"],
	[54, 45, 20, 10, "aimed"], [75, 45, 21, 10, "auto"], [97, 34, 10, 21, "kneel_reserve"]]
const TOP_GLYPHS := ["unit_up", "view_up", "map", "inventory", "next", "layers", "end_turn"]
const LOW_GLYPHS := ["unit_down", "view_down", "kneel", "centre", "next_done", "options", "abort"]

var k := 1.0

func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE

func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED:
		queue_redraw()

func _window() -> Color:
	return Color8(35, 0, 0) if depth == 0 else Color8(4, 4, 14)

# --- Shapes in panel units ------------------------------------------------------------------------------------------

func _p(x: float, y: float) -> Vector2:
	return Vector2(x, y) * k

# The outline of a rounded rectangle in screen pixels. Its straight edges lie on whole pixels, so they come out sharp;
# only the corners are smoothed (the 2D multisampling of the project settings does that).
func _rrect_points(r: Rect2, rad: float) -> PackedVector2Array:
	var p0 := (r.position * k).round()
	var p1 := (r.end * k).round()
	var pr := Rect2(p0, p1 - p0)
	var pts := PackedVector2Array()
	var rpx := minf(rad * k, minf(pr.size.x, pr.size.y) * 0.5)
	if rpx < 0.5:
		return PackedVector2Array([pr.position, Vector2(pr.end.x, pr.position.y), pr.end, Vector2(pr.position.x, pr.end.y)])
	var steps := clampi(int(rpx), 3, 10)
	var corners := [[pr.position + Vector2(pr.size.x - rpx, rpx), -PI * 0.5],
		[pr.end - Vector2(rpx, rpx), 0.0],
		[pr.position + Vector2(rpx, pr.size.y - rpx), PI * 0.5],
		[pr.position + Vector2(rpx, rpx), PI]]
	for c in corners:
		for i in steps + 1:
			var ang: float = c[1] + PI * 0.5 * i / steps
			var v: Vector2 = c[0] + Vector2(cos(ang), sin(ang)) * rpx
			if pts.is_empty() or v.distance_to(pts[pts.size() - 1]) > 0.01:
				pts.append(v)
	if pts.size() > 2 and pts[0].distance_to(pts[pts.size() - 1]) <= 0.01:
		pts.remove_at(pts.size() - 1)
	return pts

# A rounded rectangle filled with a gradient from top to bottom, its edge smoothed.
func _fill(r: Rect2, rad: float, top: Color, bottom = null) -> void:
	if r.size.x <= 0.0 or r.size.y <= 0.0:
		return
	var low: Color = top if bottom == null else bottom
	var pts := _rrect_points(r, rad)
	var cols := PackedColorArray()
	for v in pts:
		cols.append(top.lerp(low, clampf((v.y / k - r.position.y) / r.size.y, 0.0, 1.0)))
	draw_polygon(pts, cols) # no feathered outline: its half-pixel blur is what made the edges soft

# Raised: lit from the top left, in shadow at the bottom right; the face between.
func _raised(r: Rect2, rad: float, light: Color, dark: Color, face_top: Color, face_bottom: Color, lw := 1.0, dw := 1.0) -> void:
	_fill(r, rad, light, light.lerp(dark, 0.5))
	_fill(Rect2(r.position + Vector2(lw, lw) * 0.6, r.size - Vector2(lw, lw) * 0.6), rad, light.lerp(dark, 0.4), dark)
	_fill(Rect2(r.position + Vector2(lw, lw), r.size - Vector2(lw + dw, lw + dw)), maxf(rad - lw, 0.4), face_top, face_bottom)

# Sunk: in shadow at the top left, lit at the bottom right.
func _sunk(r: Rect2, rad: float, dark: Color, light: Color, inside: Color, left := 1.0, top := 1.0, right := 1.0, bottom := 1.0) -> void:
	_fill(r, rad, dark, dark.lerp(light, 0.6))
	_fill(Rect2(r.position + Vector2(left * 0.5, top * 0.5), r.size - Vector2(left * 0.5, top * 0.5)), rad, dark.lerp(light, 0.5), light)
	var inner := Rect2(r.position + Vector2(left, top), r.size - Vector2(left + right, top + bottom))
	_fill(inner, maxf(rad - 1.0, 0.3), inside, inside.lightened(0.04))
	# a soft shadow under the top and left edges, inside
	_fill(Rect2(inner.position, Vector2(inner.size.x, 0.8)), 0.3, Color(0, 0, 0, 0.45), Color(0, 0, 0, 0.0))

func _line(a: Vector2, b: Vector2, colour: Color, w: float) -> void:
	var pa := (a * k).round()
	var pb := (b * k).round()
	var straight := pa.x == pb.x or pa.y == pb.y # an upright or level line lies on whole pixels: sharp, not smoothed
	var px := maxf(roundf(w * k), 1.0)
	if straight and int(px) % 2 == 1: # an odd width is centred on a pixel's middle
		var half := Vector2(0.5, 0.5)
		pa += half
		pb += half
	draw_line(pa, pb, colour, px, not straight)

# A tube: a raised round pipe along an axis-aligned path, its bends drawn as real elbows (a quarter turn about the
# inner corner) so the tube runs on without a knob or a step, its two ends rounded. Shaded by the way its surface
# faces, the light from the top left, as the panel's other metal is.
const _TUBE_LIGHT := Vector3(-0.45, -0.55, 0.70)

func _pipe(a: Vector2, b: Vector2, w := 2.2) -> void:
	_tube([a, b], w)

func _tube(path: Array, w: float) -> void:
	var ends := w * 0.5 + 0.3 # the tube stops at its two points, the ends rounded inside them
	_tube_layer(path, w * 0.5 + 0.3, ends, false) # the dark rim
	_tube_layer(path, w * 0.5, ends, true)

# The colour of the tube where its surface faces n (in the plane, length 0..1; the rest faces the viewer).
func _tube_colour(n: Vector2) -> Color:
	var l := Vector3(n.x, n.y, sqrt(maxf(0.0, 1.0 - n.length_squared()))).dot(_TUBE_LIGHT.normalized())
	if l < 0.55:
		return OLIVE[7].lerp(OLIVE[3], clampf((l + 0.6) / 1.15, 0.0, 1.0))
	return OLIVE[3].lerp(CREAM, clampf((l - 0.55) / 0.4, 0.0, 1.0))

func _tube_layer(path: Array, hw: float, ends: float, shaded: bool) -> void:
	var rim: Color = OLIVE[8]
	var strips := 8 if shaded else 1
	var arcs := 10
	var edges := [] # outlines, smoothed afterwards
	var n := path.size()
	for i in n - 1:
		var a: Vector2 = path[i]
		var b: Vector2 = path[i + 1]
		var d := (b - a).normalized()
		var side := Vector2(-d.y, d.x)
		var a2 := a + d * (hw if i > 0 else ends) # a bend takes the last half width of each straight
		var b2 := b - d * (hw if i < n - 2 else ends)
		for j in strips: # strips across the tube
			var s0 := -1.0 + 2.0 * j / strips
			var s1 := -1.0 + 2.0 * (j + 1) / strips
			var pts := PackedVector2Array([(a2 + side * s0 * hw) * k, (b2 + side * s0 * hw) * k, (b2 + side * s1 * hw) * k, (a2 + side * s1 * hw) * k])
			var c0: Color = _tube_colour(side * s0) if shaded else rim
			var c1: Color = _tube_colour(side * s1) if shaded else rim
			draw_polygon(pts, PackedColorArray([c0, c0, c1, c1]))
		if not shaded:
			edges.append(PackedVector2Array([(a2 + side * hw) * k, (b2 + side * hw) * k]))
			edges.append(PackedVector2Array([(a2 - side * hw) * k, (b2 - side * hw) * k]))
		if i < n - 2: # the elbow at b
			var d2 := ((path[i + 2] as Vector2) - b).normalized()
			var c := b - d * hw + d2 * hw # the inner corner
			var from := (-d2).angle()
			var sweep := wrapf(d.angle() - from, -PI, PI)
			for j in strips:
				var r0 := 2.0 * hw * j / strips
				var r1 := 2.0 * hw * (j + 1) / strips
				for q in arcs:
					var t0 := from + sweep * q / arcs
					var t1 := from + sweep * (q + 1) / arcs
					var u0 := Vector2(cos(t0), sin(t0))
					var u1 := Vector2(cos(t1), sin(t1))
					var pts := PackedVector2Array([(c + u0 * r0) * k, (c + u1 * r0) * k, (c + u1 * r1) * k, (c + u0 * r1) * k])
					var s0 := r0 / hw - 1.0
					var s1 := r1 / hw - 1.0
					if shaded:
						draw_polygon(pts, PackedColorArray([_tube_colour(u0 * s0), _tube_colour(u1 * s0), _tube_colour(u1 * s1), _tube_colour(u0 * s1)]))
					else:
						draw_polygon(pts, PackedColorArray([rim, rim, rim, rim]))
			if not shaded:
				var arc := PackedVector2Array()
				for q in arcs + 1:
					var t := from + sweep * q / arcs
					arc.append((c + Vector2(cos(t), sin(t)) * 2.0 * hw) * k)
				edges.append(arc)
	# the rounded ends
	for e in [[path[0], ((path[0] as Vector2) - (path[1] as Vector2)).normalized()], [path[n - 1], ((path[n - 1] as Vector2) - (path[n - 2] as Vector2)).normalized()]]:
		var out: Vector2 = e[1]
		var o: Vector2 = (e[0] as Vector2) - out * ends
		var base := out.angle() - PI * 0.5
		var arc := PackedVector2Array()
		for q in arcs:
			var t0 := base + PI * q / arcs
			var t1 := base + PI * (q + 1) / arcs
			var u0 := Vector2(cos(t0), sin(t0))
			var u1 := Vector2(cos(t1), sin(t1))
			var cs := [_tube_colour(Vector2.ZERO), _tube_colour(u0), _tube_colour(u1)] if shaded else [rim, rim, rim]
			draw_polygon(PackedVector2Array([o * k, (o + u0 * hw) * k, (o + u1 * hw) * k]), PackedColorArray(cs))
			arc.append((o + u0 * hw) * k)
		arc.append((o + Vector2(cos(base + PI), sin(base + PI)) * hw) * k)
		if not shaded:
			edges.append(arc)
	for e in edges:
		draw_polyline(e, rim, 1.0, true)

# --- The panel ------------------------------------------------------------------------------------------------------

func _draw() -> void:
	k = size.x / 320.0
	if k <= 0.0:
		return
	_draw_base()
	_draw_edges()
	_draw_hand_frame(3.0, 5.0)
	_draw_hand_frame(276.0, 278.0)
	_draw_lower_plate()
	_draw_display()
	for row in 2:
		for i in 7:
			_draw_plate(CELL_X + CELL_W * i + 2.0, CELL_H * row)
	_draw_pipes()
	for row in 2:
		for i in 7:
			var b := Rect2(CELL_X + CELL_W * i + 4.0, CELL_H * row + 2.0, 24.0, 12.0)
			_draw_button(b)
			_draw_glyph((TOP_GLYPHS if row == 0 else LOW_GLYPHS)[i], b.position)
	for s in SMALL:
		var b := Rect2(s[0], s[1], s[2], s[3])
		_draw_button(b)
		_draw_glyph(s[4], b.position)
	_draw_rank_slot()
	_draw_counters()
	_draw_level_box()

func _draw_base() -> void:
	_fill(Rect2(0, 0, 320, 56), 0.0, OLIVE[5], OLIVE[7])
	# the channels between the plates: a fine diagonal grain
	var step := 1.25
	var x := -56.0
	while x < 320.0:
		_grain(x, Color(OLIVE[3], 0.45), 0.28)
		_grain(x + 0.45, Color(OLIVE[8], 0.45), 0.22)
		x += step

func _grain(x: float, colour: Color, w: float) -> void: # a line up to the right from (x, 56), kept inside the panel
	var t0 := clampf(-x / 56.0, 0.0, 1.0)
	var t1 := clampf((319.6 - x) / 56.0, 0.0, 1.0)
	if t1 - t0 > 0.001:
		_line(Vector2(x + 56.0 * t0, 56.0 - 56.0 * t0), Vector2(x + 56.0 * t1, 56.0 - 56.0 * t1), colour, w)

func _draw_edges() -> void: # the strips at the two ends: navy with a chain of lavender links
	for x0 in [0.0, 317.0]:
		_fill(Rect2(x0, 0, 3, 56), 0.0, NAVY, BLACK.lerp(NAVY, 0.6))
		var y := 0.0
		while y < 56.0:
			_fill(Rect2(x0 + 0.35, y + 0.45, 1.9, 1.9), 0.6, LAVENDER, LAV_DARK)
			_line(Vector2(x0 + 0.6, y + 0.75), Vector2(x0 + 1.9, y + 0.75), Color(WHITE, 0.8), 0.25)
			y += 3.0
		var lit: float = x0 + (2.55 if x0 == 0.0 else 0.4)
		_line(Vector2(lit, 0), Vector2(lit, 56), Color(PALE, 0.9), 0.35)

# A hand: a raised olive frame, a window sunk in it, 32 x 48 inside.
func _draw_hand_frame(x: float, win_x: float) -> void:
	var right := x == 276.0
	_raised(Rect2(x, 0, 41, 56), 2.0, CREAM if right else OLIVE[0], OLIVE[9], OLIVE[2] if right else OLIVE[3], OLIVE[5], 1.0, 1.4)
	var win := Rect2(win_x, 2, 36, 51)
	var inside := _window()
	_sunk(win, 1.2, STEEL, PALE, inside, 3.0 if not right else 2.0, 2.0, 1.0 if not right else 2.0, 1.0)
	if not right: # the game's left window is lit lavender down its left side
		_fill(Rect2(win.position.x, win.position.y + 1.2, 1.4, win.size.y - 2.4), 0.4, Color(LAV_DARK, 0.9), Color(LAVENDER, 0.9))

func _draw_lower_plate() -> void: # under the buttons: the plate with the small buttons and the rank
	_raised(Rect2(40, 31.4, 93, 24.6), 1.2, OLIVE[0], OLIVE[9], OLIVE[4], OLIVE[6], 1.2, 1.4)
	_line(Vector2(41.6, 33.5), Vector2(41.6, 55.2), Color(OLIVE[2], 0.9), 0.5) # the rib on its left

func _draw_display() -> void: # the window with the name, the numbers and the bars
	var inside := _window()
	_fill(Rect2(132, 31.4, 141, 24.6), 0.8, OLIVE[9], OLIVE[8])
	_fill(Rect2(133, 32.2, 139, 23.8), 0.6, inside, inside.lightened(0.03))
	_fill(Rect2(133, 32.2, 139, 1.0), 0.2, Color(0, 0, 0, 0.5), Color(0, 0, 0, 0))
	_fill(Rect2(272, 31.4, 4.5, 24.6), 0.0, OLIVE[5], OLIVE[6]) # between it and the right hand: olive, lit at its left edge
	_line(Vector2(272.55, 31.8), Vector2(272.55, 55.6), Color(CREAM, 0.95), 0.6)
	_line(Vector2(275.6, 31.8), Vector2(275.6, 55.6), Color(OLIVE[8], 0.8), 0.5)
	# the bars' track: lines on every other row, a mark every five units
	var grid := Color(NAVY, 0.95)
	var tick := STEEL_2
	for row in 8:
		var y := 41.5 + row * 2.0
		_line(Vector2(172, y), Vector2(271.6, y), grid, 0.42)
	var x := 176.5
	while x < 272.0:
		_line(Vector2(x, 41.2), Vector2(x, 55.8), Color(NAVY, 0.85), 0.32)
		for row in 8:
			draw_circle(_p(x, 41.5 + row * 2.0), 0.36 * k, tick, true, -1.0, true)
		x += 5.0
	# the four lights at the start of the bars: time units, energy, health, morale
	var lights := [OLIVE[4], Color8(247, 107, 0), Color8(219, 19, 19), Color8(143, 67, 167)]
	for i in 4:
		_fill(Rect2(170, 41 + i * 4.0, 2, 3), 0.5, lights[i].lightened(0.35), lights[i].darkened(0.3))
	_draw_logo(Rect2(200, 40, 44, 16))

func _draw_logo(r: Rect2) -> void: # X-COM, faint on the track
	var c := Color(NAVY, 0.9)
	var mid := r.position + Vector2(17, 8)
	# the box it sits in
	var box := Rect2(r.position.x, r.position.y + 4.2, r.size.x, 8.6)
	for side in [[box.position, box.position + Vector2(box.size.x, 0)], [box.position + Vector2(0, box.size.y), box.end],
			[box.position, box.position + Vector2(0, box.size.y)], [box.position + Vector2(box.size.x, 0), box.end]]:
		_line(side[0], side[1], c, 0.7)
	_fill(Rect2(box.position + Vector2(0.4, 0.4), box.size - Vector2(0.8, 0.8)), 0.4, _window())
	# two chevrons
	for dx in [2.5, 5.5]:
		var p := r.position + Vector2(dx, 8.5)
		draw_colored_polygon(PackedVector2Array([_p(p.x, p.y - 2.4), _p(p.x + 2.6, p.y), _p(p.x, p.y + 2.4), _p(p.x + 1.1, p.y)]), c)
	# the X, standing out of the box
	var x_pts := [Vector2(-6, -8), Vector2(-3.4, -8), Vector2(0, -2.6), Vector2(3.4, -8), Vector2(6, -8), Vector2(1.6, 0),
		Vector2(6, 8), Vector2(3.4, 8), Vector2(0, 2.6), Vector2(-3.4, 8), Vector2(-6, 8), Vector2(-1.6, 0)]
	var poly := PackedVector2Array()
	for v in x_pts:
		poly.append((mid + v * Vector2(0.85, 0.98)) * k)
	draw_colored_polygon(poly, c)
	poly.append(poly[0])
	draw_polyline(poly, c, 1.0, true)
	# COM
	var font := ThemeDB.fallback_font
	var fs := int(round(6.4 * k))
	var at := _p(r.position.x + 23.4, r.position.y + 10.9)
	draw_string(font, at, "COM", HORIZONTAL_ALIGNMENT_LEFT, -1, fs, c)
	draw_string_outline(font, at, "COM", HORIZONTAL_ALIGNMENT_LEFT, -1, fs, maxi(1, int(0.5 * k)), c)

# The raised plate a button of the upper rows sits in: 28 x 16.
func _draw_plate(x: float, y: float) -> void:
	_raised(Rect2(x - 0.2, y + 0.1, 28.6, 15.8), 2.4, CREAM, OLIVE[9], OLIVE[2], OLIVE[5], 1.1, 1.5)

func _draw_pipes() -> void:
	# from the left hand's frame to the first column, and up between them
	_pipe(Vector2(42.5, 4.5), Vector2(50.5, 4.5))
	_pipe(Vector2(42.5, 20.5), Vector2(50.5, 20.5))
	_pipe(Vector2(42.0, 3.6), Vector2(42.0, 21.4), 1.8)
	# between some of the columns, as on the game's panel
	_tube([Vector2(111.0, 3.0), Vector2(111.0, 22.0), Vector2(113.5, 22.0), Vector2(113.5, 31.0)], 2.0)
	_tube([Vector2(143.5, 2.0), Vector2(143.5, 12.0), Vector2(146.0, 12.0), Vector2(146.0, 30.0)], 2.0)
	_pipe(Vector2(207.5, 2.0), Vector2(207.5, 30.0), 2.0)
	_tube([Vector2(240.0, 3.0), Vector2(240.0, 10.5), Vector2(242.5, 10.5), Vector2(242.5, 29.0)], 2.0)
	# from the last column to the right hand's frame, round the level box
	_pipe(Vector2(270.5, 8.0), Vector2(276.5, 8.0))
	_pipe(Vector2(270.5, 23.5), Vector2(276.5, 23.5))

func _draw_level_box() -> void: # the small box at the end of the upper rows
	var r := Rect2(269.6, 11.0, 4.8, 7.2)
	_fill(r, 0.8, NAVY, BLACK)
	_fill(Rect2(r.position + Vector2(0.6, 0.6), r.size - Vector2(1.2, 1.2)), 0.5, LAVENDER, LAV_DARK)
	var c := Color(STEEL, 0.9) # an unlit digit
	_line(Vector2(271.0, 12.6), Vector2(273.0, 12.6), c, 0.4)
	_line(Vector2(271.0, 14.6), Vector2(273.0, 14.6), c, 0.4)
	_line(Vector2(271.0, 16.6), Vector2(273.0, 16.6), c, 0.4)
	_line(Vector2(271.0, 12.6), Vector2(271.0, 16.6), c, 0.4)
	_line(Vector2(273.0, 12.6), Vector2(273.0, 16.6), c, 0.4)

func _draw_rank_slot() -> void: # where the rank badge goes: steel blue, sunk, with marks at two corners
	var r := Rect2(109, 34, 22, 21)
	_sunk(Rect2(r.position - Vector2(0.6, 0.6), r.size + Vector2(1.2, 1.2)), 0.8, OLIVE[9], OLIVE[2], STEEL_2, 0.6, 0.6, 0.6, 0.6)
	_fill(r, 0.6, STEEL_2.lightened(0.06), STEEL_2.darkened(0.08))
	var m := Color(LAVENDER, 0.9)
	_line(Vector2(110.2, 35.6), Vector2(113.0, 35.6), m, 0.45)
	_line(Vector2(110.2, 35.6), Vector2(110.2, 37.8), m, 0.45)
	var d := Color(STEEL.darkened(0.25), 1.0)
	_line(Vector2(124.0, 53.4), Vector2(129.8, 53.4), d, 0.45)
	_line(Vector2(129.8, 49.6), Vector2(129.8, 53.4), d, 0.45)

func _draw_counters() -> void: # the four numbers: time units, energy, health, morale
	var sets := [[134, 41, OLIVE[3], OLIVE[6], OLIVE[9], OLIVE[5]], [152, 41, Color8(255, 175, 11), Color8(247, 91, 0), Color8(159, 71, 0), Color8(255, 140, 20)],
		[134, 49, Color8(255, 27, 27), Color8(183, 15, 15), Color8(107, 0, 0), Color8(219, 40, 40)],
		[152, 49, Color8(187, 127, 207), Color8(143, 67, 167), Color8(83, 43, 95), Color8(110, 120, 170)]]
	for s in sets:
		var r := Rect2(s[0], s[1], 17, 7)
		_fill(r, 0.7, s[2], s[4])
		_fill(Rect2(r.position + Vector2(0.5, 0.5), r.size - Vector2(1.0, 1.0)), 0.5, s[3].lightened(0.08), s[3].darkened(0.12))
		_line(r.position + Vector2(0.9, 0.7), r.position + Vector2(r.size.x - 0.9, 0.7), Color(s[2].lightened(0.4), 0.8), 0.3)
		# three unlit digits behind the number
		var c := Color(s[5], 0.55)
		for d in 3:
			var x: float = s[0] + 3.4 + d * 4.0
			var y: float = s[1] + 1.4
			for seg in [[0, 0, 2, 0], [0, 2.1, 2, 2.1], [0, 4.2, 2, 4.2], [0, 0, 0, 4.2], [2, 0, 2, 4.2]]:
				_line(Vector2(x + seg[0], y + seg[1]), Vector2(x + seg[2], y + seg[3]), c, 0.38)

# A button: a dark rim with the brown of the socket showing at the middle of each side, the lavender face lit from the top left.
func _draw_button(b: Rect2) -> void:
	_fill(b, 1.8, Color8(30, 22, 50), BLACK)
	var brown := Color(BROWN.lightened(0.1), 0.95)
	var mx := b.position.x + b.size.x * 0.5
	var my := b.position.y + b.size.y * 0.5
	var span_x := b.size.x * 0.22
	var span_y := b.size.y * 0.22
	_fill(Rect2(mx - span_x, b.position.y + 0.05, span_x * 2.0, 0.75), 0.3, brown, BROWN.darkened(0.3))
	_fill(Rect2(mx - span_x * 0.7, b.end.y - 0.8, span_x * 1.4, 0.75), 0.3, brown, BROWN.darkened(0.3))
	_fill(Rect2(b.position.x + 0.05, my - span_y, 0.75, span_y * 2.0), 0.3, brown, BROWN.darkened(0.3))
	_fill(Rect2(b.end.x - 0.8, my - span_y, 0.75, span_y * 2.0), 0.3, brown, BROWN.darkened(0.3))
	# the steel corners
	for c in [b.position, Vector2(b.end.x, b.position.y), Vector2(b.position.x, b.end.y), b.end]:
		draw_circle(_p(c.x + (0.75 if c.x == b.position.x else -0.75), c.y + (0.75 if c.y == b.position.y else -0.75)), 0.55 * k, Color(STEEL, 0.9), true, -1.0, true)
	var face := Rect2(b.position + Vector2(1, 1), b.size - Vector2(2, 2))
	_fill(face, 1.0, LAV_DARK, LAV_DARK) # the shade at the bottom and right
	_fill(Rect2(face.position, face.size - Vector2(0.7, 0.7)), 1.0, WHITE, PALE) # the light at the top and left
	_fill(Rect2(face.position + Vector2(0.7, 0.75), face.size - Vector2(1.4, 1.5)), 0.7, LAVENDER.lightened(0.08), LAVENDER.darkened(0.04))

# --- The glyphs: engraved navy shapes with a lit edge to the right and below ---------------------------------------
# Each is a list of shapes in units from the button's top left: ["poly", points], ["circle", centre, r],
# ["ring", centre, r, width], ["line", a, b, width], ["text", position, text, size].

func _draw_glyph(name: String, at: Vector2) -> void:
	var shapes := _glyph(name)
	var px := maxf(1.0, roundf(k * 0.25)) / k # one screen pixel (more on a big panel), in panel units
	_shapes(shapes, at + Vector2(px, px), Color(WHITE, 0.85)) # the lit edge: a whole pixel off, sharp
	_shapes(shapes, at - Vector2(px, 0.0), Color(LAV_DARK, 0.9)) # the shadow
	_shapes(shapes, at, NAVY)

func _shapes(shapes: Array, at: Vector2, colour: Color) -> void:
	for s in shapes:
		match s[0]:
			"poly":
				var pts := PackedVector2Array()
				for v in s[1]:
					pts.append(((at + v) * k).round()) # on whole pixels: straight edges sharp
				draw_colored_polygon(pts, colour)
			"circle":
				draw_circle((at + s[1]) * k, s[2] * k, colour, true, -1.0, true)
			"ring":
				draw_arc((at + s[1]) * k, s[2] * k, 0.0, TAU, 40, colour, s[3] * k, true)
			"line":
				_line(at + s[1], at + s[2], colour, s[3])
			"text":
				var font := ThemeDB.fallback_font
				var fs := int(round(s[3] * k))
				var w := font.get_string_size(s[2], HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
				var p: Vector2 = (at + s[1]) * k - Vector2(w * 0.5, 0)
				draw_string(font, p, s[2], HORIZONTAL_ALIGNMENT_LEFT, -1, fs, colour)
				draw_string_outline(font, p, s[2], HORIZONTAL_ALIGNMENT_LEFT, -1, fs, maxi(1, int(round(0.55 * k))), colour)

# A standing aquanaut, 8 high, cx its middle, top its head.
func _man(cx: float, top: float, h := 8.0) -> Array:
	var s := h / 8.0
	var pts := []
	for v in [[-0.5, 2.1], [0.5, 2.1], [1.05, 3.1], [0.8, 6.4], [1.65, 7.25], [1.65, 8.0], [-1.65, 8.0], [-1.65, 7.25], [-0.8, 6.4], [-1.05, 3.1]]:
		pts.append(Vector2(cx + v[0] * s, top + v[1] * s))
	return [["circle", Vector2(cx, top + 1.05 * s), 0.98 * s], ["poly", pts]]

# Kneeling, facing right.
func _kneeler(cx: float, top: float) -> Array:
	return [["circle", Vector2(cx + 0.2, top + 2.1), 1.05],
		["poly", [Vector2(cx - 0.9, top + 3.2), Vector2(cx + 1.2, top + 3.2), Vector2(cx + 0.9, top + 5.9), Vector2(cx - 1.1, top + 5.9)]],
		["line", Vector2(cx + 0.2, top + 5.4), Vector2(cx + 2.4, top + 5.6), 1.15],
		["line", Vector2(cx + 2.4, top + 5.6), Vector2(cx + 2.4, top + 8.0), 1.1],
		["line", Vector2(cx - 0.4, top + 5.6), Vector2(cx - 0.6, top + 7.6), 1.1],
		["line", Vector2(cx - 0.6, top + 7.6), Vector2(cx - 2.5, top + 7.7), 1.0],
		["line", Vector2(cx + 0.6, top + 3.9), Vector2(cx + 2.0, top + 4.9), 0.8]]

func _runner(cx: float, top: float) -> Array:
	return [["circle", Vector2(cx + 0.7, top + 1.1), 1.05],
		["line", Vector2(cx + 0.4, top + 2.4), Vector2(cx - 0.4, top + 5.3), 1.5],
		["line", Vector2(cx - 0.4, top + 5.2), Vector2(cx + 1.6, top + 6.6), 1.0],
		["line", Vector2(cx + 1.6, top + 6.6), Vector2(cx + 1.3, top + 8.0), 1.0],
		["line", Vector2(cx - 0.4, top + 5.2), Vector2(cx - 2.2, top + 7.8), 1.0],
		["line", Vector2(cx + 0.2, top + 3.2), Vector2(cx + 2.0, top + 4.3), 0.8],
		["line", Vector2(cx + 0.2, top + 3.2), Vector2(cx - 1.9, top + 3.9), 0.8]]

# Aiming to the right: a man with a gun held out, `reach` long.
func _shooter(cx: float, top: float, reach: float) -> Array:
	var s := _man(cx, top, 6.6)
	s.append(["line", Vector2(cx - 0.2, top + 3.0), Vector2(cx + reach, top + 3.0), 0.95])
	return s

func _tri(a: Vector2, b: Vector2, c: Vector2) -> Array:
	return ["poly", [a, b, c]]

func _ladder(x: float, y: float) -> Array: # the levels: two rails and three rungs
	return [["line", Vector2(x, y), Vector2(x, y + 7.2), 1.0], ["line", Vector2(x + 4, y), Vector2(x + 4, y + 7.2), 1.0],
		["line", Vector2(x, y + 1.4), Vector2(x + 4, y + 1.4), 0.9], ["line", Vector2(x, y + 3.5), Vector2(x + 4, y + 3.5), 0.9],
		["line", Vector2(x, y + 5.6), Vector2(x + 4, y + 5.6), 0.9]]

func _glyph(name: String) -> Array:
	var g := []
	match name:
		"unit_up":
			g.append(_tri(Vector2(3.4, 7.8), Vector2(7.3, 4.1), Vector2(11.2, 7.8)))
			g.append_array(_man(16.6, 2.0))
		"unit_down":
			g.append(_tri(Vector2(3.4, 4.2), Vector2(11.2, 4.2), Vector2(7.3, 7.9)))
			g.append_array(_man(16.6, 2.0))
		"view_up":
			g.append(_tri(Vector2(3.4, 7.8), Vector2(7.3, 4.1), Vector2(11.2, 7.8)))
			g.append_array(_ladder(15.5, 2.9))
		"view_down":
			g.append(_tri(Vector2(3.4, 4.2), Vector2(11.2, 4.2), Vector2(7.3, 7.9)))
			g.append_array(_ladder(15.5, 2.9))
		"map": # the map: a chequered sheet and a frame
			for gy in 3:
				for gx in 3:
					if (gx + gy) % 2 == 0:
						g.append(["poly", [Vector2(6 + gx * 2.1, 2.2 + gy * 2.1), Vector2(7.9 + gx * 2.1, 2.2 + gy * 2.1), Vector2(7.9 + gx * 2.1, 4.1 + gy * 2.1), Vector2(6 + gx * 2.1, 4.1 + gy * 2.1)]])
			for e in [[Vector2(6, 2.2), Vector2(12.3, 2.2)], [Vector2(6, 2.2), Vector2(6, 8.5)], [Vector2(6, 8.5), Vector2(11.5, 8.5)]]:
				g.append(["line", e[0], e[1], 0.55])
			for e in [[Vector2(11.6, 4.6), Vector2(17.8, 4.6)], [Vector2(17.8, 4.6), Vector2(17.8, 9.6)], [Vector2(11.0, 9.6), Vector2(17.8, 9.6)], [Vector2(11.6, 4.6), Vector2(11.6, 6.0)]]:
				g.append(["line", e[0], e[1], 0.85])
		"inventory":
			g.append_array(_man(12.0, 2.0))
		"next":
			g.append_array(_man(4.5, 2.0))
			g.append(_tri(Vector2(10.0, 3.3), Vector2(13.0, 5.5), Vector2(10.0, 7.7)))
			g.append_array(_man(18.2, 2.0))
		"layers": # all the levels: planes one over the other
			for i in 3:
				var y := 3.4 + i * 2.2
				var w := 4.6 - absf(i - 1) * 1.4
				g.append(["poly", [Vector2(9.0 - w, y + 0.0), Vector2(9.0, y - 1.05), Vector2(9.0 + w, y), Vector2(9.0, y + 1.05)]])
			g.append(["line", Vector2(2.6, 5.6), Vector2(4.0, 5.6), 0.9])
			g.append(["line", Vector2(14.0, 5.6), Vector2(15.4, 5.6), 0.9])
		"end_turn": # stop: a ring with a bar across it
			g.append(["ring", Vector2(12.5, 6.0), 3.35, 1.3])
			g.append(["line", Vector2(14.7, 3.8), Vector2(10.3, 8.2), 1.25])
		"kneel":
			g.append_array(_man(4.8, 2.0))
			g.append(["line", Vector2(13.6, 2.6), Vector2(8.4, 9.4), 0.9])
			g.append_array(_kneeler(17.0, 2.0))
		"centre":
			g.append(_tri(Vector2(3.6, 3.2), Vector2(6.6, 5.5), Vector2(3.6, 7.8)))
			g.append_array(_man(11.5, 2.0))
			g.append(_tri(Vector2(19.4, 3.2), Vector2(16.4, 5.5), Vector2(19.4, 7.8)))
		"next_done":
			g.append_array(_kneeler(4.6, 2.0))
			g.append(_tri(Vector2(10.0, 3.3), Vector2(13.0, 5.5), Vector2(10.0, 7.7)))
			g.append_array(_man(18.2, 2.0))
		"options":
			g.append(["text", Vector2(12.0, 9.7), "?", 9.2])
		"abort": # the craft, and going up into it
			g.append(["poly", [Vector2(3.0, 4.4), Vector2(5.4, 2.9), Vector2(13.6, 2.9), Vector2(15.2, 1.5), Vector2(17.6, 1.5), Vector2(16.6, 3.2), Vector2(17.4, 4.4), Vector2(11.6, 5.1), Vector2(8.6, 5.1)]])
			g.append(["line", Vector2(6.5, 4.8), Vector2(5.6, 6.0), 0.7])
			g.append(["line", Vector2(14.0, 4.8), Vector2(14.9, 6.0), 0.7])
			g.append(_tri(Vector2(8.3, 9.6), Vector2(10.3, 6.4), Vector2(12.3, 9.6)))
		"spend": # the rest of the time units given away: a runner over a stopwatch
			g.append_array(_runner(4.4, 1.6))
			g.append(["ring", Vector2(4.6, 15.0), 2.35, 0.95])
			g.append(["line", Vector2(4.6, 15.0), Vector2(4.6, 13.4), 0.7])
			g.append(["line", Vector2(4.6, 15.0), Vector2(5.8, 15.6), 0.7])
			g.append(["line", Vector2(3.8, 12.0), Vector2(5.4, 12.0), 0.8])
		"none": # walk freely: the long arrow
			g.append(["poly", [Vector2(2.4, 4.2), Vector2(13.4, 4.2), Vector2(13.4, 2.5), Vector2(17.8, 5.0), Vector2(13.4, 7.5), Vector2(13.4, 5.8), Vector2(2.4, 5.8)]])
		"snap":
			g.append(_tri(Vector2(4.6, 2.4), Vector2(7.4, 5.0), Vector2(4.6, 7.6)))
			g.append_array(_shooter(11.4, 1.6, 3.6))
			g.append(["circle", Vector2(17.4, 4.6), 0.65])
		"aimed":
			g.append(_tri(Vector2(1.8, 2.4), Vector2(4.4, 5.0), Vector2(1.8, 7.6)))
			g.append_array(_shooter(8.2, 1.6, 5.2))
			g.append(["circle", Vector2(16.4, 4.6), 0.65])
		"auto":
			g.append(_tri(Vector2(1.8, 2.4), Vector2(4.4, 5.0), Vector2(1.8, 7.6)))
			g.append_array(_shooter(8.2, 1.6, 5.2))
			g.append(["circle", Vector2(15.8, 4.6), 0.65])
			g.append(["circle", Vector2(17.8, 4.6), 0.65])
		"kneel_reserve": # time kept for kneeling: down, and a kneeling man
			g.append(_tri(Vector2(2.0, 4.6), Vector2(8.0, 4.6), Vector2(5.0, 7.4)))
			g.append_array(_kneeler(4.6, 9.0))
	return g

# --- The bars -------------------------------------------------------------------------------------------------------
# Time units (row 41) and health (row 49) from x 170, a unit to a point up to 101: the most as an outline, what is
# left filled in, as the game draws them, but smooth and shaded.
static func draw_bars(ci: CanvasItem, scale: float, bars: Array) -> void:
	for bar in bars: # [row, now, most, edge colour, fill colour]
		var most := mini(int(bar[2]), 101)
		var now := clampi(int(bar[1]), 0, most)
		var y: float = bar[0]
		var edge: Color = bar[3]
		var fill: Color = bar[4]
		if most <= 0:
			continue
		var outline := Rect2(Vector2(170, y + 0.15) * scale, Vector2(most + 0.7, 2.7) * scale)
		var box := StyleBoxFlat.new()
		box.bg_color = Color(0, 0, 0, 0.35)
		box.border_color = edge
		box.set_border_width_all(maxi(1, int(round(0.45 * scale))))
		box.set_corner_radius_all(int(round(0.6 * scale)))
		box.anti_aliasing = true
		ci.draw_style_box(box, outline)
		if now > 0:
			var r := Rect2(Vector2(170.45, y + 0.7) * scale, Vector2(now - 0.2, 1.6) * scale)
			var pts := PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)])
			var top := fill.lightened(0.45)
			var low := fill.darkened(0.25)
			ci.draw_polygon(pts, PackedColorArray([top, top, low, low]))
			ci.draw_line(r.position + Vector2(0, r.size.y * 0.3), Vector2(r.end.x, r.position.y + r.size.y * 0.3), Color(1, 1, 1, 0.35), maxf(1.0, 0.25 * scale), true)
