extends SceneTree
# The Geoscape's framework: the clock and calendar, a saved game going to JSON and back unchanged, movement along great
# circles, the world map read from the player's game files, and the round from a craft reaching a site into the
# battle's settings and back with a result; and the Geoscape's panel, drawn as the base screens draw theirs, each of
# its buttons clicked as the player would; and the interception: a craft reaching an alien sub, the fight
# (interception/) played to its end and back, its result on the state, the crash site keeping the sub's hits and the
# battle's mission carrying them.
# godot --path project --headless --script ../tests/geoscape.gd

const GeoClock := preload("res://geoscape/geo_clock.gd")
const GeoMath := preload("res://geoscape/geo_math.gd")
const GeoState := preload("res://geoscape/geo_state.gd")
const TFTD_ROOT := "C:/Program Files (x86)/Steam/steamapps/common/X-COM Terror from the Deep/TFD"

var _fails := 0

func _check(cond: bool, msg: String) -> void:
	if not cond:
		print("FAIL: ", msg)
		_fails += 1

func _near(a: float, b: float, tol: float) -> bool:
	return absf(a - b) <= tol

func _initialize() -> void:
	_clock()
	_movement()
	_save_round_trip()
	_world()
	_mission_round()
	_chase()
	_interception_state()
	_base_life()
	await _panel()
	await _new_base()
	await _news()
	await _interception_round()
	print("FAILS=", _fails)
	quit(_fails)

func _clock() -> void:
	var c := GeoClock.new()
	var now := c.now()
	_check(now.year == 2040 and now.month == 1 and now.day == 1 and now.hour == 12, "a new game starts at noon, 1 January 2040")
	_check(GeoClock.WEEKDAYS[now.weekday] == "Sunday", "1 January 2040 is a Sunday")
	_check(c.text().begins_with("12:00:00  Sun 1 Jan 2040"), "the clock's text (%s)" % c.text())
	# 2040 is a leap year: 28 February plus a day is the 29th, plus another is 1 March.
	var feb28 := (31 + 27) * 86400 + 12 * 3600
	_check(GeoClock.calendar(feb28).month == 2 and GeoClock.calendar(feb28).day == 28, "day 59 is 28 February")
	_check(GeoClock.calendar(feb28 + 86400).day == 29, "2040 has a 29 February")
	_check(GeoClock.calendar(feb28 + 2 * 86400).month == 3 and GeoClock.calendar(feb28 + 2 * 86400).day == 1, "then 1 March")
	_check(GeoClock.calendar(366 * 86400).year == 2041 and GeoClock.calendar(366 * 86400).day_of_year == 0, "a year of 366 days")
	# The speeds: each tick moves the step of the chosen speed; paused, nothing.
	var expect := [5, 60, 300, 1800, 3600, 86400]
	for i in expect.size():
		c.speed = i
		var moved := c.advance(GeoClock.TICK * 10.0 + 0.001)
		_check(moved == expect[i] * 10, "speed %s: ten ticks move %d s (got %d)" % [GeoClock.SPEEDS[i][0], expect[i] * 10, moved])
	c.paused = true
	_check(c.advance(5.0) == 0, "paused, time stands")

func _movement() -> void:
	# London to New York: about 3,000 nautical miles along the great circle.
	var d := GeoMath.distance_nm(51.5, 359.9, 40.7, 286.0)
	_check(_near(d, 3000.0, 30.0), "London to New York is about 3000 nm (%.0f)" % d)
	var half := GeoMath.move_toward(51.5, 359.9, 40.7, 286.0, d / 2.0)
	var to_a := GeoMath.distance_nm(51.5, 359.9, half.x, half.y)
	var to_b := GeoMath.distance_nm(half.x, half.y, 40.7, 286.0)
	_check(_near(to_a, to_b, 1.0) and _near(to_a, d / 2.0, 1.0), "half way is half way (%.1f, %.1f)" % [to_a, to_b])
	_check(half.x > 51.5, "the great circle runs north of both ends (%.1f)" % half.x)
	var past := GeoMath.move_toward(51.5, 359.9, 40.7, 286.0, d * 2.0)
	_check(_near(past.x, 40.7, 1e-3) and _near(past.y, 286.0, 1e-3), "a step past the end stops at the end")
	var p := GeoMath.to_lat_lon(GeoMath.to_vector(-33.9, 151.2))
	_check(_near(p.x, -33.9, 1e-3) and _near(p.y, 151.2, 1e-3), "a point to a vector and back")
	_check(GeoMath.local_hour(12.0, 270.0) == 6 and GeoMath.local_hour(12.0, 90.0) == 18, "local time by longitude")
	var sun := GeoMath.subsolar(12 * 3600, 171)
	_check(_near(sun.y, 0.0, 0.01) and sun.x > 23.0, "at noon in June the sun stands over Greenwich's meridian, north")

func _save_round_trip() -> void:
	var s = GeoState.new_game()
	s.clock.seconds += 123456
	s.send_craft(int(s.crafts[0].id), "site", int(s.sites[0].id))
	s.move(3600)
	var text: String = s.to_json()
	var back = GeoState.from_json(text)
	_check(back != null, "the save reads back")
	_check(back.to_json() == text, "the save reads back unchanged")
	_check(back.bases.size() == 1 and back.bases[0].facilities.size() == 6 and back.bases[0].facilities[0].size() == 6,
		"a base keeps its 6 x 6 facilities")
	_check(back.soldiers.size() == 8 and back.soldiers[0].stats.has("firing"), "the aquanauts and their stats")
	_check(typeof(back.crafts[0].id) == TYPE_INT and typeof(back.crafts[0].target.id) == TYPE_INT, "ids come back whole")
	_check(s.save("test_slot"), "saved to user://")
	var loaded = GeoState.load_slot("test_slot")
	_check(loaded != null and loaded.to_json() == text, "loaded from user:// unchanged")
	DirAccess.remove_absolute(ProjectSettings.globalize_path("%s/test_slot.json" % GeoState.SAVE_DIR))

