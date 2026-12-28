shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;

uniform sampler2D day_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D lights_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D height_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D relief_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D clouds_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D world_map : filter_linear, repeat_enable;
uniform vec3 sun_dir = vec3(0.,0.,1.);
uniform float drift;
uniform float swell;
uniform int layer;
uniform sampler2D region_height : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D region_slope : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 focus_dir = vec3(0.,0.,1.);
uniform float density_scale = 1.0;
uniform float region_blend = 0.0;
varying vec3 position_os;
#include "res://geoscape/orbit_terrain.gdshaderinc"

vec2 atlas(vec3 n) {
	return vec2(.5 + atan(n.x, n.z + 1e-9)/TAU, clamp(.5 - asin(clamp(n.y,-1.,1.))/PI,.00013,.99987));
}

// The four survey areas occupy equal 15-degree squares. Fade inside every
// boundary, leaving a guard band for the highest mip footprints.
vec3 survey(vec2 uv) {
	vec2 d = vec2((uv.x-.5)*360.,(.5-uv.y)*180.);
	vec2 origin;
	vec2 quadrant;
	if (d.x >= 135.) {
		origin = vec2(135.,15.); quadrant = vec2(0.);
	} else if (d.x >= 75.) {
		origin = vec2(75.,30.); quadrant = vec2(1.,0.);
	} else if (d.x >= -45.) {
		origin = vec2(-45.,30.); quadrant = vec2(0.,1.);
	} else {
		origin = vec2(-75.,30.); quadrant = vec2(1.);
	}
	vec2 st = (d-origin)*vec2(1.,-1.)/15.;
	vec2 edge = min(st,1.-st);
	return vec3((quadrant+st)*.5, region_blend*smoothstep(.002,.045,min(edge.x,edge.y)));
}

void vertex() {
	vec3 n = normalize(VERTEX);
	// Stereographic dilation packs more vertices near the current point of
	// interest. The opposite hemisphere absorbs the change in triangle size.
	float c = dot(n,focus_dir);
	float k = density_scale;
	float near_term = 1.+c;
	float far_term = k*k*(1.-c);
	n = normalize((near_term-far_term)*focus_dir+2.*k*(n-c*focus_dir));
	vec2 uv = atlas(n);
	float lod = max(0.,1.28+log2(k));
	float h = textureLod(height_tex,uv,lod).r;
	if (region_blend>0. && layer!=2) {
		vec3 tile = survey(uv);
		if (tile.z>.0) h = mix(h,textureLod(region_height,tile.xy,2.42).r,tile.z);
	}
	h *= 255.;
	if (planet_mix>0. && layer!=2) h = planet_vertex(uv,h,k);
	h -= 128.;
	float rise = max(0.,h)*.000094;
	if (layer == 1) rise += min(0.,h)*.000155;
	if (layer == 2) rise = 0.;
	VERTEX = n * (1. + rise);
	position_os = VERTEX;
}

vec3 trench(float depth) {
	// Shelves, slopes, mid-ocean ridges, abyssal plains and trenches.
	vec3 c = mix(vec3(.113,.48,.48), vec3(.034,.285,.35), smoothstep(0.,620.,depth));
	c = mix(c,vec3(.022,.167,.273),smoothstep(600.,2600.,depth));
	c = mix(c,vec3(.009,.051,.137),smoothstep(2400.,4800.,depth));
	c = mix(c,vec3(.004,.011,.050),smoothstep(4600.,6300.,depth));
	return mix(c,vec3(.001,.002,.009),smoothstep(6200.,8200.,depth));
}

// A short height-field horizon test. Sample in metres along the lighting
// direction at several scales so the lee side of a peak casts a short shadow.
float terrain_shadow(vec2 uv, float h, vec2 ray, float lod, float falloff) {
	float horizon = .0;
	for (int i = 0; i < 4; i++) {
		float step_size = exp2(float(i)) * 1.38;
		float s = textureLod(height_tex,uv+ray*step_size,max(.0,lod+float(i)*.48)).r*255.-128.;
		horizon = max(horizon,(s-h-.55) / step_size);
	}
	return 1.-smoothstep(falloff,falloff+5.3,horizon)*.46;
}

float hash(vec2 p) {
	vec3 q = fract(p.xyx * vec3(.1031,.11369,.13787));
	q += dot(q,q.yzx + 19.19);
	return fract((q.x+q.y)*q.z);
}

float gust(vec2 p) {
	vec2 f = fract(p);
	vec2 i = floor(p);
	f = f*f*(3.-2.*f);
	return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1)),f.x),f.y);
}

