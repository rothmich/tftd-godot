// Compact two-deck cloud volume for the strategic globe.
//
// The source cloud mosaic supplies geographic weather coverage. Each deck is
// integrated through a bounded spherical shell above the highest terrain, so
// mountain peaks cannot poke through the cloud base. The fixed sample counts
// cap fragment cost and keep motion stable; textureGrad reuses the globe's
// antimeridian-corrected screen footprint to avoid crawling at 4K.

float orbit_cloud_coverage(vec3 p, float drift_u, vec2 dx, vec2 dy,
		float threshold, float softness, float detail_scale, vec2 detail_offset,
		float detail_amount) {
	vec3 direction = normalize(p);
	vec2 cloud_uv = atlas(direction);
	cloud_uv.x -= drift_u;
	cloud_uv.y = clamp(cloud_uv.y, .00013, .99987);
	float broad = textureGrad(clouds_tex, cloud_uv, dx, dy).r;
	vec2 detail_uv = cloud_uv * detail_scale + detail_offset;
	float detail = gust(detail_uv);
	return smoothstep(threshold - softness, threshold + softness,
		broad + (detail - .5) * detail_amount);
}

float orbit_cloud_hash3(vec3 p) {
	vec3 q = fract(p * vec3(.1031, .1030, .0973));
	q += dot(q, q.yxz + 33.33);
	return fract((q.x + q.y) * q.z);
}

// Trilinear value noise gives each sample a real 3D position-dependent shape
// term. Its vertical coordinate spans several cells through either deck.
float orbit_cloud_noise3(vec3 p) {
	vec3 cell = floor(p);
	vec3 f = fract(p);
	f = f * f * (3. - 2. * f);
	float x00 = mix(orbit_cloud_hash3(cell), orbit_cloud_hash3(cell + vec3(1., 0., 0.)), f.x);
	float x10 = mix(orbit_cloud_hash3(cell + vec3(0., 1., 0.)), orbit_cloud_hash3(cell + vec3(1., 1., 0.)), f.x);
	float x01 = mix(orbit_cloud_hash3(cell + vec3(0., 0., 1.)), orbit_cloud_hash3(cell + vec3(1., 0., 1.)), f.x);
	float x11 = mix(orbit_cloud_hash3(cell + vec3(0., 1., 1.)), orbit_cloud_hash3(cell + vec3(1., 1., 1.)), f.x);
	return mix(mix(x00, x10, f.y), mix(x01, x11, f.y), f.z);
}

