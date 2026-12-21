extends RefCounted
## The alien sub the interception fights, from its own battle map, and where its hits go: a hit on the USO is a hit on
## that map, so the crash-site battle shows the same holes (docs/interception.md, "Hits on the alien sub are the
## battle's own damage").
##
## The node is TftdMapNode.build_uso_target (src/bridge/tftd_uso_target.cpp): the sub's pieces, paint and bow turn as
## its battle map has them, live. hit(local_point, power) runs the battle's own explosion at the sub's tile nearest the
## point (the node's own space, before any scale) and shows the battle's damaged and destroyed pieces; hits() is the
## {tile, power} list so far, hit_tiles(list) blows a list again (a USO met again after it got away).
##
## A type with no battle map (or the game's files missing) has no node: the scene puts a stand-in in its place, and a
## hit on it is shown but not recorded, there being no map for a crash site to blow it on.

static var TFTD_ROOT: String = preload("res://scripts/game_data.gd").root()

var node: Node3D = null
var live := false             # node is the live TftdUsoTarget
var size := Vector3(12, 3, 12) # the node's box at scale 1 (as turned)
var footprint := Vector2.ZERO # the tiles its map fills, in metres (the battle's units)

## Builds the sub (node null if the type has no map or the game's files are missing).
static func make(uso_type: String, depth: int, root: String = "") -> RefCounted:
	if root.is_empty(): root = TFTD_ROOT
	var t := new()
	var n: Node3D = TftdMapNode.build_uso_target(root, uso_type, clampi(depth, 1, 3))
	if n == null:
		return t
	t.node = n
	t.live = true
	t.size = n.get_meta("size", t.size)
	t.footprint = TftdMapNode.craft_footprint(root, uso_type)
	return t

## The scale that gives the model its map's footprint in metres (the battle's tiles are 2 m), honest beside the
## Barracuda's 14 m: the model sits a little inside its tiles.
func honest_scale() -> float:
	if node == null or footprint.x <= 0.0:
		return 1.0
	var hs: Vector3 = node.get_meta("hull_size", size)
	return clampf((footprint.x / maxf(hs.x, 0.01) + footprint.y / maxf(hs.z, 0.01)) * 0.5, 0.5, 2.0)

## A hit at a point in the node's own space (before any scale) with the explosion's power: {tile, power, destroyed}
## ({} on a stand-in).
func hit(local_point: Vector3, power: int) -> Dictionary:
	if not live:
		return {}
	return node.call("hit", local_point, power)

## A tile's middle in the node's own space (before any scale): where a hit's breach shows.
func tile_point(tile: Vector3i) -> Vector3:
	return node.call("tile_point", tile) if live else Vector3.ZERO

## Every {tile, power} so far, the tiles on the sub's own map.
func hits() -> Array:
	if not live:
		return []
	return (node.call("hits") as Array).map(func(x): return {"tile": x.get("tile", Vector3i()), "power": int(x.get("power", 0))})

## Blows a list of hits again, in order (a USO met again after it escaped); its tiles as hits() gives them or as a
## saved game keeps them ("(x, y, z)" strings, [x, y, z] arrays).
func hit_tiles(list: Array) -> void:
	if live and not list.is_empty():
		node.call("hit_tiles", list)

## The meshes the sub is drawn with (for the torpedoes' aim and the scene's tint).
func meshes() -> Array:
	return node.find_children("*", "MeshInstance3D", true, false) if node else []
