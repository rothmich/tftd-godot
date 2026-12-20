extends RefCounted
const FILE := "user://campaign_preferences.cfg"
const MUSIC := "Campaign Music"
static var config := ConfigFile.new()
static var loaded := false

static func value(key: String, fallback):
	if not loaded:
		config.load(FILE)
		loaded = true
	return config.get_value("settings",key,fallback)

static func change(key: String, setting) -> void:
	config.set_value("settings",key,setting)
	if config.save(FILE) != OK: push_warning("Cannot save preferences")
	apply()

static func apply() -> void:
	if AudioServer.get_bus_index(MUSIC)<0:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count-1,MUSIC)
	for pair in [[0,"master"],[AudioServer.get_bus_index(MUSIC),"music"]]:
		var volume := clampf(float(value(pair[1],100))/100.,0.,1.)
		AudioServer.set_bus_volume_db(pair[0],linear_to_db(maxf(.00001,volume)))
	if DisplayServer.get_name()!="headless" and config.has_section_key("settings","fullscreen"):
		var full := bool(value("fullscreen",false))
		var mode := DisplayServer.window_get_mode()
		if full and mode!=DisplayServer.WINDOW_MODE_FULLSCREEN:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
		elif not full and mode==DisplayServer.WINDOW_MODE_FULLSCREEN:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