// Accumulate a uniform, bounded midpoint march through one spherical deck.
// p is the actual terrain point; eye points from the surface toward the eye.
// The caller chooses deck radii and sample count, keeping all ray math local.
void orbit_cloud_deck(vec3 p, vec3 eye, vec3 sun, vec2 dx, vec2 dy,
		float camera_range, float drift_u, float radius_bottom, float radius_top,
		float threshold, float softness, float detail_scale, vec2 detail_offset,
		float detail_amount, float extinction, int sample_count,
		inout float transmittance, inout vec3 radiance) {
	float r2 = dot(p, p);
	float b = dot(p, eye);
	float inner_disc = max(0., b * b + radius_bottom * radius_bottom - r2);
	float outer_disc = max(0., b * b + radius_top * radius_top - r2);
	float t0 = max(0., -b + sqrt(inner_disc));
	float t1 = max(t0, -b + sqrt(outer_disc));
	// The ray ends at the camera. This matters at grazing views, where an
	// infinite ray would otherwise integrate clouds behind the viewer.
	t1 = min(t1, camera_range);
	float segment = (t1 - t0) / float(sample_count);
	if (segment <= 1e-6) return;

	vec2 projected = atlas(normalize(p + eye * t1))-atlas(normalize(p + eye * t0));
	projected.x -= round(projected.x);
	// Integrate along each sample footprint, including oblique views. With
	// point samples, a small cloud repeats once for each step of the march.
	vec2 slice = projected/float(sample_count);
	vec2 span = dot(slice,slice)>dot(dy,dy) ? slice : dy;
	float optical_depth = 0.;
	for (int i = 0; i < sample_count; i++) {
		// Camera-to-surface order is far-to-near in t, which is the correct
		// front-to-back order for this eye-directed ray.
		float t = t1 - (float(i) + .5) * segment;
		vec3 sample_pos = p + eye * t;
		float radius = length(sample_pos);
		float altitude = (radius - radius_bottom) / max(radius_top - radius_bottom, 1e-5);
		// Smooth cloud base and top; keep a broad, billowy middle volume.
		float vertical = smoothstep(0., .18, altitude) * (1. - smoothstep(.73, 1., altitude));
		float coverage = orbit_cloud_coverage(sample_pos, drift_u, dx, span,
			threshold, softness, detail_scale, detail_offset, detail_amount);
		if (coverage<.002) continue;
		vec3 wind_offset = vec3(cos(swell),sin(swell),sin(TAU*drift_u));
		float shape = orbit_cloud_noise3(sample_pos * 982. + wind_offset*2.5);
		float density = coverage * vertical * smoothstep(.15, .86, shape + .24);
		float step_tau = min(1.8, density * segment * extinction);
		float step_alpha = 1. - exp(-step_tau);
		float cloud_n_dot_sun = dot(normalize(sample_pos), sun);
		float phase = .48 + .52 * pow(max(dot(eye, sun), 0.), 5.);
		float direct = smoothstep(-.12, .12, cloud_n_dot_sun);
		vec3 cool = vec3(.84, .905, 1.);
		vec3 warm = vec3(1.0, .80, .65);
		float sunset = (1. - smoothstep(.025, .34, dot(normalize(p), sun)))
			* smoothstep(-.08, .17, cloud_n_dot_sun);
		vec3 tint = mix(cool, warm, sunset * .76);
		float silver = (.003 + direct*(.23+.88*sqrt(max(0.,cloud_n_dot_sun)))) * (.76+.40*phase);
		float daylight_depth = (1.-altitude)*.56 + min(1.,optical_depth)*.24;
		silver *= (1.06-daylight_depth*.51)*(.89+.21*shape);
		optical_depth += step_tau;
		vec3 lit_cloud = tint * silver;
		// Front-to-back compositing prevents distant samples leaking through a
		// dense foreground bank and naturally combines the two separate decks.
		radiance += transmittance * step_alpha * lit_cloud;
		transmittance *= 1. - step_alpha;
	}
}

// Returns the final cloud-lit surface. The low deck projects a soft shadow
// onto terrain; both decks add in-scattered light and attenuate the surface.
// Shells begin above max positive terrain displacement (~1.012 world units).
vec3 orbit_volumetric_clouds(vec3 n, vec3 ground_point, vec3 eye, vec3 sun,
		float camera_range, vec2 dx, vec2 dy, vec3 surface) {
	vec3 p = ground_point;
	float transmittance = 1.;
	vec3 cloud_radiance = vec3(0.);
	float upper_drift = drift + .005 * sin(drift * TAU * 4.) + .0017 * sin(swell);
	// Lower, denser maritime deck and a thinner, higher ice-cloud deck.
	// 1.0124 clears the renderer's maximum continental vertex displacement.
	orbit_cloud_deck(p, eye, sun, dx, dy, camera_range, upper_drift,
		1.017, 1.0188, .56, .18, 1190., vec2(-4.2, 9.3), .16, 355., 3,
		transmittance, cloud_radiance);
	orbit_cloud_deck(p, eye, sun, dx, dy, camera_range, drift,
		1.0124, 1.0152, .385, .215, 2370., vec2(7.1, -3.), .21, 595., 6,
		transmittance, cloud_radiance);

	// One analytic solar projection gives a stable, soft terrain shadow without
	// tracing a second full volume toward the light.
	float b = dot(p, sun);
	float disc = max(0., b * b + 1.0138 * 1.0138 - dot(p, p));
	float sun_t = max(0., -b + sqrt(disc));
	vec3 shadow_pos = p + sun * sun_t;
	vec2 shadow_uv = atlas(normalize(shadow_pos));
	shadow_uv.x -= drift;
	shadow_uv.y = clamp(shadow_uv.y, .00013, .99987);
	float shadow_coverage = textureGrad(clouds_tex, shadow_uv, dx, dy).r;
	float projected_shadow = smoothstep(.24, .71, shadow_coverage);
	float shadow_strength = projected_shadow * smoothstep(-.10, .18, dot(n, sun)) * .29;
	vec3 composite = surface * (1. - shadow_strength) * transmittance + cloud_radiance;
	// Ease attenuation for close inspections, especially the city lights.
	float amount = mix(.23,1.,smoothstep(.075,.39,camera_range));
	return mix(surface,composite,amount);
}
