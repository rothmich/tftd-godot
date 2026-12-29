extends SceneTree

var failures := 0
var checks := 0


func _initialize() -> void:
	run.call_deferred()


func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error(message)


func find_variant(entries: Array[Dictionary], key: String, source: String) -> int:
	for i in entries.size():
		if entries[i].key == key and entries[i].source == source:
			return i
	return -1


func run() -> void:
	var packed := load("res://geoscape/model_workshop_viewer.tscn") as PackedScene
	check(packed != null, "Workshop scene did not parse")
	if packed == null:
		quit(1)
		return

	var ui := packed.instantiate()
	root.add_child(ui)
	await process_frame
	check(not ui.entries.is_empty(), "No local GLB models were discovered")
	if ui.entries.is_empty():
		quit(1)
		return

	var gallery_script := load("res://geoscape/terrain_gallery.gd") as GDScript
	check(gallery_script._has_local_models(), "Terrain gallery did not detect the local GLB banks")

	var sample_key := ""
	for preferred in ["TRITON_16", "Craft_BARRACUDA"]:
		if find_variant(ui.entries, preferred, "Workshop") >= 0:
			sample_key = preferred
			break
	if sample_key.is_empty():
		sample_key = ui.entries[0].key
	var sample_index := find_variant(ui.entries, sample_key, "Workshop")
	if sample_index < 0:
		sample_index = 0

	check(sample_index >= 0, "Could not find an inspectable model")
	if sample_index < 0:
		quit(1)
		return
	var sample_source: String = ui.entries[sample_index].source
	check(ui.select_entry(sample_index), "Could not load a discovered model")
	await process_frame
	check(ui.name_text.text == sample_key, "Selected model name did not update")
	check(ui.triangles.text.contains("triangles"), "Mesh metrics were not reported")
	check(ui.mount.get_child_count() == 1, "Viewer retained more than one model instance")

	var old_distance: float = ui.camera.position.z
	ui._zoom(0.75)
	check(ui.camera.position.z < old_distance, "Zoom-in increased camera distance")
	ui._reset()
	var old_angle: float = ui.pivot.rotation.y
	var old_camera_position: Vector3 = ui.camera.global_position
	ui._orbit(Vector2(50, 20))
	check(not is_equal_approx(ui.pivot.rotation.y, old_angle), "Orbit did not change camera angle")
	await process_frame
	check(
		ui.camera.global_position.distance_to(old_camera_position) > 0.1,
		"Orbit did not move the camera around the model"
	)

	ui.search.text = sample_key
	ui._refresh()
	var matching_rows := 0
	for entry in ui.entries:
		if entry.key.to_lower().contains(sample_key.to_lower()):
			matching_rows += 1
	check(ui.list.item_count == matching_rows, "Search did not retain all matching source variants")

	var duplicate_key := ""
	var source_by_key: Dictionary = {}
	for entry in ui.entries:
		if not source_by_key.has(entry.key):
			source_by_key[entry.key] = []
		if not source_by_key[entry.key].has(entry.source):
			source_by_key[entry.key].append(entry.source)
		if source_by_key[entry.key].size() > 1:
			duplicate_key = entry.key
			break
	if not duplicate_key.is_empty():
		ui.search.text = duplicate_key
		ui._refresh()
		check(ui.list.item_count > 1, "Duplicate source variants were collapsed")
		for source in source_by_key[duplicate_key]:
			check(
				find_variant(ui.entries, duplicate_key, source) >= 0,
				"A duplicate source variant is missing"
			)

	var stock_available := FileAccess.file_exists(ui._stock_path(sample_key))
	var sample_visible_index := find_variant(ui.entries, sample_key, sample_source)
	check(sample_visible_index >= 0, "Selected source provenance was lost")
	if sample_visible_index >= 0:
		check(ui.select_entry(sample_visible_index), "Could not switch back to the source model")
		check(
			ui.stock_button.disabled != stock_available,
			"Stock comparison availability does not match its file"
		)
		if stock_available:
			var angle_before_stock: float = ui.pivot.rotation.y
			var zoom_ratio_before_stock: float = ui.distance / ui.radius
			ui._toggle_stock()
			await process_frame
			check(
				ui.showing_stock and ui.detail.text.contains("STOCK MODEL"),
				"Stock comparison did not load"
			)
			check(
				is_equal_approx(ui.pivot.rotation.y, angle_before_stock),
				"Stock comparison changed the orbit angle"
			)
			check(
				is_equal_approx(ui.distance / ui.radius, zoom_ratio_before_stock),
				"Stock comparison changed relative zoom"
			)
			ui._toggle_stock()
			await process_frame
			check(not ui.showing_stock, "Local comparison did not restore")
		check(ui.mount.get_child_count() == 1, "Switching variants kept a stale model instance")

	check(not ui.select_entry(-1), "Invalid entry index was accepted")
	print("MODEL WORKSHOP ", checks, " checks, models=", ui.entries.size(), ", FAILS=", failures)
	ui.free()
	await process_frame
	quit(1 if failures else 0)
