extends Node3D
# Makes the selected unit glow and pulsate, with a ring at its feet.

var _map: TftdMapNode
var _unit: TftdUnitNode
var _glow := ShaderMaterial.new()
var _ring := MeshInstance3D.new()

func _init(map: TftdMapNode) -> void:
	_map = map
	_glow.shader = preload("res://shaders/fx_selected.gdshader")
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/fx_ring.gdshader")
	_ring.mesh = plane
	_ring.material_override = mat
	_ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_ring.visible = false
	add_child(_ring)

func _process(_delta: float) -> void:
	var unit: TftdUnitNode = _map.get_selected_unit() if _map else null
	if unit and not unit.is_alive():
		unit = null
	if unit != _unit or not is_instance_valid(_unit):
		_light(_unit, null)
		_unit = unit
		_light(_unit, _glow)
	_ring.visible = _unit != null and _unit.is_visible_in_tree()
	if _ring.visible:
		var size := 2.1 * _unit.get_size()
		_ring.scale = Vector3(size, 1.0, size)
		_ring.global_position = _unit.global_position + Vector3(0.0, 0.07, 0.0)

func _light(unit: Variant, overlay: Material) -> void:
	if not is_instance_valid(unit):
		return
	for part: MeshInstance3D in unit.find_children("*", "MeshInstance3D", true, false):
		part.material_overlay = overlay
