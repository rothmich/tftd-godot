extends Node
# Godot action adapter for the OpenXcom tactical decision rules.
signal alien_turn_finished

const Brain := preload("res://scripts/openxcom_ai.gd")
const MAX_WAIT_SEC := 20.0
const MAX_CANDIDATES := 60
const NOWHERE := Vector3i(-1, -1, -1)

var _map: TftdMapNode
var _battle := 0
# Tactical saves preserve the map unit array order.
var _memory := {}
var _civilian_memory := {}
var _modes := {}
var _posts := []
var _claimed := {}
var _danger := {}
var _fires := {}

func setup(map_node: TftdMapNode) -> void:
	_map = map_node
	_posts = _map.get_meta("patrol_points", [])

func reset_memory() -> void:
	_memory.clear()
	_civilian_memory.clear()
	_modes.clear()
	_danger.clear()
	_posts = _map.get_meta("patrol_points", [])
	_battle += 1

func snapshot() -> Dictionary:
	return {"contacts":_memory.duplicate(true), "civilians":_civilian_memory.duplicate(true), "modes":_modes.duplicate(), "posts":_posts.duplicate()}

func restore(state: Variant) -> void:
	reset_memory()
	if state is Dictionary:
		_memory = state.get("contacts", {})
		_civilian_memory = state.get("civilians", {})
		_modes = state.get("modes", {})
		_posts = state.get("posts", _posts)
	# Older saves have one unowned coordinate, with no time of sighting.

func run_alien_turn() -> void:
	var battle := _battle
	_danger.clear()
	_claimed.clear()
	var units := _map.get_units()
	for i in units.size():
		# A new battle can free the old unit array's actors during the await below.
		if battle != _battle or _map.get_active_faction() != 1: return
		var alien: TftdUnitNode = units[i]
		if alien.is_conscious() and alien.get_faction() == 1 and not alien.has_meta("original_side"):
			await _run_single_alien(alien, i, battle)
	# Soldiers normally precede aliens in the map array. A takeover must
	# get its own action pass before end_turn restores the original sides.
	for i in units.size():
		if battle != _battle or _map.get_active_faction()!=1: return
		var thrall: TftdUnitNode = units[i]
		if thrall.get_meta("original_side",-1)==0 and thrall.is_conscious() and thrall.get_faction()==1:
			await _run_single_alien(thrall,i,battle)
			if battle != _battle: return
			_modes.erase(i)
	if battle != _battle: return
	await _wait_until_idle(battle)
	if battle == _battle: alien_turn_finished.emit()

# Neutrals share patrol destinations, never the aliens' target memory.
# OpenXcom's TFTD civilian roles have intelligence 1 and no combat actions.
func run_civilian_turn() -> void:
	var battle := _battle
	var units := _map.get_units()
	_claimed.clear()
	_danger.clear()
	await _wait_until_idle(battle)
	for i in units.size():
		if battle != _battle or _map.get_active_faction()!=2: return
		var person: TftdUnitNode = units[i]
		if not person.is_conscious() or person.get_faction()!=2: continue
		for attempt in 2:
			if person.get_tu()<=0 or not person.is_conscious(): break
			var here := person.get_grid_pos()
			var threats := []
			for hostile in units:
				if not hostile.is_conscious() or hostile.get_faction()!=1: continue
				if _map.can_see(person,hostile) or _map.can_see(hostile,person):
					threats.append(hostile)
			var turn := _map.get_turn_number()
			if threats:
				threats.sort_custom(func(a,b): return _distance(here,a.get_grid_pos()) < _distance(here,b.get_grid_pos()))
				_civilian_memory[i] = [turn,threats[0].get_grid_pos()]
			elif _civilian_memory.has(i) and turn-_civilian_memory[i][0]>1:
				_civilian_memory.erase(i)
			_fires = _map.fire_tiles()
			var danger := _civilian_memory.has(i) or _fires.has(here)
			if attempt and not danger: break
			var dest := NOWHERE
			if danger:
				var away: Vector3i = _civilian_memory.get(i,[turn,here])[1]
				dest = _position(person,away,person.get_tu(),Brain.ESCAPE,threats)
			else:
				# A short patrol leaves time to flee if a hostile comes into view.
				dest = _patrol(person,NOWHERE,mini(16,person.get_tu()))
			if dest==NOWHERE or not _map.unit_move(person,dest): break
			await _wait_until_idle(battle)
			if battle!=_battle or _map.get_active_faction()!=2: return
			if danger: break
	# Never end the phase mid-step, even if an unusually long animation timed out.
	while battle==_battle and (get_tree().paused or _map.any_unit_moving()):
		await get_tree().process_frame

