extends RefCounted
# Six independent battle slots. Never deserialize engine objects or paths to scripts.
const VERSION := 1
const FOLDER := "user://battles"
const FIELDS := ["terrain","map_name","mcd_names","depth","battlefield","battle_seed","blocks",
	"battle_hour","battle_minute","squad_size","craft","ship","starter_triton","alien_race",
	"xcom_armour","alien_sub","uso_hits","crash_blasts","quick_level"]
const Geo = preload("res://geoscape/geo_state.gd")

# Engine metadata outlives GDScript. Release the campaign before the VM shuts down.
static func release_campaign() -> void:
	if Engine.has_meta("tftd_geo_state"):Engine.remove_meta("tftd_geo_state")

static func watch_shutdown(tree:SceneTree) -> void:
	if not tree.root.tree_exiting.is_connected(release_campaign):
		tree.root.tree_exiting.connect(release_campaign,CONNECT_ONE_SHOT)

static func iron_slot() -> int:
	if not Engine.has_meta("tftd_geo_state") or Engine.get_meta("tftd_mission",{}).get("skirmish",false):return 0
	return Engine.get_meta("tftd_geo_state").iron_slot()

static func path(slot:int) -> String:
	if slot>=10000:return Geo.iron_path(slot)
	return FOLDER+"/battle%d.tft"%slot

static func describe(data:Dictionary) -> String:
	if data.is_empty(): return "Empty"
	return "%s    Turn %d    %s" % [data.setup.terrain,data.state.turn,data.time]

static func read_file(file:String) -> Dictionary:
	if not FileAccess.file_exists(file):return {}
	var f:=FileAccess.open(file,FileAccess.READ)
	if not f or f.get_length()<40 or f.get_length()>16777216:return {}
	if f.get_32()!=0x54465444 or f.get_32()!=VERSION:return {}
	var digest:=f.get_buffer(32)
	var body:=f.get_buffer(f.get_length()-40)
	if body.is_empty() or digest!=checksum(body):return {}
	var data=bytes_to_var(body)
	if not data is Dictionary or not data.get("state") is Dictionary or not data.get("setup") is Dictionary:return {}
	for field in FIELDS:
		if not data.setup.has(field):return {}
	if not data.has_all(["time","view","mission","campaign","reserve","kneel","done","visited","memory"]):return {}
	if not data.state.has_all(["units","items","tiles","turn","shape","doors","level","seen","fog","selected"]):return {}
	var shape:Vector3i=data.state.shape
	if shape.x<=0 or shape.y<=0 or shape.z<=0 or shape.x>120 or shape.y>120 or shape.z>12:return {}
	if data.state.tiles.size()!=4*shape.x*shape.y*shape.z:return {}
	for id in [data.setup.terrain,data.setup.ship,data.setup.map_name]+Array(data.setup.mcd_names):
		if not id is String or "/" in id or "\\" in id or ".." in id or ":" in id:return {}
	return data

static func checksum(body:PackedByteArray) -> PackedByteArray:
	var hash:=HashingContext.new()
	hash.start(HashingContext.HASH_SHA256)
	hash.update(body)
	return hash.finish()

static func read(slot:int) -> Dictionary:
	var data:=read_file(path(slot))
	if data.is_empty():data=read_file(path(slot)+".bak")
	return data

static func capture(battle) -> Dictionary:
	var map=battle._map
	if battle._panic_busy or battle._battle_over or battle._effects.is_flying() or battle._towing>0:return {}
	var state:Dictionary=map.tactical_snapshot()
	if state.is_empty():return {}
	if map.has_meta("interior_blocks"):
		state.interior_layout=map.get_meta("interior_blocks").duplicate(true)
	var setup:Dictionary={}
	for field in FIELDS:setup[field]=map.get(field)
	setup.quick_level=map.get_meta("alien_difficulty",map.quick_level)
	var camera=battle._cam
	var mission:Dictionary=Engine.get_meta("tftd_mission",{})
	var campaign:Dictionary={}
	if not mission.is_empty() and Engine.has_meta("tftd_geo_state"):
		campaign=Engine.get_meta("tftd_geo_state").to_dict()
	var units:Array=map.get_units()
	var data:Dictionary={"time":Time.get_datetime_string_from_system(false,true).left(16),
		"setup":setup,"state":state,"mission":mission,"campaign":campaign,
		"view":[camera._pivot,camera._yaw,camera._pitch,camera._distance,camera.original_view],
		"reserve":battle._reserve,"kneel":battle._reserve_kneel,"memory":battle._ai.snapshot(),
		"done":[],"visited":[]}
	for u in battle._done_units:
		if units.has(u):data.done.append(units.find(u))
	for u in battle._visited:
		if units.has(u):data.visited.append(units.find(u))
	return data

