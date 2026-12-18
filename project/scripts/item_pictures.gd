extends RefCounted
# The pictures of the items, 32 x 48 frames as the game's UNITS/BIGOBS.PCK has them, the item in the top left corner
# (an item of w x h cells covers the top left w x h cells of 16 pixels).
#
# They are renders of the items' 3D models (tools/blender/item_icons.py), made on the player's machine from the
# player's game into cache/items/icons, never into the project. Until they exist the game's own pictures are used,
# read from the game files. The first time the game runs with Blender installed, the renders are started in the
# background (not in test runs, which are run with --script).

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

static func _rendered() -> bool:
	return FileAccess.file_exists(cache_dir().path_join("icons/item_00.png"))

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

# Starts the renders once, in the background, if they are missing and Blender can be found.
static func make_renders(map: TftdMapNode, tree: SceneTree) -> void:
	if _started or _rendered() or tree.get_script() != null or "--script" in OS.get_cmdline_args():
		return
	_started = true
	var blender := find_blender()
	if blender.is_empty():
		return
	var meshes := cache_dir().path_join("meshes")
	DirAccess.make_dir_recursive_absolute(meshes)
	if map.export_item_meshes(meshes) == 0:
		return
	var script := ProjectSettings.globalize_path("res://../tools/blender/item_icons.py")
	OS.create_process(blender, ["-b", "--factory-startup", "--python", script, "--", meshes, cache_dir().path_join("icons"), "8"])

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
