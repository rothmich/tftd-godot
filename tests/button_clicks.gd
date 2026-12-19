extends SceneTree
# The strategy screens' button click (scripts/ui_click.gd, docs/original_button_sounds.md): the sounds load from the
# player's SAMPLE.CAT, a hooked button clicks on a left press only (not right, not both, not disabled), its action
# still follows the release, a silenced button stays silent, and the battle's scripts have no click.
# godot --path project --headless --script ../tests/button_clicks.gd

const UiClick := preload("res://scripts/ui_click.gd")

var _fails := 0

func _check(cond: bool, msg: String) -> void:
	if not cond:
		print("FAIL: ", msg)
		_fails += 1

func _mouse(at: Vector2, index: MouseButton, down: bool, mask: int) -> void:
	var ev := InputEventMouseButton.new()
	ev.position = at
	ev.global_position = at
	ev.button_index = index
	ev.pressed = down
	ev.button_mask = mask
	Input.parse_input_event(ev) # through Input, so it also knows which buttons are held
	Input.flush_buffered_events()
	await process_frame

func _initialize() -> void:
	# 1. The sounds, from the player's files
	for enhanced in [true, false]:
		UiClick.enhanced = enhanced
		var click := UiClick.stream(UiClick.CLICK)
		var window := UiClick.stream(UiClick.WINDOW)
		_check(click != null, "click (120) loads, enhanced=%s" % enhanced)
		_check(window != null, "window sound (98) loads, enhanced=%s" % enhanced)
		if click:
			_check(absf(click.get_length() - 0.73) < 0.03, "click lasts 0.73 s (got %.3f)" % click.get_length())
		if window:
			_check(absf(window.get_length() - 0.94) < 0.03, "window sound lasts 0.94 s (got %.3f)" % window.get_length())
	UiClick.enhanced = true
	_check(UiClick.stream(UiClick.CLICK) == UiClick.stream(UiClick.CLICK), "the click is loaded once")

	# 2. Buttons
	var screen := Control.new()
	screen.size = Vector2(640, 400)
	root.add_child(screen)
	var ok := Button.new()
	ok.text = "OK"
	ok.position = Vector2(20, 20)
	ok.size = Vector2(100, 30)
	screen.add_child(ok)
	var quiet := Button.new() # e.g. a time button of the Geoscape: silent in the game
	quiet.text = "5 Secs"
	quiet.position = Vector2(20, 80)
	quiet.size = Vector2(100, 30)
	screen.add_child(quiet)
	var off := Button.new()
	off.text = "Off"
	off.disabled = true
	off.position = Vector2(20, 140)
	off.size = Vector2(100, 30)
	screen.add_child(off)
	UiClick.silence(quiet)
	UiClick.hook_all(screen)
	UiClick.hook(ok) # twice: still one click
	_check(UiClick.is_hooked(ok) and UiClick.is_hooked(off), "hook_all hooks the buttons")
	_check(not UiClick.is_hooked(quiet), "a silenced button is passed by")
	var actions := [0]
	ok.pressed.connect(func(): actions[0] += 1)
	await process_frame
	await process_frame

	var at := ok.global_position + Vector2(30, 10) # near the left: in headless runs a press further right does not hold the button down
	var n := UiClick.played
	await _mouse(at, MOUSE_BUTTON_LEFT, true, MOUSE_BUTTON_MASK_LEFT)
	_check(UiClick.played == n + 1 and UiClick.last_entry == UiClick.CLICK, "a left press clicks, once (%d)" % (UiClick.played - n))
	_check(actions[0] == 0, "the action waits for the release")
	await process_frame
	await process_frame
	var player := root.get_node_or_null("UiClick") as AudioStreamPlayer
	_check(player != null and player.playing, "the click is playing")
	if player:
		_check(player.stream == UiClick.stream(UiClick.CLICK), "it plays entry 120")
		_check(player.bus == &"Master" and is_equal_approx(player.volume_db, 0.0), "full loudness on Master")
	await _mouse(at, MOUSE_BUTTON_LEFT, false, 0)
	_check(UiClick.played == n + 1, "no click on release")
	_check(actions[0] == 1, "the action runs on release")

	n = UiClick.played
	await _mouse(at, MOUSE_BUTTON_RIGHT, true, MOUSE_BUTTON_MASK_RIGHT)
	await _mouse(at, MOUSE_BUTTON_RIGHT, false, 0)
	_check(UiClick.played == n, "a right press is silent")
	await _mouse(at, MOUSE_BUTTON_RIGHT, true, MOUSE_BUTTON_MASK_RIGHT)
	await _mouse(at, MOUSE_BUTTON_LEFT, true, MOUSE_BUTTON_MASK_LEFT | MOUSE_BUTTON_MASK_RIGHT)
	await _mouse(at, MOUSE_BUTTON_LEFT, false, MOUSE_BUTTON_MASK_RIGHT)
	await _mouse(at, MOUSE_BUTTON_RIGHT, false, 0)
	_check(UiClick.played == n, "both buttons together are silent")

	for b in [quiet, off]:
		var c: Vector2 = b.global_position + Vector2(30, 10)
		await _mouse(c, MOUSE_BUTTON_LEFT, true, MOUSE_BUTTON_MASK_LEFT)
		await _mouse(c, MOUSE_BUTTON_LEFT, false, 0)
		_check(UiClick.played == n, "%s is silent" % b.text)

	UiClick.window_open(screen)
	_check(UiClick.played == n + 1 and UiClick.last_entry == UiClick.WINDOW, "a window opening plays 98")

	# 3. No game files: silent, no error (one warning from the sound bank)
	var real_root := UiClick.root
	UiClick.root = "Z:/no-such-tftd"
	n = UiClick.played
	_check(UiClick.stream(UiClick.CLICK) == null, "no game files: no click sound")
	UiClick.click(screen)
	UiClick.window_open(screen)
	_check(UiClick.played == n, "no game files: nothing plays")
	UiClick.root = real_root
	_check(UiClick.stream(UiClick.CLICK) != null, "the real files found again after a miss")

	# 4. The battle has no click in the original
	for path in ["res://scripts/battle_controller.gd", "res://scripts/inventory_screen.gd", "res://scripts/hud_art.gd"]:
		_check(not FileAccess.get_file_as_string(path).contains("ui_click"), "%s stays silent" % path)

	var player_at_end := root.get_node_or_null("UiClick") as AudioStreamPlayer
	if player_at_end:
		player_at_end.stop() # quitting while the mixer still holds a playback reports it as leaked
	await create_timer(0.25).timeout
	screen.queue_free()
	print("FAILS=", _fails)
	quit(_fails)
