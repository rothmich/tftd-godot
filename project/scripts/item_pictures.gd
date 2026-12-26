extends RefCounted
# The pictures of the items, 32 x 48 frames as the game's UNITS/BIGOBS.PCK has them, the item in the top left corner
# (an item of w x h cells covers the top left w x h cells of 16 pixels).
#
# They are renders of the items modelled in Blender (tools/blender/items: a script for each item), made on the
# player's machine into cache/items/icons. Until they exist the game's own pictures are used, read from the game files.
# The first time the game runs with Blender installed (and whenever RENDER_STAMP changes) the renders are started in
# the background (not in test runs, which are run with --script). The corpses are rendered by the game itself, from
# the units' own models (render_corpses).

# Vehicle weapons are part of the turret. Keep their pictures separate from
# BIGOBS so a handheld item can never replace the fixed weapon or vice versa.
const MOUNTS := {"TANK01":"gas","TANK01J":"jet","TANK01S":"sonic","TANK01P":"pwt"}
const LABELS := {"TANK01":"Gas Cannon","TANK01J":"Aqua Jet","TANK01S":"Sonic Oscillator","TANK01P":"Pulse Wave Torpedo"}

static func mount(model:String)->Texture2D:
	if not MOUNTS.has(model):return null
	if _textures.has(model):return _textures[model]
	var path="res://art/mounts/%s.png"%MOUNTS[model]
	var tex:Texture2D
	if FileAccess.file_exists(path):
		var img=Image.new()
		if img.load_png_from_buffer(FileAccess.get_file_as_bytes(path))==OK:
			img.generate_mipmaps()
			tex=ImageTexture.create_from_image(img)
	elif ResourceLoader.exists(path):
		tex=load(path)
	if tex:_textures[model]=tex
	return tex

const CACHE := "res://../cache/items"
static var _textures := {} # bigobs index -> Texture2D
static var _started := false
static var _blender := ""

static func cache_dir() -> String:
	return ProjectSettings.globalize_path(CACHE)

static func picture(map: TftdMapNode, bigobs: int) -> Texture2D:
	if _textures.has(bigobs):
		return _textures[bigobs]
	var tex: Texture2D = null
	var path := cache_dir().path_join("icons/item_%02d.png" % bigobs)
	if FileAccess.file_exists(path):
		var img := Image.load_from_file(path)
		if img:
			img.generate_mipmaps()
			tex = ImageTexture.create_from_image(img)
	if tex == null:
		tex = _game_picture(map, bigobs)
		if tex == null:
			return null
		if not _rendered():
			return tex # not kept: the render may come while the game runs
	_textures[bigobs] = tex
	return tex

const RENDER_STAMP := "blender-models-4" # change to render again after the models changed

static func _rendered() -> bool:
	return FileAccess.get_file_as_string(cache_dir().path_join("icons/stamp.txt")).strip_edges() == RENDER_STAMP

# The game's own picture (BIGOBS.TAB: 2-byte offsets; a frame: rows to skip, then 0xFE n skips n, 0xFF ends).
static func _game_picture(map: TftdMapNode, bigobs: int) -> Texture2D:
	var root := str(map.tftd_root)
	var tab := FileAccess.get_file_as_bytes(root.path_join("UNITS/BIGOBS.TAB"))
	var pck := FileAccess.get_file_as_bytes(root.path_join("UNITS/BIGOBS.PCK"))
	var pal := palette(map)
	var n := tab.size() / 2
	if bigobs < 0 or bigobs >= n or pck.is_empty() or pal.is_empty():
		return null
	var start := tab.decode_u16(bigobs * 2)
	var end := tab.decode_u16((bigobs + 1) * 2) if bigobs + 1 < n else pck.size()
	var img := Image.create(32, 48, false, Image.FORMAT_RGBA8)
	var pos := pck[start] * 32
	var p := start + 1
	while p < end:
		var v := pck[p]
		p += 1
		if v == 0xFF:
			break
		if v == 0xFE:
			pos += pck[p]
			p += 1
			continue
		if pos < 32 * 48:
			img.set_pixel(pos % 32, pos / 32, pal[v])
		pos += 1
	return ImageTexture.create_from_image(img)

