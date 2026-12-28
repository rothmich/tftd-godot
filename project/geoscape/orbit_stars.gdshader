shader_type canvas_item;
render_mode unshaded;

uniform vec3 solar = vec3(0.);

vec3 hash3(vec2 cell) {
	vec3 p = fract(vec3(cell.xyx) * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.xxy + p.yzz) * p.zyx);
}

vec3 field(vec2 p, float size, float power) {
	vec2 tile = p / size;
	vec3 s = hash3(floor(tile));
	vec2 d = (fract(tile) - (s.xy * 0.72 + 0.14)) * size;
	float r = dot(d,d);
	float light = pow(s.z, 7.0) * power;
	return mix(vec3(.57,.73,1.),vec3(1.,.87,.70),s.x)
		* light * (exp(-r / (0.18 + light * .35)) + 0.045 * exp(-r * .18));
}

void fragment() {
	vec2 p = SCREEN_UV / SCREEN_PIXEL_SIZE;
	float scale = max(.85, (1.0 / SCREEN_PIXEL_SIZE.y) / 1180.);
	p /= scale;
	vec2 q = SCREEN_UV - vec2(.408,.49);
	vec3 sky = vec3(.002,.004,.010) + vec3(.006,.017,.030) * exp(-dot(q,q)*8.);
	sky += field(p + 173., 15., .38) + field(p, 37., .93);
	if (solar.z > .0) {
		vec2 delta = (SCREEN_UV - .5) * vec2(SCREEN_PIXEL_SIZE.y/SCREEN_PIXEL_SIZE.x,1.) - solar.xy;
		float r = length(delta);
		float disk = 1.-smoothstep(.0056,.0067,r);
		float aureole = .73*exp(-r*71.) + .22*exp(-r*13.) + .056*exp(-r*3.);
		float glare = .095 * exp(-abs(delta.y)*630.-abs(delta.x)*13.);
		sky += (vec3(1.,.98,.91)*disk + vec3(1.,.81,.55)*(aureole+glare))*solar.z;
	}
	COLOR = vec4(sky, 1.);
}
