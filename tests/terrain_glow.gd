extends SceneTree
# Alien gear that shines (src/bridge/tftd_map_glow.cpp, scripts/terrain_glow.gd): the alien sub's consoles, lamps and
# power source glow and light their surroundings; the lights are capped; the original's light sources still count for
# sight; a glowing part destroyed goes dark.
# godot --headless --path project --script ../tests/terrain_glow.gd
func _initialize() -> void:
	var fails := 0
	var s = load("res://scenes/battle.tscn").instantiate(); var map = s.get_node("TftdMapNode")
	map.battle_seed = 4; map.battle_hour = 22; map.battle_minute = 0; root.add_child(s)
	for i in 3: await process_frame
	var glow = s.get_node("TerrainGlow")
	var all: Array = map.get_glow_sources()
	var names := {}
	var original := 0
	for g in all:
		names[g.name] = true
		if g.original: original += 1
	print("glowing parts ", all.size(), " (", original, " the original's light sources): ", names.keys())
	print("lights ", glow._lights.size(), " pulsing materials ", glow._materials.size())
	if all.size() == 0: fails += 1
	if glow._lights.size() == 0 or glow._lights.size() > glow.MAX_LIGHTS: fails += 1
	# The original's rule: a lit object lights the tiles round it for sight, as a flare does.
	for g in all:
		if g.original:
			var shade: int = map.get_tile_shade(g.tile)
			print("original light source ", g.name, " at ", g.tile, " shade ", shade)
			if shade != 0: fails += 1
			break
	# Destroyed: it glows no more.
	var target: Dictionary = {}
	for g in all:
		if g.slot == 3 and not g.original: target = g; break
	if not target.is_empty():
		map.apply_terrain_damage(target.tile, 3, 255)
		var after: Array = map.get_glow_sources()
		var still := after.any(func(x): return x.tile == target.tile and x.part == target.part)
		print("destroyed ", target.name, " at ", target.tile, ": still glowing ", still, " (", all.size(), " -> ", after.size(), ")")
		if still: fails += 1
		# No shot or blast told the lights: they notice by themselves within a few seconds.
		var before: int = glow.sources
		await create_timer(2.6).timeout
		print("lights noticed the break: sources ", before, " -> ", glow.sources)
		if glow.sources != after.size(): fails += 1
	# Pulses stay within bounds.
	for k in 5:
		for t in [0.0, 1.3, 7.7]:
			var p: float = glow.pulse(k, t)
			if p < 0.2 or p > 1.01: fails += 1
	print("FAILS=", fails)
	quit()
