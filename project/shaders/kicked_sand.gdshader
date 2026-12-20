shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never;
void vertex(){
	vec3 ctr = MODELVIEW_MATRIX[3].xyz;
	POSITION = PROJECTION_MATRIX*vec4(ctr+VERTEX*length(MODEL_MATRIX[0].xyz),1.);
}
void fragment(){
	vec2 p = UV-.5;
	float size = length(p)+.035*sin(19.*p.x+TIME)*sin(26.*p.y);
	ALBEDO = vec3(.48,.43,.28);
	ALPHA = .23*(1.-smoothstep(.01,.48,size));
}