static var _palette := PackedColorArray()
static func palette(map: TftdMapNode) -> PackedColorArray:
	if _palette.size() == 256:
		return _palette
	var lbm := FileAccess.get_file_as_bytes(str(map.tftd_root).path_join("UFOGRAPH/D%d.LBM" % int(map.depth)))
	for i in lbm.size() - 4:
		if lbm[i] == 0x43 and lbm[i + 1] == 0x4D and lbm[i + 2] == 0x41 and lbm[i + 3] == 0x50:
			var at := i + 8
			_palette.resize(256)
			for c in 256:
				_palette[c] = Color8(lbm[at + c * 3], lbm[at + c * 3 + 1], lbm[at + c * 3 + 2])
			break
	return _palette

# The corpses' pictures: the unit's own model, struck down and lying where it fell, seen from the front and above.
# Rendered by the game in a viewport of its own when a battle starts (the models are built from the player's game),
# one after another, and kept for the rest of the run. Until one is done the game's picture shows.
const CORPSE_UNITS := {28: "TDXCOM_0", 44: "TDXCOM_1", 45: "TDXCOM_2", 46: "AQUA", 47: "DEEPONE", 48: "TASOTHS",
	49: "LOBSTER", 50: "GILLMAN", 51: "BIODRON", 52: "CALCIN", 53: "TENTAC"}
const PICTURE_SCALE := 8 # render pixels per picture pixel
static var _corpses_started := false

static func render_corpses(map: TftdMapNode, host: Node, in_tests := false) -> void:
	if _corpses_started or DisplayServer.get_name() == "headless" or (not in_tests and "--script" in OS.get_cmdline_args()):
		return
	_corpses_started = true
	var vp := SubViewport.new()
	vp.size = Vector2i(32 * PICTURE_SCALE, 48 * PICTURE_SCALE)
	vp.transparent_bg = true
	vp.own_world_3d = true
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	host.add_child(vp)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_CLEAR_COLOR
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.75, 0.8, 0.9)
	env.environment.ambient_light_energy = 0.7
	vp.add_child(env)
	for l in [[Vector3(-50, -35, 0), 1.6], [Vector3(-20, 140, 0), 0.6]]: # a key from the top left, a rim from behind
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = l[0]
		sun.light_energy = l[1]
		vp.add_child(sun)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	vp.add_child(cam)
	for bigobs: int in CORPSE_UNITS:
		var unit = map.create_unit(CORPSE_UNITS[bigobs], Vector3i.ZERO, 3)
		if unit == null:
			continue
		vp.add_child(unit)
		unit.global_position = Vector3.ZERO
		await host.get_tree().process_frame
		unit.set_death_delay(0.0)
		unit.take_damage(100000)
		var waited := 0.0
		while unit.is_dying() and waited < 6.0 and is_instance_valid(host):
			await host.get_tree().process_frame
			waited += host.get_process_delta_time()
		if not is_instance_valid(host):
			return
		for w in unit.find_children("Weapon*", "", true, false): # what it held lies apart: not the corpse
			w.visible = false
		# Seen from above and a little from the front. A first wide look finds the body on the screen; the view is
		# then turned so it lies along the picture's height, and closed in on it.
		var centre: Vector3 = unit.global_position + Vector3(0.0, 0.3, 0.0)
		cam.size = 5.0
		var view := Vector3(0.0, 1.0, 0.45).normalized()
		cam.global_position = centre + view * 10.0
		cam.look_at(centre, Vector3.FORWARD)
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var fit := _body_on_screen(vp.get_texture().get_image(), cam.size)
		if fit.is_empty():
			unit.queue_free()
			continue
		# fit: middle (camera units, right and up), the long axis' angle, half the length and half the width.
		var basis := cam.global_transform.basis
		var rise := _head(unit) - _feet(unit) # the head goes to the top of the picture
		if Vector2(rise.dot(basis.x), rise.dot(basis.y)).dot(Vector2(cos(fit.angle), sin(fit.angle))) < 0.0:
			fit.angle += PI
		var mid: Vector3 = cam.global_position + basis.x * fit.mid.x + basis.y * fit.mid.y
		cam.global_position = mid
		cam.rotate_object_local(Vector3.BACK, fit.angle - PI / 2.0) # the long axis up the picture
		cam.size = maxf(fit.half_long * 2.0, fit.half_wide * 2.0 * 48.0 / 32.0) * 1.1
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var img := vp.get_texture().get_image()
		img.generate_mipmaps()
		_textures[bigobs] = ImageTexture.create_from_image(img)
		unit.queue_free()
	vp.queue_free()
	corpses_done = true

