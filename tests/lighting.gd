extends SceneTree
# The light by the game's rules (tftd_map_light.cpp): the same battle at noon and at 9 pm. The sun's shade, the
# aquanauts' own light, a chemical flare's light, and darkness hiding aliens more than 9 tiles away.
# godot --headless --path project --script ../tests/lighting.gd
func run(hour: int) -> Dictionary:
	var s = load("res://scenes/battle.tscn").instantiate(); var map = s.get_node("TftdMapNode"); map.battle_seed = 7; map.battle_hour = hour; map.battle_minute = 0; root.add_child(s)
	for i in 3: await process_frame
	map.update_visibility()
	var u = map.get_units().filter(func(x): return x.get_faction() == 0)[0]
	var p: Vector3i = u.get_grid_pos()
	var sx := 1 if p.x < map.get_map_cols() / 2 else -1
	var out := {"sun": map.get_sun_shade(), "at_unit": map.get_tile_shade(p), "5_away": map.get_tile_shade(p + Vector3i(5 * sx, 0, 0)),
		"12_away": map.get_tile_shade(p + Vector3i(12 * sx, 0, 0)), "far_open": map.get_tile_shade(Vector3i(1, 1, map.get_level_count() - 1)),
		"far_ground": map.get_tile_shade(Vector3i(1, 1, 0))}
	var seen := 0; var dark_far := 0; var dark_far_seen := 0
	for a in map.get_units():
		if a.get_faction() != 1: continue
		if a.visible: seen += 1
		var near := 999
		for x in map.get_units():
			if x.get_faction() == 0:
				var d: Vector3i = (x.get_grid_pos() - a.get_grid_pos()).abs()
				near = mini(near, maxi(d.x, d.y) * 2 + mini(d.x, d.y))
		if near > 18 and map.get_tile_shade(a.get_grid_pos()) > 9:
			dark_far += 1
			if a.visible: dark_far_seen += 1
	out["aliens_seen"] = seen; out["far_in_dark"] = dark_far; out["far_in_dark_seen"] = dark_far_seen
	# a flare far from everybody lights its surroundings
	var spot := Vector3i(2, 2, 0)
	var before: int = map.get_tile_shade(spot + Vector3i(3, 0, 0))
	map.spawn_item(27, spot); map.update_light()
	out["flare_3_away"] = [before, map.get_tile_shade(spot + Vector3i(3, 0, 0))]
	out["lamps"] = s._unit_lamps.size()
	s.queue_free(); await process_frame; await process_frame
	return out

func _initialize() -> void:
	var fails := 0
	var day := await run(12)
	var night := await run(21)
	print("noon: ", day)
	print("9 pm: ", night)
	if day.sun != 0 or night.sun != 16: fails += 1
	if night.at_unit != 0 or night["5_away"] > 5 or night["12_away"] > 12 or night["12_away"] < night["5_away"]: fails += 1
	if night.far_in_dark_seen != 0: fails += 1
	if night.flare_3_away[1] != 3: fails += 1
	if day.far_ground > 4: fails += 1 # day: open floor is lit, under a roof at most 4
	print("FAILS=", fails)
	quit()
