shader_type spatial;
render_mode blend_mix, unshaded, depth_draw_never, cull_disabled;
varying float fade;
void vertex(){
	float key = dot(MODEL_MATRIX[3].xz,vec2(.32,.77))+float(INSTANCE_ID)*7.21;
	vec3 rnd = fract(sin(key*vec3(4.3,15.2,2.6))*317.63);
	float age = fract(TIME*(.059+.043*rnd.z)+rnd.x);
	vec3 pos = vec3(3.3*age-1.65, rnd.y*2.7+.68-age*.47, 3.4*rnd.z-1.7);
	pos += vec3(.19*sin(TIME*.61+key),.13*cos(TIME*.76+key),age*.53);
	vec3 centre = (MODELVIEW_MATRIX*vec4(pos,1.)).xyz;
	POSITION = PROJECTION_MATRIX*vec4(centre+VERTEX*(.52+.86*rnd.x),1.);
	fade = smoothstep(.0,.22,age)*(1.-smoothstep(.72,1.,age))*(.18+.32*rnd.y);
}
void fragment(){
	ALBEDO = vec3(.53,.86,.93);
	ALPHA = fade*(1.-smoothstep(.04,.50,length(UV-.5)));
}
