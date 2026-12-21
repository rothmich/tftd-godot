extends SceneTree
const Trade = preload("res://basescape/pages_trade.gd")
const Kit = preload("res://basescape/ui_kit.gd")
const Geo = preload("res://geoscape/geo_state.gd")
var state
var base
func redraw():pass
func _initialize():
	state=Geo.new_campaign()
	state.place_first_base(38,332)
	base=state.bases[0]
	var buy=Trade.Purchase.new(self)
	for key in buy._names:buy.order[key]=1234
	for key in buy.Rules.BUY_ORDER:base.stores[key]=4321
	var sell=Trade.Sell.new(self)
	for key in base.stores:sell.order[key]=1234
	var dest=base.duplicate(true)
	dest.id=state.take_id()
	var transfer=Trade.TransferItems.new(self,dest)
	for key in base.stores:transfer.pick.items[key]=1234
	for page in [buy,sell,transfer]:
		for offset in [0,9999]:
			page.scroll=offset
			page.begin_paint()
			var cv=Kit.blank()
			page.paint(cv)
			var arrows=page.hot.filter(func(h):return h.kind=="repeat" and h.r.size.x==9)
			assert(arrows.size()==2)
			for button in arrows:
				assert(button.r.end.x<=320 and button.r.position.x>=304)
				for cmd in cv.cmds:
					if cmd[0]!="text" or cmd[1].y<54 or cmd[1].y>=174:continue
					var right=cmd[1].x+Kit.text_width(cmd[2])
					assert(right<=button.r.position.x-2)
			var start=page.scroll
			var target=arrows[1 if offset==0 else 0].r.get_center()
			assert(page.click(target,false))
			assert(abs(page.scroll-start)==1)
			page.begin_paint()
			print("arrows ",arrows[0].r.position.x," start ",start)
	print("TRADE SCROLL PASS")
	quit()
