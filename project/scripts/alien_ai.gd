extends Node
# Plays the alien turn, one alien at a time. Aliens only know about soldiers that one of them has seen.

signal alien_turn_finished

const MAX_ACTIONS_PER_ALIEN := 6
const MAX_WAIT_SEC := 20.0
const MAX_CANDIDATES := 60
const NOWHERE := Vector3i(-1, -1, -1)

var _map: TftdMapNode
var _last_known := NOWHERE
var _battle := 0 # goes up on every new battle, so a turn left over from the old one stops

func setup(map_node: TftdMapNode) -> void:
	_map = map_node

func reset_memory() -> void:
	_last_known = NOWHERE
	_battle += 1

func run_alien_turn() -> void:
	var battle := _battle
	for alien in _map.get_units():
		if battle != _battle or _map.get_active_faction() != 1:
			return
		if alien.is_alive() and alien.get_faction() == 1:
			await _run_single_alien(alien, battle)
	if battle != _battle:
		return
	await _wait_until_idle(battle)
	if battle == _battle:
		alien_turn_finished.emit()

func _run_single_alien(alien: TftdUnitNode, battle: int) -> void:
	for _step in MAX_ACTIONS_PER_ALIEN:
		await _wait_until_idle(battle)
		if battle != _battle or not alien.is_alive():
			return
		var snap_tu := _map.get_shot_tu(alien, false)
		var target := _closest_visible_soldier(alien)

		if target:
			_last_known = target.get_grid_pos()
			if _step==0 and target.get_faction()==0 and alien.get_meta("campaign_stats",{}).get("psi_skill",0)>0:
				var panic=randf()<0.5
				var outcome=_map.molecular_attack(alien,target,panic)
				if outcome>=0:
					await _wait_seconds(0.65)
					continue
			if alien.has_meta("alien_kit") and _throw_pulser(alien,_last_known):
				await _wait_seconds(2.65)
				continue
			if alien.get_tu() >= snap_tu and _map.has_clear_shot(alien, _last_known):
				var fired := _map.unit_fire(alien, _last_known, false)
				if fired.fired:
					await _wait_seconds(maxf(0.55,float(fired.get("flight_time",0.0))+.36))
					if fired.get("melee", false):
						# A blow by hand takes longer than a shot: the next one waits until this one is over,
						# and a moment more, so that each reads as a blow of its own.
						while battle == _battle and is_instance_valid(alien) and alien.is_striking():
							await get_tree().process_frame
						await _wait_seconds(0.12)
					continue
			# Keep enough TUs to shoot on arrival.
			var tile := _find_melee_tile(alien, _last_known, snap_tu) if alien.is_melee() \
				else _find_attack_tile(alien, _last_known, alien.get_tu() - snap_tu)
			if tile == NOWHERE or not _map.unit_move(alien, tile):
				return
			await _wait_until_idle(battle)
			if battle != _battle or not alien.is_alive():
				return
			_map.unit_turn(alien, _last_known)
			continue

		# Nobody in sight: look toward the last sighting, then walk there, or just patrol.
		if _last_known != NOWHERE and _map.unit_turn(alien, _last_known) and _closest_visible_soldier(alien):
			continue
		var dest := _find_patrol_tile(alien, alien.get_tu() - snap_tu)
		if dest == NOWHERE or not _map.unit_move(alien, dest):
			return
		await _wait_until_idle(battle)
		if battle != _battle or not alien.is_alive() or _closest_visible_soldier(alien) == null:
			return

func _closest_visible_soldier(alien: TftdUnitNode) -> TftdUnitNode:
	var best: TftdUnitNode = null
	var best_d := INF
	for u in _map.get_units():
		if u.is_alive() and u.get_faction() in [0,2] and _map.can_see(alien, u):
			var d := Vector3(alien.get_grid_pos()).distance_squared_to(Vector3(u.get_grid_pos()))
			if d < best_d:
				best_d = d
				best = u
	return best