float water_field(vec2 p) {
	return .49*gust(p)+.32*gust(p*2.03+vec2(7.4,2.1))
		+.19*gust(p*3.87-vec2(3.2,6.7));
}

#include "res://geoscape/orbit_clouds.gdshaderinc"

void fragment() {
	vec3 n = normalize(position_os);
	vec3 eye = normalize(CAMERA_POSITION_WORLD - position_os);
	vec3 sun = normalize(sun_dir);
	vec2 uv = atlas(n);
	vec2 dx = dFdx(uv), dy = dFdy(uv);
	// Keep the antimeridian from selecting a hemisphere-wide mip.
	dx.x -= round(dx.x);
	dy.x -= round(dy.x);
	vec3 east = normalize(vec3(n.z,0.,-n.x) + vec3(1e-7,0.,0.));
	vec3 north = cross(n,east);
	// Preserve fine rock faces when the globe is minified. The lower-frequency
	// layer separates individual ridges from the broader continental slope.
	vec3 data = textureGrad(relief_tex,uv,dx*.73,dy*.73).rgb;
	float h = textureGrad(height_tex,uv,dx,dy).r * 255. - 128.;
	if (region_blend > .0 && layer!=2) {
		vec3 tile = survey(uv);
		if (tile.z > .0) {
			vec2 du = dx * vec2(12.,6.);
			vec2 dv = dy * vec2(12.,6.);
			float low_pass = 1.-smoothstep(.0017,.007,max(length(du),length(dv)));
			float w = tile.z * low_pass;
			vec2 rock_slope = textureGrad(region_slope,tile.xy,du*.92,dv*.92).rg;
			float survey_h = textureGrad(region_height,tile.xy,du,dv).r*255.-128.;
			data.rg = mix(data.rg,rock_slope,w);
			h = mix(h,survey_h,w);
			// A negative inland depression must not become an ocean.
			if (data.b>.12 || h>.0) data.b = mix(data.b,1.-smoothstep(-.9,.1,survey_h),w);
		}
	}
	if (planet_mix>0. && layer!=2) planet_relief(uv,dx,dy,length(n.xz),h,data);
	float depth = max(-h,0.) * 85.9375;
	vec2 slope = data.rg * 2. - 1.;
	float sea = smoothstep(.22,.78,data.b);
	vec3 bed = normalize(n * sqrt(max(.02,1.-dot(slope,slope))) + east * slope.x + north * slope.y);
	vec3 photo = textureGrad(day_tex,uv,dx*.78,dy*.78).rgb;
	float footprint = max(length(dx),length(dy));
	float broad_lod = max(1.6, log2(max(1.,footprint*8192.))+1.3);
	vec3 surround = textureLod(day_tex,uv,broad_lod+1.).rgb;
	photo = max(photo + clamp((photo - surround)*.30,vec3(-.048),vec3(.068)),vec3(.0));
	float broad_h = textureLod(height_tex,uv,broad_lod).r*255. - 128.;
	float relief = clamp((h-broad_h)*.039,-.32,.26);
	float occlusion = 1.+min(relief,.0)*.87;
	float mu = dot(n,sun);
	float cos_v = clamp(dot(n,eye),0.,1.);
	float rim = 1. - cos_v;
	float daylight = smoothstep(-.095,.18,mu);
	float twilight = exp(-abs(mu)*17.);
	float shade = clamp(1. + (dot(bed,sun) - mu)*1.20,.20,1.68);
	vec3 land = photo * vec3(1.10,1.06,1.02) * shade * (1.+relief*.65);
	vec3 surface;
	vec2 pixel = vec2(1./(8192.*max(.13,length(n.xz))),1./4096.);
	float shadow_lod = max(broad_lod-1.75,0.);
	if (layer == 0) {
		// The colour base provides the ocean palette. ETOPO supplies genuine
		// coast shelves, which feather into dark water with distance.
		float shelf_break = smoothstep(0.,1800.,depth);
		float abyss = smoothstep(1800.,5600.,depth);
		vec3 sea_color = mix(vec3(.009,.073,.103),vec3(.003,.026,.071),shelf_break);
		sea_color = mix(sea_color,vec3(.0018,.009,.034),abyss);
		sea_color += vec3(.005,.061,.073)*(1.-smoothstep(80.,650.,depth));
		sea_color += min(photo,vec3(.11,.23,.28))*.25;
		// The shallow shelf is visible through sunlit water. Keep the bright
		// strip narrow, and let the actual DEM determine inlets and beaches.
		float coast = 1.-smoothstep(0.,68.,depth);
		float lagoon = 1.-smoothstep(0.,24.,depth);
		sea_color += coast*vec3(.004,.104,.110)+lagoon*vec3(.018,.058,.034);
		sea_color *= 1.+.20*relief;
		float ice = smoothstep(.36,.60,photo.b)*smoothstep(.68,.86,abs(n.y));
		sea_color=mix(sea_color,photo,ice);

		// Local wind cells are filtered against the actual screen footprint.
		// This avoids sparkle crawling on a rotating, highly minified sphere.
		float wind_clock=swell;
		vec2 wind_dir=vec2(cos(wind_clock),sin(wind_clock));
		vec2 wind_uv=uv*vec2(1280.,640.)+wind_dir*4.3;
		// Fade frequencies at their Nyquist limit instead of rescaling the
		// texture coordinates as the camera moves. Wind stays on the surface.
		float wind_px=max(length(dx*vec2(1280.,640.)),length(dy*vec2(1280.,640.)));
		float coarse=1.-smoothstep(.34,1.04,wind_px);
		float fine=1.-smoothstep(.065,.34,wind_px);
		float lo=gust(wind_uv);
		float hi=water_field(wind_uv*2.+vec2(11.7,4.6));
		float ripples=.5+.55*(lo-.5)*coarse+.45*(hi-.5)*fine;
		float sx=gust(wind_uv+vec2(.34,0.))-gust(wind_uv-vec2(.34,0.));
		float sy=gust(wind_uv+vec2(0.,.34))-gust(wind_uv-vec2(0.,.34));
		vec2 offset=vec2(sx,sy)*coarse + fine*vec2(hi-.5,water_field(wind_uv.yx*2.)-.5);
		vec3 water_n=normalize(n+(east*offset.x+north*offset.y)*.094);
		vec3 half_vector=normalize(eye+sun+vec3(1e-7));
		float nh=max(0.,dot(water_n,half_vector));
		float fresnel=.022+.978*pow(1.-cos_v,5.);
		float lobe=.12*pow(nh,35.)+.39*pow(nh,140.)+.87*pow(nh,610.);
		float sparkles=max(0.,.54+.92*(ripples-.5));
		float shine=lobe*sparkles*min(2.8,27.*fresnel)*smoothstep(-.02,.32,mu)*(1.-ice);
		sea_color+=vec3(.91,.83,.69)*shine;
		sea_color+=vec3(.028,.067,.105)*pow(rim,2.4);
		if(h>.5 && mu>-.085) {
			vec2 ray=vec2(dot(sun,east),-dot(sun,north));
			float shadow=terrain_shadow(uv,h,pixel*normalize(ray+vec2(1e-6)),shadow_lod,1.+mu*6.);
			land*=shadow;
		}
		// Shore-colour transitions are narrower than the optical imagery.
		// Ease the dark water baked into mixed coastal pixels toward dry sand.
		float close_view = 1.-smoothstep(.10,.52,density_scale);
		float sand = (1.-smoothstep(.0,.18,abs(h)))*smoothstep(.001,.35,textureLod(relief_tex,uv,4.).b);
		// A small island can be entirely blue in the coarse colour composite.
		// Reconstruct only those dry pixels with local rock and vegetation.
		float optical_sea = smoothstep(.003,.022,photo.b-photo.r)*(1.-smoothstep(.025,.104,photo.r));
		float mismatch = max(optical_sea,1.-smoothstep(.006,.028,max(photo.g,photo.r)));
		float scrub = water_field(uv*vec2(9100.,4550.));
		vec3 dry = mix(vec3(.044,.076,.029),vec3(.27,.231,.128),smoothstep(.31,.77,scrub));
		land = mix(land,dry*shade,close_view*mismatch*(1.-smoothstep(.12,2.1,h)));
		land = mix(land,max(land,vec3(.28,.245,.159)),sand*close_view*.26);
		sea_color += vec3(.015,.065,.067)*(1.-smoothstep(.0,13.,depth))*(.35+.65*scrub);
		vec3 rock=mix(land,sea_color,sea);

		float city=textureGrad(lights_tex,uv,dx,dy).r;
		float city_bloom=textureLod(lights_tex,uv,2.8).r;
		vec3 sodium=mix(vec3(1.,.30,.052),vec3(1.,.70,.31),city*city);
		vec3 lights=sodium*(city*(.68+1.15*city)+city_bloom*.18);
		// The satellite lights establish the footprint. Stylized block and
		// road detail breaks up saturated cores on very close approaches.
		vec2 km = uv*vec2(40030.,20015.);
		vec2 fp = max(abs(dx),abs(dy))*vec2(40030.,20015.);
		float near_city = (1.-smoothstep(.42,2.3,max(fp.x,fp.y)))*close_view;
		vec2 district = km + vec2(gust(km*.12),gust(km*.086))*.93;
		vec2 grid = mat2(vec2(.9063,.4226),vec2(-.4226,.9063))*district;
		vec2 block = grid*vec2(.95,1.44);
		float variation = hash(floor(block));
		float sector = gust(grid*.57);
		vec2 kerb = abs(fract(block)-.5);
		float road = 1.-smoothstep(.035,.104+min(.24,max(fp.x,fp.y)*.65),min(kerb.x,kerb.y));
		float lamp = smoothstep(.53,.96,variation);
		float built = smoothstep(.09,.96,city)*(1.-sea);
		float intensity = .008+.027*variation+.24*road*(.55+.45*variation)+.29*lamp*lamp;
		intensity *= .33+1.16*smoothstep(.23,.79,sector);
		vec3 street_light = mix(vec3(1.,.39,.095),vec3(1.,.82,.61),lamp*.73);
		lights = mix(lights,street_light*intensity*(city*.42+.58*city*city)*(1.-sea)+sodium*city_bloom*.015,near_city);
		rock = mix(rock,vec3(.15,.153,.15)*(.56+.61*variation+.27*road),near_city*built*.44);
		float daylight_edge=smoothstep(-.095,.18,mu);

		vec3 warm_direct=mix(vec3(1.,.58,.34),vec3(.99,.99,1.),smoothstep(-.04,.31,mu));
		float sunlit=pow(max(0.,mu),.52);

		vec3 day_surface=rock*(.18+sunlit*.96)*warm_direct;
		vec3 night=vec3(.00048,.0010,.0032)+rock*vec3(.020,.028,.052);
		vec3 surface_daynight=mix(night,day_surface,daylight_edge);
		surface_daynight+=lights*(1.-smoothstep(-.20,.055,mu));
		surface=orbit_volumetric_clouds(n,position_os,eye,sun,length(CAMERA_POSITION_WORLD-position_os),dx,dy,surface_daynight);
		// Atmospheric absorption and the blue/warm limb retain the photographic
		// edge while city lights and clouds remain readable at night.
		float haze=.032+.066*rim+.71*pow(rim,4.7);
		surface*=1.-haze*.59;
		surface+=haze*mix(vec3(.009,.017,.046),vec3(.16,.39,.83),smoothstep(-.22,.41,mu));
		surface+=vec3(.092,.029,.008)*twilight*(.20+rim*rim);
	} else {
		// A stable cartographic key light keeps escarpments visible after dusk.
		float key = clamp(.98 + 1.86 * dot(bed,normalize(north-east)) - .52*(1.-dot(bed,n)),.16,1.94);
		key *= occlusion * (1.+.80*relief);
		key *= terrain_shadow(uv,h,-pixel*.707,shadow_lod,1.55);
		vec3 shelf = trench(depth) * key;
		vec3 ground = mix(photo,vec3(.155,.208,.176),.13) * (.23+.77*key);
		surface = mix(ground,shelf,sea) * (.72 + .28 * daylight);
		if (layer == 2) {
			vec2 guv = vec2(uv.x-.5,uv.y);
			float mask = textureLod(world_map,guv,0.).a;
			vec2 t = vec2(.00032,.00064);
			float edge = abs(mask-textureLod(world_map,guv+t,0.).a) + abs(mask-textureLod(world_map,guv-t,0.).a)
				+ abs(mask-textureLod(world_map,guv+vec2(t.x,-t.y),0.).a) + abs(mask-textureLod(world_map,guv+vec2(-t.x,t.y),0.).a);
			vec2 graticule = uv * vec2(36.,18.);
			vec2 grid = abs(fract(graticule-.5)-.5) / max((abs(dx)+abs(dy))*vec2(36.,18.),vec2(.0001));
			float lines = 1.-smoothstep(.12,.86,min(grid.x,grid.y));
			surface = mix(vec3(.091,.095,.094) + ground*.44,
				mix(vec3(.007,.063,.112),shelf,.43),mask);
			surface += vec3(.020,.054,.077) * lines + vec3(.16,.48,.40)*clamp(edge,0.,1.);
		}
		surface += vec3(.04,.115,.20)*pow(rim,4.);
	}
	ALBEDO = max(surface,vec3(0.));
}
