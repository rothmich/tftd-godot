extends SceneTree
# godot --headless --path project --script ../tests/alien_turn_restart.gd
# A suspended turn must exit cleanly when the next battle replaces its units.

var returned := false
var finished := false

# A failed GDScript call still resumes its caller. Catch the error explicitly.
class ScriptErrors extends Logger:
	var lock := Mutex.new()
	var count := 0

	func _log_error(_function: String, _file: String, _line: int, _code: String, _rationale: String,
			_notify: bool, kind: int, _traces: Array[ScriptBacktrace]) -> void:
		if kind == ERROR_TYPE_SCRIPT:
			lock.lock()
			count += 1
			lock.unlock()

func _initialize() -> void:
	run.call_deferred()

func run_turn(ai: Node) -> void:
	await ai.run_alien_turn()
	returned = true

func run() -> void:
	var failures := 0
	for takeover in [false, true]:
		if not await restart(takeover):
			failures += 1
	print("FAILS=", failures)
	quit(failures)

func restart(takeover: bool) -> bool:
	returned = false
	finished = false
	var battle: Node = load("res://scenes/battle.tscn").instantiate()
	var map := battle.get_node("TftdMapNode") as TftdMapNode
	map.battle_seed = 2
	map.craft = "triton"
	root.add_child(battle)
	await process_frame
	# Start the adapter ourselves so we can observe the suspended call returning.
	map.turn_changed.disconnect(battle._on_turn_changed)
	map.end_turn()
	var units := map.get_units()
	var enemies := units.filter(func(u): return u.get_faction() == 1 and u.is_conscious())
	if map.get_active_faction() != 1 or enemies.size() < 2:
		push_error("Expected an alien turn with at least two actors")
		battle.queue_free()
		return false
	if takeover:
		# Exercise the second pass, which clears the controlled actor's mode.
		for enemy in enemies: enemy.set_meta("original_side", 0)
	var index := units.find(enemies[0])
	battle._ai.alien_turn_finished.connect(func(): finished = true)
	var errors := ScriptErrors.new()
	OS.add_logger(errors)
	paused = true # Hold the first actor at the normal idle wait.
	run_turn(battle._ai)
	var suspended := not returned
	map.battle_seed = 3
	battle._start_battle("")
	battle._ai._modes[index] = 1
	paused = false
	for frame in 4: await process_frame
	OS.remove_logger(errors)
	var replaced := not is_instance_valid(enemies[1])
	var ok := errors.count == 0 and suspended and replaced and returned and not finished and map.get_active_faction() == 0
	var preserved: bool = battle._ai._modes.get(index) == 1
	print("Restart: takeover=", takeover, " suspended=", suspended, " replaced=", replaced,
			" returned=", returned, " finished=", finished, " preserved=", preserved)
	battle.queue_free()
	await process_frame
	return ok and preserved
