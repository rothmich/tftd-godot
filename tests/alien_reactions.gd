extends SceneTree
# Run with --headless --fixed-fps 60
func _initialize(): run.call_deferred()

func run():
	var actors={}
	for key in ["TENTAC","HALLUCIN","XARQUID","BIODRON","TRISCEN","LOBSTER","AQUA","TANK01"]:
		var u=TftdUnitNode.make(key)
		var idle=TftdUnitNode.make(key)
		root.add_child(u)
		root.add_child(idle)
		actors[key]=[u,idle,u.get_tu(),u.get_health()]
	for frame in 20:await process_frame
	for side in [-1,1]:
		var peak={}
		for key in actors:
			actors[key][0].flinch_from(Vector3(side*.48,.2,0),.06)
			peak[key]=Vector4.ZERO
		for frame in 49:
			await process_frame
			for key in actors:
				var pair=actors[key]
				var u=pair[0]
				var p=u.get_node("BodyPivot")
				var q=pair[1].get_node("BodyPivot")
				var d=p.position-q.position
				var r=p.rotation-q.rotation
				var v=Vector4(r.z*side,-d.y,d.z,absf(r.x))
				var top=peak[key]
				peak[key]=Vector4(maxf(top.x,v.x),maxf(top.y,v.y),maxf(top.z,v.z),maxf(top.w,v.w))
				assert(u.get_tu()==pair[2] and u.get_health()==pair[3] and u.position==Vector3.ZERO and u.get_grid_pos()==Vector3i.ZERO)
				if frame<2 or frame==48:
					assert(d.length()<.001 and r.length()<.001,str([key,frame,d,r]))
					if key in ["TENTAC","HALLUCIN","XARQUID","TRISCEN"]:
						assert(p.get_node("LeftLeg").transform.is_equal_approx(q.get_node("LeftLeg").transform))
		print(peak)
		assert(peak.TENTAC.x>.055 and peak.HALLUCIN.x>.025)
		assert(peak.XARQUID.z>.18 and peak.BIODRON.x>.17 and peak.TRISCEN.y>.10)
		assert(peak.LOBSTER.w>.02 and peak.LOBSTER.w<peak.AQUA.w*.4)
		assert(peak.TANK01.length()<.001)
	print("ALIEN REACTIONS PASS")
	quit()
