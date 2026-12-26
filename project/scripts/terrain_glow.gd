extends Node3D
# The lights of alien gear that shines (src/bridge/tftd_map_glow.cpp says what shines and why): a soft, short coloured
# light on the floor and walls round a console, a power source, a lamp, slowly pulsing or flickering as its glow does
# (shaders/terrain_glow.gdshaderinc; the Blender models' glowing paint pulses with it). For the eye only: the light
# that counts for sight is the original's (tftd_map_light.cpp).
# Nearby sources share one light; only the strongest MAX_LIGHTS get one, the rest glow in the shader alone. A light
# shows once one of its tiles has been seen, and goes out with the part when the part is destroyed.

const MAX_LIGHTS := 24
const CLUSTER := 3 # tiles on a side gathered into one light
const REACH := 6.0 # 3 tiles
const CHECK := 0.5 # seconds between looks at what has been seen
const LEVEL_LAYER := 10 # render layer 11 + level: the terrain of that level (the lights have no shadows)

var _map: TftdMapNode
var _lights: Array = [] # {node, base, kind, phase, tiles}
var _materials: Array = [] # {material, base, kind, phase}
var _clock := 0.0
var _check := 0.0
var _dirty := false
var _signature := 0 # what glows where, to notice a glowing part broken by anything (fire, a blast, a shot)
var _looks := 0
var sources := 0 # glowing parts on the map (for tests)

func setup(map: TftdMapNode) -> void:
	_map = map
	if not map.has_method("get_glow_sources"): # an older build of the extension
		_map = null
		return
	map.shot_fired.connect(func(_a, _b): _refresh_soon())
	map.item_exploded.connect(func(_a): _refresh_soon())
	rebuild()

static func pulse(kind: int, t: float) -> float: # as glow_pulse in shaders/terrain_glow.gdshaderinc
	match kind:
		1: return 0.84 + 0.10 * sin(t * 1.9) + 0.06 * sin(t * 7.3 + 2.0 * sin(t * 2.1))
		2: return 0.72 + 0.28 * (0.5 + 0.5 * sin(t * 1.1))
		3: return 0.62 + 0.22 * sin(t * 13.0) + 0.16 * sin(t * 23.7 + 1.3)
		4: return 1.0
	return 0.94 + 0.06 * sin(t * 0.8)

func _refresh_soon() -> void:
	_dirty = true
	_check = 1.5 # once the shot or the blast has broken what it breaks

func rebuild() -> void:
	for l in _lights:
		if is_instance_valid(l.node):
			l.node.queue_free()
	_lights.clear()
	for m in _materials:
		m.material.emission_energy_multiplier = m.base
	_materials.clear()
	if _map == null:
		return
	var all: Array = _map.get_glow_sources()
	sources = all.size()
	_signature = _sign(all)
	_tag_levels()
	# The darker the battle, the more the glow tells (by day it is a touch on the colours).
	var dark := clampf(_map.get_sun_shade() / 16.0, 0.0, 1.0)
	var day_scale := lerpf(0.45, 1.0, dark)
	var groups := {}
	var seen_parts := {}
	for s in all:
		if not seen_parts.has(s.part):
			seen_parts[s.part] = s
		if not s.light:
			continue
		var t: Vector3i = s.tile
		var key := Vector3i(t.x / CLUSTER, t.y / CLUSTER, t.z)
		if not groups.has(key):
			groups[key] = {"sum": 0.0, "pos": Vector3.ZERO, "col": Color(0, 0, 0), "kinds": {}, "tiles": [], "level": t.z}
		var g: Dictionary = groups[key]
		var w: float = s.strength
		g.sum += w
		g.pos += s.position * w
		g.col += Color(s.colour) * w
		g.kinds[s.kind] = g.kinds.get(s.kind, 0.0) + w
		g.tiles.append(t)
	var list := groups.values()
	list.sort_custom(func(a, b): return a.sum > b.sum)
	for i in mini(list.size(), MAX_LIGHTS):
		var g: Dictionary = list[i]
		var kind := 0
		var best := -1.0
		for k in g.kinds:
			if g.kinds[k] > best:
				best = g.kinds[k]
				kind = k
		var lamp := OmniLight3D.new()
		lamp.name = "Glow_%d" % i
		var c: Color = g.col / g.sum
		lamp.light_color = Color(c.r, c.g, c.b) / maxf(0.001, maxf(c.r, maxf(c.g, c.b)))
		lamp.omni_range = REACH + 1.0 * minf(g.sum - 1.0, 2.0)
		lamp.omni_attenuation = 1.6 # soft, falling off well before its edge
		lamp.shadow_enabled = false
		lamp.light_specular = 0.3
		lamp.light_cull_mask = 1 | (1 << (LEVEL_LAYER + g.level)) # its own level's terrain only, not the roof above
		var base := minf(2.6, 1.4 * g.sum) * day_scale
		var level: Node = _map.get_node_or_null("Level_%d" % g.level)
		(level if level else _map).add_child(lamp)
		lamp.global_position = _map.global_transform * (g.pos / g.sum)
		lamp.visible = false
		_lights.append({"node": lamp, "base": base, "kind": kind, "phase": g.pos.x * 0.37 + g.pos.z * 0.61, "tiles": g.tiles})
	# The Blender models' glowing paint pulses as their kind does (one material for every copy of a part).
	for part in seen_parts:
		var s: Dictionary = seen_parts[part]
		if s.kind == 4:
			continue
		for m in _map.get_part_glow_materials(part):
			_materials.append({"material": m, "base": m.emission_energy_multiplier, "kind": s.kind, "phase": float(part) * 1.3})
	_dirty = false
	_check = 0.0

