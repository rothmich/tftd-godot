extends RefCounted
## The game's clock and calendar. Time is kept as whole seconds since midnight, 1 January 2040, the year the game
## begins in; a new game starts at noon on that day. The Geoscape moves it on in ticks, as the game does: each tick
## of the timer adds the chosen speed's step, so "5 Secs" moves five seconds a tick and "1 Day" a day.

const START_YEAR := 2040
const START_SECONDS := 12 * 3600 # noon on the first day
const TICK := 0.08 # real seconds between ticks
## The game's six speeds: their names on the buttons and the game seconds each tick moves on.
const SPEEDS := [["5 Secs", 5], ["1 Min", 60], ["5 Mins", 300], ["30 Mins", 1800], ["1 Hour", 3600], ["1 Day", 86400]]
const MONTHS := ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
	"November", "December"]
const WEEKDAYS := ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"] # 1 Jan 2040 was a Sunday

var seconds := START_SECONDS
var speed := 0 # index into SPEEDS
var paused := false
var _carry := 0.0

## Moves the clock on by the real time passed; returns the game seconds it moved (0 while paused).
func advance(real_delta: float) -> int:
	if paused:
		return 0
	_carry += real_delta
	var moved := 0
	while _carry >= TICK:
		_carry -= TICK
		moved += SPEEDS[speed][1]
	seconds += moved
	return moved

## The ticks owed for the real time passed, without moving the clock (0 while paused): the Geoscape moves the clock
## itself, a piece at a time, so that it can stop at the moment something happens.
func ticks(real_delta: float) -> int:
	if paused:
		return 0
	_carry += real_delta
	var n := int(_carry / TICK)
	_carry -= n * TICK
	return n

## Forgets the time owed: the clock stopped for news, and the rest of the frame's ticks are not to be made up.
func drop() -> void:
	_carry = 0.0

static func is_leap(year: int) -> bool:
	return (year % 4 == 0 and year % 100 != 0) or year % 400 == 0

static func days_in_month(year: int, month: int) -> int: # month 1..12
	const DAYS := [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
	return 29 if month == 2 and is_leap(year) else DAYS[month - 1]

## The date and time of a moment: year, month (1..12), day (1..31), hour, minute, second, weekday (0 Sunday) and
## the day of the year (0..365).
static func calendar(at_seconds: int) -> Dictionary:
	var days := at_seconds / 86400
	var rest := at_seconds % 86400
	var weekday := days % 7
	var year := START_YEAR
	while days >= (366 if is_leap(year) else 365):
		days -= 366 if is_leap(year) else 365
		year += 1
	var day_of_year := days
	var month := 1
	while days >= days_in_month(year, month):
		days -= days_in_month(year, month)
		month += 1
	return {"year": year, "month": month, "day": days + 1, "hour": rest / 3600, "minute": (rest / 60) % 60,
		"second": rest % 60, "weekday": weekday, "day_of_year": day_of_year}

func now() -> Dictionary:
	return calendar(seconds)

func text() -> String:
	var c := now()
	return "%02d:%02d:%02d  %s %d %s %d" % [c.hour, c.minute, c.second, WEEKDAYS[c.weekday].left(3), c.day,
		MONTHS[c.month - 1].left(3), c.year]