# Best tile with a clear shot: cover next to it, at medium range.
func _find_attack_tile(alien: TftdUnitNode, target: Vector3i, max_tu: int) -> Vector3i:
	var reachable: Array = _map.reachable_tiles_for(alien, max_tu)
	reachable.shuffle()
	var best := NOWHERE
	var best_score := -INF
	for tile in reachable.slice(0, MAX_CANDIDATES):
		var dist := Vector3(tile).distance_to(Vector3(target))
		if dist > 18.0:
			continue
		var score := _count_adjacent_cover(tile) * 3.0 - absf(dist - 8.0) * 0.5
		if score > best_score and _map.has_shot_from(alien, tile, target):
			best_score = score
			best = tile
	return best

# Nearest tile next to the target with TUs left to strike, else as close as the alien can get.
func _find_melee_tile(alien: TftdUnitNode, target: Vector3i, strike_tu: int) -> Vector3i:
	var best := NOWHERE
	var best_cost := 1 << 30
	for tile in _map.reachable_tiles_for(alien, alien.get_tu() - strike_tu):
		if _map.has_shot_from(alien, tile, target):
			var cost: int = _map.path_cost_for(alien, tile)
			if cost < best_cost:
				best_cost = cost
				best = tile
	if best != NOWHERE:
		return best
	var best_dist := Vector3(alien.get_grid_pos()).distance_squared_to(Vector3(target))
	for tile in _map.reachable_tiles_for(alien, alien.get_tu()):
		var dist := Vector3(tile).distance_squared_to(Vector3(target))
		if dist < best_dist:
			best_dist = dist
			best = tile
	return best

func _find_patrol_tile(alien: TftdUnitNode, max_tu: int) -> Vector3i:
	var reachable: Array = _map.reachable_tiles_for(alien, max_tu)
	if reachable.is_empty():
		return NOWHERE
	if _last_known == NOWHERE:
		return reachable.pick_random()
	var here := Vector3(alien.get_grid_pos()).distance_squared_to(Vector3(_last_known))
	var best := NOWHERE
	var best_dist := here
	for tile in reachable:
		var d := Vector3(tile).distance_squared_to(Vector3(_last_known))
		if d < best_dist:
			best_dist = d
			best = tile
	if best == NOWHERE or best_dist <= 2.0:
		_last_known = NOWHERE # been there, nobody home: go back to patrolling
	return best if best != NOWHERE else reachable.pick_random()

func _count_adjacent_cover(tile: Vector3i) -> int:
	var cover := 0
	for d in [Vector3i(1, 0, 0), Vector3i(-1, 0, 0), Vector3i(0, 1, 0), Vector3i(0, -1, 0)]:
		if not _map.is_standable(tile + d):
			cover += 1
	return cover

func _wait_until_idle(battle: int) -> void:
	var waited := 0.0
	while battle == _battle and (_map.any_unit_moving() or _map.any_unit_dying()) and waited < MAX_WAIT_SEC:
		await get_tree().process_frame
		waited += get_process_delta_time()

func _wait_seconds(sec: float) -> void:
	await get_tree().create_timer(sec,false).timeout

# Some deployments assign a pulser instead of a firearm. Use the same priming,
# throwing and turn-end fuse rules as X-COM, and keep clear of nearby allies.
func _throw_pulser(alien:TftdUnitNode, target:Vector3i) -> bool:
	var origin:=alien.get_grid_pos()
	var distance:=Vector3(origin-target).length()
	if distance<5 or origin.z!=target.z or alien.get_tu()<alien.get_max_tu()*.75:return false
	var held:Dictionary={}
	for item in _map.get_unit_items(alien):
		if item.container==2:
			held=item
			break
	if held.get("type",-1)!=44 or distance>_map.get_throw_range(alien,held.id,target):return false
	for other in _map.get_units():
		if other.is_alive() and other.get_faction()==1 and Vector3(other.get_grid_pos()-target).length()<5:return false
	if held.fuse<0 and not _map.prime_item(alien,held.id,0).ok:return false
	return _map.throw_item(alien,held.id,target).ok
