extends RefCounted
## Points on the globe and the ways between them. A point is latitude and longitude in degrees (north and east
## positive). On the globe of radius 1 a point is the vector (cos lat sin lon, sin lat, cos lat cos lon): longitude 0
## faces +Z, east turns toward +X, the north pole is +Y. Distances are in nautical miles on the Earth's sphere, as the
## game's speeds are in knots.

const EARTH_NM := 3440.065 # the Earth's radius in nautical miles

static func to_vector(lat: float, lon: float) -> Vector3:
	var la := deg_to_rad(lat)
	var lo := deg_to_rad(lon)
	return Vector3(cos(la) * sin(lo), sin(la), cos(la) * cos(lo))

static func to_lat_lon(v: Vector3) -> Vector2: # (lat, lon), lon 0..360
	var n := v.normalized()
	return Vector2(rad_to_deg(asin(clampf(n.y, -1.0, 1.0))), fposmod(rad_to_deg(atan2(n.x, n.z)), 360.0))

## The angle between two points, in radians.
static func angle(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
	return to_vector(lat1, lon1).angle_to(to_vector(lat2, lon2))

static func distance_nm(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
	return angle(lat1, lon1, lat2, lon2) * EARTH_NM

## The point `nm` nautical miles from the first toward the second along the great circle between them; the second
## itself if it is nearer than that.
static func move_toward(lat1: float, lon1: float, lat2: float, lon2: float, nm: float) -> Vector2:
	var a := to_vector(lat1, lon1)
	var b := to_vector(lat2, lon2)
	var whole := a.angle_to(b)
	var step := nm / EARTH_NM
	if whole <= 1e-9 or step >= whole:
		return Vector2(lat2, fposmod(lon2, 360.0))
	return to_lat_lon(a.slerp(b, step / whole))

## Where the sun stands overhead at a moment (UTC seconds of the day, day of the year 0..365): (lat, lon).
static func subsolar(seconds_of_day: float, day_of_year: int) -> Vector2:
	var lon := fposmod(180.0 - seconds_of_day / 240.0, 360.0) # noon at Greenwich: the sun over longitude 0
	var lat := 23.44 * sin(TAU * (284.0 + day_of_year) / 365.0)
	return Vector2(lat, lon)

## The local hour (0..23) at a longitude when it is `utc_hour` at Greenwich.
static func local_hour(utc_hour: float, lon: float) -> int:
	var l := lon if lon <= 180.0 else lon - 360.0
	return int(floor(fposmod(utc_hour + l / 15.0, 24.0)))
