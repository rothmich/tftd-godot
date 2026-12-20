shader_type spatial;
render_mode unshaded, cull_back, blend_mix, depth_draw_never;
varying float opacity;
void vertex(){
	float seed = float(INSTANCE_ID)*.61803;
	float phase = fract(TIME*(.32+.22*fract(seed*9.)) +seed +MODEL_MATRIX[3].x*.071);
	float angle = seed*28.+phase*4.8;
	float drift = .045+.12*phase;
	VERTEX *= (.36+.72*fract(seed*5.7))*smoothstep(.01,.15,phase)*(1.-smoothstep(.79,1.,phase));
	VERTEX += vec3(drift*sin(angle)+phase*phase*.32,phase*1.72,drift*cos(angle));
	opacity = .86*(1.-smoothstep(.66,1.,phase));
}
void fragment(){
	float rim = pow(1.-clamp(dot(NORMAL,VIEW),0.,1.),1.7);
	float gleam = smoothstep(.89,.98,dot(NORMAL,normalize(vec3(-.42,.6,.68))));
	ALBEDO = mix(vec3(.20,.53,.68),vec3(.81,1.,1.),rim+gleam);
	ALPHA = opacity*(.10+.88*rim+.70*gleam);
}
