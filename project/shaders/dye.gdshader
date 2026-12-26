shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
instance uniform float density=1.;
uniform bool wet;
varying float seed;
void vertex(){
	seed=dot(MODEL_MATRIX[3].xz,vec2(2.71,5.13));
	MODELVIEW_MATRIX=VIEW_MATRIX*mat4(INV_VIEW_MATRIX[0],INV_VIEW_MATRIX[1],INV_VIEW_MATRIX[2],MODEL_MATRIX[3]);
}
void fragment(){
	vec2 p=UV*2.-1.;
	float t=TIME*.65+seed;
	float noise=sin(8.*p.x+t+sin(p.y*7.+t))*cos(p.y*10.+t);
	float falloff=1.-smoothstep(.18,1.,length(p)+.07*noise);
	ALBEDO=(wet?vec3(.068,.16,.15):vec3(.24,.23,.22))*(1.+.18*noise);
	ALPHA=falloff*density*.74;
}
