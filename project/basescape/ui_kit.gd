extends RefCounted
## The original's look for the base screens, read from the player's own game files each time they are needed and
## never stored: the palettes (GEODATA/PALETTES.DAT, and the background blocks in BACKPALS.DAT), the two fonts
## (SMALLSET.DAT 8 x 9, BIGLETS.DAT 16 x 16, 173 letters from "!" on), the screens' background pictures
## (GEOGRAPH/BACKnn.SCR, 320 x 200) and the base's pieces (GEOGRAPH/BASEBITS.PCK).
##
## A screen is laid out on the game's 320 x 200 screen, in the game's places and colours (colour numbers of one
## palette, shades found by adding to a base colour as the game does), but drawn by us at the window's full
## resolution: each call below records what to draw on a Canvas, and draw_canvas() draws it at any size. Frames,
## buttons, bars and letters are our own crisp drawing in the game's colours; the game's pictures (the screens'
## backgrounds, the base's pieces) are shown with their pixels kept square and sharp, not smoothed.

const TFTD_ROOT := "C:/Program Files (x86)/Steam/steamapps/common/X-COM Terror from the Deep/TFD"
const W := 320
const H := 200
const PAL_GEOSCAPE := 0
const PAL_BASESCAPE := 1
const PAL_GRAPHS := 2
const FIRST_CHAR := 33 # the fonts begin with "!"

static var _palettes := PackedByteArray()
static var _backpals := PackedByteArray()
static var _fonts := {} # "small" / "big" -> {w, h, data, widths}
static var _scr := {} # file -> PackedByteArray
static var _bits: Array = [] # BASEBITS frames: {w, h, data (colour numbers, 0 clear)}
static var ok := false

static func root() -> String:
	return TFTD_ROOT

## Reads what the screens need; false if the game's files are not where they should be.
static func load_files() -> bool:
	if ok:
		return true
	_palettes = FileAccess.get_file_as_bytes(TFTD_ROOT.path_join("GEODATA/PALETTES.DAT"))
	_backpals = FileAccess.get_file_as_bytes(TFTD_ROOT.path_join("GEODATA/BACKPALS.DAT"))
	if _palettes.size() < 774 or _backpals.size() < 384:
		return false
	_fonts["small"] = _font("GEODATA/SMALLSET.DAT", 8, 9)
	_fonts["big"] = _font("GEODATA/BIGLETS.DAT", 16, 16)
	_bits = _pck("GEOGRAPH/BASEBITS.PCK", "GEOGRAPH/BASEBITS.TAB", 32, 40)
	ok = not _fonts.small.data.is_empty() and not _fonts.big.data.is_empty()
	return ok

## A palette as 256 colours: one of the five in PALETTES.DAT (6-bit values, 768 bytes and 6 more each), with one of
## the eight blocks of BACKPALS.DAT laid over colours 224 to 239 for the background pictures, as the game does.
static func palette(which: int, backpal := -1) -> PackedColorArray:
	var out := PackedColorArray()
	out.resize(256)
	var base := which * 774
	for i in 256:
		var o := base + i * 3
		out[i] = Color8(mini(255, _palettes[o] * 4), mini(255, _palettes[o + 1] * 4), mini(255, _palettes[o + 2] * 4))
	if backpal >= 0:
		for i in 16:
			var o := backpal * 48 + i * 3
			out[224 + i] = Color8(mini(255, _backpals[o] * 4), mini(255, _backpals[o + 1] * 4), mini(255, _backpals[o + 2] * 4))
	return out

static func _font(file: String, w: int, h: int) -> Dictionary:
	var data := FileAccess.get_file_as_bytes(TFTD_ROOT.path_join(file))
	var count := data.size() / (w * h)
	var widths := PackedInt32Array()
	var lefts := PackedInt32Array()
	for g in count:
		var lo := w
		var hi := -1
		for y in h:
			for x in w:
				if data[(g * h + y) * w + x] != 0:
					lo = mini(lo, x)
					hi = maxi(hi, x)
		widths.append(hi - lo + 1 if hi >= 0 else 0)
		lefts.append(lo if hi >= 0 else 0)
	return {"w": w, "h": h, "data": data, "widths": widths, "lefts": lefts, "count": count}

