# Tactical inspection zoom

In the original isometric battle view, hold **Ctrl** and scroll the wheel to inspect a smaller part of the map. The view angle, orthographic projection and displayed level stay the same. The camera keeps the point under the cursor in place until the pivot reaches the map boundary. Regular wheel input still does nothing in this view. In the free perspective view, the existing wheel zoom is unchanged.

Zoom ranges from 1× to 4×. Wheel step size follows the event's fractional movement, including high-resolution wheels. Press **Home** to restore the original size. Recenter and switching back to the game's view also restore 1×. Keyboard and edge scrolling move proportionally slower while zoomed so the visible area stays easy to navigate.

## Check

Follow the [source build instructions](../README.md#build-from-source) for Godot 4.6.3, then run these commands from the checkout root.

```sh
godot --headless --editor --path project --import
godot --headless --path project --script ../tests/tactical_inspection_zoom.gd
```

The check loads a generated Triton battlefield and routes synthetic wheel and keyboard input through the actual 3D viewport. It checks mouse-anchored movement picking, 1× and 4× limits, UI wheel consumption, normal wheel behavior, level preservation and reset.

To capture the two views, set `TACTICAL_ZOOM_CAPTURE_DIR` to the absolute path of an existing output directory and run the second command without `--headless` on a machine with a display. The test writes `original-1x.png` and `inspection-4x.png`. Leave the variable unset for ordinary headless testing.

## Scope

This changes the tactical camera and adds one headless regression test. It uses the ordinary Godot renderer and existing map. It adds no new art, data or runtime dependency. Tactical animations can temporarily move the view for contact or attack playback. Inspection input is ignored during those camera sequences. The checks cover ground-level tile picking at the tested cursor. A hand-driven campaign inspection would still be useful.
