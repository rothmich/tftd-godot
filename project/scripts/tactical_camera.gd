extends Camera3D

@export var map_node_path: NodePath = NodePath("../TftdMapNode")
@export var pan_speed: float = 16.0
@export var orbit_sensitivity: float = 0.006
@export var zoom_speed: float = 2.5
@export var min_distance: float = 6.0
@export var max_distance: float = 60.0

var _map: TftdMapNode
var _pivot: Vector3 = Vector3(10.0, 0.0, 10.0)
var _yaw: float = 0.785398
var _pitch: float = 0.65
var _distance: float = 24.0
var _hovered_tile: Vector3i = Vector3i(-1, -1, -1)
var _cursor: MeshInstance3D

func _ready() -> void:
	_map = get_node_or_null(map_node_path) as TftdMapNode
	_create_tile_cursor()
	recenter()

func recenter() -> void:
	if _map and _map.get_map_cols() > 0:
		_pivot = Vector3(_map.get_map_cols(), 0.0, _map.get_map_rows())
		if _map.get("battlefield") and _map.get_unit_count() > 0: # too large to look at as a whole: start at the squad
			_pivot = _map.unit_world_pos(_map.get_units()[0].get_grid_pos())
			_distance = 15.0
	_update_camera_transform()

# Looks at a place on the map, keeping angle and distance.
func focus(world_pos: Vector3) -> void:
	_pivot = Vector3(world_pos.x, 0.0, world_pos.z)
	_update_camera_transform()

func _create_tile_cursor() -> void:
	_cursor = MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(2.02, 0.12, 2.02)
	_cursor.mesh = box

	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.15, 0.95, 1.0, 0.45)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_cursor.material_override = mat
	_cursor.visible = false
	get_parent().call_deferred("add_child", _cursor)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		if Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
			_yaw -= event.relative.x * orbit_sensitivity
			_pitch = clamp(_pitch + event.relative.y * orbit_sensitivity, 0.25, 1.4)
			_update_camera_transform()
		else:
			_update_tile_hover(event.position)
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			_distance = clamp(_distance - zoom_speed, min_distance, max_distance)
			_update_camera_transform()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_distance = clamp(_distance + zoom_speed, min_distance, max_distance)
			_update_camera_transform()
		elif event.button_index == MOUSE_BUTTON_LEFT:
			_update_tile_hover(event.position)
			if _hovered_tile.x >= 0:
				print("Picked tile: ", _hovered_tile)
	elif event is InputEventKey and event.pressed and not event.echo and _map:
		if event.keycode == KEY_PAGEUP or event.keycode == KEY_E:
			_map.set_visible_level(_map.get_visible_level() + 1)
			print("Visible level: ", _map.get_visible_level())
		elif event.keycode == KEY_PAGEDOWN or event.keycode == KEY_Q:
			_map.set_visible_level(_map.get_visible_level() - 1)
			print("Visible level: ", _map.get_visible_level())

func _process(delta: float) -> void:
	var forward := Vector3(-sin(_yaw), 0.0, -cos(_yaw))
	var right := Vector3(cos(_yaw), 0.0, -sin(_yaw))
	var move := Vector3.ZERO

	if Input.is_key_pressed(KEY_W): move += forward
	if Input.is_key_pressed(KEY_S): move -= forward
	if Input.is_key_pressed(KEY_D): move += right
	if Input.is_key_pressed(KEY_A): move -= right

	if move.length_squared() > 0.0:
		var speed := pan_speed * (2.0 if Input.is_key_pressed(KEY_SHIFT) else 1.0)
		_pivot += move.normalized() * speed * delta
		_update_camera_transform()

func _update_camera_transform() -> void:
	var offset := Vector3(
		sin(_yaw) * cos(_pitch),
		sin(_pitch),
		cos(_yaw) * cos(_pitch)
	) * _distance
	global_position = _pivot + offset
	look_at(_pivot, Vector3.UP)

func _update_tile_hover(screen_pos: Vector2) -> void:
	if not _map or not _cursor or not _cursor.is_inside_tree():
		return
	var origin := project_ray_origin(screen_pos)
	var dir := project_ray_normal(screen_pos)
	_hovered_tile = _map.pick_tile(origin, dir)
	if _hovered_tile.x >= 0:
		_cursor.global_position = _map.tile_to_world(_hovered_tile) + Vector3(0.0, 0.06, 0.0)
		_cursor.visible = true
	else:
		_cursor.visible = false