func _world() -> void:
	var w := TftdGeoWorld.new()
	if not DirAccess.dir_exists_absolute(TFTD_ROOT):
		print("SKIP: no game folder for the world map")
		return
	_check(w.load(TFTD_ROOT), "the world map loads from the game")
	_check(w.get_polygon_count() == 733, "733 sea polygons (%d)" % w.get_polygon_count())
	_check(w.get_texture_count() == 39, "39 globe textures (%d)" % w.get_texture_count())
	_check(w.get_texture_at(35.0, 320.0) >= 0, "mid-Atlantic is sea")
	_check(w.get_texture_at(23.0, 12.0) < 0, "the Sahara is land")
	_check(w.get_texture_at(-25.0, 135.0) < 0, "inner Australia is land")
	var img := w.render_map(512, 0)
	_check(img != null and img.get_width() == 512 and img.get_height() == 256, "the map renders at 512 x 256")
	if img:
		_check(img.get_pixel(int(320.0 / 360.0 * 512), int((90.0 - 35.0) / 180.0 * 256)).a > 0.5, "the Atlantic is painted as sea")

func _mission_round() -> void:
	var s = GeoState.new_game()
	var craft: Dictionary = s.crafts[0]
	var site: Dictionary = s.sites[0]
	s.send_craft(int(craft.id), "site", int(site.id))
	var arrived := []
	for i in 200: # an hour a step until it is there
		arrived = s.move(3600)
		if not arrived.is_empty():
			break
	_check(arrived.size() == 1 and craft.status == "there", "the Triton reaches the crash site")
	_check(GeoMath.distance_nm(craft.lat, craft.lon, site.lat, site.lon) < 1.0, "and is over it")
	var m: Dictionary = s.mission_for(craft)
	_check(m.terrain == "CORAL" and m.ship == "TRITON" and m.squad == 8 and m.depth == 1, "the battle's settings (%s)" % m)
	s.apply_result({"craft_id": craft.id, "site_id": site.id, "outcome": "won", "survivors": 6})
	_check(s.sites.is_empty(), "the site is done")
	_check(craft.status == "back", "the craft heads home")
	_check(s.soldiers.filter(func(x): return x.dead).size() == 2, "two aquanauts lost")
	for i in 200:
		s.move(3600)
		if craft.status == "home":
			break
	_check(craft.status == "home", "and is home again")

func _chase() -> void:
	# A craft sent after a moving alien sub catches it up: the Triton is faster than the sub.
	var s = GeoState.new_game()
	var craft: Dictionary = s.crafts[0]
	var u: Dictionary = s.usos[0]
	s.send_craft(int(craft.id), "uso", int(u.id))
	var arrived := []
	for i in 400:
		arrived = s.move(600)
		if not arrived.is_empty():
			break
	_check(arrived.size() == 1, "the Triton catches the USO")
	_check(GeoMath.distance_nm(craft.lat, craft.lon, u.lat, u.lon) < 15.0, "and is beside it")

func _base_life() -> void:
	# The starting base as the game's, and the people drawn in its rooms following the real numbers.
	var Life = load("res://basescape/base_life.gd")
	var Ops = load("res://basescape/base_ops.gd")
	var s = GeoState.new_game()
	var base: Dictionary = s.bases[0]
	Ops.ensure(s, base)
	var kinds := {}
	for f in base.fac:
		kinds[f.type] = int(kinds.get(f.type, 0)) + 1
	_check(kinds.get("Sub Pen", 0) == 3 and kinds.get("Laboratory", 0) == 1 and kinds.get("Workshop", 0) == 1
		and kinds.get("Air Lock", 0) == 1 and kinds.get("Standard Sonar", 0) == 1, "the game's starting base (%s)" % kinds)
	_check(int(base.scientists) == 10 and int(base.engineers) == 10, "ten scientists and ten engineers")
	var lab := -1
	var shop := -1
	var quarters := -1
	for i in base.fac.size():
		match base.fac[i].type:
			"Laboratory": lab = i
			"Workshop": shop = i
			"Living Quarters": quarters = i
	var rooms: Dictionary = Life.people(s, base)
	_check(not rooms.has(lab) and not rooms.has(shop), "nobody at work before anything is started")
	_check(int(rooms[quarters].get("scientist", 0)) == 10 and int(rooms[quarters].get("engineer", 0)) == 10,
		"the idle are in their quarters")
	s.research.append({"topic": "Zrbite", "scientists": 7, "base": int(base.id)})
	s.manufacture.append({"item": "Dart Gun", "engineers": 4, "count": 1, "base": int(base.id)})
	rooms = Life.people(s, base)
	_check(int(rooms[lab].get("scientist", 0)) == 7, "seven scientists in the lab")
	_check(int(rooms[shop].get("engineer", 0)) == 4, "four engineers in the workshop")
	_check(int(rooms[quarters].get("scientist", 0)) == 3 and int(rooms[quarters].get("engineer", 0)) == 6,
		"and the rest in their quarters")
	var crew := 0
	for k in rooms:
		if base.fac[k].type == "Sub Pen":
			crew += int(rooms[k].get("aquanaut", 0))
	_check(crew == 8, "the Triton's crew at their craft (%d)" % crew)
	var back = GeoState.from_json(s.to_json())
	_check(back.to_json() == s.to_json(), "the base and its work save unchanged")

func _frames(n: int) -> void:
	for i in n:
		await process_frame

## A click on a button of a screen (kit_screen.gd) at its middle, pressed and let go as the mouse does.
func _press(screen, id: String) -> void:
	var at: Vector2 = screen.from_screen(Vector2(screen.button_rect(id).get_center()))
	for down in [true, false]:
		var ev := InputEventMouseButton.new()
		ev.button_index = MOUSE_BUTTON_LEFT
		ev.pressed = down
		ev.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0
		ev.position = at
		screen._gui_input(ev)

## The words a screen draws now.
func _words(screen) -> Array:
	var out := []
	for cmd in screen.snapshot().cmds:
		if cmd[0] == "text":
			out.append(cmd[2])
	return out

