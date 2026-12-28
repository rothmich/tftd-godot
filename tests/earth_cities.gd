extends SceneTree

const Cities := preload("res://geoscape/orbit_cities.gd")

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var host := Node3D.new()
	root.add_child(host)
	var camera := Camera3D.new()
	camera.position = Vector3(0,0,1.07)
	host.add_child(camera)
	var cities := Cities.new()
	host.add_child(cities)
	cities.setup(host)
	assert(cities.get_child_count() == Cities.anchors().size())
	cities.update(1.07,0,Vector3(0,0,1),camera)
	assert(cities.visible)
	assert(cities._cities.size() >= 100)
	cities.update(2.1,0,Vector3(0,0,1),camera)
	assert(not cities.visible)
	cities.update(1.07,1,Vector3(0,0,1),camera)
	assert(not cities.visible)
	print("earth_cities: %d anchors and close/day/night/zoom-out checks passed" % cities._cities.size())
	quit()
