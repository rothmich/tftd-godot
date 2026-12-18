extends Node3D
# Marks the selected unit with a wire box around it, as the game does with its cursor.

const LEVEL_HEIGHT := 2.4
var _map: TftdMapNode
const WireBox := preload("res://scripts/wire_box.gd")
var _box: Node3D = WireBox.new(Color(1.0, 0.92, 0.25))
var _size := Vector3.ZERO

func _init(map: TftdMapNode) -> void:
	_map = map
	_box.visible = false
	add_child(_box)

func _process(_delta: float) -> void:
	var unit: TftdUnitNode = _map.get_selected_unit() if _map else null
	_box.visible = unit != null and unit.is_alive() and unit.is_visible_in_tree()
	if not _box.visible:
		return
	var wide := 2.0 * unit.get_size() - 0.1
	var size := Vector3(wide, LEVEL_HEIGHT * (0.72 if unit.is_kneeling() else 1.0) - 0.1, wide)
	if size != _size:
		_size = size
		_box.set_box(size)
	_box.global_position = unit.global_position + Vector3(0.0, 0.05, 0.0)
