extends Node3D
# Marks the selected unit with the game's arrow over its head, pointing down and bobbing. The arrow is drawn here (9 by 9 of the game's pixels, at 32 times that), so it
# is as sharp as the rest of the cursor.

const LEVEL_HEIGHT := 2.4
var _map: TftdMapNode

var _arrow := Sprite3D.new()
var _clock := 0.0
const ARROW_PX := 288 # 9 of the game's pixels, 32 to each: sharp however close the camera comes

func _init(map: TftdMapNode) -> void:
	_map = map
	_arrow.texture = _draw_arrow()
	_arrow.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
	_arrow.pixel_size = 1.0 / ARROW_PX # half a tile wide
	_arrow.no_depth_test = true
	_arrow.shaded = false
	_arrow.render_priority = 10
	_arrow.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_arrow.visible = false
	add_child(_arrow)

# A stem and a head, pointing down: yellow, lighter down its left side, a dark rim all round.
static func _draw_arrow() -> ImageTexture:
	var img := Image.create(ARROW_PX, ARROW_PX, false, Image.FORMAT_RGBA8)
	var shape := PackedVector2Array([Vector2(3.0, 0.5), Vector2(6.0, 0.5), Vector2(6.0, 4.0), Vector2(8.5, 4.0),
		Vector2(4.5, 8.5), Vector2(0.5, 4.0), Vector2(3.0, 4.0)])
	for y in ARROW_PX:
		for x in ARROW_PX:
			var p := Vector2(x + 0.5, y + 0.5) / (ARROW_PX / 9.0)
			var d := _sd_poly(p, shape)
			var c := Color(0, 0, 0, 0)
			if d < 0.0:
				var light := clampf(0.55 - (p.x - 4.5) * 0.12 - p.y * 0.03, 0.0, 1.0)
				c = Color(1.0, 0.78, 0.10).lerp(Color(1.0, 0.97, 0.55), light)
				if d > -0.7:
					c = Color(0.45, 0.25, 0.0) # the rim
			var edge := clampf(0.5 - d * (ARROW_PX / 9.0), 0.0, 1.0) # one pixel of soft edge outside
			if c.a > 0.0 or edge > 0.0:
				img.set_pixel(x, y, Color(c.r, c.g, c.b, 1.0) if d < 0.0 else Color(0.45, 0.25, 0.0, edge))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

static func _sd_poly(p: Vector2, pts: PackedVector2Array) -> float:
	var d := INF
	var inside := false
	var j := pts.size() - 1
	for i in pts.size():
		var a := pts[j]
		var b := pts[i]
		var ab := b - a
		var t := clampf((p - a).dot(ab) / ab.length_squared(), 0.0, 1.0)
		d = minf(d, p.distance_to(a + ab * t))
		if (b.y > p.y) != (a.y > p.y) and p.x < (a.x - b.x) * (p.y - b.y) / (a.y - b.y) + b.x:
			inside = not inside
		j = i
	return -d if inside else d

func _process(delta: float) -> void:
	var unit: TftdUnitNode = _map.get_selected_unit() if _map else null
	var shown := unit != null and unit.is_alive() and unit.is_visible_in_tree()
	_arrow.visible = shown and not unit.is_moving()
	if not shown:
		return
	_clock += delta
	# Over the head, bobbing as the game's does: three steps down and back, a step every tenth of a second or so.
	const BOB := [0.0, 0.06, 0.12, 0.06]
	var top := LEVEL_HEIGHT * (0.72 if unit.is_kneeling() else 1.0)
	_arrow.global_position = unit.global_position + Vector3(0.0, top + 0.65 - float(BOB[int(_clock / 0.12) % 4]) * 1.5, 0.0)