static func save(battle,slot:int) -> String:
	if iron_slot() and slot!=iron_slot():return "Ironman uses one automatic save."
	var data:=capture(battle)
	if data.is_empty():return "Finish the current action before saving."
	if DirAccess.make_dir_recursive_absolute(FOLDER)!=OK:return "Cannot create the battle save folder."
	if slot>=10000 and DirAccess.make_dir_recursive_absolute(Geo.SAVE_DIR)!=OK:return "Cannot open Ironman save folder."
	var file:=path(slot)
	var tmp:=file+".tmp"
	var body:=var_to_bytes(data)
	var f:=FileAccess.open(tmp,FileAccess.WRITE)
	if not f:return "Cannot write to the save folder."
	f.store_32(0x54465444)
	f.store_32(VERSION)
	f.store_buffer(checksum(body))
	f.store_buffer(body)
	f.flush()
	f.close()
	if read_file(tmp).is_empty():return "Save failed verification. Check available disk space."
	if slot>=10000:
		return "" if DirAccess.rename_absolute(tmp,file)==OK else "Ironman save failed."
	var dir:=DirAccess.open(FOLDER)
	var name:=file.get_file()
	if dir.file_exists(name):
		if not read_file(file).is_empty():
			if dir.file_exists(name+".bak") and dir.remove(name+".bak")!=OK:return "Could not replace the backup."
			if dir.rename(name,name+".bak")!=OK:return "Could not back up the previous save."
		elif dir.remove(name)!=OK:return "Could not replace damaged file."
	if dir.rename(name+".tmp",name)!=OK:
		if dir.file_exists(name+".bak"):dir.rename(name+".bak",name)
		return "Could not finish saving."
	return ""

static func load_slot(tree:SceneTree,slot:int) -> bool:
	var data:=read(slot)
	if data.is_empty():return false
	var path_scene="res://scenes/battle.tscn" if not data.mission.is_empty() else "res://scenes/main.tscn"
	var next=load(path_scene).instantiate()
	var map=next.get_node("TftdMapNode")
	for field in FIELDS: map.set(field,data.setup[field])
	map.pending_restore=data.state
	var previous=tree.current_scene
	var old_camera=tree.root.get_camera_3d()
	if old_camera and old_camera.has_meta("playable_mission"):
		next.get_node("Camera3D").set_meta("playable_mission",true)
	var old_plan:Dictionary=Engine.get_meta("tftd_mission",{})
	if Engine.has_meta("tftd_mission"):Engine.remove_meta("tftd_mission")
	if data.state.has("interior_layout"):
		var layout=preload("res://geoscape/stages.gd")
		var bank:String=layout.BANK.get(data.mission.get("deployment",""),"")
		var seed_value:int=data.mission.get("seed",0)
		if bank=="" or (data.state.interior_layout!=layout.layout(bank,seed_value) and data.state.interior_layout!=layout.legacy_layout(bank,seed_value)):
			next.free()
			if not old_plan.is_empty():Engine.set_meta("tftd_mission",old_plan)
			return false
	if not data.mission.is_empty():Engine.set_meta("tftd_mission",data.mission)
	tree.root.add_child(next)
	if not map.restored:
		if Engine.has_meta("tftd_mission"):Engine.remove_meta("tftd_mission")
		if not old_plan.is_empty():Engine.set_meta("tftd_mission",old_plan)
		next.queue_free()
		if old_camera:old_camera.make_current()
		return false
	for key in ["tftd_mission","tftd_mission_result","tftd_battle_level","tftd_base_id","tftd_geo_news","tftd_open"]:
		if Engine.has_meta(key):Engine.remove_meta(key)
	if not data.mission.is_empty():
		Engine.set_meta("tftd_mission",data.mission)
		if data.mission.get("skirmish",false):
			release_campaign()
		elif not data.campaign.is_empty():
			Engine.set_meta("tftd_geo_state",Geo.from_dict(data.campaign))
	var cam=next._cam
	cam._pivot=data.view[0]
	cam._yaw=data.view[1]
	cam._pitch=data.view[2]
	cam._distance=data.view[3]
	cam.set_original_view(data.view[4])
	cam.make_current()
	cam._update_camera_transform()
	next._reserve=data.reserve
	next._reserve_kneel=data.kneel
	next._ai.restore(data.memory)
	var units:Array=map.get_units()
	for i in data.done:
		if i>=0 and i<units.size():next._done_units.append(units[i])
	for i in data.visited:
		if i>=0 and i<units.size():next._visited.append(units[i])
	next._refresh_hud()
	tree.current_scene=next
	tree.paused=false
	if previous:previous.queue_free()
	return true