func _panel() -> void:
	var Kit = load("res://basescape/ui_kit.gd")
	if not Kit.load_files():
		print("SKIP: no game files for the Geoscape's panel")
		return
	Engine.set_meta("tftd_geo_state", GeoState.new_game())
	change_scene_to_file("res://geoscape/geoscape.tscn")
	await _frames(10)
	var g = current_scene
	_check(g != null and g.scene_file_path == "res://geoscape/geoscape.tscn", "the Geoscape opens")
	if g == null:
		return
	var p = g._panel
	var d = g._dialog
	await _frames(2)
	# drawn as the base screens draw theirs: Kit's buttons with their labels, the readout in Kit's letters
	var buttons := 0
	for cmd in p.snapshot().cmds:
		if cmd[0] == "button":
			buttons += 1
	_check(buttons == 13, "the panel's six buttons, six speeds and the readout's box are Kit's (%d)" % buttons)
	var words := _words(p)
	for w in ["INTERCEPT", "BASES", "GRAPHS", "UFOPAEDIA", "OPTIONS", "FUNDING", "5 Secs", "1 Day", "$5,000,000",
			"Sunday", "1 Jan 2040"]:
		_check(words.has(w), "the panel says %s (%s)" % [w, words])
	_check(p.is_lit("speed0") and not p.is_lit("speed3"), "5 Secs is the speed at first")
	# the game's clicks: the side panel, the speeds, turning and zooming are silent; a window opening plays 98 and
	# its buttons click (120) on the left press
	var UiClick = load("res://scripts/ui_click.gd")
	var played: int = UiClick.played
	for id in ["speed1", "speed0", "left", "zoom_in", "zoom_out"]:
		_press(p, id)
	_check(UiClick.played == played, "the speeds, turning and zooming make no click (%d)" % (UiClick.played - played))
	_press(p, "options")
	_check(UiClick.played == played + 1 and UiClick.last_entry == UiClick.WINDOW,
		"Options: no click for the panel's button, the window's opening sound (%d, %d)" % [UiClick.played - played, UiClick.last_entry])
	_press(d, d.button_ids().back())
	_check(UiClick.played == played + 2 and UiClick.last_entry == UiClick.CLICK, "the window's Cancel clicks")
	var right := InputEventMouseButton.new()
	right.button_index = MOUSE_BUTTON_RIGHT
	right.pressed = true
	right.button_mask = MOUSE_BUTTON_MASK_RIGHT
	right.position = p.from_screen(Vector2(p.button_rect("speed0").get_center()))
	p._gui_input(right)
	_check(UiClick.played == played + 2, "a right click is silent")
	# the speeds
	_press(p, "speed3")
	_check(g.state.clock.speed == 3, "30 Mins sets the clock's speed (%d)" % g.state.clock.speed)
	_check(p.is_lit("speed3") and not p.is_lit("speed0"), "and is shown pushed in, 5 Secs not")
	_press(p, "speed5")
	_check(g.state.clock.speed == 5 and p.is_lit("speed5") and not p.is_lit("speed3"), "1 Day likewise")
	# a click let go off the button does nothing
	var ev := InputEventMouseButton.new()
	ev.button_index = MOUSE_BUTTON_LEFT
	ev.pressed = true
	ev.position = p.from_screen(Vector2(p.button_rect("speed1").get_center()))
	p._gui_input(ev)
	_check(p._held == "speed1", "held, the button is down")
	ev = ev.duplicate()
	ev.pressed = false
	ev.position = p.from_screen(Vector2(10, 10))
	p._gui_input(ev)
	_check(g.state.clock.speed == 5, "let go off it, nothing happens")
	# turning and zooming the globe
	var yaw: float = g._yaw
	var dist: float = g._dist
	_press(p, "left")
	_check(g._yaw < yaw, "the left arrow turns the globe")
	_press(p, "zoom_in")
	_check(g._dist < dist, "zoom in brings it nearer")
	_press(p, "zoom_out")
	_check(g._dist > dist * 0.9, "zoom out takes it away")
	_press(p, "speed0") # Keep the clock slow while testing modal controls.
	# Intercept: its window, in Kit's letters, the clock stopped; Cancel closes it
	_press(p, "intercept")
	_check(d.visible and _words(d).has("Launch Interception"), "Intercept opens its window (%s)" % [_words(d)])
	_check(g.state.clock.paused, "the clock stops while it is open")
	var ids: Array = d.button_ids()
	_check(ids.size() >= 2, "a choice for each craft, and Cancel (%d)" % ids.size())
	_press(d, ids.back())
	_check(not d.visible and not g.state.clock.paused, "Cancel closes it, the clock going on")
	# Options: its window
	_press(p, "options")
	_check(d.visible and _words(d).has("Game Options") and d.button_ids().size() == 5, "Options opens its window")
	_press(d, d.button_ids().back())
	_check(not d.visible, "and Cancel closes it")
	for id in ["graphs", "ufopaedia", "funding"]:
		_press(p, id)
		var desk = g.get_node_or_null("CampaignDesk")
		_check(desk != null and desk.page == id and desk.body.get_child_count() > 0 and g.state.clock.paused, "%s shows campaign data and pauses" % id)
		if desk: desk.close()
		await _frames(2)
		_check(not g.state.clock.paused, "clock resumes after " + id)
	# Bases: the base screens
	_press(p, "bases")
	await _frames(20)
	_check(current_scene != null and current_scene.scene_file_path == "res://basescape/basescape.tscn",
		"Bases opens the base screens")

## Build New Base, the globe's side: the base screens set Engine's "tftd_new_base" and open the Geoscape, which asks for
## a site, refuses land and whatever the base rules refuse, shows the cost and the area, and founds the base.
const GEO_SCENE := "res://geoscape/geoscape.tscn"
const BASE_SCENE := "res://basescape/basescape.tscn"

func _open_picking(s) -> Object:
	Engine.set_meta("tftd_geo_state", s)
	Engine.set_meta("tftd_base_id", int(s.bases[0].id))
	Engine.set_meta("tftd_new_base", true)
	change_scene_to_file(GEO_SCENE)
	await _frames(10)
	return current_scene

func _in_scene(path: String) -> bool:
	return current_scene != null and current_scene.scene_file_path == path

