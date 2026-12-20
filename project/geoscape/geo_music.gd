extends AudioStreamPlayer
## The music of the menus and the Geoscape: tunes of the player's GM.CAT played by the project's orchestra, as the
## battle's are (their numbers as OpenXcom's rules for this game list them): 2 for the main menu, 3 to 8 for the
## Geoscape (the first of them while the first month lasts), 9 to 11 while a craft fights an alien sub. A tune takes a
## few seconds to record the first time; it fades in once it is ready, and when it ends another of the set follows.
## One player serves every screen (shared()): it lives on the tree's root, above the scenes, so a tune goes on without
## a break from the Geoscape into the base screens, their rooms and back, as in the game; a battle silences it.

const MENU := [2]
const GEOSCAPE := [3, 4, 5, 6, 7, 8]
const FIRST_MONTH := [3]
const INTERCEPTION := [9, 10, 11]

var world: TftdGeoWorld
var _set: Array = []
var _wanted := -1
var _current := -1
var _poll := 0.0
var _remaining: Array = [] # draw each interception cue once before repeating
var _fade: Tween
var starts := 0 # tunes begun, for the tests: one tune going on across the screens begins once

const NAME := "GeoMusic"

## The one player of the menus, the Geoscape and the base screens, made the first time it is asked for.
static func shared(tree: SceneTree):
	var m = tree.root.get_node_or_null(NAME)
	if m == null:
		m = new()
		m.name = NAME
		m.process_mode = Node.PROCESS_MODE_ALWAYS
		var w := TftdGeoWorld.new()
		if w.load(preload("res://basescape/ui_kit.gd").root()):
			m.world = w
		tree.root.add_child.call_deferred(m) # a scene's _ready may ask while the root is busy adding it
	return m

## The menus' music stopped (a battle has its own), fading out; the next play_set starts afresh.
static func silence(tree: SceneTree) -> void:
	var m = tree.root.get_node_or_null(NAME)
	if m == null:
		return
	m._set = []
	m._wanted = -1
	m._current = -1
	if m.playing:
		if m._fade:
			m._fade.kill()
		m._fade = m.create_tween()
		m._fade.tween_property(m, "volume_db", -40.0, 0.8)
		m._fade.tween_callback(m.stop)

func _ready() -> void:
	preload("res://geoscape/preferences.gd").apply()
	bus = "Campaign Music"
	finished.connect(_next)

## Plays one of these tunes, unless one of them is playing already (or on its way): the Geoscape's tune goes on into
## the base screens and back without starting again.
func play_set(tunes: Array) -> void:
	if (playing and tunes.has(_current)) or (_wanted >= 0 and tunes.has(_wanted)):
		_set = tunes
		return
	_remaining.clear()
	_set = tunes
	_next()

func _next() -> void:
	if _set.is_empty():
		return
	if _set == INTERCEPTION:
		if _remaining.is_empty():
			_remaining = INTERCEPTION.duplicate()
			_remaining.shuffle()
			if _remaining.back() == _current:
				_remaining.push_front(_remaining.pop_back())
		_wanted = _remaining.pop_back()
		_poll = 0.0
		return
	var choices: Array = _set.filter(func(t): return _set.size() == 1 or t != _current)
	_wanted = choices[randi() % choices.size()]
	_poll = 0.0

func _process(delta: float) -> void:
	if _wanted < 0 or world == null:
		return
	_poll -= delta
	if _poll > 0.0:
		return
	_poll = 0.5
	var tune: AudioStreamWAV
	var combat := _set == INTERCEPTION
	if combat:
		var file := ProjectSettings.globalize_path("res://../cache/music/interception_%d.wav" % _wanted)
		if FileAccess.file_exists(file):
			tune = AudioStreamWAV.load_from_file(file)
	if tune == null:
		tune = world.get_music(_wanted)
		if combat and tune != null:
			# Native streams loop forever. Never modify the bank's shared copy.
			tune = tune.duplicate() as AudioStreamWAV
			tune.loop_mode = AudioStreamWAV.LOOP_DISABLED
	if tune == null:
		return # still being recorded
	_current = _wanted
	_wanted = -1
	if _fade:
		_fade.kill()
	stream = tune
	volume_db = -40.0
	play()
	starts += 1
	_fade = create_tween()
	if combat:
		# Leave headroom for the weapon transients. Round off the loop seam.
		_fade.tween_property(self, "volume_db", -2.5, .24).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_OUT)
		_fade.tween_interval(maxf(0.0, tune.get_length() - .58))
		_fade.tween_property(self, "volume_db", -42.0, .32).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	else:
		_fade.tween_property(self, "volume_db", 0.0, 2.5).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_OUT)
