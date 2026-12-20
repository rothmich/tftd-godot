shader_type spatial;
render_mode blend_add, depth_draw_never, cull_disabled, unshaded, fog_disabled;
uniform float strength = 0.0;
varying vec3 world;
varying float up;
void vertex(){
	world = (MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	up = abs((MODEL_NORMAL_MATRIX*NORMAL).y);
}
// Two rippling wave fronts projected along the same sun direction across tile boundaries.
void fragment(){
	vec2 p = (world.xz + vec2(.33,-.48)*world.y)*2.25;
	float t = TIME*.46;
	p += .52*sin(p.yx*1.87 + vec2(t,-t*.73)) + .23*cos(p*2.53 + t);
	float a = sin(p.x+t) + .77*cos(p.y-t*.64) + .48*sin(dot(p,vec2(.74,1.1))+t);
	float b = cos(p.x*.91-p.y*.72-t*.57) + .68*sin(p.y*1.63+t);
	float d = min(abs(a),abs(b)*1.32);
	float width = clamp(fwidth(d),.02,.46);
	float line = 1.-smoothstep(.014,.095+width,d);
	float light = (line*.77+.23*(1.-smoothstep(.02,.40,d))) * (.5+.5*cos(p.x*.61+p.y*.36+t));
	ALBEDO = vec3(.40,.89,1.)*strength;
	ALPHA = light*up*up*(1.-smoothstep(.12,.5,width));
}
