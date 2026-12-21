vec3 react_limb(vec3 point, vec3 rest, vec3 pivot, vec4 limb_response) {
	if (limb_response.w > 0.0) {
		// Triscene. Keep the feet on the deck and flex front and hind joints
		// in opposite directions as the shoulders and hips descend.
		float h = smoothstep(0.24, 1.32, rest.y);
		float flex = limb_response.w * 4.0 * h * (1.0-h);
		point.y += limb_response.w * (1.0-h);
		point.xz += flex * vec2(0.37 * sign(pivot.x), -0.71 * sign(pivot.z));
	} else if (limb_response.z > 0.0) {
		float tip = smoothstep(0.08, 1.05, length(point.yz));
		float tuck = limb_response.z * tip;
		point.x -= rest.x * tuck;
		point.y += 0.27 * tuck;
		point.z += limb_response.y * tip;
	} else if (any(notEqual(limb_response.xy, vec2(0.0)))) {
		float tip = smoothstep(0.03, 1.05, -point.y);
		point.xz += limb_response.xy * tip;
	}
	return point;
}
