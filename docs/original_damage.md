# How the original registers damage and fatal wounds

Notes on the behaviour of the original game's tactical engine, worked out from the player's own decompile (kept
outside this project) and used as the rules to follow. No code is taken from it. "Confirmed" means read from the
code; "public" means only known from UFOpaedia/OpenXcom.

## The damage roll (confirmed)
- Damage is power/2 + random(0..power): 50 to 150 % for every damage type, bullets included. (UFO: Enemy Unknown has
  0 to 200 % for bullets; this game does not.)
- Then a resistance percentage by damage type and armour class (the table's data is not known); 255 is immune.
- The armour of the side that was hit is subtracted. Nothing more happens if nothing gets through.
- Stun weapons add their damage to the stun level and do nothing else. Vehicles take no stun.
- Otherwise: the side's armour loses damage/10 + 1 (also on a kill); health goes down; stun rises by
  random(0..damage/4); morale falls; then the wound roll below.
- Health 0: dead. Health not above stun: unconscious.

## Which side is hit (confirmed)
- A shot: where in its tile the body was struck gives one of eight directions; less the way the unit faces, halved:
  0-1 front, 2-3 right, 4-5 rear, 6-7 left. Never the under armour.
- A blast: under armour when it is close and not above the unit; otherwise the direction to its middle, as above. A
  2 x 2 unit can be hit once for each of its four tiles.
- A blow by hand: from the two facings.

## Which part of the body (confirmed)
- How far down the body the shot struck, as tenths of its height (kneeling makes the body shorter, the shares stay):
  less than 2 the head, 2 to 5 the body, 6 and more the legs.
- Head band: the head. Body band: the torso from front or rear, the right or left arm from that side. Leg band: the
  leg of that side; from front or rear either leg.
- Blasts and blows do not set the band: the last shot's is used again.

## Fatal wounds (confirmed)
- Only for a unit on X-COM's side that is not a vehicle, when damage got through and did not kill.
- Chance: random(0..10) < damage after armour, so 11 or more always wounds.
- 1 to 3 wounds at once, all on the one part. No upper limit.
- Aliens and civilians never get them.
- At the start of the unit's own side's turn: health goes down by the number of wounds; this can kill.
- Unconscious: half of it (at least 1), and the unit wakes when health less wounds is above stun.
- Each leg wound takes 10 % of the turn's time units. Energy recovery loses 10 % for each wound of one part.
- Aim: firing accuracy x max(10, 75 + 25 x health/full health - 10 x (head wounds + wounds of the arm or arms that
  hold the weapon)) %.
- Medi-kit, 10 time units each: heal takes 1 wound off the chosen part and gives 3 health; a stimulant gives 10
  energy and takes 4 stun; a painkiller gives back morale for the health lost since the last one.

## Morale (confirmed)
- Wounded: morale falls by (11 - bravery/10) x damage/10, lessened by the squad's highest rank for X-COM
  (sergeant 110, captain 115, colonel 125, commander 150 %).
- A kill raises the killer's morale by 20; killing a friend or a civilian lowers it.
- A death: the dead unit's side loses (11 - bravery/10) x 2 each, more for a dead officer; the other side gains 10.

## Not in this project yet
The 50-150 % roll (we roll 0-200 %), armour by side and its wearing away, stun, morale, unconsciousness, the
health part of the aim rule, and the medi-kit.
