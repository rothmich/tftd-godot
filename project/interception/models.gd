extends RefCounted
## The fight's models read at run time from the project's cache (docs/interception.md 2.11): X-COM's craft from
## cache/base/models (shared with the base's sub pens), the launchers and torpedoes from cache/craft/models. Each file
## is read once and kept as a packed scene; a missing file gives a plain stand-in so the fight still runs.

const R := preload("res://interception/rules.gd")

static var _scenes := {} # path -> PackedScene (null when unreadable)

static func path(dir: String, file: String) -> String:
	return ProjectSettings.globalize_path(dir).path_join(file).simplify_path()

## The file's scene, or null.
static func load_glb(dir: String, file: String) -> Node3D:
	var p := path(dir, file)
	if not _scenes.has(p):
		var scene: PackedScene = null
		if FileAccess.file_exists(p):
			var doc := GLTFDocument.new()
			var gs := GLTFState.new()
			if doc.append_from_file(p, gs) == OK:
				_mipmapped(gs)
				var made := doc.generate_scene(gs)
				if made:
					scene = PackedScene.new()
					scene.pack(made)
					made.free()
		_scenes[p] = scene
	var sc: PackedScene = _scenes[p]
	return sc.instantiate() as Node3D if sc else null

static func _mipmapped(gs: GLTFState) -> void:
	for t in gs.get_images():
		var tex := t as ImageTexture
		if tex == null:
			continue
		var im: Image = tex.get_image()
		if im and not im.has_mipmaps():
			im.generate_mipmaps()
			tex.set_image(im)

## The box of every mesh under a node, in that node's space.
static func bounds(n: Node3D) -> AABB:
	var box := AABB()
	var first := true
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var m: MeshInstance3D = mi
		if m.mesh == null:
			continue
		var xf := Transform3D()
		var p: Node = m
		while p and p != n:
			if p is Node3D:
				xf = (p as Node3D).transform * xf
			p = p.get_parent()
		var b := xf * m.mesh.get_aabb()
		box = b if first else box.merge(b)
		first = false
	return box

## A marker (an empty of the file) by name anywhere under the node.
static func marker(n: Node, name: String) -> Node3D:
	return n.find_child(name, true, false) as Node3D

## Prefer locally built workshop hulls. A missing workshop keeps the ordinary craft.
## Set TFTD_CRAFT_PREVIEW_DIR to "stock" for comparisons or an absolute folder to override.
## Only the four rule-defined craft filenames are eligible. A partial folder is fine.
static func preview_hull(file: String) -> Node3D:
	var dir := OS.get_environment("TFTD_CRAFT_PREVIEW_DIR")
	if dir.is_empty():
		dir = ProjectSettings.globalize_path("res://../cache/fidelity/aaa/models")
	elif not dir.is_absolute_path():
		return null
	for craft in R.CRAFT.values():
		if file != craft.model:
			continue
		var model := load_glb(dir, file)
		if model == null:
			return null
		var box := bounds(model)
		var valid := box.is_finite() and box.has_volume() and marker(model, "Engine_1") != null
		for i in int(craft.weapons):
			if marker(model, "Hardpoint_%d" % (i + 1)) == null:
				valid = false
		if valid:
			for m in model.find_children("*", "MeshInstance3D", true, false):
				if m.mesh == null:
					continue
				for i in m.mesh.get_surface_count():
					var mat := m.get_active_material(i) as BaseMaterial3D
					if mat:
						mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			return model
		model.free()
		push_warning("Ignoring craft preview without a hull, engine or required weapon mounts: " + file)
		return null
	return null


