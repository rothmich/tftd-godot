extends Node3D
# The edges of a box as thin bars: the tile cursor and the mark on the selected unit. It stands on its origin.

var _mat := StandardMaterial3D.new()

func _init(colour: Color, thickness := 0.05) -> void:
	_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_mat.albedo_color = colour
	for axis in 3: # four edges run along each axis
		for corner in 4:
			var bar := MeshInstance3D.new()
			var box := BoxMesh.new()
			var size := Vector3.ONE * thickness
			size[axis] = 1.0 + thickness
			box.size = size
			bar.mesh = box
			bar.material_override = _mat
			bar.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var at := Vector3(0.0, 0.5, 0.0)
			var a := (axis + 1) % 3
			var b := (axis + 2) % 3
			at[a] += 0.5 if corner & 1 else -0.5
			at[b] += 0.5 if corner & 2 else -0.5
			bar.position = at
			bar.set_meta("thickness", thickness)
			add_child(bar)

# The bars keep their thickness whatever the size of the box.
func set_box(size: Vector3) -> void:
	scale = Vector3.ONE
	for bar: MeshInstance3D in get_children():
		var t: float = bar.get_meta("thickness")
		var box: BoxMesh = bar.mesh
		var long := 0
		for k in 3:
			if box.size[k] > t * 1.5: long = k
		var s := Vector3.ONE * t
		s[long] = size[long] + t
		box.size = s
		var unit := bar.position - Vector3(0.0, 0.5, 0.0) if not bar.has_meta("unit") else bar.get_meta("unit") as Vector3
		bar.set_meta("unit", unit)
		bar.position = unit * size + Vector3(0.0, size.y * 0.5, 0.0)

func set_colour(colour: Color) -> void:
	_mat.albedo_color = colour
