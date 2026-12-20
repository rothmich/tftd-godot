extends RefCounted
## Interception-only projected damage. Nothing is written into the source mesh or map.
static var textures := {}

# Build the two masks once. A chipped rim, radial splits, exposed alloy and
# soot share the same irregular edge. Only the torn metal starts out hot.
static func masks(breach: bool) -> Array:
	if textures.has(breach):
		return textures[breach]
	var ink := Image.create(192, 192, false, Image.FORMAT_RGBA8)
	var heat := Image.create(192, 192, false, Image.FORMAT_RGBA8)
	var noise := FastNoiseLite.new()
	noise.seed = 763 if breach else 311
	noise.frequency = .086
	for y in 192:
		for x in 192:
			var p := Vector2(x - 96, y - 96) / 96.0
			var a := p.angle()
			var grit := noise.get_noise_2d(x * 4.0, y * 4.0)
			var warp := noise.get_noise_2d(x, y)
			var r := p.length() * (1.0 + .23 * warp + .12 * grit + .08 * sin(7*a))
			var split := absf(sin(5.0*a + 1.3*sin(3*a) + .41*warp + .18*grit))
			var ray := (1.0 - smoothstep(.012, .078, split)) * (1.0 - smoothstep(.36, .86, r))
			var edge := (.32 if breach else .21) + .055*sin(5*a) + .024*sin(13*a)
			var rim := 1.0 - smoothstep(.008, .072, absf(r-edge))
			var soot := 1.0 - smoothstep(edge+.03, .88, r)
			var alpha := maxf(soot,ray) * (1.0 - smoothstep(.83,1.0,p.length()))
			var col := Color("080e15").lerp(Color("583b31"), smoothstep(.08,.42,r))
			col = col.lerp(Color("b0c5c8"), rim * clampf(.61 + grit + .3*sin(3*a),0,1))
			col = col.lerp(Color("080d11"),ray)
			col.a = alpha
			ink.set_pixel(x,y,col)
			var fire := maxf(rim * clampf(.55 + warp + grit,0,1),ray*.65)
			heat.set_pixel(x,y,Color(1.0,.33,.065,1)*fire)
	ink.generate_mipmaps()
	heat.generate_mipmaps()
	textures[breach] = [ImageTexture.create_from_image(ink),ImageTexture.create_from_image(heat)]
	return textures[breach]

# Collect hull faces before adding lights and wakes. Godot uses clockwise winding.
static func collect(model: Node3D, pods: Array) -> void:
	var faces := PackedVector3Array()
	for m in model.find_children("*","MeshInstance3D",true,false):
		if not m.mesh or pods.any(func(p): return p == m or p.is_ancestor_of(m)): continue
		var xf: Transform3D = model.global_transform.affine_inverse() * m.global_transform
		faces.append_array(xf * m.mesh.get_faces())
	model.set_meta("skin",faces)

static func point(model: Node3D, source: Vector3, rng: RandomNumberGenerator) -> Array:
	var faces: PackedVector3Array = model.get_meta("skin")
	var incoming := (model.global_basis.inverse() * source).normalized()
	var centre := -model.position
	var best := [centre, Vector3.UP]
	var score := -INF
	if faces.size() < 3: return best
	# Vary the aim across the exposed plating, favouring the visible upper hull.
	var side := incoming.cross(Vector3.UP).normalized()
	var aim := (incoming + side*rng.randf_range(-.95,.95) + Vector3.UP*rng.randf_range(.35,1.15)).normalized()
	for k in 320:
		var j := rng.randi_range(0,faces.size()/3-1)*3
		var a := faces[j]
		var b := faces[j+1]
		var c := faces[j+2]
		var n := (c-a).cross(b-a)
		if n.length_squared() < .000001: continue
		n = n.normalized()
		var mid := (a+b+c)/3.0
		var rank := (mid-centre).normalized().dot(aim) + .65*n.dot(aim) + .24*n.y + rng.randf()*.16
		for mark in model.get_children():
			if mark is Decal:
				rank -= maxf(0.0,1.0-mid.distance_to(mark.position)/mark.size.x)
		if rank > score:
			best = [mid,n]
			score = rank
	return best

static func stamp(model: Node3D, local: Vector3, normal: Vector3, length: float, breach: bool, twist: float, fresh: bool) -> Decal:
	var d := Decal.new()
	var maps := masks(breach)
	d.texture_albedo = maps[0]
	d.texture_emission = maps[1]
	d.emission_energy = 0.0
	var span := clampf(length*.24,3.5,6.5) * (1.3 if breach else 1.0)
	d.size = Vector3(span,span*.38,span*.79)
	d.normal_fade = .43
	var x := normal.cross(Vector3.RIGHT if absf(normal.x)<.9 else Vector3.FORWARD).normalized()
	d.basis = Basis(x,normal,x.cross(normal)).rotated(normal,twist)
	d.position = local
	model.add_child(d)
	if fresh:
		d.emission_energy = 4.2 if breach else 2.7
		d.create_tween().tween_property(d,"emission_energy",0.0,6.0 if breach else 3.2).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	return d
