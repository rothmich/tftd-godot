extends "unit_armor.gd"

func run():
	var m = arena(24, -1, 6, null, "TDXCOM_0")
	var state = m.tactical_snapshot()
	m.free()
	state.units[1][20] = 0
	state.units[1][5] = 10
	state.units[1][9][1] = 3
	state.alien_state.clear()
	state.status[1] = {"stun_points": 9, "energy": 30, "morale": 20}
	m = arena(24, -1, 6, state)
	var medic = m.get_units()[0]
	var patient = m.get_units()[1]
	var alerts = []
	patient.condition_changed.connect(func(msg): alerts.append(msg))
	check(patient.is_conscious(), "conscious before bleeding")
	m.end_turn()
	m.end_turn()
	check(patient.get_health() == 7 and not patient.is_conscious() and alerts.has("Unconscious"), "bleeding overtakes stun recovery")
	check(m.medikit_target(medic) == patient, "medic finds adjacent unconscious aquanaut")
	var tu = medic.get_tu()
	check(not m.use_medikit(medic, patient, 0, 1, 0).ok and medic.get_tu() == tu, "invalid wound costs nothing")
	check(m.use_medikit(medic, patient, 0, 0, 0).ok and medic.get_tu() == tu - 10 and patient.is_conscious() and patient.get_tu() == 0 and patient.get_meta("stun_points") == 4 and alerts.has("Regained consciousness"), "stimulant revives without granting actions")
	check(m.use_medikit(medic, patient, 0, 1, 1).ok and patient.get_health() == 10 and patient.get_total_wounds() == 2, "heal restores three HP and removes one wound")
	check(m.use_medikit(medic, patient, 0, 2, 0).ok, "painkiller restores morale")
	state = m.tactical_snapshot()
	m.free()
	m = arena(24, -1, 6, state)
	medic = m.get_units()[0]
	patient = m.get_units()[1]
	check(m.get_unit_items(medic)[0].doses == Vector3i(9,9,9) and not m.use_medikit(medic, patient, 0, 2, 0).ok, "kit doses and painkiller limit persist")
	alerts.clear()
	patient.condition_changed.connect(func(msg): alerts.append(msg))
	for i in 6:
		m.end_turn()
		m.end_turn()
	check(not patient.is_alive() and alerts.count("Died from a fatal wound") == 1, "one fatal wound announcement for the casualty")
	m.free()
	quit(failures)
