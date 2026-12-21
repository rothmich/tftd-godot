shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;

uniform bool submerged = false;

varying float phase;

void vertex() {
	phase = dot(MODEL_MATRIX[3].xyz, vec3(1.79, 3.11, 2.47));
	vec3 x = normalize(INV_VIEW_MATRIX[0].xyz);
	vec3 y = vec3(0., 1., 0.);
	vec3 z = cross(x, y);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(x,0.), vec4(y,0.), vec4(z,0.), MODEL_MATRIX[3]);
}

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx)*.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y)*q.z);
}

float noise2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f*f*(3.-2.*f);
	return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
		mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);
}

void fragment() {
	float t = TIME * (submerged ? 1.45 : 2.45) + phase;
	vec2 p = vec2(UV.x*2.-1., 1.-UV.y);
	float h = p.y * (submerged ? 2.4 : 1.7) * (1.0 + .21*sin(phase*5.1) + .08*sin(3.*t));
	float coarse = noise2(vec2(p.x*3.+phase,h*4.-t));
	float fine = noise2(vec2(p.x*11.,h*8.-t*1.8));
	float x = p.x + (coarse-.5)*(.18+.47*h) + .09*h*sin(t+h*5.);
	float width = max(.03, .80-.63*h + .09*cos(phase*1.3));
	float tongues = sin(10.*x+phase+coarse*3.) * .16 + sin(23.*x+fine*3.) * .08;
	float heat = 1.+tongues-length(vec2(x/width, (h-.1)*1.09)) + (fine-.5)*.29 + (coarse-.5)*.52;
	float flame = smoothstep(.03,.27,heat)*(1.-smoothstep(.85,1.18,h));
	vec3 edge = submerged ? vec3(.035,.53,.59) : vec3(.95,.075,.008);
	vec3 middle = submerged ? vec3(.26,1.1,.77) : vec3(1.65,.49,.03);
	vec3 core = submerged ? vec3(1.5,1.8,1.28) : vec3(2.,1.45,.5);
	vec3 col = mix(mix(edge,middle,smoothstep(.10,.56,heat)),core,smoothstep(.57,.95,heat));
	float plume = smoothstep(.28,.75,coarse*.74+fine*.26)*smoothstep(.05,.42,p.y)
		*(1.-smoothstep(.42,1.,p.y))*(1.-smoothstep(.12,.92,abs(x)));
	ALBEDO = mix(submerged ? vec3(.47,.76,.68) : vec3(.12,.105,.105), col, flame);
	ALPHA = max(plume*.56,flame*.94)*smoothstep(0.,.05,p.y)*(1.-smoothstep(.8,1.,abs(p.x)));
	if (submerged) {
		// Rising pin bubbles along the chemical plume.
		vec2 cell = vec2(p.x*5.,p.y*6.-t);
		float rnd = hash(floor(cell)+phase);
		float d = length((fract(cell)-.5)*vec2(1.,1.75));
		float ring = (1.-smoothstep(.025,.075,abs(d-.14))) * step(.75,rnd)
			* (1.-smoothstep(.15,.72,abs(p.x))) * (1.-smoothstep(.48,.95,p.y));
		ALBEDO += vec3(.35,.66,.72)*ring;
		ALPHA = max(ALPHA,ring*.65);
	}
}
