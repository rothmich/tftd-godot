extends SceneTree
# The alien subs alone, for the interception (TftdMapNode.build_uso_model): each USO type's model built from its own
# battle map (UFO01..UFO08, docs/interception.md "The alien subs' battle maps") with the battle's own pieces and paint,
# non-empty, its footprint centred on the origin, its keel at y 0, its size that of the tiles its map fills
# (craft_footprint) - so shrunk alike on every axis it keeps the battle's proportions - its paint the battle's laid on
# the model's own coordinates; nothing left over once it is freed. Needs the game's files and cache/terrain/models.
# godot --path project --headless --script ../tests/uso_models.gd

const ROOT := "C:/Program Files (x86)/Steam/steamapps/common/X-COM Terror from the Deep/TFD"
# Each type's turn bringing its bow to -Z: the Survey Ship, Heavy Cruiser and Battleship point west on their maps, the
# Escort north-west (along its mirror line), the rest north.
const BOWS := {"Survey Ship": -90.0, "Escort": -45.0, "Cruiser": 0.0, "Heavy Cruiser": -90.0, "Hunter": 0.0,
	"Battleship": -90.0, "Dreadnought": 0.0, "Fleet Supply Cruiser": 0.0}
const TYPES := {"Survey Ship": "UFO01", "Escort": "UFO02", "Cruiser": "UFO03", "Heavy Cruiser": "UFO04",
	"Hunter": "UFO05", "Battleship": "UFO06", "Dreadnought": "UFO07", "Fleet Supply Cruiser": "UFO08"}

var _fails := 0

func _check(cond: bool, msg: String) -> void:
	print(("ok   " if cond else "FAIL ") + msg)
	if not cond:
		_fails += 1

func _initialize() -> void:
	await process_frame
	_check(TftdMapNode.uso_map("STR_SURVEY_SHIP") == "UFO01" and TftdMapNode.uso_map("fleet supply cruiser") == "UFO08", "the types' names in any spelling")
	_check(TftdMapNode.uso_map("Triton") == "" and TftdMapNode.build_uso_model(ROOT, "Triton") == null, "no model for what is no alien sub")
	var orphans := int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT))
	for type in TYPES:
		var t0 := Time.get_ticks_msec()
		var m: Node3D = TftdMapNode.build_uso_model(ROOT, type)
		var ms := Time.get_ticks_msec() - t0
		_check(m != null, "%s: built (%d ms)" % [type, ms])
		if m == null:
			continue
		_check(m.get_meta("map", "") == TYPES[type], "%s: from its own map %s" % [type, TYPES[type]])
		var hull: MeshInstance3D = m.get_node_or_null("Hull")
		var mesh: ArrayMesh = hull.mesh if hull else null
		_check(mesh != null and mesh.get_surface_count() > 0 and int(m.get_meta("parts", 0)) > 50, "%s: %d pieces in %d surfaces" % [type, int(m.get_meta("parts", 0)), mesh.get_surface_count() if mesh else 0])
		if mesh == null:
			m.free()
			continue
		var box := mesh.get_aabb()
		var mid := box.position + box.size * 0.5
		_check(absf(mid.x) < 0.01 and absf(mid.z) < 0.01 and absf(box.position.y) < 0.01, "%s: centred, keel at 0 (%s)" % [type, box])
		var foot: Vector2 = TftdMapNode.craft_footprint(ROOT, type)
		# Each piece keeps within its tile (a hair over at most: a beam's end); the hull's outer tiles are not filled to
		# their edges, alike on every side, so the model is a little smaller than its tiles, alike on both axes.
		var fx := box.size.x / maxf(foot.x, 0.001)
		var fz := box.size.z / maxf(foot.y, 0.001)
		_check(foot.x > 0.0 and fx <= 1.02 and fz <= 1.02 and fx > 0.8 and fz > 0.8 and absf(fx - fz) < 0.1, "%s: the size of its map's tiles, alike on both axes (%.1f x %.1f, the map %.1f x %.1f)" % [type, box.size.x, box.size.z, foot.x, foot.y])
		_check(box.size.y > 2.4 and box.size.y < 4 * 2.4 + 0.5, "%s: one level high or more, no more than the map's (%.1f)" % [type, box.size.y])
		var worn := 0
		var pictures := 0
		for s in mesh.get_surface_count():
			var mat := mesh.surface_get_material(s)
			_check(mat != null, "%s: surface %d painted" % [type, s])
			if mat is ShaderMaterial:
				var sh: Shader = mat.shader
				if sh and sh.resource_path.ends_with("terrain_worn.gdshader"):
					worn += 1
					_check(mat.get_shader_parameter("own_checks") == true, "%s: worn paint %d on the model's own coordinates" % [type, s])
				elif sh and sh.resource_path.ends_with("terrain.gdshader"):
					pictures += 1
					_check(mat.get_shader_parameter("own_space") == true, "%s: the pictures on the model's own coordinates" % type)
			elif mat is BaseMaterial3D:
				_check(not mat.get_flag(BaseMaterial3D.FLAG_UV1_USE_WORLD_TRIPLANAR), "%s: surface %d's grain follows the model" % [type, s])
		_check(worn >= 5, "%s: in the battle's worn paint (%d surfaces)" % [type, worn])
		# (UINT3 11 to 13, the only parts of the subs with no model, a single dot each in their pictures, are drawn as
		# nothing by the battle too.)
		_check(pictures <= 1, "%s: the parts with no model from their pictures, as the battle (%d)" % [type, pictures])
		var turn: float = m.get_meta("bow_turn", 999.0)
		_check(is_equal_approx(turn, BOWS[type]) and is_equal_approx(hull.rotation_degrees.y, turn), "%s: bow to -Z, turned %.0f degrees" % [type, turn])
		var hs: Vector3 = m.get_meta("hull_size")
		var turned := Transform3D(Basis(Vector3.UP, deg_to_rad(turn)), Vector3.ZERO) * box
		_check(hs.is_equal_approx(box.size) and (m.get_meta("size") as Vector3).is_equal_approx(turned.size), "%s: its size as turned (%s)" % [type, m.get_meta("size")])
		var again: Node3D = TftdMapNode.build_uso_model(ROOT, type)
		_check(again != null and again.get_meta("cached", false) and (again.get_node("Hull") as MeshInstance3D).mesh == mesh and again.get_meta("size") == m.get_meta("size"), "%s: built again from the cache, the same mesh" % type)
		if again:
			again.free()
		m.free()
	# Another depth is another palette and silt: its own build, its own mesh, kept apart from depth 1's.
	var d1: Node3D = TftdMapNode.build_uso_model(ROOT, "Escort")
	var d3: Node3D = TftdMapNode.build_uso_model(ROOT, "Escort", 3)
	_check(d1 != null and d3 != null and int(d1.get_meta("depth")) == 1 and int(d3.get_meta("depth")) == 3 and not d3.get_meta("cached") \
		and (d1.get_node("Hull") as MeshInstance3D).mesh != (d3.get_node("Hull") as MeshInstance3D).mesh, "a sub at depth 3 is built in depth 3's colours, apart from depth 1's")
	for n in [d1, d3]:
		if n:
			n.free()
	await process_frame
	var left := int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)) - orphans
	_check(left == 0, "no orphan nodes left after building and freeing them (%d)" % left)
	print("FAILS=", _fails)
	quit(_fails)
