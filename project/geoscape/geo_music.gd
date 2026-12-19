extends AudioStreamPlayer
## The music of the menus and the Geoscape: tunes of the player's GM.CAT played by the project's orchestra, as the
## battle's are (their numbers as OpenXcom's rules for this game list them): 2 for the main menu, 3 to 8 for the
## Geoscape (the first of them while the first month lasts), 9 to 11 while a craft fights an alien sub. A tune takes a
## few seconds to record the first time; it fades in once it is ready, and when it ends another of the set follows.

const MENU := [2]
const GEOSCAPE := [3, 4, 5, 6, 7, 8]
const FIRST_MONTH := [3]
const INTERCEPTION := [9, 10, 11]

var world: TftdGeoWorld
var _set: Array = []
var _wanted := -1
var _current := -1
var _poll := 0.0

func _ready() -> void:
	finished.connect(_next)

## Plays one of these tunes, unless one of them is playing already.
func play_set(tunes: Array) -> void:
	if tunes == _set and (playing or _wanted >= 0):
		return
	_set = tunes
	_next()

func _next() -> void:
	if _set.is_empty():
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
	var tune: AudioStreamWAV = world.get_music(_wanted)
	if tune == null:
		return # still being recorded
	_current = _wanted
	_wanted = -1
	stream = tune
	volume_db = -40.0
	play()
	create_tween().tween_property(self, "volume_db", 0.0, 2.5).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_OUT)
