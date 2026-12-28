shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;

uniform vec3 sun;
uniform float visibility = 1.;
varying vec3 facade;
varying vec3 normal_ws;
varying vec3 up;
varying float seed;
void vertex() {
	facade = VERTEX;
	up = normalize(MODEL_MATRIX[3].xyz);
	normal_ws = normalize(MODEL_MATRIX[0].xyz*NORMAL.x+MODEL_MATRIX[1].xyz*NORMAL.y+MODEL_MATRIX[2].xyz*NORMAL.z);
	seed = fract(float(INSTANCE_ID)*.61803399);
	VERTEX.y = (VERTEX.y+.5)*visibility-.5;
	VERTEX.xz *= .64+.36*visibility;
}
float random_block(vec2 block) {
	vec3 v = fract(vec3(block.xyx)*vec3(.1031,.103,.0973));
	v += dot(v,v.yzx+33.33);
	return fract((v.x+v.y)*v.z);
}
void fragment() {
	float day = smoothstep(-.13,.19,dot(sun,up));
	float diffuse = max(0.,dot(normal_ws,sun));
	float roof = smoothstep(.75,.95,dot(up,normal_ws));
	vec2 block = vec2(facade.x+facade.z+seed*7.,facade.y)*vec2(4.,9.);
	vec2 edge = abs(fract(block)-.5);
	float lit = step(.49,random_block(floor(block)));
	float glass = 1.-smoothstep(.2,.43,max(edge.x,edge.y));
	float mean = .23;
	float windows = mix(lit*glass,mean,smoothstep(.32,1.1,max(fwidth(block.x),fwidth(block.y))))*(1.-roof);
	vec3 stone = mix(vec3(.18,.235,.30),vec3(.49,.50,.47),seed);
	vec3 wall = stone*(.40+diffuse*1.15+.21*roof);
	vec3 night = vec3(.006,.011,.023) + windows*mix(vec3(1.,.47,.12),vec3(.6,.76,1.),step(.81,seed))*(.34+seed*1.5);
	ALBEDO = mix(night,wall,day);
}
