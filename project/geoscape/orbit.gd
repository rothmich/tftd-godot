extends RefCounted
## Offline orbital renderer. The original TftdGeoWorld remains the sole gameplay
## surface. No downloads, image compression or per-frame CPU mesh updates.
const Terrain := preload("res://geoscape/orbit_terrain.gd")
var terrain
var cities
var _range := 3.2
static var _active: WeakRef
const SURFACE := preload("res://geoscape/orbit.gdshader")
const SKY := preload("res://geoscape/orbit_stars.gdshader")
const AIR := preload("res://geoscape/orbit_air.gdshader")
const DIRECTORY := "res://../cache/fidelity/earth/"
const LAYERS := ["day.bc7", "lights.r8", "height.r8", "relief.bc7", "clouds.r8"]
const W := 8192
const H := 4096
const REGION_SIZE := 7200
const REGIONS := [Vector2(135.,15.), Vector2(75.,30.), Vector2(-45.,30.), Vector2(-75.,30.)]
static var _local_heights := PackedByteArray()
static var _textures := {}
static var _heights := PackedByteArray()
var ground: ShaderMaterial
var air: ShaderMaterial
var stars: ShaderMaterial
var last_time := -1
var last_mode := -1
static var _mesh: SphereMesh

static func detail_available(folder: String) -> bool:
	var rd := RenderingServer.get_rendering_device()
	if not rd or rd.limit_get(RenderingDevice.LIMIT_MAX_TEXTURE_SIZE_2D) < 16384: return false
	if OS.get_environment("TFTD_EARTH_8K") == "1": return false
	for name in ["day16.bc7","relief16.bc7"]:
		var path := ProjectSettings.globalize_path(folder.path_join(name))
		if not FileAccess.file_exists(path): return false
		var stream := FileAccess.open(path, FileAccess.READ)
		if not stream or stream.get_length() != 178957008: return false
	return true


static func _regional_maps(folder: String, maps: Dictionary) -> void:
	# BC5 holds two tangent components. Store elevation separately, so that
	# compression does not introduce steps or noise into the height readout.
	var local := ProjectSettings.globalize_path(folder.path_join("regions"))
	var slopes := local.path_join("normal.bc5")
	var heights := local.path_join("height.r8")
	if not FileAccess.file_exists(slopes) or not FileAccess.file_exists(heights): return
	var bc5 := FileAccess.open(slopes, FileAccess.READ)
	var raw := FileAccess.open(heights, FileAccess.READ)
	if not bc5 or not raw or bc5.get_length() != 69123104 or raw.get_length() != 69119844: return
	var normals := Image.create_from_data(REGION_SIZE,REGION_SIZE,true,Image.FORMAT_RGTC_RG,bc5.get_buffer(69123104))
	var values := raw.get_buffer(69119844)
	var depth := Image.create_from_data(REGION_SIZE,REGION_SIZE,true,Image.FORMAT_R8,values)
	if not normals or not depth or normals.is_empty() or depth.is_empty(): return
	maps["region_height"] = ImageTexture.create_from_image(depth)
	maps["region_slope"] = ImageTexture.create_from_image(normals)
	_local_heights = values.slice(0,REGION_SIZE*REGION_SIZE)

static func read_maps(folder := DIRECTORY) -> bool:
	if folder == DIRECTORY and _textures.has("day_tex"): return true
	var maps := {}
	var elevation := PackedByteArray()
	var detail := detail_available(folder)
	for file in LAYERS:
		var bc: bool = file.ends_with(".bc7")
		var factor := 2 if bc and detail else 1
		var source: String = file.replace(".bc7","16.bc7") if factor == 2 else file
		var path := ProjectSettings.globalize_path(folder.path_join(source))
		if not FileAccess.file_exists(path): return false
		var handle := FileAccess.open(path, FileAccess.READ)
		var length := 178957008 if factor == 2 else (44739280 if bc else 44739243)
		if not handle or handle.get_length() != length: return false
		var bytes := handle.get_buffer(length)
		if bytes.size() != length: return false
		if file == "height.r8": elevation = bytes.slice(0, W * H)
		var image := Image.create_from_data(W * factor, H * factor, true, Image.FORMAT_BPTC_RGBA if bc else Image.FORMAT_R8, bytes)
		if not image or image.is_empty(): return false
		maps[file.get_basename() + "_tex"] = ImageTexture.create_from_image(image)
	if OS.get_environment("TFTD_EARTH_8K") != "1":
		_regional_maps(folder,maps)
	_textures = maps
	_heights = elevation
	return true

static func _code(data: PackedByteArray, width: int, x: float, y: float) -> float:
	var row := floori(y) * width
	var next := mini(row+width, data.size()-width)
	var a := posmod(floori(x),width)
	var b := (a+1)%width
	var t := x-floorf(x)
	return lerpf(lerpf(data[row+a],data[row+b],t),lerpf(data[next+a],data[next+b],t),y-floorf(y))

