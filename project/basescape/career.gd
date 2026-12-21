extends RefCounted
## OpenXcom BattleUnit post-mission improvements and SavedGame promotion quotas.
const Rules := preload("res://basescape/base_rules.gd")
const CAPS := {"tu":80, "stamina":100, "health":60, "bravery":100, "reactions":100,
	"firing":120, "throwing":120, "strength":70, "psi_skill":100, "melee":120}

static func _gain(xp: int, rng: RandomNumberGenerator) -> int:
	if xp > 10: return rng.randi_range(2,6)
	if xp > 5: return rng.randi_range(1,4)
	if xp > 2: return rng.randi_range(1,3)
	return rng.randi_range(0,1) if xp > 0 else 0

static func _merit(person: Dictionary) -> int:
	var st: Dictionary = person.stats
	var total: int = 10*(person.missions + person.kills)
	for key in CAPS:
		var weight: int = {"health":2,"stamina":2,"reactions":4,"bravery":4,"tu":3,"firing":6,"psi_skill":2}.get(key,1)
		total += weight * int(st.get(key,0))
	if st.get("psi_skill",0)>0: total += int(st.get("psi_strength",0))
	return total

static func finish(state, participants: Array, reports: Dictionary, site_id: int) -> Array:
	var news := []
	var rng := RandomNumberGenerator.new()
	rng.seed = int(state.strategy.get("seed",0)) + site_id*37199
	for p in participants:
		var record: Dictionary = reports.get(str(p.id),{})
		if record.is_empty():
			if not p.dead: p.missions += 1
			continue
		p.missions += 1
		p.kills = int(p.get("kills",0)) + int(record.get("kills",0))
		if p.dead: continue
		var damage := maxi(0,int(record.get("injury",0)))
		p.recovery_days = rng.randi_range(damage / 2, damage * 3 / 2)
		if p.recovery_days > 0:
			p.craft = -1
			news.append("%s  Wounded (%d days)" % [p.name,p.recovery_days])
		var veteran := false
		for key in ["bravery","reactions","firing","melee","throwing","psi_skill"]:
			var xp := int(record.get(key,0))
			if xp <= 0: continue
			if key != "throwing": veteran = true
			var previous := int(p.stats.get(key,0))
			if previous >= CAPS[key]: continue
			var gain := _gain(xp,rng) if key != "bravery" else (10 if xp > rng.randi_range(0,10) else 0)
			p.stats[key] = mini(CAPS[key],previous + gain)
		if not veteran: continue
		if p.rank == Rules.RANKS[0]:
			p.rank = Rules.RANKS[1]
			news.append("%s  %s" % [p.name,p.rank])
		for key in ["tu","health","strength","stamina"]:
			var left := int(CAPS[key]) - int(p.stats.get(key,0))
			if left > 0:
				p.stats[key] = mini(CAPS[key],int(p.stats.get(key,0)) + rng.randi_range(0, left / (15 if key=="stamina" else 10) + 2))
	if reports.is_empty(): return news
	var roster: Array = state.soldiers.filter(func(s):return not s.dead)
	var quotas := [0,0,roster.size()/5,roster.size()/11,roster.size()/23,1 if roster.size()>=30 else 0]
	for rank in [5,4,3,2]:
		var vacancies: int = quotas[rank] - roster.filter(func(s):return s.rank == Rules.RANKS[rank]).size()
		if vacancies <= 0: continue
		var eligible := roster.filter(func(s):return s.rank == Rules.RANKS[rank-1])
		eligible.sort_custom(func(a,b):return _merit(a)>_merit(b))
		for i in mini(eligible.size(),vacancies):
			var officer: Dictionary = eligible[i]
			officer.rank = Rules.RANKS[rank]
			news.append("%s  %s" % [officer.name,officer.rank])
	return news

static func recover(state) -> void:
	for p in state.soldiers:
		if p.dead or int(p.get("recovery_days",0)) <= 0: continue
		p.recovery_days -= 1
		if p.recovery_days == 0:
			state.add_log("%s has returned to duty." % p.name)