## The craft as the fight shows it: its model (placed by its centre at the rig's origin, the bow at -Z), its weapon
## pods hung under its hardpoints. Meta "hull" the model node, "pods" [pod per weapon], "length" its length in metres.
static func craft_rig(craft: Dictionary) -> Node3D:
	var rig := Node3D.new()
	rig.name = "Craft_%s" % craft.get("name", "craft")
	var data: Dictionary = craft.data
	var model := preview_hull(str(data.model))
	if model == null:
		model = load_glb(R.CRAFT_MODEL_DIR, str(data.model))
	if model == null:
		model = _stand_in(Vector3(11, 3.2, 14), Color(0.35, 0.4, 0.45))
	model.name = "Model"
	var holder := Node3D.new()
	holder.name = "Trim"
	rig.add_child(holder)
	holder.add_child(model)
	# Keep the researched craft's smooth alien-alloy finishes from Blender.
	if data.model == R.CRAFT.BARRACUDA.model and DisplayServer.get_name() != "headless":
		_plate_finish(model)
	var box := bounds(model)
	model.position = -box.get_center()
	rig.set_meta("hull", model)
	rig.set_meta("trim", holder)
	rig.set_meta("box", AABB(box.position - box.get_center(), box.size))
	rig.set_meta("length", box.size.z)
	var pods := []
	for w in craft.weapons.size():
		var wd: Dictionary = craft.weapons[w].data
		var pod := load_glb(R.FIGHT_MODEL_DIR, str(wd.model))
		if pod == null:
			pod = _stand_in(Vector3(1.4, 1.2, 3.0), Color(0.3, 0.3, 0.3))
		var hp := marker(model, "Hardpoint_%d" % (w + 1))
		if hp:
			hp.add_child(pod)
		else:
			model.add_child(pod)
			pod.position = Vector3((w * 2 - 1) * 3.0, -1.8, 4.0)
		pods.append(pod)
	rig.set_meta("pods", pods)
	return rig

## A torpedo of a weapon, bow at -Z.
static func torpedo(weapon_data: Dictionary) -> Node3D:
	var t := load_glb(R.FIGHT_MODEL_DIR, str(weapon_data.projectile_model))
	if t == null:
		t = _stand_in(Vector3(0.4, 0.4, 2.4), Color(0.6, 0.6, 0.55))
	return t

static func _stand_in(size: Vector3, colour: Color) -> Node3D:
	var root := Node3D.new()
	var mi := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	var mat := StandardMaterial3D.new()
	mat.albedo_color = colour
	box.material = mat
	mi.mesh = box
	root.add_child(mi)
	return root


# Plates share model coordinates so the seams continue across mesh boundaries.
# Preserve the original windows, light strips, weapon pods and small fittings.
static func _plate_finish(model: Node3D) -> void:
	var shader := Shader.new()
	shader.code = """
shader_type spatial;
uniform vec4 paint : source_color;
uniform mat4 local_frame;
varying vec3 p;
varying vec3 n;
void vertex(){
	p = (local_frame * vec4(VERTEX,1.)).xyz;
	n = normalize(mat3(local_frame)*NORMAL);
}
float hash(vec2 x) {
	vec3 a = fract(vec3(x.xyx)*vec3(.1031,.11369,.13787));
	a += dot(a,a.yzx+19.19);
	return fract((a.x+a.y)*a.z);
}
void fragment(){
	vec2 uv = abs(n.y) > .48 ? p.xz : (abs(n.x)>abs(n.z) ? p.yz : p.xy);
	uv *= vec2(.72,.51);
	vec2 fw = max(fwidth(uv), vec2(.0001));
	uv.y += floor(uv.x)*.5;
	vec2 f = abs(fract(uv)-.5);
	vec2 seam = 1.-smoothstep(vec2(0.),fw+.009,.5-f);
	float join = max(seam.x,seam.y);
	float panel = hash(floor(uv));
	float salt = hash(floor(uv*80.));
	float rivet = 1.-smoothstep(.009,.023+fw.x*.25,length(f-.451));
	float wear = smoothstep(.38,.49,max(f.x,f.y))*(salt-.35);
	float mask = 1.-smoothstep(.035,.16,max(fw.x,fw.y));
	vec3 steel = mix(paint.rgb,vec3(.11,.15,.17),.34);
	ALBEDO = steel * (.86 + mask*((panel-.5)*.19 - .56*join + .16*wear - .54*rivet));
	ROUGHNESS = .42 + .17*panel + .12*join + .08*salt;
	METALLIC = .47;
}
"""
	for m in model.find_children("*", "MeshInstance3D", true, false):
		var xf := Transform3D.IDENTITY
		var parent: Node = m
		while parent != model:
			if parent is Node3D:
				xf = parent.transform * xf
			parent = parent.get_parent()
		for i in m.mesh.get_surface_count():
			var src := m.get_active_material(i) as StandardMaterial3D
			if not src or src.albedo_texture or src.emission_enabled:
				continue
			var key := src.resource_name.to_lower()
			if "hull" in key or "belly" in key or "deck" in key or "plate" in key:
				var panel := ShaderMaterial.new()
				panel.shader = shader
				panel.set_shader_parameter("paint",src.albedo_color)
				panel.set_shader_parameter("local_frame",xf)
				m.set_surface_override_material(i,panel)
