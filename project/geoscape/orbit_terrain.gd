extends Node
## Local ETOPO page cache. The background thread only reads bytes, it never
## touches the scene, renderer or live page table. New requests replace old ones.
const COLS := 48
const ROWS := 24
const CORE := 1800
const SIZE := 1856
const BORDER := 28
const BYTES := 9185912
const CAPACITY := 32
const MAX_QUEUE := 2
const FADE_SECONDS := .18
var _source: String
var _entries: Array
var _surface: ShaderMaterial
var _pages: Texture2DArray
var _table: ImageTexture
var _cache := {}
var _weights := {}
var _slots := {}
var _wanted: Array[int] = []
var _failed := {}
var _center := -1
var _mutex := Mutex.new()
var _wake := Semaphore.new()
var _thread := Thread.new()
var _stop := false
var _queue: Array[int] = []
var _ready_pages: Array = []
var _working := -1
var _gpu := false
var uploads := 0
var _dirty := true

static func _read_manifest(folder: String) -> Dictionary:
	var path := ProjectSettings.globalize_path(folder.path_join("planet/world.json"))
	var file := FileAccess.open(path,FileAccess.READ)
	if not file or file.get_length()>2*1024*1024: return {}
	var parser := JSON.new()
	if parser.parse(file.get_as_text())!=OK: return {}
	var value = parser.data
	if not value is Dictionary: return {}
	if value.get("version") != 1 or value.get("core") != CORE or value.get("border") != BORDER:
		return {}
	if value.get("cols") != COLS or value.get("rows") != ROWS or value.get("page_bytes") != BYTES:
		return {}
	var entries = value.get("pages")
	if not entries is Array or entries.size()!=COLS*ROWS: return {}
	for i in entries.size():
		var item = entries[i]
		if not item is Dictionary or item.get("file") != "%04d.rh.zst" % i: return {}
		var size = item.get("bytes")
		if typeof(size) not in [TYPE_INT,TYPE_FLOAT] or not is_finite(float(size)):
			return {}
		if int(size)!=size or size<1 or size>BYTES+65536: return {}
		var digest = item.get("sha256")
		if not digest is String or digest.length()!=64: return {}
		for character in digest.to_lower():
			if character not in "0123456789abcdef": return {}
	return value

static func available(folder: String) -> bool:
	return OS.get_environment("TFTD_EARTH_8K") != "1" and not _read_manifest(folder).is_empty()

func setup(folder: String, surface: ShaderMaterial) -> bool:
	var meta := _read_manifest(folder)
	if meta.is_empty(): return false
	_source = ProjectSettings.globalize_path(folder.path_join("planet"))
	_entries = meta.pages
	_surface = surface
	_gpu = RenderingServer.get_rendering_device()!=null
	if _gpu:
		# Identical empty slices allow a single allocation for the GPU array.
		var empty := Image.create(SIZE,SIZE,true,Image.FORMAT_RH)
		var layers: Array[Image] = []
		layers.resize(CAPACITY)
		layers.fill(empty)
		var pages := Texture2DArray.new()
		if pages.create_from_images(layers)!=OK: return false
		_pages = pages
		var table := ImageTexture.create_from_image(Image.create(COLS,ROWS,false,Image.FORMAT_RGBA8))
		if not table: return false
		_table = table
		_surface.set_shader_parameter("planet_dem",_pages)
		_surface.set_shader_parameter("planet_index",_table)
	return _thread.start(_reader)==OK

func _exit_tree() -> void:
	if not _thread.is_started(): return
	_mutex.lock()
	_stop = true
	_mutex.unlock()
	_wake.post()
	_thread.wait_to_finish()

static func page_at(lat: float, lon: float) -> int:
	return clampi(floori((90.-lat)/7.5),0,ROWS-1)*COLS+posmod(floori((lon+180.)/7.5),COLS)

func _reader() -> void:
	while true:
		_wake.wait()
		_mutex.lock()
		if _stop:
			_mutex.unlock()
			break
		if _queue.is_empty() or _ready_pages.size()>=MAX_QUEUE:
			_mutex.unlock()
			continue
		var key: int = _queue.pop_front()
		_working = key
		_mutex.unlock()
		var item: Dictionary = _entries[key]
		# Never trust a filename from a cache manifest.
		var path := _source.path_join("%04d.rh.zst" % key)
		var data := PackedByteArray()
		var file := FileAccess.open(path,FileAccess.READ)
		if file and file.get_length()==int(item.bytes) and file.get_length()<=BYTES+65536:
			var compressed := file.get_buffer(file.get_length())
			var hasher := HashingContext.new()
			if hasher.start(HashingContext.HASH_SHA256)==OK and hasher.update(compressed)==OK:
				if hasher.finish().hex_encode()==str(item.sha256).to_lower():
					data = compressed.decompress(BYTES,FileAccess.COMPRESSION_ZSTD)
		_mutex.lock()
		_working = -1
		_ready_pages.append([key,data])
		_mutex.unlock()
		_wake.post()