static func _distance(a: Vector3i, b: Vector3i) -> int:
	return roundi(Vector3(a - b).length())

func _observe(alien: TftdUnitNode, intelligence: int) -> Dictionary:
	var units := _map.get_units()
	var turn := _map.get_turn_number()
	var here := alien.get_grid_pos()
	var visible: Array[TftdUnitNode] = []
	var known := []
	var exposed := 0
	for i in units.size():
		var u: TftdUnitNode = units[i]
		if not u.is_conscious() or u.get_faction() == 1:
			_memory.erase(i)
			continue
		if _map.can_see(alien,u):
			visible.append(u)
			_memory[i] = [turn,u.get_grid_pos()]
		if not _memory.has(i) or turn - _memory[i][0] > intelligence: continue
		known.append(_memory[i][1])
		if u.get_faction() == 0 and _map.can_see(u,alien): exposed += 1
	visible.sort_custom(func(a,b): return _distance(here,a.get_grid_pos()) < _distance(here,b.get_grid_pos()))
	known.sort_custom(func(a,b): return _distance(here,a) < _distance(here,b))
	return {"visible":visible, "known":known, "exposed":exposed}

func _run_single_alien(alien: TftdUnitNode, index: int, battle: int) -> void:
	var traits := Brain.traits(alien)
	var actions := 0
	var did_psi := false
	var repositioned := false
	while actions < 2:
		await _wait_until_idle(battle)
		if battle != _battle or not alien.is_conscious() or alien.get_faction()!=1 or _map.get_active_faction()!=1: return
		if _map.any_unit_moving() or alien.get_tu() <= 0: return
		var vision := _observe(alien,traits[0])
		var visible: Array = vision.visible
		var known: Array = vision.known
		var here := alien.get_grid_pos()
		var goal: Vector3i = known[0] if known else NOWHERE
		var target: TftdUnitNode
		for enemy in visible:
			if _map.has_clear_shot(alien,enemy.get_grid_pos()):
				target = enemy
				break
		if target: goal = target.get_grid_pos()
		elif visible: goal = visible[0].get_grid_pos()
		if not did_psi and not alien.has_meta("original_side") and _try_psi(alien,visible):
			did_psi = true
			await _wait_seconds(0.65)
			continue
		var tu := alien.get_tu()
		var melee := alien.is_melee()
		var snap := _map.get_shot_tu(alien,false)
		var aim := _map.get_shot_tu(alien,true)
		var rifle := not melee and (_map.can_shoot(alien,false) or _map.can_shoot(alien,true))
		var reserve := snap if melee or _map.can_shoot(alien,false) else (aim if rifle else 0)
		var distance := _distance(here,goal)
		var auto := _map.auto_shot_info(alien)
		var method := Brain.fire_method(distance, (melee or _map.can_shoot(alien,false)) and tu>=snap,
			not melee and _map.can_shoot(alien,true) and tu>=aim, not auto.is_empty() and tu>=auto.tu)
		if _map.get_max_waypoints(alien)>0:
			method = "aimed" if target and tu>=aim and _map.get_turn_number()>=2 and _effective(alien,goal,5,visible,false) else ""
		var pulser := _pulser(alien,visible)
		_fires = _map.fire_tiles()
		var ambush := NOWHERE
		if rifle and known and distance>=5 and tu>reserve:
			ambush = _position(alien,goal,tu-reserve,Brain.AMBUSH,visible)
		var context := {"mode":_modes.get(index,Brain.PATROL),"melee":melee,"rifle":rifle,
			"known":known.size(),"visible":visible.size(),"exposed":vision.exposed,
			"tu":tu,"max_tu":alien.get_max_tu(),"hp":alien.get_health(),"max_hp":alien.get_max_health(),
			"aggression":traits[1],"ambush":ambush!=NOWHERE,"distance":distance,
			"charging":melee and target!=null and tu>=snap,"can_attack":target!=null and method!="",
			"base":_map.get_meta("defenders",0)>0,"armed":melee or rifle or not pulser.is_empty()}
		var mode := Brain.choose(context)
		_modes[index] = mode
		actions += 1
		var dest := NOWHERE
		if mode == Brain.COMBAT:
			if not pulser.is_empty() and _throw_pulser(alien,pulser):
				await _wait_seconds(2.65)
				continue
			if target and method!="":
				var shot := _map.unit_auto_shot(alien,goal) if method=="auto" else _map.unit_fire(alien,goal,method=="aimed")
				if shot.fired:
					await _wait_seconds(maxf(0.55,float(shot.get("flight_time",0.0))+.36)+0.24*(int(shot.get("rounds",1))-1))
					while battle==_battle and is_instance_valid(alien) and (get_tree().paused or alien.is_striking()):
						await get_tree().process_frame
					continue
			if melee:
				dest = _find_melee_tile(alien,goal,snap)
			elif rifle and tu>reserve:
				dest = _position(alien,goal,tu-reserve,Brain.COMBAT,visible)
				if dest!=NOWHERE and not repositioned:
					actions -= 1
					repositioned = true
			if dest==NOWHERE: mode = Brain.PATROL
		if mode == Brain.PATROL:
			dest = _patrol(alien,goal,tu-reserve if rifle else tu)
			if dest==NOWHERE: mode = Brain.AMBUSH
		if mode == Brain.AMBUSH:
			dest = ambush
			if dest==NOWHERE: mode = Brain.ESCAPE
		if mode == Brain.ESCAPE and known:
			dest = _position(alien,goal,tu,Brain.ESCAPE,visible)
		_modes[index] = mode
		if dest==NOWHERE or not _map.unit_move(alien,dest): return
		await _wait_until_idle(battle)
		if battle!=_battle or not alien.is_conscious(): return
		if goal!=NOWHERE and mode!=Brain.ESCAPE:
			_map.unit_turn(alien,goal)
		if mode in [Brain.AMBUSH,Brain.ESCAPE]: return
		if mode==Brain.PATROL and _observe(alien,traits[0]).visible.is_empty(): return