static func metres(lat: float, lon: float, detail := 1.) -> float:
	if _heights.is_empty(): return 0.0
	var x := fposmod(lon + 180.,360.) * W/360. - .5
	var y := clampf((90.-lat) * H/180.-.5, 0., H-1.)
	var raw := _code(_heights,W,x,y)
	if detail > 0. and not _local_heights.is_empty():
		var longitude := wrapf(lon,-180.,180.)
		for i in REGIONS.size():
			var u: float = (longitude-REGIONS[i].x)/15.
			var v: float = (REGIONS[i].y-lat)/15.
			var edge := minf(minf(u,1.-u),minf(v,1.-v))
			if edge <= .002: continue
			var local := _code(_local_heights,REGION_SIZE,(u+(i%2))*3600.-.5,(v+(i>>1))*3600.-.5)
			raw = lerpf(raw,local,detail*smoothstep(.002,.045,edge))
			break
	raw -= 128.
	var fallback := raw * (11000. / 128. if raw < 0. else 9000. / 127.)
	if detail>0. and _active:
		var live = _active.get_ref()
		if live: return live.sample_height(lat,lon,fallback,detail)
	return fallback

static func detail_weight(distance: float) -> float:
	return 1.-smoothstep(1.32,1.82,distance)

func focus(direction: Vector3, distance: float) -> void:
	_range = distance
	if terrain: terrain.focus(direction,distance)
	var detail := detail_weight(distance)
	ground.set_shader_parameter("focus_dir", direction)
	ground.set_shader_parameter("density_scale", lerpf(1.,lerpf(.056,.145,smoothstep(1.07,1.27,distance)),detail))
	ground.set_shader_parameter("region_blend", detail if _textures.has("region_slope") else 0.)

static func surface_radius(lat: float, lon: float, mode: int, distance := 1.18) -> float:
	if mode == 2: return 1.
	var h := metres(lat,lon,detail_weight(distance))
	if h > 0.: return 1. + h * (127./9000.) * .000094
	return 1. + h * (128./11000.) * .000155 if mode == 1 else 1.

func build(host: Node3D, surface: ShaderMaterial, sphere: SphereMesh) -> SphereMesh:
	if not _mesh:
		# 4.19 million triangles on the full-detail renderer. Keep the same
		# geometry across menu transitions and all three chart projections.
		var seg := 2048 if _textures["day_tex"].get_width() > W else 1024
		sphere.radial_segments = seg
		sphere.rings = (seg >> 1) - 1
		_mesh = sphere
	ground = surface
	ground.shader = SURFACE
	for key in _textures: ground.set_shader_parameter(key, _textures[key])
	if Terrain.available(DIRECTORY):
		var stream := Terrain.new()
		host.add_child(stream)
		if stream.setup(DIRECTORY,ground):
			terrain = stream
			_active = weakref(stream)
		else:
			stream.queue_free()
	cities = load("res://geoscape/orbit_cities.gd").new()
	cities.setup(host)
	var halo := MeshInstance3D.new()
	halo.name = "Exosphere"
	var sky := SphereMesh.new()
	sky.radius = 1.041
	sky.height = 2.082
	sky.radial_segments = 384
	sky.rings = 191
	halo.mesh = sky
	halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	air = ShaderMaterial.new()
	air.shader = AIR
	halo.material_override = air
	host.add_child(halo)
	return _mesh

func background(back: CanvasLayer) -> void:
	var space := ColorRect.new()
	space.mouse_filter = Control.MOUSE_FILTER_IGNORE
	space.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	stars = ShaderMaterial.new()
	stars.shader = SKY
	space.material = stars
	back.add_child(space)

func terrain_ready() -> bool:
	return terrain != null and terrain.settled() and terrain.failures()==0

func update(utc: int, sun: Vector3, mode: int, camera: Camera3D) -> void:
	# Infinite-distance sun projection. A ray behind the limb must not bloom
	# through solid Earth. Offset is accounted for by get_camera_transform.
	if terrain: terrain.advance(camera.get_process_delta_time())
	if cities: cities.update(_range,mode,sun,camera)
	var frame := camera.get_camera_transform()
	var local := frame.basis.transposed() * sun
	var tangent := frame.origin.cross(sun).length()
	var visible := smoothstep(.998,1.010,tangent) if frame.origin.dot(sun) < 0. else 1.
	if local.z < -.5 and mode == 0 and visible > 0.:
		var focal := .5 / tan(deg_to_rad(camera.fov)*.5)
		var center := Vector2(local.x,-local.y)*focal/-local.z
		stars.set_shader_parameter("solar",Vector3(center.x,center.y,visible))
	else:
		stars.set_shader_parameter("solar",Vector3.ZERO)
	if last_mode != mode:
		last_mode = mode
		ground.set_shader_parameter("layer", mode)
		air.set_shader_parameter("intensity", 1.0 if mode == 0 else 0.45)
	if last_time == utc: return
	last_time = utc
	air.set_shader_parameter("sun_dir", sun)
	ground.set_shader_parameter("sun_dir", sun)
	# Wrap one longitude revolution every 18 days. No jump at midnight.
	ground.set_shader_parameter("drift", float(utc % 1555200) / 1555200.0)
	ground.set_shader_parameter("swell", TAU * float(utc % 86400) / 86400.0)
