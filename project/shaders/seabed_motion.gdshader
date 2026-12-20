shader_type spatial;
render_mode cull_disabled;
uniform bool vent = false;
uniform float lip = 1.0;
varying float hot;
varying float flash;
void vertex() {
	vec3 origin = MODEL_MATRIX[3].xyz;
	float phase = dot(origin.xz,vec2(.31,-.21));
	float time = TIME*1.37 + phase;
	hot = 0.;
	flash = 0.;
	if (vent) {
		float r = length(VERTEX.xz-vec2(1.));
		hot = smoothstep(lip-.54,lip-.07,VERTEX.y)*(1.-smoothstep(.09,.43,r));
		flash = .54+.28*sin(2.4*time)+.17*sin(5.3*time+VERTEX.x*3.1);
	} else {
		// The green blades flex more than the stony centre of a colony.
		float leaf = smoothstep(-.02,.11,COLOR.g-COLOR.r);
		float bend = smoothstep(.06,1.03,VERTEX.y)*mix(.24,1.,leaf);
		float wave = sin(time-.9*VERTEX.y) + .24*sin(2.16*time+VERTEX.z*3.);
		VERTEX.x += bend*(.065+.153*wave);
		VERTEX.z += bend*.079*cos(time*.83+VERTEX.x);
		VERTEX.y -= bend*.021*wave*wave;
	}
}
void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = .78;
	SPECULAR = .28;
	EMISSION = vec3(1.,.32,.035)*hot*flash*.92;
}
