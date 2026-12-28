extends "res://geoscape/kit_screen.gd"
## Use the existing hit rectangle and click sound in all aspect ratios.

func _draw() -> void:
	var s := _scale()
	var face := ThemeDB.fallback_font
	var edge := Rect2(Vector2(4,4)*s,Vector2(242,20)*s)
	draw_rect(edge,Color(.018,.044,.079,.94))
	draw_rect(Rect2(edge.position,Vector2(.50*s,edge.size.y)),Color("65d7cf"))
	draw_string(face,Vector2(10,12.5)*s,"SELECT SITE FOR NEW BASE",HORIZONTAL_ALIGNMENT_LEFT,-1,maxi(12,roundi(4.5*s)),Color("edf2f3"))
	draw_string(face,Vector2(10,19.5)*s,"Use Chart to check campaign coastlines.",HORIZONTAL_ALIGNMENT_LEFT,-1,maxi(10,roundi(3.6*s)),Color("a2bec8"))
	var box := Rect2(button_rect("cancel"))
	box = Rect2(box.position*s,box.size*s)
	draw_rect(box,Color("235060") if _held == "cancel" else Color("102734"))
	draw_rect(box,Color("3e707e"),false,maxf(1.,s*.20))
	draw_string(face,box.position+Vector2(0.,7.5*s),"CANCEL",HORIZONTAL_ALIGNMENT_CENTER,box.size.x,maxi(10,roundi(3.7*s)),Color("cfe3e5"))
