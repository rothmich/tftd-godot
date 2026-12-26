extends RefCounted
## OpenXcom InventoryState stores a layout, not item instances. Rounds and
## ownership always come from the equipment that reached this mission.
const FIELDS := ["type","container","x","y","clip_type","fuse"]
var path := "user://equipment_templates.json"
var templates := {}
var copied = null
var _soldiers := {}
var _partial := {}
var _read_error := false
var _skirmish := {} # the skirmish mission whose kits remember() keeps

func capture(map, person) -> Array:
	var layout := []
	for item in map.get_unit_items(person):
		var row := {}
		for field in FIELDS: row[field] = int(item[field])
		layout.append(row)
	# Give loaded weapons priority over spare clips when ammunition is scarce.
	layout.sort_custom(func(a,b):
		if (a.clip_type >= 0) != (b.clip_type >= 0): return a.clip_type >= 0
		return a.container*100 + a.y*10 + a.x < b.container*100 + b.y*10 + b.x)
	return layout

func valid(layout, types: Array) -> bool:
	if not layout is Array or layout.size()>32: return false
	var taken := {}
	for row in layout:
		if not row is Dictionary: return false
		for field in FIELDS:
			if not row.get(field) is int: return false
		if row.type<0 or row.type>=types.size() or row.container<2 or row.container>9: return false
		if row.fuse < -1 or row.fuse>23 or row.clip_type < -1: return false
		var t: Dictionary = types[row.type]
		if t.corpse or (row.clip_type>=0 and not t.ammo.has(row.clip_type)): return false
		var slot: int = row.container
		var hand := slot<=3
		var dims := Vector2i(1,1) if hand else Vector2i(t.width,t.height)
		if row.x<0 or row.y<0 or row.x>3 or row.y>2: return false
		for x in range(row.x,row.x+dims.x):
			for y in range(row.y,row.y+dims.y):
				if hand and (x!=0 or y!=0): return false
				if slot in [4,5,6,7] and (x>=2 or y!=0): return false
				if slot==8 and (x>=3 or y>=3): return false
				if slot==9 and (x>=4 or y>=2 or (y==1 and x in [1,2])): return false
				var cell := Vector3i(x,y,slot)
				if taken.has(cell): return false
				taken[cell]=true
	return true

func read_templates(types: Array) -> void:
	templates.clear()
	_read_error=false
	if not FileAccess.file_exists(path): return
	var data = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not data is Dictionary:
		_read_error=true
		return
	for title in data:
		var layout = preload("res://geoscape/geo_state.gd").plain(data[title])
		if title.length()<=40 and not title.strip_edges().is_empty() and valid(layout,types):
			templates[title]=layout
		else:
			_read_error=true

func save_template(title: String, layout: Array) -> bool:
	title=title.strip_edges()
	if title.is_empty() or title.length()>40 or _read_error: return false
	var updated := templates.duplicate()
	updated[title]=layout.duplicate(true)
	var file := FileAccess.open(path+".tmp",FileAccess.WRITE)
	if not file: return false
	var written := file.store_string(JSON.stringify(updated))
	file.close()
	if not written or DirAccess.rename_absolute(path+".tmp",path)!=OK: return false
	templates=updated
	return true

func apply(map, people: Array, plans: Array) -> Array:
	if people.is_empty() or not map.has_meta("equipment_pool"): return []
	var missing: Array = map.apply_equipment_layouts(people,plans)
	var report := []
	var types: Array = map.get_item_types()
	for i in missing.size():
		var person = people[i]
		_partial.erase(person)
		if missing[i].is_empty(): continue
		var counts := {}
		for id in missing[i]:
			var label: String = types[id].name
			counts[label]=counts.get(label,0)+1
		var parts := PackedStringArray()
		for label in counts:
			parts.append("%d × %s" % [counts[label],label])
		report.append("%s   —   %s" % [str(person.name).replace("_"," "),", ".join(parts)])
		_partial[person]={"wanted":plans[i],"received":capture(map,person)}
	return report

func restore_preferences(map, crew: Array, campaign, mission: Dictionary) -> Array:
	if mission.is_empty() or mission.has("stage_inventory"): return []
	var skirmish: bool = mission.get("skirmish",false)
	if not skirmish and not campaign: return []
	# A skirmish has no campaign: each aquanaut's kit comes with the mission from the generator's loadout, as a
	# small record that remember() writes back to, so a replay and the next skirmish keep it.
	if skirmish:
		if not mission.get("skirmish_kits") is Dictionary: mission.skirmish_kits = {}
		_skirmish = mission
	var types: Array = map.get_item_types()
	var people := []
	var plans := []
	var defaults := []
	for u in crew:
		var id := int(u.get_meta("soldier_id",-1))
		var soldier: Dictionary
		if skirmish:
			if id >= 0: soldier = mission.skirmish_kits.get_or_add(str(id),{})
		else: soldier = campaign.find(campaign.soldiers,id)
		if not soldier.is_empty() or skirmish and id >= 0: _soldiers[u]=soldier
		if valid(soldier.get("equipment_layout"),types):
			people.append(u)
			plans.append(soldier.equipment_layout)
		else: defaults.append(u)
	if people.is_empty(): return []
	# Auto-issue happens before this screen. Include those items in the pool
	# and fill returning soldiers' preferences before provisional kits.
	for u in defaults:
		people.append(u)
		plans.append(capture(map,u))
	return apply(map,people,plans)

func remember(map) -> void:
	for u in _soldiers:
		var layout := capture(map,u)
		# A temporary shortage must not become the preferred layout.
		if _partial.has(u) and _partial[u].received==layout:
			layout=_partial[u].wanted
		_soldiers[u].equipment_layout=layout.duplicate(true)
	if not _skirmish.is_empty():
		preload("res://geoscape/skirmish.gd").store_kits(_skirmish)
