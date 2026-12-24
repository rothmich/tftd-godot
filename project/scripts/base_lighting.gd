extends RefCounted

# The ceiling is cut away for play. Keep its downlights on the corresponding
# deck so the map's normal level visibility also hides the light sources.
static func apply(world: Node, map: TftdMapNode) -> void:
	var holder: WorldEnvironment = world.get_node("WorldEnvironment")
	holder.set_meta("outside_environment", holder.environment)
	holder.environment = holder.environment.duplicate()
	var env := holder.environment
	env.background_color = Color("080f18")
	env.ambient_light_color = Color("a3bada")
	env.ambient_light_energy = 0.25
	env.tonemap_white = 1.85
	env.ssao_enabled = true
	env.ssao_radius = 1.32
	env.ssao_intensity = 2.25
	env.ssao_light_affect = 0.55
	env.ssao_detail = 0.8
	env.glow_enabled = true
	env.glow_intensity = 0.42
	env.glow_hdr_threshold = 1.15
	var key: DirectionalLight3D = world.get_node("DirectionalLight3D")
	key.light_color = Color("d8eaff")
	key.light_energy = 0.33
	key.look_at_from_position(Vector3(-0.45, 1.0, -0.32), Vector3.ZERO)
	key.shadow_enabled = true
	var fill: DirectionalLight3D = world.get_node("FrontLight")
	fill.light_color = Color("bdd6e9")
	fill.light_energy = 0.13
	for z in map.get_level_count():
		var deck := map.get_node_or_null("Level_%d" % z)
		if not deck or deck.has_node("Downlights"): continue
		var bank := Node3D.new()
		bank.name = "Downlights"
		deck.add_child(bank)
		for y in range(0, map.get_map_rows(), 5):
			for x in range(0, map.get_map_cols(), 5):
				_light_bay(bank, map, Vector3i(x, y, z))

static func _light_bay(bank: Node3D, map: TftdMapNode, start: Vector3i) -> void:
	var best := 100
	var tile := start
	var floor_id := ""
	for y in range(start.y, mini(start.y + 5, map.get_map_rows())):
		for x in range(start.x, mini(start.x + 5, map.get_map_cols())):
			var at := Vector3i(x, y, start.z)
			var parts := map.get_tile_part_names(at)
			if parts[0].is_empty() or not parts[3].is_empty(): continue
			var score := at.distance_squared_to(start + Vector3i(2, 2, 0))
			if score >= best: continue
			best = score
			tile = at
			floor_id = parts[0]
	if floor_id.is_empty(): return
	var wet := (floor_id >= "XBASES03_33" and floor_id <= "XBASES03_36") or (floor_id >= "XBASES04_00" and floor_id <= "XBASES04_04")
	var warm := floor_id.begins_with("XBASES05") or floor_id in ["XBASES01_54", "XBASES01_56"]
	var light := SpotLight3D.new()
	light.position = Vector3(tile.x * 2 + 1, tile.z * 2.4 + 2.22, tile.y * 2 + 1)
	light.rotation_degrees.x = -90
	light.light_color = Color("72dcff") if wet else Color("ffbe79") if warm else Color("d3eeff")
	light.light_energy = 2.25 if wet else 4.35
	light.spot_angle = 73
	light.spot_angle_attenuation = 0.55
	light.spot_range = 5.8
	light.spot_attenuation = 0.66
	light.light_specular = 0.5
	bank.add_child(light)