## A PCK picture set: each frame's first byte skips whole rows; then 0xFE n skips n pixels, 0xFF ends, anything else
## is a colour. TAB gives each frame's start (2-byte offsets here).
static func _pck(pck_file: String, tab_file: String, w: int, h: int) -> Array:
	var pck := FileAccess.get_file_as_bytes(TFTD_ROOT.path_join(pck_file))
	var tab := FileAccess.get_file_as_bytes(TFTD_ROOT.path_join(tab_file))
	var frames := []
	var n := tab.size() / 2
	for f in n:
		var start := tab.decode_u16(f * 2)
		var end := tab.decode_u16((f + 1) * 2) if f + 1 < n else pck.size()
		var px := PackedByteArray()
		px.resize(w * h)
		var pos := pck[start] * w
		var p := start + 1
		while p < end:
			var b := pck[p]
			p += 1
			if b == 0xFF:
				break
			if b == 0xFE:
				pos += pck[p]
				p += 1
				continue
			if pos < w * h:
				px[pos] = b
			pos += 1
		frames.append({"w": w, "h": h, "data": px})
	return frames

static func bit(i: int) -> Dictionary:
	return _bits[i] if i >= 0 and i < _bits.size() else {}

static func scr(file: String) -> PackedByteArray:
	if not _scr.has(file):
		_scr[file] = FileAccess.get_file_as_bytes(TFTD_ROOT.path_join("GEOGRAPH").path_join(file))
	return _scr[file]

# ---- what a screen holds ----

## What a page draws, in order, on the game's 320 x 200 screen.
class Canvas extends RefCounted:
	var cmds: Array = []

static func blank() -> Canvas:
	return Canvas.new()

static func fill(cv: Canvas, x: float, y: float, w: float, h: float, c: int) -> void:
	cv.cmds.append(["fill", Rect2(x, y, w, h), c])

static func frame_rect(cv: Canvas, x: float, y: float, w: float, h: float, c: int) -> void:
	cv.cmds.append(["frame", Rect2(x, y, w, h), c])

## The picture of a screen (BACKnn.SCR) inside a rectangle, fixed to the screen's corner as the game has it.
static func picture(cv: Canvas, file: String, x: float, y: float, w: float, h: float) -> void:
	cv.cmds.append(["picture", Rect2(x, y, w, h), file])

## A window: its picture inside a bevelled frame in the shades of colour c (the game's five-line frame, redrawn).
static func window(cv: Canvas, x: float, y: float, w: float, h: float, c: int, back := "") -> void:
	if back != "":
		picture(cv, back, x + 4, y + 4, w - 8, h - 8)
	else:
		fill(cv, x + 4, y + 4, w - 8, h - 8, 0)
	cv.cmds.append(["window", Rect2(x, y, w, h), c])

## A button in the shades of colour c: a face lit from above, rimmed. Pressed, its colours turn over about the face's,
## as the game turns them: the light rims dark and the dark light, the label in the dark shades, nothing moved.
static func button(cv: Canvas, x: float, y: float, w: float, h: float, c: int, label: String, pressed := false) -> void:
	cv.cmds.append(["button", Rect2(x, y, w, h), c, pressed])
	text(cv, x, y, w, h, label, c, false, 1, 1, pressed)

## A small button with an arrow on it: dir "up", "down", "left" or "right". Pressed, its colours turn over as a
## button's do, the arrow dark on it.
static func arrow_button(cv: Canvas, x: float, y: float, w: float, h: float, c: int, dir: String, pressed := false) -> void:
	cv.cmds.append(["button", Rect2(x, y, w, h), c, pressed])
	cv.cmds.append(["arrow", Rect2(x, y, w, h), c + (5 if pressed else 0), dir])

## The row of a list under the mouse, lit as the game lights it: the window's picture behind it ten shades brighter
## (the pictures' colours, 224 to 239, run from bright to dark; a colour less 10, no brighter than 224).
static func highlight(cv: Canvas, x: float, y: float, w: float, h: float) -> void:
	cv.cmds.append(["lit", Rect2(x, y, w, h)])

