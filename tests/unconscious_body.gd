extends "unit_armor.gd"
# An unconscious unit is a body on the floor, as in the game: another can walk onto its tile and stand there; the
# unit on its feet is the one found on the tile; and one coming round under another gets up on a free tile beside.

func walk_done(m) -> void:
	for i in 400:
		await process_frame
		if not m.any_unit_moving(): return

func run():
	var m = arena(24, -1, 6, null, "TDXCOM_0")
	var state = m.tactical_snapshot()
	m.free()
	state.alien_state.clear()
	state.status[1] = {"stun_points": 99} # knocked out cold
	m = arena(24, -1, 6, state)
	var mover = m.get_units()[0]
	var body = m.get_units()[1]
	check(not body.is_conscious(), "the second aquanaut is unconscious")
	var tile: Vector3i = body.get_grid_pos()
	check(m.select_unit_at(mover.get_grid_pos()), "the first is selected")
	check(m.path_cost_for(mover, tile) >= 0, "the body's tile can be walked to")
	check(m.order_move(tile), "ordered onto the body's tile")
	await walk_done(m)
	check(mover.get_grid_pos() == tile, "standing over the body (at %s, body at %s)" % [mover.get_grid_pos(), tile])
	check(m.unit_at(tile) == mover, "the unit on its feet is the one on the tile")
	# Coming round: it gets up beside him, not inside him.
	body.set_meta("stun_points", 1)
	m.end_turn()
	m.end_turn()
	await process_frame
	check(body.is_conscious(), "the body came round")
	check(body.get_grid_pos() != mover.get_grid_pos(), "it got up on a tile of its own (%s)" % body.get_grid_pos())
	var d: Vector3i = body.get_grid_pos() - tile
	check(maxi(absi(d.x), absi(d.y)) <= 2 and d.z == 0, "next to where it lay")
	print("FAILS=", failures)
	quit(1 if failures else 0)
