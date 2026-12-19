extends RefCounted
## The strategy screens' sounds, read from the player's own SOUND/SAMPLE.CAT each run and never stored: the click of
## a button and the sweep of a window opening. SAMPLE.CAT is a table of (offset, size) pairs, 4 bytes each; an entry
## is a name (a length byte, then the name) and then signed 8-bit samples at 11025 a second, its last byte padding.

const Kit := preload("res://basescape/ui_kit.gd")

const BUTTON := 120 # the click of a button pressed (the game plays this entry when one is)
const POPUP := 98 # the sweep of a window opening over the screen
const VOLUME_DB := -6.0 # the game plays them at half its loudest (63 of 127)

static var _cat := PackedByteArray()
static var _streams := {} # entry -> AudioStreamWAV
static var _player: AudioStreamPlayer = null

static func stream(entry: int) -> AudioStreamWAV:
	if _streams.has(entry):
		return _streams[entry]
	if _cat.is_empty():
		_cat = FileAccess.get_file_as_bytes(Kit.root().path_join("SOUND/SAMPLE.CAT"))
	var wav: AudioStreamWAV = null
	if _cat.size() >= 8 and entry >= 0 and entry < _cat.decode_u32(0) / 8:
		var off := _cat.decode_u32(entry * 8)
		var size := _cat.decode_u32(entry * 8 + 4)
		if size > 1 and off < _cat.size():
			var start := off + 1 + _cat[off]
			var end := mini(off + size, _cat.size()) - 1
			if end > start:
				wav = AudioStreamWAV.new()
				wav.format = AudioStreamWAV.FORMAT_8_BITS
				wav.mix_rate = 11025
				wav.data = _cat.slice(start, end)
	_streams[entry] = wav
	return wav

## Lets go of the sounds read (the screens closed).
static func forget() -> void:
	_cat = PackedByteArray()
	_streams.clear()
	_player = null

## Plays an entry on the screens' one player (a new sound cuts the last short, as the game's single channel does).
static func play(host: Node, entry: int) -> void:
	var s := stream(entry)
	if s == null or host == null or not host.is_inside_tree():
		return
	if _player == null or not is_instance_valid(_player) or not _player.is_inside_tree():
		_player = AudioStreamPlayer.new()
		_player.name = "UiSound"
		_player.volume_db = VOLUME_DB
		host.add_child(_player)
	_player.stream = s
	_player.play()