## Text, in the small or the big size of the game's two fonts (9 and 16 of its pixels high), in the shades of c.
## halign: 0 left, 1 centre, 2 right; valign: 0 top, 1 middle. A line too wide for the big size falls to the small.
## px, if given, is the letters' size in the game's pixels in place of the small size's (a label in a narrow button).
static func text(cv: Canvas, x: float, y: float, w: float, h: float, s: String, c: int, big := false, halign := 0,
		valign := 0, inverted := false, px := 0.0) -> void:
	if s == "":
		return
	if big and w > 0 and text_width(s, true) > w:
		big = false
	if big:
		px = 0.0
	var lh := 16.0 if big else 9.0
	var lw := text_width(s, big) * (px / SMALL_PX if px > 0.0 else 1.0)
	var tx := x + ((w - lw) / 2.0 if halign == 1 else (w - lw if halign == 2 else 0.0))
	var ty := y + ((h - lh) / 2.0 if valign == 1 else 0.0)
	cv.cmds.append(["text", Vector2(tx, ty), s, c, big, inverted, px])

## Text broken into lines of the box's width at the spaces, in the small size, as the game's column headings.
static func text_wrapped(cv: Canvas, x: float, y: float, w: float, s: String, c: int, halign := 0) -> void:
	var line := ""
	var row := 0
	for word in s.split(" "):
		var t := word if line == "" else line + " " + word
		if text_width(t) > w and line != "":
			text(cv, x, y + row * 9, w, 9, line, c, false, halign)
			row += 1
			line = word
		else:
			line = t
	if line != "":
		text(cv, x, y + row * 9, w, 9, line, c, false, halign)

## A bar as the base information and soldier screens draw them: its most as a frame, the value filled in.
static func bar(cv: Canvas, x: float, y: float, w: float, h: float, value: float, most: float, c: int, border: int,
		scale := 1.0) -> void:
	var full := clampf(most * scale, 0.0, w)
	var lit := clampf(value * scale, 0.0, w)
	cv.cmds.append(["bar", Rect2(x, y, w, h), full, lit, c, border])

## A BASEBITS picture at (x, y), its colour 0 clear.
static func draw_bit(cv: Canvas, i: int, x: float, y: float) -> void:
	if i >= 0 and i < _bits.size():
		cv.cmds.append(["bit", Vector2(x, y), i])

# ---- our letters ----

static var _font_res: Font = null
const SMALL_PX := 8.0 # the small size's letters, in the game's pixels
const BIG_PX := 13.5

static func font() -> Font:
	if _font_res == null:
		var f := SystemFont.new()
		f.font_names = PackedStringArray(["Bahnschrift", "Segoe UI", "Arial"]) # a squarish technical face, as the game's
		f.font_weight = 600
		f.antialiasing = TextServer.FONT_ANTIALIASING_GRAY
		f.hinting = TextServer.HINTING_LIGHT
		f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_AUTO
		_font_res = f
	return _font_res

## Width of a line, in the game's pixels.
static func text_width(s: String, big := false) -> float:
	const REF := 64
	var px_size := BIG_PX if big else SMALL_PX
	return font().get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, REF).x * px_size / REF

# ---- drawing it at full size ----

static var _tex := {} # key -> Texture2D

## The game's picture as a texture: its pixels enlarged four times as squares, so that drawn at any size with
## smoothing they stay sharp-edged squares instead of a blur.
static func _sharp(img: Image) -> Texture2D:
	img.resize(img.get_width() * 4, img.get_height() * 4, Image.INTERPOLATE_NEAREST)
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