## A click on the globe at a point of the Earth, as the mouse makes it: the globe turned to face it, the point's place
## on the screen found, and the press and the release sent into the window.
func _click_globe(g, lat: float, lon: float, button := MOUSE_BUTTON_LEFT) -> void:
	g._look_at(lat, lon)
	await _frames(1)
	var at: Vector2 = g._cam.unproject_position(GeoMath.to_vector(lat, lon))
	var back: Vector2 = g.pick(at)
	_check(_near(back.x, lat, 0.5) and _near(fposmod(back.y - lon + 180.0, 360.0), 180.0, 0.5),
		"the screen point %s is over %.1f, %.1f (%s)" % [at, lat, lon, back])
	var mv := InputEventMouseMotion.new()
	mv.position = at
	root.push_input(mv)
	for down in [true, false]:
		var ev := InputEventMouseButton.new()
		ev.button_index = button
		ev.pressed = down
		ev.position = at
		root.push_input(ev)
	await _frames(1)

func _new_base() -> void:
	var Kit = load("res://basescape/ui_kit.gd")
	if not Kit.load_files() or not DirAccess.dir_exists_absolute(TFTD_ROOT):
		print("SKIP: no game files for Build New Base")
		return
	var s = GeoState.new_game()
	var first_id := int(s.bases[0].id)
	var g = await _open_picking(s)
	_check(g != null and g.picking, "the Geoscape opens asking for a site")
	if g == null:
		return
	var d = g._dialog
	var p = g._panel
	_check(g._bar.visible and _words(g._bar).has("SELECT SITE FOR NEW BASE") and _words(g._bar).has("CANCEL"),
		"the bar: SELECT SITE FOR NEW BASE, and Cancel (%s)" % [_words(g._bar)])
	# the bar at the top left, at the panel's scale, never under the panel, whatever the window's shape
	var was_size: Vector2i = root.size
	for wh in [Vector2i(1280, 800), Vector2i(1024, 768), Vector2i(1920, 1055), Vector2i(800, 800)]:
		root.size = wh
		await _frames(2)
		var vp: Vector2 = g.get_viewport().get_visible_rect().size
		var br: Rect2 = g._bar.get_global_rect()
		var pl: float = p.from_screen(Vector2(256, 0)).x
		var s_panel := minf(vp.x / 64.0, vp.y / 200.0)
		_check(br.position == Vector2.ZERO and br.end.x <= pl + 0.5 and _near(br.size.x / 256.0, br.size.y / 28.0, 0.01)
			and (_near(br.size.y / 28.0, s_panel, 0.01) or _near(br.end.x, pl, 0.5)),
			"at %s the bar %s is at the top left, beside the panel at %.1f" % [vp, br, pl])
	root.size = was_size
	await _frames(2)
	var t: int = s.clock.seconds
	await _frames(10)
	_check(s.clock.paused and s.clock.seconds == t, "the clock stands while a site is picked")
	_press(p, "intercept")
	_press(p, "speed3")
	_check(not d.visible and s.clock.speed == 0 and s.clock.paused, "the panel's buttons do nothing meanwhile")
	# land: the Sahara
	await _click_globe(g, 23.0, 12.0)
	_check(d.visible and _words(d).has("BASE CANNOT BE BUILT HERE"), "a click on land is refused (%s)" % [_words(d)])
	_check(g._site_mark != null and g._site_mark.visible, "the mouse's mark is on the globe")
	_press(d, d.button_ids().back())
	_check(not d.visible and g.picking and s.bases.size() == 1, "OK, and the site is still to be picked")
	# the sea: the mid-Atlantic, the North Atlantic at $800,000
	await _click_globe(g, 35.0, 320.0)
	_check(d.visible and _words(d).has("COST> $800,000") and _words(d).has("AREA> North Atlantic"),
		"a click at sea shows the cost and the area (%s)" % [_words(d)])
	_check(s.clock.paused, "the clock still stands")
	_press(d, d.button_ids().back()) # Cancel on the cost: back to picking
	_check(not d.visible and g.picking and s.bases.size() == 1 and s.funds == 5000000,
		"Cancel on the cost picks again, nothing paid")
	# Esc on the cost is its Cancel, on a refusal its OK: back to picking
	await _click_globe(g, 35.0, 320.0)
	var esc0 := InputEventKey.new()
	esc0.keycode = KEY_ESCAPE
	esc0.pressed = true
	root.push_input(esc0)
	await _frames(2)
	_check(not d.visible and g.picking and _in_scene(GEO_SCENE) and s.bases.size() == 1,
		"Esc on the cost picks again, nothing paid")
	await _click_globe(g, 23.0, 12.0)
	root.push_input(esc0)
	await _frames(2)
	_check(not d.visible and g.picking and _in_scene(GEO_SCENE), "Esc on a refusal picks again")
	# the mark follows the globe as it turns, not only the mouse
	var mark_was: Vector3 = g._site_mark.position
	g._turn(30.0, 0.0)
	await _frames(2)
	_check(g._site_mark.position.distance_to(mark_was) > 0.05 or not g._site_mark.visible,
		"the mark follows the turned globe (%s -> %s)" % [mark_was, g._site_mark.position])
	# the bar's Cancel: back to the base screens, to the base they showed
	_press(g._bar, "cancel")
	await _frames(10)
	_check(not Engine.has_meta("tftd_new_base") and _in_scene(BASE_SCENE), "Cancel goes back to the base screens")
	_check(int(Engine.get_meta("tftd_base_id", -1)) == first_id and s.bases.size() == 1, "to the same base, none founded")
	# Esc
	g = await _open_picking(s)
	var esc := InputEventKey.new()
	esc.keycode = KEY_ESCAPE
	esc.pressed = true
	root.push_input(esc)
	await _frames(10)
	_check(not Engine.has_meta("tftd_new_base") and _in_scene(BASE_SCENE), "Esc cancels")
	# the right button
	g = await _open_picking(s)
	await _click_globe(g, 35.0, 320.0, MOUSE_BUTTON_RIGHT)
	await _frames(10)
	_check(not Engine.has_meta("tftd_new_base") and _in_scene(BASE_SCENE) and s.bases.size() == 1,
		"the right button cancels")
	# not enough money
	g = await _open_picking(s)
	s.funds = 100000
	await _click_globe(g, 35.0, 320.0)
	_check(g._dialog.visible and _words(g._dialog).has("NOT ENOUGH MONEY!"), "too poor: refused (%s)" % [_words(g._dialog)])
	_press(g._dialog, g._dialog.button_ids().back())
	s.funds = 5000000
	# eight bases already
	var extra := []
	for i in 7:
		var b := {"id": s.take_id(), "name": "Extra %d" % i, "lat": -50.0, "lon": float(i * 10)}
		extra.append(b)
		s.bases.append(b)
	await _click_globe(g, 35.0, 320.0)
	_check(g._dialog.visible and _words(g._dialog).has("MAXIMUM NUMBER OF BASES REACHED"),
		"eight bases: refused (%s)" % [_words(g._dialog)])
	_press(g._dialog, g._dialog.button_ids().back())
	for b in extra:
		s.bases.erase(b)
	# confirmed: founded, paid for, and the base screens to it
	await _click_globe(g, 35.0, 320.0)
	_press(g._dialog, g._dialog.button_ids()[0])
	await _frames(10)
	_check(s.funds == 5000000 - 800000, "the base is paid for (%d)" % s.funds)
	_check(s.bases.size() == 2, "a second base")
	var nb: Dictionary = s.bases.back()
	_check(_near(nb.lat, 35.0, 0.5) and _near(nb.lon, 320.0, 0.5), "where it was clicked (%.1f, %.1f)" % [nb.lat, nb.lon])
	_check(int(Engine.get_meta("tftd_base_id", -1)) == int(nb.id) and not Engine.has_meta("tftd_new_base"),
		"the base screens are told the new base, the mode over")
	_check(_in_scene(BASE_SCENE), "and open")
	# and the globe shows it
	change_scene_to_file(GEO_SCENE)
	await _frames(10)
	g = current_scene
	_check(g != null and not g.picking and g._marks.has("base:%d" % int(nb.id)), "the globe marks the new base")

