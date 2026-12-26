// AllFours reuses the unskinned hand_cut channel. Each near/far pair
// shares joint angles, while different Triscenes keep independent phases.
vec4 tri_pitch(float a) {
	return vec4(sin(a*.5), 0., 0., cos(a*.5));
}

void triscene_pose(inout vec3 pos, inout vec3 norm, vec3 rest, vec3 pivot, vec4 pose) {
	if (pose.w < -1.5) {
		float head = smoothstep(.88, 1.26, -rest.z);
		float tail = smoothstep(.9, 2.05, rest.z);
		float yaw = pose.x * head + pose.z * tail;
		vec4 sweep = vec4(0., sin(.5*yaw), 0., cos(.5*yaw));
		vec4 nod = tri_pitch(pose.y * head);
		vec3 axis = vec3(0., 1.4, rest.z < 0. ? -.92 : .91);
		pos = axis - pivot + turn_by(sweep, turn_by(nod, rest-axis));
		norm = turn_by(sweep, turn_by(nod, norm));
	} else {
		// World (+Z behind the animal) coordinates in the rest sculpt.
		bool fore = pivot.z < 0.;
		vec3 mid = fore ? vec3(.715,.76,-.31) : vec3(.75,.88,.14);
		vec3 end = fore ? vec3(.63,.25,-.74) : vec3(.68,.34,.76);
		mid.x *= sign(pivot.x);
		end.x *= sign(pivot.x);
		float lo = 1. - smoothstep(mid.y-.14,mid.y+.14,rest.y);
		float pad = 1. - smoothstep(end.y-.083,end.y+.083,rest.y);
		vec4 upper = tri_pitch(pose.x);
		vec4 lower = tri_pitch(pose.y);
		vec4 foot = tri_pitch(pose.z);
		vec3 joint = turn_by(upper,mid-pivot);
		vec3 ankle = joint + turn_by(lower,end-mid);
		pos = mix(turn_by(upper,pos), joint+turn_by(lower,rest-mid),lo);
		pos = mix(pos,ankle+turn_by(foot,rest-end),pad);
		norm = normalize(mix(mix(turn_by(upper,norm),turn_by(lower,norm),lo),turn_by(foot,norm),pad));
	}
}
