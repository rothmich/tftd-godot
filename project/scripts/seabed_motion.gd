extends Node
# Each chunk rebuild creates fresh mesh instances. Leave the map's black fog
# override and voxel collisions alone, including after a grenade destroys a tile.
const MOTION := preload("res://shaders/seabed_motion.gdshader")
const GAS := preload("res://shaders/vent_bubbles.gdshader")
var caustic := ShaderMaterial.new()
var sand_light := ShaderMaterial.new()
var dust: MultiMesh
var motes: Array[MultiMeshInstance3D] = []
var field: TftdMapNode
var materials := {}
var vents: Array[MultiMeshInstance3D] = []
var bubbles: MultiMesh

func _ready() -> void:
	field = get_parent()
	caustic.shader = preload("res://shaders/caustic.gdshader")
	sand_light.shader = caustic.shader
	get_tree().node_added.connect(_added)

func _added(node: Node) -> void:
	if not node is MeshInstance3D or not node.has_meta("tile") or not node.has_meta("slot") or not field.is_ancestor_of(node): return
	var chunk := node as MeshInstance3D
	var names := field.get_tile_part_names(chunk.get_meta("tile"))
	var slot := int(chunk.get_meta("slot"))
	if slot < 0 or slot >= names.size(): return
	var part := names[slot]
	var vent := part in ["VOLC_15","VOLC_16","VOLC_17","VOLC_20","VOLC_31","VOLC_40","VOLC_41","VOLC_43"]
	if field.depth <= 0: return
	if not vent and not part.begins_with("WEEDS_"):
		if part.get_slice("_",0) in ["SAND","ROCKS","VOLC","CORAL"] and chunk.mesh:
			for index in chunk.mesh.get_surface_count():
				var base := chunk.mesh.surface_get_material(index)
				if not base or base.next_pass: continue
				var sandy := part.begins_with("SAND_")
				# Each map owns its terrain meshes. Tiles share them until the map is replaced.
				# Keep the pass on the mesh so it outlives every queued instance.
				var coat := base.duplicate() as Material
				coat.next_pass = sand_light if sandy else caustic
				chunk.mesh.surface_set_material(index, coat)
			var cell: Vector3i = chunk.get_meta("tile")
			if slot == 0 and (cell.x*13+cell.y*7)%8 == 0:
				_scatter.call_deferred(weakref(chunk), chunk.mesh.get_aabb().end.y)
		return
	if not chunk.mesh or chunk.mesh.get_surface_count() == 0: return
	var top := chunk.mesh.get_aabb().end.y
	if not materials.has(part):
		var mat := ShaderMaterial.new()
		mat.shader = MOTION
		mat.set_shader_parameter("vent",vent)
		mat.set_shader_parameter("lip",top)
		materials[part] = mat
	chunk.set_surface_override_material(0,materials[part])
	chunk.extra_cull_margin = .3
	if vent: _plume.call_deferred(weakref(chunk), top)

func _plume(pending: WeakRef, top: float) -> void:
	var chunk := pending.get_ref() as MeshInstance3D
	if not is_instance_valid(chunk) or not chunk.is_inside_tree(): return
	if not bubbles:
		var ball := SphereMesh.new()
		ball.radius = .048
		ball.height = .096
		ball.radial_segments = 8
		ball.rings = 4
		var mat := ShaderMaterial.new()
		mat.shader = GAS
		ball.material = mat
		bubbles = MultiMesh.new()
		bubbles.transform_format = MultiMesh.TRANSFORM_3D
		bubbles.mesh = ball
		bubbles.instance_count = 15
		for i in bubbles.instance_count: bubbles.set_instance_transform(i,Transform3D.IDENTITY)
		bubbles.custom_aabb = AABB(Vector3(-.4,-.1,-.4),Vector3(1.1,2.,.8))
	var jet := MultiMeshInstance3D.new()
	jet.multimesh = bubbles
	jet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	jet.position = Vector3(1.,top-.12,1.)
	jet.visible = chunk.material_override == null
	chunk.add_child(jet)
	vents.append(jet)

func _scatter(pending: WeakRef, top: float) -> void:
	var chunk := pending.get_ref() as MeshInstance3D
	if not is_instance_valid(chunk) or not chunk.is_inside_tree(): return
	if not dust:
		var mote := QuadMesh.new()
		mote.size = Vector2(.064,.064)
		var mat := ShaderMaterial.new()
		mat.shader = preload("res://shaders/silt.gdshader")
		mote.material = mat
		dust = MultiMesh.new()
		dust.transform_format = MultiMesh.TRANSFORM_3D
		dust.mesh = mote
		dust.instance_count = 19
		for i in dust.instance_count: dust.set_instance_transform(i,Transform3D.IDENTITY)
		dust.custom_aabb = AABB(Vector3(-2,0,-2),Vector3(4,4,4.5))
	var cloud := MultiMeshInstance3D.new()
	cloud.multimesh = dust
	cloud.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	cloud.position = Vector3(1.,top,1.)
	cloud.visible = chunk.material_override == null
	chunk.add_child(cloud)
	motes.append(cloud)

func _process(_dt: float) -> void:
	var sun := field.get_node_or_null("../DirectionalLight3D") as DirectionalLight3D
	var daylight := sun.light_energy if sun and sun.visible else 0.
	var intensity := .095*daylight/maxf(1.,field.depth)
	caustic.set_shader_parameter("strength", intensity)
	sand_light.set_shader_parameter("strength", intensity*.35)
	_visibility(vents)
	_visibility(motes)

func _visibility(groups: Array[MultiMeshInstance3D]) -> void:
	for i in range(groups.size()-1,-1,-1):
		if not is_instance_valid(groups[i]):
			groups.remove_at(i)
		else:
			var jet := groups[i]
			jet.visible = (jet.get_parent() as MeshInstance3D).material_override == null