## Research and production news: Ops.advance's news shown as the game's popups, one at a time, the clock stopped while
## one is open; Allocate Research / Manufacture to that base's screens; news waiting while another window is open.
func _open_geo(s) -> Object:
	Engine.set_meta("tftd_geo_state", s)
	if Engine.has_meta("tftd_new_base"):
		Engine.remove_meta("tftd_new_base")
	change_scene_to_file(GEO_SCENE)
	await _frames(10)
	return current_scene

func _ok(d) -> void:
	_press(d, d.button_ids()[0])
	await _frames(1)

func _news() -> void:
	var Kit = load("res://basescape/ui_kit.gd")
	if not Kit.load_files():
		print("SKIP: no game files for the news")
		return
	var Ops = load("res://basescape/base_ops.gd")
	var Research = load("res://basescape/base_research.gd")
	var Work = load("res://basescape/pages_work.gd")
	var s = GeoState.new_game()
	s.strategy.next = 100000 # Isolate the base news queue from sonar alerts.
	var base: Dictionary = s.bases[0]
	Ops.ensure(s, base)
	var r: Dictionary = Research.start(s, base, "Gauss Technology")
	Research.set_scientists(s, base, r, 10)
	r.left = 1
	s.clock.seconds = 86400 - 3600 # 23:00
	var g = await _open_geo(s)
	var d = g._dialog
	_check(not d.visible, "news: nothing shown before midnight")
	s.clock.seconds = 86400 - 3 # 23:59:57: the next tick of 5 seconds crosses midnight
	s.clock.speed = 0
	for i in 60:
		await _frames(1)
		if d.visible:
			break
	_check(Research.known(s, "Gauss Technology"), "news: the research done across midnight")
	var w := _words(d)
	_check(d.visible and w.has("Research Completed") and w.has("Gauss Technology") and w.has("Laboratory") and w.has("OK - 5 secs") and d.button_ids().size() == 3
		and d.snapshot().cmds.any(func(c): return c[0] == "button" and c[3] == false), "news: Research Completed, the topic, OK (%s)" % [w])
	_check(s.clock.paused, "news: the clock stops while it is open")
	var t: int = s.clock.seconds
	await _frames(5)
	_check(s.clock.seconds == t, "news: and stands")
	await _ok(d)
	w = _words(d)
	_check(d.visible and w.has("We can now research") and w.has("Gauss Pistol") and w.has("OK")
		and w.has("Allocate Research") and w.has("OK - 5 secs") and d.button_ids().size() == 3, "news: We can now research, OK and Allocate Research (%s)" % [w])
	_check(s.clock.paused, "news: the clock still stopped for the next")
	# Allocate Research: that base's Current Research
	_press(d, d.button_ids()[2])
	await _frames(10)
	_check(_in_scene(BASE_SCENE) and int(Engine.get_meta("tftd_base_id", -1)) == int(base.id), "news: Allocate Research opens that base")
	_check(_in_scene(BASE_SCENE) and current_scene.stack.back().get_script() == Work.CurrentResearch,
		"news: on its Current Research")
	# what is left of the news waits for the Geoscape again (a produce list, if the research gave one)
	var left: Array = Engine.get_meta("tftd_geo_news", {}).get("queue", [])
	g = await _open_geo(s)
	d = g._dialog
	await _frames(2)
	if not left.is_empty():
		_check(d.visible and _words(d).has("We can now produce"), "news: the rest shown on coming back (%s)" % [_words(d)])
		while d.visible:
			await _ok(d)
	_check(not d.visible and not s.clock.paused, "news: all seen, the clock goes on")
	# We can now produce: four productions and a facility in one list; Allocate Manufacture with productions only
	var bid := int(base.id)
	g.news([{"kind": "research", "topic": "Test Topic", "base": bid, "learnt": [], "can_research": [],
		"can_produce": ["Item A", "Item B", "Item C", "Item D", "Item E"], "facilities": ["Facility F", "Facility G"]}])
	_check(_words(d).has("Research Completed") and _words(d).has("Test Topic"), "news: Research Completed first")
	await _ok(d)
	w = _words(d)
	_check(w.has("We can now produce") and w.has("Item D") and not w.has("Item E") and w.has("Facility F")
		and not w.has("Facility G") and w.has("Allocate Manufacture") and w.has("OK - 5 secs") and d.button_ids().size() == 3,
		"news: four productions and a facility, Allocate Manufacture (%s)" % [w])
	_check(not w.has("We can now research"), "news: no research list when nothing new to research")
	_press(d, d.button_ids()[2])
	await _frames(10)
	_check(_in_scene(BASE_SCENE) and current_scene.stack.back().get_script() == Work.CurrentProduction,
		"news: Allocate Manufacture opens Current Production")
	g = await _open_geo(s)
	d = g._dialog
	g.news([{"kind": "research", "topic": "Test Topic", "base": bid, "learnt": [], "can_research": [], "can_produce": [],
		"facilities": ["Facility F"]}])
	await _ok(d)
	w = _words(d)
	_check(w.has("We can now produce") and w.has("Facility F") and not w.has("Allocate Manufacture")
		and w.has("OK - 5 secs") and d.button_ids().size() == 2, "news: a facility alone, both OK speeds (%s)" % [w])
	await _ok(d)
	# a long list fits the window
	var many := []
	for i in 30:
		many.append("Topic Number %d" % i)
	g.news([{"kind": "research", "topic": "A Very Long Research Topic Name That Goes On And On Past The Window", "base": bid,
		"learnt": [], "can_research": many, "can_produce": [], "facilities": []}])
	w = _words(d)
	_check(w.size() >= 3 and w.all(func(x): return Kit.text_width(x) <= 240.0), "news: a long topic wrapped (%s)" % [w])
	await _ok(d)
	w = _words(d)
	var lines: int = w.size() - d.button_ids().size()
	_check(w.has("We can now research") and lines * 10 + d.button_ids().size() * 18 + 24 <= 200 and w.has("and 22 more"),
		"news: a long list cut to fit (%s)" % [w])
	await _ok(d)
	# production: done, money, materials; two at once, one after the other
	var bname: String = base.name
	g.news([{"kind": "production", "item": "Gauss Pistol", "base": bid, "why": "done"},
		{"kind": "production", "item": "Gauss Rifle", "base": bid, "why": "money"},
		{"kind": "production", "item": "Sonic Pistol", "base": bid, "why": "materials"}])
	var seen := []
	while d.visible:
		seen.append(" ".join(_words(d).slice(0, _words(d).size() - d.button_ids().size())))
		_check(s.clock.paused, "news: the clock stopped for each")
		await _ok(d)
	_check(seen.size() == 3, "news: three news, three popups (%s)" % [seen])
	if seen.size() == 3:
		_check(seen[0] == "Production of Gauss Pistol at %s is complete" % bname, "news: production done (%s)" % seen[0])
		_check(seen[1] == "Not enough money to produce Gauss Rifle at %s" % bname, "news: no money (%s)" % seen[1])
		_check(seen[2] == "Not enough special materials to produce Sonic Pistol at %s" % bname, "news: no materials (%s)" % seen[2])
	_check(not s.clock.paused, "news: the clock going on after the last")
	# a paused clock stays paused after the news
	s.clock.paused = true
	g.news([{"kind": "production", "item": "Gauss Pistol", "base": bid, "why": "done"}])
	await _ok(d)
	_check(not d.visible and s.clock.paused, "news: a stopped clock left stopped")
	s.clock.paused = false
	# news while Intercept's window is open waits for it to close
	_press(g._panel, "intercept")
	_check(d.visible and _words(d).has("Launch Interception"), "news: Intercept open")
	g.news([{"kind": "production", "item": "Gauss Pistol", "base": bid, "why": "done"}])
	_check(_words(d).has("Launch Interception"), "news: Intercept's window not replaced by news")
	_press(d, d.button_ids().back()) # Cancel
	await _frames(1)
	_check(d.visible and _words(d).has("Production of Gauss Pistol at %s is complete" % bname), "news: shown once Intercept is closed (%s)" % [_words(d)])
	_check(s.clock.paused, "news: the clock stopped for it")
	await _ok(d)
	_check(not d.visible and not s.clock.paused, "news: and going on after")
	# news while a site is picked for a new base waits until the picking is over
	g = await _open_picking(s)
	d = g._dialog
	g.news([{"kind": "production", "item": "Gauss Pistol", "base": bid, "why": "done"}])
	_check(not d.visible and g.picking, "news: none while a site is picked")
	_press(g._bar, "cancel")
	await _frames(10)
	g = await _open_geo(s)
	await _frames(2)
	_check(g._dialog.visible and _words(g._dialog).has("Production of Gauss Pistol at %s is complete" % bname), "news: shown back on the Geoscape")
	await _ok(g._dialog)
	# at 1 Day the clock stops at the moment of the news, not a tick (or a slow frame's ticks) past it
	d = g._dialog
	var open: Array = Research.available(s, base)
	var r2: Dictionary = Research.start(s, base, String(open[0])) if not open.is_empty() else {}
	var labs := not r2.is_empty()
	_check(labs, "news: a topic to research for the 1 Day test (%s)" % [open])
	if labs:
		Research.set_scientists(s, base, r2, 10)
		r2.left = 1
	s.clock.seconds = 86400 * 3 + 12 * 3600 # noon, 4 January
	s.clock.speed = 5
	s.clock.paused = false
	g._process(GeoClock.TICK * 4.0 + 0.001) # one slow frame: four days owed
	if labs:
		_check(d.visible and s.clock.seconds == 86400 * 4, "news: at 1 Day, stopped at midnight on 5 January (%s)" % s.clock.text())
		while d.visible:
			await _ok(d)
	s.clock.paused = false
	s.clock.seconds = 86400 * 10 + 12 * 3600 + 5 # 12:00:05: with no news, a 1 Hour tick moves its whole hour
	s.clock.speed = 4
	g._process(GeoClock.TICK + 0.001)
	_check(not d.visible and s.clock.seconds == 86400 * 10 + 13 * 3600 + 5, "news: none, the whole tick moved (%s)" % s.clock.text())
	s.clock.speed = 0
	Engine.remove_meta("tftd_geo_news")

