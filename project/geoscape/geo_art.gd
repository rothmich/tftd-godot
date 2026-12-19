extends RefCounted
## The game's own look for the menus and the Geoscape's panel, read from the player's game folder as they are drawn
## and never stored: its 320 x 200 screens (GEOGRAPH/*.SCR, a colour number a pixel), the Geoscape palette
## (GEODATA/PALETTES.DAT) with the sixteen colours a background screen is tinted with (GEODATA/BACKPALS.DAT, eight
## sets laid over colours 224 to 239), and its two fonts (GEODATA/BIGLETS.DAT, 16 x 16, and SMALLSET.DAT, 8 x 9: 173
## letters from "!" on, each pixel a shade 1 to 5 added to the text's colour). Everything is drawn into one 320 x 200
## picture, as the game draws its screen, and shown enlarged with its pixels kept square and sharp.

const ROOT := "C:/Program Files (x86)/Steam/steamapps/common/X-COM Terror from the Deep/TFD" # as main.tscn has it
const W := 320
const H := 200

var palette: Array[Color] = []
var _lut := PackedByteArray() # palette as bytes, made on first use
var _big := PackedByteArray()
var _small := PackedByteArray()
var ok := false

func _init(backpal := -1) -> void:
	var pal := FileAccess.get_file_as_bytes(ROOT + "/GEODATA/PALETTES.DAT")
	_big = FileAccess.get_file_as_bytes(ROOT + "/GEODATA/BIGLETS.DAT")
	_small = FileAccess.get_file_as_bytes(ROOT + "/GEODATA/SMALLSET.DAT")
	ok = pal.size() >= 768 and _big.size() >= 256 and _small.size() >= 72
	palette.resize(256)
	for i in 256:
		palette[i] = Color8(mini(255, pal[i * 3] * 4), mini(255, pal[i * 3 + 1] * 4), mini(255, pal[i * 3 + 2] * 4)) if ok else Color.BLACK
	if backpal >= 0:
		var bp := FileAccess.get_file_as_bytes(ROOT + "/GEODATA/BACKPALS.DAT")
		for j in 16:
			var at := backpal * 48 + j * 3
			if at + 2 < bp.size():
				palette[224 + j] = Color8(mini(255, bp[at] * 4), mini(255, bp[at + 1] * 4), mini(255, bp[at + 2] * 4))

## A blank screen of colour numbers, for drawing on.
static func blank(colour := 0) -> PackedByteArray:
	var b := PackedByteArray()
	b.resize(W * H)
	b.fill(colour)
	return b

## One of the game's screens, or black if it is not there.
func screen(name: String) -> PackedByteArray:
	var d := FileAccess.get_file_as_bytes(ROOT + "/GEOGRAPH/" + name)
	return d if d.size() == W * H else blank()

## The screen's colour numbers as a picture in this palette.
## The part `region` of the screen as a picture in this palette; colour 0 see-through if asked.
func to_image(px: PackedByteArray, clear_zero := false, region := Rect2i(0, 0, W, H)) -> Image:
	if _lut.is_empty():
		_lut.resize(256 * 4)
		for i in 256:
			_lut[i * 4] = palette[i].r8
			_lut[i * 4 + 1] = palette[i].g8
			_lut[i * 4 + 2] = palette[i].b8
			_lut[i * 4 + 3] = 255
	var rgba := PackedByteArray()
	rgba.resize(region.size.x * region.size.y * 4)
	var o := 0
	for y in range(region.position.y, region.end.y):
		for x in range(region.position.x, region.end.x):
			var c := px[y * W + x] * 4
			rgba[o] = _lut[c]
			rgba[o + 1] = _lut[c + 1]
			rgba[o + 2] = _lut[c + 2]
			rgba[o + 3] = 0 if clear_zero and c == 0 else 255
			o += 4
	return Image.create_from_data(region.size.x, region.size.y, false, Image.FORMAT_RGBA8, rgba)

static func rect(px: PackedByteArray, x: int, y: int, w: int, h: int, colour: int) -> void:
	for yy in range(maxi(0, y), mini(H, y + h)):
		for xx in range(maxi(0, x), mini(W, x + w)):
			px[yy * W + xx] = colour

## Copies a part of one screen onto another at the same place.
static func copy(px: PackedByteArray, from: PackedByteArray, x: int, y: int, w: int, h: int) -> void:
	for yy in range(maxi(0, y), mini(H, y + h)):
		for xx in range(maxi(0, x), mini(W, x + w)):
			px[yy * W + xx] = from[yy * W + xx]

## A window as the game frames one: bands of its blue-greys round the edge, the background screen showing inside.
static func window(px: PackedByteArray, back: PackedByteArray, x: int, y: int, w: int, h: int) -> void:
	copy(px, back, x, y, w, h)
	var bands := [7, 4, 3, 5, 6]
	for i in bands.size():
		for xx in range(x + i, x + w - i):
			px[(y + i) * W + xx] = bands[i]
			px[(y + h - 1 - i) * W + xx] = bands[i]
		for yy in range(y + i, y + h - i):
			px[yy * W + x + i] = bands[i]
			px[yy * W + x + w - 1 - i] = bands[i]

## A button as the game's: a raised plate of the panel's blue-grey with its label in the middle; pressed, the plate
## is shown sunk (its light and shade swapped).
func button(px: PackedByteArray, x: int, y: int, w: int, h: int, label: String, pressed := false, big := false) -> void:
	rect(px, x, y, w, h, 6 if pressed else 5)
	rect(px, x, y, w, 1, 7 if pressed else 3)
	rect(px, x, y, 1, h, 7 if pressed else 3)
	rect(px, x, y + h - 1, w, 1, 3 if pressed else 7)
	rect(px, x + w - 1, y, 1, h, 3 if pressed else 7)
	var tw := text_width(label, big)
	text(px, label, x + (w - tw) / 2, y + (h - (16 if big else 9)) / 2 + 1, 0, big)

func text_width(s: String, big := false) -> int:
	var n := 0
	for ch in s:
		n += (8 if big else 4) if ch == " " else _glyph_width(ch.unicode_at(0) - 33, big) + (1 if big else 0)
	return n

func _glyph_width(g: int, big: bool) -> int:
	var w := 16 if big else 8
	var h := 16 if big else 9
	var data := _big if big else _small
	if g < 0 or (g + 1) * w * h > data.size():
		return w / 2
	var widest := 0
	for y in h:
		for x in w:
			if data[g * w * h + y * w + x] != 0:
				widest = maxi(widest, x + 1)
	return widest

## Writes with the game's font: each pixel of a letter is a shade 1 to 5 added to `colour` (0: white over the
## blue-greys, as its menus write).
func text(px: PackedByteArray, s: String, x: int, y: int, colour := 0, big := false) -> void:
	var w := 16 if big else 8
	var h := 16 if big else 9
	var data := _big if big else _small
	for ch in s:
		var g := ch.unicode_at(0) - 33
		if ch == " " or g < 0 or (g + 1) * w * h > data.size():
			x += 8 if big else 4
			continue
		for yy in h:
			for xx in w:
				var v := data[g * w * h + yy * w + xx]
				if v != 0 and x + xx >= 0 and x + xx < W and y + yy >= 0 and y + yy < H:
					px[(y + yy) * W + x + xx] = colour + v
		x += _glyph_width(g, big) + (1 if big else 0)