# Score reachable tiles with the current map's cover, sightlines, fire and TU costs.
func _position(alien: TftdUnitNode, goal: Vector3i, budget: int, mode: int, visible: Array) -> Vector3i:
	var tiles := _map.reachable_tiles_for(alien,budget)
	tiles.shuffle()
	var here := alien.get_grid_pos()
	var best := NOWHERE
	var high := 70 if mode==Brain.COMBAT else -10000
	for pos in tiles.slice(0,MAX_CANDIDATES):
		if pos==here or _danger.has(pos): continue
		if alien.get_faction()==2 and _fires.has(pos): continue
		if mode==Brain.AMBUSH and (pos.z!=here.z or _distance(pos,here)>10): continue
		if mode==Brain.COMBAT and not _map.has_shot_from(alien,pos,goal): continue
		var spotters := 0
		for enemy in visible:
			if (enemy.get_faction()==0 or alien.get_faction()==2) and _map.has_shot_from(enemy,enemy.get_grid_pos(),pos): spotters+=1
		if mode==Brain.AMBUSH and (spotters or _map.has_shot_from(alien,pos,goal)): continue
		var score := 100 - 10*spotters
		if mode==Brain.ESCAPE:
			score += 10*(_distance(pos,goal)-_distance(here,goal))
			if alien.get_faction()==2:
				score += 3*_count_adjacent_cover(pos) - 15*spotters
				for threat in visible:
					if _distance(pos,threat.get_grid_pos())<=2: score -= 60
		else:
			var cost := _map.path_cost_for(alien,pos)
			if cost<0 or cost>budget: continue
			score -= cost
			if mode==Brain.COMBAT: score += alien.get_tu()
			elif _count_adjacent_cover(pos)>0: score += 25
		if _fires.has(pos): score -= 40
		if score>high:
			best = pos
			high = score
			if score>120 and alien.get_faction()!=2: break
	return best

func _patrol(alien: TftdUnitNode, goal: Vector3i, budget: int) -> Vector3i:
	if budget<=0: return NOWHERE
	var tiles := _map.reachable_tiles_for(alien,budget)
	tiles.shuffle()
	if goal==NOWHERE and not _posts.is_empty():
		var reachable := {}
		for tile in tiles: reachable[tile] = true
		var choices := []
		for post in _posts:
			if post==alien.get_grid_pos() or not reachable.has(post) or _claimed.has(post): continue
			if not _fires.has(post) and not _danger.has(post): choices.append(post)
		if not choices.is_empty():
			var chosen: Vector3i = choices.pick_random()
			_claimed[chosen] = true
			return chosen
	var best := NOWHERE
	var high := -INF
	for pos in tiles.slice(0,MAX_CANDIDATES):
		if _fires.has(pos) or _danger.has(pos) or pos==alien.get_grid_pos(): continue
		var score := randf() + _count_adjacent_cover(pos)
		if goal!=NOWHERE: score -= _distance(pos,goal)
		if score>high:
			best = pos
			high = score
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

