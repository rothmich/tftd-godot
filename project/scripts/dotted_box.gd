extends MultiMeshInstance3D
# A box of dots along its twelve edges, standing on its origin: the game's dotted cursor (CURSOR.PCK frame 2),
# drawn on each level under the cursor's cell down to the bottom of the map.

const STEP := 0.2 # between dots

func _init(colour: Color, size := Vector3(2.0, 2.4, 2.0), dot := 0.06) -> void:
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = colour
	var cube := BoxMesh.new()
	cube.size = Vector3.ONE * dot
	cube.material = mat
	var points: Array[Vector3] = []
	var h := Vector3(size.x * 0.5, 0.0, size.z * 0.5)
	var corners := [Vector3(-h.x, 0, -h.z), Vector3(h.x, 0, -h.z), Vector3(h.x, 0, h.z), Vector3(-h.x, 0, h.z)]
	for i in 4:
		var a: Vector3 = corners[i]
		var b: Vector3 = corners[(i + 1) % 4]
		for y in [0.0, size.y]: # floor and top squares
			_line(points, a + Vector3(0, y, 0), b + Vector3(0, y, 0))
		_line(points, a, a + Vector3(0, size.y, 0)) # the uprights
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = cube
	multimesh.instance_count = points.size()
	for i in points.size():
		multimesh.set_instance_transform(i, Transform3D(Basis(), points[i]))
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func _line(points: Array[Vector3], a: Vector3, b: Vector3) -> void:
	var n := maxi(1, int(a.distance_to(b) / STEP))
	for k in n: # the far end belongs to the next line
		points.append(a.lerp(b, float(k) / n))
