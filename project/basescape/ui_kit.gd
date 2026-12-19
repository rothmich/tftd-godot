extends RefCounted
## The original's look for the base screens, read from the player's own game files each time they are needed and
## never stored: the palettes (GEODATA/PALETTES.DAT, and the background blocks in BACKPALS.DAT), the two fonts
## (SMALLSET.DAT 8 x 9, BIGLETS.DAT 16 x 16, 173 letters from "!" on), the screens' background pictures
## (GEOGRAPH/BACKnn.SCR, 320 x 200) and the base's pieces (GEOGRAPH/BASEBITS.PCK).
##
## A screen is drawn as the game draws it: into 320 x 200 colour numbers of one palette, its frames, buttons and
## letters coloured by adding to a base colour as the game does. The screen (ui_screen.gd) then shows it enlarged
## with its edges kept (scale4x.gdshader), so it looks like the game at any window size.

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

# ---- drawing into a screen of colour numbers ----

## A blank screen: 320 x 200 colour numbers, all 0.
static func blank() -> PackedByteArray:
	var px := PackedByteArray()
	px.resize(W * H)
	return px

static func fill(px: PackedByteArray, x: int, y: int, w: int, h: int, c: int) -> void:
	var x0 := clampi(x, 0, W)
	var x1 := clampi(x + w, 0, W)
	if x1 <= x0:
		return
	var row := PackedByteArray()
	row.resize(x1 - x0)
	row.fill(c & 255)
	for yy in range(clampi(y, 0, H), clampi(y + h, 0, H)):
		var o := yy * W + x0
		for i in row.size():
			px[o + i] = row[i]

static func frame_rect(px: PackedByteArray, x: int, y: int, w: int, h: int, c: int) -> void:
	fill(px, x, y, w, 1, c)
	fill(px, x, y + h - 1, w, 1, c)
	fill(px, x, y, 1, h, c)
	fill(px, x + w - 1, y, 1, h, c)

## The picture of a screen (BACKnn.SCR) inside a rectangle, fixed to the screen's corner as the game has it.
static func picture(px: PackedByteArray, file: String, x: int, y: int, w: int, h: int) -> void:
	var src := scr(file)
	if src.size() < W * H:
		return
	for yy in range(maxi(y, 0), mini(y + h, H)):
		var o := yy * W
		for xx in range(maxi(x, 0), mini(x + w, W)):
			px[o + xx] = src[o + xx]

## A window as the game frames it: five lines, colour +3 +2 +1 +2 +3 from the outside in, and its picture inside.
static func window(px: PackedByteArray, x: int, y: int, w: int, h: int, c: int, back := "") -> void:
	var steps := [3, 2, 1, 2, 3]
	for i in 5:
		frame_rect(px, x + i, y + i, w - 2 * i, h - 2 * i, c + steps[i])
	if back != "":
		picture(px, back, x + 5, y + 5, w - 10, h - 10)
	else:
		fill(px, x + 5, y + 5, w - 10, h - 10, 0)

## A button as the game draws one: light above and left, dark below and right, its face in the middle; pressed, the
## light and dark change places. Its label in the small font, centred, in the button's own colours.
static func button(px: PackedByteArray, x: int, y: int, w: int, h: int, c: int, label: String, pressed := false) -> void:
	var lit := 5 if pressed else 1
	var dark := 1 if pressed else 5
	fill(px, x, y, w, h, c + lit)
	fill(px, x + 1, y + 1, w - 1, h - 1, c + dark)
	fill(px, x + 1, y + 1, w - 2, h - 2, c + (4 if pressed else 2))
	fill(px, x + 2, y + 2, w - 3, h - 3, c + (2 if pressed else 4))
	fill(px, x + 2, y + 2, w - 4, h - 4, c + 3)
	text(px, x, y, w, h, label, c, false, 1, 1, pressed)

## Width of a line of text in pixels.
static func text_width(s: String, big := false) -> int:
	var f: Dictionary = _fonts.big if big else _fonts.small
	var n := 0
	for ch in s:
		n += _char_w(f, ch)
	return n

static func _char_w(f: Dictionary, ch: String) -> int:
	var code := ch.unicode_at(0)
	if code == 32:
		return f.w / 2
	var g := _glyph(code)
	if g < 0 or g >= f.count:
		return f.w / 2
	return f.widths[g] + (1 if f.h > 9 else 0) # the small letters' dark edges touch, as in the game