func _count_adjacent_cover(tile: Vector3i) -> int:
	var cover := 0
	for d in [Vector3i(1, 0, 0), Vector3i(-1, 0, 0), Vector3i(0, 1, 0), Vector3i(0, -1, 0)]:
		if not _map.is_standable(tile + d):
			cover += 1
	return cover

func _wait_until_idle(battle: int) -> void:
	var waited := 0.0
	# process_frame still fires under the Escape menu. Freeze the timeout too.
	while battle == _battle and (get_tree().paused or (waited < MAX_WAIT_SEC and (_map.any_unit_moving() or _map.any_unit_dying()))):
		await get_tree().process_frame
		if not get_tree().paused: waited += get_process_delta_time()

func _wait_seconds(sec: float) -> void:
	await get_tree().create_timer(sec,false).timeout

func _try_psi(alien: TftdUnitNode, visible: Array) -> bool:
	var stats: Dictionary = alien.get_meta("campaign_stats",{})
	if stats.get("psi_skill",0)<=0: return false
	var best: TftdUnitNode
	var high := 0
	for enemy in visible:
		if enemy.get_faction()!=0 or enemy.get_size()>1: continue
		var defense: Dictionary = enemy.get_meta("campaign_stats",{})
		var score := int(stats.psi_skill*stats.get("psi_strength",0)/50) + randi_range(55,105)
		score -= _distance(alien.get_grid_pos(),enemy.get_grid_pos()) + int(defense.get("psi_strength",0)) + int(0.4*defense.get("psi_skill",0))
		if score>high:
			best = enemy
			high = score
	if not best or high<=randi_range(35,155): return false
	var bravery := int((110-best.get_meta("campaign_stats",{}).get("bravery",50))/10)
	var morale := int(best.get_meta("morale",100))
	var control := 40
	if bravery>6: control -= 15
	if bravery<4: control += 15
	if morale<40: control += 15
	elif morale-10*bravery<50: control -= 15
	if morale==0: control = 100
	return _map.molecular_attack(alien,best,randi_range(1,100)>control)>=0

func _effective(alien: TftdUnitNode, center: Vector3i, radius: int, visible: Array, grenade: bool) -> bool:
	if _danger.has(center): return false
	var desperation := int((100-alien.get_meta("morale",100))/10)
	if alien.get_health()<alien.get_max_health()/3: desperation += 3
	var enemies := 0
	var allies := 0
	for unit in _map.get_units():
		if unit==alien or not unit.is_alive() or _distance(center,unit.get_grid_pos())>radius: continue
		if unit.get_faction()==1: allies+=1
		elif visible.has(unit): enemies+=1
	return Brain.worthwhile(enemies,allies,_distance(center,alien.get_grid_pos())<=radius,desperation,_map.get_meta("alien_difficulty",0),grenade)

func _pulser(alien: TftdUnitNode, visible: Array) -> Dictionary:
	if _map.get_turn_number()<2 or visible.is_empty(): return {}
	var hand := 3
	var grenade := {}
	for it in _map.get_unit_items(alien):
		if it.container==3: hand = 0
		if it.type==44: grenade = it
	if grenade.is_empty(): return {}
	var cost := alien.get_max_tu()/4
	if grenade.fuse<0: cost += alien.get_max_tu()/2
	if grenade.container in [2,3]: hand = grenade.container
	elif hand: cost += _map.get_move_cost(grenade.container,hand)
	if not hand or cost>alien.get_tu(): return {}
	for target in visible:
		var tile: Vector3i = target.get_grid_pos()
		if not _effective(alien,tile,5,visible,true): continue
		if _distance(alien.get_grid_pos(),tile)>_map.get_throw_range(alien,grenade.id,tile): continue
		return {"item":grenade,"hand":hand,"tile":tile}
	return {}

func _throw_pulser(alien: TftdUnitNode, plan: Dictionary) -> bool:
	var item: Dictionary = plan.item
	if item.container!=plan.hand and not _map.inventory_move(alien,item.id,plan.hand,0,0).ok: return false
	if item.fuse<0 and not _map.prime_item(alien,item.id,0).ok: return false
	var thrown := _map.throw_item(alien,item.id,plan.tile)
	if not thrown.ok: return false
	for x in range(-5,6):
		for y in range(-5,6):
			if x*x+y*y<=25: _danger[thrown.tile+Vector3i(x,y,0)] = true
	return true
