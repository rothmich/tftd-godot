extends SceneTree
const State=preload("res://geoscape/geo_state.gd")
const Ending=preload("res://geoscape/ending.gd")
const Geo=preload("res://geoscape/geoscape.gd")
func _initialize():run.call_deferred()
func run():
	for won in [false,true]:
		var s=State.new_campaign(2)
		s.place_first_base(38,332)
		var c=s.crafts[0]
		assert(not s.final_ready(c))
		s.researched.append("T'leth, the Alien's City")
		assert(not s.final_ready(c))
		c.type="LEVIATH"
		assert(s.final_ready(c))
		var m=s.start_final(c)
		assert(m.deployment=="TLETH_P1" and m.crew.size()==8)
		s.apply_result({"craft_id":c.id,"site_id":m.site_id,"outcome":"won" if won else "lost","deployment":"TLETH_P3","lost_ids":[]})
		assert(s.strategy.ending==("victory" if won else "defeat"))
		s=State.from_json(s.to_json())
		assert(s.strategy.has("ending"))
		var slides=Ending.new()
		root.add_child(slides)
		slides.start(Geo.TFTD_ROOT,won,false)
		for i in (12 if won else 5):
			assert(slides.frame==i+1 and slides.picture.texture!=null)
			slides.advance()
		await process_frame
	print("FINALE PASS")
	quit()