# ---- the interception ----

func _hit_list(n: int) -> Array:
	var out := []
	for i in n:
		out.append({"tile": Vector3i(3 + i, 4, 0), "power": 60 + i})
	return out

## The state's side, with no scene: who fights, what the fight is set up with, and each kind of result applied.
func _interception_state() -> void:
	var s = GeoState.new_game()
	var triton: Dictionary = s.crafts[0]
	var cuda: Dictionary = s.crafts[1]
	var u: Dictionary = s.usos[0]
	_check(cuda.type == "BARRACUDA" and (cuda.weapons as Array).size() == 2 and int(cuda.damage) == 0,
		"the new game's Barracuda, with its two launchers")
	_check(s.interceptors_at(int(u.id)).is_empty(), "nobody at the USO yet")
	for c in [triton, cuda]:
		c.status = "there"
		c.target = {"kind": "uso", "id": u.id}
	var f: Array = s.interceptors_at(int(u.id))
	_check(f.size() == 1 and f[0] == cuda, "only the armed craft over it fight (not the Triton)")
	var setup: Dictionary = s.interception_for(int(u.id), f)
	_check(setup.uso.id == u.id and setup.uso.type == "Escort" and setup.uso.damage == 0 and setup.uso.hits.is_empty()
		and setup.depth == 2 and setup.crafts.size() == 1 and setup.crafts[0].id == cuda.id
		and setup.crafts[0].weapons[1].type == "D.U.P. Head Launcher" and setup.seed > 0 and setup.difficulty == 0, "the fight's setting (%s)" % setup)
	s.difficulty = 3
	_check(s.interception_for(int(u.id), f).difficulty == 3 and GeoState.from_json(s.to_json()).difficulty == 3,
		"the game's difficulty goes into the fight, and into the save")
	s.difficulty = 0
	# escaped: the sub goes on with its damage and its hits, which the next fight gets again
	var lines: Array = s.apply_interception({"uso_id": u.id, "result": "escaped", "uso_damage": 40, "hits": _hit_list(2),
		"score": 0, "crafts": [{"id": cuda.id, "damage": 12, "lost": false, "ammo": [4, 2], "status": "back"}]})
	_check(s.usos.size() == 1 and int(u.damage) == 40 and u.hits.size() == 2 and u.hits[1].tile == [4, 4, 0],
		"escaped: the USO goes on, damaged, its hits kept")
	_check(cuda.status == "back" and cuda.target.is_empty() and int(cuda.damage) == 12 and int(cuda.weapons[0].ammo) == 4
		and int(cuda.weapons[1].ammo) == 2, "the craft goes home with its damage and the ammunition left")
	_check(lines.has("The USO has escaped."), "and it is told (%s)" % [lines])
	cuda.status = "there"
	cuda.target = {"kind": "uso", "id": u.id}
	setup = s.interception_for(int(u.id), s.interceptors_at(int(u.id)))
	_check(setup.uso.damage == 40 and setup.uso.hits.size() == 2 and setup.crafts[0].damage == 12,
		"met again: its damage and hits go into the fight")
	# crashed: a crash site where it sank, with its type and every hit on its map
	var lat: float = u.lat
	var sites_before: int = s.sites.size()
	lines = s.apply_interception({"uso_id": u.id, "result": "crashed", "uso_damage": 200, "hits": _hit_list(3),
		"score": 75, "shot_down_by": cuda.id, "crafts": [{"id": cuda.id, "damage": 20, "lost": false, "ammo": [1, 0]}]})
	var site: Dictionary = s.sites.back()
	_check(s.usos.is_empty() and s.sites.size() == sites_before + 1 and site.kind == "crash" and site.terrain == s.CRASH_TERRAINS[site.crash_seed % s.CRASH_TERRAINS.size()]
		and site.uso_type == "Escort" and site.lat == lat, "crashed: the USO gone, a crash site where it sank")
	_check(site.uso_hits.size() == 3 and site.uso_hits[0] == {"tile": [3, 4, 0], "power": 60}, "with its hits as tiles (%s)" % [site.uso_hits])
	_check(s.score == 75 and lines.has("A crash site is marked."), "the score, and the news")
	triton.status = "there"
	triton.target = {"kind": "site", "id": site.id}
	var m: Dictionary = s.mission_for(triton)
	_check(m.uso_type == "Escort" and m.uso_hits == site.uso_hits, "the crash site's mission carries the sub and its hits")
	_check(site.depth == 2 and m.depth == 2, "fought at the depth the sub was, as the fight drew it (%d)" % m.depth)
	var back = GeoState.from_json(s.to_json())
	_check(back.to_json() == s.to_json() and back.score == 75, "saved and loaded unchanged")
	_check((back.sites.back().uso_hits as Array) == site.uso_hits and back.mission_for(back.find(back.crafts, int(triton.id))).uso_hits == m.uso_hits,
		"the hits come back from the save as they went")
	# destroyed: no site, the score doubled by the fight; a lost craft is gone
	var s2 = GeoState.new_game()
	var c2: Dictionary = s2.crafts[1]
	var u2: Dictionary = s2.usos[0]
	var n_sites: int = s2.sites.size()
	lines = s2.apply_interception({"uso_id": u2.id, "result": "destroyed", "uso_damage": 300, "hits": _hit_list(4),
		"score": 150, "crafts": [{"id": c2.id, "damage": 121, "lost": true, "ammo": [0, 0], "status": "lost"}]})
	_check(s2.usos.is_empty() and s2.sites.size() == n_sites and s2.score == 150, "destroyed: gone, no site")
	_check(s2.find(s2.crafts, int(c2.id)).is_empty() and lines.has("Barracuda-1 is lost."), "a lost craft is gone")
	# a save from before the interception: no score, no damage, hits or weapons; it loads and fights
	var old: Dictionary = GeoState.new_game().to_dict()
	old.erase("score")
	for x in old.usos:
		for k in ["damage", "hits", "depth"]:
			x.erase(k)
	for x in old.crafts:
		x.erase("damage")
		x.erase("weapons")
	for x in old.sites:
		x.erase("uso_hits")
	var s3 = GeoState.from_dict(old)
	_check(s3 != null and s3.score == 0, "an older save loads")
	var u3: Dictionary = s3.usos[0]
	setup = s3.interception_for(int(u3.id), [])
	_check(setup.uso.damage == 0 and setup.uso.hits.is_empty() and setup.depth == 2, "its USO as a whole one")
	s3.crafts[0].status = "there"
	s3.crafts[0].target = {"kind": "site", "id": s3.sites[0].id}
	_check(s3.mission_for(s3.crafts[0]).uso_hits.is_empty(), "its crash site with no hits")
	s3.crafts[1].status = "there"
	s3.crafts[1].target = {"kind": "uso", "id": u3.id}
	_check(s3.interceptors_at(int(u3.id)).is_empty(), "its unarmed craft can't fight")
	s3.apply_interception({"uso_id": u3.id, "result": "broke_off", "uso_damage": 0, "hits": [], "score": 0,
		"crafts": [{"id": s3.crafts[1].id, "damage": 5, "ammo": [1]}]})
	_check(s3.usos.size() == 1 and int(s3.crafts[1].damage) == 5 and s3.crafts[1].status == "back", "and a result applies to it")

