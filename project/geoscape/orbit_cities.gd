extends Node3D
## Tiny, procedural settlements that make the strategic Earth feel inhabited at
## close range. Every building is generated from generic geometry; no game art.
const Geo := preload("res://geoscape/geo_math.gd")
const Orbit := preload("res://geoscape/orbit.gd")

# Population in millions is intentionally rounded: it is a visual priority, not
# a population database. Coordinates are the actual metropolitan anchors.
const CITY := [
	["Tokyo",35.68,139.69,37.2], ["Delhi",28.61,77.21,33.8], ["Shanghai",31.23,121.47,29.2], ["Dhaka",23.81,90.41,23.9],
	["São Paulo",-23.55,-46.63,22.8], ["Cairo",30.04,31.24,22.6], ["Mexico City",19.43,-99.13,21.9], ["Beijing",39.90,116.40,21.3],
	["Mumbai",19.08,72.88,20.9], ["Osaka",34.69,135.50,19.0], ["Chongqing",29.56,106.55,17.8], ["Karachi",24.86,67.01,17.6],
	["Kinshasa",-4.32,15.31,17.0], ["Lagos",6.52,3.38,16.5], ["Istanbul",41.01,28.98,15.7], ["Buenos Aires",-34.60,-58.38,15.5],
	["Kolkata",22.57,88.36,15.1], ["Manila",14.60,120.98,14.9], ["Guangzhou",23.13,113.26,14.5], ["Tianjin",39.08,117.20,14.0],
	["Lahore",31.55,74.34,13.5], ["Bengaluru",12.97,77.59,13.2], ["Rio de Janeiro",-22.91,-43.17,13.0], ["Shenzhen",22.54,114.06,12.9],
	["Moscow",55.75,37.62,12.6], ["Chennai",13.08,80.27,12.0], ["Bogotá",4.71,-74.07,11.7], ["Paris",48.86,2.35,11.3],
	["Jakarta",-6.21,106.85,11.2], ["Lima",-12.05,-77.04,11.0], ["Bangkok",13.76,100.50,10.9], ["Hyderabad",17.39,78.49,10.8],
	["Seoul",37.57,126.98,9.8], ["London",51.51,-0.13,9.6], ["Tehran",35.69,51.39,9.5], ["Chicago",41.88,-87.63,9.5],
	["Chengdu",30.57,104.07,9.4], ["Nanjing",32.06,118.80,9.3], ["Wuhan",30.59,114.31,9.0], ["Ho Chi Minh City",10.82,106.63,9.0],
	["Luanda",-8.84,13.23,8.9], ["New York",40.71,-74.01,8.8], ["Ahmedabad",23.02,72.57,8.7], ["Kuala Lumpur",3.14,101.69,8.6],
	["Xi'an",34.34,108.94,8.5], ["Hong Kong",22.32,114.17,7.5], ["Riyadh",24.71,46.68,7.5], ["Baghdad",33.31,44.37,7.4],
	["Santiago",-33.45,-70.67,7.1], ["Madrid",40.42,-3.70,6.8], ["Toronto",43.65,-79.38,6.7], ["Dar es Salaam",-6.79,39.21,6.7],
	["Johannesburg",-26.20,28.04,6.4], ["Surat",21.17,72.83,6.3], ["Pune",18.52,73.86,6.2], ["Addis Ababa",8.98,38.76,6.0],
	["Yangon",16.87,96.20,5.6], ["Nairobi",-1.29,36.82,5.5], ["Alexandria",31.20,29.92,5.5], ["Abidjan",5.36,-4.01,5.5],
	["Singapore",1.29,103.85,5.4], ["Ankara",39.93,32.86,5.3], ["Kabul",34.56,69.21,5.0], ["Casablanca",33.57,-7.59,4.3],
	["Berlin",52.52,13.40,3.7], ["Rome",41.90,12.50,4.3], ["Los Angeles",34.05,-118.24,12.5], ["San Francisco",37.77,-122.42,4.6],
	["Seattle",47.61,-122.33,4.0], ["Miami",25.76,-80.19,6.2], ["Houston",29.76,-95.37,7.1], ["Dallas",32.78,-96.80,7.6],
	["Washington",38.91,-77.04,6.4], ["Boston",42.36,-71.06,4.9], ["Atlanta",33.75,-84.39,6.3], ["Vancouver",49.28,-123.12,2.7],
	["Montreal",45.50,-73.57,4.3], ["Havana",23.11,-82.37,2.1], ["Caracas",10.48,-66.90,2.9], ["Montevideo",-34.90,-56.16,1.8],
	["Perth",-31.95,115.86,2.2], ["Sydney",-33.87,151.21,5.3], ["Melbourne",-37.81,144.96,5.1], ["Brisbane",-27.47,153.03,2.6],
	["Auckland",-36.85,174.76,1.7], ["Cape Town",-33.92,18.42,4.8], ["Durban",-29.86,31.02,3.9], ["Accra",5.56,-0.20,5.1],
	["Dakar",14.72,-17.47,3.9], ["Algiers",36.75,3.06,3.0], ["Tunis",36.81,10.18,2.7], ["Tripoli",32.89,13.19,1.2],
	["Athens",37.98,23.73,3.2], ["Kyiv",50.45,30.52,3.0], ["Warsaw",52.23,21.01,1.8], ["Helsinki",60.17,24.94,1.3],
	["Dubai",25.20,55.27,3.0], ["Doha",25.29,51.53,2.4], ["Jeddah",21.49,39.19,4.7], ["Muscat",23.59,58.41,1.6],
	["Taipei",25.03,121.57,7.0], ["Pyongyang",39.04,125.76,3.0], ["Sapporo",43.06,141.35,2.0], ["Fukuoka",33.59,130.40,2.6],
	["Bandung",-6.92,107.62,3.8], ["Surabaya",-7.25,112.75,3.0], ["Hanoi",21.03,105.85,5.1], ["Phnom Penh",11.56,104.93,2.3],
	["Kathmandu",27.72,85.32,1.6], ["Tashkent",41.30,69.28,2.6], ["Almaty",43.24,76.89,2.2], ["Novosibirsk",55.01,82.92,1.6],
	["Krasnoyarsk",56.01,92.87,1.2], ["Vladivostok",43.12,131.89,0.6], ["Reykjavík",64.15,-21.94,0.2]
]