static func _sign(all: Array) -> int:
	var parts := PackedInt64Array()
	for s in all:
		parts.append((((s.tile.z * 256 + s.tile.y) * 256 + s.tile.x) * 4 + s.slot) * 65536 + s.part)
	return hash(parts)

# The terrain of each level on a render layer of its own, so a light lights its level and not the floor above it.
func _tag_levels() -> void:
	for z in 8:
		var level: Node = _map.get_node_or_null("Level_%d" % z)
		if level == null:
			break
		for c in level.get_children():
			if c.name.begins_with("Chunk_") or c.name.begins_with("Models_"):
				_tag(c, 1 << (LEVEL_LAYER + z))

func _tag(node: Node, bits: int) -> void:
	if node is VisualInstance3D and node.layers != bits:
		# Godot 4.6 does not pair lights again when a lit mesh's layers change: the old pairing is left behind, and
		# when a light it was paired with is freed (a glow lamp rebuilt) the renderer reports "indexing did not unpair
		# geometries from light" and later crashes on the freed light. Hidden for the change, the mesh is unpaired
		# under its old layers and paired afresh under the new ones.
		var shown: bool = node.visible
		node.visible = false
		node.layers = bits
		node.visible = shown
	for c in node.get_children():
		_tag(c, bits)

func _process(delta: float) -> void:
	if _map == null:
		return
	_clock += delta
	_check -= delta
	if not _lights.is_empty() and not is_instance_valid(_lights[0].node):
		_lights.clear() # the map was loaded again: its levels went with our lights
		_materials.clear()
		_dirty = true
		_check = 0.0
	if _check <= 0.0:
		_check = CHECK
		_looks += 1
		if not _dirty and _looks % 4 == 0 and _sign(_map.get_glow_sources()) != _signature:
			_dirty = true # a glowing part broke, burnt or changed, whatever did it
		if _dirty:
			rebuild()
		elif not _lights.is_empty():
			_tag_levels() # chunks are built again as terrain breaks and comes into view
		for l in _lights:
			var shown := false
			for t in l.tiles:
				if _map.get_tile_fog(t) != 0:
					shown = true
					break
			l.node.visible = shown
	for l in _lights:
		if l.node.visible:
			var p := pulse(l.kind, _clock + l.phase)
			if l.kind == 3:
				p = lerpf(0.85, p, 0.45) # embers: the sparks flicker, the light they throw only wavers
			l.node.light_energy = l.base * p
	for m in _materials:
		m.material.emission_energy_multiplier = m.base * pulse(m.kind, _clock + m.phase)
