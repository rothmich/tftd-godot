extends SceneTree
# The Geoscape's framework: the clock and calendar, a saved game going to JSON and back unchanged, movement along great
# circles, the world map read from the player's game files, and the round from a craft reaching a site into the
# battle's settings and back with a result.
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
	_base_life()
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