var _cities: Array[Dictionary] = []
var _material := ShaderMaterial.new()
var _box := BoxMesh.new()
var _clock := 0.
var _last_distance := -1.

static func anchors() -> Array:
	return CITY

func setup(host: Node3D) -> void:
	name = "OrbitCities"
	if not get_parent(): host.add_child(self)
	_material.shader = preload("res://geoscape/orbit_city.gdshader")
	_box.size = Vector3.ONE
	for row in CITY:
		var node := MultiMeshInstance3D.new()
		node.name = "City_%s" % row[0].replace(" ","_")
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.material_override = _material
		node.visible = false
		add_child(node)
		_cities.append({"row":row,"node":node,"normal":Geo.to_vector(row[1],row[2]),"built":false})
	visible = false

func update(distance: float, mode: int, sun: Vector3, camera: Camera3D) -> void:
	var fade := 1.-smoothstep(1.10,1.29,distance)
	visible = fade>.01 and mode==0
	if not visible: return
	_material.set_shader_parameter("sun",sun)
	_material.set_shader_parameter("visibility",fade)
	_clock += get_process_delta_time()
	var refresh := _clock >= .25 or absf(distance-_last_distance)>.025
	if refresh:
		_clock = 0.
		_last_distance = distance
	var rect := get_viewport().get_visible_rect().grow(125.)
	var origin := camera.get_camera_transform().origin
	for city in _cities:
		var n: Vector3 = city.normal
		var node: MultiMeshInstance3D = city.node
		node.visible = n.dot(origin)>1. and not camera.is_position_behind(n) and rect.has_point(camera.unproject_position(n))
		if not node.visible: continue
		if not city.built or refresh:
			_build(city,distance)

func _build(city: Dictionary, distance: float) -> void:
	var row: Array = city.row
	var n: Vector3 = city.normal
	var east := Vector3(n.z,0.,-n.x).normalized()
	var north := n.cross(east)
	var spin := deg_to_rad(float(row[0].hash()%58)-29.)
	var grid := Basis(n,spin)
	east = grid*east
	north = grid*north
	var rng := RandomNumberGenerator.new()
	rng.seed = row[0].hash()
	var area := clampf(sqrt(row[3])*.22,.42,1.)
	var radius := roundi(16.*area)
	var pitch := .000128
	var transforms: Array[Transform3D] = []
	# A broken street grid and a set-back central district. Place each
	# building separately, rejecting water even when the city spans a bay.
	for j in range(-radius,radius+1):
		for i in range(-radius,radius+1):
			var r := Vector2(i,j).length()/radius
			if r>1. or rng.randf()<.07+.64*r*r or (i+2)%7==0 or (j-2)%8==0: continue
			var offset := east*(i+rng.randf_range(-.15,.15))+north*(j+rng.randf_range(-.15,.15))
			var local_up := (n+offset*pitch).normalized()
			var coord := Geo.to_lat_lon(local_up)
			var z := Orbit.metres(coord.x,coord.y,Orbit.detail_weight(distance))
			var w := pitch*rng.randf_range(.46,.83)
			var h := (.000057+rng.randf()*.000095+pow(1.-r,3.)*rng.randf_range(.00014,.00066))*area
			if z<=0. or z>4800.: continue
			var foot := local_up*(1.+z*(127./9000.)*.000094-.000018)
			var basis := Basis(east,local_up,-north)
			transforms.append(Transform3D(basis.scaled_local(Vector3(w,h,w*.84)),foot+local_up*h*.5))
			if h>.00020:
				transforms.append(Transform3D(basis.scaled_local(Vector3(w*.67,h*.21,w*.61)),foot+local_up*h*1.105))
	var node: MultiMeshInstance3D = city.node
	var mm := node.multimesh
	if not mm:
		mm = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = _box
		node.multimesh = mm
	if mm.instance_count!=transforms.size(): mm.instance_count = transforms.size()
	for k in transforms.size(): mm.set_instance_transform(k,transforms[k])
	city.built = true
