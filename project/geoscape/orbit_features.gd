extends Control
## Screen-space annotations stay legible at 720p and 4K. All picking is handled
## by the host so decorative labels can never swallow a click or reveal a target.
const Geo := preload("res://geoscape/geo_math.gd")
const Prefs := preload("res://geoscape/preferences.gd")
const Orbit := preload("res://geoscape/orbit.gd")
const CityLayer := preload("res://geoscape/orbit_cities.gd")
const SEAFLOOR := [
	["Mid-Atlantic Ridge",26.1,-44.8],["Mariana Trench",11.35,142.2],["Puerto Rico Trench",19.7,-66.5],
	["East Pacific Rise",-16.,-113.2],["Tonga Trench",-23.3,-174.7],["Aleutian Trench",50.,-173.],
	["Java Trench",-10.4,109.],["Central Indian Ridge",-13.,66.],["Walvis Ridge",-28.,3.],
	["Romanche Fracture Zone",-.95,-18.5],["Japan Trench",38.,143.8],["Peru–Chile Trench",-23.,-71.8],
	["South Sandwich Trench",-56.,-25.],["Cayman Trough",18.3,-81.5],["Philippine Trench",10.,126.8],
	["Azores Plateau",38.,-28.],["Reykjanes Ridge",59.,-29.],["Hawaiian Ridge",24.,-164.],
	["Ninetyeast Ridge",-13.,89.7],["Kerguelen Plateau",-54.,75.],["Red Sea Rift",20.,38.6],
	["Carlsberg Ridge",6.,61.],["Mid-Atlantic Ridge",-31.,-13.],["Gakkel Ridge",85.,65.]
]
const TINT := {"base":Color("68ffbc"), "craft":Color("ffdb82"), "uso":Color("ff7461"), "site":Color("ffb560")}
const SHADOW := Color(.006,.014,.035,.85)
var host
var _used: Array[Rect2] = []
var _scale := 1.
var _limit := 0.

func setup(scene) -> void:
	host = scene
	name = "Geography"
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

func _process(_elapsed: float) -> void:
	queue_redraw()

func _tag(point: Vector2, caption: String, tint: Color, weight: int) -> bool:
	var font := ThemeDB.fallback_font
	var px := maxi(11,roundi((14. if weight == 2 else 13.) * _scale))
	var width := font.get_string_size(caption,HORIZONTAL_ALIGNMENT_LEFT,-1,px).x
	var p := (point + Vector2(11, 4) * _scale).round()
	if p.x + width > _limit - 8.: p.x = point.x - width - 12.*_scale
	var box := Rect2(p-Vector2(4,px),Vector2(width+8,px*1.5)).grow(4.*_scale)
	if box.position.x < 0 or box.position.y < 0 or box.end.y > size.y or point.x >= _limit: return false
	for other in _used:
		if box.intersects(other): return false
	_used.append(box)
	draw_string_outline(font,p,caption,HORIZONTAL_ALIGNMENT_LEFT,-1,px,roundi(4.*_scale),SHADOW)
	draw_string(font,p,caption,HORIZONTAL_ALIGNMENT_LEFT,-1,px,tint)
	return true

func _draw() -> void:
	if not host or not host._dialog or host.has_node("CampaignDesk"): return
	_scale = size.y / 1080.
	_limit = size.x - size.y * .32
	_used.clear()
	var camera: Camera3D = host._cam
	var origin := camera.get_camera_transform().origin
	var labels := bool(Prefs.value("labels",true))
	for key in host._marks:
		var node: Node3D = host._marks[key]
		if not node.visible: continue
		var p := camera.unproject_position(node.global_position)
		if p.x > _limit: continue
		var tint: Color = TINT[key.get_slice(":",0)]
		draw_circle(p,8.*_scale,SHADOW,true,-1.,true)
		draw_arc(p,6.5*_scale,0.,TAU,30,tint,1.6*_scale,true)
		draw_circle(p,2.5*_scale,tint,true,-1.,true)
		if labels: _tag(p,node.get_meta("caption",""),tint,2)
	if host.picking and is_instance_valid(host._site_mark) and host._site_mark.visible:
		var at := camera.unproject_position(host._site_mark.position)
		var accent := Color("64ffbc") if host._site_ok else Color("ff7461")
		var r := maxf(11.,14.*_scale)
		draw_arc(at,r,0.,TAU,48,SHADOW,5.*_scale,true)
		draw_arc(at,r,0.,TAU,48,accent,2.*_scale,true)
		for d in [Vector2.UP,Vector2.DOWN,Vector2.LEFT,Vector2.RIGHT]:
			draw_line(at+d*r*.80,at+d*r*1.28,accent,2.*_scale,true)
	if host.picking or host._dialog.visible: return
	var floor_view: bool = host._earth_mode == 1
	if labels and host._show_places and (floor_view or host._dist < 3.45):
		var tint := Color("c3f6fa") if floor_view else Color("e0e8ef")
		var places: Array = SEAFLOOR if floor_view else CityLayer.anchors()
		for place in places:
			if not floor_view:
				var population: float = place[3]
				var minimum := 0.0 if host._dist < 1.48 else (1.7 if host._dist < 1.9 else (4.0 if host._dist < 2.78 else 8.0))
				if population < minimum: continue
			var normal := Geo.to_vector(place[1],place[2])
			if normal.dot(origin) < 1.+ .07*(origin.length()-1.): continue
			var p := camera.unproject_position(normal*Orbit.surface_radius(place[1],place[2],host._earth_mode,host._dist))
			var lift := 0. if floor_view or host._earth_mode!=0 else (1.-smoothstep(1.08,1.25,host._dist))*45.*_scale
			var pin := p-Vector2(0.,lift)
			if _tag(pin,place[0],tint,1):
				if lift>4.:
					draw_line(pin,p-Vector2(0.,lift*.37),Color(.70,.89,.92,.77),maxf(1.,_scale),true)
				draw_circle(pin,3.6*_scale,SHADOW,true,-1.,true)
				draw_circle(pin,2.*_scale,tint,true,-1.,true)
	var cursor := get_viewport().get_mouse_position()
	if cursor.x < 1 or cursor.y < 1 or cursor.x >= _limit or not get_viewport_rect().has_point(cursor): return
	var geo: Vector2 = host.pick(cursor)
	if is_nan(geo.x): return
	var lon := wrapf(geo.y,-180.,180.)
	var value := Orbit.metres(geo.x,lon)
	var readout := "%.2f° %s    %.2f° %s     ·     " % [absf(geo.x),"N" if geo.x >= 0 else "S",absf(lon),"E" if lon >= 0 else "W"]
	if host._earth_mode == 2:
		readout += "CAMPAIGN SEA" if host.world.get_texture_at(geo.x,geo.y) >= 0 else "CAMPAIGN LAND"
	else:
		readout += ("DEPTH   ≈ %.1f km" if value < 0. else "ELEVATION   ≈ %.1f km") % (absf(value)*.001)
	var px := maxi(11, roundi(14.*_scale))
	var font := ThemeDB.fallback_font
	var anchor := Vector2(30.*_scale,size.y-30.*_scale)
	var extent := font.get_string_size(readout,HORIZONTAL_ALIGNMENT_LEFT,-1,px)
	draw_rect(Rect2(anchor-Vector2(12.*_scale,extent.y),extent+Vector2(24.,12.)*_scale),Color(.007,.023,.043,.91))
	draw_string(font,anchor,readout,HORIZONTAL_ALIGNMENT_LEFT,-1,px,Color("bdebf1"))
