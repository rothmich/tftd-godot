# Sounds of the original's buttons and windows

Worked out from the player's own decompile (kept outside this project), for behaviour only; nothing of the game's code
or sound is copied here. Sound numbers are entries of `SOUND/SAMPLE.CAT` in the player's game folder (the only sample
file TFTD has; the strategy part reads it by entry number, with no remapping), the same numbering as the project's
raw entries (`get_battle_sound(root, entry, ...)` in `src/bridge/tftd_sound_bank.cpp`).

## Summary

| Where | What is pressed | Sound | When | Notes |
|---|---|---|---|---|
| Strategy part (GEOSCAPE), every screen | A text button drawn by the game's button routine (`0003f7d0` draws and registers it, up to 20 a screen) | **120** | On the left button going down, before the action | Full loudness, centred. Right button: nothing (no sound, no action) |
| Strategy part, opening a window | The window's zoom-open animation (`00027390`) | **98** | As the window starts to open | Full loudness, centred. Only for windows that animate open |
| Geoscape side menu | Intercept, Bases, Graphs, UFOpaedia, Options, Funding (`0003fc80`) | none | | Pressed look (colours inverted, not for Funding), waits for release, then opens the screen |
| Geoscape | Time buttons (5 s ... 1 day), globe rotate and zoom buttons, the globe | none | | Handled by coordinates in the Geoscape loop (`0002b450`) |
| List windows (`000274c0`: intercept, soldiers, research, manufacture, purchase, sell, transfer, equip craft, ...) | List rows, the in-row arrow buttons (up to 4 a row, 11 x 8 px, auto-repeat), the scroll arrows | none | | Rows highlight, arrows show pressed; only the window's text buttons (OK, Cancel, ...) click (120) |
| Base screen (`00019a70`) | The 11 menu buttons (New Base ... Geoscape) | **120** | On press | They are registered text buttons |
| Base screen | The mini-base squares at the top right, the facilities on the base map | none | | |
| UFOpaedia | Its buttons (OK, previous, next, ...) | **120** | On press | Registered text buttons (`0004be20`, `0004b720`) |
| Plain message box with OK (`0003f710`) | OK | **120** | On press | Opens without the window sound |
| Battle (TACTICAL), whole module | Panel icons, text buttons in battle windows (options, abort, message boxes), the inventory's buttons | none | | The battle's copy of the button routine (`0003a370`) is the strategy one without the sound call |
| Battle inventory | An item put down / a clip loaded (`00032aa0`) | 44 / 45 | On drop | Game sounds, not button clicks (`docs/original_sounds.md`) |

## In this project

`project/scripts/ui_click.gd` plays them, read through the project's sound bank (`TftdGeoWorld.get_sound(root, entry,
enhanced)`, no world loaded) once and never stored, on one shared player on the Master bus at 0 dB:

```gdscript
const UiClick := preload("res://scripts/ui_click.gd")
UiClick.hook(button)        # a Godot BaseButton: 120 on a left press alone, not when disabled; action on release
UiClick.hook_all(screen)    # every BaseButton under a node; UiClick.silence(button) first for the silent ones
UiClick.click(self)         # a button drawn by hand: where the left press on it is detected (not right, not both)
UiClick.window_open(self)   # a window opening with the zoom animation, as it starts (98)
```

Which buttons should call it: every text button of the strategy screens in the table above (the main menu's, the
base screen's 11 menu buttons, OK / Cancel and the like in list windows, message boxes, UFOpaedia, Options,
Funding's), and `window_open` for the windows that animate open. Not the Geoscape side menu, the time, rotate and zoom
buttons, list rows, in-row and scroll arrows, the base map's facilities and mini-bases, the Graphs screen, or anything
in the battle. The battle's scripts do not use it (`tests/button_clicks.gd` checks that).

The game waits about 29 ms (two screen refreshes, with the pointer hidden) before the click; the project plays it at
once.

## How a text button works in the strategy part

The button press routine (GEOSCAPE `0003f9f0`) is polled by every screen (63 callers). It does nothing unless the mouse
button state (`0006135c`, bit 0 left, bit 1 right) is exactly 1, that is the left button alone. Then it looks for the
registered button under the pointer (table at `000784f0`, 10 bytes each: top, left, bottom, right, colour) and, for
that button:

1. hides the pointer and waits 2 vertical retraces (about 29 ms at 70 Hz);
2. plays sound **120** through the sound routine `00051a75` with loudness 0x3f (doubled to 0x7e and so the top step,
   full loudness) and pan 0xa0 (the middle of the 320-pixel screen);
3. draws the button pressed (its colours inverted, `0003faf0`), waits 10 retraces, then waits for the mouse button to
   be let go (`00027370`);
4. draws the button up again, shows the pointer, waits 10 retraces, clears the click counters (`00027340`) and the
   button table, and returns the button's number; the screen then does what the button does.

So there is one click, on press, none on release, and the action follows the release. No other sound is ever played
for a button. Right-click on a button does nothing.

The sound routine (`00051a75`) plays numbers below 0x80 as `SAMPLE.CAT` entries (read from the file by number,
`00051735`); 0x80 and up are music tunes. Its 33 calls are: the click (1), the window opening (1), the dogfight's
weapons, hits and explosions (`00032a10`, `00033090`, `00033440`, `00034cc0`), and music (the rest).

## Window opening sound

`00027390` animates a rectangle growing to the window's size and plays **98** first (loudness 0x3f, centred). It is
called by 18 routines, among them the generic list window (`000274c0`, when the window is set to animate), the
language choice at the start (`00017820`), Options (`00041fa0`), the UFOpaedia (`0004b720`), the window for a base or
craft picked on the globe (`00049d60`) and the alert windows of the Geoscape (`0002d180`, `0002ca20`, `000472e0` and
others).

## The battle

TACTICAL plays sounds only through `00031880` (17 calls: shots, hits, deaths, doors, psionics (43), the inventory's 44
and 45, and so on) and the water or land ambience (`00050690`). None of them is a button. Its button routine
`0003a370` (used by the battle's windows) and the panel's pressed-icon drawing (`0003a600`) are silent. The battle
module has no click.

## The samples

| Entry | Length | Sound |
|---:|---:|---|
| 120 | 0.73 s | The button click: a low (about 120 Hz) mechanical clunk with a short sharper start, decaying |
| 98 | 0.94 s | The window opening: a brighter whoosh (roughly 200 to 400 Hz content), fading out |

Both are signed 8-bit mono at 11025 Hz like the battle sounds.

## OpenXcom (as a hint only)

OpenXcom plays a press sound on its text buttons and a pop-up sound on windows, which matches the original's
strategy screens. Unlike OpenXcom as remembered, the original's Geoscape side menu and time buttons are silent, and
nothing in the battle clicks.