const INTERCEPTION_SCENE := "res://interception/interception.tscn"
const Fight := preload("res://interception/fight.gd")

## The whole round, headless: a Barracuda reaches a Survey Ship, Attack takes the Geoscape into the interception,
## its fight is played to the end (simulated steps, then the epilogue on the clock) and it hands back to the Geoscape,
## which marks the crash site with the sub's hits; the Triton's mission to it carries them.
func _interception_round() -> void:
	var Kit = load("res://basescape/ui_kit.gd")
	if not Kit.load_files() or TftdMapNode.uso_map("Survey Ship").is_empty():
		print("SKIP: no game files for the interception")
		return
	AudioServer.set_bus_mute(0, true)
	var s = GeoState.new_game()
	var triton: Dictionary = s.crafts[0]
	var cuda: Dictionary = s.crafts[1]
	var u: Dictionary = s.usos[0]
	u.type = "Survey Ship"
	cuda.stance = "standard" # into its launchers' reach (the fight's default is Standoff)
	s.send_craft(int(cuda.id), "uso", int(u.id))
	var arrived := []
	for i in 400:
		arrived = s.move(600)
		if not arrived.is_empty():
			break
	_check(arrived.size() == 1 and arrived[0] == cuda, "the Barracuda catches the USO")
	Engine.remove_meta("tftd_geo_news")
	var g = await _open_geo(s)
	g._arrive(cuda)
	var d = g._dialog
	_check(d.visible and _words(d).has("Engage?") and s.clock.paused, "in range: Engage? (%s)" % [_words(d)])
	_check(g.get_node("/root/GeoMusic")._set == [9, 10, 11], "the interception's music")
	# (the clock stopped by the window) a moment whose seed brings the sub down with at least one hit (the fight is the rules alone, seeded)
	var t0: int = s.clock.seconds
	var found := false
	for k in 300:
		s.clock.seconds = t0 + k
		var setup: Dictionary = s.interception_for(int(u.id), s.interceptors_at(int(u.id)))
		var f = Fight.new(setup, int(setup.seed), 0)
		var n := 0
		while not f.over and n < 20000:
			f.step()
			n += 1
		if f.end_result == "crashed" and int(f.uso.hits) >= 1:
			found = true
			break
	_check(found, "a seed for a crash")
	_press(d, "c0") # Attack
	_check(d.visible and _words(d).has("Engaging the alien sub..."), "Attack: told the fight is being set up (%s)" % [_words(d)])
	for k in 30:
		await process_frame
		if _in_scene(INTERCEPTION_SCENE):
			break
	await _frames(2)
	var fs = current_scene
	_check(_in_scene(INTERCEPTION_SCENE), "Attack: into the interception")
	if not _in_scene(INTERCEPTION_SCENE):
		return
	_check(not Engine.has_meta("tftd_interception") and fs.setup.get("from_geoscape", false), "its setting read from the Geoscape")
	_check(fs.fight.crafts.size() == 1 and fs.fight.crafts[0].id == cuda.id and fs.fight.uso.type == "Survey Ship"
		and fs.uso_t.live, "the Barracuda against the Survey Ship, live from its battle map")
	var steps := 0
	while not fs.finished and steps < 20000:
		fs.run_steps(10)
		steps += 10
		await process_frame
	_check(fs.finished and fs.fight.end_result == "crashed", "the fight ends: %s after %d steps" % [fs.fight.end_result, steps])
	var hits: Array = fs.uso_t.hits()
	var fs_depth: int = int(fs.uso_node.get_meta("depth", -1))
	fs.time_speed = 4
	var frames := 0
	while _in_scene(INTERCEPTION_SCENE) and frames < 3000:
		await process_frame
		frames += 1
	await _frames(5)
	_check(_in_scene(GEO_SCENE), "after the epilogue, back on the Geoscape (%d frames)" % frames)
	if not _in_scene(GEO_SCENE):
		return
	g = current_scene
	d = g._dialog
	_check(not Engine.has_meta("tftd_interception_result") and not Engine.has_meta("tftd_interception_of"), "the result taken")
	_check(g.state == s and d.visible and _words(d).has("A crash site is marked.") and s.clock.paused,
		"the crash told, the clock waiting (%s)" % [_words(d)])
	var site: Dictionary = s.sites.back()
	_check(s.find(s.usos, int(u.id)).is_empty() and site.kind == "crash" and site.uso_type == "Survey Ship",
		"the USO gone, a crash site of a Survey Ship")
	var want := hits.map(func(h): return {"tile": [h.tile.x, h.tile.y, h.tile.z], "power": h.power})
	_check(hits.size() >= 1 and site.uso_hits == want, "with the fight's %d hits on its map (%s)" % [hits.size(), site.uso_hits])
	_check(cuda.status == "back" and int(cuda.weapons[0].ammo) + int(cuda.weapons[1].ammo) < 9 and s.score == 50,
		"the Barracuda heads home, torpedoes spent; the score")
	await _ok(d)
	_check(not d.visible and not s.clock.paused, "OK: the clock goes on")
	triton.status = "there"
	triton.target = {"kind": "site", "id": site.id}
	var m: Dictionary = s.mission_for(triton)
	_check(m.uso_type == "Survey Ship" and m.uso_hits == want and m.depth == fs_depth, "the crash-site battle gets the sub and its hits, at its depth (%d)" % m.depth)
	# a stray result (the interception's own demo) is not taken
	Engine.set_meta("tftd_interception_result", {"uso_id": 1, "result": "crashed", "hits": [], "crafts": []})
	var n_sites: int = s.sites.size()
	g = await _open_geo(s)
	_check(not Engine.has_meta("tftd_interception_result") and s.sites.size() == n_sites, "a result from no fight of this game is dropped")
	Engine.remove_meta("tftd_geo_news")
