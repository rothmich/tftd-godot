extends RefCounted
const Progress=preload("res://geoscape/alien_progression.gd")
const NEXT={"CARGO_SHIP_P1":"CARGO_SHIP_P2","CRUISE_SHIP_P1":"CRUISE_SHIP_P2",
	"ARTIFACT_SITE_P1":"ARTIFACT_SITE_P2","ALIEN_BASE_ASSAULT":"ALIEN_COLONY_P2",
	"TLETH_P1":"TLETH_P2","TLETH_P2":"TLETH_P3"}
const BANK={"CARGO_SHIP_P2":"CARGO","CRUISE_SHIP_P2":"LINERB","ARTIFACT_SITE_P2":"GRUNGE",
	"ALIEN_COLONY_P2":"A_BASE","TLETH_P1":"ALSHIP","TLETH_P2":"LEVEL","TLETH_P3":"CRYPT"}

# Use the installed TFTD mapScripts/terrains block groups. Draw from all
# fitting positions, retrying only when the remaining rooms cannot fit.
static func layout(bank:String,seed_value:int)->Array:
	if not bank in ["ALSHIP","GRUNGE","A_BASE"]:return legacy_layout(bank,seed_value)
	var rng:=RandomNumberGenerator.new()
	rng.seed=seed_value
	var side:=4 if bank=="GRUNGE" else 6
	for attempt in 128:
		var used:={}
		var blocks:=[]
		var put:=func(id:int,pos:Vector2i):
			blocks.append(["%s%02d"%[bank,id],pos.x,pos.y])
			var size:=2 if id>=11 else 1
			for dx in size:
				for dy in size:used[pos+Vector2i(dx,dy)]=true
		var draw:=func(id:int,width:int):
			var options:=[]
			for y in side-width+1:
				for x in side-width+1:
					var pos:=Vector2i(x,y)
					if used.has(pos):continue
					if width==2 and (used.has(pos+Vector2i.RIGHT) or used.has(pos+Vector2i.DOWN) or used.has(pos+Vector2i.ONE)):continue
					options.append(pos)
			if options.is_empty():return false
			put.call(id,options[rng.randi_range(0,options.size()-1)])
			return true
		if bank=="ALSHIP":
			for x in [0,5]:
				for y in [0,5]:put.call(0,Vector2i(x,y))
			put.call(3,Vector2i(rng.randi_range(1,4),5))
			var first:=rng.randi_range(1,4)
			put.call(1,Vector2i(first,0))
			put.call(2,Vector2i(1+(first-1+rng.randi_range(1,3))%4,0))
		else:
			draw.call(15,2)
			for i in 2:draw.call(4 if bank=="GRUNGE" else 0,1)
		var count:int={"ALSHIP":3,"GRUNGE":2,"A_BASE":4}[bank]
		var complete:=true
		for i in count:
			if not draw.call(rng.randi_range(11,17 if bank=="ALSHIP" else 14),2):
				complete=false
				break
		if not complete:continue
		for y in side:
			for x in side:
				if used.has(Vector2i(x,y)):continue
				var id:=rng.randi_range(5 if bank=="GRUNGE" else 4,10)
				if bank=="A_BASE":id=7 if rng.randi_range(1,5)<=2 else rng.randi_range(8,9)
				put.call(id,Vector2i(x,y))
		return blocks
	return legacy_layout(bank,seed_value)

static func legacy_layout(bank:String,seed_value:int)->Array:
	var blocks=[]
	var rng=RandomNumberGenerator.new()
	rng.seed=seed_value
	match bank:
		"CARGO":return [["CARGO01",0,0],["CARGO02",0,5]]
		"LINERB":return [["LINERB02",0,0],["LINERB03",0,5]]
		"CRYPT","LEVEL":
			for i in 9:blocks.append([bank+"0"+str(i+1),2*(i%3),2*(i/3)])
		"ALSHIP":
			var gate=rng.randi_range(1,4)
			for x in 6:
				blocks.append(["ALSHIP00" if x in [0,5] else "ALSHIP0"+str(rng.randi_range(1,2)),x,0])
				blocks.append(["ALSHIP03" if x==gate else "ALSHIP00",x,5])
			for y in [1,3]:
				for x in [0,2,4]:
					if (x+y)%4==1:blocks.append(["ALSHIP"+str(rng.randi_range(11,17)),x,y])
					else:
						for i in 4:blocks.append(["ALSHIP%02d"%rng.randi_range(4,10),x+i%2,y+i/2])
		"A_BASE","GRUNGE":
			var side=4 if bank=="GRUNGE" else 6
			var rooms=[15,11,12] if side==4 else [11,12,13,14,15]
			for y in range(side-2,-1,-2):
				for x in range(side-2,-1,-2):
					if rooms.size()>0:blocks.append([bank+str(rooms.pop_front()),x,y])
					else:
						for i in 4:
							var id=rng.randi_range(5,10) if side==4 else rng.randi_range(7,9)
							if x==0 and y==0 and i<2:id=4 if side==4 else 0
							blocks.append([bank+"%02d"%id,x+i%2,y+i/2])
	return blocks