static var corpses_done := false

static func _head(unit: Node3D) -> Vector3:
	for sk: Skeleton3D in unit.find_children("*", "Skeleton3D", true, false):
		var i := sk.find_bone("Head")
		if i >= 0:
			return sk.global_transform * sk.get_bone_global_pose(i).origin
	var at := Vector3.ZERO # no head of its own: its claws are at its front
	var n := 0
	for name in ["LeftForearm", "RightForearm"]:
		var arm := unit.find_child(name, true, false) as Node3D
		if arm:
			at += arm.global_position
			n += 1
	if n > 0:
		return at / n
	var torso := unit.find_child("Torso", true, false) as Node3D
	return torso.global_position if torso else unit.global_position

static func _feet(unit: Node3D) -> Vector3:
	var at := Vector3.ZERO
	var n := 0
	for name in ["LeftLeg", "RightLeg"]:
		var leg := unit.find_child(name, true, false) as Node3D
		if leg:
			at += leg.global_position
			n += 1
	return at / n if n > 0 else unit.global_position

# Where the body lies in a render (its opaque pixels): their middle, the angle of their long axis, and how far they
# reach along it and across it, in camera units for an orthographic camera of the given size (its height).
static func _body_on_screen(img: Image, size: float) -> Dictionary:
	var w := img.get_width()
	var h := img.get_height()
	var unit := size / h
	var n := 0.0
	var sx := 0.0
	var sy := 0.0
	var pts: Array[Vector2] = []
	for y in range(0, h, 2):
		for x in range(0, w, 2):
			if img.get_pixel(x, y).a > 0.3:
				var p := Vector2((x - w / 2.0) * unit, (h / 2.0 - y) * unit)
				pts.append(p)
				sx += p.x
				sy += p.y
				n += 1.0
	if n < 4.0:
		return {}
	var m := Vector2(sx / n, sy / n)
	var cxx := 0.0
	var cyy := 0.0
	var cxy := 0.0
	for p in pts:
		var d := p - m
		cxx += d.x * d.x
		cyy += d.y * d.y
		cxy += d.x * d.y
	var angle := 0.5 * atan2(2.0 * cxy, cxx - cyy)
	var along := Vector2(cos(angle), sin(angle))
	var across := Vector2(-along.y, along.x)
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for p in pts:
		var d := p - m
		var q := Vector2(d.dot(along), d.dot(across))
		lo = lo.min(q)
		hi = hi.max(q)
	var mid := m + along * (lo.x + hi.x) / 2.0 + across * (lo.y + hi.y) / 2.0
	return {"mid": mid, "angle": angle, "half_long": (hi.x - lo.x) / 2.0 + unit * 2.0, "half_wide": (hi.y - lo.y) / 2.0 + unit * 2.0}

# Starts the renders once, in the background, if they are missing and Blender can be found.
static func make_renders(map: TftdMapNode, tree: SceneTree) -> void:
	if _started or _rendered() or tree.get_script() != null or "--script" in OS.get_cmdline_args():
		return
	_started = true
	var blender := find_blender()
	if blender.is_empty():
		return
	var script := ProjectSettings.globalize_path("res://../tools/blender/items/render_items.py")
	OS.create_process(blender, ["-b", "--factory-startup", "--python", script, "--", cache_dir(), str(PICTURE_SCALE), "stamp=" + RENDER_STAMP])

static func find_blender() -> String:
	if not _blender.is_empty():
		return _blender
	var places := [OS.get_environment("LOCALAPPDATA").path_join("Programs/Blender"), "C:/Program Files/Blender Foundation"]
	for place: String in places:
		var dir := DirAccess.open(place)
		if dir == null:
			continue
		var versions := dir.get_directories()
		versions.sort()
		for i in range(versions.size() - 1, -1, -1):
			var exe: String = place.path_join(versions[i]).path_join("blender.exe")
			if FileAccess.file_exists(exe):
				_blender = exe
				return exe
	return ""
