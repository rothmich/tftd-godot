extends SceneTree
func _initialize():
	for f in ["geoscape/geoscape","geoscape/main_menu","geoscape/campaign_desk","basescape/pages_work","scripts/battle_controller","scripts/battle_options","scripts/tactical_records","geoscape/ending"]:
		assert(load("res://"+f+".gd").can_instantiate(),f)
	print("PASS scripts")
	quit()