static func merge(result:Dictionary,prior:Dictionary):
	for key in ["lost_ids","lost_vehicles","captives"]:
		result[key].append_array(prior.get(key,[]))
	for key in prior.get("salvage",{}):
		result.salvage[key]=int(result.salvage.get(key,0))+int(prior.salvage[key])
	for key in prior.get("service",{}):
		if not result.service.has(key):result.service[key]=prior.service[key]
	result.issued=prior.get("issued",result.issued)

static func advance(m:Dictionary,result:Dictionary,map)->Dictionary:
	var plan=m.duplicate(true)
	plan.deployment=NEXT[m.deployment]
	plan.terrain=BANK[plan.deployment]
	if plan.get("skirmish",false):
		plan.shade = 0 if plan.terrain in ["CARGO","LINERB","A_BASE"] else 15
		plan.hour = 12 if plan.shade==0 else 0
	plan.seed=int(m.get("seed",1))+337
	plan.crew_seed=plan.seed
	plan.depth=0 if plan.terrain in ["CARGO","LINERB"] else 3
	plan.alien_roster=Progress.roster(plan,plan.difficulty,plan.month)
	plan.prior=result.duplicate(true)
	plan.loadout=result.returned.duplicate()
	plan.stage_inventory={}
	var held={}
	var quantities={}
	var stock=map.STOCK_IDS
	plan.crew=[]
	plan.vehicles=[]
	plan.vehicle_hp=[]
	plan.vehicle_ammo=[]
	var units=map.get_units()
	for i in units.size():
		var u=units[i]
		if u.get_meta("original_side",u.get_faction())!=0 or not u.is_alive():continue
		if u.get_type_key().begins_with("TANK01"):
			if result.get("crossing",false) and map.get_part_info(map.get_tile_parts_xyz(u.get_grid_pos()).x).get("special",0)!=13:continue
			plan.vehicles.append(u.get_type_key())
			plan.vehicle_hp.append(u.get_health())
			plan.vehicle_ammo.append(u.get_meta("sws_ammo"))
			continue
		for soldier in m.crew:
			if soldier.id!=u.get_meta("soldier_id",-1) or soldier.id in result.lost_ids:continue
			var person=soldier.duplicate(true)
			person.current_health=u.get_health()
			person.wounds=PackedByteArray()
			for part in 6:person.wounds.append(u.get_wounds(part))
			person.energy=u.get_meta("energy",60)
			person.morale=u.get_meta("morale",100)
			person.morale_restored=u.get_meta("morale_restored",0)
			person.stun_points=u.get_meta("stun_points",0)
			person.career=result.service[str(person.id)].duplicate(true)
			for key in person.career.keys():
				if typeof(key)==TYPE_INT:person.career.erase(key)
			plan.crew.append(person)
			var items=map.get_unit_items(u)
			plan.stage_inventory[str(person.id)]=items
			for it in items:
				held[it.id]=true
				for idx in [it.type,it.clip_type]:
					var label=stock.find_key(idx)
					if label==null:continue
					quantities[label]=int(quantities.get(label,0))+1
	# Recovered alien gear in a survivor's hands travels with that soldier.
	# Remove it from the provisional salvage to avoid granting it twice.
	if result.get("crossing",false):plan.loadout={}
	for label in quantities:
		var extra=maxi(0,int(quantities[label])-int(plan.loadout.get(label,0)))
		if extra==0:continue
		plan.loadout[label]=quantities[label]
		var remaining=maxi(0,int(plan.prior.salvage.get(label,0))-extra)
		if remaining:plan.prior.salvage[label]=remaining
		else:plan.prior.salvage.erase(label)
	plan.squad=plan.crew.size()
	plan.remaining_rounds=[]
	for it in map.recovery_inventory().items:
		if held.has(it.id):continue
		if it.has("doses"):plan.remaining_rounds.append([it.type,it.rounds,it.doses])
		elif it.rounds>0:plan.remaining_rounds.append([it.type,it.rounds])
		if it.clip_type>=0:plan.remaining_rounds.append([it.clip_type,it.clip_rounds])
	return plan