## lighter: the shades by which the picture is lit (its colours 224 to 239 that many brighter, as a list's row).
static func _scr_tex(file: String, pal: PackedColorArray, key: String, lighter := 0) -> Texture2D:
	var k := "scr:%s:%s:%d" % [file, key, lighter]
	if not _tex.has(k):
		var src := scr(file)
		if src.size() < W * H:
			return null
		var img := Image.create(W, H, false, Image.FORMAT_RGBA8)
		for y in H:
			for x in W:
				var v := src[y * W + x]
				if lighter > 0 and v >= 224 and v <= 239:
					v = maxi(224, v - lighter)
				img.set_pixel(x, y, pal[v])
		_tex[k] = _sharp(img)
	return _tex[k]

static func _bit_tex(i: int, pal: PackedColorArray, key: String) -> Texture2D:
	var k := "bit:%d:%s" % [i, key]
	if not _tex.has(k):
		var b: Dictionary = _bits[i]
		var img := Image.create(b.w, b.h, false, Image.FORMAT_RGBA8)
		var d: PackedByteArray = b.data
		for y in b.h:
			for x in b.w:
				var v := d[y * b.w + x]
				img.set_pixel(x, y, pal[v] if v != 0 else Color(0, 0, 0, 0))
		_tex[k] = _sharp(img)
	return _tex[k]

## Draws a canvas on a control: the 320 x 200 screen scaled by s and put at origin.
static func draw_canvas(ci: CanvasItem, cv: Canvas, pal: PackedColorArray, pal_key: String, origin: Vector2, s: float) -> void:
	var col := func(c: int) -> Color: return pal[clampi(c, 0, 255)]
	# on whole screen pixels, so that neighbours meet without a seam
	var R := func(r: Rect2) -> Rect2:
		var a := (origin + r.position * s).round()
		return Rect2(a, (origin + r.end * s).round() - a)
	var u := maxf(1.0, s) # one of the game's pixels on the screen
	var pictures: Array = [] # the pictures drawn so far, the last on top: [Rect2, file]
	for cmd in cv.cmds:
		match cmd[0]:
			"fill":
				ci.draw_rect(R.call(cmd[1]), col.call(cmd[2]))
			"frame":
				ci.draw_rect(R.call(cmd[1]).grow(-u * 0.5), col.call(cmd[2]), false, u)
			"picture":
				var t := _scr_tex(cmd[2], pal, pal_key)
				if t:
					var r: Rect2 = cmd[1]
					ci.draw_texture_rect_region(t, R.call(r), Rect2(r.position * 4.0, r.size * 4.0))
				pictures.append([cmd[1], cmd[2]])
			"lit":
				var r: Rect2 = cmd[1]
				var under := ""
				for i in range(pictures.size() - 1, -1, -1):
					if (pictures[i][0] as Rect2).encloses(r):
						under = pictures[i][1]
						break
				var t := _scr_tex(under, pal, pal_key, 10) if under != "" else null
				if t:
					ci.draw_texture_rect_region(t, R.call(r), Rect2(r.position * 4.0, r.size * 4.0))
				else: # no picture behind it: a lighter band
					ci.draw_rect(R.call(r), Color(1, 1, 1, 0.12))
			"bit":
				var b: Dictionary = _bits[cmd[2]]
				var br: Rect2 = R.call(Rect2(cmd[1], Vector2(b.w, b.h)))
				ci.draw_texture_rect(_bit_tex(cmd[2], pal, pal_key), Rect2(br.position, br.size + Vector2.ONE), false)
			"window":
				_draw_window(ci, R.call(cmd[1]), cmd[2], col, u)
			"button":
				_draw_button(ci, R.call(cmd[1]), cmd[2], cmd[3], col, u)
			"bar":
				var r: Rect2 = cmd[1]
				if cmd[2] > 0.0:
					ci.draw_rect(R.call(Rect2(r.position, Vector2(cmd[2] + 1.0, r.size.y))).grow(-u * 0.5), col.call(cmd[5]), false, u)
				if cmd[3] > 0.0:
					var face: Rect2 = R.call(Rect2(r.position + Vector2(1, 1), Vector2(cmd[3] - (1.0 if cmd[3] >= cmd[2] else 0.0), r.size.y - 2)))
					ci.draw_rect(face, col.call(cmd[4]))
					ci.draw_rect(Rect2(face.position, Vector2(face.size.x, maxf(1.0, face.size.y * 0.35))), col.call(cmd[4]).lightened(0.25))
			"arrow":
				_draw_arrow(ci, R.call(cmd[1]), cmd[2], cmd[3], col)
			"text":
				_draw_text(ci, origin + cmd[1] * s, cmd[2], cmd[3], cmd[4], cmd[5], col, s, cmd[6])

