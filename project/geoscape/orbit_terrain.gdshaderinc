// Georeferenced ETOPO tiles in a bounded texture array. Each slice contains
// 1800 x 1800 elevation samples plus 28 samples on each side for mip filtering.
uniform highp sampler2DArray planet_dem : filter_linear_mipmap, repeat_disable;
uniform sampler2D planet_index : filter_nearest, repeat_disable;
uniform float planet_mix = 0.;
const vec2 GRID_RES = vec2(48.,24.);
const vec2 DEM_RES = vec2(86400.,43200.);
const float PAGE_RES = 1856.;

float adjacent_weight(vec2 cell) {
	vec2 uv = (cell+.5)/GRID_RES;
	uv.x = fract(uv.x);
	return textureLod(planet_index,uv,0.).g;
}

// xyz address the slice. w fades the outside edges of the resident area.
vec4 planet_page(vec2 uv) {
	vec2 a = vec2(fract(uv.x),uv.y) * GRID_RES;
	vec2 cell = floor(a);
	vec2 f = fract(a);
	vec2 entry = textureLod(planet_index,(cell+.5)/GRID_RES,0.).rg;
	float w = entry.g;
	if (w>0.) {
		vec2 edge = min(f,1.-f);
		vec2 other = sign(f-.5);
		if (edge.x < .085) w = mix(min(w,adjacent_weight(cell+vec2(other.x,0.))),w,smoothstep(.0,.085,edge.x));
		if (edge.y < .085) w = mix(min(w,adjacent_weight(cell+vec2(0.,other.y))),w,smoothstep(.0,.085,edge.y));
	}
	return vec4((f*1800.+28.)/PAGE_RES,round(entry.r*255.)-1.,w*planet_mix);
}
float height_code(float metres) {
	return metres * (metres<0. ? 128./11000. : 127./9000.);
}
float planet_vertex(vec2 uv, float fallback, float density) {
	vec4 page = planet_page(uv);
	if (page.w<=.0) return fallback;
	float mip = clamp(log2(42.1875*density)-.4,0.,4.);
	return mix(fallback,128.+height_code(textureLod(planet_dem,page.xyz,mip).r),page.w);
}
float sample_metres(vec3 p, vec2 offset, float mip) {
	return textureLod(planet_dem,vec3(p.xy+offset/PAGE_RES,p.z),mip).r;
}

// Derive gradients from the same metre field used for the actual mesh. Scale
// east-west spacing by latitude to preserve slope at high latitudes.
void planet_relief(vec2 uv, vec2 dx, vec2 dy, float cos_lat, inout float h, inout vec3 data) {
	vec4 page = planet_page(uv);
	if (page.w<=0.) return;
	float reach = max(length(dx*DEM_RES),length(dy*DEM_RES));
	float weight = page.w*(1.-smoothstep(8.,23.,reach));
	if (weight<=0.) return;
	float lod = clamp(log2(max(1.,reach))-.45,0.,3.8);
	float step_px = exp2(lod);
	float z = sample_metres(page.xyz,vec2(0.),lod);
	vec2 span = vec2(step_px,0.);
	vec2 gradient = vec2((sample_metres(page.xyz,-span,lod)-sample_metres(page.xyz,span,lod))/max(cos_lat,.045),
		sample_metres(page.xyz,span.yx,lod)-sample_metres(page.xyz,-span.yx,lod))/(926.6*step_px);
	float wide = sample_metres(page.xyz,vec2(0.),min(4.3,lod+2.1));
	float slope_gain = mix(13.,7.,smoothstep(-50.,200.,z));
	vec3 slope = normalize(vec3(gradient*slope_gain,1.));
	data.rg = mix(data.rg,.5+.5*slope.xy,weight);
	h = mix(h,height_code(z),weight);
	// Resolve shorelines at the survey grid. Keep isolated inland depressions
	// dry by testing the connected-ocean mask over a wider footprint.
	float connected = max(data.b,textureLod(relief_tex,uv,5.1).b);
	float threshold = clamp(abs(z-wide)*.018,1.35,4.);
	float ocean = (1.-smoothstep(-threshold,threshold,z))*smoothstep(.001,.04,connected);
	data.b = mix(data.b,ocean,weight);
}
