extends SceneTree
# One tune across the screens, as in the game: the Geoscape's music goes on without a break into the base screens,
# a room flown in to, and back to the Geoscape; a battle silences it. The tune's position is checked only where the
# audio really plays (a window; the sound muted), headless only that it is the same player and tune, begun once.
# godot --path project --script ../tests/music_screens.gd   (or --headless)

const GeoMusic := preload("res://geoscape/geo_music.gd")
const GeoState := preload("res://geoscape/geo_state.gd")
const Kit := preload("res://basescape/ui_kit.gd")

var fails := 0
var real_audio := false
var last_pos := -1.0
var player = null

func check(ok: bool, what: String) -> void:
	print(("ok   " if ok else "FAIL ") + what)
	if not ok:
		fails += 1

func _wait(cond: Callable, seconds: float) -> bool:
	var end := Time.get_ticks_msec() + int(seconds * 1000.0)
	while Time.get_ticks_msec() < end:
		if cond.call():
			return true
		await process_frame
	return cond.call()

## The tune still the same, begun once, and (with real audio) further on than when last looked at.
func _going_on(where: String) -> void:
	var m = root.get_node_or_null(GeoMusic.NAME)
	check(m != null and m == player, "%s: the same music player" % where)
	if m == null:
		return
	check(m.playing and m.starts == 1, "%s: the tune playing, begun once (%d)" % [where, m.starts])
	if real_audio:
		var pos: float = m.get_playback_position()
		check(pos > last_pos, "%s: the tune further on (%.2f s after %.2f s)" % [where, pos, last_pos])
		last_pos = pos

func _initialize() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	AudioServer.set_bus_mute(0, true) # the test makes no sound
	real_audio = DisplayServer.get_name() != "headless"
	if not Kit.load_files():
		print("(no game files: nothing to play)")
		print("FAILS=0")
		quit()
		return
	var s = GeoState.new_game()
	Engine.set_meta("tftd_geo_state", s)
	change_scene_to_file("res://geoscape/geoscape.tscn")
	check(await _wait(func(): return root.get_node_or_null(GeoMusic.NAME) != null and root.get_node(GeoMusic.NAME).playing, 90.0),
		"the Geoscape's tune begins")
	player = root.get_node_or_null(GeoMusic.NAME)
	if player == null:
		print("FAILS=%d" % (fails + 1))
		quit()
		return
	for i in 60: await process_frame
	await _going_on("Geoscape")

	current_scene._to_base()
	await _wait(func(): return current_scene != null and current_scene.scene_file_path == "res://basescape/basescape.tscn", 10.0)
	for i in 90: await process_frame
	check(current_scene.scene_file_path == "res://basescape/basescape.tscn", "into the base screens")
	await _going_on("base view")

	var host = current_scene
	host._paint()
	for h in host.stack.back().hot:
		if h.id == "BASE INFORMATION":
			host.click_at(h.r.get_center().x, h.r.get_center().y)
	for i in 30: await process_frame
	check(host.stack.size() == 2, "the base information screen open")
	await _going_on("another base screen")
	while host.stack.size() > 1:
		host.pop()
	var room: Dictionary = host.world.rooms[0]
	host.world.select(room.f)
	for i in 90: await process_frame
	check(not host.world.selected.is_empty(), "flown in to a room")
	await _going_on("in a room")
	host.world.deselect()

	host.to_geoscape()
	await _wait(func(): return current_scene != null and current_scene.scene_file_path == "res://geoscape/geoscape.tscn", 10.0)
	for i in 90: await process_frame
	check(current_scene.scene_file_path == "res://geoscape/geoscape.tscn", "back on the Geoscape")
	await _going_on("back on the Geoscape")

	GeoMusic.silence(self)
	check(await _wait(func(): return not player.playing, 5.0), "a battle silences it")
	player.play_set(GeoMusic.GEOSCAPE)
	check(await _wait(func(): return player.playing, 60.0) and player.starts == 2, "and afterwards the Geoscape's music begins anew")

	print("FAILS=%d" % fails)
	quit()