# The fonts hold the letters from "!" on, then the game's own accented letters; others fall back to "?".
static func _glyph(code: int) -> int:
	if code >= FIRST_CHAR and code < 128:
		return code - FIRST_CHAR
	return 63 - FIRST_CHAR

## Text in the game's fonts. Each letter's pixel (1 to 5) is added to the colour, as the game colours its letters.
## halign: 0 left, 1 centre, 2 right; valign: 0 top, 1 middle. A line too wide for the big font falls to the small one.
static func text(px: PackedByteArray, x: int, y: int, w: int, h: int, s: String, c: int, big := false, halign := 0,
		valign := 0, inverted := false) -> void:
	if big and w > 0 and text_width(s, true) > w:
		big = false
	var f: Dictionary = _fonts.big if big else _fonts.small
	var lw := text_width(s, big)
	var tx := x + (ceili((w - lw) / 2.0) if halign == 1 else (w - lw if halign == 2 else 0))
	var ty := y + (ceili((h - f.h) / 2.0) if valign == 1 else 0)
	var data: PackedByteArray = f.data
	for ch in s:
		var code := ch.unicode_at(0)
		if code != 32:
			var g := _glyph(code)
			if g >= 0 and g < f.count:
				var left: int = f.lefts[g]
				var gw: int = f.widths[g]
				for yy in f.h:
					var py: int = ty + yy
					if py < 0 or py >= H:
						continue
					var o: int = (g * f.h + yy) * f.w + left
					for xx in gw:
						var v := data[o + xx]
						var pxx: int = tx + xx
						if v != 0 and pxx >= 0 and pxx < W:
							px[py * W + pxx] = (c + (2 * (3 - v) + v if inverted else v)) & 255
		tx += _char_w(f, ch)

## Text broken into lines of the box's width at the spaces, in the small font, as the game's column headings.
static func text_wrapped(px: PackedByteArray, x: int, y: int, w: int, s: String, c: int, halign := 0) -> void:
	var line := ""
	var row := 0
	for word in s.split(" "):
		var t := word if line == "" else line + " " + word
		if text_width(t) > w and line != "":
			text(px, x, y + row * 9, w, 9, line, c, false, halign)
			row += 1
			line = word
		else:
			line = t
	if line != "":
		text(px, x, y + row * 9, w, 9, line, c, false, halign)

## A bar as the base information and soldier screens draw them: its most as a frame, the value filled in.
static func bar(px: PackedByteArray, x: int, y: int, w: int, h: int, value: float, most: float, c: int, border: int,
		scale := 1.0) -> void:
	var full := clampi(int(most * scale), 0, w)
	var lit := clampi(int(value * scale), 0, w)
	if full > 0:
		frame_rect(px, x, y, full + 1, h, border)
	if lit > 0:
		fill(px, x + 1, y + 1, lit - 1 if lit == full else lit, h - 2, c)

## A BASEBITS picture, its colour 0 left clear.
static func draw_bit(px: PackedByteArray, i: int, x: int, y: int) -> void:
	var b := bit(i)
	if b.is_empty():
		return
	var d: PackedByteArray = b.data
	for yy in b.h:
		var py: int = y + yy
		if py < 0 or py >= H:
			continue
		for xx in b.w:
			var v := d[yy * b.w + xx]
			var pxx: int = x + xx
			if v != 0 and pxx >= 0 and pxx < W:
				px[py * W + pxx] = v

## The screen's colour numbers as an image in its palette.
static func to_image(px: PackedByteArray, pal: PackedColorArray) -> Image:
	var lut := PackedByteArray()
	lut.resize(256 * 4)
	for i in 256:
		lut[i * 4] = pal[i].r8
		lut[i * 4 + 1] = pal[i].g8
		lut[i * 4 + 2] = pal[i].b8
		lut[i * 4 + 3] = 255
	var rgba := PackedByteArray()
	rgba.resize(W * H * 4)
	for i in W * H:
		var o := px[i] * 4
		var d := i * 4
		rgba[d] = lut[o]
		rgba[d + 1] = lut[o + 1]
		rgba[d + 2] = lut[o + 2]
		rgba[d + 3] = 255
	return Image.create_from_data(W, H, false, Image.FORMAT_RGBA8, rgba)

static func money(n: int) -> String:
	var s := str(absi(n))
	var out := ""
	while s.length() > 3:
		out = "," + s.right(3) + out
		s = s.left(s.length() - 3)
	return ("-" if n < 0 else "") + "$" + s + out
