extends RefCounted
## The alien sub the interception fights, from its own battle map, and where its hits go: a hit on the USO is a hit on
## that map, so the crash-site battle shows the same holes.
##
## The C++ side's contract (TftdMapNode.build_uso_target): a live, model-only map node for the sub alone, its bow turn
## on its root, meta "size", with hit(local_point, power) -> {tile, power, destroyed} running the battle's own explosion
## at the map tile nearest the point (the node's own space, before any scale) and showing the battle's damaged and
## destroyed pieces; hits() the list so far; hit_tiles(list) to replay one.
##
## Until that lands the joined model (TftdMapNode.build_uso_model) stands in: it looks the same but cannot change, so
## a hit is only recorded here (the tile worked out from the model's own layout: centred, keel at 0, the map's tiles 2
## units a side and its levels 2.4 high, the bow turn on its Hull) and shown by the scene's own scorch. Either way the
## fight calls only this, and the recorded {tile, power} list goes back to the Geoscape for the crash site.

const TFTD_ROOT := "C:/Program Files (x86)/Steam/steamapps/common/X-COM Terror from the Deep/TFD"
const TILE := 2.0
const LEVEL := 2.4

var node: Node3D = null
var live := false             # the contract's live node (its pieces change on a hit)
var size := Vector3(12, 3, 12) # the node's box at scale 1 (as turned)
var footprint := Vector2.ZERO # the tiles its map fills, in metres (the battle's units)
var _hits: Array = []         # [{tile, power}] when the node can't record them itself

## Builds the sub (null if the type has no map or the game's files are missing).
static func make(uso_type: String, depth: int, root := TFTD_ROOT) -> RefCounted:
	var t := new()
	var d := clampi(depth, 1, 3)
	var n: Node3D = null
	if ClassDB.class_has_method("TftdMapNode", "build_uso_target"):
		n = ClassDB.class_call_static("TftdMapNode", "build_uso_target", root, uso_type, d)
		t.live = n != null
	if n == null and ClassDB.class_exists("TftdMapNode"):
		n = ClassDB.class_call_static("TftdMapNode", "build_uso_model", root, uso_type, d)
	if n == null:
		return t
	t.node = n
	t.size = n.get_meta("size", t.size)
	t.footprint = ClassDB.class_call_static("TftdMapNode", "craft_footprint", root, uso_type)
	return t

## The scale that gives the model its map's footprint in metres (the battle's tiles are 2 m), honest beside the
## Barracuda's 14 m: the model sits a little inside its tiles.
func honest_scale() -> float:
	if node == null or footprint.x <= 0.0:
		return 1.0
	var hs: Vector3 = node.get_meta("hull_size", size)
	return clampf((footprint.x / maxf(hs.x, 0.01) + footprint.y / maxf(hs.z, 0.01)) * 0.5, 0.5, 2.0)

## A hit at a point in the node's own space (before any scale) with the explosion's power.
func hit(local_point: Vector3, power: int) -> Dictionary:
	if node and node.has_method("hit"):
		var r = node.call("hit", local_point, power)
		if r is Dictionary:
			return r
	var rec := {"tile": tile_at(local_point), "power": power, "destroyed": 0}
	_hits.append({"tile": rec.tile, "power": power})
	return rec

## Every {tile, power} so far.
func hits() -> Array:
	if node and node.has_method("hits"):
		var h = node.call("hits")
		if h is Array:
			return h.map(func(x): return {"tile": x.get("tile", Vector3i()), "power": int(x.get("power", 0))})
	return _hits.duplicate(true)

## Replays a list of hits (a USO met again after it escaped).
func hit_tiles(list: Array) -> void:
	if node and node.has_method("hit_tiles"):
		node.call("hit_tiles", list)
		return
	for h in list:
		_hits.append({"tile": h.get("tile", Vector3i()), "power": int(h.get("power", 0))})

## The map tile under a point of the joined model: back through its bow turn onto the map's own axes, from its centred
## footprint to the map's corner, 2 units a tile and 2.4 a level.
func tile_at(local_point: Vector3) -> Vector3i:
	var turn: float = deg_to_rad(float(node.get_meta("bow_turn", 0.0))) if node else 0.0
	var p := Basis(Vector3.UP, turn).inverse() * local_point
	var hs: Vector3 = node.get_meta("hull_size", size) if node else size
	return Vector3i(floori((p.x + hs.x * 0.5) / TILE), floori((p.z + hs.z * 0.5) / TILE), clampi(floori(p.y / LEVEL), 0, 3))

## The meshes the sub is drawn with (for the torpedoes' aim and the scene's tint).
func meshes() -> Array:
	return node.find_children("*", "MeshInstance3D", true, false) if node else []
