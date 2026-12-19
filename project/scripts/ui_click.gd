extends RefCounted
## The original's button click, for the strategy screens (main menu, Geoscape windows, base screens, UFOpaedia).
## docs/original_button_sounds.md has what the game does; in short:
##   - a standard text button plays SAMPLE.CAT entry 120 when the LEFT button goes down on it (full loudness, centred);
##     the right button (or both at once) plays nothing; the button's action follows the release;
##   - a window opening with the game's zoom animation plays entry 98 as it starts to open;
##   - silent in the original: the Geoscape side menu (Intercept ... Funding), the time, rotate and zoom buttons, the
##     globe, list rows, the in-row arrows and the scroll arrows, the base screen's mini-bases and facilities, the
##     Graphs screen's buttons, and the whole battle (its panel, its windows and the inventory: no click at all).
## The sounds are read from the player's own SOUND/SAMPLE.CAT through the project's sound bank (TftdGeoWorld.get_sound,
## the same loader and clean-up as the battle's sounds), once, and never stored.
##
## Usage: `const UiClick := preload("res://scripts/ui_click.gd")`, then one call each:
##   UiClick.hook(button)          # a Godot BaseButton: clicks on a left press, as the game's text buttons do
##   UiClick.hook_all(control)     # every BaseButton under a node (skip one with UiClick.silence(button) first)
##   UiClick.click(self)           # a button drawn by hand: call it where the left press on it is detected
##   UiClick.window_open(self)     # a window that opens with the zoom animation, as it starts to open
## `host` is any node in the tree: the one shared player is added under the tree's root, so it outlives the screen
## that asked (a click that changes the scene is still heard).

const CLICK := 120 # SAMPLE.CAT: the button click, 0.73 s
const WINDOW := 98 # SAMPLE.CAT: a window opening, 0.94 s
const TFTD_ROOT := "C:/Program Files (x86)/Steam/steamapps/common/X-COM Terror from the Deep/TFD" # as main.tscn has it

static var root := TFTD_ROOT # the player's game folder (set it if a screen knows better)
static var enhanced := true # the cleaned-up copy, as the battle's "Enhanced sound" does; false for the untouched one
static var bus := &"Master"
static var volume_db := 0.0 # the game plays both at its full loudness
static var played := 0 # how many sounds have started (for the tests)
static var last_entry := -1

static var _streams := {} # "root|entry:enhanced" -> AudioStreamWAV (null when the files are not there)
static var _player: AudioStreamPlayer = null

## The sound, from the player's files, or null when the game is not where it should be.
static func stream(entry: int) -> AudioStreamWAV:
	var key := "%s|%d:%s" % [root, entry, enhanced] # with the root: a miss before a screen sets it does not stick
	if not _streams.has(key):
		_streams[key] = TftdGeoWorld.get_sound(root, entry, enhanced)
	return _streams[key]

## Plays an entry on the one shared player: a new one cuts the last short, as the game's single sound channel does.
static func play(host: Node, entry: int) -> void:
	var s := stream(entry)
	if s == null or host == null or not host.is_inside_tree():
		return
	if _player == null or not is_instance_valid(_player):
		_player = AudioStreamPlayer.new()
		_player.name = "UiClick"
		host.get_tree().root.add_child.call_deferred(_player) # the root may be busy setting up its children
		_player.ready.connect(func() -> void: _player.play(), CONNECT_ONE_SHOT)
	_player.stream = s
	_player.bus = bus
	_player.volume_db = volume_db
	if _player.is_inside_tree():
		_player.play()
	played += 1
	last_entry = entry

static func click(host: Node) -> void:
	play(host, CLICK)

static func window_open(host: Node) -> void:
	play(host, WINDOW)

## Clicks when the left button alone goes down on the button (not when it is disabled). The button keeps its own
## action on release (Godot's default action mode), as the game's does. Hooking twice does nothing more.
static func hook(button: BaseButton) -> void:
	if button == null or button.has_meta(&"ui_click") or button.has_meta(&"ui_click_silent"):
		return
	button.set_meta(&"ui_click", true)
	button.gui_input.connect(func(event: InputEvent) -> void:
		var mb := event as InputEventMouseButton
		if mb and mb.pressed and mb.button_index == MOUSE_BUTTON_LEFT and mb.button_mask == MOUSE_BUTTON_MASK_LEFT \
				and not button.disabled:
			click(button))

## Every BaseButton under `node` (and itself), except those marked with silence().
static func hook_all(node: Node) -> void:
	if node is BaseButton:
		hook(node)
	for child in node.get_children():
		hook_all(child)

## Marks a button the game keeps silent, so hook_all passes it by.
static func silence(button: BaseButton) -> void:
	button.set_meta(&"ui_click_silent", true)

static func is_hooked(button: BaseButton) -> bool:
	return button.has_meta(&"ui_click")