## The game's frame, drawn crisp: five bands of one of its pixels, colour +3 +2 +1 +2 +3 from the outside in.
static func _draw_window(ci: CanvasItem, r: Rect2, c: int, col: Callable, u: float) -> void:
	var steps := [3, 2, 1, 2, 3]
	for i in 5:
		ci.draw_rect(r.grow(-u * (i + 0.5)), col.call(c + steps[i]), false, u)

## A button, drawn crisp in bands of one of the game's pixels: light along the top and left, dark along the bottom
## and right, its face between. Pressed, light and dark change places.
static func _draw_button(ci: CanvasItem, r: Rect2, c: int, pressed: bool, col: Callable, u: float) -> void:
	var lit: Color = col.call(c + (5 if pressed else 1))
	var dark: Color = col.call(c + (1 if pressed else 5))
	ci.draw_rect(r, dark)
	ci.draw_rect(Rect2(r.position, r.size - Vector2(u, u)), lit)
	var inner := Rect2(r.position + Vector2(u, u), r.size - Vector2(2 * u, 2 * u))
	ci.draw_rect(inner, col.call(c + (4 if pressed else 2)))
	ci.draw_rect(Rect2(inner.position + Vector2(u, u), inner.size - Vector2(u, u)), col.call(c + (2 if pressed else 4)))
	ci.draw_rect(Rect2(inner.position + Vector2(u, u), inner.size - Vector2(2 * u, 2 * u)), col.call(c + 3))

## An arrow on a button: a triangle pointing up, down, left or right.
static func _draw_arrow(ci: CanvasItem, r: Rect2, c: int, dir: String, col: Callable) -> void:
	var m := r.get_center()
	var a := minf(r.size.x, r.size.y) * 0.28
	var pts: PackedVector2Array
	match dir:
		"up":
			pts = [m + Vector2(-a, a * 0.6), m + Vector2(a, a * 0.6), m + Vector2(0, -a * 0.8)]
		"down":
			pts = [m + Vector2(-a, -a * 0.6), m + Vector2(a, -a * 0.6), m + Vector2(0, a * 0.8)]
		"left":
			pts = [m + Vector2(a * 0.6, -a), m + Vector2(a * 0.6, a), m + Vector2(-a * 0.8, 0)]
		_:
			pts = [m + Vector2(-a * 0.6, -a), m + Vector2(-a * 0.6, a), m + Vector2(a * 0.8, 0)]
	ci.draw_colored_polygon(pts, col.call(c))

## Letters in the shades of c, as the game colours its fonts: a light face, a darker edge round each letter.
static func _draw_text(ci: CanvasItem, at: Vector2, s: String, c: int, big: bool, inverted: bool, col: Callable, scale: float,
		px := 0.0) -> void:
	var size := int(round((BIG_PX if big else (px if px > 0.0 else SMALL_PX)) * scale))
	if size < 4:
		return
	var f := font()
	var face: Color = col.call(c + (4 if inverted else 1))
	var edge: Color = (col.call(c + (1 if inverted else 5)) as Color).darkened(0.75)
	var t := s
	var base := at + Vector2(0, f.get_ascent(size) + ((16.0 if big else 9.0) * scale - f.get_height(size)) / 2.0)
	ci.draw_string_outline(f, base, t, HORIZONTAL_ALIGNMENT_LEFT, -1, size, maxi(2, int(round(scale * 1.6))), edge)
	ci.draw_string(f, base, t, HORIZONTAL_ALIGNMENT_LEFT, -1, size, face)

static func money(n: int) -> String:
	var s := str(absi(n))
	var out := ""
	while s.length() > 3:
		out = "," + s.right(3) + out
		s = s.left(s.length() - 3)
	return ("-" if n < 0 else "") + "$" + s + out