func focus(direction: Vector3, distance: float) -> void:
	var lon := rad_to_deg(atan2(direction.x,direction.z))
	var lat := rad_to_deg(asin(clampf(direction.y,-1.,1.)))
	var key := page_at(lat,lon) if distance<1.82 else -1
	_surface.set_shader_parameter("planet_mix",1.-smoothstep(1.32,1.82,distance))
	if key==_center: return
	_center = key
	_wanted.clear()
	if key>=0:
		var row := floori(float(key)/COLS)
		var col := key%COLS
		# At high latitudes the same screen spans many more longitudes.
		var squash := maxf(.19,cos(deg_to_rad(86.25-row*7.5)))
		var priority := []
		for dy in range(-3,4):
			if row+dy<0 or row+dy>=ROWS: continue
			for dx in range(-12,13):
				var index := (row+dy)*COLS + posmod(col+dx,COLS)
				priority.append(Vector2((dx*squash)*(dx*squash)+dy*dy,index))
		priority.sort()
		for i in mini(CAPACITY,priority.size()): _wanted.append(int(priority[i].y))
	_mutex.lock()
	_queue.clear()
	for page in _wanted:
		if _cache.has(page) or _failed.has(page) or _working==page: continue
		var queued := false
		for item in _ready_pages:
			if item[0]==page: queued = true
		if not queued: _queue.append(page)
	_mutex.unlock()
	_wake.post()

func _accept(key: int, data: PackedByteArray) -> void:
	if key not in _wanted or _cache.has(key): return
	if data.size()!=BYTES:
		_failed[key] = true
		push_warning("Unavailable Earth page %d, using global maps." % key)
		return
	var slot := _cache.size()
	if slot>=CAPACITY:
		for old in _cache.keys():
			if old in _wanted: continue
			slot = _slots[old]
			_slots.erase(old)
			_cache.erase(old)
			_weights.erase(old)
			break
	if slot>=CAPACITY: return
	if _gpu:
		var image := Image.create_from_data(SIZE,SIZE,true,Image.FORMAT_RH,data)
		_pages.update_layer(image,slot)
	_slots[key] = slot
	_cache[key] = data
	_weights[key] = 0.
	uploads += 1
	_dirty = true

func advance(delta: float) -> void:
	_mutex.lock()
	var next: Array = _ready_pages.pop_front() if not _ready_pages.is_empty() else []
	_mutex.unlock()
	if not next.is_empty():
		_wake.post()
		_accept(next[0],next[1])
	for key in _weights:
		if _weights[key]>=1.: continue
		_weights[key] = minf(1.,_weights[key]+delta/FADE_SECONDS)
		_dirty = true
	if _dirty and _gpu:
		var map := Image.create(COLS,ROWS,false,Image.FORMAT_RGBA8)
		for key in _slots:
			map.set_pixel(key%COLS,floori(float(key)/COLS), Color(float(_slots[key]+1)/255.,_weights[key],0.,1.))
		_table.update(map)
	_dirty = false

func settled() -> bool:
	for key in _wanted:
		if _weights.get(key,0.)<1. and not _failed.has(key): return false
	return true

func sample_height(lat: float, lon: float, fallback: float, detail: float) -> float:
	var key := page_at(lat,lon)
	if not _cache.has(key): return fallback
	var a: PackedByteArray = _cache[key]
	var x := fposmod(lon+180.,7.5)*240.+BORDER-.5
	var y := clampf((90.-lat)*240.-floori(float(key)/COLS)*CORE,0.,CORE)+BORDER-.5
	var i := (floori(y)*SIZE+floori(x))*2
	var j := i+SIZE*2
	var f := x-floorf(x)
	var height := lerpf(lerpf(a.decode_half(i),a.decode_half(i+2),f),lerpf(a.decode_half(j),a.decode_half(j+2),f),y-floorf(y))
	return lerpf(fallback,height,detail*float(_weights[key]))

func count() -> int:
	return _cache.size()

func failures() -> int:
	return _failed.size()
