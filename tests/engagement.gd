extends SceneTree
const State := preload("res://geoscape/geo_state.gd")

func _initialize():
	var s = State.new_game()
	var u: Dictionary = s.usos[0]
	var c: Dictionary = s.crafts[1]
	c.status = "there"
	c.target = {"kind":"uso","id":u.id}
	var manta := c.duplicate(true)
	manta.id = s.take_id()
	manta.type = "MANTA"
	s.crafts.append(manta)
	assert(s.interceptors_at(u.id).size() == 2)
	u.depth = 4
	assert(s.interceptors_at(u.id) == [manta])
	u.depth = 0
	assert(s.interceptors_at(u.id).is_empty())
	u.depth = 2
	u.lat = 48.0
	u.lon = 10.0
	assert(not s.over_water(u) and s.interceptors_at(u.id).is_empty())
	c.status = "out"
	c.shadowing = true
	c.lat = u.lat
	c.lon = u.lon
	u.speed = 0
	assert(s.move(5).is_empty())
	u.lat = 10.0
	u.lon = 320.0
	c.lat = u.lat
	c.lon = u.lon
	assert(s.move(5) == [c] and not c.has("shadowing"))
	var count: int = s.sites.size()
	u.lat = 48.0
	u.lon = 10.0
	s.apply_interception({"uso_id":u.id,"result":"crashed"})
	assert(s.sites.size() == count and s.usos.is_empty())
	print("ENGAGEMENT PASS")
	quit()
