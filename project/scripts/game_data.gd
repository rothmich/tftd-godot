extends RefCounted
## User-owned data is kept outside the checkout and the installer.
const DEFAULT_ROOT := "C:/Program Files (x86)/Steam/steamapps/common/X-COM Terror from the Deep/TFD"
const CONFIG := "res://tftd-path.txt"

static func root(fallback: String = DEFAULT_ROOT) -> String:
	if FileAccess.file_exists(CONFIG):
		var path := FileAccess.get_file_as_string(CONFIG).strip_edges().replace("\\", "/")
		if not path.is_empty():
			return path
	return fallback
